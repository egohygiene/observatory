from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import importlib._bootstrap_external
import importlib.util
import json
import os
from pathlib import Path
import stat
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from observatory import organizations as org
from observatory import organizations_cli as cli
from observatory import health, intelligence
from verify_organization_fixtures import load_case

HYGIENE_SOURCE = Path(os.environ["OBSERVATORY_HYGIENE_SOURCE"]) if os.environ.get("OBSERVATORY_HYGIENE_SOURCE") else ROOT / "tests/fixtures/pinned-hygiene"


def replace_record(selection, raw, index, value):
    raw["evidence"][index] = org.canonical(value)
    selection["inputs"]["evidence"][index]["sha256"] = org.sha(raw["evidence"][index])


def rebind(selection, raw, *, consumer_id=None, private=False):
    """Test authoring: rebind actual bytes, never infer or repair production input."""
    docs = {name: org.decode(raw[name]) for name in ("profile", "distribution", "state", "catalog")}
    p, d, s = (docs[name] for name in ("profile", "distribution", "state"))
    if consumer_id:
        p["id"] = selection["consumer_id"] = consumer_id
    if private:
        selection["visibility"] = "private"
        p["privacy"].update(visibility="private", publication="deny")
        p["repository_catalog"]["visibility"] = "private"
        for ref in selection["inputs"].values():
            for r in ref if isinstance(ref, list) else [ref]:
                r["visibility"] = "private"
    p["distribution"] = org.binding(d)
    p["repository_catalog"]["sha256"] = org.sha(raw["catalog"])
    s["profile"], s["distribution"] = org.binding(p), org.binding(d)
    for name in ("profile", "distribution", "state"):
        raw[name] = org.canonical(docs[name])
    for name in ("profile", "distribution", "state", "catalog"):
        selection["inputs"][name]["sha256"] = org.sha(raw[name])
    context = {"consumer_id": p["id"], "profile": org.binding(p), "distribution": org.binding(d),
               "state_sha256": org.digest(s), "catalog_sha256": p["repository_catalog"]["sha256"]}
    for index, payload in enumerate(raw["evidence"]):
        record = org.decode(payload)
        record["context"] = deepcopy(context)
        if private:
            record["visibility"] = "private"
            if record["kind"] == "intelligence":
                record["payload"]["visibility"] = "private"
                for item in record["payload"]["entities"] + record["payload"]["sources"]:
                    item["visibility"] = "private"
        replace_record(selection, raw, index, record)


