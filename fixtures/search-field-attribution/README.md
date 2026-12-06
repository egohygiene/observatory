# Search attribution acceptance vectors

`v1.json` contains eight independently specified records and 41 expected query
results. Expected lowercase values, aggregate strings and participating fields
are explicit literals, not generated with either matching implementation. Both
`tests/test_search_fields.py` and `tests/javascript/search-fields.test.mjs` consume
the same examples. Sixteen mutations additionally distinguish structural schema
rejection from cross-property semantic rejection.

The examples cover all five approved fields, contiguous multi-field phrases,
whole-query no-match, repeated and overlapping occurrences, null title, hostile
markup, significant internal whitespace, frozen trim differences, Unicode
expansion, final sigma, astral characters, a post-Unicode-14 casing pair, BOM
retention, empty queries and an older record with unavailable attribution.

`fixtures/expected/search/observatory.search.json` is the opt-in extracted Search
golden for the existing synthetic Observatory input. The original opaque output
goldens and pinned upstream fixtures are unchanged. This directory contains no
provider lookups, live customer evidence or publication claim.
