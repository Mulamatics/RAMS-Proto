"""Task 1.2: observe test, grade, sequence ranking and frame thinning (synthetic data)."""
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from rams.mapillary.select import (add_motion, adiff, convergence, eligible, grade_of, observe_pairs, pair_along_m, rank_sequences,
                                   sun_elevation, thin)
from rams.rules import RULES_DIR, load_rules

R = load_rules(RULES_DIR / "open-v0.1.yaml").data
C, G, F = R["coverage"], R["grade"], R["frame_selection"]


def test_rules_match_plan():
    assert F["max_frames"] == 25 and F["frame_spacing_m"] == 4 and F["grades"] == ["A", "B"]
    assert C["image_behind_station_m"] == [3, 15] and C["heading_tolerance_deg"] == 30 and C["view_half_angle_deg"] == 25


def test_adiff_wraps():
    assert adiff(359, 1) == 2 and adiff(10, 190) == 180 and adiff(0, 0) == 0


def test_convergence_sign_delhi():
    # east of 75 E in zone 43N, grid north lies east of true north: true = grid + ~1.05 deg
    assert convergence(77.2, 28.6) == pytest.approx(1.05, abs=0.02)


def test_sun_elevation_delhi():
    noon = datetime(2026, 6, 21, 6, 45, tzinfo=timezone.utc).timestamp() * 1000   # ~12:15 IST
    night = datetime(2026, 6, 21, 18, 30, tzinfo=timezone.utc).timestamp() * 1000
    assert sun_elevation(noon, 28.6, 77.2) > 80 and sun_elevation(night, 28.6, 77.2) < -30


def images(**cols):
    n = len(next(iter(cols.values())))
    base = dict(age_months=[1.0] * n, sun_deg=[45.0] * n, quality_score=[0.8] * n, compass_grid=[0.0] * n,
                is_pano=[False] * n)
    base.update(cols)
    return pd.DataFrame(base)


def test_eligible_rules():
    im = images(age_months=[1, 30, 1, 1, 1, 1], sun_deg=[45, 45, 5, 45, 45, 45],
                quality_score=[0.8, 0.8, 0.8, 0.3, np.nan, 0.8], compass_grid=[0, 0, 0, 0, 0, np.nan])
    assert eligible(im, C).tolist() == [True, False, False, False, False, False]
    im.loc[5, "is_pano"] = True                  # a 360 image needs no compass
    assert eligible(im, C)[5]


def test_observe_pairs():
    # one station at the origin, travel bearing 0 (north); images south of it
    sta = pd.DataFrame({"x": [0.0], "y": [0.0], "bearing_deg": [0.0]})
    im = images(x=[0, 0, 0, 0, 0, 6, 0], y=[-10, -2, -20, -10, -10, -10, -10],
                compass_grid=[5, 0, 0, 180, 0, 0, np.nan], is_pano=[False] * 6 + [True],
                motion_grid=[0.0] * 7)
    pairs = observe_pairs(sta, im, np.ones(len(im), bool), C)
    # 0: 10 m behind, heading 5 deg off -> yes; 1: too close; 2: too far; 3: facing back; 4: dead behind -> yes;
    # 5: station 31 deg off the camera axis -> no; 6: 360, heading = travel -> yes
    assert sorted(pairs["img"].tolist()) == [0, 4, 6]


def test_grade_of():
    assert grade_of(0.9, 6, G) == "A"
    assert grade_of(0.9, 18, G) == "B"
    assert grade_of(0.6, 6, G) == "B"
    assert grade_of(0.4, 1, G) == "C"
    assert grade_of(0.9, np.inf, G) == "C"


def test_thin_gap_and_cap():
    m = np.arange(0, 120, 1.0)                    # an image every metre
    k = thin(m, F["min_gap_m"], F["max_frames"])
    assert len(k) == F["max_frames"] and k[0] == 0
    assert np.diff(m[k]).min() >= F["min_gap_m"]
    k2 = thin(np.array([0, 1, 2, 3.5, 9]), 3, 25)
    assert k2.tolist() == [0, 3, 4]


def pairs_for(rows):
    """rows: (seq, n_stations_observed, age, pano, q) -> pair rows on one key."""
    out = []
    for seq, n, age, pano, q in rows:
        out += [dict(key="k", st=i, img=hash((seq, i)), seq=seq, age=age, pano=pano, q=q) for i in range(n)]
    return pd.DataFrame(out)


def test_rank_prefers_coverage_then_newest_then_perspective():
    n = pd.Series({"k": 20})
    # A: newest but covers 20% ; B: covers 100%, 8 mo, 360 ; C: covers 90%, 9 mo, perspective ; D: covers 100%, 14 mo
    p = pairs_for([("A", 4, 1, False, .9), ("B", 20, 8, True, .9), ("C", 18, 9, False, .9), ("D", 20, 14, False, .9)])
    r = rank_sequences(p, n, F)
    assert r["seq"].tolist() == ["C", "B", "D", "A"]   # A fails covers_min; B,C same 6-month bucket -> perspective wins


def test_pair_along_m_before_link_start():
    # link runs north from (0, 0); station at m=2.5 (x=0, y=2.5), bearing 0
    # fwd: images 10 m and 6 m south of the link start sit before it -> negative, and stay apart
    a = pair_along_m(2.5, 0.0, 2.5, 0.0, True, np.array([0.0, 0.0]), np.array([-10.0, -6.0]))
    assert a.tolist() == pytest.approx([-10.0, -6.0])
    # rev on a 100 m link: travel south, station at m=97.5 (y=97.5); image 8 m past the end (y=108)
    assert pair_along_m(97.5, 0.0, 97.5, 180.0, False, 0.0, 108.0) == pytest.approx(108.0)
    # a sideways offset does not change the along position
    assert pair_along_m(50.0, 0.0, 50.0, 0.0, True, 3.0, 40.0) == pytest.approx(40.0)


def test_add_motion_from_sequence_neighbours():
    im = pd.DataFrame({"sequence_id": ["a"] * 3 + ["b"], "captured_at": [3, 1, 2, 1],
                       "x": [0.0, 0.0, 0.0, 5.0], "y": [20.0, 0.0, 10.0, 5.0]})
    m = add_motion(im, 2)["motion_grid"]
    assert m.iloc[:3].tolist() == pytest.approx([0, 0, 0])      # moving north, order by time not row
    assert np.isnan(m.iloc[3])                                   # single-image sequence


def motion_case(motion, is_pano, oneway, compass=0.0):
    sta = pd.DataFrame({"x": [0.0], "y": [0.0], "bearing_deg": [0.0], "oneway": [oneway]})
    im = images(x=[0.0], y=[-10.0], compass_grid=[compass], is_pano=[is_pano], motion_grid=[motion])
    return len(observe_pairs(sta, im, np.ones(1, bool), C)) == 1


def test_motion_check():
    assert motion_case(10, True, True)                 # 360, moving with the traffic
    assert not motion_case(180, True, True)            # 360 going the other way on a one-way: other carriageway
    assert motion_case(180, True, False)               # two-way road: the rendered view covers this direction
    assert not motion_case(90, True, False)            # crossing
    assert not motion_case(np.nan, True, False)        # 360 without a motion: unknown heading
    assert motion_case(np.nan, False, True)            # perspective, stopped: compass decides
    assert not motion_case(94, False, True)            # perspective compass 94 deg off its motion
