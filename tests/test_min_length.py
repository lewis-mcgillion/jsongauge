import json

import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [("foo", True), ("fo", True), ("f", False), ("", False)],
)
def test_min_length_is_an_inclusive_lower_bound(instance, expected):
    assert jsongauge.is_valid({"minLength": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", [1, 100, 1.5, True, False, None, [], ["a"], {}, {"a": "b"}])
def test_min_length_ignores_non_strings(instance):
    assert jsongauge.is_valid({"minLength": 2}, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        # One code point outside the basic plane: two UTF-16 units and four UTF-8 bytes, but length 1.
        ("\U0001f4a9", False),
        (json.loads('"\\ud83d\\udca9"'), False),
        ("\U0001f4a9\U0001f4a9", True),
        ("\u00e9", False),
        # The specification counts code points, so a letter with a combining accent has length 2.
        ("e\u0301", True),
    ],
)
def test_min_length_counts_code_points(instance, expected):
    assert jsongauge.is_valid({"minLength": 2}, instance) is expected


@pytest.mark.parametrize(
    ("min_length", "instance", "expected"),
    [(0, "", True), (2.0, "fo", True), (2.0, "f", False)],
)
def test_min_length_compares_by_value(min_length, instance, expected):
    assert jsongauge.is_valid({"minLength": min_length}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"type": "string", "minLength": 2}, 5, False),
        ({"type": "string", "minLength": 2}, "a", False),
        ({"type": "string", "minLength": 2}, "ab", True),
        ({"minLength": 2, "minimum": 3}, 1, False),
    ],
)
def test_min_length_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
