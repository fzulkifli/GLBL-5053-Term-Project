"""Stage 7: Streamlit UI over the deterministic stages 3 to 6, with the guarded AI explainer (stages 8 and 9).

Layout (2026-11-14, user request): recommendation card first, then tabs (compare, details, how it works).

Run: .venv/bin/streamlit run app.py
"""
import json
from copy import deepcopy

import altair as alt
import pandas as pd
import streamlit as st

from src.benchmark import benchmark
from src.comparables import load_config as load_comparables_config, load_resales
from src.agent import Session
from src.guardrails import guarded_run
from src.household import ROOT, evaluate_persona, load_yaml, plain_name
from src.llm import BudgetExceeded, LLMClient, key_available
from src.map3d import build_deck, legend_markdown
from src.map3d import load_config as load_map_config
from src.scoring import normalised, score_options

st.set_page_config(page_title="BTO decision support", page_icon="🏠", layout="wide", initial_sidebar_state="expanded")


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


BASIS = {"lease-matched": "flats with 80+ years of lease left", "all-leases": "including older flats"}


def label(r) -> str:
    """Plain-English option name (same function the AI explainer gets)."""
    return plain_name(r["display_name"])


def friendly(flat_type: str) -> str:
    return "2-room Flexi" if flat_type == "2 ROOM" else flat_type.replace(" ROOM", "-room")


def money(x) -> str:
    return "n/a" if x is None or pd.isna(x) else f"${x:,.0f}"


def md(text: str) -> str:
    """Escape $ so Streamlit Markdown does not read $...$ as LaTeX maths (use for st.write/st.markdown, not tables)."""
    return text.replace("$", "\\$")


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

ANNEX_URL = ("https://www.hdb.gov.sg/-/media/hdb-pulse/news/2026/hdb-launches-7964-flats-across-seven-projects-in-nov-2026-bto-"
             "sales-exercise/Annex-A---Nov-2026-BTO---Final.pdf")   # downloaded 2026-11-09 (PROVENANCE.md raw register)
TOOLS = [   # official pages; URLs checked 2026-11-14 (HDB Flat Portal blocks scripts, so it was not machine-checked)
    (":material/apartment:", "HDB Flat Portal", "https://homes.hdb.gov.sg/", "BTO listings, apply for your HDB Flat Eligibility (HFE) letter"),
    (":material/redeem:", "HDB grants guide", "https://www.mynicehome.gov.sg/get-started/hdb-grants-guide/", "EHG, CPF Housing Grant, Proximity Housing Grant"),
    (":material/account_balance:", "HDB loans guide", "https://www.mynicehome.gov.sg/get-started/hdb-loans-guide/", "HDB loan rate, LTV, income ceilings"),
    (":material/calculate:", "CPF calculators", "https://www.cpf.gov.sg/member/tools-and-services/calculators", "Housing and CPF usage calculators"),
    (":material/query_stats:", "Resale prices (data.gov.sg)", "https://data.gov.sg/datasets/d_8b84c4ee58e3cfc0ece0d773c8ca6abc/view", "The resale data this tool uses"),
    (":material/map:", "OneMap", "https://www.onemap.gov.sg/", "Check commute times; this tool does not model commute"),
]

st.title("🏠 BTO decision support")
with st.container(horizontal=True, vertical_alignment="center"):
    st.markdown("**November 2026 BTO launch** · market benchmark plus household fit · BTO prices are the tool's estimates")
    st.link_button("HDB price annex", ANNEX_URL, icon=":material/description:")
    st.link_button("HDB Flat Portal", "https://homes.hdb.gov.sg/", icon=":material/apartment:")

