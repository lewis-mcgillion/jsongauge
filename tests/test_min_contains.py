import time

import pytest

import jsongauge

TWO_ONES = {"contains": {"const": 1}, "minContains": 2}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([], False),
        ([1], False),
        ([1, 2], False),
        ([2, 3], False),
        ([1, 1], True),
        ([1, 1, 1], True),
        ([1, 2, 1], True),
        ([2, 1, 3, 1], True),
        # `1.0` equals `1`, and `True` does not.
        ([1, 1.0], True),
        ([1, True], False),
        # Only the items of the array itself count.
        ([1, [1]], False),
    ],
)
def test_min_contains_needs_that_many_matching_items(instance, expected):
    assert jsongauge.is_valid(TWO_ONES, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "11", {}, {"0": 1}, 0, 1, 1.5, True, False, None])
def test_min_contains_ignores_non_arrays(instance):
    assert jsongauge.is_valid(TWO_ONES, instance) is True


@pytest.mark.parametrize("instance", [[], [1], [1, 1], "1", {}, None])
def test_min_contains_is_ignored_without_contains(instance):
    assert jsongauge.is_valid({"minContains": 2}, instance) is True


@pytest.mark.parametrize(
    ("min_contains", "instance", "expected"),
    [
        (2.0, [1], False),
        (2.0, [1, 2], False),
        (2.0, [1, 1], True),
        (3, [1, 1, 2], False),
        (3, [1, 1, 2, 1], True),
        # More than any array can hold. JSON's `1e400` parses as infinity.
        (10**30, [1, 1], False),
        (float("inf"), [1, 1], False),
    ],
)
def test_min_contains_may_be_any_non_negative_integer(min_contains, instance, expected):
    assert jsongauge.is_valid({"contains": {"const": 1}, "minContains": min_contains}, instance) is expected


@pytest.mark.parametrize(
    ("contains", "instance", "expected"),
    [(True, [None, None], True), (True, [None], False), (False, [1, 1], False)],
)
def test_min_contains_counts_matches_of_a_boolean_schema(contains, instance, expected):
    assert jsongauge.is_valid({"contains": contains, "minContains": 2}, instance) is expected


def test_min_contains_checks_a_large_array_quickly():
    schema = {"contains": {"const": 1}, "minContains": 100_000}
    items = [1] * 100_000
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, items) is True
    assert jsongauge.is_valid(schema, [*items[1:], 0]) is False
    assert time.perf_counter() - start < 20
