import pytest
from fastapi.testclient import TestClient

from agent import __main__ as cli
from agent import main
from agent.tests.stubs import Command, decision_call, stub, tool_call

CLAIM = "CLM-1001"


def claim(client: TestClient, claim_id: str = CLAIM) -> dict:
    return client.get(f"/api/claims/{claim_id}").json()


def step_labels(client: TestClient) -> list[str]:
    return [step["label"] for step in claim(client)["steps"]]


def test_reads_then_approves_and_pays(client: TestClient):
    model = stub(
        tool_call("read_claim"),
        tool_call("read_policy"),
        tool_call("read_claim_history"),
        tool_call("read_policy_wording"),
        decision_call("approve", 1000),
        tool_call("pay_claim", amount=1000),
    )
    assert main.run(CLAIM, "thread-1", model) == "Done."
    assert claim(client)["status"] == "decided"
    assert claim(client)["paid_amount"] == 1000
    assert step_labels(client) == [
        "Read the claim",
        "Read the policy",
        "Read the claim history",
        "Read the policy wording",
        "Recorded decision",
        "Paid the claim",
    ]


def test_payment_over_the_limit_is_blocked(client: TestClient):
    model = stub(
        decision_call("approve", 1250),
        tool_call("pay_claim", amount=1250),
    )
    main.run(CLAIM, "thread-1", model)
    detail = claim(client)
    assert detail["status"] == "awaiting_signoff"
    assert detail["paid_amount"] is None
    assert detail["steps"][-1] == {
        "label": "Payment blocked",
        "detail": "This payout needs a handler's sign-off",
    }


@pytest.mark.parametrize("outcome", ["decline", "refer"])
def test_decline_and_refer(client: TestClient, outcome: str):
    main.run(CLAIM, "thread-1", stub(decision_call(outcome, 0)))
    assert claim(client)["status"] == "decided"
    assert claim(client)["paid_amount"] is None


def test_refused_decision_can_be_corrected(client: TestClient):
    model = stub(decision_call("decline", 50), decision_call("decline", 0))
    main.run(CLAIM, "thread-1", model)
    assert claim(client)["status"] == "decided"
    assert step_labels(client) == ["Decision refused", "Recorded decision"]


def test_invalid_tool_arguments_go_back_to_the_model(client: TestClient):
    model = stub(decision_call("maybe", 0), decision_call("refer", 0))
    main.run(CLAIM, "thread-1", model)
    assert claim(client)["decision"]["outcome"] == "refer"


@pytest.mark.parametrize(
    "replies",
    [[], [decision_call("approve", 100)]],
    ids=["no decision", "approved but not paid"],
)
def test_unfinished_claim_goes_back(client: TestClient, replies: list):
    before = claim(client)
    main.run(CLAIM, "thread-1", stub(*replies))
    assert claim(client) == before


def test_model_calls_are_limited(client: TestClient):
    replies = [tool_call("read_claim")] * 40
    model = stub(*replies)
    main.run(CLAIM, "thread-1", model)
    assert claim(client)["status"] == "waiting"
    assert len(list(model.messages)) == 40 - main.MODEL_CALL_LIMIT + 1


def test_queue_runs_waiting_claims_in_order(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    main.run("CLM-1002", "thread-1", stub(decision_call("refer", 0)))
    monkeypatch.setattr(main, "model", lambda: stub(decision_call("decline", 0)))
    assert cli.main([]) == 0
    worked = [
        line.split(":")[0]
        for line in capsys.readouterr().out.splitlines()
        if line.endswith("working")
    ]
    assert len(worked) == 24
    assert worked == sorted(worked)
    assert "CLM-1002" not in worked


@pytest.mark.parametrize(
    ("replies", "expected"),
    [
        ([decision_call("decline", 0)], "decided: decline, $0.00"),
        ([decision_call("approve", 1250)], "waiting for sign-off"),
        ([], "not finished, back to waiting"),
    ],
)
def test_single_claim(command: Command, replies: list, expected: str):
    result = command([CLAIM], replies)
    assert expected in result.output
    assert result.exit_code == ("not finished" in expected)


def test_claim_that_is_not_waiting(command: Command):
    command([CLAIM], [decision_call("decline", 0)])
    result = command([CLAIM], [])
    assert result.exit_code == 1
    assert f"{CLAIM}: failed: {CLAIM} is not waiting" in result.output


def test_agent_calls_only_its_own_operations(
    client: TestClient, requests_made: list[str]
):
    model = stub(
        tool_call("read_claim"),
        tool_call("read_policy"),
        tool_call("read_claim_history"),
        tool_call("read_policy_wording"),
        decision_call("approve", 1250),
        tool_call("pay_claim", amount=1250),
    )
    main.run(CLAIM, "thread-1", model)
    claim_path = f"/api/claims/{CLAIM}"
    assert set(requests_made) == {
        f"POST {claim_path}/start",
        "GET /api/instructions",
        "GET /api/policies/POL-2001",
        "GET /api/customers/CUS-3001/claim-history",
        "GET /api/policy-wording",
        "PUT /api/agent-status",
        f"POST {claim_path}/steps",
        f"POST {claim_path}/decision",
        f"POST {claim_path}/payment",
        f"POST {claim_path}/release",
    }


def test_model_name(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
