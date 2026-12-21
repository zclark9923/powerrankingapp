import pytest
from pathlib import Path
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

@pytest.fixture(scope="session")
def players():
    from prep.load import load_values, load_projections, load_universe, build_players
    return build_players(load_values(RAW / "player_values_latest.csv"), load_projections(RAW), load_universe(RAW))

@pytest.fixture(scope="session")
def projections():
    from prep.load import load_projections
    return load_projections(RAW)
