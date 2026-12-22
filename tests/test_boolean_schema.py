import pytest

import jsongauge

INSTANCES = [1, 1.5, "foo", True, False, None, {"foo": "bar"}, {}, ["foo"], []]


@pytest.mark.parametrize("instance", INSTANCES)
def test_the_false_schema_rejects_every_instance(instance):
    assert jsongauge.is_valid(False, instance, dialect="2020-12") is False


@pytest.mark.parametrize("instance", INSTANCES)
def test_the_true_schema_accepts_every_instance(instance):
    assert jsongauge.is_valid(True, instance, dialect="2020-12") is True


def test_the_false_schema_still_rejects_an_unknown_dialect():
    with pytest.raises(ValueError):
        jsongauge.is_valid(False, 1, dialect="draft99")
