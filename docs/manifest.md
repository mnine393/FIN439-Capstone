**AI use:** Claude (Anthropic, Claude Code, Claude Opus 5.5) planned the work, wrote and checked much of the code and
drafted the documents; OpenAI Codex (GPT-5.6-Terra) wrote most of the engine; Purdue GenAI Studio (gpt-oss:120b) reads
10-K filings inside the system. The analysis choices and the decision are mine.

**Education, not investment advice.**

# Capstone submission manifest: Compass (Miles Nine)

**Decision (as of September 30, 2026):** keep the Meridian portfolio as it is (SGOV 3%, IEF 37%, USIG 0%, VT 60%) and
add no individual stocks now; **defer** the system for decision use until its values are tested against later returns,
the estimated filing inputs are reviewed and a higher growth cap is tested side by side.

| # | Item | Location | Notes |
|---|---|---|---|
| 1 | GitHub repository | https://github.com/mnine393/FIN439-Capstone | Public. Start with `python run.py`, then click Stocks (see README) |
| 2 | Generative-AI component | https://github.com/mnine393/FIN439-Capstone/blob/main/ai_filing_check.py | File `ai_filing_check.py`, function `run_check()`; guard `guard_response()`; runner `run_ai_check.py`; saved attempts in `data/ai_checks/` |
| 3 | Decision memo | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/decision-memo.md | Also attached in Brightspace |
| 4 | Validation and AI use, with the Locked Changed-Input Record | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/validation-and-ai-use.md | Also attached in Brightspace |
| 5 | Locked Changed-Input Record | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/locked-prediction.md | AI-off prediction commit [`a1b05a2`](https://github.com/mnine393/FIN439-Capstone/commit/a1b05a2) (2026-12-08 18:25 ET), before the run (`5ef64a4`) |
| 6 | Visible executed output | https://github.com/mnine393/FIN439-Capstone/blob/main/output/capstone_output.md | Material inputs, as-of date, results and the decision without running code |
| 7 | Launch post draft | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/launch-post.md | Also attached in Brightspace; not published |
| 8 | Video 1: How I built it with AI | VIDEO_1_LINK | YouTube, Unlisted · VIDEO_1_LENGTH (limit 6:00) |
| 9 | Video 1 transcript | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/transcript-video-1.txt | Corrected |
| 10 | Video 2: Technical overview | VIDEO_2_LINK | YouTube, Unlisted · VIDEO_2_LENGTH (limit 10:00) |
| 11 | Video 2 transcript | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/transcript-video-2.txt | Corrected |
| 12 | Video 3: Committee presentation (opens with the system running live) | VIDEO_3_LINK | YouTube, Unlisted · VIDEO_3_LENGTH (limit 8:00) |
| 13 | Video 3 transcript | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/transcript-video-3.txt | Corrected |
| 14 | Reuse, repair and AI disclosures | https://github.com/mnine393/FIN439-Capstone/blob/main/docs/reuse-and-repair.md | Reused Project 1 (`tesla/`, commit `ec5fa92`) and Project 2 (commit `2fe30b2`); disclosures in `docs/ai-disclosures.md`. Deployment: none (runs locally) |

**Access confirmation:** the repository is public, and all three videos are Unlisted and play while logged out
(checked ACCESS_CHECK_DATE).

## Frozen-file checklist

- Project 2 documents and videos are unchanged; copies are in `docs/project2-submitted/`.
- The locked prediction above the line in `docs/locked-prediction.md` is unchanged since commit `a1b05a2`.
- No key, password, token or `.env` file is in the repository (`.env.example` holds an empty placeholder only).

## Timestamp evidence index

TIMESTAMPS_PLACEHOLDER