with st.sidebar:
    st.header(":material/family_restroom: Your household")
    names = {p["id"]: f"{p['id']}: {p['name']}" for p in PERSONAS}
    chosen = st.selectbox("Persona", list(names), key="persona", format_func=names.get)
    base = next(p for p in PERSONAS if p["id"] == chosen)
    pid = base["id"]       # widget keys include the persona id so switching persona resets the defaults

    def reset_inputs():
        for k in list(st.session_state):
            if k.startswith(("income_", "savings_", "town_", "lease_", "wait_", "w_", "flat_", "preset_", "age_", "prox_")) or k in ("disc", "build"):
                del st.session_state[k]
    st.button("Reset to persona defaults", on_click=reset_inputs)
    st.caption(base["household"] + ". " + base["tests"])
    towns = sorted(set(resales["town"].unique()) | set(CFG["neighbours"]))   # includes TENGAH (no resale history; benchmarked from neighbours)
    persona = dict(base)
    flat_types = ["2 ROOM", "3 ROOM", "4 ROOM", "5 ROOM"]
    about = st.expander("About you", icon=":material/person:", expanded=True)
    where = st.expander("Where and when", icon=":material/location_on:", expanded=True)
    def choice(label, options, current, key, unit, max_, step):
        """Plain-language choice with a 'Custom' fallback for any other value."""
        labels = list(options) + ["Custom"]
        default = next((i for i, v in enumerate(options.values()) if v == current), len(labels) - 1)
        pick = st.selectbox(label, labels, default, key=key)
        if pick != "Custom":
            return options[pick]
        v = st.number_input(f"{label} ({unit}, 0 = none)", 0, max_, int(current or 0), step, key=key + "_n")
        return v or None
    with about:
        persona["flat_type"] = st.selectbox("Flat size you want", flat_types, flat_types.index(base["flat_type"]),
                                            format_func=lambda f: "2-room Flexi" if f == "2 ROOM" else f.replace(" ROOM", "-room"),
                                            key=f"flat_{pid}")
        persona["income_monthly"] = st.number_input("Household income per month, before CPF, all buyers ($)", 0, 25000,
                                                    int(base["income_monthly"]), 100, key=f"income_{pid}",
                                                    help="Above $16,000 a household cannot buy a new flat or take an HDB loan.")
        persona["savings"] = st.number_input("Savings you can put toward the flat, cash and CPF OA together ($)", 0, 1_000_000,
                                             int(base["savings"]), 5000, key=f"savings_{pid}")
        persona["youngest_buyer_age"] = st.number_input("Age of the youngest buyer", 21, 70,
                                                        int(base.get("youngest_buyer_age") or 30), 1, key=f"age_{pid}",
                                                        help="Used only for the CPF lease warning. Default 30 is an assumption.")
        st.caption("Assumes all buyers are Singapore citizens, first-timer family or couple.")

    with where:
        persona["preferred_town"] = st.selectbox("Town you want to live in", towns, towns.index(base["preferred_town"]), key=f"town_{pid}")

        persona["wait_limit_months"] = choice("When do you need to move in?",
                                              {"No rush": None, "Within 1 year": 12, "Within 2 years": 24,
                                               "Within 3 years": 36, "Within 4 years": 48},
                                              base["wait_limit_months"], f"wait_{pid}", "months", 120, 6)
        persona["min_remaining_lease_years"] = choice("How much lease must be left?",
                                                      {"No minimum": None, "At least 60 years": 60, "At least 80 years": 80,
                                                       "Nearly new (95+ years)": 95},
                                                      base["min_remaining_lease_years"], f"lease_{pid}", "years", 99, 1)
        st.caption("The lease check uses the typical (median) remaining lease of each option's comparable sales, not each flat.")
        prox = {"No": None, "Yes, live with them": "with", "Yes, within 4 km of them": "near"}
        persona["parents_proximity"] = prox[st.selectbox("Will you live with or near your parents (within 4 km)?", list(prox),
                                                         key=f"prox_{pid}",
                                                         help="Proximity Housing Grant for resale flats: $30,000 living together, "
                                                              "$20,000 within 4 km. Applied to resale in your chosen town only. You declare this; "
                                                              "the tool does not check distances.")]
    st.subheader(":material/tune: What matters most?")
    presets = SC["presets"]
    preset = st.selectbox("Priority", list(presets), key=f"preset_{pid}", label_visibility="collapsed")
    st.caption("Weights only order the options that already meet your must-haves.")
    with st.expander("Advanced: adjust weights"):
        st.caption("Normalised to sum to 1.")
        weights = {k: st.slider(k.capitalize(), 0.0, 1.0, float(v), 0.05, key=f"w_{k}_{preset}")
                   for k, v in presets[preset].items()}

    D0 = A0["bto_price_discount"]
    lo, hi = D0["band"]
    adv = st.expander("Advanced", icon=":material/settings:")
    adv.caption(f"BTO prices are assumed **{D0['value']:.0%} below the typical recent resale price** of similar flats, calibrated on HDB's published prices "
               f"for {len(D0['launches'])} launches ({D0['backtest_n']} Standard 4-room projects; typical range {lo:.0%} to {hi:.0%}).")
    with adv:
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
                        else f"town with the resale price closest to the cheapest BTO estimate {money(r['similar_to_price'])} "
                             f"({BASIS[r['bench_basis']]}; {window(r)})" if r.get("similar_to_price") is not None
                        else f"typical recent resale price ({BASIS.get(r['bench_basis'], r['bench_basis'])}; {window(r)})"),
        "Grants": money(r["total_grants"]), "Cash needed": money(r.get("upfront_required")),
        "Monthly payment": money(r.get("monthly_payment")), "Wait (months)": r["wait_months"],
        "Remaining lease (yrs)": None if r.get("remaining_lease_years") is None else round(r["remaining_lease_years"]),
        "Affordability": round(r["score_affordability"], 2), "Waiting": round(r["score_waiting"], 2), "Region": round(r["score_region"], 2),
        "CPF warning": cpf_warning_short(r, persona),
        **({"Why it fails": "; ".join(reasons(r, persona))} if not r["meets_musts"] else {}),
    } for r in rs])


