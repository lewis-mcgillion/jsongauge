---
trigger: "Review blocked a `pattern` build that met all eight acceptance lines, because valid ECMA-262 patterns either raised from Python `re` (`\\p{Letter}`) or returned the wrong boolean (a backreference to a group that did not participate)."
lesson: "When a keyword delegates to a standard library engine with a different dialect from the spec (such as Python `re` for ECMA-262), list the spec's constructs before building, including property escapes, backreferences, lookbehind, escapes, anchors and character classes, and write a test for each that either matches the spec result or records a documented limit, rather than testing only the ticket's pattern."
evidence:
  - https://github.com/lewis-mcgillion/jsongauge/issues/27
  - https://github.com/lewis-mcgillion/jsongauge/issues/75
occurrences: 2
---
