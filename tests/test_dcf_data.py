"""Offline checks for conservative, auditable company DCF source selection."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
import os
from urllib.parse import parse_qs, urlparse

import pytest

import dcf_data
import dcf_fixtures as fixtures


def test_non_sec_requests_use_generic_header(monkeypatch):
    """Personal SEC contact details never leave the SEC host."""
    seen = []

    def fake_open(request):
        seen.append(request)
        return b'{"chart":{"result":[]}}'

    monkeypatch.setenv("SEC_USER_AGENT", "Student Name student" + "@" + "example.test")
    monkeypatch.setattr(dcf_data, "_open", fake_open)
    dcf_data._request_json("https://query1.finance.yahoo.com/test")
    assert seen[0].get_header("User-agent") == "Mozilla/5.0"
    assert "@" not in str(seen[0].header_items())


def test_saved_sec_file_works_without_contact_when_filing_proves_coverage(tmp_path, monkeypatch):
    """A saved fact with a sufficiently late filing date needs no contact or download."""
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(dcf_data, "SEC_DIRECTORY", tmp_path)
    payload = fixtures.imaginary_facts()
    path = tmp_path / "companyfacts_0000000001.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert dcf_data.sec_file("0000000001", "facts", date(2026, 2, 1)) == payload


def test_saved_sec_file_without_coverage_is_refused_with_last_date(tmp_path, monkeypatch):
    """An undated file cannot prove point-in-time availability and reports its last proven date."""
    monkeypatch.setattr(dcf_data, "SEC_DIRECTORY", tmp_path)
    path = tmp_path / "companyfacts_0000000001.json"
    path.write_text(json.dumps(fixtures.imaginary_facts()), encoding="utf-8")

    def unavailable(url, headers=None):
        raise OSError("offline")

    monkeypatch.setattr(dcf_data, "_request_json", unavailable)
    with pytest.raises(OSError, match="2026-02-15"):
        dcf_data.sec_file("0000000001", "facts", date(2026, 3, 1))


def _chart_rows(days, granularity="1d"):
    """Make daily or deliberately invalid Yahoo records without a network request."""
    timestamps = [
        int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())
        for day in days
    ]
    closes = [float(index + 100) for index in range(len(days))]
    return {
        "chart": {
            "result": [{
                "meta": {
                    "currency": "USD",
                    "instrumentType": "EQUITY",
                    "exchangeTimezoneName": "UTC",
                    "dataGranularity": granularity,
                },
                "timestamp": timestamps,
                "indicators": {
                    "quote": [{"close": closes}],
                    "adjclose": [{"adjclose": closes}],
                },
            }],
        },
    }


def _saved_daily_prices(as_of):
    """Make six years of gap-free made-up prices so a cache can prove daily beta coverage."""
    start = dcf_data._six_year_start(as_of)
    days = []
    current = start
    while current <= as_of:
        days.append(current)
        current += timedelta(days=1)
    return {
        "currency": "USD",
        "instrument_type": "EQUITY",
        "granularity": "1d",
        "requested_window": {
            "period1": start.isoformat(),
            "period2": "2026-07-02T00:00:00+00:00",
        },
        "downloaded_at": "2026-07-02T00:00:00+00:00",
        "splits": [],
        "prices": [{"date": day.isoformat(), "close": 100, "adjclose": 100} for day in days],
    }


def test_monthly_yahoo_response_is_refused_and_not_saved(tmp_path, monkeypatch):
    """Yahoo monthly rows cannot become a cache that later looks like daily valuation evidence."""
    monkeypatch.setattr(dcf_data, "PRICE_DIRECTORY", tmp_path)
    response = _chart_rows([date(2026, 7, 1)], "1mo")
    monkeypatch.setattr(dcf_data, "_request_json", lambda url, headers: response)
    with pytest.raises(OSError, match="Yahoo returned 1mo prices, not daily"):
        dcf_data.price_file("IMAG", date(2026, 7, 1))
    assert not (tmp_path / "IMAG.json").exists()


def test_saved_monthly_prices_trigger_a_daily_download(tmp_path, monkeypatch):
    """An existing monthly cache is never used when a new bounded daily download is required."""
    path = tmp_path / "IMAG.json"
    path.write_text(json.dumps({"granularity": "1mo", "prices": []}), encoding="utf-8")
    monkeypatch.setattr(dcf_data, "PRICE_DIRECTORY", tmp_path)
    requested = []

    def download(url, headers):
        requested.append(url)
        return _chart_rows([date(2026, 6, 30), date(2026, 7, 1)])

    monkeypatch.setattr(dcf_data, "_request_json", download)
    dcf_data.price_file("IMAG", date(2026, 7, 1))
    assert requested
    assert json.loads(path.read_text(encoding="utf-8"))["granularity"] == "1d"


def test_saved_daily_prices_are_used_without_download(tmp_path, monkeypatch):
    """A daily cache with a long enough requested window and current close avoids a new Yahoo request."""
    as_of = date(2026, 7, 1)
    path = tmp_path / "IMAG.json"
    path.write_text(json.dumps(_saved_daily_prices(as_of)), encoding="utf-8")
    monkeypatch.setattr(dcf_data, "PRICE_DIRECTORY", tmp_path)

    def unexpected_download(url, headers):
        raise AssertionError("daily cache should be used")

    monkeypatch.setattr(dcf_data, "_request_json", unexpected_download)
    assert dcf_data.price_file("IMAG", as_of)["prices"][-1]["date"] == "2026-07-01"


def test_yahoo_daily_request_uses_the_required_bounded_window(tmp_path, monkeypatch):
    """The Yahoo request asks for the required daily price and adjusted-close window."""
    as_of = date(2026, 7, 1)
    downloaded_at = datetime(2026, 7, 2, tzinfo=timezone.utc)
    monkeypatch.setattr(dcf_data, "PRICE_DIRECTORY", tmp_path)
    monkeypatch.setattr(dcf_data, "_price_window", lambda cutoff: (date(2020, 5, 31), downloaded_at))
    seen = []

    def download(url, headers):
        seen.append(url)
        return _chart_rows([date(2026, 6, 30), date(2026, 7, 1)])

    monkeypatch.setattr(dcf_data, "_request_json", download)
    payload = dcf_data.price_file("IMAG", as_of)
    query = parse_qs(urlparse(seen[0]).query)
    assert query["period1"] == [str(int(datetime(2020, 5, 31, tzinfo=timezone.utc).timestamp()))]
    assert query["period2"] == [str(int(downloaded_at.timestamp()))]
    assert query["interval"] == ["1d"]
    assert query["events"] == ["div,splits"]
    assert query["includeAdjustedClose"] == ["true"]
    assert payload["requested_window"]["period1"] == "2020-05-31"
    assert payload["granularity"] == "1d"


def test_yahoo_daily_granularity_rejects_a_large_date_gap(tmp_path, monkeypatch):
    """A declared daily response with a long internal gap is too sparse for daily price evidence."""
    monkeypatch.setattr(dcf_data, "PRICE_DIRECTORY", tmp_path)
    response = _chart_rows([date(2026, 6, 1), date(2026, 6, 10)])
    monkeypatch.setattr(dcf_data, "_request_json", lambda url, headers: response)
    with pytest.raises(OSError, match="Yahoo returned 1d prices, not daily"):
        dcf_data.price_file("IMAG", date(2026, 6, 10))


@pytest.mark.parametrize(("downloaded", "usable"), [("2026-03-01", True), ("2026-02-01", False)])
def test_sec_sidecar_date_controls_saved_file_coverage(tmp_path, monkeypatch, downloaded, usable):
    """A sidecar download date on or after as_of proves coverage, while an earlier one does not."""
    monkeypatch.setattr(dcf_data, "SEC_DIRECTORY", tmp_path)
    path = tmp_path / "companyfacts_0000000001.json"
    payload = {"facts": {}}
    path.write_text(json.dumps(payload), encoding="utf-8")
    dcf_data._metadata_path(path).write_text(json.dumps({"downloaded_on": downloaded}), encoding="utf-8")

    def unavailable(url, headers=None):
        raise OSError("offline")

    monkeypatch.setattr(dcf_data, "_request_json", unavailable)
    if usable:
        assert dcf_data.sec_file("0000000001", "facts", date(2026, 3, 1)) == payload
    else:
        with pytest.raises(OSError, match="2026-02-01"):
            dcf_data.sec_file("0000000001", "facts", date(2026, 3, 1))


def _sources(values, end="2025-12-31"):
    """Turn selector test numbers into fully auditable imaginary source dictionaries."""
    return {tag: fixtures.dated_source(tag, value, end) for tag, value in values.items()}


@pytest.mark.parametrize(("values", "rule", "total"), [
    ({"DebtLongtermAndShorttermCombinedAmount": 100}, "DebtLongtermAndShorttermCombinedAmount", 100),
    ({"DebtCurrent": 30, "LongTermDebtNoncurrent": 70}, "DebtCurrent + LongTermDebtNoncurrent", 100),
    ({"LongTermDebtCurrent": 20, "LongTermDebtNoncurrent": 70, "CommercialPaper": 10},
     "LongTermDebtCurrent + LongTermDebtNoncurrent + CommercialPaper", 100),
])
def test_each_standard_debt_rule(values, rule, total):
    """Rules a through c use their documented labels once and preserve selected sources."""
    result = dcf_data.choose_debt(_sources(values))
    assert result["rule"] == rule
    assert result["value"] == total
    assert all("filing_date" in part for part in result["parts"])


def test_long_term_debt_rule_requires_proof_and_uses_short_borrowings_first():
    """Rule d needs a historical reconciliation and prefers short-term borrowings over commercial paper."""
    values = _sources({"LongTermDebt": 100, "ShortTermBorrowings": 10, "CommercialPaper": 40})
    unproven = dcf_data.choose_debt(values)
    history = {"LongTermDebt": {"2024-12-31": fixtures.dated_source("LongTermDebt", 100, "2024-12-31")},
               "LongTermDebtCurrent": {"2024-12-31": fixtures.dated_source("LongTermDebtCurrent", 10, "2024-12-31")},
               "LongTermDebtNoncurrent": {"2024-12-31": fixtures.dated_source("LongTermDebtNoncurrent", 90, "2024-12-31")}}
    proven = dcf_data.choose_debt(values, history)
    assert unproven["status"] == "not_suitable"
    assert proven["rule"] == "LongTermDebt + ShortTermBorrowings"
    assert proven["value"] == 110


def test_debt_disagreement_zero_total_lease_only_missing_and_mixed_dates():
    """Selectors disclose debt ambiguity, support zero debt, and refuse lease-only or mixed-date totals."""
    disagreement = dcf_data.choose_debt(_sources({"DebtCurrent": 100, "LongTermDebtNoncurrent": 100,
                                                   "LongTermDebtCurrent": 10, "ShortTermBorrowings": 0}))
    zero = dcf_data.choose_debt(_sources({"DebtLongtermAndShorttermCombinedAmount": 0,
                                          "DebtCurrent": 1, "LongTermDebtNoncurrent": 0}))
    mixed = _sources({"DebtCurrent": 10, "LongTermDebtNoncurrent": 20})
    mixed["LongTermDebtNoncurrent"]["period_end"] = "2024-12-31"
    assert disagreement["review_required"] is True
    assert disagreement["review_reasons"]
    assert zero["review_required"] is True
    assert dcf_data.choose_debt(_sources({"FinanceLeaseLiability": 10}))["reason"].startswith("only lease")
    assert dcf_data.choose_debt({})["reason"] == "no usable debt labels were reported"
    assert dcf_data.choose_debt(mixed)["status"] == "not_suitable"


def test_cash_priority_investment_warning_and_mixed_dates():
    """Cash selects the first investment tag and never treats a missing or differently dated amount as cash."""
    values = _sources({"CashAndCashEquivalentsAtCarryingValue": 10, "ShortTermInvestments": 5,
                       "MarketableSecuritiesCurrent": 7})
    assert dcf_data.choose_cash(values)["value"] == 17
    assert dcf_data.choose_cash(_sources({"CashAndCashEquivalentsAtCarryingValue": 10}))["review_required"]
    values["ShortTermInvestments"]["period_end"] = "2024-12-31"
    assert dcf_data.choose_cash(values)["status"] == "not_suitable"


def test_equity_and_noncontrolling_interest_cases():
    """Equity selection avoids double counting and flags inconsistent or unverifiable noncontrolling interest."""
    both = dcf_data.choose_equity(_sources({"StockholdersEquity": 90,
                                            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": 100,
                                            "noncontrolling_interest": 10}))
    unequal = dcf_data.choose_equity(_sources({"StockholdersEquity": 90,
                                               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": 100,
                                               "noncontrolling_interest": 7}))
    stock_only = dcf_data.choose_equity(_sources({"StockholdersEquity": 90}))
    combined_only = dcf_data.choose_equity(_sources({"StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": 100}))
    equal = dcf_data.choose_equity(_sources({"StockholdersEquity": 100,
                                             "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": 100}))
    assert both["review_required"] is False
    assert unequal["review_required"] is True
    assert "not reported" in stock_only["review_reasons"][0]
    assert combined_only["review_required"] is True
    assert "not reported" in equal["review_reasons"][0]


def test_consecutive_fiscal_ends_keeps_latest_run_across_calendar_boundaries():
    """The latest uninterrupted 52-or-53-week run survives an older gap and crosses January and leap day."""
    ends = ["2019-01-31", "2020-01-31", "2022-02-28", "2023-02-28", "2024-02-29", "2025-02-28"]
    assert dcf_data.consecutive_fiscal_ends(ends) == ends[2:]


def test_revenue_priority_restated_filing_and_share_units():
    """Preferred labels win over later lower priority, restatements wait for filing, and shares require shares units."""
    facts = fixtures.imaginary_facts()
    tag = facts["facts"]["us-gaap"]["RevenueFromContractWithCustomerExcludingAssessedTax"]["units"]["USD"][-1]
    tag["filed"] = "2026-08-01"
    lower = fixtures.fact(1, "2025-12-31", start="2025-01-01", tag="Revenues")
    facts["facts"]["us-gaap"]["Revenues"] = {"units": {"USD": [lower]}}
    selected = dcf_data._facts(facts, dcf_data.FLOW_TAGS["revenue"], date(2026, 7, 1))
    wrong_shares = facts["facts"]["us-gaap"]["WeightedAverageNumberOfDilutedSharesOutstanding"]
    wrong_shares["units"] = {"USD/shares": wrong_shares["units"]["shares"]}
    assert selected["2025-12-31"]["tag"] == "Revenues"
    assert not dcf_data._facts(facts, dcf_data.FLOW_TAGS["diluted_shares"], date(2026, 7, 1), shares=True)


def test_restated_fact_waits_for_filing_and_tag_priority_beats_later_lower_label():
    """A restatement is unavailable before filing, while a preferred label stays selected after filing."""
    facts = fixtures.imaginary_facts()
    preferred = facts["facts"]["us-gaap"]["RevenueFromContractWithCustomerExcludingAssessedTax"]
    rows = preferred["units"]["USD"]
    rows[-1]["filed"] = "2026-02-15"
    restated = fixtures.fact(140_000_000, "2025-12-31", filed="2026-08-01", start="2025-01-01")
    preferred["units"]["USD"].append(restated)
    lower = fixtures.fact(130_000_000, "2025-12-31", filed="2026-09-01", start="2025-01-01")
    facts["facts"]["us-gaap"]["Revenues"] = {"units": {"USD": [lower]}}
    before = dcf_data._facts(facts, dcf_data.FLOW_TAGS["revenue"], date(2026, 7, 1))
    after = dcf_data._facts(facts, dcf_data.FLOW_TAGS["revenue"], date(2026, 9, 2))
    assert before["2025-12-31"]["value"] == 133_100_000
    assert after["2025-12-31"]["value"] == 140_000_000
    assert after["2025-12-31"]["tag"] == "RevenueFromContractWithCustomerExcludingAssessedTax"


def _operating_values():
    """Provide empty annual fact maps for direct operating-income rule tests."""
    return {name: {} for name in ("operating_income", "revenue", "pretax_income",
                                  "nonoperating_income", "cost_of_revenue",
                                  "selling_general_and_administrative", "research_and_development")}


def _operating_source(values, name, amount, period_end="2025-12-31", source_end=None):
    """Add a fully sourced made-up statement item, optionally with a deliberately mixed fiscal period."""
    values[name][period_end] = fixtures.dated_source(name, amount, source_end or period_end)


def test_operating_income_rule_a_uses_the_reported_subtotal_without_review():
    """Reported OperatingIncomeLoss is preferred because it is the issuer's income-statement subtotal."""
    values = _operating_values()
    _operating_source(values, "operating_income", 100)
    selected, missing = dcf_data.choose_operating_income(values)
    result = selected["2025-12-31"]
    assert not missing
    assert result["rule"] == "A: OperatingIncomeLoss"
    assert result["review_required"] is False


