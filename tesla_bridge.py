"""Run the bundled Tesla model and compare it with Compass without changing either model."""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import dcf
import dcf_data
import forecast
from tesla.tsla_model.assumptions import default_assumptions
from tesla.tsla_model.data_ingestion import get_data
from tesla.tsla_model.scenarios import full_analysis


TESLA_ROOT = Path("tesla")
TESLA_DATE = date(2026, 9, 24)
NUMBER_TOLERANCE = 0.00005


def _number(value):
    """Round model outputs to saved precision so reproducibility does not imply false accuracy."""
    return None if value is None else round(float(value), 4)


def _saved() -> dict:
    """Read the submitted Project 1 output only as a fixed reproducibility target."""
    return json.loads((TESLA_ROOT / "output" / "visible_output.json").read_text(encoding="utf-8"))


def _share_date(bundle) -> str:
    """Report the share observation date because shares and price need economic context."""
    return bundle.financials["meta"]["latest_balance_date"]


def _computed() -> dict:
    """Run Project 1 from its offline seed data at the fixed submitted valuation date."""
    bundle = get_data(live=False)
    assumptions = default_assumptions(bundle)
    analysis = full_analysis(bundle, assumptions, "base", TESLA_DATE)
    fcfe = analysis["evals"]["base"].valuation
    fcff = analysis["fcff"]
    scenarios = {row["Scenario"]: _number(row["Implied value / share ($)"])
                 for row in analysis["summary"].to_dict(orient="records")}
    return {"valuation_date": TESLA_DATE.isoformat(), "price": dict(bundle.market["price"]),
            "risk_free": dict(bundle.market["risk_free"]),
            "equity_risk_premium": {"value": assumptions.p("erp"), "source": "Analyst judgment"},
            "beta": {"value": fcfe.coe["beta"], "method": fcfe.coe["method"],
                     "source": "Project 1 cost of equity calculation"},
            "units": "USD millions except per-share",
            "share_count_millions": {"value": _number(fcfe.shares), "as_of": _share_date(bundle),
                                       "basis": "diluted shares", "source": "Tesla Q2 2026 10-Q"},
            "base_fcfe_value_per_share": _number(fcfe.value_per_share),
            "base_fcff_value_per_share": _number(fcff.value_per_share), "cases": scenarios,
            "cost_of_equity": _number(fcfe.ke), "wacc": _number(fcff.wacc)}


def _saved_values(payload: dict) -> dict:
    """Map saved Project 1 fields into the computed schema without inventing omitted inputs."""
    cases = {row["Scenario"]: row["Implied value / share ($)"] for row in payload["scenarios"]}
    return {"valuation_date": payload["valuation_date"], "price": payload["price"],
            "risk_free": payload["risk_free"],
            "equity_risk_premium": payload.get("equity_risk_premium", "not available"),
            "beta": payload.get("beta", "not available"), "units": payload["currency_units"],
            "share_count_millions": {"value": payload["base_case"]["diluted_shares_m"],
                                       "as_of": payload.get("share_count_date", "not available"),
                                       "basis": "diluted shares"},
            "base_fcfe_value_per_share": payload["base_case"]["value_per_share"],
            "base_fcff_value_per_share": payload["fcff_base_case"]["value_per_share"], "cases": cases,
            "cost_of_equity": payload["base_case"]["cost_of_equity"],
            "wacc": payload["fcff_base_case"]["wacc"]}


def _same_number(left, right) -> bool:
    """Use half the saved precision so a saved four-decimal model value remains reproducible."""
    return abs(float(left) - float(right)) <= NUMBER_TOLERANCE


def _record_comparison(saved, computed) -> dict:
    """Compare economic record fields while ignoring metadata such as a history type."""
    if not isinstance(saved, dict) or not isinstance(computed, dict):
        return {"saved": saved, "computed": computed, "match": "not available"}
    matches = []
    for key in ("value", "as_of", "date", "source"):
        if key not in saved or key not in computed:
            continue
        if saved[key] == "not available" or computed[key] == "not available":
            continue
        elif key == "value":
            matches.append(_same_number(saved[key], computed[key]))
        else:
            matches.append(saved[key] == computed[key])
    return {"saved": saved, "computed": computed, "match": all(matches)}


def _value_comparison(saved, computed) -> dict:
    """Compare scalar Project 1 outputs at their published four-decimal reporting precision."""
    if saved == "not available" or computed == "not available":
        return {"saved": saved, "computed": computed, "match": "not available"}
    return {"saved": saved, "computed": computed, "match": _same_number(saved, computed)}


