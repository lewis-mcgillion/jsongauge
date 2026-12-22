import copy

import pytest

import jsongauge

TREE = {
    "description": "tree of nodes",
    "type": "object",
    "properties": {"meta": {"type": "string"}, "nodes": {"type": "array", "items": {"$ref": "node"}}},
}
NODE = {
    "description": "node",
    "type": "object",
    "properties": {"value": {"type": "number"}, "subtree": {"$ref": "tree"}},
}
RESOURCES = {"http://localhost:1234/tree": TREE, "http://localhost:1234/node": NODE}
INTEGER = {"type": "integer"}
STRING = {"type": "string"}


def tree(*values):
    return {"meta": "a tree", "nodes": [{"value": value} for value in values]}


@pytest.mark.parametrize(
    ("instance", "expected"),
    [
        (tree(1, 2.5), True),
        (tree(1, "x"), False),
        ({"nodes": [{"value": 1, "subtree": tree(1.1, 1.2)}, {"value": 2, "subtree": tree(2.1)}]}, True),
        ({"nodes": [{"value": 1, "subtree": tree(1.1, 1.2)}, {"value": 2, "subtree": tree("x")}]}, False),
        ({"nodes": [{"value": 1, "subtree": {"meta": 1}}]}, False),
        ({"nodes": [{"subtree": []}]}, False),
        ({"nodes": [1]}, False),
        ({}, True),
        ([], False),
        (None, False),
    ],
)
def test_two_resources_refer_to_each_other(instance, expected):
    schema, resources = {"$ref": "http://localhost:1234/tree"}, copy.deepcopy(RESOURCES)
    assert jsongauge.is_valid(schema, instance, dialect="2020-12", resources=resources) is expected
    assert resources == RESOURCES


def test_recursion_between_resources_is_not_limited_by_the_depth_of_the_instance():
    valid, invalid = tree(1), tree("x")
    for _ in range(5_000):
        valid, invalid = {"nodes": [{"subtree": valid}]}, {"nodes": [{"subtree": invalid}]}
    schema = {"$ref": "http://localhost:1234/tree"}
    # Not called inside the assertion: pytest would print the whole instance.
    results = [jsongauge.is_valid(schema, instance, resources=RESOURCES) for instance in (valid, invalid)]
    assert results == [True, False]


@pytest.mark.parametrize(
    ("base", "reference", "uri"),
    [
        ("http://a/b/c", "d", "http://a/b/d"),
        ("http://a/b/c", "../d", "http://a/d"),
        ("http://a/b/c", "/d", "http://a/d"),
        ("http://a/b/", "d#", "http://a/b/d"),
        ("http://a/b/c#", "d", "http://a/b/d"),
        ("http://a/b/c", "http://z/d", "http://z/d"),
        ("http://a/b/c", "urn:example:d", "urn:example:d"),
    ],
)
def test_a_reference_is_relative_to_the_base_uri(base, reference, uri):
    schema = {"$id": base, "$ref": reference}
    assert jsongauge.is_valid(schema, 1, resources={uri: INTEGER}) is True
    assert jsongauge.is_valid(schema, "x", resources={uri: INTEGER}) is False


def test_a_fragment_points_into_the_resource_and_its_own_references_stay_there():
    resource = {"$defs": {"a": {"items": {"$ref": "#/$defs/b"}}, "b": INTEGER}}
    schema = {"$defs": {"b": STRING}, "properties": {"x": {"$ref": "http://a/r#/$defs/a"}, "y": {"$ref": "#/$defs/b"}}}
    resources = {"http://a/r": resource}
    assert jsongauge.is_valid(schema, {"x": [1], "y": "s"}, resources=resources) is True
    assert jsongauge.is_valid(schema, {"x": ["s"]}, resources=resources) is False
    # The reference in `y` is followed after the one in `x`, and is still relative to `schema`.
    assert jsongauge.is_valid(schema, {"x": [1], "y": 1}, resources=resources) is False


