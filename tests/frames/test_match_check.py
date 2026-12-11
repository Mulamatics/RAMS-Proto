"""Task 1.3: match-check scoring and helpers (synthetic data)."""
import pandas as pd
import pytest

from rams.mapillary.match_check import VERDICTS, compass_word, score
from rams.rules import RULES_DIR, load_rules

R = load_rules(RULES_DIR / "open-v0.1.yaml").data


def test_rules_match_plan():
    assert R["match_check"]["n"] == 100 and R["match_check"]["pass_share"] == 0.95


def test_compass_word():
    assert [compass_word(d) for d in (0, 44, 90, 181, 359)] == ["N", "NE", "E", "S", "N"]


def sample(n=100):
    return pd.DataFrame({"check_id": [f"M{i:03d}" for i in range(n)], "stratum": ["random"] * n, "zone": ["D1"] * n,
                         "is_pano": [False] * n, "road_class": ["secondary"] * n, "road_name": ["X"] * n,
                         "other_road_m": [9.0] * n, "junction_m": [50.0] * n})


def results(verdicts):
    return pd.DataFrame({"check_id": [f"M{i:03d}" for i in range(len(verdicts))], "verdict": verdicts, "note": ""})


@pytest.mark.parametrize("n_ok,passed", [(95, True), (94, False)])
def test_score_threshold(n_ok, passed):
    v = ["correct"] * n_ok + ["wrong_road"] * (100 - n_ok)
    _, s = score(sample(), results(v), R, "t")
    assert s["pass"] is passed and s["correct"] == n_ok


def test_cannot_tell_is_not_a_match_and_blank_is_incomplete():
    _, s = score(sample(), results(["correct"] * 95 + ["cannot_tell"] * 5), R, "t")
    assert s["pass"] is True and s["correct"] == 95
    _, s = score(sample(), results(["correct"] * 96 + ["cannot_tell"] * 4), R, "t")
    assert s["pass"] is True
    md, s = score(sample(), results(["correct"] * 99 + [""]), R, "t")
    assert s["pass"] is False and "INCOMPLETE" in md


def test_unknown_verdict_rejected():
    with pytest.raises(SystemExit):
        score(sample(), results(["correct"] * 99 + ["maybe"]), R, "t")
    assert "correct" in VERDICTS
