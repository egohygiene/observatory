"""Opt-in, repository-only Progress query. No clock, provider or ledger writes."""

from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from graphlib import CycleError, TopologicalSorter
from importlib.resources import files

from .intelligence import (
    LEGACY_CONTRACT_VERSION,
    READ_MODEL_SCHEMA,
    ContractError,
    _observation_time,
    _require_snapshot_version,
    digest,
)

KEY = "egohygiene/progress"
SCHEMA = "egohygiene.observatory.repository-progress/v1"
VERSION = "1.0.0-alpha.1"
CATALOG = "8626f022e4ebcc24f338ef255675d5aa8cb5916714b5d4494e1d2fc3aa040a56"
REVISION = "ae804ceae733d8db58889ccdc7656e9f54308016"


def require(ok, field):
    if not ok:
        raise ContractError(f"invalid progress {field}")


def token(value):
    require(
        isinstance(value, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value),
        "identifier",
    )
    return value


def tokens(values, *, empty=False):
    require(isinstance(values, list) and (empty or values), "references")
    result = {token(value) for value in values}
    require(len(values) == len(result), "duplicate reference")
    return result


def stamp(value):
    return _observation_time(value, "progress time")


def rules():
    raw = (
        files("observatory")
        .joinpath("data/hygiene.progress-catalog.v1.json")
        .read_bytes()
    )
    require(hashlib.sha256(raw).hexdigest() == CATALOG, "catalog pin")
    return json.loads(raw)["rules"]


def meter(done, total):
    return {
        "completed": done,
        "total": total,
        "percent": round(100 * done / total, 2) if total else None,
    }


def covered(entry):
    return (
        entry["collection"] in ("observed", "observed_empty")
        and entry["reason"] == "complete"
        and entry["freshness"] == "current"
    )


def confirmed(record, sources, when):
    """A current domain claim cannot rehabilitate an inferred or stale fact."""
    if record["visibility"] != "public":
        raise ContractError("progress requires public evidence")
    refs = [sources[key] for key in record["provenance"]]
    require(all(s["visibility"] == "public" for s in refs), "source visibility")
    return (
        record["freshness"] == "current"
        and record.get("state", record)["assertion"] == "authoritative"
        and all(
            s["freshness"] == "current"
            and s["assertion"] == "authoritative"
            and stamp(s["observed_at"]) <= when
            for s in refs
        )
    )


def inventory(rows, graph, sources, coverage, history):
    """Resolve current leaf totals separately from distinct completed closures."""
    if not covered(coverage):
        return None
    if rows and not covered(history):
        return None
    when = stamp(coverage["observed_at"])
    identities, children, excluded = {}, {}, set()
    for row in rows:
        meta = row.get("extensions", {}).get(KEY)
        if not confirmed(row, sources, when) or not isinstance(meta, dict):
            return None
        fid = token(meta.get("forge_id"))
        require(fid not in identities, "ambiguous forge identity")
        identities[fid] = row
        if "children" not in meta:
            return None
        children[fid] = tokens(meta["children"], empty=True)
        disposition = meta.get("disposition")
        state = row["state"]["value"]
        if disposition in ("duplicate", "cancelled", "not_planned", "transferred"):
            require(state == "closed" or disposition == "transferred", "open exclusion")
            excluded.add(fid)
        elif (state, disposition) not in (("open", "open"), ("closed", "completed")):
            return None
    if any(not ids.issubset(identities) for ids in children.values()):
        return None
    try:
        tuple(TopologicalSorter(children).static_order())
    except CycleError:
        return None

    leaves = {fid for fid in identities if not children[fid]} - excluded
    active = {fid for fid, row in identities.items() if row["state"]["value"] == "open"}
    completed = leaves - active
    by_subject = {identities[fid]["id"]: fid for fid in leaves}
    latest, lifetime = {}, {}
    relevant = [
        e
        for e in graph["events"]
        if e["subject"] in by_subject
        and e["type"] in ("issue.closed", "issue.reopened")
    ]
    for event in sorted(relevant, key=lambda e: (stamp(e["occurred_at"]), e["id"])):
        fid = by_subject[event["subject"]]
        if not confirmed(event, sources, when) or not (
            stamp(event["occurred_at"])
            <= stamp(event["recorded_at"])
            <= min(when, stamp(history["observed_at"]))
        ):
            return None
        delivered = False
        if event["type"] == "issue.closed":
            meta = event.get("extensions", {}).get(KEY)
            if not isinstance(meta, dict) or meta.get("forge_id") != fid:
                return None
            if meta.get("reason") == "completed":
                delivered = True
                lifetime.setdefault(fid, token(event["id"]))
        latest[fid] = delivered
    if {fid for fid in leaves if latest.get(fid)} != completed:
        return None
    return {
        "open": len(active),
        "completed": completed,
        "leaves": leaves,
        "lifetime": lifetime,
    }


