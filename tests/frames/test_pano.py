"""Task 1.2: 360-degree view geometry (synthetic panoramas, no network)."""
import numpy as np
import pytest

from rams.mapillary.pano import (pano_lookup, render_view, rotation_from_angle_axis, rotation_from_compass,
                                 view_camera, view_rotation)
from rams.rules import RULES_DIR, load_rules

V = load_rules(RULES_DIR / "open-v0.1.yaml").data["frame_selection"]["pano_views"]


def bearing_of(d):
    return np.degrees(np.arctan2(d[0], d[1])) % 360


def test_rules_match_plan():
    assert (V["fov_deg"], V["pitch_deg"], V["views"]) == (90, -15, ["along", "against"])


def test_mapillary_perspective_rotation_matches_compass():
    # real record, 2026-12-11: computed_rotation and computed_compass_angle from the API
    R = rotation_from_angle_axis([1.0941925816134, 1.3804746498441, -1.3418844278445])
    assert bearing_of(R.T @ [0, 0, 1]) == pytest.approx(257.92351018361, abs=0.01)
    assert (R.T @ [0, 1, 0])[2] < -0.99          # camera y points down


@pytest.mark.parametrize("yaw", [0, 37.5, 90, 200, 359])
def test_view_rotation_axes(yaw):
    R = view_rotation(yaw, -15)
    fwd, right, down = R[2], R[0], R[1]
    assert bearing_of(fwd) == pytest.approx(yaw, abs=1e-6)
    assert np.degrees(np.arcsin(fwd[2])) == pytest.approx(-15)
    assert right[2] == pytest.approx(0) and down[2] < 0
    np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-12)
    np.testing.assert_allclose(rotation_from_compass(yaw), view_rotation(yaw, 0), atol=1e-12)


def test_pano_centre_is_camera_forward():
    W, H = 2048, 1024
    R = rotation_from_angle_axis([0.3, -1.2, 0.5])
    col, row = pano_lookup(R, R.T @ np.array([0, 0, 1.0]), W, H)
    assert (col, row) == pytest.approx((W / 2 - 0.5, H / 2 - 0.5))
    col, row = pano_lookup(R, R.T @ np.array([0, -1.0, 0]), W, H)   # camera up -> top row
    assert row == pytest.approx(-0.5)


def synthetic_pano(R, W=1024, H=512):
    """Pixel values = world bearing (deg, channel 0) and elevation + 90 (channel 1) of each pixel's ray."""
    cols, rows = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    lon = (cols - W / 2) / W * 2 * np.pi
    lat = (H / 2 - rows) / W * 2 * np.pi
    d_cam = np.stack([np.cos(lat) * np.sin(lon), -np.sin(lat), np.cos(lat) * np.cos(lon)], -1)
    d_w = d_cam @ R                       # cam -> world
    return np.stack([bearing_of(np.moveaxis(d_w, -1, 0)), np.degrees(np.arcsin(d_w[..., 2])) + 90], -1).astype(np.float32)


@pytest.mark.parametrize("rot", [[0, 0, 0], [0.2, 1.1, -0.4], [1.5, 0.1, 0.3]])
@pytest.mark.parametrize("yaw", [10, 115.3, 250])
def test_render_view_looks_where_asked(rot, yaw):
    R = rotation_from_angle_axis(rot) @ rotation_from_compass(0) if rot != [0, 0, 0] else rotation_from_compass(0)
    pano = synthetic_pano(R)
    cam = view_camera(yaw, -15, 90, 65)
    out = render_view(pano, R, cam)
    c = out[32, 32]
    assert c[0] == pytest.approx(yaw, abs=0.5)
    assert c[1] - 90 == pytest.approx(-15, abs=0.5)
    # 90 deg FOV: the middle of the left and right edges are 45 deg off axis, at the horizon of the view
    left, right = out[32, 0], out[32, -1]
    span = (right[0] - left[0]) % 360
    assert 85 < span < 95


def test_render_uint8_shape():
    img = (np.random.default_rng(0).random((256, 512, 3)) * 255).astype(np.uint8)
    out = render_view(img, rotation_from_compass(0), view_camera(0, -15, 90, 64))
    assert out.shape == (64, 64, 3) and out.dtype == np.uint8
