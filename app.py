"""Stage 7: Streamlit UI over the deterministic stages 3 to 6. No LLM yet (stage 8).

Run: .venv/bin/streamlit run app.py
"""
from copy import deepcopy

import pandas as pd
import streamlit as st

from src.benchmark import benchmark
from src.comparables import load_config as load_comparables_config, load_resales
from src.household import ROOT, evaluate_persona, load_yaml
from src.scoring import normalised, score_options

st.set_page_config(page_title="BTO Decision Support", layout="wide")


@st.cache_data
def load_all():
    return load_resales(), load_yaml("assumptions.yaml"), load_yaml("scoring.yaml"), load_yaml("personas.yaml")["personas"]


@st.cache_resource
def bench_cache() -> dict:
    return {}


def bench_fn(resales, town, flat_type, area, cfg, streets=None):
    cache = bench_cache()
    key = (town, flat_type, area, tuple(streets or ()), cfg["lease_matched_min_years"])
    if key not in cache:
        cache[key] = benchmark(resales, town, flat_type, area, cfg, streets=streets)
    return cache[key]


def money(x) -> str:
    return "n/a" if x is None or pd.isna(x) else f"${x:,.0f}"


def reasons(r: dict, persona: dict) -> list[str]:
    out = []
    if r.get("price") is None:
        return ["no benchmark available (too few comparables)"]
    if not r["affordable"]:
        out.append(f"cash needed {money(r['upfront_required'])} exceeds savings {money(persona['savings'])}")
    if not r["wait_ok"]:
        out.append(f"waits {r['wait_months']} months, over the {persona['wait_limit_months']}-month limit")
    if not r["lease_ok"]:
        out.append(f"remaining lease about {r['remaining_lease_years']:.0f} years, below the {persona['min_remaining_lease_years']:g}-year minimum")
    return out


resales, A0, SC, PERSONAS = load_all()
CFG = load_comparables_config()

st.title("BTO Decision Support")
st.caption("Compares upcoming BTO projects with buying resale now, for one household. Estimates for comparison only: "
           "for official eligibility, grants and loan, use your HDB Flat Eligibility (HFE) letter.")

with st.sidebar:
    st.header("Household")
    names = {p["id"]: f"{p['id']}: {p['name']}" for p in PERSONAS}
    chosen = st.selectbox("Persona", list(names), key="persona", format_func=names.get)
    base = next(p for p in PERSONAS if p["id"] == chosen)
    pid = base["id"]       # widget keys include the persona id so switching persona resets the defaults
    st.caption(base["household"] + ". " + base["tests"])
    towns = sorted(resales["town"].unique())
    persona = dict(base)
    persona["income_monthly"] = st.number_input("Gross household income / month ($)", 1000, 16000, int(base["income_monthly"]), 500, key=f"income_{pid}")
    persona["savings"] = st.number_input("Savings, cash + CPF OA ($)", 0, 1_000_000, int(base["savings"]), 5000, key=f"savings_{pid}")
    persona["preferred_town"] = st.selectbox("Preferred town", towns, towns.index(base["preferred_town"]), key=f"town_{pid}")
    lease = st.number_input("Minimum remaining lease (years, 0 = no minimum)", 0, 99, int(base["min_remaining_lease_years"] or 0), key=f"lease_{pid}")
    persona["min_remaining_lease_years"] = lease or None
    wait = st.number_input("Must move within (months, 0 = no limit)", 0, 120, int(base["wait_limit_months"] or 0), 6, key=f"wait_{pid}")
    persona["wait_limit_months"] = wait or None

    st.header("Criterion weights")
    st.caption("Normalised to sum to 1.")
    weights = {k: st.slider(k.capitalize(), 0.0, 1.0, float(v), 0.05, key=f"w_{k}") for k, v in SC["weights"].items()}

    st.header("Assumptions")
    disc = st.slider("BTO price discount vs resale-equivalent", 0.0, 0.6, float(A0["bto_price_discount"]["value"]), 0.01, format="%.2f", key="disc")
    build = st.number_input("BTO build time, launch to key collection (months)", 24, 72,
                            int(A0["bto_waiting_time"]["months_launch_to_key_collection"]["value"]), key="build")

if sum(weights.values()) <= 0:
    st.error("Set at least one criterion weight above zero.")
    st.stop()

A = deepcopy(A0)
A["bto_waiting_time"]["months_launch_to_key_collection"]["value"] = build
rows = evaluate_persona(persona, resales, A, cfg=CFG, bto_discount=disc, bench_fn=bench_fn)
ranked = score_options(rows, persona, weights, SC, A, CFG)
w = normalised(weights)

top = ranked[0]
if top["meets_musts"]:
    st.success(f"**Recommended: {top['option']}**  (score {top['score']:.2f})")
else:
    st.warning("**No option meets all of this household's must-haves.** The ranking below is for information only.")

table = pd.DataFrame([{
    "Rank": r["rank"], "Option": r["option"], "Meets must-haves": "yes" if r["meets_musts"] else "no",
    "Score": round(r["score"], 3),
    "Affordability": round(r["score_affordability"], 2), "Waiting": round(r["score_waiting"], 2), "Region": round(r["score_region"], 2),
    "Price used": money(r["price"]), "Grants": money(r["total_grants"]), "Cash needed": money(r.get("upfront_required")),
    "Monthly payment": money(r.get("monthly_payment")), "Wait (months)": r["wait_months"],
    "Remaining lease (yrs)": None if r.get("remaining_lease_years") is None else round(r["remaining_lease_years"]),
} for r in ranked])
st.dataframe(table, hide_index=True, use_container_width=True)

st.subheader("Why each option scored as it did")
contrib = pd.DataFrame({r["option"]: {k: w[k] * r[f"score_{k}"] for k in w} for r in ranked}).T
st.bar_chart(contrib)
for r in ranked:
    with st.expander(f"{r['rank']}. {r['option']}"):
        bad = reasons(r, persona)
        st.write("**Fails must-haves:** " + "; ".join(bad) if bad else "**Meets all must-haves.**")
        if r["kind"] == "bto":
            st.write(f"Price = resale-equivalent benchmark {money(r['benchmark_price'])} less a {disc:.0%} assumed BTO discount "
                     f"(HDB has not published prices). Estimated completion {r['est_completion']}.")
        st.write(f"Benchmark ({r['bench_basis']}): n = {r['bench_n']}, ladder step `{r['bench_step']}`, confidence **{r['bench_confidence']}**.")
        if r.get("loan") is not None:
            st.write(f"Grants {money(r['total_grants'])} (EHG {money(r['ehg'])}, CPF Housing Grant {money(r['cpf_housing_grant'])}); "
                     f"loan {money(r['loan'])}; monthly payment {money(r['monthly_payment'])} "
                     f"({r['msr_share']:.0%} of income, cap {A['hdb_housing_loan']['msr_max_share_of_gross_income']['value']:.0%}).")

st.subheader("Limits to keep in mind")
st.markdown(
    "- Prices are **resale-equivalent benchmarks**, not predicted values, and BTO prices are an assumed discount off them.\n"
    "- The benchmark does not control for flat model; older towns may mix very different flat types.\n"
    "- Grant, ceiling and loan figures come from `config/assumptions.yaml`; some are still unverified (see the grant verification note).\n"
    "- Remaining lease is the median of each option's comparables, not a per-flat check."
)
with st.expander("Sensitivity: where the recommendation would change (default settings)"):
    report = ROOT / "agent_generated" / "sensitivity_report.md"
    st.markdown(report.read_text() if report.exists() else "Run `python -m src.sensitivity` to generate the report.")