def test_operating_income_rule_b_derives_from_pretax_and_nonoperating_income():
    """Pretax income less nonoperating income keeps both same-year source facts for review."""
    values = _operating_values()
    _operating_source(values, "pretax_income", 120)
    _operating_source(values, "nonoperating_income", 20)
    result = dcf_data.choose_operating_income(values)[0]["2025-12-31"]
    assert result["value"] == 100
    assert result["rule"].startswith("B:")
    assert len(result["parts"]) == 2
    assert "operating income was derived as pretax income" in result["review_reasons"][0]


@pytest.mark.parametrize("cost_tag", ["CostOfGoodsAndServicesSold", "CostOfRevenue"])
def test_operating_income_rule_c_derives_from_same_year_statement_costs(cost_tag):
    """Revenue less reported costs uses research expense only when that fiscal year reports it."""
    values = _operating_values()
    _operating_source(values, "revenue", 200)
    _operating_source(values, "cost_of_revenue", 100)
    values["cost_of_revenue"]["2025-12-31"]["tag"] = cost_tag
    _operating_source(values, "selling_general_and_administrative", 60)
    _operating_source(values, "research_and_development", 10)
    result = dcf_data.choose_operating_income(values)[0]["2025-12-31"]
    assert result["value"] == 30
    assert result["rule"].startswith("C:")
    assert "ResearchAndDevelopmentExpense" in result["formula"]


