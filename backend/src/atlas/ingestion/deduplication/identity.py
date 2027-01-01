from __future__ import annotations

import re
from typing import Any


def source_mapping(record: dict[str, Any]) -> tuple[str, str, str | None]:
    record_type = record.get("record_type")
    if record_type == "wikipedia_article":
        language = str(record.get("language_code") or "und")
        source_id = f"wikipedia:{language}"
        native = record.get("source_id") or (f"page:{record['page_id']}" if record.get("page_id") else None)
        revision = str(record["revision_id"]) if record.get("revision_id") is not None else None
    elif record_type == "wikidata_entity":
        source_id = "wikidata"
        native = record.get("qid") or record.get("source_id")
        revision = str(record["lastrevid"]) if record.get("lastrevid") is not None else None
    elif record_type == "commons_media_metadata":
        source_id = "commons"
        native = record.get("source_id") or (f"page:{record['page_id']}" if record.get("page_id") else None)
        revision = str(record["source_revision_id"]) if record.get("source_revision_id") else None
    else:
        source_id = str(record.get("source") or "unknown").casefold().replace(" ", "_")
        native = record.get("source_id") or record.get("record_id")
        revision = None
    return source_id, str(native) if native is not None else "", revision


def canonical_content_id(source_id: str, source_native_id: str) -> str:
    if not source_native_id:
        raise ValueError("Stable source-native identity is required")
    safe_source = ":".join(re.sub(r"[^a-z0-9]+", "_", part.casefold()).strip("_") for part in source_id.split(":") if part)
    safe_native = re.sub(r"[^a-zA-Z0-9]+", "_", source_native_id).strip("_")
    return f"atlas:{safe_source}:{safe_native}"


def idempotency_key(record: dict[str, Any]) -> str:
    source_id, native, revision = source_mapping(record)
    signal = revision or record.get("sha1") or record.get("revision_timestamp") or "snapshot"
    return f"{source_id}|{native}|{signal}"
