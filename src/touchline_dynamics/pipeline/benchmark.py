"""Pre-match W/D/L prediction benchmark on Premier League seasons 2016/17 onwards.

Every feature is computed from matches strictly before kickoff. Development
seasons 2018/19-2024/25 use expanding-window training (all earlier seasons);
LightGBM is tuned on an inner split (last training season held out). Seasons
2025/26 and 2026/27-to-date are an untouched holdout scored once, after all
choices were fixed. The bookmaker benchmark is Pinnacle closing odds (average
odds where Pinnacle is missing) with the overround removed proportionally.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict, deque
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from touchline_dynamics.models import dixon_coles as dc
from touchline_dynamics.models.elo import Elo

SEASONS = ["1617", "1718", "1819", "1920", "2021", "2122", "2223", "2324", "2425", "2526", "2627"]
DEV_SEASONS = SEASONS[2:9]
HOLDOUT = {"2526", "2627"}
ROLL = 10  # past matches per team for form features
REFIT_DAYS = 28  # Dixon-Coles refit cadence
FIT_HISTORY_DAYS = 3 * 365
PROMOTED_ATTACK, PROMOTED_DEFENCE = -0.3, 0.3  # log-rate prior for teams new to the window
ODDS = [("PSCH", "PSCD", "PSCA"), ("PSH", "PSD", "PSA"), ("AvgH", "AvgD", "AvgA"), ("BbAvH", "BbAvD", "BbAvA")]  # fmt: skip
FORM = ["gf", "ga", "sf", "sa", "tf", "ta"]
LGB_GRID = [
    {"num_leaves": 7, "learning_rate": 0.03, "n_estimators": 300, "min_child_samples": 50},
    {"num_leaves": 15, "learning_rate": 0.03, "n_estimators": 300, "min_child_samples": 50},
    {"num_leaves": 7, "learning_rate": 0.05, "n_estimators": 150, "min_child_samples": 100},
    {"num_leaves": 3, "learning_rate": 0.05, "n_estimators": 400, "min_child_samples": 100},
]


def load(raw: Path) -> pd.DataFrame:
    """All seasons in kickoff order with the outcome index (0 home, 1 draw, 2 away)."""
    frames = []
    for season in SEASONS:
        df = pd.read_csv(raw / f"E0_{season}.csv", encoding="utf-8-sig").dropna(subset=["HomeTeam"])
        df["season"] = season
        df["date"] = pd.to_datetime(df["Date"], dayfirst=True)
        frames.append(df)
    data = pd.concat(frames, ignore_index=True).sort_values(["date"], kind="stable")
    data["y"] = np.select([data.FTHG > data.FTAG, data.FTHG == data.FTAG], [0, 1], 2)
    return data.reset_index(drop=True)


def market_probs(data: pd.DataFrame) -> np.ndarray:
    """Overround-free implied probabilities from the first available odds set."""
    probs = np.full((len(data), 3), np.nan)
    for cols in ODDS:
        if set(cols) <= set(data.columns):
            inv = 1 / data[list(cols)].to_numpy(float)
            fill = np.isnan(probs[:, 0]) & ~np.isnan(inv).any(axis=1)
            probs[fill] = inv[fill] / inv[fill].sum(axis=1, keepdims=True)
    return probs


def prematch_features(data: pd.DataFrame) -> pd.DataFrame:
    """Elo difference, rolling form and rest days, each computed before the match.

    Matches are processed in calendar-day groups: every feature for a day is
    computed before any of that day's results update the state, so same-day
    (including same-kickoff) matches never inform each other.
    """
    elo, history, last = Elo(), defaultdict(lambda: deque(maxlen=ROLL)), {}
    rows, season = {}, None
    for _date, day in data.groupby("date", sort=True):
        if season is not None and day.season.iloc[0] != season:
            elo.new_season()
        season = day.season.iloc[0]
        for m in day.itertuples():
            rows[m.Index] = _features_for(m, elo, history, last)
        for m in day.itertuples():
            _update(m, elo, history, last)
    return pd.DataFrame.from_dict(rows, orient="index").loc[data.index]


def _features_for(m: object, elo: Elo, history: dict, last: dict) -> dict:
    """Pre-match feature row from the current state."""
    row = {"elo_diff": elo.rating(m.HomeTeam) + 60 - elo.rating(m.AwayTeam)}
    for side, team in (("h", m.HomeTeam), ("a", m.AwayTeam)):
        past = np.array(history[team]) if history[team] else np.full((1, 6), np.nan)
        row.update({f"{side}_{k}": v for k, v in zip(FORM, past.mean(axis=0), strict=True)})
        row[f"{side}_rest"] = (m.date - last[team]).days if team in last else np.nan
    return row


def _update(m: object, elo: Elo, history: dict, last: dict) -> None:
    """Apply one completed match to the state."""
    elo.update(m.HomeTeam, m.AwayTeam, int(m.FTHG), int(m.FTAG))
    history[m.HomeTeam].append([m.FTHG, m.FTAG, m.HS, m.AS, m.HST, m.AST])
    history[m.AwayTeam].append([m.FTAG, m.FTHG, m.AS, m.HS, m.AST, m.HST])
    last[m.HomeTeam] = last[m.AwayTeam] = m.date


def promoted_prior(params: np.ndarray | None, h: np.ndarray, a: np.ndarray, n: int) -> np.ndarray:
    """Start teams absent from the fit window at a weak-team prior, not the league mean.

    A team with no matches in the window has no likelihood gradient, so its
    parameters stay at their starting value; promoted sides are usually weaker.
    """
    start = np.r_[np.zeros(2 * n), 0.25, -0.05] if params is None else params.copy()
    absent = np.setdiff1d(np.arange(n), np.union1d(h, a))
    start[absent], start[n + absent] = PROMOTED_ATTACK, PROMOTED_DEFENCE
    return start


def goal_model_probs(data: pd.DataFrame, use_rho: bool) -> np.ndarray:
    """Dixon-Coles (or independent Poisson) probabilities refitted every ``REFIT_DAYS``."""
    teams = {t: i for i, t in enumerate(sorted(set(data.HomeTeam) | set(data.AwayTeam)))}
    h, a = data.HomeTeam.map(teams).to_numpy(), data.AwayTeam.map(teams).to_numpy()
    probs, params, fitted_at = np.full((len(data), 3), np.nan), None, None
    start_date = data.date.min() + pd.Timedelta(days=365)
    for i, date in enumerate(data.date):
        if date < start_date:
            continue
        if fitted_at is None or (date - fitted_at).days >= REFIT_DAYS:
            past = (data.date < date) & (data.date >= date - pd.Timedelta(days=FIT_HISTORY_DAYS))
            ago = (date - data.date[past]).dt.days.to_numpy()
            params = promoted_prior(params, h[past], a[past], len(teams))
            params = dc.fit(h[past], a[past], data.FTHG[past].to_numpy(), data.FTAG[past].to_numpy(),
                            np.exp(-dc.XI * ago), len(teams), use_rho, params)  # fmt: skip
            fitted_at = date
        probs[i] = dc.outcome_probs(params, len(teams), h[i], a[i])
    return probs


def scores(probs: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Mean log loss, multiclass Brier and expected calibration error (10 bins, all classes)."""
    onehot = np.eye(3)[y]
    logloss = float(-np.log(np.clip(probs[np.arange(len(y)), y], 1e-15, 1)).mean())
    brier = float(((probs - onehot) ** 2).sum(axis=1).mean())
    bins = np.minimum((probs.ravel() * 10).astype(int), 9)
    ece = sum(
        abs(probs.ravel()[bins == b].mean() - onehot.ravel()[bins == b].mean()) * (bins == b).mean()
        for b in range(10) if (bins == b).any()
    )  # fmt: skip
    return {"log_loss": logloss, "brier": brier, "ece": float(ece), "n": len(y)}


