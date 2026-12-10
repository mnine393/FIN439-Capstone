**AI use:** Claude (Anthropic, Claude Code, Claude Opus 5.5) planned the work, wrote and checked much of the code and
drafted the documents; OpenAI Codex (GPT-5.6-Terra) wrote most of the engine and the valuation, sizing and AI-check
modules; Purdue GenAI Studio (gpt-oss:120b) reads 10-K filings inside the system. The analysis choices and the decision
are mine (Miles Nine).

**Education, not investment advice.**

# Compass: company valuations joined to a portfolio decision

**FIN 439 capstone.** Compass values companies from their SEC filings (the corporate component) and passes each value
to the Meridian Foundation's portfolio rules (the investment component), which decide whether to add the stock and how
much. A Purdue GenAI Studio call reads each company's 10-K and checks the model's assumptions; code verifies every
quote it gives. It reuses Project 1 (the Tesla model, in `tesla/`) and Project 2 (Compass); see
[`docs/reuse-and-repair.md`](docs/reuse-and-repair.md).

## The decision (as of September 30, 2026)

**Intended user:** the Meridian Foundation investment committee: $100 million, $750,000 paid out each quarter, an
objective of 7.35% a year, no fund above 60%, SGOV at least 3%. **Question:** should it add individual stocks, and how
much of each?

1. **Action: keep the portfolio as it is** (SGOV 3%, IEF 37%, USIG 0%, VT 60%) and add no stocks now. None of the six
   companies tested is priced at least 20% below its value (Lilly $1,157 against $485; NVIDIA $228 against $61).
2. **System: defer.** The market prices NVIDIA and Lilly to grow more than 30% a year; the model caps growth at 15%.
   The system cannot tell which is right, so it is not ready for real decisions.

Committee ask, conditions and reversal triggers: [`docs/decision-memo.md`](docs/decision-memo.md). Every result without
running code: [`output/capstone_output.md`](output/capstone_output.md). Tests, the AI record and the Locked
Changed-Input Record: [`docs/validation-and-ai-use.md`](docs/validation-and-ai-use.md).

## Run it

You need Python 3.11 or newer. From this folder:

```bash
python -m pip install -r requirements.txt
python run.py
```

`python run.py` opens **http://127.0.0.1:8000**. Click **Stocks** in the menu: it values TSLA, NVDA, LLY, GOOGL, JPM
and NKE as of 2026-09-30 and shows the portfolio suggestion. Those six run from the saved data in `data/`, with no
internet and no key. If `python` is not found on Windows, use `py`. If port 8000 is busy, run
`python -m uvicorn server:app --port 8001` and open http://127.0.0.1:8001.

**Other tickers or dates** download from the SEC, Yahoo and FRED. The SEC requires a contact, so set one first
(PowerShell): `$env:SEC_USER_AGENT = "Your Name your@email.com"`. It is sent only to sec.gov.

## See every result without running anything

[`output/capstone_output.md`](output/capstone_output.md): each company's inputs, value, price and the growth its price
implies; the portfolio suggestion with every reason; the Tesla cross-component test; the locked record. To regenerate:

```bash
python run_capstone.py
```

## The AI filing check (the generative-AI component)

`ai_filing_check.py`, function `run_check()`, guarded by `guard_response()`. Saved results are shown without any key.
To run a new check you need a Purdue GenAI Studio key, set only in your own terminal and never in a file:

```powershell
$k = Read-Host "Purdue key" -AsSecureString; $env:GENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($k))
$env:SEC_USER_AGENT = "Your Name your@email.com"
python run_ai_check.py GOOGL --as-of 2026-09-30
```

If the API is unavailable: `python run_ai_check.py GOOGL --print-prompt` prints the exact prompt for the GenAI Studio
web chat, and `--manual-output answer.txt` runs the same guard on the pasted answer.

## Check it

```bash
python -m pytest -q
```

279 tests (208 for Compass and the capstone in `tests/`, 71 for the Project 1 Tesla model in `tesla/`), no network and no AI calls. They include a hand-calculated DCF, the Project 1 Tesla values, the date and
privacy rules, every portfolio gate and the AI guard.

## Capstone files

| Where | What |
|---|---|
| `dcf.py`, `dcf_data.py` | Company valuation: checked SEC inputs, prices, rates, beta, scenarios, sensitivity table |
| `tesla_bridge.py`, `tesla/` | Runs the Project 1 Tesla model and compares its inputs with Compass's |
| `sizing.py`, `data/reviews.json` | Miles's portfolio rules: discount, review and AI gates, limits, the suggestion |
| `ai_filing_check.py`, `run_ai_check.py`, `data/ai_checks/` | The Purdue AI filing check, its guard and every saved attempt |
| `run_capstone.py`, `run_changed_input.py`, `output/` | Visible output and the Locked Changed-Input run |
| `web/js/stocks.js` | The Stocks page |
| `docs/` | Memo, validation and AI use, locked prediction, launch post, manifest, data cards, rules record, AI-use log |

