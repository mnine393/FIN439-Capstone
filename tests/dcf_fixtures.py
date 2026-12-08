"""Reusable imaginary-company source records for offline company DCF tests."""
from __future__ import annotations

from datetime import date


def fact(value, end, filed="2026-02-15", unit="USD", start=None, tag=""):
    """Make a dated imaginary 10-K fact so tests exercise point-in-time source selection."""
    row = {"val": value, "end": end, "filed": filed, "form": "10-K", "accn": "IMAG-" + end, "tag": tag}
    if start:
        row["start"] = start
    return row


def imaginary_facts(short_debt=0, investments=20_000_000, nci=5_000_000):
    """Return four annual filings for an imaginary operating company with a December fiscal year-end."""
    years = [("2022-12-31", "2022-01-01"), ("2023-12-31", "2023-01-01"),
             ("2024-12-31", "2024-01-01"), ("2025-12-31", "2025-01-01")]
    values = {"RevenueFromContractWithCustomerExcludingAssessedTax": [100, 110, 121, 133.1],
              "OperatingIncomeLoss": [15, 16.5, 18.15, 19.965],
              "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest": [14, 15.4, 16.94, 18.634],
              "IncomeTaxExpenseBenefit": [2.8, 3.08, 3.388, 3.7268],
              "WeightedAverageNumberOfDilutedSharesOutstanding": [10, 10, 10, 10]}
    facts = {}
    for tag, series in values.items():
        unit = "shares" if tag.startswith("Weighted") else "USD"
        rows = []
        for index, (end, start) in enumerate(years):
            rows.append(fact(series[index] * 1_000_000, end, unit=unit, start=start, tag=tag))
        facts[tag] = {"units": {unit: rows}}
    instant = {"CashAndCashEquivalentsAtCarryingValue": 10_000_000,
               "ShortTermInvestments": investments, "LongTermDebtCurrent": 10_000_000,
               "LongTermDebtNoncurrent": 40_000_000, "ShortTermBorrowings": short_debt,
               "StockholdersEquity": 100_000_000,
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": 105_000_000,
               "MinorityInterest": nci}
    for tag, value in instant.items():
        facts[tag] = {"units": {"USD": [fact(value, "2025-12-31", tag=tag)]}}
    return {"entityName": "Imaginary Components Inc.", "facts": {"us-gaap": facts}}


def rule_c_facts():
    """Return annual made-up income statements that require the conservative cost-based operating rule."""
    facts = imaginary_facts()
    annual = [100, 110, 121, 133.1]
    costs = {
        "CostOfGoodsAndServicesSold": [.45, .45, .45, .45],
        "SellingGeneralAndAdministrativeExpense": [.20, .20, .20, .20],
        "ResearchAndDevelopmentExpense": [.10, .10, .10, .10],
    }
    facts["facts"]["us-gaap"].pop("OperatingIncomeLoss")
    years = [("2022-12-31", "2022-01-01"), ("2023-12-31", "2023-01-01"),
             ("2024-12-31", "2024-01-01"), ("2025-12-31", "2025-01-01")]
    for tag, percentages in costs.items():
        rows = []
        for index, (end, start) in enumerate(years):
            amount = annual[index] * percentages[index] * 1_000_000
            rows.append(fact(amount, end, start=start, tag=tag))
        facts["facts"]["us-gaap"][tag] = {"units": {"USD": rows}}
    return facts


def submissions(sic=3500):
    """Return an imaginary industrial submission record."""
    return {"sic": sic}


def price_payload():
    """Return a current made-up USD equity price payload without any split adjustment."""
    return {"currency": "USD", "instrument_type": "EQUITY", "downloaded_at": "2026-07-02T12:00:00+00:00",
            "splits": [], "prices": [{"date": "2026-07-01", "close": 15.0, "adjclose": 15.0}]}


def monthly_returns(count=36):
    """Make adjacent complete monthly returns with nonzero market variance for beta tests."""
    values = {}
    year = 2023
    month = 1
    for index in range(count):
        key = f"{year:04d}-{month:02d}"
        values[key] = .01 if index % 2 else -.005
        month += 1
        if month == 13:
            month = 1
            year += 1
    return values


def dated_source(tag, value, end="2025-12-31"):
    """Return an auditable imaginary balance-sheet source for selector tests."""
    return {"tag": tag, "value": value, "unit": "USD", "period_end": end,
            "filing_date": "2026-02-15", "accession_number": "IMAG-" + end}


def as_of():
    """Use an odd-day partial fiscal period for time-value tests."""
    return date(2026, 7, 1)
