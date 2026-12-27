from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "phase_01"
MANIFESTS = DATA / "manifests"
OUTPUT = ROOT / "docs" / "phase_01_collection_manifest.json"


def read_jsonl(name: str) -> list[dict]:
    path = MANIFESTS / name
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main() -> None:
    articles = read_jsonl("wikipedia_articles.jsonl")
    entities = read_jsonl("wikidata_entities.jsonl")
    media = read_jsonl("commons_media.jsonl")
    article_ids = {(r["topic_id"], r["language_code"]): r["record_id"] for r in articles}
    entity_ids = {r["qid"]: r["record_id"] for r in entities}
    topic_family_by_topic = {r["topic_id"]: r.get("topic_family") for r in articles}
    records = []

    for row in articles:
        records.append({
            "record_id": row["record_id"], "topic_id": row["topic_id"], "topic_family": row["topic_family"],
            "source": row["source"], "record_type": row["record_type"], "language_code": row["language_code"],
            "title": row["title"], "source_id": row["source_id"], "canonical_url": row.get("canonical_url"),
            "request": {"endpoint": row.get("request_url") or f"https://{row['language_code']}.wikipedia.org/w/api.php", "parameters": row.get("request_parameters", {})},
            "collection_status": row["collection_status"], "http_status": row.get("http_status"),
            "response_size_bytes": row.get("response_size_bytes"), "collected_at_utc": row.get("collected_at_utc"),
            "local_path": "data/phase_01/manifests/wikipedia_articles.jsonl", "reason": row.get("reason"),
            "relationships": [{"relationship_type": "wikidata_entity", "target_record_id": entity_ids.get(row.get("wikidata_qid")), "evidence": f"Validated sitelink for {row.get('wikidata_qid')}"}],
        })

    for row in entities:
        qid = row["qid"]
        relations = []
        for language, site in (("en", "enwiki"), ("ar", "arwiki")):
            target = article_ids.get((row["topic_id"], language))
            if target:
                relations.append({"relationship_type": f"wikipedia_sitelink_{language}", "target_record_id": target, "evidence": f"Wikidata {qid} sitelink {site}"})
        records.append({
            "record_id": row["record_id"], "topic_id": row["topic_id"], "topic_family": row["topic_family"],
            "source": row["source"], "record_type": row["record_type"], "title": row.get("labels", {}).get("en"),
            "source_id": qid, "canonical_url": f"https://www.wikidata.org/entity/{qid}",
            "request": {"endpoint": "https://www.wikidata.org/w/api.php", "parameters": {"action": "wbgetentities", "ids": qid, "props": "labels|descriptions|aliases|sitelinks", "languages": "en|ar"}},
            "collection_status": row["collection_status"], "http_status": row.get("http_status"),
            "response_size_bytes": row.get("response_size_bytes"), "local_path": "data/phase_01/manifests/wikidata_entities.jsonl",
            "relationships": relations, "reason": row.get("reason"),
        })

    for row in media:
        relations = []
        for link in row.get("relationships", []):
            target = entity_ids.get(link.get("source_qid"))
            relations.append({"relationship_type": link.get("relationship_type"), "target_record_id": target, "evidence": link.get("evidence")})
        records.append({
            "record_id": row["record_id"], "topic_id": row["topic_id"], "topic_family": row.get("topic_family") or topic_family_by_topic.get(row["topic_id"]),
            "source": row["source"], "record_type": row["record_type"], "modality": row["modality"],
            "title": row["title"], "source_id": row.get("source_id"), "canonical_url": row.get("canonical_url"),
            "request": {"endpoint": row.get("request_endpoint"), "parameters": row.get("request_parameters", {})},
            "collection_status": row["collection_status"], "http_status": row.get("http_status"),
            "response_size_bytes": row.get("response_size_bytes"), "collected_at_utc": row.get("retrieved_at_utc"),
            "local_path": "data/phase_01/manifests/commons_media.jsonl", "relationships": relations,
            "rights_review_status": row.get("rights_review_status"), "quarantined": row.get("quarantined"),
            "license_identifier": row.get("license_identifier"), "license_name": row.get("license_name"),
            "reason": row.get("rights_review_note"),
        })

    counts = {}
    for row in records:
        counts[row["record_type"]] = counts.get(row["record_type"], 0) + 1
    manifest = {
        "manifest_version": "1.0",
        "title": "ATLAS Phase 1 Source Manifest",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "records": records,
        "summary": {"source_item_records": len(records), "counts_by_record_type": counts, "media_approved": 0, "media_quarantined": len(media)},
        "local_manifests": {
            "wikipedia": "data/phase_01/manifests/wikipedia_articles.jsonl",
            "wikidata": "data/phase_01/manifests/wikidata_entities.jsonl",
            "commons": "data/phase_01/manifests/commons_media.jsonl",
            "rights_quarantine": "data/phase_01/manifests/quarantine.jsonl",
        },
    }
    OUTPUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Manifest records: {len(records)}")
    print(f"Counts: {counts}")
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()
