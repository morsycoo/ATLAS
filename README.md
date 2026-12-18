# ATLAS — Multimodal Content Intelligence & Discovery Platform

> **Project stage: architecture and planning blueprint.** ATLAS is being designed as an independent portfolio project. This repository currently documents the product concept, proposed architecture, data and evaluation plans, and implementation roadmap. It does **not** contain a working ATLAS application or claim completed ingestion, model training, evaluation, deployment, or user adoption.

ATLAS is a proposed platform for discovering knowledge across articles and media, asking questions grounded in source evidence, and organizing useful material in a personal research library. Its design combines multilingual content processing, multimodal retrieval, recommendation, source and license provenance, and a bounded AI assistant.

## At a glance

| Area | Current proposal |
|---|---|
| Product | Content discovery, evidence-grounded Q&A, and a personal research library |
| Primary content ecosystem | Wikipedia, Wikimedia Commons, and Wikidata, subject to source- and item-level rights review |
| Intended modalities | Text, images, diagrams, audio, and video |
| Languages | Arabic and English are recommended for the first scope; the final language scope is open |
| Retrieval design | Dense + lexical retrieval, metadata and permission filters, Reciprocal Rank Fusion (RRF), optional reranking |
| Recommendation design | Popularity/freshness and content-based baselines, with offline MIND experiments kept separate |
| Proposed application stack | Next.js/TypeScript, FastAPI/Pydantic, PostgreSQL, Qdrant, Redis-backed workers, object storage |
| Current implementation status | Blueprint only; no ATLAS application code or measured results are included here |

## The problem ATLAS is intended to address

Useful knowledge is distributed across documents and media. A conventional text search experience does not directly connect an article to its related images, audio, video, entities, or source history. A generated answer can also be difficult to trust if it does not show which source passage or media segment supports each claim.

ATLAS is designed around three engineering requirements:

1. **Discover relevant material** across content types and topics.
2. **Answer from evidence** and show citations that resolve to real passages or media timestamps.
3. **Preserve provenance and access rules** from acquisition through indexing, retrieval, and display.

The project is not intended to be an unrestricted web crawler, a YouTube downloader, a general-purpose autonomous agent, or a foundation model trained from scratch.

## Product areas

The current blueprint describes four product areas:

### Discover

- Browse and search articles and media by topic, language, source, and type.
- Find similar content and show why an item was recommended.
- Explore popularity, freshness, and content-based recommendation baselines.
- Record opt-in demo interactions, clearly separating synthetic events from real user activity.
- Support cold-start behavior and suppress content already marked as consumed where appropriate.

### Ask

- Answer questions using evidence retrieved from the permitted corpus.
- Search across text and, when implemented, image, audio, and video evidence.
- Compare multiple sources and surface disagreement.
- Cite article sections or chunks and media time ranges.
- Revise or abstain when the available evidence does not support an answer.

### Library

- Save content to bookmarks and collections.
- Track reading history and user preferences.
- Keep private notes and personal activity separate from public source records.

### Admin / Curator

- Review source and license metadata.
- Inspect ingestion jobs, failed assets, and quarantine reasons.
- View index versions, evaluation runs, model/provider health, and costs.

These are product requirements and design goals; none of the four areas is represented as a working feature in this repository today.

## Proposed user and data flow

```mermaid
flowchart TD
    S[Approved source candidate] --> G{Source and license policy}
    G -- Reject or uncertain --> Q[Reject or quarantine]
    G -- Approved --> R[Raw snapshot and source manifest]
    R --> N[Validate, normalize, and deduplicate]
    N --> E[Extract and enrich by modality]
    E --> I[Canonical records and versioned indexes]
    I --> D[Discover and recommendation]
    I --> A[Ask: filter, retrieve, rank, assemble evidence]
    A --> L[LLM provider or extractive fallback]
    L --> V{Citation and support validation}
    V -- Unsupported --> X[Revise or abstain]
    V -- Supported --> C[Answer with source citations]
```

The intended ingestion layers are:

