"""Progress through the public Repository Intelligence build and query path."""

import tempfile
import unittest
from contextlib import redirect_stderr
from copy import deepcopy
from io import StringIO
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from observatory.cli import main
from observatory.intelligence import (
    ContractError,
    build_fleet_snapshot,
    build_repository_snapshot,
    extract_view,
    json_text,
    load_json,
)
from observatory.progress import KEY, award_key, rules

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures/progress"
BASE = load_json(FIXTURES / "foundation.input.json")
SCHEMA = load_json(ROOT / "schemas/repository-progress.v1.schema.json")
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def view(data):
    snapshot = build_repository_snapshot(data)
    result = extract_view(snapshot, "progress")
    VALIDATOR.validate(result)
    return result


def entity(d, kind="issue"):
    return next(i for i in d["entities"] if i["kind"] == kind)


def add_issue(d, number, state="closed", disposition="completed", children=None):
    identity = f"I{number}"
    row = deepcopy(entity(d))
    row.update(id=f"ri:egohygiene/relay:issue:{number}", key=str(number))
    row["state"]["value"] = state
    row["extensions"][KEY].update(
        forge_id=identity, disposition=disposition, children=children or []
    )
    d["entities"].append(row)
    if disposition == "completed":
        event = deepcopy(d["events"][0])
        event.update(id=f"event:close-{number}", subject=row["id"])
        event["extensions"][KEY]["forge_id"] = identity
        d["events"].append(event)
    return row


def reopen(d):
    entity(d)["state"]["value"] = "open"
    entity(d)["extensions"][KEY]["disposition"] = "open"
    event = deepcopy(d["events"][0])
    event.update(
        type="issue.reopened",
        id="event:reopen",
        occurred_at="2026-08-10T12:00:00Z",
        extensions={},
    )
    d["events"].append(event)


def ledger():
    scope = view(BASE)["data"]["scope"]
    return dict(
        id="award1",
        key=award_key(scope, rules()[3]),
        revision="c" * 40,
        action="earn",
        previous=None,
        reviewer="review-11",
        visibility="public",
        observed_at="2026-08-08T00:00:00Z",
        unlocked_at=None,
        source_event_ids=["event:issue-closed"],
        evidence=["https://github.com/egohygiene/relay/issues/27"],
    )


