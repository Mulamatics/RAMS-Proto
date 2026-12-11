"""Task 1.1: OSM ways -> links -> ~100 m sections -> 5 m stations per direction.

Metres in EPSG:32643. Every threshold comes from the rules file (`coverage:` and
`network:` in rules/open-v0.1.yaml). The cutting matches the G0 coverage audit
(audit/coverage/grade.py): n = max(1, round(L / 100)) equal sections per link and
m = max(1, round(len / 5)) stations per section, placed at the midpoints of equal
steps, so G0 grades stay comparable.

Conventions
- A link is a chain of OSM ways that continue the same road (same class, name
  and one-way status, joined end to end where no other road meets), clipped to
  one zone box (one piece per clip part). Junctions always end a link. Its
  geometry runs in the legal direction of travel for one-way roads (`oneway=-1`
  ways are reversed), so one-way links have only direction "fwd".
- IDs are ours, never OSM IDs: link_id = "L" + 10 hex chars of
  sha1(zone, way id, piece); section_id = link_id + "-" + seq (3 digits);
  station_id = section_id + "-" + "f"/"r" + index (3 digits). They are stable for
  a given OSM snapshot and rules file (link_id hashes the sorted way IDs). OSM way IDs are kept only as a crosswalk.
- Station `m` is measured from the start of the link; `bearing` is the direction
  of travel for that station's direction, degrees clockwise from grid north.

Usage: python -m rams.network.build            (all active zones -> data/network/)
       python -m rams.network.build ZONE ...   (those zones only -> data/network/partial/)
Zone names must be active zones in the rules file; any other name is an error.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from pyproj import Transformer
import shapely
from shapely import wkt
from shapely.geometry import LineString, box
from shapely.ops import substring

from rams.rules import RULES_DIR, Rules, load_rules, select_zones, zones

ROOT = RULES_DIR.parent
OUT_DIR = ROOT / "data/network"
CRS = 32643
_TO_M = Transformer.from_crs(4326, CRS, always_xy=True).transform
BEARING_HALF_SPAN_M = 2.0  # bearing is taken over +-2 m around each station (as in grade.py)


@dataclass
class Link:
    link_id: str
    zone: str
    osm_way_ids: list[int]   # crosswalk only, in chain order
    piece: int
    road_class: str          # OSM highway value; the IRC:86 class mapping is still to do
    road_name: str
    oneway: bool
    lanes: int | None
    surface: str | None
    geom: LineString         # EPSG:32643, in the direction of travel if one-way


@dataclass
class Section:
    section_id: str
    link_id: str
    seq: int
    m_from: float
    m_to: float
    geom: LineString


@dataclass
class Station:
    station_id: str
    section_id: str
    direction: str           # "fwd" (along the link geometry) or "rev"
    idx: int
    m: float
    bearing: float
    x: float
    y: float


@dataclass
class BuildStats:
    ways_in: int = 0
    ways_wrong_class: int = 0
    pieces_dropped_short: int = 0
    km_dropped_short: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)


def _link_id(zone: str, way_ids: list[int], piece: int) -> str:
    ids = ",".join(map(str, sorted(way_ids)))
    return "L" + hashlib.sha1(f"{zone}:{ids}:{piece}".encode()).hexdigest()[:10]


def _int_or_none(v: Any) -> int | None:
    try:
        return int(str(v).split(";")[0])
    except (TypeError, ValueError):
        return None


def oneway_of(tags: dict[str, str], implied: Iterable[str]) -> tuple[bool, bool]:
    """(oneway, reverse). reverse=True means OSM's way direction is against travel."""
    ow = tags.get("oneway")
    if ow == "-1":
        return True, True
    if ow in ("yes", "true", "1"):
        return True, False
    if ow in ("no", "false", "0"):
        return False, False
    if tags.get("junction") in ("roundabout", "circular"):
        return True, False
    return tags.get("highway") in set(implied), False


Pt = tuple[float, float]


@dataclass
class _Way:
    way_id: int
    hw: str
    name: str
    oneway: bool
    lanes: int | None
    surface: str | None
    coords: list[Pt]          # lon/lat, in the direction of travel if one-way

    @property
    def key(self) -> tuple:
        return (self.hw, self.name, self.oneway)


