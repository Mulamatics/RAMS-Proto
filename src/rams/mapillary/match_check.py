"""Task 1.3: image-to-road match check for Gate G1.

G1 (phase plan): at least 95% of 100 hand-checked images are on the right road
and facing the right direction. Settings: rules file `match_check:`.

    python -m rams.mapillary.match_check sample   # -> audit/match_check/sample.csv
    python -m rams.mapillary.match_check page     # -> audit/match_check/review.html
    python -m rams.mapillary.match_check score RESULTS.csv   # -> report_<name>.md

The sample is half random (it estimates the match rate) and half hard cases:
another road within `hard_other_road_within_m` of the image (parallel road,
service road, opposite carriageway, crossing road) or the image within
`hard_junction_within_m` of a link end. At most one frame per section-direction
and `max_per_sequence` per sequence.

The review page shows each image in Mapillary's own embedded viewer (no pixels
are stored or copied) next to a small OSM map of the assigned section.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely import transform as _shp_transform


def transform(f, g):
    """Apply a (x, y) -> (x, y) function to a geometry (shapely 2)."""
    return _shp_transform(g, lambda xy: np.column_stack(f(xy[:, 0], xy[:, 1])))

from rams.mapillary.select import OUT_DIR as FRAMES_DIR, convergence
from rams.network.build import OUT_DIR as NET_DIR
from rams.rules import RULES_DIR, load_rules

ROOT = RULES_DIR.parent
CHECK_DIR = ROOT / "audit/match_check"
TO_LL = Transformer.from_crs(32643, 4326, always_xy=True).transform
VERDICTS = ["correct", "wrong_road", "wrong_direction", "cannot_tell"]
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


def compass_word(deg: float) -> str:
    return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


# ---------------------------------------------------------------- inputs
def load_inputs():
    fp = pd.read_csv(FRAMES_DIR / "frame_pick.csv.gz", dtype={"image_id": str, "sequence_id": str})
    im = pd.read_csv(FRAMES_DIR / "mly_image.csv.gz", dtype={"image_id": str, "sequence_id": str},
                     usecols=["image_id", "x", "y", "compass_true", "make", "model"])
    secs = pd.read_csv(NET_DIR / "sections.csv.gz", usecols=["section_id", "link_id", "seq", "geom_wkt"])
    links = pd.read_csv(NET_DIR / "links.csv.gz", usecols=["link_id", "zone", "road_name", "road_class", "oneway",
                                                           "length_m", "geom_wkt"])
    sta = pd.read_csv(NET_DIR / "stations.csv.gz", usecols=["section_id", "direction", "bearing_deg", "x", "y"])
    return fp, im, secs, links, sta


def features(fp, im, secs, links, sta, R) -> pd.DataFrame:
    """One row per frame pick with what the reviewer needs and the hard-case flags."""
    M = R["match_check"]
    d = (fp.merge(im, on="image_id", how="left")
           .merge(secs[["section_id", "link_id", "seq"]], on="section_id")
           .merge(links.drop(columns="geom_wkt"), on="link_id"))
    lgeom = dict(zip(links["link_id"], shapely.from_wkt(links["geom_wkt"].to_numpy())))
    all_ids = links["link_id"].to_numpy()
    all_geoms = np.array([lgeom[i] for i in all_ids], dtype=object)
    tree = shapely.STRtree(all_geoms)
    pts = shapely.points(d["x"].to_numpy(), d["y"].to_numpy())

    # distance to the nearest link other than the assigned one
    near_idx = tree.query(pts, predicate="dwithin", distance=M["hard_other_road_within_m"] * 3)
    other = np.full(len(d), np.inf)
    other_name = np.array([""] * len(d), dtype=object)
    for p, g in zip(*near_idx):
        if all_ids[g] == d["link_id"].iat[p]:
            continue
        dist = shapely.distance(pts[p], all_geoms[g])
        if dist < other[p]:
            other[p] = dist
            other_name[p] = f"{links['road_class'].iat[g]} {links['road_name'].iat[g] if isinstance(links['road_name'].iat[g], str) else ''}".strip()
    d["other_road_m"] = np.round(other, 1)
    d["other_road"] = other_name
    # distance from the image to the nearer end of its link (along the road)
    d["junction_m"] = np.round(np.minimum(np.abs(d["along_m"]), np.abs(d["length_m"] - d["along_m"])), 1)
    d["hard_other_road"] = d["other_road_m"] <= M["hard_other_road_within_m"]
    d["hard_junction"] = d["junction_m"] <= M["hard_junction_within_m"]
    d["hard"] = d["hard_other_road"] | d["hard_junction"]

    # expected heading: travel bearing at the station nearest the image, grid -> true
    key = sta["section_id"] + "|" + sta["direction"]
    kd = d["section_id"] + "|" + d["direction"]
    sx, sy, sb = sta["x"].to_numpy(), sta["y"].to_numpy(), sta["bearing_deg"].to_numpy()
    groups = {k: np.asarray(v) for k, v in pd.Series(np.arange(len(sta))).groupby(key.to_numpy())}
    brg = np.empty(len(d))
    for i, k in enumerate(kd):
        j = groups[k]
        brg[i] = sb[j[np.argmin(np.hypot(sx[j] - d["x"].iat[i], sy[j] - d["y"].iat[i]))]]
    lon, lat = TO_LL(d["x"].to_numpy(), d["y"].to_numpy())
    d["lon"], d["lat"] = np.round(lon, 7), np.round(lat, 7)
    d["travel_bearing_true"] = np.round((brg + convergence(lon, lat)) % 360, 1)
    # what the camera faces: compass for perspective, the rendered 'along' view for 360
    d["camera_bearing_true"] = np.where(d["is_pano"], d["view_yaw_deg"], d["compass_true"]).round(1)
    return d


# ---------------------------------------------------------------- sample
def sample(d: pd.DataFrame, R) -> pd.DataFrame:
    M = R["match_check"]
    rng = np.random.default_rng(M["seed"])
    n_hard = int(round(M["n"] * (1 - M["random_share"])))
    n_rand = M["n"] - n_hard
    d = d.sample(frac=1, random_state=rng.integers(2**31)).reset_index(drop=True)   # shuffled, reproducible
    taken, per_seq, used_keys = [], {}, set()

    def take(rows: pd.DataFrame, n: int, stratum: str):
        got = 0
        for i, r in rows.iterrows():
            if got == n:
                break
            k = (r.section_id, r.direction)
            if i in taken or k in used_keys or per_seq.get(r.sequence_id, 0) >= M["max_per_sequence"]:
                continue
            taken.append(i); used_keys.add(k); per_seq[r.sequence_id] = per_seq.get(r.sequence_id, 0) + 1
            d.loc[i, "stratum"] = stratum
            got += 1
        return got

    # random half: spread over zones in proportion to their frames
    share = d["zone"].value_counts(normalize=True)
    quota = (share * n_rand).round().astype(int)
    quota.iloc[0] += n_rand - quota.sum()
    for z, q in quota.items():
        take(d[d["zone"] == z], q, "random")
    # hard half: rotate over (zone, camera) cells so each gets some
    hard = d[d["hard"] & ~d.index.isin(taken)]
    cells = [g for _, g in hard.groupby(["zone", "is_pano"])]
    while sum(1 for _ in taken) < M["n"] and any(len(c) for c in cells):
        before = len(taken)
        for c in cells:
            if len(taken) >= M["n"]:
                break
            take(c[~c.index.isin(taken)], 1, "hard")
        if len(taken) == before:
            break
    s = d.loc[taken].reset_index(drop=True)
    s.insert(0, "check_id", [f"M{i + 1:03d}" for i in range(len(s))])
    return s


SAMPLE_COLS = ["check_id", "stratum", "zone", "image_id", "sequence_id", "section_id", "direction", "link_id",
               "road_class", "road_name", "oneway", "is_pano", "camera_type", "captured_at", "lon", "lat",
               "travel_bearing_true", "camera_bearing_true", "along_m", "length_m", "other_road_m", "other_road",
               "junction_m", "hard_other_road", "hard_junction"]


# ---------------------------------------------------------------- review page
def page(s: pd.DataFrame, secs, links) -> str:
    sgeom = dict(zip(secs["section_id"], shapely.from_wkt(secs["geom_wkt"].to_numpy())))
    lgeom = shapely.from_wkt(links["geom_wkt"].to_numpy())
    tree = shapely.STRtree(lgeom)
    items = []
    for r in s.itertuples():
        p = shapely.Point(*Transformer.from_crs(4326, 32643, always_xy=True).transform(r.lon, r.lat))
        win = box(p.x - 80, p.y - 80, p.x + 80, p.y + 80)
        near = [{"type": "Feature", "properties": {"cls": links["road_class"].iat[j],
                                                    "name": links["road_name"].iat[j] if isinstance(links["road_name"].iat[j], str) else ""},
                 "geometry": mapping(transform(TO_LL, lgeom[j].intersection(win)))}
                for j in tree.query(win) if not lgeom[j].intersection(win).is_empty]
        sec = sgeom[r.section_id]
        if r.direction == "rev":
            sec = shapely.reverse(sec)
        items.append({
            "id": r.check_id, "stratum": r.stratum, "zone": r.zone, "image_id": r.image_id,
            "road": f"{r.road_name if isinstance(r.road_name, str) else '(no name)'} — {r.road_class}{', one-way' if r.oneway else ''}",
            "direction": r.direction, "pano": bool(r.is_pano), "date": str(r.captured_at)[:10],
            "travel": r.travel_bearing_true, "travel_word": compass_word(r.travel_bearing_true),
            "camera": None if pd.isna(r.camera_bearing_true) else r.camera_bearing_true,
            "lon": r.lon, "lat": r.lat, "other": f"{r.other_road_m} m ({r.other_road})" if np.isfinite(r.other_road_m) else "none within 60 m",
            "junction": r.junction_m,
            "section": mapping(transform(TO_LL, sec)), "near": {"type": "FeatureCollection", "features": near},
        })
    data = json.dumps(items)
    return PAGE.replace("__DATA__", data).replace("__VERDICTS__", json.dumps(VERDICTS))


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>RAMS 1.3 image-to-road match check</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
 body{font:14px/1.4 system-ui,sans-serif;margin:0;color:#222}
 header{padding:10px 16px;background:#f4f4f4;border-bottom:1px solid #ddd;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
 main{display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:12px 16px}
 iframe,#map{width:100%;height:440px;border:1px solid #ccc}
 .facts{grid-column:1/3;display:flex;gap:24px;flex-wrap:wrap}
 .facts div b{display:block;font-size:12px;color:#666;font-weight:600}
 .btns{grid-column:1/3;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
 button{font:inherit;padding:8px 14px;border:1px solid #888;border-radius:6px;background:#fff;cursor:pointer}
 button.on{background:#1f6feb;color:#fff;border-color:#1f6feb}
 input[type=text]{flex:1;min-width:240px;padding:7px}
 .legend span{display:inline-block;width:18px;height:4px;vertical-align:middle;margin:0 4px 0 10px}
 small{color:#666}
</style></head><body>
<header>
 <b>Image-to-road match check (task 1.3, Gate G1)</b>
 <span id="pos"></span>
 <button onclick="go(-1)">◀ Prev</button><button onclick="go(1)">Next ▶</button>
 <button onclick="nextOpen()">Next unanswered</button>
 <span id="done"></span>
 <button onclick="exportCsv()">Export CSV</button>
 <small>Keys: 1 correct · 2 wrong road · 3 wrong direction · 4 can't tell · ←/→ move. Answers are kept in this browser.</small>
</header>
<main>
 <iframe id="mly" allowfullscreen></iframe>
 <div id="map"></div>
 <div class="facts">
  <div><b>Assigned road</b><span id="road"></span></div>
  <div><b>Direction of travel</b><span id="travel"></span></div>
  <div><b>Camera looks</b><span id="camera"></span></div>
  <div><b>Captured</b><span id="date"></span></div>
  <div><b>Nearest other road</b><span id="other"></span></div>
  <div><b>To link end</b><span id="junction"></span></div>
 </div>
 <div class="btns">
  <button data-v="correct">1 · Correct road and direction</button>
  <button data-v="wrong_road">2 · Wrong road</button>
  <button data-v="wrong_direction">3 · Wrong direction</button>
  <button data-v="cannot_tell">4 · Can't tell</button>
  <input type="text" id="note" placeholder="Note (what you saw)">
 </div>
 <div class="legend" style="grid-column:1/3"><small>Map: <span style="background:#e3342f"></span>assigned section, arrows = direction of travel
  <span style="background:#888"></span>other roads ● camera position, line = where the image looks.
  The image is in Mapillary's viewer; for 360° images, turn to the bearing shown under "Camera looks".
  Imagery © Mapillary contributors, CC BY-SA. Map © OpenStreetMap contributors.</small></div>
</main>
<script>
const ITEMS = __DATA__, VERDICTS = __VERDICTS__, KEY = "rams-1.3-match";
let ans = JSON.parse(localStorage.getItem(KEY) || "{}"), i = 0;
const map = L.map("map"), layers = L.layerGroup().addTo(map);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 19, attribution: "© OpenStreetMap contributors"}).addTo(map);
function dest(lat, lon, brg, m){const r=6371000, b=brg*Math.PI/180, la=lat*Math.PI/180;
 return [lat + (m*Math.cos(b)/r)*180/Math.PI, lon + (m*Math.sin(b)/(r*Math.cos(la)))*180/Math.PI];}
function arrows(coords){const out=[]; for(let k=1;k<coords.length;k+=Math.max(1,Math.floor(coords.length/4))){
 const [x0,y0]=coords[k-1],[x1,y1]=coords[k]; const b=Math.atan2((x1-x0)*Math.cos(y0*Math.PI/180),(y1-y0))*180/Math.PI;
 const m=[(y0+y1)/2,(x0+x1)/2]; out.push(L.polyline([dest(m[0],m[1],b+150,6),m,dest(m[0],m[1],b-150,6)],{color:"#e3342f",weight:3}));} return out;}
function show(){
 const it = ITEMS[i]; layers.clearLayers();
 document.getElementById("mly").src = "https://www.mapillary.com/embed?image_key=" + it.image_id + "&style=photo";
 L.geoJSON(it.near, {style: {color: "#888", weight: 3}, onEachFeature:(f,l)=>l.bindTooltip(f.properties.cls+" "+f.properties.name)}).addTo(layers);
 const sec = L.geoJSON(it.section, {style: {color: "#e3342f", weight: 7, opacity: .8}}).addTo(layers);
 arrows(it.section.coordinates).forEach(a=>a.addTo(layers));
 L.circleMarker([it.lat, it.lon], {radius: 6, color: "#1f6feb", fillOpacity: 1}).addTo(layers);
 if (it.camera !== null) L.polyline([[it.lat, it.lon], dest(it.lat, it.lon, it.camera, 25)], {color: "#1f6feb", weight: 3}).addTo(layers);
 map.setView([it.lat, it.lon], 18);
 const set=(id,t)=>document.getElementById(id).textContent=t;
 set("pos", it.id + "  (" + (i+1) + " of " + ITEMS.length + ")");
 set("road", it.road + " · " + it.zone);
 set("travel", it.travel + "° (" + it.travel_word + ")");
 set("camera", it.camera === null ? "unknown" : (it.camera + "°" + (it.pano ? " — 360° image: turn to this bearing" : "")));
 set("date", it.date); set("other", it.other); set("junction", it.junction + " m");
 const a = ans[it.id] || {};
 document.querySelectorAll("button[data-v]").forEach(b => b.classList.toggle("on", b.dataset.v === a.v));
 document.getElementById("note").value = a.note || "";
 set("done", Object.keys(ans).filter(k=>ans[k].v).length + " of " + ITEMS.length + " answered");
}
function save(v){const it=ITEMS[i]; ans[it.id]={v: v ?? (ans[it.id]||{}).v, note: document.getElementById("note").value};
 localStorage.setItem(KEY, JSON.stringify(ans)); show();}
function go(d){save(); i=(i+d+ITEMS.length)%ITEMS.length; show();}
function nextOpen(){save(); for(let k=1;k<=ITEMS.length;k++){const j=(i+k)%ITEMS.length; if(!(ans[ITEMS[j].id]||{}).v){i=j; break;}} show();}
document.querySelectorAll("button[data-v]").forEach(b => b.onclick = () => save(b.dataset.v));
document.getElementById("note").onchange = () => save();
document.addEventListener("keydown", e => { if (e.target.tagName === "INPUT") return;
 if (e.key >= "1" && e.key <= "4") save(VERDICTS[+e.key-1]); if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); });
function exportCsv(){save(); const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';
 const rows=[["check_id","image_id","verdict","note"]].concat(ITEMS.map(it=>[it.id,it.image_id,(ans[it.id]||{}).v||"",(ans[it.id]||{}).note||""]));
 const blob=new Blob([rows.map(r=>r.map(q).join(",")).join("\n")+"\n"],{type:"text/csv"});
 const a=document.createElement("a"); a.href=URL.createObjectURL(blob); a.download="match_check_results.csv"; a.click();}
show();
</script></body></html>
"""


