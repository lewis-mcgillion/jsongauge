import time

import pytest

import jsongauge

INTEGERS = {"patternProperties": {"f.*o": {"type": "integer"}}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({"foo": 1}, True),
        ({"foo": 1, "foooooo": 2}, True),
        ({"foo": "bar", "fooooo": 2}, False),
        ({"foo": 1, "fooooo": "bar"}, False),
        ({"foo": "bar", "foooooo": "baz"}, False),
        ({"bar": "baz"}, True),
        ({}, True),
    ],
)
def test_integers_in_pattern_properties(instance, expected):
    assert jsongauge.is_valid(INTEGERS, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("patterns", "instance", "expected"),
    [
        ({}, {"a": 1}, True),
        # A pattern is not anchored, and it is case-sensitive.
        ({"b": False}, {"abc": 1}, False),
        ({"^b": False}, {"abc": 1}, True),
        ({"X_": False}, {"x_": 1}, True),
        ({"": False}, {"": 1}, False),
        # A name that several patterns match is checked against the schema of each.
        ({"a": {"type": "integer"}, "aa": {"maximum": 20}}, {"aa": 21}, False),
        ({"a": {"type": "integer"}, "aa": {"maximum": 20}}, {"aa": 1.5}, False),
        ({"a": {"type": "integer"}, "aa": {"maximum": 20}}, {"a": 21, "aa": 20}, True),
        # A property whose value is null or false is present.
        ({"a": {"type": "string"}}, {"a": None}, False),
        ({"a": {"type": "string"}}, {"a": False}, False),
        ({"a": True, "b": False}, {"a": 1}, True),
        ({"a": True, "b": False}, {"a": 1, "b": 2}, False),
        # The patterns are ECMA-262, not Python: `$` is only the end, and `\d` is ASCII.
        ({"^a$": False}, {"a\n": 1}, True),
        ({r"^\d$": False}, {"\u09ea": 1}, True),
        ({r"^\p{Letter}$": False}, {"\u00e9": 1}, False),
        ({"a": {"patternProperties": {"b": {"type": "null"}}}}, {"a": {"b": None}}, True),
        ({"a": {"patternProperties": {"b": {"type": "null"}}}}, {"a": {"b": 1}}, False),
    ],
)
def test_pattern_properties_applies_each_schema_to_the_names_it_matches(patterns, instance, expected):
    assert jsongauge.is_valid({"patternProperties": patterns}, instance) is expected


@pytest.mark.parametrize("instance", ["", "foo", [], ["foo"], [{"foo": "a"}], 0, 12, 1.5, True, False, None])
def test_pattern_properties_ignores_non_objects(instance):
    assert jsongauge.is_valid({"patternProperties": {"": False}}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [({"foo": 5}, True), ({"foo": 11}, False), ({"foo": "a"}, False), ({"fo": 1}, True), ({"fo": "a"}, False)],
)
def test_pattern_properties_applies_alongside_properties(instance, expected):
    assert jsongauge.is_valid({**INTEGERS, "properties": {"foo": {"maximum": 10}}}, instance) is expected


def test_pattern_properties_checks_a_large_object_quickly():
    instance = {f"foo{number}": 1 for number in range(100_000)}
    start = time.perf_counter()
    assert jsongauge.is_valid(INTEGERS, instance) is True
    assert jsongauge.is_valid(INTEGERS, {**instance, "foo": "x"}) is False
    assert time.perf_counter() - start < 10
