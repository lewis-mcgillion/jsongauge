import json

import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [("", True), ("f", True), ("fo", True), ("foo", False)],
)
def test_max_length_is_an_inclusive_upper_bound(instance, expected):
    assert jsongauge.is_valid({"maxLength": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    "instance",
    [3, 100, 3.5, True, False, None, ["a", "b", "c"], {"a": 1, "b": 2, "c": 3}],
)
def test_max_length_ignores_non_strings(instance):
    assert jsongauge.is_valid({"maxLength": 2}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        # Two code points outside the basic plane: four UTF-16 units and eight UTF-8 bytes, but length 2.
        ("\U0001f4a9\U0001f4a9", True),
        (json.loads('"\\ud83d\\udca9\\ud83d\\udca9"'), True),
        ("\U0001f4a9\U0001f4a9\U0001f4a9", False),
        # The specification counts code points, so two letters with one combining accent have length 3.
        ("e\u0301", True),
        ("e\u0301a", False),
    ],
)
def test_max_length_counts_code_points(instance, expected):
    assert jsongauge.is_valid({"maxLength": 2}, instance) is expected


@pytest.mark.parametrize(
    ("max_length", "instance", "expected"),
    [(0, "", True), (0, "f", False), (2.0, "fo", True), (2.0, "foo", False)],
)
def test_max_length_compares_by_value(max_length, instance, expected):
    assert jsongauge.is_valid({"maxLength": max_length}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"type": "string", "maxLength": 2}, 5, False),
        ({"minLength": 2, "maxLength": 3}, "a", False),
        ({"minLength": 2, "maxLength": 3}, "abc", True),
        ({"minLength": 2, "maxLength": 3}, "abcd", False),
    ],
)
def test_max_length_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