# ---------------------------------------------------------------- score
def score(s: pd.DataFrame, res: pd.DataFrame, R, who: str) -> tuple[str, dict]:
    M = R["match_check"]
    d = s.merge(res[["check_id", "verdict", "note"]], on="check_id", how="left")
    d["verdict"] = d["verdict"].fillna("")
    bad = set(d["verdict"]) - set(VERDICTS) - {""}
    if bad:
        raise SystemExit(f"unknown verdicts: {bad}")
    answered = d[d["verdict"] != ""]
    n_ok = int((answered["verdict"] == "correct").sum())
    # 'cannot tell' counts as not matched: G1 asks for images shown to be right
    share = n_ok / len(d)
    passed = len(answered) == len(d) and share >= M["pass_share"]

    def tab(by):
        t = answered.groupby(by)["verdict"].value_counts().unstack(fill_value=0)
        for v in VERDICTS:
            if v not in t:
                t[v] = 0
        t = t[VERDICTS]
        t["share_correct"] = (t["correct"] / t.sum(axis=1)).round(3)
        return t.to_string()

    lines = [f"# Task 1.3 match check: results ({who})", "",
             f"Rules `{R['version']}` match_check: n={M['n']}, seed {M['seed']}, pass at {M['pass_share']:.0%}.", "",
             f"- Answered: {len(answered)} of {len(d)}",
             f"- Correct road and direction: **{n_ok} of {len(d)} ({share:.0%})**; 'can't tell' counts as not matched",
             f"- **G1 match check: {'PASS' if passed else ('FAIL' if len(answered) == len(d) else 'INCOMPLETE')}**", "",
             "## By stratum", "", "```", tab("stratum"), "```", "",
             "## By zone", "", "```", tab("zone"), "```", "",
             "## By camera (360 = True)", "", "```", tab("is_pano"), "```", "",
             "## Not correct", ""]
    nc = answered[answered["verdict"] != "correct"]
    if len(nc):
        lines += ["| check | stratum | zone | verdict | road | other road | to link end | note |", "|---|---|---|---|---|---|---|---|"]
        for r in nc.itertuples():
            lines.append(f"| {r.check_id} | {r.stratum} | {r.zone} | {r.verdict} | {r.road_class} {r.road_name if isinstance(r.road_name, str) else ''} "
                         f"| {r.other_road_m} m | {r.junction_m} m | {r.note if isinstance(r.note, str) else ''} |")
    else:
        lines.append("None.")
    summary = {"answered": len(answered), "n": len(d), "correct": n_ok, "share": round(share, 3), "pass": passed}
    return "\n".join(lines) + "\n", summary


