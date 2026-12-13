"""Task 1.2 step 1: crawl Mapillary image metadata for the active zones.

Main plan Appendix A: cells under `coverage.mapillary.max_bbox_sq_deg`, split a
cell into four when it returns the full `result_limit`. Dates are filtered later,
on our side. Each zone box is padded by `coverage.mapillary.bbox_pad_deg` so
images just outside the box that look at stations inside it are kept.

Writes data/raw/mapillary/<zone>.jsonl (one image per line) and <zone>.meta.json.
Usage: python -m rams.mapillary.ingest [ZONE ...]
"""
from __future__ import annotations

import json
import queue
import sys
import threading
import time
from pathlib import Path

import requests

from rams.mapillary.token import mapillary_token
from rams.rules import RULES_DIR, load_rules, zones

ROOT = RULES_DIR.parent
RAW_DIR = ROOT / "data/raw/mapillary"
API = "https://graph.mapillary.com/images"
FIELDS = ["id", "captured_at", "computed_geometry", "computed_compass_angle",
          "camera_type", "is_pano", "quality_score", "sequence",
          "make", "model", "width", "height",
          "computed_rotation", "camera_parameters"]   # last two: for 360 views and 1.8
START_CELL_DEG = 0.02
WORKERS = 4
PAUSE_S = 0.15


def grid(bbox, step):
    w, s, e, n = bbox
    cells, x = [], w
    while x < e - 1e-9:
        y = s
        while y < n - 1e-9:
            cells.append((x, y, min(x + step, e), min(y + step, n)))
            y += step
        x += step
    return cells


def split4(b):
    mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return [(b[0], b[1], mx, my), (mx, b[1], b[2], my), (b[0], my, mx, b[3]), (mx, my, b[2], b[3])]


class Client:
    def __init__(self, token: str, limit: int, api: str = API, fields: list[str] = FIELDS, split_at: int | None = None):
        self.ses = requests.Session()
        self.ses.headers.update({"Authorization": f"OAuth {token}", "User-Agent": "rams-proto/0.1"})
        self.limit = limit
        self.api, self.fields = api, fields
        self.split_at = split_at or limit   # a cell with this many rows is split (map_features truncates below limit)

    def fetch(self, bbox):
        """Return (rows, status); status 'ok' or 'toobig'. Backs off on 429/5xx."""
        params = {"bbox": ",".join(f"{v:.6f}" for v in bbox), "fields": ",".join(self.fields), "limit": self.limit}
        for attempt in range(8):
            try:
                r = self.ses.get(self.api, params=params, timeout=90)
            except requests.RequestException:
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                return r.json().get("data", []), "ok"
            body = r.text[:300]
            if r.status_code in (400, 500) and ("reduce the amount of data" in body or '"code": 1,' in body or '"code":1,' in body):
                return [], "toobig"
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(60, 3 * 2 ** attempt))
                continue
            r.raise_for_status()
        raise RuntimeError(f"giving up on {bbox}")


def crawl(bbox, client: Client, max_area: float, min_cell: float, start_cell: float = START_CELL_DEG):
    q: queue.Queue = queue.Queue()
    for c in grid(bbox, start_cell):
        q.put(c)
    seen: dict[str, dict] = {}
    stats = {"calls": 0, "splits": 0, "capped_at_min": 0}
    lock = threading.Lock()
    errors: list[BaseException] = []

    def worker():
        while not errors:
            try:
                b = q.get(timeout=2)
            except queue.Empty:
                return
            try:
                assert (b[2] - b[0]) * (b[3] - b[1]) < max_area
                rows, st = client.fetch(b)
            except BaseException as e:  # stop everyone; re-raised below
                errors.append(e)
                return
            full = st == "toobig" or len(rows) >= client.split_at
            with lock:
                stats["calls"] += 1
                for r in rows:      # also when splitting: a /map_features quarter can omit what its parent returned
                    seen[r["id"]] = r
                if full and (b[2] - b[0]) > min_cell:
                    stats["splits"] += 1
                    for c in split4(b):
                        q.put(c)
                else:
                    stats["capped_at_min"] += full
            time.sleep(PAUSE_S)

    ts = [threading.Thread(target=worker) for _ in range(WORKERS)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if errors:
        raise errors[0]
    return seen, stats


def main(argv=None) -> None:
    rules = load_rules(RULES_DIR / "open-v0.1.yaml")
    m = rules.data["coverage"]["mapillary"]
    pad = float(m["bbox_pad_deg"])
    zs = zones(rules)
    names = (argv if argv is not None else sys.argv[1:]) or list(zs)
    client = Client(mapillary_token(), int(m["result_limit"]))
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for z in names:
        w, s, e, n = zs[z]["bbox"]
        bbox = (w - pad, s - pad, e + pad, n + pad)
        t0 = time.time()
        seen, stats = crawl(bbox, client, float(m["max_bbox_sq_deg"]), float(m["min_cell_deg"]))
        out = RAW_DIR / f"{z}.jsonl"
        tmp = out.with_suffix(".jsonl.part")
        with open(tmp, "w") as f:
            for r in seen.values():
                f.write(json.dumps(r) + "\n")
        tmp.replace(out)
        stats.update(zone=z, bbox_padded=bbox, images=len(seen), fields=FIELDS, rules_hash=rules.hash,
                     fetched_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), seconds=round(time.time() - t0))
        out.with_suffix(".meta.json").write_text(json.dumps(stats, indent=1))
        print(json.dumps({k: stats[k] for k in ("zone", "images", "calls", "splits", "capped_at_min", "seconds")}), flush=True)


if __name__ == "__main__":
    main()
