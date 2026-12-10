# Portfolio rules record

This is a record of choices, not a prediction. The Locked Changed-Input Record is separate. Claude asked the
questions, wrote the form and discussed the options, so these choices were not made with AI closed.

## First answers from Miles

Saved by Claude on 2026-12-01 2:17 PM, before any DCF result had been shown to Miles. Copied exactly as typed, including the
words left over from the form:

> VT: keep 60% and rebalance whenever it goes over  the target to _65%, because...
> Discount: price must be 5% below the base / low value, because...
> Limits: _10% in one stock, 80% in all individual stocks, because its good to diversify
> Pay for it by selling: a bit of everything, because helps keep diversifies
> Test: TSLA, NVDA, Lilly, Google, and one bank or insurer: chase, because these are all massive companies that perform well

## Status of each answer

| Rule | Status |
|---|---|
| VT | Not final. The answer gives both 60% and 65%. A 65% target breaks the mandate's 60% cap. No reason given. |
| Discount | 5%. Not final: base or low value was not chosen, and no reason was given. |
| One stock | 10% |
| All individual stocks | 80%. Not final: waiting for Miles to confirm after reviewing the effect on diversification. |
| Pay for it by selling | A bit of everything. The exact method is not final, and the 3% reserve must stay in place. |
| Companies | Tesla, NVIDIA, Eli Lilly, Google (share class not chosen) and Chase (JPMorgan Chase, the expected "not suitable" example) |

Any later change will be added below with its date and reason. The answers above will not be edited.

## Second answers from Miles

Saved by Claude on 2026-12-01 2:22 PM, after Claude explained the tradeoffs and before any DCF value had been calculated. Copied
exactly as typed:

> I want VT to only be like 5% bc i want to diversify, base value, lets go 30% bc i like growth, i want to own a lot more than 4 funds

| Rule | Status |
|---|---|
| VT | About 5%. Not final: Miles has not confirmed it after hearing that VT is already a broad global fund, and has not said what replaces it or whether 5% is a target or a limit. |
| DCF value to use | Base value. |
| Discount | Still 5% from the first answers, unless the 30% below means the discount. |
| 30% | Not final. It could be the limit for all individual stocks or the required discount. |
| Limit on all stocks, including stock funds | Not answered. |
| Funds | More than the four in the Project 2 mandate. Funds and amounts not chosen. This would change the mandate, so it must be shown as a new mandate and compared with the Project 2 one. |
| Pay for it by selling | Not final: the exact method has not been chosen. |

## Rules adopted for testing

Saved by Claude on 2026-12-01 2:29 PM, before any DCF value had been calculated. Miles asked Claude for recommendations and
then replied, exactly as typed:

> lets go with your recs

**Where these rules came from:** Claude suggested every rule below except using the DCF base value and the first five
companies, which Miles chose. Miles adopted them for testing. Claude's reasons are not Miles's reasons. Miles's own
reasons: **not given.** On 2026-12-10 Miles chose to leave these rules as adopted for testing without his own reasons
yet. His own reasoning is recorded for the rule he changed (rule change 1, below) and in `data-card-dcf.md`.

| Rule | Adopted for testing | Miles's earlier answer |
|---|---|---|
| Main stock fund | Keep VT; keep the four Project 2 funds, with USIG at 0% | VT about 5%; "a lot more than 4 funds" |
| Starting portfolio | SGOV 3%, IEF 37%, USIG 0%, VT 60% | VT 60% or 65%, then about 5% |
| All stocks together (VT plus individual stocks) | Target 60%, the most allowed; range 55% to 60% | Not answered |
| VT range | 40% to 60%. VT cannot go above 60%; sell some VT if it does | Same as the starting portfolio |
| How purchases are paid for | Sell only VT, for the same dollar amount | "a bit of everything" |
| Reserve | At least 3% in SGOV | Not changed |
| Limit per stock | 5% | 10% |
| Limit for all individual stocks | 20%, and no more than four stocks | 80%, then 30% (meaning not confirmed) |
| Discount | The price must be at least 20% below the DCF base value | 5%; base value chosen later |
| Companies | Tesla, NVIDIA, Eli Lilly, GOOGL, JPMorgan Chase and Nike | The same list without Nike, and with "Google" instead of a share class |
| AI check fails or gives no usable answer | Do not buy the stock | Not answered |
| AI finds a problem and code finds the exact quote in the filing | Cut the stock's limit in half until Miles reviews it | Not answered |
| Miles agrees the problem is serious | Set the limit to 0% | Not answered |
| Miles decides the AI was wrong | Record why, then restore the normal limit | Not answered |
| AI finds good news or no problem | No change. The AI can never raise a limit | Not answered |

Buying nothing is always a possible result. The new VT and all-stock ranges have not been tested. The original
companies were chosen because they are large and have done well. Claude suggested Nike as a well-known company that has
struggled, without looking up its current results. Nike makes the list less one-sided but does not remove that bias.

If a rule changes after Miles sees results, the change, date and reason will be added below, and both versions will be
reported.

### Rule change 1: an AI check that finds nothing (2026-12-08)

- **Before:** an AI check that found nothing (every claim "not found") counted as "no problem" and kept the normal 5%
  limit.
- **After:** it counts as `nothing_found` and gives a 0% limit, the same as a check that was not run.
- **Why, in Miles's words:** "If the AI finds nothing, that stock shouldn't be allowed up to 5% of the portfolio,
  because we don't know anything about it."
- **What prompted it:** the first live check (GOOGL) said "not found" for figures that were in the filing. See the AI
  challenge record in `docs/validation-and-ai-use.md`.
- **Both versions:** under the old rule GOOGL's AI status allowed 5%; under the new rule it allows 0%. The suggestion
  is "add nothing" under both, because GOOGL fails the 20% discount rule either way.