def project_one_result() -> dict:
    """Return Project 1 values and reproducibility evidence that allows harmless metadata."""
    saved, computed = _saved_values(_saved()), _computed()
    fields = ("valuation_date", "price", "risk_free", "units", "share_count_millions",
              "base_fcfe_value_per_share", "base_fcff_value_per_share", "cost_of_equity", "wacc", "beta")
    comparisons = {}
    for field in fields:
        if field in {"price", "risk_free", "share_count_millions"}:
            comparisons[field] = _record_comparison(saved[field], computed[field])
        elif field == "beta" and saved[field] == "not available":
            comparisons[field] = {"saved": saved[field], "computed": computed[field],
                                  "match": "not available"}
        elif field in {"valuation_date", "units"}:
            comparisons[field] = {"saved": saved[field], "computed": computed[field],
                                  "match": saved[field] == computed[field]}
        else:
            comparisons[field] = _value_comparison(saved[field], computed[field])
    comparisons["cases"] = {
        name: _value_comparison(saved["cases"].get(name, "not available"),
                                computed["cases"].get(name, "not available"))
        for name in sorted(set(saved["cases"]) | set(computed["cases"]))}
    flat = [item["match"] for item in comparisons.values() if "match" in item]
    cases = [item["match"] for item in comparisons["cases"].values()]
    matches = all(match is not False for match in flat + cases)
    return {"saved": saved, "computed": computed, "comparison": comparisons,
            "matches_saved_output": matches}


def _unavailable(reason: str) -> dict:
    """Keep absent Compass inputs explicit because unavailable evidence cannot support a false comparison."""
    return {"value": "not available", "reason": reason}


def _compass_price(as_of: date) -> dict:
    """Read Compass's plain close because valuation market equity must not use total-return prices."""
    try:
        payload = dcf_data.price_file("TSLA", as_of)
    except (OSError, ValueError) as error:
        return _unavailable(str(error))
    rows = [row for row in payload.get("prices", []) if row.get("close") is not None]
    rows = [row for row in rows if row.get("date", "") <= as_of.isoformat()]
    if not rows:
        return _unavailable("no daily plain-close price on or before as_of")
    row = max(rows, key=lambda item: item["date"])
    return {"value": row["close"], "date": row["date"], "as_of": row["date"],
            "source": "Yahoo Finance chart cache",
            "basis": "plain close; not adjusted close"}


def _compass_rates(as_of: date) -> tuple[dict, dict]:
    """Use the same DCF rate function so the comparison preserves its point-in-time rate rule."""
    rates, dates, problem = dcf._rates(as_of)
    if problem:
        return _unavailable(problem), _unavailable(problem)
    risk_free = {"value": rates["GS10"], "as_of": dates["GS10"], "source": "FRED GS10"}
    return risk_free, {"value": rates["BAA"], "as_of": dates["BAA"], "source": "FRED BAA"}


def _compass_inputs(compass: dict, as_of: date) -> dict:
    """Expose Compass inputs without making a failed basic DCF appear to be a Project 1 result."""
    price = _compass_price(as_of)
    risk_free, baa = _compass_rates(as_of)
    unavailable = compass.get("reason", "basic DCF did not produce this input")
    components = compass.get("wacc_components", {})
    latest = compass.get("inputs", {}).get("latest", {})
    shares = latest.get("diluted_shares")
    share_value = _unavailable(unavailable) if shares is None else {
        "value": shares.get("value"), "as_of": shares.get("period_end"),
        "basis": "diluted shares", "source": shares.get("tag", "SEC company facts"),
    }
    beta = _unavailable(unavailable) if not components else {
        "value": components.get("adjusted_beta"), "method": "Blume-adjusted historical beta",
        "source": "36 to 60 monthly total-return observations versus VT",
    }
    cost_of_equity = components.get("cost_of_equity") if components else None
    wacc = components.get("wacc") if components else None
    cost_of_equity = cost_of_equity if cost_of_equity is not None else _unavailable(unavailable)
    wacc = wacc if wacc is not None else _unavailable(unavailable)
    return {"valuation_date": as_of.isoformat(), "price": price, "risk_free": risk_free,
            "equity_risk_premium": {"value": forecast.EQUITY_RISK_PREMIUM,
                                    "source": "forecast.EQUITY_RISK_PREMIUM"}, "beta": beta,
            "cost_of_equity": cost_of_equity, "wacc": wacc,
            "units": "USD millions except per-share", "share_count_millions": share_value,
            "scenario_names": sorted(compass.get("scenarios", {})), "baa": baa}


def _comparison_value(value):
    """Extract a comparable value while retaining an unavailable-input reason in the public record."""
    return value.get("value") if isinstance(value, dict) else value


def _date_difference(left, right) -> tuple[object, bool]:
    """Flag dates separated by more than five days because stale evidence changes valuation context."""
    if not left or not right or left == "not available" or right == "not available":
        return "not available", False
    days = abs((date.fromisoformat(left) - date.fromisoformat(right)).days)
    return days, days > 5


