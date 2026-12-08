"""Fetch drivable highway ways in NCT Delhi from Overpass in a grid of tiles (dedupe by way id).
Usage: fetch_overpass.py <out.json> ; stdlib only."""
import json, sys, time, urllib.request, urllib.parse
EPS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
HW = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link"
S, W, N, E = 28.40, 76.83, 28.89, 77.35
NX = NY = 5
def q(s, w, n, e):
    return (f'[out:json][timeout:300];area(id:3601942586)->.a;'
            f'way(area.a)({s},{w},{n},{e})["highway"~"^({HW})$"];out meta geom;')
def run(query):
    for attempt in range(6):
        for ep in EPS:
            try:
                req = urllib.request.Request(ep, urllib.parse.urlencode({"data": query}).encode(),
                                             {"User-Agent": "generic-osm-audit/1.0"})
                with urllib.request.urlopen(req, timeout=400) as r:
                    return json.load(r)
            except Exception as ex:
                print("retry", ep, type(ex).__name__, str(ex)[:60], file=sys.stderr)
                time.sleep(10 * (attempt + 1))
    raise SystemExit("all endpoints failed")
ways, base = {}, None
for i in range(NY):
    for j in range(NX):
        s = S + (N - S) * i / NY; n = S + (N - S) * (i + 1) / NY
        w = W + (E - W) * j / NX; e = W + (E - W) * (j + 1) / NX
        d = run(q(round(s, 5), round(w, 5), round(n, 5), round(e, 5)))
        base = d["osm3s"]["timestamp_osm_base"]
        for el in d["elements"]:
            ways[el["id"]] = el
        print(i, j, len(d["elements"]), len(ways), flush=True)
json.dump({"timestamp_osm_base": base, "elements": list(ways.values())}, open(sys.argv[1], "w"))
