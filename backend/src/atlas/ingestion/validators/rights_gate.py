from __future__ import annotations

from typing import Any


def route_rights(record: dict[str, Any]) -> str:
    state = record.get("rights", {}).get("rights_status")
    if state == "approved":
        return "silver"
    if state in {"needs_review", "rejected"}:
        return "quarantine_rights"
    return "failure"


def quarantine_reason(record: dict[str, Any]) -> str:
    rights = record.get("rights", {})
    return rights.get("review_reason") or f"rights_state:{rights.get('rights_status', 'unknown')}"
