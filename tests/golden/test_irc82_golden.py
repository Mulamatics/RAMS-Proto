"""IRC:82-2015 Appendix 4 worked example (Table 5.1, highways).

Inputs 9, 8, 0, 0.09, 5, 4, 9 must give a final rating of 1.3, Fair.
"""
import pytest

from rams.indices.irc82 import ORDER, combine, irc82_rating

INPUTS = dict(zip(ORDER, [9, 8, 0, 0.09, 5, 4, 9]))
# Per-defect ratings printed in the code's example.
PRINTED = dict(zip(ORDER, [1.2, 1.2, 3.0, 2.1, 1.5, 1.2, 1.3]))


def test_appendix4_from_inputs():
    r = irc82_rating(INPUTS)
    assert r.rounded == 1.3
    assert r.condition == "Fair"


def test_appendix4_averaging_on_printed_ratings():
    r = combine(PRINTED)
    assert r.rounded == 1.3
    assert r.condition == "Fair"
    assert r.value == pytest.approx(9.0 / 7, abs=0.02)


def test_perfect_road_is_not_three():
    # Known quirk the plan flags: weights sum to 5.75 over 7 defects, so 3 x 5.75 / 7 = 2.46.
    r = combine({k: 3.0 for k in ORDER})
    assert r.value == pytest.approx(2.464, abs=0.001)
