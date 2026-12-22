import time

import pytest

import jsongauge

MAX_LENGTH = {"propertyNames": {"maxLength": 3}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({"f": {}, "foo": {}}, True),
        ({"foo": {}, "foobar": {}}, False),
        ({"foobar": {}, "foo": {}}, False),
        ({}, True),
    ],
)
def test_property_names_checks_every_name(instance, expected):
    assert jsongauge.is_valid(MAX_LENGTH, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "foobar", [], ["foobar"], [1, 2, 3, 4], 0, 12, 1.5, True, False, None])
@pytest.mark.parametrize("names", [{"maxLength": 3}, False])
def test_property_names_ignores_non_objects(names, instance):
    assert jsongauge.is_valid({"propertyNames": names}, instance) is True


@pytest.mark.parametrize(
    ("names", "instance", "expected"),
    [
        (True, {"a": 1}, True),
        (False, {"": 1}, False),
        (False, {}, True),
        ({}, {"a": 1}, True),
        # The instance is the name, which is always a string, and not the value.
        ({"type": "string"}, {"1": 1}, True),
        ({"type": "integer"}, {"1": 1}, False),
        ({"maxLength": 3}, {"foo": "foobar"}, True),
        ({"const": "a"}, {"a": "b"}, True),
        ({"enum": ["a", "b"]}, {"a": 1, "c": "a"}, False),
        ({"pattern": "^a+$"}, {"a": 1, "aa": 1}, True),
        ({"pattern": "^a+$"}, {"a": 1, "ab": 1}, False),
        # Only the names of this object are checked, not those of the objects in it.
        ({"maxLength": 3}, {"foo": {"foobar": 1}}, True),
    ],
)
def test_property_names_applies_its_schema_to_the_name(names, instance, expected):
    assert jsongauge.is_valid({"propertyNames": names}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # A name is checked whether or not another keyword covers the property.
        ({**MAX_LENGTH, "properties": {"foobar": True}}, {"foobar": 1}, False),
        ({**MAX_LENGTH, "patternProperties": {"foo": True}}, {"foobar": 1}, False),
        # `propertyNames` does not cover a property for `additionalProperties`.
        ({**MAX_LENGTH, "additionalProperties": False}, {"foo": 1}, False),
        ({**MAX_LENGTH, "required": ["bar"]}, {"foo": 1}, False),
        ({"items": MAX_LENGTH}, [{"foo": 1}, {"foobar": 1}], False),
    ],
)
def test_property_names_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected


def test_property_names_checks_a_large_object_quickly():
    schema = {"propertyNames": {"maxLength": 6}}
    instance = {str(number): 1 for number in range(100_000)}
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, instance) is True
    assert jsongauge.is_valid(schema, {**instance, "1000000": 1}) is False
    assert time.perf_counter() - start < 10
