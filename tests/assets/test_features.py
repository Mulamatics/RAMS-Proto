"""Task 1.4: asset classes, sign de-duplication and section assignment (synthetic data)."""
import numpy as np
import pandas as pd

from rams.mapillary.features import assign_sections, dedupe_signs, group_of, zone_of
from rams.rules import RULES_DIR, load_rules

A = load_rules(RULES_DIR / "open-v0.1.yaml").data["assets"]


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
    assert list(dedupe_signs(f, "trafficsign", 3)) == [False, True, False, False]


def test_assign_sections_offset_along_side():
    # link runs east from (0,0); second section starts at 100 m
    secs = pd.DataFrame({"section_id": ["L-000", "L-001"], "link_id": ["L", "L"], "m_from": [0.0, 100.0],
                         "geom_wkt": ["LINESTRING (0 0, 100 0)", "LINESTRING (100 0, 200 0)"]})
    f = pd.DataFrame({"x": [150.0, 50.0, 50.0], "y": [5.0, -8.0, 40.0]})
    a = assign_sections(f, secs, max_offset_m=20)
    assert list(a["section_id"][:2]) == ["L-001", "L-000"] and pd.isna(a.loc[2, "section_id"])
    assert np.isclose(float(a.loc[0, "offset_m"]), 5) and np.isclose(float(a.loc[0, "along_m"]), 150)
    assert list(a["side"][:2]) == ["L", "R"]     # north of an eastbound line is its left
