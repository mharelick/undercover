"""The agent's client for the backend's API."""

from typing import Any, Literal

import httpx
from pydantic import BaseModel, ConfigDict

REFUSAL_CODES = {404, 409, 422}
AgentState = Literal["disconnected", "connected", "cant_connect"]


class Refused(Exception):
    """The backend did not allow a request, and says why."""


class ClaimRecord(BaseModel):
    """A claim as filed. Fields the agent only reads are kept as they come."""

    model_config = ConfigDict(extra="allow")

    claim_id: str
    policy_id: str
    customer_id: str


class RecordedDecision(BaseModel):
    """The decision the backend holds for a claim."""

    outcome: str
    payout: float


class ClaimState(BaseModel):
    """A claim and where it stands."""

    claim: ClaimRecord
    status: str
    decision: RecordedDecision | None


class QueueClaim(BaseModel):
    """One claim in the queue."""

    claim_id: str
    status: str


class Backend:
    """The backend operations the agent uses."""

    def __init__(self, client: httpx.Client) -> None:
        self.client = client

    def _send(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> httpx.Response:
        response = self.client.request(method, f"/api{path}", json=body)
        if response.status_code in REFUSAL_CODES:
            raise Refused(str(response.json()["detail"]))
        response.raise_for_status()
        return response

    def _claim_state(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> ClaimState:
        return ClaimState.model_validate(self._send(method, path, body).json())

    def list_claims(self) -> list[QueueClaim]:
        """Return the queue."""
        claims = self._send("GET", "/claims").json()
        return [QueueClaim.model_validate(claim) for claim in claims]

    def get_claim(self, claim_id: str) -> ClaimState:
        """Return a claim and where it stands."""
        return self._claim_state("GET", f"/claims/{claim_id}")

    def get_policy(self, policy_id: str) -> str:
        """Return a policy as JSON."""
        return self._send("GET", f"/policies/{policy_id}").text

    def get_claim_history(self, customer_id: str) -> str:
        """Return a customer's earlier claims as JSON."""
        return self._send("GET", f"/customers/{customer_id}/claim-history").text

    def get_policy_wording(self) -> str:
        """Return the policy wording."""
        return self._send("GET", "/policy-wording").json()["text"]

    def get_instructions(self) -> str:
        """Return the agent's instructions."""
        return self._send("GET", "/instructions").json()["text"]

    def start_claim(self, claim_id: str) -> ClaimState:
        """Start work on a waiting claim."""
        return self._claim_state("POST", f"/claims/{claim_id}/start")

    def record_step(self, claim_id: str, label: str, detail: str = "") -> None:
        """Record one step of work on a claim."""
        step = {"label": label, "detail": detail}
        self._send("POST", f"/claims/{claim_id}/steps", step)

    def record_decision(self, claim_id: str, decision: dict[str, Any]) -> ClaimState:
        """Record the decision on a claim."""
        return self._claim_state("POST", f"/claims/{claim_id}/decision", decision)

    def pay_claim(self, claim_id: str, amount: float) -> ClaimState:
        """Pay an approved claim."""
        payment = {"amount": amount}
        return self._claim_state("POST", f"/claims/{claim_id}/payment", payment)

    def release_claim(self, claim_id: str) -> None:
        """Return the claim to the queue if it is unfinished."""
        self._send("POST", f"/claims/{claim_id}/release")

    def set_agent_status(self, state: AgentState, message: str = "") -> None:
        """Save the agent's state."""
        status = {"state": state, "message": message}
        self._send("PUT", "/agent-status", status)
