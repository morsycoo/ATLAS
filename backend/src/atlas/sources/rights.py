from __future__ import annotations

from typing import Any


def normalize_license(record: dict[str, Any]) -> dict[str, Any]:
    """Normalize source claims but never approve a record automatically."""
    identifier = (record.get("license_identifier") or "").strip().casefold()
    name = (record.get("license_name") or "").strip().casefold()
    url = (record.get("license_url") or "").strip().casefold()
    usage = (record.get("usage_terms") or "").strip().casefold()

    if identifier == "pd" and "public domain" in name and "public domain" in usage:
        category = "public_domain_metadata"
        consistent = True
    elif identifier == "cc-by-sa-4.0" and "cc by-sa 4.0" in name and "by-sa/4.0" in url and "attribution-share alike 4.0" in usage:
        category = "cc_by_sa_4_0_metadata"
        consistent = True
    elif not any((identifier, name, url, usage)):
        category = "unknown_needs_review"
        consistent = None
    else:
        category = "unrecognized_or_incomplete"
        consistent = False

    required = (
        "title", "canonical_url", "creator_or_artist", "credit_text",
        "license_identifier", "license_name", "license_url", "usage_terms",
        "attribution_required", "copyright_status", "restrictions",
    )
    missing = [field for field in required if record.get(field) is None]
    empty = [field for field in required if record.get(field) == ""]
    return {
        "normalized_license_category": category,
        "license_metadata_consistent": consistent,
        "missing_rights_fields": missing,
        "empty_rights_fields": empty,
        "rights_review_status": "needs_review",
        "quarantined": True,
        "approved": False,
        "review_note": "No human rights approval is recorded; keep this item quarantined.",
    }
