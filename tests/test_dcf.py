"""Offline arithmetic and end-to-end checks for the imaginary-company DCF."""
from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

import dcf
import dcf_data
import forecast
import dcf_fixtures as fixtures


def _inputs():
    """Provide simple inputs for independently calculated forecast-timing checks."""
    return {"fiscal_year_end": "2025-12-31", "revenue": {"value": 100_000_000}, "debt": 0,
            "cash": 0, "noncontrolling_interest": 0, "split_adjusted_shares": 10_000_000}


def _assumptions():
    """Provide zero-growth assumptions whose free cash flow is exactly ten million dollars yearly."""
    return {"starting_growth": 0, "terminal_growth": 0, "margin": .10, "tax_rate": 0,
            "sales_to_capital": 2, "wacc": .10, "terminal_return_on_capital": .10}


def test_zero_growth_no_reinvestment_matches_terminal_perpetuity():
    """Each full-year midpoint starts after all elapsed earlier forecast days, not from as_of anew."""
    as_of = date(2025, 12, 31)
    terminal = 100 / 1.1 ** ((date(2035, 12, 31) - as_of).days / 365.25)
    flows = 0
    for year in range(1, 11):
        start = date(2025 + year - 1, 12, 31)
        end = date(2025 + year, 12, 31)
        midpoint = (start - as_of).days + (end - start).days / 2
        flows += 10 / 1.1 ** (midpoint / 365.25)
    expected = (terminal + flows) / 10
    assert expected == pytest.approx(10.300665417599607, abs=1e-9)
    assert dcf._value(_inputs(), _assumptions(), as_of)["value_per_share"] == pytest.approx(expected, abs=1e-9)


def test_partial_first_year_uses_odd_remaining_days_and_full_manual_value():
    """The odd 183 remaining days prorate FCFF and put later cash flows at their full midpoints."""
    as_of = date(2026, 7, 1)
    result = dcf._value(_inputs(), _assumptions(), as_of)
    first_end = date(2026, 12, 31)
    first_days = (first_end - as_of).days
    first_fraction = first_days / 365
    first_period = first_days / 2 / 365.25
    second_period = (first_end - as_of).days / 365.25 + 365 / 2 / 365.25
    terminal = 100 / 1.1 ** ((date(2035, 12, 31) - as_of).days / 365.25)
    flow_values = 10 * first_fraction / 1.1 ** first_period
    for year in range(2, 11):
        start = date(2025 + year - 1, 12, 31)
        end = date(2025 + year, 12, 31)
        period = ((start - as_of).days + (end - start).days / 2) / 365.25
        flow_values += 10 / 1.1 ** period
    assert first_days == 183
    assert result["cash_flows"][0]["fcff_millions"] == pytest.approx(10 * first_fraction, abs=1e-12)
    assert result["cash_flows"][1]["discount_period_years"] == pytest.approx(second_period, abs=1e-12)
    assert result["value_per_share"] == pytest.approx((terminal + flow_values) / 10, abs=1e-12)


def test_terminal_reinvestment_is_growth_divided_by_return_on_capital():
    """Terminal growth consumes capital instead of appearing as free cash flow without investment."""
    assumptions = {**_assumptions(), "starting_growth": .02, "terminal_growth": .02, "tax_rate": .20}
    assert dcf._value(_inputs(), assumptions, date(2025, 12, 31))["terminal_reinvestment_rate"] == pytest.approx(.20)


def test_invalid_terminal_spread_is_not_silently_changed():
    """An invalid terminal spread is disclosed rather than changed by hidden model logic."""
    assumptions = {"starting_growth": .05, "margin": .10, "tax_rate": .2, "sales_to_capital": 2,
                   "wacc": .04, "terminal_growth": .025}
    assert "invalid" in dcf._scenario("base", assumptions, .05)


def test_sensitivity_grid_marks_an_invalid_terminal_spread():
    """The sensitivity table must expose a too-small spread because it makes terminal value unstable."""
    value = dcf._grid_value(_inputs(), _assumptions(), date(2025, 12, 31), .04, .03)
    assert value == "invalid"


def test_market_implied_growth_finds_and_rechecks_a_price_match(monkeypatch):
    """A market-implied growth output must be a revalued price match, not an interpolated display."""
    def fake_value(inputs, assumptions, as_of):
        return {"value_per_share": 100 + 100 * assumptions["starting_growth"]}

    monkeypatch.setattr(dcf, "_value", fake_value)
    implied = dcf._market_implied_starting_growth(_inputs(), _assumptions(), 110, date(2025, 12, 31))
    assert implied == pytest.approx(.10, abs=1e-10)


