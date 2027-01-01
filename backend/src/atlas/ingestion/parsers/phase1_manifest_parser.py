from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}: {exc.msg}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"JSONL record is not an object at {path}:{line_number}")
            yield value


def load_collection_manifest(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    records = value.get("records")
    if not isinstance(records, list):
        raise ValueError("Collection manifest must contain a records list")
    return [record for record in records if isinstance(record, dict)]


def load_phase1_inputs(repo_root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    manifest = load_collection_manifest(repo_root / "docs" / "phase_01_collection_manifest.json")
    links_path = repo_root / "data" / "phase_01" / "manifests" / "wikidata_commons_links.jsonl"
    relationships = list(read_jsonl(links_path)) if links_path.exists() else []
    return manifest, relationships
