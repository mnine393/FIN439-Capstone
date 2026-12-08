"""Point-in-time, conservative operating-company discounted-cash-flow valuation."""
from __future__ import annotations

from datetime import date
import math

import pandas as pd

import dcf_data
import forecast
import screens

LIMITS = {"starting_growth": (-.05, .30), "margin": (.01, .60), "tax_rate": (0, .50),
          "sales_to_capital": (.1, 20), "terminal_growth": (-.02, .05), "wacc": (.03, .25),
          "terminal_return_on_capital": (.03, .50), "risk_free": (0, .20),
          "equity_risk_premium": (0, .20), "beta": (0, 5), "cost_of_debt": (0, .30)}


def _as_date(value: date | str | None) -> date:
    """Use the project decision date when an investor has not supplied a valuation date."""
    from cpi_signal import DEFAULT_DECISION_DATE
    if value is None:
        return DEFAULT_DECISION_DATE
    return value if isinstance(value, date) else date.fromisoformat(value)


def _anniversary(day: date, year: int) -> date:
    """Preserve fiscal timing, mapping February 29 to February 28 where the calendar requires it."""
    try:
        return date(year, day.month, day.day)
    except ValueError:
        return date(year, 2, 28)


def _price(ticker: str, cutoff: date) -> tuple[dict | None, str | None]:
    """Use point-in-time plain closes for market equity, rejecting stale or non-USD market inputs."""
    if ticker in dcf_data.UNEQUAL_SHARE_CLASSES:
        return None, "documented economically unequal share class needs manual valuation"
    try:
        payload = dcf_data.price_file(ticker, cutoff)
    except (OSError, ValueError) as error:
        return None, str(error)
    if payload.get("currency") != "USD":
        return None, "Yahoo price currency is not USD"
    if str(payload.get("instrument_type", "")).upper() not in {"EQUITY", "STOCK"}:
        return None, "Yahoo instrument type is not an operating-company equity"
    rows = [row for row in payload.get("prices", []) if row.get("close") is not None]
    rows = [row for row in rows if date.fromisoformat(row["date"]) <= cutoff]
    if not rows:
        return None, "no daily plain-close price on or before as_of"
    row = max(rows, key=_price_date)
    if (cutoff - date.fromisoformat(row["date"])).days > 10:
        return None, "daily plain-close price is more than 10 days old"
    return {"value": row["close"], "date": row["date"], "currency": "USD",
            "basis": "Yahoo indicators.quote[0].close; not adjusted close",
            "downloaded_at": payload.get("downloaded_at"), "splits": payload.get("splits", [])}, None


def _price_date(row: dict) -> str:
    """Order plain-close records by reported exchange date for the latest eligible price."""
    return row["date"]


def _adjust_shares(shares: dict, price: dict) -> tuple[float | None, str | None, list[dict]]:
    """Align diluted shares to market-price timing without guessing a split during the filing interval."""
    end = date.fromisoformat(shares["period_end"])
    filed = date.fromisoformat(shares["filing_date"])
    amount = float(shares["value"])
    applied = []
    downloaded = date.fromisoformat(price["downloaded_at"][:10])
    for split in price["splits"]:
        split_day = date.fromisoformat(split["date"])
        ratio = float(split.get("numerator", split.get("ratio", 1))) / float(split.get("denominator", 1))
        if end < split_day <= filed:
            return None, "split between fiscal year end and filing date needs manual review", applied
        if filed < split_day <= downloaded:
            amount *= ratio
            applied.append({"date": split["date"], "ratio": ratio})
    return amount, None, applied


def _beta(as_of: date, ticker: str) -> tuple[float, float, dict]:
    """Estimate beta from 36 to 60 complete adjacent common monthly total-return observations."""
    company = dcf_data.monthly_total_returns(ticker, as_of)
    market = dcf_data.monthly_total_returns("VT", as_of)
    months = sorted(set(company) & set(market))[-60:]
    if len(months) < 36:
        raise LookupError("fewer than 36 complete common monthly returns for beta")
    stock = pd.Series([company[month] for month in months])
    index = pd.Series([market[month] for month in months])
    if index.var() == 0:
        raise LookupError("market monthly returns have zero variance")
    raw = float(stock.cov(index) / index.var())
    return raw, .67 * raw + .33, {"months": len(months), "start": months[0], "end": months[-1]}


