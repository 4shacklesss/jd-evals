# JD Extraction & Eval — Requirements (v0, one-day MVP)

## Goal
Use an LLM API to extract structured fields from job descriptions (JDs), then **evaluate** the extraction against hand-labeled answers: per-field accuracy, run-to-run stability, and a failure log. This is the first piece of a larger job-search agent.

Constraints: Python 3.11+, call the LLM SDK directly (no LangChain), API key in `.env`, the whole thing runnable with one command.

## Fields to extract (Pydantic model `JobPosting`)
| Field | Type | Notes |
|---|---|---|
| company | str | |
| role_title | str | |
| work_mode | "remote" / "hybrid" / "onsite" / "unknown" | |
| us_work_auth_required | true / false / "unknown" | watch for "not required" |
| f1_cpt_opt_friendly | true / false / "unknown" | true only if explicitly stated |
| pay_min, pay_max | float or null | numbers only |
| pay_unit | "hour" / "year" / "unknown" | |
| deadline | ISO date or null | |
| tech_stack | list[str] | normalized names, e.g. "FastAPI" |

## Data
- `data/jds/<id>.txt`: 15–20 JDs copied by hand (Butter, ProMazo, TheInterviews + Handshake).
- `data/golden.jsonl`: one line per JD, labeled **by me, by hand** = the golden set.

## Code
```
extract.py     # extract(jd_text) -> JobPosting; validate with Pydantic; retry once if JSON invalid
scoring.py     # pure functions: score_field(), score_tech_stack(), stability()  <- unit-testable
run_eval.py    # run every JD N=3 times concurrently (asyncio), save results, compute metrics
tests/test_scoring.py  # pytest tests for scoring.py
results/       # raw outputs + report.md per run (timestamped)
failures.md    # hand-written failure analysis
README.md
```

## Scoring rules
- Enum / boolean fields: exact match.
- pay_min / pay_max: equal within 0.01.
- deadline: exact date match.
- tech_stack: recall = |predicted ∩ golden| / |golden| (case-insensitive).
- Run 1 is used for accuracy; all 3 runs are used for stability.

## Metrics in `results/<run>/report.md`
1. Accuracy per field (e.g. us_work_auth_required: 18/20 = 90%).
2. Stability: % of JDs where all 3 runs give the same value, per field.
3. Latency (avg seconds per call) and cost (tokens × price).
4. Table of every wrong case: JD id, field, expected, got.

## Failure analysis (done by me)
For each wrong case in `failures.md`: what the JD said, what the model said, why I think it failed. Group into categories (negation misread / format parsing / info missing in JD / my label was wrong / other).

## Iteration (regression gate)
Fix the biggest failure category in the prompt → rerun the full eval → keep the change only if no field's accuracy drops. Record before/after in README.

## Optional (only if time)
- Compare two models (accuracy, stability, latency, cost).
- Note in README: with n=20, a 1-JD difference = 5 points → treat small differences as noise.

## Done when
`python run_eval.py` produces report.md, `pytest` passes, failures.md has at least 5 analyzed cases, README shows before/after numbers.
