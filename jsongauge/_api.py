"""The public entry point. Its signature is the contract in docs/api.md."""

from collections.abc import Mapping
from typing import Any

#: The dialects `is_valid` accepts, oldest first.
DIALECTS: tuple[str, ...] = ("2020-12",)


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
    return _validate(schema, instance)


def _validate(schema: Any, instance: Any) -> bool:
    """Whether `instance` is valid against `schema` in the 2020-12 dialect."""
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
    return True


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
