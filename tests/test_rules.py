from rams.rules import load_rules


def test_field_rules_load():
    r = load_rules()
    assert r.version == "rules-v0.1"
    assert len(r.hash) == 12
    assert r.data["irc82"]["appendix4_weights"]["potholes"] == 0.5
