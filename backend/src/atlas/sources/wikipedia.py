from __future__ import annotations

from typing import Any


def article_record(
    page: dict[str, Any], *, language: str, topic_id: str, topic_family: str, qid: str,
    request_url: str | None = None, http_status: int | None = None,
    response_size_bytes: int | None = None, collected_at_utc: str | None = None,
) -> dict[str, Any]:
    """Normalize one returned Wikipedia page without copying article text."""
    revisions = page.get("revisions") or []
    revision = revisions[0] if revisions else {}
    extract = page.get("extract")
    page_id = page.get("pageid")
    return {
        "record_id": f"wikipedia_{language}_{topic_id}",
        "topic_id": topic_id,
        "topic_family": topic_family,
        "wikidata_qid": qid,
        "source": f"{language} Wikipedia",
        "record_type": "wikipedia_article",
        "language_code": language,
        "title": page.get("title"),
        "source_id": f"page:{page_id}" if page_id is not None else None,
        "page_id": page_id,
        "canonical_url": page.get("canonicalurl"),
        "revision_id": revision.get("revid"),
        "revision_timestamp": revision.get("timestamp"),
        "extract_character_count": len(extract) if isinstance(extract, str) else None,
        "request_url": request_url,
        "http_status": http_status,
        "response_size_bytes": response_size_bytes,
        "collected_at_utc": collected_at_utc,
        "collection_status": "collected" if page_id is not None else "failed",
        "reason": None if page_id is not None else "Page ID was not returned.",
    }