def test_operating_income_discloses_different_margin_rules_by_year():
    """Mixed reported and derived years remain visible because their margins are not directly comparable."""
    values = _operating_values()
    _operating_source(values, "operating_income", 20, "2024-12-31")
    _operating_source(values, "revenue", 200)
    _operating_source(values, "cost_of_revenue", 100)
    _operating_source(values, "selling_general_and_administrative", 60)
    selected = dcf_data.choose_operating_income(values)[0]
    margin_years = [
        {"year": year, "operating_income": item}
        for year, item in selected.items()
    ]
    reasons = dcf_data._operating_review_reasons(margin_years)
    assert any("different operating-income rules" in reason for reason in reasons)


def test_operating_income_keeps_rule_b_and_reports_a_material_rule_c_difference():
    """Rule B remains selected when independent cost derivation differs by more than five percent."""
    values = _operating_values()
    _operating_source(values, "pretax_income", 120)
    _operating_source(values, "nonoperating_income", 20)
    _operating_source(values, "revenue", 200)
    _operating_source(values, "cost_of_revenue", 100)
    _operating_source(values, "selling_general_and_administrative", 20)
    result = dcf_data.choose_operating_income(values)[0]["2025-12-31"]
    assert result["value"] == 100
    assert result["alternatives"][0]["value"] == 80
    assert any("differ by more than 5%" in reason for reason in result["review_reasons"])