def _numeric_difference(left, right, threshold: float | None = None) -> tuple[object, bool]:
    """Apply a stated materiality threshold without rounding away a valuation-input difference."""
    if left == "not available" or right == "not available" or left is None or right is None:
        return "not available", False
    difference = float(right) - float(left)
    return difference, threshold is not None and abs(difference) > threshold


def _input_comparison(name: str, project, compass) -> dict:
    """Describe one input side by side and identify only the material gap defined for that input."""
    project_value = _comparison_value(project)
    compass_value = _comparison_value(compass)
    if name == "units":
        return {"project_one": project, "compass": compass,
                "difference": project_value != compass_value, "material": project_value != compass_value}
    difference, material = _numeric_difference(project_value, compass_value)
    if name == "price" and difference != "not available":
        percentage = None if not project_value else difference / abs(float(project_value))
        difference = {"amount": difference, "percent": percentage}
        material = percentage is not None and abs(percentage) > .01
    if name in {"risk_free", "cost_of_equity", "wacc"}:
        difference, material = _numeric_difference(project_value, compass_value, .001)
    if name in {"equity_risk_premium", "beta"}:
        difference, material = _numeric_difference(project_value, compass_value)
        material = difference != "not available" and difference != 0
    if name == "share_count_millions":
        difference, material = _numeric_difference(project_value, compass_value)
        project_basis = project.get("basis") if isinstance(project, dict) else None
        compass_basis = compass.get("basis") if isinstance(compass, dict) else None
        material = material or (project_basis is not None and project_basis != compass_basis)
    return {"project_one": project, "compass": compass, "difference": difference,
            "material": material}


def _comparison_rows(project: dict, compass: dict) -> dict:
    """Compare all requested valuation inputs and preserve the reason when either model lacks one."""
    rows = {name: _input_comparison(name, project[name], compass[name]) for name in (
        "price", "risk_free", "equity_risk_premium", "beta", "cost_of_equity", "wacc",
        "units", "share_count_millions")}
    difference, material = _date_difference(project["valuation_date"], compass["valuation_date"])
    rows["valuation_date"] = {"project_one": project["valuation_date"],
                               "compass": compass["valuation_date"], "difference": difference,
                               "material": material}
    for name in ("price", "risk_free", "share_count_millions"):
        project_date = project[name].get("as_of", "not available")
        compass_date = compass[name].get("as_of", "not available")
        difference, material = _date_difference(project_date, compass_date)
        rows[f"{name}_date"] = {"project_one": project_date, "compass": compass_date,
                                  "difference": difference, "material": material}
    rows["price_basis"] = {"project_one": project["price"].get("basis", "not available"),
                           "compass": compass["price"].get("basis", "not available"),
                           "difference": project["price"].get("basis") != compass["price"].get("basis"),
                           "material": False}
    rows["beta_estimation"] = {"project_one": project["beta"].get("method", "not available"),
                               "compass": compass["beta"].get("method", "not available"),
                               "difference": project["beta"].get("method") != compass["beta"].get("method"),
                               "material": False}
    rows["scenario_names"] = {"project_one": sorted(project["cases"]),
                              "compass": compass["scenario_names"],
                              "difference": sorted(project["cases"]) != compass["scenario_names"],
                              "material": False}
    return rows


def _has_difference(value) -> bool:
    """Suppress equal values from the difference list so reviewers focus on changed valuation evidence."""
    if isinstance(value, dict):
        return value.get("amount") not in (0, None)
    return value not in (0, False, None)


def bridge(compass: dict, as_of: date | None = None) -> dict:
    """Keep Project 1 primary for Tesla while showing the unchanged Compass DCF separately."""
    try:
        project_one = project_one_result()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        return {"status": "data_unavailable", "ticker": "TSLA", "reason": str(error),
                "compass_basic_dcf": compass,
                "review_required": compass.get("review_required", False),
                "review_reasons": compass.get("review_reasons", []),
                "warnings": compass.get("warnings", [])}
    cutoff = dcf._as_date(as_of)
    project = project_one["computed"]
    compass_inputs = _compass_inputs(compass, cutoff)
    comparison = _comparison_rows(project, compass_inputs)
    differences = {name: row for name, row in comparison.items() if _has_difference(row["difference"])}
    return {"status": "ok", "ticker": "TSLA",
            "primary": {"model": "Project 1 Tesla model", "valuation_date": TESLA_DATE.isoformat(),
                        "base_fcfe_value_per_share": project["base_fcfe_value_per_share"],
                        "base_fcff_value_per_share": project["base_fcff_value_per_share"],
                        "scenarios": project["cases"]}, "project_one": project_one,
            "price": compass_inputs["price"], "compass_price": compass_inputs["price"],
            "compass_basic_dcf": compass,
            "comparison": comparison,
            "review_required": compass.get("review_required", False),
            "review_reasons": compass.get("review_reasons", []),
            "warnings": compass.get("warnings", []),
            "compatible": not any(row["material"] for row in comparison.values()),
            "differences": differences}
