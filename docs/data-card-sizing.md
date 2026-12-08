# Sizing data card

## Purpose

`sizing.py` applies Miles's adopted testing rules to the same company valuations used by `/api/valuations`.

It produces a transparent suggestion, not a trade instruction.

## Inputs

- Company valuation records come through `server._one_valuation`.
- Tesla uses the Project 1 primary base FCFE value supplied by its existing valuation bridge.
- The daily price and price date come from that same valuation record.
- Tesla uses the Compass plain close on or before `as_of`; its Project 1 valuation date remains 2026-09-24.
- `data/reviews.json` is the only source of filing-input reviews.
- The filing artificial-intelligence check is not built.
- Therefore, every live candidate is `not_run` and has a zero limit.

## Review record format

The template is an empty JSON list.

Each completed entry must include `ticker`, `input_reviewed`, `decision`, `reason`, `date`, and `reviewer`.

Only an entry with `input_reviewed` equal to `filing_inputs` and `decision` equal to `reviewed`
removes a filing review gate.

A general `reviewed` entry does not release the AI check's half-limit. Only a claim-level `ai_check` entry with
`miles_says_ai_wrong` and a written reason clears a contradicted claim, and the normal limit returns only when every
contradicted claim is cleared. See `docs/data-card-ai-check.md`.

AI check statuses and limits: `not_run`, `failed`, `nothing_found` (every claim "not found"; Miles's rule change of
2026-12-08) and `miles_confirmed_serious` give 0%; `problem_found_quote_verified` gives half; `good_news` gives the
normal limit. Records saved as `no_problem` before that change are read as `nothing_found`.

## Rule handling

All policy numbers and their recorded source text are in `sizing.RULES`.

The starting allocation is copied from `recommendation.TARGET_ALLOCATION`.

Purchases are funded only by an equal sale of VT.

The layer ranks eligible companies by the lowest price-to-base-value ratio, then ticker.

It keeps at most four companies.

It scales chosen stock weights proportionally to the twenty percent aggregate cap.

## Comparison

Current and proposed mixes use the same Compass return dates and `as_of` date.

They also use the same seven-year horizon and monthly equivalent of the quarterly payout.

If common history is too short, the comparison is explicitly marked not available.

The legacy default backtest is shown only when it supports the mix.

It is not used to invent a stock-mix backtest.

When no stock is added, the proposed backtest row remains labelled Suggested portfolio and is marked as the
same as the current mix.  This preserves the comparison label without implying a different allocation.

## Limits

The output is rule testing based on saved data and model assumptions.

It is education, not investment advice.
