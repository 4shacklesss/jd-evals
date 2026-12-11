# CLAUDE.md

## Project
JD extraction + LLM eval. An LLM extracts structured fields from job descriptions; I evaluate it against a hand-labeled golden set (per-field accuracy, run-to-run stability, failure analysis).
Full requirements: `JD_Eval_Spec.md`. Read it before any task.

## Why this exists
This is a learning project. I'm a CS student preparing for AI engineering internship interviews (LLM evaluation, Python backend). “I must understand the design, the reasons behind each choice, and how it can fail, well enough to answer questions about any part, so understanding matters more than speed.

## How we work
- Do ONLY the step I name in my message. Don't start the next step, don't add extra files or features.
- Before writing code for a new step, give a short plan (files, functions, why) and wait for my OK.
- After writing code, explain it section by section: what it does and why this approach. Point out anything a beginner would find tricky (async, Pydantic validation, error handling).
- `scoring.py`, `tests/test_scoring.py` and `failures.md` are written by ME. For these, only review: list bugs and missed edge cases, don't rewrite.
- `data/golden.jsonl` is labeled by me by hand. Never generate or edit labels.
- I run the commands myself. Tell me what to run and what output to expect.
- Suggest a git commit message at the end of each step.

## Tech rules
- Python 3.11+. Call the LLM provider's official SDK directly. No LangChain or other agent frameworks.
- Pydantic v2 for the `JobPosting` model and output validation.
- asyncio for concurrent API calls (keep concurrency small, e.g. 5).
- Secrets only in `.env` (never commit it). Keep `.env.example` updated.
- Scoring functions must be pure functions (no API calls, no file I/O) so they're easy to test with pytest.
- Save every run's raw outputs and report under `results/<timestamp>/`. Never overwrite old runs; I compare before/after.
- Keep code simple and readable over clever. Add short comments only where the reason isn't obvious.

## Commands
- Set up: `python -m venv .venv`, activate it, `pip install -r requirements.txt`
- Run eval: `python run_eval.py`
- Tests: `pytest`