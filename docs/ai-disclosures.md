**AI use:** Codex writes the analysis code. Claude plans the work, writes instructions for Codex, reviews and tests its code, builds the website and drafts documents. Purdue GenAI Studio is planned for the company filing check but is not built yet. Miles is responsible for the final analysis and decision, which are not finished.

**Education, not investment advice.** This is a student project about a fictional foundation. Its values, limits and suggested portfolio changes are model results, not advice to buy, sell or hold any investment.

# AI disclosures

**Status: draft, December 1, 2026.** This file will be updated before submission. It does not replace the AI use and
"education, not investment advice" statements required at the start of the README, memo, each video and launch post.

## Course guidance

Miles told Claude that the teaching assistant said:

- the capstone is a new project that can build on earlier work; and
- because this is an AI project, AI use is okay if it is disclosed in the final submission and a Markdown (`.md`) file.

Claude was not part of that conversation. Miles has not told Claude whether the AI-closed problems below were discussed,
so this is not recorded as approval of them. The capstone instructions still require a new prediction written without AI
and put on GitHub before the run. Claude's plan also keeps the new run AI-closed.

## AI tools

| Tool | Use in this project | Status |
|---|---|---|
| OpenAI Codex, model GPT-5.6-Terra (version 0.167.0 recorded for Project 2 work through November 17; version 0.169.0 used for the capstone) | Wrote most of Project 2's analysis code and tests. Writes the capstone's analysis code and tests. | In use |
| Claude (Claude Code desktop app): Claude Opus 5.5 and Claude Fable 5.2 for Project 2; Claude Opus 5.5 for the capstone | Plans the work, writes instructions for Codex, reviews code, runs tests and drafts documents. Built the website and Ask Compass, and wrote Project 2's first locked-run script (`locked_run.py`). Suggested most of the capstone's portfolio rules. | In use |
| Ask Compass, optional Claude mode | Can answer questions using Compass results. It needs a paid Anthropic key. Claude tested this mode only with a stand-in for the AI, not a live one. | Built, not used live |
| Ask Compass, built-in mode | Uses fixed rules, not generative AI. | Works without AI |
| Purdue GenAI Studio | Planned to check company filings. `gpt-oss:120b` will be tested first. Miles has only used the service to list available models. | Not built or tested |

Project 1's Tesla model, tests and memo were also built with help from Claude and Codex. The details are in Project 1's
[validation and AI use record](https://github.com/mnine393/TICKER-research/blob/main/docs/validation-and-ai-use.md).

## Who decided what

- **Miles chose:** to build on Compass, add a DCF valuation for company tickers, suggest portfolio changes and use
  Purdue's AI. Miles also chose the DCF base value and the first five companies.
- **Claude suggested and Miles adopted for testing:** almost all of the other portfolio rules, plus Nike as a test
  company. Miles's first answers, Claude's suggestions and the rules adopted are in
  [portfolio-rules-record.md](portfolio-rules-record.md).
- **Claude suggested:** the starting DCF assumptions. Miles has not reviewed them yet.
- **To be completed by Miles:** reasons for the rules, a review of the DCF assumptions, company filing checks, the final
  recommendation and the decision to approve, revise, defer or reject the system.

## Checks and known AI mistakes

- Claude has run the capstone's tests so far. **These are not Miles's checks.**
- The DCF is not finished, and no company value from it should be used. Claude found missing data downloads, finance
  mistakes and missing tests in Codex's work. One of Claude's own instructions, the first debt rule, was also wrong.
- Codex's first Yahoo download code would have sent Miles's name and email to Yahoo. Claude found this before the code
  ran. The change that fixes it has not passed review and testing yet.
- Claude suggested a VT range in Project 2 that broke the 60% limit, and it used the return gap for a different portfolio.
- The details and repairs are in [reuse-and-repair.md](reuse-and-repair.md). Each task is listed in
  [ai-use-log.md](ai-use-log.md).
- **Example required for the capstone:** a Purdue AI answer that Miles challenged or corrected. **To be completed by
  Miles.** The 1970 date bug will not be used because Claude found it and Codex fixed it.

## Correction: earlier work described as written without AI

The submitted Project 2 and Lab 20 files say their predictions were written without AI. **That is not accurate.** Miles
typed both predictions before the saved runs, but Claude helped beforehand.

- **Project 2:** Claude chose the input, suggested that "no mix" might work, gave the result of a similar test and
  provided a sentence to fill in. Claude also wrote and ran the first locked test, so the run was not AI-closed. Claude
  explained the result before Miles wrote about it.
- **Lab 20:** Claude gave Miles numbers and questions that pointed toward the answer. Miles ran the test. Claude
  explained the result before Miles wrote about it.

This capstone will not use either prediction as AI-closed evidence. Claude has not changed the submitted Project 2 files.

## New AI-closed work

- **Week 15 prework:** Miles has not confirmed that it is complete. Claude had already mentioned possible date, unit and
  price mismatches, and had described some DCF problems. Miles's prework should list anything that could have
  influenced it. Claude has not seen or written an answer.
- **New locked prediction:** not started. Miles will choose the input, write the prediction, put it on GitHub and do the
  run with AI closed. Claude will not suggest inputs or answers, run the test early, or explain the result before Miles
  saves it and writes an explanation. Anything Miles already knows that could affect the prediction will be listed with
  it.

## Before submission

- [ ] Update the status of each tool, with the Purdue AI's exact model name and the dates it was used
- [ ] Add how the Purdue AI was used, how its answers were checked and Miles's own example
- [ ] Complete every item marked "to be completed by Miles"
- [ ] Add what Miles saw before the new prediction, and who did the run
- [ ] List the AI help used for the final memo, launch post, video scripts and transcripts
- [ ] Check that the README, memo, validation file, launch post and videos agree with this file
- [ ] Miles reviews this file and confirms that it is accurate
