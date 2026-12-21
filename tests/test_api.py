import pytest

import jsongauge


def test_the_empty_schema_accepts_any_instance():
    for instance in (None, True, 0, 1.5, "a", [], {}, [1, {"a": None}]):
        assert jsongauge.is_valid({}, instance) is True


def test_the_default_dialect_is_2020_12():
    assert jsongauge.DIALECTS[-1] == "2020-12"
    assert jsongauge.is_valid({}, 1) is jsongauge.is_valid({}, 1, dialect="2020-12")


def test_an_unknown_dialect_is_an_error_not_a_verdict():
    with pytest.raises(ValueError, match="unsupported dialect: 'draft99'"):
        jsongauge.is_valid({}, 1, dialect="draft99")