def milestones(groups, steps, sources, coverage):
    if not covered(coverage) or not groups:
        return None
    passed = []
    for name, ids in sorted(groups.items()):
        token(name)
        require(
            isinstance(ids, list)
            and ids
            and all(isinstance(i, str) for i in ids)
            and len(ids) == len(set(ids)),
            "milestone steps",
        )
        required = [steps.get(i) for i in ids]
        if not all(
            step and confirmed(step, sources, stamp(coverage["observed_at"]))
            for step in required
        ):
            return None
        if all(step["state"]["value"] == "complete" for step in required):
            if any(
                criterion.get("complete") is not True
                for step in required
                for criterion in step["attributes"].get("exit_criteria", [])
            ):
                return None
            passed.append(name)
    return passed


def campaigns(groups, counts):
    results = []
    for name, group in sorted(groups.items()):
        require(isinstance(group, dict), "campaign")
        members = tokens(group.get("members"))
        version = token(group.get("version"))
        pin = digest(
            {"id": token(name), "version": version, "members": sorted(members)}
        )
        require(group.get("pin") == pin, "campaign pin")
        item = {
            "id": name,
            "version": version,
            "pin": pin,
            "total": len(members),
            "meter": None,
        }
        if counts is not None:
            item["meter"] = meter(len(counts["completed"] & members), len(members))
        results.append(item)
    return results


def award_key(scope, rule):
    return {
        **scope,
        "rule_id": rule["id"],
        "rule_version": rule["version"],
        "target": rule["target"],
        "catalog_sha256": CATALOG,
    }


def replay(events, scope, catalog, as_of):
    """Consume a reviewed public ledger in append order. Never sort amendments."""
    require(isinstance(events, list), "ledger")
    seen, chains = {}, {}
    prior_time = None
    for item in events:
        require(
            isinstance(item, dict) and item.get("visibility") == "public",
            "ledger visibility",
        )
        key = item.get("key")
        require(isinstance(key, dict), "award key")
        name = token(key.get("rule_id"))
        require(
            name in catalog
            and type(key.get("target")) is int
            and key == award_key(scope, catalog[name]),
            "award binding",
        )
        identifier = token(item.get("id"))
        if identifier in seen:
            require(seen[identifier] == item, "conflicting event")
            continue
        seen[identifier] = item
        when = stamp(item.get("observed_at"))
        require(
            (prior_time is None or prior_time <= when) and when <= as_of, "ledger order"
        )
        prior_time = when
        require(
            isinstance(item.get("revision"), str)
            and re.fullmatch("[0-9a-f]{40}", item["revision"]),
            "ledger revision",
        )
        token(item.get("reviewer"))
        tokens(item.get("source_event_ids"))
        require(
            isinstance(item.get("evidence"), list)
            and item["evidence"]
            and all(
                isinstance(url, str)
                and re.fullmatch(
                    r"https://github\.com/"
                    + re.escape(scope["repository"])
                    + r"/(?:issues/[1-9][0-9]*|commit/[0-9a-f]{40})",
                    url,
                )
                for url in item["evidence"]
            ),
            "public ledger evidence",
        )
        chain = chains.setdefault(name, [])
        action = item.get("action")
        if not chain:
            require(action == "earn" and item.get("previous") is None, "first award")
        else:
            require(
                item.get("previous") == chain[-1]["id"]
                and chain[-1]["action"] != "revoke"
                and action in ("correct", "revoke"),
                "award predecessor",
            )
            token(item.get("reason"))
        if item.get("unlocked_at") is not None:
            require(
                stamp(item["unlocked_at"])
                <= stamp(chain[0]["observed_at"] if chain else item["observed_at"]),
                "unlock date",
            )
        chain.append(item)
    return chains


def _achievement(rule, current, refs, chain):
    last = chain[-1] if chain else None
    if last:
        status = "earned" if last["action"] != "revoke" else "unavailable"
    elif current is None:
        status = "unavailable"
    elif current >= rule["target"]:
        status = "earned"
    else:
        status = "in_progress" if current else "locked"
    return {
        **rule,
        "state": status,
        "current": current,
        "basis": last["action"] if last else "snapshot",
        "first_observed_at": chain[0]["observed_at"] if chain else None,
        "unlocked_at": last.get("unlocked_at") if last and status == "earned" else None,
        "source_ids": sorted(last["source_event_ids"] if last else refs),
        "evidence": sorted(last["evidence"]) if last else [],
        "ledger_ids": [e["id"] for e in chain],
    }


