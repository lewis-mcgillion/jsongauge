import time

import pytest

import jsongauge

INTEGER_THEN_STRING = {"prefixItems": [{"type": "integer"}, {"type": "string"}]}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([1, "foo"], True),
        (["foo", 1], False),
        ([1, 2], False),
        (["foo", "bar"], False),
        ([1], True),
        (["foo"], False),
        ([1, "foo", True], True),
        ([1, 2, True], False),
        ([], True),
        ([True, "foo"], False),
        ([1.0, "foo"], True),
    ],
)
def test_prefix_items_applies_each_schema_to_the_item_at_its_position(instance, expected):
    assert jsongauge.is_valid(INTEGER_THEN_STRING, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    "instance",
    ["", "foobar", {}, {"0": "invalid", "1": "valid", "length": 2}, 0, 1.5, True, False, None],
)
def test_prefix_items_ignores_non_arrays(instance):
    assert jsongauge.is_valid(INTEGER_THEN_STRING, instance) is True


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([], True), ([1], True), ([1, "x"], False), ([1, "x", 2], False)],
)
def test_prefix_items_may_hold_boolean_schemas(instance, expected):
    assert jsongauge.is_valid({"prefixItems": [True, False]}, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([], True), ([[]], True), ([[1, "x"]], True), ([["x", 1]], False), ([1], False)],
)
def test_prefix_items_nests(instance, expected):
    schema = {"prefixItems": [{"type": "array", **INTEGER_THEN_STRING}]}
    assert jsongauge.is_valid(schema, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([1, "x"], True), ([1, "x", None], True), ([1, "x", 2], False), (["x", "x", None], False), ([1, None], False)],
)
def test_prefix_items_combines_with_items(instance, expected):
    assert jsongauge.is_valid({**INTEGER_THEN_STRING, "items": {"type": "null"}}, instance) is expected


def test_prefix_items_checks_a_large_array_quickly():
    size = 100_000
    schema = {"prefixItems": [{"type": "integer"}] * size}
    start = time.perf_counter()
    assert jsongauge.is_valid(schema, list(range(size))) is True
    assert jsongauge.is_valid(schema, [*range(size - 1), "x"]) is False
    assert time.perf_counter() - start < 10
