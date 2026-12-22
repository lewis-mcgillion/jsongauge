import pytest

import jsongauge

NOT = {"not": {"type": "integer"}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        (1, False),
        (0, False),
        # A number with no fractional part is an integer.
        (1.0, False),
        (1.5, True),
        ("1", True),
        # A boolean is not a number.
        (True, True),
        (False, True),
        (None, True),
        ([1], True),
        ({"a": 1}, True),
    ],
)
def test_not_rejects_what_its_schema_accepts(instance, expected):
    assert jsongauge.is_valid(NOT, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", [{}, {"a": 1}, [], [1], "", "a", 0, 1.5, True, False, None])
def test_not_applies_to_every_json_type(instance):
    assert jsongauge.is_valid({"not": True}, instance) is False
    assert jsongauge.is_valid({"not": {}}, instance) is False
    assert jsongauge.is_valid({"not": False}, instance) is True
    assert jsongauge.is_valid({"not": {"not": {}}}, instance) is True


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # The keywords beside `not` still apply.
        ({**NOT, "maximum": 5}, 2.5, True),
        ({**NOT, "maximum": 5}, 6.5, False),
        ({**NOT, "maximum": 5}, 2, False),
        ({**NOT, "oneOf": [{"type": "string"}]}, "a", True),
        ({**NOT, "oneOf": [{"type": "string"}]}, 1.5, False),
        # `minimum` accepts what is not a number, so its negation rejects it.
        ({"not": {"minimum": 2}}, "a", False),
        ({"not": {"minimum": 2}}, 1, True),
        # Every keyword of the schema has to hold for `not` to reject.
        ({"not": {"type": "integer", "minimum": 2}}, 1, True),
        ({"not": {"type": "integer", "minimum": 2}}, 2, False),
        # A forbidden property.
        ({"properties": {"a": {"not": {}}}}, {"a": 1}, False),
        ({"properties": {"a": {"not": {}}}}, {"b": 1}, True),
        ({"items": NOT}, ["a", 1.5], True),
        ({"items": NOT}, ["a", 1], False),
    ],
)
def test_not_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
