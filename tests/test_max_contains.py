import time

import pytest

import jsongauge

EXACTLY_TWO_ONES = {"contains": {"const": 1}, "maxContains": 2, "minContains": 2}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([], False),
        ([1], False),
        ([1, 1, 1], False),
        ([1, 1], True),
        # Only matching items count, wherever they are.
        ([2, 1, 3, 1, 4], True),
        ([1, 2, 1, 1], False),
        ([1, 2, 3], False),
        # `1.0` equals `1`, and `True` does not.
        ([1, 1, 1.0], False),
        ([1, 1, True], True),
    ],
)
def test_equal_min_and_max_contains_need_exactly_that_many_matches(instance, expected):
    assert jsongauge.is_valid(EXACTLY_TWO_ONES, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "111", {}, {"0": 1}, 0, 1, 1.5, True, False, None])
def test_max_contains_ignores_non_arrays(instance):
    assert jsongauge.is_valid({"contains": True, "maxContains": 0}, instance) is True


@pytest.mark.parametrize("instance", [[], [1], [1, 1, 1], "1", {}, None])
def test_max_contains_is_ignored_without_contains(instance):
    assert jsongauge.is_valid({"maxContains": 1}, instance) is True


@pytest.mark.parametrize(
    ("limits", "instance", "expected"),
    [
        # Without `minContains`, at least one item must match.
        ({"maxContains": 1}, [], False),
        ({"maxContains": 1}, [2], False),
        ({"maxContains": 1}, [1, 2], True),
        ({"maxContains": 1}, [1, 1], False),
        ({"maxContains": 0}, [2], False),
        ({"maxContains": 0}, [1], False),
        # `minContains` 0 lifts that need, and the maximum still holds.
        ({"minContains": 0, "maxContains": 0}, [], True),
        ({"minContains": 0, "maxContains": 0}, [2], True),
        ({"minContains": 0, "maxContains": 0}, [2, 1], False),
        ({"minContains": 1, "maxContains": 3}, [1, 1, 1, 2], True),
        ({"minContains": 1, "maxContains": 3}, [1, 1, 1, 1], False),
        # No count is both at least 3 and at most 1.
        ({"minContains": 3, "maxContains": 1}, [1, 2, 2], False),
        ({"minContains": 3, "maxContains": 1}, [1, 1, 2], False),
        ({"minContains": 3, "maxContains": 1}, [1, 1, 1], False),
        # An integer may be written `2.0`.
        ({"maxContains": 2.0}, [1, 1, 2], True),
        ({"maxContains": 2.0}, [1, 1, 1], False),
        # More than any array can hold. JSON's `1e400` parses as infinity.
        ({"maxContains": 10**30}, [1, 1], True),
        ({"maxContains": 10**30}, [2, 2], False),
        ({"maxContains": float("inf")}, [1, 1], True),
    ],
)
def test_max_contains_bounds_the_count_of_matches(limits, instance, expected):
    assert jsongauge.is_valid({"contains": {"const": 1}, **limits}, instance) is expected


@pytest.mark.parametrize(
    ("contains", "instance", "expected"),
    [(True, [None], True), (True, [None, None], False), (False, [1], False)],
)
def test_max_contains_counts_matches_of_a_boolean_schema(contains, instance, expected):
    assert jsongauge.is_valid({"contains": contains, "maxContains": 1}, instance) is expected


def test_max_contains_checks_a_large_array_quickly():
    schema = {"contains": {"const": 1}, "maxContains": 99_999}
    items = [1] * 100_000
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, items) is False
    assert jsongauge.is_valid(schema, [*items[1:], 0]) is True
    assert time.perf_counter() - start < 20