class OrganizationTests(unittest.TestCase):
    def setUp(self):
        self.selection, self.raw = load_case("external")
        self.hygiene_source = HYGIENE_SOURCE

    def build(self, audience="local", hygiene_source=HYGIENE_SOURCE):
        return org.build_organization_snapshot(self.selection, self.raw, audience=audience, hygiene_source=self.hygiene_source)

    def test_three_positive_cases_and_existing_engine_parity(self):
        for name in ("egohygiene", "external", "personal"):
            with self.subTest(name=name):
                selection, raw = load_case(name)
                model = org.build_organization_snapshot(selection, raw, audience="public", hygiene_source=HYGIENE_SOURCE)
                profile, catalog = org.decode(raw["profile"]), org.decode(raw["catalog"])
                artifact = profile["repository_catalog"]
                records = [org.decode(r) for r in raw["evidence"]]
                native = health.build_organization_health(catalog, [r["payload"] for r in records if r["kind"] == "health"],
                    as_of=selection["as_of"], catalog_url=artifact["uri"], catalog_commit=artifact["revision"], catalog_sha256=artifact["sha256"])
                self.assertEqual(model["health"], native)
                ri = [intelligence.build_repository_snapshot(r["payload"]) for r in records if r["kind"] == "intelligence"]
                self.assertEqual(model["intelligence"]["native_repositories"], ri)
                self.assertEqual(model["intelligence"]["native_fleet"], intelligence.build_fleet_snapshot(ri))
                self.assertEqual(model["declarations"]["authority"], "declarations-only")
                self.assertFalse(model["authority"]["adoption_authorized"])
                self.assertFalse(model["authority"]["publication_authorized"])
                self.assertEqual(model["context"]["catalog"]["native_conformance"], "not-verified")

    def test_realm_common_bundle_unchanged_and_separate_native_health_context(self):
        for case in ("realm-external", "realm-personal"):
            selection, raw = load_case(case)
            model = org.build_organization_snapshot(selection, raw, audience="local", hygiene_source=HYGIENE_SOURCE)
            self.assertEqual(model["context"]["catalog"]["schema_uri"], org.REALM_CATALOG_URI)
            self.assertEqual(model["context"]["health_catalog"]["sha256"], org.sha(raw["health_catalog"]))
            self.assertEqual(model["health"]["sources"]["catalog"]["sha256"], org.sha(raw["health_catalog"]))
            self.assertEqual(model["context"]["catalog"]["artifact"]["sha256"], org.sha(raw["catalog"]))
            self.assertNotEqual(org.sha(raw["catalog"]), org.sha(raw["health_catalog"]))
            self.assertEqual({r["declared"]["maturity"] for r in model["health"]["repositories"]}, {"unknown"})
            with self.assertRaisesRegex(org.OrganizationError, "ORG-UNAVAILABLE"):
                org.build_organization_snapshot(selection, raw, audience="public", hygiene_source=HYGIENE_SOURCE)
        selection, raw = load_case("realm-external")
        profile = org.decode(raw["profile"])
        self.assertEqual(org.digest(profile), "c1a78092f65efc70144ecedd766ad5306632c1122a00f7cf6fb98ef5c36acb07")

    def test_realm_requires_explicit_native_context_and_exact_roster(self):
        self.selection, self.raw = load_case("realm-external")
        raw = deepcopy(self.raw); raw.pop("health_catalog")
        with self.assertRaisesRegex(org.OrganizationError, "ORG-NATIVE-CONTEXT-UNAVAILABLE"):
            org.build_organization_snapshot(self.selection, raw, audience="local", hygiene_source=HYGIENE_SOURCE)
        catalog = org.decode(self.raw["health_catalog"])
        catalog["repositories"].pop()
        self.raw["health_catalog"] = org.canonical(catalog)
        self.selection["inputs"]["health_catalog"]["sha256"] = org.sha(self.raw["health_catalog"])
        with self.assertRaisesRegex(org.OrganizationError, "ORG-NATIVE-CONTEXT-SCOPE"):
            self.build()

    def test_closed_transport_and_native_schemas_validate_five_cases(self):
        from jsonschema import Draft202012Validator, FormatChecker
        from referencing import Registry, Resource
        schemas = [json.loads(p.read_text()) for p in (ROOT / "schemas").glob("*.json")]
        registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas if "$id" in s)
        for name in ("selection", "evidence", "snapshot", "view"):
            schema = json.loads((ROOT / "schemas" / ("organization-" + name + ".v1alpha1.schema.json")).read_text())
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
            for case in ("egohygiene", "external", "personal", "realm-external", "realm-personal"):
                selection, raw = load_case(case)
                model = org.build_organization_snapshot(selection, raw, audience="local", hygiene_source=HYGIENE_SOURCE)
                values = [selection] if name == "selection" else [org.decode(r) for r in raw["evidence"]] if name == "evidence" else [model] if name == "snapshot" else [org.query_organization_snapshot(model, "search")]
                for value in values:
                    errors = list(validator.iter_errors(value))
                    self.assertEqual(errors, [], (case, name, [e.message for e in errors]))
                    unknown = deepcopy(value); unknown["invented_authority"] = True
                    self.assertFalse(validator.is_valid(unknown))

    def test_source_preview_does_not_disable_useful_read_models(self):
        model = self.build()
        self.assertEqual(model["declarations"]["readiness"], "gated")
        self.assertEqual(model["health"]["summary"]["conformance"], {"partial": 1, "unknown": 1})
        self.assertEqual(model["intelligence"]["state"], "partial")
        self.assertTrue(model["intelligence"]["native_fleet"]["views"]["search"]["records"])

    def test_query_keeps_stable_consumer_subject_and_native_view_data(self):
        model = self.build()
        for view in intelligence.VIEW_NAMES:
            result = org.query_organization_snapshot(model, view)
            self.assertEqual(result["subject"], "example.consumer")
            self.assertEqual(result["data"], intelligence.extract_view(model["intelligence"]["native_fleet"], view)["data"])

    def test_identical_provider_repository_names_remain_distinct_between_consumers(self):
        before = self.build()
        rebind(self.selection, self.raw, consumer_id="another.consumer")
        after = self.build()
        self.assertEqual(before["health"], after["health"])
        self.assertNotEqual(before["snapshot_id"], after["snapshot_id"])
        self.assertFalse({r["id"] for r in before["repositories"]} & {r["id"] for r in after["repositories"]})

    def test_deterministic_evidence_order(self):
        before = self.build()
        self.raw["evidence"].reverse()
        self.assertEqual(before, self.build())

    def test_wrong_source_hash(self):
        self.raw["catalog"] += b" "
        with self.assertRaisesRegex(org.OrganizationError, "ORG-SOURCE-HASH"):
            self.build()

    def test_profile_catalog_hash_is_not_an_opaque_inventory_payload(self):
        self.raw["catalog"] = org.canonical({"fixture": "generic-opaque-artifact"})
        rebind(self.selection, self.raw)
        with self.assertRaises(org.OrganizationError):
            self.build()

    def test_unknown_catalog_dialect(self):
        self.selection["inputs"]["catalog"]["schema_uri"] = "https://example.invalid/invented-catalog"
        with self.assertRaisesRegex(org.OrganizationError, "ORG-CATALOG-DIALECT"):
            self.build()

    def test_stale_state_profile_binding(self):
        profile = org.decode(self.raw["profile"])
        profile["version"] = "1.0.0-alpha.2"
        self.raw["profile"] = org.canonical(profile)
        self.selection["inputs"]["profile"]["sha256"] = org.sha(self.raw["profile"])
        with self.assertRaises(org.OrganizationError):
            self.build()

    def test_each_native_context_binding_is_exact(self):
        for field in ("consumer_id", "profile", "distribution", "state_sha256", "catalog_sha256"):
            with self.subTest(field=field):
                selection, raw = deepcopy(self.selection), deepcopy(self.raw)
                record = org.decode(raw["evidence"][0])
                if isinstance(record["context"][field], dict):
                    record["context"][field]["sha256"] = "0" * 64
                else:
                    record["context"][field] = "foreign"
                replace_record(selection, raw, 0, record)
                with self.assertRaisesRegex(org.OrganizationError, "ORG-EVIDENCE-BINDING"):
                    org.build_organization_snapshot(selection, raw, audience="local", hygiene_source=HYGIENE_SOURCE)

    def test_wrong_repository_or_represented_commit(self):
        for field, value in (("repository", "other/shared"), ("represented_commit", "a" * 40)):
            record = org.decode(self.raw["evidence"][0])
            record[field] = value
            replace_record(self.selection, self.raw, 0, record)
            with self.assertRaises(org.OrganizationError):
                self.build()

    def test_unknown_native_version_and_kind(self):
        for key, value in (("schema_version", "unknown/v999"), ("kind", "invented")):
            selection, raw = deepcopy(self.selection), deepcopy(self.raw)
            record = org.decode(raw["evidence"][0]); record[key] = value
            replace_record(selection, raw, 0, record)
            with self.assertRaises(org.OrganizationError):
                org.build_organization_snapshot(selection, raw, audience="local", hygiene_source=HYGIENE_SOURCE)

    def test_duplicate_roster_or_ri_snapshot(self):
        self.selection["repositories"].append(deepcopy(self.selection["repositories"][0]))
        with self.assertRaises(org.OrganizationError):
            self.build()
        self.selection, self.raw = load_case("external")
        record = org.decode(self.raw["evidence"][1]); record["payload"]["projection_id"] += "duplicate"
        raw = org.canonical(record)
        self.raw["evidence"].append(raw)
        self.selection["inputs"]["evidence"].append({"sha256": org.sha(raw), "visibility": "public"})
        with self.assertRaisesRegex(org.OrganizationError, "ORG-EVIDENCE-COLLISION"):
            self.build()

    def test_stale_blocked_unknown_not_applicable_and_partial_stay_visible(self):
        for status in ("blocked", "unknown", "not_applicable", "partial"):
            selection, raw = deepcopy(self.selection), deepcopy(self.raw)
            record = org.decode(raw["evidence"][0]); record["payload"]["checks"][0]["status"] = status
            replace_record(selection, raw, 0, record)
            model = org.build_organization_snapshot(selection, raw, audience="local", hygiene_source=HYGIENE_SOURCE)
            assessed = next(r for r in model["health"]["repositories"] if r["evidence"]["record_count"])
            self.assertEqual(assessed["assessment"]["conformance"]["status"], status)
        self.selection["as_of"] = "2026-12-09T00:00:00Z"
        model = self.build()
        assessed = next(r for r in model["health"]["repositories"] if r["evidence"]["record_count"])
        self.assertEqual(assessed["assessment"]["conformance"]["status"], "stale")

    def test_missing_ri_remains_unavailable(self):
        self.raw["evidence"].pop()
        self.selection["inputs"]["evidence"].pop()
        model = self.build()
        self.assertEqual(model["intelligence"]["state"], "unavailable")
        self.assertIsNone(org.query_organization_snapshot(model, "now")["data"])

    def test_future_evidence_rejected(self):
        self.selection["as_of"] = "2026-12-05T00:00:00Z"
        with self.assertRaises(org.OrganizationError):
            self.build()

    def test_local_private_snapshot_and_public_non_disclosure(self):
        rebind(self.selection, self.raw, private=True)
        private = self.build()
        self.assertEqual(private["visibility"], "private")
        self.assertEqual(private["health"]["summary"]["repository_count"], 2)
        for records in (self.raw, {"private-unknown": "secret"}, {}):
            with self.assertRaisesRegex(org.OrganizationError, "^ORG-UNAVAILABLE$"):
                org.build_organization_snapshot(self.selection, records, audience="public", hygiene_source=HYGIENE_SOURCE)

    def test_private_native_metadata_rejected_even_when_outer_wrapper_says_public(self):
        record = org.decode(self.raw["evidence"][1])
        record["payload"]["entities"][0]["visibility"] = "private"
        record["payload"]["entities"][0]["title"] = "synthetic private sentinel"
        replace_record(self.selection, self.raw, 1, record)
        for audience in ("public", "local"):
            with self.assertRaisesRegex(org.OrganizationError, "^ORG-UNAVAILABLE$"):
                self.build(audience)

    def test_private_url_in_native_evidence_arrays_or_prose_cannot_leak(self):
        for location in ("array", "prose"):
            selection, raw = deepcopy(self.selection), deepcopy(self.raw)
            record = org.decode(raw["evidence"][0])
            if location == "array":
                record["payload"]["checks"][0]["evidence"] = ["https://github.com/foreign-private/repository/issues/1"]
            else:
                record["payload"]["checks"][0]["title"] = "See https://raw.githubusercontent.com/foreign-private/repository/commit/report"
            replace_record(selection, raw, 0, record)
            with self.assertRaisesRegex(org.OrganizationError, "ORG-UNAVAILABLE"):
                org.build_organization_snapshot(selection, raw, audience="public", hygiene_source=HYGIENE_SOURCE)

    def test_owner_ignores_timestamp_valid_untrusted_bytecode(self):
        with tempfile.TemporaryDirectory() as directory:
            owner = Path(directory) / "owner"
            owner.mkdir()
            pin = org.decode(org.read_bytes(org.OWNER_ROOT / "owner-lock.json"))
            for item in pin["files"]:
                target = owner / item["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((HYGIENE_SOURCE / item["path"]).read_bytes())
            source = owner / "tools/portable_foundation.py"
            cache = Path(importlib.util.cache_from_source(str(source)))
            cache.parent.mkdir(exist_ok=True)
            code = compile("raise RuntimeError('untrusted cache executed')", str(source), "exec")
            cache.write_bytes(importlib._bootstrap_external._code_to_timestamp_pyc(code, int(source.stat().st_mtime), source.stat().st_size))
            self.hygiene_source = owner
            self.assertEqual(self.build()["declarations"]["valid"], True)

    def test_owner_lock_or_verified_file_tamper_fails_closed(self):
        for name in ("tools/portable_foundation.py", "schemas/organization-consumer.v1alpha1.schema.json"):
            with tempfile.TemporaryDirectory() as directory:
                owner = Path(directory) / "owner"
                owner.mkdir()
                pin = org.decode(org.read_bytes(org.OWNER_ROOT / "owner-lock.json"))
                for item in pin["files"]:
                    target = owner / item["path"]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((HYGIENE_SOURCE / item["path"]).read_bytes())
                with (owner / name).open("ab") as stream:
                    stream.write(b" ")
                self.hygiene_source = owner
                with self.assertRaisesRegex(org.OrganizationError, "ORG-OWNER-PIN"):
                    self.build()
        with tempfile.TemporaryDirectory() as directory:
            owner = Path(directory) / "owner"
            shutil.copytree(org.OWNER_ROOT, owner)
            (owner / "owner-lock.json").write_bytes(b"{}")
            with mock.patch.object(org, "OWNER_ROOT", owner), self.assertRaisesRegex(org.OrganizationError, "ORG-OWNER-PIN"):
                self.build()

    def test_optional_external_owner_runtime_is_explicit_and_lazy(self):
        with self.assertRaisesRegex(org.OrganizationError, "ORG-OWNER-RUNTIME-UNAVAILABLE"):
            org.build_organization_snapshot(self.selection, self.raw, audience="local")
        self.assertFalse((org.OWNER_ROOT / "tools/portable_foundation.py").exists())

    def test_caller_mapping_mutation_cannot_change_retained_verified_bytes(self):
        baseline = self.build()
        original_decode = org.decode
        def decode_then_mutate(raw):
            value = original_decode(raw)
            self.raw["catalog"] = b"changed after retained read"
            return value
        with mock.patch.object(org, "decode", side_effect=decode_then_mutate):
            self.assertEqual(self.build(), baseline)

    def test_all_public_rejections_have_identical_diagnostic(self):
        variants = [(self.selection, {}), ({"visibility": "private"}, self.raw), ({}, {})]
        malformed = deepcopy(self.raw); malformed["catalog"] = b"not json secret"
        variants.append((self.selection, malformed))
        for selection, raw in variants:
            with self.assertRaisesRegex(org.OrganizationError, "^ORG-UNAVAILABLE$"):
                org.build_organization_snapshot(selection, raw, audience="public", hygiene_source=HYGIENE_SOURCE)

    def test_query_rejects_tampered_snapshot(self):
        model = self.build(); model["context"]["consumer"]["id"] = "foreign"
        with self.assertRaisesRegex(org.OrganizationError, "ORG-SNAPSHOT-HASH"):
            org.query_organization_snapshot(model, "search")

    def test_query_rejects_resealed_mixed_consumer_and_native_data(self):
        model = self.build()
        def consumer(value):
            value["context"]["consumer"]["id"] = "foreign"
        def repository(value):
            value["repositories"][0]["consumer_id"] = "foreign"
        def native_health(value):
            value["health"]["organization"] = "foreign"
        def native_commit(value):
            row = next(r for r in value["health"]["repositories"] if r["evidence"]["record_count"])
            row["evidence"]["represented_commits"] = ["a" * 40]
        def native_source(value):
            value["health"]["sources"]["catalog"]["sha256"] = "0" * 64
        def native_view(value):
            value["intelligence"]["native_repositories"][0]["views"]["search"]["records"][0]["text"] = "forged derived data"
        def unknown_context(value):
            value["context"]["unadmitted_private_text"] = "synthetic sentinel"
        def invented_qualification(value):
            value["context"]["catalog"]["native_conformance"] = "verified"
        for edit in (consumer, repository, native_health, native_commit, native_source, native_view, unknown_context, invented_qualification):
            with self.subTest(edit=edit.__name__):
                value = deepcopy(model)
                edit(value)
                value.pop("snapshot_id")
                value["snapshot_id"] = "organization:" + org.digest(value)
                with self.assertRaises(org.OrganizationError):
                    org.query_organization_snapshot(value, "search")

    def test_duplicate_json_key_nonfinite_surrogate_and_input_limits(self):
        for raw in (b'{"id":1,"id":2}', b'{"value":NaN}', b'{"value":"\\ud800"}', b"[]", b" " * (org.LIMIT + 1)):
            with self.assertRaises(org.OrganizationError):
                org.decode(raw)

    def test_exclusive_private_writer_and_symlink_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "private.json"
            org.write_snapshot(path, self.build())
            original = path.read_bytes()
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with self.assertRaises(org.OrganizationError):
                org.write_snapshot(path, {"replacement": True})
            self.assertEqual(path.read_bytes(), original)
            (root / "link").symlink_to(root, target_is_directory=True)
            with self.assertRaises(org.OrganizationError):
                org.write_snapshot(root / "link" / "other.json", {})
            with self.assertRaises(org.OrganizationError):
                org.read_bytes(root / "link" / "private.json")

    def test_cli_private_admission_precedes_all_payload_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); rebind(self.selection, self.raw, private=True)
            selection = root / "selection.json"; selection.write_bytes(org.canonical(self.selection))
            args = ["--selection", str(selection), "--audience", "public", "--output", str(root / "output.json")]
            for key in ("profile", "distribution", "state", "catalog"):
                args.extend(["--" + key, str(root / (key + ".missing"))])
            stderr, stdout = io.StringIO(), io.StringIO()
            with mock.patch.object(org, "read_bytes", wraps=org.read_bytes) as reader, redirect_stderr(stderr), redirect_stdout(stdout):
                self.assertEqual(cli.main(args), 2)
            self.assertEqual(reader.call_count, 1)
            self.assertEqual(stderr.getvalue(), "ORG-UNAVAILABLE\n")
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse((root / "output.json").exists())


if __name__ == "__main__":
    unittest.main()
