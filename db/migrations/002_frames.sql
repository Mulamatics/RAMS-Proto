-- Task 1.2: Mapillary image metadata, coverage per section-direction, frame picks
-- (open plan Section 5.4). Metadata only, never pixels. Metres in EPSG:32643.
CREATE TABLE IF NOT EXISTS mly_image (
  image_id          text PRIMARY KEY,           -- Mapillary image ID
  sequence_id       text,
  captured_at       timestamptz NOT NULL,
  camera_type       text,
  make              text,
  model             text,
  quality_score     real,
  is_pano           boolean NOT NULL,
  compass           real,                       -- computed_compass_angle, true north
  compass_grid      real,                       -- same, grid north (EPSG:32643)
  width             int,
  height            int,
  computed_rotation double precision[],         -- angle-axis, world (ENU) -> camera
  camera_parameters double precision[],
  sun_elevation_deg real,
  motion_grid       real,                       -- vehicle direction from sequence neighbours, grid north
  eligible          boolean NOT NULL,           -- Appendix B eligibility at the selection asof date
  geom              geometry(Point, 32643) NOT NULL
);

CREATE TABLE IF NOT EXISTS coverage (
  section_id              text NOT NULL REFERENCES section ON DELETE CASCADE,
  direction               text NOT NULL CHECK (direction IN ('fwd', 'rev')),
  n_stations              int  NOT NULL,
  n_observed              int  NOT NULL,
  observed_fraction       real NOT NULL,
  newest_capture          date,
  median_capture_age_days real,
  n_images                int  NOT NULL,
  n_sequences             int  NOT NULL,
  grade                   char(1) NOT NULL CHECK (grade IN ('A', 'B', 'C')),
  rules_hash              text NOT NULL,
  PRIMARY KEY (section_id, direction)
);

CREATE TABLE IF NOT EXISTS frame_pick (
  section_id   text NOT NULL REFERENCES section ON DELETE CASCADE,
  direction    text NOT NULL CHECK (direction IN ('fwd', 'rev')),
  rank         int  NOT NULL,                   -- 1 = first along the direction of travel
  image_id     text NOT NULL REFERENCES mly_image,
  along_m      real,                            -- image position along the link from its start, via its stations (can be < 0 or > link length)
  gap_m        real,                            -- distance from the previous pick
  view_yaw_deg real,                            -- 360 only: true bearing of the 'along' view; 'against' = +180
  reason       text NOT NULL,
  rules_hash   text NOT NULL,
  PRIMARY KEY (section_id, direction, rank)
);

ALTER TABLE mly_image ADD COLUMN IF NOT EXISTS motion_grid real;   -- added by task 1.3

CREATE INDEX IF NOT EXISTS mly_image_geom_gix ON mly_image USING gist (geom);
CREATE INDEX IF NOT EXISTS mly_image_seq_ix   ON mly_image (sequence_id);
CREATE INDEX IF NOT EXISTS frame_pick_img_ix  ON frame_pick (image_id);