## Known limitations

- No test yet of whether the model's past values predicted later returns; that is why the system is deferred.
- Growth is capped at 15%; Lilly, NVIDIA and Nike operating income is estimated and awaits review.
- Banks cannot be valued; the AI check has run on one company and no attempt passed in full.
- Full list: `docs/validation-and-ai-use.md`, section 8.

---

# Reused from Project 2: Compass portfolio engine

Compass is a point-in-time portfolio engine with a website: how to allocate, how likely the money is to last, and
whether the process would have worked in real time. **Institution mode** is the Meridian Foundation; **personal mode**
is any saver's plan. The universe is four funds: **SGOV** (Treasury bills), **IEF** (7-10 year Treasury bonds),
**USIG** (investment-grade corporate bonds) and **VT** (global stocks). The Project 2 decision and documents are kept
unchanged in `docs/project2-submitted/`.

| Where | What |
|---|---|
| `run.py`, `server.py` | Start the app; the web service that serves every page and result |
| `web/` | The website (HTML, CSS, JavaScript; charts drawn with Plotly from `web/vendor/`) |
| `mandate.py`, `recommendation.py` | The mandate rules and checks; the committee recommendation |
| `cpi_signal.py`, `data.py`, `data/` | Point-in-time inflation (ALFRED), fund returns (Yahoo Finance), Treasury data (FRED) |
| `portfolio.py`, `mixes.py`, `frontier.py` | Mix search and the efficient frontier |
| `simulation.py`, `backtest.py`, `stress.py` | 10,000-path simulation, point-in-time backtest, stress run |
| `forecast.py`, `analyze.py` | Improved forecast, accuracy test, crisis replays, portfolio analyzer |
| `personal.py` | Personal plans |
| `committee.py`, `memos/` | Committee checks, votes and saved memos |
| `legends.py`, `screens.py` | Buffett and Burry holdings and screens |
| `assistant.py`, `assistant_offline.py` | Ask Compass chat |
| `locked_run.py`, `run_analysis.py` | Project 2's locked run and visible output (`output/visible_output.md`) |

## Legend portfolios

The legend endpoints read public Form 13F filings for Warren Buffett and Michael Burry. A filing reports a manager's
quarter-end holdings but can arrive up to 45 days later, so Compass always uses only the filing that was public on the
requested decision date. The listed weights are disclosures, not current holdings; any screen or analysis uses that
same point-in-time date and does not test today's disclosed weights on earlier years.

## Choose your own funds

Plans accept a universe of 2 to 15 Yahoo Finance tickers. Compass saves monthly adjusted closes in `data/prices/` so
later runs work offline, assigns familiar tickers a fund role, and uses a five percentage point grid for up to five
funds, a ten percentage point grid for six to eight, and an optimizer for nine to fifteen. The original four-fund
universe remains the default and continues to use its historical Treasury bill proxy.

The **Analyze** page takes any portfolio (tickers and dollars) and shows its risk score, where the risk comes from,
crisis replays (2008, 2020, 2022, a high-inflation year), a forecast range, and a test of how accurate past forecasts
were. **Ask Compass** (bottom-right button) answers questions by running the engine; it is free in its built-in mode
and needs no key. See `docs/ai-assistant.md`.

## Run the Project 2 pages

You need Python 3.11 or newer. From this folder:

```bash
python -m pip install -r requirements.txt
python run.py
```

`python run.py` starts Compass and opens **http://127.0.0.1:8000** in your browser. The first institution page takes
about ten seconds while it runs 10,000 simulations and an 18-year backtest; after that it is instant.

Everything needed is saved in `data/`, so it runs **without internet access**. Nothing needs a key or an account.

## Forecast and portfolio analysis application programming interface

The additive endpoints are `POST /api/analyze`, `POST /api/compare`, `POST /api/calibration`, `GET /api/risk-profile/questions`, and `POST /api/risk-profile`. The analyze endpoint accepts holding dollars and optional role names; it returns history, risk contributions, fees, two forecasts, crisis replays, and flags. See `docs/data-card-forecast.md` for sources and limitations.

If `python` is not found on Windows, try `py` instead of `python`. If port 8000 is busy, close the other program or
run `python -m uvicorn server:app --port 8001` and open http://127.0.0.1:8001.

## Project 2 visible output

