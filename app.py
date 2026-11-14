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


RENAMES = [("lease > 80 yrs", "80+ years of lease left"), ("older / all leases", "including older flats")]
BASIS = {"lease-matched": "flats with 80+ years of lease left", "all-leases": "including older flats"}


def label(r) -> str:
    """Plain-English option name for display; internal names (used by the agent and tests) are unchanged."""
    name = r["display_name"]
    for old, new in RENAMES:
        name = name.replace(old, new)
    return name


def money(x) -> str:
    return "n/a" if x is None or pd.isna(x) else f"${x:,.0f}"


def reasons(r: dict, persona: dict) -> list[str]:
    out = []
    if r.get("price") is None:
        return ["no benchmark available (too few comparables)"]
    if not r.get("eligible_ok", True):
        out.append(r["eligibility_note"])
    if not r["affordable"]:
        out.append(f"cash needed {money(r['upfront_required'])} exceeds savings {money(persona['savings'])}")
    if not r["wait_ok"]:
        out.append(f"waits {r['wait_months']} months, over the {persona['wait_limit_months']}-month limit")
    if not r["lease_ok"]:
        out.append(f"remaining lease about {r['remaining_lease_years']:.0f} years, below the {persona['min_remaining_lease_years']:g}-year minimum")
    return out


