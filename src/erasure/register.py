"""What the company keeps after an erasure: enough to repeat it when a backup comes back and to show it was done, and nothing that says who it was."""

from __future__ import annotations

import hashlib
import hmac
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from .erase import System
from .world import Person


class Register:
    """The keyed hash of each erased customer number. The key lives somewhere else: without it, the hashes can't be matched to a customer list."""

    def __init__(self, key: bytes, path: Path | None = None):
        if len(key) < 16:
            raise ValueError("the key needs 16 bytes or more")
        self.key, self.path = key, path
        self.rows: list[dict] = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path and path.exists() else []

    def mark(self, customer: str) -> str:
        return hmac.new(self.key, customer.encode(), hashlib.sha256).hexdigest()

    def sign(self, row: dict) -> str:
        body = json.dumps({k: v for k, v in row.items() if k != "signature"}, sort_keys=True).encode()
        return hmac.new(self.key, b"certificate" + body, hashlib.sha256).hexdigest()

    def add(self, who: Person, way: str, before: System, after: System, still_found: int, waiting: int = 0, when: datetime | None = None) -> dict:
        """The certificate: what was removed or made again in each store. It doesn't name anybody."""
        changed = Counter(p.store for i, p in before.pieces.items() if i in after.pieces and after.pieces[i].body != p.body)
        removed = Counter(p.store for i, p in before.pieces.items() if i not in after.pieces)
        row = {
            "customer": self.mark(who.id),
            "when": (when or datetime.now(UTC)).isoformat(timespec="seconds"),
            "way": way,
            "messages removed": len(before.texts) - len(after.texts),
            "messages redacted": sum(after.texts[i].body != t.body for i, t in before.texts.items() if i in after.texts),
            "pieces removed": dict(sorted(removed.items())),
            "pieces rewritten": dict(sorted(changed.items())),
            "still found": still_found,
            "notes waiting for a person": waiting,
        }
        row["signature"] = self.sign(row)
        self.rows.append(row)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def valid(self, row: dict) -> bool:
        return hmac.compare_digest(row.get("signature", ""), self.sign(row))

    def returned(self, system: System) -> list[Person]:
        """Customers of a restored system who had asked to be erased."""
        gone = {r["customer"] for r in self.rows}
        return [p for p in system.people.values() if self.mark(p.id) in gone]
