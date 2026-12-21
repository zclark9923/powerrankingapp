import json
from tests.conftest import RAW
from prep.build import build_data

KEYS = {"id","name","team","salary","pos","role","age","trust","keeper","ceiling","ptsG","g","ptsGS","gs","pts","projLight","path"}

def test_data_json_shape(tmp_path):
    out = tmp_path / "data.json"
    build_data(RAW, out)
    d = json.loads(out.read_text())
    assert len(d["teams"]) == 12
    for team in d["teams"]:
        assert sum(p["team"] == team for p in d["players"]) >= 20
    assert all(KEYS <= set(p) for p in d["players"])
    assert d["settings"]["cap"] == 400 and d["settings"]["spStarts"] == 260
