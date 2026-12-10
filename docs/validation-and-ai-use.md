**AI use:** Claude (Anthropic, Claude Code, Claude Opus 5.5) planned the work, wrote and checked much of the code and
drafted this record; OpenAI Codex (GPT-5.6-Terra) wrote most of the engine and the valuation, sizing and AI-check
modules; Purdue GenAI Studio (gpt-oss:120b) reads 10-K filings inside the system. The analysis choices and the decision
are mine. Where my own words are quoted, they are marked.

**Education, not investment advice.**

# Validation and AI use: capstone

The Project 2 record as submitted is in `docs/project2-submitted/validation-and-ai-use.md`; the version with the later AI-use correction is `validation-and-ai-use-corrected.md` beside it. This record covers what the
capstone adds: company valuations, the Tesla bridge, the portfolio suggestion and the Purdue AI filing check.

## 1. Sources and as-of boundary

Decision date for every result: **September 30, 2026.** Every input must be public on or before that date.

| Input | Source | Definition and transformation | As-of rule | Data card |
|---|---|---|---|---|
| Company financials | SEC company facts (XBRL), `data/screens/` | Revenue, operating income, tax, debt, cash, equity, shares; fiscal years must line up | Facts filed on or before the decision date; a saved file is used only if it proves coverage | `data-card-dcf.md` |
| Operating income when not reported | Same SEC facts | Rule B: pretax income minus nonoperating items; rule C: revenue minus costs. Either one sets "review required" | Same | `data-card-dcf.md` |
| Stock prices | Yahoo daily plain close, `data/valuation_prices/` | Plain close on or before the decision date for market value; adjusted close only for beta | Daily data checked for gaps; a close within 10 days of the date | `data-card-dcf.md` |
| Risk-free rate and corporate bond yield | FRED GS10 and BAA | Monthly percent divided by 100 | Latest value no more than 2 months before the decision month; no fallback values | `data-card-dcf.md` |
| Beta | Company and VT monthly total returns | 36 to 60 complete months, adjusted 0.67 × raw + 0.33 | Months ending by the decision date | `data-card-dcf.md` |
| 10-K text for the AI check | SEC EDGAR primary document, `data/ai_checks/sources/` | HTML stripped; Item 7 found by its heading, else Item 1A; first 60,000 characters, cut recorded | Latest 10-K filed on or before the decision date | `data-card-ai-check.md` |
| Tesla Project 1 model | `tesla/` (Project 1 repository, commit `ec5fa92`) | Run offline; saved and recomputed outputs must match within 0.00005 | Project 1's own date, September 24, 2026, shown next to Compass's | `data-card-dcf.md` |
| Fund returns, inflation, mandate | Project 2 (unchanged) | See the Project 2 record | Same as Project 2 | `data-card.md`, `data-card-prices.md` |

