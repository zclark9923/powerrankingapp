"""Keeper (multi-year) value, age curve and ceiling."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import isotonic_regression

DISCOUNT = 0.85
HORIZON = 3
ARB_POOL = 25.0
ARB_CAP = 8.0


PAIRS = (("2022-05-26", "2023-05-28", 1), ("2023-05-28", "2024-05-27", 1),
         ("2022-12-26", "2024-11-07", 2), ("2024-11-07", "2026-01-05", 1))


def yearly_change_by_age(raw_dir) -> dict:
    """Median yearly log change in Ottoneu average salary, by 2-year age bucket, for players at $5+.
    Returns {"H": (centers, medians), "P": (centers, medians)}."""
    raw_dir = Path(raw_dir)
    h = pd.read_csv(next(raw_dir.glob("*Historical_Average_Salaries*.csv")), encoding="utf-8-sig")
    u = pd.read_csv(next(raw_dir.glob("*player_universe*.csv"))).drop_duplicates("Name", keep=False)
    u["bd"] = pd.to_datetime(u.Birthday, format="%m/%d/%Y")
    rows = []
    for a, b, yrs in PAIRS:
        A = h[h.snapshot_date == a][["player_name", "position", "average_salary"]]
        B = h[h.snapshot_date == b][["player_name", "average_salary"]]
        m = A.merge(B, on="player_name", suffixes=("_a", "_b")).merge(u[["Name", "bd"]], left_on="player_name", right_on="Name")
        m["age"] = (pd.Timestamp(a) - m.bd).dt.days / 365.25
        m = m[m.average_salary_a >= 5]
        m["r"] = np.log((m.average_salary_b + 1) / (m.average_salary_a + 1)) / yrs
        bat = m.position.str.contains("C|1B|2B|SS|3B|OF|Util")
        m["kind"] = np.where(bat, "H", "P")
        rows.append(m)
    d = pd.concat(rows)
    d["bucket"] = (d.age // 2 * 2).clip(20, 36)
    out = {}
    for kind, g in d.groupby("kind"):
        med = g.groupby("bucket").r.median()
        out[kind] = (med.index.to_numpy(float) + 1.0, med.to_numpy(float))
    return out


def fit_age_curve(raw_dir):
    """Multiplier on value by age from the market's observed yearly change. Age 27 = 1.0."""
    tables = yearly_change_by_age(raw_dir)

    def growth(age, kind):
        x, y = tables[kind]
        return float(np.interp(age, x, y))

    def curve(age: float, kind: str) -> float:
        kind = "H" if kind == "H" else "P"
        lo, hi, sign = (27.0, age, 1.0) if age >= 27 else (age, 27.0, -1.0)
        steps = np.arange(lo, hi, 0.25)
        total = sum(growth(a, kind) * 0.25 for a in steps)
        return float(np.exp(sign * total))

    return curve


def _paths(row, curve):
    kind = "H" if row.role == "H" else "P"
    raise_ = 2.0 if row.has_mlb else 1.0
    base = curve(row.age, kind)
    vals = [row.trust * curve(row.age + t, kind) / base for t in range(HORIZON)]
    sals = [row.salary + raise_ * t for t in range(HORIZON)]
    return vals, sals


def estimate_arb(players: pd.DataFrame, curve) -> dict:
    """Expected arbitration per player for 2028 and 2029: each team receives ARB_POOL a year,
    split by positive surplus from the prior year, capped at ARB_CAP per player."""
    arb = {}
    rostered = players[players.salary.notna() & players.team.notna()]
    for _, grp in rostered.groupby("team"):
        paths = {r.id: _paths(r, curve) for _, r in grp.iterrows()}
        extra = {pid: 0.0 for pid in paths}
        for t in range(1, HORIZON):
            surplus = {pid: max(0.0, v[t - 1] - (s[t - 1] + extra[pid])) for pid, (v, s) in paths.items()}
            tot = sum(surplus.values())
            for pid in paths:
                add = min(ARB_CAP, ARB_POOL * surplus[pid] / tot) if tot > 0 else 0.0
                extra[pid] += add
                arb.setdefault(pid, {})[t] = extra[pid]
    return arb


def keeper_value(row, curve, arb=None) -> dict:
    vals, sals = _paths(row, curve)
    a = arb.get(row["id"], {}) if arb and "id" in row.index else {}
    sals = [s + (a.get(t, 0.0) if t > 0 else 0.0) for t, s in enumerate(sals)]
    y0 = vals[0] - sals[0]
    keeper = y0 + sum(DISCOUNT**t * max(0.0, vals[t] - sals[t]) for t in range(1, HORIZON))
    return {"y0_surplus": y0, "keeper": keeper,
            "path": [{"value": v, "salary": s} for v, s in zip(vals, sals)]}


def fit_pts_to_dollars(players: pd.DataFrame):
    fits = {}
    for role in ("H", "SP", "RP"):
        d = players[(players.role == role) & (players.pts > 0) & players.model.notna()].sort_values("pts")
        x = d.pts.to_numpy(float)
        y = isotonic_regression(d.model.to_numpy(float)).x
        # Past the top projection the isotonic fit is flat; extend it with the $/pt slope of the top 15%.
        top = x >= np.quantile(x, 0.85)
        slope = max(float(np.polyfit(x[top], d.model.to_numpy(float)[top], 1)[0]), 0.0)
        fits[role] = (x, y, slope)

    def f(pts: float, role: str) -> float:
        x, y, slope = fits[role]
        if pts > x[-1]:
            return float(y[-1] + slope * (pts - x[-1]))
        return float(np.interp(pts, x, y))

    return f


def ceiling_value(row, pts_to_dollars, p50=None, p80=None) -> float:
    if not row.has_mlb:
        return float(row.trust)
    pts = row.pts
    ok = p50 is not None and p80 is not None and pd.notna(p50) and pd.notna(p80) and p50 > 0 and p80 > 0
    if ok:
        pts80 = pts * (p80 / p50) ** 2 if row.role == "H" else pts * (p50 / p80)
    else:
        pts80 = pts * 1.1
    upside = pts_to_dollars(pts80, row.role) - pts_to_dollars(pts, row.role)
    return float(row.trust) + max(0.0, upside)
