from __future__ import annotations

from typing import Any


def entity_record(entity: dict[str, Any], *, topic_id: str, topic_family: str) -> dict[str, Any]:
    """Normalize a Wikidata entity's requested English/Arabic fields."""
    qid = entity.get("id")
    return {
        "record_id": f"wikidata_{qid}",
        "topic_id": topic_id,
        "topic_family": topic_family,
        "source": "Wikidata",
        "record_type": "wikidata_entity",
        "qid": qid,
        "labels": {lang: entity.get("labels", {}).get(lang, {}).get("value") for lang in ("en", "ar")},
        "descriptions": {lang: entity.get("descriptions", {}).get(lang, {}).get("value") for lang in ("en", "ar")},
        "aliases": {lang: [x.get("value") for x in entity.get("aliases", {}).get(lang, [])] for lang in ("en", "ar")},
        "wikipedia_sitelinks": {"en": entity.get("sitelinks", {}).get("enwiki", {}).get("title"), "ar": entity.get("sitelinks", {}).get("arwiki", {}).get("title")},
        "collection_status": "collected" if qid else "failed",
        "reason": None if qid else "Entity ID was not returned.",
    }


def commons_claims(entity: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract explicit P18 image and P373 Commons category claims."""
    qid = entity.get("id")
    rows = []
    labels = {"P18": "image", "P373": "Commons category"}
    for property_id, property_name in labels.items():
        for claim in entity.get("claims", {}).get(property_id, []):
            snak = claim.get("mainsnak", {})
            if snak.get("snaktype") != "value":
                continue
            value = snak.get("datavalue", {}).get("value")
            if value is None:
                continue
            if isinstance(value, dict):
                value = value.get("id") or value.get("text") or value
            rows.append({
                "source_qid": qid,
                "property_id": property_id,
                "property_name": property_name,
                "target_value": str(value),
                "rank": claim.get("rank"),
            })
    return rows
