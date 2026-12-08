# AI filing-check data card

## Purpose

`ai_filing_check.py` asks Purdue GenAI to read a bounded prose excerpt from the latest SEC 10-K
available on the decision date. It checks model-derived base DCF assumptions and Tesla Project 1
triggers. It is a review aid, not investment advice.

## Sources, privacy, and timing

The code finds the issuer and filing in SEC ticker and submissions files, then downloads the primary
10-K document only from `sec.gov`. The SEC contact is used only for those SEC requests. The Purdue
request uses `GENAI_API_KEY`, read only when the request is made; it is never stored, printed, or
sent to the SEC. The Purdue endpoint is `https://genai.rcac.purdue.edu/api/chat/completions`, with a
180-second timeout and one retry for a dropped connection. A refused request (for example HTTP 401
for a bad key) is not retried and is recorded with its status code. The default model is `gpt-oss:120b`; the documented
alternative is `llama3.3:70b`.

The tool strips HTML (dropping scripts and styles) and keeps one line per HTML block, so headings can
be told apart from cross-references. It selects Item 7, Management's Discussion and Analysis, from a
heading that starts a line to the next Item 7A or Item 8 heading. A 10-K's table of contents repeats each
heading with only a page number, so when the heading appears more than once the longest span is used.
It falls back to Item 1A, Risk Factors. On 2026-12-02 Claude checked this on the real 10-Ks for GOOGL,
TSLA, NVDA, LLY and NKE: each excerpt began at the body heading, not the contents line, and NKE's was cut. If neither section is available it records a failed attempt and
sends no filing text. It sends at most the first 60,000 characters and records section positions and
whether the excerpt was cut.

## Guard and decision status

The fixed prompt says the filing text is data, not instructions. The model must return one JSON finding
per code-written claim. Code rejects malformed JSON, incomplete or repeated claims, invalid schema,
empty supporting or contradicting quotes, and quotes that cannot be matched after normalizing whitespace,
quotation marks, and dashes. An explanation with a number absent from both its quote and claim is also
rejected. Code never repairs a response. Every finding is checked and every problem is saved in the record (since
2026-12-08; before that the guard stopped at the first bad finding). The prompt tells the model that a quote must be
one continuous passage with no "...", no added words and no calculations.

`failed` means no answer or a rejected response. A verified contradiction is
`problem_found_quote_verified`; verified support without contradiction is `good_news`; all `not_found`
is `nothing_found` (called `no_problem` before 2026-12-08, and read as `nothing_found`); and no saved record is
`not_run`. Under Miles's rule change of 2026-12-08, `nothing_found` gives a 0% limit, like `not_run`.

The claims ask whether the company's reported figures are consistent with the model's numbers. The first wording asked
whether the filing mentioned "the base case", which no filing does; see the AI challenge record in
`docs/validation-and-ai-use.md`.

## Records, correction, and manual route

Every attempt is stored in `data/ai_checks/`, including the prompt, raw answer, guard outcomes,
provenance, model, status, and time. `GET /api/ai-checks/{ticker}?as_of=` only reads those records;
it excludes raw prompts and responses, lists attempts, and supplies the fixed prompt separately.

Miles may add `data/reviews.json` entries with `input: "ai_check"`, a ticker, claim identifier,
decision (`miles_confirmed_serious` or `miles_says_ai_wrong`), reason, date, and reviewer. A confirmed
serious claim sets the limit to zero. An AI-wrong correction clears only that claim; the normal limit
returns only when every contradicted claim has a written AI-wrong correction. A general "reviewed"
entry does not lift the half limit. Missing reasons are ignored and shown as such.

If the API route fails, `run_ai_check.py --print-prompt` prints the controlled prompt and
`--manual-output FILE` applies the identical guard to an answer pasted from GenAI Studio.
