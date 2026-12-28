"""erasure demo company.db | preview | erase | restored | check"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .desk import Desk, Unknown
from .register import Register


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="erasure", description="Erase a customer from the database and from everything the AI made out of their messages.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in {
        "demo": "write the invented company in a new file",
        "preview": "what an erasure would touch, and the notes that a person has to look at",
        "erase": "erase and write the certificate",
        "restored": "repeat every erasure after bringing back a backup",
        "check": "check the signature of every certificate",
    }.items():
        one = commands.add_parser(name, help=text)
        one.add_argument("--database", type=Path, default=Path("company.db"))
        one.add_argument("--register", type=Path, default=Path("register.jsonl"))
        if name in ("preview", "erase"):
            one.add_argument("customer")
        if name == "erase":
            one.add_argument("--decided", type=Path, help="JSON with each doubtful note and true if it is about this customer")
    a = parser.parse_args(argv)
    if a.command == "demo":
        from .store import create
        from .study import load

        if a.database.exists():
            print(f"{a.database} exists already", file=sys.stderr)
            return 2
        create(a.database, load()[0])
        print(f"{a.database} written")
        return 0
    key = os.environ.get("ERASURE_KEY", "")
    if len(key) < 16:
        print("ERASURE_KEY is missing: 16 characters or more, kept apart from the register", file=sys.stderr)
        return 2
    register = Register(key.encode(), a.register)
    desk = Desk(a.database, register)
    try:
        if a.command == "preview":
            out = desk.preview(a.customer)
        elif a.command == "erase":
            out = desk.erase(a.customer, json.loads(a.decided.read_text(encoding="utf-8")) if a.decided else None)
        elif a.command == "restored":
            out = desk.restored()
        else:
            out = {"certificates": len(register.rows), "valid": sum(register.valid(r) for r in register.rows)}
    except Unknown:
        print("there is no such customer", file=sys.stderr)
        return 1
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
