"""The agent from the command line: uv run -m agent [claim_id]."""

import argparse
import sys
from uuid import uuid4

import httpx

from agent import main as agent
from agent.api import Backend, ClaimState
from agent.connection import ModelUnavailable

BACKEND_DOWN = "The backend is not running. Start it with: npm run dev"


def waiting_claims() -> list[str]:
    """Return the waiting claims in queue order."""
    with agent.backend() as client:
        claims = Backend(client).list_claims()
    return [claim.claim_id for claim in claims if claim.status == "waiting"]


def describe(state: ClaimState) -> str:
    """Say in one line where a claim ended up."""
    if state.status == "waiting" or state.decision is None:
        return "not finished, back to waiting"
    decision = f"{state.decision.outcome}, ${state.decision.payout:,.2f}"
    status = state.status.replace("awaiting_signoff", "waiting for sign-off")
    return f"{status}: {decision}"


def work(claim_id: str) -> bool:
    """Work one claim, print the result and say whether it finished."""
    print(f"{claim_id}: working", flush=True)
    agent.run(claim_id, str(uuid4()))
    with agent.backend() as client:
        state = Backend(client).get_claim(claim_id)
    print(f"{claim_id}: {describe(state)}")
    return state.status != "waiting"


def work_claims(claim_id: str | None) -> int:
    """Work one claim or the whole queue and return the exit code."""
    failures = 0
    try:
        for next_id in [claim_id] if claim_id else waiting_claims():
            try:
                failures += not work(next_id)
            except (httpx.TransportError, ModelUnavailable):
                raise
            except Exception as error:
                print(f"{next_id}: failed: {error}")
                failures += 1
    except ModelUnavailable as error:
        print(f"Can't connect: {error}. Stopped.")
        return 1
    except KeyboardInterrupt:
        print("Stopped. The unfinished claim is back in the queue.")
        return 130
    return 1 if failures else 0


def disconnect() -> None:
    """Report that the agent has stopped. A reported problem stays."""
    with agent.backend() as client:
        Backend(client).set_agent_status("disconnected")


def main(arguments: list[str]) -> int:
    """Work the claim named in the arguments, or every waiting claim."""
    parser = argparse.ArgumentParser(prog="uv run -m agent")
    parser.add_argument("claim_id", nargs="?", help="such as CLM-1001")
    claim_id = parser.parse_args(arguments).claim_id
    try:
        exit_code = work_claims(claim_id)
        disconnect()
    except httpx.TransportError:
        print(BACKEND_DOWN)
        return 1
    return exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
