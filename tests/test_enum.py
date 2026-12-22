import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(1, True), (2, True), (3, True), (1.0, True), (4, False), (0, False), (True, False), ("1", False), (None, False)],
)
def test_simple_enum(instance, expected):
    assert jsongauge.is_valid({"enum": [1, 2, 3]}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("enum", "instance", "expected"),
    [
        ([False], 0, False),
        ([0], False, False),
        ([True], 1, False),
        ([1], True, False),
        ([0.0], 0, True),
        ([False], False, True),
        ([None], None, True),
        ([None], 0, False),
        (["foo"], "foo", True),
        (["foo"], "bar", False),
        ([[False]], [0], False),
        ([[0]], [0.0], True),
        ([[1, 2]], [1, 2], True),
        ([[1, 2]], [2, 1], False),
        ([[1, 2]], [1], False),
        ([{"a": False}], {"a": 0}, False),
        ([{"a": 1}], {"a": 1.0}, True),
        ([{"a": 1}], {"a": 1, "b": 2}, False),
        ([{"a": 1}], {"b": 1}, False),
        ([{}], [], False),
        ([[]], {}, False),
        ([], 1, False),
    ],
)
def test_enum_uses_json_equality(enum, instance, expected):
    assert jsongauge.is_valid({"enum": enum}, instance) is expected


def test_enum_combines_with_type():
    assert jsongauge.is_valid({"type": "string", "enum": [1]}, 1) is False
