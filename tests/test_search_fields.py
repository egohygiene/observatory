"""Owner contract examples, defensive intake and opt-in projection acceptance."""

from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from observatory.cli import main
from observatory.intelligence import (
    ContractError, build_fleet_snapshot, build_repository_snapshot, extract_view,
    json_text, load_json, load_projection,
)
from observatory.search_fields import (
    SEARCH_FIELD_NAMES, SearchContractError, build_search_fields,
    match_search_record, normalize_search_query, validate_search_record,
)

VECTORS = load_json(ROOT / "fixtures/search-field-attribution/v1.json")
PROJECTION = ROOT / "fixtures/repository-intelligence/observatory-active.input.json"
RELAY = ROOT / "fixtures/repository-intelligence/relay-complete-quest.input.json"
SCHEMA = load_json(ROOT / "schemas/repository-intelligence-search-fields.v1.schema.json")


def mutate_record(record, example):
    container = record
    for part in example["path"][:-1]:
        container = container[part]
    part = example["path"][-1]
    if example.get("delete"):
        del container[part]
    else:
        container[part] = deepcopy(example["value"])
    return record


def invalid_record(example):
    return mutate_record(deepcopy(VECTORS["cases"][0]["record"]), example)


class SearchContractTests(unittest.TestCase):
    def test_independent_expected_vectors_and_canonical_fields(self):
        validator = Draft202012Validator(SCHEMA)
        for case in VECTORS["cases"]:
            with self.subTest(case=case["name"]):
                record = deepcopy(case["record"])
                original = deepcopy(record)
                self.assertIs(validate_search_record(record), record)
                if "search_fields" in record:
                    validator.validate(record["search_fields"])
                    self.assertEqual(build_search_fields(record), record["search_fields"])
                for query in case["queries"]:
                    with self.subTest(query=query["query"]):
                        self.assertEqual(normalize_search_query(query["query"]), query["normalized"])
                        self.assertEqual(match_search_record(record, query["query"]), query["expected"])
                self.assertEqual(record, original)

    def test_schema_and_semantics_reject_contradictions_without_echoing_input(self):
        validator = Draft202012Validator(SCHEMA)
        for example in VECTORS["invalid"]:
            with self.subTest(case=example["name"]):
                record = invalid_record(example)
                self.assertEqual(not validator.is_valid(record["search_fields"]), example["schema_rejects"])
                for operation in (validate_search_record, lambda value: match_search_record(value, "review")):
                    with self.assertRaises(SearchContractError) as caught:
                        operation(record)
                    self.assertNotIn("PRIVATE-SENTINEL", str(caught.exception))
                    self.assertNotIn("egohygiene/observatory", str(caught.exception))

    def test_invalid_queries_fail_without_silently_becoming_empty(self):
        record = VECTORS["cases"][0]["record"]
        for query in (None, 1, [], {}, "\ud800", "\udfff"):
            with self.subTest(query=repr(query)):
                with self.assertRaises(SearchContractError):
                    match_search_record(record, query)

    def test_embedded_schemas_preserve_the_exact_closed_extension(self):
        expected = {key: value for key, value in SCHEMA.items() if key not in ("$schema", "$id", "title")}
        for name in ("read-model", "fleet", "view"):
            schema = load_json(ROOT / f"schemas/repository-intelligence-{name}.v1.schema.json")
            self.assertEqual(schema["$defs"]["searchFields"], expected)