def test_operating_income_names_missing_parts_and_refuses_mixed_periods():
    """No derived value is permitted when a required cost is absent or statement parts use different years."""
    missing = _operating_values()
    _operating_source(missing, "revenue", 200)
    _operating_source(missing, "cost_of_revenue", 100)
    selected, reasons = dcf_data.choose_operating_income(missing)
    assert not selected
    assert "SellingGeneralAndAdministrativeExpense" in reasons["2025-12-31"]
    mixed = _operating_values()
    _operating_source(mixed, "revenue", 200)
    _operating_source(mixed, "cost_of_revenue", 100, source_end="2024-12-31")
    _operating_source(mixed, "selling_general_and_administrative", 60)
    selected, reasons = dcf_data.choose_operating_income(mixed)
    assert not selected
    assert "one common fiscal period" in reasons["2025-12-31"]


def test_checked_inputs_statuses_and_revenue_disagreement(monkeypatch):
    """Missing filings, financial firms, downloads, and mismatched revenue labels return their documented status."""
    payload = fixtures.imaginary_facts()

    def fake_sec(cik, kind, as_of):
        return payload if kind == "facts" else fixtures.submissions()

    monkeypatch.setattr(dcf_data, "sec_file", fake_sec)
    assert dcf_data.checked_inputs("1", fixtures.as_of())["status"] == "ok"
    payload["facts"]["us-gaap"]["Revenues"] = {"units": {"USD": [fixtures.fact(1, "2025-12-31", start="2025-01-01")]}}
    assert dcf_data.checked_inputs("1", fixtures.as_of())["status"] == "not_suitable"


