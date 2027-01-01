from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceReference:
    source_id: str
    source_native_id: str
    canonical_url: str | None
    phase1_record_id: str | None
    snapshot_id: str
    retrieved_at_utc: str | None
