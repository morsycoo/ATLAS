from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


RightsState = Literal["approved", "needs_review", "rejected"]


@dataclass(frozen=True)
class RightsAssessment:
    rights_status: RightsState
    reason: str | None = None
    evidence_url: str | None = None
    reviewed_at_utc: str | None = None
