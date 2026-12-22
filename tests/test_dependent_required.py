import time

import pytest

import jsongauge

SINGLE = {"dependentRequired": {"bar": ["foo"]}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({}, True),
        ({"foo": 1}, True),
        ({"foo": 1, "bar": 2}, True),
        ({"bar": 2}, False),
        ({"baz": 1}, True),
        # Only the presence of either property counts, not its value.
        ({"bar": None}, False),
        ({"bar": False}, False),
        ({"foo": None, "bar": 2}, True),
        ({"foo": False, "bar": None}, True),
        # Names are compared exactly, and only the object's own top-level properties count.
        ({"Bar": 2}, True),
        ({"Foo": 1, "bar": 2}, False),
        ({"bar": {"foo": 1}}, False),
        ({"baz": {"bar": 2}}, True),
    ],
)
def test_dependent_required_needs_the_dependency_when_the_property_is_present(instance, expected):
    assert jsongauge.is_valid(SINGLE, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "bar", [], ["bar"], 0, 12, 1.5, True, False, None])
def test_dependent_required_ignores_non_objects(instance):
    assert jsongauge.is_valid(SINGLE, instance) is True


@pytest.mark.parametrize(
    ("dependencies", "instance", "expected"),
    [
        ({}, {"a": 1}, True),
        ({"a": []}, {"a": 1}, True),
        ({"a": ["a"]}, {"a": 1}, True),
        # Every name in the list is needed.
        ({"a": ["b", "c"]}, {"a": 1, "b": 1, "c": 1}, True),
        ({"a": ["b", "c"]}, {"a": 1, "b": 1}, False),
        ({"a": ["b", "c"]}, {"a": 1, "c": 1}, False),
        ({"a": ["b", "c"]}, {"b": 1}, True),
        # Every property that is present brings its own list.
        ({"a": ["c"], "b": ["d"]}, {"a": 1, "b": 1, "c": 1}, False),
        ({"a": ["c"], "b": ["d"]}, {"a": 1, "b": 1, "d": 1}, False),
        ({"a": ["c"], "b": ["d"]}, {"b": 1, "d": 1}, True),
        # A dependency can have dependencies of its own.
        ({"a": ["b"], "b": ["c"]}, {"a": 1, "b": 1}, False),
        ({"foo\nbar": ['foo"bar']}, {"foo\nbar": 1}, False),
        ({"foo\nbar": ['foo"bar']}, {"foo\nbar": 1, 'foo"bar': 1}, True),
        # Python attributes are not properties.
        ({"keys": ["a"]}, {}, True),
        ({"a": ["keys"]}, {"a": 1}, False),
    ],
)
def test_dependent_required_checks_every_dependency(dependencies, instance, expected):
    assert jsongauge.is_valid({"dependentRequired": dependencies}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({**SINGLE, "required": ["bar"]}, {"foo": 1}, False),
        ({**SINGLE, "maxProperties": 1}, {"foo": 1, "bar": 2}, False),
        # `dependentRequired` does not cover a property for `additionalProperties`.
        ({**SINGLE, "additionalProperties": False}, {"foo": 1, "bar": 2}, False),
        ({"items": SINGLE}, [{"foo": 1}, {"bar": 2}], False),
        ({"items": SINGLE}, [{"foo": 1}, "bar"], True),
    ],
)
def test_dependent_required_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected


def test_dependent_required_checks_a_large_object_quickly():
    names = [str(number) for number in range(100_000)]
    schema = {"dependentRequired": {**{name: ["0"] for name in names}, "0": names}}
    instance = dict.fromkeys(names)
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, instance) is True
    del instance["99999"]
    assert jsongauge.is_valid(schema, instance) is False
    assert time.perf_counter() - start < 10
