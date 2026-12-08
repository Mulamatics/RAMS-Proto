"""Fetch OSM drivable highways for a bbox from Overpass (generic UA). Usage: W S E N OUT.json"""
import sys, time, json, requests
w, s, e, n, out = sys.argv[1:6]
q = f'''[out:json][timeout:180];
way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link)$"]({s},{w},{n},{e});
out tags geom meta;'''
for url in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]*4:
    try:
        r = requests.post(url, data={"data": q}, headers={"User-Agent": "osm-road-audit/0.1"}, timeout=240)
        if r.status_code == 200 and r.text.lstrip().startswith("{"):
            open(out, "w").write(r.text); print(len(r.json()["elements"]), "ways"); break
        print(url, r.status_code); time.sleep(20)
    except requests.RequestException as ex:
        print("err", type(ex).__name__); time.sleep(20)
