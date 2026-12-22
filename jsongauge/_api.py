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
    return True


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
