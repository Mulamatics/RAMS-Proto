-- Task 1.1: reference network (field plan Appendix A, plus `station` from the open
-- plan Appendix B). Metres in EPSG:32643. IDs are ours; OSM IDs are a crosswalk only.
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS agency (
  agency_id text PRIMARY KEY,
  name      text NOT NULL
);

CREATE TABLE IF NOT EXISTS config_version (
  config_hash text PRIMARY KEY,
  yaml        text,
  author      text,
  created_at  timestamptz,
  note        text
);

CREATE TABLE IF NOT EXISTS link (
  link_id          text PRIMARY KEY,           -- our ID, never an OSM ID
  zone             text NOT NULL,              -- open-plan addition: D1, D2, D3-Gurugram
  road_name        text,
  road_class       text,                       -- OSM highway for now; IRC:86 urban class later
  oneway           boolean,                    -- if true, geom runs in the direction of travel
  owner_agency     text REFERENCES agency,
  owner_source     text,                       -- rule / agency list / manual
  owner_confidence real,
  row_width_m      real,
  lanes            smallint,
  pavement_type    text,                       -- bituminous / rigid / unknown
  surface_osm      text,                       -- open-plan addition: raw OSM surface tag
  osm_way_ids      bigint[],                   -- crosswalk only
  osm_snapshot     date,
  geom             geometry(LineString, 32643) NOT NULL
);

CREATE TABLE IF NOT EXISTS section (
  section_id text PRIMARY KEY,                 -- link_id + sequence
  link_id    text REFERENCES link ON DELETE CASCADE,
  seq        int,
  m_from     real,
  m_to       real,
  geom       geometry(LineString, 32643) NOT NULL
);

CREATE TABLE IF NOT EXISTS station (
  station_id text PRIMARY KEY,
  section_id text NOT NULL REFERENCES section ON DELETE CASCADE,
  direction  text NOT NULL CHECK (direction IN ('fwd', 'rev')),
  idx        int  NOT NULL,
  m          real NOT NULL,                    -- metres from the start of the link
  bearing    real NOT NULL,                    -- direction of travel, deg from grid north
  geom       geometry(Point, 32643) NOT NULL
);

CREATE INDEX IF NOT EXISTS link_geom_gix    ON link    USING gist (geom);
CREATE INDEX IF NOT EXISTS section_geom_gix ON section USING gist (geom);
CREATE INDEX IF NOT EXISTS section_link_ix  ON section (link_id);
CREATE INDEX IF NOT EXISTS station_geom_gix ON station USING gist (geom);
CREATE INDEX IF NOT EXISTS station_sec_ix   ON station (section_id, direction);