def _ways(elements: list[dict], rules: Rules, st: BuildStats) -> list[_Way]:
    net = rules.data["network"]
    classes = set(net["road_classes_network"])
    out = []
    for e in elements:
        if e.get("type", "way") != "way" or "geometry" not in e:
            continue
        st.ways_in += 1
        tags = e.get("tags") or {}
        hw = tags.get("highway")
        if hw not in classes:
            st.ways_wrong_class += 1
            continue
        pts = [(p["lon"], p["lat"]) for p in e["geometry"] if p]
        if len(pts) < 2:
            continue
        oneway, rev = oneway_of(tags, net["implied_oneway_classes"])
        out.append(_Way(int(e["id"]), hw, tags.get("name") or tags.get("ref") or "", oneway,
                        _int_or_none(tags.get("lanes")), tags.get("surface"), pts[::-1] if rev else pts))
    return out


def merge_through_ways(ways: list[_Way]) -> list[list[tuple[_Way, bool]]]:
    """Chain ways that continue the same road: same class, name and one-way status,
    meeting end to end at a point that is the end of exactly those two ways and is
    not a vertex of any other way (so not a junction). Returns chains of
    (way, flipped). One-way ways are never flipped; two-way ways may be.
    """
    ends: dict[Pt, list[tuple[int, str]]] = {}
    interior: dict[Pt, int] = {}
    for i, w in enumerate(ways):
        ends.setdefault(w.coords[0], []).append((i, "start"))
        ends.setdefault(w.coords[-1], []).append((i, "end"))
        for c in w.coords[1:-1]:
            interior[c] = interior.get(c, 0) + 1

    def partner(pt: Pt, i: int) -> tuple[int, str] | None:
        e = ends.get(pt, [])
        if len(e) != 2 or interior.get(pt) or e[0][0] == e[1][0]:
            return None
        (a, ea), (b, eb) = e
        j, ej = (b, eb) if a == i else (a, ea)
        mine = ea if a == i else eb
        if ways[j].key != ways[i].key:
            return None
        if ways[i].oneway and mine == ej:     # one-way: must be head-to-tail
            return None
        return j, ej

    def oriented(i: int, flipped: bool) -> tuple[Pt, Pt]:
        c = ways[i].coords
        return (c[-1], c[0]) if flipped else (c[0], c[-1])

    used = [False] * len(ways)
    chains = []
    for i0 in range(len(ways)):
        if used[i0]:
            continue
        # walk back to the head of the chain
        head, seen = (i0, False), {i0}
        while True:
            i, f = head
            p = partner(oriented(i, f)[0], i)
            if p is None or p[0] in seen or used[p[0]]:
                break
            j, ej = p
            head = (j, ej == "start")        # j's oriented end must touch our start
            seen.add(j)
        # walk forward from the head
        chain, cur = [head], head
        used[head[0]] = True
        while True:
            i, f = cur
            p = partner(oriented(i, f)[1], i)
            if p is None or used[p[0]]:
                break
            j, ej = p
            cur = (j, ej == "end")           # j's oriented start must touch our end
            chain.append(cur)
            used[j] = True
        chains.append([(ways[i], f) for i, f in chain])
    return chains


def links_from_overpass(elements: list[dict], zone: str, bbox: list[float], rules: Rules,
                        stats: BuildStats | None = None) -> list[Link]:
    """Merge through-ways, clip each chain to the zone box (lon/lat), project to
    metres and drop slivers shorter than network.min_link_length_m."""
    net = rules.data["network"]
    min_len = float(net["min_link_length_m"])
    st = stats or BuildStats()
    ways = _ways(elements, rules, st)
    chains = merge_through_ways(ways) if net.get("merge_through_ways", True) else [[(w, False)] for w in ways]
    st.extra["chains"] = st.extra.get("chains", 0) + len(chains)
    clip = box(*bbox)
    out: list[Link] = []
    for chain in chains:
        pts: list[Pt] = []
        for w, f in chain:
            c = w.coords[::-1] if f else w.coords
            pts.extend(c if not pts else c[1:])
        ln = LineString(pts)
        if not ln.intersects(clip):
            continue
        part = ln.intersection(clip)
        parts = [part] if part.geom_type == "LineString" else [
            g for g in getattr(part, "geoms", []) if g.geom_type == "LineString"]
        w0 = chain[0][0]
        way_ids = [w.way_id for w, _ in chain]
        lanes = {w.lanes for w, _ in chain}
        surf = {w.surface for w, _ in chain}
        for i, g in enumerate(parts):
            gm = shapely.transform(g, lambda c: np.column_stack(_TO_M(c[:, 0], c[:, 1])))
            if gm.length < min_len:
                st.pieces_dropped_short += 1
                st.km_dropped_short += gm.length / 1000
                continue
            out.append(Link(
                link_id=_link_id(zone, way_ids, i), zone=zone, osm_way_ids=way_ids, piece=i,
                road_class=w0.hw, road_name=w0.name, oneway=w0.oneway,
                lanes=lanes.pop() if len(lanes) == 1 else None,
                surface=surf.pop() if len(surf) == 1 else None, geom=gm))
    return out


