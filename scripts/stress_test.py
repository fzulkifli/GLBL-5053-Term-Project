"""Stress test S1 to S17 (fable_followup.md section 5). AI-written (Claude Code, Claude Opus 5.5), 2026-11-14.

Runs each scenario through the same functions the app uses (evaluate_persona, score_options) and, for the
app-only checks, Streamlit's AppTest. Prints a compact observed result per scenario; the verdicts are written by hand
in agent_generated/analysis/stress_test_2026-11.md. No LLM calls.
Run: .venv/bin/python -m scripts.stress_test
"""
from copy import deepcopy
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.agent import reasons
from src.comparables import load_config, load_resales
from src.household import evaluate_persona, load_yaml
from src.scoring import score_options

ROOT = Path(__file__).resolve().parent.parent
RES, A, SC, CFG = load_resales(), load_yaml("assumptions.yaml"), load_yaml("scoring.yaml"), load_config()
P = {p["id"]: p for p in load_yaml("personas.yaml")["personas"]}


def run(name, persona, weights=None, disc=None, a=None):
    rows = evaluate_persona(persona, RES, a or A, cfg=CFG, bto_discount=disc)
    ranked = score_options(rows, persona, weights or SC["weights"], SC, a or A, CFG)
    n_pass = sum(r["meets_musts"] for r in ranked)
    print(f"\n=== {name}  (options meeting must-haves: {n_pass})")
    for r in ranked:
        band = r.get("price_band")
        print(f"  {r['rank']}. {r['display_name']:<52} pass={r['meets_musts']!s:<5} score={r['score']:.3f} "
              f"price={_m(r['price'])} band={'' if not band else _m(band[0]) + '-' + _m(band[1])} "
              f"grants={_m(r['total_grants'])} cash={_m(r.get('upfront_required'))} "
              f"capped={r.get('grant_capped', '')} conf={r['bench_confidence']} step={r['bench_step']} "
              f"towns={'' if r['kind'] == 'bto' else ''}"
              + (f" | fails: {'; '.join(reasons(r, persona))}" if not r["meets_musts"] else ""))
    return ranked


def _m(x):
    return "n/a" if x is None else f"${x:,.0f}"


def app(persona_id=None, **sets):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    if persona_id:
        at.sidebar.selectbox(key="persona").set_value(persona_id).run()
    return at


if __name__ == "__main__":
    p1, p2 = P["P1"], P["P2"]
    run("S1 P1 defaults", p1)
    run("S2 P2 defaults", p2)
    run("S3 income 17000, savings 200k", {**p1, "income_monthly": 17000, "savings": 200000, "min_remaining_lease_years": None})
    run("S4 income 1500, savings 20k, 2-room Flexi, Sembawang",
        {**p1, "income_monthly": 1500, "savings": 20000, "flat_type": "2 ROOM", "min_remaining_lease_years": None})
    run("S5 savings 0", {**p1, "savings": 0})
    run("S6 savings 1,000,000", {**p1, "savings": 1_000_000, "min_remaining_lease_years": None})
    run("S7 preferred town Tengah", {**p1, "preferred_town": "TENGAH", "min_remaining_lease_years": None})
    print("    Tengah selectable in the app's town list:", "TENGAH" in set(RES["town"]))
    run("S8 Bedok, min lease 95, savings 80k", {**p2, "min_remaining_lease_years": 95})
    run("S9 3-room, Sembawang", {**p1, "flat_type": "3 ROOM", "min_remaining_lease_years": None})
    run("S10 5-room, Bedok", {**p2, "flat_type": "5 ROOM"})
    run("S11 must move within 12 months", {**p1, "wait_limit_months": 12})
    run("S12 weights region 1", p1, weights={"affordability": 0, "waiting": 0, "region": 1})
    run("S12b weights region 1, P2", p2, weights={"affordability": 0, "waiting": 0, "region": 1})
    run("S13 weights affordability 1", p2, weights={"affordability": 1, "waiting": 0, "region": 0})
    run("S14a discount 0%", p1, disc=0.0)
    run("S14b discount 60%", p1, disc=0.60)
    a72 = deepcopy(A); a72["bto_waiting_time"]["months_launch_to_key_collection"]["value"] = 72
    run("S15 build time 72 months", p1, a=a72)

    print("\n=== S16 'Explain' with no API key (app)")
    at = app()
    print("  exception:", bool(at.exception), "| info:", [i.value[:80] for i in at.info],
          "| explain button present:", any(b.label == "Explain this result" for b in at.button))
    print("\n=== S17 change income, switch persona, switch back (app)")
    at = app()
    inc = at.sidebar.number_input(key="income_P1")
    inc.set_value(inc.value + 100).run()
    print("  P1 income after +100:", at.sidebar.number_input(key="income_P1").value)
    at.sidebar.selectbox(key="persona").set_value("P2").run()
    print("  P2 income shown:", at.sidebar.number_input(key="income_P2").value)
    at.sidebar.selectbox(key="persona").set_value("P1").run()
    print("  back to P1, income shown:", at.sidebar.number_input(key="income_P1").value, "| exception:", bool(at.exception))
    print("  P1 banner:", at.success[0].value if at.success else at.warning[0].value)
