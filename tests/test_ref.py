import time

import pytest

import jsongauge

ITEM = {"$ref": "#/$defs/item"}
SUB_ITEM = {"$ref": "#/$defs/sub-item"}
ITEMS_AND_SUBITEMS = {
    "$defs": {
        "item": {"type": "array", "items": False, "prefixItems": [SUB_ITEM, SUB_ITEM]},
        "sub-item": {"type": "object", "required": ["foo"]},
    },
    "type": "array",
    "items": False,
    "prefixItems": [ITEM, ITEM, ITEM],
}
FOO = {"foo": None}
ROOT = {"$ref": "#"}
# Well past Python's default recursion limit of 1000.
DEPTH = 5_000


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        ([[FOO, FOO], [FOO, FOO], [FOO, FOO]], True),
        ([[FOO, FOO], [FOO, FOO], [FOO, FOO], [FOO, FOO]], False),
        ([[FOO, FOO, FOO], [FOO, FOO], [FOO, FOO]], False),
        ([FOO, [FOO, FOO], [FOO, FOO]], False),
        ([[{}, FOO], [FOO, FOO], [FOO, FOO]], False),
        ([[[FOO], FOO], [FOO, FOO], [FOO, FOO]], False),
        ([[FOO], [FOO]], True),
        ([], True),
        ({}, False),
    ],
)
def test_references_apply_to_items_and_subitems(instance, expected):
    assert jsongauge.is_valid(ITEMS_AND_SUBITEMS, instance, dialect="2020-12") is expected


@pytest.mark.parametrize("instance", [{}, {"a": 1}, [], [1], "", "a", 0, 1.5, True, False, None])
def test_ref_applies_to_every_json_type_and_defs_to_none(instance):
    assert jsongauge.is_valid({"$defs": {"no": False}, "$ref": "#/$defs/no"}, instance) is False
    assert jsongauge.is_valid({"$defs": {"yes": True}, "$ref": "#/$defs/yes"}, instance) is True
    assert jsongauge.is_valid({"$defs": {"no": False}}, instance) is True


@pytest.mark.parametrize(
    ("pointer", "name"),
    [
        ("a~1b", "a/b"),
        ("a~0b", "a~b"),
        ("a~01b", "a~1b"),
        ("a%25b", "a%b"),
        ("a%22b", 'a"b'),
        ("%C3%A9", "é"),
        ("", ""),
        ("0", "0"),
    ],
)
def test_ref_decodes_its_json_pointer(pointer, name):
    schema = {"$defs": {name: {"type": "integer"}}, "$ref": f"#/$defs/{pointer}"}
    assert jsongauge.is_valid(schema, 1) is True
    assert jsongauge.is_valid(schema, "x") is False


@pytest.mark.parametrize(("instance", "expected"), [([1, 2], True), ([1, "x"], False), (["x", 1], False)])
def test_ref_points_into_an_array(instance, expected):
    schema = {"prefixItems": [{"type": "integer"}, {"$ref": "#/prefixItems/0"}]}
    assert jsongauge.is_valid(schema, instance) is expected


@pytest.mark.parametrize(("instance", "expected"), [(5, True), (50, False), ("x", False)])
def test_ref_combines_with_the_keywords_beside_it(instance, expected):
    schema = {"$defs": {"int": {"type": "integer"}}, "$ref": "#/$defs/int", "maximum": 10}
    assert jsongauge.is_valid(schema, instance) is expected


def test_ref_as_a_property_name_or_a_value_is_not_a_reference():
    schema = {"properties": {"$ref": {"type": "string"}}}
    assert jsongauge.is_valid(schema, {"$ref": "a"}) is True
    assert jsongauge.is_valid(schema, {"$ref": 2}) is False
    assert jsongauge.is_valid({"const": {"$ref": "#/a"}}, {"$ref": "#/a"}) is True


def test_ref_starts_at_the_nearest_schema_with_an_id():
    inner = {"$id": "http://localhost/b", "$defs": {"x": {"type": "string"}}, "items": {"$ref": "#/$defs/x"}}
    schema = {"$defs": {"x": {"type": "integer"}}, "properties": {"b": inner, "x": {"$ref": "#/$defs/x"}}}
    assert jsongauge.is_valid(schema, {"b": ["s"], "x": 1}) is True
    assert jsongauge.is_valid(schema, {"b": [1]}) is False
    assert jsongauge.is_valid(schema, {"x": "s"}) is False


