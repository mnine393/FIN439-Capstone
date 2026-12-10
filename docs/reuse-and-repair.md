**AI use:** OpenAI Codex repaired the engine; Claude found these mistakes, corrected the documents and drafted this record. Status updated 2026-12-10.

**Education, not investment advice.**

# Reuse and repair record

## What this capstone reuses

| Component | Source | Commit copied | Location here |
|---|---|---|---|
| Compass (portfolio rules, tests and website) | [Project 2](https://github.com/mnine393/FIN439-Project2) | `2fe30b2` | This folder |
| Tesla model (corporate valuation) | Project 1, in the [TICKER-research](https://github.com/mnine393/TICKER-research) repository | `ec5fa92` | `tesla/` |

- The Tesla copy is the repository version at `ec5fa92`. That is later than the Project 1 submission, so it also has the
  class apps added in Labs 16 to 19. An uncommitted change to `TSLA_model.xlsx` was left out.
- Unchanged copies of the submitted Project 2 documents are in `docs/project2-submitted/`. Nothing in the Project 2
  repository or its videos was changed.
- Tests before any repair, run by Claude on 2026-12-01: Compass 86 of 86 passed and Tesla 71 of 71 passed. Neither set
  caught the first mistake below.

## Repair 1: the allocation range broke the mandate

- **Mistake:** the submitted Project 2 recommendation let VT go up to 65%, but the mandate caps any fund at 60%. The
  3% SGOV / 37% IEF / 60% VT target was also never tested. All the evidence was for a plain 60/40.
- **Where it appears:** the Project 2 memo, README, manifest, app, visible output and Video 3.
- **Cause:** Claude suggested the range. It was stored only as text, so no code compared it with the mandate.
- **How it was found:** on 2026-12-01, Claude ran a 65% VT mix through the mandate checker, and it failed the 60% rule.
- **Effect on the Project 2 decision:** the evidence for rejecting the optimizer does not use this range. The
  recommended allocation does.
- **Repair:** VT's upper limit is now 60%. Miles kept the 3% SGOV / 37% IEF / 60% VT target in the capstone memo (2026-12-10). Because the target is also 60%, any rise
  in VT's share of the portfolio would break the cap. A lower target would leave room but would be a different
  portfolio.
- **Code repair (Codex, 2026-12-01):** the target and ranges are now numbers, the range text is built from them, and
  the app checks them against the mandate. One of the new tests fails if VT's limit goes back to 65%.
- **Retest (run by Claude, 2026-12-01):** all 93 Compass tests passed: the original 86 and 7 new ones. The locked
  Project 2 run still matches its saved output. The target was tested for the first time:

| | Expected return | Chance of meeting the objective | Chance of falling below $90 million | Backtest ending value | Worst drop |
|---|---|---|---|---|---|
| Target (3% SGOV / 37% IEF / 60% VT) | 6.98% | 43.86% | 37.25% | $200,005,078 | -22.54% |
| Plain 60/40 | 7.02% | 44.27% | 37.26% | $200,614,136 | -22.99% |

- **Follow-up fixes (done and tested):** the range text keeps a needed decimal, and the checker now tests the mixes
  where SGOV is at its limit (`tests/test_recommendation.py`). All 279 tests pass (2026-12-10).
- **Miles's own check:** not recorded separately; Claude's checks are listed above.

## Repair 3: the return gap was for a different portfolio

- **Mistake:** the committee ask said the recommended portfolio would fall about 0.3 points short of the 7.35%
  objective. That is the gap for a plain 60/40 (7.02%). The recommended target's gap is about 0.4 points (6.98%).
- **How it was found:** Claude compared the new target test with the submitted text on 2026-12-01.
- **Repair (done and tested):** the committee ask now calculates the gap from the target
  (`recommendation.committee_ask`, tested in `tests/test_recommendation.py`). The capstone memo uses the target's 6.98%.
- **Miles's own check:** not recorded separately; Claude's checks are listed above.

## Repair 2: the record gave Miles credit for checks Claude ran

- **Mistake:** the Project 2 validation file said tests were "run by me and Claude." Claude ran them, and nothing shows
  Miles ran them too. Claude also wrote "I corrected it" about the 1970 date bug in the Video 1 script. Claude found
  that bug and Codex fixed it.
- **Repair:** this copy of the validation file now says who did each check. Checks Miles has not recorded say "to be
  completed by Miles." Video 1 and the submitted files are unchanged.
- **For the capstone:** the 1970 bug will not be used as Miles's example of challenging or correcting the AI. That
  example must come from a check Miles does.
- **Miles's own check:** not recorded separately; Claude's checks are listed above.

## Repair 4: the earlier predictions were not AI-closed

Found by Claude on 2026-12-01 from its saved chat history. The submitted Project 2 and Lab 20 files say their predictions
were written without AI. That is not accurate.

- **Project 2 prediction:** Miles typed it, and it was on GitHub (commit `c0e9dda`) before the first saved run. Before
  that, Claude chose the input, suggested that "no mix" might work and gave the result of a similar 1-point test. It also
  gave Miles a sentence to fill in, which the prediction closely follows.
- **Project 2 run:** Claude wrote and ran the first version, so the run was not AI-closed. The first run by Miles found
  in the chat history is from 2026-11-23, while preparing Video 2. Claude explained the result before Miles wrote the
  sections labeled "my words."
- **Lab 20:** Miles typed the prediction before the run and ran the test. Before the prediction, Claude gave Miles
  trading numbers and questions that pointed toward the answer. Claude also explained the result before Miles wrote about
  it.
- **In this capstone:** neither prediction will be used as AI-closed evidence. Claude corrected the
  inherited wording in `docs/validation-and-ai-use.md`, `server.py` and the website on 2026-12-01. The unchanged
  submitted copy stays in `docs/project2-submitted/`.
- **New prediction (done):** Miles chose the input and wrote the prediction with AI closed, committed as `a1b05a2`
  before the run. Claude ran the test after the commit. Full record: `docs/locked-prediction.md` and the validation
  record, section 7.
- **Miles's own check:** not recorded separately; Claude's checks are listed above.
