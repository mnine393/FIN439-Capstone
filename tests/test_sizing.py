"""Offline checks for Miles's rule-based stock-sizing step."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

import server
import sizing


AS_OF = date(2026, 9, 24)


def _valuation(ticker="GOOD", *, status="ok", price=80.0, base=100.0, review_required=False):
    """Create a valuation fixture with a clear discount so policy tests isolate one gate."""
    return {"ticker": ticker, "status": status,
            "price": {"value": price, "date": AS_OF.isoformat(), "as_of": AS_OF.isoformat()},
            "scenarios": {"base": {"value_per_share": base}}, "review_required": review_required}


def _review(ticker="GOOD"):
    """Create the complete human record required to release a filing-input review gate."""
    return {"ticker": ticker, "input_reviewed": "filing_inputs", "decision": "reviewed",
            "reason": "Checked against the filing.", "date": AS_OF.isoformat(), "reviewer": "Miles"}


def test_each_valuation_and_discount_gate_has_a_visible_zero_weight_reason():
    """A company must show why it cannot use capital rather than silently disappearing."""
    cases = [
        ("not_suitable", _valuation(status="not_suitable"), "valuation status is not_suitable"),
        ("data_unavailable", _valuation(status="data_unavailable"), "valuation status is data_unavailable"),
        ("invalid", _valuation(status="invalid"), "valuation status is invalid"),
        ("no_base", _valuation(base=None), "no valid base value per share"),
        ("above_discount", _valuation(price=80.0001), "price does not meet the 20% discount rule"),
    ]
    for _, valuation, reason in cases:
        item = sizing.stock_assessment("GOOD", valuation, [_review()], {"GOOD": "good_news"})
        assert item["limit"] == 0
        assert reason in item["reasons_below_5_percent"]
    exact = sizing.stock_assessment("GOOD", _valuation(), [_review()], {"GOOD": "good_news"})
    assert exact["passes_discount_rule"] is True
    assert exact["limit"] == sizing.RULES["maximum_single_stock"]["value"]
    assert exact["price_date"] == AS_OF.isoformat()


def test_review_gate_requires_a_complete_human_entry():
    """Review-required filing inputs stay excluded until Miles records a review."""
    valuation = _valuation(review_required=True)
    waiting = sizing.stock_assessment("GOOD", valuation, [], {"GOOD": "good_news"})
    released = sizing.stock_assessment("GOOD", valuation, [_review()], {"GOOD": "good_news"})
    assert waiting["limit"] == 0
    assert "waiting for Miles's review of the filing inputs" in waiting["reasons_below_5_percent"]
    assert released["review_status"] == "reviewed"
    assert released["limit"] == sizing.RULES["maximum_single_stock"]["value"]


def test_each_ai_status_applies_its_documented_limit():
    """The filing-check gate never raises a position above the normal diversification limit."""
    normal = sizing.RULES["maximum_single_stock"]["value"]
    half = normal * sizing.RULES["half_limit"]["value"]
    expected = {"not_run": 0, "failed": 0, "miles_confirmed_serious": 0,
                "problem_found_quote_verified": half, "no_problem": 0, "nothing_found": 0,
                "good_news": normal, "miles_says_ai_wrong": normal}
    for status, limit in expected.items():
        check = {"status": status, "reason": "Miles documented the correction."}
        item = sizing.stock_assessment("GOOD", _valuation(), [_review()], {"GOOD": check})
        assert item["limit"] == limit
    missing_reason = sizing.stock_assessment("GOOD", _valuation(), [_review()],
                                             {"GOOD": "miles_says_ai_wrong"})
    assert missing_reason["limit"] == 0


def test_ranking_keeps_four_deepest_discounts_then_ticker():
    """Ranking is a stated discount rule, so it must not change with an optimizer's preference."""
    assessments = [
        {"ticker": "ZZZ", "limit": .05, "price_value_ratio": .30},
        {"ticker": "BBB", "limit": .05, "price_value_ratio": .10},
        {"ticker": "AAA", "limit": .05, "price_value_ratio": .10},
        {"ticker": "CCC", "limit": .05, "price_value_ratio": .20},
        {"ticker": "DDD", "limit": .05, "price_value_ratio": .40},
    ]
    assert [item["ticker"] for item in sizing.rank_eligible(assessments)] == ["AAA", "BBB", "CCC", "ZZZ"]


