import math

import pytest

from rotate.screens.run import _numbers_differ
from rotate.screens.timing import compare_pauses

START = dict(H=(0, 0), S=(0, 1), a=(10, 0), A=(11, 0), b=(13, 1), B=(14, 1), c=(7, 8), C=(8, 8))
FIRST = START | dict(a=(7, 0))
LAST = FIRST | dict(B=(20, 1))
ROLES = dict(handler="H", screener="S", matchups=dict(a="A", b="B", c="C"))


def test_two_distinct_pairs_and_exact_boundary():
    result = compare_pauses(START, FIRST, LAST, **ROLES)
    assert result.first.help_ft == 3 and result.last.relocation_ft == 6
    assert result.switched is True
    assert compare_pauses(START, FIRST, LAST, margin_ft=3, **ROLES).switched is None
    assert compare_pauses(START, FIRST, FIRST, **ROLES).switched is False


@pytest.mark.parametrize("bad", [-1, math.nan, math.inf])
def test_invalid_margin_or_coordinates(bad):
    with pytest.raises(ValueError):
        compare_pauses(START, FIRST, LAST, margin_ft=bad, **ROLES)
    with pytest.raises(ValueError):
        compare_pauses(START, {}, LAST, **ROLES)
    with pytest.raises(ValueError):
        compare_pauses(START, FIRST, LAST | dict(a=(math.nan, 0)), **ROLES)
    with pytest.raises(ValueError):
        compare_pauses(START, FIRST, LAST, **(ROLES | dict(handler="A")))


def test_comparison_rejects_nonfinite_and_changed_counts():
    for value in (math.nan, math.inf, -math.inf):
        assert _numbers_differ([value], [1.0], 1e-6)
    assert _numbers_differ(True, 1, 1e-6)
    assert _numbers_differ(1000000, 1000001, 1e-6)
    assert not _numbers_differ(0.25, 0.25000001, 1e-6)
