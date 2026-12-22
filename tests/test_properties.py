import time

import pytest

import jsongauge

ENUMS = {
    "type": "object",
    "properties": {"foo": {"enum": ["foo"]}, "bar": {"enum": ["bar"]}},
    "required": ["bar"],
}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({"foo": "foo", "bar": "bar"}, True),
        ({"foo": "foot", "bar": "bar"}, False),
        ({"foo": "foo", "bar": "bart"}, False),
        ({"bar": "bar"}, True),
        ({"foo": "foo"}, False),
        ({}, False),
        ([], False),
    ],
)
def test_enums_in_properties(instance, expected):
    assert jsongauge.is_valid(ENUMS, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("properties", "instance", "expected"),
    [
        ({}, {"a": 1}, True),
        # A property the instance lacks is not checked, and neither is one the schema does not name.
        ({"a": False}, {}, True),
        ({"a": False}, {"b": 1}, True),
        ({"a": {"type": "string"}}, {"a": "x", "b": 1}, True),
        # A property whose value is null or false is present.
        ({"a": {"type": "string"}}, {"a": None}, False),
        ({"a": {"type": "string"}}, {"a": False}, False),
        ({"a": True, "b": False}, {"a": 1}, True),
        ({"a": True, "b": False}, {"a": 1, "b": 2}, False),
        # Names are compared exactly, and a name that is also a keyword is still a name.
        ({"a": False}, {"A": 1}, True),
        ({"foo\nbar": {"type": "number"}}, {"foo\nbar": "1"}, False),
        ({"__proto__": {"type": "number"}}, {"__proto__": "1"}, False),
        ({"keys": {"type": "number"}}, {}, True),
        ({"required": {"type": "array"}}, {"required": 1}, False),
        ({"a": {"properties": {"b": {"type": "null"}}}}, {"a": {"b": None}}, True),
        ({"a": {"properties": {"b": {"type": "null"}}}}, {"a": {"b": 1}}, False),
        ({"a": {"properties": {"b": {"type": "null"}}}}, {"b": 1}, True),
    ],
)
def test_properties_applies_each_schema_to_the_property_it_names(properties, instance, expected):
    assert jsongauge.is_valid({"properties": properties}, instance) is expected


@pytest.mark.parametrize("instance", ["", "a", [], ["a"], [{"a": 1}], 0, 1, 1.5, True, False, None])
def test_properties_ignores_non_objects(instance):
    assert jsongauge.is_valid({"properties": {"a": False}}, instance) is True


def test_properties_checks_a_large_object_quickly():
    names = [str(number) for number in range(100_000)]
    schema = {"properties": dict.fromkeys(names, {"type": "integer"})}
    instance = dict.fromkeys(names, 1)
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, instance) is True
    assert jsongauge.is_valid(schema, {**instance, names[-1]: "x"}) is False
    assert time.perf_counter() - start < 10
