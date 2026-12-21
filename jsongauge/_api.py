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
    """Whether `instance` is valid against `schema`. See docs/api.md.

    No keyword is implemented yet, so every instance is valid.
    """
    if dialect not in DIALECTS:
        raise ValueError(f"unsupported dialect: {dialect!r}")
    return True
