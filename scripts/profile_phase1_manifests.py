from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = ROOT / "data" / "phase_01" / "manifests"
OUTPUT = MANIFESTS / "phase1_profile.json"


def load_jsonl(name: str) -> list[dict]:
    path = MANIFESTS / name
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main() -> None:
    articles = load_jsonl("wikipedia_articles.jsonl")
    entities = load_jsonl("wikidata_entities.jsonl")
    media = load_jsonl("commons_media.jsonl")
    links = load_jsonl("wikidata_commons_links.jsonl")
    counts_by_source = Counter(r.get("source", "unknown") for r in articles + entities + media)
    article_languages = Counter(r.get("language_code", "unknown") for r in articles)
    family_topics = Counter()
    for row in articles:
        family_topics[row.get("topic_family", "unknown")] += 1
    modality_counts = Counter(r.get("modality", "unknown") for r in media)
    mime_counts = Counter(r.get("mime_type") or "missing" for r in media)
    rights_counts = Counter(r.get("rights_review_status", "missing") for r in media)
    license_counts = Counter(r.get("normalized_license_category", "missing") for r in media)
    missing_fields = Counter()
    for row in media:
        missing_fields.update(row.get("missing_rights_fields", []))

    source_ids = [(r.get("source"), r.get("source_id")) for r in articles + entities + media if r.get("source_id")]
    duplicate_source_ids = [list(pair) for pair, n in Counter(source_ids).items() if n > 1]
    hashes = [r.get("sha1") for r in media if r.get("sha1")]
    duplicate_hashes = [value for value, n in Counter(hashes).items() if n > 1]
    size_values = [r["file_size_bytes"] for r in media if isinstance(r.get("file_size_bytes"), int)]
    durations = [r["duration_seconds"] for r in media if isinstance(r.get("duration_seconds"), (float, int))]
    per_topic_modality: dict[str, Counter] = defaultdict(Counter)
    for row in media:
        per_topic_modality[row.get("topic_id", "unknown")][row.get("modality", "unknown")] += 1

    profile = {
        "record_counts": {
            "wikipedia_articles": len(articles),
            "wikidata_entities": len(entities),
            "commons_media": len(media),
            "wikidata_commons_relationships": len(links),
            "source_item_total": len(articles) + len(entities) + len(media),
        },
        "counts_by_source": dict(counts_by_source),
        "article_counts_by_language": dict(article_languages),
        "article_records_by_topic_family": dict(family_topics),
        "media_counts_by_modality": dict(modality_counts),
        "media_counts_by_mime_type": dict(mime_counts),
        "rights_status_counts": dict(rights_counts),
        "license_category_counts": dict(license_counts),
        "missing_rights_fields": dict(missing_fields),
        "duplicate_source_id_pairs": duplicate_source_ids,
        "duplicate_sha1_hashes": duplicate_hashes,
        "file_size_bytes": {
            "count": len(size_values),
            "total": sum(size_values),
            "minimum": min(size_values) if size_values else None,
            "maximum": max(size_values) if size_values else None,
        },
        "duration_seconds": {
            "count": len(durations),
            "minimum": min(durations) if durations else None,
            "maximum": max(durations) if durations else None,
        },
        "target_comparison": {
            "wikipedia_articles": {"target_min": 100, "target_max": 200, "actual": len(articles)},
            "commons_images": {"target_min": 200, "target_max": 300, "actual": modality_counts.get("image", 0)},
            "commons_audio": {"target_min": 10, "target_max": 20, "actual": modality_counts.get("audio", 0)},
            "commons_video": {"target_min": 20, "target_max": 40, "actual": modality_counts.get("video", 0)},
        },
        "media_records_by_topic": {topic: dict(counts) for topic, counts in sorted(per_topic_modality.items())},
        "collection_failures": load_jsonl("commons_collection_failures.jsonl"),
    }
    OUTPUT.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(profile, ensure_ascii=False, indent=2))
    print(f"Profile saved: {OUTPUT}")


if __name__ == "__main__":
    main()
