"""jsongauge: a JSON Schema validator in pure Python. The public contract is docs/api.md."""

from jsongauge._api import DIALECTS, is_valid

__all__ = ["DIALECTS", "is_valid"]
