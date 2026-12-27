# ATLAS Phase 1 — Data Source Proof of Concept

**Execution repository:** `D:\ATLAS`
**Phase result:** **PASS — source-feasibility proof of concept**
**Collection window:** 2026-12-27 UTC
**Media reuse status:** **0 approved; 265 quarantined pending item-level rights review**

## 1. Executive summary

Phase 1 established that ATLAS can collect and link a bounded sample from English and Arabic Wikipedia, Wikidata, and Wikimedia Commons using read-only APIs. The final sample includes 50 candidate topics, 100 article-language records, 50 Wikidata entities, and 265 Commons media metadata records. All modality targets were met: 224 images, 16 audio files, and 25 videos.

The collection manifest contains 415 source records. Wikipedia continuation completed for both languages. All 50 Wikidata entities were returned. Commons discovery produced 2,868 candidate title entries and 2,865 normalized case-insensitive title keys. The collector resolved the selected candidate entries through normalized matching; its per-title metadata failure list is empty. An independent six-batch refresh also re-requested all 265 selected media records with zero errors. No media file binaries were downloaded.

The evidence supports proceeding to Phase 2 for canonical ingestion and data quality. This decision does not approve media reuse. All 265 Commons records remain in `needs_review` and quarantine because no manual source-page rights review was signed off.

## 2. Objective, boundaries, and method

### Objective

Test whether ATLAS can retrieve useful source records, preserve provenance, and link article/entity/media metadata through topic IDs and Wikidata relationships.

### Included sources

- **Wikipedia:** article metadata, extracts, language, page and revision identifiers for English (`en`) and Arabic (`ar`).
- **Wikidata:** QIDs, labels, descriptions, aliases, sitelinks, and explicit Commons claims.
- **Wikimedia Commons:** file description and technical metadata for image, audio, and video candidates linked through Wikidata.

MIND remained an offline benchmark only. Europe PMC remained a possible later specialist corpus. YouTube was excluded. No production ingestion, bulk dumps, OCR, ASR, embeddings, model training, user-facing features, or media binary downloads were performed.

### Sampling method

The sample is purposive and stratified by five topic families: astronomy/space, geography/places, science/technology, nature/environment, and history/culture. The validated candidate frame contains 10 topics per family. Every topic resolved to a Wikidata QID and English/Arabic Wikipedia title. Commons inclusion required explicit P18 (image) or P373 (category) relationship evidence. Category discovery was bounded to the first page, up to 80 file members per category, plus documented per-topic and global modality caps. This is a feasibility sample, not a random or representative sample.

## 3. Environment and request policy

- Windows x64; Python 3.13.0 in the repository `.venv`.
- Requests 2.34.2, pinned in `pyproject.toml`.
- The project notebook kernel uses `.venv`; system-wide Jupyter is separate.
- Executed User-Agent: `ATLAS-Phase1/0.1 (https://github.com/morsycoo/ATLAS)`.
- Request timeout: 30 seconds; sequential requests; minimum one-second pacing; maximum three attempts per request.
- Backoff and `Retry-After` parsing are implemented. The client checks transport-level HTTP status and API-level JSON errors independently.
- In-memory ETag/`If-None-Match` support is implemented and unit-tested with a mock. A live ETag cache hit was not observed; no persistent cache was used.
- Read-only Wikimedia requests required no authentication in this pilot.

The notebook records official MediaWiki Action API, Query, Imageinfo, Wikibase, API etiquette, access-policy, and rate-limit documentation references in Section 5.

## 4. Work completed

