# Company discounted-cash-flow data card

## Sources and timing

The valuation uses cached SEC company facts and submissions. A saved facts file is accepted only when
its latest filing date, or its sidecar download date, proves coverage through the valuation date.
The error message states the last proven date when that proof is insufficient. Submissions are used
only for industry classification. Downloads require `SEC_USER_AGENT` and send it only to encrypted
SEC hosts. Other sources receive a generic browser header.

Daily Yahoo plain closes determine market equity; adjusted closes are used only for beta. Each request
uses a bounded window starting six years and 31 days before the valuation date and ending at download
time. It requests daily observations, dividends, splits, and adjusted closes. A response is accepted
only when Yahoo identifies it as daily and no internal gap after the first observation exceeds seven
calendar days. The saved file records that granularity and requested window. A saved file is reusable
only when it proves daily data from the required start and has a plain close within ten days before the
valuation date. Prices must also be USD and an equity instrument. Beta uses 36 through 60 adjacent,
complete common company and VT monthly return observations. A failed price download is unavailable
data; insufficient observations are unsuitable for this method.

GS10 and BAA come directly from the FRED-series function. The DCF rejects an empty series, the
1900 fallback observation, and a latest observation over two months before the valuation month.
It does not use the forecasting module's fallback rates.

## Checked filing inputs

One data-layer function returns either a status and reason or one checked input dictionary. The
dictionary preserves value, unit, period end, filing date, accession number, and XBRL tag for each
selected filing source. It also returns review requirements, review reasons, warnings, fiscal-year
sources, and the selected cash, debt, equity, and noncontrolling-interest sources.

The method declines funds and missing 10-K issuers before SEC facts are requested, financial
companies, non-USD companies, excluded industries, and companies without necessary 10-K facts.
Download, cache, and source-file problems are reported as unavailable data.

Flows must be annual USD 10-K facts and shares must use the `shares` unit. Preferred XBRL labels
win before filing recency. A restatement becomes usable only on its filing date. Revenue labels may
not be joined unless they agree within 0.1 percent in a shared year. Growth uses the latest run of
four through six consecutive fiscal ends. Margins use the same run, with three through five years.
52- and 53-week fiscal years, including February 29, are supported.

Operating income is selected separately for each fiscal year. The method first uses reported
`OperatingIncomeLoss`. If it is absent, it derives operating income as pretax income minus
`NonoperatingIncomeExpense`, provided both share the fiscal period. If that is unavailable, it derives
operating income as revenue minus `CostOfGoodsAndServicesSold` or `CostOfRevenue`, minus
`SellingGeneralAndAdministrativeExpense`, and minus `ResearchAndDevelopmentExpense` only when that
year reports research expense. Every derived part retains its source. Derived values require review
against the 10-K income statement. When both derivations are available and differ by more than five
percent, the pretax method is kept, both values are reported, and the difference requires review.
Missing parts and mixed fiscal periods are unsuitable rather than zero. A margin history using more
than one rule identifies the years and rules used.

Cash is cash and cash equivalents plus the first reported current-investment tag: current marketable
securities, short-term investments, available-for-sale debt securities, then debt securities.
Restricted cash is excluded. Missing checked investment labels require review.

Debt uses the first applicable rule: combined debt; DebtCurrent plus noncurrent long-term debt;
current and noncurrent long-term debt plus either short-term borrowings or commercial paper; or
LongTermDebt plus one short-term borrowing label. The last rule requires an earlier filing-year
reconciliation proving that LongTermDebt includes its current part. Short-term borrowings win over
commercial paper, and neither is added to DebtCurrent. Materially different applicable totals,
including zero-debt comparisons, require review and show their totals. Lease-only and absent labels
have separate unsuitable reasons; leases remain outside debt.

Consolidated equity is never increased by noncontrolling interest a second time. Differences between
both equity labels and reported noncontrolling interest over one percent require review. A missing
noncontrolling-interest amount is treated as zero only for equal labels or StockholdersEquity alone.
Combined equity alone requires review.

## Valuation method and warnings

Free cash flow to the firm is after-tax operating income less revenue growth divided by
sales-to-capital. Tax is constrained to 15 through 30 percent. WACC combines point-in-time yields,
market equity, book debt, and Blume-adjusted beta.

Each forecast year uses actual fiscal start and end dates. Only days after `as_of` receive cash flow,
discounted from the midpoint of the remaining period. Terminal value is discounted from year ten.
Low, base, and high scenarios change terminal return on capital with WACC unless it is overridden.

The output shows price relative to each valid scenario value.  It also reports a WACC sensitivity table
from 7 through 11 percent and terminal growth from 1.5 through 3.0 percent.  Sensitivity terminal return
on capital equals WACC.  A cell that fails the two-percentage-point spread rule is `invalid`.

