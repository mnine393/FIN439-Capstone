"""Offline application programming interface checks for the valuation endpoints."""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import server


def _result(ticker: str, status: str = "ok") -> dict:
    """Provide a small realistic valuation record so endpoint tests remain independent of source files."""
    return {"status": status, "ticker": ticker, "review_required": True,
            "review_reasons": ["check source"], "warnings": ["terminal value is high"]}


def test_one_ticker_uses_normalized_symbol_and_preserves_review_fields(monkeypatch):
    """One valuation keeps review evidence because investors need it to judge model reliability."""
    seen = []

    def fake_value(ticker, as_of, overrides):
        seen.append((ticker, as_of, overrides))
        return _result(ticker)

    monkeypatch.setattr(server.dcf, "value_company", fake_value)
    response = TestClient(server.app).post("/api/valuation", json={"ticker": " imag ",
                                                                      "as_of": "2026-09-24"})
    body = response.json()
    assert response.status_code == 200
    assert seen == [("IMAG", date(2026, 9, 24), None)]
    assert body["review_required"] is True
    assert body["review_reasons"] == ["check source"]
    assert body["warnings"] == ["terminal value is high"]


def test_batch_keeps_ok_not_suitable_and_data_unavailable_together(monkeypatch):
    """Independent batch records let an investor review usable and unavailable companies together."""
    outcomes = {"GOOD": _result("GOOD"), "FUND": _result("FUND", "not_suitable"),
                "MISS": _result("MISS", "data_unavailable")}
    monkeypatch.setattr(server, "_one_valuation", lambda ticker, as_of: outcomes[ticker])
    response = TestClient(server.app).post("/api/valuations", json={"tickers": list(outcomes),
                                                                        "as_of": "2026-09-24"})
    assert response.status_code == 200
    assert [item["status"] for item in response.json()["valuations"]] == [
        "ok", "not_suitable", "data_unavailable"]


def test_batch_normalizes_and_handles_duplicates_once_in_first_seen_order(monkeypatch):
    """Repeated symbols must not run the same valuation twice because each valuation is expensive."""
    seen = []

    def fake_one(ticker, as_of):
        seen.append(ticker)
        return _result(ticker)

    monkeypatch.setattr(server, "_one_valuation", fake_one)
    response = TestClient(server.app).post("/api/valuations", json={"tickers": ["one", "ONE", "two"]})
    assert response.status_code == 200
    assert seen == ["ONE", "TWO"]
    assert [item["ticker"] for item in response.json()["valuations"]] == ["ONE", "TWO"]


def test_batch_rejects_sixteen_tickers_before_any_model_call():
    """A bounded request protects the service from more simultaneous valuation work than it supports."""
    response = TestClient(server.app).post("/api/valuations", json={"tickers": ["ONE"] * 16})
    assert response.status_code == 422


def test_future_as_of_and_bad_ticker_are_request_errors():
    """Future evidence and malformed symbols cannot support a point-in-time company valuation."""
    client = TestClient(server.app)
    future = (date.today() + timedelta(days=1)).isoformat()
    assert client.post("/api/valuation", json={"ticker": "GOOD", "as_of": future}).status_code == 422
    assert client.post("/api/valuation", json={"ticker": "bad ticker"}).status_code == 422


def test_bad_overrides_are_request_errors(monkeypatch):
    """An unknown assumption override is rejected because it could hide a valuation-model input mistake."""
    def bad_override(ticker, as_of, overrides):
        raise ValueError("unknown override names: made_up")

    monkeypatch.setattr(server.dcf, "value_company", bad_override)
    response = TestClient(server.app).post("/api/valuation", json={"ticker": "GOOD",
                                                                      "overrides": {"made_up": .1}})
    assert response.status_code == 422


def test_response_is_json_safe(monkeypatch):
    """Non-finite model outputs must become null because JSON cannot represent them consistently."""
    result = _result("GOOD")
    result["value"] = float("nan")
    result["other_value"] = float("inf")
    monkeypatch.setattr(server.dcf, "value_company", lambda ticker, as_of, overrides: result)
    body = TestClient(server.app).post("/api/valuation", json={"ticker": "GOOD"}).json()
    assert body["value"] is None
    assert body["other_value"] is None


def test_code_error_is_not_hidden_as_a_valuation_status(monkeypatch):
    """A programming error must surface rather than be reported as unavailable market data."""
    def broken_model(ticker, as_of, overrides):
        raise RuntimeError("programming error")

    monkeypatch.setattr(server.dcf, "value_company", broken_model)
    with pytest.raises(RuntimeError, match="programming error"):
        TestClient(server.app).post("/api/valuation", json={"ticker": "GOOD"})