def test_market_implied_growth_names_a_missing_crossing(monkeypatch):
    """A price outside tested values stays unavailable because extrapolation implies false precision."""
    monkeypatch.setattr(dcf, "_value", lambda inputs, assumptions, as_of: {"value_per_share": 100})
    implied = dcf._market_implied_starting_growth(_inputs(), _assumptions(), 200, date(2025, 12, 31))
    assert implied == "not found in the tested range"


def _patch_company(monkeypatch, facts=None, submissions=None, months=36):
    """Replace all external inputs with strict imaginary-company fakes for end-to-end DCF tests."""
    facts = facts or fixtures.imaginary_facts()
    submissions = submissions or fixtures.submissions()
    returns = fixtures.monthly_returns(months)

    def fake_cik(symbol):
        assert symbol in {"IMAG", "GOOG", "BRK-A"}
        return "0000000001"

    def fake_sec(cik, kind, as_of):
        assert cik == "0000000001"
        assert kind in {"facts", "submissions"}
        return facts if kind == "facts" else submissions

    def fake_price(symbol, as_of):
        assert symbol in {"IMAG", "GOOG", "VT"}
        return fixtures.price_payload()

    def fake_returns(symbol, as_of):
        assert symbol in {"IMAG", "GOOG", "VT"}
        return returns if symbol == "VT" else {key: value * 1.4 for key, value in returns.items()}

    def fake_fred(name):
        assert name in {"GS10", "BAA"}
        return pd.Series([4.0 if name == "GS10" else 5.0], index=[pd.Timestamp("2026-06-30")])

    monkeypatch.setattr(dcf.screens, "_cik_for_ticker", fake_cik)
    monkeypatch.setattr(dcf_data, "sec_file", fake_sec)
    monkeypatch.setattr(dcf_data, "price_file", fake_price)
    monkeypatch.setattr(dcf_data, "monthly_total_returns", fake_returns)
    monkeypatch.setattr(forecast, "fetch_fred_series", fake_fred)


def _manual_imaginary_base_value(halfway=True):
    """Calculate the imaginary base DCF independently so the integration assertion has no model call."""
    as_of = fixtures.as_of()
    beta = .67 * 1.4 + .33
    wacc = (150 * (.04 + beta * .045) + 50 * .05 * .8) / 200
    prior = 133.1
    sales_to_capital = 133.1 / 125
    # Current return on capital: 15% margin, 20% tax, sales to capital; halfway to WACC after year 10.
    terminal_roc = (.15 * .8 * sales_to_capital + wacc) / 2 if halfway else wacc
    present = 0
    for year in range(1, 11):
        growth = .10 if year <= 5 else .10 + (.025 - .10) * (year - 5) / 5
        current = prior * (1 + growth)
        fcff = current * .15 * .8 - (current - prior) / sales_to_capital
        start = date(2025 + year - 1, 12, 31)
        end = date(2025 + year, 12, 31)
        remaining = max(start, as_of)
        days = max(0, (end - remaining).days)
        fraction = days / (end - start).days
        period = ((remaining - as_of).days + days / 2) / 365.25
        present += fcff * fraction / (1 + wacc) ** period
        prior = current
    terminal_reinvestment = .025 / terminal_roc
    terminal_fcff = prior * 1.025 * .15 * .8 * (1 - terminal_reinvestment)
    terminal = terminal_fcff / (wacc - .025)
    present += terminal / (1 + wacc) ** ((date(2035, 12, 31) - as_of).days / 365.25)
    return (present - 50 - 5 + 30) / 10


def test_value_company_end_to_end_matches_manual_base_value(monkeypatch):
    """The complete imaginary-company DCF uses nonunit beta, debt, cash, investments, and NCI."""
    _patch_company(monkeypatch)
    result = dcf.value_company("imag", fixtures.as_of())
    assert result["status"] == "ok"
    assert result["review_required"] is False
    base = result["scenarios"]["base"]
    assert base["assumptions"]["beta"] != 1.0
    assert base["bridge"]["debt_millions"] == 50
    assert base["bridge"]["cash_millions"] == 30
    assert base["bridge"]["noncontrolling_interest_millions"] == 5
    assert base["value_per_share"] == pytest.approx(_manual_imaginary_base_value(), abs=1e-9)


def test_value_company_returns_restored_sensitivity_and_price_outputs(monkeypatch):
    """A DCF result must retain its scenario price checks and terminal-assumption sensitivity evidence."""
    _patch_company(monkeypatch)
    result = dcf.value_company("IMAG", fixtures.as_of())
    assert set(result["price_relative_to_value"]) == {"low", "base", "high"}
    assert result["value_range"] == {
        "low": result["scenarios"]["low"]["value_per_share"],
        "high": result["scenarios"]["high"]["value_per_share"],
    }
    table = result["wacc_terminal_growth_table"]
    assert table["wacc_values"] == [.07, .08, .09, .10, .11]
    assert table["terminal_growth_values"] == [.015, .02, .025, .03]
    assert table["terminal_return_on_capital_rule"] == dcf.TERMINAL_RETURN_RULE
    assert len(table["cells"]) == 20
    assert result["terminal_return_on_capital_rule"] == dcf.TERMINAL_RETURN_RULE