def compact_pass(rs):
    df = pd.DataFrame([{
        "Option": label(r),
        "Estimated price": money(r["price"]) + (f" ({band_text(r)})" if r["kind"] == "bto" and r.get("price_band") else ""),
        "Cash needed": money(r.get("upfront_required")), "Monthly payment": money(r.get("monthly_payment")),
        "Move in (months)": r["wait_months"],
        "Lease left (yrs)": None if r.get("remaining_lease_years") is None else round(r["remaining_lease_years"]),
        "Score": round(r["score"], 2), "CPF warning": cpf_warning_short(r, persona),
    } for r in rs])
    return df if df["CPF warning"].any() else df.drop(columns="CPF warning")


def compact_fail(rs):
    return pd.DataFrame([{"Option": label(r), "Why it fails": "; ".join(reasons(r, persona))} for r in rs])



# ---------- how it works (separate, near the top; user request 2026-11-14) ----------
st.header(":material/help: How it works")
with st.container(horizontal=True):
    for icon, title, text in (
        (":material/edit_note:", "1. Tell us about your household", "Income, savings, flat size, town and your must-haves, in the **sidebar on the left** (if it is closed, click **»** at the top left)."),
        (":material/price_check:", "2. We estimate prices",
         f"From recent resale prices of similar flats. BTO prices are {A0['bto_price_discount']['value']:.0%} below them, calibrated on seven past launches."),
        (":material/fact_check:", "3. We check your must-haves", "Eligibility, cash needed after grants and loan, move-in time, lease left."),
        (":material/leaderboard:", "4. We rank the options", "Options that pass come first, ordered by what matters most to you."),
    ):
        with st.container(border=True):
            st.markdown(f"**{icon} {title}**")
            st.caption(text)
