"""Turn reviewed company values into a bounded Meridian portfolio suggestion."""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import numpy as np

import recommendation
from analyze import compare_portfolios
from backtest import run_backtest
from data import load_crisis_reference_returns, load_monthly_returns, load_universe_returns
from forecast import forecast_portfolio
from mandate import Mandate, MERIDIAN
from universe import DEFAULT_UNIVERSE, Fund, normalize_ticker


RULES = {
    "zero": {
        "value": 0.0,
        "source_text": "Use a not_suitable, data_unavailable or invalid result as weight 0.",
    },
    "one": {"value": 1.0, "source_text": "Weights sum to 100%."},
    "minimum_stock_total": {"value": .55, "source_text": "All stocks together range from 55% to 60%."},
    "stock_target": {"value": .60, "source_text": "All stocks together target 60%, the most allowed."},
    "maximum_stock_total": {"value": .60, "source_text": "All stocks together range from 55% to 60%."},
    "minimum_vt": {"value": .40, "source_text": "VT: 40% to 60%."},
    "maximum_vt": {"value": .60, "source_text": "VT: 40% to 60%."},
    "minimum_sgov": {"value": .03, "source_text": "SGOV stays at least 3%."},
    "maximum_single_stock": {"value": .05, "source_text": "Each stock: at most 5%."},
    "maximum_individual_stocks": {"value": .20, "source_text": "All individual stocks: at most 20%."},
    "maximum_stock_count": {"value": 4, "source_text": "At most 4 stocks."},
    "discount_multiple": {
        "value": .80,
        "source_text": "Price must be at least 20% below the DCF base value.",
    },
    "half_limit": {"value": .50, "source_text": "Cut the stock's limit in half until Miles reviews it."},
    "horizon_years": {"value": 7, "source_text": "Compare the improved forecast over 7 years."},
    "portfolio_value": {"value": 100_000_000, "source_text": "Meridian portfolio value is $100 million."},
    "quarterly_payout": {"value": 750_000, "source_text": "Use the $750,000 quarterly payout."},
    "months_per_quarter": {
        "value": 3,
        "source_text": "A quarterly payout is divided across three monthly forecast flows.",
    },
    "months_per_year": {
        "value": 12,
        "source_text": "The comparison uses a seven-year horizon expressed in monthly forecast periods.",
    },
}
REVIEWS_FILE = Path("data") / "reviews.json"
ADVICE_STATEMENT = (
    "Model results under the rules Miles adopted for testing; education, not investment advice."
)
AI_NOT_RUN = "not_run"
AI_NORMAL = {"good_news"}
# Miles's rule change of 2026-12-08: a check that finds nothing tells us nothing, so it counts as not run.
AI_ZERO = {"not_run", "failed", "nothing_found", "miles_confirmed_serious"}
# Records saved before that change called an all-"not found" check "no_problem".
AI_STATUS_RENAMES = {"no_problem": "nothing_found"}


def _number(name: str) -> float:
    """Read policy limits from one record so portfolio rules cannot silently diverge."""
    return RULES[name]["value"]


def current_allocation() -> dict[str, float]:
    """Copy the approved target because the suggestion starts from Meridian's adopted allocation."""
    return dict(recommendation.TARGET_ALLOCATION)


def load_reviews(path: Path = REVIEWS_FILE) -> list[dict]:
    """Read explicit human review records because no filing input is reviewed by default."""
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, list) else []


def input_reviewed(ticker: str, input_name: str, reviews: list[dict]) -> bool:
    """Accept only a complete recorded approval because review gates protect unreliable inputs."""
    required = {"ticker", "input_reviewed", "decision", "reason", "date", "reviewer"}
    for review in reviews:
        if not required <= set(review) or not str(review["reason"]).strip():
            continue
        try:
            reviewed_ticker = normalize_ticker(str(review["ticker"]))
        except ValueError:
            continue
        if reviewed_ticker != ticker:
            continue
        if review["input_reviewed"] == input_name and review["decision"] == "reviewed":
            return True
    return False


