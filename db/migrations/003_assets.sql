-- Task 1.4: asset inventory from Mapillary map features (open plan Section 5.4,
-- table mly_feature). Mapillary's own detections: IDs, classes, positions, dates.
CREATE TABLE IF NOT EXISTS mly_feature (
  feature_id        text PRIMARY KEY,           -- Mapillary map feature ID
  asset_group       text NOT NULL,              -- rules assets.groups: sign, street_light, manhole, ...
  class_value       text NOT NULL,              -- Mapillary object_value
  object_type       text,                       -- trafficsign = classified sign
  zone              text NOT NULL,
  first_seen        timestamptz,
  last_seen         timestamptz,
  stale             boolean NOT NULL,           -- last seen more than assets.stale_after_months before assets.asof, or no last_seen
  aligned_direction real,
  section_id        text REFERENCES section ON DELETE SET NULL,   -- nearest within assets.max_offset_m, else null
  link_id           text REFERENCES link ON DELETE SET NULL,
  offset_m          real,                       -- distance from the section's centreline
  along_m           real,                       -- metres from the start of the link
  side              char(1) CHECK (side IN ('L', 'R')),   -- left or right of the link's digitised direction
  rules_hash        text NOT NULL,
  geom              geometry(Point, 32643) NOT NULL
);

CREATE INDEX IF NOT EXISTS mly_feature_geom_gix ON mly_feature USING gist (geom);
CREATE INDEX IF NOT EXISTS mly_feature_sec_ix   ON mly_feature (section_id);
CREATE INDEX IF NOT EXISTS mly_feature_link_ix  ON mly_feature (link_id);
CREATE INDEX IF NOT EXISTS mly_feature_grp_ix   ON mly_feature (asset_group);
