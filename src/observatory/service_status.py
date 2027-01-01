"""Offline service evidence. Filter disclosure before validating or aggregating."""

from __future__ import annotations

import re
from datetime import timedelta

from .intelligence import ContractError, _observation_time, digest, repository_slug

INPUT = "egohygiene.observatory.service-input/v1-draft"
SOURCE = "egohygiene.observatory.service-evidence/v1-draft"
MODEL = "egohygiene.observatory.service-status/v1-draft"
GENERATOR = "observatory-status/0.1.0"
STATES = (
    "healthy",
    "degraded",
    "partial_outage",
    "major_outage",
    "maintenance",
    "unknown",
)
MONITORING = ("monitored", "unmonitored", "unsupported", "not_applicable")
AVAILABILITY = ("available", "unavailable", "unreachable", "unsupported", "redacted")
PUBLIC = ("public",)
LOCAL = ("public", "private")
LABEL = r"[a-z0-9][a-z0-9-]{0,62}"
VERSION = r"[a-z0-9][a-z0-9.-]{0,48}/[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9.-]+)?"


def check(condition):
    if not condition:
        raise ContractError("malformed service evidence")


def match(value, pattern=LABEL):
    check(isinstance(value, str) and re.fullmatch(pattern, value, re.ASCII))
    return value


def choice(value, options):
    check(value in options)
    return value


def stamp(value):
    return _observation_time(value, "status timestamp")


def link(origin, path):
    """Restrict drill-down links to the admitted site, without queries or credentials."""
    check(isinstance(path, str) and path.startswith("/") and "//" not in path)
    parts = path.strip("/").split("/") if path != "/" else []
    check(len(parts) <= 12)
    for part in parts:
        match(part, r"[a-zA-Z0-9_-][a-zA-Z0-9._-]{0,99}")
    return origin + path


def visible(rows, allowed):
    check(isinstance(rows, list))
    return [
        row
        for row in rows
        if isinstance(row, dict) and row.get("visibility") in allowed
    ]


def grouped(rows, allowed, identifier):
    """Quarantine visible malformed/ambiguous identities without choosing a winner."""
    admitted = {}
    incomplete = False
    for row in visible(rows, allowed):
        try:
            key = identifier(row)
        except (KeyError, ValueError, TypeError):
            incomplete = True
            continue
        if key in admitted:
            incomplete = True
            admitted[key] = None
        else:
            admitted[key] = row
    return sorted((k, v) for k, v in admitted.items() if v is not None), incomplete


def observation(row, origin, verified):
    check(isinstance(row, dict) and stamp(row.get("observed_at")) <= verified)
    return {
        "id": match(row.get("id")),
        "visibility": row["visibility"],
        "state": choice(row.get("state"), STATES),
        "observed_at": row["observed_at"],
        "authority": choice(row.get("authority"), ("provider", "check", "human")),
        "revision": match(row.get("revision"), r"[0-9a-f]{40}"),
        "url": link(origin, row.get("path")),
    }


def incident(row, origin, verified, allowed):
    kind = choice(row.get("kind"), ("incident", "maintenance"))
    maintenance = kind == "maintenance"
    states = (
        ("scheduled", "in_progress", "completed", "cancelled")
        if maintenance
        else ("investigating", "identified", "monitoring", "resolved")
    )
    start, end = row.get("starts_at"), row.get("ends_at")
    if maintenance:
        check(stamp(start) < stamp(end))
    else:
        check(start is None and end is None)
    changes = row.get("updates")
    check(isinstance(changes, list) and changes)
    changes = visible(changes, allowed)
    if not changes:
        return None
    history = []
    seen = set()
    for change in changes:
        check(isinstance(change, dict))
        ident = match(change.get("id"))
        check(ident not in seen)
        seen.add(ident)
        when = stamp(change.get("at"))
        check(when <= verified)
        history.append(
            {
                "id": ident,
                "visibility": change["visibility"],
                "at": change["at"],
                "state": choice(change.get("state"), states),
                "authority": choice(change.get("authority"), ("human", "provider")),
                "url": link(origin, change.get("path")),
            }
        )
    history.sort(key=lambda r: stamp(r["at"]))
    terminal = ("resolved", "completed", "cancelled")
    for before, after in zip(history, history[1:]):
        check(
            stamp(before["at"]) < stamp(after["at"]) and before["state"] not in terminal
        )
        if maintenance:
            check(after["state"] != "scheduled" or before["state"] == "scheduled")
    last = history[-1]
    return {
        "id": row["id"],
        "kind": kind,
        "visibility": row["visibility"],
        "impact": choice(
            row.get("impact"), ("none", "minor", "major", "critical", "unknown")
        ),
        "opened_at": history[0]["at"],
        "updated_at": last["at"],
        "starts_at": start,
        "ends_at": end,
        "state": last["state"],
        "resolved_at": last["at"] if last["state"] in terminal else None,
        "updates": history,
    }