def _query(snapshot):
    require(
        snapshot.get("schema") == READ_MODEL_SCHEMA
        and snapshot.get("visibility") == "public",
        "repository visibility or kind",
    )
    _require_snapshot_version(snapshot)
    graph = snapshot["graph"]
    repo = snapshot["repository"]["repository"]
    as_of = stamp(snapshot["observed_at"])
    revision = snapshot["represented_commit"]
    require(
        re.fullmatch("[0-9a-f]{40}", revision)
        and snapshot["snapshot_id"] == f"{repo}@{revision}",
        "snapshot binding",
    )
    domains = snapshot["coverage"]["domains"]
    result = {
        "schema": SCHEMA,
        "version": VERSION,
        "view": "progress",
        "repository": repo,
        "represented_commit": revision,
        "observed_at": snapshot["observed_at"],
        "catalog_revision": REVISION,
        "catalog_sha256": CATALOG,
        "coverage": {k: deepcopy(domains[k]) for k in ("issues", "roadmap", "history")},
        "availability": "unavailable",
        "data": None,
    }
    meta = graph["extensions"].get(KEY)
    if (
        snapshot["upstream"]["contract_version"] == LEGACY_CONTRACT_VERSION
        or meta is None
    ):
        return result
    require(
        isinstance(meta, dict)
        and meta.get("version") == VERSION
        and meta.get("catalog_sha256") == CATALOG
        and meta.get("visibility") == "public",
        "extension",
    )
    roots = [r for r in graph["entities"] if r["repository"] == repo]
    root = next(r for r in roots if r["kind"] == "repository")
    # Do not use a foreign anchor or treat undisclosed inventory as empty.
    if any(r.get("field") != "events.actor" for r in graph["redactions"]):
        return result
    sources = {s["id"]: s for s in graph["sources"] if s["repository"] == repo}
    if not confirmed(root, sources, as_of):
        return result
    scope = {
        "repository": repo,
        "repository_id": token(meta.get("repository_id")),
        "scope_id": "repository",
        "scope_version": token(meta.get("scope_version")),
    }
    catalog = {rule["id"]: rule for rule in rules()}
    chains = replay(meta["ledger"], scope, catalog, as_of)
    issues = [r for r in roots if r["kind"] == "issue"]
    steps = {r["id"]: r for r in roots if r["kind"] == "roadmap_step"}
    counts = inventory(issues, graph, sources, domains["issues"], domains["history"])
    milestones_by_name, groups = meta["milestones"], meta["campaigns"]
    require(isinstance(milestones_by_name, dict) and isinstance(groups, dict), "scopes")
    passed = milestones(milestones_by_name, steps, sources, domains["roadmap"])
    backlog = None
    measures = {}
    if counts is not None:
        delivered = counts["lifetime"]
        backlog = {
            **meter(len(counts["completed"]), len(counts["leaves"])),
            "open": counts["open"],
        }
        if domains["issues"]["collection"] == "observed":
            measures["eligible-issues"] = (len(delivered), delivered.values())
            cleared = bool(delivered) and not counts["open"]
            measures["cleared-inventories"] = (int(cleared), delivered.values())
    if passed is not None:
        measures["verified-milestones"] = (
            len(passed),
            {i for m in passed for i in milestones_by_name[m]},
        )

    awards = []
    for name, rule in catalog.items():
        current, refs = measures.get(rule["counter"], (None, []))
        item = _achievement(rule, current, refs, chains.get(name, []))
        if item["state"] == "earned" and not item["first_observed_at"]:
            item["first_observed_at"] = domains[rule["coverage"]]["observed_at"]
        awards.append(item)
    goals = sorted(
        (a for a in awards if a["state"] in ("locked", "in_progress")),
        key=lambda a: (a["target"] - a["current"], a["id"]),
    )
    result["availability"] = (
        "available"
        if all(a["current"] is not None and a["basis"] != "revoke" for a in awards)
        else "partial"
    )
    collection = meter(sum(a["state"] == "earned" for a in awards), len(awards))
    if any(a["state"] == "unavailable" for a in awards):
        collection["percent"] = None
    result["data"] = {
        "scope": scope,
        "backlog": backlog,
        "campaigns": campaigns(groups, counts),
        "collection": collection,
        "achievements": awards,
        "next_goals": [a["id"] for a in goals],
    }
    return result


def progress_view(snapshot):
    """Return only public, projected fields. Do not echo rejected source data."""
    try:
        return _query(snapshot)
    except (AttributeError, KeyError, IndexError, StopIteration, ValueError, TypeError):
        raise ContractError("invalid or non-public progress evidence") from None
