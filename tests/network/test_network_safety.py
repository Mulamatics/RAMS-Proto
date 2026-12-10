"""Task 1.1 safety checks: zone selection, Overpass reply checks, partial builds, loader guards."""
import json
from datetime import datetime, timedelta, timezone

import pytest

import rams.network.build as build_mod
import rams.network.osm as osm
from rams.rules import RULES_DIR, load_rules, select_zones, zones

RULES = load_rules(RULES_DIR / "open-v0.1.yaml")
ACTIVE = list(zones(RULES))
NOW = datetime(2026, 12, 11, tzinfo=timezone.utc)


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- zone selection

def test_select_zones_all_subset_and_errors():
    assert list(select_zones(RULES, [])) == ACTIVE
    assert list(select_zones(RULES, ["D2"])) == ["D2"]
    with pytest.raises(ValueError, match=r"d1 \(unknown\)"):
        select_zones(RULES, ["d1"])
    with pytest.raises(ValueError, match=r"D3-Noida \(inactive\)"):
        select_zones(RULES, ["D1", "D3-Noida"])


def test_every_zone_keeps_its_g0_audit_roads():
    for z, cfg in zones(RULES, active_only=False).items():
        assert cfg["audit_roads"] != cfg["roads"], z
        assert not cfg["audit_roads"].startswith("data/raw/osm/"), z


# ---------------------------------------------------------------- Overpass replies

def _reply(elements=1, remark=None, snap=NOW - timedelta(hours=1)):
    d = {"osm3s": {"timestamp_osm_base": _iso(snap)},
         "elements": [{"type": "way", "id": i} for i in range(elements)]}
    if remark:
        d["remark"] = remark
    return json.dumps(d)


def test_check_overpass_accepts_complete_recent_reply():
    assert len(osm.check_overpass(_reply(3), 7, NOW)["elements"]) == 3


@pytest.mark.parametrize("body, msg", [
    (_reply(remark='runtime error: Query timed out in "query" at line 2 after 181 seconds.'), "incomplete"),
    (_reply(remark="runtime error: Query run out of memory using about 2048 MB of RAM."), "incomplete"),
    (_reply(snap=datetime(2026, 7, 24, tzinfo=timezone.utc)), "stale"),
    ('{"elements": []}', "timestamp"),
    ("<html>502 Bad Gateway</html>", "not JSON"),
    ('{"osm3s": {}}', "element list"),
])
def test_check_overpass_rejects(body, msg):
    with pytest.raises(ValueError, match=msg):
        osm.check_overpass(body, 7, NOW)


class _Resp:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


def test_fetch_overpass_skips_bad_replies_and_writes_only_a_good_one(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc)
    replies = iter([
        _Resp("", 504),
        _Resp(_reply(1, remark="runtime error: Query timed out")),
        _Resp(_reply(1, snap=now - timedelta(days=140))),
        _Resp(_reply(5, snap=now - timedelta(minutes=5))),
    ])
    monkeypatch.setattr(osm.requests, "post", lambda *a, **k: next(replies))
    out = tmp_path / "D1.json"
    n, snap = osm.fetch_overpass([77.17, 28.57, 77.26, 28.64], ["primary"], out, 7, tries=2, pause_s=0)
    assert n == 5 and len(json.loads(out.read_text())["elements"]) == 5
    assert snap == json.loads(out.read_text())["osm3s"]["timestamp_osm_base"]


def test_fetch_overpass_fails_without_writing_when_every_reply_is_partial(tmp_path, monkeypatch):
    monkeypatch.setattr(osm.requests, "post", lambda *a, **k: _Resp(_reply(1, remark="runtime error: x")))
    out = tmp_path / "D1.json"
    with pytest.raises(RuntimeError):
        osm.fetch_overpass([77.17, 28.57, 77.26, 28.64], ["primary"], out, 7, tries=1, pause_s=0)
    assert not out.exists()


def test_osm_main_rejects_unknown_zone():
    with pytest.raises(SystemExit, match="unknown"):
        osm.main(["--source", "overpass", "D9"])


# ---------------------------------------------------------------- build: partial and empty builds