def cut_sections(link: Link, section_length_m: float) -> list[Section]:
    g = link.geom
    n = max(1, round(g.length / section_length_m))
    step = g.length / n
    secs = []
    for i in range(n):
        a, b = i * step, (i + 1) * step if i < n - 1 else g.length
        secs.append(Section(f"{link.link_id}-{i:03d}", link.link_id, i, a, b, substring(g, a, b)))
    return secs


def _bearing(g: LineString, m: np.ndarray) -> np.ndarray:
    ahead = np.array([g.interpolate(min(d + BEARING_HALF_SPAN_M, g.length)).coords[0] for d in m])
    back = np.array([g.interpolate(max(d - BEARING_HALF_SPAN_M, 0.0)).coords[0] for d in m])
    v = ahead - back
    return np.degrees(np.arctan2(v[:, 0], v[:, 1])) % 360


def place_stations(link: Link, sec: Section, spacing_m: float) -> list[Station]:
    """Stations at the midpoints of m equal steps; both directions unless one-way.

    'rev' stations share positions with 'fwd' but are numbered in their own
    travel order and carry the opposite bearing.
    """
    length = sec.m_to - sec.m_from
    k = max(1, round(length / spacing_m))
    m = sec.m_from + (np.arange(k) + 0.5) * length / k
    xy = np.array([link.geom.interpolate(d).coords[0] for d in m])
    brg = _bearing(link.geom, m)
    out = [Station(f"{sec.section_id}-f{i:03d}", sec.section_id, "fwd", i, float(m[i]), float(brg[i]),
                   float(xy[i, 0]), float(xy[i, 1])) for i in range(k)]
    if not link.oneway:
        for j, i in enumerate(range(k - 1, -1, -1)):
            out.append(Station(f"{sec.section_id}-r{j:03d}", sec.section_id, "rev", j, float(m[i]),
                               float((brg[i] + 180) % 360), float(xy[i, 0]), float(xy[i, 1])))
    return out


def build(links: list[Link], rules: Rules) -> tuple[list[Section], list[Station]]:
    cov = rules.data["coverage"]
    L, sp = float(cov["section_length_m"]), float(cov["station_spacing_m"])
    secs, stas = [], []
    for ln in links:
        for s in cut_sections(ln, L):
            secs.append(s)
            stas.extend(place_stations(ln, s, sp))
    return secs, stas


# ---------------------------------------------------------------- outputs

def _r(v: float, nd: int = 3) -> float:
    return round(float(v), nd)


def _wkt(g: LineString) -> str:
    return wkt.dumps(g, rounding_precision=3)


