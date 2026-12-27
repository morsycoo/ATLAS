from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend" / "src"))
from atlas.sources.http_client import ApiRequestError, WikimediaHttpClient  # noqa: E402
from atlas.sources.commons import duration_seconds, plain_extmetadata  # noqa: E402

DATA_ROOT = PROJECT_ROOT / "data" / "phase_01"
MANIFEST_DIR = DATA_ROOT / "manifests"
RAW_DIR = DATA_ROOT / "raw_samples"
LINKS_PATH = MANIFEST_DIR / "wikidata_commons_links.jsonl"

CATEGORY_FILE_LIMIT = 80
PER_TOPIC_IMAGE_LIMIT = 5
PER_TOPIC_AUDIO_LIMIT = 1
PER_TOPIC_VIDEO_LIMIT = 2
GLOBAL_LIMITS = {"image": 250, "audio": 20, "video": 40}
USER_AGENT = "ATLAS-Phase1/0.1 (https://github.com/morsycoo/ATLAS)"


class _PlainText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self.parts.append(text)

    def text(self, value: Any) -> str | None:
        if value is None:
            return None
        if str(value) == "":
            return ""
        self.parts.clear()
        self.feed(str(value))
        self.close()
        return " ".join(self.parts) or None


def _extmetadata(info: dict[str, Any], name: str, parser: _PlainText) -> str | None:
    record = info.get("extmetadata", {}).get(name)
    if not isinstance(record, dict):
        return None
    return parser.text(record.get("value"))


def _modality(info: dict[str, Any], title: str) -> str:
    mime = str(info.get("mime", "")).casefold()
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith("video/"):
        return "video"
    if mime == "application/ogg":
        metadata = json.dumps(info.get("metadata", []), ensure_ascii=False).casefold()
        suffix = Path(title).suffix.casefold()
        if "vorbis" in metadata or "audio_channels" in metadata or suffix == ".oga":
            return "audio"
        if "theora" in metadata or "video" in metadata or suffix == ".ogv":
            return "video"
    return "other"


