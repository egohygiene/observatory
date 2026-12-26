"""Offline design probes for ADR-0008, never live measurements or publication."""

import unittest
from datetime import datetime, timedelta, timezone

# Public identifiers checked on 2026-12-26. Every observation below is invented.
PUBLIC = {
    "egohygiene/relay": "github.com/egohygiene/relay",
    "egohygiene/mantle": "github.com/egohygiene/mantle",
}
NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)
METRICS = {"repository": "stars", "package": "versions", "funding": "allocations"}


def project(repository, visibility, family, rows):
    """Join a bounded fixture by verified repository binding before reading rows."""
    if visibility != "public" or repository not in PUBLIC:
        return None
    subject = PUBLIC[repository]
    matches = [
        row for row in rows
        if row["subject"] == subject and row["metric"] == METRICS[family]
    ]
    if len(matches) != 1:
        return {"state": "missing" if not matches else "ambiguous", "value": None}
    row, = matches
    age = NOW - row["observed_at"]
    if age < timedelta() or age > timedelta(days=7) or row["value"] is None:
        return {**row, "state": "unavailable", "value": None}
    return {**row, "state": "observed"}


def fixture(subject, metric, value, age=1):
    return {
        "subject": PUBLIC[subject],
        "provider": "ecosyste.ms",
        "metric": metric,
        "value": value,
        "observed_at": NOW - timedelta(days=age),
    }


class EcosystemEvidenceTest(unittest.TestCase):
    def test_two_public_repositories_cannot_inherit_values(self):
        first, second = PUBLIC
        rows = [fixture(first, "stars", 7), fixture(second, "stars", 0)]
        for repo, row in zip(PUBLIC, rows, strict=True):
            with self.subTest(repo=repo):
                self.assertEqual(
                    project(repo, "public", "repository", rows),
                    {**row, "state": "observed"},
                )
                self.assertEqual(
                    project(repo, "public", "funding", rows),
                    {"state": "missing", "value": None},
                )

    def test_no_private_unknown_or_unbound_subject_lookup(self):
        for visibility in ("private", "internal", "unknown", None):
            self.assertIsNone(project("egohygiene/relay", visibility, "package", None))
        self.assertIsNone(project("other/relay", "public", "repository", None))

    def test_missing_stale_future_or_ambiguous_is_not_zero(self):
        repo = "egohygiene/mantle"
        row = fixture(repo, "versions", 2)
        for rows, state in [
            ([fixture(repo, "versions", None)], "unavailable"),
            ([fixture(repo, "versions", 4, 8)], "unavailable"),
            ([fixture(repo, "versions", 4, -1)], "unavailable"),
            ([row, row], "ambiguous"),
        ]:
            result = project(repo, "public", "package", rows)
            self.assertEqual(result["state"], state)
            self.assertIsNone(result["value"])