class SearchProjectionTests(unittest.TestCase):
    def test_opt_in_changes_only_search_and_preserves_default_golden(self):
        projection = load_projection(PROJECTION)
        legacy = build_repository_snapshot(projection)
        attributed = build_repository_snapshot(projection, search_attribution=True)
        self.assertEqual(legacy, load_json(ROOT / "fixtures/expected/egohygiene--observatory.repository.json"))
        without_attribution = deepcopy(attributed)
        for record in without_attribution["views"]["search"]["records"]:
            del record["search_fields"]
        self.assertEqual(without_attribution, legacy)
        for record in attributed["views"]["search"]["records"]:
            self.assertEqual(tuple(field["field"] for field in record["search_fields"]["fields"]), SEARCH_FIELD_NAMES)
        view = extract_view(attributed, "search")
        expected = ROOT / "fixtures/expected/search/observatory.search.json"
        self.assertEqual(json_text(view), expected.read_text())
        # Changing the extracted copy cannot rewrite the owner's snapshot.
        view["data"]["records"][0]["search_fields"]["fields"][0]["text"] = "changed"
        self.assertNotEqual(view["data"], attributed["views"]["search"])

    def test_null_hostile_titles_and_unapproved_prose_do_not_expand_the_projection(self):
        projection = load_projection(PROJECTION)
        projection["entities"][0]["title"] = None
        projection["entities"][1]["title"] = '<script>alert("example")</script>'
        for entity in projection["entities"]:
            entity["attributes"]["body"] = "PRIVATE-SENTINEL"
        snapshot = build_repository_snapshot(projection, search_attribution=True)
        records = snapshot["views"]["search"]["records"]
        self.assertNotIn("PRIVATE-SENTINEL", json_text(records))
        for record in records:
            validate_search_record(record)
            self.assertNotIn(record["canonical_url"], record["search_text"])
        null = next(record for record in records if record["title"] is None)
        self.assertEqual(null["search_fields"]["fields"][0]["text"], "")
        hostile = next(record for record in records if record["title"] == '<script>alert("example")</script>')
        self.assertEqual(match_search_record(hostile, "<SCRIPT>")["matched_fields"], ["title"])

    def test_partial_adoption_retains_order_and_never_guesses_missing_attribution(self):
        attributed = build_repository_snapshot(load_projection(PROJECTION), search_attribution=True)
        legacy = build_repository_snapshot(load_projection(RELAY))
        records = attributed["views"]["search"]["records"]
        del records[0]["search_fields"]
        fleet = build_fleet_snapshot([legacy, attributed])
        view = extract_view(fleet, "search")
        expected = sorted(records + legacy["views"]["search"]["records"], key=lambda record: record["id"])
        self.assertEqual(view["data"]["records"], expected)
        for record in view["data"]["records"]:
            result = match_search_record(record, record["key"])
            self.assertTrue(result["matched"])
            self.assertEqual(result["attribution_status"], "available" if "search_fields" in record else "unavailable")
            if "search_fields" not in record:
                self.assertEqual(result["matched_fields"], [])
        self.assertEqual(fleet, build_fleet_snapshot([attributed, legacy]))

    def test_repository_and_fleet_intake_reject_malformed_supplied_attribution(self):
        snapshot = build_repository_snapshot(load_projection(PROJECTION), search_attribution=True)
        for example in VECTORS["invalid"]:
            with self.subTest(case=example["name"]):
                broken = deepcopy(snapshot)
                target = broken["views"]["search"]["records"][0]
                mutate_record(target, example)
                with self.assertRaises(ContractError):
                    extract_view(broken, "search")
                with self.assertRaises(ContractError):
                    build_fleet_snapshot([broken])
        forged = deepcopy(snapshot)
        record = forged["views"]["search"]["records"][0]
        record["title"] = "forged title"
        record["search_fields"] = build_search_fields(record)
        record["search_text"] = " ".join(field["text"] for field in record["search_fields"]["fields"])
        validate_search_record(record)  # Internally coherent, but not the source graph.
        with self.assertRaisesRegex(ContractError, "canonical graph fields"):
            extract_view(forged, "search")
        fleet = build_fleet_snapshot([snapshot])
        fleet["views"]["search"]["records"][0]["search_text"] = "contradiction"
        with self.assertRaises(ContractError):
            extract_view(fleet, "search")

    def test_schema_validation_on_repository_fleet_and_extracted_search(self):
        snapshot = build_repository_snapshot(load_projection(PROJECTION), search_attribution=True)
        fleet = build_fleet_snapshot([snapshot])
        artifacts = [("read-model", snapshot), ("fleet", fleet), ("view", extract_view(snapshot, "search")), ("view", extract_view(fleet, "search"))]
        for name, artifact in artifacts:
            with self.subTest(schema=name, scope=artifact.get("scope")):
                schema = load_json(ROOT / f"schemas/repository-intelligence-{name}.v1.schema.json")
                validator = Draft202012Validator(schema, format_checker=FormatChecker())
                validator.validate(artifact)
                if name == "view":
                    records = artifact["data"]["records"]
                else:
                    records = artifact["views"]["search"]["records"]
                records[0]["search_fields"]["fields"][1]["field"] = "title"
                self.assertFalse(validator.is_valid(artifact))

    def test_opted_in_build_is_deterministic_and_cli_flag_reaches_every_record(self):
        projection = load_projection(PROJECTION)
        expected = build_repository_snapshot(projection, search_attribution=True)
        for collection in ("sources", "entities", "relationships", "events", "redactions"):
            projection[collection].reverse()
        self.assertEqual(json_text(expected), json_text(build_repository_snapshot(projection, search_attribution=True)))
        with tempfile.TemporaryDirectory() as temporary:
            outputs = []
            for index in (1, 2):
                output = Path(temporary) / str(index)
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(main(["build", "--input", str(PROJECTION), "--search-attribution", "--output", str(output)]), 0)
                outputs.append(output)
            for name in ("repositories/egohygiene--observatory.json", "fleet.json"):
                self.assertEqual((outputs[0] / name).read_bytes(), (outputs[1] / name).read_bytes())
                artifact = load_json(outputs[0] / name)
                self.assertTrue(all("search_fields" in record for record in artifact["views"]["search"]["records"]))


if __name__ == "__main__":
    unittest.main()
