"""Task 1.4: crawl, asset classes, sign de-duplication, section assignment and load checks (synthetic data)."""
import gzip
import json

import numpy as np
import pandas as pd
import pytest
from pyproj import Transformer

from rams.mapillary import features, ingest
from rams.mapillary.features import assign_sections, dedupe_signs, group_of, zone_of
from rams.rules import RULES_DIR, load_rules, zones

RULES = load_rules(RULES_DIR / "open-v0.1.yaml")
A = RULES.data["assets"]


def g(v):
    return group_of(v, A["groups"], A["exclude"])


def test_groups():
    assert g("object--street-light") == "street_light"
    assert g("object--manhole") == "manhole"
    assert g("regulatory--keep-left--g1") == "sign"
    assert g("object--traffic-sign--front") == "sign"
    assert g("object--traffic-light--general-upright-front") == "traffic_light"


def test_backs_and_non_assets_dropped():
    for v in ("object--traffic-sign--back", "object--traffic-sign--direction-back",
              "object--traffic-light--general-horizontal-back", "object--sign--advertisement",
              "object--trash-can", "marking--discrete--crosswalk-zebra"):
        assert g(v) is None, v


def test_zone_edges_half_open():
    zs = {"D1": {"bbox": [77.17, 28.57, 77.26, 28.64]}, "D2": {"bbox": [77.18, 28.50, 77.28, 28.57]}}
    z = zone_of(np.array([77.2, 77.2, 77.2, 77.5]), np.array([28.57, 28.5699, 28.64, 28.6]), zs)
    assert list(z) == ["D1", "D2", None, None]


def test_dedupe_signs():
    f = pd.DataFrame({"group": ["sign", "sign", "sign", "street_light"],
                      "object_type": ["trafficsign", "panoptic", "panoptic", "panoptic"],
                      "x": [0.0, 2.0, 10.0, 1.0], "y": [0.0, 0.0, 0.0, 0.0]})
    assert list(dedupe_signs(f, "trafficsign", 3)) == [-1, 0, -1, -1]


def test_assign_sections_offset_along_side():
    # link runs east from (0,0); second section starts at 100 m
    secs = pd.DataFrame({"section_id": ["L-000", "L-001"], "link_id": ["L", "L"], "m_from": [0.0, 100.0],
                         "geom_wkt": ["LINESTRING (0 0, 100 0)", "LINESTRING (100 0, 200 0)"]})
    f = pd.DataFrame({"x": [150.0, 50.0, 50.0], "y": [5.0, -8.0, 40.0]})
    a = assign_sections(f, secs, max_offset_m=20)
    assert list(a["section_id"][:2]) == ["L-001", "L-000"] and pd.isna(a.loc[2, "section_id"])
    assert np.isclose(float(a.loc[0, "offset_m"]), 5) and np.isclose(float(a.loc[0, "along_m"]), 150)
    assert list(a["side"][:2]) == ["L", "R"]     # north of an eastbound line is its left


