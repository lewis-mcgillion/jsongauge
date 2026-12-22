import pytest

import jsongauge

INF = float("inf")


@pytest.mark.parametrize(
    ("instance", "expected"),
    [(10, True), (7, False), (0, True), (-4, True), (-3, False), (4.0, True), (3.0, False), (2.5, False)],
)
def test_multiple_of_an_integer(instance, expected):
    assert jsongauge.is_valid({"multipleOf": 2}, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", ["foo", "7", True, False, None, [], [7], {}, {"a": 7}])
def test_multiple_of_ignores_non_numbers(instance):
    # 1 is not a multiple of 2, so `True` treated as a number would fail.
    assert jsongauge.is_valid({"multipleOf": 2}, instance) is True


@pytest.mark.parametrize(
    ("multiple_of", "instance", "expected"),
    [
        (1.5, 4.5, True),
        (1.5, 35, False),
        # Binary floating point gets these wrong: they need the decimal values as written.
        (0.1, 0.3, True),
        (0.01, 19.99, True),
        (0.0001, 0.0075, True),
        (0.0001, 0.00751, False),
        (1e-8, 12391239123, True),
        # As a float, 2**53 + 1 would round to an even number.
        (2, 2**53 + 1, False),
        (2.0, 2**53 + 1, False),
        # The quotient overflows a float.
        (0.123456789, 1e308, False),
        (0.5, 1e308, True),
    ],
)
def test_multiple_of_is_exact(multiple_of, instance, expected):
    assert jsongauge.is_valid({"multipleOf": multiple_of}, instance) is expected


def test_multiple_of_accepts_integers_beyond_float_and_string_conversion():
    # Not parametrized: pytest cannot build an id from an integer this long.
    assert jsongauge.is_valid({"multipleOf": 2}, 10**5000) is True
    assert jsongauge.is_valid({"multipleOf": 2}, 10**5000 + 1) is False


@pytest.mark.parametrize(
    ("multiple_of", "instance", "expected"),
    [(2, INF, False), (2, -INF, False), (0.5, float("nan"), False), (INF, 0, True), (INF, 2, False), (INF, INF, False)],
)
def test_multiple_of_handles_non_finite_numbers(multiple_of, instance, expected):
    # `json.loads` returns infinity for a number too large for a float, such as `1e400`.
    assert jsongauge.is_valid({"multipleOf": multiple_of}, instance) is expected


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"multipleOf": 2, "maximum": 5}, 4, True),
        ({"multipleOf": 2, "maximum": 5}, 6, False),
        ({"multipleOf": 2, "maximum": 5}, 3, False),
        ({"type": "integer", "multipleOf": 0.5}, 1.5, False),
    ],
)
def test_multiple_of_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected
