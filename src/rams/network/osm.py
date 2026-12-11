"""Get OSM drivable highways for each active zone (task 1.1).

Usage:
  python -m rams.network.osm [ZONE ...]              # source from rules: network.source
  python -m rams.network.osm --source overpass [ZONE ...]

Writes Overpass-style JSON ({"osm3s": {"timestamp_osm_base"}, "elements": [ways with
tags and geometry]}) to each zone's `roads` path in the rules file, whichever source
is used, so the builder reads one format.

- geofabrik (default): reads the local extract at network.geofabrik.pbf (download it
  with curl from network.geofabrik.url and check the .md5). One dated snapshot for
  every zone, and no dependence on a busy public server.
- overpass: per-zone bbox query; fallback only. Public servers are often at capacity
  and mirrors can lag by months (D1 came back with a July 2026 snapshot on 10 Dec).
  A reply is used only if it has no runtime-error `remark` (a timeout still returns
  HTTP 200 with partial data) and its snapshot is within network.max_snapshot_age_days.

Zone names must be active zones in the rules file; any other name is an error.

A way is kept if its own bounding box overlaps the zone box (the builder clips it).
Road classes come from network.road_classes_network. Generic User-Agent only.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from rams.rules import RULES_DIR, load_rules, select_zones

ROOT = RULES_DIR.parent
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]


# ---------------------------------------------------------------- Overpass

def query(bbox: list[float], classes: list[str]) -> str:
    w, s, e, n = bbox
    return (
        "[out:json][timeout:180];\n"
        f'way["highway"~"^({"|".join(classes)})$"]({s},{w},{n},{e});\n'
        "out tags geom meta;"
    )


def _snapshot_age_days(snap: str, now: datetime | None = None) -> float:
    ts = datetime.fromisoformat(snap.replace("Z", "+00:00"))
    return ((now or datetime.now(timezone.utc)) - ts).total_seconds() / 86400


def check_overpass(body: str, max_age_days: float, now: datetime | None = None) -> dict:
    """Parse an Overpass reply; raise ValueError unless it is complete and recent.

    HTTP 200 is not enough: on a timeout or out-of-memory error Overpass still
    answers 200 with a partial element list and a top-level `remark` such as
    "runtime error: Query timed out ...". Mirrors can also serve a snapshot that
    is months old.
    """
    try:
        d = json.loads(body)
    except ValueError:
        raise ValueError("reply is not JSON") from None
    if not isinstance(d, dict) or not isinstance(d.get("elements"), list):
        raise ValueError("reply has no element list")
    remark = str(d.get("remark") or "")
    if "error" in remark.lower():
        raise ValueError(f"incomplete result: {remark[:200]}")
    snap = (d.get("osm3s") or {}).get("timestamp_osm_base")
    if not snap:
        raise ValueError("reply has no osm3s.timestamp_osm_base")
    age = _snapshot_age_days(snap, now)
    if age > max_age_days:
        raise ValueError(f"stale snapshot {snap} ({age:.0f} days old, limit {max_age_days:g})")
    return d


def fetch_overpass(bbox: list[float], classes: list[str], out: Path, max_age_days: float,
                   tries: int = 3, pause_s: float = 20) -> tuple[int, str]:
    """Try each endpoint in turn; write `out` only from a reply that passes check_overpass.
    Returns (number of ways, snapshot timestamp)."""
    q = query(bbox, classes)
    for url in ENDPOINTS * tries:
        try:
            r = requests.post(url, data={"data": q}, headers={"User-Agent": "osm-road-network/0.1"}, timeout=240)
        except requests.RequestException as ex:
            print(url, "error", type(ex).__name__, file=sys.stderr)
            time.sleep(pause_s)
            continue
        if r.status_code != 200:
            print(url, r.status_code, file=sys.stderr)
            time.sleep(pause_s)
            continue
        try:
            d = check_overpass(r.text, max_age_days)
        except ValueError as ex:
            print(url, "rejected:", ex, file=sys.stderr)
            time.sleep(pause_s)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(r.text)
        return len(d["elements"]), d["osm3s"]["timestamp_osm_base"]
    raise RuntimeError(f"all Overpass endpoints failed for {bbox}")


# ---------------------------------------------------------------- Geofabrik

def extract_geofabrik(pbf: Path, zone_boxes: dict[str, list[float]], classes: list[str]) -> tuple[dict, str | None]:
    """One pass over the extract -> {zone: [way elements]}, snapshot timestamp."""
    import osmium

    classes_set = set(classes)
    out: dict[str, list[dict]] = {z: [] for z in zone_boxes}

    class H(osmium.SimpleHandler):
        def way(self, w):
            hw = w.tags.get("highway")
            if hw not in classes_set:
                return
            try:
                pts = [(n.lon, n.lat) for n in w.nodes]
            except osmium.InvalidLocationError:
                return
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            for z, (W, S, E, N) in zone_boxes.items():
                # way's own box overlaps the zone: a superset; the builder clips exactly
                if x0 <= E and x1 >= W and y0 <= N and y1 >= S:
                    out[z].append({"type": "way", "id": w.id, "tags": dict(w.tags),
                                   "geometry": [{"lon": round(x, 7), "lat": round(y, 7)} for x, y in pts]})

    H().apply_file(str(pbf), locations=True, idx="flex_mem")
    hdr = osmium.io.Reader(str(pbf), osmium.osm.osm_entity_bits.NOTHING).header()
    snap = hdr.get("osmosis_replication_timestamp") or None
    return out, snap


def main(argv: list[str]) -> None:
    rules = load_rules(RULES_DIR / "open-v0.1.yaml")
    net = rules.data["network"]
    source = net["source"]
    if argv[:1] == ["--source"]:
        if len(argv) < 2:
            sys.exit("--source needs a value: geofabrik or overpass")
        source, argv = argv[1], argv[2:]
    classes = net["road_classes_network"]
    max_age = float(net["max_snapshot_age_days"])
    try:
        todo = select_zones(rules, argv)
    except ValueError as ex:
        sys.exit(str(ex))
    if source == "overpass":
        for z, cfg in todo.items():
            out = ROOT / cfg["roads"]
            n, snap = fetch_overpass(cfg["bbox"], classes, out, max_age)
            print(f"{z}: {n} ways, OSM snapshot {snap} -> {out.relative_to(ROOT)}")
        return
    if source != "geofabrik":
        sys.exit(f"unknown network.source {source!r}")
    pbf = ROOT / net["geofabrik"]["pbf"]
    if not pbf.exists():
        sys.exit(f"{pbf.relative_to(ROOT)} missing. Download {net['geofabrik']['url']} (and .md5) there first.")
    ways, snap = extract_geofabrik(pbf, {z: cfg["bbox"] for z, cfg in todo.items()}, classes)
    # a local extract the user chose is only warned about, not refused
    if not snap:
        print(f"warning: {pbf.name} has no replication timestamp; snapshot date unknown", file=sys.stderr)
    elif (age := _snapshot_age_days(snap)) > max_age:
        print(f"warning: {pbf.name} snapshot {snap} is {age:.0f} days old (limit {max_age:g}); "
              f"download a fresh extract if this is not intended", file=sys.stderr)
    for z, cfg in todo.items():
        out = ROOT / cfg["roads"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"osm3s": {"timestamp_osm_base": snap, "source": f"geofabrik:{pbf.name}"},
                                   "elements": ways[z]}))
        print(f"{z}: {len(ways[z])} ways, OSM snapshot {snap} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
