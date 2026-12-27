# ATLAS Phase 1 Data Source Proof of Concept — Final Report

**Gate:** PASS for source-feasibility collection. **Media reuse approval:** none; all Commons media records remain quarantined.
**Collection date:** 2026-12-27 UTC.

## Objective and method

This exploratory, purposive pilot tested whether Wikipedia, Wikidata, and Wikimedia Commons metadata can be collected and linked through topic identifiers. The candidate frame contains 50 topics across five topic families (10 each). English and Arabic are the core article languages. Commons files were included through explicit Wikidata P18 image claims or P373 category links. Collection used bounded category reads and modality caps.

## Collected records

| Source record type | Count | Result |
|---|---:|---|
| English Wikipedia articles | 50 | Continuation completed in three segments; extracts present. |
| Arabic Wikipedia articles | 50 | Continuation completed in three segments; extracts present. |
| Wikidata entities | 50 | All validated QIDs returned. |
| Commons image metadata | 224 | Target 200–300 met. |
| Commons audio metadata | 16 | Target 10–20 met. |
| Commons video metadata | 25 | Target 20–40 met. |
| **Total source records** | **415** | Manifest persisted. |

The Commons relationship set contains 69 P18 claims and 48 P373 claims. There were 48 successful category requests and 58 successful initial metadata batches. A six-batch refresh then re-requested all 265 selected media records, with zero errors and raw responses saved locally. Metadata was returned for 2,865 of 2,868 candidate file titles in initial discovery; three candidate-level misses are recorded. No media binaries were downloaded.

## Quality and reliability

The profile reports no duplicate `(source, source_id)` pairs and no duplicate SHA-1 hashes. File-size metadata totals about 6.29 GB, but media files were not downloaded. Duration metadata was available for 11 media records. Six earlier search/pagination attempts returned `cirrussearch-too-busy-error` inside HTTP 200 responses. Later collection succeeded through explicit P18/P373 links; this does not establish exhaustive Commons category pagination.

## Rights handling

All 265 Commons records are `needs_review` and quarantined; approved records: 0. Automated normalization classified 44 as public-domain metadata, 96 as CC BY-SA 4.0 metadata, 124 as unrecognized/incomplete, and one as unknown. These are metadata labels, not legal approvals. Manual source-page review was not completed, so the media are excluded from approved use.

## Limitations

- Selection is purposive and cannot estimate statistically representative Wikimedia availability.
- Commons discovery used explicit topic links, up to 80 first-page category members per category, and per-topic/global caps; category continuation was not exhausted.
- Article collection covers English and Arabic only.
- Three linked candidate titles returned no metadata.
- Rights sign-off is required before future use of an individual media file.

## Acceptance decision

**PASS** for the Phase 1 source-feasibility proof of concept: all eight acceptance criteria are met, target records were collected, quality checks ran, and the collection manifest was created. This gate does not authorize media reuse; all Commons records remain quarantined pending rights review.

## Reproduction artifacts

- Sampling plan: `docs/phase_01_sampling_plan.json`
- Collection manifest: `docs/phase_01_collection_manifest.json`
- Local records: `data/phase_01/manifests/` (Git-ignored)
- Reusable scripts: `scripts/`
- Source modules: `backend/src/atlas/sources/`
- Unit tests: `tests/`
