# API Contract — MinerU-ROCm RC 1.1.0-rc.1 (Typed Document Gateway)

Finance-JobBot-Gateway-compatible. All evidence is source-bound; every
returned evidence item carries the binding block below. Fail-closed on
authorization and validation.

## Operations

### documents.find
- input: `{query: {name_contains?, sha256?, doc_id?}, limit}`
- output: `{items: [{doc_id, name, sha256, pages, ingested_at}]}`
- errors: `NOT_FOUND`, `AUTH_DENIED`

### documents.parse
- input: `{doc_id | path, tier: "flash"|"basic"|"standard"|"advanced", wait?: bool}`
- output: `{parse_id, tier, status: "queued"|"parsing"|"done"|"failed", artifact_sha256, parser_version, per_page: [{page, blocks, latency_ms}]}`
- semantics: idempotent per (doc_id, tier, parser_version) — cached parse returns the same artifact_sha256; re-parse forces a new artifact only on explicit `force: true`
- errors: `INVALID_DOCUMENT`, `TIMEOUT`, `PARSE_FAILED` (structured, page-attributed)

### documents.search
- input: `{query: string, limit: int, scope?: {doc_ids: [..]}}`
- output: `{results: [{locator, snippet, score, doc_id, page, block}]}`
- `scope` enforces cross-document isolation (required for evidence tasks)

### documents.read
- input: `{locator, limit: int}` (limit ≤ 4096 tokens-equivalent chars)
- output: `{content, locator, doc_id, page, block, artifact_sha256}`
- errors: `INVALID_LOCATOR`, `STALE_LOCATOR` (artifact re-parsed since locator issued)

### documents.inspect
- input: `{doc_id, page?, block?}`
- output: `{layout blocks with bbox, backend truth per component (GPU/CPU), tier, parse telemetry}`

### documents.status
- input: `{doc_id | parse_id}`
- output: `{state, queue_depth, heartbeat, per-stage latency, failure_category?}`

## Evidence binding block (mandatory on every evidence item)

```json
{
  "source_document_sha256": "…",
  "parse_artifact_sha256": "…",
  "parser_version": "mineru-rocm 1.1.0-rc.1",
  "tier": "standard",
  "page": 3,
  "block": "b12",
  "bbox": [x0, y0, x1, y1],
  "raw_value": "¥12,345,678.90",
  "normalized_value": "12345678.90",
  "validation_status": "OK",
  "coverage_status": "COMPLETE|MISSING_FIELDS"
}
```

## Guarantees

- Input validation, output schema validation, structured error schema.
- Authorization checked fail-closed on every operation.
- Timeout + cancellation propagate; parse is resumable; outputs atomic.
- Idempotent retry for parse/search; read is read-only.
- Evidence completeness is a HARD constraint: a smaller context is valid
  only when all required evidence remains retrievable (W04 controller).
- No silent fallback: backend truth (GPU/CPU per component) is returned by
  documents.inspect and recorded on artifacts.
