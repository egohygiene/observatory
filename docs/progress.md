# Progress query for a public repository

[Observatory #26](https://github.com/egohygiene/observatory/issues/26)
implements a proposed read-only handoff for [Relay #131](https://github.com/egohygiene/relay/issues/131).
Run the installed CLI with the fictional [input](../fixtures/progress/foundation.input.json).

```sh
observatory-intelligence build --input fixtures/progress/foundation.input.json --output .cache/progress
observatory-intelligence query --snapshot .cache/progress/repositories/egohygiene--relay.json \
  --view progress --output .cache/progress/view.json
cmp .cache/progress/view.json fixtures/progress/foundation.view.json
```

The [renderer fixture](../fixtures/progress/foundation.view.json) shows three
awards from one completed leaf and one verified milestone. One more delivery
advances Ten Deliveries. The live backlog and the fixed campaign are each
1/1. Sort remaining goals by units needed and then by rule ID. Show a missing
percentage as unavailable. A missing observation time is never today's date.

## Exact boundary

- Input is the existing Repository Intelligence read model 1.0.0-alpha.2
  generated from Hygiene alpha.2. The [coverage lock](../contracts/hygiene.repository-intelligence.alpha2.lock.json)
  and its nine domains stay unchanged. Only this explicit repository query
  returns the [Progress v1 schema](../schemas/repository-progress.v1.schema.json)
  at 1.0.0-alpha.1. No stored views, fleet contracts or default bytes change.
- A rebuilt alpha.1 **projection** or a current snapshot without the optional
  extension returns unavailable. Rebuild old snapshot formats before querying.
  Private or fleet input, mixed visibility of supporting evidence, malformed
  ledger chains and unsupported pins fail closed. Supply an authorized public
  projection. Withdraw published views and remove the extension if display
  authorization changes. Inventory redactions suppress the result. Redacting
  only event actors leaves counting possible.
- The [catalog](../src/observatory/data/hygiene.progress-catalog.v1.json)
  is an exact copy from [Hygiene ae804ce](https://github.com/egohygiene/hygiene/tree/ae804ceae733d8db58889ccdc7656e9f54308016)
  with its proposed [rules and examples](https://github.com/egohygiene/hygiene/blob/ae804ceae733d8db58889ccdc7656e9f54308016/docs/ecosystem/PROGRESS.md).
  Validate that checkout with `python tools/progress.py`. The query checks the
  packaged SHA-256 and extension pin. Review catalog upgrades explicitly.
  This preview supports the four starter rules for repository scope only.

## Evidence for Relay collection

[Relay #132](https://github.com/egohygiene/relay/issues/132) supplies
`extensions["egohygiene/progress"]` in the validated projection. See the input
for the public visibility, version, catalog hash, immutable repository ID,
scope version, milestone names mapped to complete lists of roadmap step IDs,
fixed campaigns and ordered reviewed ledger. Do not infer a milestone from a
set of issue titles. Every required step needs authoritative current evidence.
A recorded failed exit criterion blocks completion.

Each repository issue carries the same extension key with immutable
`forge_id`, explicit child IDs and disposition. Supply all known edges.
Missing lineage, cycles or contradictory lifecycle evidence block backlog
totals. Only open and completed leaves enter the denominator. Parents can
still block Clean Slate. Exclude duplicate, cancelled, not_planned and
transferred records. Preserve transfer references upstream. An issue.closed
event carries matching forge ID and closure reason. Count distinct completed
IDs once, including across reopen/reclose. An issue.reopened event removes
the live completion. PRs and other repositories cannot add deliveries.

Use the original complete, current issues and history coverage. A partial
page, stale record, inferred fact or denied collection cannot award Clean
Slate. An observed empty inventory has zero open issues and no completion
percentage. A campaign pins the digest returned by `observatory.intelligence.digest`
on the object containing id, version and sorted unique member IDs. Keep
that approved pin across runs. Change membership only by issuing another
version. Unrelated work cannot grow a campaign and missing members stay
unresolved.

## Reviewed history

An award based on the current snapshot has `basis: snapshot`. The domain
observation is the earliest evidence supplied for it. No actual unlock time
is inferred. For durable history the collecting owner must review and retain
a public event outside generated pages. The query never writes the ledger.
For example, a synthetic reviewed award can have this form.

```json
{
  "id": "award1", "action": "earn", "previous": null,
  "key": {
    "repository": "egohygiene/relay", "repository_id": "R100",
    "scope_id": "repository", "scope_version": "v1",
    "rule_id": "clean-slate", "rule_version": "1.0.0-alpha.1", "target": 1,
    "catalog_sha256": "8626f022e4ebcc24f338ef255675d5aa8cb5916714b5d4494e1d2fc3aa040a56"
  },
  "visibility": "public", "reviewer": "review-11",
  "revision": "cccccccccccccccccccccccccccccccccccccccc",
  "observed_at": "2026-08-08T00:00:00Z", "unlocked_at": null,
  "source_event_ids": ["event:issue-closed"],
  "evidence": ["https://github.com/egohygiene/relay/issues/27"]
}
```

Replay identical repeats once. Append a new event with the same key,
a unique ID, action `correct` or `revoke`, previous event ID, a short reason
code, reviewer and evidence. A verified earlier unlock time can be backfilled.
The original first observation survives. Revocation suppresses the award
even when a stale source still suggests it. A fork, conflicting ID or missing
predecessor blocks the query. Supply all history in recorded order, including
proof for prior scopes before migration. The collector owns review authority
and retention. The query checks structure, links and ordering and cannot
authenticate an upstream reviewer or recover omitted events. Keep verified
awards visible with the current coverage warning if new data is incomplete.
Never replay a withdrawn private event in a public artifact.
