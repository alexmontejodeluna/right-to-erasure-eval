"""The system in a SQLite file: customers, messages, what the AI made out of them, and from which messages it made each piece."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

from .derive import Piece
from .erase import System
from .world import Person, Text

TABLES = """
CREATE TABLE IF NOT EXISTS customers (id TEXT PRIMARY KEY, first TEXT, last1 TEXT, last2 TEXT, dni TEXT, phone TEXT, email TEXT, address TEXT, town TEXT,
                                      contract TEXT, partner TEXT);
CREATE TABLE IF NOT EXISTS messages (id TEXT PRIMARY KEY, owner TEXT, channel TEXT, day INTEGER, body TEXT);
CREATE TABLE IF NOT EXISTS pieces (id TEXT PRIMARY KEY, store TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS made_from (piece TEXT, source TEXT, PRIMARY KEY (piece, source));
CREATE INDEX IF NOT EXISTS by_source ON made_from (source);
"""
CUSTOMER = ["id", "first", "last1", "last2", "dni", "phone", "email", "address", "town", "contract", "partner"]


def connect(path: Path, wipe: bool = True) -> sqlite3.Connection:
    """`wipe`: overwrite with zeros what is deleted. Without it, SQLite only marks the space as free and the text can still be read in the file."""
    db = sqlite3.connect(path, isolation_level=None)
    db.execute(f"PRAGMA secure_delete = {'ON' if wipe else 'OFF'}")
    db.execute("PRAGMA journal_mode = DELETE")
    db.executescript(TABLES)
    return db


def create(path: Path, system: System, wipe: bool = True) -> None:
    with closing(connect(path, wipe)) as db:
        db.execute("BEGIN")
        db.executemany(f"INSERT INTO customers VALUES ({','.join('?' * len(CUSTOMER))})", [[asdict(p)[c] for c in CUSTOMER] for p in system.people.values()])
        db.executemany("INSERT INTO messages VALUES (?,?,?,?,?)", [(t.id, t.owner, t.channel, t.day, t.body) for t in system.texts.values()])
        db.executemany("INSERT INTO pieces VALUES (?,?,?)", [(p.id, p.store, p.body) for p in system.pieces.values()])
        db.executemany("INSERT INTO made_from VALUES (?,?)", [(p.id, s) for p in system.pieces.values() for s in dict.fromkeys(p.made_from)])
        db.execute("COMMIT")


def load(path: Path) -> System:
    with closing(connect(path)) as db:
        people = {r[0]: Person(*r) for r in db.execute("SELECT * FROM customers ORDER BY id")}
        texts = {r[0]: Text(*r) for r in db.execute("SELECT * FROM messages ORDER BY id")}
        sources: dict[str, list[str]] = {}
        for piece, source in db.execute("SELECT piece, source FROM made_from ORDER BY rowid"):
            sources.setdefault(piece, []).append(source)
        pieces = {r[0]: Piece(*r, sources.get(r[0], [])) for r in db.execute("SELECT * FROM pieces ORDER BY id")}
    return System(people, texts, pieces)


def save(path: Path, before: System, after: System, wipe: bool = True) -> None:
    """Write the difference in one transaction: either everything about the person goes or nothing does."""
    with closing(connect(path, wipe)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            db.executemany("DELETE FROM customers WHERE id = ?", [(i,) for i in before.people if i not in after.people])
            db.executemany("DELETE FROM messages WHERE id = ?", [(i,) for i in before.texts if i not in after.texts])
            db.executemany("UPDATE messages SET body = ? WHERE id = ?", [(t.body, i) for i, t in after.texts.items() if t.body != before.texts[i].body])
            db.executemany("DELETE FROM pieces WHERE id = ?", [(i,) for i in before.pieces if i not in after.pieces])
            changed = [p for i, p in after.pieces.items() if p != before.pieces[i]]
            db.executemany("UPDATE pieces SET body = ? WHERE id = ?", [(p.body, p.id) for p in changed])
            db.executemany(
                "DELETE FROM made_from WHERE piece = ?", [(i,) for i in [*(p.id for p in changed), *(i for i in before.pieces if i not in after.pieces)]]
            )
            db.executemany("INSERT INTO made_from VALUES (?,?)", [(p.id, s) for p in changed for s in dict.fromkeys(p.made_from)])
            gone = [i for i in before.people if i not in after.people] + [i for i in before.texts if i not in after.texts]
            db.executemany("DELETE FROM made_from WHERE source = ?", [(i,) for i in gone])
            db.executemany("UPDATE customers SET partner = '' WHERE partner = ?", [(i,) for i in before.people if i not in after.people])
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise


def readable(path: Path, texts: list[str]) -> list[str]:
    """Which of these texts can still be read in the bytes of the file, deleted or not."""
    raw = path.read_bytes()
    return [t for t in texts if t.encode() in raw]
