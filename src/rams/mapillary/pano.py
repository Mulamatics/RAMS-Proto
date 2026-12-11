"""Task 1.2 step 3: flat (perspective) views from 360-degree images.

Main plan Section 5.5: two views per 360-degree frame, along and against the road
direction, 90-degree field of view, tilted 15 degrees down (rules file,
`frame_selection.pano_views`). The result is treated as a perspective frame with
known geometry: `view_camera()` returns its rotation and focal length.

Conventions [Certain for perspective images, checked 2026-12-11; Likely for
spherical]: Mapillary `computed_rotation` is an angle-axis vector R that maps
world directions (x east, y north, z up, true north) into the camera frame
(x right, y down, z forward), i.e. d_cam = R @ d_world. For a spherical image
(OpenSfM convention), the image centre column is the camera's +z, longitude grows
to the right, the top row is straight up:
    lon = atan2(x, z),  lat = asin(-y)
    col = W/2 + lon / (2 pi) * W - 0.5,  row = H/2 - lat / (2 pi) * W - 0.5
Without a rotation, the camera is taken as level with +z at
`computed_compass_angle` (fallback; logged by the caller).

Pixels: callers fetch the image into a temporary cache and delete it after use.
Nothing here writes images to disk.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def rotation_from_angle_axis(v) -> np.ndarray:
    v = np.asarray(v, float)
    t = np.linalg.norm(v)
    if t < 1e-12:
        return np.eye(3)
    k = v / t
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def rotation_from_compass(compass_deg: float) -> np.ndarray:
    """World->camera rotation for a level camera looking at `compass_deg` (true north)."""
    a = np.radians(compass_deg)
    fwd = np.array([np.sin(a), np.cos(a), 0.0])
    right = np.array([np.cos(a), -np.sin(a), 0.0])
    down = np.cross(fwd, right)
    return np.vstack([right, down, fwd])          # rows: camera axes in world


def view_rotation(yaw_deg: float, pitch_deg: float) -> np.ndarray:
    """World->camera rotation for a view looking at true bearing `yaw_deg`, `pitch_deg` up (negative = down)."""
    a, p = np.radians(yaw_deg), np.radians(pitch_deg)
    fwd = np.array([np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), np.sin(p)])
    right = np.array([np.cos(a), -np.sin(a), 0.0])
    down = np.cross(fwd, right)
    return np.vstack([right, down, fwd])


@dataclass(frozen=True)
class ViewCamera:
    """A rendered flat view: pinhole camera, principal point at the centre."""
    yaw_deg: float          # true bearing of the optical axis
    pitch_deg: float
    fov_deg: float
    size_px: int
    focal_px: float
    R_world_to_cam: np.ndarray


def view_camera(yaw_deg: float, pitch_deg: float, fov_deg: float, size_px: int) -> ViewCamera:
    f = (size_px / 2) / np.tan(np.radians(fov_deg) / 2)
    return ViewCamera(yaw_deg % 360, pitch_deg, fov_deg, size_px, f, view_rotation(yaw_deg, pitch_deg))


def pano_lookup(R_pano: np.ndarray, d_world: np.ndarray, W: int, H: int) -> tuple[np.ndarray, np.ndarray]:
    """Pixel (col, row) in an equirectangular image for world directions d_world (..., 3)."""
    d = d_world @ R_pano.T
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    lon = np.arctan2(d[..., 0], d[..., 2])
    lat = np.arcsin(np.clip(-d[..., 1], -1, 1))
    col = W / 2 + lon / (2 * np.pi) * W - 0.5
    row = H / 2 - lat / (2 * np.pi) * W - 0.5
    return col, row


def _bilinear(img: np.ndarray, col: np.ndarray, row: np.ndarray) -> np.ndarray:
    H, W = img.shape[:2]
    col = np.mod(col, W)                           # longitude wraps
    row = np.clip(row, 0, H - 1)
    c0 = np.floor(col).astype(int); r0 = np.floor(row).astype(int)
    fc = (col - c0)[..., None]; fr = (row - r0)[..., None]
    c1 = (c0 + 1) % W; r1 = np.minimum(r0 + 1, H - 1)
    im = img.reshape(H, W, -1).astype(np.float32)
    out = ((im[r0, c0] * (1 - fc) + im[r0, c1] * fc) * (1 - fr)
           + (im[r1, c0] * (1 - fc) + im[r1, c1] * fc) * fr)
    out = out.reshape(col.shape + img.shape[2:])
    return np.clip(np.rint(out), 0, 255).astype(img.dtype) if img.dtype == np.uint8 else out


def render_view(pano: np.ndarray, R_pano: np.ndarray, cam: ViewCamera) -> np.ndarray:
    """Render a perspective view (size_px x size_px) from an equirectangular image (H x W[, C])."""
    H, W = pano.shape[:2]
    n = cam.size_px
    u = np.arange(n) + 0.5 - n / 2
    uu, vv = np.meshgrid(u, u)
    rays_cam = np.stack([uu, vv, np.full_like(uu, cam.focal_px)], axis=-1)
    rays_world = rays_cam @ cam.R_world_to_cam             # cam -> world (R orthonormal)
    col, row = pano_lookup(R_pano, rays_world, W, H)
    return _bilinear(pano, col, row)


def pano_rotation(rec: dict) -> tuple[np.ndarray, str]:
    """World->camera rotation for an image record, and its source ('computed_rotation' or 'compass')."""
    if rec.get("computed_rotation"):
        return rotation_from_angle_axis(rec["computed_rotation"]), "computed_rotation"
    return rotation_from_compass(float(rec["computed_compass_angle"])), "compass"
