import pandas as pd
from tests.conftest import RAW
from prep.keeper import fit_age_curve, keeper_value, fit_pts_to_dollars, ceiling_value

flat = lambda age, kind: 1.0

def row(**kw):
    base = dict(trust=20.0, salary=5.0, age=27.0, role="H", has_mlb=True, team="T", pts=600.0, p50=None, p80=None)
    base.update(kw); return pd.Series(base)

def test_y0_equals_surplus(players):
    curve = fit_age_curve(RAW)
    r = players[players.salary.notna()].iloc[0]
    k = keeper_value(r, curve)
    assert abs(k["y0_surplus"] - (r.trust - r.salary)) < 1e-9

def test_cut_when_underwater():
    k = keeper_value(row(trust=10.0, salary=30.0, age=34.0), flat)
    assert k["keeper"] == k["y0_surplus"] == -20.0

def test_young_cheap_beats_old(players):
    curve = fit_age_curve(RAW)
    young = keeper_value(row(trust=8.0, salary=3.0, age=23.0), curve)
    old = keeper_value(row(trust=35.0, salary=30.0, age=33.0), curve)
    assert young["y0_surplus"] == old["y0_surplus"] == 5.0
    assert young["keeper"] > old["keeper"]

def test_discount():
    k = keeper_value(row(), flat, arb={})
    assert abs(k["keeper"] - (15 + 0.85 * 13 + 0.85**2 * 11)) < 0.01

def test_ceiling_ge_trust(players, projections):
    f = fit_pts_to_dollars(players)
    st = projections[projections.system == "steamer"].set_index(["ottoneu_id", "kind"])
    for _, r in players[players.has_mlb].head(200).iterrows():
        kind = "H" if r.role == "H" else "P"
        p = st.loc[(r.id, kind)] if (r.id, kind) in st.index else None
        c = ceiling_value(r, f, None if p is None else p.p50, None if p is None else p.p80)
        assert c >= r.trust - 1e-9

def test_age_curve_shape():
    c = fit_age_curve(RAW)
    assert c(27, "H") == 1.0
    assert c(23, "H") < 1.0 and c(33, "H") < 1.0 and c(33, "H") < c(29, "H")

def test_ceiling_is_upside_over_own_baseline():
    f = lambda pts, role: pts / 20.0
    r = row(trust=13.4, pts=772.0, role="H")
    # the ceiling adds only the dollar gain from the 80th-percentile season over the median one
    c = ceiling_value(r, f, 0.330, 0.346)
    assert abs(c - (13.4 + (772 * (0.346 / 0.330) ** 2 - 772) / 20.0)) < 1e-6

def test_curve_keeps_rising_past_top_projection(players):
    f = fit_pts_to_dollars(players)
    for role in ("H", "SP"):
        top = players[players.role == role].pts.max()
        assert f(top * 1.15, role) > f(top, role) + 1.0
