"""Opt-in, offline single-consumer admission around the existing RI/health engines.

Hygiene declarations and caller source classifications are not authenticated
publication, native adoption or release claims. No provider or mutation port.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import types
from urllib.parse import quote, urlsplit

from . import health, intelligence

SCHEMA = "egohygiene.observatory.organization-snapshot/v1alpha1"
SELECTION_SCHEMA = "egohygiene.observatory.organization-selection/v1alpha1"
INPUT_SCHEMA = "egohygiene.observatory.organization-evidence/v1alpha1"
VIEW_SCHEMA = "egohygiene.observatory.organization-view/v1alpha1"
CATALOG_URI = "https://egohygiene.io/schemas/hygiene/repository-catalog.v1.schema.json"
REALM_CATALOG_URI = "https://schemas.egohygiene.io/realm/consumer-workspace-catalog.v1.schema.json"
REALM_CATALOG_SHA256 = "e9e6c70261e331cfe4eeffecf0762039be208e12bc2f5ec56467d71a1db92372"
OWNER_ROOT = Path(__file__).with_name("data") / "portable-owner"
OWNER_LOCK_SHA256 = "63a5c9ecc8451ab9fa23157084bb19cae8f6b84fd4a979df024ed07cab1d9d9f"
LIMIT = 2 * 1024 * 1024
TOTAL_LIMIT = 32 * 1024 * 1024
MAX_REPOSITORIES = 512
MAX_INPUTS = 2048
SHA = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
NAME = re.compile(r"^[a-z0-9][a-z0-9.-]*/(?:\.github|[a-z0-9][a-z0-9.-]*)$")


class OrganizationError(ValueError):
    """Codes only: never expose private values, paths or native error text."""


def require(condition, code="ORG-INCOMPATIBLE"):
    if not condition:
        raise OrganizationError(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(canonical(value))


def binding(value):
    return {"id": value["id"], "version": value["version"], "sha256": digest(value)}


def decode(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= LIMIT)
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value)
            value[key] = item
        return value
    try:
        value = json.loads(raw, object_pairs_hook=unique,
                           parse_constant=lambda _: require(False))
        require(isinstance(value, dict))
        canonical(value)  # Reject unpaired surrogates before any native engine.
        return value
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise OrganizationError("ORG-INCOMPATIBLE") from None


def read_bytes(path):
    """One retained regular-file read; reject symlinks, pipes and oversized inputs."""
    try:
        parent, name = _parent_fd(path)
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            with os.fdopen(fd, "rb") as stream:
                meta = os.fstat(stream.fileno())
                require(stat.S_ISREG(meta.st_mode) and 0 < meta.st_size <= LIMIT)
                raw = stream.read(LIMIT + 1)
        finally:
            os.close(parent)
        require(len(raw) <= LIMIT)
        return raw
    except (OSError, ValueError):
        raise OrganizationError("ORG-UNAVAILABLE") from None


def _parent_fd(path):
    path = Path(path).absolute()
    require(".." not in path.parts and bool(path.name), "ORG-OUTPUT")
    fd = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for component in path.parts[1:-1]:
            following = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = following
        return fd, path.name
    except BaseException:
        os.close(fd)
        raise


def _keys(value, expected, optional=()):
    require(isinstance(value, dict) and set(expected) <= set(value) <= set(expected) | set(optional))


def _selection(value, audience):
    # These admission headers precede any profile/catalog/native payload read.
    require(audience in ("public", "local"), "ORG-UNAVAILABLE")
    require(isinstance(value, dict) and value.get("visibility") in ("public", "private", "internal"), "ORG-UNAVAILABLE")
    require(audience != "public" or value["visibility"] == "public", "ORG-UNAVAILABLE")
    _keys(value, ("schema_version", "consumer_id", "visibility", "as_of", "inputs", "repositories", "source_repositories"))
    require(value["schema_version"] == SELECTION_SCHEMA)
    require(isinstance(value["consumer_id"], str) and re.fullmatch(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*", value["consumer_id"]))
    health._require_timestamp(value["as_of"], "as_of")
    inputs = value["inputs"]
    _keys(inputs, ("profile", "distribution", "state", "catalog", "evidence"), ("health_catalog",))
    for name in ("profile", "distribution", "state", "catalog"):
        ref = inputs[name]
        _keys(ref, ("sha256", "visibility", "schema_uri") if name == "catalog" else ("sha256", "visibility"))
        require(ref["visibility"] in ("public", "private", "internal"), "ORG-UNAVAILABLE")
        require(value["visibility"] != "public" or ref["visibility"] == "public", "ORG-UNAVAILABLE")
        require(isinstance(ref["sha256"], str) and SHA.fullmatch(ref["sha256"]))
        if name == "catalog":
            require(ref["schema_uri"] in (CATALOG_URI, REALM_CATALOG_URI), "ORG-CATALOG-DIALECT")
    if "health_catalog" in inputs:
        ref = inputs["health_catalog"]
        _keys(ref, ("sha256", "visibility", "schema_uri", "uri", "revision"))
        require(isinstance(ref["sha256"], str) and SHA.fullmatch(ref["sha256"]))
        require(ref["visibility"] in ("public", "private", "internal"), "ORG-UNAVAILABLE")
        require(value["visibility"] != "public" or ref["visibility"] == "public", "ORG-UNAVAILABLE")
        require(ref["schema_uri"] == CATALOG_URI, "ORG-CATALOG-DIALECT")
        health._require_url(ref["uri"], "uri")
        health._require_commit(ref["revision"], "revision")
    refs = inputs["evidence"]
    require(isinstance(refs, list) and len(refs) <= MAX_INPUTS)
    for ref in refs:
        _keys(ref, ("sha256", "visibility"))
        require(ref["visibility"] in ("public", "private", "internal"), "ORG-UNAVAILABLE")
        require(value["visibility"] != "public" or ref["visibility"] == "public", "ORG-UNAVAILABLE")
        require(isinstance(ref["sha256"], str) and SHA.fullmatch(ref["sha256"]))
    require(len({ref["sha256"] for ref in refs}) == len(refs))
    repos = value["repositories"]
    require(isinstance(repos, list) and 0 < len(repos) <= MAX_REPOSITORIES)
    for repo in repos:
        _keys(repo, ("repository", "represented_commit"))
        require(isinstance(repo["repository"], str) and NAME.fullmatch(repo["repository"]))
        require(isinstance(repo["represented_commit"], str) and COMMIT.fullmatch(repo["represented_commit"]))
    names = [repo["repository"] for repo in repos]
    require(len(set(names)) == len(names))
    sources = value["source_repositories"]
    require(isinstance(sources, list) and len(sources) <= MAX_REPOSITORIES
            and all(isinstance(name, str) and NAME.fullmatch(name) for name in sources)
            and sources == sorted(set(sources)) and set(names) <= set(sources))
    return value


def check_declarations(profile, distribution, state, *, as_of, public_output, hygiene_source):
    """Run exactly retained owner bytes, never an unverified .pyc or sibling import."""
    pin_raw = read_bytes(OWNER_ROOT / "owner-lock.json")
    require(sha(pin_raw) == OWNER_LOCK_SHA256, "ORG-OWNER-PIN")
    pin = decode(pin_raw)
    require(pin["repository"] == "egohygiene/hygiene"
            and pin["revision"] == "567ec67757feb259a932a8967af75efc7c6ac681", "ORG-OWNER-PIN")
    require(hygiene_source is not None, "ORG-OWNER-RUNTIME-UNAVAILABLE")
    retained = {}
    for item in pin["files"]:
        raw = read_bytes(Path(hygiene_source) / item["path"])
        require(sha(raw) == item["sha256"], "ORG-OWNER-PIN")
        retained[item["path"]] = raw
    require(set(retained) == {"tools/portable_foundation.py", *(
        f"schemas/{name}.v1alpha1.schema.json" for name in
        ("organization-consumer", "foundation-distribution", "organization-resolved-state"))}, "ORG-OWNER-PIN")
    with tempfile.TemporaryDirectory(prefix="observatory-owner-") as temporary:
        root = Path(temporary)
        for name, raw in retained.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        module = types.ModuleType("observatory_exact_hygiene_owner")
        module.__file__ = str(root / "tools/portable_foundation.py")
        exec(compile(retained["tools/portable_foundation.py"], module.__file__, "exec"), module.__dict__)
        result = module.validate(profile, distribution, state, as_of=as_of, public_output=public_output)
    require(result["authority"] == "declarations-only" and result["valid"] is True
            and result["adoption_authorized"] is False and result["publication_authorized"] is False)
    return result, {"repository": pin["repository"], "revision": pin["revision"],
                    "files_sha256": digest(pin["files"])}


def _public_payload(value, allowed):
    """Fail closed on restricted native rows/references before native diagnostics."""
    if isinstance(value, dict):
        if "visibility" in value:
            require(value["visibility"] == "public", "ORG-UNAVAILABLE")
        for key, item in value.items():
            if key in ("repository", "full_name") and isinstance(item, str):
                require(item in allowed, "ORG-UNAVAILABLE")
            _public_payload(item, allowed)
    elif isinstance(value, list):
        for item in value:
            _public_payload(item, allowed)
    elif isinstance(value, str):
        # Evidence URLs also occur as array entries and prose. Inspect those
        # references before native validation, not only keys named url/uri.
        for match in re.finditer(r"https?://[^\s<>\"']+", value):
            parsed = urlsplit(match.group())
            parts = parsed.path.strip("/").split("/")
            if parsed.hostname in ("github.com", "raw.githubusercontent.com"):
                require(len(parts) >= 2 and "/".join(parts[:2]) in allowed, "ORG-UNAVAILABLE")
            elif parsed.hostname == "api.github.com":
                require(len(parts) >= 3 and parts[0] == "repos" and "/".join(parts[1:3]) in allowed, "ORG-UNAVAILABLE")


def _build(selection, raw_inputs, *, audience, hygiene_source):
    selected = _selection(deepcopy(selection), audience)
    _keys(raw_inputs, ("profile", "distribution", "state", "catalog", "evidence"), ("health_catalog",))
    # Retain the same immutable byte objects for hashing, parsing and native
    # construction even if the caller subsequently changes its own mapping.
    raw_inputs = dict(raw_inputs)
    if isinstance(raw_inputs["evidence"], list):
        raw_inputs["evidence"] = list(raw_inputs["evidence"])
    require(all(isinstance(raw_inputs[name], bytes) for name in raw_inputs if name != "evidence"))
    require(isinstance(raw_inputs["evidence"], list) and len(raw_inputs["evidence"]) <= MAX_INPUTS)
    require(all(isinstance(raw, bytes) for raw in raw_inputs["evidence"]))
    require(sum(len(raw) for name, raw in raw_inputs.items() if name != "evidence")
            + sum(len(raw) for raw in raw_inputs["evidence"]) <= TOTAL_LIMIT, "ORG-INPUT-SIZE")
    refs = selected["inputs"]
    docs = {}
    for name in ("profile", "distribution", "state", "catalog"):
        raw = raw_inputs[name]
        require(isinstance(raw, bytes) and sha(raw) == refs[name]["sha256"], "ORG-SOURCE-HASH")
        docs[name] = decode(raw)
    records = raw_inputs["evidence"]
    require(isinstance(records, list) and len(records) == len(refs["evidence"]))
    require(all(isinstance(raw, bytes) for raw in records))
    by_hash = {sha(raw): raw for raw in records}
    require(len(by_hash) == len(records) and set(by_hash) == {r["sha256"] for r in refs["evidence"]}, "ORG-SOURCE-HASH")
    profile, distribution, state, catalog = (docs[key] for key in ("profile", "distribution", "state", "catalog"))
    require(profile.get("id") == selected["consumer_id"], "ORG-SUBJECT")
    if selected["visibility"] == "public":
        require(profile.get("privacy", {}).get("visibility") == "public", "ORG-UNAVAILABLE")
        # A public model consumes a wholly public declared artifact set. It does
        # not redact a private source, export a private source digest, or publish.
        for document in docs.values():
            _public_payload(document, set(selected["source_repositories"]))
    declarations, owner = check_declarations(profile, distribution, state,
        as_of=selected["as_of"], public_output=selected["visibility"] == "public", hygiene_source=hygiene_source)
    artifact = profile["repository_catalog"]
    require(artifact["sha256"] == sha(raw_inputs["catalog"]) and artifact["type"] == "catalog", "ORG-CATALOG-BINDING")
    dialect = refs["catalog"]["schema_uri"]
    if dialect == REALM_CATALOG_URI:
        from jsonschema import Draft202012Validator
        schema_raw = read_bytes(OWNER_ROOT.parent / "realm.consumer-workspace-catalog.v1.schema.json")
        require(sha(schema_raw) == REALM_CATALOG_SHA256, "ORG-OWNER-PIN")
        schema = decode(schema_raw)
        require(schema["$id"] == dialect and Draft202012Validator(schema).is_valid(catalog), "ORG-CATALOG-DIALECT")
        require(catalog["consumer_id"] == profile["id"] and catalog["provider"] == profile["provider"]
                and catalog["revision"] == artifact["revision"] and catalog["visibility"] == artifact["visibility"], "ORG-CATALOG-BINDING")
        health._require_timestamp(catalog["observed_at"], "observed_at")
        require(catalog["observed_at"] <= selected["as_of"], "ORG-EVIDENCE-CLOCK")
        roster = [r["full_name"] for r in catalog["repositories"]]
        require(len(roster) == len(set(roster)), "ORG-ROSTER")
        require("health_catalog" in refs and "health_catalog" in raw_inputs, "ORG-NATIVE-CONTEXT-UNAVAILABLE")
        health_raw = raw_inputs["health_catalog"]
        require(isinstance(health_raw, bytes) and sha(health_raw) == refs["health_catalog"]["sha256"], "ORG-SOURCE-HASH")
        native_catalog = health.validate_catalog(decode(health_raw))
        require({r["full_name"]: r["visibility"] for r in native_catalog["repositories"]}
                == {r["full_name"]: r["visibility"] for r in catalog["repositories"]}, "ORG-NATIVE-CONTEXT-SCOPE")
        health_source = refs["health_catalog"]
        catalog_admission = "realm-consumer-workspace-catalog-v1"
        if selected["visibility"] == "public":
            _public_payload(native_catalog, set(selected["source_repositories"]))
    else:
        # This is precisely the existing health index dialect. It does not
        # claim external bytes passed Hygiene's Ego-specific full validator.
        require("health_catalog" not in refs and "health_catalog" not in raw_inputs)
        native_catalog = health.validate_catalog(catalog)
        roster = [r["full_name"] for r in catalog["repositories"]]
        require(len(roster) == len(set(roster)), "ORG-ROSTER")
        health_source = {"uri": artifact["uri"], "revision": artifact["revision"], "sha256": artifact["sha256"]}
        catalog_admission = "observatory-health-index-fields-only"
    names = {repo["repository"]: repo["represented_commit"] for repo in selected["repositories"]}
    require(set(names) == {r["repository"]["name"] for r in profile["repository_selections"]}
            == set(roster), "ORG-ROSTER")
    require(profile["provider"] is not None and native_catalog["organization"] == profile["provider"]["login"], "ORG-SUBJECT")
    require(all(row["visibility"] == "public" for row in native_catalog["repositories"]) if selected["visibility"] == "public" else True, "ORG-UNAVAILABLE")
    context = {"consumer": {"id": profile["id"], "kind": profile["kind"], "provider": deepcopy(profile["provider"])},
        "profile": binding(profile), "distribution": binding(distribution), "state_sha256": digest(state),
        "catalog": {"artifact": deepcopy(artifact), "schema_uri": dialect,
                    "admission": catalog_admission, "native_conformance": "not-verified"},
        "as_of": selected["as_of"], "visibility": selected["visibility"],
        "source_authorization": {"repositories": selected["source_repositories"], "basis": "caller-declared",
                                 "publication_authorized": False}}
    if dialect == REALM_CATALOG_URI:
        context["health_catalog"] = {**deepcopy(health_source), "admission": "observatory-health-index-fields-only",
                                     "native_conformance": "not-verified"}
    native_context = {"consumer_id": profile["id"], "profile": binding(profile),
        "distribution": binding(distribution), "state_sha256": digest(state), "catalog_sha256": artifact["sha256"]}
    evidence, projections = [], {}
    for reference in sorted(refs["evidence"], key=lambda item: item["sha256"]):
        record = decode(by_hash[reference["sha256"]])
        require(record.get("visibility") == reference["visibility"] and
                (selected["visibility"] != "public" or record["visibility"] == "public"), "ORG-UNAVAILABLE")
        if selected["visibility"] == "public":
            _public_payload(record, set(selected["source_repositories"]))
        _keys(record, ("schema_version", "context", "kind", "repository", "represented_commit", "visibility", "payload"))
        require(record["schema_version"] == INPUT_SCHEMA and record["context"] == native_context, "ORG-EVIDENCE-BINDING")
        repo = record["repository"]
        require(repo in names and record["represented_commit"] == names[repo], "ORG-EVIDENCE-SUBJECT")
        payload = record["payload"]
        require(isinstance(payload, dict) and payload.get("repository") == repo
                and payload.get("represented_commit") == names[repo], "ORG-EVIDENCE-SUBJECT")
        if record["kind"] == "health":
            evidence.append(health.validate_evidence(payload))
        elif record["kind"] == "intelligence":
            require(repo not in projections and payload.get("visibility") == selected["visibility"], "ORG-EVIDENCE-COLLISION")
            health._require_timestamp(payload.get("observed_at"), "observed_at")
            require(payload["observed_at"] <= selected["as_of"], "ORG-EVIDENCE-CLOCK")
            projections[repo] = intelligence.build_repository_snapshot(payload)
        else:
            require(False, "ORG-EVIDENCE-VERSION")
    native_health = health.build_organization_health(native_catalog, evidence, as_of=selected["as_of"],
        catalog_url=health_source["uri"], catalog_commit=health_source["revision"], catalog_sha256=health_source["sha256"])
    native_fleet = intelligence.build_fleet_snapshot(projections.values()) if projections else None
    value = {"schema_version": SCHEMA, "visibility": selected["visibility"], "context": context,
        "declarations": declarations, "source_owner": owner,
        "authority": {"read_only": True, "native_conformance": "not-verified", "source_authenticity": "not-verified",
                      "adoption_authorized": False, "publication_authorized": False, "provider_writes_authorized": False},
        "sources": {"selection_sha256": digest(selected), "input_sha256": deepcopy(refs)},
        "repositories": [{"id": profile["id"] + "::" + quote(repo, safe=""), "consumer_id": profile["id"],
            "repository": repo, "represented_commit": names[repo],
            "intelligence": "available" if repo in projections else "unavailable"} for repo in sorted(names)],
        "health": native_health,
        "intelligence": {"state": "unavailable" if not projections else "available" if len(projections) == len(names) else "partial",
                         "native_fleet": native_fleet, "native_repositories": [projections[name] for name in sorted(projections)]}}
    value["snapshot_id"] = "organization:" + digest(value)
    return value


def build_organization_snapshot(selection, raw_inputs, *, audience, hygiene_source=None):
    """Build from caller-retained bytes. Errors never include rejected source text."""
    try:
        return _build(selection, raw_inputs, audience=audience, hygiene_source=hygiene_source)
    except OrganizationError:
        if audience == "public":
            raise OrganizationError("ORG-UNAVAILABLE") from None
        raise
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, OSError, RecursionError, ImportError):
        raise OrganizationError("ORG-UNAVAILABLE" if audience == "public" else "ORG-INCOMPATIBLE") from None


def validate_organization_snapshot(snapshot):
    """Check bounded internal scope correspondence; this cannot authenticate inputs."""
    require(isinstance(snapshot, dict) and snapshot.get("schema_version") == SCHEMA)
    _keys(snapshot, ("schema_version", "snapshot_id", "visibility", "context", "declarations", "source_owner",
                     "authority", "sources", "repositories", "health", "intelligence"))
    require(len(canonical(snapshot)) <= TOTAL_LIMIT)
    sealed = deepcopy(snapshot)
    identity = sealed.pop("snapshot_id")
    require(identity == "organization:" + digest(sealed), "ORG-SNAPSHOT-HASH")
    context = snapshot["context"]
    _keys(context, ("consumer", "profile", "distribution", "state_sha256", "catalog", "as_of", "visibility", "source_authorization"), ("health_catalog",))
    consumer = context["consumer"]
    _keys(consumer, ("id", "kind", "provider"))
    _keys(consumer["provider"], ("provider", "login", "kind"))
    _keys(context["catalog"], ("artifact", "schema_uri", "admission", "native_conformance"))
    _keys(context["catalog"]["artifact"], ("type", "uri", "revision", "sha256", "visibility"))
    _keys(context["source_authorization"], ("repositories", "basis", "publication_authorized"))
    for field in ("profile", "distribution"):
        _keys(context[field], ("id", "version", "sha256"))
        require(isinstance(context[field]["sha256"], str) and SHA.fullmatch(context[field]["sha256"]))
    require(consumer["provider"]["provider"] == "github" and consumer["kind"] in ("Organization", "User"))
    require(consumer["id"] == context["profile"]["id"] and consumer["provider"]["kind"] == consumer["kind"], "ORG-SNAPSHOT-SCOPE")
    require(context["visibility"] == snapshot["visibility"]
            and snapshot["visibility"] in ("public", "private", "internal"), "ORG-SNAPSHOT-SCOPE")
    require(snapshot["authority"] == {"read_only": True, "native_conformance": "not-verified",
        "source_authenticity": "not-verified", "adoption_authorized": False,
        "publication_authorized": False, "provider_writes_authorized": False}, "ORG-SNAPSHOT-SCOPE")
    require(context["source_authorization"]["basis"] == "caller-declared"
            and context["source_authorization"]["publication_authorized"] is False, "ORG-SNAPSHOT-SCOPE")
    rows = snapshot["repositories"]
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_REPOSITORIES)
    names = {}
    for row in rows:
        _keys(row, ("id", "consumer_id", "repository", "represented_commit", "intelligence"))
        repo = row["repository"]
        require(NAME.fullmatch(repo) and repo.split("/")[0] == consumer["provider"]["login"]
                and repo not in names and COMMIT.fullmatch(row["represented_commit"]), "ORG-SNAPSHOT-SCOPE")
        require(row["consumer_id"] == consumer["id"]
                and row["id"] == consumer["id"] + "::" + quote(repo, safe=""), "ORG-SNAPSHOT-SCOPE")
        names[repo] = row["represented_commit"]
    # Reuse the closed admission-header checks without reading or executing an
    # owner source. This validates the declared input visibility/dialect too.
    _selection({"schema_version": SELECTION_SCHEMA, "consumer_id": consumer["id"], "visibility": snapshot["visibility"],
        "as_of": context["as_of"], "inputs": snapshot["sources"]["input_sha256"],
        "repositories": [{"repository": repo, "represented_commit": commit} for repo, commit in names.items()],
        "source_repositories": context["source_authorization"]["repositories"]}, "local")
    require(snapshot["sources"]["input_sha256"]["catalog"]["schema_uri"] == context["catalog"]["schema_uri"]
            and snapshot["sources"]["input_sha256"]["catalog"]["sha256"] == context["catalog"]["artifact"]["sha256"], "ORG-SNAPSHOT-SCOPE")
    require(context["catalog"]["artifact"]["type"] == "catalog"
            and context["catalog"]["native_conformance"] == "not-verified"
            and context["catalog"]["admission"] == ("realm-consumer-workspace-catalog-v1" if context["catalog"]["schema_uri"] == REALM_CATALOG_URI else "observatory-health-index-fields-only"), "ORG-SNAPSHOT-SCOPE")
    if "health_catalog" in context:
        _keys(context["health_catalog"], ("sha256", "visibility", "schema_uri", "uri", "revision", "admission", "native_conformance"))
        require({k: v for k, v in context["health_catalog"].items() if k not in ("admission", "native_conformance")}
                == snapshot["sources"]["input_sha256"]["health_catalog"], "ORG-SNAPSHOT-SCOPE")
        require(context["health_catalog"]["admission"] == "observatory-health-index-fields-only"
                and context["health_catalog"]["native_conformance"] == "not-verified", "ORG-SNAPSHOT-SCOPE")
    native_health = snapshot["health"]
    require(native_health["schema"] == health.HEALTH_SCHEMA and native_health["contract_version"] == health.CONTRACT_VERSION
            and native_health["organization"] == consumer["provider"]["login"]
            and native_health["as_of"] == context["as_of"], "ORG-SNAPSHOT-SCOPE")
    health_names = [row["repository"]["full_name"] for row in native_health["repositories"]]
    require(len(health_names) == len(set(health_names)) and set(health_names) == set(names), "ORG-SNAPSHOT-SCOPE")
    source = context.get("health_catalog", context["catalog"]["artifact"])
    require(all(native_health["sources"]["catalog"][target] == source[origin]
                for target, origin in (("sha256", "sha256"), ("url", "uri"), ("commit", "revision"))), "ORG-SNAPSHOT-SCOPE")
    for row in native_health["repositories"]:
        expected = names[row["repository"]["full_name"]]
        require(set(row["evidence"]["represented_commits"]) <= {expected}
                and all(c["observation"]["represented_commit"] == expected for c in row["evidence"]["checks"]), "ORG-SNAPSHOT-SCOPE")
    ri = snapshot["intelligence"]
    native = ri["native_repositories"]
    require(isinstance(native, list) and len(native) <= len(names))
    seen = set()
    for record in native:
        repo = record["repository"]["repository"]
        require(repo in names and repo not in seen and record["represented_commit"] == names[repo]
                and record["visibility"] == snapshot["visibility"], "ORG-SNAPSHOT-SCOPE")
        intelligence._require_snapshot_version(record)
        graph, upstream = record["graph"], record["upstream"]
        projection = {**deepcopy(graph), "schema": upstream["schema"], "contract_version": upstream["contract_version"],
            "projection_id": upstream["projection_id"], "repository": repo, "represented_commit": record["represented_commit"],
            "observed_at": record["observed_at"], "visibility": record["visibility"]}
        if upstream["contract_version"] != intelligence.LEGACY_CONTRACT_VERSION:
            projection["collection_coverage"] = record["coverage"]["domains"]
        rebuilt = intelligence.build_repository_snapshot(projection)
        # Original producer metadata is represented by the upstream source
        # digest, not retained in a native graph. Recompute derived data while
        # leaving that unverified source claim explicit.
        rebuilt["upstream"] = deepcopy(upstream)
        require(rebuilt == record, "ORG-SNAPSHOT-NATIVE")
        seen.add(repo)
    require(ri["native_fleet"] == (intelligence.build_fleet_snapshot(native) if native else None), "ORG-SNAPSHOT-NATIVE")
    require(ri["state"] == ("unavailable" if not native else "available" if len(native) == len(names) else "partial")
            and all(row["intelligence"] == ("available" if row["repository"] in seen else "unavailable") for row in rows), "ORG-SNAPSHOT-SCOPE")
    if snapshot["visibility"] == "public":
        require(context["catalog"]["artifact"]["visibility"] == "public", "ORG-UNAVAILABLE")
        _public_payload(native_health, set(context["source_authorization"]["repositories"]))
        _public_payload(native, set(context["source_authorization"]["repositories"]))
    return snapshot


def query_organization_snapshot(snapshot, view):
    """Reuse existing view data after checking this envelope's scope correspondence."""
    try:
        require(view in intelligence.VIEW_NAMES)
        validate_organization_snapshot(snapshot)
        identity = snapshot["snapshot_id"]
        fleet = snapshot["intelligence"]["native_fleet"]
        return {"schema_version": VIEW_SCHEMA, "subject": snapshot["context"]["consumer"]["id"],
            "context": deepcopy(snapshot["context"]), "snapshot_id": identity, "view": view,
            "state": snapshot["intelligence"]["state"],
            "data": intelligence.extract_view(fleet, view)["data"] if fleet else None}
    except OrganizationError:
        raise
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, RecursionError):
        raise OrganizationError("ORG-INCOMPATIBLE") from None


def write_snapshot(path, value):
    """Protected exclusive local artifact; no stdout, overwrite or symlink path."""
    raw = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n"
    fd = None
    parent = None
    created = False
    try:
        parent, name = _parent_fd(path)
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        created = True
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except (OSError, ValueError):
        if fd is not None:
            os.close(fd)
        if created and parent is not None:
            os.unlink(name, dir_fd=parent)
        raise OrganizationError("ORG-OUTPUT") from None
    finally:
        if parent is not None:
            os.close(parent)
