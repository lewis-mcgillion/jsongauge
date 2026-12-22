import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(2, True), (2.0, True), (5, False), ("a", False), ("2", False), (None, False), ([2], False), ({"a": 2}, False)],
)
def test_const_accepts_only_the_same_value(instance, expected):
    assert jsongauge.is_valid({"const": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("const", "instance", "expected"),
    [
        (None, None, True),
        (None, 0, False),
        (False, False, True),
        (False, 0, False),
        (0, False, False),
        (True, 1, False),
        (1, True, False),
        ("foo", "foo", True),
        ("foo", "bar", False),
        ([{"foo": "bar"}], [{"foo": "bar"}], True),
        ([1], [True], False),
        ([1, 2], 1, False),
        ({"a": 1, "b": 2}, {"b": 2.0, "a": 1}, True),
        ({"a": False}, {"a": 0}, False),
        ({}, [], False),
    ],
)
def test_const_uses_json_equality(const, instance, expected):
    assert jsongauge.is_valid({"const": const}, instance) is expected


def test_const_combines_with_other_keywords():
    assert jsongauge.is_valid({"type": "string", "const": 1}, 1) is False
    assert jsongauge.is_valid({"enum": [1, 2], "const": 1}, 2) is False
    assert jsongauge.is_valid({"enum": [1, 2], "const": 1}, 1) is True