**Exclusions.** Banks and insurers (JPMorgan Chase) are outside this valuation method. Companies whose filings lack
usable debt labels (Tesla's own filing) are reported as not suitable, never filled in. Multi-class companies carry a
warning. **Privacy.** The SEC contact comes only from the `SEC_USER_AGENT` setting and is sent only to sec.gov; Yahoo
gets a generic header; the Purdue key comes only from `GENAI_API_KEY` at the moment of the call and is never saved,
printed or committed. A test checks each of these. **Reuse.** What came from Project 1 and Project 2, and the four
repairs made to them, are in `docs/reuse-and-repair.md`.

## 2. Tests

`python -m pytest -q` runs **279 tests; all pass** (2026-12-10): 208 Compass and capstone tests in `tests/` (also run in the cold run) and 71 Project 1 Tesla model tests in `tesla/`. No test calls the network or an AI service.

| What is tested | How |
|---|---|
| Known answers | A full DCF for an imaginary company is recomputed by hand in the test (debt, cash, minority interest, non-unit beta) and must match to 1e-9; under both long-run rules |
| Known answer: Tesla | The Project 1 model is rerun offline and every saved value (base FCFE $29.0495, FCFF $27.2214, four scenarios) must match |
| Timing and look-ahead | Prices dated after the decision date, stale rates and fallback rates are refused; partial first-year cash flows use exact day counts |
| Data failures | Missing debt labels, missing operating income, mixed balance-sheet dates, short price history and bad share classes each give a stated status, never a guess |
| Sensitivity | WACC 7% to 11% by long-term growth 1.5% to 3.0%, with invalid cells marked; implied growth found, not found, and blocked by an invalid scenario |
| Portfolio rules | Each gate (status, price, discount at exactly 0.80, review, each AI status), the 4-stock limit, the 20% cap, VT funding, and "add nothing" |
| AI guard | Exact and normalized quotes pass; paraphrased or stitched quotes, missing or repeated claims, bad JSON and unsupported numbers fail; every problem is recorded |
| Privacy | The key is never in records or errors; Purdue requests carry no SEC contact and SEC requests carry no key |
| Endpoints | One and many tickers, duplicates, 16 tickers rejected, future dates rejected, no NaN in responses |

## 3. Cold run

Passed on 2026-12-10: a fresh copy of the public repository installed, passed all 208 tests and served every page. Details in section 9.

## 4. Results

All results are in `output/capstone_output.md`, generated by `python run_capstone.py`. Summary:

| Company | Price | Base value | Price / value | Limit | Main reason |
|---|---|---|---|---|---|
| NVIDIA | $228.38 | $60.81 | 3.76 | 0% | Fails the 20% discount rule |
| Eli Lilly | $1,157.08 | $485.14 | 2.39 | 0% | Fails the discount rule |
| Alphabet | $344.08 | $167.39 | 2.06 | 0% | Fails the discount rule; AI check failed |
| Nike | $35.40 | $33.46 | 1.06 | 0% | Fails the discount rule |
| Tesla | $354.81 | $29.05 (Project 1) | 12.21 | 0% | Fails the discount rule |
| JPMorgan Chase | n/a | not valued | n/a | 0% | Banks are outside the method |

**Suggestion: add nothing.** The portfolio stays SGOV 3%, IEF 37%, USIG 0%, VT 60%.

**Sensitivity.** Each company carries low and high scenarios (growth ±3 points, margin ×0.8 or ×1.1, WACC ±1 point),
the WACC-by-long-term-growth table, the growth rate today's price implies, and its value under the earlier long-run
rule. Alphabet at the filing's latest growth and margin (15%, 32%) is worth $206.22, still far below $344.08. No
company's high scenario reaches its price except Nike ($50.83 against $35.40), and Nike's base value does not pass the
discount rule.

**Highest-risk claim.** The claim that matters most is "these stocks are overpriced." The system cannot establish it:
the market implies growth of more than 30% a year for NVIDIA and Lilly, and the model caps growth at 15%. That is why
the system decision is **defer**, not approve.

## 5. Cross-component test

**Test:** the corporate component (the Project 1 Tesla model) and the investment component (Compass) both need
Tesla's price, risk-free rate and share count. `tesla_bridge.bridge()` compares them item by item and reports
`compatible: False`. Material differences: price $378.25 (September 24) against $354.81 (September 30), a 6.2% gap;
risk-free rate 5.11% (Treasury, September 23) against 4.99% (FRED GS10, September 30); valuation dates 6 days apart;
Compass cannot compute a share count, beta or WACC for Tesla because Tesla's filing lacks usable debt labels.
**Result:** the system does not blend the two. It keeps Project 1 as Tesla's value, prices it at Compass's September 30
close, and shows both dates. **Second test (shared input changed):** the Locked Changed-Input Record (section 7) changed
one corporate input and traced it through the value into the portfolio rules.

## 6. The generative-AI component

**File and function:** `ai_filing_check.py`, `run_check()` (guard: `guard_response()`); run with
`python run_ai_check.py TICKER --as-of 2026-09-30`. **What it does that code cannot:** reads the prose of a 10-K's
Management's Discussion and Analysis and says whether the company's reported figures support or contradict the model's
growth, margin and sales-to-capital assumptions, quoting the filing. **Guard (code, not AI):** the answer must be valid
JSON with one finding per claim; every supporting or contradicting quote must appear word for word in the filing;
every number in an explanation must appear in its quote or claim. Otherwise the whole answer is rejected, never
repaired. **Effect on the decision:** a failed, missing or empty check gives the stock 0%; a verified problem halves
its limit until I review it. Every attempt is saved in `data/ai_checks/`.

### My challenge of the AI, and what it changed

**AI challenge record: GOOGL, decision date 2026-09-30**
AI record: `data/ai_checks/GOOGL_2026-09-30_20261208T191856107140Z.json` (gpt-oss:120b, status `no_problem`)
Reviewer: Miles Nine, 2026-12-08

What the AI said: "not found" for all three claims (base revenue growth of 12.51% for years 1 to 5, base operating
margin of 29.51%, base sales to capital of 1.20). The guard accepted the answer because "not found" needs no quote.

What the filing shows (Alphabet 10-K filed 2026-02-05, the same Item 7 text the AI read): total revenues rose from
$350,018 million to $402,836 million, up 15%, and operating margin was 32% in both years.

**1. Was the AI right?** No. "The AI was wrong to say not found. The filing shows revenue up 15% and that the operating
margin is 32%. So the AI missed something."

**2. My model compared with the filing.** "My model uses 12.51% growth and a 29.51% margin, but Google's last year was
15% and 32%. So this model is too low when it should be pretty accurate."

**3. The rule.** "If the AI finds nothing, that stock shouldn't be allowed up to 5% of the portfolio, because we don't
know anything about it."

**Decision:** the AI was wrong on the growth and margin claims. I did not challenge the sales-to-capital claim, because
the filing doesn't report that number directly.

*Process note: Claude gave me three questions and formatted my answers. The judgments are mine.*

What changed because of this challenge (2026-12-08):

1. **Rule change (point 3).** A check in which every claim is "not found" now has the status `nothing_found` and gives
   the stock a 0% limit, the same as a check that was never run. Before, it was `no_problem` and kept the normal 5%
   limit. Older records saved as `no_problem` are read as `nothing_found`. This made the system stricter. It did not
   change the GOOGL suggestion, because GOOGL already failed the 20% discount rule.
2. **Claim wording.** The claims had asked whether the filing mentions "the base case," which no 10-K does, so "not
   found" was a literal but useless answer. Claude reworded them to ask whether the company's reported figures are
   consistent with the model's numbers, and told the model to use "not found" only when the excerpt has no relevant
   figure. The first record is kept; the check is rerun with the new wording.

**Second attempt (2026-12-08, `GOOGL_2026-09-30_20261208T215902675569Z.json`): status `failed`.** The guard rejected
the answer. On growth the AI said "not found" but cited 15%, a number not in its quote or claim. On operating margin
it said "contradicts" (32% against the model's 29.51%) but its quote joined pieces with "..." and ended with its own
sentence. On sales to capital it said "contradicts" with a stitched quote containing its own calculation, revenue
divided by one year of capital spending (402.8 / 91.4, about 4.4). That is not sales to capital, which is new revenue
per dollar of new invested capital. Under the rules a failed check gives 0%.

After this attempt Claude changed the guard to record every bad finding (it had stopped at the first) and told the
model more plainly that a quote must be one continuous passage with no "..." or added words. The guard was not
loosened. **One more attempt is run after these fixes, and its result stands, pass or fail.**

**Third and final attempt (2026-12-08, `GOOGL_2026-09-30_20261208T221304755142Z.json`): status `failed`. This result
stands.** The guard checked all three findings:

| Claim | AI verdict | Guard | Why |
|---|---|---|---|
| Revenue growth (model 12.51%) | contradicts (filing: 15% last year) | passed | Quote copied word for word; 15% is in the quote |
| Operating margin (model 29.51%) | contradicts (filing: 32%) | rejected | The quote prints "32 %" with a space; the explanation says "32%", which the number check did not match |
| Sales to capital (model 1.20) | contradicts | rejected | Two separate sentences joined as one quote, and the AI's own figure "4.4" (total revenue divided by one year of capital spending) again |

The one verified finding is real: the filing reports 15% revenue growth for one year against the model's 12.51% a
year for five years. The margin rejection is the guard being too strict about a space, not the AI being wrong: a
known limitation. The sales-to-capital answer repeated the same wrong calculation after the prompt told it not to put
calculations in quotes. A failed check gives 0%; GOOGL is also below the 20% discount rule, so the suggestion is
"add nothing" either way.
3. **My view on growth and margin (point 2)** is recorded here but has not changed the model. Whether to raise the
   assumptions is a separate decision; if they change, both versions will be reported.

## 7. Locked Changed-Input Record

Copied from `docs/locked-prediction.md`. The prediction was written by me with AI tools closed and committed before the run: commit [`a1b05a2`](https://github.com/mnine393/FIN439-Capstone/commit/a1b05a2), 2026-12-08 18:25 Eastern. The run is commit `5ef64a4`, 20 minutes later. Units: US dollars; values per share.

**Diagnosis of the divergence:** direction right, size wrong (5.8% against about 3%) because the extra profit flows straight to free cash flow while reinvestment is unchanged; decision effect wrong because Lilly fails the discount rule by a wide margin ($513 against the $1,446 needed) and two review gates were still closed.

Written by: Miles Nine
Date and time written:12/8  6:16 pm
AI tools closed while writing (yes / no):Yes

### The one input I will change

Input name: Operating Income for Lilly
Current value: $26.3 billion
New value: $30 billion 

### Why I chose this input operating income is very important to a company as it is how much money they are making and money is like air to a business



### My prediction, before the run

What I expect to happen to the company value: I expect the companies value to increase


What I expect to happen to the portfolio suggestion: I expect a greater share of the company since it is growing and increasing in value, so we should buy more


Roughly how big I expect the change to be:3% increase


### How I will judge whether I was right:  I will look at the results from my model and see if they make sense and are close. 



---
Do not edit anything above this line after it is committed. The result goes in a new section below, after the run.

### After the run (added after commit a1b05a2; nothing above the line was changed)

Run by Claude on 2026-12-08 with `run_changed_input.py`, decision date 2026-09-30, same prices, rates, rules, reviews
and AI-check records before and after. Full output: `output/changed_input_run.json`.

| | Before | After | Change |
|---|---|---|---|
| Lilly fiscal 2025 operating income | $26,302 million | $30,000 million | +14.1% |
| Five-year average operating margin used by the model | 27.07% | 28.20% | +1.13 points |
| Base value per share | $485.14 | $513.41 | **+5.8%** |
| Low and high values per share | $233.06 to $917.24 | $247.97 to $969.26 | |
| Base value under the earlier long-run rule (equal to WACC) | $405.10 | $427.52 | +5.5% |
| Price on 2026-09-30 | $1,157.08 | $1,157.08 | none |
| Price divided by base value | 2.39 | 2.25 | |
| Lilly's limit in the portfolio | 0% | 0% | none |
| Portfolio suggestion | add nothing | add nothing | none |

Why Lilly still gets 0% after the change (all three gates, from the suggestion output):
1. Price does not meet the 20% discount rule. To pass, the base value would need to be at least $1,446.35
   ($1,157.08 / 0.80); it rose to $513.41.
2. Waiting for Miles's review of the filing inputs (Lilly's operating income is derived, not reported).
3. AI filing check is `not_run` for Lilly.

How the prediction compares:
- Company value: predicted an increase of about 3%; it rose 5.8%. Direction right, size about half the actual.
- Portfolio suggestion: predicted a greater share of Lilly; the suggestion did not change and Lilly stayed at 0%.

Cross-component path: the changed operating income entered the company valuation (the corporate component), changed
the base value per share, and that value was passed to the portfolio rules (the investment component), where the
discount rule and the two review gates decided the result.

### My explanation (Miles, in my own words)

Why was my size estimate off?

The value rose more than I guessed because extra profit is pure profit. The money Lilly reinvests to grow doesn't change, so every extra dollar of profit becomes free cash flow. A small rise in profit makes a bigger rise in free cash flow, and that translates to its value.

Why did the portfolio suggestion not change?

Its stock price is far too expensive. The price is about $1,157, which is about 2.25 times its value of $513, so it doesn't pass my 20% discount rule. I also haven't reviewed Lilly's filing inputs yet, so its operating income is an estimate the code calculated. And Lilly's AI check hasn't been run yet.

What would I do differently next time?

Next time I would do a little more research and remember that a higher value doesn't mean to buy, even if the company is doing better. My system only really buys when the price is well below the value, and it checks the data first. So I would also do a data check first.

*Process note: Claude explained the result after this prediction was committed. I then said these answers out loud, and Claude typed them in with light cleanup.*

## 8. Limitations, and what they change

| Limitation | What it changes in the decision |
|---|---|
| No test of whether past model values predicted later returns | The system is deferred, not approved |
| Growth capped at 15% and fading to 2.5% after year 5; five-year average margins | Values for fast growers may be too low; a higher-cap sensitivity is a condition for approval |
| Lilly, NVIDIA and Nike operating income is estimated by the code, not reported | Those stocks get 0% until I review the inputs |
| AI check run on one company; no attempt passed in full; the guard rejected one correct margin answer over a space ("32 %" against "32%") | A failed check gives 0%; the guard's number matching is a known false-rejection to fix |
| Banks and companies without standard labels cannot be valued | JPMorgan Chase is excluded; Tesla relies on Project 1 |
| Tesla's Project 1 value is dated September 24, not September 30 | Reported side by side; not blended |
| The long-run rule was changed after I had seen that every value was below its price | Both rules' values are reported in every result |
| Taxes and trading costs of adding stocks are ignored | Any future purchase would need them |

## 9. Cold run

Run by Claude on 2026-12-10, from a new empty folder, exactly as a stranger would follow the README:

| Step | Result | Time (Eastern) |
|---|---|---|
| `git clone https://github.com/mnine393/FIN439-Capstone.git` (commit `5ef64a4`) | Cloned | 11:54:51 |
| New virtual environment, Python 3.13.14; `pip install -r requirements.txt` | Installed with no errors (only a "new pip available" notice) | 11:55:01 to 11:56:32 |
| `python -m pytest -q tests` with no keys and no SEC contact set | **208 passed** in 3 minutes 34 seconds | 11:56:32 |
| Start the app; request the home page, a Nike valuation and the saved Alphabet AI check | 200, 200, 200 | 12:00:08 to 12:00:29 |

**Offline check (same day):** with the network deliberately blocked inside Python, all six default companies valued
from the saved data (JPMorgan Chase correctly "not suitable") and the suggestion ran. **First failure:** none. Known
setup limits: Windows users may need `py` instead of `python`; tickers or dates beyond the saved data need internet and
an `SEC_USER_AGENT` contact; a new AI check needs a Purdue key.

## 10. AI use

| Tool and version | Dates | What it did | Check and disposition |
|---|---|---|---|
| Claude Code desktop app, Claude Opus 5.5 (Anthropic) | 2026-11-30 to 2026-12-10 | Planned the capstone, wrote the instructions for Codex, reviewed and repaired code (section 11), wrote the Stocks page, `run_changed_input.py` and `run_capstone.py`, ran every test and live check, drafted the documents from my answers | Every number in these documents comes from a saved output; my decisions and words are quoted and marked |
| OpenAI Codex CLI 0.169.0, GPT-5.6-Terra | 2026-12-01 to 2026-12-02 | Wrote `dcf.py`, `dcf_data.py`, `tesla_bridge.py`, `sizing.py`, `ai_filing_check.py`, `run_ai_check.py` and their tests in steps | Claude ran the tests (Codex could not run Python here) and sent failures back; section 11 lists what was wrong |
| Purdue GenAI Studio API, gpt-oss:120b | 2026-12-08 | The in-system filing check: three Alphabet attempts | Guarded by code; challenged by me (section 6) |
| Project 2 tools | 2026-11-10 to 2026-11-23 | See `docs/project2-submitted/validation-and-ai-use.md` | Unchanged |

The full task-by-task log is `docs/ai-use-log.md`; the disclosure summary is `docs/ai-disclosures.md`.

## 11. Material AI errors caught in the capstone

1. **Sent my email to Yahoo.** Codex's first price download put my SEC contact in the Yahoo request. Claude found it
   before it ran; the contact now goes only to sec.gov, and a test checks it.
2. **Beta was always 1.0, and no data was downloaded.** The first valuation build skipped the downloads; caught by
   running it live.
3. **Debt rule no company could meet.** The first debt rule (Claude's instruction) required three labels together;
   rewritten as four documented rules.
4. **Monthly prices where daily were needed,** and companies without an "operating income" label failed (Lilly,
   Nike); fixed with the daily check and rules B and C, which force review.
5. **Tesla had no price; sizing lost three valuation outputs in a refactor; a backtest row was mislabeled.** Found in
   Claude's live check, fixed in step 3B.
6. **The AI check read the table of contents.** Codex's section finder would have sent the AI a one-line contents entry
   instead of Item 7. Fixed to use line-start headings and the longest span; checked on five real 10-Ks.
7. **A general review could lift the AI half-limit,** contrary to my rules; removed.
8. **Purdue's AI:** missed reported figures, stitched quotes together and divided total revenue by capital spending
   and called it sales to capital (section 6). The guard rejected those answers.
9. **Claude's own errors on 2026-12-10, found by the full test run and by Miles before recording.** Rewriting this
   record broke the Project 2 locked-prediction page, which read its text from this file (6 tests failed; it now reads
   `docs/project2-submitted/validation-and-ai-use-corrected.md`). The Stocks page showed raw data in the Tesla
   comparison, and a Project 2 rounding rule displayed both risk-free rates as 0.05 and the equity risk premium as 0.04
   (true values 5.11%, 4.99% and 4.50%). Display only; no value or result changed. All 279 tests pass after the fixes.
