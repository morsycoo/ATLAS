# ATLAS Phase 2 — Canonical Ingestion and Data Quality

**Execution repository:** `D:\ATLAS`  
**Snapshot:** `phase1-20261231-sha256-88b61b96`  
**Decision:** **PASS with documented limitations**

## 1. Executive Summary

Phase 2 implemented and executed a local canonical ingestion workflow against the frozen Phase 1 snapshot. The run processed 415 source records and 117 explicit relationships.

Results:

| Output | Count |
|---|---:|
| Silver canonical records | 150 |
| Rights quarantine records | 265 |
| Validation quarantine records | 0 |
| Failure records | 0 |
| Lineage events | 415 |
| Persisted relationships | 117 |

All 265 Commons media metadata records remain `needs_review` and quarantined. No media binary was downloaded or processed.

## 2. Implemented Capabilities

- Phase 1 handoff reconciliation and input inventory.
- Deterministic source-namespaced canonical IDs.
- Versioned canonical contract schemas.
- Bronze snapshot manifest with per-file SHA-256 hashes.
- Source parsing and normalization for Wikipedia, Wikidata, Commons, and explicit relationships.
- Fail-closed rights routing.
- Source identity deduplication and repeat-run key-set idempotency.
- Lineage and failure-record persistence.
- Deterministic incremental update classification and tombstone fixtures.
- Data quality profiling and reproducible run manifests.

## 3. Snapshot and Bronze Integrity

The Bronze manifest contains 110 Phase 1 files totaling 28,653,919 bytes. Reverification produced 0 missing or changed files.

Manifest:

```text
docs/phase_02_bronze_snapshot_manifest.json
```

## 4. Canonical Routing Results

Wikipedia English, Wikipedia Arabic, and Wikidata records passed the configured source-policy route and produced 150 Silver records. Commons records were routed to rights quarantine because item-level source-page evidence was not reviewed.

```text
Silver:
  wikipedia:en = 50
  wikipedia:ar = 50
  wikidata    = 50

Rights quarantine:
  commons = 265
```

No validation failures or ingestion failures were emitted by the successful full run.

## 5. Relationships and Lineage

All 117 explicit P18/P373 relationship rows were persisted. 68 targets resolved to canonical media IDs; 49 remain explicitly unresolved because their source target is a Commons category or otherwise has no matching selected media record. Unresolved relationships were retained with `resolution_status=unresolved` rather than discarded.

The run emitted 415 lineage events linking normalized outputs to the snapshot and run identity.

## 6. Idempotency and Incremental Tests

The repeat-run test produced the same 150 Silver canonical key set across two runs. No additional canonical identity keys appeared on the repeat run.

The deterministic incremental fixture passed for:

- new record;
- unchanged record;
- updated revision;
- missing record;
- tombstone/deactivation generation.

## 7. Tests and Reproducibility

```text
25 tests passed
0 failures
```

The snapshot check verified 110 files with 0 mismatches. Phase 2 Python modules were compiled in memory successfully.

## 8. Acceptance Decision

**PASS with documented limitations.** The canonical ingestion workflow is repeatable and idempotent for the frozen 415-record snapshot; source, snapshot, rights, and run evidence are retained; uncertain Commons media remains quarantined; failures are explicit; and incremental/tombstone fixtures pass.

## 9. Limitations

- The sample is purposive and bounded, not statistically representative.
- Commons media rights remain unresolved for all 265 records.
- Wikidata `lastrevid` is absent from the current Phase 1 normalized entity records.
- Relationship target resolution is partial for category targets and is explicitly recorded.
- No production-scale, load, or deliberate rate-limit probe was run.
- The pipeline is a local batch workflow; distributed workers and production deployment are out of scope.

## 10. Phase 3 Handoff

The canonical foundation is ready for the next phase, subject to carrying forward the snapshot ID, schema versions, source/revision mappings, Silver and quarantine manifests, rights decisions, lineage/failure records, incremental behavior, quality profile, and limitations above.