resales, A0, SC, PERSONAS = load_all()
CFG = load_comparables_config()
COVER = A0["cpf_lease_coverage"]["cover_to_age"]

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
            if k.startswith(("income_", "savings_", "town_", "lease_", "wait_", "w_", "flat_", "preset_", "age_")) or k in ("disc", "build"):
                del st.session_state[k]
    st.button("Reset to persona defaults", on_click=reset_inputs)
    st.caption(base["household"] + ". " + base["tests"])
    towns = sorted(set(resales["town"].unique()) | set(CFG["neighbours"]))   # includes TENGAH (no resale history; benchmarked from neighbours)
    persona = dict(base)
    flat_types = ["2 ROOM", "3 ROOM", "4 ROOM", "5 ROOM"]
    persona["flat_type"] = st.selectbox("Flat size you want", flat_types, flat_types.index(base["flat_type"]),
                                        format_func=lambda f: "2-room Flexi" if f == "2 ROOM" else f.replace(" ROOM", "-room"),
                                        key=f"flat_{pid}")
    persona["income_monthly"] = st.number_input("Household income per month, before CPF, all buyers ($)", 0, 25000,
                                                int(base["income_monthly"]), 100, key=f"income_{pid}",
                                                help="Above $16,000 a household cannot buy a new flat or take an HDB loan.")
    persona["savings"] = st.number_input("Savings you can put toward the flat, cash and CPF OA together ($)", 0, 1_000_000,
                                         int(base["savings"]), 5000, key=f"savings_{pid}")
    persona["preferred_town"] = st.selectbox("Town you want to live in", towns, towns.index(base["preferred_town"]), key=f"town_{pid}")

    def choice(label, options, current, key, unit, max_, step):
        """Plain-language choice with a 'Custom' fallback for any other value."""
        labels = list(options) + ["Custom"]
        default = next((i for i, v in enumerate(options.values()) if v == current), len(labels) - 1)
        pick = st.selectbox(label, labels, default, key=key)
        if pick != "Custom":
            return options[pick]
        v = st.number_input(f"{label} ({unit}, 0 = none)", 0, max_, int(current or 0), step, key=key + "_n")
        return v or None
    persona["wait_limit_months"] = choice("When do you need to move in?",
                                          {"No rush": None, "Within 1 year": 12, "Within 2 years": 24,
                                           "Within 3 years": 36, "Within 4 years": 48},
                                          base["wait_limit_months"], f"wait_{pid}", "months", 120, 6)
    persona["min_remaining_lease_years"] = choice("How much lease must be left?",
                                                  {"No minimum": None, "At least 60 years": 60, "At least 80 years": 80,
                                                   "Nearly new (95+ years)": 95},
                                                  base["min_remaining_lease_years"], f"lease_{pid}", "years", 99, 1)
    st.caption("The lease check uses the typical (median) remaining lease of each option's comparable sales, not each flat.")
    persona["youngest_buyer_age"] = st.number_input("Age of the youngest buyer", 21, 70,
                                                    int(base.get("youngest_buyer_age") or 30), 1, key=f"age_{pid}",
                                                    help="Used only for the CPF lease warning. Default 30 is an assumption.")
    st.caption("Assumes all buyers are Singapore citizens, first-timer family or couple.")

    st.header("What matters most to you?")
    presets = SC["presets"]
    preset = st.selectbox("Priority", list(presets), key=f"preset_{pid}", label_visibility="collapsed")
    st.caption("Weights only order the options that already meet your must-haves.")
    with st.expander("Advanced: adjust weights"):
        st.caption("Normalised to sum to 1.")
        weights = {k: st.slider(k.capitalize(), 0.0, 1.0, float(v), 0.05, key=f"w_{k}_{preset}")
                   for k, v in presets[preset].items()}

    st.header("Assumptions")
    D0 = A0["bto_price_discount"]
    lo, hi = D0["band"]
    st.caption(f"BTO prices are assumed **{D0['value']:.0%} below the typical recent resale price** of similar flats, calibrated on HDB's published prices "
               f"for {len(D0['launches'])} launches ({D0['backtest_n']} Standard 4-room projects; typical range {lo:.0%} to {hi:.0%}).")
    with st.expander("Advanced: override assumptions"):
        disc = st.slider("BTO price discount vs typical resale price", 0.0, 0.6, float(D0["value"]), 0.01, format="%.2f", key="disc",
                         help=f"Calibrated default {D0['value']:.2f}; backtest interquartile range {lo:.2f} to {hi:.2f}. "
                              "Changing it is a what-if, not a better estimate.")
        build = st.number_input("BTO build time for projects without an HDB estimate (months)", 24, 72,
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
    st.success(f"**The only option that meets your must-haves: {label(top)}**  (score {top['score']:.2f})")
elif top["meets_musts"]:
    st.success(f"**Recommended: {label(top)}**  (score {top['score']:.2f}; {n_pass} options meet your must-haves)")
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


def cpf_warning_short(r, persona) -> str:
    if not r.get("cpf_lease_warning"):
        return ""
    return f"lease ~{r['remaining_lease_years']:.0f} yrs < {COVER - persona['youngest_buyer_age']}: CPF use reduced"


def band_text(r) -> str:
    b = r.get("price_band")
    return "" if not b else f"{money(b[0])} to {money(b[1])}"


def table_rows(rs):
    return pd.DataFrame([{
        "Rank": r["rank"], "Option": label(r), "Score": round(r["score"], 3),
        "Estimated price": "n/a" if r["price"] is None else f"{money(r['price'])} ({r['bench_confidence']} confidence)",
        f"Price band ({lo:.0%} to {hi:.0%} discount)": band_text(r) if r["kind"] == "bto" else "",
        "Price basis": (f"typical recent resale price ({window(r)}) less {disc:.0%} BTO discount" if r["kind"] == "bto"
                        else f"typical recent resale price ({BASIS.get(r['bench_basis'], r['bench_basis'])}; {window(r)})"),
        "Grants": money(r["total_grants"]), "Cash needed": money(r.get("upfront_required")),
        "Monthly payment": money(r.get("monthly_payment")), "Wait (months)": r["wait_months"],
        "Remaining lease (yrs)": None if r.get("remaining_lease_years") is None else round(r["remaining_lease_years"]),
        "Affordability": round(r["score_affordability"], 2), "Waiting": round(r["score_waiting"], 2), "Region": round(r["score_region"], 2),
        "CPF warning": cpf_warning_short(r, persona),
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
long = pd.DataFrame([{"Option": label(r), "Criterion": k.capitalize(), "Weighted score": w[k] * r[f"score_{k}"],
                      "Meets must-haves": r["meets_musts"]} for r in ranked for k in w])
chart = alt.Chart(long).mark_bar(stroke="white", strokeWidth=1).encode(
    y=alt.Y("Option:N", sort=[label(r) for r in ranked], axis=alt.Axis(labelLimit=500, title=None)),
    x=alt.X("Weighted score:Q", title="Weighted score (sums to the option's total)"),
    color=alt.condition(alt.datum["Meets must-haves"], alt.Color("Criterion:N", legend=alt.Legend(title="Criterion")), alt.value("#c9c9c9")),
    tooltip=["Option", "Criterion", alt.Tooltip("Weighted score:Q", format=".3f"), "Meets must-haves"],
).properties(height=60 * len(ranked) + 40)
st.altair_chart(chart, width="stretch")
for r in ranked:
    with st.expander(f"{r['rank']}. {label(r)}"):
        bad = reasons(r, persona)
        if r.get("cpf_lease_warning"):
            st.warning(f"**CPF lease warning.** The typical remaining lease (about {r['remaining_lease_years']:.0f} years) does not cover "
                       f"the youngest buyer (age {persona['youngest_buyer_age']}) to age {COVER}. CPF use and the HDB loan would be "
                       "pro-rated down, so the cash needed is likely **higher** than shown. The tool does not model this reduction.")
        st.write("**Fails must-haves:** " + "; ".join(bad) if bad else "**Meets all must-haves.**")
        if r["kind"] == "bto" and r.get("classification") in ("Plus", "Prime"):
            st.info(f"**{r['classification']} project.** On resale after the 10-year minimum occupation period, a share of the resale "
                    "or valuation price (whichever is higher) is paid back to HDB (rate for this launch not yet recorded; "
                    "past Plus projects 6% to 8%, Prime 9% to 14%). The whole flat cannot be rented out. Source: HDB launch pages.")
        if r["kind"] == "bto":
            st.write(f"Estimated price = typical recent resale price of similar flats with 80+ years of lease left, {money(r['benchmark_price'])} ({window(r)}), less a {disc:.0%} BTO discount "
                     f"(HDB has not published prices for this project). Price band at the calibrated {lo:.0%} to {hi:.0%} discount range: "
                     f"{band_text(r)}. Estimated completion {r['est_completion']}.")
        st.write(f"Typical resale price from {r['bench_n']} sales ({BASIS.get(r['bench_basis'], r['bench_basis'])}), ladder step `{r['bench_step']}`, confidence **{r['bench_confidence']}**.")
        if r.get("loan") is not None:
            st.write(f"Grants {money(r['total_grants'])} (EHG {money(r['ehg'])}, CPF Housing Grant {money(r['cpf_housing_grant'])}); "
                     f"loan {money(r['loan'])}; monthly payment {money(r['monthly_payment'])} "
                     f"({r['msr_share']:.0%} of income, cap {A['hdb_housing_loan']['msr_max_share_of_gross_income']['value']:.0%}).")
        if r.get("grant_capped"):
            st.write("The grant exceeds 95% of the price, so HDB requires 5% of the price from CPF or cash; no loan is needed.")

st.subheader("Limits to keep in mind")
st.markdown(
    "- Prices are **what similar resale flats sold for recently** (a market benchmark), not predicted values. BTO prices are **assumed** (a discount off the benchmark) until HDB publishes them.\n"
    "- The BTO discount was calibrated on seven past launches against town-wide resale prices. It is one number for all project classes: "
    "Plus and Prime projects were not discounted more than Standard ones, the discount has drifted up about 1 point per launch, "
    "and it varies by town. The price band shows the typical range.\n"
    "- Not modelled: the flat's value at MOP (when it can first be resold) and the option to wait for the next launch.\n"
    "- The benchmark does not control for flat model; older towns may mix very different flat types.\n"
    "- Grant, ceiling and loan figures come from `config/assumptions.yaml`; some are still unverified (see the grant verification note).\n"
    "- Remaining lease is the median of each option's comparables, not a per-flat check.\n"
    "- CPF lease rule: when the lease does not cover the youngest buyer to age 95, CPF use and the loan are reduced. "
    "The tool flags this but does not reduce them, so cash needed is understated on flagged rows."
)
with st.expander("Sensitivity: where the recommendation would change (default settings)"):
    report = ROOT / "agent_generated" / "outputs" / "sensitivity_report.md"
    st.markdown(report.read_text() if report.exists() else "Run `python -m src.sensitivity` to generate the report.")