`output/visible_output.md` holds the material inputs, the decision date, the inflation figure as known, the three
portfolios with their mandate verdicts, the stress run, the simulation and the backtest. To regenerate it:

```bash
python run_analysis.py
```

## Project 2 tests

```bash
python -m pytest -q
```

The Project 2 tests pin the hand-checked Meridian results, check that the backtest never uses future data (the look-ahead test),
and cover personal mode, the stress run, the committee votes and the number checker. All tests pass.

## What each page shows

**Personal mode**

| Page | What it shows |
|---|---|
| Home | The plan form |
| Summary | Chance of reaching the goal, the return the plan needs, the monthly contribution for an 80% chance |
| Safety net | The emergency reserve, set aside in cash before anything is invested |
| Allocation | The plan's mix next to two baselines (equal weight and 60/40), each with pass or fail on your rules |
| Will I make it? | 10,000 simulated futures in today's dollars, as a fan chart |
| If you had started | A point-in-time backtest of the plan and both baselines |
| How fragile is this? | The stress run and the stop condition |
| What to do today | Exact buys and sells from what you hold now |
| Policy statement | Your rules, written as an investment policy statement |
| Committee review | Three AI committee members review the plan |

**Institution mode (Meridian Foundation)**

| Page | What it shows |
|---|---|
| Committee summary | The objective, the stop condition, the evidence and the recommendation |
| Mandate and compliance | The rules, and the three portfolios checked against each rule |
| Inflation signal | The Consumer Price Index as known on the decision date, with its data card |
| Efficient frontier | All 1,771 mixes by risk and return; the few that meet every rule |
| Will the money last? | 10,000 seven-year paths with the quarterly payouts; the chance of dipping below $90 million |
| Would it have worked? | The point-in-time backtest, 2011 to 2026 |
| Stress lab | Change the cap, reserve, objective, data window or stop threshold and rerun |
| Locked prediction | The prediction written before the run, beside the result |
| Committee review | Three AI committee members review the optimizer |

## How it works

## Diversify beyond four funds

Custom universes can include from two to fifteen Yahoo Finance tickers, including individual stocks. Compass keeps the
five-percentage-point grid through five holdings and the ten-percentage-point grid through eight; larger universes use
a constrained optimizer, then displays whole-percentage weights. Optional diversification limits cap an individual
stock, all individual stocks together, and require a minimum count of holdings at or above two percent. The default
four-fund universe and its documented results remain unchanged.

1. **Mandate first.** `mandate.py` holds every rule as an editable constant: the objective, the benchmark (60% VT,
   40% IEF), the risk measure, long-only, fully invested, at least 3% in SGOV and IEF (four quarterly payouts), and
   no fund above 60%.
2. **Point-in-time signal.** `cpi_signal.py` reads the Consumer Price Index as it was published on each decision date
   (ALFRED vintages), never today's revised numbers. Inflation as known plus 4% is the return objective.
3. **Estimates.** `data.py` builds monthly total returns from July 2008 to September 2026. Before SGOV existed (mid-2020)
   the 3-month Treasury bill rate stands in for it. See `docs/data-card-prices.md`.
4. **The search.** `mixes.py` and `portfolio.py` evaluate every long-only mix in 5-point steps and pick the
   lowest-volatility mix that meets every rule.
5. **Testing the process.** `simulation.py` (10,000 paths of real historical months), `backtest.py` (each month uses only
   data known that day), and `stress.py` (one change at a time, with a stop condition set before looking at results).
6. **Personal mode.** `personal.py` reuses the same engine with a personal mandate.
7. **The AI committee.** `committee.py` computes every number and every vote in code. The memos are written by
   artificial intelligence from those numbers only, and the app highlights any number in a memo that the code did not
   compute.
8. **The website.** `server.py` serves the results as JSON under `/api`; `web/` is the website.

## Optional: live committee review

The saved committee memos work without any setup. To have Claude write new memos live, install the optional
`anthropic` package (already in `requirements.txt`) and set `ANTHROPIC_API_KEY` in your own environment before starting
Compass. `.env.example` is only a reminder; **never commit a real key**.

## Project documents

- `docs/decision-memo.md`: the recommendation
- `docs/validation-and-ai-use.md`: sources, tests, results, limitations, AI use and the Locked Changed-Input Record
- `docs/data-card.md` and `docs/data-card-prices.md`: the data cards
- `docs/ai-use-log.md`: every AI task, with my check
- `locked_run.py` and `output/locked_run_output.txt`: the locked changed-input run

The earlier Streamlit version of the app (kept to show how the project changed) runs with
`python -m streamlit run legacy/streamlit_app.py`.
