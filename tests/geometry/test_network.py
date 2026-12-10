"""Task 1.1 geometry tests: links, 100 m sections, 5 m stations (synthetic ways)."""
import math

import pytest
from pyproj import Transformer

from rams.network.build import (BuildStats, build, cut_sections, links_from_overpass, oneway_of,
                                place_stations)
from rams.rules import RULES_DIR, load_rules

RULES = load_rules(RULES_DIR / "open-v0.1.yaml")
NET, COV = RULES.data["network"], RULES.data["coverage"]
BBOX = [77.17, 28.57, 77.26, 28.64]
TO_LL = Transformer.from_crs(32643, 4326, always_xy=True).transform
X0, Y0 = Transformer.from_crs(4326, 32643, always_xy=True).transform(77.20, 28.60)


def way(wid, pts_m, **tags):
    """Way from metre offsets around (77.20, 28.60)."""
    geom = [dict(zip(("lon", "lat"), TO_LL(X0 + dx, Y0 + dy))) for dx, dy in pts_m]
    return {"type": "way", "id": wid, "tags": {"highway": "primary", **tags}, "geometry": geom}


def links(*ways, bbox=BBOX, stats=None):
    return links_from_overpass(list(ways), "D1", bbox, RULES, stats)


def test_sections_sum_to_link_length():
    for length in (5.5, 49.0, 149.9, 150.1, 1234.5, 2000.0):
        (ln,) = links(way(1, [(0, 0), (length * 0.6, 0), (length * 0.6, length * 0.4)]))
        secs = cut_sections(ln, COV["section_length_m"])
        assert abs(sum(s.m_to - s.m_from for s in secs) - ln.geom.length) <= NET["section_length_tolerance_m"]
        assert secs[0].m_from == 0 and secs[-1].m_to == ln.geom.length
        assert all(a.m_to == b.m_from for a, b in zip(secs, secs[1:]))
        assert len(secs) == max(1, round(ln.geom.length / COV["section_length_m"]))
        # equal lengths, all within [~67, ~150) m once the link is >= 150 m
        if ln.geom.length >= 150:
            assert all(66 < s.m_to - s.m_from < 150 for s in secs)


def test_station_spacing_and_count():
    (ln,) = links(way(1, [(0, 0), (1000, 0)]))
    secs, stas = build([ln], RULES)
    assert len(secs) == 10
    fwd = [t for t in stas if t.direction == "fwd" and t.section_id == secs[3].section_id]
    assert len(fwd) == 20
    gaps = [b.m - a.m for a, b in zip(fwd, fwd[1:])]
    assert max(abs(g - COV["station_spacing_m"]) for g in gaps) <= NET["station_spacing_tolerance_m"] + 0.01
    assert fwd[0].m == pytest.approx(secs[3].m_from + 2.5, abs=0.01)


def test_two_way_has_both_directions_with_opposite_bearings():
    (ln,) = links(way(1, [(0, 0), (200, 0)]))        # due east in grid terms
    _, stas = build([ln], RULES)
    fwd = [t for t in stas if t.direction == "fwd"]
    rev = [t for t in stas if t.direction == "rev"]
    assert len(fwd) == len(rev) == 40
    assert all(t.bearing == pytest.approx(90, abs=0.5) for t in fwd)
    assert all(t.bearing == pytest.approx(270, abs=0.5) for t in rev)
    # rev stations are numbered in their own travel order: first rev station is at the far end
    first_rev = min((t for t in rev if t.section_id.endswith("-000")), key=lambda t: t.idx)
    assert first_rev.m == pytest.approx(97.5, abs=0.01)


def test_oneway_rules():
    imp = NET["implied_oneway_classes"]
    assert oneway_of({"highway": "primary"}, imp) == (False, False)
    assert oneway_of({"highway": "primary", "oneway": "yes"}, imp) == (True, False)
    assert oneway_of({"highway": "primary", "oneway": "-1"}, imp) == (True, True)
    assert oneway_of({"highway": "primary", "junction": "roundabout"}, imp) == (True, False)
    assert oneway_of({"highway": "motorway"}, imp) == (True, False)
    assert oneway_of({"highway": "motorway", "oneway": "no"}, imp) == (False, False)


def test_oneway_reverse_is_flipped_to_travel_direction():
    (ln,) = links(way(1, [(0, 0), (0, 300)], oneway="-1"))   # drawn north, travel south
    _, stas = build([ln], RULES)
    assert {t.direction for t in stas} == {"fwd"}
    assert all(t.bearing == pytest.approx(180, abs=0.5) for t in stas)


