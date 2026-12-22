import re

import pytest

import jsongauge


def matches(pattern, instance):
    return jsongauge.is_valid({"pattern": pattern}, instance, dialect="2020-12")


@pytest.mark.parametrize(
    ("instance", "expected"),
    [("", True), ("aaa", True), ("aab", False), ("aaa\n", False), ("b\naaa", False)],
)
def test_pattern_validates_strings(instance, expected):
    assert matches("^a*$", instance) is expected


@pytest.mark.parametrize("instance", [True, False, 123, 1.0, {}, {"b": "b"}, [], ["b"], None])
def test_pattern_ignores_non_strings(instance):
    assert matches("^a*$", instance) is True


def test_pattern_is_not_anchored():
    assert matches("a+", "xxaayy") is True
    assert matches("a+", "xxyy") is False


@pytest.mark.parametrize(
    ("pattern", "instance", "expected"),
    [
        # Character class escapes: ASCII digits and words, Unicode white space.
        (r"^\d$", "5", True),
        (r"^\d$", "\u09ea", False),
        (r"^\D$", "\u09ea", True),
        (r"^\w$", "\u00e9", False),
        (r"^\W$", "\u00e9", True),
        (r"^\s$", "\ufeff", True),
        (r"^\s$", "\u2003", True),
        (r"^\s$", "\x1c", False),
        (r"^\S$", "\x1c", True),
        (r"^\S$", "\ufeff", False),
        (r"^[\S]$", "\u00a0", False),
        (r"^[^\s\d]$", "x", True),
        (r"a\b", "a\u00e9", True),
        (r"a\B", "a\u00e9", False),
        (r"\B", "", True),
        (r"^.$", "\U0001f432", True),
        (r"^.$", "\u2028", False),
        (r"^.$", "\r", False),
        (r"^.$", "\x85", True),
        # Character escapes.
        (r"^\cA\cj$", "\x01\n", True),
        (r"^\0\t\v$", "\x00\t\x0b", True),
        (r"^\x41\u0042\u{1F432}$", "AB\U0001f432", True),
        (r"^\ud83d\udc32$", "\U0001f432", True),
        (r"^\/\-\$\.$", "/-$.", True),
        (r"^\.$", "x", False),
        # Classes.
        (r"^[a-c]+$", "abc", True),
        (r"^[a-c]+$", "-", False),
        (r"^[^a-c]$", "b", False),
        (r"^[-a]+$", "a-", True),
        (r"^[a-]+$", "a-", True),
        (r"^[\w-.]+$", "a-.", True),
        (r"^[[a&&b]+$", "[&ab", True),
        (r"^[\b\]\-^]+$", "\b]-^", True),
        (r"^[\u{1F432}-\u{1F434}]$", "\U0001f433", True),
        (r"^a[^]b$", "a\nb", True),
        (r"^a[]|b$", "a", False),
        (r"^[]*b$", "b", True),
        # Quantifiers.
        (r"^a{2}$", "aa", True),
        (r"^a{2,}?$", "aaa", True),
        (r"^a{1,2}$", "aaa", False),
        (r"^a{,2}$", "aa", False),
        (r"^a{,2}$", "a{,2}", True),
        # Groups.
        (r"^(?:a|b)(?=c)(?!d)c$", "bc", True),
        (r"(?<=a)b", "ab", True),
        (r"(?<!a)b", "ab", False),
    ],
)
def test_pattern_follows_ecma_262(pattern, instance, expected):
    assert matches(pattern, instance) is expected


@pytest.mark.parametrize(
    ("pattern", "instance", "expected"),
    [
        (r"^\p{Letter}+$", "a", True),
        (r"^\p{Letter}+$", "\u00e9\u03c0\U00020000", True),
        (r"^\p{Letter}+$", "a1", False),
        (r"\p{Letter}cole", "Les hivers de mon enfance \u00e0 l'\u00c9cole", True),
        (r"^\P{L}$", "1", True),
        (r"^\P{L}$", "a", False),
        (r"^\p{digit}+$", "\u09ea\u09e8", True),
        (r"^\p{gc=Nd}$", "4", True),
        (r"^\p{General_Category=Uppercase_Letter}$", "\u00c9", True),
        (r"^\p{Lu}$", "e", False),
        (r"^\p{LC}$", "\u01c5", True),
        (r"^\p{LC}$", "\u02b0", False),
        (r"^[\p{L}\p{Nd}_]+$", "\u00e9_4", True),
        (r"^[^\p{L}]$", "\u00e9", False),
        (r"^[\P{L}a]+$", "a1", True),
        (r"^[\P{L}a]+$", "b", False),
        (r"^\p{ASCII}$", "\x7f", True),
        (r"^\p{ASCII}$", "\x80", False),
        (r"^\p{Any}$", "\n", True),
        (r"\P{Any}", "a", False),
        (r"^\p{Assigned}$", "\u0378", False),
        (r"^\p{Uppercase}\p{Lowercase}$", "\u2160\u2170", True),
    ],
)
def test_pattern_supports_unicode_property_escapes(pattern, instance, expected):
    assert matches(pattern, instance) is expected


@pytest.mark.parametrize(
    ("pattern", "instance", "expected"),
    [
        (r"^(a|b)\1$", "bb", True),
        (r"^(a|b)\1$", "ba", False),
        (r"^(a|b)\1{2}$", "bbb", True),
        # A group that took no part in the match: its reference matches the empty string.
        (r"^(a)?\1$", "", True),
        (r"^(a)?\1$", "aa", True),
        (r"^(a)?\1$", "a", False),
        (r"^(?:(a)|b)\1$", "b", True),
        (r"^(?:(a)|b)\1$", "a", False),
        (r"^(?:(a)|b)\1+$", "b", True),
        (r"^(?<x>a)?\k<x>$", "", True),
        (r"^(?:(?<$x>a)|b)\k<$x>$", "b", True),
        (r"^(?<x>a)?\k<x>$", "aa", True),
        (r"^(?<x>a)?\k<x>$", "a", False),
        (r"^(a)(?<x>b)\k<x>\1$", "abba", True),
        # The group is still open, or comes later: nothing is captured yet.
        (r"^(a\1)$", "a", True),
        (r"^\1*(a)$", "a", True),
        (r"^\k<x>(?<x>a)$", "a", True),
        (r"^(a)(b)(c)(d)(e)(f)(g)(h)(i)(j)\10$", "abcdefghijj", True),
    ],
)
def test_pattern_backreferences(pattern, instance, expected):
    assert matches(pattern, instance) is expected


@pytest.mark.parametrize(
    "pattern",
    ["(", ")", "[a", "\\", "*a", "a**", "a*+", "a{2}+", r"\Z", r"\a", r"\1", r"(a)\2", r"\k<x>", "(?P<x>a)", "(?i)a"]
    + ["(?<x>a)(?<x>b)", "[b-a]", r"\p{Nope}", r"\p{gc=ASCII}", r"\p{L", r"\u{110000}"],
)
def test_pattern_rejects_what_is_not_a_regular_expression(pattern):
    with pytest.raises(re.error):
        matches(pattern, "a")


def test_pattern_combines_with_other_keywords():
    assert jsongauge.is_valid({"type": "string", "pattern": "a"}, 5) is False
    assert jsongauge.is_valid({"pattern": "a", "maxLength": 1}, "ab") is False
