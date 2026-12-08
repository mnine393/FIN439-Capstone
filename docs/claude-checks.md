**AI use:** This file records checks run by Claude, the AI assistant. They are not Miles's checks.

**Education, not investment advice.**

# Checks run by Claude

## 2026-12-02: first live DCF check

- **Code tested:** the DCF after Codex steps 1A to 1C, valued as of September 30, 2026.
- **Test results:** all 149 Compass tests passed, including 50 DCF tests. The DCF tests use only made-up data.
- **Privacy:** Claude logged every outgoing request. The SEC contact was attached only to requests to sec.gov. Yahoo
  requests used a generic browser name, and no email was sent anywhere else.
- **Results:** these use Claude's starting DCF assumptions, which Miles has not reviewed. They are not for use yet.

| Ticker | Status | Price on 2026-09-30 | DCF low / base / high | Why it needs review |
|---|---|---|---|---|
| GOOGL | ok | $344.08 | $94.37 / $153.83 / $224.70 | Multi-class warning only. Inputs checked against the 10-K (below). |
| NVDA | ok, review required | $228.38 | $35.08 / $56.93 / $81.39 | Current investments may be missing from cash. Noncontrolling interest treated as zero. |
| LLY | ok, review required | $1,157.08 | $209.54 / $405.10 / $661.60 | Operating income derived. Two derivation rules disagree by more than 5% in several years. |
| NKE | ok, review required | $35.40 | $20.16 / $31.13 / $44.30 | Operating income derived. Short-term borrowing and current investments may be missing. |
| JPM | not suitable | | | A bank; this DCF method does not cover financial companies. |
| TSLA | not suitable (basic DCF) | | | Its debt labels fit no debt rule. The detailed Project 1 model will be used for Tesla. |
| VT | not suitable | | | A fund. |

## 2026-12-02: Google inputs compared with its 10-K

Claude read Alphabet's 10-K for 2025 (`goog-20251231.htm`, accession 0001652044-26-000018) from SEC EDGAR and searched
it for each value. In millions of dollars:

| Input | DCF value | In the 10-K | Result |
|---|---|---|---|
| Revenue | 402,836 | "Consolidated revenues $ 402,836" | Match |
| Operating income | 129,039 | "Operating income ... $ 129,039" | Match |
| Income before taxes | 158,826 | "Income before provision for income taxes ... $ 158,826" | Match |
| Income tax | 26,656 | "Provision for income taxes ... $ 26,656" | Match |
| Cash and cash equivalents | 30,708 | Balance sheet: "Cash and cash equivalents $ 23,466 $ 30,708" (2024, 2025) | Match |
| Current marketable securities | 96,135 | "Marketable securities 72,191 96,135" | Match |
| Diluted shares | 12,230 | "Number of shares used in per share computation ... 12,230" | Match |
| Long-term debt, noncurrent | 46,547 | "Long-term debt 10,883 46,547" (2024, 2025) | Match |
| Current part of long-term debt | about 2,000 | Not found on the balance sheet in this search | **Not confirmed** |

This was Claude's check. Miles's own review of Google's numbers, and of the companies marked "review required," is
still to be done.