def main(argv=None) -> None:
    a = argv if argv is not None else sys.argv[1:]
    R = load_rules(RULES_DIR / "open-v0.1.yaml")
    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    cmd = a[0] if a else "sample"
    if cmd == "sample":
        fp, im, secs, links, sta = load_inputs()
        s = sample(features(fp, im, secs, links, sta, R.data), R.data)
        s[SAMPLE_COLS].to_csv(CHECK_DIR / "sample.csv", index=False)
        print(s.groupby(["stratum", "zone", "is_pano"]).size().to_string())
        print(f"wrote {CHECK_DIR / 'sample.csv'} ({len(s)} rows, rules {R.hash})")
    elif cmd == "page":
        s = pd.read_csv(CHECK_DIR / "sample.csv", dtype={"image_id": str, "sequence_id": str})
        _, _, secs, links, _ = load_inputs()
        (CHECK_DIR / "review.html").write_text(page(s, secs, links))
        print(f"wrote {CHECK_DIR / 'review.html'}")
    elif cmd == "score":
        res_path = Path(a[1])
        s = pd.read_csv(CHECK_DIR / "sample.csv", dtype={"image_id": str, "sequence_id": str})
        res = pd.read_csv(res_path, dtype={"image_id": str}).fillna("")
        who = a[2] if len(a) > 2 else res_path.stem
        md, summary = score(s, res, R.data, who)
        out = CHECK_DIR / f"report_{who}.md"
        out.write_text(md)
        print(json.dumps(summary), "->", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