def test_checked_inputs_names_missing_operating_income_parts(monkeypatch):
    """A current fiscal year without a valid operating-income rule is unsuitable, never a zero margin."""
    facts = fixtures.imaginary_facts()
    facts["facts"]["us-gaap"].pop("OperatingIncomeLoss")

    def fake_sec(cik, kind, as_of):
        return facts if kind == "facts" else fixtures.submissions()

    monkeypatch.setattr(dcf_data, "sec_file", fake_sec)
    result = dcf_data.checked_inputs("1", fixtures.as_of())
    assert result["status"] == "not_suitable"
    assert "NonoperatingIncomeExpense" in result["reason"]


def test_checked_inputs_marks_downloads_and_excluded_industries_correctly(monkeypatch):
    """Source failure is unavailable, while financial industry and absent 10-K facts are unsuitable."""
    def broken(cik, kind, as_of):
        raise OSError("saved file unreadable")

    monkeypatch.setattr(dcf_data, "sec_file", broken)
    assert dcf_data.checked_inputs("1", fixtures.as_of())["status"] == "data_unavailable"

    def financial(cik, kind, as_of):
        return fixtures.imaginary_facts() if kind == "facts" else fixtures.submissions(6100)

    monkeypatch.setattr(dcf_data, "sec_file", financial)
    assert dcf_data.checked_inputs("1", fixtures.as_of())["status"] == "not_suitable"

    def absent(cik, kind, as_of):
        return {"facts": {}} if kind == "facts" else fixtures.submissions()

    monkeypatch.setattr(dcf_data, "sec_file", absent)
    assert "missing 10-K" in dcf_data.checked_inputs("1", fixtures.as_of())["reason"]


def test_monthly_returns_exclude_partial_month_and_month_gap():
    """Beta cannot fabricate an adjacent return across a missing month or a partial final month."""
    rows = [{"date": "2026-01-30", "adjclose": 100}, {"date": "2026-02-27", "adjclose": 110},
            {"date": "2026-04-30", "adjclose": 121}, {"date": "2026-05-29", "adjclose": 133}]
    assert list(dcf_data.complete_monthly_returns(rows, date(2026, 5, 30))) == ["2026-02"]


def test_no_purdue_address_outside_permitted_locations():
    """Source files do not retain the student's Purdue contact address."""
    root = os.path.dirname(os.path.dirname(__file__))
    needle = "@".join(("", "purdue.edu"))
    for path, _, names in os.walk(root):
        relative = os.path.relpath(path, root).replace("\\", "/")
        if relative.startswith(("tesla/", "docs/project2-submitted/", "memos/")):
            continue
        for name in names:
            if name.endswith((".py", ".md", ".txt")):
                assert needle not in open(os.path.join(path, name), encoding="utf-8").read()
