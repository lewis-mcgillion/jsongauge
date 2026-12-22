"""Compiles an ECMA-262 regular expression, the dialect JSON Schema names, to a Python one.

Patterns have the semantics of the ECMA-262 `u` flag. A pattern that is not a regular expression raises `re.error`.
So does a pattern that needs what the standard library lacks: a Unicode property other than a general category and
the few in `_BINARY`, or a lookbehind of variable width.

Known difference: ECMA-262 clears the groups inside a repeated group on each iteration, and Python keeps them. So a
backreference after `(?:(a)|b)*` can see a capture from an earlier iteration.
"""

import re
import unicodedata
from collections.abc import Callable
from functools import lru_cache
from itertools import groupby

_TOKEN = re.compile(
    r"""
    (?P<quantifier> (?: [*+?] | \{[0-9]+(?:,[0-9]*)?\} ) \?? )
  | (?P<named> \(\?<(?P<name>[^>=!][^>]*)> )
  | (?P<capture> \((?!\?) )
  | (?P<group> \(\?(?:[:=!]|<[=!]) )
  | (?P<close> \) )
  | \\(?P<number> [1-9][0-9]* )
  | \\k<(?P<key> [^>]+ )>
  | (?P<syntax> [|^$.] | \\[bB] )
    """,
    re.VERBOSE,
)

_ESCAPE = re.compile(
    r"""\\(?:
    u(?P<high>[dD][89abAB][0-9a-fA-F]{2})\\u(?P<low>[dD][c-fC-F][0-9a-fA-F]{2})
  | u\{(?P<code_point>[0-9a-fA-F]+)\}
  | u(?P<unit>[0-9a-fA-F]{4})
  | x(?P<byte>[0-9a-fA-F]{2})
  | c(?P<letter>[A-Za-z])
  | (?P<sign>[pP])\{(?P<property>[^}]*)\}
  | (?P<set>[dDwWsS])
  | (?P<control>[fnrtv]|0(?![0-9]))
  | (?P<identity>[^A-Za-z0-9])
    )""",
    re.VERBOSE,
)

_CONTROLS = {"0": 0, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13}

# The bodies of the character classes. Python's own \s is a different set in both its ASCII and its Unicode form.
_SETS = {
    **{name: "\\" + name for name in "dDwW"},
    "s": r"\t-\r \xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff",
    "S": r"\x00-\x08\x0e-\x1f!-\x9f\xa1-\u167f\u1681-\u1fff\u200b-\u2027\u202a-\u202e\u2030-\u205e\u2060-\u2fff"
    r"\u3001-\ufefe\uff00-\U0010ffff",
}

# What the source text of an assertion or a wildcard means without flags.
_SYNTAX = {"^": "^", "|": "|", "$": r"\Z", ".": r"[^\n\r\u2028\u2029]", r"\b": r"\b", r"\B": r"(?!\b)"}

# Each general category with its aliases. A one-letter category covers every category that starts with it.
_CATEGORY_NAMES = """
C Other, Cc Control cntrl, Cf Format, Cn Unassigned, Co Private_Use, Cs Surrogate, L Letter, LC Cased_Letter,
Ll Lowercase_Letter, Lm Modifier_Letter, Lo Other_Letter, Lt Titlecase_Letter, Lu Uppercase_Letter,
M Mark Combining_Mark, Mc Spacing_Mark, Me Enclosing_Mark, Mn Nonspacing_Mark,
N Number, Nd Decimal_Number digit, Nl Letter_Number, No Other_Number, P Punctuation punct,
Pc Connector_Punctuation, Pd Dash_Punctuation, Pe Close_Punctuation, Pf Final_Punctuation, Pi Initial_Punctuation,
Po Other_Punctuation, Ps Open_Punctuation, S Symbol, Sc Currency_Symbol, Sk Modifier_Symbol, Sm Math_Symbol,
So Other_Symbol, Z Separator, Zl Line_Separator, Zp Paragraph_Separator, Zs Space_Separator
"""
_CATEGORIES = {alias: names[0] for names in map(str.split, _CATEGORY_NAMES.split(",")) for alias in names}

_BINARY: dict[str, Callable[[str], bool]] = {
    "Any": lambda char: True,
    "ASCII": str.isascii,
    "Assigned": lambda char: unicodedata.category(char) != "Cn",
    "Lowercase": str.islower,
    "Lower": str.islower,
    "Uppercase": str.isupper,
    "Upper": str.isupper,
}


@lru_cache(maxsize=512)
def compile_pattern(source: str) -> re.Pattern[str]:
    """The Python pattern that finds what the ECMA-262 pattern `source` finds."""
    return re.compile(_translate(source), re.ASCII)