def test_halfway_rule_and_earlier_rule_are_both_reported(monkeypatch):
    """Miles's halfway rule is the main value; the earlier equal-to-WACC value is still reported."""
    _patch_company(monkeypatch)
    result = dcf.value_company("IMAG", fixtures.as_of())
    base = result["scenarios"]["base"]["assumptions"]
    current = .15 * .8 * (133.1 / 125)
    assert result["current_return_on_capital"] == pytest.approx(current, abs=1e-12)
    assert base["terminal_return_on_capital"] == pytest.approx((current + base["wacc"]) / 2, abs=1e-12)
    earlier = result["earlier_rule"]
    assert earlier["terminal_return_on_capital_rule"] == "equal to WACC"
    assert earlier["value_per_share"]["base"] == pytest.approx(_manual_imaginary_base_value(halfway=False), abs=1e-9)
    # The company earns more than its cost of capital, so a lasting edge must raise the value.
    assert result["scenarios"]["base"]["value_per_share"] > earlier["value_per_share"]["base"]


def test_halfway_rule_is_kept_within_its_limits():
    low, high = dcf.LIMITS["terminal_return_on_capital"]
    very_profitable = {"margin": .60, "tax_rate": .15, "sales_to_capital": 20}
    assert dcf.terminal_return_on_capital(very_profitable, .10) == high
    losing = {"margin": .01, "tax_rate": .30, "sales_to_capital": .1}
    assert dcf.terminal_return_on_capital(losing, .04) == pytest.approx(max(low, (.01 * .7 * .1 + .04) / 2))


def test_value_company_blocks_complete_range_and_implied_growth_for_invalid_scenarios(monkeypatch):
    """An invalid scenario prevents a complete valuation range because its omitted outcome matters."""
    _patch_company(monkeypatch)
    result = dcf.value_company("IMAG", fixtures.as_of(), {"wacc": .04})
    expected = "not available because one or more scenarios are invalid"
    assert result["value_range"] == expected
    assert result["market_implied_starting_growth"] == expected


def test_value_company_passes_review_reason_to_result(monkeypatch):
    """A checked debt disagreement remains visible to the user-facing valuation result."""
    facts = fixtures.imaginary_facts()
    facts["facts"]["us-gaap"]["DebtCurrent"] = {"units": {"USD": [fixtures.fact(60_000_000, "2025-12-31")]}}
    _patch_company(monkeypatch, facts=facts)
    result = dcf.value_company("IMAG", fixtures.as_of())
    assert result["status"] == "ok"
    assert result["review_required"] is True
    assert any("debt rules differ" in reason for reason in result["review_reasons"])


def test_value_company_accepts_rule_c_operating_income_with_required_review(monkeypatch):
    """A cost-rule company remains valueable with an explicit review flag."""
    _patch_company(monkeypatch, facts=fixtures.rule_c_facts())
    result = dcf.value_company("IMAG", fixtures.as_of())
    assert result["status"] == "ok"
    assert result["review_required"] is True
    assert any(
        "operating income was derived as revenue minus" in reason
        for reason in result["review_reasons"]
    )


def test_value_company_short_debt_changes_equity_value_by_exact_amount(monkeypatch):
    """Changing selected short debt changes equity value per share dollar-for-dollar under fixed WACC."""
    _patch_company(monkeypatch, facts=fixtures.imaginary_facts(short_debt=0, investments=20_000_000))
    overrides = {"wacc": .10, "sales_to_capital": 1}
    first = dcf.value_company("IMAG", fixtures.as_of(), overrides)["scenarios"]["base"]["value_per_share"]
    _patch_company(monkeypatch, facts=fixtures.imaginary_facts(short_debt=10_000_000, investments=20_000_000))
    second = dcf.value_company("IMAG", fixtures.as_of(), overrides)["scenarios"]["base"]["value_per_share"]
    assert second - first == pytest.approx(-1.0, abs=1e-9)


def test_value_company_investments_change_selected_cash(monkeypatch):
    """Changing investments changes cash selected by choose_cash and then the equity bridge."""
    _patch_company(monkeypatch, facts=fixtures.imaginary_facts(investments=20_000_000))
    overrides = {"wacc": .10, "sales_to_capital": 1}
    first = dcf.value_company("IMAG", fixtures.as_of(), overrides)
    _patch_company(monkeypatch, facts=fixtures.imaginary_facts(investments=30_000_000))
    second = dcf.value_company("IMAG", fixtures.as_of(), overrides)
    assert first["inputs"]["cash"]["value"] == 30_000_000
    assert second["inputs"]["cash"]["value"] == 40_000_000
    assert second["scenarios"]["base"]["value_per_share"] - first["scenarios"]["base"]["value_per_share"] == pytest.approx(1)