with st.expander("More: about this launch, FAQ, and where the recommendation would change", icon=":material/menu_book:"):
    st.markdown("**About the November 2026 launch**")
    btos = [r for r in ranked if r["kind"] == "bto"]
    st.markdown(f"HDB launched seven BTO projects in November 2026. This tool has **{len({r['hdb_project_name'] for r in btos})} of them** "
                f"on file for a {friendly(persona['flat_type'])} and compares them with buying resale now.")
    st.info("When this tool was designed (October 2026), HDB had not yet released official prices for these projects, so the "
            "tool estimates them. HDB has since published indicative price ranges in the annex linked at the top of the page; the tool keeps "
            "its own estimate so the same method works for future launches before prices are out.", icon=":material/info:")
    lines = []
    for r in sorted(ranked, key=lambda x: (x["kind"] != "bto", x.get("similar_to_price") is not None, x["option"])):
        if r["kind"] == "bto":
            lines.append(f"- 🏗️ **{r['hdb_project_name'] or label(r)}** ({r['town'].title()}, {r.get('classification') or 'class n/a'}), "
                         f"est. completion {r['est_completion']}")
        elif r.get("similar_to_price") is not None:
            gap = r["price"] - r["similar_to_price"]
            lines.append(f"- 🧭 **Resale in another town at the closest price:** {r['town'].title()}, {money(r['price'])} "
                         f"({'+' if gap >= 0 else '−'}{money(abs(gap))} vs the cheapest BTO estimate). "
                         "The tool does not search for flats within your budget; a property agent can help with that.")
        else:
            lines.append(f"- 🏠 **{label(r)}**")
    st.markdown(md("**Options compared**\n" + "\n".join(lines)))
    st.markdown("**FAQ**")
    FAQ = [
        ("How is the BTO price estimated?",
         f"From what similar resale flats with 80+ years of lease left sold for recently (the typical recent resale price), less a "
         f"{A0['bto_price_discount']['value']:.0%} discount. The discount was calibrated on HDB's published prices for seven launches "
         f"(Oct 2024 to Nov 2026). The price band shows the typical range ({lo:.0%} to {hi:.0%}). It is still an estimate: HDB's own "
         "ranges for these projects are in the price annex linked above."),
        ("How reliable is the discount?",
         "Held out one launch at a time, the calibrated discount put the estimate inside HDB's published range for 47 of 54 4-room "
         "projects (the old 30% assumption: 38 of 54). It is one number for all project classes: Plus and Prime projects were not "
         "discounted more than Standard ones, the discount has drifted up about 1 point per launch, and it varies by town."),
        ("Why does the resale-elsewhere option cost more than the BTO?",
         "It is the town whose typical resale price (80+ years of lease left) is closest to the cheapest BTO estimate. No town's "
         "typical resale flat of this size sells near a BTO price, so the gap is shown. Smaller flats or older leases cost less. "
         "The tool does not search for resale flats within your budget; if you want to explore that, a property agent can "
         "advise on specific listings."),
        ("What is the CPF lease warning?",
         f"When a flat's remaining lease does not cover the youngest buyer to age {COVER}, CPF use and the HDB loan are reduced. "
         "The tool flags this but does not reduce them, so the cash needed on flagged rows is understated."),
        ("What does the tool not model?",
         "The flat's value at MOP (when it can first be resold), waiting for the next launch, commute, amenities, "
         "whether you are really within 4 km of your parents (you declare it), bank loans, singles and second-timers. The benchmark does not control for flat model, and the "
         "lease check uses each option's typical (median) lease, not each flat."),
        ("Why aren't amenities scored?",
         "Amenities are already in the price. The tool compares each option against what nearby resale flats actually sold for, "
         "and those prices already reflect the MRT, schools, malls and parks around them; scoring amenities on top would count "
         "them twice. A fair comparison is also not possible: the resale option is a town-wide benchmark rather than one flat, so "
         "there is no single address to measure distances from. A new BTO's amenities are often still planned and may arrive "
         "years after key collection. And what counts as a key amenity differs from household to household, so the tool leaves "
         "them for you to weigh instead of imposing one score."),
        ("Where do the grant and loan figures come from?",
         "From official HDB and CPF pages, kept in one configuration file with the source and date of each figure. Some details are "
         "still unverified. For your own figures, apply for an HFE letter on the HDB Flat Portal."),
    ]
    for q, ans in FAQ:
        with st.expander(q, icon=":material/help_outline:"):
            st.markdown(ans)
    with st.expander("Where would the recommendation change? (sensitivity, default settings)", icon=":material/insights:"):
        report = ROOT / "agent_generated" / "outputs" / "sensitivity_report.md"
        st.markdown(report.read_text() if report.exists() else "Run `python -m src.sensitivity` to generate the report.")