def test_cap_scales_stock_weights_and_funds_only_with_vt_sales():
    """Proportional scaling preserves the chosen discount order while leaving defensive funds unchanged."""
    chosen = [{"ticker": "A", "limit": .10}, {"ticker": "B", "limit": .05},
              {"ticker": "C", "limit": .05}, {"ticker": "D", "limit": .05}]
    proposed = sizing.proposed_allocation(chosen)
    assert sum(proposed[ticker] for ticker in ("A", "B", "C", "D")) == .20
    assert proposed["A"] == .10 * .20 / .25
    assert proposed["B"] == .05 * .20 / .25
    stock_total = sum(proposed[ticker] for ticker in ("A", "B", "C", "D"))
    assert sizing.current_allocation()["VT"] - proposed["VT"] == stock_total
    assert proposed["SGOV"] == sizing.current_allocation()["SGOV"]
    assert proposed["IEF"] == sizing.current_allocation()["IEF"]
    assert proposed["USIG"] == sizing.current_allocation()["USIG"]
    checks = sizing.portfolio_rule_checks(proposed)
    assert next(check for check in checks if check["rule"] == "weights sum to 100%")["pass"]


def _compare_result(current, proposed, funds, returns, **kwargs):
    """Provide tiny engine-shaped results to keep suggestion policy tests offline and deterministic."""
    weights = {fund.ticker: 1 / len(funds) for fund in funds}
    detail = {"history": {"annual_return": .06, "volatility": .12}, "weights": weights}
    return {"details": {"a": dict(detail), "b": dict(detail)}, "arguments": kwargs}


def _returns(funds, decision_date):
    """Supply a test seam for the common market-history load without a network request."""
    return object(), []


def _crisis(funds, decision_date):
    """Supply a test seam for crisis history because the comparison fake does not read it."""
    return object()


def _forecast(weights, returns, funds, **kwargs):
    """Return an engine-shaped forecast so date-forwarding tests stay offline."""
    months = kwargs["months"]
    return {"percentiles": {str(months): {"p10": 90_000_000}}, "chance_of_goal": .7}


def test_add_nothing_still_has_current_figures(monkeypatch):
    """The current mix remains reviewable when the unbuilt filing check excludes every stock."""
    monkeypatch.setattr(sizing, "_backtest", lambda current, proposed: {"current": {"ending_value": 1}})
    result = sizing.suggest(["GOOD"], AS_OF, lambda ticker, as_of: _valuation(ticker),
                            reviews=[], compare_function=_compare_result,
                            returns_function=_returns, crisis_function=_crisis,
                            forecast_function=_forecast)
    assert result["action"] == "add nothing"
    assert result["proposed_allocation"] == result["current_allocation"]
    assert result["comparison"]["result"]["details"]["a"]["history"]["annual_return"] == .06
    assert result["comparison"]["result"]["details"]["a"]["history"]["volatility"] == .12
    assert result["statement"] == sizing.ADVICE_STATEMENT


def test_rule_break_forces_add_nothing_and_names_the_rule(monkeypatch):
    """A policy failure must cancel an otherwise eligible purchase before any portfolio comparison."""
    monkeypatch.setattr(sizing, "_backtest", lambda current, proposed: {})
    monkeypatch.setattr(sizing, "portfolio_rule_checks", lambda weights: [
        {"rule": "VT stays within 40% to 60%", "pass": False}])
    result = sizing.suggest(["GOOD"], AS_OF, lambda ticker, as_of: _valuation(ticker), reviews=[_review()],
                            ai_checks={"GOOD": "good_news"}, compare_function=_compare_result,
                            returns_function=_returns, crisis_function=_crisis,
                            forecast_function=_forecast)
    assert result["action"] == "add nothing"
    assert result["add_nothing_reason"] == "Rule failure: VT stays within 40% to 60%"