def test_clip_to_zone_box_and_sliver_drop():
    # runs from inside the box to 2 km outside the east edge
    _, _, e, _ = BBOX
    xe, _ = Transformer.from_crs(4326, 32643, always_xy=True).transform(e, 28.60)
    inside = xe - X0
    (ln,) = links(way(1, [(0, 0), (inside + 2000, 0)]))
    assert ln.geom.length == pytest.approx(inside, rel=1e-3)
    # a way that pokes about 3 m into the box (built in lon/lat) is dropped and counted
    d3 = 3 / (111_320 * math.cos(math.radians(28.60)))
    sliver = {"type": "way", "id": 2, "tags": {"highway": "primary"},
              "geometry": [{"lon": e - d3, "lat": 28.60}, {"lon": e + 0.01, "lat": 28.60}]}
    st = BuildStats()
    assert links(sliver, stats=st) == []
    assert st.pieces_dropped_short == 1 and 0 < st.km_dropped_short * 1000 < NET["min_link_length_m"]


def test_ids_are_ours_stable_and_unique():
    w = way(987654321, [(0, 0), (500, 0)])
    (a,), (b,) = links(w), links(w)
    assert a.link_id == b.link_id and a.link_id.startswith("L") and "987654321" not in a.link_id
    secs, stas = build([a], RULES)
    assert len({s.section_id for s in secs}) == len(secs)
    assert len({t.station_id for t in stas}) == len(stas)


def test_non_network_class_is_skipped():
    st = BuildStats()
    assert links(way(1, [(0, 0), (100, 0)], highway="footway"), stats=st) == []
    assert st.ways_wrong_class == 1


def test_curved_link_bearing_follows_geometry():
    # quarter circle radius 200 m, starting east-bound and turning north
    pts = [(200 * math.sin(math.radians(a)), 200 - 200 * math.cos(math.radians(a))) for a in range(0, 91, 3)]
    (ln,) = links(way(1, pts))
    _, stas = build([ln], RULES)
    fwd = sorted((t for t in stas if t.direction == "fwd"), key=lambda t: t.m)
    assert fwd[0].bearing == pytest.approx(90, abs=3)
    assert fwd[-1].bearing == pytest.approx(0, abs=3) or fwd[-1].bearing == pytest.approx(360, abs=3)


# ---------------------------------------------------------------- through-way merging

def test_consecutive_ways_of_same_road_merge_into_one_link():
    a = way(1, [(0, 0), (60, 0)], name="Ring Rd")
    b = way(2, [(60, 0), (140, 0)], name="Ring Rd")
    (ln,) = links(a, b)
    assert ln.osm_way_ids == [1, 2]
    assert ln.geom.length == pytest.approx(140, abs=0.1)


def test_two_way_road_drawn_head_to_head_still_merges():
    a = way(1, [(0, 0), (60, 0)], name="X")
    b = way(2, [(140, 0), (60, 0)], name="X")        # drawn the other way
    (ln,) = links(a, b)
    assert sorted(ln.osm_way_ids) == [1, 2] and ln.geom.length == pytest.approx(140, abs=0.1)


def test_junction_name_change_and_oneway_mismatch_split_links():
    a = way(1, [(0, 0), (60, 0)], name="X")
    b = way(2, [(60, 0), (140, 0)], name="X")
    side = way(3, [(60, 0), (60, 80)], name="Side St", highway="residential")
    assert len(links(a, b, side)) == 3                        # junction at (60, 0)
    assert len(links(a, way(2, [(60, 0), (140, 0)], name="Y"))) == 2
    # one-way pieces meeting head to head cannot be one travel path
    c = way(4, [(0, 0), (60, 0)], name="Z", oneway="yes")
    d = way(5, [(140, 0), (60, 0)], name="Z", oneway="yes")
    assert len(links(c, d)) == 2
    # but head-to-tail one-way pieces merge
    e = way(6, [(60, 0), (140, 0)], name="Z", oneway="yes")
    (ln,) = links(c, e)
    assert ln.oneway and ln.osm_way_ids == [4, 6]


def test_way_ending_on_another_ways_interior_vertex_is_a_junction():
    a = way(1, [(0, 0), (60, 0)], name="X")
    b = way(2, [(60, 0), (140, 0)], name="X")
    through = way(3, [(60, -50), (60, 0), (60, 50)], name="Cross Rd")   # (60, 0) is its interior vertex
    assert len(links(a, b, through)) == 3


def test_ring_road_closes_without_looping_forever():
    sq = [(0, 0), (100, 0), (100, 100), (0, 100)]
    ws = [way(i + 1, [sq[i], sq[(i + 1) % 4]], name="Loop") for i in range(4)]
    (ln,) = links(*ws)
    assert sorted(ln.osm_way_ids) == [1, 2, 3, 4] and ln.geom.length == pytest.approx(400, abs=0.1)