def _roads(tmp_path, monkeypatch, empty=()):
    """One ~300 m primary road in the middle of each zone box, under a fake repo root."""
    monkeypatch.setattr(build_mod, "ROOT", tmp_path)
    for i, (z, cfg) in enumerate(zones(RULES, active_only=False).items()):
        w, s, e, n = cfg["bbox"]
        x, y = (w + e) / 2, (s + n) / 2
        el = [] if z in empty else [{"type": "way", "id": 100 + i, "tags": {"highway": "primary"},
                                     "geometry": [{"lon": x, "lat": y}, {"lon": x + 0.003, "lat": y}]}]
        p = tmp_path / cfg["roads"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"osm3s": {"timestamp_osm_base": "2026-12-09T21:20:55Z"}, "elements": el}))


def test_full_build_then_partial_build_leaves_full_outputs_alone(tmp_path, monkeypatch):
    _roads(tmp_path, monkeypatch)
    net = tmp_path / "network"
    build_mod.main([], out_dir=net)
    full = json.loads((net / "manifest.json").read_text())
    assert full["zones_built"] == ACTIVE and full["partial"] is False
    assert full["counts"]["links"] == len(ACTIVE)
    before = {p.name: p.read_bytes() for p in net.iterdir() if p.is_file()}

    build_mod.main(["D2"], out_dir=net)
    part = json.loads((net / "partial" / "manifest.json").read_text())
    assert part["zones_built"] == ["D2"] and part["partial"] is True
    assert {p.name: p.read_bytes() for p in net.iterdir() if p.is_file()} == before


@pytest.mark.parametrize("argv", [["d1"], ["D3-Noida"], ["D1", "D9"]])
def test_build_rejects_bad_zone_names_without_writing(tmp_path, monkeypatch, argv):
    _roads(tmp_path, monkeypatch)
    net = tmp_path / "network"
    with pytest.raises(SystemExit):
        build_mod.main(argv, out_dir=net)
    assert not net.exists()


def test_build_refuses_to_write_when_a_zone_has_no_links(tmp_path, monkeypatch):
    _roads(tmp_path, monkeypatch, empty={"D2"})
    net = tmp_path / "network"
    with pytest.raises(SystemExit, match="D2: no links"):
        build_mod.main([], out_dir=net)
    assert not net.exists()


def test_snapshot_warnings():
    assert build_mod.snapshot_warnings({"D1": "2026-12-09T21:20:55Z", "D2": "2026-12-10T08:00:00Z"}, 7) == []
    (w,) = build_mod.snapshot_warnings({"D1": "2026-12-09T21:20:55Z", "D2": "2026-07-24T00:00:00Z"}, 7)
    assert "days apart" in w
    (w,) = build_mod.snapshot_warnings({"D1": "2026-12-09T21:20:55Z", "D2": None}, 7)
    assert w.startswith("D2:")


# ---------------------------------------------------------------- loader guards (needs the db extra)

def test_load_pg_refuses_partial_or_mismatched_manifests():
    load_pg = pytest.importorskip("rams.network.load_pg", reason="psycopg not installed (db extra)")
    ok = {"zones_built": ACTIVE, "partial": False, "counts": {"links": 10}}
    load_pg.check_manifest(ok, RULES)
    for bad in ({**ok, "partial": True},
                {**ok, "zones_built": ["D2"]},
                {**ok, "zones_built": ACTIVE + ["D3-Noida"]},
                {**ok, "counts": {"links": 0}},
                {k: v for k, v in ok.items() if k != "zones_built"}):
        with pytest.raises(ValueError):
            load_pg.check_manifest(bad, RULES)


def test_load_pg_needs_a_password_and_reads_dotenv(tmp_path):
    load_pg = pytest.importorskip("rams.network.load_pg", reason="psycopg not installed (db extra)")
    with pytest.raises(SystemExit, match="POSTGRES_PASSWORD is not set"):
        load_pg.connect({"POSTGRES_HOST": "db.example.invalid"})
    env = tmp_path / ".env"
    env.write_text("# local\nMAPILLARY_TOKEN=\nexport POSTGRES_PASSWORD='s3cret'\nPOSTGRES_PORT=5433\n")
    assert load_pg._dotenv(env) == {"MAPILLARY_TOKEN": "", "POSTGRES_PASSWORD": "s3cret", "POSTGRES_PORT": "5433"}
    assert load_pg._dotenv(tmp_path / "missing") == {}
