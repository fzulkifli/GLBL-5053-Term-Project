"""Stage 7: Streamlit UI over the deterministic stages 3 to 6. No LLM yet (stage 8).

Run: .venv/bin/streamlit run app.py
"""
from copy import deepcopy

import altair as alt
import pandas as pd
import streamlit as st

from src.benchmark import benchmark
from src.comparables import load_config as load_comparables_config, load_resales
from src.agent import Session
from src.guardrails import guarded_run
from src.household import ROOT, evaluate_persona, load_yaml
from src.llm import BudgetExceeded, LLMClient, key_available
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
st.markdown("**Market benchmark plus household fit, with BTO prices assumed until HDB publishes them.**")
st.caption("Compares upcoming BTO projects with buying resale now, for one household. Estimates for comparison only: "
           "for official eligibility, grants and loan, use your HDB Flat Eligibility (HFE) letter.")

with st.sidebar:
    st.header("Household")
    names = {p["id"]: f"{p['id']}: {p['name']}" for p in PERSONAS}
    chosen = st.selectbox("Persona", list(names), key="persona", format_func=names.get)
    base = next(p for p in PERSONAS if p["id"] == chosen)
    pid = base["id"]       # widget keys include the persona id so switching persona resets the defaults

    def reset_inputs():
        for k in list(st.session_state):
            if k.startswith(("income_", "savings_", "town_", "lease_", "wait_", "w_")) or k in ("disc", "build"):
                del st.session_state[k]
    st.button("Reset to persona defaults", on_click=reset_inputs)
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
    D0 = A0["bto_price_discount"]
    lo, hi = D0["band"]
    st.caption(f"BTO prices are assumed **{D0['value']:.0%} below the resale benchmark**, calibrated on HDB's published prices "
               f"for {len(D0['launches'])} launches ({D0['backtest_n']} Standard 4-room projects; typical range {lo:.0%} to {hi:.0%}).")
    with st.expander("Advanced: override assumptions"):
        disc = st.slider("BTO price discount vs resale benchmark", 0.0, 0.6, float(D0["value"]), 0.01, format="%.2f", key="disc",
                         help=f"Calibrated default {D0['value']:.2f}; backtest interquartile range {lo:.2f} to {hi:.2f}. "
                              "Changing it is a what-if, not a better estimate.")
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
n_pass = sum(r["meets_musts"] for r in ranked)
if top["meets_musts"] and n_pass == 1:
    st.success(f"**The only option that meets your must-haves: {top['display_name']}**  (score {top['score']:.2f})")
elif top["meets_musts"]:
    st.success(f"**Recommended: {top['display_name']}**  (score {top['score']:.2f}; {n_pass} options meet your must-haves)")
else:
    st.warning("**No option meets all of this household's must-haves.** The ranking below is for information only.")

st.subheader("Plain-English explanation")
if not key_available():
    st.info("Add OPENROUTER_API_KEY to a gitignored `.env` file to enable the AI explanation. "
            "The ranking above does not depend on it: every number comes from the deterministic tools.")
elif st.button("Explain this result"):
    client = LLMClient()
    try:
        with st.spinner("Asking the explainer..."):
            out = guarded_run(Session(persona, weights, A, SC, CFG, resales, disc), "Which option fits this household best, and why?", client)
        st.warning(out["answer"]) if out["status"] == "refused" else st.write(out["answer"])
        st.caption(f"Tools called: {', '.join(n for n, _ in out['tool_calls']) or 'none'}. LLM spend so far: ${client.spent():.4f}.")
    except BudgetExceeded as e:
        st.error(f"Spend ceiling reached; no call made. {e}")
    except Exception as e:                                   # network, HTTP or key errors: the ranking still stands
        st.error(f"The explainer is unavailable ({type(e).__name__}). The ranking above is unaffected.")


def window(r) -> str:
    """Ladder step and window behind an option's benchmark, e.g. 'town, last 12 months'."""
    steps = {x["name"]: x for x in CFG["ladder"]}
    if CFG.get("street_step"):
        steps[CFG["street_step"]["name"]] = {**CFG["street_step"], "towns": "streets"}
    st_ = steps.get(r["bench_step"])
    if st_ is None:
        return str(r["bench_step"])
    where = {"same": "town", "neighbours": "town + neighbours", "streets": "nearby streets"}[st_["towns"]]
    return f"{where}, last {st_['months']} months"


def band_text(r) -> str:
    b = r.get("price_band")
    return "" if not b else f"{money(b[0])} to {money(b[1])}"


