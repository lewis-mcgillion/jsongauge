import pytest

import jsongauge

IF_THEN = {"if": {"exclusiveMaximum": 0}, "then": {"minimum": -10}}
IF_ELSE = {"if": {"exclusiveMaximum": 0}, "else": {"multipleOf": 2}}
IF_THEN_ELSE = {**IF_THEN, **IF_ELSE}

EVERY_TYPE = [{}, {"a": 1}, [], [1], "", "a", 0, 1.5, True, False, None]


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        (-1, True),
        (-10, True),
        (-10.5, False),
        (-100, False),
        # `if` fails, so `then` does not apply.
        (0, True),
        (3, True),
        # Both keywords ignore what is not a number.
        ("a", True),
        (True, True),
        (None, True),
        ([-100], True),
        ({"a": -100}, True),
    ],
)
def test_then_applies_when_if_accepts(instance, expected):
    assert jsongauge.is_valid(IF_THEN, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        (IF_ELSE, -1, True),
        (IF_ELSE, 4, True),
        (IF_ELSE, 3, False),
        (IF_THEN_ELSE, -1, True),
        (IF_THEN_ELSE, -100, False),
        (IF_THEN_ELSE, 4, True),
        (IF_THEN_ELSE, 3, False),
    ],
)
def test_else_applies_when_if_rejects(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected


@pytest.mark.parametrize("instance", EVERY_TYPE)
def test_if_then_else_applies_to_every_json_type(instance):
    assert jsongauge.is_valid({"if": True, "then": False, "else": True}, instance) is False
    assert jsongauge.is_valid({"if": {}, "then": True, "else": False}, instance) is True
    assert jsongauge.is_valid({"if": False, "then": False, "else": True}, instance) is True
    assert jsongauge.is_valid({"if": False, "then": True, "else": False}, instance) is False


@pytest.mark.parametrize("instance", EVERY_TYPE)
def test_each_keyword_alone_has_no_effect(instance):
    # The result of `if` never decides validity by itself, and `then` and `else` need an `if`.
    assert jsongauge.is_valid({"if": True}, instance) is True
    assert jsongauge.is_valid({"if": False}, instance) is True
    assert jsongauge.is_valid({"then": False}, instance) is True
    assert jsongauge.is_valid({"else": False}, instance) is True
    assert jsongauge.is_valid({"then": False, "else": False}, instance) is True


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # The keywords beside `if` still apply, whichever branch is taken.
        ({**IF_THEN, "type": "integer"}, -1.5, False),
        ({**IF_THEN, "type": "integer"}, 1.5, False),
        ({**IF_THEN, "not": {"const": -5}}, -5, False),
        ({**IF_THEN, "not": {"const": -5}}, -6, True),
        # An `if` in one subschema of `allOf` does not reach the `then` of another.
        ({"allOf": [{"if": True}, {"then": False}, {"else": False}]}, 1, True),
        ({"items": IF_THEN}, [-1, 3], True),
        ({"items": IF_THEN}, [-1, -100], False),
        ({"if": {"required": ["a"]}, "then": {"required": ["b"]}}, {"a": 1}, False),
        ({"if": {"required": ["a"]}, "then": {"required": ["b"]}}, {"a": 1, "b": 1}, True),
        ({"if": {"required": ["a"]}, "then": {"required": ["b"]}}, {"c": 1}, True),
    ],
)
def test_if_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
