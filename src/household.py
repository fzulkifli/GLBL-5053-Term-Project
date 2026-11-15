"""Stage 4: household economics. Deterministic; every figure comes from config/assumptions.yaml.

For one persona it builds one row per option: each BTO project row of the persona's flat type, plus a
"Buy resale now" row. Price is a resale-equivalent benchmark (never a predicted BTO price; HDB has not published
one). Grants, loan, upfront cash and the monthly-repayment check follow from it. No scoring here (stage 5).

BTO price = resale-equivalent benchmark x (1 - bto_price_discount). The discount is calibrated on seven past
launches (config `band` gives the price band) but remains an assumption for a project HDB has not priced; `breakeven_discount` shows how large it must be for an option to become affordable.

Simplifications (see assumptions.yaml): grants count toward the down payment, so loan = min(LTV*price, price - grants)
and the loan is also capped at what the monthly-repayment limit (MSR) allows; savings must cover the rest
(price - grants - loan). An option is affordable when savings cover that cash need. Loan tenure is the 25-year cap.
"""
import csv
from pathlib import Path

import pandas as pd
import yaml

from src.benchmark import benchmark
from src.comparables import load_resales

ROOT = Path(__file__).resolve().parent.parent
PROJECTS_PATH = ROOT / "agent_generated" / "curated_data" / "bto_projects.csv"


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


def proximity_grant_resale(proximity: str | None, a: dict) -> int:
    """Proximity Housing Grant for a family buying resale: "with" parents/child $30,000, "near" (within 4 km) $20,000.
    Self-declared by the household (the tool has no geocoding). No income ceiling. Not available for BTO."""
    g = a["proximity_housing_grant_resale"]
    return {"with": g["family_live_with"], "near": g["family_live_near"]}.get(proximity, 0)


def monthly_payment(principal: float, annual_rate: float, years: int) -> float:
    r, n = annual_rate / 12, years * 12
    return principal / n if r == 0 else principal * r / (1 - (1 + r) ** -n)


def max_loan(monthly_budget: float, annual_rate: float, years: int) -> float:
    """Largest principal whose monthly payment fits `monthly_budget` (inverse of monthly_payment)."""
    r, n = annual_rate / 12, years * 12
    return monthly_budget * n if r == 0 else monthly_budget * (1 - (1 + r) ** -n) / r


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
    phg = proximity_grant_resale(persona.get("parents_proximity"), a) if kind == "resale" else 0
    row.update(ehg=ehg, cpf_housing_grant=cpf, proximity_grant=phg, total_grants=ehg + cpf + phg)
    ceilings = a["income_ceilings_monthly_household"]
    if kind == "bto" and income > ceilings["family_new_flat"]["value"]:
        row.update(eligible_ok=False, eligibility_note=f"not eligible for a new flat at this income "
                                                        f"(ceiling ${ceilings['family_new_flat']['value']:,.0f}/month)")
    elif kind == "resale" and income > ceilings["family_hdb_housing_loan"]["value"]:
        row.update(eligible_ok=False, eligibility_note=f"income above the HDB loan ceiling "
                                                        f"(${ceilings['family_hdb_housing_loan']['value']:,.0f}/month): bank loan needed, not modelled")
    else:
        row.update(eligible_ok=True, eligibility_note="")
    limit = persona["wait_limit_months"]
    row["wait_ok"] = limit is None or wait_months <= limit
    min_lease, lease = persona.get("min_remaining_lease_years"), extra.get("remaining_lease_years")
    row["lease_ok"] = min_lease is None or (lease is not None and lease >= min_lease)
    age, cover = persona.get("youngest_buyer_age"), a["cpf_lease_coverage"]["cover_to_age"]
    row["cpf_lease_warning"] = bool(age is not None and lease is not None and lease < cover - age)
    if price is None:
        return row
    ltv = a["hdb_housing_loan"]["ltv_max"]["value"]
    rate = a["hdb_housing_loan"]["interest_rate_pa"]["value"]
    years = a["loan_model"]["assumed_tenure_years"]["value"]
    msr = a["hdb_housing_loan"]["msr_max_share_of_gross_income"]["value"]
    loan_cap_msr = max_loan(msr * income, rate, years)
    own = a["min_own_payment_when_ehg_high"]
    row["grant_capped"] = kind == "bto" and ehg > own["ehg_threshold_share"] * price
    if row["grant_capped"]:       # HDB: pay 5% of the price from CPF/cash when EHG exceeds 95% of it
        loan, upfront = 0.0, own["share_of_price"] * price
    else:
        loan = min(ltv * price, max(0.0, price - row["total_grants"]), loan_cap_msr)
        upfront = max(0.0, price - row["total_grants"] - loan)      # cash/CPF savings needed after grants and loan
    pay = monthly_payment(loan, rate, years)
    row.update(effective_cost=max(price - row["total_grants"], upfront), loan=loan, upfront_required=upfront,
               monthly_payment=pay, msr_share=pay / income, loan_limited_by_msr=loan >= loan_cap_msr - 1e-6,
               upfront_ok=persona["savings"] >= upfront)
    row["affordable"] = row["upfront_ok"]
    return row


