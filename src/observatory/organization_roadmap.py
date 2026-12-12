"""Offline organization strategy composition over existing Repository Intelligence.

Hygiene owns strategy and graph meaning. This module joins explicit references,
retains unresolved bindings and emits disposable queries without choosing focus.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
import hashlib
import re

from . import public_reviews as shared
from .intelligence import (
    ContractError, READ_MODEL_SCHEMA, UPSTREAM_SCHEMA, build_repository_snapshot,
    digest as snapshot_digest, normalize_projection, _require_snapshot_version,
)

SCHEMA = "egohygiene.observatory.organization-roadmap/v1"
VIEW_SCHEMA = "egohygiene.observatory.organization-roadmap-view/v1"
COMPARE_SCHEMA = "egohygiene.observatory.organization-roadmap-compare/v1"
VERSION = "1.0.0-alpha.1"
NAMESPACE = "egohygiene.organization-roadmap"
EDGE_NAMESPACE = "egohygiene/organization-roadmap"
OWNER_LOCK = "hygiene.organization-roadmap.v1.lock.json"
OWNER_LOCK_SHA256 = "5abaf7d81d5922a0637803d9a489f972db5d160721b3cf977de57308fdbcbc91"
ADMISSION_LOCK = "relay.organization-roadmap-admission.v1.lock.json"
ADMISSION_LOCK_SHA256 = "50a365cf39d81640bf586f635732ce733cecd1d1d7ca5cdbf43a9b8d47f6ace9"
DEFAULT_ROOT = shared.DEFAULT_ROOT
STRATEGY_PATH = "organization/roadmap.v1.json"
SOURCE_FIELDS = {"repository", "revision", "path", "sha256", "url"}
SNAPSHOT_FIELDS = {"schema", "contract_version", "snapshot_id", "repository", "represented_commit",
                   "observed_at", "visibility", "generator", "upstream", "coverage", "graph", "views", "extensions"}
EVIDENCE_KINDS = {"issue", "pull_request", "commit", "check", "release", "deployment", "architecture_decision"}
EVIDENCE_RELATIONS = {"tracks", "implements", "evidences", "verifies", "informs", "releases", "deploys"}
VIEW_NAMES = ("horizons", "states", "repositories", "dependencies", "human_review", "drift", "evidence")
ROOT_FIELDS = {"schema", "contract_version", "snapshot_id", "visibility", "as_of", "admission", "owner_contract",
               "scope", "strategy", "initiatives", "repository_snapshots", "repository_nodes", "relationships", "views", "digest"}
SCOPE = {"inventory": "selected-public-source-and-supplied-snapshots", "exhaustive": False,
         "strategy_authority": "source-declared", "review_authentication": "not-performed", "focus_selection": "not-selected"}
STEP_FIELDS = {"entity", "outcome", "exit_criteria", "issue_references", "dependencies", "blocked_by", "tracked_by",
               "informed_by", "evidence", "verified_by", "readiness"}
RESOLUTIONS = {"matched", "repository_only", "missing_snapshot", "ambiguous_source", "unversioned_source",
               "different_revision", "uncollected", "unavailable", "failed", "not_applicable", "partial_missing",
               "not_found", "source_mismatch"}


def require(condition):
    if not condition:
        raise ContractError("Organization roadmap input is incompatible")


def _public_scope(value, allowed):
    # A reviewed owner/name extension key is a namespace, not a repository.
    # Its contents still pass the unchanged public ownership preflight.
    def scoped(item, parent=None):
        if isinstance(item, dict):
            return {("organization-roadmap-namespace" if parent == "extensions" and key == EDGE_NAMESPACE else key): scoped(child, key)
                    for key, child in item.items()}
        if isinstance(item, list): return [scoped(child) for child in item]
        return item
    return shared.ownership_preflight(scoped(value), allowed)


def owner(root=DEFAULT_ROOT):
    lock, files = shared.owner_resources(root, OWNER_LOCK, OWNER_LOCK_SHA256)
    require(lock["owner"] == "egohygiene/hygiene")
    native = shared.load_owner(files["tools/organization_roadmap.py"]["local"], "observatory_organization_strategy")
    return native, {"owner": lock["owner"], "revision": lock["revision"], "lock_sha256": OWNER_LOCK_SHA256,
                    "schema": native.SCHEMA, "contract_version": native.VERSION, "status": "proposed", "approval": None}


def public_catalog(root=DEFAULT_ROOT):
    """Select the existing exact public30 profile, without changing older defaults."""
    lock, files = shared.owner_resources(root, ADMISSION_LOCK, ADMISSION_LOCK_SHA256)
    require(lock["owner"] == "egohygiene/relay" and lock["revision"] == "97c9e9dc06e0fc1ed4a933db431b13954c8807cd")
    native = shared.load_owner(files["actions/repository-intelligence/scripts/public_catalog_admission.py"]["local"],
                               "observatory_roadmap_public_admission")
    # The same explicitly selected profile seam is used by Relay97 static intake.
    native.LOCK_PATH = files["actions/repository-intelligence/contracts/public-fleet-catalog-admission.v1.lock.json"]["local"]
    native.PUBLIC_ARTIFACT = files["actions/repository-intelligence/contracts/public-repositories.hygiene-eaee94c.json"]["local"]
    document, pin = native.public_document(), native.lock()
    rows = sorted((row for row in document["repositories"] if row.get("visibility") == "public"), key=lambda row: row["full_name"])
    native.validate_rows(rows)
    metadata = {"schema": native.SCHEMA, "owner": pin["owner"], "revision": pin["revision"],
        "artifact_path": pin["artifact_path"], "artifact_sha256": pin["files"][pin["artifact_path"]],
        "schema_sha256": pin["files"][pin["schema_path"]], "helper_sha256": pin["files"][pin["helper_path"]],
        "observed_at": document["observed_at"], "selected_sha256": native.digest(native.encoded(rows))}
    native.validate_selection(rows, metadata)
    return {row["full_name"]: row for row in rows}, metadata, native


def _source_ref(value, allowed):
    shared.closed(value, SOURCE_FIELDS)
    require(value["repository"] == "egohygiene/hygiene" and value["repository"] in allowed
            and isinstance(value["revision"], str) and shared.base.SHA.fullmatch(value["revision"])
            and value["path"] == STRATEGY_PATH and isinstance(value["sha256"], str)
            and shared.base.HASH.fullmatch(value["sha256"])
            and value["url"] == f"https://github.com/{value['repository']}/blob/{value['revision']}/{STRATEGY_PATH}")
    return deepcopy(value)


def _strategy(content, source, allowed, as_of, root):
    require(isinstance(content, bytes))
    data = shared.parse(content)
    # Scope admission precedes rejected prose, identities, counters and digests.
    require(isinstance(data, dict) and data.get("visibility") == "public"
            and "visibility" not in getattr(data, "duplicate_keys", set()))
    require(_public_scope(data, allowed))
    shared.base.unambiguous(data)
    native, contract = owner(root)
    native.validate(shared.native_value(data))
    require(len(data["initiatives"]) <= 256 and shared.instant(data["updated_at"]) <= shared.instant(as_of))
    reference = _source_ref(source, allowed)
    require(hashlib.sha256(content).hexdigest() == reference["sha256"])
    return shared.native_value(data), reference, contract


def _snapshot_name(value):
    if not isinstance(value, dict) or value.get("visibility") != "public":
        return None
    if {"visibility", "repository"} & getattr(value, "duplicate_keys", set()):
        return None
    identity = value.get("repository")
    return identity.get("repository") if isinstance(identity, dict) else identity


def _snapshots(values, allowed, as_of, root):
    _lock, files = shared.owner_resources(root, OWNER_LOCK, OWNER_LOCK_SHA256)
    validator = shared.load_owner(files["tools/intelligence.py"]["local"], "observatory_roadmap_intelligence_owner")
    vocabulary = shared.parse(files["catalog/repository-intelligence-vocabulary.json"]["bytes"])
    result = {}
    for raw in values:
        name = _snapshot_name(raw)
        if not isinstance(name, str) or name not in allowed:
            continue
        require(name not in result)
        if raw.get("schema") == READ_MODEL_SCHEMA:
            shared.closed(raw, SNAPSHOT_FIELDS)
            # Optional outer extensions are not selected by this module.
            selected = {key: value for key, value in raw.items() if key != "extensions"}
            scope = {key: value for key, value in selected.items() if key not in {"graph", "views"}}
            scope["graph"] = {key: value for key, value in raw["graph"].items() if key != "events"}
            require(_public_scope(scope, allowed))
            _require_snapshot_version(raw)
            projection = {**deepcopy(raw["graph"]), "schema": raw["upstream"]["schema"],
                "contract_version": raw["upstream"]["contract_version"], "projection_id": raw["upstream"]["projection_id"],
                "repository": name, "represented_commit": raw["represented_commit"],
                "observed_at": raw["observed_at"], "visibility": "public"}
            if projection["contract_version"] != "1.0.0-alpha.1":
                projection["collection_coverage"] = raw["coverage"]["domains"]
            attributed = any("search_fields" in item for item in raw["views"]["search"].get("records", []))
            normalized = build_repository_snapshot(projection, search_attribution=attributed)
            # The upstream generator is not retained in a saved read model, so
            # its original projection digest cannot be recomputed from it.
            require(re.fullmatch(r"sha256:[a-f0-9]{64}", raw["upstream"]["digest"]))
            comparison = {key: value for key, value in normalized.items() if key != "extensions"}
            comparison["upstream"]["digest"] = raw["upstream"]["digest"]
            require(comparison == selected)
        else:
            require(raw.get("schema") == UPSTREAM_SCHEMA
                and _public_scope({key: value for key, value in raw.items() if key != "events"}, allowed))
            fields = {"schema", "contract_version", "projection_id", "repository", "represented_commit", "observed_at",
                "visibility", "generator", "sources", "entities", "relationships", "events", "redactions", "extensions"}
            if raw.get("contract_version") == "1.0.0-alpha.2": fields.add("collection_coverage")
            shared.closed(raw, fields)
            projection = shared.native_value(raw)
            normalized = build_repository_snapshot(shared.native_value(raw))
        if raw.get("schema") == UPSTREAM_SCHEMA:
            require(not validator.validate_snapshot(normalize_projection(projection), vocabulary))
        else:
            # Saved read models omit the original upstream generator. Reuse
            # native graph-record checks without fabricating that metadata.
            source_ids = {item["id"] for item in projection["sources"]}
            require(not validator.validate_vocabulary(vocabulary)
                and not any(validator._validate_source(item, "public", "source") for item in projection["sources"])
                and not any(validator._validate_entity(item, "public", source_ids, "entity") for item in projection["entities"]))
        require(shared.instant(normalized["observed_at"]) <= shared.instant(as_of)
                and isinstance(normalized["represented_commit"], str) and shared.base.SHA.fullmatch(normalized["represented_commit"]))
        for source in normalized["graph"]["sources"]:
            require(shared.instant(source["observed_at"]) <= shared.instant(normalized["observed_at"]))
        result[name] = normalized
    require(len(result) <= len(allowed))
    return dict(sorted(result.items()))


def _reference(entity):
    assertion = entity["state"]["assertion"]
    return {"id": entity["id"], "kind": entity["kind"], "repository": entity["repository"], "key": entity["key"],
        "title": entity.get("title"), "canonical_url": entity["canonical_url"], "visibility": entity["visibility"],
        "state": entity["state"]["value"], "assertion": assertion, "confidence": assertion, "freshness": entity["freshness"]}


def _initiative(row, reference):
    mapped = {"completed": "complete", "proposed": "planned", "paused": "unknown", "optional": "unknown"}.get(row["state"], row["state"])
    entity = {"id": f"ri:egohygiene/hygiene:roadmap-step:{row['id']}", "kind": "roadmap_step", "repository": "egohygiene/hygiene",
        "key": row["id"], "title": row["title"], "canonical_url": reference["url"], "visibility": "public",
        "state": mapped, "assertion": row["assertion"], "confidence": row["assertion"], "freshness": row["freshness"]}
    return {"id": row["id"], "entity": entity, "extensions": {NAMESPACE: deepcopy(row)},
        "repository_node_ids": sorted(f"ri:{node['repository']}:roadmap-step:{node['key']}" for node in row["repository_nodes"])}


def _relationships(initiatives):
    output = []
    for initiative in initiatives:
        row, origin = initiative["extensions"][NAMESPACE], initiative["entity"]["id"]
        for relation, member in (("depends-on", "depends_on"), ("supersedes", "supersedes")):
            for target in row[member]:
                output.append({"id": f"relationship:organization-{relation}-{shared.digest([origin, target])}", "type": relation,
                    "source": origin, "target": f"ri:egohygiene/hygiene:roadmap-step:{target}", "direction": "directed",
                    "assertion": row["assertion"], "confidence": row["assertion"], "freshness": row["freshness"],
                    "provenance": sorted(row["provenance"]), "extensions": {EDGE_NAMESPACE: {"basis": "source-declared-strategy"}}})
        for node in row["repository_nodes"]:
            identity = f"ri:{node['repository']}:roadmap-step:{node['key']}"
            output.append({"id": f"relationship:organization-implements-{shared.digest([identity, origin])}", "type": "implements", "source": identity,
                "target": origin, "direction": "directed", "assertion": row["assertion"], "confidence": row["assertion"],
                "freshness": row["freshness"], "provenance": sorted(node["provenance"]),
                "extensions": {EDGE_NAMESPACE: {"basis": "source-declared-membership", "applicability": node["applicability"]}}})
    return sorted(output, key=lambda item: item["id"])


def _evidence(snapshot, subject):
    graph = snapshot["graph"]
    entities = {item["id"]: item for item in graph["entities"]}
    edges = [edge for edge in graph["relationships"] if edge["type"] in EVIDENCE_RELATIONS]
    reached, selected_edges, pending = {subject}, {}, deque([(subject, 0)])
    truncated = False
    while pending:
        identity, depth = pending.popleft()
        if depth >= 4:
            continue
        for edge in edges:
            if identity not in {edge["source"], edge["target"]}:
                continue
            target = edge["target"] if edge["source"] == identity else edge["source"]
            if target != subject and entities[target]["kind"] not in EVIDENCE_KINDS:
                continue
            if len(reached) >= 128 or len(selected_edges) >= 256:
                truncated = True
                continue
            selected_edges[edge["id"]] = deepcopy(edge)
            if target not in reached:
                reached.add(target); pending.append((target, depth + 1))
    source_ids = set()
    for identity in reached:
        source_ids.update(entities[identity]["provenance"])
    for edge in selected_edges.values():
        source_ids.update(edge["provenance"])
    return {"scope": "selected-source-graph-neighborhood", "maximum_hops": 4, "truncated": truncated,
        "entities": [_reference(entities[key]) for key in sorted(reached - {subject})],
        "relationships": sorted(selected_edges.values(), key=lambda edge: edge["id"]),
        "sources": sorted((deepcopy(item) for item in graph["sources"] if item["id"] in source_ids), key=lambda item: item["id"])}


def _descriptor(snapshot):
    repository = snapshot["repository"]["repository"]
    dependencies = [deepcopy(edge) for edge in snapshot["views"]["dependencies"]["relationships"]
        if any(edge[endpoint]["kind"] == "roadmap_step" and edge[endpoint]["repository"] == repository for endpoint in ("source", "target"))]
    source_ids = {identity for edge in dependencies for identity in edge["provenance"]}
    dependency_sources = sorted((deepcopy(source) for source in snapshot["graph"]["sources"] if source["id"] in source_ids), key=lambda source: source["id"])
    selected = {"repository": snapshot["repository"], "represented_commit": snapshot["represented_commit"],
        "observed_at": snapshot["observed_at"], "collection_coverage": snapshot["coverage"]["domains"],
        "roadmap": snapshot["views"]["roadmap"], "dependency_relationships": dependencies, "dependency_sources": dependency_sources,
        "evidence": {step["entity"]["id"]: _evidence(snapshot, step["entity"]["id"])
            for step in snapshot["views"]["roadmap"]["steps"] if step["entity"]["repository"] == snapshot["repository"]["repository"]}}
    return {"repository": snapshot["repository"]["repository"], "represented_commit": snapshot["represented_commit"],
        "snapshot_id": snapshot["snapshot_id"], "selection_digest": snapshot_digest(selected), "digest_scope": "roadmap-and-evidence-only",
        "observed_at": snapshot["observed_at"],
        "collection_coverage": deepcopy(snapshot["coverage"]["domains"]),
        "dependency_relationships": dependencies, "dependency_sources": dependency_sources}


def _resolution(expected, sources, descriptor, observation):
    if not expected:
        return "repository_only"
    revisions = {sources[key]["revision"] for key in expected}
    if None in revisions:
        return "unversioned_source"
    if len(revisions) != 1:
        return "ambiguous_source"
    if descriptor is None:
        return "missing_snapshot"
    if descriptor["represented_commit"] not in revisions:
        return "different_revision"
    if observation is not None and observation["step"] is not None:
        provenance = observation["source_provenance"]
        urls = {sources[key]["url"] for key in expected}
        return "matched" if any(item["kind"] == "roadmap" and item["revision"] in revisions
            and item["repository"] == descriptor["repository"] and item["url"] in urls
            for item in provenance) else "source_mismatch"
    collection = descriptor["collection_coverage"]["roadmap"]["collection"]
    if collection in {"uncollected", "unavailable", "failed", "not_applicable"}:
        return collection
    return "partial_missing" if collection == "partial" else "not_found"


def _nodes(initiatives, sources, snapshots):
    expected, identities = {}, {}
    descriptors = {key: _descriptor(snapshot) for key, snapshot in snapshots.items()}
    for initiative in initiatives:
        for node in initiative["extensions"][NAMESPACE]["repository_nodes"]:
            identity = f"ri:{node['repository']}:roadmap-step:{node['key']}"
            identities[identity] = (node["repository"], node["key"])
            expected.setdefault(identity, set()).update(key for key in node["provenance"]
                if sources[key]["kind"] == "roadmap" and sources[key]["repository"] == node["repository"])
    for repository, snapshot in snapshots.items():
        for step in snapshot["views"]["roadmap"]["steps"]:
            entity = step["entity"]
            if entity["repository"] != repository:
                continue
            identity = f"ri:{repository}:roadmap-step:{entity['key']}"
            require(entity["id"] == identity)
            identities[identity] = (repository, entity["key"])
    output = []
    for identity, (repository, key) in sorted(identities.items()):
        snapshot = snapshots.get(repository)
        descriptor = descriptors.get(repository)
        step = next((item for item in snapshot["views"]["roadmap"]["steps"] if item["entity"]["id"] == identity), None) if snapshot else None
        entity = next((item for item in snapshot["graph"]["entities"] if item["id"] == identity), None) if step else None
        provenance = sorted((deepcopy(source) for source in snapshot["graph"]["sources"]
                             if source["id"] in entity["provenance"]), key=lambda item: item["id"]) if entity else []
        observation = {"snapshot_id": descriptor["snapshot_id"], "step": deepcopy(step),
            "source_provenance": provenance, "evidence": _evidence(snapshot, identity) if step else None} if snapshot else None
        expected_ids = sorted(expected.get(identity, set()))
        output.append({"id": identity, "repository": repository, "key": key, "expected_source_ids": expected_ids,
            "resolution": _resolution(expected_ids, sources, descriptor, observation), "observation": observation})
    return output


def _queries(initiatives, nodes, relationships, strategy, descriptors):
    definitions = {item["id"]: item["extensions"][NAMESPACE] for item in initiatives}
    horizons = {horizon: sorted(key for key, row in definitions.items() if row["horizon"] == horizon)
                for horizon in ("now", "next", "later", "maybe")}
    states = {state: sorted(key for key, row in definitions.items() if row["state"] == state)
              for state in sorted({row["state"] for row in definitions.values()})}
    participation = {}
    for key, row in definitions.items():
        for node in row["repository_nodes"]:
            participation.setdefault(node["repository"], set()).add(key)
    ancestors = {}
    def prerequisites(key):
        if key not in ancestors:
            found = set(definitions[key]["depends_on"])
            for parent in definitions[key]["depends_on"]: found.update(prerequisites(parent))
            ancestors[key] = sorted(found)
        return ancestors[key]
    layers, remaining, emitted = [], set(definitions), set()
    while remaining:
        layer = sorted(key for key in remaining if set(definitions[key]["depends_on"]) <= emitted)
        require(layer)
        layers.append(layer); emitted.update(layer); remaining.difference_update(layer)
    drift = []
    descriptor_map = {row["repository"]: row for row in descriptors}
    for node in nodes:
        if node["expected_source_ids"] and node["resolution"] != "matched":
            drift.append({"subject": node["id"], "kind": "unresolved_repository_reference", "state": node["resolution"]})
        observation = node["observation"]
        if observation is not None:
            descriptor = descriptor_map[node["repository"]]
            if shared.instant(descriptor["observed_at"]) > shared.instant(strategy["updated_at"]):
                drift.append({"subject": node["id"], "kind": "repository_observation_after_strategy",
                    "state": "observation_only" if node["resolution"] in {"matched", "repository_only"} else "requires_review"})
            evidence = observation["evidence"]
            if observation["step"] is not None and observation["step"]["entity"]["freshness"] in {"stale", "unknown"}:
                drift.append({"subject": node["id"], "kind": "repository_declaration_freshness", "state": observation["step"]["entity"]["freshness"]})
            if evidence and any(row["kind"] in {"git", "github_issue", "github_pull_request", "check_provider", "release", "deployment"}
                    and shared.instant(row["observed_at"]) > shared.instant(strategy["updated_at"]) for row in evidence["sources"]):
                drift.append({"subject": node["id"], "kind": "evidence_observation_after_strategy", "state": "observation_only"})
    for key, row in definitions.items():
        if row["freshness"] in {"stale", "unknown"}:
            drift.append({"subject": key, "kind": "declared_strategy_freshness", "state": row["freshness"]})
    return {"horizons": horizons, "states": states,
        "repositories": {key: sorted(value) for key, value in sorted(participation.items())},
        "dependencies": {"prerequisites": {key: prerequisites(key) for key in sorted(definitions)},
            "conditional_parallel_layers": layers, "assertion": "inferred", "execution_eligibility": "not_assessed",
            "repository_relationships": {item["repository"]: [edge["id"] for edge in item["dependency_relationships"]] for item in descriptors}},
        "human_review": {"unresolved": sorted(key for key, row in definitions.items() if row["review"] is None or row["assertion"] != "authoritative"),
            "source_declared": sorted(key for key, row in definitions.items() if row["review"] is not None), "account_authentication": "not_performed"},
        "drift": sorted(drift, key=lambda row: (row["subject"], row["kind"], row["state"])),
        "evidence": {item["id"]: {"strategy_sources": sorted(set(item["extensions"][NAMESPACE]["provenance"])
                | {link["source"] for link in item["extensions"][NAMESPACE]["links"]}),
            "repository_nodes": item["repository_node_ids"]} for item in initiatives}}


def build_organization_roadmap(strategy, *, source, repository_snapshots=(), as_of, admission_root=DEFAULT_ROOT):
    """Compose exact public source bytes and independently observed repository graphs."""
    try:
        shared.instant(as_of)
        catalog, admission, _native_admission = public_catalog(admission_root)
        allowed = frozenset(catalog)
        document, reference, contract = _strategy(strategy, source, allowed, as_of, admission_root)
        snapshots = _snapshots(repository_snapshots, allowed, as_of, admission_root)
        initiatives = [_initiative(row, reference) for row in sorted(document["initiatives"], key=lambda item: item["id"])]
        source_map = {row["id"]: row for row in document["sources"]}
        nodes = _nodes(initiatives, source_map, snapshots)
        require(len(nodes) <= 4096)
        relationships = _relationships(initiatives)
        descriptors = [_descriptor(value) for value in snapshots.values()]
        header = {key: deepcopy(value) for key, value in document.items() if key != "initiatives"}
        result = {"schema": SCHEMA, "contract_version": VERSION, "visibility": "public", "as_of": as_of,
            "admission": admission, "owner_contract": contract, "scope": deepcopy(SCOPE),
            "strategy": {"source": reference, "document": header}, "initiatives": initiatives,
            "repository_snapshots": descriptors, "repository_nodes": nodes, "relationships": relationships,
            "views": _queries(initiatives, nodes, relationships, header, descriptors)}
        result["snapshot_id"] = f"{document['organization']}:organization-roadmap:{shared.digest(result)}"
        return shared.seal(result)
    except (KeyError, TypeError, ValueError, RecursionError, OverflowError) as error:
        raise ContractError("Organization roadmap input is incompatible") from None


def _validate_reference(value, allowed, native):
    shared.closed(value, {"id", "kind", "repository", "key", "title", "canonical_url", "visibility", "state", "assertion", "confidence", "freshness"})
    require(value["repository"] in allowed and value["visibility"] == "public"
            and value["assertion"] in {"authoritative", "inferred", "unknown"} and value["confidence"] == value["assertion"]
            and value["freshness"] in {"current", "stale", "unknown", "not_applicable"})
    for field in ("id", "kind", "key", "state"): shared.text(value[field])
    require(value["kind"] in native.ENTITY_KIND_TO_ID
        and value["id"] == f"ri:{value['repository']}:{native.ENTITY_KIND_TO_ID[value['kind']]}:{value['key']}")
    if value["title"] is not None: shared.text(value["title"])
    shared.public_url(value["canonical_url"], allowed)


def _validate_sources(native, sources, observed_at, allowed):
    require(isinstance(sources, list))
    for source in sources:
        shared.closed(source, {"id", "kind", "url", "repository", "revision", "observed_at", "visibility", "assertion", "freshness"})
        require(not native._validate_source(source, "public", "source")
            and shared.instant(source["observed_at"]) <= shared.instant(observed_at))
        shared.public_url(source["url"], allowed)
    require([item["id"] for item in sources] == sorted({item["id"] for item in sources}))


def validate_organization_roadmap(value, *, admission_root=DEFAULT_ROOT):
    """Validate the sealed public query boundary, not remote bytes or human accounts."""
    try:
        require(isinstance(value, dict) and value.get("visibility") == "public")
        catalog, metadata, admission = public_catalog(admission_root)
        allowed = frozenset(catalog)
        require(_public_scope(value, allowed))
        value = shared.native_value(value)
        shared.closed(value, ROOT_FIELDS); shared.verify_seal(value)
        require(value["schema"] == SCHEMA and value["contract_version"] == VERSION and value["admission"] == metadata and value["scope"] == SCOPE)
        native, contract = owner(admission_root)
        _lock, resources = shared.owner_resources(admission_root, OWNER_LOCK, OWNER_LOCK_SHA256)
        ri_native = shared.load_owner(resources["tools/intelligence.py"]["local"], "observatory_saved_roadmap_intelligence_owner")
        require(value["owner_contract"] == contract)
        shared.instant(value["as_of"])
        shared.closed(value["strategy"], {"source", "document"})
        reference = _source_ref(value["strategy"]["source"], allowed)
        header = deepcopy(value["strategy"]["document"])
        require("initiatives" not in header)
        records = value["initiatives"]
        require(isinstance(records, list) and len(records) <= 256)
        definitions = []
        for record in records:
            shared.closed(record, {"id", "entity", "extensions", "repository_node_ids"})
            shared.closed(record["extensions"], {NAMESPACE})
            definitions.append(record["extensions"][NAMESPACE])
        document = {**header, "initiatives": definitions}
        native.validate(document)
        require(document["visibility"] == "public" and shared.instant(document["updated_at"]) <= shared.instant(value["as_of"]))
        require(records == [_initiative(row, reference) for row in sorted(definitions, key=lambda item: item["id"])])
        require(value["relationships"] == _relationships(records))
        descriptors = value["repository_snapshots"]
        require(isinstance(descriptors, list) and len(descriptors) <= len(catalog))
        names = []
        for item in descriptors:
            shared.closed(item, {"repository", "represented_commit", "snapshot_id", "selection_digest", "digest_scope", "observed_at", "collection_coverage", "dependency_relationships", "dependency_sources"})
            require(item["repository"] in allowed and shared.base.SHA.fullmatch(item["represented_commit"])
                and re.fullmatch(r"sha256:[a-f0-9]{64}", item["selection_digest"]) and item["digest_scope"] == "roadmap-and-evidence-only")
            require(isinstance(item["snapshot_id"], str)
                and item["snapshot_id"] == f"{item['repository']}@{item['represented_commit']}")
            require(shared.instant(item["observed_at"]) <= shared.instant(value["as_of"]))
            from .intelligence import COLLECTION_DOMAINS, _validate_collection_entry
            shared.closed(item["collection_coverage"], COLLECTION_DOMAINS)
            for domain in COLLECTION_DOMAINS:
                _validate_collection_entry(item["collection_coverage"][domain], domain, shared.instant(item["observed_at"]), legacy=True)
            _validate_sources(ri_native, item["dependency_sources"], item["observed_at"], allowed)
            dependency_sources = {source["id"] for source in item["dependency_sources"]}
            dependency_ids = []
            for edge in item["dependency_relationships"]:
                shared.closed(edge, {"id", "type", "source", "target", "assertion", "confidence", "freshness", "provenance"})
                _validate_reference(edge["source"], allowed, ri_native); _validate_reference(edge["target"], allowed, ri_native)
                require(edge["type"] in {"depends-on", "blocks"} and edge["assertion"] == edge["confidence"]
                    and edge["assertion"] in {"authoritative", "inferred", "unknown"}
                    and edge["freshness"] in {"current", "stale", "unknown", "not_applicable"}
                    and set(edge["provenance"]) <= dependency_sources and bool(edge["provenance"])
                    and any(edge[endpoint]["kind"] == "roadmap_step" and edge[endpoint]["repository"] == item["repository"] for endpoint in ("source", "target")))
                dependency_ids.append(edge["id"])
            require(dependency_ids == sorted(set(dependency_ids)))
            names.append(item["repository"])
        require(names == sorted(set(names)))
        descriptor_map = {item["repository"]: item for item in descriptors}
        sources = {row["id"]: row for row in document["sources"]}
        expected = {}
        for definition in definitions:
            for node in definition["repository_nodes"]:
                identity = f"ri:{node['repository']}:roadmap-step:{node['key']}"
                expected.setdefault(identity, set()).update(key for key in node["provenance"]
                    if sources[key]["kind"] == "roadmap" and sources[key]["repository"] == node["repository"])
        nodes = value["repository_nodes"]
        require(isinstance(nodes, list) and len(nodes) <= 4096)
        identities = []
        for node in nodes:
            shared.closed(node, {"id", "repository", "key", "expected_source_ids", "resolution", "observation"})
            require(node["repository"] in allowed and node["id"] == f"ri:{node['repository']}:roadmap-step:{node['key']}"
                    and node["expected_source_ids"] == sorted(expected.get(node["id"], set())) and node["resolution"] in RESOLUTIONS)
            identities.append(node["id"])
            observation = node["observation"]
            descriptor = descriptor_map.get(node["repository"])
            if observation is not None:
                shared.closed(observation, {"snapshot_id", "step", "source_provenance", "evidence"})
                require(descriptor is not None and observation["snapshot_id"] == descriptor["snapshot_id"])
                _validate_sources(ri_native, observation["source_provenance"], descriptor["observed_at"], allowed)
                if observation["step"] is not None:
                    shared.closed(observation["step"], STEP_FIELDS)
                    _validate_reference(observation["step"]["entity"], allowed, ri_native)
                    require(observation["step"]["entity"]["id"] == node["id"]
                        and observation["step"]["entity"]["repository"] == node["repository"]
                        and observation["step"]["entity"]["key"] == node["key"]
                        and observation["step"]["entity"]["kind"] == "roadmap_step")
                    readiness = observation["step"]["readiness"]
                    shared.closed(readiness, {"value", "assertion", "confidence", "reasons"})
                    require(isinstance(readiness["value"], str)
                        and readiness["value"] in ri_native.ENTITY_STATES["roadmap_step"] | {"unknown", "waiting"}
                        and readiness["assertion"] == readiness["confidence"] == "inferred"
                        and isinstance(readiness["reasons"], list) and all(isinstance(reason, str) for reason in readiness["reasons"]))
                    for reason in readiness["reasons"]: shared.text(reason, 4096)
                    criteria = observation["step"]["exit_criteria"]
                    require(isinstance(criteria, list))
                    for criterion in criteria:
                        shared.closed(criterion, {"text", "complete"})
                        shared.text(criterion["text"], 4096)
                        require(type(criterion["complete"]) is bool)
                    if observation["step"]["outcome"] is not None: shared.text(observation["step"]["outcome"], 8192)
                    require(isinstance(observation["step"]["issue_references"], list))
                    for url in observation["step"]["issue_references"]: shared.public_url(url, allowed)
                    for field in ("dependencies", "blocked_by", "tracked_by", "informed_by", "evidence", "verified_by"):
                        require(isinstance(observation["step"][field], list))
                        for item in observation["step"][field]: _validate_reference(item, allowed, ri_native)
                    evidence = observation["evidence"]
                    shared.closed(evidence, {"scope", "maximum_hops", "truncated", "entities", "relationships", "sources"})
                    require(evidence["scope"] == "selected-source-graph-neighborhood" and evidence["maximum_hops"] == 4 and type(evidence["truncated"]) is bool)
                    require(len(evidence["entities"]) <= 127 and len(evidence["relationships"]) <= 256)
                    for item in evidence["entities"]: _validate_reference(item, allowed, ri_native)
                    entity_ids = [item["id"] for item in evidence["entities"]]
                    require(entity_ids == sorted(set(entity_ids)))
                    _validate_sources(ri_native, evidence["sources"], descriptor["observed_at"], allowed)
                    source_ids = {item["id"] for item in evidence["sources"]}
                    edge_ids = []
                    for edge in evidence["relationships"]:
                        shared.closed(edge, {"id", "type", "source", "target", "direction", "assertion", "freshness", "provenance", "extensions"})
                        require(edge["direction"] == "directed" and edge["type"] in EVIDENCE_RELATIONS and edge["source"] in set(entity_ids) | {node["id"]}
                            and edge["target"] in set(entity_ids) | {node["id"]}
                            and edge["assertion"] in {"authoritative", "inferred", "unknown"}
                            and edge["freshness"] in {"current", "stale", "unknown", "not_applicable"}
                            and isinstance(edge["provenance"], list) and edge["provenance"] and set(edge["provenance"]) <= source_ids
                            and isinstance(edge["extensions"], dict))
                        edge_ids.append(edge["id"])
                    require(edge_ids == sorted(set(edge_ids)))
                else:
                    require(observation["evidence"] is None and observation["source_provenance"] == [])
            require(node["resolution"] == _resolution(node["expected_source_ids"], sources, descriptor, observation))
        require(identities == sorted(set(identities)) and set(expected) <= set(identities))
        require(value["views"] == _queries(records, nodes, value["relationships"], header, descriptors))
        identity_base = {key: item for key, item in value.items() if key not in {"digest", "snapshot_id"}}
        require(value["snapshot_id"] == f"{document['organization']}:organization-roadmap:{shared.digest(identity_base)}")
        return deepcopy(value)
    except (KeyError, TypeError, ValueError, RecursionError, OverflowError):
        raise ContractError("Organization roadmap snapshot is incompatible") from None


def query_organization_roadmap(value, view, *, admission_root=DEFAULT_ROOT):
    snapshot = validate_organization_roadmap(value, admission_root=admission_root)
    require(view in VIEW_NAMES)
    return {"schema": VIEW_SCHEMA, "contract_version": VERSION, "visibility": "public", "view": view,
        "snapshot_id": snapshot["snapshot_id"], "snapshot_digest": snapshot["digest"], "as_of": snapshot["as_of"],
        "strategy_source": snapshot["strategy"]["source"], "data": deepcopy(snapshot["views"][view])}


def compare_organization_roadmaps(before, after, *, admission_root=DEFAULT_ROOT):
    old, new = (validate_organization_roadmap(item, admission_root=admission_root) for item in (before, after))
    require(old["strategy"]["document"]["organization"] == new["strategy"]["document"]["organization"])
    from .intelligence import _changed_paths
    changes = {}
    for collection in ("initiatives", "repository_nodes", "relationships"):
        first, last = ({item["id"]: item for item in value[collection]} for value in (old, new))
        changes[collection] = {"added": sorted(set(last) - set(first)), "removed": sorted(set(first) - set(last)),
            "changed": [{"id": key, "fields": _changed_paths(first[key], last[key])}
                        for key in sorted(set(first) & set(last)) if first[key] != last[key]]}
    return {"schema": COMPARE_SCHEMA, "contract_version": VERSION, "visibility": "public",
        "organization": old["strategy"]["document"]["organization"],
        "before": {key: old[key] for key in ("snapshot_id", "digest", "as_of")},
        "after": {key: new[key] for key in ("snapshot_id", "digest", "as_of")}, "changes": changes,
        "strategy_source_changed": old["strategy"]["source"] != new["strategy"]["source"],
        "meaning": "structural difference only; no inferred priority, acceptance or causality"}