# ---------- recommendation card ----------
with st.container(border=True):
    if top["meets_musts"] and n_pass == 1:
        st.success(f"**The only option that meets your must-haves: {label(top)}**", icon=":material/verified:")
    elif top["meets_musts"]:
        st.success(f"**Recommended: {label(top)}** ({n_pass} options meet your must-haves)", icon=":material/verified:")
    else:
        st.warning("**No option meets all of your must-haves.** The comparison below is for information only.")
    if top["meets_musts"]:
        with st.container(horizontal=True):
            st.metric("Estimated price", money(top["price"]), border=True,
                      help=f"Typical range {band_text(top)}" if top.get("price_band") else None)
            st.metric("Cash needed", money(top.get("upfront_required")), border=True, help="After grants and the loan")
            st.metric("Monthly payment", money(top.get("monthly_payment")), border=True)
            st.metric("Move in", "now" if top["wait_months"] == 0 else f"{top['wait_months']} months", border=True)
        if top.get("cpf_lease_warning"):
            st.warning(cpf_warning_short(top, persona) + ". See Details.", icon=":material/warning:")
    if not key_available():
        st.info("Add OPENROUTER_API_KEY to a gitignored `.env` file to enable the AI explanation. "
                "The ranking above does not depend on it: every number comes from the deterministic tools.")
    elif st.button("Explain this result"):
        client = LLMClient()
        try:
            with st.spinner("Asking the explainer..."):
                out = guarded_run(Session(persona, weights, A, SC, CFG, resales, disc), "Which option fits this household best, and why?", client)
            answer = out["answer"].replace("$", "\\$")          # stop Markdown reading $...$ as LaTeX maths
            if out["status"] == "refused":
                st.warning(answer)
            else:
                st.markdown(answer)
            st.caption(f"Tools called: {', '.join(n for n, _ in out['tool_calls']) or 'none'}. LLM spend so far: ${client.spent():.4f}.")
        except BudgetExceeded as e:
            st.error(f"Spend ceiling reached; no call made. {e}")
        except Exception as e:                                   # network, HTTP or key errors: the ranking still stands
            st.error(f"The explainer is unavailable ({type(e).__name__}). The ranking above is unaffected.")

st.header(":material/explore: Explore your results")
st.html("""<style>            /* user request 2026-11-14: larger main tabs; scoped to this tab group's key */
.st-key-main_tabs [role="tab"] { padding: 0.7rem 1.4rem; }
.st-key-main_tabs [role="tab"] p { font-size: 1.25rem; font-weight: 700; }
</style>""")
tab_compare, tab_details, tab_map = st.tabs(
    [":material/compare_arrows: Compare options", ":material/list_alt: Details", ":material/view_in_ar: 3D map"],
    key="main_tabs", on_change="rerun")   # rerun so the map only builds when its tab is open

with tab_compare:
    st.subheader("Why each option scored as it did")
    st.caption("Bars are weighted criterion scores and add up to each option's total. Options that fail a must-have are greyed out.")
    long = pd.DataFrame([{"Option": label(r), "Criterion": k.capitalize(), "Weighted score": w[k] * r[f"score_{k}"],
                          "Meets must-haves": r["meets_musts"]} for r in ranked for k in w])
    chart = alt.Chart(long).mark_bar(stroke="white", strokeWidth=1).encode(
        y=alt.Y("Option:N", sort=[label(r) for r in ranked], axis=alt.Axis(labelLimit=500, title=None)),
        x=alt.X("Weighted score:Q", title="Weighted score (sums to the option's total)"),
        color=alt.condition(alt.datum["Meets must-haves"], alt.Color("Criterion:N", legend=alt.Legend(title="Criterion")), alt.value("#c9c9c9")),
        tooltip=["Option", "Criterion", alt.Tooltip("Weighted score:Q", format=".3f"), "Meets must-haves"],
    ).properties(height=60 * len(ranked) + 40)
    st.altair_chart(chart, width="stretch")
    passing = [r for r in ranked if r["meets_musts"]]
    failing = [r for r in ranked if not r["meets_musts"]]
    st.subheader(":material/check_circle: Meets your must-haves")
    if passing:
        st.dataframe(compact_pass(passing), hide_index=True, width="stretch")
        st.caption("BTO prices show the estimate and, in brackets, the typical range.")
    else:
        st.write("None of the options meets all of your must-haves. The cash needed for each is in \"Why it fails\".")
    if failing:
        st.subheader(":material/cancel: Doesn't meet must-haves")
        st.dataframe(compact_fail(failing), hide_index=True, width="stretch")
    st.subheader(":material/arrow_forward: What's next?")
    st.caption("This tool is for comparison only. These official tools help you check your own eligibility, grants and loan.")
    for icon, name, url, what in TOOLS:
        st.markdown(f"{icon} **[{name}]({url})**: {what}")
    st.caption("To look for resale flats within your budget, a property agent can advise on specific listings.")

