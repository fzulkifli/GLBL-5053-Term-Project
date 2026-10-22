"""Stage 5 tests: scores are bounded, monotone in each input, weights normalise, must-haves rank first."""
import pytest

from src import household as h
from src import scoring as s

A = h.load_yaml("assumptions.yaml")
SC = h.load_yaml("scoring.yaml")
P = dict(income_monthly=6000, savings=80000, flat_type="4 ROOM", wait_limit_months=36, preferred_town="BEDOK")


def row(price=400000, wait=12, town="BEDOK", persona=P):
    return h.evaluate_option(persona, "o", "bto", price, A, wait, town=town)


def test_default_weights_sum_to_one_after_normalising():
    assert sum(s.normalised(SC["weights"]).values()) == pytest.approx(1)
    assert s.normalised({"a": 2, "b": 2}) == {"a": 0.5, "b": 0.5}
    with pytest.raises(ValueError):
        s.normalised({"a": 0})


def test_affordability_monotone_in_price_and_zero_when_unaffordable():
    cheap, mid = s.affordability_score(row(300000), P, A), s.affordability_score(row(380000), P, A)
    assert 0 < mid < cheap <= 1
    assert s.affordability_score(row(900000), P, A) == 0


def test_waiting_monotone_and_bounded():
    assert s.waiting_score({"wait_months": 0}, SC) == 1
    assert s.waiting_score({"wait_months": 30}, SC) == pytest.approx(0.5)
    assert s.waiting_score({"wait_months": 90}, SC) == 0


def test_region_levels():
    cc = {"neighbours": {"BEDOK": ["TAMPINES"], "YISHUN": ["SEMBAWANG"]}}
    f = lambda t: s.region_score({"town": t}, P, SC, cc)
    assert (f("BEDOK"), f("TAMPINES"), f("YISHUN")) == (1.0, 0.5, 0.0)
    assert s.region_score({"town": "BEDOK"}, {**P, "preferred_town": "TAMPINES"}, SC, cc) == 0.5   # symmetric


def test_musts_rank_before_score():
    good = row(300000, wait=12)                      # meets musts
    late = row(300000, wait=48)                      # exceeds the 36-month limit, otherwise scores well on region
    ranked = s.score_options([late, good], P, {"affordability": 0, "waiting": 0, "region": 1})
    assert [r["meets_musts"] for r in ranked] == [True, False] and ranked[0]["rank"] == 1


def test_parse_weights_overrides_subset():
    d = {"affordability": 0.4, "waiting": 0.3, "region": 0.3}
    assert s.parse_weights([], d) == d
    assert s.parse_weights(["--region", "1", "--waiting", "0"], d) == {"affordability": 0.4, "waiting": 0.0, "region": 1.0}


def test_score_changes_with_weights():
    rows = [row(300000, wait=12, town="BEDOK"), row(300000, wait=12, town="SEMBAWANG")]
    by_region = s.score_options(rows, P, {"affordability": 0, "waiting": 0, "region": 1})
    assert by_region[0]["town"] == "BEDOK" and by_region[0]["score"] == 1 and by_region[1]["score"] == 0
