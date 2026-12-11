"""Task 0.2: coverage score and grade per zone (main plan App. B, Section 8.3).

Reads parameters from rules/open-v0.1.yaml. Metres in EPSG:32643.
Usage: grade.py  (zones configured in ZONES below; outputs to audit/coverage/out/)
"""
import json, math, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, yaml
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely.geometry import LineString, box
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rams.rules import load_rules, zones as _zones
_R = load_rules(ROOT / "rules/open-v0.1.yaml")
RULES = _R.data
C, G = RULES["coverage"], RULES["grade"]
OUT = ROOT / "audit/coverage/out"; OUT.mkdir(exist_ok=True, parents=True)
ASOF = datetime.fromisoformat(RULES["audit"]["asof"]).replace(tzinfo=timezone.utc)   # from rules file
TO_M = Transformer.from_crs(4326, 32643, always_xy=True).transform

# zone id -> (bbox W,S,E,N, road source); all from the rules file (zones:), including inactive Noida.
# audit_roads, not roads: the audit keeps its G0 Overpass inputs; roads is the task 1.1 network build input.
ZONES = {z: (tuple(v["bbox"]), ROOT / v["audit_roads"]) for z, v in _zones(_R, active_only=False).items()}

def months_ago(ms):
    d = ASOF - datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    return d.total_seconds() / 86400 / 30.4375

def sun_elev(ms, lat, lon):
    """NOAA approximate solar elevation (deg); arrays of ms epoch, lat, lon."""
    t = ms / 1000.0
    jd = t / 86400 + 2440587.5
    n = jd - 2451545.0
    L = np.radians((280.46 + 0.9856474 * n) % 360)
    g = np.radians((357.528 + 0.9856003 * n) % 360)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.02) * np.sin(2 * g)
    eps = np.radians(23.439 - 0.0000004 * n)
    dec = np.arcsin(np.sin(eps) * np.sin(lam))
    ra = np.arctan2(np.cos(eps) * np.sin(lam), np.cos(lam))
    gmst = np.radians((280.46061837 + 360.98564736629 * n) % 360)
    ha = gmst + np.radians(lon) - ra
    la = np.radians(lat)
    return np.degrees(np.arcsin(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)))

def load_images(zone):
    rows = [json.loads(l) for l in open(ROOT / f"data/raw/mapillary/{zone}.jsonl")]
    rows = [r for r in rows if r.get("computed_geometry") and r.get("captured_at")]
    ms = np.array([r["captured_at"] for r in rows], float)
    lon = np.array([r["computed_geometry"]["coordinates"][0] for r in rows])
    lat = np.array([r["computed_geometry"]["coordinates"][1] for r in rows])
    x, y = Transformer.from_crs(4326, 32643, always_xy=True).transform(lon, lat)
    comp = np.array([r.get("computed_compass_angle") if r.get("computed_compass_angle") is not None else np.nan for r in rows], float)
    q = np.array([r["quality_score"] if r.get("quality_score") is not None else np.nan for r in rows], float)
    pano = np.array([bool(r.get("is_pano")) or r.get("camera_type") in ("equirectangular", "spherical") for r in rows])
    age = np.array([months_ago(m) for m in ms])
    sun = sun_elev(ms, lat, lon)
    return dict(n=len(rows), ms=ms, lon=lon, lat=lat, x=x, y=y, comp=comp, q=q, pano=pano, age=age, sun=sun,
                cam=np.array([r.get("camera_type") for r in rows], object), seq=np.array([r.get("sequence") for r in rows], object))

def load_ways(path, bbox):
    d = json.load(open(path))
    clip = box(*bbox)
    ways = []
    for e in d["elements"]:
        hw = (e.get("tags") or {}).get("highway")
        if hw not in C["road_classes_all"] or "geometry" not in e: continue
        pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
        if len(pts) < 2: continue
        ln = LineString(pts)
        if not ln.intersects(clip): continue
        ln = ln.intersection(clip)
        geoms = [ln] if ln.geom_type == "LineString" else [g for g in getattr(ln, "geoms", []) if g.geom_type == "LineString"]
        t = e["tags"]
        oneway = t.get("oneway") in ("yes", "true", "1") or t.get("junction") == "roundabout"
        rev = t.get("oneway") == "-1"
        for g in geoms:
            if g.length == 0: continue
            ways.append(dict(id=e["id"], hw=hw, name=t.get("name") or t.get("ref") or "", oneway=oneway, rev=rev,
                             surface=t.get("surface"), smooth=t.get("smoothness"), geom=transform(TO_M, g)))
    return ways

