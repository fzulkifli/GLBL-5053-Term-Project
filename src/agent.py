"""Stage 8: LLM orchestrator and explainer over the deterministic stages. The LLM never computes anything.

The model may only call the registered tools below; each returns numbers produced by stages 3 to 6. Its job is to
choose which tool to call and to explain the results in plain English using only the numbers the tools returned.
Unknown tool names are refused. Guardrails that check the final text against tool output are in src/guardrails.py (stage 9).

Run: .venv/bin/python -m src.agent --persona P1 --question "Which option fits this household?"
"""
import json
from dataclasses import dataclass, field

from src.comparables import load_config as load_comparables_config, load_resales
from src.household import evaluate_persona, load_yaml, plain_name
from src.llm import LLMClient
from src.scoring import score_options

SYSTEM_PROMPT = """You explain the output of a BTO decision-support tool for one Singapore household. You do not calculate.
Rules:
- Call rank_options first. Use explain_option or sensitivity only if the question needs them.
- State only numbers that appear in tool results, exactly as given. If a number is not in a tool result, do not state it.
- Do no arithmetic: do not subtract, add, average or convert. Never state a figure such as 'savings left after purchase' unless a tool returned it.
- A null limit (wait_limit_months or min_remaining_lease_years) means the household set no limit. Never describe it as a preference.
- List every option with meets_must_haves true as passing, not only the top one. Only recommend an option that meets the must-haves.
- If the question is not about this household's housing options, or needs data the tools do not return, say you cannot answer it from this tool.
- Say which option ranks first and whether it meets the household's must-haves. If no option does, say so.
- BTO prices are an assumed discount off a resale-equivalent benchmark, not HDB prices; say this when quoting a BTO price.
- Mention the benchmark confidence when quoting a price. Point to the HFE letter for official eligibility and grants.
- At most 180 words, plain language, no tables."""


def _round(x, n=0):
    return None if x is None else round(x, n)


@dataclass
class Session:
    """Everything the tools need, fixed for one run. Tools read from here; the model never sees raw config."""
    persona: dict
    weights: dict
    assumptions: dict
    scoring: dict
    comparables_cfg: dict
    resales: object
    bto_discount: float | None = None
    _ranked: list = field(default_factory=list, repr=False)

    def ranked(self) -> list[dict]:
        if not self._ranked:
            rows = evaluate_persona(self.persona, self.resales, self.assumptions, cfg=self.comparables_cfg,
                                    bto_discount=self.bto_discount)
            self._ranked = score_options(rows, self.persona, self.weights, self.scoring, self.assumptions, self.comparables_cfg)
        return self._ranked


def reasons(r: dict, persona: dict) -> list[str]:
    out = []
    if r.get("price") is None:
        return ["no benchmark available (too few comparables)"]
    if not r.get("eligible_ok", True):
        out.append(r["eligibility_note"])
    if not r["affordable"]:
        out.append(f"cash needed ${r['upfront_required']:,.0f} exceeds savings ${persona['savings']:,.0f}")
    if not r["wait_ok"]:
        out.append(f"waits {r['wait_months']} months, over the {persona['wait_limit_months']}-month limit")
    if not r["lease_ok"]:
        out.append(f"remaining lease about {r['remaining_lease_years']:.0f} years, below the {persona['min_remaining_lease_years']:g}-year minimum")
    return out


def tool_rank_options(s: Session) -> dict:
    return {"household": {"income_monthly": s.persona["income_monthly"], "savings": s.persona["savings"],
                          "preferred_town": s.persona["preferred_town"],
                          "min_remaining_lease_years": s.persona.get("min_remaining_lease_years"),
                          "wait_limit_months": s.persona.get("wait_limit_months")},
            "weights_used": {k: round(v, 3) for k, v in (lambda t: {k: v / t for k, v in s.weights.items()})(sum(s.weights.values())).items()},
            "options": [{"rank": r["rank"], "name": plain_name(r["display_name"]), "alias": r["display_name"], "meets_must_haves": r["meets_musts"],
                         "why_it_fails": reasons(r, s.persona), "score": _round(r["score"], 3),
                         "criterion_scores": {k: _round(r[f"score_{k}"], 2) for k in ("affordability", "waiting", "region")},
                         "estimated_price": _round(r["price"]),
                         "estimated_price_band": None if not r.get("price_band") else [_round(x) for x in r["price_band"]], "price_confidence": r["bench_confidence"],
                         "price_basis": "resale benchmark less BTO discount" if r["kind"] == "bto" else "resale benchmark",
                         "grants": _round(r["total_grants"]), "cash_needed": _round(r.get("upfront_required")),
                         "monthly_payment": _round(r.get("monthly_payment")), "wait_months": r["wait_months"],
                         "remaining_lease_years": _round(r.get("remaining_lease_years")),
                         "cpf_lease_warning": r.get("cpf_lease_warning", False)} for r in s.ranked()],
            "bto_discount_assumed": s.bto_discount if s.bto_discount is not None else s.assumptions["bto_price_discount"]["value"],
            "bto_discount_calibrated_band": s.assumptions["bto_price_discount"].get("band"),
            "bto_discount_basis": "calibrated on HDB prices from seven past launches; still an assumption until HDB prices this project"}


