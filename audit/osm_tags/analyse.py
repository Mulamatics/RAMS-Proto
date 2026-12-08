"""Count surface/smoothness on drivable highway ways in NCT Delhi.
Usage: analyse.py <osm_delhi_highways.json> <delhi_boundary.geojson> <out_dir>
Lengths: geometry projected to EPSG:32643 (metres), clipped to the Delhi polygon.
Run with the venv python that has pyproj + shapely."""
import sys, json, collections, statistics
from shapely.geometry import shape, LineString
from shapely.ops import transform
from shapely.prepared import prep
from pyproj import Transformer
src, bnd, outd = sys.argv[1:4]
tf = Transformer.from_crs(4326, 32643, always_xy=True).transform
poly = shape(json.load(open(bnd))["features"][0]["geometry"])
polyu, pp = transform(tf, poly), prep(poly)
d = json.load(open(src))
rows = []
for el in d["elements"]:
    g = el.get("geometry") or []
    if len(g) < 2: continue
    ls = LineString([(p["lon"], p["lat"]) for p in g])
    if not pp.intersects(ls): continue
    L = transform(tf, ls).intersection(polyu).length
    t = el.get("tags", {})
    rows.append(dict(id=el["id"], hw=t["highway"], surface=t.get("surface"), smooth=t.get("smoothness"),
                     len=L, ts=el.get("timestamp", "")[:10], ver=el.get("version")))
json.dump(rows, open(outd + "/ways.json", "w"))
json.dump({"osm_base": d["timestamp_osm_base"]}, open(outd + "/meta.json", "w"))
print(len(rows), "ways")
