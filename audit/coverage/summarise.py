"""Task 0.2: tables, date histogram and coverage map from grade.py output."""
import pickle, json, sys
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np, yaml
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "audit/coverage/out"
C = yaml.safe_load((ROOT / "rules/open-v0.1.yaml").read_text())["coverage"]
MAIN = set(C["road_classes_main"])
ZONES = list(yaml.safe_load((ROOT / "rules/open-v0.1.yaml").read_text())["zones"])  # incl. inactive Noida (audit record)
D = {z: pickle.load(open(OUT / f"{z}.pkl", "rb")) for z in ZONES}
res = {}

def km(rows, gkey, pred=lambda r: True):
    """Road-km: a two-way road's two directions each count half their length."""
    two = Counter(); 
    t = defaultdict(float)
    cnt = Counter((r["way"], round(r["x"]), round(r["y"])) for r in rows)
    for r in rows:
        if not pred(r): continue
        w = 0.5 if cnt[(r["way"], round(r["x"]), round(r["y"]))] > 1 else 1.0  # both directions present
        t[r[gkey]] += r["len"] * w / 1000
    return {g: round(t.get(g, 0), 1) for g in "ABC"}

lines = []
def table(title, rows_def):
    lines.append(f"\n### {title}\n\n| Zone | A | B | C | A+B | total |\n|---|---|---|---|---|---|")
    for z, d in rows_def:
        lines.append(f"| {z} | {d['A']} | {d['B']} | {d['C']} | {round(d['A']+d['B'],1)} | {round(sum(d.values()),1)} |")
for gk, label in [("g24", "24-month limit (plan default)"), ("g36", "36-month limit (fallback, B sections would be labelled 'older imagery')")]:
    for sel, sl in [(lambda r: r["hw"] in MAIN, "main network (motorway to tertiary and links)"), (lambda r: True, "all drivable (adds unclassified, residential)")]:
        rr = [(z, km(D[z]["rows"], gk, sel)) for z in ZONES]
        res[(gk, sl)] = rr
        table(f"km by grade, {label}, {sl}", rr)

# date histogram (full month axis so gaps show)
import matplotlib.dates as mdates
fig, axs = plt.subplots(2, 2, figsize=(13, 7))
hist_csv = ["zone,month,count"]
asof = np.datetime64("2026-12-08")
for ax, z in zip(axs.ravel(), ZONES):
    ms = D[z]["im"]["ms"]
    mo = np.array([np.datetime64(int(m), "ms").astype("datetime64[M]") for m in ms])
    u, c = np.unique(mo, return_counts=True)
    for a_, b_ in zip(u, c): hist_csv.append(f"{z},{a_},{b_}")
    x = u.astype("datetime64[D]").astype(object)
    ax.bar(x, c, width=25, color="#3b7")
    for mths, colr in [(36, "gray"), (24, "orange"), (12, "red")]:
        ax.axvline((asof - np.timedelta64(int(mths * 30.4375), "D")).astype(object), color=colr, ls="--", lw=1)
    ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_title(f"{z}: {len(ms):,} images", fontsize=9); ax.set_ylabel("images per month")
fig.suptitle("Mapillary image captures per month, all fetched images (dashed: 36 grey, 24 orange, 12 red months before 8 Dec 2026)", fontsize=10); fig.tight_layout()
fig.savefig(ROOT / "audit/coverage/date_histogram.png", dpi=120); plt.close(fig)
(ROOT / "audit/coverage/date_histogram.csv").write_text("\n".join(hist_csv) + "\n")

# top months and campaign concentration
lines.append("\n### Busiest capture months\n\n| Zone | top 3 months (images) | distinct sequences in top month | share of images from top month |\n|---|---|---|---|")
for z in ZONES:
    ms = D[z]["im"]["ms"]
    mo = np.array([str(np.datetime64(int(m), "ms").astype("datetime64[M]")) for m in ms])
    u, c = np.unique(mo, return_counts=True); o = np.argsort(-c)[:3]
    seqs = len(set(D[z]["im"]["seq"][mo == u[o[0]]]))
    lines.append(f"| {z} | " + ", ".join(f"{u[i]} ({c[i]:,})" for i in o) + f" | {seqs} | {c[o[0]]/len(ms)*100:.0f}% |")

