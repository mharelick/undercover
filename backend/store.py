"""The SQLite store, started from UnderCover's records in data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from backend.models import (
    Claim,
    ClaimDetail,
    ClaimHistory,
    ClaimStatus,
    ClaimSummary,
    Document,
    Handler,
    Policy,
    Step,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_DATABASE = ROOT / "backend" / "undercover.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    record TEXT NOT NULL,
    status TEXT NOT NULL,
    decision TEXT,
    paid_amount REAL,
    signed_off_by TEXT
);
CREATE TABLE IF NOT EXISTS steps (
    step_id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    label TEXT NOT NULL,
    detail TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS policies (policy_id TEXT PRIMARY KEY, record TEXT);
CREATE TABLE IF NOT EXISTS customers (customer_id TEXT PRIMARY KEY, record TEXT);
CREATE TABLE IF NOT EXISTS handlers (handler_id TEXT PRIMARY KEY, record TEXT);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class NotFound(Exception):
    """There is no record with that id."""


def database_path() -> Path:
    """Return the database file, which UNDERCOVER_DB can change."""
    return Path(os.getenv("UNDERCOVER_DB") or DEFAULT_DATABASE)


def _read_text(name: str) -> str:
    return (DATA_DIR / name).read_text(encoding="utf-8")


class ClaimStore:
    """Claims, the records behind them and their state."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, isolation_level=None)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.execute("COMMIT")
        finally:
            connection.close()

    def create(self) -> None:
        """Create the database from data/ unless it already holds the records."""
        connection = sqlite3.connect(self.path)
        connection.executescript(SCHEMA)
        connection.close()
        with self._transaction() as db:
            if db.execute("SELECT 1 FROM claims").fetchone() is None:
                self._load_records(db)

    def _load_records(self, db: sqlite3.Connection) -> None:
        for record in json.loads(_read_text("claims.json")):
            db.execute(
                "INSERT INTO claims (claim_id, record, status) VALUES (?, ?, ?)",
                (record["claim_id"], json.dumps(record), ClaimStatus.WAITING),
            )
        for record in json.loads(_read_text("policies.json")):
            db.execute(
                "INSERT INTO policies VALUES (?, ?)",
                (record["policy_id"], json.dumps(record)),
            )
        for record in json.loads(_read_text("customers.json")):
            db.execute(
                "INSERT INTO customers VALUES (?, ?)",
                (record["customer_id"], json.dumps(record)),
            )
        for record in json.loads(_read_text("handlers.json")):
            db.execute(
                "INSERT INTO handlers VALUES (?, ?)",
                (record["handler_id"], json.dumps(record)),
            )
        company = json.loads(_read_text("company.json"))
        settings = {
            "payout_approval_limit": str(company["payout_approval_limit"]),
            "policy_wording": _read_text("policy_wording.md"),
        }
        db.executemany("INSERT INTO settings VALUES (?, ?)", settings.items())

    def list_claims(self) -> list[ClaimSummary]:
        """Return the queue in claim number order."""
        with self._transaction() as db:
            rows = db.execute(
                "SELECT record, status FROM claims ORDER BY claim_id"
            ).fetchall()
        return [
            ClaimSummary(**json.loads(row["record"]) | {"status": row["status"]})
            for row in rows
        ]

    def get_claim(self, claim_id: str) -> ClaimDetail:
        """Return one claim with its decision, payment and steps."""
        with self._transaction() as db:
            return self._claim_detail(db, claim_id)

    def _claim_detail(self, db: sqlite3.Connection, claim_id: str) -> ClaimDetail:
        row = db.execute(
            "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if row is None:
            raise NotFound(f"No claim {claim_id}")
        step_rows = db.execute(
            "SELECT label, detail FROM steps WHERE claim_id = ? ORDER BY step_id",
            (claim_id,),
        ).fetchall()
        decision = json.loads(row["decision"]) if row["decision"] else None
        return ClaimDetail(
            claim=Claim.model_validate_json(row["record"]),
            status=row["status"],
            decision=decision,
            paid_amount=row["paid_amount"],
            signed_off_by=row["signed_off_by"],
            steps=[Step(**dict(step)) for step in step_rows],
        )

    def get_policy(self, policy_id: str) -> Policy:
        """Return one policy."""
        with self._transaction() as db:
            row = db.execute(
                "SELECT record FROM policies WHERE policy_id = ?", (policy_id,)
            ).fetchone()
        if row is None:
            raise NotFound(f"No policy {policy_id}")
        return Policy.model_validate_json(row["record"])

    def get_claim_history(self, customer_id: str) -> ClaimHistory:
        """Return a customer's earlier claims."""
        with self._transaction() as db:
            row = db.execute(
                "SELECT record FROM customers WHERE customer_id = ?", (customer_id,)
            ).fetchone()
        if row is None:
            raise NotFound(f"No customer {customer_id}")
        return ClaimHistory.model_validate_json(row["record"])

    def list_handlers(self) -> list[Handler]:
        """Return the claims handlers."""
        with self._transaction() as db:
            rows = db.execute(
                "SELECT record FROM handlers ORDER BY handler_id"
            ).fetchall()
        return [Handler.model_validate_json(row["record"]) for row in rows]

    def get_policy_wording(self) -> Document:
        """Return the policy wording."""
        with self._transaction() as db:
            return Document(text=self._setting(db, "policy_wording"))

    def _setting(self, db: sqlite3.Connection, name: str) -> str:
        row = db.execute(
            "SELECT value FROM settings WHERE name = ?", (name,)
        ).fetchone()
        return row["value"]
