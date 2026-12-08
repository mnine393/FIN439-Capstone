"""Regression coverage for the committee recommendation and its tested mix."""
from __future__ import annotations

import pandas as pd
import pytest

import recommendation
from backtest import run_backtest
from mandate import BENCHMARK_WEIGHTS


def revised_bounds(**changes):
    """Copy numeric limits so each policy-error test changes only one approved range."""
    bounds = dict(recommendation.ALLOCATION_BOUNDS)
    bounds.update(changes)
    return bounds


def test_current_recommendation_obeys_meridian_rules():
    """The submitted recommendation must remain inside every non-return mandate rule."""
    assert recommendation.recommendation_problems() == []


def test_vt_upper_limit_above_cap_is_reported():
    """A stated 65% VT limit is a policy error even before an allocation reaches it."""
    problems = recommendation.recommendation_problems(bounds=revised_bounds(VT=(.55, .65)))
    assert any("VT" in problem and "60% cap" in problem for problem in problems)


def test_target_that_does_not_total_100_percent_is_reported():
    """A target must fully invest the endowment before it can be approved."""
    target = dict(recommendation.TARGET_ALLOCATION)
    target["VT"] = .59
    problems = recommendation.recommendation_problems(target=target)
    assert any("recommended target" in problem and "Weights sum to 100%" in problem for problem in problems)


def test_range_below_reserve_requirement_is_reported():
    """Every permitted range corner needs enough liquid reserve for four payouts."""
    problems = recommendation.recommendation_problems(bounds=revised_bounds(SGOV=(0.0, .02), IEF=(0.0, .02),
                                                                              USIG=(0.0, None)))
    assert any("At least 3% in SGOV + IEF" in problem for problem in problems)


def test_recommendation_text_uses_the_numeric_cap():
    """Committee-facing range and trigger text must show the approved 60% ceiling."""
    text = " ".join((recommendation.ALLOCATION_RANGE, *recommendation.TRIGGERS))
    assert "60%" in text
    assert "65%" not in text


def test_percentage_keeps_a_needed_decimal_without_adding_one_to_whole_percentages():
    """Committee text must not round a 57.5% policy limit to the wrong whole percent."""
    assert recommendation.percentage(.575) == "57.5%"


def test_percentage_rounds_binary_floats_before_removing_the_zero_decimal():
    """Committee ranges must not expose binary floating-point tails in visible output."""
    values = (.03, .07, .29, .32, .37, .42, .55, .57, .575, .60)
    expected = ("3%", "7%", "29%", "32%", "37%", "42%", "55%", "57%", "57.5%", "60%")
    assert tuple(recommendation.percentage(value) for value in values) == expected
    assert recommendation.percentage(.60) == "60%"


def test_corner_with_sgov_at_its_limit_is_checked():
    """A true corner can have SGOV, rather than VT, as the balancing fund."""
    corners = recommendation.permitted_corner_mixes()
    assert any(mix == pytest.approx({"SGOV": .03, "IEF": .37, "USIG": 0.0, "VT": .60}) for mix in corners)


def test_mandate_breach_visible_only_at_sgov_balancing_corner_is_reported():
    """Corner enumeration catches a fund-cap breach even when the old free-fund method missed it."""
    from mandate import Mandate
    mandate = Mandate("test", 1, maximum_fund_weight=.59)
    problems = recommendation.recommendation_problems(mandate=mandate)
    assert any("permitted range corner" in problem and "No fund above 59%" in problem for problem in problems)


def test_committee_ask_uses_the_target_return_gap():
    """The ask is derived from the engine values rather than a typed benchmark shortfall."""
    assert "0.4 points" in recommendation.committee_ask(.0735, .0698)


def test_committee_ask_names_the_recommended_target_and_keeps_two_decimal_objective():
    """The approval request must describe the real 60/37/3 target rather than a 60/40 shorthand."""
    assert recommendation.committee_ask(.0735, .0698) == (
        "Approve the recommended target (VT 60%, IEF 37%, SGOV 3%) within these ranges, adopt Compass for "
        "monitoring, and decide whether to accept the recommended target's expected shortfall of about 0.4 "
        "points against the 7.35% objective or revisit the target or the payout"
    )


def test_optional_fixed_mix_preserves_existing_backtest_rows():
    """Adding the recommendation must not alter the established three-strategy backtest."""
    returns = pd.read_csv("data/monthly_returns.csv")
    baseline = run_backtest(returns)
    extra = run_backtest(returns, fixed_mix=(.03, .37, 0.0, .60))
    baseline_summary = baseline["summary"].set_index("portfolio")
    extra_summary = extra["summary"].set_index("portfolio").loc[baseline_summary.index]
    pd.testing.assert_frame_equal(baseline_summary, extra_summary)
    for name, history in baseline["histories"].items():
        pd.testing.assert_frame_equal(history, extra["histories"][name])


def test_fixed_benchmark_mix_matches_benchmark_backtest_row():
    """The optional fixed-mix path uses the same rebalancing and cost formula as 60/40."""
    returns = pd.read_csv("data/monthly_returns.csv")
    result = run_backtest(returns, fixed_mix=(0.0, .40, 0.0, .60))
    summary = result["summary"].set_index("portfolio")
    assert summary.loc["Fixed mix"].to_numpy() == pytest.approx(summary.loc["60/40 benchmark"].to_numpy())
    pd.testing.assert_frame_equal(result["histories"]["Fixed mix"], result["histories"]["60/40 benchmark"])
