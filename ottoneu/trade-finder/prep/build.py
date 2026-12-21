"""Build web/data.json from the raw uploads."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd

from prep.load import load_values, load_projections, load_universe, build_players
from prep.keeper import fit_age_curve, estimate_arb, keeper_value, fit_pts_to_dollars, ceiling_value
from prep.taste import load_buys, fit_taste

ROOT = Path(__file__).resolve().parents[1]
NOT_TEAMS = {"Free Agent", "Not in export"}
SETTINGS = {"cap": 400, "roster": 40, "hitterRepl": 4.6, "spRepl": 22.2, "rpRepl": 352,
            "spStarts": 260, "games": 162, "bandMin": 4, "bandPct": 0.15, "loanStep": 5, "loanMax": 20}


def _r(x, n=2):
    return None if pd.isna(x) else round(float(x), n)


def build_data(raw_dir, out_path) -> dict:
    raw_dir = Path(raw_dir)
    values = load_values(raw_dir / "player_values_latest.csv")
    universe = load_universe(raw_dir)
    proj = load_projections(raw_dir, values, universe)
    players = build_players(values, proj, universe)
    curve = fit_age_curve(raw_dir)
    p2d = fit_pts_to_dollars(players)
    st = proj[proj.system == "steamer"].set_index(["ottoneu_id", "kind"])
    ceil = []
    for _, r in players.iterrows():
        key = (r.id, "H" if r.role == "H" else "P")
        p = st.loc[key] if key in st.index else None
        ceil.append(ceiling_value(r, p2d, None if p is None else p.p50, None if p is None else p.p80))
    players["ceiling"] = ceil
    teams = sorted(t for t in players.team.dropna().unique() if t not in NOT_TEAMS)
    rost = players[players.team.isin(teams) & players.salary.notna()].copy()
    arb = estimate_arb(rost, curve)
    kv = [keeper_value(r, curve, arb) for _, r in rost.iterrows()]
    rost["keeper"] = [k["keeper"] for k in kv]
    rost["path"] = [[{"value": _r(x["value"]), "salary": _r(x["salary"])} for x in k["path"]] for k in kv]
    taste = fit_taste(load_buys(raw_dir, players), teams=teams)
    version = str(pd.read_csv(raw_dir / "player_values_latest.csv", nrows=1).version.iloc[0])
    data = {
        "version": version, "built": dt.date.today().isoformat(), "settings": SETTINGS,
        "players": [{
            "id": int(r.id), "name": r["name"], "team": r.team, "salary": _r(r.salary, 1),
            "pos": r.positions, "role": r.role, "age": _r(r.age, 1), "trust": _r(r.trust),
            "keeper": _r(r.keeper), "ceiling": _r(r.ceiling), "ptsG": _r(r.pts_per_g, 3), "g": _r(r.g, 1),
            "ptsGS": _r(r.pts_per_gs, 3), "gs": _r(r.gs, 1), "pts": _r(r.pts, 1),
            "projLight": not bool(r.has_mlb), "path": r.path,
        } for _, r in rost.iterrows()],
        "teams": {t: {"taste": taste[t]} for t in teams},
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(data, ensure_ascii=False))
    return data


if __name__ == "__main__":
    d = build_data(ROOT / "data" / "raw", ROOT / "web" / "data.json")
    print(len(d["players"]), "players,", len(d["teams"]), "teams")
