"""Stage 4 tests: grants and loan arithmetic checked by hand against config/assumptions.yaml."""
import pytest

from src import household as h

A = h.load_yaml("assumptions.yaml")
P1 = dict(income_monthly=6000, savings=80000, flat_type="4 ROOM", wait_limit_months=None)
P2 = dict(income_monthly=12000, savings=250000, flat_type="4 ROOM", wait_limit_months=36)


def test_ehg_bands_and_cap():
    assert h.ehg_amount(6000, A) == 50000       # band edge is inclusive
    assert h.ehg_amount(6001, A) == 40000
    assert h.ehg_amount(1000, A) == 120000
    assert h.ehg_amount(9000, A) == 5000
    assert h.ehg_amount(9001, A) == 0           # above the EHG ceiling


def test_cpf_grant_resale_by_size_and_ceiling():
    assert h.cpf_housing_grant_resale(6000, "4 ROOM", A) == 80000
    assert h.cpf_housing_grant_resale(6000, "5 ROOM", A) == 50000
    assert h.cpf_housing_grant_resale(16001, "4 ROOM", A) == 0


def test_monthly_payment_known_value():
    assert h.monthly_payment(300000, 0.026, 25) == pytest.approx(1361.0, abs=0.5)
    assert h.monthly_payment(12000, 0, 1) == 1000


def test_bto_row_arithmetic():
    r = h.evaluate_option(P1, "x", "bto", 400000, A, 48)
    assert r["total_grants"] == 50000 and r["effective_cost"] == 350000
    assert r["loan"] == pytest.approx(300000)                  # 75% LTV binds: 400k - 50k grants = 350k > 300k
    assert r["upfront_required"] == pytest.approx(50000) and r["upfront_ok"]   # 400k - 50k - 300k; savings 80k cover it
    assert r["wait_ok"]
    big = h.evaluate_option(P1, "x", "bto", 120000, A, 48)     # grants exceed the 25% down payment: loan shrinks
    assert big["loan"] == pytest.approx(70000) and big["upfront_required"] == pytest.approx(0)


def test_loan_capped_by_msr_and_cash_covers_rest():
    r = h.evaluate_option(P1, "x", "bto", 800000, A, 0)       # 30% of 6000 = 1800/month
    assert r["loan"] == pytest.approx(h.max_loan(1800, 0.026, 25)) and r["loan_limited_by_msr"]
    assert r["monthly_payment"] == pytest.approx(1800)
    assert r["upfront_required"] == pytest.approx(800000 - 50000 - r["loan"]) and not r["upfront_ok"]


def test_breakeven_discount():
    d = h.breakeven_discount(P1, 565000, A)
    assert h.evaluate_option(P1, "", "bto", 565000 * (1 - d), A, 0)["affordable"]
    assert d == 0 or not h.evaluate_option(P1, "", "bto", 565000 * (1 - d + 0.01), A, 0)["affordable"]


def test_resale_gets_cpf_grant_and_wait_limit_applies():
    r = h.evaluate_option(P2, "y", "resale", 500000, A, 0)
    assert r["total_grants"] == 80000 and r["ehg"] == 0
    assert not h.evaluate_option(P2, "z", "bto", 500000, A, 48)["wait_ok"]
    assert h.evaluate_option(P2, "z", "resale", None, A, 0).get("loan") is None   # no benchmark: no invented numbers


def test_bto_price_band_uses_calibrated_discount_band():
    """AI-generated 2026-11-14: the band is benchmark x (1 - band_hi) to benchmark x (1 - band_lo); resale rows have none."""
    a = h.load_yaml("assumptions.yaml")
    lo, hi = a["bto_price_discount"]["band"]
    p1 = next(p for p in h.load_yaml("personas.yaml")["personas"] if p["id"] == "P1")
    for r in h.evaluate_persona(p1, a=a):
        if r["kind"] == "bto" and r["price"] is not None:
            assert r["price_band"] == pytest.approx((r["benchmark_price"] * (1 - hi), r["benchmark_price"] * (1 - lo)))
            assert r["price_band"][0] <= r["price"] <= r["price_band"][1]
        elif r["kind"] == "resale":
            assert "price_band" not in r


