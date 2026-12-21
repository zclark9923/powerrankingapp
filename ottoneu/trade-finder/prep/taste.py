"""Per-manager taste: how a team's buys deviate from market price by player type."""
from pathlib import Path
import numpy as np
import pandas as pd

FEATURES = ["ceiling", "youth", "sp", "vet", "cheap"]
SHRINK_K = 30


def load_buys(raw_dir, players: pd.DataFrame) -> pd.DataFrame:
    """Every priced buy in league 1762 (2025 draft + auction adds) with features and y = log price premium."""
    raw_dir = Path(raw_dir)
    acq = pd.read_csv(next(raw_dir.glob("*1762_Acquisition_History*.csv")), encoding="utf-8-sig")
    acq = acq[acq.salary.notna()][["team_name", "ottoneu_player_id", "salary"]]
    acq.columns = ["team", "id", "price"]
    p = players.set_index("id")
    b = acq[acq.id.isin(p.index)].copy()
    q = p.loc[b.id]
    b["y"] = np.log((b.price.to_numpy() + 1) / (q.last10.fillna(1).to_numpy() + 1))
    b["ceiling"] = ((q.ceiling - q.trust) / (q.trust.clip(lower=0) + 1)).to_numpy()
    b["youth"] = (q.age < 26).astype(float).to_numpy()
    b["sp"] = (q.role == "SP").astype(float).to_numpy()
    b["vet"] = (q.age >= 31).astype(float).to_numpy()
    b["cheap"] = (q.last10.fillna(0) <= 5).astype(float).to_numpy()
    return b.reset_index(drop=True)


def fit_taste(buys: pd.DataFrame, teams=None, shrink=SHRINK_K) -> dict:
    X = np.column_stack([np.ones(len(buys))] + [buys[f].to_numpy(float) for f in FEATURES])
    y = buys.y.to_numpy(float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ b
    teams = teams if teams is not None else sorted(buys.team.unique())
    out = {}
    for t in teams:
        m = (buys.team == t).to_numpy()
        n = int(m.sum())
        coef = np.zeros(len(FEATURES))
        if n >= 3:
            Xt = X[m][:, 1:]
            c, *_ = np.linalg.lstsq(np.column_stack([np.ones(n), Xt]), resid[m], rcond=None)
            w = n / (n + shrink) if shrink else 1.0
            coef = c[1:] * w
        out[t] = {f: float(v) for f, v in zip(FEATURES, coef)} | {"n": n}
    return out