def test_beta_distinguishes_failed_download_from_insufficient_months(monkeypatch):
    """Transport failure is unavailable data, while 35 complete months is unsuitable beta history."""
    _patch_company(monkeypatch, months=35)
    short = dcf.value_company("IMAG", fixtures.as_of())

    def unavailable(symbol, as_of):
        raise OSError("prices offline")

    monkeypatch.setattr(dcf_data, "monthly_total_returns", unavailable)
    failed = dcf.value_company("IMAG", fixtures.as_of())
    assert short["status"] == "not_suitable"
    assert failed["status"] == "data_unavailable"


@pytest.mark.parametrize("series", [pd.Series(dtype=float),
                                      pd.Series([4.0], index=[pd.Timestamp("1900-01-31")]),
                                      pd.Series([4.0], index=[pd.Timestamp("2026-03-31")])])
def test_rates_reject_empty_fallback_and_stale_series(monkeypatch, series):
    """The DCF names GS10 when FRED returns no usable, fallback, or more-than-two-month-old rate."""
    def fake_fred(name):
        return series

    monkeypatch.setattr(forecast, "fetch_fred_series", fake_fred)
    rates, dates, problem = dcf._rates(fixtures.as_of())
    assert rates is None
    assert dates is None
    assert problem.startswith("GS10 data_unavailable")


def test_rates_name_baa_when_only_corporate_rate_is_missing(monkeypatch):
    """A valid Treasury rate cannot conceal a missing BAA corporate borrowing-rate input."""
    def fake_fred(name):
        if name == "GS10":
            return pd.Series([4.0], index=[pd.Timestamp("2026-06-30")])
        return pd.Series(dtype=float)

    monkeypatch.setattr(forecast, "fetch_fred_series", fake_fred)
    rates, dates, problem = dcf._rates(fixtures.as_of())
    assert rates is None
    assert dates is None
    assert problem.startswith("BAA data_unavailable")


def test_value_company_reports_all_documented_warnings(monkeypatch):
    """The result carries input, terminal-value, and documented multi-class warnings to the investor."""
    _patch_company(monkeypatch)
    result = dcf.value_company("GOOG", fixtures.as_of())
    warnings = " ".join(result["warnings"])
    assert "balance sheet" in warnings
    assert "stock-based compensation" in warnings
    assert "leases are left out" in warnings
    assert "terminal value" in warnings
    assert "multi-class" in warnings


def test_value_company_reports_out_of_order_scenarios(monkeypatch):
    """An unexpected low-base-high ordering remains a warning instead of a concealed presentation choice."""
    _patch_company(monkeypatch)

    def fake_value(inputs, assumptions, as_of):
        values = {"low": 3, "base": 2, "high": 1}
        marker = "base"
        if assumptions["margin"] < .15:
            marker = "low"
        if assumptions["margin"] > .15:
            marker = "high"
        return {"value_per_share": values[marker], "terminal_value_share_of_enterprise_value": .5,
                "cash_flows": [], "bridge": {}, "terminal_reinvestment_rate": 0}

    monkeypatch.setattr(dcf, "_value", fake_value)
    result = dcf.value_company("IMAG", fixtures.as_of())
    assert "low, base and high values are out of order" in result["warnings"]


def test_value_company_fund_screen_error_and_non_us_statuses(monkeypatch):
    """Funds stop before SEC facts, screen transport failure is unavailable, and non-USD is unsuitable."""
    def no_cik(symbol):
        return None

    monkeypatch.setattr(dcf.screens, "_cik_for_ticker", no_cik)
    assert dcf.value_company("IMAG", fixtures.as_of())["status"] == "not_suitable"

    def failed_cik(symbol):
        raise RuntimeError("screen file failed")

    monkeypatch.setattr(dcf.screens, "_cik_for_ticker", failed_cik)
    assert dcf.value_company("IMAG", fixtures.as_of())["status"] == "data_unavailable"
    _patch_company(monkeypatch)

    def foreign_price(symbol, as_of):
        payload = fixtures.price_payload()
        payload["currency"] = "CAD"
        return payload

    monkeypatch.setattr(dcf_data, "price_file", foreign_price)
    assert dcf.value_company("IMAG", fixtures.as_of())["status"] == "not_suitable"


def test_value_company_rejects_known_unequal_share_classes_before_price_download(monkeypatch):
    """Known economically unequal classes are unsuitable before a market-price request can blur ownership."""
    _patch_company(monkeypatch)
    result = dcf.value_company("BRK-A", fixtures.as_of())
    assert result["status"] == "not_suitable"
