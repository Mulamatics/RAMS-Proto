"""IRC:82-2015 rating: Table 5.1 (highways) / 5.3 (urban) and Appendix 4.

Certain (read in the code): the seven weights, and that the final rating is
the average of the seven weighted ratings. Bands: Poor = 1, Fair = 1.1-2,
Good = 2.1-3.

Approximation: the code's Excel utility does not publish how it assigns a
value inside a band. We interpolate linearly (Good: 3.0 at 0 down to 2.1 at the
Good limit; Fair: 2.0 at the lower limit down to 1.1 at the upper limit;
Poor: 1.0). The golden test therefore checks the final rating and condition
(1.3, Fair), and separately checks the Appendix 4 averaging on the code's own
printed per-defect ratings.
"""
from __future__ import annotations

from dataclasses import dataclass

ORDER = ("cracking", "ravelling", "potholes", "shoving", "patching", "settlement", "rut")
WEIGHTS = {"cracking": 1.0, "ravelling": 0.75, "potholes": 0.5, "shoving": 1.0,
           "patching": 0.75, "settlement": 0.75, "rut": 1.0}

# (good_limit, fair_limit): below good_limit is Good; up to fair_limit is Fair.
TABLE_5_1 = {  # highways
    "cracking": (5, 10), "ravelling": (1, 10), "potholes": (0.1, 1), "shoving": (0.1, 1),
    "patching": (1, 10), "settlement": (1, 5), "rut": (5, 10),
}
TABLE_5_3 = {  # urban; shoving and patching are not in Table 5.3
    "cracking": (5, 15), "ravelling": (5, 10), "potholes": (0, 0.5),
    "settlement": (1, 5), "rut": (5, 10),
}


@dataclass(frozen=True)
class Rating:
    value: float          # final rating, unrounded
    rounded: float        # one decimal, as printed in the code
    condition: str        # Good / Fair / Poor
    per_defect: dict[str, float]


def defect_rating(x: float, good_limit: float, fair_limit: float) -> float:
    if x < 0:
        raise ValueError("distress extent cannot be negative")
    if good_limit == 0:                      # urban potholes: only NIL is Good
        if x == 0:
            return 3.0
    elif x < good_limit:
        return 3.0 - 0.9 * x / good_limit
    if x > fair_limit:
        return 1.0
    return 2.0 - 0.9 * (x - good_limit) / (fair_limit - good_limit)


def condition(r: float) -> str:
    r = round(r, 1)
    return "Good" if r >= 2.1 else "Fair" if r >= 1.1 else "Poor"


def combine(ratings: dict[str, float]) -> Rating:
    """Appendix 4: average of weight x rating over all seven defects."""
    missing = set(ORDER) - set(ratings)
    if missing:
        raise ValueError(f"missing defects: {sorted(missing)}")
    v = sum(WEIGHTS[k] * ratings[k] for k in ORDER) / len(ORDER)
    return Rating(v, round(v, 1), condition(v), dict(ratings))


def irc82_rating(inputs: dict[str, float], table: dict[str, tuple[float, float]] = TABLE_5_1) -> Rating:
    """Rate from % extents (rut in mm). Needs all seven defects in `table`."""
    return combine({k: defect_rating(inputs[k], *table[k]) for k in ORDER})
