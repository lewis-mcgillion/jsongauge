import time

import pytest

import jsongauge

ESCAPED = ["foo\nbar", 'foo"bar', "foo\\bar", "foo\rbar", "foo\tbar", "foo\fbar"]


def test_required_accepts_an_object_with_every_escaped_name():
    assert jsongauge.is_valid({"required": ESCAPED}, dict.fromkeys(ESCAPED, 1), dialect="2020-12") is True


@pytest.mark.parametrize("missing", ESCAPED)
def test_required_rejects_an_object_missing_any_escaped_name(missing):
    instance = {name: 1 for name in ESCAPED if name != missing}
    assert jsongauge.is_valid({"required": ESCAPED}, instance, dialect="2020-12") is False


@pytest.mark.parametrize(
    ("required", "instance", "expected"),
    [
        ([], {}, True),
        (["a"], {}, False),
        (["a"], {"a": 1, "b": 2}, True),
        (["a"], {"b": 2}, False),
        # Only the presence of the property counts, not its value.
        (["a"], {"a": None}, True),
        (["a"], {"a": False}, True),
        # Names are compared exactly.
        (["a"], {"A": 1}, False),
        (["foo\nbar"], {"foo\\nbar": 1}, False),
        (["\u00e9"], {"e\u0301": 1}, False),
        # Only the object's own top-level properties count, and Python attributes are not properties.
        (["a"], {"b": {"a": 1}}, False),
        (["keys", "__class__"], {}, False),
        (["__proto__"], {"__proto__": 1}, True),
    ],
)
def test_required_needs_every_name_as_a_property(required, instance, expected):
    assert jsongauge.is_valid({"required": required}, instance) is expected


@pytest.mark.parametrize("instance", ["", "b", [], ["b"], 0, 1, 1.5, True, False, None])
def test_required_ignores_non_objects(instance):
    assert jsongauge.is_valid({"required": ["a"]}, instance) is True


@pytest.mark.parametrize(
    ("schema", "instance", "expected"),
    [
        ({"type": "object", "required": ["a"]}, [], False),
        ({"type": "object", "required": ["a"]}, {"a": 1}, True),
        ({"items": {"required": ["a"]}}, [{"a": 1}, {}], False),
        ({"items": {"required": ["a"]}}, [{"a": 1}, 1], True),
    ],
)
def test_required_combines_with_other_keywords(schema, instance, expected):
    assert jsongauge.is_valid(schema, instance) is expected


def test_required_checks_a_large_object_quickly():
    names = [str(number) for number in range(100_000)]
    instance = dict.fromkeys(names)
    start = time.perf_counter()
    assert jsongauge.is_valid({"required": names}, instance) is True
    assert jsongauge.is_valid({"required": [*names, "missing"]}, instance) is False
    assert time.perf_counter() - start < 20
