from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from atlas.sources.http_client import WikimediaHttpClient  # noqa: E402
from atlas.sources.wikidata import commons_claims, entity_record  # noqa: E402

DATA = ROOT / "data" / "phase_01"
FRAME = DATA / "manifests" / "topic_sampling_frame.csv"
RAW = DATA / "raw_samples"
MANIFESTS = DATA / "manifests"


def chunks(values: list[str], size: int):
    for i in range(0, len(values), size):
        yield values[i:i + size]


def main() -> None:
    with FRAME.open("r", newline="", encoding="utf-8-sig") as stream:
        topics = list(csv.DictReader(stream))
    topics = [row for row in topics if row["selection_status"] == "validated_en_ar" and row["wikidata_qid"]]
    topic_by_qid = {row["wikidata_qid"]: row for row in topics}
    qids = list(topic_by_qid)
    client = WikimediaHttpClient()
    RAW.mkdir(parents=True, exist_ok=True)
    MANIFESTS.mkdir(parents=True, exist_ok=True)

    entity_result = client.get_json(
        "https://www.wikidata.org/w/api.php",
        {"action": "wbgetentities", "format": "json", "ids": "|".join(qids), "props": "labels|descriptions|aliases|sitelinks", "languages": "en|ar", "sitefilter": "enwiki|arwiki"},
    )
    entity_payload = entity_result["data"]
    entity_raw = RAW / "wikidata_entities_collection.json"
    entity_raw.write_text(json.dumps(entity_payload, ensure_ascii=False), encoding="utf-8")
    entity_records = []
    for qid, topic in topic_by_qid.items():
        entity = entity_payload.get("entities", {}).get(qid, {})
        row = entity_record(entity, topic_id=topic["topic_id"], topic_family=topic["topic_family"])
        row.update({"http_status": entity_result["http_status"], "response_size_bytes": entity_result["response_size_bytes"], "raw_response": str(entity_raw)})
        entity_records.append(row)

    claims_records = []
    claim_request_summaries = []
    for chunk_index, qid_chunk in enumerate(chunks(qids, 10), start=1):
        result = client.get_json(
            "https://www.wikidata.org/w/api.php",
            {"action": "wbgetentities", "format": "json", "ids": "|".join(qid_chunk), "props": "claims"},
        )
        raw_path = RAW / f"wikidata_claims_chunk_{chunk_index:02d}.json"
        raw_path.write_text(json.dumps(result["data"], ensure_ascii=False), encoding="utf-8")
        for entity in result["data"].get("entities", {}).values():
            for claim in commons_claims(entity):
                claim["topic_id"] = topic_by_qid[claim["source_qid"]]["topic_id"]
                claim["record_id"] = f"{claim['source_qid']}_{claim['property_id']}_{len(claims_records)+1}"
                claim["collection_status"] = "collected"
                claim["raw_response"] = str(raw_path)
                claim["http_status"] = result["http_status"]
                claims_records.append(claim)
        claim_request_summaries.append({"chunk": chunk_index, "qids": len(qid_chunk), "http_status": result["http_status"], "response_size_bytes": result["response_size_bytes"], "response_time_seconds": result["response_time_seconds"]})

    def write_jsonl(path: Path, rows: list[dict]) -> None:
        with path.open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    entities_path = MANIFESTS / "wikidata_entities.jsonl"
    links_path = MANIFESTS / "wikidata_commons_links.jsonl"
    write_jsonl(entities_path, entity_records)
    write_jsonl(links_path, claims_records)

    print(f"Entity request: HTTP {entity_result['http_status']}, QIDs={len(qids)}, entities={len(entity_records)}")
    print(f"P18 links: {sum(row['property_id']=='P18' for row in claims_records)}")
    print(f"P373 links: {sum(row['property_id']=='P373' for row in claims_records)}")
    print(f"Claim chunk summaries: {claim_request_summaries}")
    print(f"Entity manifest: {entities_path}")
    print(f"Commons links manifest: {links_path}")


if __name__ == "__main__":
    main()
