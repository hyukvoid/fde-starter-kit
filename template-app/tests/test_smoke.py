import json

import pytest
from fastapi.testclient import TestClient

from app import guard, main, pipeline

client = TestClient(main.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index():
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_run_accepts_valid_input():
    response = client.post("/api/run", json={"text": "  샘플 입력  "})
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "success"
    assert "샘플 입력" in result["answer"]
    assert result["evidence"] == [{"source": "요청 입력", "excerpt": "샘플 입력"}]
    assert result["latency_ms"] >= 0
    assert result["warning"] is None


@pytest.mark.parametrize("payload", [{"text": ""}, {"text": "  "}, {"text": 123}, {}])
def test_run_rejects_invalid_input(payload):
    response = client.post("/api/run", json=payload)
    assert response.status_code == 422


def test_run_hides_internal_error(monkeypatch):
    def fail(_request, _request_id):
        raise RuntimeError("internal diagnostic")

    monkeypatch.setattr(main, "run_pipeline", fail)
    response = TestClient(main.app, raise_server_exceptions=False).post(
        "/api/run", json={"text": "샘플"}
    )
    assert response.status_code == 500
    assert response.json() == {
        "detail": "서버 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
    }


def test_masks_pii(monkeypatch, capsys):
    monkeypatch.setenv("APP_MODE", "mock")
    values = ["010-1234-5678", "demo@example.invalid", "sk-demoOnly123456", "000101-3456789"]
    response = client.post("/api/run", json={"text": " ".join(values)})
    result = response.json()
    assert response.status_code == 200
    assert set(result["meta"]["pii_masked"]) == {"phone", "email", "api_key", "rrn"}
    stdout = capsys.readouterr().out
    record = json.loads(stdout)
    assert record["request_id"] == result["meta"]["request_id"]
    assert all(value not in response.text and value not in stdout for value in values)


def test_mock_mode_uses_cache_and_fresh_request_ids(monkeypatch):
    monkeypatch.setenv("APP_MODE", "mock")

    def fail(_evidence):
        pytest.fail("mock mode must bypass the live generator")

    monkeypatch.setattr(pipeline, "_generate_live", fail)
    payload = {"text": "mock cache sample"}
    first = client.post("/api/run", json=payload)
    second = client.post("/api/run", json=payload)
    assert first.status_code == second.status_code == 200
    meta = second.json()["meta"]
    assert meta["request_id"] == second.headers["X-Request-ID"] != first.headers["X-Request-ID"]
    assert meta["mode"] == "mock"
    assert meta["retrieval_ms"] >= 0 and meta["llm_ms"] >= 0
    assert meta["total_ms"] == second.json()["latency_ms"]
    assert meta["input_tokens"] is None and meta["estimated_cost_usd"] is None
    assert first.json()["answer"] == second.json()["answer"]
    assert pipeline._generate_cached.cache_info().hits >= 1


def test_live_retries_then_falls_back(monkeypatch):
    monkeypatch.setenv("APP_MODE", "live")
    attempts = []
    delays = []

    def fail(evidence):
        attempts.append(evidence)
        raise TimeoutError

    monkeypatch.setattr(pipeline, "_generate_live", fail)
    monkeypatch.setattr(pipeline, "sleep", delays.append)
    response = client.post("/api/run", json={"text": "retry sample"})
    assert response.status_code == 200
    result = response.json()
    assert result["meta"]["mode"] == "fallback"
    assert result["status"] == "warning" and result["warning"] and not result["answer"]
    assert len(attempts) == 3
    assert delays == [0.05, 0.1]


def test_payload_size_boundary_and_stream_limit():
    guard.validate_payload_size(guard.MAX_BYTES)
    with pytest.raises(ValueError):
        guard.validate_payload_size(guard.MAX_BYTES + 1)
    response = client.post(
        "/api/run",
        content=iter([b"a" * guard.MAX_BYTES, b"b"]),
    )
    assert response.status_code == 413
    assert response.headers["X-Request-ID"]


def test_insufficient_evidence_returns_warning():
    response = client.post("/api/run", json={"text": "[근거 없음]"})
    result = response.json()
    assert response.status_code == 200
    assert result["status"] == "warning" and result["warning"]
    assert result["answer"] == "" and result["evidence"] == []