def awards(data):
    return {a["id"]: a for a in view(data)["data"]["achievements"]}


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.d = deepcopy(BASE)
        self.meta = self.d["extensions"][KEY]

    def test_cli_and_relay_golden(self):
        Draft202012Validator.check_schema(SCHEMA)
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "snapshot.json"
            output = Path(folder) / "view.json"
            snapshot.write_text(json_text(build_repository_snapshot(BASE)))
            self.assertEqual(
                0,
                main(
                    [
                        "query",
                        "--view",
                        "progress",
                        "--snapshot",
                        str(snapshot),
                        "--output",
                        str(output),
                    ]
                ),
            )
            self.assertEqual(
                (FIXTURES / "foundation.view.json").read_bytes(), output.read_bytes()
            )
        data = view(BASE)["data"]
        self.assertEqual(data["next_goals"], ["ten-deliveries"])
        self.assertEqual(75, data["collection"]["percent"])
        self.assertEqual(100, data["campaigns"][0]["meter"]["percent"])
        first = awards(BASE)["first-win"]
        self.assertIsNone(first["unlocked_at"])
        self.assertEqual(BASE["observed_at"], first["first_observed_at"])
        self.assertEqual(["event:issue-closed"], first["source_ids"])

    def test_threshold_idempotency_and_order(self):
        for n in range(1, 10):
            add_issue(self.d, n)
        extra = deepcopy(self.d["events"][0])
        extra.update(id="event:close-again", occurred_at="2026-08-09T01:00:00Z")
        self.d["events"].append(extra)
        result = view(self.d)
        self.assertEqual(
            (10, "earned"),
            tuple(awards(self.d)["ten-deliveries"][k] for k in ("current", "state")),
        )
        self.assertEqual([], result["data"]["next_goals"])
        for items in ("entities", "sources", "events"):
            self.d[items].reverse()
        self.assertEqual(result, view(self.d))

    def test_open_parent_blocks_clean_slate_but_adds_no_leaf(self):
        add_issue(self.d, 5, "open", "open", ["I27"])
        add_issue(self.d, 6, children=["I27"])
        for n, disposition in enumerate(
            ("cancelled", "duplicate", "not_planned", "transferred"), 7
        ):
            add_issue(self.d, n, disposition=disposition)
        add_issue(self.d, 20, "open", "open")["kind"] = "pull_request"
        add_issue(self.d, 21, "open", "open")["repository"] = "other/repo"
        self.d["collection_coverage"]["pull_requests"] = deepcopy(
            self.d["collection_coverage"]["issues"]
        )
        backlog = view(self.d)["data"]["backlog"]
        self.assertEqual(
            {"total": 1, "completed": 1, "open": 1, "percent": 100}, backlog
        )
        self.assertEqual("locked", awards(self.d)["clean-slate"]["state"])
        self.assertEqual(1, awards(self.d)["ten-deliveries"]["current"])

    def test_reopen_new_work_correction_then_revocation(self):
        event = ledger()
        self.meta["ledger"] = [event, deepcopy(event)]
        reopen(self.d)
        add_issue(self.d, 44, "open", "open")
        data = view(self.d)["data"]
        self.assertEqual(2, data["backlog"]["open"])
        self.assertEqual(0, data["backlog"]["completed"])
        self.assertEqual(1, data["campaigns"][0]["meter"]["total"])
        self.assertEqual(0, data["campaigns"][0]["meter"]["completed"])
        self.assertEqual("earned", awards(self.d)["clean-slate"]["state"])
        self.assertEqual(["award1"], awards(self.d)["clean-slate"]["ledger_ids"])
        correction = dict(
            event,
            id="fix1",
            action="correct",
            previous="award1",
            reason="verified-time",
            observed_at="2026-08-09T00:00:00Z",
            unlocked_at="2026-08-07T10:11:00Z",
        )
        self.meta["ledger"].append(correction)
        claim = awards(self.d)["clean-slate"]
        self.assertEqual(event["observed_at"], claim["first_observed_at"])
        self.assertEqual(correction["unlocked_at"], claim["unlocked_at"])
        self.meta["ledger"].append(
            dict(
                correction,
                id="withdraw",
                previous="fix1",
                action="revoke",
                reason="miscoded",
            )
        )
        self.assertEqual("unavailable", awards(self.d)["clean-slate"]["state"])
        self.assertEqual("earned", awards(self.d)["first-win"]["state"])

    def test_quarantine_conflicts_forks_bad_proof_and_scope(self):
        event = ledger()
        fix = dict(
            event,
            id="fix",
            action="correct",
            previous=event["id"],
            reason="new-evidence",
        )
        for chain in (
            [event, dict(event, reviewer="other")],
            [fix],
            [event, fix, dict(fix, id="fork")],
            [dict(event, key=dict(event["key"], repository_id="R999"))],
            [dict(event, key=dict(event["key"], target=True))],
            [dict(event, evidence=["https://github.com/other/private/issues/1"])],
            [dict(event, source_event_ids=[])],
            [dict(event, observed_at="2030-01-01T00:00:00Z")],
            [event, dict(fix, unlocked_at="2026-08-09T10:00:00Z")],
        ):
            self.meta["ledger"] = chain
            with self.assertRaises(ContractError):
                view(self.d)

    def test_incomplete_inventory_never_earns(self):
        for collection, reason, freshness in (
            ("partial", "filtered", "current"),
            ("partial", "truncated", "current"),
            ("observed", "complete", "stale"),
        ):
            self.d["collection_coverage"]["issues"].update(
                collection=collection, reason=reason, freshness=freshness
            )
            data = view(self.d)["data"]
            self.assertIsNone(data["backlog"])
            self.assertIsNone(data["campaigns"][0]["meter"])
            self.assertEqual("unavailable", awards(self.d)["clean-slate"]["state"])
            self.assertEqual("earned", awards(self.d)["milestone-hunter"]["state"])
        self.meta["ledger"] = [ledger()]
        self.assertEqual("earned", awards(self.d)["clean-slate"]["state"])
        self.assertIsNone(awards(self.d)["clean-slate"]["current"])

    def test_empty_and_denied_differ(self):
        self.d["entities"].remove(entity(self.d))
        self.d["events"] = []
        domains = self.d["collection_coverage"]
        for name in ("issues", "history"):
            domains[name]["collection"] = "observed_empty"
        data = view(self.d)["data"]
        self.assertEqual(0, data["backlog"]["open"])
        self.assertIsNone(data["backlog"]["percent"])
        self.assertEqual("unavailable", awards(self.d)["clean-slate"]["state"])
        domains["issues"].update(
            collection="unavailable",
            reason="access_denied",
            freshness="unknown",
            observed_at=None,
        )
        self.assertIsNone(view(self.d)["data"]["backlog"])

    def test_milestone_and_lineage_uncertainty(self):
        entity(self.d, "roadmap_step")["state"]["value"] = "active"
        self.assertEqual("locked", awards(self.d)["milestone-hunter"]["state"])
        entity(self.d, "roadmap_step")["state"]["assertion"] = "inferred"
        self.assertEqual("unavailable", awards(self.d)["milestone-hunter"]["state"])
        for children in (["I27"], ["missing"]):
            entity(self.d)["extensions"][KEY]["children"] = children
            self.assertIsNone(view(self.d)["data"]["backlog"])
        entity(self.d)["extensions"][KEY].pop("children")
        self.assertIsNone(view(self.d)["data"]["backlog"])

    def test_private_or_unbound_inputs_never_render(self):
        for subject in (
            self.d,
            entity(self.d),
            self.d["sources"][0],
            self.d["events"][0],
            self.meta,
        ):
            subject["visibility"] = "private"
            with self.assertRaises(ContractError):
                view(self.d)
            subject["visibility"] = "public"
        self.meta["ledger"] = [
            dict(ledger(), visibility="private", id="private-sentinel")
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.json"
            path.write_text(json_text(build_repository_snapshot(self.d)))
            with redirect_stderr(StringIO()) as err:
                self.assertEqual(
                    2, main(["query", "--snapshot", str(path), "--view", "progress"])
                )
            self.assertNotIn("sentinel", err.getvalue())

    def test_legacy_coverage_and_no_implicit_fleet_view(self):
        self.d["contract_version"] = "1.0.0-alpha.1"
        del self.d["collection_coverage"]
        self.assertEqual("unavailable", view(self.d)["availability"])
        self.assertIsNone(
            view(
                load_json(ROOT / "fixtures/repository-intelligence/coverage/full.json")
            )["data"]
        )
        with self.assertRaises(ContractError):
            extract_view(
                build_fleet_snapshot([build_repository_snapshot(BASE)]), "progress"
            )

    def test_changed_campaign_or_catalog_needs_review(self):
        self.meta["campaigns"]["foundation"]["members"].append("I999")
        with self.assertRaises(ContractError):
            view(self.d)
        self.meta["campaigns"] = {}
        self.meta["catalog_sha256"] = "a" * 64
        with self.assertRaises(ContractError):
            view(self.d)

    def test_closure_and_transfer_proof(self):
        self.d["events"][0]["extensions"][KEY]["reason"] = "not_planned"
        self.assertIsNone(view(self.d)["data"]["backlog"])
        entity(self.d)["extensions"][KEY]["disposition"] = "transferred"
        data = view(self.d)["data"]
        self.assertEqual(0, data["backlog"]["total"])
        self.assertEqual(0, data["campaigns"][0]["meter"]["completed"])
        self.assertEqual("locked", awards(self.d)["first-win"]["state"])

    def test_truncated_history_or_redacted_inventory_is_not_clear(self):
        self.d["collection_coverage"]["history"].update(
            collection="partial", reason="truncated"
        )
        self.assertIsNone(view(self.d)["data"]["backlog"])
        self.assertIsNone(view(self.d)["data"]["collection"]["percent"])
        self.d["redactions"] = [{"field": "issues", "reason": "withheld", "count": 1}]
        self.assertIsNone(view(self.d)["data"])

    def test_milestone_requires_its_recorded_checks(self):
        entity(self.d, "roadmap_step")["attributes"]["exit_criteria"][0]["complete"] = (
            False
        )
        self.assertEqual("unavailable", awards(self.d)["milestone-hunter"]["state"])
