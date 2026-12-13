"""What a network reload does to the tables that depend on it. Needs PostGIS.

Skipped unless RAMS_TEST_DSN is set, e.g. "host=127.0.0.1 port=5433 user=rams dbname=rams password=...".
Runs in its own schema and rolls back, so it leaves nothing behind.
"""
import os

import pytest

from rams.rules import RULES_DIR

DSN = os.environ.get("RAMS_TEST_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="RAMS_TEST_DSN not set")
MIGRATIONS = RULES_DIR.parent / "db/migrations"


@pytest.fixture
def cur():
    psycopg = pytest.importorskip("psycopg", reason="psycopg not installed (db extra)")
    conn = psycopg.connect(DSN)
    try:
        with conn.cursor() as c:
            c.execute("CREATE EXTENSION IF NOT EXISTS postgis")
            c.execute("CREATE SCHEMA rams_test_load")
            c.execute("SET LOCAL search_path = rams_test_load, public")
            yield c
    finally:
        conn.rollback()
        conn.close()


def network(c):
    c.execute("INSERT INTO link (link_id, zone, geom) VALUES ('L', 'D1', ST_GeomFromText('LINESTRING(0 0, 100 0)', 32643))")
    c.execute("INSERT INTO section VALUES ('L-000', 'L', 0, 0, 100, ST_GeomFromText('LINESTRING(0 0, 100 0)', 32643))")


def test_reload_keeps_assets_and_says_what_to_rerun(cur):
    from rams.network.load_pg import clear_network
    cur.execute((MIGRATIONS / "001_network.sql").read_text())
    network(cur)
    assert clear_network(cur) == []                        # dependent tables do not exist yet

    for m in ("002_frames.sql", "003_assets.sql"):
        cur.execute((MIGRATIONS / m).read_text())
    network(cur)
    cur.execute("INSERT INTO coverage VALUES ('L-000', 'fwd', 1, 1, 1, null, null, 1, 1, 'A', 'h')")
    cur.execute("INSERT INTO mly_feature SELECT 'a', 'manhole', 'object--manhole', null, 'D1', null, null, true, null, "
                "'L-000', 'L', 5, 50, 'L', 'h', ST_SetSRID(ST_MakePoint(50, 5), 32643)")
    notes = clear_network(cur)
    assert len(notes) == 2 and "rams.mapillary.load_pg" in notes[0] and "rams.mapillary.features build" in notes[1]
    cur.execute("SELECT feature_id, section_id, link_id, offset_m, along_m, side FROM mly_feature")
    assert cur.fetchall() == [("a", None, None, None, None, None)]
    for table in ("link", "section", "station", "coverage"):
        cur.execute(f"SELECT count(*) FROM {table}")
        assert cur.fetchone()[0] == 0, table
    network(cur)                                           # the new network goes in
    assert clear_network(cur) == []                        # nothing left to warn about
