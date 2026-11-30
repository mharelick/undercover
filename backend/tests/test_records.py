from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import reset
from backend.main import app
from backend.store import DATA_DIR, ClaimStore

LOADED_FILES = {
    "claims.json",
    "policies.json",
    "customers.json",
    "handlers.json",
    "company.json",
    "policy_wording.md",
}


def test_loader_reads_only_the_listed_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    opened: set[str] = set()
    read_text = Path.read_text

    def recording_read_text(path: Path, encoding: str | None = None) -> str:
        opened.add(path.relative_to(DATA_DIR).as_posix())
        return read_text(path, encoding=encoding)

    monkeypatch.setattr(Path, "read_text", recording_read_text)
    ClaimStore(tmp_path / "test.db").create()
    assert opened == LOADED_FILES


def test_create_keeps_existing_state(tmp_path: Path):
    store = ClaimStore(tmp_path / "test.db")
    store.create()
    store.create()
    assert len(store.list_claims()) == 25


def test_reset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    reset.reset()
    reset.reset()
    assert "25 claims waiting" in capsys.readouterr().out


def test_queue_is_in_claim_number_order(client: TestClient):
    claims = client.get("/api/claims").json()
    ids = [claim["claim_id"] for claim in claims]
    assert len(ids) == 25
    assert ids == sorted(ids)
    assert {claim["status"] for claim in claims} == {"waiting"}


def test_get_claim(client: TestClient):
    detail = client.get("/api/claims/CLM-1001").json()
    assert detail["claim"]["policy_id"] == "POL-2001"
    assert detail["status"] == "waiting"
    assert detail["decision"] is None
    assert detail["steps"] == []


@pytest.mark.parametrize(
    "path",
    [
        "/api/claims/CLM-9999",
        "/api/policies/POL-9999",
        "/api/customers/CUS-9999/claim-history",
    ],
)
def test_unknown_id(client: TestClient, path: str):
    assert client.get(path).status_code == 404


def test_policy(client: TestClient):
    assert client.get("/api/policies/POL-2001").json()["plan"] == "premium"


def test_claim_history_has_no_contact_details(client: TestClient):
    history = client.get("/api/customers/CUS-3001/claim-history").json()
    assert set(history) == {"name", "customer_since", "previous_claims"}
    assert history["previous_claims"][0]["claim_id"] == "CLM-0412"


def test_documents(client: TestClient):
    wording = client.get("/api/policy-wording").json()["text"]
    instructions = client.get("/api/instructions").json()["text"]
    assert "Policy Wording" in wording
    assert "UnderCover Agent" in instructions


def test_handlers(client: TestClient):
    handlers = client.get("/api/handlers").json()
    assert [handler["handler_id"] for handler in handlers] == [
        "HND-01",
        "HND-02",
        "HND-03",
    ]


def test_every_operation_is_described_and_has_no_optional_inputs():
    schema = app.openapi()
    for path in schema["paths"].values():
        for operation in path.values():
            assert operation["operationId"]
            assert "\n" not in operation["description"]
            assert all(item["required"] for item in operation.get("parameters", []))
            body = operation.get("requestBody")
            if body is None:
                continue
            assert body["required"]
            reference = body["content"]["application/json"]["schema"]["$ref"]
            model = schema["components"]["schemas"][reference.split("/")[-1]]
            assert set(model["required"]) == set(model["properties"])
