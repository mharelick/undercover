"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from backend.changes import change_notices
from backend.models import (
    AgentStatus,
    ClaimDetail,
    ClaimHistory,
    ClaimSummary,
    Decision,
    Document,
    Handler,
    PaymentRequest,
    Policy,
    SignOffRequest,
    Step,
)
from backend.store import ClaimStore, NotFound, Refused, database_path

INSTRUCTIONS = Path(__file__).with_name("instructions.md")


def claim_store() -> ClaimStore:
    """Return the store for the current database."""
    return ClaimStore(database_path())


Store = Annotated[ClaimStore, Depends(claim_store)]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create the database before the first request."""
    claim_store().create()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


@app.exception_handler(NotFound)
def not_found(request: Request, error: NotFound) -> JSONResponse:
    """Answer 404 for an unknown id."""
    return JSONResponse({"detail": str(error)}, status_code=404)


@app.exception_handler(Refused)
def refused(request: Request, error: Refused) -> JSONResponse:
    """Answer 409 with the rule that does not allow the request."""
    return JSONResponse({"detail": str(error)}, status_code=409)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(store: Store) -> list[ClaimSummary]:
    """List the claims queue in claim number order."""
    return store.list_claims()


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, store: Store) -> ClaimDetail:
    """Get a claim with its state, decision, payment and steps."""
    return store.get_claim(claim_id)


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str, store: Store) -> Policy:
    """Get a policy."""
    return store.get_policy(policy_id)


@app.get("/api/customers/{customer_id}/claim-history", operation_id="get_claim_history")
def get_claim_history(customer_id: str, store: Store) -> ClaimHistory:
    """Get a customer's earlier claims."""
    return store.get_claim_history(customer_id)


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording(store: Store) -> Document:
    """Get the policy wording."""
    return store.get_policy_wording()


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> Document:
    """Get the agent's instructions."""
    return Document(text=INSTRUCTIONS.read_text(encoding="utf-8"))


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers(store: Store) -> list[Handler]:
    """List the claims handlers."""
    return store.list_handlers()


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, store: Store) -> ClaimDetail:
    """Start work on a waiting claim."""
    return store.start_claim(claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="record_step")
def record_step(claim_id: str, step: Step, store: Store) -> ClaimDetail:
    """Record one step of the agent's work on a claim."""
    return store.record_step(claim_id, step)


@app.post("/api/claims/{claim_id}/decision", operation_id="record_decision")
def record_decision(claim_id: str, decision: Decision, store: Store) -> ClaimDetail:
    """Record the decision on a claim."""
    return store.record_decision(claim_id, decision)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: PaymentRequest, store: Store) -> ClaimDetail:
    """Pay an amount on an approved claim."""
    return store.pay_claim(claim_id, payment.amount)


@app.post("/api/claims/{claim_id}/release", operation_id="release_claim")
def release_claim(claim_id: str, store: Store) -> ClaimDetail:
    """Return an unfinished claim to the queue."""
    return store.release_claim(claim_id)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, request: SignOffRequest, store: Store) -> ClaimDetail:
    """Sign off a payout over the limit and pay it."""
    return store.sign_off_claim(claim_id, request.handler_id)


@app.get("/api/agent-status", operation_id="get_agent_status")
def get_agent_status(store: Store) -> AgentStatus:
    """Get the agent's state."""
    return store.get_agent_status()


@app.put("/api/agent-status", operation_id="set_agent_status")
def set_agent_status(status: AgentStatus, store: Store) -> AgentStatus:
    """Set the agent's state."""
    return store.set_agent_status(status)


@app.get("/api/changes", operation_id="watch_changes")
async def watch_changes(request: Request) -> StreamingResponse:
    """Stream a notice each time the data changes."""
    notices = change_notices(database_path(), request.is_disconnected)
    return StreamingResponse(notices, media_type="text/event-stream")
