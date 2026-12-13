"""Task 1.4: asset layer from Mapillary map features (signs, lights, manholes).

Mapillary publishes its own detections as map features (main plan Section 3.4),
so this inventory needs no model of ours. Only IDs, classes, positions and dates
are stored, never pixels.

1. crawl: GET /map_features for each active zone, in cells as for images
   (rams.mapillary.ingest). Unlike /images, /map_features does not fill up to
   the limit on a dense cell: it returns a partial set (1,825 of 4,209 on one
   0.02 deg cell), and which features a box returns depends on where the box sits,
   not only its size: the same 0.005 deg box returned 47 features centred on a
   point and 28 when shifted by 0.0015 deg. So the crawl starts from small cells
   (`assets.start_cell_deg`), splits a cell at `assets.split_at` rows, and runs
   once per offset in `assets.grid_offsets`, keeping the union. Mapillary's
   vector tiles are thinned as well (169 of ~1,060 features), so they are no
   way round it.
   Writes data/raw/mapillary/features/<zone>.jsonl.
2. build: keep the classes in rules `assets.groups`, drop backs of signs and
   lights, drop unclassified signs within `sign_dedupe_m` of a classified sign
   (the sign kept takes the earliest first_seen and latest last_seen of both),
   assign each feature to its nearest section within `max_offset_m`.
   Writes data/assets/mly_feature.csv.gz and manifest.json.
3. load: replace the PostGIS table mly_feature (db/migrations/003_assets.sql).
   Needs the network tables (python -m rams.network.load_pg) first. Refuses if the
   network is not the one the assets were assigned to in step 2.

4. check: recall of the crawl on sample cells against small-tile queries
   (writes data/assets/crawl_check.json).

Usage: python -m rams.mapillary.features [crawl|build|all|load|check]   (all = crawl + build)
"""
from __future__ import annotations

import fnmatch
import gzip
import hashlib
import json
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.spatial import cKDTree

from rams.mapillary.ingest import Client, crawl
from rams.mapillary.select import MS_PER_MONTH, sha256
from rams.mapillary.token import mapillary_token
from rams.network.build import OUT_DIR as NET_DIR
from rams.rules import RULES_DIR, Rules, load_rules, zones

ROOT = RULES_DIR.parent
RAW_DIR = ROOT / "data/raw/mapillary/features"
OUT_DIR = ROOT / "data/assets"
CRS = 32643


# ---------------------------------------------------------------- crawl
def crawl_zones(rules: Rules, names: list[str] | None = None) -> None:
    A, M = rules.data["assets"], rules.data["coverage"]["mapillary"]
    zs = zones(rules)
    client = Client(mapillary_token(), int(M["result_limit"]), api=A["api"], fields=A["fields"],
                    split_at=int(A["split_at"]))
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cell = float(A["start_cell_deg"])
    for z in names or list(zs):
        t0 = time.time()
        seen: dict[str, dict] = {}
        stats = {"calls": 0, "splits": 0, "capped_at_min": 0, "per_grid": []}
        w, s, e, n = zs[z]["bbox"]
        for off in A["grid_offsets"]:          # each grid shifted by this share of a cell; results are unioned
            d = off * cell
            got, st = crawl((w - d, s - d, e, n), client, float(M["max_bbox_sq_deg"]), float(M["min_cell_deg"]),
                            start_cell=cell)
            stats["per_grid"].append({"offset": off, "features": len(got), "new": len(got.keys() - seen.keys())})
            seen.update(got)
            for k in ("calls", "splits", "capped_at_min"):
                stats[k] += st[k]
        out = RAW_DIR / f"{z}.jsonl"
        tmp = out.with_suffix(".jsonl.part")
        with open(tmp, "w") as f:
            for r in seen.values():
                f.write(json.dumps(r) + "\n")
        tmp.replace(out)
        stats.update(zone=z, bbox=zs[z]["bbox"], features=len(seen), fields=A["fields"], rules_hash=rules.hash,
                     fetched_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), seconds=round(time.time() - t0))
        out.with_suffix(".meta.json").write_text(json.dumps(stats, indent=1))
        print(json.dumps({k: stats[k] for k in ("zone", "features", "calls", "splits", "capped_at_min", "seconds")}), flush=True)


