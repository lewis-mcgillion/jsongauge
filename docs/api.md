# The public API

This is the whole public surface. Hidden conformance tests call it exactly as written here, so changing a name, a
parameter or a default is a breaking change and needs an owner's ticket.

```python
import jsongauge

jsongauge.is_valid(schema, instance, *, dialect="2020-12", resources=None, format_assertion=False) -> bool
jsongauge.DIALECTS  # tuple[str, ...]
```

## `is_valid`

Returns `True` when `instance` is valid against `schema`, and `False` when it is not. It returns a `bool` and nothing else.

- `schema`: a JSON Schema as parsed JSON: what `json.loads` returns. An object schema is a `dict`. In dialects that
  have boolean schemas it may be `True` or `False`.
- `instance`: the value to check, as parsed JSON. `is_valid` never changes `schema` or `instance`.
- `dialect`: the dialect to use when the schema does not name one with `$schema`. One of the names in `DIALECTS`. It
  also applies to every schema in `resources`.
- `resources`: a mapping from an absolute URI to a schema, as parsed JSON. A reference that resolves to one of these
  URIs finds that schema. `is_valid` never reads from the network or the file system: a schema is reachable only
  through `schema`, `resources`, and the dialects' own meta-schemas.
- `format_assertion`: when `False`, `format` is an annotation and never makes an instance invalid. When `True`,
  an instance that does not match a known format is invalid.

JSON types map to Python the way the `json` module maps them. `True` and `False` are booleans and never numbers: `1`
does not equal `True`, and `0` does not equal `False`. Numbers compare by value, so `1.0` equals `1`. From draft6 on, a
`float` with no fractional part, such as `1.0`, is also an integer.

An unknown `dialect` raises `ValueError`. That is the only error this contract defines.

## `DIALECTS`

The dialect names `is_valid` accepts, oldest first. The full set, once built, is:

| Name | Specification |
| --- | --- |
| `draft3` | JSON Schema draft-03 |
| `draft4` | JSON Schema draft-04 |
| `draft6` | JSON Schema draft-06 |
| `draft7` | JSON Schema draft-07 |
| `2019-09` | JSON Schema 2019-09 |
| `2020-12` | JSON Schema 2020-12 |

A ticket that adds a dialect adds its name to `DIALECTS`, in this order.
