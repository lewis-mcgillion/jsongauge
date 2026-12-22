import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [({}, True), ({"a": 1}, True), ({"a": 1, "b": 2}, True), ({"a": 1, "b": 2, "c": 3}, False)],
)
def test_max_properties_is_an_inclusive_upper_bound(instance, expected):
    assert jsongauge.is_valid({"maxProperties": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "abc", [], [1, 2, 3], 0, 3, 3.5, True, False, None])
def test_max_properties_ignores_non_objects(instance):
    assert jsongauge.is_valid({"maxProperties": 2}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [({"a": None, "b": None, "c": None}, False), ({"": 1, "a": 1, "b": 1}, False), ({"a": {"b": 1, "c": 2, "d": 3}}, True)],
)
def test_max_properties_counts_every_top_level_property(instance, expected):
    assert jsongauge.is_valid({"maxProperties": 2}, instance) is expected


@pytest.mark.parametrize(
    ("max_properties", "instance", "expected"),
    [(0, {}, True), (0, {"a": None}, False), (2.0, {"a": 1, "b": 2}, True), (2.0, {"a": 1, "b": 2, "c": 3}, False)],
)
def test_max_properties_compares_by_value(max_properties, instance, expected):
    assert jsongauge.is_valid({"maxProperties": max_properties}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"type": "object", "maxProperties": 1}, [1], False),
        ({"type": "object", "maxProperties": 1}, {"a": 1}, True),
        ({"minProperties": 1, "maxProperties": 1}, {}, False),
        ({"minProperties": 1, "maxProperties": 1}, {"a": 1}, True),
        ({"minProperties": 1, "maxProperties": 1}, {"a": 1, "b": 2}, False),
        ({"maxProperties": 1, "required": ["a"]}, {"b": 1}, False),
        # A property counts whether or not `properties` names it.
        ({"maxProperties": 1, "properties": {"a": True}}, {"a": 1, "b": 2}, False),
        ({"maxProperties": 1, "properties": {"a": True, "b": True}}, {"a": 1}, True),
        ({"items": {"maxProperties": 1}}, [{"a": 1}, {"a": 1, "b": 2}], False),
    ],
)
def test_max_properties_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
