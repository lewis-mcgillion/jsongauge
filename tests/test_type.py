import pytest

import jsongauge

# One instance of each JSON type, and the JSON types it belongs to.
CASES = [
    (1, {"integer", "number"}),
    (-7, {"integer", "number"}),
    (1.0, {"integer", "number"}),
    (1.5, {"number"}),
    ("foo", {"string"}),
    ("1", {"string"}),
    ("", {"string"}),
    ({}, {"object"}),
    ({"foo": "bar"}, {"object"}),
    ([], {"array"}),
    (["foo"], {"array"}),
    (True, {"boolean"}),
    (False, {"boolean"}),
    (None, {"null"}),
]

TYPES = ["integer", "number", "string", "object", "array", "boolean", "null"]


@pytest.mark.parametrize("name", TYPES)
@pytest.mark.parametrize(("instance", "types"), CASES)
def test_a_type_name_matches_exactly_its_instances(name, instance, types):
    assert jsongauge.is_valid({"type": name}, instance, dialect="2020-12") is (name in types)


@pytest.mark.parametrize(("instance", "types"), CASES)
def test_a_list_of_types_matches_any_of_them(instance, types):
    schema = {"type": ["integer", "string"]}
    assert jsongauge.is_valid(schema, instance) is bool(types & {"integer", "string"})


def test_an_empty_list_of_types_matches_nothing():
    assert jsongauge.is_valid({"type": []}, 1) is False


def test_a_large_float_with_no_fraction_is_an_integer():
    assert jsongauge.is_valid({"type": "integer"}, 1e300) is True


def test_a_schema_without_type_accepts_everything():
    assert jsongauge.is_valid({}, "foo") is True