| Work package | Work completed | Evidence |
|---|---|---|
| 1.0 Repository and environment | Verified `D:\ATLAS`, Git `main`, Python/Jupyter; created `.venv` and ignored local data. | `.gitignore`, notebook Sections 1 and 4 |
| 1.1 Research notebook | Maintained the 17-section experiment record; updated the current results and acceptance decision. | `notebooks/01_data_source_exploration.ipynb` |
| 1.2 API review and policy | Recorded official documentation, read-only endpoints, User-Agent, timeout, pacing, retries, `Retry-After`, and caching behavior. | Notebook Sections 5–6 |
| 1.3 First API probes | Verified English/Arabic Wikipedia and Commons/Wikidata responses from the project environment. | `data/phase_01/raw_samples/` (local) |
| 1.4 Source exploration | Inspected one Earth image and one audio candidate; initial Earth video search repeatedly reported a busy API. | Notebook Sections 7–9; raw samples |
| 1.5 Sampling design | Created 50-topic frame across five topic families; resolved QID and en/ar article title for all 50. | `topic_sampling_frame.csv` (local), sampling-plan JSON |
| 1.6 Pilot collection | Collected article, entity, linked media metadata, and raw response batches. | `scripts/collect_*.py`, local JSONL and raw files |
| 1.7 Rights audit | Normalized license metadata; left all media in `needs_review` and quarantine. | `scripts/audit_rights.py`, audit/quarantine JSONL |
| 1.8 Quality analysis | Counted sources, languages, modalities, MIME types, missing/empty fields, sizes, durations, duplicates, and failures. | `phase1_profile.json` (local) and notebook Section 13 |
| 1.9 Reliability and tests | Implemented reusable HTTP/source helpers and ran 17 deterministic unit tests. | `backend/src/atlas/sources/`, `tests/` |
| 1.10 Closeout | Created final collection manifest and report; mapped evidence to the Phase 1 gate. | `docs/phase_01_collection_manifest.json`, this report |
## 5. Collection results

### 5.1 Sampling frame and article collection

- Candidate topics: 50; 10 per topic family; all 50 validated with a QID and English/Arabic article titles.
- English Wikipedia: 50 article records and 50 extracts.
- Arabic Wikipedia: 50 article records and 50 extracts.
- Each language required three continuation segments; continuation was followed until the final segment had no continuation token.
- Missing article records in the validated frame: 0.
- Wikidata: 50 QIDs requested and 50 entity records returned, with 0 entity request failures.

### 5.2 Wikidata-to-Commons relationship discovery

The collector used explicit claims rather than treating search-result relevance as proof of a topic relationship:

| Property | Meaning | Relationship rows |
|---|---|---:|
| P18 | Image associated with an entity | 69 |
| P373 | Commons category associated with an entity | 48 |
| **Total** |  | **117** |

There were 48 successful Commons category requests. Category continuation was recorded but the collector intentionally used bounded first-page discovery (up to 80 file members/category); it did not crawl every category page.

### 5.3 Commons metadata collection

| Modality | Target range | Collected | MIME types |
|---|---:|---:|---|
| Image | 200–300 | 224 | JPEG 154, PNG 43, TIFF 1, GIF 2, SVG 22, WebP 2 |
| Audio | 10–20 | 16 | MPEG 1, WAV 4, OGG 11 |
| Video | 20–40 | 25 | WebM 25 |
| **Total** |  | **265** |  |

Discovery recorded 2,868 candidate title entries and 2,865 normalized case-insensitive title keys. All selected candidates resolved through case-insensitive matching; `commons_collection_failures.jsonl` contains zero rows. The bounded run completed 48 category requests and 58 metadata batches. An independent six-batch refresh of the 265 selected records returned HTTP 200 with zero errors and saved raw replies. Media file binaries downloaded: **0**.

### 5.4 Persisted record locations

- Wikipedia records: `data/phase_01/manifests/wikipedia_articles.jsonl`.
- Wikidata entities and Commons links: `wikidata_entities.jsonl`, `wikidata_commons_links.jsonl`.
- Commons metadata and quarantine: `commons_media.jsonl`, `quarantine.jsonl`.
- Category and collection outcomes: `commons_category_discovery.jsonl`, `commons_collection_summary.json`, `commons_collection_failures.jsonl`, and `commons_metadata_refresh_summary.json`.
- Raw API replies: `data/phase_01/raw_samples/`.
- Public-facing collection manifest: `docs/phase_01_collection_manifest.json` (415 records).
- Local data directory is ignored by Git; source binaries were never fetched.

The public manifest has 100 Wikipedia article records, 50 Wikidata entity records, and 265 Commons metadata records. Media records now include their topic family, source identifiers, relationship evidence, technical metadata, and rights status. No source record ID collision was found.