def _rates(as_of: date) -> tuple[dict | None, dict | None, str | None]:
    """Read current FRED series directly, rejecting the forecasting module's offline fallback yields."""
    cutoff = pd.Timestamp(as_of).to_period("M").to_timestamp("M")
    result = {}
    dates = {}
    for name in ("GS10", "BAA"):
        try:
            series = forecast.fetch_fred_series(name)
        except (OSError, ValueError) as error:
            return None, None, f"{name} data_unavailable: {error}"
        if series is None or len(series) == 0:
            return None, None, f"{name} data_unavailable: missing or empty series"
        usable = series.loc[:cutoff].dropna()
        if len(usable) == 0:
            return None, None, f"{name} data_unavailable: no value by as_of"
        latest = pd.Timestamp(usable.index[-1])
        month_gap = (cutoff.year - latest.year) * 12 + cutoff.month - latest.month
        if latest.year == 1900 or month_gap > 2:
            return None, None, f"{name} data_unavailable: latest value is stale or fallback data"
        result[name] = float(usable.iloc[-1]) / 100
        dates[name] = latest.date().isoformat()
    return result, dates, None


TERMINAL_RETURN_RULE = "halfway between the company's current return on capital and WACC"
EARLIER_TERMINAL_RETURN_RULE = "equal to WACC"


def current_return_on_capital(assumptions: dict) -> float:
    """After-tax operating profit per dollar of invested capital, from the model's own base numbers.

    Margin times (1 - tax) is after-tax profit per dollar of sales; sales to capital turns that into profit
    per dollar of capital.
    """
    return assumptions["margin"] * (1 - assumptions["tax_rate"]) * assumptions["sales_to_capital"]


def terminal_return_on_capital(assumptions: dict, wacc: float) -> float:
    """Miles's rule (2026-12-08): half of today's edge over the cost of capital lasts after year 10.

    "Lilly kept innovating and kept its edge." Returning all the way to WACC would assume the edge disappears;
    keeping today's return forever would assume it never fades. Halfway sits between them.
    """
    halfway = (current_return_on_capital(assumptions) + wacc) / 2
    low, high = LIMITS["terminal_return_on_capital"]
    return min(high, max(low, halfway))


def _scenario(name: str, base: dict, gs10: float) -> dict:
    """Make conservative scenarios while keeping terminal return on capital tied to scenario WACC."""
    result = dict(base)
    if name == "low":
        result.update(starting_growth=max(-.05, base["starting_growth"] - .03), margin=base["margin"] * .8,
                      wacc=base["wacc"] + .01, terminal_growth=base["terminal_growth"] - .005)
    if name == "high":
        result.update(starting_growth=base["starting_growth"] + .03, margin=base["margin"] * 1.1,
                      wacc=base["wacc"] - .01, terminal_growth=base["terminal_growth"] + .005)
    if "terminal_return_on_capital" not in base.get("user_overrides", set()):
        result["terminal_return_on_capital"] = terminal_return_on_capital(base, result["wacc"])
    if result["terminal_growth"] > gs10 or result["wacc"] - result["terminal_growth"] < .02:
        result["invalid"] = "WACC must exceed terminal growth by at least 2 points and growth cannot exceed GS10."
    return result


def _grid_value(inputs: dict, base: dict, as_of: date, wacc: float,
                terminal_growth: float) -> float | str:
    """Show invalid spreads because a terminal value cannot safely approach its discount rate."""
    if wacc - terminal_growth < .02:
        return "invalid"
    assumptions = dict(base)
    assumptions["wacc"] = wacc
    assumptions["terminal_growth"] = terminal_growth
    if "terminal_return_on_capital" not in base.get("user_overrides", set()):
        assumptions["terminal_return_on_capital"] = terminal_return_on_capital(base, wacc)
    return _value(inputs, assumptions, as_of)["value_per_share"]


def _wacc_terminal_growth_table(inputs: dict, base: dict, as_of: date) -> dict:
    """Stress discount and perpetual-growth inputs because terminal assumptions drive company value."""
    wacc_values = [round(value / 100, 4) for value in range(7, 12)]
    growth_values = [round(value / 1000, 4) for value in range(15, 31, 5)]
    cells = []
    for wacc in wacc_values:
        for growth in growth_values:
            cells.append({"wacc": wacc, "terminal_growth": growth,
                          "value_per_share": _grid_value(inputs, base, as_of, wacc, growth)})
    return {"wacc_values": wacc_values, "terminal_growth_values": growth_values,
            "terminal_return_on_capital_rule": TERMINAL_RETURN_RULE, "cells": cells}


