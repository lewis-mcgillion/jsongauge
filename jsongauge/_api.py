"""The public entry point. Its signature is the contract in docs/api.md."""

import math
import re
from collections.abc import Generator, Iterable, Mapping
from fractions import Fraction
from typing import Any
from urllib.parse import unquote, urljoin

from jsongauge._regex import compile_pattern

#: The dialects `is_valid` accepts, oldest first.
DIALECTS: tuple[str, ...] = ("2020-12",)

#: A check that yields a schema and an instance, is sent whether they are valid, and returns its own result.
_Check = Generator[tuple[Any, Any], bool, bool]

#: What a reference is relative to: a base URI, and the schema that has it.
_Scope = tuple[str, Any]


def is_valid(
    schema: Any,
    instance: Any,
    *,
    dialect: str = "2020-12",
    resources: Mapping[str, Any] | None = None,
    format_assertion: bool = False,
) -> bool:
    """Whether `instance` is valid against `schema`. See docs/api.md."""
    if dialect not in DIALECTS:
        raise ValueError(f"unsupported dialect: {dialect!r}")
    return _validate(schema, instance, _documents(schema, resources or {}))


def _validate(schema: Any, instance: Any, documents: dict[str, _Scope]) -> bool:
    """Whether `instance` is valid against `schema` in the 2020-12 dialect.

    A recursive `$ref` goes as deep as the instance does, so the checks in progress are on a list and not on Python's
    call stack, which has a limit.
    """
    stack: list[tuple[_Check, _Scope, tuple[int, int, str]]] = []
    active: set[tuple[int, int, str]] = set()
    scope = documents[""]
    while True:
        if isinstance(schema, str):
            schema, scope = _resolve(schema, scope, documents)
        # A `$ref` is relative to the nearest enclosing schema with an `$id`. The scope at that schema has it already.
        if schema is not scope[1] and isinstance(schema, dict) and "$id" in schema:
            scope = _base(scope[0], schema), schema
        # The same schema object may be in use under two base URIs, where its references differ.
        key = id(schema), id(instance), scope[0]
        if key in active:
            # A reference loop came back to a check that is still in progress. It adds no constraint.
            result = True
        else:
            active.add(key)
            stack.append((_check(schema, instance), scope, key))
            result = None
        while True:
            check, scope, key = stack[-1]
            try:
                schema, instance = check.send(result)
                break
            except StopIteration as stop:
                result = stop.value
            stack.pop()
            active.remove(key)
            if not stack:
                return result


def _base(uri: str, schema: Any) -> str:
    """The base URI of `schema` when `uri` is the one around it: its `$id`, which may be relative to `uri`."""
    if isinstance(schema, dict) and "$id" in schema:
        return urljoin(uri, schema["$id"].partition("#")[0])
    return uri


def _documents(schema: Any, resources: Mapping[str, Any]) -> dict[str, _Scope]:
    """The scope at the top of each document, by URI. `schema` is at the empty URI."""
    documents: dict[str, _Scope] = {}
    for uri, document in [*resources.items(), ("", schema)]:
        scope = _base(uri, document), document
        # A document is also found by its `$id`, unless that is the URI of another one.
        documents.setdefault(scope[0], scope)
        documents[uri] = scope
    return documents


def _resolve(reference: str, scope: _Scope, documents: dict[str, _Scope]) -> tuple[Any, _Scope]:
    """The schema that `reference` names, a document or a JSON Pointer into one, and the scope it is in."""
    uri, _, fragment = reference.partition("#")
    uri = urljoin(scope[0], uri)
    if uri != scope[0]:
        scope = documents.get(uri, (uri, None))
    first, *tokens = unquote(fragment).split("/")
    target = None if first else scope[1]
    for token in tokens:
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(target, dict):
            target = target.get(token)
        elif isinstance(target, list) and re.fullmatch("0|[1-9][0-9]*", token) and int(token) < len(target):
            target = target[int(token)]
        else:
            target = None
    if not isinstance(target, (dict, bool)):
        raise ValueError(f"unsupported reference: {reference!r}")
    return target, scope


