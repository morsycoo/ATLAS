# ADR 0001 — Canonical Identity Strategy

## Status

Accepted for Phase 2 identity design.

## Context

Phase 1 contains records from English Wikipedia, Arabic Wikipedia, Wikidata, and Wikimedia Commons. Each source has its own identifier system. A source-native ID cannot be used as an ATLAS identity without preserving its source namespace.

## Decision

ATLAS will use deterministic, source-namespaced canonical IDs derived from stable source-native identity:

```text
atlas:wikipedia:en:page_<page_id>
atlas:wikipedia:ar:page_<page_id>
atlas:wikidata:<qid>
atlas:commons:page_<page_id>
```

`content_id` represents logical identity. `source_revision_id` represents the observed source version. A revision does not create a new logical `content_id`; it creates a new version or lineage event.

| Source | `source_id` | `source_native_id` | `source_revision_id` |
|---|---|---|---|
| English Wikipedia | `wikipedia:en` | `page:<page_id>` | `revision_id` |
| Arabic Wikipedia | `wikipedia:ar` | `page:<page_id>` | `revision_id` |
| Wikidata | `wikidata` | `Q<qid>` | `lastrevid` when available |
| Wikimedia Commons | `commons` | `page:<page_id>` | source revision when available |

Phase 1 `record_id` is preserved as `phase1_record_id`. `topic_id` and `topic_family` are provenance/context fields and never define identity.

## Collision and Cross-Source Rules

1. Same source, native ID, and revision resolve to the same canonical identity.
2. New revisions preserve previous evidence and create version/lineage events.
3. Conflicting canonical ID mappings are validation failures and are quarantined.
4. Similar titles, topics, descriptions, or sitelinks do not merge cross-source records.
5. Only explicit P18/P373 evidence creates the corresponding source relationship.
6. Missing stable identity fields are quarantined; title-based IDs are not guessed.

## Consequences

- Re-ingestion can be idempotent.
- Title changes do not break logical identity.
- Source provenance remains traceable.
- Current Phase 1 records with missing revision metadata explicitly record that limitation.
- Wikipedia, Wikidata, and Commons remain separate canonical record families.

