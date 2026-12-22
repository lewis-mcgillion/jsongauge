import pytest

import jsongauge


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(2.6, True), (1.1, True), (0.6, False), (2, True), (1, False), (-3, False)],
)
def test_minimum_is_an_inclusive_lower_bound(instance, expected):
    assert jsongauge.is_valid({"minimum": 1.1}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["x", "0", True, False, None, [], [0], {}, {"a": 0}])
def test_minimum_ignores_non_numbers(instance):
    assert jsongauge.is_valid({"minimum": 1.1}, instance) is True


@pytest.mark.parametrize(
    ("minimum", "instance", "expected"),
    [
        (-2, -2, True),
        (-2, -2.0, True),
        (-2, -2.0001, False),
        (-2, 0, True),
        (0, -1, False),
        # Exact comparison: as floats these two integers would be equal.
        (2**53 + 1, 2**53, False),
    ],
)
def test_minimum_compares_by_value(minimum, instance, expected):
    assert jsongauge.is_valid({"minimum": minimum}, instance) is expected


def test_minimum_combines_with_other_keywords():
    assert jsongauge.is_valid({"type": "integer", "minimum": 1}, 1.5) is False
    assert jsongauge.is_valid({"type": "integer", "minimum": 1}, 0) is False
    assert jsongauge.is_valid({"type": "integer", "minimum": 1}, 1) is True
