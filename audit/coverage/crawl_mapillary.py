"""Task 0.2: crawl Mapillary image metadata for the audit zones (main plan App. A).

Usage: crawl_mapillary.py ZONE W S E N OUT.jsonl [--root RULES]
Token from env MAPILLARY_TOKEN (never printed). Stores metadata only.
"""
import json, os, sys, time, threading, queue
from pathlib import Path
import requests, yaml

ROOT = Path(__file__).resolve().parents[2]
R = yaml.safe_load((ROOT / "rules/open-v0.1.yaml").read_text())["coverage"]["mapillary"]
API = "https://graph.mapillary.com/images"
FIELDS = ",".join(["id", "captured_at", "computed_geometry", "computed_compass_angle",
                   "camera_type", "is_pano", "quality_score", "sequence",
                   "make", "model", "width", "height"])
LIMIT, MIN_CELL, MAXA = R["result_limit"], R["min_cell_deg"], R["max_bbox_sq_deg"]
TOKEN = os.environ["MAPILLARY_TOKEN"]
SES = requests.Session()
SES.headers.update({"Authorization": f"OAuth {TOKEN}", "User-Agent": "rams-coverage-audit/0.1"})

def fetch(bbox):
    """Return (rows, status) with status 'ok' or 'toobig'. Polite backoff."""
    params = {"bbox": ",".join(f"{v:.6f}" for v in bbox), "fields": FIELDS, "limit": LIMIT}
    for attempt in range(8):
        try:
            r = SES.get(API, params=params, timeout=90)
        except requests.RequestException:
            time.sleep(2 ** attempt); continue
        if r.status_code == 200:
            return r.json().get("data", []), "ok"
        if r.status_code in (429, 500, 502, 503, 504) or r.status_code == 400:
            body = r.text[:300]
            if "reduce the amount of data" in body or '"code": 1' in body or '"code":1' in body:
                return [], "toobig"
            time.sleep(min(60, 3 * 2 ** attempt)); continue
        r.raise_for_status()
    raise RuntimeError(f"giving up on {bbox}")

def main():
    zone, w, s, e, n, out = sys.argv[1:7]
    w, s, e, n = map(float, (w, s, e, n))
    step = 0.02
    q = queue.Queue()
    x = w
    while x < e - 1e-9:
        y = s
        while y < n - 1e-9:
            q.put((x, y, min(x + step, e), min(y + step, n))); y += step
        x += step
    seen, lock = {}, threading.Lock()
    stats = {"calls": 0, "splits": 0, "capped_at_min": 0}
    def worker():
        while True:
            try: b = q.get(timeout=1)
            except queue.Empty:
                return
            assert (b[2]-b[0])*(b[3]-b[1]) < MAXA
            rows, st = fetch(b)
            with lock: stats["calls"] += 1
            full = st == "toobig" or len(rows) >= LIMIT
            if full and (b[2]-b[0]) > MIN_CELL:
                mx, my = (b[0]+b[2])/2, (b[1]+b[3])/2
                for c in [(b[0],b[1],mx,my),(mx,b[1],b[2],my),(b[0],my,mx,b[3]),(mx,my,b[2],b[3])]:
                    q.put(c)
                with lock: stats["splits"] += 1
            else:
                if full:
                    with lock: stats["capped_at_min"] += 1
                with lock:
                    for r in rows: seen[r["id"]] = r
            time.sleep(0.15)
    ts = [threading.Thread(target=worker) for _ in range(4)]
    [t.start() for t in ts]; [t.join() for t in ts]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for r in seen.values(): f.write(json.dumps(r) + "\n")
    stats.update(zone=zone, bbox=[w, s, e, n], images=len(seen), fetched_utc=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()))
    Path(out).with_suffix(".meta.json").write_text(json.dumps(stats))
    print(json.dumps(stats))
main()