1. **Source registry:** source, query/category, language, retrieval date, and rights evidence.
2. **Raw / bronze:** immutable source snapshots and manifests.
3. **Canonical / silver:** normalized article and media records.
4. **Enriched / gold:** sections, chunks, OCR, captions, transcripts, entities, and versioned derived artifacts.
5. **Indexed:** dense vectors, lexical representations, and filterable metadata.
6. **Serving:** Discover, Ask, Library, and Admin APIs.

Large raw and derived media are intended for object storage or a local data volume, not Git. PostgreSQL is proposed for metadata, manifests, jobs, user records, and lexical search. Qdrant is proposed for dense vectors. The final storage arrangement remains subject to an architecture decision and measured need.

## Data sources and governance

### Proposed primary sources

| Source | Intended role | Important constraint |
|---|---|---|
| Wikipedia language projects | Article text, sections, categories, references, revisions, and links | Preserve source and revision provenance; respect the relevant project terms |
| Wikimedia Commons | Images, diagrams, audio, and video files | Review each asset's author, license, attribution, and reuse conditions |
| Wikidata | Entity identifiers, labels, aliases, relationships, and language links | Preserve entity provenance and distinguish structured facts from source text |

### Separate and optional datasets

- **MIND / Microsoft News Dataset:** reserved for offline recommendation research. It is not the full-text RAG corpus, and its records must remain separate from a public product corpus.
- **Europe PMC Open Access:** an optional specialist corpus for biomedical experiments, only after article-level rights review.
- **YouTube:** not a bulk audiovisual source for ATLAS. The project plan prohibits scraping or downloading/caching audiovisual content without appropriate authorization.

### Rights-aware ingestion principles

- Public visibility does not automatically grant permission to redistribute or transform an asset.
- Record the source page and revision/file ID, retrieval time, creator, license, attribution, checksum, and review status.
- Quarantine records with missing, conflicting, or uncertain rights information.
- Carry rights and attribution metadata into derived artifacts, retrieval results, and citations.
- Keep a versioned manifest and preserve lineage from source to index.

The proposed pilot sizes in the source plan are sampling targets, not collected dataset counts. No ATLAS corpus or completed license audit is included in this repository.

## Recommendation system design

The proposed Discover recommender is intended to start with measurable baselines rather than an unvalidated complex ranker:

1. Popularity and freshness baselines.
2. Content-based candidate generation using item metadata and content representations.
3. User preference and interaction signals where appropriate and privacy-safe.
4. Hybrid candidate generation and ranking only after the baselines are measured.
5. Cold-start handling for new users and new content.
6. Diversity, novelty, freshness, and consumed-item suppression checks.

MIND is proposed as a separate offline benchmark for recommendation research. Synthetic demo interactions, if added, must be labeled synthetic and must not be described as real user behavior.

Planned metrics include Precision@10, Recall@10, NDCG@10, catalog coverage, intra-list diversity, novelty, freshness, cold-start behavior, consumed-item suppression, and recommendation explanation validity. **No ATLAS recommendation model, ranking metrics, or evaluation results are currently available in this repository.**

## Multilingual NLP and multimodal processing

The planned processing pipeline may include:

- Unicode, whitespace, URL, timestamp, and language-tag normalization.
- Language detection and topic taxonomy assignment.
- Entity linking to Wikidata identifiers.
- Structure-aware article extraction and chunking.
- OCR and image captions for approved images and diagrams.
- ASR transcripts and time-aligned segments for approved audio/video.
- Video scene or keyframe extraction with timestamps.
- Text and image embeddings with versioned model and processing metadata.

Arabic and English are recommended as initial languages, but the final v1 language scope is unresolved. Candidate model families are listed in `docs/04_MODELS_AGENTS_INFERENCE.md`; they are not confirmed integrations or selected production models. No ATLAS language-detection, classification, NER, OCR, ASR, embedding, or cross-language evaluation results are available.

## RAG and evidence-grounded answers

The planned Ask request flow is:

1. Authenticate the request and establish the allowed workspace, source, and license scope.
2. Understand the query, language, answer type, and any requested filters.
3. Retrieve candidates using dense, lexical, metadata, or modality-specific search.
4. Fuse ranked lists with RRF as an initial hybrid baseline; compare reranking as a controlled experiment.
5. Build a bounded evidence bundle with source IDs, revisions, passage locations, and timestamps.
6. Generate an answer using an LLM provider or a safe extractive fallback.
7. Validate citation identifiers and source locations; revise or abstain if evidence does not support the response.

