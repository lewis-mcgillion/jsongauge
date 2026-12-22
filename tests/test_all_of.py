import pytest

import jsongauge

ALL_OF = {
    "allOf": [
        {"properties": {"bar": {"type": "integer"}}, "required": ["bar"]},
        {"properties": {"foo": {"type": "string"}}, "required": ["foo"]},
    ]
}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ({"foo": "baz", "bar": 2}, True),
        ({"foo": "baz"}, False),
        ({"bar": 2}, False),
        ({"foo": "baz", "bar": "quux"}, False),
        ({"foo": 1, "bar": 2}, False),
        ({}, False),
        ({"foo": "baz", "bar": 2, "other": None}, True),
    ],
)
def test_all_of_requires_every_schema_to_accept_the_object(instance, expected):
    assert jsongauge.is_valid(ALL_OF, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", [{}, {"a": 1}, [], [1], "", "a", 0, 1.5, True, False, None])
def test_all_of_applies_to_every_json_type(instance):
    assert jsongauge.is_valid({"allOf": [True, {}]}, instance) is True
    assert jsongauge.is_valid({"allOf": [True, False]}, instance) is False
    assert jsongauge.is_valid({"allOf": [False, True]}, instance) is False
    assert jsongauge.is_valid({"allOf": [False]}, instance) is False


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"allOf": [{"maximum": 30}, {"minimum": 20}]}, 25, True),
        ({"allOf": [{"maximum": 30}, {"minimum": 20}]}, 35, False),
        ({"allOf": [{"maximum": 30}, {"minimum": 20}]}, 15, False),
        # The keywords beside `allOf` still apply.
        ({"allOf": [{"minimum": 20}], "maximum": 30}, 25, True),
        ({"allOf": [{"minimum": 20}], "maximum": 30}, 35, False),
        ({**ALL_OF, "required": ["baz"]}, {"foo": "a", "bar": 2}, False),
        # `additionalProperties` sees only the `properties` beside it, in either direction.
        ({**ALL_OF, "additionalProperties": False}, {"foo": "a", "bar": 2}, False),
        ({"properties": {"a": {}}, "allOf": [{"additionalProperties": False}]}, {"a": 1}, False),
        # `items` skips only the `prefixItems` beside it, and not one inside `allOf`.
        ({"allOf": [{"prefixItems": [{}]}], "items": {"type": "integer"}}, ["a", 1], False),
        ({"allOf": [{"allOf": [{"type": "null"}]}]}, None, True),
        ({"allOf": [{"allOf": [{"type": "null"}]}]}, 1, False),
        ({"items": ALL_OF}, [{"foo": "a", "bar": 2}, {"foo": "a"}], False),
    ],
)
def test_all_of_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
