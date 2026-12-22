import time

import pytest

import jsongauge

AT_LEAST_FIVE = {"contains": {"minimum": 5}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([3, 4, 5], True),
        ([3, 4, 6], True),
        ([3, 4, 5, 6], True),
        ([5, 3, 4], True),
        ([2, 3, 4], False),
        ([], False),
        # `minimum` ignores an item that is not a number, so the item matches.
        ([1, "x"], True),
        ([[1]], True),
    ],
)
def test_contains_needs_one_matching_item(instance, expected):
    assert jsongauge.is_valid(AT_LEAST_FIVE, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "foobar", {}, {"0": 1}, 0, 1.5, True, False, None])
def test_contains_ignores_non_arrays(instance):
    assert jsongauge.is_valid({"contains": False}, instance) is True


@pytest.mark.parametrize(
    ("contains", "instance", "expected"),
    [(True, [None], True), (True, [], False), (False, [None], False), ({}, [None], True), ({}, [], False)],
)
def test_contains_may_be_a_boolean_or_an_empty_schema(contains, instance, expected):
    assert jsongauge.is_valid({"contains": contains}, instance) is expected


@pytest.mark.parametrize(
    ("min_contains", "instance", "expected"),
    [(0, [1], True), (0, [], True), (0.0, [1], True), (1, [1], False), (1, [], False), (1, [1, 5], True)],
)
def test_contains_needs_no_match_when_min_contains_is_zero(min_contains, instance, expected):
    assert jsongauge.is_valid({"minContains": min_contains, **AT_LEAST_FIVE}, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([[1], [1, 5]], True), ([[1], [2]], False), ([5], False), ([], False)],
)
def test_contains_nests(instance, expected):
    assert jsongauge.is_valid({"contains": {"type": "array", **AT_LEAST_FIVE}}, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    # The item that `prefixItems` covers counts as a match too.
    [([5, 1], True), ([1, 5], True), ([1, 2], False), ([5, "x"], False)],
)
def test_contains_checks_every_item_beside_other_array_keywords(instance, expected):
    schema = {"prefixItems": [True], "items": {"type": "integer"}, **AT_LEAST_FIVE}
    assert jsongauge.is_valid(schema, instance) is expected


def test_contains_checks_a_large_array_quickly():
    items = [0] * 100_000
    start = time.perf_counter()
    assert jsongauge.is_valid(AT_LEAST_FIVE, items) is False
    assert jsongauge.is_valid(AT_LEAST_FIVE, [*items, 5]) is True
    assert time.perf_counter() - start < 20
