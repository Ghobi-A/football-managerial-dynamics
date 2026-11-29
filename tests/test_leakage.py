import numpy as np
import pandas as pd

from touchline_dynamics.pipeline.benchmark import prematch_features


def _fixtures():
    rows = []
    teams = list("abcdef")
    for day in range(6):
        for k in range(3):
            h, a = teams[(2 * k + day) % 6], teams[(2 * k + 1 + day) % 6]
            rows.append(
                {"date": pd.Timestamp("2026-01-01") + pd.Timedelta(days=7 * day), "season": "x",
                 "HomeTeam": h, "AwayTeam": a, "FTHG": k, "FTAG": 1, "HS": 10, "AS": 8, "HST": 4, "AST": 3}
            )  # fmt: skip
    return pd.DataFrame(rows)


def test_future_results_do_not_change_past_features():
    data = _fixtures()
    base = prematch_features(data)
    changed = data.copy()
    changed.loc[changed.date == changed.date.max(), "FTHG"] = 9
    assert base.equals(prematch_features(changed))


def test_same_day_results_do_not_leak():
    data = _fixtures()
    base = prematch_features(data)
    changed = data.copy()
    first_day = changed.date == changed.date.min()
    changed.loc[first_day, "FTHG"] = changed.loc[first_day, "FTHG"].to_numpy()[::-1]
    np.testing.assert_array_equal(
        base[first_day].to_numpy(), prematch_features(changed)[first_day].to_numpy()
    )
