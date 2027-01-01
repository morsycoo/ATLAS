from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from atlas.ingestion.deduplication.identity import canonical_content_id, source_mapping


def utc_timestamp(value: Any) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid timestamp: {value}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def valid_url(value: Any) -> bool:
    if not value:
        return False
    parsed = urlparse(str(value))
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _rights(record: dict[str, Any]) -> dict[str, Any]:
    if record.get("record_type") == "commons_media_metadata":
        state = record.get("rights_review_status") or "needs_review"
        return {
            "rights_status": state,
            "review_reason": record.get("rights_review_note") or record.get("review_note"),
            "source_page_reviewed": bool(record.get("source_page_reviewed")),
            "license_evidence_reviewed": bool(record.get("license_evidence_reviewed")),
        }
    source = "wikipedia" if record.get("record_type") == "wikipedia_article" else "wikidata"
    return {
        "rights_status": "approved",
        "policy_basis": f"source_policy:{source}:blueprint_scope_decision",
        "review_reason": "Source-level policy routing; item-level Commons review is not applicable.",
    }


def normalize_record(record: dict[str, Any], *, snapshot_id: str, run_id: str) -> dict[str, Any]:
    source_id, native_id, revision_id = source_mapping(record)
    if not native_id:
        raise ValueError("missing_source_native_id")
    content_id = canonical_content_id(source_id, native_id)
    record_type = str(record.get("record_type") or "unknown")
    content_type = {
        "wikipedia_article": "article",
        "wikidata_entity": "entity",
        "commons_media_metadata": "media_metadata",
    }.get(record_type, record_type)
    url = record.get("canonical_url") or record.get("description_url")
    if url and not valid_url(url):
        raise ValueError("invalid_canonical_url")
    normalized: dict[str, Any] = {
        "schema_version": "1.0.0",
        "content_id": content_id,
        "content_type": content_type,
        "source_id": source_id,
        "source_native_id": native_id,
        "source_revision_id": revision_id,
        "phase1_record_id": record.get("record_id"),
        "topic_id": record.get("topic_id"),
        "topic_family": record.get("topic_family"),
        "title": record.get("title"),
        "language_code": record.get("language_code"),
        "canonical_url": url,
        "availability_status": "active" if record.get("collection_status") == "collected" else "unavailable",
        "rights": _rights(record),
        "source_reference": {
            "source": record.get("source"),
            "source_project": record.get("source_project"),
            "source_native_id": native_id,
            "canonical_url": url,
            "retrieved_at_utc": utc_timestamp(record.get("collected_at_utc") or record.get("retrieved_at_utc")),
            "phase1_record_id": record.get("record_id"),
            "raw_evidence": record.get("raw_response_files") or record.get("raw_response") or record.get("raw_metadata_batch"),
        },
        "source_fields": record,
        "snapshot_id": snapshot_id,
        "run_id": run_id,
    }
    if record_type == "wikipedia_article":
        normalized["article"] = {
            "page_id": record.get("page_id"),
            "revision_timestamp": utc_timestamp(record.get("revision_timestamp")),
            "extract_character_count": record.get("extract_character_count"),
            "extract_available": record.get("extract_available"),
            "wikidata_qid": record.get("wikidata_qid"),
            "text_original": record.get("extract"),
        }
    elif record_type == "wikidata_entity":
        normalized["entity"] = {
            "qid": record.get("qid"),
            "labels": record.get("labels", {}),
            "descriptions": record.get("descriptions", {}),
            "aliases": record.get("aliases", {}),
            "wikipedia_sitelinks": record.get("wikipedia_sitelinks", {}),
        }
    elif record_type == "commons_media_metadata":
        normalized["media"] = {
            "page_id": record.get("page_id"),
            "description_url": record.get("description_url"),
            "mime_type": record.get("mime_type"),
            "modality": record.get("modality"),
            "file_size_bytes": record.get("file_size_bytes"),
            "width_pixels": record.get("width_pixels"),
            "height_pixels": record.get("height_pixels"),
            "duration_seconds": record.get("duration_seconds"),
            "sha1": record.get("sha1"),
            "upload_timestamp": utc_timestamp(record.get("upload_timestamp")),
            "creator_or_artist": record.get("creator_or_artist"),
            "credit_text": record.get("credit_text"),
            "license_identifier": record.get("license_identifier"),
            "license_name": record.get("license_name"),
            "license_url": record.get("license_url"),
            "media_binary_downloaded": bool(record.get("media_binary_downloaded")),
        }
    return normalized


def normalize_relationship(record: dict[str, Any], *, snapshot_id: str, run_id: str, target_content_id: str | None) -> dict[str, Any]:
    source_qid = record.get("source_qid")
    property_id = record.get("property_id")
    target_value = record.get("target_value")
    if not source_qid or not property_id or not target_value:
        raise ValueError("relationship_missing_required_field")
    return {
        "schema_version": "1.0.0",
        "relationship_id": record.get("record_id") or f"{source_qid}_{property_id}_{target_value}",
        "source_content_id": canonical_content_id("wikidata", source_qid),
        "target_content_id": target_content_id,
        "target_source_native_id": target_value,
        "relationship_type": record.get("property_name") or property_id,
        "evidence_property": property_id,
        "evidence_source_id": source_qid,
        "topic_id": record.get("topic_id"),
        "snapshot_id": snapshot_id,
        "run_id": run_id,
        "resolution_status": "resolved" if target_content_id else "unresolved",
        "source_fields": record,
    }