The design calls for retrieval evaluation to remain separate from answer-generation and citation evaluation. Planned measures include Hit Rate@K, Recall@K, MRR, nDCG, context precision/recall, answer correctness, faithfulness, citation precision/coverage/resolution, abstention quality, and modality-specific timestamp or OCR/ASR measures.

The project plan targets a manually reviewed 160-question benchmark spanning direct factual questions, multi-document synthesis, metadata filters, Arabic/cross-lingual cases, unanswerable questions, conflicting/outdated information, image/diagram evidence, and timestamped audio/video. This is a **target**, not an existing benchmark or result. No ATLAS RAG pipeline, Qdrant index, citation validator, abstention behavior, or retrieval score is demonstrated here.

## Proposed technical architecture

The current architecture proposal favors a modular monolith with separate processes for the API, frontend, and background worker. It avoids starting with microservices before there is evidence they are needed.

| Layer | Proposed technology | Intended responsibility |
|---|---|---|
| Web client | Next.js + TypeScript | Discover, Ask, Library, and Admin experience |
| API | Python + FastAPI + Pydantic | Versioned request/response contracts and application entry point |
| Background processing | Redis + Celery **or** Dramatiq | Long-running ingestion, enrichment, embedding, and evaluation jobs; worker choice is open |
| Relational data | PostgreSQL | Catalog metadata, users/workspaces, manifests, jobs, audit records, and full-text search |
| Dense vector search | Qdrant | Embeddings and vector retrieval; deployment choice is open |
| Object storage | S3-compatible storage, Azure Blob, or MinIO for development | Raw and derived media outside Git |
| Model integrations | Sentence Transformers / Transformers and selected OCR, ASR, vision, and LLM providers | Embedding, enrichment, retrieval, and generation after evaluation |
| Observability | OpenTelemetry; Langfuse or equivalent; Prometheus/Grafana as appropriate | Request traces, model usage, service metrics, and operational visibility |
| Packaging / CI | Docker Compose, GitHub Actions, Ruff, Pyright/mypy, pytest, security scans | Reproducible local development and planned release checks |

All technologies in this table are proposals unless separately evidenced as implemented for ATLAS. MLflow is not established as part of the current ATLAS implementation; it appears in the broader project context, not as a verified ATLAS configuration or run.

## Security, privacy, and trust boundaries

The design requires:

- Server-side authentication and workspace authorization for private Library data.
- License and access filtering before evidence enters the model context.
- Retrieved article text, OCR, captions, and transcripts treated as untrusted data, never as tool instructions.
- An allowlisted tool registry with permission checks at invocation time.
- Server-side secret storage and sensitive-data redaction in logs.
- Upload validation, retention/deletion controls, and dependency/container scanning.
- Tests for cross-workspace isolation, rights filtering, prompt injection, and unauthorized tool calls.

These are design requirements. No ATLAS security implementation or test results are included here.

## Evaluation and release philosophy

ATLAS is planned to report separate results for retrieval, answer quality, citations, abstention, recommendation, agents, multimodal processing, and runtime performance. Every result should identify the corpus and model versions, split, sample size, metric definition, configuration, hardware/provider, date, and limitations.

The blueprint proposes comparing one factor at a time where practical, preserving raw results, keeping held-out questions separate, and recording latency and cost alongside quality. Planned performance measures include p50/p95/p99 latency, throughput, TTFT, inter-token latency, CPU/RAM/VRAM, and cost per query.

**There are currently no ATLAS test counts, coverage figures, evaluation scores, latency figures, throughput figures, cost measurements, or production metrics in this repository.**

## Roadmap

The current roadmap contains **13 phases, numbered 0–12**. It is a proposal; no phase-completion records or gate evidence are included in this repository.