def filing_inputs_reviewed(ticker: str, reviews: list[dict]) -> bool:
    """Recognize only recorded filing-input approval because it removes a specific data-quality gate."""
    return input_reviewed(ticker, "filing_inputs", reviews)


def _value(value):
    """Extract a scalar price or value while retaining absent finance data as unavailable."""
    return value.get("value") if isinstance(value, dict) else value


def _price_and_date(ticker: str, valuation: dict) -> tuple[float | None, str | None]:
    """Keep the saved valuation price date because stale prices change the stated discount."""
    source = valuation
    if ticker == "TSLA":
        source = {"price": valuation.get("compass_price", valuation.get("price"))}
        if source["price"] is None:
            source = valuation.get("compass_basic_dcf", valuation)
    price = source.get("price")
    price_date = price.get("date", price.get("as_of")) if isinstance(price, dict) else None
    return _value(price), price_date


def _valuation_date(ticker: str, valuation: dict) -> str | None:
    """Keep Tesla's Project 1 date visible because its base value is not the Compass valuation date."""
    if ticker == "TSLA":
        return valuation.get("primary", {}).get("valuation_date")
    return valuation.get("as_of")


def _base_value(ticker: str, valuation: dict) -> float | None:
    """Use Project 1 FCFE for Tesla because it is the adopted primary Tesla base value."""
    if ticker == "TSLA":
        return valuation.get("primary", {}).get("base_fcfe_value_per_share")
    return valuation.get("scenarios", {}).get("base", {}).get("value_per_share")


def _ai_record(ticker: str, ai_checks: dict[str, object] | None,
               as_of: date | str | None = None) -> tuple[str, str, dict | None]:
    """Read the newest saved check, retaining the optional old test seam only for unit fixtures."""
    # Production calls pass no ai_checks. Records, not a network call, are the live source of truth.
    if ai_checks is not None:
        check = ai_checks.get(ticker, AI_NOT_RUN)
        if isinstance(check, dict):
            status = str(check.get("status", AI_NOT_RUN))
            return AI_STATUS_RENAMES.get(status, status), str(check.get("reason", "")), check
        return AI_STATUS_RENAMES.get(str(check), str(check)), "", None
    import ai_filing_check
    check = ai_filing_check.newest_record(ticker, as_of) if as_of is not None else ai_filing_check.newest_record(ticker)
    if check is None:
        return AI_NOT_RUN, "", None
    status = str(check.get("status", AI_NOT_RUN))
    return AI_STATUS_RENAMES.get(status, status), str(check.get("reason", "")), check


def _ai_claim_reviews(ticker: str, record: dict | None, reviews: list[dict]) -> tuple[bool, bool, list[str]]:
    """Apply explicit claim-level corrections; incomplete review entries have no effect."""
    contradictions = [row.get("claim_id") for row in (record or {}).get("findings") or []
                      if row.get("verdict") == "contradicts"]
    serious, wrong, notes = False, set(), []
    for review in reviews:
        if review.get("input") != "ai_check" or review.get("ticker", "").upper() != ticker:
            continue
        claim_id, decision, reason = review.get("claim_id"), review.get("decision"), review.get("reason")
        if claim_id not in contradictions or decision not in {"miles_confirmed_serious", "miles_says_ai_wrong"}:
            continue
        if not isinstance(reason, str) or not reason.strip() or not review.get("date") or not review.get("reviewer"):
            notes.append(f"Miles's AI-check review for {claim_id} needs a written reason and was ignored")
            continue
        if decision == "miles_confirmed_serious":
            serious = True
        else:
            wrong.add(claim_id)
    return serious, bool(contradictions) and set(contradictions) <= wrong, notes


def stock_assessment(ticker: str, valuation: dict, reviews: list[dict],
                     ai_checks: dict[str, object] | None = None, as_of: date | str | None = None) -> dict:
    """Apply each purchase gate separately so a smaller weight has a reviewer-visible reason."""
    status = valuation.get("status", "invalid")
    price, price_date = _price_and_date(ticker, valuation)
    base_value = _base_value(ticker, valuation)
    valid_price = isinstance(price, (int, float)) and price > _number("zero")
    valid_base = isinstance(base_value, (int, float)) and base_value > _number("zero")
    ratio = price / base_value if valid_price and valid_base else None
    reasons = []
    limit = _number("maximum_single_stock")
    if ticker in current_allocation():
        limit = _number("zero")
        reasons.append("ticker is already in the Meridian starting portfolio")
    if status != "ok":
        limit = _number("zero")
        reasons.append(f"valuation status is {status}")
    if not valid_base:
        limit = _number("zero")
        reasons.append("no valid base value per share")
    if not valid_price:
        limit = _number("zero")
        reasons.append("no valid price")
    passes_discount = ratio is not None and ratio <= _number("discount_multiple")
    if valid_price and valid_base and not passes_discount:
        limit = _number("zero")
        reasons.append("price does not meet the 20% discount rule")
    reviewed = filing_inputs_reviewed(ticker, reviews)
    if valuation.get("review_required") and not reviewed:
        limit = _number("zero")
        reasons.append("waiting for Miles's review of the filing inputs")
    ai_status, ai_reason, ai_record = _ai_record(ticker, ai_checks, as_of)
    confirmed_serious, all_contradictions_wrong, review_notes = _ai_claim_reviews(ticker, ai_record, reviews)
    reasons.extend(review_notes)
    known_ai_statuses = AI_NORMAL | {"problem_found_quote_verified", "miles_says_ai_wrong"}
    if confirmed_serious:
        limit = _number("zero")
        reasons.append("Miles confirmed an AI filing problem is serious")
    elif ai_status in AI_ZERO or ai_status not in known_ai_statuses:
        limit = _number("zero")
        reasons.append(f"AI filing check is {ai_status}")
    elif ai_status == "problem_found_quote_verified":
        # Only a written "AI is wrong" decision for every contradicted claim restores the full limit.
        if not all_contradictions_wrong:
            limit = min(limit, _number("maximum_single_stock") * _number("half_limit"))
            reasons.append("AI filing problem is quote verified until Miles reviews it")
    elif ai_status == "miles_says_ai_wrong" and not ai_reason.strip():
        limit = _number("zero")
        reasons.append("Miles's AI-check override needs a written reason")
    return {"ticker": ticker, "status": status, "price": price, "price_date": price_date,
            "valuation_date": _valuation_date(ticker, valuation),
            "base_value": base_value, "price_value_ratio": ratio,
            "passes_discount_rule": passes_discount,
            "review_required": bool(valuation.get("review_required")),
            "review_status": "reviewed" if reviewed else "not reviewed", "ai_check_status": ai_status,
            "limit": limit, "reasons_below_5_percent": reasons}


def rank_eligible(assessments: list[dict]) -> list[dict]:
    """Keep the deepest discounts first because that is Miles's stated non-optimized selection rule."""
    eligible = [item for item in assessments if item["limit"] > _number("zero")]
    ordered = sorted(eligible, key=lambda item: (item["price_value_ratio"], item["ticker"]))
    return ordered[:int(_number("maximum_stock_count"))]


def proposed_allocation(selected: list[dict]) -> dict[str, float]:
    """Fund purchases solely by VT sales so reserve and bond allocations remain unchanged."""
    current = current_allocation()
    requested = sum(item["limit"] for item in selected)
    cap = _number("maximum_individual_stocks")
    scale = _number("one") if requested <= cap else cap / requested
    stocks = {item["ticker"]: item["limit"] * scale for item in selected}
    if stocks and requested > cap:
        last_ticker = next(reversed(stocks))
        prior = sum(weight for ticker, weight in stocks.items() if ticker != last_ticker)
        stocks[last_ticker] = cap - prior
    total = sum(stocks.values())
    return {**current, "VT": current["VT"] - total, **stocks}


