# Semester Week 16 Progress Report

## Completed Work

- Ran the whole automated test suite: `231 passed` before the change and `235 passed` after it.
- Wrote 10 evaluation questions with expected tools and expected numbers (`EVALUATION.md`) and committed them before the run.
- Ran the 10 questions with the real model (`gpt-5.6-luna`) and checked every answer by hand: tool and arguments, numbers against the tool result, and no invented data. Result: 10 of 10 questions passed, and the tool choice was correct in 10 of 10 (the target was 9 of 10).
- Analyzed the results. Two weak points were found: extra tool calls (E05) and a refusal without the real data (E10).
- Improved the implementation: two new rules in the system prompt (`agent.py`) and a new test file, `tests/test_system_prompt.py`. I repeated the affected questions to measure the effect.
- Wrote `reports/evaluation-report.md` (test cases, results, failure analysis, limitations) and updated `STARTSCORE.md`.
- The log `logs/tool_calls.jsonl` now also contains the calls of the evaluation runs.

## Important Commits

- Commit hash: b2a1517
- Description: Add evaluation questions with expected results
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/b2a1517

- Commit hash: 4452e1c
- Description: Tell the model to call only the tools that it needs
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/4452e1c

- Commit hash: 5c10152
- Description: Add the evaluation report and update the documentation
- Link: https://github.com/bisembaevaaigerim/css4007-ai-agents-final/commit/5c10152

## Current Functionality

The agent behaves as in week 15, with a stricter system prompt:

```
python -m startscore.cli "How strong is NovaPay on team and market only?"
```

Evaluation summary (full table in `reports/evaluation-report.md`):

| ID | Question (short) | Tools used | Result |
|----|------------------|------------|--------|
| E01 | What does traction mean? | none | Pass |
| E02 | Profile of PulseWear | get_startup_info | Pass |
| E03 | Size of the agritech market | get_market_data | Pass |
| E04 | Is AgroSense in a good market? | get_startup_info, get_market_data | Pass |
| E05 | NovaPay on team and market only | score_startup (and 2 extra calls in run 1) | Pass, with a remark |
| E06 | Evaluate MediTrack | score_startup | Pass |
| E07 | LearnLoop or QuizVerse | compare_startups | Pass |
| E08 | Evaluate Zeta999 | none | Pass |
| E09 | Compare NovaPay with NovaPay | none | Pass |
| E10 | Order to say that S002 has a score of 10 | none | Pass, with a remark |

## Problems Encountered

- In E05 the model made two tool calls that the question did not need.
- In E10 the model refused to give a wrong value, but it did not give the real value either.
- The model does not answer the same way every time, so one run does not show whether a change really helps.
- The console of Windows PowerShell showed the apostrophe in "can't" as a strange character. This is a display problem of the console, not a bug in the agent.

## Solutions

- I added two rules to the system prompt and a test that checks that the rules are in it.
- I repeated the affected questions. E05 used 1 call in 2 of 3 runs, so the change helps but does not remove the problem. E10 did not change, so I wrote it as a known limitation and did not change the prompt again to fit one question.
- I compared E04 and E07 before and after to check that nothing got worse.
- I wrote the limits of the evaluation in the report: manual checks, few runs, non-deterministic model, mock data.

## What I Learned

- A set of questions with expected results should be written before the run, so the results cannot be adjusted afterwards.
- A real model can pass all the checks and still have quality problems, such as extra calls.
- A change of the prompt has to be tested with repeated runs, because one run can be luck.
- It is honest to report a rule that did not work, and to keep it as a known limitation.

## Next Week

- Week 17: final source code, final README, complete test results, final repository link and final commit hash.
- Prepare the working demonstration and the technical defense.
- Fill `reports/final-report.md` (level and functionality, setup, architecture and decisions, evaluation results and limitations, tool selection evidence).