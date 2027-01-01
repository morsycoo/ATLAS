from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from atlas.ingestion.deduplication.identity import canonical_content_id, source_mapping
from atlas.ingestion.normalizers.records import normalize_record
from atlas.ingestion.validators.rights_gate import route_rights
from atlas.ingestion.workflows.canonical_ingestion import run_ingestion, verify_snapshot
from atlas.ingestion.workflows.incremental_sync import compare_records


REPO_ROOT = Path(__file__).resolve().parents[2]


class Phase2IdentityTests(unittest.TestCase):
    def test_wikidata_manifest_fallback_uses_source_id(self):
        source, native, revision = source_mapping({"record_type": "wikidata_entity", "source_id": "Q2"})
        self.assertEqual((source, native, revision), ("wikidata", "Q2", None))
        self.assertEqual(canonical_content_id(source, native), "atlas:wikidata:Q2")

    def test_normalized_record_has_canonical_identity_and_provenance(self):
        record = normalize_record(
            {"record_type": "wikipedia_article", "language_code": "en", "source_id": "page:1", "page_id": 1, "record_id": "r1", "collection_status": "collected", "canonical_url": "https://en.wikipedia.org/wiki/Test"},
            snapshot_id="snapshot",
            run_id="run",
        )
        self.assertEqual(record["content_id"], "atlas:wikipedia:en:page_1")
        self.assertEqual(record["phase1_record_id"], "r1")
        self.assertEqual(record["rights"]["rights_status"], "approved")

    def test_commons_routes_to_rights_quarantine(self):
        record = {"rights": {"rights_status": "needs_review"}}
        self.assertEqual(route_rights(record), "quarantine_rights")


class Phase2WorkflowTests(unittest.TestCase):
    def test_snapshot_verification_has_no_mismatches(self):
        result = verify_snapshot(REPO_ROOT, REPO_ROOT / "docs" / "phase_02_bronze_snapshot_manifest.json")
        self.assertEqual(result["mismatches"], [])
        self.assertEqual(result["file_count"], 110)

    def test_phase2_contract_schemas_are_valid_json(self):
        schema_dir = REPO_ROOT / "contracts" / "json_schema"
        schemas = list(schema_dir.glob("*.schema.json"))
        self.assertGreaterEqual(len(schemas), 6)
        for schema in schemas:
            value = json.loads(schema.read_text(encoding="utf-8"))
            self.assertEqual(value.get("type"), "object")

    def test_full_ingestion_routes_expected_counts(self):
        with tempfile.TemporaryDirectory() as temp:
            result = run_ingestion(REPO_ROOT, output_root=Path(temp), run_id="test-full")
        self.assertEqual(result["input_records"], 415)
        self.assertEqual(result["silver_records"], 150)
        self.assertEqual(result["rights_quarantine_records"], 265)
        self.assertEqual(result["validation_quarantine_records"], 0)
        self.assertEqual(result["failure_records"], 0)

    def test_repeat_ingestion_has_same_canonical_key_set(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            run_ingestion(REPO_ROOT, output_root=Path(first), run_id="repeat-one")
            run_ingestion(REPO_ROOT, output_root=Path(second), run_id="repeat-two")
            def keys(path: str) -> set[str]:
                return {json.loads(line)["content_id"] for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()}
            self.assertEqual(keys(Path(first) / "silver" / "canonical.jsonl"), keys(Path(second) / "silver" / "canonical.jsonl"))

    def test_incremental_sync_classifies_new_unchanged_updated_and_missing(self):
        old = [
            {"record_id": "same", "revision_id": 1, "source_id": "page:1"},
            {"record_id": "changed", "revision_id": 1, "source_id": "page:2"},
            {"record_id": "removed", "revision_id": 1, "source_id": "page:3"},
        ]
        new = [
            {"record_id": "same", "revision_id": 1, "source_id": "page:1"},
            {"record_id": "changed", "revision_id": 2, "source_id": "page:2"},
            {"record_id": "new", "revision_id": 1, "source_id": "page:4"},
        ]
        result = compare_records(old, new, old_snapshot_id="old", new_snapshot_id="new")
        self.assertEqual(result["new"], ["new"])
        self.assertEqual(result["unchanged"], ["same"])
        self.assertEqual(result["updated"], ["changed"])
        self.assertEqual(result["missing"], ["removed"])
        self.assertEqual(result["tombstones"][0]["status"], "deactivated")


if __name__ == "__main__":
    unittest.main()