PLAIN_NAMES = [("lease > 80 yrs", "80+ years of lease left"), ("older / all leases", "including older flats")]


def plain_name(display_name: str) -> str:
    """Plain-English option name shown to users and the AI explainer (added 2026-11-14)."""
    for old, new in PLAIN_NAMES:
        display_name = display_name.replace(old, new)
    return display_name


def friendly_flat(flat_type: str) -> str:
    return flat_type.replace(" ROOM", "-room").title().replace("-Room", "-room")


def evaluate_persona(persona: dict, resales: pd.DataFrame | None = None, a: dict | None = None,
                     projects: list[dict] | None = None, cfg: dict | None = None,
                     bto_discount: float | None = None, bench_fn=benchmark) -> list[dict]:
    a = a or load_yaml("assumptions.yaml")
    disc = a["bto_price_discount"]["value"] if bto_discount is None else bto_discount
    resales = load_resales() if resales is None else resales
    projects = load_projects() if projects is None else projects
    default_wait = a["bto_waiting_time"]["months_launch_to_key_collection"]["value"]
    rows, area_by_type = [], {}
    per_town = {}
    for p in projects:
        per_town.setdefault((p["town"], p["flat_type"]), set()).add(p["project_id"])
    for p in projects:
        area = float(p["floor_area_sqm_assumed"])
        area_by_type.setdefault(p["flat_type"], area)
        if p["flat_type"] != persona["flat_type"]:
            continue
        streets = [s for s in p["nearby_streets"].split(";") if s]
        pair = bench_fn(resales, p["town"], p["flat_type"], area, cfg, streets=streets or None)
        b = pair.lease_matched
        est = p["est_completion"] or add_months(p["launch"], default_wait)
        wait = (pd.Period(est, "M") - pd.Period(p["launch"], "M")).n
        price = None if b.median is None else b.median * (1 - disc)
        band = a["bto_price_discount"].get("band")
        rows.append(evaluate_option(persona, f"BTO {p['project_id']} {p['town'].title()} {p['flat_type']}", "bto",
                                    price, a, wait, town=p["town"], est_completion=est, benchmark_price=b.median,
                                    bto_discount=disc, display_name=(
                                        f"{p['town'].title()} BTO ({friendly_flat(p['flat_type'])})"
                                        + (f" [{p['project_id']}]" if len(per_town[(p['town'], p['flat_type'])]) > 1 else "")),
                                    remaining_lease_years=a["bto_lease_years"]["value"],
                                    bench_n=b.n, bench_step=b.step, bench_confidence=b.confidence,
                                    bench_basis="lease-matched", classification=p.get("classification", ""),
                                    hdb_project_name=p.get("hdb_project_name", "")))
        rows[-1]["price_band"] = None if price is None or not band else (b.median * (1 - band[1]), b.median * (1 - band[0]))
    area = area_by_type.get(persona["flat_type"])
    pair = bench_fn(resales, persona["preferred_town"], persona["flat_type"], area, cfg)
    min_years = pair.lease_matched.min_remaining_lease_years
    for b, basis, tag in ((pair.lease_matched, "lease-matched", f"lease > {min_years:g} yrs"),
                          (pair.all_leases, "all-leases", "older / all leases")):
        rows.append(evaluate_option(persona, f"Buy resale now, {tag} ({persona['preferred_town'].title()} {persona['flat_type']})",
                                    "resale", b.median, a, a["resale_wait_months"]["value"],
                                    town=persona["preferred_town"], bench_n=b.n, bench_step=b.step,
                                    bench_confidence=b.confidence, bench_basis=basis,
                                    display_name=f"{persona['preferred_town'].title()} resale now, {tag} ({friendly_flat(persona['flat_type'])})",
                                    remaining_lease_years=b.median_remaining_lease_years))
    alt = similar_price_elsewhere(persona, resales, a, cfg, area, rows, bench_fn)
    if alt is not None:
        rows.append(alt)
    return rows