# ---------------------------------------------------------------- crawl
def test_split_cell_keeps_its_own_rows(monkeypatch):
    """A quarter can omit a feature that its parent returned, so the parent's rows count too."""
    class Client:
        split_at = 300

        def fetch(self, b):
            ids = range(301) if b[2] - b[0] > 0.002 else range(1, 301 // 4)   # quarters never return id 0
            return [{"id": str(i)} for i in ids], "ok"

    monkeypatch.setattr(ingest, "PAUSE_S", 0)
    seen, stats = ingest.crawl((77.2, 28.6, 77.2025, 28.6025), Client(), 0.01, 0.0005, start_cell=0.0025)
    assert stats["splits"] == 1 and len(seen) == 301 and "0" in seen


def test_grids_never_query_the_same_box():
    """The same box always gives the same answer, so a shared box makes the second grid useless there."""
    cell, min_cell = A["start_cell_deg"], RULES.data["coverage"]["mapillary"]["min_cell_deg"]
    w, s, _, _ = zones(RULES)["D1"]["bbox"]
    e, n = w + 4 * cell, s + 4 * cell
    boxes = []
    for off in A["grid_offsets"]:
        level = ingest.grid((w - off * cell, s - off * cell, e, n), cell)
        level = [b for b in level if b[2] < e - 1e-9 and b[3] < n - 1e-9]     # whole cells only
        found, size = set(), cell
        while True:
            found |= {tuple(round(v, 6) for v in b) for b in level}
            if size <= min_cell:
                break
            level, size = [q for b in level for q in ingest.split4(b)], size / 2
        boxes.append(found)
    assert len(boxes) == 2 and boxes[0] and boxes[1] and not boxes[0] & boxes[1]


# ---------------------------------------------------------------- build
LON, LAT = 77.21, 28.60     # in D1


def feature(i, value, last_seen, first_seen="2022-01-01T00:00:00Z", object_type="panoptic", dlon=0.0):
    r = {"id": i, "object_value": value, "object_type": object_type, "first_seen_at": first_seen,
         "last_seen_at": last_seen, "geometry": {"type": "Point", "coordinates": [LON + dlon, LAT]}}
    return {k: v for k, v in r.items() if v is not None}


def write_network(net, dy=0.0, mtime=0):
    x, y = Transformer.from_crs(4326, features.CRS, always_xy=True).transform(LON, LAT)
    for name, text in {
        "links.csv.gz": "link_id,road_class\nL,primary\n",
        "sections.csv.gz": f'section_id,link_id,m_from,geom_wkt\nL-000,L,0,"LINESTRING ({x - 50} {y + dy}, {x + 50} {y + dy})"\n',
    }.items():
        (net / name).write_bytes(gzip.compress(text.encode(), mtime=mtime))
    (net / "manifest.json").write_text(json.dumps({"rules_hash": "h"}))


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    for attr, name in (("RAW_DIR", "raw"), ("NET_DIR", "net"), ("OUT_DIR", "out")):
        (tmp_path / name).mkdir()
        monkeypatch.setattr(features, attr, tmp_path / name)
    write_network(tmp_path / "net")
    return tmp_path


def build(dirs, rows):
    for z in zones(RULES):
        (dirs / "raw" / f"{z}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows) if z == "D1" else "")
    manifest = features.build(RULES)
    return manifest, pd.read_csv(dirs / "out/mly_feature.csv.gz").set_index("feature_id")


def test_merged_sign_keeps_both_date_ranges(dirs):
    manifest, out = build(dirs, [
        feature("cls", "regulatory--keep-left--g1", "2021-01-01T00:00:00Z", "2020-01-01T00:00:00Z", "trafficsign"),
        feature("dup", "object--traffic-sign--front", "2026-11-01T00:00:00Z", "2019-01-01T00:00:00Z", dlon=1e-5)])
    assert list(out.index) == ["cls"] and manifest["funnel"]["duplicate_signs"] == 1
    assert out.loc["cls", "first_seen"].startswith("2019-01-01") and out.loc["cls", "last_seen"].startswith("2026-11-01")
    assert not out.loc["cls", "stale"]


def test_stale_and_missing_last_seen(dirs):
    manifest, out = build(dirs, [
        feature("new", "object--street-light", "2026-01-01T00:00:00Z"),
        feature("old", "object--street-light", "2023-01-01T00:00:00Z", dlon=1e-4),
        feature("undated", "object--street-light", None, dlon=2e-4)])
    assert out["stale"].to_dict() == {"new": False, "old": True, "undated": True}
    assert manifest["no_last_seen"] == 1


def test_feature_without_a_class_is_not_an_asset(dirs):
    manifest, out = build(dirs, [feature("a", "object--manhole", "2026-01-01T00:00:00Z"),
                                 feature("b", None, "2026-01-01T00:00:00Z", dlon=1e-4)])
    assert list(out.index) == ["a"] and manifest["funnel"]["not_an_asset_class"] == 1


# ---------------------------------------------------------------- load
def test_load_refuses_assets_built_on_another_network(dirs):
    manifest, _ = build(dirs, [feature("a", "object--manhole", "2026-01-01T00:00:00Z")])
    write_network(dirs / "net", mtime=1_000_000)          # same network, rebuilt later: only the gzip header differs
    features.check_network(manifest)
    write_network(dirs / "net", dy=1.0)                   # same IDs, moved geometry
    with pytest.raises(SystemExit, match="data/network has changed"):
        features.check_network(manifest)
    with pytest.raises(SystemExit, match="an older version"):
        features.check_network({k: v for k, v in manifest.items() if k != "network_hash"})