def fit_predict(kind: str, train: pd.DataFrame, test: pd.DataFrame, cols: list[str], params: dict | None = None) -> np.ndarray:  # fmt: skip
    """Train one learned model and return test probabilities."""
    if kind == "logistic":
        model = LogisticRegression(C=1.0, max_iter=2000)
        mean = train[cols].mean()
        model.fit(train[cols].fillna(mean), train.y)
        return model.predict_proba(test[cols].fillna(mean))
    model = lgb.LGBMClassifier(
        objective="multiclass", random_state=42, verbose=-1, **(params or {})
    )
    model.fit(train[cols], train.y)
    return model.predict_proba(test[cols])


def tune_lgb(train: pd.DataFrame, cols: list[str]) -> dict:
    """Pick the LightGBM configuration with the lowest inner-validation log loss."""
    last = train.season.max()
    inner_train, inner_val = train[train.season < last], train[train.season == last]
    losses = [scores(fit_predict("lgb", inner_train, inner_val, cols, p), inner_val.y.to_numpy())["log_loss"] for p in LGB_GRID]  # fmt: skip
    return LGB_GRID[int(np.argmin(losses))]


def predict_season(data: pd.DataFrame, test_mask: pd.Series) -> dict[str, np.ndarray]:
    """All model probabilities for the matches in ``test_mask``."""
    train = data[data.season < data[test_mask].season.min()]
    test = data[test_mask]
    cols = ["elo_diff"] + [f"{s}_{k}" for s in "ha" for k in FORM] + ["h_rest", "a_rest"]
    return {
        "elo_logit": fit_predict("logistic", train, test, ["elo_diff"]),
        "logistic": fit_predict("logistic", train, test, cols),
        "lightgbm": fit_predict("lgb", train, test, cols, tune_lgb(train, cols)),
        "poisson": test[["pois_h", "pois_d", "pois_a"]].to_numpy(),
        "dixon_coles": test[["dc_h", "dc_d", "dc_a"]].to_numpy(),
        "market": test[["mk_h", "mk_d", "mk_a"]].to_numpy(),
        "base_rate": np.tile(np.bincount(train.y, minlength=3) / len(train), (len(test), 1)),
    }


