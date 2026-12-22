import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(1.2, True), (2, True), (1.1, False), (0.6, False), (1, False), (-3, False)],
)
def test_exclusive_minimum_is_a_strict_lower_bound(instance, expected):
    assert jsongauge.is_valid({"exclusiveMinimum": 1.1}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["x", "0", True, False, None, [], [0], {}, {"a": 0}])
def test_exclusive_minimum_ignores_non_numbers(instance):
    assert jsongauge.is_valid({"exclusiveMinimum": 1.1}, instance) is True


@pytest.mark.parametrize(
    ("bound", "instance", "expected"),
    [
        (-2, -2, False),
        (-2, -2.0, False),
        (-2, -1.9999, True),
        (0, 0, False),
        (0, 1, True),
        # Exact comparison: as floats these two integers would be equal.
        (2**53, 2**53 + 1, True),
    ],
)
def test_exclusive_minimum_compares_by_value(bound, instance, expected):
    assert jsongauge.is_valid({"exclusiveMinimum": bound}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        # Each bound applies on its own, whichever is the tighter one.
        ({"minimum": 1, "exclusiveMinimum": 1}, 1, False),
        ({"minimum": 3, "exclusiveMinimum": 1}, 2, False),
        ({"minimum": 3, "exclusiveMinimum": 1}, 3, True),
        ({"minimum": 1, "exclusiveMinimum": 3}, 3, False),
        ({"type": "integer", "exclusiveMinimum": 1}, 1.5, False),
        ({"type": "integer", "exclusiveMinimum": 1}, 2, True),
    ],
)
def test_exclusive_minimum_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