def _translate(source: str) -> str:
    out: list[str] = []
    open_groups: list[int] = []  # The capture number of each open group, or 0 when it does not capture.
    closed: set[int] = set()
    names: dict[str, int] = {}
    references: list[int | str] = []
    count = pos = 0
    while pos < len(source):
        token = _TOKEN.match(source, pos)
        if not token:
            text, pos = _character(source, pos)
            out.append(text)
            continue
        pos = token.end()
        if token["quantifier"]:
            # Python reads a `+` here as a possessive quantifier.
            if source.startswith(("*", "+", "?"), pos):
                raise re.error("multiple repeat", source, pos)
            out.append(token[0])
        elif token["syntax"]:
            out.append(_SYNTAX[token[0]])
        elif token["group"]:
            open_groups.append(0)
            out.append(token[0])
        elif token["close"]:
            if not open_groups:
                raise re.error("unbalanced parenthesis", source, token.start())
            closed.add(open_groups.pop())
            out.append(")")
        elif token["capture"] or token["named"]:
            count += 1
            if token["name"] in names:
                raise re.error("duplicate group name", source, token.start())
            if token["name"]:
                names[token["name"]] = count
            open_groups.append(count)
            out.append(f"(?P<g{count}>")
        else:
            reference = token["key"] or int(token["number"])
            references.append(reference)
            group = names.get(reference, reference)
            # A reference to a group with no capture matches the empty string, where Python's would fail.
            # A group that is still open, or that comes later, never has a capture.
            out.append(f"(?:(?(g{group})(?P=g{group})))" if group in closed else "(?:)")
    for reference in references:
        if reference not in names and reference not in range(1, count + 1):
            raise re.error(f"unknown group {reference!r}", source)
    return "".join(out)


def _character(source: str, pos: int) -> tuple[str, int]:
    """The translation of the class, escape or literal at `pos`, and the position after it."""
    if source[pos] == "(":
        raise re.error("invalid group", source, pos)
    if source[pos] != "[":
        atom, pos = _atom(source, pos)
        return (_set(atom) if isinstance(atom, str) else _member(atom)), pos
    negated = source.startswith("^", pos + 1)
    pos += 1 + negated
    members = []
    while not source.startswith("]", pos):
        low, pos = _class_atom(source, pos)
        members.append(_member(low))
        if source.startswith("-", pos) and not source.startswith("-]", pos):
            high, pos = _class_atom(source, pos + 1)
            # Next to a set such as `\w`, the hyphen is a plain character.
            members += ["-" if isinstance(low, int) and isinstance(high, int) else r"\-", _member(high)]
    return _set("".join(members), negated), pos + 1


def _class_atom(source: str, pos: int) -> tuple[int | str, int]:
    return (8, pos + 2) if source.startswith(r"\b", pos) else _atom(source, pos)


def _atom(source: str, pos: int) -> tuple[int | str, int]:
    """The code point, or the body of the set, written at `pos`, and the position after it."""
    if pos == len(source):
        raise re.error("unterminated character class", source, pos)
    if source[pos] != "\\":
        return ord(source[pos]), pos + 1
    escape = _ESCAPE.match(source, pos)
    if not escape:
        raise re.error("bad escape", source, pos)
    end = escape.end()
    if escape["low"]:
        return 0x10000 + (int(escape["high"], 16) - 0xD800) * 0x400 + int(escape["low"], 16) - 0xDC00, end
    if digits := escape["code_point"] or escape["unit"] or escape["byte"]:
        if int(digits, 16) > 0x10FFFF:
            raise re.error("code point out of range", source, pos)
        return int(digits, 16), end
    if escape["letter"]:
        return ord(escape["letter"]) % 32, end
    if escape["sign"]:
        return _property(escape["property"], escape["sign"] == "p"), end
    if escape["set"]:
        return _SETS[escape["set"]], end
    if escape["control"]:
        return _CONTROLS[escape["control"]], end
    return ord(escape["identity"]), end


def _member(atom: int | str) -> str:
    return atom if isinstance(atom, str) else f"\\U{atom:08x}"


def _set(body: str, negated: bool = False) -> str:
    """A class with `body`, which may be empty: ECMA-262 has `[]` and `[^]`."""
    if not body:
        return r"[\s\S]" if negated else "(?!)"
    return f"[^{body}]" if negated else f"[{body}]"


@lru_cache(maxsize=128)
def _property(name: str, expected: bool) -> str:
    """The body of the class of characters whose property `name` is `expected`."""
    key, equals, value = name.rpartition("=")
    if value in _CATEGORIES and (not equals or key in ("gc", "General_Category")):
        code = _CATEGORIES[value]
        prefixes = ("Lu", "Ll", "Lt") if code == "LC" else code
        contains = lambda char: unicodedata.category(char).startswith(prefixes)
    elif name in _BINARY:
        contains = _BINARY[name]
    else:
        raise re.error(f"unsupported Unicode property {name!r}")
    body = ""
    for found, run in groupby(range(0x110000), lambda code_point: contains(chr(code_point))):
        if found is expected:
            first = last = next(run)
            for last in run:
                pass
            body += f"{_member(first)}-{_member(last)}"
    return body