def test_an_id_changes_the_base_uri_for_the_schemas_inside_it_only():
    inner = {"$id": "inner/", "items": {"$ref": "leaf"}}
    schema = {"$id": "http://a/", "properties": {"x": inner, "y": {"$ref": "leaf"}}}
    resources = {"http://a/inner/leaf": INTEGER, "http://a/leaf": STRING}
    assert jsongauge.is_valid(schema, {"x": [1], "y": "s"}, resources=resources) is True
    assert jsongauge.is_valid(schema, {"x": ["s"]}, resources=resources) is False
    assert jsongauge.is_valid(schema, {"y": 1}, resources=resources) is False


@pytest.mark.parametrize("reference", ["#", "http://a/b/", "http://a/"])
def test_a_relative_id_is_applied_once_when_a_schema_refers_to_itself(reference):
    resource = {"$id": "b/", "properties": {"again": {"$ref": reference}, "leaf": {"$ref": "leaf"}}}
    resources = {"http://a/": resource, "http://a/b/leaf": INTEGER}
    schema = {"$ref": "http://a/"}
    assert jsongauge.is_valid(schema, {"again": {"again": {"leaf": 1}}}, resources=resources) is True
    assert jsongauge.is_valid(schema, {"again": {"again": {"leaf": "x"}}}, resources=resources) is False


def test_a_resource_can_refer_back_to_the_schema_by_its_id():
    schema = {"$id": "http://a/root", "type": ["integer", "array"], "items": {"$ref": "other"}}
    resources = {"http://a/other": {"$ref": "root"}}
    assert jsongauge.is_valid(schema, [[1], 2], resources=resources) is True
    assert jsongauge.is_valid(schema, [["x"], 2], resources=resources) is False


@pytest.mark.parametrize("order", [1, -1])
def test_the_uri_of_a_resource_wins_over_the_id_of_another(order):
    pairs = [("http://a/x", INTEGER), ("http://a/y", {"$id": "http://a/x", "type": "string"})]
    resources = dict(pairs[::order])
    assert jsongauge.is_valid({"$ref": "http://a/x"}, 1, resources=resources) is True
    assert jsongauge.is_valid({"$ref": "http://a/x"}, "s", resources=resources) is False


@pytest.mark.parametrize("instance", [{}, [], "", 0, 1.5, True, None])
def test_a_resource_may_be_a_boolean_schema(instance):
    resources = {"http://a/yes": True, "http://a/no": False}
    assert jsongauge.is_valid({"$ref": "http://a/yes"}, instance, resources=resources) is True
    assert jsongauge.is_valid({"$ref": "http://a/no"}, instance, resources=resources) is False


def test_a_reference_loop_between_resources_adds_no_constraint():
    resources = {"http://a/x": {"$ref": "y"}, "http://a/y": {"$ref": "x", "type": "integer"}}
    assert jsongauge.is_valid({"$ref": "http://a/x"}, 1, resources=resources) is True
    assert jsongauge.is_valid({"$ref": "http://a/x"}, "s", resources=resources) is False


def test_one_schema_object_under_two_uris_is_not_a_loop():
    shared = {"$ref": "next"}
    resources = {"http://a/x": shared, "http://b/x": shared}
    resources |= {"http://a/next": {"$ref": "http://b/x"}, "http://b/next": INTEGER}
    assert jsongauge.is_valid({"$ref": "http://a/x"}, 1, resources=resources) is True
    assert jsongauge.is_valid({"$ref": "http://a/x"}, "s", resources=resources) is False


@pytest.mark.parametrize("reference", ["node", "http://localhost:1234/none", "http://localhost:1234/node#/$defs/x"])
@pytest.mark.parametrize("resources", [None, {}, RESOURCES])
def test_a_reference_to_an_unknown_resource_is_an_error_not_a_verdict(reference, resources):
    with pytest.raises(ValueError, match="unsupported reference"):
        jsongauge.is_valid({"$ref": reference}, 1, resources=resources)
