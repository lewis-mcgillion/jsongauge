import signal

import pytest

import jsongauge

UNIQUE = {"uniqueItems": True}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([], True),
        ([1], True),
        ([1, 2], True),
        ([1, 1], False),
        ([1, 2, 1], False),
        ([1, 2, 3, 3], False),
        ([1.0, 1.00, 1], False),
        ([0, False], True),
        ([1, True], True),
        (["foo", "bar", "baz"], True),
        (["foo", "bar", "foo"], False),
        ([{"foo": "bar"}, {"foo": "baz"}], True),
        ([{"foo": "bar"}, {"foo": "bar"}], False),
    ],
)
def test_unique_items_rejects_a_repeated_item(instance, expected):
    assert jsongauge.is_valid(UNIQUE, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    ("a", "b", "equal"),
    [
        (None, None, True),
        (True, True, True),
        (True, False, False),
        (0, -0.0, True),
        (1, -1, False),
        (1.5, 1.5, True),
        (1.5, 1, False),
        (1.5, 2.5, False),
        (10**400, 10**400, True),
        (10**400, 10**400 + 1, False),
        (2**53, 2.0**53, True),
        (2**53 + 1, 2.0**53, False),
        (float("inf"), 1, False),
        (0, None, False),
        (0, "", False),
        (1, "1", False),
        (1, "0x1", False),
        (1, [1], False),
        (1, ["0x1"], False),
        ("a", "A", False),
        ("a", ["a"], False),
        ("\u00e9", "e\u0301", False),
        ([], [], True),
        ([], {}, False),
        ([], None, False),
        ([], "", False),
        ([1, 2], [1.0, 2], True),
        ([1, 2], [2, 1], False),
        ([1], [1, 1], False),
        ([[1], 2], [[1, 2]], False),
        ([1], [True], False),
        ([[0]], [[False]], False),
        ({}, {}, True),
        ({"a": 1, "b": 2}, {"b": 2.0, "a": 1}, True),
        ({"a": 1, "b": 2}, {"a": 2, "b": 1}, False),
        ({"a": 1}, {"a": 1, "b": 2}, False),
        ({"a": None}, {}, False),
        ({"a": 1}, [["a", 1]], False),
        ({"a": False}, {"a": 0}, False),
        ({"a": [{"b": 1}]}, {"a": [{"b": 1.0}]}, True),
        ({"a": [{"b": 1}]}, {"a": [{"b": 2}]}, False),
    ],
)
def test_unique_items_uses_the_same_equality_as_const(a, b, equal):
    assert jsongauge.is_valid(UNIQUE, [a, b]) is not equal
    assert jsongauge.is_valid(UNIQUE, [b, a]) is not equal
    assert jsongauge.is_valid({"const": a}, b) is equal


@pytest.mark.parametrize("instance", ["", "aa", {}, {"a": 1, "b": 1}, 0, 11, 1.5, True, False, None])
def test_unique_items_ignores_non_arrays(instance):
    assert jsongauge.is_valid(UNIQUE, instance) is True


def test_unique_items_false_allows_repeats():
    assert jsongauge.is_valid({"uniqueItems": False}, [1, 1]) is True


def test_unique_items_combines_with_other_keywords():
    assert jsongauge.is_valid({"uniqueItems": True, "maxItems": 1}, [1, 2]) is False
    assert jsongauge.is_valid({"uniqueItems": True, "type": "object"}, [1, 2]) is False


@pytest.fixture
def deadline():
    """Fails a check that takes quadratic time, which would otherwise run for many minutes."""

    def expire(signum, frame):
        raise TimeoutError("uniqueItems did not finish in time")

    previous = signal.signal(signal.SIGALRM, expire)
    signal.alarm(20)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, previous)


@pytest.mark.parametrize(
    "make",
    [
        int,
        lambda n: n + 0.5,
        # Python gives every multiple of this modulus the same hash.
        lambda n: n * (2**61 - 1),
        str,
        lambda n: [n],
        lambda n: {"id": n},
    ],
    ids=["integers", "fractions", "colliding integers", "strings", "arrays", "objects"],
)
def test_unique_items_checks_a_large_array_quickly(deadline, make):
    items = [make(n) for n in range(100_000)]
    assert jsongauge.is_valid(UNIQUE, items) is True
    assert jsongauge.is_valid(UNIQUE, [*items, make(0)]) is False