def portfolio_rule_checks(weights: dict[str, float]) -> list[dict]:
    """Check every adopted sizing rule because a suggestion must never override portfolio policy."""
    individual = {ticker: weight for ticker, weight in weights.items() if ticker not in current_allocation()}
    stock_total = weights.get("VT", _number("zero")) + sum(individual.values())
    current = current_allocation()
    funded_by_vt = abs(current["VT"] - weights.get("VT", _number("zero")) - sum(individual.values()))
    checks = [
        ("weights sum to 100%", abs(sum(weights.values()) - _number("one")) < np.finfo(float).eps),
        ("all stocks equal the 60% target", stock_total == _number("stock_target")),
        ("all stocks stay within 55% to 60%",
         _number("minimum_stock_total") <= stock_total <= _number("maximum_stock_total")),
        ("VT stays within 40% to 60%",
         _number("minimum_vt") <= weights.get("VT", _number("zero")) <= _number("maximum_vt")),
        ("SGOV stays at least 3%", weights.get("SGOV", _number("zero")) >= _number("minimum_sgov")),
        ("only VT funds individual stock purchases",
         funded_by_vt < np.finfo(float).eps and weights.get("SGOV") == current["SGOV"]),
        ("IEF and USIG do not change",
         all(weights.get(ticker) == current[ticker] for ticker in ("IEF", "USIG"))),
        ("each stock stays at or below 5%",
         all(weight <= _number("maximum_single_stock") for weight in individual.values())),
        ("individual stocks stay at or below 20%",
         sum(individual.values()) <= _number("maximum_individual_stocks")),
        ("no more than four individual stocks", len(individual) <= _number("maximum_stock_count")),
    ]
    return [{"rule": rule, "pass": passed} for rule, passed in checks]


def _funds(weights: dict[str, float]) -> tuple[Fund, ...]:
    """Name added companies as individual stocks so Compass applies stock-history handling consistently."""
    additions = tuple(Fund(ticker, role="individual stock")
                      for ticker in weights if ticker not in current_allocation())
    return (*DEFAULT_UNIVERSE, *additions)


def _mandate_verdicts(weights: dict[str, float], analysis: dict, funds) -> list[dict]:
    """Use Compass mandate checks with adopted stock limits so expected-return verdicts remain comparable."""
    mandate = Mandate(MERIDIAN.name, _number("portfolio_value"),
                      horizon_years=int(_number("horizon_years")),
                      minimum_reserve_weight=_number("minimum_sgov"),
                      maximum_fund_weight=_number("maximum_vt"),
                      cash_flow_amount=_number("quarterly_payout"),
                      max_single_stock_weight=_number("maximum_single_stock"),
                      max_individual_stocks_total=_number("maximum_individual_stocks"))
    inflation = _number("zero")
    return mandate.check(weights, {"expected_return": analysis["history"]["annual_return"]}, inflation, funds)


def _comparison_unavailable(reason: str) -> dict:
    """Keep unavailable comparisons explicit because invented history would mislead a portfolio decision."""
    return {"status": "not available", "reason": reason}


def _portfolio_dollars(weights: dict[str, float]) -> dict[str, float]:
    """Translate approved weights to Meridian dollars because Compass forecasts pay dollar cash flows."""
    return {ticker: weight * _number("portfolio_value") for ticker, weight in weights.items()}


def _improved_forecast(allocation: dict[str, float], returns, funds, as_of: date,
                       forecast_function=forecast_portfolio) -> dict:
    """Use Compass's forecast directly because objective odds need its existing payout simulation."""
    months = int(_number("horizon_years") * _number("months_per_year"))
    weights = [allocation[fund.ticker] for fund in funds]
    output = forecast_function(weights, returns, funds, start_value=_number("portfolio_value"),
                               monthly_flow=-_number("quarterly_payout") / _number("months_per_quarter"),
                               months=months, as_of=as_of, method="improved",
                               goal=_number("portfolio_value"), percentile_months=[months],
                               include_fan=False)
    ending = output["percentiles"][str(months)]
    output["chance_of_meeting_objective"] = output["chance_of_goal"]
    output["tenth_percentile_ending_value"] = ending["p10"]
    output["chance_ending_at_or_above_100_million"] = output["chance_of_goal"]
    return output


