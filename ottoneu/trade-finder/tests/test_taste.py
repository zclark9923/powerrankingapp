import pandas as pd
from prep.taste import fit_taste, FEATURES

def test_taste_shrunk():
    buys = pd.DataFrame({"team": ["A"] * 5 + ["B"] * 200, "y": [1.0] * 5 + [0.0] * 200,
                         **{f: [1.0, 0, 1, 0, 1] + [0.0, 1.0] * 100 for f in FEATURES}})
    t = fit_taste(buys)
    raw = fit_taste(buys, shrink=0)
    for f in FEATURES:
        assert abs(t["A"][f]) <= abs(raw["A"][f]) * 5 / 35 + 1e-9
    assert t["A"]["n"] == 5

def test_taste_zero_without_data():
    buys = pd.DataFrame({"team": ["B"] * 50, "y": [0.1] * 50, **{f: [0.0, 1.0] * 25 for f in FEATURES}})
    t = fit_taste(buys, teams=["A", "B"])
    assert all(t["A"][f] == 0 for f in FEATURES) and t["A"]["n"] == 0
