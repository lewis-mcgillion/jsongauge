import pytest

import jsongauge

INTEGERS = {"items": {"type": "integer"}}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([], True),
        ([1, 2, 3], True),
        ([1, "x"], False),
        (["x", 1], False),
        ([1, "x", 2], False),
        ([1, True], False),
        ([1.0], True),
    ],
)
def test_items_applies_its_schema_to_every_item(instance, expected):
    assert jsongauge.is_valid(INTEGERS, instance, dialect="2020-12") is expected


@pytest.mark.parametrize(
    "instance",
    ["", "foobar", {}, {"foo": "bar"}, {"0": "invalid", "length": 1}, 0, 1.5, True, False, None],
)
def test_items_ignores_non_arrays(instance):
    assert jsongauge.is_valid(INTEGERS, instance) is True


@pytest.mark.parametrize(
    ("items", "instance", "expected"),
    [(True, [1, "x"], True), (False, [], True), (False, [None], False), ({}, [1, "x"], True)],
)
def test_items_may_be_a_boolean_or_an_empty_schema(items, instance, expected):
    assert jsongauge.is_valid({"items": items}, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([], True), ([[], [1]], True), ([[1], [2, "x"]], False), ([1], False)],
)
def test_items_nests(instance, expected):
    assert jsongauge.is_valid({"items": {"type": "array", **INTEGERS}}, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([], True), (["x"], True), (["x", "y"], True), (["x", "y", 1], True), (["x", "y", "z"], False)],
)
def test_items_starts_after_the_prefix_items(instance, expected):
    assert jsongauge.is_valid({"prefixItems": [{}, True], **INTEGERS}, instance) is expected


@pytest.mark.parametrize(
    ("instance", "expected"),
    [([1, 2], True), ([1, "x"], False), ([1, 2, 3], False)],
)
def test_items_combines_with_other_keywords(instance, expected):
    assert jsongauge.is_valid({"maxItems": 2, **INTEGERS}, instance) is expected
