"""Load data/network/*.csv.gz into PostGIS (task 1.1). Replaces the network tables.

Usage: python -m rams.network.load_pg
Connection from env: POSTGRES_HOST (default 127.0.0.1), POSTGRES_PORT (5433),
POSTGRES_USER (rams), POSTGRES_DB (rams), POSTGRES_PASSWORD (rams_dev_only,
the infra/docker-compose.yml default).
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from datetime import date

import psycopg

from rams.network.build import OUT_DIR, ROOT

MIGRATION = ROOT / "db/migrations/001_network.sql"


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"), port=os.environ.get("POSTGRES_PORT", "5433"),
        user=os.environ.get("POSTGRES_USER", "rams"), dbname=os.environ.get("POSTGRES_DB", "rams"),
        password=os.environ.get("POSTGRES_PASSWORD", "rams_dev_only"))


def _copy(cur, table: str, cols: str, path, select: str) -> int:
    """COPY the CSV into a temp staging table, then INSERT ... SELECT with geometry."""
    cur.execute(f"CREATE TEMP TABLE stg_{table} ({cols}) ON COMMIT DROP")
    with gzip.open(path, "rt") as f, cur.copy(f"COPY stg_{table} FROM STDIN WITH (FORMAT csv, HEADER true)") as cp:
        while chunk := f.read(1 << 20):
            cp.write(chunk)
    cur.execute(select.format(stg=f"stg_{table}"))
    return cur.rowcount


def main() -> None:
    manifest = json.loads((OUT_DIR / "manifest.json").read_text())
    with connect() as conn, conn.cursor() as cur:
        cur.execute(MIGRATION.read_text())
        cur.execute("TRUNCATE station, section, link CASCADE")
        n_link = _copy(cur, "link",
                       "link_id text, zone text, road_name text, road_class text, oneway boolean, lanes text, "
                       "surface text, osm_way_ids text, length_m real, geom_wkt text",
                       OUT_DIR / "links.csv.gz",
                       "INSERT INTO link (link_id, zone, road_name, road_class, oneway, lanes, surface_osm, "
                       "osm_way_ids, geom) SELECT link_id, zone, nullif(road_name, ''), road_class, "
                       "oneway, nullif(lanes, '')::smallint, nullif(surface, ''), string_to_array(osm_way_ids, ';')::bigint[], "
                       "ST_GeomFromText(geom_wkt, 32643) FROM {stg}")
        for zone, snap in manifest["osm_snapshot"].items():
            if snap:
                cur.execute("UPDATE link SET osm_snapshot = %s WHERE zone = %s", (date.fromisoformat(snap[:10]), zone))
        n_sec = _copy(cur, "section",
                      "section_id text, link_id text, seq int, m_from real, m_to real, length_m real, geom_wkt text",
                      OUT_DIR / "sections.csv.gz",
                      "INSERT INTO section SELECT section_id, link_id, seq, m_from, m_to, "
                      "ST_GeomFromText(geom_wkt, 32643) FROM {stg}")
        n_sta = _copy(cur, "station",
                      "station_id text, section_id text, direction text, idx int, m real, bearing_deg real, "
                      "x double precision, y double precision",
                      OUT_DIR / "stations.csv.gz",
                      "INSERT INTO station SELECT station_id, section_id, direction, idx, m, bearing_deg, "
                      "ST_SetSRID(ST_MakePoint(x, y), 32643) FROM {stg}")
        want = manifest["counts"]
        got = {"links": n_link, "sections": n_sec, "stations": n_sta}
        if got != want:
            sys.exit(f"row counts differ from manifest: {got} != {want}")
    print("loaded", got)


if __name__ == "__main__":
    main()
