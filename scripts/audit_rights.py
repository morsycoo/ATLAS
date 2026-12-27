from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from atlas.sources.rights import normalize_license  # noqa: E402

MANIFESTS = ROOT / "data" / "phase_01" / "manifests"
MEDIA = MANIFESTS / "commons_media.jsonl"
QUARANTINE = MANIFESTS / "quarantine.jsonl"
SUMMARY = MANIFESTS / "rights_audit_summary.json"


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    records = read_jsonl(MEDIA)
    now = datetime.now(timezone.utc).isoformat()
    license_counts = Counter()
    missing_counts = Counter()
    empty_counts = Counter()
    quarantine = []

    for record in records:
        raw_path = record.get("raw_metadata_batch")
        if raw_path and Path(raw_path).exists() and record.get("restrictions") is None:
            try:
                raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
                page = next((item for item in raw.get("query", {}).get("pages", []) if item.get("title") == record.get("title")), None)
                imageinfo = (page or {}).get("imageinfo", [])
                restriction = (imageinfo[0].get("extmetadata", {}).get("Restrictions") if imageinfo else None)
                if isinstance(restriction, dict) and restriction.get("value") == "":
                    record["restrictions"] = ""
            except (OSError, json.JSONDecodeError):
                pass
        audit = normalize_license(record)
        record.update(audit)
        record["rights_reviewed_at_utc"] = now
        record["source_page_reviewed"] = False
        record["license_evidence_reviewed"] = False
        record["rights_review_status"] = "needs_review"
        record["quarantined"] = True
        record["approved"] = False
        record["rights_review_note"] = "Automated metadata audit only; source-page evidence has not been manually signed off."
        license_counts[record["normalized_license_category"]] += 1
        missing_counts.update(record["missing_rights_fields"])
        empty_counts.update(record["empty_rights_fields"])
        quarantine.append({
            "record_id": record["record_id"],
            "title": record["title"],
            "source_page_url": record.get("canonical_url"),
            "modality": record["modality"],
            "normalized_license_category": record["normalized_license_category"],
            "rights_review_status": "needs_review",
            "quarantined": True,
            "reason": record["rights_review_note"],
            "missing_rights_fields": record["missing_rights_fields"],
        })

    write_jsonl(MEDIA, records)
    write_jsonl(QUARANTINE, quarantine)
    summary = {
        "audit_timestamp_utc": now,
        "records_audited": len(records),
        "approved": sum(r["approved"] for r in records),
        "needs_review": sum(r["rights_review_status"] == "needs_review" for r in records),
        "rejected": sum(r["rights_review_status"] == "rejected" for r in records),
        "quarantined": sum(r["quarantined"] for r in records),
        "normalized_license_categories": dict(license_counts),
        "missing_rights_fields": dict(missing_counts),
        "explicitly_empty_rights_fields": dict(empty_counts),
        "manual_source_page_reviews": 0,
        "media_binaries_downloaded": 0,
        "policy": "No record is approved by metadata labels alone.",
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Media manifest: {MEDIA}")
    print(f"Quarantine manifest: {QUARANTINE}")


if __name__ == "__main__":
    main()
