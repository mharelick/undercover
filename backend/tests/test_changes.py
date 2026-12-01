import asyncio
from collections.abc import Callable
from pathlib import Path

from fastapi import Request
from fastapi.testclient import TestClient

from backend.changes import change_notices, counter, data_version
from backend.main import watch_changes
from backend.store import ClaimStore

CLAIM = "/api/claims/CLM-1001"
DECISION = {
    "outcome": "approve",
    "payout": 2000,
    "explanation": "The wording covers this. The receipts support it.",
    "policy_section": 3,
}


def raised(request: Callable[[], object]) -> bool:
    before = counter.number
    request()
    return counter.number > before


def test_every_change_raises_the_number(client: TestClient):
    status = {"state": "connected", "message": ""}
    changes: list[Callable[[], object]] = [
        lambda: client.put("/api/agent-status", json=status),
        lambda: client.post(f"{CLAIM}/start"),
        lambda: client.post(f"{CLAIM}/release"),
        lambda: client.post(f"{CLAIM}/start"),
        lambda: client.post(f"{CLAIM}/steps", json={"label": "Read", "detail": ""}),
        lambda: client.post(f"{CLAIM}/decision", json=DECISION),
        lambda: client.post(f"{CLAIM}/sign-off", json={"handler_id": "HND-01"}),
        lambda: client.post("/api/claims/CLM-1002/start"),
        lambda: client.post(
            "/api/claims/CLM-1002/decision", json=DECISION | {"payout": 10}
        ),
        lambda: client.post("/api/claims/CLM-1002/payment", json={"amount": 10}),
    ]
    assert [raised(change) for change in changes] == [True] * len(changes)


def test_reading_and_refusals_do_not_raise_the_number(client: TestClient):
    client.post(f"{CLAIM}/start")
    client.post(f"{CLAIM}/decision", json=DECISION)
    problem = {"state": "cant_connect", "message": "No credit left"}
    client.put("/api/agent-status", json=problem)
    idle = {"state": "disconnected", "message": ""}
    requests: list[Callable[[], object]] = [
        lambda: client.get("/api/claims"),
        lambda: client.get(CLAIM),
        lambda: client.get("/api/agent-status"),
        lambda: client.post(f"{CLAIM}/start"),
        lambda: client.post(f"{CLAIM}/payment", json={"amount": 2000}),
        lambda: client.post(f"{CLAIM}/release"),
        lambda: client.put("/api/agent-status", json=idle),
    ]
    assert [raised(request) for request in requests] == [False] * len(requests)


def test_stream_sends_a_notice_after_a_change(tmp_path: Path):
    store = ClaimStore(tmp_path / "test.db")
    store.create()
    reader_gone = False

    async def gone() -> bool:
        return reader_gone

    async def read_notices() -> None:
        nonlocal reader_gone
        notices = change_notices(store.path, gone)
        first = await anext(notices)
        store.start_claim("CLM-1001")
        second = await asyncio.wait_for(anext(notices), timeout=1)
        assert first.startswith("data: ")
        assert second == f'data: {{"change": {counter.number}}}\n\n'
        assert second != first
        reader_gone = True
        assert [notice async for notice in notices] == []

    asyncio.run(read_notices())


def test_a_reset_changes_the_version(tmp_path: Path):
    path = tmp_path / "test.db"
    assert data_version(path).file_modified == 0
    ClaimStore(path).create()
    assert data_version(path).file_modified > 0


def test_stream_operation(client: TestClient):
    async def disconnected() -> dict[str, str]:
        return {"type": "http.disconnect"}

    request = Request({"type": "http"}, disconnected)
    response = asyncio.run(watch_changes(request))
    assert response.media_type == "text/event-stream"
