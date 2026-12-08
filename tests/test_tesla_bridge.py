"""Offline checks for the Project 1 Tesla bridge and its Compass comparison."""
from __future__ import annotations

from copy import deepcopy
from datetime import date

import pytest

import tesla_bridge


def _project() -> dict:
    """Provide comparable Tesla inputs so materiality rules can be tested without market access."""
    return {"valuation_date": "2026-09-24", "price": {"value": 100, "as_of": "2026-09-24",
            "basis": "plain close"}, "risk_free": {"value": .05, "as_of": "2026-09-24"},
            "equity_risk_premium": {"value": .045}, "beta": {"value": 1.2, "method": "bottom-up"},
            "cost_of_equity": .104, "wacc": .103, "units": "USD millions except per-share",
            "share_count_millions": {"value": 3540, "as_of": "2026-06-30",
                                      "basis": "diluted shares"},
            "base_fcfe_value_per_share": 29.0495,
            "base_fcff_value_per_share": 27.2214,
            "cases": {"Base": 29.0495, "Bull": 87.8325, "Bear": 4.1573,
                      "Recession / downside": 3.0212}}


def _compass() -> dict:
    """Provide matching Compass inputs before one named material difference is introduced."""
    result = deepcopy(_project())
    result["scenario_names"] = ["base", "high", "low"]
    return result


def test_unchanged_saved_output_matches_real_offline_project_one_run():
    """The submitted seed model must reproduce its own saved output before it is shown as primary."""
    assert tesla_bridge.project_one_result()["matches_saved_output"] is True


def test_changed_saved_value_is_a_mismatch(monkeypatch):
    """A changed value must fail reproducibility because saved valuations are a review control."""
    saved = tesla_bridge._saved()
    computed = tesla_bridge._saved_values(deepcopy(saved))
    computed["beta"] = "not available"
    saved["base_case"]["value_per_share"] += .0001
    monkeypatch.setattr(tesla_bridge, "_saved", lambda: saved)
    monkeypatch.setattr(tesla_bridge, "_computed", lambda: computed)
    assert tesla_bridge.project_one_result()["comparison"]["base_fcfe_value_per_share"]["match"] is False


def test_extra_metadata_does_not_make_a_market_record_mismatch():
    """Transport metadata does not change an economic price or yield observation."""
    saved = {"value": 100, "as_of": "2026-09-24", "source": "seed"}
    computed = {**saved, "type": "history"}
    assert tesla_bridge._record_comparison(saved, computed)["match"] is True


def test_missing_beta_is_not_available_and_is_not_counted_as_a_match(monkeypatch):
    """An omitted beta must remain visible rather than being treated as equal to another omitted beta."""
    computed = tesla_bridge._saved_values(tesla_bridge._saved())
    computed["beta"] = "not available"
    monkeypatch.setattr(tesla_bridge, "_computed", lambda: computed)
    result = tesla_bridge.project_one_result()
    assert result["comparison"]["beta"]["match"] == "not available"
    assert result["matches_saved_output"] is True


@pytest.mark.parametrize(
    ("name", "project_change", "compass_change"),
    [
        ("valuation_date", "2026-09-24", "2026-09-30"),
        ("price", 100, 101.1),
        ("risk_free", .05, .0511),
        ("equity_risk_premium", .045, .046),
        ("beta", 1.2, 1.3),
        ("units", "USD millions except per-share", "USD thousands except per-share"),
        ("share_count_millions", "diluted shares", "basic shares"),
    ],
)
def test_each_material_difference_rule(name, project_change, compass_change):
    """Every stated materiality rule must flag its own input without changing either model value."""
    project = _project()
    compass = _compass()
    if name == "valuation_date":
        project[name] = project_change
        compass[name] = compass_change
        row = tesla_bridge._comparison_rows(project, compass)[name]
    elif name == "share_count_millions":
        project[name]["basis"] = project_change
        compass[name]["basis"] = compass_change
        row = tesla_bridge._comparison_rows(project, compass)[name]
    elif name in {"price", "risk_free", "equity_risk_premium", "beta"}:
        project[name]["value"] = project_change
        compass[name]["value"] = compass_change
        row = tesla_bridge._comparison_rows(project, compass)[name]
    else:
        project[name] = project_change
        compass[name] = compass_change
        row = tesla_bridge._comparison_rows(project, compass)[name]
    assert row["material"] is True


def test_compatible_is_false_when_one_difference_is_material(monkeypatch):
    """One material input gap makes models incompatible even if their other reported inputs agree."""
    project = _project()
    compass = _compass()
    compass["price"]["value"] = 102
    monkeypatch.setattr(tesla_bridge, "project_one_result", lambda: {"computed": project})
    monkeypatch.setattr(tesla_bridge, "_compass_inputs", lambda result, cutoff: compass)
    result = tesla_bridge.bridge({"status": "not_suitable"}, date(2026, 9, 24))
    assert result["compatible"] is False


def test_tsla_keeps_project_one_primary_when_basic_dcf_is_not_suitable(monkeypatch):
    """A declined generic DCF cannot replace the completed company-specific Project 1 valuation."""
    project = _project()
    monkeypatch.setattr(tesla_bridge, "project_one_result", lambda: {"computed": project})
    monkeypatch.setattr(tesla_bridge.dcf_data, "price_file", lambda ticker, as_of: {
        "prices": [{"date": "2026-09-24", "close": 100}],
    })
    monkeypatch.setattr(tesla_bridge.dcf, "_rates", lambda as_of: (
        {"GS10": .05, "BAA": .06}, {"GS10": "2026-09-24", "BAA": "2026-09-24"}, None,
    ))
    result = tesla_bridge.bridge({"status": "not_suitable", "reason": "not enough history",
                                  "review_required": True, "review_reasons": ["check shares"],
                                  "warnings": ["basic model declined"]}, tesla_bridge.TESLA_DATE)
    assert result["status"] == "ok"
    assert result["primary"]["model"] == "Project 1 Tesla model"
    assert (result["primary"]["base_fcfe_value_per_share"], result["primary"]["base_fcff_value_per_share"]) == (project["base_fcfe_value_per_share"], project["base_fcff_value_per_share"])
    assert result["compass_basic_dcf"]["status"] == "not_suitable"
    assert result["price"] == result["compass_price"]
    assert result["compass_price"]["value"] == 100
    assert result["compass_price"]["date"] == "2026-09-24"
    assert result["review_required"] is True
    assert result["review_reasons"] == ["check shares"]


def test_failed_project_one_run_is_data_unavailable(monkeypatch):
    """Tesla is unavailable when its primary model cannot run, not substituted with the basic DCF."""
    def failed_project_one():
        raise OSError("offline seed data missing")

    monkeypatch.setattr(tesla_bridge, "project_one_result", failed_project_one)
    result = tesla_bridge.bridge({"status": "ok"}, tesla_bridge.TESLA_DATE)
    assert result["status"] == "data_unavailable"
    assert result["ticker"] == "TSLA"
    assert result["reason"] == "offline seed data missing"