## 6. Data quality results

- Source record total: 415 (50 English Wikipedia, 50 Arabic Wikipedia, 50 Wikidata, 265 Commons).
- Topic-family article rows: 20 each, representing 10 topics × two core languages per family.
- Duplicate `(source, source_id)` pairs: 0/415.
- Duplicate SHA-1 groups: 0/265 media records.
- File-size metadata: 265 values; total 6,294,720,505 bytes; minimum 637; maximum 1,592,718,964 bytes. These are API metadata values, not downloaded bytes.
- Duration metadata: available for 11 records; range approximately 0.704–1,740 seconds. Missing duration is not treated as zero.
- Rights fields missing in normalized records: license identifier 10, license URL 46, usage terms 2, attribution-required flag 2, copyright status 2, creator/artist 2, license name 1, and credit text 1.
- `Restrictions` was explicitly present as an empty string for 260 records. This is recorded separately from a missing value.
- No selected candidate metadata failures remained in the final collector run (`commons_collection_failures.jsonl` is empty). The 2,868-to-2,865 difference is between original title entries and normalized case-insensitive title keys, not three failed files.

## 7. Request reliability observations

### Observed API responses

The initial individual-request sample contained seven representative successful requests. Recorded latency ranged from 0.394 to 1.067 seconds (mean 0.671 seconds). Response sizes ranged from 1,534 to 5,751 bytes (mean 3,412.9 bytes). These are observations from that small sample, not a service-wide performance estimate.

Observed representative responses included HTTP 200. One busy Commons search also returned HTTP 200 while its JSON body contained `cirrussearch-too-busy-error`; therefore HTTP success alone was not sufficient to establish API-operation success.

### Timeouts, retries, and throttling

- Configured timeout: 30 seconds; timeout exceptions observed in the recorded collection requests: 0.
- Deliberately slow requests were not sent.
- No HTTP 429 or HTTP 503 was observed in the representative probes.
- One response was checked for `Retry-After`; the header was absent.
- Historical busy-search failures: Earth image search failed twice then recovered; Earth video search failed on all three attempts; the Commons pagination probe failed once and was not retried.
- Total historical failed attempts: 6, all API-level `cirrussearch-too-busy-error` values carried in HTTP 200 JSON.
- Later category-linked collection and the final six-batch metadata refresh succeeded. The later results do not erase the original failure observations.
- The reusable client handles `Retry-After` seconds and HTTP dates, bounded retries, malformed JSON, non-success HTTP, and API error bodies.

### Tests intentionally not run

No high-concurrency/load test, deliberate rate-limit probe, artificially slow timeout request, or exhaustive Commons category crawl was run. These were outside this low-volume feasibility pilot and would add unnecessary service load or exceed its bounded scope.

## 8. Rights and attribution audit

Every selected Commons record was passed through metadata normalization. The audit is deliberately conservative: it does not approve an asset from a license label alone.

| Normalized API metadata category | Count |
|---|---:|
| Public-domain metadata | 44 |
| CC BY-SA 4.0 metadata | 96 |
| Unrecognized or incomplete | 124 |
| Unknown | 1 |
| **Total** | **265** |

| Audit state | Count |
|---|---:|
| Approved | 0 |
| Needs review | 265 |
| Rejected for confirmed conflict | 0 |
| Quarantined | 265 |

A zero rejected count is not a determination that every file is reusable. Manual Commons source-page review count is zero. All 265 records are excluded from approved use pending item-level review. Missing license URLs and other fields remain explicit; no values were inferred. Quarantine metadata is in `data/phase_01/manifests/quarantine.jsonl`.
## 9. Source prototype and executed tests

### Implementation delivered

- `backend/src/atlas/sources/http_client.py`: identifying User-Agent, timeout, pacing, bounded retries/backoff, Retry-After parsing, JSON/API error checks, response metrics, and in-memory ETag revalidation.
- `wikipedia.py`: normalized article metadata record helper.
- `wikidata.py`: normalized entity records and extraction of explicit P18/P373 claim values.
- `commons.py`: MIME-to-modality handling, nested duration parsing, and HTML-to-text extraction from Commons extended metadata.
- `rights.py`: license metadata categorization and a fail-closed review state; no automatic approval.
- Collection, refresh, rights-audit, profile, and collection-manifest scripts under `scripts/`.
- `pyproject.toml`: Python package configuration and pinned Requests dependency.

