from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _signal(record: dict[str, Any]) -> str:
    return str(record.get("revision_id") or record.get("lastrevid") or record.get("sha1") or record.get("upload_timestamp") or record.get("canonical_url") or record)


def compare_records(old_records: list[dict[str, Any]], new_records: list[dict[str, Any]], *, old_snapshot_id: str, new_snapshot_id: str) -> dict[str, Any]:
    old = {str(record.get("record_id")): record for record in old_records if record.get("record_id")}
    new = {str(record.get("record_id")): record for record in new_records if record.get("record_id")}
    new_ids = sorted(set(new) - set(old))
    missing_ids = sorted(set(old) - set(new))
    unchanged = sorted(key for key in set(old) & set(new) if _signal(old[key]) == _signal(new[key]))
    updated = sorted(key for key in set(old) & set(new) if _signal(old[key]) != _signal(new[key]))
    tombstones = [
        {
            "tombstone_id": f"{old_snapshot_id}:{record_id}",
            "record_id": record_id,
            "source_id": old[record_id].get("source_id"),
            "prior_snapshot_id": old_snapshot_id,
            "new_snapshot_id": new_snapshot_id,
            "status": "deactivated",
            "reason": "source_record_missing_from_new_snapshot",
            "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        for record_id in missing_ids
    ]
    return {"new": new_ids, "unchanged": unchanged, "updated": updated, "missing": missing_ids, "tombstones": tombstones}