def empty_component(identity, visibility):
    return {
        "id": identity,
        "visibility": visibility,
        "name": None,
        "owner": None,
        "monitoring": "unknown",
        "availability": "malformed",
        "freshness": "unknown",
        "current": "unknown",
        "last_known": None,
        "observations": [],
        "incidents": [],
        "incident_coverage": "unknown",
        "provenance": None,
    }


def component(row, origin, as_of, revision, allowed):
    result = empty_component(row["id"], row["visibility"])
    result.update(
        name=match(row.get("name"), r"[A-Za-z0-9][A-Za-z0-9 ()._-]{0,63}"),
        owner=match(row.get("owner")),
        monitoring=choice(row.get("monitoring"), MONITORING),
    )
    evidence = row.get("evidence")
    if evidence is None or (
        isinstance(evidence, dict) and evidence.get("visibility") not in allowed
    ):
        result["availability"] = "unavailable"
        return result
    check(isinstance(evidence, dict))
    if evidence.get("schema") != SOURCE:
        result["availability"] = "incompatible"
        return result
    availability = choice(evidence.get("availability"), AVAILABILITY)
    result["availability"] = availability
    if availability == "redacted":
        return result
    generated = stamp(evidence.get("generated_at"))
    verified = stamp(evidence.get("verified_at"))
    check(verified <= generated <= as_of)
    ttl = evidence.get("stale_after_seconds")
    check(type(ttl) is int and 0 < ttl <= 31_536_000)
    result["provenance"] = {
        "contract": SOURCE,
        "visibility": evidence["visibility"],
        "collector": match(evidence.get("collector"), VERSION),
        "adapter": match(evidence.get("adapter"), VERSION),
        "generated_at": evidence["generated_at"],
        "verified_at": evidence["verified_at"],
        "stale_after_seconds": ttl,
        "url": link(origin, evidence.get("path")),
    }
    records = [
        observation(r, origin, verified)
        for r in visible(evidence.get("observations"), allowed)
    ]
    records.sort(key=lambda r: stamp(r["observed_at"]))
    check(
        len({r["id"] for r in records})
        == len(records)
        == len({stamp(r["observed_at"]) for r in records})
    )
    result["observations"] = records
    if records:
        last = records[-1]
        result["last_known"] = last["state"]
        age = as_of - stamp(last["observed_at"])
        fresh = age < timedelta(seconds=ttl) and last["revision"] == revision
        result["freshness"] = "current" if fresh else "stale"
        if (
            availability == "available"
            and fresh
            and result["monitoring"] == "monitored"
        ):
            result["current"] = last["state"]
    # Incidents have independent evidence. A monitor failure cannot close an incident.
    cases, incomplete = grouped(
        evidence.get("incidents"), allowed, lambda x: match(x.get("id"))
    )
    for _, case in cases:
        try:
            item = incident(case, origin, verified, allowed)
            if item is not None:
                result["incidents"].append(item)
        except (ValueError, TypeError):
            incomplete = True
    result["incident_coverage"] = (
        "partial"
        if incomplete
        else choice(
            evidence.get("incident_coverage"), ("observed", "partial", "unavailable")
        )
    )
    return result


def repository(row, origin, as_of, allowed):
    result = {
        "repository": row["repository"],
        "visibility": row["visibility"],
        "revision": None,
        "surface": None,
        "url": None,
        "availability": "malformed",
        "components": [],
    }
    try:
        result.update(
            revision=match(row.get("revision"), r"[a-f0-9]{40}"),
            surface=match(row.get("surface")),
            url=link(origin, row.get("path")),
        )
        if row.get("schema") != SOURCE:
            result["availability"] = "incompatible"
            return result
        if row.get("components") is None:
            result["availability"] = "unavailable"
            return result
        components, incomplete = grouped(
            row["components"], allowed, lambda x: match(x.get("id"))
        )
    except (TypeError, ValueError):
        return result
    for key, declaration in components:
        try:
            item = component(declaration, origin, as_of, result["revision"], allowed)
        except (TypeError, ValueError):
            item = empty_component(key, declaration["visibility"])
        if (
            item["availability"] != "available"
            or item["incident_coverage"] != "observed"
        ):
            incomplete = True
        result["components"].append(item)
    result["availability"] = "partial" if incomplete else "available"
    return result


