---
schema: egohygiene.architecture-decision/v1
id: ADR-0008
title: Separate external estimates from canonical repository facts
status: proposed
date: "2026-12-26"
decision_scope: repository
visibility: public
owners: [egohygiene/observatory]
issue: https://github.com/egohygiene/observatory/issues/11
pull_request: null
related: []
supersedes: []
superseded_by: []
affected_repositories: [egohygiene/observatory]
affected_contracts: []
implementation_status: not_started
evidence: []
exceptions: []
approval: null
extensions: {}
---

# ADR-0008: Separate external estimates from canonical repository facts

## Context

Issues #9, #11 and #12 ask how to explain discovery, ecosystem activity, site
usage and operational emissions. Their providers have different coverage,
licenses, methods and subject identities. Silence is especially ambiguous.

## Decision

Propose the following dispositions for a future optional, public-subject-only
projection. No live acquisition, policy change or publication is authorized.

| Family | Disposition |
| --- | --- |
| Discovery | Adopt manual link verification as evidence. Adapt versioned public graph edges. Defer FrogDR ratings, vendor backlink counts and owner-only search reports. Reject universal authority scores |
| Repository and package | Adapt attributed Repos and Packages observations only after verified bindings and terms review. Preserve direct forge and registry facts |
| Dependencies | Defer Resolve pending deterministic lockfile and access checks |
| Funding | Defer aggregate Funds allocations. Reject person-level sponsor tracking |
| Usage | Adopt no analytics by default. Adapt minimized log aggregates only with approval. Defer hosted and self-hosted GoatCounter. Reject user profiles |
| Environment | Adapt bounded transfer, hosting, build and runtime estimates. Defer collection pending measured inputs. Reject opaque calculator scores and external site submission |

Require provider, method, observation time, explicit missing states and expiry
for every displayed value. Never promote observations to a health, trust,
accessibility, quality or impact score.

## Alternatives considered and rejected

A single score erases units and coverage. Browser-side provider calls leak
subjects and credentials. Treating missing rows as zero penalizes nonparticipants.

## Consequences and tradeoffs

Fewer rows will be displayable. Separate provenance and suppression make gaps
auditable. Upstream changes may end a series. Rights review can block reuse
even when an API responds publicly.

## Implementation and evidence links

The [source review and projection rules](../external-signals.md) include
pricing, rights, retention and a range calculation. The [offline tests](../../tests/test_ecosystem_evidence.py)
probe public bindings, private exclusion, freshness and absent values.
No production reader ships with this record.

## Replacement or exit strategy

Disable the source, expire derived rows and caches, and retain only permitted
attribution. A replacement must map to the same neutral fields and start a new
series if its definition or scope changes. Core facts survive removal.

## Follow-up work

Scope separate Relay adapter and Observatory schema proposals. Require owner
review for site consent, processor selection, billing and public display.
