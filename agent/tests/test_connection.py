import httpx
import httpx2
import openai
import pytest
from fastapi.testclient import TestClient

from agent import __main__ as cli
from agent import main
from agent.api import Backend
from agent.connection import ModelUnavailable
from agent.tests.stubs import (
    Command,
    StubModel,
    decision_call,
    failing,
    stub,
    tool_call,
)

CLAIM = "CLM-1001"
REQUEST = httpx2.Request("POST", "http://model.test")


def api_error(
    kind: type[openai.APIStatusError], code: int, message: str = "failed"
) -> openai.APIStatusError:
    response = httpx2.Response(code, request=REQUEST)
    return kind(message, response=response, body=None)


NO_CREDIT = api_error(openai.APIStatusError, 402)
PROBLEMS = [
    (openai.APIConnectionError(request=REQUEST), "Network error"),
    (openai.APITimeoutError(request=REQUEST), "Network error"),
    (api_error(openai.AuthenticationError, 401), "Key rejected"),
    (api_error(openai.PermissionDeniedError, 403), "Access refused"),
    (NO_CREDIT, "No credit left"),
    (api_error(openai.RateLimitError, 429), "Usage limit reached"),
    (api_error(openai.NotFoundError, 404), "Model not available"),
    (
        api_error(openai.BadRequestError, 400, "x is not a valid model ID"),
        "Model not available",
    ),
    (api_error(openai.InternalServerError, 503), "Model service error"),
]


def agent_status(client: TestClient) -> dict:
    return client.get("/api/agent-status").json()


def claim_status(client: TestClient, claim_id: str = CLAIM) -> str:
    return client.get(f"/api/claims/{claim_id}").json()["status"]


@pytest.mark.parametrize(("error", "message"), PROBLEMS)
def test_connection_problem(client: TestClient, error: Exception, message: str):
    with pytest.raises(ModelUnavailable, match=message):
        main.run(CLAIM, "thread-1", failing(error))
    assert agent_status(client) == {"state": "cant_connect", "message": message}
    assert claim_status(client) == "waiting"


@pytest.mark.parametrize(("error", "message"), PROBLEMS)
def test_problem_stays_after_the_command_ends(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    message: str,
):
    monkeypatch.setattr(main, "model", lambda: failing(error))
    assert cli.main([CLAIM]) == 1
    assert agent_status(client) == {"state": "cant_connect", "message": message}


def test_successful_call_sets_connected(client: TestClient):
    with pytest.raises(ModelUnavailable):
        main.run(CLAIM, "thread-1", failing(NO_CREDIT))
    main.run(CLAIM, "thread-1", stub(decision_call("refer", 0)))
    assert agent_status(client) == {"state": "connected", "message": ""}


@pytest.mark.parametrize(
    "error",
    [
        api_error(openai.BadRequestError, 400, "This request is too long"),
        openai.APIError("stream failed", REQUEST, body=None),
        ValueError("unexpected reply"),
    ],
)
def test_other_error_leaves_the_status(client: TestClient, error: Exception):
    main.run("CLM-1002", "thread-1", stub(decision_call("refer", 0)))
    with pytest.raises(type(error)):
        main.run(CLAIM, "thread-1", failing(error))
    assert agent_status(client)["state"] == "connected"
    assert claim_status(client) == "waiting"


def test_failure_after_a_step_removes_it(client: TestClient):
    before = client.get(f"/api/claims/{CLAIM}").json()
    model = StubModel(messages=iter([tool_call("read_claim")]))
    with pytest.raises(RuntimeError):
        main.run(CLAIM, "thread-1", model)
    assert client.get(f"/api/claims/{CLAIM}").json() == before


def test_connection_problem_stops_the_queue(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr(main, "model", lambda: failing(NO_CREDIT))
    assert cli.main([]) == 1
    output = capsys.readouterr().out
    assert output.count("working") == 1
    assert "Can't connect: No credit left" in output
    assert agent_status(client)["message"] == "No credit left"
    assert agent_status(client)["state"] == "cant_connect"
    assert claim_status(client) == "waiting"


def test_other_error_moves_to_the_next_claim(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr(main, "model", lambda: failing(ValueError("bad reply")))
    assert cli.main([]) == 1
    output = capsys.readouterr().out
    assert output.count("working") == 25
    assert output.count("failed: bad reply") == 25
    assert agent_status(client)["state"] == "disconnected"
    assert claim_status(client, "CLM-1025") == "waiting"


def test_ctrl_c_releases_the_claim(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr(main, "model", lambda: failing(KeyboardInterrupt()))
    assert cli.main([]) == 130
    assert "back in the queue" in capsys.readouterr().out
    assert agent_status(client)["state"] == "disconnected"
    assert claim_status(client) == "waiting"


def test_missing_key(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert cli.main([CLAIM]) == 1
    assert "Can't connect: No API key" in capsys.readouterr().out
    assert agent_status(client) == {"state": "cant_connect", "message": "No API key"}
    assert claim_status(client) == "waiting"


@pytest.mark.parametrize("arguments", [[], [CLAIM]])
def test_backend_not_running(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    arguments: list[str],
):
    closed = "http://127.0.0.1:9"
    monkeypatch.setattr(main, "backend", lambda: httpx.Client(base_url=closed))
    monkeypatch.setattr(main, "model", lambda: failing(AssertionError("called")))
    assert cli.main(arguments) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == cli.BACKEND_DOWN
    assert len(lines) == 1 + len(arguments)


@pytest.fixture
def states_during_run(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    states: list[str] = []
    release = Backend.release_claim

    def recording_release(api: Backend, claim_id: str) -> None:
        states.append(agent_status(client)["state"])
        release(api, claim_id)

    monkeypatch.setattr(Backend, "release_claim", recording_release)
    return states


def test_connected_during_a_run_then_disconnected(
    client: TestClient, command: Command, states_during_run: list[str]
):
    command([CLAIM], [decision_call("refer", 0)])
    assert states_during_run == ["connected"]
    assert agent_status(client) == {"state": "disconnected", "message": ""}


def test_queue_disconnects_only_after_the_last_claim(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    states_during_run: list[str],
    requests_made: list[str],
):
    monkeypatch.setattr(main, "model", lambda: stub(decision_call("refer", 0)))
    assert cli.main([]) == 0
    assert states_during_run == ["connected"] * 25
    assert agent_status(client)["state"] == "disconnected"
    last_release = "POST /api/claims/CLM-1025/release"
    after_the_queue = requests_made[requests_made.index(last_release) + 1 :]
    assert after_the_queue.count("PUT /api/agent-status") == 1


def test_successful_run_clears_a_problem(client: TestClient, command: Command):
    with pytest.raises(ModelUnavailable):
        main.run(CLAIM, "thread-1", failing(NO_CREDIT))
    command([CLAIM], [decision_call("refer", 0)])
    assert agent_status(client) == {"state": "disconnected", "message": ""}
