**AI use:** this prediction was written by Miles Nine with all AI tools closed. Claude provided the blank headings and a recap of how the system works; the input and prediction are mine.

**Education, not investment advice.**

# Locked Changed-Input Record

Written by: Miles Nine
Date and time written:12/8  6:16 pm
AI tools closed while writing (yes / no):Yes

## The one input I will change

Input name: Operating Income for Lilly
Current value: $26.3 billion
New value: $30 billion 

## Why I chose this input operating income is very important to a company as it is how much money they are making and money is like air to a business



## My prediction, before the run

What I expect to happen to the company value: I expect the companies value to increase


What I expect to happen to the portfolio suggestion: I expect a greater share of the company since it is growing and increasing in value, so we should buy more


Roughly how big I expect the change to be:3% increase


## How I will judge whether I was right:  I will look at the results from my model and see if they make sense and are close. 



---
Do not edit anything above this line after it is committed. The result goes in a new section below, after the run.

## After the run (added after commit a1b05a2; nothing above the line was changed)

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

## My explanation (Miles, in my own words)

Why was my size estimate off?

The value rose more than I guessed because extra profit is pure profit. The money Lilly reinvests to grow doesn't change, so every extra dollar of profit becomes free cash flow. A small rise in profit makes a bigger rise in free cash flow, and that translates to its value.

Why did the portfolio suggestion not change?

Its stock price is far too expensive. The price is about $1,157, which is about 2.25 times its value of $513, so it doesn't pass my 20% discount rule. I also haven't reviewed Lilly's filing inputs yet, so its operating income is an estimate the code calculated. And Lilly's AI check hasn't been run yet.

What would I do differently next time?

Next time I would do a little more research and remember that a higher value doesn't mean to buy, even if the company is doing better. My system only really buys when the price is well below the value, and it checks the data first. So I would also do a data check first.

*Process note: Claude explained the result after this prediction was committed. I then said these answers out loud, and Claude typed them in with light cleanup.*
