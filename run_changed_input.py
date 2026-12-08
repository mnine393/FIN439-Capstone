"""Run Miles's Locked Changed-Input Record (docs/locked-prediction.md, commit a1b05a2).

Input changed: Eli Lilly's fiscal 2025 operating income, from the value the code derived from SEC data
($26,302 million) to $30,000 million. Everything else is unchanged: the same as_of date, prices, rates,
rules, reviews and AI-check records. The change is made where the input enters the system (the checked
SEC inputs), so it flows through the DCF and then the portfolio rules the normal way.

Education, not investment advice.
"""
from __future__ import annotations

import copy
from datetime import date
import json
from pathlib import Path

import dcf_data
import server
import sizing

AS_OF = date(2026, 9, 30)
TICKER = "LLY"
NEW_OPERATING_INCOME = 30_000_000_000.0
TICKERS = ["TSLA", "NVDA", "LLY", "GOOGL", "JPM", "NKE"]
OUTPUT = Path("output") / "changed_input_run.json"

_original_checked_inputs = dcf_data.checked_inputs


def _lilly_cik() -> str:
    import screens
    return screens._cik_for_ticker(TICKER)


def _changed_checked_inputs(cik: str, as_of: date) -> dict:
    """Return the real checked inputs, with only Lilly's fiscal 2025 operating income replaced."""
    checked = _original_checked_inputs(cik, as_of)
    if cik != _lilly_cik():
        return checked
    changed = copy.deepcopy(checked)
    year_end = changed["fiscal_year_end"]
    for row in changed["margin_years"]:
        if row["operating_income"].get("period_end") == year_end:
            row["operating_income"]["value"] = NEW_OPERATING_INCOME
    changed["latest"]["operating_income"]["value"] = NEW_OPERATING_INCOME
    return changed


def _summary(valuation: dict) -> dict:
    base = valuation["scenarios"]["base"]
    return {"status": valuation["status"], "price": valuation["price"]["value"],
            "price_date": valuation["price"]["date"],
            "base_margin": base["assumptions"]["margin"],
            "value_per_share": {name: result.get("value_per_share") for name, result in valuation["scenarios"].items()},
            "price_relative_to_base_value": valuation["price_relative_to_value"].get("base"),
            "earlier_rule_base_value": valuation["earlier_rule"]["value_per_share"]["base"],
            "review_required": valuation["review_required"]}


def _suggestion() -> dict:
    result = sizing.suggest(TICKERS, AS_OF, lambda symbol, as_of: server._one_valuation(symbol, as_of),
                            reviews=sizing.load_reviews())
    lilly = next(item for item in result["assessments"] if item["ticker"] == TICKER)
    return {"action": result["action"], "add_nothing_reason": result.get("add_nothing_reason"),
            "proposed_allocation": result["proposed_allocation"], "lilly_assessment": lilly}


def main() -> None:
    before_value = server._one_valuation(TICKER, AS_OF)
    before_suggestion = _suggestion()
    dcf_data.checked_inputs = _changed_checked_inputs
    try:
        after_value = server._one_valuation(TICKER, AS_OF)
        after_suggestion = _suggestion()
    finally:
        dcf_data.checked_inputs = _original_checked_inputs
    record = {"as_of": AS_OF.isoformat(), "changed_input": "LLY fiscal 2025 operating income",
              "from": before_value["inputs"]["latest"]["operating_income"]["value"], "to": NEW_OPERATING_INCOME,
              "before": {"valuation": _summary(before_value), "suggestion": before_suggestion},
              "after": {"valuation": _summary(after_value), "suggestion": after_suggestion},
              "statement": "Education, not investment advice."}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
    print(json.dumps(record, indent=2, default=str))


if __name__ == "__main__":
    main()