def sections(ways):
    """Cut each way into ~100 m sections; each (section, direction) gets stations every 5 m."""
    L, sp = C["section_length_m"], C["station_spacing_m"]
    secs = []
    for w in ways:
        g = w["geom"]
        n = max(1, round(g.length / L))
        step = g.length / n
        dirs = [("fwd",)] if w["oneway"] and not w["rev"] else [("rev",)] if w["rev"] else [("fwd",), ("rev",)]
        for i in range(n):
            a, b = i * step, (i + 1) * step
            m = max(1, round((b - a) / sp))
            ds = a + (np.arange(m) + 0.5) * (b - a) / m
            pts = np.array([g.interpolate(d).coords[0] for d in ds])
            ahead = np.array([g.interpolate(min(d + 2, g.length)).coords[0] for d in ds])
            back = np.array([g.interpolate(max(d - 2, 0)).coords[0] for d in ds])
            v = ahead - back
            brg = (np.degrees(np.arctan2(v[:, 0], v[:, 1]))) % 360
            for (dr,) in dirs:
                bb = brg if dr == "fwd" else (brg + 180) % 360
                secs.append(dict(way=w["id"], hw=w["hw"], name=w["name"], dir=dr, len=b - a, pts=pts, brg=bb, surface=w["surface"], smooth=w["smooth"]))
    return secs

def adiff(a, b):
    return np.abs((a - b + 540) % 360 - 180)

def observe(secs, im, max_age):
    """For each section-direction: observed fraction, newest observing image age (months), sample of cameras."""
    ok = (im["age"] <= max_age) & (im["sun"] >= C["daylight_sun_elevation_min_deg"])
    qok = im["q"] >= C["quality_score_min"]
    if C["null_quality_eligible"]: qok |= np.isnan(im["q"])
    ok &= qok
    # images without compass cannot pass the heading test unless pano
    ok &= ~np.isnan(im["comp"]) | im["pano"]
    idx = np.where(ok)[0]
    xy = np.c_[im["x"][idx], im["y"][idx]]
    tree = cKDTree(xy)
    lo, hi = C["image_behind_station_m"]
    res = []
    for s in secs:
        hit = np.zeros(len(s["pts"]), bool); newest = np.full(len(s["pts"]), np.inf)
        nb = tree.query_ball_point(s["pts"], hi)
        for k, lst in enumerate(nb):
            if not lst: continue
            j = idx[lst]
            d = np.hypot(im["x"][j] - s["pts"][k, 0], im["y"][j] - s["pts"][k, 1])
            m = d >= lo
            if not m.any(): continue
            j, d = j[m], d[m]
            az = np.degrees(np.arctan2(s["pts"][k, 0] - im["x"][j], s["pts"][k, 1] - im["y"][j])) % 360  # camera -> station
            heading = np.where(im["pano"][j], s["brg"][k], im["comp"][j])
            good = (adiff(heading, s["brg"][k]) <= C["heading_tolerance_deg"]) & (adiff(az, heading) <= C["view_half_angle_deg"])
            if good.any():
                hit[k] = True; newest[k] = im["age"][j[good]].min()
        frac = hit.mean()
        res.append((frac, newest[hit].min() if hit.any() else np.inf))
    return res

def grade_of(frac, newest):
    if frac >= G["A"]["observed_min"] and newest <= G["A"]["max_age_months"]: return "A"
    if frac >= G["B"]["observed_min"] and newest <= G["B"]["max_age_months"]: return "B"
    return "C"

def run(zone):
    bbox, roads = ZONES[zone]
    im = load_images(zone); ways = load_ways(roads, bbox); secs = sections(ways)
    out = {"zone": zone, "images": im["n"], "sections": len(secs)}
    r24 = observe(secs, im, C["max_age_months"])
    r36 = observe(secs, im, C["older_imagery_max_age_months"])
    rows = []
    for s, (f24, n24), (f36, n36) in zip(secs, r24, r36):
        g24 = grade_of(f24, n24)
        # 36-month fallback: same observed-share rule, with the age limit widened
        g36 = "A" if (f36 >= G["A"]["observed_min"] and n36 <= G["A"]["max_age_months"]) else \
              "B" if (f36 >= G["B"]["observed_min"] and n36 <= C["older_imagery_max_age_months"]) else "C"
        rows.append(dict(way=s["way"], hw=s["hw"], name=s["name"], dir=s["dir"], len=s["len"], f24=f24, newest24=n24, g24=g24,
                         f36=f36, g36=g36, x=s["pts"][len(s["pts"]) // 2, 0], y=s["pts"][len(s["pts"]) // 2, 1],
                         surface=s["surface"], smooth=s["smooth"]))
    import pickle; pickle.dump(dict(rows=rows, im={k: v for k, v in im.items() if k in ("x", "y", "age", "ms", "q", "pano", "sun", "cam", "seq")}), open(OUT / f"{zone}.pkl", "wb"))
    return rows, im, ways

if __name__ == "__main__":
    for z in (sys.argv[1:] or ZONES):
        if not (ROOT / f"data/raw/mapillary/{z}.jsonl").exists(): print("skip", z); continue
        rows, im, ways = run(z); print(z, len(rows), "section-dirs", im["n"], "images")
