import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

CLAIM = "/api/claims/CLM-1001"
OTHER = "/api/claims/CLM-1002"


def start(client: TestClient, claim: str = CLAIM) -> Response:
    return client.post(f"{claim}/start")


def decide(client: TestClient, outcome: str, payout: float) -> Response:
    decision = {
        "outcome": outcome,
        "payout": payout,
        "explanation": "The wording covers this. The receipts support it.",
        "policy_section": 3,
    }
    return client.post(f"{CLAIM}/decision", json=decision)


def pay(client: TestClient, amount: float) -> Response:
    return client.post(f"{CLAIM}/payment", json={"amount": amount})


def sign_off(client: TestClient, handler_id: str = "HND-01") -> Response:
    return client.post(f"{CLAIM}/sign-off", json={"handler_id": handler_id})


def record_step(client: TestClient) -> Response:
    step = {"label": "Read the claim", "detail": ""}
    return client.post(f"{CLAIM}/steps", json=step)


def status_of(client: TestClient, claim: str = CLAIM) -> str:
    return client.get(claim).json()["status"]


@pytest.mark.parametrize("outcome", ["decline", "refer"])
def test_decline_and_refer_decide_the_claim(client: TestClient, outcome: str):
    start(client)
    assert decide(client, outcome, 0).json()["status"] == "decided"
    assert pay(client, 0).status_code == 409


@pytest.mark.parametrize("payout", [370.0, 1000.0])
def test_approval_up_to_the_limit_is_decided_once_paid(
    client: TestClient, payout: float
):
    start(client)
    assert decide(client, "approve", payout).json()["status"] == "in_progress"
    paid = pay(client, payout).json()
    assert paid["status"] == "decided"
    assert paid["paid_amount"] == payout
    assert pay(client, payout).status_code == 409


def test_payout_over_the_limit_waits_for_sign_off(client: TestClient):
    start(client)
    detail = decide(client, "approve", 1000.01).json()
    assert detail["status"] == "awaiting_signoff"
    blocked = pay(client, 1000.01)
    assert blocked.status_code == 409
    assert "sign-off" in blocked.json()["detail"]
    assert client.get(CLAIM).json()["paid_amount"] is None
    signed = sign_off(client).json()
    assert signed["status"] == "decided"
    assert signed["paid_amount"] == 1000.01
    assert signed["signed_off_by"] == "HND-01"
    assert pay(client, 1000.01).status_code == 409
    assert sign_off(client).status_code == 409


def test_payment_must_match_the_payout(client: TestClient):
    start(client)
    decide(client, "approve", 370)
    assert pay(client, 371).status_code == 409
    assert pay(client, 370.001).status_code == 200


@pytest.mark.parametrize(
    ("outcome", "payout"), [("approve", 0), ("decline", 10), ("refer", 10)]
)
def test_payout_must_fit_the_outcome(client: TestClient, outcome: str, payout: float):
    start(client)
    assert decide(client, outcome, payout).status_code == 409


def test_waiting_claim_accepts_no_work(client: TestClient):
    assert record_step(client).status_code == 409
    assert decide(client, "decline", 0).status_code == 409
    assert pay(client, 10).status_code == 409
    assert sign_off(client).status_code == 409


def test_started_claim_cannot_start_or_be_decided_twice(client: TestClient):
    start(client)
    assert start(client).status_code == 409
    assert pay(client, 10).status_code == 409
    assert sign_off(client).status_code == 409
    decide(client, "approve", 10)
    assert decide(client, "decline", 0).status_code == 409


def test_unknown_handler(client: TestClient):
    start(client)
    decide(client, "approve", 2000)
    assert sign_off(client, "HND-99").status_code == 404


def test_release_returns_a_claim_to_how_it_was(client: TestClient):
    before = client.get(CLAIM).json()
    start(client)
    record_step(client)
    decide(client, "approve", 370)
    released = client.post(f"{CLAIM}/release").json()
    assert released == before


@pytest.mark.parametrize(
    ("outcome", "payout", "status"),
    [("decline", 0, "decided"), ("approve", 2000, "awaiting_signoff")],
)
def test_release_leaves_a_finished_claim(
    client: TestClient, outcome: str, payout: float, status: str
):
    start(client)
    decide(client, outcome, payout)
    record_step(client)
    released = client.post(f"{CLAIM}/release").json()
    assert released["status"] == status
    assert released["decision"]["outcome"] == outcome
    assert len(released["steps"]) == 1


def test_start_releases_a_stranded_claim(client: TestClient):
    start(client)
    record_step(client)
    start(client, OTHER)
    assert status_of(client) == "waiting"
    assert client.get(CLAIM).json()["steps"] == []
    assert status_of(client, OTHER) == "in_progress"


def test_refused_start_releases_nothing(client: TestClient):
    start(client)
    decide(client, "decline", 0)
    start(client, OTHER)
    assert start(client).status_code == 409
    assert status_of(client, OTHER) == "in_progress"


def set_agent(client: TestClient, state: str, message: str = "") -> dict:
    status = {"state": state, "message": message}
    return client.put("/api/agent-status", json=status).json()


def agent_status(client: TestClient) -> dict:
    return client.get("/api/agent-status").json()


def test_new_agent_status(client: TestClient):
    assert agent_status(client) == {"state": "disconnected", "message": ""}


def test_disconnect_after_a_run(client: TestClient):
    set_agent(client, "connected")
    set_agent(client, "disconnected")
    assert agent_status(client)["state"] == "disconnected"


def test_disconnect_keeps_a_problem(client: TestClient):
    problem = set_agent(client, "cant_connect", "No credit left")
    assert set_agent(client, "disconnected") == problem
    assert agent_status(client) == problem
    set_agent(client, "connected")
    assert agent_status(client) == {"state": "connected", "message": ""}