# image stats
lines.append("\n### Image stats\n\n| Zone | images | <=12 mo | <=24 mo | <=36 mo | quality null | quality >=0.5 | pano | daylight (sun>=thr) |\n|---|---|---|---|---|---|---|---|---|")
for z in ZONES:
    im = D[z]["im"]; a = im["age"]; n = len(a)
    f = lambda m: f"{(a<=m).mean()*100:.0f}%"
    lines.append(f"| {z} | {n:,} | {f(12)} | {f(24)} | {f(36)} | {np.isnan(im['q']).mean()*100:.0f}% | {(im['q']>=C['quality_score_min']).mean()*100:.0f}% | {im['pano'].mean()*100:.0f}% | {(im['sun']>=C['daylight_sun_elevation_min_deg']).mean()*100:.0f}% |")

# corridors (named roads) in each zone, main network, 24 mo and 36 mo, A+B km
lines.append("\n### Top corridors by A+B km (main network, 24-month limit)\n")
for z in ZONES:
    rows = [r for r in D[z]["rows"] if r["hw"] in MAIN and r["name"]]
    by = defaultdict(list)
    for r in rows: by[r["name"]].append(r)
    out = []
    for nme, rs in by.items():
        k = km(rs, "g24"); tot = sum(k.values())
        if tot >= 1: out.append((k["A"] + k["B"], nme, k, tot))
    out.sort(reverse=True)
    lines.append(f"\n**{z}**\n\n| Corridor | A | B | C | A+B / total km |\n|---|---|---|---|---|")
    for ab, nme, k, tot in out[:8]:
        lines.append(f"| {nme} | {k['A']} | {k['B']} | {k['C']} | {ab:.1f} / {tot:.1f} |")

# surface/smoothness evidence per zone (main+all)
lines.append("\n### OSM surface/smoothness evidence (all drivable, share of km)\n\n| Zone | surface tagged | paved-asphalt share of tagged | unpaved/gravel/dirt/ground share of tagged | smoothness tagged | residential+unclassified share of km |\n|---|---|---|---|---|---|")
for z in ZONES:
    rows = D[z]["rows"]; L = sum(r["len"] for r in rows)
    st = [r for r in rows if r["surface"]]; Ls = sum(r["len"] for r in st) or 1
    asph = sum(r["len"] for r in st if r["surface"] in ("asphalt", "paved", "concrete"))
    unp = sum(r["len"] for r in st if r["surface"] in ("unpaved", "gravel", "dirt", "ground", "sand", "compacted", "fine_gravel", "earth", "mud"))
    sm = sum(r["len"] for r in rows if r["smooth"])
    loc = sum(r["len"] for r in rows if r["hw"] in ("residential", "unclassified"))
    lines.append(f"| {z} | {Ls/L*100:.0f}% | {asph/Ls*100:.0f}% | {unp/Ls*100:.0f}% | {sm/L*100:.1f}% | {loc/L*100:.0f}% |")
(OUT / "tables.md").write_text("\n".join(lines) + "\n")

# map
col = {"A": "#1a9850", "B": "#a6d96a", "C": "#d73027"}
fig, axs = plt.subplots(2, 2, figsize=(14, 13))
for ax, z in zip(axs.ravel(), ZONES):
    rows = [r for r in D[z]["rows"] if r["hw"] in MAIN or True]
    im = D[z]["im"]
    ax.scatter(im["x"][im["age"] <= 24], im["y"][im["age"] <= 24], s=0.2, c="#bbbbbb", lw=0)
    for g in "CBA":
        s = [r for r in rows if r["g24"] == g]
        ax.scatter([r["x"] for r in s], [r["y"] for r in s], s=1.0 if g == "C" else 6, alpha=0.5 if g == "C" else 1, c=col[g], lw=0, label=f"grade {g}")
    ax.set_aspect("equal"); ax.set_title(f"{z} (grey = images <=24 mo; dots = 100 m sections, 24-mo grade)", fontsize=9)
    ax.set_xlabel("EPSG:32643 x (m)"); ax.set_ylabel("y (m)"); ax.legend(markerscale=5, fontsize=8)
fig.tight_layout(); fig.savefig(ROOT / "audit/coverage/coverage_map.png", dpi=110); plt.close(fig)
print((OUT / "tables.md").read_text())
