"""Load data/frames/*.csv.gz into PostGIS (task 1.2). Replaces the frame tables.

Needs the network tables (python -m rams.network.load_pg) first.
Usage: python -m rams.mapillary.load_pg   (connection as in rams.network.load_pg)
"""
from __future__ import annotations

import json
import sys

from rams.mapillary.select import OUT_DIR
from rams.network.build import ROOT
from rams.network.load_pg import _copy, connect

MIGRATION = ROOT / "db/migrations/002_frames.sql"


def main() -> None:
    manifest = json.loads((OUT_DIR / "manifest.json").read_text())
    rh = manifest["rules_hash"]
    with connect() as conn, conn.cursor() as cur:
        cur.execute(MIGRATION.read_text())
        cur.execute("TRUNCATE frame_pick, coverage, mly_image")
        n_img = _copy(cur, "mly_image",
                      "image_id text, sequence_id text, captured_at bigint, camera_type text, is_pano boolean, make text, "
                      "model text, quality_score real, compass_true real, width int, height int, computed_rotation text, "
                      "camera_parameters text, x double precision, y double precision, compass_grid real, age_months real, "
                      "sun_deg real, motion_grid real, eligible boolean",
                      OUT_DIR / "mly_image.csv.gz",
                      "INSERT INTO mly_image (image_id, sequence_id, captured_at, camera_type, make, model, quality_score, is_pano, compass, compass_grid, width, height, computed_rotation, camera_parameters, sun_elevation_deg, eligible, geom, motion_grid) SELECT image_id, sequence_id, to_timestamp(captured_at / 1000.0), camera_type, "
                      "make, model, quality_score, is_pano, compass_true, compass_grid, width, height, "
                      "translate(nullif(computed_rotation, ''), '[]', '{{}}')::double precision[], "
                      "translate(nullif(camera_parameters, ''), '[]', '{{}}')::double precision[], "
                      "sun_deg, eligible, ST_SetSRID(ST_MakePoint(x, y), 32643), motion_grid FROM {stg}")
        n_cov = _copy(cur, "coverage",
                      "section_id text, direction text, n_stations int, n_observed int, observed_fraction real, "
                      "newest_capture date, median_capture_age_days real, n_images int, n_sequences int, grade text",
                      OUT_DIR / "coverage.csv.gz",
                      "INSERT INTO coverage SELECT section_id, direction, n_stations, n_observed, observed_fraction, "
                      f"newest_capture, median_capture_age_days, n_images, n_sequences, grade, '{rh}' FROM {{stg}}")
        n_fp = _copy(cur, "frame_pick",
                     "section_id text, direction text, rank int, image_id text, sequence_id text, captured_at text, "
                     "is_pano boolean, camera_type text, quality_score real, along_m real, gap_m real, "
                     "view_yaw_deg real, reason text",
                     OUT_DIR / "frame_pick.csv.gz",
                     "INSERT INTO frame_pick SELECT section_id, direction, rank, image_id, along_m, gap_m, view_yaw_deg, "
                     f"reason, '{rh}' FROM {{stg}}")
        want = manifest["counts"]
        got = {"mly_image": n_img, "coverage": n_cov, "frame_pick": n_fp}
        if got != want:
            sys.exit(f"row counts differ from manifest: {got} != {want}")
    print("loaded", got)


if __name__ == "__main__":
    main()