### Test command and result

Command executed from `D:\ATLAS`:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The editable local install made the `atlas` package importable to the project environment. The test run completed **17 tests, 17 passed, 0 failed**. Python compilation also succeeded for 21 source, script, and test files.

| Test area | Tests | Verified behavior |
|---|---:|---|
| HTTP client | 8 | User-Agent and metrics; ETag/304 handling; 503 retry; transient Commons API retry; malformed JSON; non-success HTTP; bounded timeout retries; Retry-After parsing. |
| Commons | 3 | MIME classification; nested duration parsing; HTML metadata cleanup. |
| Rights | 2 | Consistent CC BY-SA metadata stays needs-review without human sign-off; missing license fields cannot be approved. |
| Wikidata | 2 | Entity language/sitelink retention; only explicit P18/P373 values become links. |
| Wikipedia | 2 | Article metadata normalization; missing pages recorded as failed. |
| **Total** | **17** | **All passed.** |

These are deterministic local unit tests. They do not claim that live Wikimedia endpoints will always succeed, and no production-scale or load test was performed.

## 10. Acceptance review

The execution-plan gate has 19 evidence checks. The notebook groups related checks into eight higher-level criteria. Each execution-plan check was reviewed against the final files and actual outputs:

| # | Execution-plan check | Result | Evidence |
|---:|---|---|---|
| 1 | Execution work stayed in `D:\ATLAS` | Met | Git repository and implementation files are in the execution repository. |
| 2 | Blueprint stayed a planning/reference folder | Met | Blueprint files were read for plan context; no Blueprint files were modified. |
| 3 | Python/Jupyter environment is recorded and reproducible | Met | Notebook Section 4, `.venv`, `pyproject.toml`. |
| 4 | Official API guidance is linked in the notebook | Met | Notebook Section 5 lists MediaWiki/Wikimedia API, etiquette, rate-limit, Imageinfo, and Wikibase documentation. |
| 5 | Identifying User-Agent is used | Met | HTTP client and test assertion. |
| 6 | English and Arabic Wikipedia requests tested | Met | Initial API probes and 50-record collections in each language. |
| 7 | Commons image metadata tested | Met | Earth image probe plus 224 linked image records. |
| 8 | Commons audio/video investigated and shortfalls recorded | Met | 16 audio and 25 video records; initial search busy errors are retained in the findings. |
| 9 | Linked Wikidata QID resolved | Met | 50 entities and 117 explicit P18/P373 relationships. |
| 10 | Sampling frame defined before collection | Met | 50-topic validated frame and sampling plan. |
| 11 | Records trace to identifiers and retrieval evidence | Met | 415-record collection manifest, local JSONL, and saved raw API batches. |
| 12 | Rights and attribution fields inspected | Met | All 265 selected records were metadata-audited; manual page review remains open. |
| 13 | Unknown/uncertain rights quarantined | Met | All 265 records quarantined; 0 approved. |
| 14 | Profiling run on actual manifests | Met | `phase1_profile.json`; notebook Section 13. |
| 15 | Reliability/source validation tests executed | Met | 17/17 local unit tests passed. |
| 16 | Local data and secrets excluded from Git | Met | `data/` is Git-ignored; no credentials were needed or recorded. |
| 17 | Notebook contains evidence, findings, limitations, decisions | Met | Completed notebook Sections 1–17. |
| 18 | Final Markdown report derived from verified notebook/artifacts | Met | This report matches the final profile, rights audit, and manifest. |
| 19 | Explicit gate decision recorded | Met | PASS for source feasibility, with media quarantine condition stated. |

### Gate decision

**PASS — Phase 1 source-feasibility proof of concept.** The pilot demonstrates that the selected sources can produce a bounded, linked, measurable metadata sample and that collection failures can be recorded. It does not mean the sample is representative or that Commons assets are cleared for reuse. No uncertain record entered an approved corpus: the approved count is zero.

