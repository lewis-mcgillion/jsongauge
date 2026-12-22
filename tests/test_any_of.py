import pytest

import jsongauge

ANY_OF = {"anyOf": [{"type": "integer"}, {"minimum": 2}]}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        (1, True),
        (2.5, True),
        (3, True),
        (1.5, False),
        # `minimum` ignores what is not a number, so the second schema accepts it.
        ("a", True),
        (None, True),
        (True, True),
    ],
)
def test_any_of_requires_one_schema_to_accept_the_instance(instance, expected):
    assert jsongauge.is_valid(ANY_OF, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", [{}, {"a": 1}, [], [1], "", "a", 0, 1.5, True, False, None])
def test_any_of_applies_to_every_json_type(instance):
    assert jsongauge.is_valid({"anyOf": [True, True]}, instance) is True
    assert jsongauge.is_valid({"anyOf": [True, False]}, instance) is True
    assert jsongauge.is_valid({"anyOf": [False, {}]}, instance) is True
    assert jsongauge.is_valid({"anyOf": [False, False]}, instance) is False
    assert jsongauge.is_valid({"anyOf": [False]}, instance) is False


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # The keywords beside `anyOf` still apply.
        ({**ANY_OF, "maximum": 5}, 3, True),
        ({**ANY_OF, "maximum": 5}, 6, False),
        ({"type": "string", "anyOf": [{"maxLength": 2}, {"minLength": 4}]}, "abc", False),
        ({"type": "string", "anyOf": [{"maxLength": 2}, {"minLength": 4}]}, "abcd", True),
        ({**ANY_OF, "allOf": [{"maximum": 5}]}, 1.5, False),
        ({**ANY_OF, "allOf": [{"maximum": 5}]}, 6, False),
        ({"anyOf": [{"required": ["a"]}, {"required": ["b"]}]}, {"b": 1}, True),
        ({"anyOf": [{"required": ["a"]}, {"required": ["b"]}]}, {"c": 1}, False),
        # `additionalProperties` does not see the `properties` inside `anyOf`.
        ({"anyOf": [{"properties": {"a": {}}}], "additionalProperties": False}, {"a": 1}, False),
        ({"anyOf": [{"anyOf": [{"type": "null"}]}]}, None, True),
        ({"anyOf": [{"anyOf": [{"type": "null"}]}]}, 1, False),
        ({"items": ANY_OF}, [1, 2.5], True),
        ({"items": ANY_OF}, [1, 1.5], False),
    ],
)
def test_any_of_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
