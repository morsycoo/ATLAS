from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def stable_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def lineage_event(*, run_id: str, snapshot_id: str, input_reference: Any, output_record: dict[str, Any], transformation: str, code_revision: str | None, status: str = "success") -> dict[str, Any]:
    return {
        "lineage_id": f"{run_id}:{output_record.get('content_id') or output_record.get('relationship_id')}",
        "run_id": run_id,
        "snapshot_id": snapshot_id,
        "input_reference": input_reference,
        "input_hash": stable_hash(input_reference),
        "output_record_reference": output_record.get("content_id") or output_record.get("relationship_id"),
        "output_hash": stable_hash(output_record),
        "transformation": transformation,
        "code_revision": code_revision,
        "occurred_at_utc": utc_now(),
        "status": status,
    }


def failure_record(*, run_id: str, snapshot_id: str, record: dict[str, Any] | None, stage: str, error_code: str, message: str, retryable: bool = False) -> dict[str, Any]:
    source_id = record.get("source_id") if record else None
    native = record.get("source_id") if record else None
    return {
        "failure_id": f"{run_id}:{stage}:{record.get('record_id', 'unknown') if record else 'unknown'}:{error_code}",
        "run_id": run_id,
        "snapshot_id": snapshot_id,
        "phase": 2,
        "stage": stage,
        "source_id": source_id,
        "source_native_id": native,
        "phase1_record_id": record.get("record_id") if record else None,
        "error_code": error_code,
        "error_message": message[:500],
        "retryable": retryable,
        "attempt_count": 1,
        "occurred_at_utc": utc_now(),
    }