with tab_details:
    st.caption("Warnings, grants and loan breakdown for each option.")
    for r in ranked:
        with st.expander(f"{r['rank']}. {label(r)}", expanded=False):
            bad = reasons(r, persona)
            if r.get("cpf_lease_warning"):
                st.warning(f"**CPF lease warning.** The typical remaining lease (about {r['remaining_lease_years']:.0f} years) does not cover "
                           f"the youngest buyer (age {persona['youngest_buyer_age']}) to age {COVER}. CPF use and the HDB loan would be "
                           "pro-rated down, so the cash needed is likely **higher** than shown. The tool does not model this reduction.")
            st.write(md("**Fails must-haves:** " + "; ".join(bad)) if bad else "**Meets all must-haves.**")
            if r["kind"] == "bto" and r.get("classification") in ("Plus", "Prime"):
                st.info(f"**{r['classification']} project.** On resale after the 10-year minimum occupation period, a share of the resale "
                        "or valuation price (whichever is higher) is paid back to HDB (rate for this launch not yet recorded; "
                        "past Plus projects 6% to 8%, Prime 9% to 14%). The whole flat cannot be rented out. Source: HDB launch pages.")
            if r["kind"] == "bto":
                st.write(md(f"Estimated price = typical recent resale price of similar flats with 80+ years of lease left, {money(r['benchmark_price'])} ({window(r)}), less a {disc:.0%} BTO discount "
                         f"(HDB has not published prices for this project). Price band at the calibrated {lo:.0%} to {hi:.0%} discount range: "
                         f"{band_text(r)}. Estimated completion {r['est_completion']}."))
            st.write(f"Typical resale price from {r['bench_n']} sales ({BASIS.get(r['bench_basis'], r['bench_basis'])}), ladder step `{r['bench_step']}`, confidence **{r['bench_confidence']}**.")
            if r.get("loan") is not None:
                st.write(md(f"Grants {money(r['total_grants'])} (EHG {money(r['ehg'])}, CPF Housing Grant {money(r['cpf_housing_grant'])}, "
                         f"Proximity Housing Grant {money(r.get('proximity_grant', 0))}); "
                         f"loan {money(r['loan'])}; monthly payment {money(r['monthly_payment'])} "
                         f"({r['msr_share']:.0%} of income, cap {A['hdb_housing_loan']['msr_max_share_of_gross_income']['value']:.0%})."))
            if r.get("grant_capped"):
                st.write("The grant exceeds 95% of the price, so HDB requires 5% of the price from CPF or cash; no loan is needed.")

    with st.expander("All figures (grants, price basis, criterion scores)", icon=":material/table_view:"):
        st.dataframe(table_rows(ranked), hide_index=True, width="stretch")


@st.cache_data(max_entries=1)
def map_meta() -> dict:
    """Map extracts written by `python -m src.map3d` (committed; no raw files needed)."""
    path = ROOT / load_map_config()["processed_dir"] / "meta.json"
    return json.loads(path.read_text()) if path.exists() else {}


@st.cache_resource(max_entries=4)
def map_deck(focus: str | None):
    return build_deck(ROOT / load_map_config()["processed_dir"], focus)


if tab_map.open:
    with tab_map:
        meta = map_meta()
        if not meta:
            st.error("Map data not found. Run `python -m src.map3d` to build it (see the README).", title="No map data")
        else:
            st.caption("Where each BTO site is, and which resale flats set its estimated price. Orange blocks are the "
                       "resales behind the 4-room BTO price estimate. Drag to pan, right-drag to tilt, scroll to zoom.")
            views = {"Both sites": None} | {m["label"]: m["project_id"] for m in meta["sites"]}
            view = st.segmented_control("View", list(views), default="Both sites", key="map_view")
            st.pydeck_chart(map_deck(views.get(view)), height=620,
                            alt="3D map of HDB blocks around the Bayshore and Sembawang BTO sites, with the blocks "
                                "behind each BTO price estimate in orange")
            st.markdown(legend_markdown(meta))
            st.caption("Display only: the map does not change any score. The comparables are chosen by street, town "
                       "and lease, not by distance, so the orange blocks can sit far from the site.")
