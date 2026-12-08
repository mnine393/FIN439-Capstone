"""Point-in-time source selection for conservative company DCF inputs."""
from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import time
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

PRICE_DIRECTORY = Path("data") / "valuation_prices"
SEC_DIRECTORY = Path("data") / "screens"
UNEQUAL_SHARE_CLASSES = {"BRK-A", "BRK-B"}
MULTI_CLASS_WARNINGS = {"GOOG", "GOOGL"}
CASH_TAGS = ["MarketableSecuritiesCurrent", "ShortTermInvestments",
             "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "DebtSecuritiesCurrent"]
FLOW_TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "operating_income": ["OperatingIncomeLoss"],
    "pretax_income": [
                       "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                       "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "income_tax": ["IncomeTaxExpenseBenefit"],
    "diluted_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
}
OPERATING_INCOME_TAGS = {
    "nonoperating_income": ["NonoperatingIncomeExpense"],
    "cost_of_revenue": ["CostOfGoodsAndServicesSold", "CostOfRevenue"],
    "selling_general_and_administrative": ["SellingGeneralAndAdministrativeExpense"],
    "research_and_development": ["ResearchAndDevelopmentExpense"],
}
EQUITY_TAGS = ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
NCI_TAGS = ["MinorityInterest", "MinorityInterestInConsolidatedEntity"]
DEBT_TAGS = ["DebtLongtermAndShorttermCombinedAmount", "DebtCurrent", "LongTermDebtCurrent",
             "LongTermDebtNoncurrent", "LongTermDebt", "ShortTermBorrowings", "CommercialPaper"]


def _open(request):
    """Bound source calls so a broken download remains unavailable data, not a finance conclusion."""
    return urlopen(request, timeout=30)


def _is_sec_url(url: str) -> bool:
    """Send an SEC contact only to an encrypted genuine SEC host."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and (host == "sec.gov" or host.endswith(".sec.gov"))


def _sec_headers(url: str) -> dict[str, str]:
    """Require an SEC contact only when an SEC filing download is necessary."""
    if not _is_sec_url(url):
        raise ValueError("SEC contact may be sent only to an HTTPS sec.gov address")
    contact = os.environ.get("SEC_USER_AGENT")
    if not contact:
        raise OSError("set SEC_USER_AGENT to a contact name and email before downloading from sec.gov")
    return {"User-Agent": contact}


def _headers_for(url: str) -> dict[str, str]:
    """Use a generic market-data header so personal contact data stays within SEC requests."""
    return _sec_headers(url) if _is_sec_url(url) else {"User-Agent": "Mozilla/5.0"}


def _request_json(url: str, headers: dict[str, str] | None = None) -> dict:
    """Retry transport errors briefly because unavailable source data is not an unsuitable company."""
    request = Request(url, headers=headers or _headers_for(url))
    last_error = None
    for attempt in range(3):
        try:
            response = _open(request)
            if isinstance(response, bytes):
                return json.loads(response.decode("utf-8"))
            with response:
                return json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError) as error:
            last_error = error
            if attempt < 2:
                time.sleep(.5)
    raise OSError(f"download failed for {url}: {last_error}")


def _metadata_path(path: Path) -> Path:
    """Keep downloaded-on proof beside the source filing without changing it."""
    return path.with_suffix(path.suffix + ".meta.json")


def _saved_sec_coverage(payload: dict, kind: str) -> date | None:
    """Infer facts coverage from filing dates because public timing determines valid DCF inputs."""
    if kind == "submissions":
        return date.max
    filed = []
    for tag in payload.get("facts", {}).get("us-gaap", {}).values():
        for rows in tag.get("units", {}).values():
            filed.extend(row.get("filed") for row in rows if row.get("filed"))
    return max(map(date.fromisoformat, filed)) if filed else None


def sec_file(cik: str, kind: str, as_of: date | None = None) -> dict:
    """Use saved SEC data only when a filing or sidecar date proves coverage through as_of."""
    if kind == "facts":
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        path = SEC_DIRECTORY / f"companyfacts_{cik}.json"
    else:
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        path = SEC_DIRECTORY / f"submissions_{cik}.json"
    proven = "no saved copy"
    if path.exists():
        payload = json.loads(path.read_text(encoding="utf-8"))
        coverage = _saved_sec_coverage(payload, kind)
        metadata = _metadata_path(path)
        if metadata.exists():
            coverage = date.fromisoformat(json.loads(metadata.read_text(encoding="utf-8"))["downloaded_on"])
        if as_of is None or coverage is not None and coverage >= as_of:
            return payload
        proven = coverage.isoformat() if coverage else "no date"
    try:
        payload = _request_json(url)
    except OSError as error:
        message = f"SEC {kind} data unavailable; saved copy is proven through {proven}: {error}"
        raise OSError(message) from error
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    _metadata_path(path).write_text(json.dumps({"downloaded_on": date.today().isoformat()}), encoding="utf-8")
    return payload


def _six_year_start(as_of: date) -> date:
    """Request six prior years plus a month because beta needs sixty completed monthly observations."""
    try:
        six_years_earlier = as_of.replace(year=as_of.year - 6)
    except ValueError:
        six_years_earlier = as_of.replace(year=as_of.year - 6, day=28)
    return six_years_earlier.fromordinal(six_years_earlier.toordinal() - 31)


def _price_window(as_of: date) -> tuple[date, datetime]:
    """Bound the Yahoo request so its response remains daily rather than an undisclosed monthly series."""
    return _six_year_start(as_of), datetime.now(timezone.utc)


def _price_dates(payload: dict, as_of: date) -> list[date]:
    """Require a current close because stale market equity would distort the capital structure."""
    dates = []
    for row in payload.get("prices", []):
        if row.get("date") and row.get("close") is not None:
            day = date.fromisoformat(row["date"])
            if day <= as_of:
                dates.append(day)
    return dates


def _saved_price_is_usable(payload: dict, as_of: date) -> bool:
    """Reuse prices only when saved proof covers beta history and current market equity."""
    window = payload.get("requested_window", {})
    start = window.get("period1")
    if payload.get("granularity") != "1d" or not start or not window.get("period2"):
        return False
    if _daily_gap(payload.get("prices", [])):
        return False
    if date.fromisoformat(start) > _six_year_start(as_of):
        return False
    covered = _price_dates(payload, as_of)
    return bool(covered) and (as_of - max(covered)).days <= 10


def _daily_gap(prices: list[dict]) -> bool:
    """Reject sparse observations because monthly prices cannot support daily price freshness or beta."""
    days = sorted({date.fromisoformat(row["date"]) for row in prices})
    return any((later - earlier).days > 7 for earlier, later in zip(days, days[1:]))


def _require_daily_prices(meta: dict, prices: list[dict]) -> None:
    """Accept only Yahoo daily observations so price freshness and adjusted-return beta are comparable."""
    granularity = meta.get("dataGranularity")
    if granularity != "1d" or _daily_gap(prices):
        raise OSError(f"Yahoo returned {granularity} prices, not daily")


def _yahoo_prices(result: dict, zone: ZoneInfo) -> list[dict]:
    """Keep Yahoo plain closes for market equity and adjusted closes only for total-return beta."""
    closes = result.get("indicators", {}).get("quote", [{}])[0].get("close", [])
    adjusted = result.get("indicators", {}).get("adjclose", [{}])[0].get("adjclose", [])
    prices = []
    for index, (stamp, close) in enumerate(zip(result.get("timestamp", []), closes)):
        if close is not None:
            day = datetime.fromtimestamp(stamp, timezone.utc).astimezone(zone).date().isoformat()
            adjclose = adjusted[index] if index < len(adjusted) else None
            prices.append({"date": day, "close": float(close), "adjclose": adjclose})
    if not prices:
        raise OSError("Yahoo returned no valid plain-close prices")
    return prices


def _yahoo_splits(result: dict, zone: ZoneInfo) -> list[dict]:
    """Retain splits because filing-date shares need adjustment to the downloaded market-price basis."""
    splits = []
    for stamp, split in result.get("events", {}).get("splits", {}).items():
        numerator = split.get("numerator")
        denominator = split.get("denominator")
        if numerator and denominator:
            day = datetime.fromtimestamp(int(stamp), timezone.utc).astimezone(zone).date().isoformat()
            splits.append({"date": day, "numerator": numerator, "denominator": denominator})
    return splits


def price_file(ticker: str, as_of: date | None = None) -> dict:
    """Load only proven daily Yahoo prices or cache a bounded daily window for valuation and beta."""
    cutoff = as_of or date.today()
    path = PRICE_DIRECTORY / f"{ticker}.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if _saved_price_is_usable(saved, cutoff):
            return saved
    start, downloaded_at = _price_window(cutoff)
    symbol = quote(ticker, safe=".-")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    start_time = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
    url += f"?period1={int(start_time.timestamp())}&period2={int(downloaded_at.timestamp())}"
    url += "&interval=1d&events=div%2Csplits&includeAdjustedClose=true"
    chart = _request_json(url, {"User-Agent": "Mozilla/5.0"}).get("chart", {})
    result = chart.get("result", [None])[0]
    if not result:
        raise OSError("Yahoo returned no chart result")
    meta = result.get("meta", {})
    zone = ZoneInfo(str(meta.get("exchangeTimezoneName", "UTC")))
    prices = _yahoo_prices(result, zone)
    _require_daily_prices(meta, prices)
    if str(meta.get("currency", "")) != "USD":
        raise ValueError("Yahoo price currency is not USD")
    payload = {
        "prices": prices,
        "splits": _yahoo_splits(result, zone),
        "currency": "USD",
        "instrument_type": meta.get("instrumentType"),
        "granularity": meta.get("dataGranularity"),
        "requested_window": {
            "period1": start.isoformat(),
            "period2": downloaded_at.isoformat(),
        },
        "downloaded_at": downloaded_at.isoformat(),
    }
    PRICE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def _source(tag: str, value) -> dict:
    """Retain every filing source attribute because each DCF input must be auditable."""
    return dict(value) if isinstance(value, dict) else {"tag": tag, "value": value}


def _amount(item: dict) -> float:
    """Read a numeric source amount only after preserving its provenance dictionary."""
    return float(item["value"])


def _same_date(parts: list[dict]) -> bool:
    """Refuse mixed balance dates because a capital total needs one economic point in time."""
    return len({item.get("period_end") for item in parts if item.get("period_end")}) <= 1


def _different(left: float, right: float, limit: float = .01) -> bool:
    """Compare totals safely even when a company reports zero debt."""
    scale = max(abs(left), abs(right))
    return abs(left - right) > (scale * limit if scale else 0)


def _rule(name: str, tags: list[str], values: dict) -> dict | None:
    """Construct a debt rule only from reported labels dated at one balance-sheet point."""
    if not all(tag in values for tag in tags):
        return None
    parts = [_source(tag, values[tag]) for tag in tags]
    if not _same_date(parts):
        return {"status": "not_suitable", "reason": "debt labels have mixed balance dates"}
    return {"rule": name, "parts": parts, "value": sum(_amount(part) for part in parts)}


def _long_term_includes_current(history: dict[str, dict]) -> bool:
    """Require a same-filing-year reconciliation before LongTermDebt can replace its components."""
    long = history.get("LongTermDebt", {})
    current = history.get("LongTermDebtCurrent", {})
    noncurrent = history.get("LongTermDebtNoncurrent", {})
    for end in set(long) & set(current) & set(noncurrent):
        pieces = _amount(_source("current", current[end])) + _amount(_source("noncurrent", noncurrent[end]))
        if not _different(_amount(_source("long", long[end])), pieces, .001):
            return True
    return False


def choose_debt(values: dict, history: dict[str, dict] | None = None) -> dict:
    """Choose one documented debt total without adding overlapping current borrowing labels."""
    rules = []
    for name, tags in (("DebtLongtermAndShorttermCombinedAmount", ["DebtLongtermAndShorttermCombinedAmount"]),
                       ("DebtCurrent + LongTermDebtNoncurrent", ["DebtCurrent", "LongTermDebtNoncurrent"])):
        candidate = _rule(name, tags, values)
        if candidate:
            rules.append(candidate)
    short = "ShortTermBorrowings" if "ShortTermBorrowings" in values else None
    short = short or ("CommercialPaper" if "CommercialPaper" in values else None)
    tags = ["LongTermDebtCurrent", "LongTermDebtNoncurrent"] + ([short] if short else [])
    candidate = _rule(" + ".join(tags), tags, values)
    if candidate:
        candidate["missing_short"] = short is None
        rules.append(candidate)
    if short and _long_term_includes_current(history or {}):
        candidate = _rule("LongTermDebt + " + short, ["LongTermDebt", short], values)
        if candidate:
            rules.append(candidate)
    invalid = next((item for item in rules if item.get("status") == "not_suitable"), None)
    if invalid:
        return invalid
    if not rules:
        leases = sorted(tag for tag in values if "Lease" in tag)
        reason = "only lease labels are usable: " + ", ".join(leases)
        if not leases:
            reason = "no usable debt labels were reported"
        return {"status": "not_suitable", "reason": reason}
    selected = rules[0]
    alternatives = [{"rule": item["rule"], "value": item["value"]} for item in rules[1:]]
    reasons = []
    if selected.get("missing_short"):
        reasons.append("short-term borrowing was not reported under a checked label")
    if any(_different(selected["value"], item["value"]) for item in alternatives):
        reasons.append("applicable debt rules differ by more than 1%: " + str(alternatives))
    return {"status": "ok", "value": selected["value"], "rule": selected["rule"], "parts": selected["parts"],
            "review_required": bool(reasons), "review_reasons": reasons,
            "warnings": ["leases are left out of debt"], "alternative_totals": alternatives}


def choose_cash(values: dict) -> dict:
    """Include cash and one current-investment label while leaving restricted cash outside valuation cash."""
    if "CashAndCashEquivalentsAtCarryingValue" not in values:
        return {"status": "not_suitable", "reason": "CashAndCashEquivalentsAtCarryingValue is missing"}
    investment = next((tag for tag in CASH_TAGS if tag in values), None)
    cash = values["CashAndCashEquivalentsAtCarryingValue"]
    parts = [_source("CashAndCashEquivalentsAtCarryingValue", cash)]
    reported_investments = [_source(tag, values[tag]) for tag in CASH_TAGS if tag in values]
    if not _same_date(parts + reported_investments):
        return {"status": "not_suitable", "reason": "cash and investments have mixed balance dates"}
    if investment:
        parts.append(_source(investment, values[investment]))
    reason = "current investments were not reported under a checked label"
    return {"status": "ok", "value": sum(_amount(part) for part in parts), "parts": parts,
            "review_required": investment is None, "review_reasons": [reason] if investment is None else [],
            "warnings": [reason] if investment is None else []}


def choose_equity(values: dict) -> dict:
    """Separate noncontrolling interest from equity so consolidated ownership is never counted twice."""
    stock = values.get("StockholdersEquity")
    combined = values.get("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")
    nci = values.get("noncontrolling_interest")
    if stock is None and combined is None:
        return {"status": "not_suitable", "reason": "no usable equity label was reported"}
    equity = _source("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", combined)
    if combined is None:
        equity = _source("StockholdersEquity", stock)
    nci_item = _source("noncontrolling_interest", nci)
    if nci is None:
        nci_item = {"value": 0, "tag": "not_reported"}
    reasons = []
    review = False
    if stock is not None and combined is not None and nci is not None:
        difference = _amount(_source("combined", combined)) - _amount(_source("stock", stock))
        if _different(difference, _amount(nci_item)):
            review = True
            reasons.append("equity-label difference does not agree with reported noncontrolling interest")
    equal_labels = stock is not None and combined is not None
    if equal_labels:
        equal_labels = not _different(_amount(_source("stock", stock)), _amount(_source("combined", combined)))
    if nci is None and (combined is None or equal_labels):
        reasons.append("noncontrolling interest not reported, treated as zero")
    if stock is None and combined is not None:
        review = True
        reasons.append("only combined equity is reported, so noncontrolling interest cannot be checked")
    if not _same_date([equity, nci_item]):
        return {"status": "not_suitable", "reason": "equity and noncontrolling interest have mixed balance dates"}
    return {"status": "ok", "equity": equity, "noncontrolling_interest": nci_item,
            "review_required": review, "review_reasons": reasons, "warnings": []}


def consecutive_fiscal_ends(ends: list[str]) -> list[str]:
    """Keep the most recent continuous 52-or-53-week fiscal sequence after a reporting gap."""
    runs = []
    run = []
    for end in sorted(set(ends)):
        if run and not 350 <= (date.fromisoformat(end) - date.fromisoformat(run[-1])).days <= 380:
            runs.append(run)
            run = []
        run.append(end)
    if run:
        runs.append(run)
    return runs[-1] if runs else []


def _tag_facts(facts: dict, tag: str, cutoff: date, instant: bool, units: set[str]) -> dict:
    """Keep annual 10-K facts public by cutoff and retain value, unit, timing, filing, accession, and tag."""
    selected = {}
    rows_by_unit = facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {})
    for unit, rows in rows_by_unit.items():
        if unit.upper() not in units:
            continue
        for row in rows:
            if row.get("form") != "10-K" or not row.get("end") or not row.get("filed"):
                continue
            if date.fromisoformat(row["filed"]) > cutoff:
                continue
            days = 0
            if not instant and row.get("start"):
                days = (date.fromisoformat(row["end"]) - date.fromisoformat(row["start"])).days
            if instant and row.get("start") or not instant and not 350 <= days <= 380:
                continue
            item = {"value": row["val"], "unit": unit, "period_end": row["end"], "filing_date": row["filed"],
                    "accession_number": row.get("accn"), "tag": tag}
            old = selected.get(row["end"])
            candidate_key = (item["filing_date"], item["accession_number"] or "")
            old_key = (old["filing_date"], old["accession_number"] or "") if old else None
            if old is None or candidate_key > old_key:
                selected[row["end"]] = item
    return selected


def _facts(facts: dict, tags: list[str], cutoff: date, instant: bool = False, shares: bool = False) -> dict:
    """Apply preferred XBRL labels before filing recency, accepting shares only in the shares unit."""
    units = {"SHARES"} if shares else {"USD"}
    selected = {}
    for tag in tags:
        for end, item in _tag_facts(facts, tag, cutoff, instant, units).items():
            selected.setdefault(end, item)
    return selected


def _common(values: dict, names: list[str]) -> tuple[str | None, dict]:
    """Find a shared fiscal flow end so growth, margins, taxes, and shares describe one business year."""
    ends = set.intersection(*(set(values[name]) for name in names)) if names else set()
    if not ends:
        return None, {}
    end = max(ends)
    return end, {name: values[name][end] for name in names}


def _flow_parts_match_period(parts: list[dict], period_end: str) -> bool:
    """Keep income-statement parts in one fiscal year so a derived margin is economically meaningful."""
    return all(part.get("period_end") == period_end for part in parts)


def _derived_operating_income(
    rule: str,
    formula: str,
    parts: list[dict],
    value: float,
) -> dict:
    """Preserve component sources because derived operating income needs 10-K statement review."""
    latest_filing = max(part.get("filing_date", "") for part in parts)
    return {
        "value": value,
        "unit": "USD",
        "period_end": parts[0]["period_end"],
        "filing_date": latest_filing,
        "accession_number": None,
        "tag": "derived_operating_income",
        "rule": rule,
        "formula": formula,
        "parts": parts,
        "review_required": True,
        "review_reasons": [
            f"operating income was derived as {formula} and must be checked against "
            "the income statement in the 10-K"
        ],
    }


def _reported_operating_income(source: dict) -> dict:
    """Use reported operating income without review because the issuer supplied the statement subtotal."""
    selected = dict(source)
    selected["rule"] = "A: OperatingIncomeLoss"
    selected["parts"] = [dict(source)]
    selected["review_required"] = False
    selected["review_reasons"] = []
    return selected


def _rule_b_operating_income(period_end: str, values: dict[str, dict]) -> dict | None:
    """Subtract nonoperating income or expense from pretax income to estimate operating income."""
    pretax = values["pretax_income"].get(period_end)
    nonoperating = values["nonoperating_income"].get(period_end)
    parts = [part for part in (pretax, nonoperating) if part is not None]
    if len(parts) != 2 or not _flow_parts_match_period(parts, period_end):
        return None
    formula = "pretax income minus NonoperatingIncomeExpense"
    return _derived_operating_income(
        "B: pretax income minus NonoperatingIncomeExpense",
        formula,
        parts,
        _amount(pretax) - _amount(nonoperating),
    )


def _rule_c_operating_income(period_end: str, values: dict[str, dict]) -> dict | None:
    """Build operating income only when reported income-statement costs share a fiscal year."""
    revenue = values["revenue"].get(period_end)
    cost = values["cost_of_revenue"].get(period_end)
    selling = values["selling_general_and_administrative"].get(period_end)
    research = values["research_and_development"].get(period_end)
    parts = [part for part in (revenue, cost, selling, research) if part is not None]
    if revenue is None or cost is None or selling is None:
        return None
    if not _flow_parts_match_period(parts, period_end):
        return None
    formula = "revenue minus " + cost["tag"] + " minus SellingGeneralAndAdministrativeExpense"
    value = _amount(revenue) - _amount(cost) - _amount(selling)
    if research is not None:
        formula += " minus ResearchAndDevelopmentExpense"
        value -= _amount(research)
    return _derived_operating_income("C: income-statement costs", formula, parts, value)


def _operating_income_missing(values: dict[str, dict], period_end: str) -> str:
    """Name unavailable inputs so a missing operating subtotal is never silently treated as zero."""
    rule_b = []
    rule_c = []
    if period_end not in values["pretax_income"]:
        rule_b.append("pretax income")
    if period_end not in values["nonoperating_income"]:
        rule_b.append("NonoperatingIncomeExpense")
    if period_end not in values["revenue"]:
        rule_c.append("revenue")
    if period_end not in values["cost_of_revenue"]:
        rule_c.append("CostOfGoodsAndServicesSold or CostOfRevenue")
    if period_end not in values["selling_general_and_administrative"]:
        rule_c.append("SellingGeneralAndAdministrativeExpense")
    if not rule_b:
        rule_b.append("one common fiscal period")
    if not rule_c:
        rule_c.append("one common fiscal period")
    reason = "operating income is missing; rule B needs " + ", ".join(rule_b)
    return reason + "; rule C needs " + ", ".join(rule_c)


def choose_operating_income(values: dict[str, dict]) -> tuple[dict, dict[str, str]]:
    """Select reported or auditable derived operating income separately for every fiscal year."""
    ends = set()
    for items in values.values():
        ends.update(items)
    selected = {}
    missing = {}
    for period_end in sorted(ends):
        reported = values["operating_income"].get(period_end)
        if reported is not None:
            selected[period_end] = _reported_operating_income(reported)
            continue
        rule_b = _rule_b_operating_income(period_end, values)
        rule_c = _rule_c_operating_income(period_end, values)
        if rule_b is not None:
            if rule_c is not None:
                rule_b["alternatives"] = [rule_c]
                if _different(rule_b["value"], rule_c["value"], .05):
                    reason = "rules B and C differ by more than 5%; rule B was kept: "
                    reason += f"B={rule_b['value']}, C={rule_c['value']}"
                    rule_b["review_reasons"].append(reason)
            selected[period_end] = rule_b
            continue
        if rule_c is not None:
            selected[period_end] = rule_c
            continue
        missing[period_end] = _operating_income_missing(values, period_end)
    return selected, missing


def _operating_review_reasons(margin_years: list[dict]) -> list[str]:
    """Disclose derived or mixed margin rules because historical comparability affects forecast margin."""
    reasons = []
    rules = {}
    for row in margin_years:
        operating = row["operating_income"]
        rules.setdefault(operating["rule"], []).append(row["year"])
        for reason in operating["review_reasons"]:
            reasons.append(f"{row['year']}: {reason}")
    if len(rules) > 1:
        detail = "; ".join(f"{rule} for {', '.join(years)}" for rule, years in rules.items())
        reasons.append("margin history uses different operating-income rules: " + detail)
    return reasons


def _revenue_agrees(facts: dict, cutoff: date) -> bool:
    """Do not combine revenue labels unless their shared fiscal-year reports agree within 0.1 percent."""
    maps = [_tag_facts(facts, tag, cutoff, False, {"USD"}) for tag in FLOW_TAGS["revenue"]]
    for index, left in enumerate(maps):
        for right in maps[index + 1:]:
            for end in set(left) & set(right):
                if _different(_amount(left[end]), _amount(right[end]), .001):
                    return False
    return True


def checked_inputs(cik: str, as_of: date) -> dict:
    """Return one checked SEC DCF input dictionary, or an explicit unavailable or unsuitable status."""
    try:
        facts = sec_file(cik, "facts", as_of)
        submission = sec_file(cik, "submissions", as_of)
    except (OSError, RuntimeError) as error:
        return {"status": "data_unavailable", "reason": str(error)}
    if 6000 <= int(submission.get("sic") or 0) <= 6799:
        return {"status": "not_suitable", "reason": "financial SIC is outside this DCF method"}
    if not facts.get("facts", {}).get("us-gaap"):
        return {"status": "not_suitable", "reason": "missing 10-K filings"}
    if not _revenue_agrees(facts, as_of):
        return {"status": "not_suitable", "reason": "revenue labels disagree by more than 0.1%"}
    flows = {}
    for name, tags in FLOW_TAGS.items():
        if name != "operating_income":
            flows[name] = _facts(facts, tags, as_of, shares=name == "diluted_shares")
    operating_values = {
        "operating_income": _facts(facts, FLOW_TAGS["operating_income"], as_of),
        "revenue": flows["revenue"],
        "pretax_income": flows["pretax_income"],
    }
    for name, tags in OPERATING_INCOME_TAGS.items():
        operating_values[name] = _facts(facts, tags, as_of)
    flows["operating_income"], operating_missing = choose_operating_income(operating_values)
    base_flow_names = [name for name in FLOW_TAGS if name != "operating_income"]
    base_end, _ = _common(flows, base_flow_names)
    if base_end is None:
        return {"status": "not_suitable", "reason": "required flows lack one common fiscal period"}
    if base_end not in flows["operating_income"]:
        reason = operating_missing.get(base_end, "operating income is missing")
        return {"status": "not_suitable", "reason": reason}
    end, latest = _common(flows, list(FLOW_TAGS))
    if end is None:
        return {"status": "not_suitable", "reason": "required flows lack one common fiscal period"}
    if (as_of - date.fromisoformat(end)).days > 548:
        return {"status": "not_suitable", "reason": "latest fiscal year is more than 18 months old"}
    run = consecutive_fiscal_ends(sorted(set.intersection(*(set(item) for item in flows.values()))))
    if len(run) < 4:
        return {"status": "not_suitable", "reason": "revenue history needs three to five consecutive yearly intervals"}
    cash_tags = ["CashAndCashEquivalentsAtCarryingValue"] + CASH_TAGS
    cash_maps = {tag: _facts(facts, [tag], as_of, True) for tag in cash_tags}
    debt_maps = {tag: _facts(facts, [tag], as_of, True) for tag in DEBT_TAGS}
    equity_maps = {tag: _facts(facts, [tag], as_of, True) for tag in EQUITY_TAGS}
    nci_maps = {tag: _facts(facts, [tag], as_of, True) for tag in NCI_TAGS}
    cash = choose_cash({tag: items[end] for tag, items in cash_maps.items() if end in items})
    debt = choose_debt({tag: items[end] for tag, items in debt_maps.items() if end in items}, debt_maps)
    nci = next((items[end] for items in nci_maps.values() if end in items), None)
    equity_values = {tag: items[end] for tag, items in equity_maps.items() if end in items}
    equity = choose_equity({**equity_values, "noncontrolling_interest": nci})
    for selection in (cash, debt, equity):
        if selection["status"] != "ok":
            return selection
    parts = cash["parts"] + debt["parts"] + [equity["equity"], equity["noncontrolling_interest"]]
    if any(part.get("period_end") and part["period_end"] != end for part in parts):
        return {"status": "not_suitable", "reason": "all balance inputs must share the flow period end"}
    invested = _amount(equity["equity"]) + debt["value"] - cash["value"]
    if latest["operating_income"]["value"] <= 0 or latest["pretax_income"]["value"] <= 0 or invested <= 0:
        return {"status": "not_suitable", "reason": "operating income, pretax income, and invested capital must be positive"}
    margin_years = [
        {
            "year": item,
            "revenue": flows["revenue"][item],
            "operating_income": flows["operating_income"][item],
        }
        for item in run[-5:]
    ]
    operating_reasons = _operating_review_reasons(margin_years)
    reasons = cash["review_reasons"] + debt["review_reasons"] + equity["review_reasons"]
    reasons += operating_reasons
    warnings = cash["warnings"] + debt["warnings"]
    warnings.append("balance sheet is dated at fiscal year-end and is not rolled forward")
    warnings.append("stock-based compensation remains an expense")
    return {"status": "ok", "company": facts.get("entityName"), "fiscal_year_end": end,
            "flows": flows, "latest": latest,
            "growth_years": [{"year": item, "source": flows["revenue"][item]} for item in run[-6:]],
            "margin_years": margin_years,
            "cash": cash, "debt": debt, "equity": equity, "invested_capital": invested,
            "review_required": cash["review_required"] or debt["review_required"]
            or equity["review_required"] or bool(operating_reasons),
            "review_reasons": reasons, "warnings": warnings}


def complete_monthly_returns(rows: list[dict], as_of: date) -> dict[str, float]:
    """Use adjacent complete months only so beta cannot bridge missing market-return months."""
    by_month = {}
    for row in rows:
        day = date.fromisoformat(row["date"])
        if day <= as_of and row.get("adjclose") is not None:
            by_month[day.strftime("%Y-%m")] = (day, float(row["adjclose"]))
    months = sorted(by_month)
    if months and months[-1] == as_of.strftime("%Y-%m"):
        final = by_month[months[-1]][0]
        if as_of.day != monthrange(as_of.year, as_of.month)[1] or (as_of - final).days > 4:
            months.pop()
    returns = {}
    for prior, current in zip(months, months[1:]):
        year, month = map(int, prior.split("-"))
        expected = f"{year + (month == 12):04d}-{1 if month == 12 else month + 1:02d}"
        if current == expected:
            returns[current] = by_month[current][1] / by_month[prior][1] - 1
    return returns


def monthly_total_returns(ticker: str, as_of: date) -> dict:
    """Derive beta observations from saved adjusted closes, separate from plain-close valuation prices."""
    rows = price_file(ticker, as_of).get("prices", [])
    if not rows:
        raise OSError("no saved daily prices")
    return complete_monthly_returns(rows, as_of)
