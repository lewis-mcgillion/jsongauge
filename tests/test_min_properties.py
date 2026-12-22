import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [({"a": 1, "b": 2, "c": 3}, True), ({"a": 1, "b": 2}, True), ({"a": 1}, False), ({}, False)],
)
def test_min_properties_is_an_inclusive_lower_bound(instance, expected):
    assert jsongauge.is_valid({"minProperties": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "a", [], [1], 0, 1, 1.5, True, False, None])
def test_min_properties_ignores_non_objects(instance):
    assert jsongauge.is_valid({"minProperties": 2}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [({"a": None, "b": None}, True), ({"": 1, "a": 1}, True), ({"a": {"b": 1, "c": 2}}, False)],
)
def test_min_properties_counts_every_top_level_property(instance, expected):
    assert jsongauge.is_valid({"minProperties": 2}, instance) is expected


@pytest.mark.parametrize(
    ("min_properties", "instance", "expected"),
    [(0, {}, True), (1, {}, False), (1, {"a": None}, True), (2.0, {"a": 1, "b": 2}, True), (2.0, {"a": 1}, False)],
)
def test_min_properties_compares_by_value(min_properties, instance, expected):
    assert jsongauge.is_valid({"minProperties": min_properties}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"type": "object", "minProperties": 1}, [1], False),
        ({"type": "object", "minProperties": 1}, {}, False),
        ({"type": "object", "minProperties": 1}, {"a": 1}, True),
        ({"minProperties": 1, "required": ["a"]}, {"b": 1}, False),
        # A property counts whether or not `properties` names it.
        ({"minProperties": 2, "properties": {"a": True}}, {"a": 1, "b": 2}, True),
        ({"minProperties": 2, "properties": {"a": True, "b": True}}, {"a": 1}, False),
        ({"items": {"minProperties": 1}}, [{"a": 1}, {}], False),
    ],
)
def test_min_properties_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