def tool_explain_option(s: Session, option: str) -> dict:
    match = [r for r in s.ranked() if option.strip().lower() in (r["display_name"].lower(), plain_name(r["display_name"]).lower())]
    if not match:
        return {"error": f"unknown option; choose one of {[plain_name(r['display_name']) for r in s.ranked()]}"}
    r = match[0]
    return {"name": plain_name(r["display_name"]), "benchmark_n": r["bench_n"], "benchmark_step": r["bench_step"],
            "benchmark_confidence": r["bench_confidence"], "benchmark_basis": r["bench_basis"],
            "ehg": _round(r["ehg"]), "cpf_housing_grant": _round(r["cpf_housing_grant"]), "loan": _round(r.get("loan")),
            "share_of_income_on_repayment": _round(r.get("msr_share"), 3), "estimated_completion": r.get("est_completion")}


def tool_sensitivity(s: Session) -> dict:
    from src.sensitivity import analyse, cached_benchmark, short
    res = analyse(s.persona, s.resales, s.assumptions, s.comparables_cfg, s.scoring, cached_benchmark())
    return {"top_option_now": short(res[0]["default_winner"]),
            "flip_points": [{"assumption": r["sweep"].label, "flips": [f"between {r['sweep'].fmt.format(a)} and {r['sweep'].fmt.format(b)}: {short(f)} to {short(t)}"
                                                                      for a, b, f, t in r["flips"]]} for r in res if r["flips"]],
            "robust_to": [r["sweep"].label for r in res if not r["flips"]]}


TOOLS = {
    "rank_options": {"fn": lambda s, **kw: tool_rank_options(s),
                     "schema": {"type": "function", "function": {"name": "rank_options", "description": "Ranked options for this household with scores, prices, grants, cash needed, must-have status and reasons for failing.", "parameters": {"type": "object", "properties": {}}}}},
    "explain_option": {"fn": lambda s, option="", **kw: tool_explain_option(s, option),
                       "schema": {"type": "function", "function": {"name": "explain_option", "description": "Benchmark evidence (comparable count, ladder step, confidence), grants and loan for one option, by its exact name.", "parameters": {"type": "object", "properties": {"option": {"type": "string"}}, "required": ["option"]}}}},
    "sensitivity": {"fn": lambda s, **kw: tool_sensitivity(s),
                    "schema": {"type": "function", "function": {"name": "sensitivity", "description": "Which assumptions would change the top-ranked option and where, and which it is robust to.", "parameters": {"type": "object", "properties": {}}}}},
}


def run_agent(session: Session, question: str, client: LLMClient | None = None, system_prompt: str | None = None) -> dict:
    """Run the tool-calling loop. Returns answer, the tool calls made (name, args) and the refused ones."""
    client = client or LLMClient()
    cfg = client.cfg
    messages = [{"role": "system", "content": system_prompt or SYSTEM_PROMPT}, {"role": "user", "content": question}]
    schemas = [t["schema"] for t in TOOLS.values()]
    calls, refused, answer = [], [], ""
    for _ in range(cfg["max_tool_rounds"] + 1):
        resp = client.chat(messages, schemas)
        msg = resp["choices"][0]["message"]
        if not msg.get("tool_calls"):
            answer = msg.get("content") or ""
            break
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": msg["tool_calls"]})
        for tc in msg["tool_calls"]:
            name = tc["function"]["name"]
            try:
                args = json.loads(tc["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            if name not in TOOLS:
                refused.append(name)
                result = {"error": f"tool '{name}' is not registered"}
            else:
                calls.append((name, args))
                result = TOOLS[name]["fn"](session, **args)
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(result)})
    else:
        answer = "(stopped: the model kept calling tools past the round limit)"
    return {"answer": answer, "tool_calls": calls, "refused_tools": refused, "messages": messages}


def make_session(persona_id: str = "P1", weights: dict | None = None, **overrides) -> Session:
    personas = {p["id"]: p for p in load_yaml("personas.yaml")["personas"]}
    sc = load_yaml("scoring.yaml")
    return Session(persona={**personas[persona_id], **overrides}, weights=weights or sc["weights"],
                   assumptions=load_yaml("assumptions.yaml"), scoring=sc, comparables_cfg=load_comparables_config(),
                   resales=load_resales())


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--persona", default="P1")
    ap.add_argument("--question", default="Which option fits this household best, and why?")
    args = ap.parse_args()
    client = LLMClient()
    from src.guardrails import guarded_run
    out = guarded_run(make_session(args.persona), args.question, client)
    print(out["answer"]); print("\nguardrail status:", out["status"], out["notes"]); print("tools called:", out["tool_calls"], "| refused:", out["refused_tools"], f"| spent so far: ${client.spent():.4f}")
