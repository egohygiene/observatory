---
schema: egohygiene.architecture-decision/v1
id: ADR-0007
title: Bind one portable consumer around existing observation engines
status: proposed
date: "2026-12-07"
decision_scope: repository
visibility: public
owners: [egohygiene/observatory]
issue: https://github.com/egohygiene/observatory/issues/17
pull_request: null
related: []
supersedes: []
superseded_by: []
affected_repositories: [egohygiene/observatory, egohygiene/pace]
affected_contracts:
  - egohygiene.organization-consumer/v1
  - egohygiene.foundation-distribution/v1
  - egohygiene.organization-resolved-state/v1
implementation_status: implemented
evidence: []
exceptions: []
approval: null
extensions: {}
---

# ADR-0007: Bind one portable consumer around existing observation engines

## Context

Issue #17 needs stable consumer identity and exact represented inputs around
the existing health and Repository Intelligence engines. Hygiene #42 declares
profile/distribution/state bindings but treats the catalog as an opaque artifact.
Realm's consumer workspace carrier supplies identity without health semantics.
The legacy query envelope names the reference fleet as Ego Hygiene.

## Decision

Propose an opt-in, closed alpha single-consumer selection, evidence transport,
snapshot and query boundary. Bind actual input bytes and canonical owner
declarations, then reuse the existing engines unchanged. Admit only explicitly
recognized catalog dialects. Preserve independent native health context when the
catalog does not contain those semantics. Public admission precedes payload I/O;
private output remains local, exclusive and protected. Every authority claim
remains explicit and conservative.

## Alternatives considered and rejected

Considered replacing the native models with a universal catalog/dashboard; that
would duplicate owner semantics and require inferring missing facts. Considered
changing legacy default schemas in place; the new opt-in envelope preserves
current consumers. Implicit cross-organization aggregation is deferred pending
its own authorization and privacy contract.

## Consequences and tradeoffs

Stable consumer IDs distinguish matching provider coordinates across consumers.
Pace can consume the same exact Hygiene/Realm bundle with bound native evidence.
Additional input/transport bytes require explicit caller authoring and pinning.
The optional organization adapter requires a separately selected exact Hygiene
runtime and a pinned JSON Schema validation dependency; the existing engines
remain dependency free. Hygiene keeps executable implementation ownership;
Observatory retains interface schemas and verifies the external four-file
snapshot before execution. Classification and authenticity
remain source claims, so this adapter cannot authorize publication or adoption.

## Implementation and evidence links

[Adapter and boundary](../organization-namespaces.md),
[snapshot schema](../../schemas/organization-snapshot.v1alpha1.schema.json),
[source qualification](../evidence/organization-source-qualification-2026-12-07.json)
and [tests](../../tests/test_organizations.py) document the implemented source
checkpoint. The actual producer schema URIs remain canonical. This proposed ADR
does not register a new Hygiene contract or ratify either source proposal.

## Replacement or exit strategy

The opt-in command and four alpha schemas can be removed without rewriting
legacy snapshots. A future incompatible consumer envelope needs an explicit
version migration and pinned downstream replay. Historical claims remain in Git.

## Follow-up work

Issue #17 retains optional cross-consumer portfolio and real private canary gates.
[Pace #24](https://github.com/egohygiene/pace/issues/24) owns organization-matched
convergence. Released artifacts and actual adopter qualification remain separate.