## 11. Remaining limitations and follow-up

1. The sample is purposive and cannot support population-level coverage estimates.
2. Commons category sampling is bounded and category continuation was not exhausted.
3. English and Arabic are the only article languages collected; the eight-language Wikidata field probe is not multilingual article coverage.
4. Three initial candidate titles returned no file metadata.
5. Every Commons media record needs item-level rights review before reuse, download for processing, or inclusion in an approved corpus.
6. ETag behavior was unit-tested with a mock but no live cache hit was measured.
7. The earlier busy-search errors remain relevant to reliability planning even though later linked collection succeeded.

## 12. Recommendation for Phase 2

Follow the Blueprint's **Phase 2 — Canonical ingestion and data quality**. Build a small, idempotent ingestion vertical slice from the records already collected, with these boundaries:

1. **Define canonical contracts first.** Normalize source records into stable canonical IDs while retaining source-native IDs, QIDs, article revision IDs, file hashes, language, MIME type, and topic relationships.
2. **Keep raw input immutable.** Treat the captured API JSON and its retrieval metadata as a bronze/source layer. Store normalized records in a separate canonical layer; do not overwrite the evidence used to create them.
3. **Carry provenance and rights end to end.** Every canonical record and any future derived artifact must retain source URL, retrieval time, source revision/file identity, license evidence, attribution fields, review state, and lineage. Keep all 265 current media records in quarantine until reviewed.
4. **Implement validation and failure records.** Validate required fields, types, language codes, timestamps, URLs, MIME/duration/dimensions, relationship targets, and rights status. Preserve each rejection or skip reason in a machine-readable record.
5. **Prove idempotency and deduplication.** Re-running the same source snapshot should not create duplicate canonical records. Preserve multiple source manifestations and provenance when deduplicating.
6. **Add incremental update and deletion handling.** Use Wikipedia revision IDs and Commons file timestamps/hashes as change signals; record how removed or changed upstream items affect canonical records.
7. **Use only rights-eligible inputs for content processing.** Start Phase 2 with text and metadata that meet the project's source policy. Do not run OCR, ASR, image/video processing, or embeddings on quarantined media; those enrichment tasks belong after approval and in the later multimodal-enrichment phase.
8. **Keep the first gate narrow.** Demonstrate repeatable ingestion, schema validation, idempotency, traceability to source/revision/license, and an explicit reason for every failure. Do not introduce a production scheduler, vector database, RAG, or model inference before that gate passes.

**Recommended Phase 2 exit gate:** repeated ingestion is idempotent; all canonical records resolve to source and rights evidence; schema tests pass; every failure has a reason; and no `needs_review` or rejected item reaches an approved dataset.

## 13. Reproduction commands and artifact index

From the project root, after selecting the `.venv` interpreter:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe scripts\collect_wikipedia_sample.py
.\.venv\Scripts\python.exe scripts\collect_wikidata_sample.py
.\.venv\Scripts\python.exe scripts\collect_commons_sample.py
.\.venv\Scripts\python.exe scripts\refresh_commons_metadata.py
.\.venv\Scripts\python.exe scripts\audit_rights.py
.\.venv\Scripts\python.exe scripts\profile_phase1_manifests.py
.\.venv\Scripts\python.exe scripts\build_collection_manifest.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

These collection commands issue live API requests and refresh local files under `data/phase_01/`; run sequentially and review the output before treating it as a new snapshot.

| Artifact | Location | Distribution |
|---|---|---|
| Experiment notebook | `notebooks/01_data_source_exploration.ipynb` | Git-tracked |
| Final sampling plan | `docs/phase_01_sampling_plan.json` | Git-tracked |
| Collection manifest | `docs/phase_01_collection_manifest.json` | Git-tracked; metadata only, includes quarantine state |
| This closeout report | `docs/phase_01_data_source_poc.md` | Git-tracked |
| Source modules and scripts | `backend/src/atlas/`, `scripts/` | Git-tracked |
| Tests | `tests/` | Git-tracked |
| Raw responses, normalized JSONL, profile, quarantine | `data/phase_01/` | Local only; Git-ignored |
