"""Load data/network/*.csv.gz into PostGIS (task 1.1). Replaces the network tables.

Usage: python -m rams.network.load_pg
Connection from the environment, else the repo's .env (copy .env.example):
POSTGRES_HOST (default 127.0.0.1), POSTGRES_PORT (5433), POSTGRES_USER (rams),
POSTGRES_DB (rams), POSTGRES_PASSWORD (required, no default).

Refuses to load unless data/network/manifest.json is a full build of exactly the
active zones in the rules file, so a partial or stale build cannot replace the tables.
Tables that depend on the network lose rows or links; the output says which to reload.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

import psycopg

from rams.network.build import OUT_DIR, ROOT
from rams.rules import RULES_DIR, Rules, load_rules, zones

MIGRATION = ROOT / "db/migrations/001_network.sql"


def _dotenv(path: Path = ROOT / ".env") -> dict[str, str]:
    """KEY=VALUE lines of the repo's .env (gitignored), if there is one."""
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text().splitlines():
        k, sep, v = line.strip().partition("=")
        if sep and k and not k.startswith("#"):
            out[k.removeprefix("export ").strip()] = v.strip().strip("'\"")
    return out


def connect(env: dict[str, str] | None = None) -> psycopg.Connection:
    env = {**_dotenv(), **os.environ} if env is None else env
    password = env.get("POSTGRES_PASSWORD")
    if not password:
        sys.exit("POSTGRES_PASSWORD is not set. Set it in the environment or in .env "
                 "(see .env.example for the local compose database).")
    return psycopg.connect(
        host=env.get("POSTGRES_HOST", "127.0.0.1"), port=env.get("POSTGRES_PORT", "5433"),
        user=env.get("POSTGRES_USER", "rams"), dbname=env.get("POSTGRES_DB", "rams"),
        password=password)


def check_manifest(manifest: dict[str, Any], rules: Rules) -> None:
    """Raise ValueError unless the manifest is a full build of exactly the active zones."""
    built = manifest.get("zones_built")
    if built is None:
        raise ValueError("manifest has no zones_built (made by an older build); rebuild with "
                         "python -m rams.network.build")
    active = list(zones(rules))
    if manifest.get("partial") or sorted(built) != sorted(active):
        raise ValueError(f"manifest covers {', '.join(built) or 'no zones'} but the active zones are "
                         f"{', '.join(active)}; rebuild all zones with python -m rams.network.build")
    if not manifest.get("counts", {}).get("links"):
        raise ValueError("manifest has no links")


def _copy(cur, table: str, cols: str, path, select: str) -> int:
    """COPY the CSV into a temp staging table, then INSERT ... SELECT with geometry."""
    cur.execute(f"CREATE TEMP TABLE stg_{table} ({cols}) ON COMMIT DROP")
    with gzip.open(path, "rt") as f, cur.copy(f"COPY stg_{table} FROM STDIN WITH (FORMAT csv, HEADER true)") as cp:
        while chunk := f.read(1 << 20):
            cp.write(chunk)
    cur.execute(select.format(stg=f"stg_{table}"))
    return cur.rowcount


def clear_network(cur) -> list[str]:
    """Empty link, section and station; return a note for each dependent table that now needs reloading.

    Not TRUNCATE ... CASCADE: it ignores ON DELETE SET NULL and would empty mly_feature. Assets stay,
    off any section. coverage and frame_pick rows mean nothing without a section and go (ON DELETE CASCADE).
    """
    def count(table: str, where: str = "true") -> int:
        cur.execute("SELECT to_regclass(%s)", (table,))
        if cur.fetchone()[0] is None:      # its migration has not run yet
            return 0
        cur.execute(f"SELECT count(*) FROM {table} WHERE {where}")
        return cur.fetchone()[0]

    notes = []
    if n := count("coverage") + count("frame_pick"):
        notes.append(f"coverage and frame_pick emptied ({n} rows): run python -m rams.mapillary.load_pg "
                     "(select first if the network changed)")
    if n := count("mly_feature", "section_id IS NOT NULL"):
        cur.execute("UPDATE mly_feature SET section_id = NULL, link_id = NULL, offset_m = NULL, along_m = NULL, side = NULL")
        notes.append(f"{n} assets in mly_feature are now on no section: run python -m rams.mapillary.features build, then load")
    cur.execute("TRUNCATE station")
    cur.execute("DELETE FROM section")
    cur.execute("DELETE FROM link")
    return notes


def main() -> None:
    if not (OUT_DIR / "manifest.json").exists():
        sys.exit(f"{OUT_DIR / 'manifest.json'} missing; run python -m rams.network.build first")
    manifest = json.loads((OUT_DIR / "manifest.json").read_text())
    try:
        check_manifest(manifest, load_rules(RULES_DIR / "open-v0.1.yaml"))
    except ValueError as ex:
        sys.exit(f"not loading {OUT_DIR / 'manifest.json'}: {ex}. Tables unchanged.")
    with connect() as conn, conn.cursor() as cur:
        cur.execute(MIGRATION.read_text())
        notes = clear_network(cur)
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
    for note in notes:
        print("note:", note)


if __name__ == "__main__":
    main()