def write_outputs(out_dir: Path, links: list[Link], secs: list[Section], stas: list[Station],
                  manifest: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with gzip.open(out_dir / "links.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["link_id", "zone", "road_name", "road_class", "oneway", "lanes", "surface",
                    "osm_way_ids", "length_m", "geom_wkt"])
        for l in links:
            w.writerow([l.link_id, l.zone, l.road_name, l.road_class, l.oneway, l.lanes or "", l.surface or "",
                        ";".join(map(str, l.osm_way_ids)), _r(l.geom.length), _wkt(l.geom)])
    with gzip.open(out_dir / "sections.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section_id", "link_id", "seq", "m_from", "m_to", "length_m", "geom_wkt"])
        for s in secs:
            w.writerow([s.section_id, s.link_id, s.seq, _r(s.m_from), _r(s.m_to), _r(s.m_to - s.m_from), _wkt(s.geom)])
    with gzip.open(out_dir / "stations.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["station_id", "section_id", "direction", "idx", "m", "bearing_deg", "x", "y"])
        for t in stas:
            w.writerow([t.station_id, t.section_id, t.direction, t.idx, _r(t.m), _r(t.bearing, 2), _r(t.x), _r(t.y)])
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def summarise(links: list[Link], secs: list[Section], stas: list[Station]) -> dict[str, Any]:
    by_zone: dict[str, dict[str, Any]] = {}
    link_zone = {l.link_id: l.zone for l in links}
    for l in links:
        z = by_zone.setdefault(l.zone, {"links": 0, "km": 0.0, "km_by_class": {}, "sections": 0,
                                        "stations": 0, "one_way_links": 0})
        z["links"] += 1
        z["km"] += l.geom.length / 1000
        z["km_by_class"][l.road_class] = z["km_by_class"].get(l.road_class, 0.0) + l.geom.length / 1000
        z["one_way_links"] += l.oneway
    sec_zone = {}
    for s in secs:
        z = link_zone[s.link_id]
        sec_zone[s.section_id] = z
        by_zone[z]["sections"] += 1
    for t in stas:
        by_zone[sec_zone[t.section_id]]["stations"] += 1
    for z in by_zone.values():
        z["km"] = round(z["km"], 2)
        z["km_by_class"] = {k: round(v, 2) for k, v in sorted(z["km_by_class"].items(), key=lambda kv: -kv[1])}
    lens = np.array([s.m_to - s.m_from for s in secs]) if secs else np.zeros(1)
    return {"zones": by_zone,
            "section_length_m": {"min": _r(lens.min(), 1), "p5": _r(np.percentile(lens, 5), 1),
                                 "median": _r(np.median(lens), 1), "p95": _r(np.percentile(lens, 95), 1),
                                 "max": _r(lens.max(), 1)}}


def snapshot_warnings(snapshots: dict[str, str | None], max_spread_days: float) -> list[str]:
    """Zones whose road file has no snapshot date, and zones built from snapshots
    further apart than max_spread_days (e.g. one zone re-fetched from a lagging mirror)."""
    out, ts = [], {}
    for z, s in snapshots.items():
        try:
            ts[z] = datetime.fromisoformat(str(s).replace("Z", "+00:00")) if s else None
        except ValueError:
            ts[z] = None
        if ts[z] is None:
            out.append(f"{z}: road file has no readable OSM snapshot timestamp ({s!r})")
    dated = [t for t in ts.values() if t]
    if len(dated) > 1:
        spread = (max(dated) - min(dated)).total_seconds() / 86400
        if spread > max_spread_days:
            out.append(f"zone snapshots are {spread:.0f} days apart (limit {max_spread_days:g}): "
                       + ", ".join(f"{z} {s}" for z, s in snapshots.items() if s))
    return out


def main(argv: list[str], out_dir: Path | None = None) -> None:
    """Build every active zone into data/network/, or only the named zones into
    data/network/partial/. A partial build never replaces the full outputs, which
    load_pg reads, so building one zone cannot drop the others from PostGIS.
    """
    rules = load_rules(RULES_DIR / "open-v0.1.yaml")
    try:
        todo = select_zones(rules, argv)
    except ValueError as ex:
        sys.exit(str(ex))
    if not todo:
        sys.exit("no active zones in the rules file; nothing built")
    partial = set(todo) != set(zones(rules))
    full_dir = out_dir or OUT_DIR
    dest = full_dir / "partial" if partial else full_dir
    all_links: list[Link] = []
    snapshots: dict[str, str | None] = {}
    stats: dict[str, dict[str, Any]] = {}
    for z, cfg in todo.items():
        src = ROOT / cfg["roads"]
        if not src.exists():
            sys.exit(f"{z}: {src.relative_to(ROOT)} missing; run python -m rams.network.osm first")
        d = json.loads(src.read_text())
        snapshots[z] = d.get("osm3s", {}).get("timestamp_osm_base")
        st = BuildStats()
        zone_links = links_from_overpass(d["elements"], z, cfg["bbox"], rules, st)
        if not zone_links:
            sys.exit(f"{z}: no links built from {src.relative_to(ROOT)} ({st.ways_in} ways in); outputs not written")
        all_links.extend(zone_links)
        stats[z] = {"ways_in": st.ways_in, "chains": st.extra.get("chains", 0), "ways_wrong_class": st.ways_wrong_class,
                    "pieces_dropped_short": st.pieces_dropped_short,
                    "km_dropped_short": round(st.km_dropped_short, 3),
                    "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest()[:16]}
    for w in snapshot_warnings(snapshots, float(rules.data["network"]["max_snapshot_age_days"])):
        print("warning:", w, file=sys.stderr)
    ids = [l.link_id for l in all_links]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate link_id: hash collision or repeated way piece")
    secs, stas = build(all_links, rules)
    manifest = {
        "task": "1.1", "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "crs": f"EPSG:{CRS}", "rules_version": rules.version, "rules_hash": rules.hash,
        "zones_built": list(todo), "partial": partial,
        "osm_snapshot": snapshots, "inputs": stats,
        "counts": {"links": len(all_links), "sections": len(secs), "stations": len(stas)},
        **summarise(all_links, secs, stas),
    }
    write_outputs(dest, all_links, secs, stas, manifest)
    print(json.dumps(manifest["counts"]), "->", dest)
    for z, v in manifest["zones"].items():
        print(f"  {z}: {v['links']} links, {v['km']} km, {v['sections']} sections, {v['stations']} stations")
    if partial:
        print(f"partial build ({', '.join(todo)}): {full_dir} is unchanged; load_pg does not load partial builds")


if __name__ == "__main__":
    main(sys.argv[1:])
