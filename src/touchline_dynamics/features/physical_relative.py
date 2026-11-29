"""Physical output relative to the opponent in the same match.

Ball-in-play time, weather and added time vary a lot between matches and push
both teams' running up or down together. Expressing each metric as a log ratio
to the opponent cancels those shared factors, leaving how much more or less a
team ran than the side it faced. The index uses the same a priori weights as
the absolute POI (``configs/manchester_united.toml``) and is scaled so that
50 means "matched the opponent" and 10 points is one league standard deviation
of the weighted ratio.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

CENTRE = 50.0
SCALE = 10.0


def add_relative_poi(matches: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    """Add ``poi_rel`` and per-metric ``logratio_<metric>`` columns."""
    out = matches.copy()
    combined = pd.Series(0.0, index=out.index)
    for metric, weight in weights.items():
        ratio = np.log(out[metric] / out[f"opp_{metric}"])
        out[f"logratio_{metric}"] = ratio
        combined += weight * ratio / ratio.std()
    combined /= sum(weights.values())
    out["poi_rel"] = CENTRE + SCALE * combined / combined.std()
    return out


def add_half_retention(matches: pd.DataFrame) -> pd.DataFrame:
    """Add second-half/first-half high-speed distance ratio, relative to the opponent.

    1.0 means both teams faded by the same proportion; below 1.0 means this
    team's high-speed running dropped more than the opponent's after half-time.
    """
    out = matches.copy()

    def ratio(prefix: str) -> pd.Series:
        second = out[f"{prefix}running_m_h2"] + out[f"{prefix}sprinting_m_h2"]
        first = out[f"{prefix}running_m_h1"] + out[f"{prefix}sprinting_m_h1"]
        return second / first

    out["hsr_retention_rel"] = ratio("") / ratio("opp_")
    return out
