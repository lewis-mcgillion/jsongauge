import pytest

import jsongauge

ONE_OF = {"oneOf": [{"type": "integer"}, {"minimum": 2}]}
COMBINED = {"allOf": [{"multipleOf": 2}], "anyOf": [{"multipleOf": 3}], "oneOf": [{"multipleOf": 5}]}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(1, False), (5, False), (3, False), (15, False), (2, False), (10, False), (6, False), (30, True)],
)
def test_all_of_any_of_and_one_of_must_each_accept_the_instance(instance, expected):
    assert jsongauge.is_valid(COMBINED, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        (1, True),
        (2.5, True),
        # Both schemas accept it.
        (3, False),
        (1.5, False),
        # `minimum` ignores what is not a number, so only the second schema accepts it.
        ("a", True),
        (None, True),
        (True, True),
    ],
)
def test_one_of_requires_exactly_one_schema_to_accept_the_instance(instance, expected):
    assert jsongauge.is_valid(ONE_OF, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", [{}, {"a": 1}, [], [1], "", "a", 0, 1.5, True, False, None])
def test_one_of_applies_to_every_json_type(instance):
    assert jsongauge.is_valid({"oneOf": [True]}, instance) is True
    assert jsongauge.is_valid({"oneOf": [True, False, False]}, instance) is True
    assert jsongauge.is_valid({"oneOf": [False, False, {}]}, instance) is True
    assert jsongauge.is_valid({"oneOf": [False, False]}, instance) is False
    assert jsongauge.is_valid({"oneOf": [True, False, True]}, instance) is False
    assert jsongauge.is_valid({"oneOf": [True, True, True]}, instance) is False


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # The keywords beside `oneOf` still apply.
        ({**ONE_OF, "maximum": 5}, 2.5, True),
        ({**ONE_OF, "maximum": 5}, 6.5, False),
        ({"oneOf": [{"required": ["a"]}, {"required": ["b"]}]}, {"b": 1}, True),
        ({"oneOf": [{"required": ["a"]}, {"required": ["b"]}]}, {"a": 1, "b": 1}, False),
        # `additionalProperties` does not see the `properties` inside `oneOf`.
        ({"oneOf": [{"properties": {"a": {}}}], "additionalProperties": False}, {"a": 1}, False),
        ({"oneOf": [{"oneOf": [{"type": "null"}]}]}, None, True),
        ({"oneOf": [{"oneOf": [{"type": "null"}]}]}, 1, False),
        ({"items": ONE_OF}, [1, 2.5], True),
        ({"items": ONE_OF}, [1, 3], False),
    ],
)
def test_one_of_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
