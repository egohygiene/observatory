"""Synthetic Git transport controls around the existing real-source owner model."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hosted_roadmap_test_subject", ROOT / "scripts/build_hosted_roadmap.py")
SUBJECT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SUBJECT)


class HostedRoadmapBinding(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "organization").mkdir()
        self.raw = (ROOT / "fixtures/organization-roadmap/canonical.actual.json").read_bytes()
        (self.source / SUBJECT.STRATEGY_PATH).write_bytes(self.raw)
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.source), *args], stderr=subprocess.DEVNULL)
        git("init", "-q")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "synthetic source binding")
        self.revision = git("rev-parse", "HEAD").decode().strip()
        self.sha = SUBJECT.hashlib.sha256(self.raw).hexdigest()
        self.output = self.root / "organization-roadmap.json"

    def build(self, **values):
        return SUBJECT.build(values.get("source", self.source), values.get("revision", self.revision),
            values.get("sha", self.sha), values.get("clock", "2026-12-13T00:00:00Z"), self.output)

    def test_exact_blob_uses_native_validation_and_preserves_unobserved_source_state(self):
        value = self.build()
        self.assertEqual(value, json.loads(self.output.read_bytes()))
        self.assertEqual(value["strategy"]["source"]["sha256"], self.sha)
        self.assertEqual(value["strategy"]["document"]["status"], "proposed")
        self.assertIsNone(value["strategy"]["document"]["approval"])
        self.assertTrue(all(row["resolution"] == "missing_snapshot" for row in value["repository_nodes"]))
        self.assertEqual(value["repository_snapshots"], [])
        self.assertEqual(value["as_of"], "2026-12-13T00:00:00Z")

    def test_hash_revision_future_clock_and_symlink_controls_produce_no_output(self):
        alias = self.root / "alias"
        alias.symlink_to(self.source, target_is_directory=True)
        for values in ({"sha": "a" * 64}, {"revision": "b" * 40},
                {"clock": "2099-01-01T00:00:00Z"}, {"source": alias}):
            with self.subTest(values=values), self.assertRaises((ValueError, subprocess.SubprocessError)):
                self.build(**values)
            self.assertFalse(self.output.exists())

    def test_working_tree_replacement_does_not_replace_selected_git_bytes(self):
        (self.source / SUBJECT.STRATEGY_PATH).write_text('{"visibility":"private","marker":"protected"}')
        value = self.build()
        self.assertEqual(value["strategy"]["source"]["sha256"], self.sha)
        self.assertNotIn("protected", self.output.read_text())

    def test_output_is_not_overwritten(self):
        self.output.write_bytes(b"prior-model")
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual(self.output.read_bytes(), b"prior-model")


if __name__ == "__main__":
    unittest.main()