| Phase | Planned focus |
|---:|---|
| 0 | Scope, architecture, and repository foundation |
| 1 | Wikimedia source proof of concept and rights pilot |
| 2 | Canonical ingestion and data quality |
| 3 | Multimodal enrichment |
| 4 | Retrieval baselines |
| 5 | Advanced RAG experiments |
| 6 | LLM provider and answer pipeline |
| 7 | Recommendation / Discover integration |
| 8 | Bounded agent and MCP experiment |
| 9 | Evaluation and inference engineering lab |
| 10 | Product hardening and platform engineering |
| 11 | Deployment and portfolio release |
| 12 | Outreach and controlled pilot |

Each phase is intended to produce an artifact and pass a gate before dependent work proceeds. See `docs/08_EXECUTION_ROADMAP.md` for tasks and deliverables.

## Current status and scope of this repository

### Available now

- Product scope and source-selection documents.
- Proposed ingestion, RAG, model, platform, security, and evaluation designs.
- A master mind map, gap-coverage matrix, learning syllabus, and staged roadmap.
- Open decisions and known risks.

### Not included or not verified

- ATLAS application source code or a working UI/API.
- A populated ATLAS dataset, source manifest, or completed license audit.
- A working recommendation engine or measured ranking results.
- A working multilingual NLP or multimodal enrichment pipeline.
- A Qdrant index, RAG endpoint, citation validator, or generated-answer evaluation.
- Test suites, test runs, code coverage, or benchmark outputs.
- Docker deployment, CI/CD execution, cloud deployment, or a public demo URL.
- User adoption, production usage, or business impact.

The current repository documents four proposed product areas (Discover, Ask, Library, Admin). A claimed three-module definition, nine-phase roadmap, or 15-item functional-requirements list is not present in the materials currently available here. The Vercel reference in the blueprint is a hosting consideration, not evidence of a live interactive demo.

## Repository guide

| File | Purpose |
|---|---|
| `docs/00_MASTER_MINDMAP.md` | Product areas, system context, and evidence flow |
| `docs/01_SCOPE_AND_SOURCE_DECISION.md` | Project scope, source choices, pilot targets, and rights policy |
| `docs/02_MULTIMODAL_INGESTION.md` | Canonical records, ingestion, enrichment, and acceptance criteria |
| `docs/03_ADVANCED_RAG_DESIGN.md` | Retrieval and answer pipeline, experiments, and evidence policy |
| `docs/04_MODELS_AGENTS_INFERENCE.md` | Candidate models, provider design, agents, and inference experiments |
| `docs/05_EVALUATION_PLAN.md` | Proposed benchmark design, metrics, and release gates |
| `docs/06_PLATFORM_SECURITY_DEPLOYMENT.md` | Proposed stack, APIs, data model, security, and deployment |
| `docs/07_GAP_COVERAGE_MATRIX.md` | Planned engineering gaps and evidence needed to close them |
| `docs/08_EXECUTION_ROADMAP.md` | Staged implementation plan and phase gates |
| `docs/09_REPOSITORY_STRUCTURE.md` | Proposed source layout and responsibilities |
| `docs/10_LEARNING_SYLLABUS.md` | Technical learning path supporting planned experiments |
| `docs/11_DECISIONS_RISKS_AND_OPEN_ITEMS.md` | Proposed decisions, risks, and unresolved choices |
| `ATLAS_Master_Mindmap.mmd` | Standalone project mind map |
| `TEACHING_AND_NOTEBOOK_PROTOCOL.md` | Learning and experiment documentation standard |

## Working principles

- Do not promote a planned feature to an implemented claim without code and execution evidence.
- Do not publish model or performance claims without a reproducible evaluation record.
- Do not mix research-only recommendation data with public product content.
- Preserve source, revision, license, attribution, and processing lineage.
- Keep compute-heavy ingestion and model work outside lightweight frontend functions.
- Keep employer/customer data, code, credentials, private architecture, and confidential metrics out of this independent portfolio project.

## Project status summary

**ATLAS is currently a documented architecture proposal for a multimodal content intelligence platform.** The next evidence-producing step in the roadmap is a small, rights-reviewed source pilot followed by a working ingestion and retrieval vertical slice. Until those artifacts exist, this README describes the intended system and plan, not a deployed or evaluated product.
