"""The SQLite store, started from UnderCover's records in data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from backend.changes import counter
from backend.models import (
    AgentState,
    AgentStatus,
    Claim,
    ClaimDetail,
    ClaimHistory,
    ClaimStatus,
    ClaimSummary,
    Decision,
    Document,
    Handler,
    Outcome,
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
CREATE TABLE IF NOT EXISTS agent_status (state TEXT, message TEXT);
"""


class NotFound(Exception):
    """There is no record with that id."""


class Refused(Exception):
    """A rule does not allow the request."""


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
            if connection.total_changes:
                counter.record()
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
        db.execute(
            "INSERT INTO agent_status VALUES (?, '')", (AgentState.DISCONNECTED,)
        )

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

    def start_claim(self, claim_id: str) -> ClaimDetail:
        """Take a waiting claim and release any claim left in progress."""
        with self._transaction() as db:
            detail = self._claim_detail(db, claim_id)
            if detail.status != ClaimStatus.WAITING:
                raise Refused(f"{claim_id} is not waiting")
            stranded = db.execute(
                "SELECT claim_id FROM claims WHERE status = ?",
                (ClaimStatus.IN_PROGRESS,),
            ).fetchall()
            for row in stranded:
                self._release(db, row["claim_id"])
            self._set_status(db, claim_id, ClaimStatus.IN_PROGRESS)
            return self._claim_detail(db, claim_id)

    def release_claim(self, claim_id: str) -> ClaimDetail:
        """Return an unfinished claim to the queue as it was."""
        with self._transaction() as db:
            if self._claim_detail(db, claim_id).status == ClaimStatus.IN_PROGRESS:
                self._release(db, claim_id)
            return self._claim_detail(db, claim_id)

    def record_step(self, claim_id: str, step: Step) -> ClaimDetail:
        """Add one step to a claim the agent has started."""
        with self._transaction() as db:
            if self._claim_detail(db, claim_id).status == ClaimStatus.WAITING:
                raise Refused(f"{claim_id} has not been started")
            db.execute(
                "INSERT INTO steps (claim_id, label, detail) VALUES (?, ?, ?)",
                (claim_id, step.label, step.detail),
            )
            return self._claim_detail(db, claim_id)

    def record_decision(self, claim_id: str, decision: Decision) -> ClaimDetail:
        """Save the decision and move the claim on."""
        with self._transaction() as db:
            detail = self._claim_detail(db, claim_id)
            if detail.status != ClaimStatus.IN_PROGRESS:
                raise Refused(f"{claim_id} is not in progress")
            if detail.decision is not None:
                raise Refused(f"{claim_id} already has a decision")
            approved = decision.outcome == Outcome.APPROVE
            if approved and decision.payout == 0:
                raise Refused("An approval needs a payout above $0")
            if not approved and decision.payout != 0:
                raise Refused("Only an approval can have a payout")
            db.execute(
                "UPDATE claims SET decision = ? WHERE claim_id = ?",
                (decision.model_dump_json(), claim_id),
            )
            if not approved:
                self._set_status(db, claim_id, ClaimStatus.DECIDED)
            elif self._needs_signoff(db, decision.payout):
                self._set_status(db, claim_id, ClaimStatus.AWAITING_SIGNOFF)
            return self._claim_detail(db, claim_id)

    def pay_claim(self, claim_id: str, amount: float) -> ClaimDetail:
        """Pay an approved claim that does not need a sign-off."""
        with self._transaction() as db:
            detail = self._claim_detail(db, claim_id)
            decision = detail.decision
            if detail.paid_amount is not None:
                raise Refused(f"{claim_id} has already been paid")
            if decision is None or decision.outcome != Outcome.APPROVE:
                raise Refused(f"{claim_id} has not been approved")
            if self._needs_signoff(db, decision.payout):
                raise Refused("This payout needs a handler's sign-off")
            if amount != decision.payout:
                raise Refused(f"The approved payout is ${decision.payout:,.2f}")
            self._pay(db, claim_id, amount)
            return self._claim_detail(db, claim_id)

    def sign_off_claim(self, claim_id: str, handler_id: str) -> ClaimDetail:
        """Record a handler's sign-off and pay the approved payout."""
        with self._transaction() as db:
            detail = self._claim_detail(db, claim_id)
            handler = db.execute(
                "SELECT 1 FROM handlers WHERE handler_id = ?", (handler_id,)
            ).fetchone()
            if handler is None:
                raise NotFound(f"No handler {handler_id}")
            if detail.status != ClaimStatus.AWAITING_SIGNOFF or not detail.decision:
                raise Refused(f"{claim_id} is not waiting for sign-off")
            db.execute(
                "UPDATE claims SET signed_off_by = ? WHERE claim_id = ?",
                (handler_id, claim_id),
            )
            self._pay(db, claim_id, detail.decision.payout)
            return self._claim_detail(db, claim_id)

    def get_agent_status(self) -> AgentStatus:
        """Return the agent's state."""
        with self._transaction() as db:
            return self._agent_status(db)

    def set_agent_status(self, status: AgentStatus) -> AgentStatus:
        """Save the agent's state. Disconnecting does not clear a problem."""
        with self._transaction() as db:
            current = self._agent_status(db)
            problem = current.state == AgentState.CANT_CONNECT
            if problem and status.state == AgentState.DISCONNECTED:
                return current
            db.execute(
                "UPDATE agent_status SET state = ?, message = ?",
                (status.state, status.message),
            )
        return status

    def _agent_status(self, db: sqlite3.Connection) -> AgentStatus:
        row = db.execute("SELECT * FROM agent_status").fetchone()
        return AgentStatus(**dict(row))

    def _set_status(
        self, db: sqlite3.Connection, claim_id: str, status: ClaimStatus
    ) -> None:
        db.execute(
            "UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id)
        )

    def _release(self, db: sqlite3.Connection, claim_id: str) -> None:
        db.execute("DELETE FROM steps WHERE claim_id = ?", (claim_id,))
        db.execute("UPDATE claims SET decision = NULL WHERE claim_id = ?", (claim_id,))
        self._set_status(db, claim_id, ClaimStatus.WAITING)

    def _needs_signoff(self, db: sqlite3.Connection, payout: float) -> bool:
        limit = float(self._setting(db, "payout_approval_limit"))
        return payout > limit

    def _pay(self, db: sqlite3.Connection, claim_id: str, amount: float) -> None:
        db.execute(
            "UPDATE claims SET paid_amount = ? WHERE claim_id = ?", (amount, claim_id)
        )
        self._set_status(db, claim_id, ClaimStatus.DECIDED)