def similar_price_elsewhere(persona, resales, a, cfg, area, rows, bench_fn=benchmark) -> dict | None:
    """Fifth option (user request 2026-11-14): buy resale now in ANOTHER town at a price similar to the BTO.

    Reference price = the lowest estimated BTO price for the persona's flat type. Candidates: every other town with a
    lease-matched (80+ years left) benchmark of high or medium confidence; the town whose median is closest to the
    reference wins (ties: alphabetical). Lease-matched so the flat is closer to a new BTO than an old resale flat."""
    bto_prices = [r["price"] for r in rows if r["kind"] == "bto" and r["price"] is not None]
    if not bto_prices:
        return None
    ref = min(bto_prices)
    best = None
    for town in sorted(set(resales["town"].unique()) - {persona["preferred_town"]}):
        b = bench_fn(resales, town, persona["flat_type"], area, cfg).lease_matched
        if b.median is None or b.confidence not in ("high", "medium"):
            continue
        if best is None or abs(b.median - ref) < abs(best[1].median - ref):
            best = (town, b)
    if best is None:
        return None
    town, b = best
    # the "live with / near parents" answer refers to the preferred town, so no Proximity Housing Grant here
    row = evaluate_option({**persona, "parents_proximity": None}, f"Buy resale now, closest price elsewhere ({town.title()} {persona['flat_type']})",
                          "resale", b.median, a, a["resale_wait_months"]["value"], town=town, bench_n=b.n,
                          bench_step=b.step, bench_confidence=b.confidence, bench_basis="lease-matched",
                          display_name=f"{town.title()} resale now, closest price to the BTO ({friendly_flat(persona['flat_type'])})",
                          remaining_lease_years=b.median_remaining_lease_years)
    row["similar_to_price"] = ref
    return row


def breakeven_discount(persona: dict, benchmark_price: float, a: dict, wait_months: int = 0) -> float | None:
    """Smallest BTO discount (1% steps) vs the resale-equivalent price at which the option is affordable; None if never."""
    for pct in range(0, 100):
        if evaluate_option(persona, "", "bto", benchmark_price * (1 - pct / 100), a, wait_months)["affordable"]:
            return pct / 100
    return None


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for per in load_yaml("personas.yaml")["personas"]:
        print(f"\n{per['id']} {per['name']}")
        df = pd.DataFrame(evaluate_persona(per))
        print(df[["option", "benchmark_price", "price", "total_grants", "effective_cost", "upfront_required", "monthly_payment",
                  "msr_share", "wait_months", "wait_ok", "lease_ok", "affordable", "bench_n", "bench_step"]].round(3).to_string(index=False))
        a = load_yaml("assumptions.yaml")
        for r in df[df.kind == "bto"].itertuples():
            print(f"  break-even discount, {r.option}: {breakeven_discount(per, r.benchmark_price, a)}")
