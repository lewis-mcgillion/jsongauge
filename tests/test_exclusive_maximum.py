import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(2.2, True), (2, True), (-7, True), (3.0, False), (3, False), (3.5, False), (4, False)],
)
def test_exclusive_maximum_is_a_strict_upper_bound(instance, expected):
    assert jsongauge.is_valid({"exclusiveMaximum": 3.0}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["x", "9", True, False, None, [], [9], {}, {"a": 9}])
def test_exclusive_maximum_ignores_non_numbers(instance):
    # The bound is below 0, so a boolean treated as a number would fail.
    assert jsongauge.is_valid({"exclusiveMaximum": -1}, instance) is True


@pytest.mark.parametrize(
    ("exclusive_maximum", "instance", "expected"),
    [
        (-2, -2.0001, True),
        (-2, -2, False),
        (-2, -2.0, False),
        (0, -1, True),
        (0, 0, False),
        # Exact comparison: as floats these two integers would be equal.
        (2**53 + 1, 2**53, True),
    ],
)
def test_exclusive_maximum_compares_by_value(exclusive_maximum, instance, expected):
    assert jsongauge.is_valid({"exclusiveMaximum": exclusive_maximum}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"maximum": 3, "exclusiveMaximum": 3}, 3, False),
        ({"maximum": 2, "exclusiveMaximum": 3}, 2.5, False),
        ({"maximum": 5, "exclusiveMaximum": 3}, 4, False),
        ({"exclusiveMinimum": 1, "exclusiveMaximum": 3}, 1, False),
        ({"exclusiveMinimum": 1, "exclusiveMaximum": 3}, 2, True),
        ({"type": "integer", "exclusiveMaximum": 3}, 2.5, False),
    ],
)
def test_exclusive_maximum_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