def _earlier_rule_values(inputs: dict, results: dict, as_of: date) -> dict:
    """Report each valid scenario under the earlier rule too, because the rule changed after results were seen."""
    values = {}
    for name, result in results.items():
        if result["status"] != "ok":
            values[name] = "invalid"
            continue
        assumptions = {**result["assumptions"], "terminal_return_on_capital": result["assumptions"]["wacc"]}
        values[name] = _value(inputs, assumptions, as_of)["value_per_share"]
    return {"terminal_return_on_capital_rule": EARLIER_TERMINAL_RETURN_RULE, "value_per_share": values}


def _market_implied_starting_growth(inputs: dict, base: dict, price: float, as_of: date) -> float | str:
    """Solve for growth that matches price because market expectations are a valuation cross-check."""
    low = LIMITS["starting_growth"][0]
    high = LIMITS["starting_growth"][1]
    low_value = _value(inputs, {**base, "starting_growth": low}, as_of)["value_per_share"] - price
    high_value = _value(inputs, {**base, "starting_growth": high}, as_of)["value_per_share"] - price
    if low_value == 0:
        return low
    if high_value == 0:
        return high
    if low_value * high_value > 0:
        return "not found in the tested range"
    for _ in range(60):
        middle = (low + high) / 2
        assumptions = {**base, "starting_growth": middle}
        middle_value = _value(inputs, assumptions, as_of)["value_per_share"] - price
        if middle_value == 0:
            return middle
        if low_value * middle_value < 0:
            high = middle
            high_value = middle_value
        else:
            low = middle
            low_value = middle_value
    candidate = (low + high) / 2
    checked = _value(inputs, {**base, "starting_growth": candidate}, as_of)["value_per_share"]
    if math.isclose(checked, price, rel_tol=1e-7, abs_tol=1e-7):
        return candidate
    return "not found in the tested range"


def _value(inputs: dict, assumptions: dict, as_of: date) -> dict:
    """Discount only cash-flow days remaining after as_of from each remaining-period midpoint."""
    fiscal_end = date.fromisoformat(inputs["fiscal_year_end"])
    prior = inputs["revenue"]["value"] / 1e6
    present_flows = 0.0
    rows = []
    for year in range(1, 11):
        growth = assumptions["starting_growth"]
        if year > 5:
            growth += (assumptions["terminal_growth"] - assumptions["starting_growth"]) * (year - 5) / 5
        current = prior * (1 + growth)
        nopat = current * assumptions["margin"] * (1 - assumptions["tax_rate"])
        fcff = nopat - (current - prior) / assumptions["sales_to_capital"]
        start = _anniversary(fiscal_end, fiscal_end.year + year - 1)
        end = _anniversary(fiscal_end, fiscal_end.year + year)
        remaining = max(start, as_of)
        remaining_days = max(0, (end - remaining).days)
        fraction = remaining_days / max(1, (end - start).days)
        period = max(0, ((remaining - as_of).days + remaining_days / 2) / 365.25)
        present = fcff * fraction / (1 + assumptions["wacc"]) ** period
        present_flows += present
        rows.append({"year": year, "start_date": start.isoformat(), "end_date": end.isoformat(),
                     "remaining_fraction": fraction, "growth": growth, "revenue_millions": current,
                     "fcff_millions": fcff * fraction, "discount_period_years": period,
                     "present_value_millions": present})
        prior = current
    reinvestment = assumptions["terminal_growth"] / assumptions["terminal_return_on_capital"]
    terminal_fcff = prior * (1 + assumptions["terminal_growth"])
    terminal_fcff *= assumptions["margin"] * (1 - assumptions["tax_rate"]) * (1 - reinvestment)
    terminal = terminal_fcff / (assumptions["wacc"] - assumptions["terminal_growth"])
    terminal_end = _anniversary(fiscal_end, fiscal_end.year + 10)
    terminal_present = terminal / (1 + assumptions["wacc"]) ** ((terminal_end - as_of).days / 365.25)
    enterprise = present_flows + terminal_present
    equity = enterprise - inputs["debt"] / 1e6
    equity -= inputs["noncontrolling_interest"] / 1e6
    equity += inputs["cash"] / 1e6
    return {"value_per_share": equity * 1e6 / inputs["split_adjusted_shares"], "cash_flows": rows,
            "bridge": {"enterprise_value_millions": enterprise, "debt_millions": inputs["debt"] / 1e6,
                       "noncontrolling_interest_millions": inputs["noncontrolling_interest"] / 1e6,
                       "cash_millions": inputs["cash"] / 1e6, "equity_value_millions": equity},
            "terminal_reinvestment_rate": reinvestment,
            "terminal_value_share_of_enterprise_value": terminal_present / enterprise if enterprise else None}


