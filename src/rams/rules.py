"""Load a versioned rules file (YAML) and tag it with a content hash.

Every result computed from a rules file should carry `hash` so it can be
reproduced (main plan: science is configuration).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

RULES_DIR = Path(__file__).resolve().parents[2] / "rules"


@dataclass(frozen=True)
class Rules:
    version: str
    hash: str
    data: dict[str, Any]


def load_rules(path: str | Path | None = None) -> Rules:
    p = Path(path) if path else RULES_DIR / "field-v0.yaml"
    raw = p.read_bytes()
    data = yaml.safe_load(raw)
    if not isinstance(data, dict) or "version" not in data:
        raise ValueError(f"{p}: rules file must be a mapping with a 'version' key")
    return Rules(version=str(data["version"]), hash=hashlib.sha256(raw).hexdigest()[:12], data=data)


def zones(rules: Rules, active_only: bool = True) -> dict[str, dict[str, Any]]:
    """Zone id -> {bbox: [W,S,E,N], roads: path, audit_roads: path, active: bool}, from the rules file."""
    z = rules.data.get("zones", {})
    return {k: v for k, v in z.items() if v.get("active", False) or not active_only}


def select_zones(rules: Rules, names: list[str] | None = None) -> dict[str, dict[str, Any]]:
    """All active zones, or only the named ones.

    A name that is unknown or inactive raises ValueError, so a typo stops the
    command instead of quietly selecting nothing.
    """
    active = zones(rules)
    if not names:
        return active
    bad = [n for n in names if n not in active]
    if bad:
        known = zones(rules, active_only=False)
        why = ", ".join(f"{n} ({'inactive' if n in known else 'unknown'})" for n in bad)
        raise ValueError(f"not an active zone: {why}. Active zones: {', '.join(active)}")
    return {z: cfg for z, cfg in active.items() if z in names}


def sun_elevation_min_deg(rules: Rules) -> float:
    return float(rules.data["coverage"]["daylight_sun_elevation_min_deg"])
