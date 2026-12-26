# External signals for public subjects

Review date 2026-12-26 · [proposed ADR-0008](decisions/ADR-0008-external-signals.md)
· issues [#9](https://github.com/egohygiene/observatory/issues/9),
[#11](https://github.com/egohygiene/observatory/issues/11) and
[#12](https://github.com/egohygiene/observatory/issues/12).

This is a feasibility study. No account, purchase, tracker, site submission or
live observation is part of it. Public documentation describes the offers below.
Check applicable terms, redistribution, retention, quotas and cost again before
any adapter. An unknown answer blocks collection.

## One observation, one definition

A candidate read model carries these fields independent of vendor format.

| Field group | Required meaning |
| --- | --- |
| Subject | Authorized public domain, exact forge repository ID with current owner/name, or registry + package + version, plus evidence of the binding. No fuzzy joins |
| Provenance | Provider, source URL without query secrets, dataset release / build, retrieval method, adapter version, attribution, license, cost state and display rights |
| Measure | Stable family and metric, human definition, numeric value or bounds, unit, denominator, coverage, method version and provider-specific limitations |
| Time | UTC observation, source update and retrieval times separately, half-open UTC window, expiry and collection cadence. A fresh retrieval cannot refresh stale source data |
| Quality | Observed, estimated, missing, stale, restricted, suppressed, ambiguous or error, plus reason, confidence and uncertainty assumptions |

Only observed or explicitly estimated states carry display values. A measured
zero needs complete coverage. Render other states as “Unavailable” with a safe
reason, or omit sensitive rows. Do not substitute another provider, interpolate
gaps or join time series across a method change. Compare only matching metrics,
windows, scopes, denominators, collection methods, sampling and bot rules.
Provider-specific ratings additionally require the same provider and version.

## Discovery

| Source and decision | What one can learn | Access, rights, cost and retention |
| --- | --- | --- |
| [FrogDR](https://frogdr.com/) · defer | Domain Rating is a proprietary estimate. Backlink and referring-domain reports depend on the provider's crawl and deduplication | [Pricing](https://frogdr.com/pricing) advertised six domains and daily DR on free, advanced monitoring from $5/month. Account signup required. Could not verify API rights, export/republication, retention or automation terms. No account, scraping or collection |
| [Google Search Console](https://support.google.com/webmasters/answer/9049606?hl=en) · defer | Owner-only sampled links report, separately search clicks and impressions | Verified property and authorization required. The [API list](https://developers.google.com/webmaster-tools/v1/api_reference_index) has Search Analytics but no equivalent Links method. No license to republish assumed. No per-export price identified, quotas, source history and retention must be checked. No private export here |
| [Common Crawl web graphs](https://commoncrawl.org/web-graphs) · adapt | Count sampled incoming domain edges by named snapshot, excluding self-links. Collapsed edges cannot recover every page link | Public bulk artifacts, no target login. Pin release, digest and graph level. Check [terms](https://commoncrawl.org/terms-of-use) and third-party rights. Free access can still require storage and compute. Use a bounded slice, discard inputs after derivation. No availability guarantee |
| Manual public directory check · adopt as a design option | Verify one expected canonical link by inspection on an approved listing. Presence is narrow evidence | No tracker or credentials. Respect each directory's rules. No automation or copied page content. No provider spend. Recheck monthly, expire after 45 days |

One page may supply three links from one referring domain. Neither number
measures visits, conversions, a scholarly citation, accessibility, trust or
quality. Reject cross-vendor score blends and purchased placement as evidence.
Recheck graphs on new releases at most quarterly, show snapshot age and expire
after 120 days. For permitted derived discovery summaries keep at most two
snapshots for comparison, delete on expiry or withdrawal, whichever comes first.

## Open-source ecosystem

The [Repos](https://repos.ecosyste.ms/), [Packages](https://packages.ecosyste.ms/)
and [Sponsors](https://sponsors.ecosyste.ms/) pages identify AGPL-3 code and
CC BY-SA 4.0 data. The pinned [Resolve README](https://github.com/ecosyste-ms/resolve/blob/a160908900569a5b42002c206a118dd1b97a96da/README.md)
and [Funds API](https://github.com/ecosyste-ms/funds/blob/ecb086e35fca348a5eff636a9bbeec2cc4605f6f/openapi.yaml)
also identify share-alike data. Preserve source, release, URL, attribution,
license and modification notice. Review share-alike implications and upstream
rights before publishing derivatives. A code license does not grant data access.

The [Funds README](https://github.com/ecosyste-ms/funds/blob/ecb086e35fca348a5eff636a9bbeec2cc4605f6f/README.md)
and Resolve documentation describe 5,000 requests/hour/IP. This is historical
documentation, no guaranteed allowance. The service root, terms, Funds and
Resolve returned HTTP 402 during review. Current eligibility, paid limits,
pricing, provider-side retention, schema stability and freshness guarantees
remain unresolved. Treat access as blocked. Do not retry a payment gate.
If approved later, cache within rights, request one bounded page per subject,
respect Retry-After and stop on quota or schema drift.

| Family | Candidate join and observation | Projection and limits |
| --- | --- | --- |
| Repos | Host + exact full name, verify stable upstream ID across moves. Keep provider counts and last sync | Weekly, seven-day maximum age. Repository Intelligence context only. Forge remains authoritative |
| Packages | Registry + namespace/name + release version, verified source link. Preserve release observation separately from repo activity | Weekly, seven days. No automatic package-to-repository inference. Trust Center may link upstream evidence only |
| Resolve | Lockfile digest, platform, registry, exact version and resolver version → candidate dependency tree | Defer pending reproducibility and access. Never upload private manifests. Trust Center cannot infer a vulnerability or verified build |
| Funds | API v1 project lookup, fund slug, allocation month, currency and amount as supplied | Defer to funding surface. Monthly window with 45-day expiry if approved. Allocations do not prove disbursement or current income |
| Sponsors | Public sponsorship metadata can identify people and mix account scopes | Reject individual collection and ranking. No join to contribution or health history |

No financial records enter Akashic. At most, a separately licensed evidence
citation with provenance can enter its review queue. Discard raw payloads after
validation. Purge permitted derived rows on expiry, removal or visibility change.
Reject unknown/private subjects **before** lookup or logging. Never expose their
names through counts or missing-state explanations.

[Offline probes](../tests/test_ecosystem_evidence.py) exercise two public
identifiers verified at review. Synthetic Relay has seven stars and synthetic
Mantle has an observed zero. Both lack allocations. A package row outside
the allowed window, null, future or duplicate cannot be used. These fixtures
probe the join and freshness policy only. They make no claims about actual
stars, adoption, funding, identity resolution by the upstream API or uptime.

## Site usage

| Mode | Decision and constraints |
| --- | --- |
| No analytics | Adopt default. Zero data collection, no inferred audience size |
| Local aggregate from server logs | Adapt only after review. Count successful document responses at ingress, drop query strings, bots and retries according to a versioned rule. No new persistent raw request log. Cached visits and script events can be missed |
| Self-hosted [GoatCounter](https://www.goatcounter.com/) | Defer. More control over storage, but requires operating patches, access control, backups and deletion. Tracker blocking and bot filters change coverage |
| Hosted GoatCounter | Defer. [Terms](https://www.goatcounter.com/help/terms) allow reasonable free public use. [Privacy documentation](https://www.goatcounter.com/help/privacy) describes processing IP for location without storing the IP or full user agent, account deletion and up to 30 days of backup retention. A processor and applicable jurisdictions still require review |

For any future enabled mode, document jurisdiction, purpose, controller,
lawful basis, consent applicability, withdrawal and retention before collection.
If required consent is absent or applicability unresolved, disable collection.
Honor opt-outs. Do not retain IPs, fingerprints, visitor IDs, raw referrers,
free text or paths containing identifiers. Discard addresses at ingress after
required routing. Permit only approved page groups, event enums and optional
coarse referrer classes such as search/direct. Unknown bots stay labeled.
Count page views and events separately in UTC days with filter version and
coverage. Neither is unique users. Expire stale reports after two missing days.
Keep internal daily aggregates for at most 30 days, purge on request or removal,
invalidate exports and caches and verify backup expiry. No per-repository
attribution from unrelated pages. Public site defaults to omitted usage. Even
after approval, publish only non-overlapping organization monthly totals of
at least ten events with no drill-down, complementary cells or visitor claims.

## Environmental estimates

[The Carbon Footprint AI](https://thecarbonfootprint.ai/) describes transfer,
energy, grid intensity and engagement assumptions. Submission grants permission
to store input and publish examples. Decline submissions and opaque comparisons.
Prefer explicit boundaries informed by the [SCI specification](https://sci.greensoftware.foundation/).
An operational component estimate is not a complete SCI measurement.

| Component | Denominator and required inputs |
| --- | --- |
| Transfer | GB per uncached page load × declared network kWh/GB × region/time gCO₂e/kWh |
| Hosting | Allocated metered idle kWh per site-day × location intensity, with allocation and facility overhead disclosed |
| Build | Incremental runner kWh × grid intensity per successful build, reporting failed runs separately |
| Runtime | Incremental compute kWh per 1,000 requests × grid intensity with workload, window and cache mix |

Illustration only. A 0.002 GB page, 0.02–0.06 kWh/GB and 200–500 gCO₂e/kWh
imply **0.008–0.060 gCO₂e per uncached load** using extreme products. Low
confidence scenario bounds, no statistical interval. This excludes client
energy, hosting, builds and embodied emissions. Never add overlapping energy
or mix denominators. A complete intensity needs operational plus allocated
embodied emissions per functional unit. Record factor source, version, region,
time and uncertainty. Refresh after workload/factor changes or monthly, expire
after 45 days. Missing factors mean unavailable. Repository Intelligence can
show component ranges with caveats. Public display needs reviewed assumptions
and scope alongside the number. No performance, popularity or impact ranking.

## Separate follow-up scopes

1. Relay may prototype one rights-cleared public snapshot reader with exact
   source pins, byte/request caps, visibility checks, backoff, deletion and
   provider-specific negative fixtures. Live access needs a separate decision.
2. Observatory may version the neutral envelope above with schema rejection,
   unit and window compatibility tests and redacted projections. Provider
   replacement changes only mapping, provenance and series boundaries.
3. Site owners decide lawful collection and public display independently.
   No rollout or adapter is authorized by this review.
