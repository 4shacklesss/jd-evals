from datetime import date
from typing import Literal

from pydantic import BaseModel

# Shared type aliases so extract.py and scoring.py use the same definitions.
WorkMode = Literal["remote", "hybrid", "onsite", "unknown"]
PayUnit = Literal["hour", "year", "unknown"]
# Three-valued: the JD may simply not say, which is different from "false".
TriState = bool | Literal["unknown"]


class JobPosting(BaseModel):
    """Structured fields extracted from one job description."""

    company: str
    role_title: str
    work_mode: WorkMode
    us_work_auth_required: TriState
    f1_cpt_opt_friendly: TriState
    pay_min: float | None
    pay_max: float | None
    pay_unit: PayUnit
    deadline: date | None
    tech_stack: list[str]
