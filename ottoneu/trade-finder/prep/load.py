"""Load the values table and 2027 projections into one player table."""
from pathlib import Path
import numpy as np
import pandas as pd

SYSTEM_COLS = {"steamer": "steamer27_pts", "oopsy": "oopsy27_pts", "dc": "dc27_pts"}


def load_values(path) -> pd.DataFrame:
    v = pd.read_csv(path)
    v = v[v.name != "Shohei Ohtani"]
    return v.drop_duplicates("ottoneu_id").reset_index(drop=True)


def load_universe(raw_dir) -> pd.DataFrame:
    f = next(Path(raw_dir).glob("*player_universe*.csv"))
    return pd.read_csv(f)


def _fg_to_ottoneu(universe: pd.DataFrame) -> dict:
    m = {}
    for _, r in universe.iterrows():
        if pd.notna(r["FG ID"]):
            m[str(int(r["FG ID"]))] = int(r["Ottoneu ID"])
        if isinstance(r["FG Minor ID"], str):
            m[r["FG Minor ID"]] = int(r["Ottoneu ID"])
    return m


def load_projections(raw_dir, values=None, universe=None) -> pd.DataFrame:
    """Find the 2027 Steamer/OOPSY/DC files by matching their SPTS to the values table."""
    raw_dir = Path(raw_dir)
    if values is None:
        values = load_values(raw_dir / "player_values_latest.csv")
    if universe is None:
        universe = load_universe(raw_dir)
    fg = _fg_to_ottoneu(universe)
    frames = []
    for f in sorted(raw_dir.glob("*projections*.csv")):
        d = pd.read_csv(f, encoding="utf-8-sig", low_memory=False)
        if "SPTS" not in d.columns:
            continue
        kind = "P" if "IP" in d.columns else "H"
        d["ottoneu_id"] = d["PlayerId"].astype(str).map(fg)
        d = d[d.ottoneu_id.notna()].copy()
        d["ottoneu_id"] = d.ottoneu_id.astype(int)
        d = d.drop_duplicates("ottoneu_id")
        j = d.merge(values[["ottoneu_id", *SYSTEM_COLS.values()]], on="ottoneu_id")
        best, best_rate = None, 0.0
        for sysname, col in SYSTEM_COLS.items():
            ok = j[col].notna()
            if ok.sum() < 50:
                continue
            rate = ((j.loc[ok, "SPTS"] - j.loc[ok, col]).abs() <= 1.0).mean()
            if rate > best_rate:
                best, best_rate = sysname, rate
        if best is None or best_rate < 0.9:
            continue
        out = pd.DataFrame({
            "ottoneu_id": d.ottoneu_id, "system": best, "kind": kind,
            "pts": d.SPTS.astype(float), "g": d.G.astype(float),
            "gs": d.GS.astype(float) if kind == "P" else 0.0,
            "p50": d.get("P50", np.nan), "p80": d.get("P80", np.nan),
        })
        frames.append(out)
    p = pd.concat(frames, ignore_index=True)
    # a system can only appear once per player/kind; keep the first file found
    return p.drop_duplicates(["ottoneu_id", "system", "kind"]).reset_index(drop=True)


def _role(positions: list, gs: float, has_proj_p: bool) -> str:
    if any(p not in ("SP", "RP") for p in positions):
        return "H"
    if has_proj_p:
        return "SP" if gs >= 5 else "RP"
    return "SP" if "SP" in positions else "RP"


def build_players(values: pd.DataFrame, projections: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    rows = []
    proj = projections.groupby("ottoneu_id")
    for _, v in values.iterrows():
        pos = [p for p in str(v.positions).split("/") if p and p != "nan"]
        pr = proj.get_group(v.ottoneu_id) if v.ottoneu_id in proj.groups else projections.iloc[0:0]
        hp, pp = pr[pr.kind == "H"], pr[pr.kind == "P"]
        gs = float(pp.gs.mean()) if len(pp) else 0.0
        role = _role(pos, gs, len(pp) > 0)
        use = hp if role == "H" else pp
        use = use[use.g > 0]
        has = len(use) > 0
        pts = float(use.pts.mean()) if has else 0.0
        g = float(use.g.mean()) if has else 0.0
        ptsg = float((use.pts / use.g).mean()) if has and role == "H" else 0.0
        ptsgs = float((use.pts / use.gs).mean()) if has and role == "SP" and (use.gs > 0).all() else 0.0
        rows.append(dict(
            id=int(v.ottoneu_id), name=v["name"], team=v.team, salary=v.salary_1762,
            positions=pos, age=v.age, trust=v.trust_value, model=v.model_value,
            last10=v.last10, has_mlb=has, pts=pts, pts_per_g=ptsg, pts_per_gs=ptsgs,
            g=g, gs=gs if role == "SP" else 0.0, role=role,
        ))
    return pd.DataFrame(rows)
