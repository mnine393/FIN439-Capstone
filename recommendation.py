"""Committee recommendation settings and mandate-consistency checks."""
from __future__ import annotations

from itertools import product

from mandate import FUNDS, MERIDIAN, Mandate, TOLERANCE


TARGET_ALLOCATION = {
    "SGOV": .03,
    "IEF": .37,
    "USIG": 0.0,
    "VT": .60,
}
ALLOCATION_BOUNDS = {
    "SGOV": (.03, None),
    "IEF": (.32, .42),
    "USIG": (0.0, 0.0),
    "VT": (.55, .60),
}


def percentage(value: float) -> str:
    """Format weights so committee limits match the numeric portfolio settings."""
    percent = round(value * 100, 1)
    return f"{percent:.0f}%" if percent.is_integer() else f"{percent:.1f}%"


def allocation_range_text(bounds=ALLOCATION_BOUNDS) -> str:
    """Describe numeric limits so rebalance policy cannot drift from approved ranges."""
    pieces = []
    for fund in ("VT", "IEF", "SGOV", "USIG"):
        lower, upper = bounds[fund]
        if lower == upper:
            pieces.append(f"{fund} {percentage(lower)}")
        elif upper is None:
            pieces.append(f"{fund} at least {percentage(lower)}")
        else:
            pieces.append(f"{fund} {percentage(TARGET_ALLOCATION[fund])} ({percentage(lower)} to {percentage(upper)})")
    return ", ".join(pieces)


def rebalance_trigger_text(bounds=ALLOCATION_BOUNDS) -> str:
    """State rebalance thresholds from numeric ranges to protect mandate compliance."""
    vt_lower, _ = bounds["VT"]
    sgov_lower, _ = bounds["SGOV"]
    cap = MERIDIAN.maximum_fund_weight
    return (f"Rebalance when VT leaves {percentage(vt_lower)} to {percentage(cap)}, "
            f"VT goes above the {percentage(cap)} cap, or SGOV falls below {percentage(sgov_lower)}")


def permitted_corner_mixes(bounds=ALLOCATION_BOUNDS) -> list[dict[str, float]]:
    """Return feasible range corners because every allowed allocation must obey the mandate."""
    mixes = []
    for balancing_fund in FUNDS:
        fixed_funds = tuple(fund for fund in FUNDS if fund != balancing_fund)
        endpoints = []
        for fund in fixed_funds:
            lower, upper = bounds[fund]
            endpoints.append((lower,) if upper is None else (lower, upper))
        for choices in product(*endpoints):
            mix = dict(zip(fixed_funds, choices))
            mix[balancing_fund] = 1.0 - sum(mix.values())
            if all(mix[fund] >= bounds[fund][0] - TOLERANCE and
                   (bounds[fund][1] is None or mix[fund] <= bounds[fund][1] + TOLERANCE)
                   for fund in FUNDS):
                candidate = {fund: mix[fund] for fund in FUNDS}
                if not any(all(abs(candidate[fund] - seen[fund]) <= TOLERANCE for fund in FUNDS)
                           for seen in mixes):
                    mixes.append(candidate)
    return mixes


def committee_ask(objective: float, target_expected_return: float) -> str:
    """State the target's computed return gap so the committee sees the actual trade-off."""
    shortfall = max(0.0, objective - target_expected_return)
    target = ", ".join(f"{fund} {percentage(TARGET_ALLOCATION[fund])}" for fund in ("VT", "IEF", "SGOV"))
    return (f"Approve the recommended target ({target}) within these ranges, adopt Compass for monitoring, and decide whether to accept "
            f"the recommended target's expected shortfall of about {shortfall * 100:.1f} points against the "
            f"{objective * 100:.2f}% objective or revisit the target or the payout")


def recommendation_problems(mandate: Mandate = MERIDIAN, *, target=TARGET_ALLOCATION,
                            bounds=ALLOCATION_BOUNDS) -> list[str]:
    """Find policy conflicts before approval, excluding the intentionally missed return objective."""
    problems = []
    for fund in FUNDS:
        lower, upper = bounds[fund]
        if lower > (upper if upper is not None else 1.0) + TOLERANCE:
            problems.append(f"{fund} has a lower limit above its upper limit.")
        if mandate.maximum_fund_weight is not None and upper is not None and upper > mandate.maximum_fund_weight + TOLERANCE:
            problems.append(f"{fund} stated upper limit of {percentage(upper)} exceeds the {percentage(mandate.maximum_fund_weight)} cap.")
    corners = permitted_corner_mixes(bounds)
    if not corners:
        problems.append("No allocation within the stated ranges sums to 100%.")
    checks = [("recommended target", target)]
    checks.extend(("permitted range corner", mix) for mix in corners)
    for label, mix in checks:
        rules = mandate.check(mix, {"expected_return": 0.0}, 0.0)
        for rule in rules:
            if rule["rule"].startswith("Return at least"):
                continue
            if not rule["pass"]:
                problems.append(f"The {label} fails mandate rule: {rule['rule']}.")
    return list(dict.fromkeys(problems))


ACTION = "Reject the optimizer; hold the 60/40 benchmark"
ALLOCATION_RANGE = allocation_range_text()
CONDITIONS = ("Adopt Compass as the committee's quarterly testing and monitoring tool; re-run it every quarter "
              "with the newest data")
TRIGGERS = [
    rebalance_trigger_text(),
    "Committee review if inflation as known moves the objective by more than 1 point",
    "Committee review if the portfolio falls below $90 million",
    "Reconsider the optimizer only if it beats the 60/40 benchmark in the backtest and the stop condition clears",
]
COMMITTEE_ASK = committee_ask(.0735, .0698)