def test_tesla_uses_project_one_primary_fcfe_value():
    """Tesla's Project 1 FCFE base value controls its discount gate rather than the basic DCF value."""
    valuation = {"status": "ok", "compass_basic_dcf": {
                 "price": {"value": 80.0, "as_of": AS_OF.isoformat()}},
                 "primary": {"base_fcfe_value_per_share": 100.0},
                 "scenarios": {"base": {"value_per_share": 10.0}}}
    item = sizing.stock_assessment("TSLA", valuation, [_review("TSLA")], {"TSLA": "good_news"})
    assert item["base_value"] == 100.0
    assert item["passes_discount_rule"] is True


def test_tesla_uses_compass_price_and_shows_its_project_one_valuation_date():
    """Tesla needs a current plain close because Project 1's fixed date does not supply a discount price."""
    valuation = {"status": "ok", "compass_price": {"value": 75.0, "date": "2026-09-30"},
                 "primary": {"base_fcfe_value_per_share": 100.0, "valuation_date": "2026-09-24"}}
    item = sizing.stock_assessment("TSLA", valuation, [_review("TSLA")], {"TSLA": "good_news"})
    assert item["price"] == 75.0
    assert item["price_date"] == "2026-09-30"
    assert item["valuation_date"] == "2026-09-24"
    assert item["passes_discount_rule"] is True
    assert item["reasons_below_5_percent"] == []


def test_missing_price_has_no_extra_discount_failure_reason():
    """An absent quote blocks investment without pretending that an unavailable price failed valuation."""
    valuation = _valuation(price=None)
    item = sizing.stock_assessment("GOOD", valuation, [_review()], {"GOOD": "good_news"})
    assert item["price_date"] == AS_OF.isoformat()
    assert item["reasons_below_5_percent"] == ["no valid price"]


def test_same_mix_backtest_keeps_the_suggested_portfolio_label(monkeypatch):
    """An unchanged proposed mix still needs its own label so the reader knows it is the suggestion."""
    summary = pd.DataFrame([{"portfolio": "Current portfolio", "ending_dollar_value": 101,
                             "worst_peak_to_trough_drop": -.10}])
    monkeypatch.setattr(sizing, "load_monthly_returns", lambda: (object(), None))
    monkeypatch.setattr(sizing, "run_backtest", lambda returns, **kwargs: {"summary": summary})
    result = sizing._backtest(sizing.current_allocation(), sizing.current_allocation())
    assert result["current"]["portfolio"] == "Current portfolio"
    assert result["proposed"]["portfolio"] == "Suggested portfolio"
    assert result["proposed"]["same_as_current"] is True


def test_comparison_passes_the_same_date_and_as_of_to_both_portfolios():
    """Identical dates prevent a proposed mix from receiving information unavailable to the current mix."""
    seen = {}

    def compare(current, proposed, funds, returns, **kwargs):
        seen["as_of"] = kwargs["as_of"]
        seen["horizon"] = kwargs["horizon_years"]
        return _compare_result(current, proposed, funds, returns, **kwargs)

    result = sizing.comparison(sizing.current_allocation(), sizing.current_allocation(), AS_OF,
                               compare, _returns, _crisis, _forecast)
    assert result["as_of"] == AS_OF.isoformat()
    assert seen["as_of"] == AS_OF
    assert seen["horizon"] == sizing.RULES["horizon_years"]["value"]


def test_endpoint_validates_and_uses_the_valuation_function_with_json_safe_output(monkeypatch):
    """The endpoint shares valuation work with the batch route and never emits unsafe JSON values."""
    seen = []

    def value(ticker, as_of, overrides=None):
        seen.append((ticker, as_of, overrides))
        return _valuation(ticker)

    def suggestion(tickers, as_of, valuation_function):
        valuation_function(tickers[0], as_of)
        return {"number": np.float64(np.nan)}

    monkeypatch.setattr(server, "_one_valuation", value)
    monkeypatch.setattr(sizing, "suggest", suggestion)
    client = TestClient(server.app)
    response = client.post("/api/suggestion", json={"tickers": [" good "], "as_of": AS_OF.isoformat()})
    assert response.status_code == 200
    assert seen == [("GOOD", AS_OF, None)]
    assert response.json()["number"] is None
    future = (date.today() + timedelta(days=1)).isoformat()
    assert client.post("/api/suggestion", json={"tickers": ["GOOD"], "as_of": future}).status_code == 422
    assert client.post("/api/suggestion", json={"tickers": ["bad ticker"]}).status_code == 422