Market-implied starting growth is found by revaluing within the tested range of negative 5 through positive
30 percent.  An absent crossing is `not found in the tested range`.  If a scenario is invalid, the value
range and market-implied growth remain explicitly incomplete.

Warnings disclose an unrolled fiscal-year-end balance sheet, stock-based compensation remaining an
expense, excluded leases, a terminal value over 75 percent of enterprise value by scenario,
out-of-order scenarios, and documented multi-class companies.

## Tesla comparison and valuation endpoint

Tesla uses the submitted Project 1 model as its primary valuation at 2026-09-24.  The response
reports its base free cash flow to equity and free cash flow to firm values plus the unchanged Base,
Bull, Bear, and Recession / downside scenarios.  If that offline Project 1 model cannot run, Tesla
is reported as unavailable data; the general company DCF is never substituted as the Tesla result.

The separate Compass basic DCF is shown only for comparison.  Its price comes from the saved Yahoo
plain close, its Treasury and corporate yields come from the same point-in-time rate function used
by the company DCF, and its equity risk premium comes from the forecasting constant.  The comparison
shows valuation dates, input values, dates, sources, price basis, beta method, units, share basis,
and scenario names without changing either model.

Compatibility requires no material input difference.  A date gap over five days, a price gap over
one percent, a rate gap over 0.10 percentage point, any equity-risk-premium or beta gap, and any
unit or share-basis gap are material.  Missing values remain labelled not available with their
reason rather than treated as agreement.

`POST /api/valuation` accepts one ticker, an optional decision date, and optional bounded overrides.
`POST /api/valuations` accepts one through fifteen tickers and an optional decision date.  Both
normalize ticker symbols, reject future dates and malformed requests, preserve warnings and review
flags, and return only JSON-safe values.  Batch requests deduplicate symbols in first-seen order;
one unavailable company does not stop the remaining companies.

## Miles's decisions on the judgment assumptions (2026-12-08)

Claude chose three assumptions and asked Miles to keep or change each one, with a reason that does not depend on the
results. Claude explained each option; the choices and reasons are Miles's, in his words.

| Assumption | Decision | Miles's reason |
|---|---|---|
| Starting growth capped at 15% a year (`dcf.py`, base assumptions) | Keep 15% | "Big companies rarely grow faster than that, and if they do, it could be a high, and you don't want to buy if they're at a high." |
| Long-run return on new investment after year 10 | **Changed** from "equal to WACC" to halfway between the company's current return on capital and WACC | "Lilly kept innovating and kept its edge." |
| Beta from 5 years (36 to 60 months) of monthly returns against VT | Keep 5 years | Considered 10 years; chose 5 |

### Google's growth and margin

The AI filing check showed Alphabet's latest year: revenue growth of 15% and an operating margin of 32%. The model's
base case uses 12.51% growth (the average of the latest three to five years, capped at 15%) and a 29.51% margin.
Miles first said the model was too low. After weighing it he kept the model's numbers as the main version:

> "I would use the lower numbers because they are a more reasonable guess at growth. 15% is a high number, so normally
> you would slow down after a great year."

Google's value at 15% growth and a 32% margin will be shown as a second version. It will be run only after Miles's
locked prediction is committed, so no new valuation result is seen before the prediction is written.

Run on 2026-12-09, after the locked prediction (commit a1b05a2), decision date 2026-09-30:

| Google version | Growth, years 1 to 5 | Margin | Base value per share | Earlier long-run rule | Price | Price / value |
|---|---|---|---|---|---|---|
| Main (model numbers, Miles's choice) | 12.51% | 29.51% | $167.39 | $153.83 | $344.08 | 2.06 |
| Second (latest year from the filing) | 15.00% | 32.00% | $206.22 | $187.99 | $344.08 | 1.67 |

To pass the 20% discount rule Google's base value would need to be at least $430.10. Neither version passes, and
Google's AI check is `failed`, so its limit is 0% under both.

### Rule change: long-run return on new investment (2026-12-08)

- **Before:** after year 10, new investment earns exactly WACC, so growth adds no value.
- **After:** it earns halfway between the company's current return on capital and WACC. Current return on capital is
  the model's base margin times (1 - tax rate) times sales to capital. The result is kept within 3% to 50%.
- **Why, in Miles's words:** "Lilly kept innovating and kept its edge."
- **How it was decided:** Claude explained both views (edges fade as competitors copy them, versus companies with
  lasting advantages), pointed out that the change raises values and came after Miles had seen that every value was
  below its price, and offered two versions of (b). Miles chose halfway.
- **Both versions:** every result reports the earlier rule's values under `earlier_rule`. Before this change Miles had
  seen that every value was below its price; new values are not shown until his locked prediction is committed.