def table_rows(rs):
    return pd.DataFrame([{
        "Rank": r["rank"], "Option": r["display_name"], "Score": round(r["score"], 3),
        "Estimated price": "n/a" if r["price"] is None else f"{money(r['price'])} ({r['bench_confidence']} confidence)",
        "Price band": band_text(r) if r["kind"] == "bto" else "",
        "Price basis": (f"resale benchmark ({window(r)}) less {disc:.0%} BTO discount" if r["kind"] == "bto"
                        else f"resale benchmark ({r['bench_basis']}; {window(r)})"),
        "Grants": money(r["total_grants"]), "Cash needed": money(r.get("upfront_required")),
        "Monthly payment": money(r.get("monthly_payment")), "Wait (months)": r["wait_months"],
        "Remaining lease (yrs)": None if r.get("remaining_lease_years") is None else round(r["remaining_lease_years"]),
        "Affordability": round(r["score_affordability"], 2), "Waiting": round(r["score_waiting"], 2), "Region": round(r["score_region"], 2),
        **({"Why it fails": "; ".join(reasons(r, persona))} if not r["meets_musts"] else {}),
    } for r in rs])


passing = [r for r in ranked if r["meets_musts"]]
failing = [r for r in ranked if not r["meets_musts"]]
st.subheader("Meets your must-haves")
if passing:
    st.dataframe(table_rows(passing), hide_index=True, width="stretch")
else:
    st.write("None of the options meets all of this household's must-haves.")
if failing:
    st.subheader("Doesn't meet must-haves")
    st.dataframe(table_rows(failing), hide_index=True, width="stretch")

st.subheader("Why each option scored as it did")
st.caption("Bars are weighted criterion scores and add up to each option's total score. Options that fail a must-have are greyed out.")
long = pd.DataFrame([{"Option": r["display_name"], "Criterion": k.capitalize(), "Weighted score": w[k] * r[f"score_{k}"],
                      "Meets must-haves": r["meets_musts"]} for r in ranked for k in w])
chart = alt.Chart(long).mark_bar(stroke="white", strokeWidth=1).encode(
    y=alt.Y("Option:N", sort=[r["display_name"] for r in ranked], axis=alt.Axis(labelLimit=500, title=None)),
    x=alt.X("Weighted score:Q", title="Weighted score (sums to the option's total)"),
    color=alt.condition(alt.datum["Meets must-haves"], alt.Color("Criterion:N", legend=alt.Legend(title="Criterion")), alt.value("#c9c9c9")),
    tooltip=["Option", "Criterion", alt.Tooltip("Weighted score:Q", format=".3f"), "Meets must-haves"],
).properties(height=60 * len(ranked) + 40)
st.altair_chart(chart, width="stretch")
for r in ranked:
    with st.expander(f"{r['rank']}. {r['display_name']}"):
        bad = reasons(r, persona)
        st.write("**Fails must-haves:** " + "; ".join(bad) if bad else "**Meets all must-haves.**")
        if r["kind"] == "bto":
            st.write(f"Estimated price = resale benchmark {money(r['benchmark_price'])} ({window(r)}) less a {disc:.0%} BTO discount "
                     f"(HDB has not published prices for this project). Price band at the calibrated {lo:.0%} to {hi:.0%} discount range: "
                     f"{band_text(r)}. Estimated completion {r['est_completion']}.")
        st.write(f"Benchmark ({r['bench_basis']}): n = {r['bench_n']}, ladder step `{r['bench_step']}`, confidence **{r['bench_confidence']}**.")
        if r.get("loan") is not None:
            st.write(f"Grants {money(r['total_grants'])} (EHG {money(r['ehg'])}, CPF Housing Grant {money(r['cpf_housing_grant'])}); "
                     f"loan {money(r['loan'])}; monthly payment {money(r['monthly_payment'])} "
                     f"({r['msr_share']:.0%} of income, cap {A['hdb_housing_loan']['msr_max_share_of_gross_income']['value']:.0%}).")

st.subheader("Limits to keep in mind")
st.markdown(
    "- Prices are **resale-equivalent market benchmarks**, not predicted values. BTO prices are **assumed** (a discount off the benchmark) until HDB publishes them.\n"
    "- The BTO discount was calibrated on seven past launches against a town-wide benchmark. It is one number for all project classes: "
    "Plus and Prime projects were not discounted more than Standard ones, the discount has drifted up about 1 point per launch, "
    "and it varies by town. The price band shows the typical range.\n"
    "- Not modelled: the flat's value at MOP (when it can first be resold) and the option to wait for the next launch.\n"
    "- The benchmark does not control for flat model; older towns may mix very different flat types.\n"
    "- Grant, ceiling and loan figures come from `config/assumptions.yaml`; some are still unverified (see the grant verification note).\n"
    "- Remaining lease is the median of each option's comparables, not a per-flat check."
)
with st.expander("Sensitivity: where the recommendation would change (default settings)"):
    report = ROOT / "agent_generated" / "outputs" / "sensitivity_report.md"
    st.markdown(report.read_text() if report.exists() else "Run `python -m src.sensitivity` to generate the report.")
