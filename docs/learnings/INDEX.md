# Learnings index

- [2026-12-22-translate-every-dialect-difference.md](2026-12-22-translate-every-dialect-difference.md) (1x): When a keyword delegates to a standard library engine with a different dialect from the spec (such as Python `re` for ECMA-262), list the spec's constructs before building, including property escapes, backreferences, lookbehind, escapes, anchors and character classes, and write a test for each that either matches the spec result or records a documented limit, rather than testing only the ticket's pattern.
