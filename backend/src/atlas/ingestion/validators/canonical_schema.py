from __future__ import annotations

from datetime import datetime
from typing import Any


REQUIRED = ("schema_version", "content_id", "content_type", "source_id", "source_native_id", "snapshot_id", "run_id")
CONTENT_TYPES = {"article", "entity", "media_metadata"}


def validate_record(record: dict[str, Any]) -> list[str]:
    errors = [f"missing_{field}" for field in REQUIRED if record.get(field) in (None, "")]
    if record.get("content_type") not in CONTENT_TYPES:
        errors.append("unsupported_content_type")
    if record.get("rights", {}).get("rights_status") not in {"approved", "needs_review", "rejected"}:
        errors.append("invalid_rights_status")
    if record.get("content_id") and not str(record["content_id"]).startswith("atlas:"):
        errors.append("invalid_content_id_namespace")
    return errors


def validate_relationship(record: dict[str, Any]) -> list[str]:
    errors = []
    for field in ("relationship_id", "source_content_id", "target_source_native_id", "evidence_property", "snapshot_id", "run_id"):
        if record.get(field) in (None, ""):
            errors.append(f"missing_{field}")
    if record.get("evidence_property") not in {"P18", "P373"}:
        errors.append("unsupported_relationship_property")
    return errors