def main() -> None:
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with LINKS_PATH.open("r", encoding="utf-8") as stream:
        links = [json.loads(line) for line in stream if line.strip()]

    evidence_by_title: dict[str, list[dict[str, Any]]] = defaultdict(list)
    category_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for link in links:
        if link["property_id"] == "P18":
            title = link["target_value"]
            if not title.startswith("File:"):
                title = f"File:{title}"
            evidence_by_title[title].append({
                "relationship_type": "P18",
                "source_qid": link["source_qid"],
                "target_value": link["target_value"],
                "evidence": f"Wikidata {link['source_qid']} P18",
                "topic_id": link["topic_id"],
            })
        elif link["property_id"] == "P373":
            category_by_topic[link["topic_id"]].append(link)

    client = WikimediaHttpClient(timeout_seconds=30, min_interval_seconds=1.0, max_attempts=3)
    api_url = "https://commons.wikimedia.org/w/api.php"
    category_logs = []

    for index, (topic_id, topic_links) in enumerate(category_by_topic.items(), start=1):
        for category_link in topic_links:
            category = category_link["target_value"]
            params = {
                "action": "query",
                "list": "categorymembers",
                "format": "json",
                "formatversion": 2,
                "cmtitle": f"Category:{category}",
                "cmnamespace": 6,
                "cmtype": "file",
                "cmlimit": CATEGORY_FILE_LIMIT,
                "cmsort": "timestamp",
                "cmdir": "desc",
                "cmprop": "ids|title|type|timestamp",
            }
            try:
                result = client.get_json(api_url, params)
                payload = result["data"]
                if payload.get("error"):
                    raise ApiRequestError(str(payload["error"]))
                members = payload.get("query", {}).get("categorymembers", [])
                category_logs.append({
                    "topic_id": topic_id,
                    "source_qid": category_link["source_qid"],
                    "category": category,
                    "http_status": result["http_status"],
                    "response_size_bytes": result["response_size_bytes"],
                    "response_time_seconds": result["response_time_seconds"],
                    "members_returned": len(members),
                    "continuation_returned": bool(payload.get("continue")),
                    "status": "collected",
                })
                for member in members:
                    title = member["title"]
                    evidence_by_title[title].append({
                        "relationship_type": "P373",
                        "source_qid": category_link["source_qid"],
                        "target_value": category,
                        "evidence": f"Commons category membership: Category:{category}",
                        "topic_id": topic_id,
                    })
            except Exception as exc:
                category_logs.append({
                    "topic_id": topic_id,
                    "source_qid": category_link["source_qid"],
                    "category": category,
                    "status": "failed",
                    "reason": f"{type(exc).__name__}: {exc}",
                })
        if index % 10 == 0:
            print(f"Category groups processed: {index}/{len(category_by_topic)}")

    category_log_path = MANIFEST_DIR / "commons_category_discovery.jsonl"
    with category_log_path.open("w", encoding="utf-8") as stream:
        for row in category_logs:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    titles = list(evidence_by_title)
    metadata_by_title: dict[str, dict[str, Any]] = {}
    metadata_logs = []
    chunks = [titles[i:i + 50] for i in range(0, len(titles), 50)]

    for chunk_index, chunk in enumerate(chunks, start=1):
        params = {
            "action": "query",
            "format": "json",
            "formatversion": 2,
            "prop": "info|imageinfo",
            "inprop": "url",
            "iiprop": "url|size|mime|sha1|timestamp|user|extmetadata|metadata",
            "titles": "|".join(chunk),
        }
        try:
            result = client.get_json(api_url, params)
            payload = result["data"]
            if payload.get("error"):
                raise ApiRequestError(str(payload["error"]))
            raw_path = RAW_DIR / f"commons_metadata_batch_{chunk_index:03d}.json"
            raw_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            for page in payload.get("query", {}).get("pages", []):
                infos = page.get("imageinfo", [])
                if infos:
                    metadata_by_title[page["title"].casefold()] = {
                        "page": page,
                        "info": infos[0],
                        "raw_response_file": str(raw_path),
                        "http_status": result["http_status"],
                        "response_size_bytes": result["response_size_bytes"],
                    }
            metadata_logs.append({
                "batch": chunk_index,
                "titles_requested": len(chunk),
                "http_status": result["http_status"],
                "response_size_bytes": result["response_size_bytes"],
                "response_time_seconds": result["response_time_seconds"],
                "raw_response_path": str(raw_path),
                "status": "collected",
            })
        except Exception as exc:
            metadata_logs.append({
                "batch": chunk_index,
                "titles_requested": len(chunk),
                "status": "failed",
                "reason": f"{type(exc).__name__}: {exc}",
            })
        print(f"Metadata batches processed: {chunk_index}/{len(chunks)}")

    parser = _PlainText()
    candidates = []
    for title, evidences in evidence_by_title.items():
        found = metadata_by_title.get(title.casefold())
        if not found:
            candidates.append({"title": title, "evidences": evidences, "info": None, "page": None})
            continue
        page = found["page"]
        info = found["info"]
        candidates.append({"title": page["title"], "evidences": evidences, "info": info, "page": page})

    per_topic_counts: dict[str, Counter] = defaultdict(Counter)
    selected: dict[str, dict[str, Any]] = {}
    failed_candidates = []

    for candidate in candidates:
        title = candidate["title"]
        page = candidate["page"]
        info = candidate["info"]
        if not page or not info:
            failed_candidates.append({"title": title, "status": "failed", "reason": "No imageinfo returned."})
            continue

        modality = _modality(info, title)
        if modality not in GLOBAL_LIMITS:
            continue

        chosen_topics = []
        for evidence in candidate["evidences"]:
            topic_id = evidence["topic_id"]
            cap = {"image": PER_TOPIC_IMAGE_LIMIT, "audio": PER_TOPIC_AUDIO_LIMIT, "video": PER_TOPIC_VIDEO_LIMIT}[modality]
            if per_topic_counts[topic_id][modality] < cap:
                per_topic_counts[topic_id][modality] += 1
                chosen_topics.append(topic_id)
                if sum(1 for value in selected.values() if value["modality"] == modality) >= GLOBAL_LIMITS[modality]:
                    break

        if not chosen_topics:
            continue
        if sum(1 for value in selected.values() if value["modality"] == modality) >= GLOBAL_LIMITS[modality]:
            continue

        ext = info.get("extmetadata", {})
        record_id = "commons_" + hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]
        selected[title] = {
            "record_id": record_id,
            "topic_id": chosen_topics[0],
            "topic_ids": sorted(set(chosen_topics)),
            "source": "Wikimedia Commons",
            "source_project": "commons.wikimedia.org",
            "record_type": "commons_media_metadata",
            "modality": modality,
            "title": title,
            "source_id": f"page:{page.get('pageid')}",
            "page_id": page.get("pageid"),
            "canonical_url": page.get("canonicalurl"),
            "description_url": info.get("descriptionurl"),
            "file_url": info.get("url"),
            "mime_type": info.get("mime"),
            "file_size_bytes": info.get("size"),
            "width_pixels": info.get("width"),
            "height_pixels": info.get("height"),
            "duration_seconds": duration_seconds(info.get("metadata")) if modality in {"audio", "video"} else None,
            "sha1": info.get("sha1"),
            "upload_timestamp": info.get("timestamp"),
            "uploader": info.get("user"),
            "creator_or_artist": _extmetadata(info, "Artist", parser),
            "credit_text": _extmetadata(info, "Credit", parser),
            "description": _extmetadata(info, "ImageDescription", parser),
            "language": _extmetadata(info, "Language", parser) or _extmetadata(info, "InLanguage", parser),
            "license_identifier": _extmetadata(info, "License", parser),
            "license_name": _extmetadata(info, "LicenseShortName", parser),
            "license_url": _extmetadata(info, "LicenseUrl", parser),
            "usage_terms": _extmetadata(info, "UsageTerms", parser),
            "attribution_required": _extmetadata(info, "AttributionRequired", parser),
            "copyright_status": _extmetadata(info, "Copyrighted", parser),
            "restrictions": _extmetadata(info, "Restrictions", parser),
            "relationships": candidate["evidences"],
            "collection_status": "collected",
            "rights_review_status": "needs_review",
            "quarantined": True,
            "rights_review_notes": "API metadata collected; source-page and rights evidence review remains required.",
            "raw_metadata_batch": found.get("raw_response_file"),
            "http_status": found.get("http_status"),
            "response_size_bytes": found.get("response_size_bytes"),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "request_endpoint": api_url,
            "request_parameters": {"action": "query", "prop": "info|imageinfo", "inprop": "url", "iiprop": "url|size|mime|sha1|timestamp|user|extmetadata|metadata"},
            "media_binary_downloaded": False,
        }

    failure_path = MANIFEST_DIR / "commons_collection_failures.jsonl"
    with failure_path.open("w", encoding="utf-8") as stream:
        for row in failed_candidates:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    media_path = MANIFEST_DIR / "commons_media.jsonl"
    with media_path.open("w", encoding="utf-8") as stream:
        for row in selected.values():
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    quarantine_path = MANIFEST_DIR / "quarantine.jsonl"
    with quarantine_path.open("w", encoding="utf-8") as stream:
        for row in selected.values():
            stream.write(json.dumps({
                "record_id": row["record_id"],
                "title": row["title"],
                "modality": row["modality"],
                "rights_review_status": row["rights_review_status"],
                "quarantined": row["quarantined"],
                "reason": row["rights_review_notes"],
                "source_page": row["canonical_url"],
            }, ensure_ascii=False) + "\n")

    category_counts = Counter(row["status"] for row in category_logs)
    metadata_counts = Counter(row["status"] for row in metadata_logs)
    modality_counts = Counter(row["modality"] for row in selected.values())
    summary = {
        "candidate_titles_from_explicit_links": len(titles),
        "category_requests": len(category_logs),
        "category_status_counts": dict(category_counts),
        "metadata_batches": len(metadata_logs),
        "metadata_batch_status_counts": dict(metadata_counts),
        "metadata_candidates_resolved": len(metadata_by_title),
        "selected_media_records": len(selected),
        "selected_by_modality": dict(modality_counts),
        "targets": {"image": [200, 300], "audio": [10, 20], "video": [20, 40]},
        "rights_status_counts": {"needs_review": len(selected), "approved": 0},
        "media_binary_downloads": 0,
        "files": {
            "media_jsonl": str(media_path),
            "quarantine_jsonl": str(quarantine_path),
            "category_log": str(category_log_path),
            "failures": str(failure_path),
        },
    }
    summary_path = MANIFEST_DIR / "commons_collection_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nCommons collection summary")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("Failed metadata candidates:", len(failed_candidates))


if __name__ == "__main__":
    main()
