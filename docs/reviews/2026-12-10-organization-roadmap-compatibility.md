# Organization roadmap namespace compatibility review

Status: proposed owner clarification, not a ratified contract change.
Tracking: [Observatory #22](https://github.com/egohygiene/observatory/issues/22)
and [Hygiene #60](https://github.com/egohygiene/hygiene/issues/60).

The pinned Hygiene composition guide at `d51043f1…`,
[`docs/ecosystem/ORGANIZATION_ROADMAP.md` lines 100–106](https://github.com/egohygiene/hygiene/blob/d51043f1e4d2ddc22ef4534bd0d65c0053afcbda/docs/ecosystem/ORGANIZATION_ROADMAP.md#L100),
places organization scope in `extensions.egohygiene.organization-roadmap`.
That text does not unambiguously distinguish a dotted documentation path from
a literal extension key.

The same owner's existing RI
[`schemas/repository-intelligence.v1.schema.json` lines 154–160](https://github.com/egohygiene/hygiene/blob/d51043f1e4d2ddc22ef4534bd0d65c0053afcbda/schemas/repository-intelligence.v1.schema.json#L154)
requires extension keys to match:

```text
^[a-z0-9][a-z0-9.-]*/[A-Za-z0-9][A-Za-z0-9._-]*$
```

`egohygiene.organization-roadmap` fails that pattern.
`egohygiene/organization-roadmap` satisfies it. A literal dotted key in a
canonical RI relationship was rejected by the existing owner schema during
this implementation's local closed-schema checks.

## Bounded consumer mapping

This standalone Observatory read model has its own versioned wrapper. It stores
one unchanged canonical definition at the explicitly declared literal wrapper
key `extensions["egohygiene.organization-roadmap"]`. This wrapper is not an
upstream RI graph entity or a new Core/fleet field.

Generated RI-compatible relationship metadata uses
`extensions["egohygiene/organization-roadmap"]` for source-declared basis and
participation applicability. Existing entity identities, relationship types,
assertion, freshness and provenance remain unchanged. Public ownership checks
recognize only this reviewed metadata namespace as a namespace rather than a
repository identity; its contents still receive the same public preflight.

## Minimal owner proposal

Clarify the composition guide with bracket notation and an explicit example:

```json
{
  "extensions": {
    "egohygiene/organization-roadmap": {
      "initiative_id": "ORG-I001",
      "strategic_state": "proposed",
      "horizon": "now",
      "review": null
    }
  }
}
```

This is a proposed documentation clarification, not a selected new canonical
payload or approval. Hygiene should confirm the intended extension name and
versioned payload before a collector attaches full organization initiative
entities to an existing RI projection. If the intended literal name differs,
the owner must publish an explicit compatible migration instead of having a
consumer silently relax the old extension grammar.

No upstream schema, vocabulary, approval, organization priority or existing
Core/fleet envelope was changed to bypass this difference. The standalone
versioned read-model boundary and its explicit website/module adoption remain
reviewable independently of production Core graph attachment.
