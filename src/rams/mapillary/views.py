"""Fetch a chosen frame into a temporary cache and make the image the model sees.

Perspective frames: the 2048 px thumbnail as is. 360-degree frames: two flat
views (along and against the road), rules `frame_selection.pano_views`.

Pixels live only in the caller's temporary cache (`cache_dir`), which the caller
deletes after inference (main plan 5.1 and Appendix A). Nothing is stored.
Usage (check by eye): python -m rams.mapillary.views IMAGE_ID [VIEW_YAW_DEG] CACHE_DIR
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import requests
from PIL import Image

from rams.mapillary.pano import ViewCamera, pano_rotation, render_view, view_camera
from rams.mapillary.token import mapillary_token
from rams.rules import RULES_DIR, load_rules

GRAPH = "https://graph.mapillary.com"


def fetch_meta(image_id: str, token: str, thumb_field: str) -> dict:
    r = requests.get(f"{GRAPH}/{image_id}", timeout=60,
                     params={"fields": f"{thumb_field},computed_rotation,computed_compass_angle,camera_type,is_pano,camera_parameters"},
                     headers={"Authorization": f"OAuth {token}"})
    r.raise_for_status()
    return r.json()


def fetch_image(url: str) -> np.ndarray:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))


def frame_views(image_id: str, view_yaw_deg: float | None, cache_dir: Path, rules=None, token=None) -> list[tuple[Path, ViewCamera | None, str]]:
    """Write the model inputs for one frame into cache_dir; return (path, camera or None, label)."""
    rules = rules or load_rules(RULES_DIR / "open-v0.1.yaml")
    F = rules.data["frame_selection"]
    token = token or mapillary_token()
    meta = fetch_meta(image_id, token, F["thumb_field"])
    img = fetch_image(meta[F["thumb_field"]])
    cache_dir.mkdir(parents=True, exist_ok=True)
    pano = bool(meta.get("is_pano")) or meta.get("camera_type") in ("equirectangular", "spherical")
    if not pano:
        p = cache_dir / f"{image_id}.jpg"
        Image.fromarray(img).save(p, quality=92)
        return [(p, None, "perspective")]
    if view_yaw_deg is None or view_yaw_deg != view_yaw_deg:
        raise ValueError(f"{image_id} is 360-degree: view_yaw_deg is required")
    R, src = pano_rotation(meta)
    V = F["pano_views"]
    out = []
    for label in V["views"]:
        yaw = view_yaw_deg + (0 if label == "along" else 180)
        cam = view_camera(yaw, V["pitch_deg"], V["fov_deg"], V["size_px"])
        p = cache_dir / f"{image_id}_{label}.jpg"
        Image.fromarray(render_view(img, R, cam)).save(p, quality=92)
        out.append((p, cam, f"{label} ({src})"))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    yaw = float(a[1]) if len(a) == 3 else None
    for p, cam, label in frame_views(a[0], yaw, Path(a[-1])):
        print(p, label)
