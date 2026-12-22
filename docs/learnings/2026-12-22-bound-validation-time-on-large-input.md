---
trigger: "Review blocked a `uniqueItems` build that passed all nine acceptance lines, because comparing every pair of items took quadratic time and a large valid array (100,000 integers) would effectively hang `is_valid`."
lesson: "Treat instances as arbitrarily large even when the ticket says nothing about performance: before building a keyword that walks an array, object or string, avoid comparing every element with every other (for equality, bucket by a type-aware hashable key that keeps booleans apart from numbers, treats 1 and 1.0 as equal and ignores object key order), and write a test with about 100,000 elements that asserts the result within a time limit."
evidence:
  - https://github.com/lewis-mcgillion/jsongauge/issues/34
occurrences: 1
---
