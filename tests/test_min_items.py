import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([1, 2, 3], True), ([1, 2], True), ([1], False), ([], False)],
)
def test_min_items_is_an_inclusive_lower_bound(instance, expected):
    assert jsongauge.is_valid({"minItems": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "a", {}, {"a": 1}, 0, 1, 1.5, True, False, None])
def test_min_items_ignores_non_arrays(instance):
    assert jsongauge.is_valid({"minItems": 2}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([None, None], True), ([1, 1], True), ([[], []], True), ([[1, 2]], False)],
)
def test_min_items_counts_every_top_level_item(instance, expected):
    assert jsongauge.is_valid({"minItems": 2}, instance) is expected


@pytest.mark.parametrize(
    ("min_items", "instance", "expected"),
    [(0, [], True), (1, [], False), (1, [None], True), (2.0, [1, 2], True), (2.0, [1], False)],
)
def test_min_items_compares_by_value(min_items, instance, expected):
    assert jsongauge.is_valid({"minItems": min_items}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"type": "array", "minItems": 1}, "a", False),
        ({"type": "array", "minItems": 1}, [], False),
        ({"type": "array", "minItems": 1}, ["a"], True),
        ({"minItems": 1, "minLength": 2}, "a", False),
    ],
)
def test_min_items_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