def check_crawl(rules: Rules, n_random: int = 20, n_dense: int = 5, seed: int = 1) -> dict:
    """Recall of the crawl on sample cells against a reference made from small tiles.

    Reference for a cell: the union of `start_cell_deg / 2` tiles over the cell and a
    one-tile ring, on two grids half a tile apart, keeping features whose position is in
    the cell. It is not ground truth (it can miss features too), so 'extra' is reported.
    """
    import random
    from collections import Counter
    A, zs = rules.data["assets"], zones(rules)
    paths = [RAW_DIR / f"{z}.jsonl" for z in zs]
    have: dict[str, tuple] = {}
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            have[r["id"]] = (*r["geometry"]["coordinates"], r.get("object_value") or "")
    cell = float(A["start_cell_deg"]); t = cell / 2
    cnt = Counter((int(x // cell), int(y // cell)) for x, y, _ in have.values())
    random.seed(seed)
    cells = [c for c, _ in cnt.most_common(n_dense)] + random.sample(sorted(cnt), n_random)
    client = Client(mapillary_token(), 2000, api=A["api"], fields=["id", "object_value", "geometry"])
    tot = {"ref": 0, "missing": 0, "extra": 0, "ref_assets": 0, "missing_assets": 0}
    worst = []
    for i, j in cells:
        C = (i * cell, j * cell, (i + 1) * cell, (j + 1) * cell)
        ref: dict[str, str] = {}
        for off in (0, 0.5):
            for a in range(-1, 3):
                for b in range(-1, 3):
                    x0, y0 = C[0] + (a + off) * t, C[1] + (b + off) * t
                    rows, _ = client.fetch((x0, y0, x0 + t, y0 + t))
                    for r in rows:
                        X, Y = r["geometry"]["coordinates"]
                        if C[0] <= X < C[2] and C[1] <= Y < C[3]:
                            ref[r["id"]] = r.get("object_value") or ""
        mine = {k for k, (x, y, _) in have.items() if C[0] <= x < C[2] and C[1] <= y < C[3]}
        miss = ref.keys() - mine
        is_asset = {k for k, v in ref.items() if group_of(v, A["groups"], A["exclude"])}
        tot["ref"] += len(ref); tot["missing"] += len(miss); tot["extra"] += len(mine - ref.keys())
        tot["ref_assets"] += len(is_asset); tot["missing_assets"] += len(miss & is_asset)
        if miss:
            worst.append({"cell": [round(v, 5) for v in C], "ref": len(ref), "missing": len(miss)})
    tot["cells"] = len(cells)
    tot["recall"] = round(1 - tot["missing"] / max(tot["ref"], 1), 4)
    tot["recall_assets"] = round(1 - tot["missing_assets"] / max(tot["ref_assets"], 1), 4)
    tot["cells_with_misses"] = sorted(worst, key=lambda w: -w["missing"])[:10]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "crawl_check.json").write_text(json.dumps(tot, indent=1))
    return tot


# ---------------------------------------------------------------- build steps
def group_of(value: str, groups: dict[str, list[str]], exclude: list[str]) -> str | None:
    """The asset group of a Mapillary object_value, or None if it is not an asset we keep."""
    if any(fnmatch.fnmatchcase(value, p) for p in exclude):
        return None
    for g, pats in groups.items():
        if any(fnmatch.fnmatchcase(value, p) for p in pats):
            return g
    return None


def zone_of(lon: np.ndarray, lat: np.ndarray, zs: dict) -> np.ndarray:
    """Zone per point; boxes are half-open (W <= lon < E, S <= lat < N) so shared edges go to one zone."""
    out = np.full(len(lon), None, dtype=object)
    for z, cfg in zs.items():
        w, s, e, n = cfg["bbox"]
        hit = (out == None) & (lon >= w) & (lon < e) & (lat >= s) & (lat < n)  # noqa: E711
        out[hit] = z
    return out


def dedupe_signs(f: pd.DataFrame, classified_type: str, radius_m: float) -> np.ndarray:
    """Row number of the sign each row is a duplicate of, or -1.

    A duplicate is an unclassified sign within radius_m of a classified one (the same sign,
    detected twice); it belongs to the nearest classified sign.
    """
    sign = (f["group"] == "sign").to_numpy()
    cls = sign & (f["object_type"] == classified_type).to_numpy()
    into = np.full(len(f), -1)
    if not cls.any():
        return into
    tree = cKDTree(f.loc[cls, ["x", "y"]].to_numpy())
    cand = np.flatnonzero(sign & ~cls)
    if len(cand):
        d, i = tree.query(f.iloc[cand][["x", "y"]].to_numpy(), distance_upper_bound=radius_m)
        near = np.isfinite(d)
        into[cand[near]] = np.flatnonzero(cls)[i[near]]
    return into


def merge_duplicates(f: pd.DataFrame, into: np.ndarray) -> pd.DataFrame:
    """Drop the duplicates found by dedupe_signs; the row kept takes the earliest first_seen and latest last_seen."""
    dup = into >= 0
    owner = np.where(dup, into, np.arange(len(f)))
    f = f.assign(first_seen=f["first_seen"].groupby(owner).transform("min"),
                 last_seen=f["last_seen"].groupby(owner).transform("max"))
    return f[~dup].reset_index(drop=True)


def assign_sections(f: pd.DataFrame, secs: pd.DataFrame, max_offset_m: float) -> pd.DataFrame:
    """Nearest section within max_offset_m: section_id, link_id, offset_m, along_m (from link start), side (L/R of geom)."""
    geoms = shapely.from_wkt(secs["geom_wkt"].to_numpy())
    pts = shapely.points(f["x"].to_numpy(), f["y"].to_numpy())
    tree = shapely.STRtree(geoms)
    (pi, gi), dist = tree.query_nearest(pts, max_distance=max_offset_m, return_distance=True, all_matches=False)
    out = pd.DataFrame(index=f.index, columns=["section_id", "link_id", "offset_m", "along_m", "side"], dtype=object)
    if len(pi):
        g, p = geoms[gi], pts[pi]
        t = shapely.line_locate_point(g, p)
        a, b = shapely.line_interpolate_point(g, np.maximum(t - 0.5, 0)), shapely.line_interpolate_point(g, np.minimum(t + 0.5, shapely.length(g)))
        ax, ay, bx, by = shapely.get_x(a), shapely.get_y(a), shapely.get_x(b), shapely.get_y(b)
        cross = (bx - ax) * (f["y"].to_numpy()[pi] - ay) - (by - ay) * (f["x"].to_numpy()[pi] - ax)
        idx = f.index[pi]
        out.loc[idx, "section_id"] = secs["section_id"].to_numpy()[gi]
        out.loc[idx, "link_id"] = secs["link_id"].to_numpy()[gi]
        out.loc[idx, "offset_m"] = dist
        out.loc[idx, "along_m"] = secs["m_from"].to_numpy()[gi] + t
        out.loc[idx, "side"] = np.where(cross > 0, "L", "R")
    return out


def load_features(paths) -> pd.DataFrame:
    rows: dict[str, dict] = {}
    for p in paths:
        with open(p) as fh:
            for line in fh:
                r = json.loads(line)
                rows[r["id"]] = r
    recs = [r for r in rows.values() if (r.get("geometry") or {}).get("type") == "Point"]
    lon = np.array([r["geometry"]["coordinates"][0] for r in recs], dtype=float)
    lat = np.array([r["geometry"]["coordinates"][1] for r in recs], dtype=float)
    x, y = Transformer.from_crs(4326, CRS, always_xy=True).transform(lon, lat)
    return pd.DataFrame({
        "feature_id": [r["id"] for r in recs], "class_value": [r.get("object_value") or "" for r in recs],
        "object_type": [r.get("object_type") for r in recs], "lon": lon, "lat": lat, "x": x, "y": y,
        "first_seen": pd.to_datetime([r.get("first_seen_at") for r in recs], utc=True),
        "last_seen": pd.to_datetime([r.get("last_seen_at") for r in recs], utc=True),
        "aligned_direction": [r.get("aligned_direction") for r in recs]})


# ---------------------------------------------------------------- build
def network_hash() -> str:
    """Hash of the links and sections that assets are assigned to. Contents only: gzip headers hold a timestamp."""
    h = hashlib.sha256()
    for name in ("links.csv.gz", "sections.csv.gz"):
        with gzip.open(NET_DIR / name, "rb") as fh:
            while b := fh.read(1 << 20):
                h.update(b)
    return h.hexdigest()[:16]


def build(rules: Rules) -> dict:
    A = rules.data["assets"]
    zs = zones(rules)
    paths = [RAW_DIR / f"{z}.jsonl" for z in zs]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        sys.exit(f"missing map features (run python -m rams.mapillary.features crawl): {missing}")
    f = load_features(paths)
    n_raw = len(f)
    f["zone"] = zone_of(f["lon"].to_numpy(), f["lat"].to_numpy(), zs)
    f = f[f["zone"].notna()].reset_index(drop=True)
    n_in_zone = len(f)
    f["group"] = [group_of(v, A["groups"], A["exclude"]) for v in f["class_value"]]
    not_asset = f["group"].isna()
    f = f[~not_asset].reset_index(drop=True)
    into = dedupe_signs(f, A["classified_sign_type"], float(A["sign_dedupe_m"]))
    f = merge_duplicates(f, into)

    classes = rules.data["network"][A["road_classes"]]
    links = pd.read_csv(NET_DIR / "links.csv.gz", usecols=["link_id", "road_class"])
    secs = pd.read_csv(NET_DIR / "sections.csv.gz", usecols=["section_id", "link_id", "m_from", "geom_wkt"])
    secs = secs[secs["link_id"].isin(links.loc[links["road_class"].isin(classes), "link_id"])].reset_index(drop=True)
    f = f.join(assign_sections(f, secs, float(A["max_offset_m"])))

    asof = pd.Timestamp(A["asof"], tz="UTC")
    f["age_months"] = (asof - f["last_seen"]).dt.total_seconds() * 1000 / MS_PER_MONTH
    f["stale"] = ~(f["age_months"] <= float(A["stale_after_months"]))   # no last_seen: age is NaN, so stale

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cols = ["feature_id", "group", "class_value", "object_type", "zone", "x", "y", "first_seen", "last_seen",
            "age_months", "stale", "aligned_direction", "section_id", "link_id", "offset_m", "along_m", "side"]
    f[cols].to_csv(OUT_DIR / "mly_feature.csv.gz", index=False, float_format="%.2f")

    on = f["section_id"].notna()
    by = f.groupby(["zone", "group"]).agg(n=("feature_id", "size"), on_section=("section_id", "count"),
                                          stale=("stale", "sum"))
    net_manifest = json.loads((NET_DIR / "manifest.json").read_text())
    manifest = {
        "task": "1.4", "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "crs": f"EPSG:{CRS}",
        "rules_version": rules.version, "rules_hash": rules.hash, "asof": A["asof"],
        "network_rules_hash": net_manifest.get("rules_hash"), "network_hash": network_hash(),
        "inputs": {p.name: sha256(p) for p in paths},
        "funnel": {"crawled_unique": n_raw, "in_zone": n_in_zone, "not_an_asset_class": int(not_asset.sum()),
                   "duplicate_signs": int((into >= 0).sum()), "kept": int(len(f)), "on_a_section": int(on.sum())},
        "no_last_seen": int(f["last_seen"].isna().sum()),
        "by_group": f["group"].value_counts().to_dict(),
        "by_zone_group": {f"{z}/{g}": {k: int(v) for k, v in row.items()} for (z, g), row in by.iterrows()},
        "offset_m_median": float(np.median(f.loc[on, "offset_m"].astype(float))) if on.any() else None,
        "counts": {"mly_feature": int(len(f))},
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
    return manifest


# ---------------------------------------------------------------- load
def check_network(manifest: dict) -> None:
    """Exit unless data/network is the network the assets were assigned to."""
    if manifest.get("network_hash") != network_hash():
        sys.exit("not loading: data/network has changed since the assets were built, or an older version built them. "
                 "Run python -m rams.mapillary.features build, then load again. Table unchanged.")


def load_pg() -> None:
    from rams.network.load_pg import _copy, connect   # needs the db extra
    manifest = json.loads((OUT_DIR / "manifest.json").read_text())
    check_network(manifest)
    with connect() as conn, conn.cursor() as cur:
        cur.execute((ROOT / "db/migrations/003_assets.sql").read_text())
        cur.execute("TRUNCATE mly_feature")
        n = _copy(cur, "mly_feature",
                  "feature_id text, grp text, class_value text, object_type text, zone text, x double precision, "
                  "y double precision, first_seen timestamptz, last_seen timestamptz, age_months real, stale boolean, "
                  "aligned_direction real, section_id text, link_id text, offset_m real, along_m real, side text",
                  OUT_DIR / "mly_feature.csv.gz",
                  "INSERT INTO mly_feature SELECT feature_id, grp, class_value, object_type, zone, first_seen, last_seen, "
                  "stale, aligned_direction, section_id, link_id, offset_m, along_m, nullif(side, ''), "
                  f"'{manifest['rules_hash']}', ST_SetSRID(ST_MakePoint(x, y), {CRS}) FROM {{stg}}")
        if n != manifest["counts"]["mly_feature"]:
            sys.exit(f"row count {n} differs from manifest {manifest['counts']['mly_feature']}")
        # data/network can be newer than the tables, so check against the loaded sections too
        cur.execute("SELECT count(*) FROM mly_feature f JOIN section s USING (section_id) "
                    "WHERE abs(ST_Distance(f.geom, s.geom) - f.offset_m) > 0.05")
        if bad := cur.fetchone()[0]:
            sys.exit(f"not loading: {bad} assets do not fit the sections in the database. "
                     "Run python -m rams.network.load_pg, then load again. Table unchanged.")
    print("loaded", {"mly_feature": n})


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    step = argv[0] if argv else "all"
    rules = load_rules(RULES_DIR / "open-v0.1.yaml")
    if step in ("crawl", "all"):
        crawl_zones(rules, argv[1:] or None)
    if step in ("build", "all"):
        m = build(rules)
        print(json.dumps({k: m[k] for k in ("funnel", "by_group", "offset_m_median")}, indent=1))
    if step == "load":
        load_pg()
    if step == "check":
        print(json.dumps(check_crawl(rules), indent=1))


if __name__ == "__main__":
    main()
