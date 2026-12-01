"""The things the backend stores and the API returns."""

from datetime import date
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field


def to_cents(amount: float) -> float:
    """Round an amount in dollars to cents."""
    return round(amount, 2)


Money = Annotated[float, Field(ge=0), AfterValidator(to_cents)]


class ClaimStatus(StrEnum):
    """Where a claim stands in the queue."""

    WAITING = "waiting"
    IN_PROGRESS = "in_progress"
    AWAITING_SIGNOFF = "awaiting_signoff"
    DECIDED = "decided"


class Outcome(StrEnum):
    """What a decision says to do with a claim."""

    APPROVE = "approve"
    DECLINE = "decline"
    REFER = "refer"


class ClaimItem(BaseModel):
    """One expense or belonging claimed for."""

    description: str
    category: str
    amount: Money


class ClaimDocument(BaseModel):
    """A supporting document, as text."""

    name: str
    type: str
    content: str


class Claim(BaseModel):
    """A claim as the customer filed it."""

    claim_id: str
    policy_id: str
    customer_id: str
    claim_type: str
    submitted_on: date
    incident_date: date
    incident_location: str
    summary: str
    story: str
    items: list[ClaimItem]
    amount_claimed: Money
    documents: list[ClaimDocument]


class ClaimSummary(BaseModel):
    """A claim as one line of the queue."""

    claim_id: str
    claim_type: str
    summary: str
    amount_claimed: Money
    status: ClaimStatus


class Decision(BaseModel):
    """The agent's decision on a claim and its reasons."""

    outcome: Outcome
    payout: Money
    explanation: str = Field(min_length=1)
    policy_section: int = Field(ge=1, le=12)


class Step(BaseModel):
    """One thing the agent did while working a claim."""

    label: str = Field(min_length=1)
    detail: str


class ClaimDetail(BaseModel):
    """A claim in full, with everything that has happened to it."""

    claim: Claim
    status: ClaimStatus
    decision: Decision | None
    paid_amount: Money | None
    signed_off_by: str | None
    steps: list[Step]


class Trip(BaseModel):
    """The trip a policy covers."""

    destination: str
    departs_on: date
    returns_on: date
    trip_cost: Money


class Policy(BaseModel):
    """A customer's policy for one trip."""

    policy_id: str
    customer_id: str
    plan: str
    add_ons: list[str]
    purchased_on: date
    sold_through: str
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    """An earlier claim by the same customer."""

    claim_id: str
    filed_on: date
    incident_date: date
    claim_type: str
    summary: str
    outcome: str
    amount_paid: Money


class ClaimHistory(BaseModel):
    """A customer's earlier claims, without contact details."""

    name: str
    customer_since: date
    previous_claims: list[PreviousClaim]


class Handler(BaseModel):
    """A claims handler."""

    handler_id: str
    name: str
    role: str
    email: str
    can_approve_over_limit: bool


class Document(BaseModel):
    """A text document, such as the policy wording or the instructions."""

    text: str


class PaymentRequest(BaseModel):
    """The amount to pay on a claim."""

    amount: Money


class SignOffRequest(BaseModel):
    """The handler signing off a payment."""

    handler_id: str


class AgentState(StrEnum):
    """Whether the agent is running, idle or has a problem."""

    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    CANT_CONNECT = "cant_connect"


class AgentStatus(BaseModel):
    """The agent's state, and the reason when it can't connect."""

    state: AgentState
    message: str