def _overrides(base: dict, values: dict | None) -> tuple[dict, set[str]]:
    """Reject unsafe valuation overrides because unbounded assumptions can create false precision."""
    values = values or {}
    unknown = set(values) - set(LIMITS)
    if unknown:
        raise ValueError("unknown override names: " + ", ".join(sorted(unknown)))
    parts = {"risk_free", "equity_risk_premium", "beta", "cost_of_debt"}
    if "wacc" in values and parts & set(values):
        raise ValueError("wacc cannot be overridden together with its components")
    for name, value in values.items():
        low, high = LIMITS[name]
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{name} is outside its permitted finite range")
    return {**base, **values}, set(values)


def _growth(sources: list[dict]) -> float:
    """Use the latest three-to-five fiscal-year revenue gaps to avoid a one-year growth accident."""
    first = sources[0]["source"]["value"]
    last = sources[-1]["source"]["value"]
    return (last / first) ** (1 / (len(sources) - 1)) - 1


def value_company(ticker: str, as_of: date | str | None = None, overrides: dict | None = None) -> dict:
    """Return an auditable DCF or a specific conservative availability or suitability outcome."""
    cutoff = _as_date(as_of)
    if cutoff > date.today():
        raise ValueError("as_of must not be in the future")
    symbol = screens._ticker(ticker)
    try:
        cik = screens._cik_for_ticker(symbol)
    except (OSError, RuntimeError) as error:
        return {"status": "data_unavailable", "ticker": symbol, "reason": str(error)}
    if cik is None:
        reason = "fund, foreign filer, or missing 10-K filing"
        return {"status": "not_suitable", "ticker": symbol, "reason": reason}
    checked = dcf_data.checked_inputs(cik, cutoff)
    if checked["status"] != "ok":
        return {**checked, "ticker": symbol}
    price, problem = _price(symbol, cutoff)
    if problem:
        unsuitable = "currency is not USD" in problem or "instrument type" in problem
        unsuitable = unsuitable or "unequal share class" in problem
        if unsuitable:
            return {"status": "not_suitable", "ticker": symbol, "reason": problem}
        return {"status": "data_unavailable", "ticker": symbol, "reason": problem}
    shares, problem, splits = _adjust_shares(checked["latest"]["diluted_shares"], price)
    if problem:
        return {"status": "not_suitable", "ticker": symbol, "reason": problem}
    try:
        raw_beta, beta, beta_dates = _beta(cutoff, symbol)
    except OSError as error:
        return {"status": "data_unavailable", "ticker": symbol, "reason": str(error)}
    except LookupError as error:
        return {"status": "not_suitable", "ticker": symbol, "reason": str(error)}
    rates, yield_dates, problem = _rates(cutoff)
    if problem:
        return {"status": "data_unavailable", "ticker": symbol, "reason": problem}
    debt = checked["debt"]["value"]
    cash = checked["cash"]["value"]
    nci = checked["equity"]["noncontrolling_interest"]["value"]
    latest = checked["latest"]
    raw_tax = latest["income_tax"]["value"] / latest["pretax_income"]["value"]
    tax = min(.30, max(.15, raw_tax))
    market_equity = price["value"] * shares
    cost_equity = rates["GS10"] + beta * forecast.EQUITY_RISK_PREMIUM
    cost_debt = rates["BAA"] * (1 - tax)
    wacc = (market_equity * cost_equity + debt * cost_debt) / (market_equity + debt)
    margins = [row["operating_income"]["value"] / row["revenue"]["value"] for row in checked["margin_years"]]
    base = {"starting_growth": min(.15, max(0, _growth(checked["growth_years"]))),
            "margin": sum(margins) / len(margins),
            "tax_rate": tax, "sales_to_capital": latest["revenue"]["value"] / checked["invested_capital"],
            "terminal_growth": .025, "wacc": wacc,
            "risk_free": rates["GS10"],
            "equity_risk_premium": forecast.EQUITY_RISK_PREMIUM, "beta": beta, "cost_of_debt": rates["BAA"]}
    base["terminal_return_on_capital"] = terminal_return_on_capital(base, wacc)
    base, supplied = _overrides(base, overrides)
    if {"risk_free", "equity_risk_premium", "beta", "cost_of_debt"} & supplied:
        cost_equity = base["risk_free"] + base["beta"] * base["equity_risk_premium"]
        cost_debt = base["cost_of_debt"] * (1 - base["tax_rate"])
        base["wacc"] = (market_equity * cost_equity + debt * cost_debt) / (market_equity + debt)
    if "terminal_return_on_capital" not in supplied:
        base["terminal_return_on_capital"] = terminal_return_on_capital(base, base["wacc"])
    base["user_overrides"] = sorted(supplied)
    inputs = {"fiscal_year_end": checked["fiscal_year_end"], "revenue": latest["revenue"], "cash": cash,
              "debt": debt, "noncontrolling_interest": nci, "invested_capital": checked["invested_capital"],
              "split_adjusted_shares": shares}
    scenarios = {name: _scenario(name, base, rates["GS10"]) for name in ("low", "base", "high")}
    results = {}
    for name, assumptions in scenarios.items():
        if "invalid" in assumptions:
            results[name] = {"status": "invalid", "reason": assumptions["invalid"], "assumptions": assumptions}
        else:
            results[name] = {"status": "ok", "assumptions": assumptions, **_value(inputs, assumptions, cutoff)}
    warnings = list(checked["warnings"])
    for name, result in results.items():
        if result["status"] == "ok" and result["terminal_value_share_of_enterprise_value"] > .75:
            warnings.append(f"terminal value is more than 75% of enterprise value in the {name} scenario")
    values = [results[name]["value_per_share"] for name in ("low", "base", "high")
              if results[name]["status"] == "ok"]
    valid_results = {name: result for name, result in results.items() if result["status"] == "ok"}
    price_relative_to_value = {
        name: price["value"] / result["value_per_share"]
        for name, result in valid_results.items()
    }
    scenarios_complete = len(valid_results) == len(results)
    incomplete = "not available because one or more scenarios are invalid"
    value_range = {"low": results["low"]["value_per_share"],
                   "high": results["high"]["value_per_share"]} if scenarios_complete else incomplete
    implied_growth = incomplete
    if scenarios_complete:
        implied_growth = _market_implied_starting_growth(inputs, base, price["value"], cutoff)
    if len(values) == 3 and not values[0] <= values[1] <= values[2]:
        warnings.append("low, base and high values are out of order")
    if symbol in dcf_data.MULTI_CLASS_WARNINGS:
        warnings.append("known multi-class company; Yahoo cannot establish economic equality of share classes")
    return {"status": "ok", "ticker": symbol, "company": checked["company"], "as_of": cutoff.isoformat(),
            "fiscal_year_end": checked["fiscal_year_end"], "price": price, "scenarios": results,
            "assumptions": base, "inputs": checked,
            "price_relative_to_value": price_relative_to_value, "value_range": value_range,
            "wacc_terminal_growth_table": _wacc_terminal_growth_table(inputs, base, cutoff),
            "market_implied_starting_growth": implied_growth,
            "terminal_return_on_capital_rule": TERMINAL_RETURN_RULE,
            "current_return_on_capital": current_return_on_capital(base),
            "earlier_rule": _earlier_rule_values(inputs, results, cutoff),
            "wacc_components": {"risk_free": base["risk_free"], "baa": base["cost_of_debt"],
            "raw_beta": raw_beta, "adjusted_beta": base["beta"], "beta_history": beta_dates,
            "equity_risk_premium": base["equity_risk_premium"], "cost_of_equity": cost_equity,
            "cost_of_debt_after_tax": cost_debt, "wacc": base["wacc"], "yield_dates": yield_dates,
            "tax_rate_raw": raw_tax, "tax_rate_limited": tax, "basis": "mixed history and judgment"},
            "review_required": checked["review_required"], "review_reasons": checked["review_reasons"],
            "warnings": warnings, "split_adjustments": splits}
