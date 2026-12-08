"""Build tables from ways.json. Usage: summarise.py <out_dir>  (prints markdown)"""
import sys, json, collections, datetime
od = sys.argv[1]
rows = json.load(open(od + "/ways.json")); meta = json.load(open(od + "/meta.json"))
km = lambda m: m / 1000
MAIN = ["motorway","trunk","primary","secondary","tertiary","unclassified","residential","living_street","service"]
def cls(h): return h.replace("_link", "")
def tab(title, key_rows, hdr):
    print(f"\n### {title}\n\n| {hdr} | ways | km |\n|---|---:|---:|")
    for k, n, l in key_rows: print(f"| {k} | {n} | {km(l):,.1f} |")
def group(rs, f):
    c, l = collections.Counter(), collections.Counter()
    for r in rs: k = f(r); c[k] += 1; l[k] += r["len"]
    return c, l
def rowsof(c, l, order=None):
    ks = order or sorted(c, key=lambda k: -l[k])
    return [(k, c[k], l[k]) for k in ks if k in c] + [("**total**", sum(c.values()), sum(l.values()))]
print(f"OSM data timestamp (Overpass base): {meta['osm_base']}")
c, l = group(rows, lambda r: r["hw"]); tab("Drivable ways by highway tag (links separate)", rowsof(c, l), "highway")
c, l = group(rows, lambda r: cls(r["hw"])); tab("Drivable ways by class (links merged)", rowsof(c, l, MAIN), "class")
tot = {k: l[k] for k in l}
for tag, name in (("surface", "surface"), ("smooth", "smoothness")):
    sub = [r for r in rows if r[tag]]
    c, l = group(sub, lambda r: r[tag]); tab(f"Ways with {name}=* by value", rowsof(c, l), name)
    print(f"\nShare of all drivable length with {name}: {100*sum(r['len'] for r in sub)/sum(r['len'] for r in rows):.1f}% ; share of ways: {100*len(sub)/len(rows):.1f}%")
    # by class
    print(f"\n### {name} coverage by class\n\n| class | ways | km | tagged ways | tagged km | % of km |\n|---|---:|---:|---:|---:|---:|")
    ca, la = group(rows, lambda r: cls(r["hw"])); cs, ls_ = group(sub, lambda r: cls(r["hw"]))
    for k in MAIN:
        if k in ca: print(f"| {k} | {ca[k]} | {km(la[k]):,.1f} | {cs[k]} | {km(ls_[k]):,.1f} | {100*ls_[k]/la[k]:.1f} |")
    # value x class
    vals = sorted({r[tag] for r in sub}, key=lambda v: -sum(r["len"] for r in sub if r[tag]==v))[:12]
    print(f"\n### {name} value x class (km, top values)\n\n| class | " + " | ".join(vals) + " |\n|---|" + "---:|"*len(vals))
    for k in MAIN:
        if k not in ca: continue
        print(f"| {k} | " + " | ".join(f"{km(sum(r['len'] for r in sub if r[tag]==v and cls(r['hw'])==k)):,.1f}" for v in vals) + " |")
both = [r for r in rows if r["surface"] and r["smooth"]]
print(f"\nWays with both tags: {len(both)} ({km(sum(r['len'] for r in both)):,.1f} km)")
# recency: last-edit timestamp of the way (not of the tag)
def recency(sub, name):
    print(f"\n### Last-edit date of tagged ways ({name}); way timestamp, not tag timestamp\n\n| year | ways |\n|---|---:|")
    c = collections.Counter(r["ts"][:4] for r in sub)
    for y in sorted(c): print(f"| {y} | {c[y]} |")
recency([r for r in rows if r["smooth"]], "smoothness"); recency([r for r in rows if r["surface"]], "surface")
