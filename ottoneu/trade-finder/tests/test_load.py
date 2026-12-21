import numpy as np
from tests.conftest import RAW
from prep.load import load_values

def test_ohtani_dropped(players):
    assert not (players.name == "Shohei Ohtani").any()

def test_ids_unique(players):
    assert players.id.is_unique

def test_projection_files_identified(projections):
    v = load_values(RAW / "player_values_latest.csv")
    for sysname, col in [("steamer", "steamer27_pts"), ("oopsy", "oopsy27_pts"), ("dc", "dc27_pts")]:
        sub = v[v[col].notna()].sample(20, random_state=1)
        p = projections[projections.system == sysname].groupby("ottoneu_id").pts.sum()
        diffs = [abs(p.get(i, np.nan) - x) for i, x in zip(sub.ottoneu_id, sub[col])]
        assert np.nanmax(diffs) <= 1.0 and not np.isnan(diffs).any(), (sysname, diffs)

def test_rates(players, projections):
    w = players[players.name == "Bobby Witt Jr."].iloc[0]
    pr = projections[(projections.ottoneu_id == w.id) & (projections.kind == "H")]
    assert abs(w.pts_per_g - (pr.pts / pr.g).mean()) < 0.01

def test_no_projection_player(players):
    nop = players[(players.pts == 0)]
    assert len(nop) > 0
    r = nop.iloc[0]
    assert r.has_mlb == False and r.role in ("H", "SP", "RP")
