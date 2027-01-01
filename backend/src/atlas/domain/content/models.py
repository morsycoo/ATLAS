from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanonicalContentIdentity:
    content_id: str
    content_type: str
    source_id: str
    source_native_id: str
    source_revision_id: str | None
    schema_version: str = "1.0.0"
