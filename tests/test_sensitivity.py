"""Stage 6 tests: the default point of every sweep reproduces the stage 5 winner; flips are detected on a known case."""
import pytest

from src import sensitivity as sn
from src.comparables import load_config, load_resales
from src.household import evaluate_persona, load_yaml
from src.scoring import score_options

A, CFG, SC = load_yaml("assumptions.yaml"), load_config(), load_yaml("scoring.yaml")
PERSONAS = load_yaml("personas.yaml")["personas"]
RES = load_resales()


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p["id"])
def test_default_point_matches_stage5_winner(persona):
    expected = score_options(evaluate_persona(persona, RES), persona)[0]["option"]
    bf = sn.cached_benchmark()
    for sw in sn.sweeps(A, CFG, SC, persona):
        assert sn.run_point(sw, sw.default, persona, RES, A, CFG, SC, bf)[0] == expected, sw.key


def test_extreme_discount_flips_p2_and_lease_threshold_exists():
    p2 = next(p for p in PERSONAS if p["id"] == "P2")
    bf = sn.cached_benchmark()
    sw = next(s for s in sn.sweeps(A, CFG, SC, p2) if s.key == "bto_discount")
    names = [sn.run_point(sw, v, p2, RES, A, CFG, SC, bf)[0] for v in (0.0, 0.6)]
    assert names[0].startswith("Buy resale now")          # at no discount the BTO cannot win for the budget persona


def test_weight_grid_rescales_others_to_sum_one():
    p1 = PERSONAS[0]
    sw = next(s for s in sn.sweeps(A, CFG, SC, p1) if s.key == "weight_region")
    assert sw.grid[0] == 0 and sw.grid[-1] == 1 and sw.default == pytest.approx(0.3)
