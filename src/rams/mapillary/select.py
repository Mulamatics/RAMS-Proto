"""Task 1.2 step 2: coverage per section-direction and frame selection.

Inputs: data/network/{links,sections,stations}.csv.gz (task 1.1) and
data/raw/mapillary/<zone>.jsonl (rams.mapillary.ingest).

1. Eligible images (main plan Appendix B, rules `coverage:`): captured within
   `max_age_months` of `frame_selection.asof`, quality_score >= `quality_score_min`,
   sun elevation >= `daylight_sun_elevation_min_deg`, and a compass angle (or 360).
2. Observe test, per station (Appendix B, same as audit/coverage/grade.py): the
   image is 3-15 m behind the station, its heading is within 30 deg of the
   direction of travel and the station is within 25 deg of where it looks. A
   360-degree image takes the direction of travel as its heading (it is rendered
   along the road, step 3). Compass angles are true bearings and are turned into
   grid bearings (EPSG:32643) before the test.
3. Coverage and grade per section-direction (Section 8.3).
4. Frames, for section-directions whose grade is in `frame_selection.grades`:
   one sequence, chosen by `sequence_rank`; from it, frames along the road kept
   greedily at least `min_gap_m` apart, then thinned evenly to `max_frames`.
   Every pick records why its sequence won.

Writes data/frames/{mly_image,coverage,frame_pick}.csv.gz and manifest.json.
Usage: python -m rams.mapillary.select
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Proj, Transformer
from scipy.spatial import cKDTree

from rams.network.build import OUT_DIR as NET_DIR
from rams.rules import RULES_DIR, Rules, load_rules, zones

ROOT = RULES_DIR.parent
RAW_DIR = ROOT / "data/raw/mapillary"
OUT_DIR = ROOT / "data/frames"
CRS = 32643
PANO_TYPES = ("equirectangular", "spherical")
STATION_CHUNK = 200_000
MS_PER_MONTH = 86400e3 * 30.4375


# ---------------------------------------------------------------- helpers
def sun_elevation(ms, lat, lon):
    """NOAA approximate solar elevation in degrees (same formula as the G0 audit)."""
    n = np.asarray(ms, float) / 86400e3 + 2440587.5 - 2451545.0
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


def adiff(a, b):
    """Absolute angle difference in degrees, 0-180."""
    return np.abs((np.asarray(a) - b + 540) % 360 - 180)


def convergence(lon, lat):
    """Meridian convergence (deg): true bearing = grid bearing + convergence."""
    return np.asarray(Proj(CRS).get_factors(lon, lat).meridian_convergence, float)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- inputs
def load_images(paths: list[Path], asof_ms: float) -> pd.DataFrame:
    rows: dict[str, dict] = {}
    for p in paths:
        with open(p) as f:
            for line in f:
                r = json.loads(line)
                rows[r["id"]] = r                      # zones overlap at the padded edges
    recs = [r for r in rows.values() if r.get("computed_geometry") and r.get("captured_at")]
    lon = np.array([r["computed_geometry"]["coordinates"][0] for r in recs])
    lat = np.array([r["computed_geometry"]["coordinates"][1] for r in recs])
    x, y = Transformer.from_crs(4326, CRS, always_xy=True).transform(lon, lat)
    ms = np.array([r["captured_at"] for r in recs], float)
    comp = np.array([np.nan if r.get("computed_compass_angle") is None else r["computed_compass_angle"] for r in recs])
    cam = [r.get("camera_type") for r in recs]
    df = pd.DataFrame({
        "image_id": [r["id"] for r in recs],
        "sequence_id": [r.get("sequence") for r in recs],
        "captured_at": ms.astype("int64"),
        "camera_type": cam,
        "is_pano": [bool(r.get("is_pano")) or c in PANO_TYPES for r, c in zip(recs, cam)],
        "make": [(r.get("make") or "").strip() or None for r in recs],
        "model": [(r.get("model") or "").strip() or None for r in recs],
        "quality_score": [r.get("quality_score") for r in recs],
        "compass_true": comp,
        "width": [r.get("width") for r in recs],
        "height": [r.get("height") for r in recs],
        "computed_rotation": [json.dumps(r["computed_rotation"]) if r.get("computed_rotation") else "" for r in recs],
        "camera_parameters": [json.dumps(r["camera_parameters"]) if r.get("camera_parameters") else "" for r in recs],
        "lon": lon, "lat": lat, "x": x, "y": y,
    })
    df["quality_score"] = df["quality_score"].astype(float)
    df["compass_grid"] = (df["compass_true"] - convergence(lon, lat)) % 360
    df["age_months"] = (asof_ms - ms) / MS_PER_MONTH
    df["sun_deg"] = sun_elevation(ms, lat, lon)
    return df


def add_motion(im: pd.DataFrame, min_step_m: float) -> pd.DataFrame:
    """Direction the vehicle was moving (grid bearing, deg) from the previous and next image of its sequence.

    NaN when the sequence has one image or the vehicle moved less than `min_step_m`
    between its neighbours (stopped). A 360-degree image's compass angle is not its
    direction of travel (it differs by 88 deg median in our frames), so this is the
    only heading a 360 image has.
    """
    o = im.sort_values(["sequence_id", "captured_at"])
    g = o.groupby("sequence_id", sort=False)
    px, py = g["x"].shift(1).fillna(o["x"]), g["y"].shift(1).fillna(o["y"])
    nx, ny = g["x"].shift(-1).fillna(o["x"]), g["y"].shift(-1).fillna(o["y"])
    dx, dy = nx - px, ny - py
    brg = (np.degrees(np.arctan2(dx, dy)) % 360).where(np.hypot(dx, dy) >= min_step_m)
    im["motion_grid"] = brg.reindex(im.index)
    return im


def eligible(im: pd.DataFrame, C: dict) -> np.ndarray:
    ok = (im["age_months"] >= 0) & (im["age_months"] <= C["max_age_months"])
    ok &= im["sun_deg"] >= C["daylight_sun_elevation_min_deg"]
    q = im["quality_score"]
    ok &= (q >= C["quality_score_min"]) | (q.isna() & bool(C["null_quality_eligible"]))
    ok &= im["compass_grid"].notna() | im["is_pano"]
    return ok.to_numpy()


def load_network(classes: list[str]):
    links = pd.read_csv(NET_DIR / "links.csv.gz", usecols=["link_id", "zone", "road_name", "road_class", "oneway", "geom_wkt"])
    links = links[links["road_class"].isin(classes)].reset_index(drop=True)
    secs = pd.read_csv(NET_DIR / "sections.csv.gz", usecols=["section_id", "link_id", "seq", "m_from", "m_to", "length_m"])
    secs = secs[secs["link_id"].isin(links["link_id"])].reset_index(drop=True)
    sta = pd.read_csv(NET_DIR / "stations.csv.gz")
    sta = sta[sta["section_id"].isin(secs["section_id"])].reset_index(drop=True)
    one = secs[["section_id", "link_id"]].merge(links[["link_id", "oneway"]]).set_index("section_id")["oneway"]
    sta["oneway"] = one.reindex(sta["section_id"]).to_numpy().astype(bool)
    return links, secs, sta


# ---------------------------------------------------------------- observe
def observe_pairs(sta: pd.DataFrame, im: pd.DataFrame, elig: np.ndarray, C: dict) -> pd.DataFrame:
    """All (station, image) pairs that pass the Appendix B observe test, plus the motion check.

    Motion check (task 1.3 finding): a 360 image counts only if its vehicle moved
    along the direction of travel (within `pano_motion_tolerance_deg`), or either
    way on a two-way link; on a one-way carriageway a vehicle going the other way
    is on the other carriageway. A perspective image whose compass disagrees with
    its motion by more than `compass_motion_max_deg` is dropped (unreliable
    compass); without a motion (stopped) it is kept.
    """
    idx = np.flatnonzero(elig)
    ix, iy = im["x"].to_numpy()[idx], im["y"].to_numpy()[idx]
    icomp, ipano = im["compass_grid"].to_numpy()[idx], im["is_pano"].to_numpy()[idx]
    imot = im["motion_grid"].to_numpy()[idx] if "motion_grid" in im else np.full(len(idx), np.nan)
    sone = sta["oneway"].to_numpy() if "oneway" in sta else np.ones(len(sta), bool)
    tree = cKDTree(np.c_[ix, iy])
    lo, hi = C["image_behind_station_m"]
    sx, sy, sb = sta["x"].to_numpy(), sta["y"].to_numpy(), sta["bearing_deg"].to_numpy()
    out_s, out_i = [], []
    for a in range(0, len(sta), STATION_CHUNK):
        b = min(a + STATION_CHUNK, len(sta))
        lists = tree.query_ball_point(np.c_[sx[a:b], sy[a:b]], hi)
        lens = np.fromiter((len(l) for l in lists), int, len(lists))
        if lens.sum() == 0:
            continue
        s = np.repeat(np.arange(a, b), lens)
        j = np.concatenate([np.asarray(l, int) for l in lists if l])
        dx, dy = sx[s] - ix[j], sy[s] - iy[j]
        d = np.hypot(dx, dy)
        az = np.degrees(np.arctan2(dx, dy)) % 360          # camera -> station
        heading = np.where(ipano[j], sb[s], icomp[j])
        good = (d >= lo) & (adiff(heading, sb[s]) <= C["heading_tolerance_deg"]) \
            & (adiff(az, heading) <= C["view_half_angle_deg"])
        mot = imot[j]
        with np.errstate(invalid="ignore"):
            along = adiff(mot, sb[s]) <= C["pano_motion_tolerance_deg"]
            back = adiff(mot, (sb[s] + 180) % 360) <= C["pano_motion_tolerance_deg"]
            pano_ok = along | (back & ~sone[s])                       # NaN motion -> False
            persp_ok = np.isnan(mot) | (adiff(icomp[j], mot) <= C["compass_motion_max_deg"])
        good &= np.where(ipano[j], pano_ok, persp_ok)
        out_s.append(s[good]); out_i.append(idx[j[good]])
    return pd.DataFrame({"st": np.concatenate(out_s) if out_s else np.empty(0, int),
                         "img": np.concatenate(out_i) if out_i else np.empty(0, int)})


# ---------------------------------------------------------------- coverage
def grade_of(frac: float, newest_age: float, G: dict) -> str:
    if frac >= G["A"]["observed_min"] and newest_age <= G["A"]["max_age_months"]:
        return "A"
    if frac >= G["B"]["observed_min"] and newest_age <= G["B"]["max_age_months"]:
        return "B"
    return "C"


def coverage(sta, im, pairs, G, asof_ms) -> pd.DataFrame:
    key = sta["section_id"] + "|" + sta["direction"]
    base = pd.DataFrame({"key": key}).groupby("key").size().rename("n_stations")
    p = pairs.assign(key=key.to_numpy()[pairs["st"]],
                     age=im["age_months"].to_numpy()[pairs["img"]],
                     cap=im["captured_at"].to_numpy()[pairs["img"]],
                     seq=im["sequence_id"].to_numpy()[pairs["img"]])
    obs = p.groupby("key")["st"].nunique().rename("n_observed")
    agg = p.drop_duplicates(["key", "img"]).groupby("key").agg(
        newest_age=("age", "min"), newest_ms=("cap", "max"), median_age=("age", "median"),
        n_images=("img", "size"), n_sequences=("seq", "nunique"))
    cov = base.to_frame().join(obs).join(agg)
    cov["n_observed"] = cov["n_observed"].fillna(0).astype(int)
    cov["observed_fraction"] = cov["n_observed"] / cov["n_stations"]
    cov["grade"] = [grade_of(f, a if a == a else np.inf, G) for f, a in zip(cov["observed_fraction"], cov["newest_age"])]
    cov = cov.reset_index()
    cov[["section_id", "direction"]] = cov["key"].str.split("|", expand=True)
    cov["newest_capture"] = pd.to_datetime(cov["newest_ms"], unit="ms", utc=True).dt.date
    cov["median_capture_age_days"] = (cov["median_age"] * 30.4375).round(1)
    cov["n_images"] = cov["n_images"].fillna(0).astype(int)
    cov["n_sequences"] = cov["n_sequences"].fillna(0).astype(int)
    return cov


# ---------------------------------------------------------------- frames
RANK_COLS = {   # sequence_rank key -> (column, ascending)
    "covers_min": ("covers_min", False),
    "newest_bucket": ("age_bucket", True),
    "perspective": ("perspective", False),
    "coverage": ("seq_cov", False),
    "newest": ("seq_age", True),
}
RANK_WORDS = {"covers_min": "covers the section", "newest_bucket": "newer capture", "perspective": "perspective camera",
              "coverage": "more coverage", "newest": "newest capture"}


def rank_sequences(p: pd.DataFrame, n_stations: pd.Series, F: dict) -> pd.DataFrame:
    """One row per (key, sequence), ranked within each key; rank 0 is chosen."""
    s = p.groupby(["key", "seq"]).agg(n_obs=("st", "nunique"), seq_age=("age", "min"),
                                      pano_share=("pano", "mean"), q_med=("q", "median")).reset_index()
    s["seq_cov"] = s["n_obs"] / n_stations.reindex(s["key"]).to_numpy()
    s["covers_min"] = s["seq_cov"] >= F["min_sequence_coverage"]
    s["age_bucket"] = np.floor(s["seq_age"] / F["age_bucket_months"]).astype(int)
    s["perspective"] = s["pano_share"] < 0.5
    cols = [RANK_COLS[k][0] for k in F["sequence_rank"]] + ["seq"]          # seq: deterministic tie-break
    asc = [RANK_COLS[k][1] for k in F["sequence_rank"]] + [True]
    s = s.sort_values(["key"] + cols, ascending=[True] + asc, kind="mergesort")
    s["seq_rank"] = s.groupby("key").cumcount()
    return s


def why(best: pd.Series, second: pd.Series | None, F: dict) -> str:
    head = (f"seq covers {best.seq_cov:.0%}, newest {best.seq_age:.1f} mo, "
            f"{'perspective' if best.perspective else '360'}, q median {best.q_med:.2f}")
    if second is None:
        return head + "; only eligible sequence"
    for k in F["sequence_rank"]:
        c = RANK_COLS[k][0]
        if best[c] != second[c]:
            return head + f"; beat {int(best.n_seq) - 1} other(s) on {RANK_WORDS[k]}"
    if best.seq_age == second.seq_age:
        return head + "; tied with a sequence of the same capture time (probably a duplicate upload), first by id"
    return head + f"; tie with {int(best.n_seq) - 1} other(s), first by sequence id"


def thin(m: np.ndarray, min_gap: float, max_n: int) -> np.ndarray:
    """Indices (into sorted m) kept greedily >= min_gap apart, then evenly thinned to max_n."""
    keep, last = [], -np.inf
    for i, v in enumerate(m):
        if v - last >= min_gap:
            keep.append(i); last = v
    keep = np.asarray(keep, int)
    if len(keep) > max_n:
        keep = keep[np.unique(np.round(np.linspace(0, len(keep) - 1, max_n)).astype(int))]
    return keep


def pair_along_m(st_m, st_x, st_y, st_bearing, fwd, img_x, img_y):
    """Image position along the link (m from its start) implied by one observed station.

    The image is behind the station by the distance projected on the direction of
    travel. Measured this way, an image on the road before the link start gets a
    negative position (or one past the link end, for 'rev'), instead of all such
    images collapsing onto the link end as a projection onto the link would do.
    """
    b = np.radians(st_bearing)
    behind = (st_x - img_x) * np.sin(b) + (st_y - img_y) * np.cos(b)
    return np.where(fwd, st_m - behind, st_m + behind)


def image_positions(chosen: pd.DataFrame, sta: pd.DataFrame, im: pd.DataFrame) -> pd.DataFrame:
    """Per (key, image): along_m (median over its observed stations) and the road bearing at its nearest station."""
    s, i = chosen["st"].to_numpy(), chosen["img"].to_numpy()
    sx, sy = sta["x"].to_numpy()[s], sta["y"].to_numpy()[s]
    ix, iy = im["x"].to_numpy()[i], im["y"].to_numpy()[i]
    brg = sta["bearing_deg"].to_numpy()[s]
    a = pair_along_m(sta["m"].to_numpy()[s], sx, sy, brg, sta["direction"].to_numpy()[s] == "fwd", ix, iy)
    q = chosen[["key", "img"]].assign(along=a, dist=np.hypot(sx - ix, sy - iy), brg=brg)
    nearest = q.loc[q.groupby(["key", "img"])["dist"].idxmin(), ["key", "img", "brg"]]
    pos = q.groupby(["key", "img"])["along"].median().rename("along_m").reset_index()
    return pos.merge(nearest, on=["key", "img"]).rename(columns={"brg": "road_bearing_grid"})


def pick_frames(sta, im, pairs, cov, F) -> pd.DataFrame:
    key = (sta["section_id"] + "|" + sta["direction"]).to_numpy()
    want = set(cov.loc[cov["grade"].isin(F["grades"]), "key"])
    sel = np.isin(key[pairs["st"].to_numpy()], list(want))
    pp = pairs[sel]
    p = pd.DataFrame({"key": key[pp["st"]], "st": pp["st"].to_numpy(), "img": pp["img"].to_numpy(),
                      "seq": im["sequence_id"].to_numpy()[pp["img"]],
                      "age": im["age_months"].to_numpy()[pp["img"]],
                      "pano": im["is_pano"].to_numpy()[pp["img"]],
                      "q": im["quality_score"].to_numpy()[pp["img"]]})
    n_st = cov.set_index("key")["n_stations"]
    ranked = rank_sequences(p, n_st, F)
    ranked["n_seq"] = ranked.groupby("key")["seq"].transform("size")
    best = ranked[ranked["seq_rank"] == 0].set_index("key")
    second = ranked[ranked["seq_rank"] == 1].set_index("key")
    reasons = {k: why(b, second.loc[k] if k in second.index else None, F) for k, b in best.iterrows()}

    chosen = p.merge(best[["seq"]].reset_index(), on=["key", "seq"])
    per_img = image_positions(chosen, sta, im)
    per_img["section_id"] = per_img["key"].str.split("|").str[0]
    per_img["direction"] = per_img["key"].str.split("|").str[1]

    out = []
    for k, g in per_img.groupby("key", sort=True):
        d = g["direction"].iat[0]
        g = g.sort_values("along_m", ascending=(d == "fwd"))
        m = g["along_m"].to_numpy() * (1 if d == "fwd" else -1)
        kept = g.iloc[thin(m, F["min_gap_m"], F["max_frames"])]
        gaps = np.diff(np.r_[np.nan, kept["along_m"].to_numpy()])
        kept = kept.assign(rank=np.arange(1, len(kept) + 1), gap_m=np.abs(gaps), reason=reasons[k])
        out.append(kept)
    fp = pd.concat(out, ignore_index=True)
    ii = fp["img"].to_numpy()
    fp["image_id"] = im["image_id"].to_numpy()[ii]
    fp["sequence_id"] = im["sequence_id"].to_numpy()[ii]
    fp["captured_at"] = pd.to_datetime(im["captured_at"].to_numpy()[ii], unit="ms", utc=True)
    fp["is_pano"] = im["is_pano"].to_numpy()[ii]
    fp["camera_type"] = im["camera_type"].to_numpy()[ii]
    fp["quality_score"] = im["quality_score"].to_numpy()[ii]
    conv = convergence(im["lon"].to_numpy()[ii], im["lat"].to_numpy()[ii])
    along_true = (fp["road_bearing_grid"].to_numpy() + conv) % 360
    fp["view_yaw_deg"] = np.where(fp["is_pano"], np.round(along_true, 2), np.nan)   # 'along'; 'against' = +180
    return fp[["section_id", "direction", "rank", "image_id", "sequence_id", "captured_at", "is_pano", "camera_type",
               "quality_score", "along_m", "gap_m", "view_yaw_deg", "reason"]]


# ---------------------------------------------------------------- main
def km_by_grade(cov: pd.DataFrame, secs: pd.DataFrame, links: pd.DataFrame) -> dict:
    """Road-km per zone and grade; each direction of a two-way road counts half (G0 convention)."""
    c = cov.merge(secs[["section_id", "link_id", "length_m"]], on="section_id").merge(links[["link_id", "zone", "oneway"]], on="link_id")
    c["km"] = c["length_m"] / 1000 / np.where(c["oneway"], 1, 2)
    t = c.pivot_table(index="zone", columns="grade", values="km", aggfunc="sum", fill_value=0).round(2)
    return {z: {g: float(v) for g, v in row.items()} for z, row in t.iterrows()}


def run(rules: Rules) -> dict:
    C, G, F = rules.data["coverage"], rules.data["grade"], rules.data["frame_selection"]
    asof = datetime.fromisoformat(F["asof"]).replace(tzinfo=timezone.utc)
    asof_ms = asof.timestamp() * 1000
    zs = zones(rules)
    paths = [RAW_DIR / f"{z}.jsonl" for z in zs]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        sys.exit(f"missing image metadata (run python -m rams.mapillary.ingest): {missing}")
    im = add_motion(load_images(paths, asof_ms), C["motion_min_step_m"])
    elig = eligible(im, C)
    links, secs, sta = load_network(C[F["road_classes"]])
    pairs = observe_pairs(sta, im, elig, C)
    cov = coverage(sta, im, pairs, G, asof_ms)
    fp = pick_frames(sta, im, pairs, cov, F)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    im_out = im.drop(columns=["lon", "lat"]).assign(eligible=elig)
    im_out.to_csv(OUT_DIR / "mly_image.csv.gz", index=False, float_format="%.3f")
    cov[["section_id", "direction", "n_stations", "n_observed", "observed_fraction", "newest_capture",
         "median_capture_age_days", "n_images", "n_sequences", "grade"]].to_csv(
        OUT_DIR / "coverage.csv.gz", index=False, float_format="%.4f")
    fp.to_csv(OUT_DIR / "frame_pick.csv.gz", index=False, float_format="%.2f")

    net_manifest = json.loads((NET_DIR / "manifest.json").read_text())
    picked_keys = fp.groupby(["section_id", "direction"]).size()
    manifest = {
        "task": "1.2", "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "crs": f"EPSG:{CRS}",
        "rules_version": rules.version, "rules_hash": rules.hash, "asof": F["asof"],
        "network_rules_hash": net_manifest.get("rules_hash"),
        "inputs": {p.name: sha256(p) for p in paths},
        "images": {"total": int(len(im)), "eligible": int(elig.sum()), "pano": int(im["is_pano"].sum()),
                   "eligible_pano": int((elig & im["is_pano"].to_numpy()).sum())},
        "observe_pairs": int(len(pairs)),
        "section_directions": {"total": int(len(cov)), "by_grade": cov["grade"].value_counts().to_dict()},
        "km_by_grade": km_by_grade(cov, secs, links),
        "frames": {"total": int(len(fp)), "section_directions": int(len(picked_keys)),
                   "pano": int(fp["is_pano"].sum()), "per_section_dir_median": float(picked_keys.median()),
                   "unique_images": int(fp["image_id"].nunique()), "sequences": int(fp["sequence_id"].nunique())},
        "counts": {"mly_image": int(len(im_out)), "coverage": int(len(cov)), "frame_pick": int(len(fp))},
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
    return manifest


def main() -> None:
    m = run(load_rules(RULES_DIR / "open-v0.1.yaml"))
    print(json.dumps({k: m[k] for k in ("images", "section_directions", "km_by_grade", "frames")}, indent=1))


if __name__ == "__main__":
    main()
