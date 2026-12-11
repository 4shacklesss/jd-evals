"""Extract a JobPosting from one job description using an OpenAI-compatible API (DeepSeek)."""

import asyncio
import os
import sys
import time

from dotenv import load_dotenv
from openai import APIError, AsyncOpenAI
from pydantic import BaseModel, ValidationError

from schema import JobPosting

MAX_ATTEMPTS = 2  # first try + one retry, as the spec says

SYSTEM_PROMPT = """You extract structured data from a job description (JD).
Return ONLY one json object with exactly these keys, following these rules:

- company: company name as written in the JD.
- role_title: job title as written in the JD.
- work_mode: "remote", "hybrid", "onsite", or "unknown" if the JD does not say.
- us_work_auth_required: true if candidates must already be authorized to work in the US
  without sponsorship (e.g. "no visa sponsorship", "US citizens only");
  false if the JD explicitly says authorization is NOT required or sponsorship is offered;
  "unknown" if the JD does not mention it. Read negations carefully.
- f1_cpt_opt_friendly: true ONLY if the JD explicitly welcomes F-1 / CPT / OPT / international students;
  false if it explicitly excludes them; otherwise "unknown".
- pay_min, pay_max: numbers only, no "$", no commas, no "k" ("$120K" -> 120000).
  A single number means pay_min = pay_max. null if no pay is given.
- pay_unit: "hour", "year", or "unknown" (also "unknown" when no pay is given).
- deadline: application deadline as "YYYY-MM-DD"; null if none or if the full date cannot be determined.
- tech_stack: list of technologies explicitly mentioned (languages, frameworks, databases, cloud, tools),
  using their standard names (e.g. "Python", "FastAPI", "PostgreSQL", "AWS"). No soft skills, no duplicates.

Do not guess. If the JD does not state something, use "unknown" or null as described above.

Example output:
{"company": "Acme", "role_title": "Software Engineer Intern", "work_mode": "hybrid",
 "us_work_auth_required": "unknown", "f1_cpt_opt_friendly": true,
 "pay_min": 30, "pay_max": 40, "pay_unit": "hour", "deadline": "2026-03-01",
 "tech_stack": ["Python", "FastAPI", "PostgreSQL"]}"""


class ExtractResult(BaseModel):
    """Everything about one extraction call, not just the answer (run_eval needs the rest)."""

    posting: JobPosting | None = None  # None if every attempt failed
    raw_outputs: list[str] = []  # model text from each attempt, for failure analysis
    error: str | None = None  # last error if posting is None
    attempts: int = 0
    latency_s: float = 0.0  # summed over attempts
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str | None = None  # model version the API says it used


def make_client() -> AsyncOpenAI:
    load_dotenv()
    return AsyncOpenAI(
        api_key=os.environ["LLM_API_KEY"],
        base_url=os.environ["LLM_BASE_URL"],
    )


def _short_errors(e: ValidationError) -> str:
    # Pydantic's full message is long; keep "field: problem" pairs so the retry prompt stays small.
    return "; ".join(f"{'.'.join(map(str, err['loc'])) or 'json'}: {err['msg']}" for err in e.errors())


async def extract(client: AsyncOpenAI, jd_text: str) -> ExtractResult:
    result = ExtractResult()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": jd_text},
    ]

    for _ in range(MAX_ATTEMPTS):
        result.attempts += 1
        start = time.perf_counter()
        try:
            response = await client.chat.completions.create(
                model=os.environ["MODEL"],
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0,
                max_tokens=1000,
                # DeepSeek-specific: thinking is on by default and makes temperature ignored.
                extra_body={"thinking": {"type": "disabled"}},
            )
        except APIError as e:
            # The SDK already retried network errors / 429 / 5xx; don't retry again here.
            result.latency_s += time.perf_counter() - start
            result.error = f"API error: {e}"
            return result
        result.latency_s += time.perf_counter() - start

        if response.usage:
            result.prompt_tokens += response.usage.prompt_tokens
            result.completion_tokens += response.usage.completion_tokens
        result.model = response.model

        choice = response.choices[0]
        raw = choice.message.content or ""
        result.raw_outputs.append(raw)

        if choice.finish_reason == "length":
            result.error = "output was cut off (hit max_tokens)"
        elif not raw.strip():
            # Known DeepSeek JSON-mode quirk: content can come back as only spaces.
            result.error = "empty output"
        else:
            try:
                result.posting = JobPosting.model_validate_json(raw)
                result.error = None
                return result
            except ValidationError as e:
                result.error = f"invalid output: {_short_errors(e)}"

        # Show the model its bad answer and what was wrong, so the retry can fix it.
        if raw.strip():
            messages.append({"role": "assistant", "content": raw})
            messages.append({
                "role": "user",
                "content": f"Your json was invalid ({result.error}). Return the corrected json object only.",
            })

    return result


async def _main(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        jd_text = f.read()
    async with make_client() as client:
        result = await extract(client, jd_text)
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: uv run python extract.py data/jds/001.txt")
    asyncio.run(_main(sys.argv[1]))
