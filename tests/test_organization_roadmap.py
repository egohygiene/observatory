from __future__ import annotations

from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from observatory.intelligence import ContractError, build_repository_snapshot, json_text
from observatory import public_reviews as shared
from observatory.organization_roadmap import (
    NAMESPACE, SCHEMA, VERSION, build_organization_roadmap, compare_organization_roadmaps,
    owner, public_catalog, query_organization_roadmap, validate_organization_roadmap, VIEW_NAMES,
)
from observatory.organization_roadmap_cli import main

FIXTURES = ROOT / "fixtures/organization-roadmap"
AS_OF = "2026-12-10T05:20:00Z"


def encode(value):
    return json_text(value).encode()


def source(content, revision="a" * 40):
    return {"repository": "egohygiene/hygiene", "revision": revision, "path": "organization/roadmap.v1.json",
        "sha256": hashlib.sha256(content).hexdigest(),
        "url": f"https://github.com/egohygiene/hygiene/blob/{revision}/organization/roadmap.v1.json"}


def build(document, snapshots=(), **kwargs):
    content = encode(document)
    return build_organization_roadmap(content, source=source(content), repository_snapshots=snapshots, as_of=AS_OF, **kwargs)


def reseal(value):
    result = deepcopy(value)
    result.pop("digest", None); result.pop("snapshot_id", None)
    result["snapshot_id"] = "egohygiene:organization-roadmap:" + shared.digest(result)
    return shared.seal(result)


class OrganizationRoadmapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.canonical = json.loads((FIXTURES / "canonical.actual.json").read_bytes())
        cls.relay = json.loads((ROOT / "fixtures/repository-intelligence/relay-complete-quest.input.json").read_bytes())
        cls.strategy = deepcopy(cls.canonical)
        cls.strategy["sources"].append({"id": "source:test-relay", "kind": "roadmap",
            "url": "https://github.com/egohygiene/relay/blob/" + "a" * 40 + "/ROADMAP.md",
            "repository": "egohygiene/relay", "revision": "a" * 40, "observed_at": cls.strategy["updated_at"],
            "visibility": "public", "assertion": "authoritative", "freshness": "current"})
        cls.strategy["initiatives"][0]["repository_nodes"] = [{"repository": "egohygiene/relay", "key": "REL-RM-003",
            "visibility": "public", "applicability": "active", "provenance": ["source:test-relay"]}]
        cls.matched = build(cls.strategy, [cls.relay])

    def test_real_canonical_source_preserves_proposal_and_null_human_authority(self):
        value = build(self.canonical)
        self.assertEqual(value["schema"], SCHEMA)
        self.assertEqual(len(value["initiatives"]), 5)
        self.assertEqual(value["strategy"]["document"]["status"], "proposed")
        self.assertIsNone(value["strategy"]["document"]["approval"])
        self.assertTrue(all(item["extensions"][NAMESPACE]["assertion"] == "inferred" for item in value["initiatives"]))
        self.assertTrue(all(item["extensions"][NAMESPACE]["review"] is None for item in value["initiatives"]))
        self.assertEqual(len(value["views"]["human_review"]["unresolved"]), 5)
        self.assertTrue(all(item["resolution"] == "missing_snapshot" for item in value["repository_nodes"]))
        validate_organization_roadmap(value)

    def test_current_public30_profile_is_reused_without_changing_legacy28(self):
        rows, metadata, _native = public_catalog()
        legacy, _allowed = shared.public_catalog()
        self.assertEqual((len(rows), len(legacy)), (30, 28))
        self.assertEqual(metadata["revision"], "eaee94c059e286530e739fe82a9498afd0a4bf00")
        self.assertEqual(metadata["artifact_sha256"], "3d45e21d319328aa4b8b05698481d2e65403bcc585d471fe5d394fcc74566201")

    def test_exact_source_binding_and_indirect_delivery_evidence(self):
        node = next(item for item in self.matched["repository_nodes"] if item["key"] == "REL-RM-003")
        self.assertEqual(node["resolution"], "matched")
        kinds = {entity["kind"] for entity in node["observation"]["evidence"]["entities"]}
        self.assertTrue({"issue", "pull_request", "commit", "check", "release", "deployment", "architecture_decision"} <= kinds)
        self.assertEqual(node["observation"]["step"]["readiness"]["assertion"], "inferred")
        # Legacy inventory completeness remains unavailable even with a known source-bound record.
        descriptor = self.matched["repository_snapshots"][0]
        self.assertEqual(descriptor["collection_coverage"]["roadmap"]["reason"], "legacy_unspecified")
        validate_organization_roadmap(self.matched)

    def test_closed_issue_and_complete_repository_do_not_complete_strategy(self):
        definition = self.matched["initiatives"][0]["extensions"][NAMESPACE]
        self.assertEqual(definition["state"], "proposed")
        self.assertIsNone(definition["review"])
        self.assertIn("ORG-I002", self.matched["views"]["states"]["blocked"])
        self.assertEqual(self.matched["views"]["dependencies"]["execution_eligibility"], "not_assessed")

    def test_contextual_cross_repository_nodes_do_not_supply_root_observations(self):
        projection = json.loads((ROOT / "fixtures/repository-intelligence/observatory-active.input.json").read_bytes())
        value = build(self.strategy, [projection])
        node = next(item for item in value["repository_nodes"] if item["key"] == "REL-RM-003")
        self.assertEqual(node["resolution"], "missing_snapshot")
        self.assertIsNone(node["observation"])
        descriptor = value["repository_snapshots"][0]
        edges = descriptor["dependency_relationships"]
        self.assertTrue(any(edge["type"] == "blocks" and edge["freshness"] == "stale" for edge in edges))
        self.assertTrue(all(edge["assertion"] == edge["confidence"] for edge in edges))
        validate_organization_roadmap(value)

    def test_unrelated_repository_steps_remain_repository_only(self):
        orphan = [item for item in self.matched["repository_nodes"] if item["resolution"] == "repository_only"]
        self.assertEqual([item["key"] for item in orphan], ["REL-RM-002"])
        self.assertFalse(any(item["id"] in initiative["repository_node_ids"] for item in orphan for initiative in self.matched["initiatives"]))

    def test_different_revision_never_becomes_matched_by_same_key(self):
        changed = deepcopy(self.strategy)
        next(item for item in changed["sources"] if item["id"] == "source:test-relay")["revision"] = "b" * 40
        next(item for item in changed["sources"] if item["id"] == "source:test-relay")["url"] = "https://github.com/egohygiene/relay/blob/" + "b" * 40 + "/ROADMAP.md"
        value = build(changed, [self.relay])
        node = next(item for item in value["repository_nodes"] if item["key"] == "REL-RM-003")
        self.assertEqual(node["resolution"], "different_revision")
        self.assertIsNotNone(node["observation"]["step"])
        self.assertIn({"subject": node["id"], "kind": "unresolved_repository_reference", "state": "different_revision"}, value["views"]["drift"])

    def test_source_path_mismatch_is_not_an_exact_join(self):
        projection = deepcopy(self.relay)
        next(item for item in projection["sources"] if item["kind"] == "roadmap")["url"] += ".other"
        value = build(self.strategy, [projection])
        node = next(item for item in value["repository_nodes"] if item["key"] == "REL-RM-003")
        self.assertEqual(node["resolution"], "source_mismatch")

    def test_uncollected_empty_and_partial_missing_are_separate(self):
        projection = json.loads((ROOT / "fixtures/repository-intelligence/coverage/roadmap-only.json").read_bytes())
        projection["entities"] = [item for item in projection["entities"] if item["kind"] == "repository"]
        projection["relationships"] = []; projection["events"] = []
        cases = [
            ({"collection": "uncollected", "freshness": "unknown", "reason": "not_requested", "observed_at": None}, "uncollected"),
            ({"collection": "observed_empty", "freshness": "current", "reason": "complete", "observed_at": "2026-08-25T14:00:00Z"}, "not_found"),
            ({"collection": "partial", "freshness": "current", "reason": "incomplete", "observed_at": "2026-08-25T14:00:00Z"}, "partial_missing"),
        ]
        for coverage, resolution in cases:
            projection["collection_coverage"]["roadmap"] = coverage
            value = build(self.strategy, [projection])
            node = next(item for item in value["repository_nodes"] if item["key"] == "REL-RM-003")
            self.assertEqual(node["resolution"], resolution)
            self.assertIsNone(node["observation"]["step"])
            self.assertIsNone(node["observation"]["evidence"])
            validate_organization_roadmap(value)
        missing = build(self.strategy)
        self.assertTrue(all(item["observation"] is None for item in missing["repository_nodes"]))
        self.assertEqual(missing["repository_snapshots"], [])

    def test_public_output_is_invariant_under_private_and_unadmitted_inputs(self):
        private = {"visibility": "private", "repository": "egohygiene/secret-topology", "payload": {"broken": object()}}
        denied = {"visibility": "public", "repository": "egohygiene/not-admitted", "schema": None, "observed_at": "invalid"}
        self.assertEqual(build(self.strategy, [private, self.relay, denied, private]), self.matched)
        self.assertNotIn("secret-topology", json_text(self.matched))
        self.assertNotIn("not-admitted", json_text(self.matched))

    def test_unselected_snapshot_extensions_do_not_affect_public_bytes(self):
        snapshot = build_repository_snapshot(self.relay)
        baseline = build(self.strategy, [snapshot])
        snapshot["extensions"] = {"private-optional-module": {"visibility": "private", "repository": "egohygiene/hidden", "payload": object()}}
        self.assertEqual(build(self.strategy, [snapshot]), baseline)

    def test_unselected_event_actors_do_not_influence_public_digest(self):
        projection = deepcopy(self.relay)
        for event in projection["events"]:
            if event["actor"] is None: continue
            event["actor"] = {"kind": "human", "id": "restricted-actor-name", "url": "https://github.com/private-user", "assertion": "unknown"}
        self.assertEqual(build(self.strategy, [projection]), self.matched)
        self.assertNotIn("restricted-actor-name", json_text(self.matched))

    def test_later_observation_is_not_a_claim_of_changed_content(self):
        projection = deepcopy(self.relay)
        projection["observed_at"] = "2026-12-09T00:00:00Z"
        for item in projection["sources"]: item["observed_at"] = projection["observed_at"]
        value = build(self.strategy, [projection])
        facts = [item for item in value["views"]["drift"] if item["kind"] == "evidence_observation_after_strategy"]
        self.assertTrue(facts)
        self.assertTrue(all(item["state"] == "observation_only" for item in facts))
        self.assertEqual(value["initiatives"][0]["extensions"][NAMESPACE]["state"], "proposed")

    def test_immutable_owner_capsule_tampering_fails_closed(self):
        import shutil
        with tempfile.TemporaryDirectory() as temporary:
            capsule = Path(temporary) / "capsule"
            shutil.copytree(ROOT / "src/observatory/data", capsule)
            target = capsule / "roadmap-owner/organization_roadmap.py"
            target.write_bytes(target.read_bytes() + b"\n")
            with self.assertRaises(ContractError): build(self.canonical, admission_root=capsule)

    def test_private_strategy_refuses_before_protected_payload(self):
        content = b'{"visibility":"private","initiatives":[{"private":"hidden-secret-value"}]}'
        with self.assertRaisesRegex(ContractError, "^Organization roadmap input is incompatible$") as error:
            build_organization_roadmap(content, source={"broken": True}, as_of=AS_OF)
        self.assertNotIn("hidden-secret-value", str(error.exception))

    def test_public_source_cannot_smuggle_unadmitted_repository_or_unknown_field(self):
        for field, replacement in [("owner", "egohygiene/private-only"), ("unexpected", "secret-value")]:
            changed = deepcopy(self.strategy); changed["initiatives"][0][field] = replacement
            with self.assertRaises(ContractError): build(changed, [self.relay])

    def test_wrong_source_hash_unknown_version_and_duplicate_public_snapshots_fail(self):
        content = encode(self.strategy); reference = source(content); reference["sha256"] = "0" * 64
        with self.assertRaises(ContractError): build_organization_roadmap(content, source=reference, as_of=AS_OF)
        changed = deepcopy(self.strategy); changed["contract_version"] = "2.0.0"
        with self.assertRaises(ContractError): build(changed)
        with self.assertRaises(ContractError): build(self.strategy, [self.relay, self.relay])

    def test_snapshot_reordering_is_deterministic_and_inputs_unmodified(self):
        original = deepcopy(self.relay); changed = deepcopy(self.relay)
        for field in ("entities", "sources", "relationships", "events"): changed[field].reverse()
        self.assertEqual(build(self.strategy, [changed]), self.matched)
        self.assertEqual(self.relay, original)

    def test_seal_queries_relationships_and_nested_fields_cannot_be_forged(self):
        mutations = []
        changed = deepcopy(self.matched); changed["views"]["states"] = {"completed": ["ORG-I001"]}; mutations.append(changed)
        changed = deepcopy(self.matched); changed["initiatives"][0]["entity"]["state"] = "complete"; mutations.append(changed)
        changed = deepcopy(self.matched); changed["relationships"][0]["type"] = "enables"; mutations.append(changed)
        changed = deepcopy(self.matched); changed["repository_nodes"][0]["unexpected"] = "public-but-unselected"; mutations.append(changed)
        for value in mutations:
            with self.assertRaises(ContractError): validate_organization_roadmap(reseal(value))

    def test_resealed_nested_readiness_and_direction_fail_closed(self):
        for wrong in [123, "", None, [], {}, "unsupported"]:
            changed = deepcopy(self.matched)
            node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003")
            node["observation"]["step"]["readiness"]["value"] = wrong
            with self.assertRaises(ContractError): validate_organization_roadmap(reseal(changed))
        for wrong in ["unsupported", "undirected", 123, None]:
            changed = deepcopy(self.matched)
            node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003")
            node["observation"]["evidence"]["relationships"][0]["direction"] = wrong
            with self.assertRaises(ContractError): validate_organization_roadmap(reseal(changed))

    def test_resealed_reason_kind_and_snapshot_identity_fail_closed(self):
        changed = deepcopy(self.matched)
        node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003")
        node["observation"]["step"]["readiness"]["reasons"] = [""]
        with self.assertRaises(ContractError): validate_organization_roadmap(reseal(changed))
        changed = deepcopy(self.matched)
        node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003")
        node["observation"]["evidence"]["entities"][0]["kind"] = "unsupported_kind"
        with self.assertRaises(ContractError): validate_organization_roadmap(reseal(changed))
        for wrong in [123, ""]:
            changed = deepcopy(self.matched)
            changed["repository_snapshots"][0]["snapshot_id"] = wrong
            for node in changed["repository_nodes"]:
                if node["observation"] is not None: node["observation"]["snapshot_id"] = wrong
            with self.assertRaises(ContractError): validate_organization_roadmap(reseal(changed))

    def test_before_after_is_structural_and_does_not_reprioritize(self):
        after_doc = deepcopy(self.strategy); after_doc["initiatives"][0]["title"] += " with provenance"
        after = build(after_doc, [self.relay]); result = compare_organization_roadmaps(self.matched, after)
        self.assertTrue(result["strategy_source_changed"])
        self.assertEqual(result["changes"]["initiatives"]["changed"][0]["id"], "ORG-I001")
        self.assertEqual(after["views"]["horizons"], self.matched["views"]["horizons"])
        self.assertIn("no inferred priority", result["meaning"])

    def test_queries_are_standalone_versioned_and_unsupported_views_fail(self):
        query = query_organization_roadmap(self.matched, "horizons")
        self.assertEqual(query["contract_version"], VERSION)
        self.assertEqual(query["data"], self.matched["views"]["horizons"])
        with self.assertRaises(ContractError): query_organization_roadmap(self.matched, "focus")

    def test_cli_is_offline_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); document = directory / "strategy.json"; output = directory / "module.json"
            content = encode(self.strategy); document.write_bytes(content)
            args = ["build", "--strategy", str(document), "--source-revision", "a" * 40,
                "--source-sha256", hashlib.sha256(content).hexdigest(), "--as-of", AS_OF, "--output", str(output)]
            self.assertEqual(main(args), 0)
            original = output.read_bytes()
            with redirect_stderr(io.StringIO()) as error: self.assertEqual(main(args), 2)
            self.assertEqual(output.read_bytes(), original)
            self.assertNotIn(temporary, error.getvalue())
            with redirect_stdout(io.StringIO()) as result:
                self.assertEqual(main(["validate", "--snapshot", str(output)]), 0)
            self.assertIn("valid organization-roadmap", result.getvalue())

    def test_schemas_and_formats_validate_actual_and_synthetic_outputs(self):
        try:
            from jsonschema import Draft202012Validator, FormatChecker
            from referencing import Registry, Resource
        except ImportError:
            self.skipTest("install the repository's pinned test extra for schema checks")
        paths = list((ROOT / "schemas").glob("*.schema.json")) + list((ROOT / "src/observatory/data/roadmap-owner").glob("*.schema.json"))
        resources = []
        for path in paths:
            value = json.loads(path.read_bytes())
            if "$id" in value: resources.append((value["$id"], Resource.from_contents(value)))
        registry = Registry().with_resources(resources)
        checker = FormatChecker()
        values = [("organization-roadmap", self.matched), ("organization-roadmap", build(self.canonical)),
            *(("organization-roadmap-view", query_organization_roadmap(self.matched, view)) for view in VIEW_NAMES),
            ("organization-roadmap-compare", compare_organization_roadmaps(self.matched, self.matched))]
        for name, value in values:
            schema = json.loads((ROOT / f"schemas/{name}.v1.schema.json").read_bytes())
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema, registry=registry, format_checker=checker).validate(value)
            if name == "organization-roadmap-view":
                wrong = deepcopy(value); wrong["data"] = {} if isinstance(value["data"], list) else []
                self.assertFalse(Draft202012Validator(schema, registry=registry, format_checker=checker).is_valid(wrong))
        schema = json.loads((ROOT / "schemas/organization-roadmap.v1.schema.json").read_bytes())
        validator = Draft202012Validator(schema, registry=registry, format_checker=checker)
        changed = deepcopy(self.matched); changed["as_of"] = "2026-99-99T05:20:00Z"
        self.assertFalse(validator.is_valid(changed))
        changed = deepcopy(self.matched); changed["strategy"]["source"]["url"] = "not a URI"
        self.assertFalse(validator.is_valid(changed))
        changed = deepcopy(self.matched); changed["repository_nodes"][0]["leak"] = "hidden"
        self.assertFalse(validator.is_valid(changed))
        nested = []
        changed = deepcopy(self.matched); node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003"); node["observation"]["step"]["readiness"]["value"] = 123; nested.append(changed)
        changed = deepcopy(self.matched); node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003"); node["observation"]["step"]["readiness"]["reasons"] = [""]; nested.append(changed)
        changed = deepcopy(self.matched); node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003"); node["observation"]["evidence"]["relationships"][0]["direction"] = "unsupported"; nested.append(changed)
        changed = deepcopy(self.matched); node = next(item for item in changed["repository_nodes"] if item["key"] == "REL-RM-003"); node["observation"]["evidence"]["entities"][0]["kind"] = "unsupported_kind"; nested.append(changed)
        changed = deepcopy(self.matched); changed["repository_snapshots"][0]["snapshot_id"] = 123; nested.append(changed)
        for changed in nested:
            self.assertFalse(validator.is_valid(changed))
            with self.assertRaises(ContractError): validate_organization_roadmap(reseal(changed))


if __name__ == "__main__":
    unittest.main()