def bootstrap_diff(a: np.ndarray, b: np.ndarray, y: np.ndarray, draws: int = 2000) -> list[float]:
    """95% bootstrap interval of the per-match log-loss difference a - b."""
    idx = np.arange(len(y))
    diff = -np.log(a[idx, y]) + np.log(b[idx, y])
    rng = np.random.default_rng(42)
    means = rng.choice(diff, (draws, len(diff))).mean(axis=1)
    return [float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))]


def reliability(probs: np.ndarray, y: np.ndarray, bins: int = 5) -> dict[str, list]:
    """Per-class mean forecast vs observed frequency in quantile bins."""
    out = {}
    for c, name in enumerate(("home", "draw", "away")):
        edges = np.quantile(probs[:, c], np.linspace(0, 1, bins + 1))
        idx = np.clip(np.searchsorted(edges, probs[:, c], side="right") - 1, 0, bins - 1)
        out[name] = [
            [float(probs[idx == b, c].mean()), float((y[idx == b] == c).mean())]
            for b in range(bins)
        ]
    return out


def bootstrap_brier_diff(
    a: np.ndarray, b: np.ndarray, y: np.ndarray, draws: int = 2000
) -> list[float]:
    """95% paired bootstrap interval of the per-match Brier difference a - b."""
    onehot = np.eye(3)[y]
    diff = ((a - onehot) ** 2).sum(axis=1) - ((b - onehot) ** 2).sum(axis=1)
    rng = np.random.default_rng(42)
    means = rng.choice(diff, (draws, len(diff))).mean(axis=1)
    return [float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))]


def run(raw: Path, out: Path) -> dict:
    """Run development folds and the holdout; write ``benchmark.json``."""
    data = load(raw)
    data = data.join(prematch_features(data))
    data[["pois_h", "pois_d", "pois_a"]] = goal_model_probs(data, use_rho=False)
    data[["dc_h", "dc_d", "dc_a"]] = goal_model_probs(data, use_rho=True)
    data[["mk_h", "mk_d", "mk_a"]] = market_probs(data)
    dev: dict[str, list] = defaultdict(list)
    for season in DEV_SEASONS:
        mask = data.season == season
        for name, p in predict_season(data, mask).items():
            dev[name].append(scores(p, data.y[mask].to_numpy()))
    hold_mask = data.season.isin(HOLDOUT)
    hold = predict_season(data, hold_mask)
    y = data.y[hold_mask].to_numpy()
    result = {
        "development_mean": {k: pd.DataFrame(v).mean().round(4).to_dict() for k, v in dev.items()},
        "holdout": {k: scores(p, y) for k, p in hold.items()},
        "holdout_logloss_diff_vs_market_ci95": {k: bootstrap_diff(p, hold["market"], y) for k, p in hold.items() if k != "market"},
    }  # fmt: skip
    result["holdout_reliability"] = {k: reliability(p, y) for k, p in hold.items()}
    result["holdout_brier_diff_vs_market_ci95"] = {
        k: bootstrap_brier_diff(p, hold["market"], y) for k, p in hold.items() if k != "market"
    }
    result["holdout_status"] = "COMPROMISED: inspected during development (see docs/decisions.md)"
    np.savez(out.with_suffix(".npz"), y=y, **hold)
    out.write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    """CLI: ``benchmark RAW_FOOTBALL_DATA_DIR OUTPUT_JSON``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.raw, args.out)


if __name__ == "__main__":
    main()
