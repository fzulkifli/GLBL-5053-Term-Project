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
    assert h.monthly_payment(300000, 0.026, 25) == pytest.approx(1363.4, abs=0.5)
    assert h.monthly_payment(12000, 0, 1) == 1000


def test_bto_row_arithmetic():
    r = h.evaluate_option(P1, "x", "bto", 400000, A, 48)
    assert r["total_grants"] == 50000 and r["effective_cost"] == 350000
    assert r["loan"] == pytest.approx(0.75 * 400000 - 50000)
    assert r["upfront_required"] == pytest.approx(100000) and not r["upfront_ok"]   # savings 80k < 100k
    assert r["wait_ok"]


def test_resale_gets_cpf_grant_and_wait_limit_applies():
    r = h.evaluate_option(P2, "y", "resale", 500000, A, 0)
    assert r["total_grants"] == 80000 and r["ehg"] == 0
    assert not h.evaluate_option(P2, "z", "bto", 500000, A, 48)["wait_ok"]
    assert h.evaluate_option(P2, "z", "resale", None, A, 0).get("loan") is None   # no benchmark: no invented numbers