def _all(pairs: Iterable[tuple[Any, Any]]) -> _Check:
    """Whether every pair of a schema and an instance is valid. It stops at the first that is not."""
    for pair in pairs:
        if not (yield pair):
            return False
    return True


def _check(schema: Any, instance: Any) -> _Check:
    """Whether `instance` is valid against `schema`.

    It yields each subschema, or the text of a reference to one, with the instance to apply it to. `_validate` sends
    back whether that is valid.
    """
    # A boolean schema: `true` accepts every instance and `false` rejects every instance.
    if schema is True or schema is False:
        return schema
    if "type" in schema:
        types = schema["type"]
        if isinstance(types, str):
            types = [types]
        if not any(_is_type(instance, name) for name in types):
            return False
    if "enum" in schema and not any(_equal(instance, value) for value in schema["enum"]):
        return False
    if "const" in schema and not _equal(instance, schema["const"]):
        return False
    if "minimum" in schema and _is_type(instance, "number") and instance < schema["minimum"]:
        return False
    if "exclusiveMinimum" in schema and _is_type(instance, "number") and instance <= schema["exclusiveMinimum"]:
        return False
    if "maximum" in schema and _is_type(instance, "number") and instance > schema["maximum"]:
        return False
    if "exclusiveMaximum" in schema and _is_type(instance, "number") and instance >= schema["exclusiveMaximum"]:
        return False
    if "multipleOf" in schema and _is_type(instance, "number") and not _is_multiple(instance, schema["multipleOf"]):
        return False
    # The specification measures a string in Unicode code points, which is what `len` counts.
    if "minLength" in schema and _is_type(instance, "string") and len(instance) < schema["minLength"]:
        return False
    if "maxLength" in schema and _is_type(instance, "string") and len(instance) > schema["maxLength"]:
        return False
    # A pattern is not anchored: it may match anywhere in the string.
    if "pattern" in schema and _is_type(instance, "string") and not compile_pattern(schema["pattern"]).search(instance):
        return False
    if "minItems" in schema and _is_type(instance, "array") and len(instance) < schema["minItems"]:
        return False
    if "maxItems" in schema and _is_type(instance, "array") and len(instance) > schema["maxItems"]:
        return False
    if "uniqueItems" in schema and schema["uniqueItems"] and _is_type(instance, "array"):
        # Comparing every pair would take quadratic time.
        if len(set(map(_key, instance))) < len(instance):
            return False
    if "prefixItems" in schema and _is_type(instance, "array"):
        # The array may be shorter or longer than the prefix: only positions that both have are checked.
        if not (yield from _all(zip(schema["prefixItems"], instance))):
            return False
    if "items" in schema and _is_type(instance, "array"):
        # `prefixItems` in the same schema covers the items before `start`.
        start = len(schema.get("prefixItems", ()))
        if not (yield from _all((schema["items"], item) for item in instance[start:])):
            return False
    if "contains" in schema and _is_type(instance, "array"):
        needed = schema.get("minContains", 1)
        allowed = schema.get("maxContains", len(instance))
        # The count can stop at the first match past the maximum, or at the minimum when no count is too large.
        stop = allowed + 1 if allowed < len(instance) else needed
        count = 0
        for item in instance:
            if count >= stop:
                break
            count += yield schema["contains"], item
        if not needed <= count <= allowed:
            return False
    if "properties" in schema and _is_type(instance, "object"):
        # A property the instance lacks is not checked: only `required` makes one mandatory.
        properties = schema["properties"].items()
        if not (yield from _all((value, instance[name]) for name, value in properties if name in instance)):
            return False
    if "patternProperties" in schema and _is_type(instance, "object"):
        # Every pattern that matches a name applies to it, whether or not `properties` names it too.
        for pattern, value in schema["patternProperties"].items():
            matches = ((value, instance[name]) for name in instance if compile_pattern(pattern).search(name))
            if not (yield from _all(matches)):
                return False
    if "additionalProperties" in schema and _is_type(instance, "object"):
        # Compiled once here because the schema may have more patterns than the cache holds.
        patterns = [compile_pattern(pattern) for pattern in schema.get("patternProperties", ())]
        for name in instance.keys() - schema.get("properties", {}).keys():
            if any(pattern.search(name) for pattern in patterns):
                continue
            if not (yield schema["additionalProperties"], instance[name]):
                return False
    if "propertyNames" in schema and _is_type(instance, "object"):
        # The schema applies to each name, as a string, and not to the value.
        if not (yield from _all((schema["propertyNames"], name) for name in instance)):
            return False
    if "minProperties" in schema and _is_type(instance, "object") and len(instance) < schema["minProperties"]:
        return False
    if "maxProperties" in schema and _is_type(instance, "object") and len(instance) > schema["maxProperties"]:
        return False
    if "required" in schema and _is_type(instance, "object") and not all(name in instance for name in schema["required"]):
        return False
    if "dependentRequired" in schema and _is_type(instance, "object"):
        # A list applies only when the instance has the property it is listed under, whatever its value.
        for name, dependencies in schema["dependentRequired"].items():
            if name in instance and not all(dependency in instance for dependency in dependencies):
                return False
    if "dependentSchemas" in schema and _is_type(instance, "object"):
        # The schema applies to the whole object, and not to the value of the property it is listed under.
        dependents = schema["dependentSchemas"].items()
        if not (yield from _all((value, instance) for name, value in dependents if name in instance)):
            return False
    # The keywords from here on apply to an instance of any type, so there is no type check.
    if "$ref" in schema and not (yield schema["$ref"], instance):
        return False
    if "allOf" in schema and not (yield from _all((value, instance) for value in schema["allOf"])):
        return False
    if "anyOf" in schema:
        for value in schema["anyOf"]:
            if (yield value, instance):
                break
        else:
            return False
    if "oneOf" in schema:
        accepted = 0
        for value in schema["oneOf"]:
            accepted += yield value, instance
        if accepted != 1:
            return False
    if "not" in schema and (yield schema["not"], instance):
        return False
    if "if" in schema:
        # `if` only picks the branch. Without an `if`, `then` and `else` are ignored.
        branch = "then" if (yield schema["if"], instance) else "else"
        if branch in schema and not (yield schema[branch], instance):
            return False
    return True


