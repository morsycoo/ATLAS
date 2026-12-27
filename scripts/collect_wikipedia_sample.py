from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from atlas.sources.http_client import WikimediaHttpClient  # noqa: E402
from atlas.sources.wikipedia import article_record  # noqa: E402

DATA = ROOT / "data" / "phase_01"
FRAME = DATA / "manifests" / "topic_sampling_frame.csv"
RAW = DATA / "raw_samples"
OUT = DATA / "manifests" / "wikipedia_articles.jsonl"
LANGUAGES = {
    "en": ("https://en.wikipedia.org/w/api.php", "english_wikipedia_title"),
    "ar": ("https://ar.wikipedia.org/w/api.php", "arabic_wikipedia_title"),
}


def main() -> None:
    import csv
    with FRAME.open("r", newline="", encoding="utf-8-sig") as stream:
        topics = list(csv.DictReader(stream))
    topics = [row for row in topics if row["selection_status"] == "validated_en_ar" and row["wikidata_qid"]]
    client = WikimediaHttpClient()
    records = []
    RAW.mkdir(parents=True, exist_ok=True)

    for language, (endpoint, title_field) in LANGUAGES.items():
        titles = [row[title_field] for row in topics]
        params = {
            "action": "query", "format": "json", "formatversion": 2,
            "prop": "info|revisions|extracts", "inprop": "url",
            "rvprop": "ids|timestamp", "rvslots": "main",
            "exintro": 1, "explaintext": 1, "exchars": 1000,
            "exlimit": 20, "titles": "|".join(titles),
        }
        pages: dict[str, dict] = {}
        segment = 0
        response_meta = []
        while True:
            result = client.get_json(endpoint, params)
            payload = result["data"]
            if payload.get("error"):
                raise RuntimeError(f"{language} Wikipedia API error: {payload['error']}")
            segment += 1
            raw_path = RAW / f"wikipedia_{language}_collection_segment_{segment:02d}.json"
            raw_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            response_meta.append({"http_status": result["http_status"], "response_size_bytes": result["response_size_bytes"], "response_time_seconds": result["response_time_seconds"], "raw_response": str(raw_path)})
            for page in payload.get("query", {}).get("pages", []):
                key = page.get("title", "").casefold()
                merged = pages.setdefault(key, {})
                merged.update({k: v for k, v in page.items() if k != "extract"})
                if "extract" in page:
                    merged["extract"] = page["extract"]
            continuation = payload.get("continue")
            if not continuation:
                break
            params.update(continuation)

        now = datetime.now(timezone.utc).isoformat()
        successful = 0
        for topic in topics:
            title = topic[title_field]
            page = pages.get(title.casefold(), {})
            row = article_record(
                page,
                language=language,
                topic_id=topic["topic_id"],
                topic_family=topic["topic_family"],
                qid=topic["wikidata_qid"],
                request_url=endpoint,
                http_status=response_meta[-1]["http_status"],
                response_size_bytes=sum(item["response_size_bytes"] for item in response_meta),
                collected_at_utc=now,
            )
            row["requested_title"] = title
            row["extract_available"] = isinstance(page.get("extract"), str)
            row["response_segments"] = len(response_meta)
            row["raw_response_files"] = [item["raw_response"] for item in response_meta]
            row["request_parameters"] = {k: v for k, v in params.items() if k not in {"continue", "excontinue"}}
            if row["collection_status"] == "collected":
                successful += 1
            records.append(row)
        print(f"{language}: HTTP {response_meta[-1]['http_status']}, records={successful}, extracts={sum(bool(r.get('extract_available')) for r in records if r['language_code']==language)}, continuation segments={segment}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Total article records: {len(records)}")
    print(f"Collected: {sum(r['collection_status']=='collected' for r in records)}")
    print(f"Failed: {sum(r['collection_status']!='collected' for r in records)}")
    print(f"Saved: {OUT}")


if __name__ == "__main__":
    main()
