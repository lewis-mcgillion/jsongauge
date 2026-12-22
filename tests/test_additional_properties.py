import time

import pytest

import jsongauge

CLOSED = {"properties": {"foo": {}, "bar": {}}, "patternProperties": {"^v": {}}, "additionalProperties": False}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({"foo": 1}, True),
        ({"foo": 1, "bar": 2, "quux": "boom"}, False),
        ([1, 2, 3], True),
        ("foobarbaz", True),
        (12, True),
        ({"foo": 1, "vroom": 2}, True),
        ({"vroom": 1, "quux": None}, False),
        ({}, True),
    ],
)
def test_additional_properties_false_allows_no_other_property(instance, expected):
    assert jsongauge.is_valid(CLOSED, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # Alone, the keyword applies to every property.
        ({"additionalProperties": False}, {}, True),
        ({"additionalProperties": False}, {"": None}, False),
        ({"additionalProperties": True}, {"a": 1}, True),
        ({"additionalProperties": {"type": "boolean"}}, {"a": True, "b": False}, True),
        ({"additionalProperties": {"type": "boolean"}}, {"a": True, "b": 1}, False),
        ({"additionalProperties": {"type": "string"}}, {"a": None}, False),
        # A named or matched property is not additional, even when it is invalid against the keyword's schema.
        ({"properties": {"a": {}}, "additionalProperties": {"type": "boolean"}}, {"a": 1, "b": True}, True),
        ({"properties": {"a": {}}, "additionalProperties": {"type": "boolean"}}, {"a": 1, "b": 1}, False),
        ({"patternProperties": {"a": {}}, "additionalProperties": {"type": "boolean"}}, {"bab": 1, "b": True}, True),
        ({"patternProperties": {"a": {}}, "additionalProperties": {"type": "boolean"}}, {"bab": 1, "b": 1}, False),
        ({"patternProperties": {"^a": {}, "^b": {}}, "additionalProperties": False}, {"a": 1, "b": 1}, True),
        ({"patternProperties": {"^a": {}, "^b": {}}, "additionalProperties": False}, {"a": 1, "c": 1}, False),
        # A name in `properties` is a literal, and names are case-sensitive.
        ({"properties": {"a.": {}}, "additionalProperties": False}, {"ab": 1}, False),
        ({"properties": {"a": {}}, "additionalProperties": False}, {"A": 1}, False),
        # The patterns are ECMA-262, not Python: `$` is only the end.
        ({"patternProperties": {"^a$": {}}, "additionalProperties": False}, {"a\n": 1}, False),
        # The other keywords still apply to the properties they cover.
        ({"properties": {"a": False}, "additionalProperties": True}, {"a": 1}, False),
        ({"patternProperties": {"a": False}, "additionalProperties": True}, {"a": 1}, False),
        # Only `properties` and `patternProperties` name properties, and only in the same schema object.
        ({"required": ["a"], "additionalProperties": False}, {"a": 1}, False),
        ({"properties": {"a": {"properties": {"b": {}}}}, "additionalProperties": False}, {"a": 1, "b": 1}, False),
        ({"additionalProperties": {"additionalProperties": False}}, {"a": {}}, True),
        ({"additionalProperties": {"additionalProperties": False}}, {"a": {"b": 1}}, False),
    ],
)
def test_additional_properties_applies_to_the_names_no_other_keyword_covers(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected


@pytest.mark.parametrize("instance", ["", "foo", [], ["foo"], [{"foo": "a"}], 0, 12, 1.5, True, False, None])
def test_additional_properties_ignores_non_objects(instance):
    assert jsongauge.is_valid({"additionalProperties": False}, instance) is True


def test_additional_properties_checks_a_large_object_quickly():
    names = [f"foo{number}" for number in range(100_000)]
    schema = {**CLOSED, "properties": dict.fromkeys(names, True)}
    instance = {**dict.fromkeys(names, 1), **{f"v{name}": 1 for name in names}}
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, instance) is True
    assert jsongauge.is_valid(schema, {**instance, "quux": 1}) is False
    assert time.perf_counter() - start < 10


def test_additional_properties_compiles_each_pattern_once():
    # More patterns than the cache of compiled patterns holds.
    schema = {"patternProperties": {f"^{number}$": True for number in range(600)}, "additionalProperties": False}
    instance = {str(number): 1 for number in range(600)}
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, instance) is True
    assert jsongauge.is_valid(schema, {**instance, "600": 1}) is False
    assert time.perf_counter() - start < 10