@pytest.mark.parametrize(
    "reference",
    ["#/$defs/b", "#/type/x", "#/prefixItems/1", "#/prefixItems/00", "#/prefixItems/-1", "#/type", "#a", "other#"],
)
def test_a_reference_that_finds_no_schema_is_an_error_not_a_verdict(reference):
    schema = {"$defs": {"a": True}, "type": "integer", "prefixItems": [True], "$ref": reference}
    with pytest.raises(ValueError, match="unsupported reference"):
        jsongauge.is_valid(schema, 1)


@pytest.mark.parametrize("reference", ["#", ""])
@pytest.mark.parametrize(
    ("instance", "expected"),
    [({"foo": False}, True), ({"foo": {"foo": False}}, True), ({"bar": 1}, False), ({"foo": {"bar": 1}}, False)],
)
def test_ref_to_the_root_recurses(reference, instance, expected):
    schema = {"properties": {"foo": {"$ref": reference}}, "additionalProperties": False}
    assert jsongauge.is_valid(schema, instance) is expected


@pytest.mark.parametrize(
    ("schema", "wrap"),
    [
        ({"properties": {"a": ROOT}}, lambda x: {"a": x}),
        ({"patternProperties": {"a": ROOT}}, lambda x: {"a": x}),
        ({"additionalProperties": ROOT}, lambda x: {"a": x}),
        ({"dependentSchemas": {"a": {"properties": {"a": ROOT}}}}, lambda x: {"a": x}),
        ({"items": ROOT}, lambda x: [x]),
        ({"prefixItems": [ROOT]}, lambda x: [x]),
        ({"contains": ROOT}, lambda x: [x]),
        ({"items": {"allOf": [ROOT]}}, lambda x: [x]),
        ({"items": {"anyOf": [False, ROOT]}}, lambda x: [x]),
        ({"items": {"oneOf": [False, ROOT]}}, lambda x: [x]),
        ({"items": {"not": {"not": ROOT}}}, lambda x: [x]),
        ({"items": {"if": ROOT, "else": False}}, lambda x: [x]),
    ],
)
def test_recursion_is_not_limited_by_the_depth_of_the_instance(schema, wrap):
    schema = {**schema, "type": ["array", "object", "integer"]}
    valid, invalid = 1, "x"
    for _ in range(DEPTH):
        valid, invalid = wrap(valid), wrap(invalid)
    # Not called inside the assertion: pytest would print the whole instance.
    results = jsongauge.is_valid(schema, valid), jsongauge.is_valid(schema, invalid)
    assert results == (True, False)


def test_a_long_chain_of_references_is_followed():
    links = {f"d{i}": {"$ref": f"#/$defs/d{i + 1}"} for i in range(DEPTH)}
    schema = {"$defs": {**links, f"d{DEPTH}": {"type": "integer"}}, "$ref": "#/$defs/d0"}
    results = jsongauge.is_valid(schema, 1), jsongauge.is_valid(schema, "x")
    assert results == (True, False)


@pytest.mark.parametrize(("instance", "expected"), [(1, True), ("x", False)])
def test_a_reference_loop_adds_no_constraint(instance, expected):
    schema = {"$defs": {"a": {"$ref": "#/$defs/b"}, "b": {"$ref": "#/$defs/a"}}, "$ref": "#/$defs/a", "type": "integer"}
    assert jsongauge.is_valid(schema, instance) is expected
    assert jsongauge.is_valid({"$ref": "#", "type": "integer"}, instance) is expected


def test_a_second_use_of_a_schema_on_one_instance_is_not_a_loop():
    integer = {"$ref": "#/$defs/int"}
    schema = {"$defs": {"int": {"type": "integer"}}, "anyOf": [integer, integer]}
    assert jsongauge.is_valid(schema, 1) is True
    assert jsongauge.is_valid(schema, "x") is False


def test_ref_checks_a_large_array_quickly():
    schema = {"$defs": {"int": {"type": "integer"}}, "items": {"$ref": "#/$defs/int"}}
    items = list(range(100_000))
    start = time.perf_counter()
    results = jsongauge.is_valid(schema, items), jsongauge.is_valid(schema, [*items, "x"])
    assert results == (True, False)
    assert time.perf_counter() - start < 20
