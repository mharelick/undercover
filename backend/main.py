"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from backend.models import (
    ClaimDetail,
    ClaimHistory,
    ClaimSummary,
    Document,
    Handler,
    Policy,
)
from backend.store import ClaimStore, NotFound, database_path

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
