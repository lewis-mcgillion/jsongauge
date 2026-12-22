import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(2.6, True), (3.0, True), (3, True), (-7, True), (3.5, False), (4, False)],
)
def test_maximum_is_an_inclusive_upper_bound(instance, expected):
    assert jsongauge.is_valid({"maximum": 3.0}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["x", "9", True, False, None, [], [9], {}, {"a": 9}])
def test_maximum_ignores_non_numbers(instance):
    # The bound is below 0, so a boolean treated as a number would fail.
    assert jsongauge.is_valid({"maximum": -1}, instance) is True


@pytest.mark.parametrize(
    ("maximum", "instance", "expected"),
    [
        (-2, -2, True),
        (-2, -2.0, True),
        (-2, -1.9999, False),
        (0, 0, True),
        (0, 1, False),
        # Exact comparison: as floats these two integers would be equal.
        (2**53, 2**53 + 1, False),
    ],
)
def test_maximum_compares_by_value(maximum, instance, expected):
    assert jsongauge.is_valid({"maximum": maximum}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"minimum": 1, "maximum": 3}, 0, False),
        ({"minimum": 1, "maximum": 3}, 2, True),
        ({"minimum": 1, "maximum": 3}, 4, False),
        ({"exclusiveMinimum": 3, "maximum": 3}, 3, False),
        ({"type": "integer", "maximum": 3}, 2.5, False),
        ({"type": "integer", "maximum": 3}, 3, True),
    ],
)
def test_maximum_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
