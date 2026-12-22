import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([], True), ([1], True), ([1, 2], True), ([1, 2, 3], False)],
)
def test_max_items_is_an_inclusive_upper_bound(instance, expected):
    assert jsongauge.is_valid({"maxItems": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "foobar", {}, {"a": 1, "b": 2, "c": 3}, 0, 3, 3.5, True, False, None])
def test_max_items_ignores_non_arrays(instance):
    assert jsongauge.is_valid({"maxItems": 2}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([None, None, None], False), ([1, 1, 1], False), ([[], [], []], False), ([[1, 2, 3]], True)],
)
def test_max_items_counts_every_top_level_item(instance, expected):
    assert jsongauge.is_valid({"maxItems": 2}, instance) is expected


@pytest.mark.parametrize(
    ("max_items", "instance", "expected"),
    [(0, [], True), (0, [None], False), (2.0, [1, 2], True), (2.0, [1, 2, 3], False)],
)
def test_max_items_compares_by_value(max_items, instance, expected):
    assert jsongauge.is_valid({"maxItems": max_items}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"minItems": 1, "maxItems": 2}, [], False),
        ({"minItems": 1, "maxItems": 2}, [1], True),
        ({"minItems": 1, "maxItems": 2}, [1, 2, 3], False),
        ({"type": "array", "maxItems": 1}, "a", False),
        ({"maxItems": 1, "maxLength": 1}, "ab", False),
    ],
)
def test_max_items_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
