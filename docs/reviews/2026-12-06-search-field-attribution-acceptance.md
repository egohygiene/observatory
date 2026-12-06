# Search field attribution source acceptance — December 6, 2026

Scope: [Observatory #24](https://github.com/egohygiene/observatory/issues/24).
This checkpoint qualifies the existing optional alpha contract over Observatory
base `534fafa74f43b3100bff27c824617f10b00641a4`; it adds missing executable
acceptance evidence rather than another search index or normalization engine.
Local checks completed by **2026-12-06 16:30:44 UTC** (11:30:44 AM EST).
The original source-preparation boundary is retained in the contract document.

| Issue criterion | Evidence |
| --- | --- |
| Versioned structured Search fields | Existing `repository-intelligence-search-fields.v1.schema.json`, descriptor and both owner APIs; shared valid-vector and embedded-schema tests. |
| Only approved public-safe normalized fields | Five closed ordered fields; projection test preserves null/hostile titles, ignores arbitrary entity body attributes and does not add canonical URLs to matching text. Visibility remains the input/admission owner's responsibility. |
| Aggregate cannot silently disagree | Sixteen shared negative vectors include contradictory aggregate, normalized fields and canonical values. Python and JavaScript semantic validation reject them; repository/fleet/query intake regressions fail closed. |
| Deterministic multi-token/multi-field attribution | Forty-one explicit expected queries cover contiguous cross-field spans, repeated/overlapping occurrences, no-match and significant internal whitespace; both references execute the same expectations. |
| Missing attribution stays explicit | Legacy vector and mixed repository/fleet regression retain `unavailable`, including matched records; no field is guessed. Supplied null/malformed metadata is rejected. |
| Required field/null/hostile fixtures | Eight shared records cover every approved field, multi-field, no-match, null title and hostile text, plus frozen Unicode/whitespace behavior. |
| Validation rejects duplicate/unknown fields and disagreement | Closed Draft 2020-12 schemas reject structural violations in standalone/repository/fleet/query shapes; semantic tests separately cover equality constraints that JSON Schema cannot express. |
| Relay can consume without owning semantics | Executed the actual pinned Relay reader and both vendored owner helpers, consumed freshly generated snapshots and checked identical query results, record order, source links, static fallback, escaping and admission. No Relay source/pin change. |

Local qualification: **96 Python tests passed**, including 10 new Search tests;
portable Node execution passed eight records, 41 queries, 16 malformed records
and six invalid queries. Sixteen repository/view/fleet goldens and the existing
health JSON/Markdown goldens reproduced. Two CLI opted-in builds produced
identical bytes. Python 3.12.14 and Node 24.19.0 were used. The Python suite and
portable Node vectors are included in the normal pull-request workflow.

## Immutable Relay handoff

`scripts/qualify_relay_search.py` executed offline against a clean checkout of
[Relay `5de708368b42601e140c58f4ab8f305fe2dc5c82`](https://github.com/egohygiene/relay/tree/5de708368b42601e140c58f4ab8f305fe2dc5c82).
Its existing lock points to Observatory
`49a8031f2a5124ff7ab09adbda50a9a5dbe6dec2`; the helper bytes are unchanged at
this checkpoint:

| Owner file | SHA-256 |
| --- | --- |
| `src/observatory/search_fields.py` | `19f370893ef7dd9fa0814922f3c47ef65db0414193e61d1e9154515a521f23ca` |
| `contracts/search-fields.v1.js` | `73a59057ded90ad87f5273e6d62db52af42bec3d3828bb0c532cb6cfa587a735` |

The reader rendered nine generated public records, including null and hostile
titles and one legacy record. A malformed private sentinel was excluded before
validation/counting/rendering. Parsed HTML preserved the exact query records,
canonical sources and record order; repeated full-page rendering was identical.
The pinned Python helper passed all 41 owner-vector queries and the pinned
JavaScript helper passed the shared positive/negative qualification.

To reproduce, check out that immutable Relay revision in a separate clean
worktree and run the contract document's normal checks, then:

```bash
python scripts/qualify_relay_search.py --relay-root /path/to/pinned-relay
```

This is a local source integration receipt. It does not publish a release/site,
prove a live fleet's adoption, change canonical authority or ratify an ADR.
[Relay #102](https://github.com/egohygiene/relay/issues/102) owns its remaining
browser/accessibility, bundle, URL-state and product-acceptance reconciliation.
Those broader downstream gates do not change the demonstrated ability to consume
this owner contract. The extension remains opt-in and `1.0.0-alpha.1`.
