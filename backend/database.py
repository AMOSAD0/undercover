"""The SQLite database, loaded from UnderCover's records in data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"

SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    record TEXT NOT NULL,
    status TEXT NOT NULL,
    decision TEXT,
    payout REAL,
    reason TEXT,
    policy_section TEXT,
    signed_off_by TEXT,
    paid REAL
);
CREATE TABLE IF NOT EXISTS steps (
    step_id INTEGER PRIMARY KEY,
    claim_id TEXT NOT NULL REFERENCES claims,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ')),
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS records (
    record_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    record TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    """Open the database at DATABASE_PATH, or undercover.db by default."""
    path = os.getenv("DATABASE_PATH") or ROOT / "undercover.db"
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    return db


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    """Run one transaction at a time, so checks and changes happen together."""
    with closing(connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        with db:
            yield db


def read_data(name: str) -> Any:
    """Read one JSON file from data/."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def load(db: sqlite3.Connection) -> None:
    """Load the claims queue and the records it needs."""
    db.executemany(
        "INSERT INTO claims (claim_id, record, status) VALUES (?, ?, 'waiting')",
        [
            (claim["claim_id"], json.dumps(claim))
            for claim in read_data("claims.json")
            if claim["status"] == "open"
        ],
    )
    for kind, name in [
        ("policy", "policies.json"),
        ("customer", "customers.json"),
        ("handler", "handlers.json"),
    ]:
        db.executemany(
            "INSERT INTO records (record_id, kind, record) VALUES (?, ?, ?)",
            [(row[f"{kind}_id"], kind, json.dumps(row)) for row in read_data(name)],
        )


def prepare() -> None:
    """Create the tables, and load the records if there are none."""
    with closing(connect()) as db:
        db.executescript(SCHEMA)
    with transaction() as db:
        if not db.execute("SELECT 1 FROM claims").fetchone():
            load(db)


def reset() -> None:
    """Put every claim back to waiting, with no decisions, payments or steps."""
    prepare()
    with transaction() as db:
        db.execute("DELETE FROM steps")
        db.execute("DELETE FROM claims")
        db.execute("DELETE FROM records")
        load(db)
