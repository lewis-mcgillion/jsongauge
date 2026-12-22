import time

import pytest

import jsongauge

SINGLE = {"dependentSchemas": {"bar": {"properties": {"foo": {"type": "integer"}, "bar": {"type": "integer"}}}}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({"foo": 1, "bar": 2}, True),
        ({"foo": "quux"}, True),
        ({"foo": "quux", "bar": 2}, False),
        ({"foo": 2, "bar": "quux"}, False),
        ({"foo": "quux", "bar": "quux"}, False),
        ({}, True),
        ({"bar": 2}, True),
        # Only the presence of the property counts, not its value.
        ({"foo": "quux", "bar": None}, False),
        ({"foo": 1, "bar": False}, False),
        # Names are compared exactly, and only the object's own top-level properties count.
        ({"foo": "quux", "Bar": 2}, True),
        ({"foo": "quux", "baz": {"bar": 2}}, True),
    ],
)
def test_dependent_schemas_applies_the_schema_when_the_property_is_present(instance, expected):
    assert jsongauge.is_valid(SINGLE, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["", "bar", "foobar", [], ["bar"], 0, 12, 1.5, True, False, None])
def test_dependent_schemas_ignores_non_objects(instance):
    # The `false` schema would reject any instance that the keyword did apply to.
    assert jsongauge.is_valid({"dependentSchemas": {"bar": False}}, instance) is True
    assert jsongauge.is_valid(SINGLE, instance) is True


@pytest.mark.parametrize(
    ("dependencies", "instance", "expected"),
    [
        ({}, {"a": 1}, True),
        ({"a": True}, {"a": 1}, True),
        ({"a": {}}, {"a": 1}, True),
        ({"a": False}, {"a": 1}, False),
        ({"a": False}, {"b": 1}, True),
        # The schema applies to the whole object, not to the value of the property.
        ({"a": {"type": "object"}}, {"a": 1}, True),
        ({"a": {"type": "integer"}}, {"a": 1}, False),
        ({"a": {"minProperties": 2}}, {"a": 1}, False),
        ({"a": {"minProperties": 2}}, {"a": 1, "b": 1}, True),
        # Every property that is present brings its own schema.
        ({"a": {"required": ["c"]}, "b": {"required": ["d"]}}, {"a": 1, "b": 1, "c": 1}, False),
        ({"a": {"required": ["c"]}, "b": {"required": ["d"]}}, {"a": 1, "b": 1, "d": 1}, False),
        ({"a": {"required": ["c"]}, "b": {"required": ["d"]}}, {"a": 1, "b": 1, "c": 1, "d": 1}, True),
        ({"a": {"required": ["c"]}, "b": {"required": ["d"]}}, {"b": 1, "d": 1}, True),
        ({"foo\tbar": {"minProperties": 2}}, {"foo\tbar": 1}, False),
        ({"foo'bar": {"required": ['foo"bar']}}, {"foo'bar": 1, 'foo"bar': 1}, True),
        # Python attributes are not properties.
        ({"keys": False}, {}, True),
    ],
)
def test_dependent_schemas_checks_every_dependency(dependencies, instance, expected):
    assert jsongauge.is_valid({"dependentSchemas": dependencies}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({**SINGLE, "required": ["bar"]}, {"foo": 1}, False),
        ({**SINGLE, "maxProperties": 1}, {"foo": 1, "bar": 2}, False),
        # `additionalProperties` sees only the `properties` beside it, in either direction.
        ({**SINGLE, "additionalProperties": False}, {"foo": 1, "bar": 2}, False),
        (
            {
                "properties": {"foo": {}},
                "dependentSchemas": {"foo": {"properties": {"bar": {}}, "additionalProperties": False}},
            },
            {"foo": 1},
            False,
        ),
        # A dependent schema can have dependent schemas of its own.
        ({"dependentSchemas": {"a": {"dependentSchemas": {"b": False}}}}, {"a": 1}, True),
        ({"dependentSchemas": {"a": {"dependentSchemas": {"b": False}}}}, {"b": 1}, True),
        ({"dependentSchemas": {"a": {"dependentSchemas": {"b": False}}}}, {"a": 1, "b": 1}, False),
        ({"items": SINGLE}, [{"foo": "quux"}, {"foo": "quux", "bar": 2}], False),
        ({"items": SINGLE}, [{"foo": "quux"}, "bar"], True),
    ],
)
def test_dependent_schemas_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected


def test_dependent_schemas_checks_a_large_object_quickly():
    names = [str(number) for number in range(100_000)]
    schema = {"dependentSchemas": {name: {"required": ["0"]} for name in names}}
    instance = dict.fromkeys(names)
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, instance) is True
    del instance["0"]
    assert jsongauge.is_valid(schema, instance) is False
    assert time.perf_counter() - start < 10
