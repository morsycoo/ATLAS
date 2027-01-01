from __future__ import annotations

import json
import subprocess
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from atlas.ingestion.deduplication.identity import canonical_content_id
from atlas.ingestion.normalizers.records import normalize_record, normalize_relationship
from atlas.ingestion.parsers.phase1_manifest_parser import load_phase1_inputs
from atlas.ingestion.validators.canonical_schema import validate_record, validate_relationship
from atlas.ingestion.validators.rights_gate import quarantine_reason, route_rights
from atlas.ingestion.lineage.recorder import failure_record, lineage_event


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def _run_id() -> str:
    return f"p2-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"


def verify_snapshot(repo_root: Path, snapshot_manifest: Path) -> dict[str, Any]:
    snapshot = json.loads(snapshot_manifest.read_text(encoding="utf-8"))
    mismatches: list[str] = []
    for entry in snapshot["files"]:
        path = repo_root / entry["path"]
        if not path.exists():
            mismatches.append(f"missing:{entry['path']}")
            continue
        import hashlib
        digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
        if digest != entry["sha256"] or path.stat().st_size != entry["bytes"]:
            mismatches.append(f"changed:{entry['path']}")
    return {"snapshot_id": snapshot["snapshot_id"], "file_count": snapshot["file_count"], "mismatches": mismatches}


def run_ingestion(repo_root: Path, *, output_root: Path | None = None, run_id: str | None = None) -> dict[str, Any]:
    output_root = output_root or (repo_root / "data")
    run_id = run_id or _run_id()
    snapshot_path = repo_root / "docs" / "phase_02_bronze_snapshot_manifest.json"
    snapshot_check = verify_snapshot(repo_root, snapshot_path)
    snapshot_id = snapshot_check["snapshot_id"]
    failures: list[dict[str, Any]] = []
    if snapshot_check["mismatches"]:
        failures.append(failure_record(run_id=run_id, snapshot_id=snapshot_id, record=None, stage="snapshot", error_code="snapshot_integrity_mismatch", message=";".join(snapshot_check["mismatches"])))
        _write_jsonl(output_root / "failures" / f"{run_id}.jsonl", failures)
        return {"run_id": run_id, "snapshot_id": snapshot_id, "status": "blocked", "failures": len(failures)}

    raw_records, raw_relationships = load_phase1_inputs(repo_root)
    silver: list[dict[str, Any]] = []
    rights_quarantine: list[dict[str, Any]] = []
    validation_quarantine: list[dict[str, Any]] = []
    lineage: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    seen_ids: dict[str, str] = {}
    route_counts: Counter[str] = Counter()
    for raw in raw_records:
        try:
            normalized = normalize_record(raw, snapshot_id=snapshot_id, run_id=run_id)
            content_id = normalized["content_id"]
            if content_id in seen_ids and seen_ids[content_id] != normalized["source_native_id"]:
                raise ValueError("canonical_id_collision")
            seen_ids[content_id] = normalized["source_native_id"]
            key = f"{normalized['source_id']}|{normalized['source_native_id']}|{normalized.get('source_revision_id') or normalized['source_fields'].get('sha1') or 'snapshot'}"
            if key in seen_keys:
                route_counts["duplicate"] += 1
                continue
            seen_keys.add(key)
            errors = validate_record(normalized)
            if errors:
                normalized["validation_errors"] = errors
                validation_quarantine.append(normalized)
                route_counts["quarantine_validation"] += 1
            else:
                route = route_rights(normalized)
                route_counts[route] += 1
                if route == "silver":
                    silver.append(normalized)
                elif route == "quarantine_rights":
                    normalized["quarantine_reason"] = quarantine_reason(normalized)
                    rights_quarantine.append(normalized)
                else:
                    failures.append(failure_record(run_id=run_id, snapshot_id=snapshot_id, record=raw, stage="rights", error_code="invalid_rights_state", message="Invalid rights state"))
            lineage.append(lineage_event(run_id=run_id, snapshot_id=snapshot_id, input_reference=raw.get("record_id"), output_record=normalized, transformation="normalize_and_route", code_revision=None, status="success"))
        except Exception as exc:
            failures.append(failure_record(run_id=run_id, snapshot_id=snapshot_id, record=raw, stage="normalize", error_code=str(exc), message=str(exc)))
            route_counts["failure"] += 1

    commons_by_title = {str(r.get("title")): r for r in raw_records if r.get("record_type") == "commons_media_metadata"}
    relationships: list[dict[str, Any]] = []
    for raw in raw_relationships:
        target = commons_by_title.get(f"File:{raw.get('target_value')}") or commons_by_title.get(str(raw.get("target_value")))
        target_id = None
        if target:
            target_id = canonical_content_id("commons", str(target.get("source_id")))
        try:
            rel = normalize_relationship(raw, snapshot_id=snapshot_id, run_id=run_id, target_content_id=target_id)
            rel_errors = validate_relationship(rel)
            if rel_errors:
                rel["validation_errors"] = rel_errors
                validation_quarantine.append(rel)
            else:
                relationships.append(rel)
        except Exception as exc:
            failures.append(failure_record(run_id=run_id, snapshot_id=snapshot_id, record=raw, stage="relationship", error_code="relationship_normalization_error", message=str(exc)))

    run_dir = output_root / "manifests" / "ingestion_runs"
    _write_jsonl(output_root / "silver" / "canonical.jsonl", silver)
    _write_jsonl(output_root / "silver" / "relationships.jsonl", relationships)
    _write_jsonl(output_root / "quarantine" / "rights" / "canonical.jsonl", rights_quarantine)
    _write_jsonl(output_root / "quarantine" / "validation" / "canonical.jsonl", validation_quarantine)
    _write_jsonl(output_root / "failures" / "canonical.jsonl", failures)
    _write_jsonl(output_root / "manifests" / "lineage.jsonl", lineage)
    manifest = {
        "run_id": run_id,
        "snapshot_id": snapshot_id,
        "started_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "completed",
        "input_records": len(raw_records),
        "input_relationships": len(raw_relationships),
        "silver_records": len(silver),
        "silver_relationships": len(relationships),
        "rights_quarantine_records": len(rights_quarantine),
        "validation_quarantine_records": len(validation_quarantine),
        "failure_records": len(failures),
        "lineage_events": len(lineage),
        "route_counts": dict(route_counts),
        "outputs": {
            "silver": "data/silver/canonical.jsonl",
            "relationships": "data/silver/relationships.jsonl",
            "rights_quarantine": "data/quarantine/rights/canonical.jsonl",
            "validation_quarantine": "data/quarantine/validation/canonical.jsonl",
            "failures": "data/failures/canonical.jsonl",
            "lineage": "data/manifests/lineage.jsonl",
        },
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"{run_id}.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