def _is_multiple(number: int | float, divisor: int | float) -> bool:
    """Whether `number` is an integer multiple of `divisor`, computed exactly on their decimal values."""
    if any(isinstance(value, float) and not math.isfinite(value) for value in (number, divisor)):
        # A JSON number beyond the float range parses as infinity. Only 0 is known to be a multiple then.
        return number == 0
    return _exact(number) % _exact(divisor) == 0


def _exact(number: int | float) -> Fraction:
    """The decimal value of `number`: `0.1` is one tenth, not the nearest binary fraction."""
    return Fraction(repr(number)) if isinstance(number, float) else Fraction(number)


def _equal(a: Any, b: Any) -> bool:
    """Whether two JSON values are equal: booleans never equal numbers, and numbers compare by value."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_equal(a[key], b[key]) for key in a)
    return type(a) is type(b) and a == b


def _key(value: Any) -> Any:
    """A hashable stand-in for a JSON value: two values have the same key exactly when they are `_equal`."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        # The digits, not the number: Python hashes numbers predictably, so an instance could make them all collide.
        return float, value.hex() if isinstance(value, float) else hex(value)
    if isinstance(value, list):
        return tuple(map(_key, value))
    if isinstance(value, dict):
        return frozenset(zip(value, map(_key, value.values())))
    return value


def _is_type(instance: Any, name: str) -> bool:
    """Whether `instance` belongs to the JSON type `name`."""
    if isinstance(instance, bool):
        return name == "boolean"
    if isinstance(instance, int):
        return name in ("integer", "number")
    if isinstance(instance, float):
        # From draft6 on, a number with no fractional part is an integer.
        return name == "number" or (name == "integer" and instance.is_integer())
    if isinstance(instance, str):
        return name == "string"
    if isinstance(instance, dict):
        return name == "object"
    if isinstance(instance, list):
        return name == "array"
    return instance is None and name == "null"