def comparison(current: dict[str, float], proposed: dict[str, float], as_of: date,
               compare_function=compare_portfolios, returns_function=load_universe_returns,
               crisis_function=load_crisis_reference_returns, forecast_function=forecast_portfolio) -> dict:
    """Use the same Compass dates and inputs for both mixes so performance differences are comparable."""
    funds = _funds(proposed)
    try:
        returns, _ = returns_function(funds, decision_date=as_of)
        crisis_returns = crisis_function(funds, decision_date=as_of)
        current_dollars = _portfolio_dollars(current)
        proposed_dollars = _portfolio_dollars(proposed)
        result = compare_function(current_dollars, proposed_dollars, funds, returns,
                                  crisis_returns=crisis_returns,
                                  horizon_years=int(_number("horizon_years")),
                                  monthly_flow=-_number("quarterly_payout") / _number("months_per_quarter"),
                                  as_of=as_of)
    except ValueError as error:
        return _comparison_unavailable(str(error))
    for key, allocation in (("current", current), ("proposed", proposed)):
        details = result["details"]["a" if key == "current" else "b"]
        details["mandate_verdicts"] = _mandate_verdicts(allocation, details, funds)
        if "weights" in details:
            details["improved_forecast"] = _improved_forecast(allocation, returns, funds, as_of,
                                                                forecast_function)
    return {"status": "ok", "as_of": as_of.isoformat(), "result": result}


def _backtest(current: dict[str, float], proposed: dict[str, float]) -> dict:
    """Report a backtest only for supported default mixes because stock history needs its own engine path."""
    returns, _ = load_monthly_returns()
    result = run_backtest(returns, fixed_mix=tuple(current.values()), fixed_mix_name="Current portfolio")
    rows = result["summary"].to_dict("records")
    summary = next(row for row in rows if row["portfolio"] == "Current portfolio")
    record = {"ending_value": summary["ending_dollar_value"],
              "worst_drop": summary["worst_peak_to_trough_drop"], **summary}
    if proposed == current:
        proposed_record = {**record, "portfolio": "Suggested portfolio", "same_as_current": True}
        return {"current": record, "proposed": proposed_record}
    reason = "The default backtest does not support individual-stock mixes."
    return {"current": record, "proposed": _comparison_unavailable(reason)}


def suggest(tickers: list[str], as_of: date, valuation_function, *, reviews: list[dict] | None = None,
            ai_checks: dict[str, object] | None = None, compare_function=compare_portfolios,
            returns_function=load_universe_returns, crisis_function=load_crisis_reference_returns,
            forecast_function=forecast_portfolio) -> dict:
    """Produce a reviewable rule-based suggestion without treating valuation output as a trade order."""
    symbols = list(dict.fromkeys(normalize_ticker(ticker) for ticker in tickers))
    reviewed = load_reviews() if reviews is None else reviews
    valuations = []
    for symbol in symbols:
        try:
            valuations.append(valuation_function(symbol, as_of))
        except (OSError, ValueError, json.JSONDecodeError) as error:
            valuations.append({"status": "data_unavailable", "ticker": symbol, "reason": str(error)})
    assessments = [stock_assessment(symbol, valuation, reviewed, ai_checks, as_of)
                   for symbol, valuation in zip(symbols, valuations)]
    selected = rank_eligible(assessments)
    current = current_allocation()
    proposed = proposed_allocation(selected)
    checks = portfolio_rule_checks(proposed)
    failures = [check["rule"] for check in checks if not check["pass"]]
    action = "add stocks" if selected and not failures else "add nothing"
    if action == "add nothing":
        proposed = current
        checks = portfolio_rule_checks(proposed)
    return {"as_of": as_of.isoformat(), "action": action, "assessments": assessments,
            "selected_tickers": [item["ticker"] for item in selected] if action != "add nothing" else [],
            "current_allocation": current, "proposed_allocation": proposed,
            "rule_checks": checks, "add_nothing_reason": None if action != "add nothing" else (
                "No stocks are eligible." if not selected else f"Rule failure: {failures[0]}"),
            "comparison": comparison(current, proposed, as_of, compare_function,
                                     returns_function, crisis_function, forecast_function),
            "backtest": _backtest(current, proposed), "statement": ADVICE_STATEMENT}