def _summary(repositories, when):
    attention, active, planned, resolved = [], [], [], []
    for repo in repositories:
        for item in repo["components"]:
            ref = {"repository": repo["repository"], "component": item["id"]}
            if item["current"] != "healthy" or item["incident_coverage"] != "observed":
                attention.append(ref)
            for case in item["incidents"]:
                event = {**ref, "id": case["id"], "updated_at": case["updated_at"]}
                if case["resolved_at"] is None:
                    (planned if case["kind"] == "maintenance" else active).append(event)
                elif case["state"] == "resolved" and when - stamp(
                    case["resolved_at"]
                ) <= timedelta(days=30):
                    resolved.append(event)
    resolved.sort(key=lambda x: stamp(x["updated_at"]), reverse=True)
    return {
        "attention": attention,
        "active_incidents": active,
        "maintenance": planned,
        "recently_resolved": resolved,
    }


def _snapshot(base, scope, repositories, partial):
    value = {
        **base,
        "scope": scope,
        "repositories": repositories,
        "partial": partial
        or any(repo["availability"] != "available" for repo in repositories),
        "summary": _summary(repositories, stamp(base["as_of"])),
    }
    # Never hash the unfiltered input. Even a digest can reveal a private change.
    return {**value, "snapshot_id": digest(value)}


def build(data, *, local=False):
    """Return a fleet snapshot and one independently queryable file per repository."""
    check(
        type(local) is bool and isinstance(data, dict) and data.get("schema") == INPUT
    )
    allowed = LOCAL if local else PUBLIC
    org = match(data.get("organization"))
    origin = match(
        data.get("origin"), r"https://(?:[a-z0-9][a-z0-9-]{0,62}\.){1,10}[a-z]{2,63}"
    )
    check(
        not origin.endswith((".internal", ".local", ".localhost", ".lan", ".private"))
    )
    when = stamp(data.get("as_of"))

    def identity(row):
        name = row["repository"]
        check(isinstance(name, str) and name.startswith(org + "/"))
        repository_slug(name)
        return name

    admitted, incomplete = grouped(data.get("repositories"), allowed, identity)
    rows = [repository(row, origin, when, allowed) for _, row in admitted]
    base = {
        "schema": MODEL,
        "generator": GENERATOR,
        "input_contract": INPUT,
        "organization": org,
        "origin": origin,
        "audience": "private-local" if local else "public",
        "as_of": data["as_of"],
    }
    return _snapshot(base, "fleet", rows, incomplete), {
        repository_slug(row["repository"]): _snapshot(base, "repository", [row], False)
        for row in rows
    }


def _index(fleet):
    return {
        (repo["repository"], repo["surface"], c["id"]): c
        for repo in fleet["repositories"]
        for c in repo["components"]
    }


def _rewritten(previous, current):
    """A retained identity may disappear, but its recorded facts may not change."""
    by_id = {entry["id"]: entry for entry in previous}
    return any(row["id"] in by_id and row != by_id[row["id"]] for row in current)


def compare(before, after, *, local=False):
    """Rebuild both selections and report only identities still authorized."""
    first, _ = build(before, local=local)
    last, _ = build(after, local=local)
    check(
        first["organization"] == last["organization"]
        and stamp(first["as_of"]) <= stamp(last["as_of"])
    )
    previous = _index(first)
    changes = []
    fields = ("current", "availability", "freshness", "monitoring", "incident_coverage")
    for key, current in _index(last).items():
        if current["availability"] == "redacted":
            continue
        prior = previous.get(key, {})
        conflict = _rewritten(prior.get("observations", []), current["observations"])
        delta = {
            k: {"before": prior.get(k), "after": current[k]}
            for k in fields
            if prior.get(k) != current[k]
        }
        cases = {i["id"]: i for i in prior.get("incidents", [])}
        transitions = []
        for case in current["incidents"]:
            old = cases.get(case["id"])
            state = old["state"] if old else None
            if old and (
                old["kind"] != case["kind"]
                or _rewritten(old["updates"], case["updates"])
                or stamp(case["updated_at"]) < stamp(old["updated_at"])
                or (old["resolved_at"] and old["state"] != case["state"])
            ):
                conflict = True
                continue
            if state != case["state"]:
                transitions.append(
                    {
                        "id": case["id"],
                        "before": state,
                        "after": case["state"],
                        "evidence": case["updates"][-1]["url"],
                    }
                )
        if delta or transitions or conflict:
            changes.append(
                {
                    "repository": key[0],
                    "surface": key[1],
                    "component": key[2],
                    "history_conflict": conflict,
                    "fields": {} if conflict else delta,
                    "incidents": transitions,
                }
            )
    return {
        "schema": "egohygiene.observatory.service-changes/v1-draft",
        "organization": last["organization"],
        "audience": last["audience"],
        "before": first["as_of"],
        "after": last["as_of"],
        "snapshot_id": last["snapshot_id"],
        "changes": changes,
    }
