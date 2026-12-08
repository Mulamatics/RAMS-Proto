"""Task 0.2: sensitivity of A+B km (main network) to the audit parameters. Writes out/sensitivity.md"""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import numpy as np, grade as g
from collections import defaultdict
C = g.C
MAIN = set(C["road_classes_main"])
variants = [
    ("plan defaults (24 mo, sun>=10, heading 30, view 25)", {}),
    ("best direction per section (not per direction)", {"_best": True}),
    ("no daylight test", {"daylight_sun_elevation_min_deg": -90}),
    ("sun>=0 (any daylight)", {"daylight_sun_elevation_min_deg": 0}),
    ("no daylight test + 36 months", {"daylight_sun_elevation_min_deg": -90, "max_age_months": 36}),
]
lines = ["| Zone | variant | A | B | A+B km |", "|---|---|---|---|---|"]
for z in ["D1", "D2", "D3-Gurugram", "D3-Noida"]:
    bbox, roads = g.ZONES[z]
    im = g.load_images(z); secs = [s for s in g.sections(g.load_ways(roads, bbox)) if s["hw"] in MAIN]
    for name, ov in variants:
        old = dict(C)
        C.update({k: v for k, v in ov.items() if not k.startswith("_")})
        res = g.observe(secs, im, C["max_age_months"])
        C.clear(); C.update(old)
        grd = [g.grade_of(f, n) for f, n in res]
        t = defaultdict(float)
        if ov.get("_best"):
            by = defaultdict(list)
            for s, gr in zip(secs, grd): by[(s["way"], round(float(s["pts"][0][0])), round(float(s["pts"][0][1])))].append((s["len"], gr))
            for lst in by.values():
                best = min(x[1] for x in lst); t[best] += lst[0][0] / 1000
        else:
            cnt = defaultdict(int)
            for s in secs: cnt[(s["way"], round(float(s["pts"][len(s["pts"])//2][0])), round(float(s["pts"][len(s["pts"])//2][1])))] += 1
            for s, gr in zip(secs, grd):
                w = 0.5 if cnt[(s["way"], round(float(s["pts"][len(s["pts"])//2][0])), round(float(s["pts"][len(s["pts"])//2][1])))] > 1 else 1
                t[gr] += s["len"] * w / 1000
        lines.append(f"| {z} | {name} | {t['A']:.1f} | {t['B']:.1f} | {t['A']+t['B']:.1f} |")
        print(lines[-1], flush=True)
open(g.OUT / "sensitivity.md", "w").write("\n".join(lines) + "\n")
