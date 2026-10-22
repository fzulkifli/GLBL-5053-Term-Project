"""Stage 4: household economics. Deterministic; every figure comes from config/assumptions.yaml.

For one persona it builds one row per option: each BTO project row of the persona's flat type, plus a
"Buy resale now" row. Price is a resale-equivalent benchmark (never a predicted BTO price; HDB has not published
one). Grants, loan, upfront cash and the monthly-repayment check follow from it. No scoring here (stage 5).

Simplifications (see assumptions.yaml): the grant replaces borrowing, i.e. loan = max(0, LTV*price - grant); the
minimum upfront payment is (1 - LTV)*price from savings; the loan tenure is the 25-year cap.
"""
import csv
from pathlib import Path

import pandas as pd
import yaml

from src.benchmark import benchmark
from src.comparables import load_resales

ROOT = Path(__file__).resolve().parent.parent
PROJECTS_PATH = ROOT / "agent_generated" / "bto_projects.csv"


def load_yaml(name: str) -> dict:
    with open(ROOT / "config" / name) as f:
        return yaml.safe_load(f)


def load_projects(path: Path = PROJECTS_PATH) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def ehg_amount(income: float, a: dict) -> int:
    """EHG for a first-timer family: 0 above the income ceiling, else the band the income falls in."""
    g = a["ehg_enhanced_cpf_housing_grant"]["family_first_timer"]
    if income > g["income_ceiling_monthly"]:
        return 0
    return next(amt for upper, amt in sorted(g["bands_upper_bound_to_amount"].items()) if income <= upper)


def cpf_housing_grant_resale(income: float, flat_type: str, a: dict) -> int:
    """CPF Housing Grant for a first-timer family buying resale (not available for BTO)."""
    if income > a["income_ceilings_monthly_household"]["family_resale_with_cpf_housing_grant"]["value"]:
        return 0
    g = a["cpf_housing_grant_resale"]["family"]
    return g["up_to_2_to_4_room"] if flat_type in ("2 ROOM", "3 ROOM", "4 ROOM") else g["up_to_5_room_or_bigger"]


def monthly_payment(principal: float, annual_rate: float, years: int) -> float:
    r, n = annual_rate / 12, years * 12
    return principal / n if r == 0 else principal * r / (1 - (1 + r) ** -n)


def add_months(ym: str, months: int) -> str:
    p = pd.Period(ym, "M") + months
    return str(p)


def evaluate_option(persona: dict, label: str, kind: str, price: float | None, a: dict,
                    wait_months: int, **extra) -> dict:
    """One option's economics. kind is "bto" or "resale". price None means no benchmark was available."""
    row = {"option": label, "kind": kind, "price": price, "wait_months": wait_months, **extra}
    income, flat_type = persona["income_monthly"], persona["flat_type"]
    ehg = ehg_amount(income, a)
    cpf = cpf_housing_grant_resale(income, flat_type, a) if kind == "resale" else 0
    row.update(ehg=ehg, cpf_housing_grant=cpf, total_grants=ehg + cpf)
    limit = persona["wait_limit_months"]
    row["wait_ok"] = limit is None or wait_months <= limit
    if price is None:
        return row
    ltv = a["hdb_housing_loan"]["ltv_max"]["value"]
    loan = max(0.0, ltv * price - row["total_grants"])
    upfront = (1 - ltv) * price
    pay = monthly_payment(loan, a["hdb_housing_loan"]["interest_rate_pa"]["value"],
                          a["loan_model"]["assumed_tenure_years"]["value"])
    msr = a["hdb_housing_loan"]["msr_max_share_of_gross_income"]["value"]
    row.update(effective_cost=price - row["total_grants"], loan=loan, upfront_required=upfront,
               monthly_payment=pay, msr_share=pay / income,
               upfront_ok=persona["savings"] >= upfront, msr_ok=pay <= msr * income)
    row["affordable"] = row["upfront_ok"] and row["msr_ok"]
    return row


def evaluate_persona(persona: dict, resales: pd.DataFrame | None = None, a: dict | None = None,
                     projects: list[dict] | None = None, cfg: dict | None = None) -> list[dict]:
    a = a or load_yaml("assumptions.yaml")
    resales = load_resales() if resales is None else resales
    projects = load_projects() if projects is None else projects
    default_wait = a["bto_waiting_time"]["months_launch_to_key_collection"]["value"]
    rows, area_by_type = [], {}
    for p in projects:
        area = float(p["floor_area_sqm_assumed"])
        area_by_type.setdefault(p["flat_type"], area)
        if p["flat_type"] != persona["flat_type"]:
            continue
        streets = [s for s in p["nearby_streets"].split(";") if s]
        pair = benchmark(resales, p["town"], p["flat_type"], area, cfg, streets=streets or None)
        b = pair.lease_matched
        est = p["est_completion"] or add_months(p["launch"], default_wait)
        wait = (pd.Period(est, "M") - pd.Period(p["launch"], "M")).n
        rows.append(evaluate_option(persona, f"BTO {p['project_id']} {p['town'].title()} {p['flat_type']}", "bto",
                                    b.median, a, wait, town=p["town"], est_completion=est,
                                    bench_n=b.n, bench_step=b.step, bench_confidence=b.confidence,
                                    bench_basis="lease-matched"))
    area = area_by_type.get(persona["flat_type"])
    b = benchmark(resales, persona["preferred_town"], persona["flat_type"], area, cfg).all_leases
    rows.append(evaluate_option(persona, f"Buy resale now ({persona['preferred_town'].title()} {persona['flat_type']})",
                                "resale", b.median, a, a["resale_wait_months"]["value"],
                                town=persona["preferred_town"], bench_n=b.n, bench_step=b.step,
                                bench_confidence=b.confidence, bench_basis="all-leases"))
    return rows


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for per in load_yaml("personas.yaml")["personas"]:
        print(f"\n{per['id']} {per['name']}")
        df = pd.DataFrame(evaluate_persona(per))
        print(df[["option", "price", "total_grants", "effective_cost", "upfront_required", "monthly_payment",
                  "msr_share", "wait_months", "wait_ok", "affordable", "bench_n", "bench_step"]].round(3).to_string(index=False))
