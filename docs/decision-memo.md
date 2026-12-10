**AI use:** Claude (Anthropic, Claude Code, Claude Opus 5.5) planned the work, wrote and checked much of the code and
drafted this memo from my answers; OpenAI Codex (GPT-5.6-Terra) wrote most of the engine and the valuation, sizing and
AI-check modules; Purdue GenAI Studio (gpt-oss:120b) reads 10-K filings inside the system. The analysis choices and the
decision are mine.

**Education, not investment advice.**

# Decision memo: should Meridian add individual stocks, and should it use Compass to decide?

**To:** Meridian Foundation investment committee · **From:** Miles Nine · **Date:** December 10, 2026 ·
**Data as of:** September 30, 2026 · **Horizon:** the next 7 years, reviewed quarterly

## Recommendation

**1. Action: keep the portfolio as it is: SGOV 3%, IEF 37%, USIG 0%, VT 60%. Add no individual stocks now.**
In my words: not because these stocks are bad, "but because we can't trust the system to act on them."

- **Condition:** this holds if the committee is comfortable with the current mix. That mix is expected to return about
  6.98% a year, a little below the 7.35% objective, with a 43.9% chance of meeting the objective over 7 years. "If they
  want more aggressive growth, then maybe buy some of the stocks anyway," but that decision should not rest on this
  system's values yet.
- **Committee ask:** (1) tell me whether Meridian wants more aggressive growth than the current mix gives; (2) approve
  keeping the current mix this quarter; (3) defer the decision on the system until the tests below are done.

**2. System: defer.** Compass works as built, but I would not use its stock values for a real decision yet. "Not
wanting to invest in some of the best stocks there are doesn't really make sense to me." Before I could approve it, I
need to "see better output that makes sense." Concretely: the tests under *What would move this to approve*.

## Who it is for and the constraints

The Meridian Foundation's investment committee: a $100 million endowment paying $750,000 a quarter, with an objective
of 7.35% a year (inflation plus 4%). Mandate limits: no fund above 60%, SGOV at least 3%. Rules I adopted for adding
stocks: at most 5% per stock, 20% in all individual stocks and 4 stocks; paid for by selling VT only; a stock is a
candidate only if its price is at least 20% below its value. A stock with unreviewed filing data, or a failed or
missing AI check, gets 0%. Edition A and B are kept and not submitted, as the course page directs; every input here is
limited to information public on September 30, 2026.

## What the system found

| Company | Price | Model value per share (low to high) | Price / value | Growth the price implies, years 1 to 5 |
|---|---|---|---|---|
| NVIDIA | $228.38 | $60.81 ($36.52 to $90.36) | 3.76 | more than 30% a year |
| Eli Lilly | $1,157.08 | $485.14 ($233.06 to $917.24) | 2.39 | more than 30% a year |
| Alphabet (GOOGL) | $344.08 | $167.39 ($98.91 to $260.45) | 2.06 | 28.4% a year |
| Nike | $35.40 | $33.46 ($20.90 to $50.83) | 1.06 | 2.2% a year |
| Tesla | $354.81 | $29.05 (Project 1 model, base FCFE) | 12.21 | not computed |
| JPMorgan Chase | n/a | not valued: banks are outside this method | n/a | n/a |

No company passes the 20% discount rule, so the suggestion is **add nothing**. The market is pricing NVIDIA, Lilly and
Alphabet to grow sales about twice as fast as my model allows. My model caps growth at 15%, fades it to 2.5% after year
5, and uses a five-year average margin. The system cannot tell whether my model is too cautious for exceptional
companies or the market is too optimistic. That is the reason for **defer**.

## Evidence the system works as built

- **Integration:** each company's value (corporate component) is passed to the portfolio rules (investment component),
  which apply the discount, review and AI gates and test the result against the mandate.
- **Generative AI, guarded and challenged:** Purdue's AI reads the 10-K and checks the model's assumptions. On Alphabet
  it first missed the 15% growth and 32% margin in the filing; I caught it and changed a rule. Later answers made up
  quotes and did the wrong sales-to-capital math; the code's guard rejected them. Alphabet's check stands as failed.
- **Locked prediction:** committed before the run (commit `a1b05a2`). Raising Lilly's 2025 operating income from $26.3
  billion to $30 billion raised its value 5.8% (I predicted about 3%), and the suggestion did not change (I predicted
  more Lilly). Lilly would need a value of at least $1,446 to pass the discount rule.
- **Cross-component test:** the Project 1 Tesla model and Compass disagree on price ($378.25 on Sept. 24 against
  $354.81 on Sept. 30), the risk-free rate (5.11% against 4.99%) and dates, so the system reports them as not compatible
  instead of blending them. Compass's own DCF cannot value Tesla because Tesla's filings lack usable debt labels.

## What the system cannot establish

- Whether these values are right. There is no test yet of whether the model's values predicted later returns.
- Lilly, NVIDIA and Nike's operating income: the code estimated it; I have not reviewed it against the 10-Ks. For
  Lilly's 2025, the two estimating methods give $26.3 billion (used) or $43.0 billion, so its value could be much higher.
- Banks, insurers and companies whose filings lack standard labels (JPMorgan Chase, Tesla's own DCF).
- Whether the AI filing check is reliable: one company checked, three attempts, none passed in full.

## What would move this to approve

1. A test of whether the model's past values predicted later returns, against the market.
2. My review of the estimated filing inputs for Lilly, NVIDIA and Nike.
3. A sensitivity run with a higher growth cap, reported next to the current one, decided on reasons and not on results.
4. AI checks that pass the guard for the companies being considered.

## Reversal triggers

- **Buy:** a company's price falls to at least 20% below its value and it passes the review and AI checks; or the
  committee asks for more growth and the tests above support the values.
- **Approve the system:** the four items above are done and the values make sense against the market.
- **Reject the system:** the backtest shows its values did no better than chance, or the AI check keeps failing.
- **Change the mix:** the expected return gap to the 7.35% objective widens, or the mandate changes.

Supporting files: `output/capstone_output.md` (all results), `docs/validation-and-ai-use.md` (tests, AI record, locked
record), `docs/locked-prediction.md`.