def test_income_above_ceiling_fails_eligibility():
    """AI-generated 2026-11-14 (follow-up step 5): $16,000 ceiling for new flats and for the HDB loan."""
    rich = {**P1, "income_monthly": 17000, "savings": 500000}
    bto = h.evaluate_option(rich, "x", "bto", 400000, A, 42)
    res = h.evaluate_option(rich, "y", "resale", 600000, A, 0)
    assert not bto["eligible_ok"] and "new flat" in bto["eligibility_note"]
    assert not res["eligible_ok"] and "bank loan" in res["eligibility_note"]
    assert h.evaluate_option({**P1, "income_monthly": 16000}, "z", "bto", 400000, A, 42)["eligible_ok"]


def test_ehg_above_95_percent_of_price_needs_5_percent_from_savings():
    poor = {**P1, "income_monthly": 1500, "savings": 20000}      # EHG $120,000
    r = h.evaluate_option(poor, "x", "bto", 120000, A, 42)       # EHG = 100% of price
    assert r["grant_capped"] and r["loan"] == 0 and r["upfront_required"] == pytest.approx(6000)
    r2 = h.evaluate_option(poor, "y", "bto", 200000, A, 42)      # EHG = 60%: normal rule
    assert not r2["grant_capped"] and r2["upfront_required"] >= 0
    r3 = h.evaluate_option(poor, "z", "resale", 100000, A, 0)    # resale: no clamp, never negative
    assert not r3["grant_capped"] and r3["upfront_required"] == 0


def test_cpf_lease_warning_flags_short_leases_only():
    """AI-generated 2026-11-14: warn when remaining lease < 95 - youngest buyer's age; never changes the economics."""
    young = {**P1, "youngest_buyer_age": 30}
    short = h.evaluate_option(young, "x", "resale", 500000, A, 0, remaining_lease_years=59)
    ok = h.evaluate_option(young, "y", "resale", 500000, A, 0, remaining_lease_years=66)
    no_age = h.evaluate_option(P1, "z", "resale", 500000, A, 0, remaining_lease_years=59)
    assert short["cpf_lease_warning"] and not ok["cpf_lease_warning"] and not no_age["cpf_lease_warning"]
    assert short["upfront_required"] == no_age["upfront_required"]       # flag only


def test_closest_price_elsewhere_option():
    """AI-generated 2026-11-14 (user request): a fifth option, resale in another town priced closest to the cheapest BTO."""
    p2 = next(p for p in h.load_yaml("personas.yaml")["personas"] if p["id"] == "P2")
    rows = h.evaluate_persona(p2)
    alt = [r for r in rows if r.get("similar_to_price") is not None]
    assert len(alt) == 1 and len(rows) == 5
    alt = alt[0]
    assert alt["town"] != p2["preferred_town"] and alt["bench_confidence"] in ("high", "medium")
    assert alt["similar_to_price"] == min(r["price"] for r in rows if r["kind"] == "bto")


def test_proximity_housing_grant_resale_only():
    """AI-generated 2026-11-14: PHG $30,000 living with parents, $20,000 within 4 km; resale only; self-declared."""
    for prox, amt in ((None, 0), ("near", 20000), ("with", 30000)):
        p = {**P1, "parents_proximity": prox}
        res = h.evaluate_option(p, "r", "resale", 600000, A, 0)
        bto = h.evaluate_option(p, "b", "bto", 400000, A, 42)
        assert res["proximity_grant"] == amt and res["total_grants"] == 50000 + 80000 + amt
        assert bto["proximity_grant"] == 0


def test_proximity_grant_not_applied_to_other_town_option():
    p2 = {**next(p for p in h.load_yaml("personas.yaml")["personas"] if p["id"] == "P2"), "parents_proximity": "with"}
    rows = h.evaluate_persona(p2)
    assert all(r["proximity_grant"] == (30000 if r["town"] == "BEDOK" else 0) for r in rows if r["kind"] == "resale")
