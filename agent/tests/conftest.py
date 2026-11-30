from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from agent import __main__ as cli
from agent import main
from agent.tests.stubs import Command, CommandResult, stub
from backend.main import app


@pytest.fixture
def requests_made() -> list[str]:
    return []


@pytest.fixture
def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, requests_made: list[str]
) -> Iterator[TestClient]:
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))

    def agent_backend() -> TestClient:
        agent_client = TestClient(app)
        agent_client.event_hooks = {
            "request": [
                lambda request: requests_made.append(
                    f"{request.method} {request.url.path}"
                )
            ]
        }
        return agent_client

    monkeypatch.setattr(main, "backend", agent_backend)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def command(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Command:
    def run_command(arguments: list[str], replies: list[AIMessage]) -> CommandResult:
        monkeypatch.setattr(main, "model", lambda: stub(*replies))
        exit_code = cli.main(arguments)
        return CommandResult(exit_code, capsys.readouterr().out)

    return run_command
