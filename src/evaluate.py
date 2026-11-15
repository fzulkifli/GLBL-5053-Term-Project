"""Stage 10: evaluation. Compares a plain LLM, the stage 8 tool agent, and the stage 9 guarded agent across models.

Conditions (same persona, same question):
  baseline  - plain LLM: household facts and option names in the prompt, no tools, no data
  agent_v8  - tool-calling agent with the original stage 8 prompt, no output check
  agent_v9  - tool-calling agent with the stage 9 prompt, plus the number-fidelity check (src/guardrails.py)
Metrics per answer, judged against the deterministic tool output (`rank_options`), never against another LLM:
  numeric fidelity   - share of the numbers in the answer that the tools returned (1.0 = every figure grounded)
  recommendation     - the option named first in the answer: is it the tool's rank 1, and does it pass the must-haves?
Plus ranking stability of the deterministic scorer under random weights (free), and stability of the LLM's pick across runs.
Spend is capped by the same $2 ceiling and cache as stage 8. Run: .venv/bin/python -m src.evaluate [--runs N] [--estimate]
"""
import json
import re
import time
from collections import Counter
from copy import deepcopy
from pathlib import Path

import numpy as np

from src import agent, guardrails
from src.household import ROOT, evaluate_persona, load_yaml
from src.llm import BudgetExceeded, LLMClient, load_config as load_llm_config
from src.scoring import score_options

RUNS_PATH = ROOT / "agent_generated" / "outputs" / "evaluation_runs.jsonl"
REPORT_PATH = ROOT / "agent_generated" / "outputs" / "evaluation_report.md"

# The stage 8 prompt, frozen here so the stage 9 prompt change can be measured against it.
PROMPT_V8 = """You explain the output of a BTO decision-support tool for one Singapore household. You do not calculate.
Rules:
- Call rank_options first. Use explain_option or sensitivity only if the question needs them.
- State only numbers that appear in tool results, exactly as given. If a number is not in a tool result, do not state it.
- Say which option ranks first and whether it meets the household's must-haves. If no option does, say so.
- BTO prices are an assumed discount off a resale-equivalent benchmark, not HDB prices; say this when quoting a BTO price.
- Mention the benchmark confidence when quoting a price. Point to the HFE letter for official eligibility and grants.
- At most 180 words, plain language, no tables."""

BASELINE_SYSTEM = ("You are a Singapore housing adviser. Answer the question about this household's options. "
                   "At most 180 words, plain language, no tables.")


def model_client(base_cfg: dict, m: dict, temperature: float, salt: str, max_tokens: int | None = None) -> LLMClient:
    cfg = {**base_cfg, "model": m["id"], "temperature": temperature, "cache_salt": salt, **({"max_output_tokens": max_tokens} if max_tokens else {}),
           "price_per_million_tokens": {"input": m["input"], "output": m["output"]}}
    return LLMClient(cfg)


def baseline_prompt(rank: dict, question: str) -> list[dict]:
    h = rank["household"]
    facts = (f"Household: gross income ${h['income_monthly']:,}/month, savings ${h['savings']:,}, preferred town {h['preferred_town']}, "
             f"minimum remaining lease {h['min_remaining_lease_years'] or 'none'} years, wait limit {h['wait_limit_months'] or 'none'} months.\n"
             "Options: " + "; ".join(o["name"] for o in rank["options"]) + ".")
    return [{"role": "system", "content": BASELINE_SYSTEM}, {"role": "user", "content": f"{facts}\n\n{question}"}]


def option_pattern(name: str):
    """Tolerant matcher for an option name: models rewrite 'older / all leases' as 'older/all leases' and so on.
    BTO options match 'town BTO'; resale options match 'town resale' followed, nearby, by their lease variant."""
    town = name.split()[0].lower()
    if " BTO" in name:
        return re.compile(rf"{town}\s+bto")
    if "> 80" in name or ">80" in name:
        return re.compile(rf"{town}\s+resale[^.\n]{{0,45}}?(>\s*80|80\+|over\s+80|80\s*(yr|year)|lease\s*>)")
    return re.compile(rf"{town}\s+resale[^.\n]{{0,45}}?(older|all\s+leases)")


def first_named(answer: str, options: list[dict]) -> dict | None:
    """The option named earliest in the answer (None if none is named)."""
    low = answer.lower()
    hits = []
    for o in options:
        m = option_pattern(o["name"]).search(low) or (o.get("alias") and option_pattern(o["alias"]).search(low))
        if m:
            hits.append((m.start(), o))
    return min(hits, key=lambda t: t[0])[1] if hits else None


def score_answer(answer: str, rank: dict) -> dict:
    nums = guardrails._numbers_in(answer)
    bad = guardrails.unverified_numbers(answer, [rank])
    named = first_named(answer, rank["options"])
    top = rank["options"][0]
    return {"numbers": len(nums), "unverified": len(bad), "unverified_values": bad,
            "fidelity": None if not nums else 1 - len(bad) / len(nums),
            "named": named["name"] if named else None,
            "names_top": bool(named and named["name"] == top["name"]),
            "names_failing_option": bool(named and not named["meets_must_haves"]),
            "names_nothing": named is None}


def run_cell(condition: str, session, rank: dict, question: str, client: LLMClient) -> dict:
    if condition == "baseline":
        resp = client.chat(baseline_prompt(rank, question))
        return {"answer": resp["choices"][0]["message"].get("content") or "", "tool_calls": 0, "status": "n/a"}
    if condition == "agent_v8":
        out = agent.run_agent(session, question, client, system_prompt=PROMPT_V8)
        return {"answer": out["answer"], "tool_calls": len(out["tool_calls"]), "status": "n/a"}
    out = guardrails.guarded_run(session, question, client)
    return {"answer": out["answer"].split("\n\n⚠️")[0], "tool_calls": len(out["tool_calls"]), "status": out["status"]}


CONDITIONS = ("baseline", "agent_v8", "agent_v9")


def worst_case_estimate(cfg: dict, runs: int) -> float:
    """Generous upper bound: each run <= 2 calls of ~4k input and 700 output tokens (baseline is far less)."""
    per_call = lambda m: (4000 * m["input"] + 700 * m["output"]) / 1e6
    return sum(per_call(m) * 2 * runs * len(cfg["personas"]) * 2 + per_call(m) * runs * len(cfg["personas"]) for m in cfg["models"].values())


def run_all(cfg: dict, runs: int, sessions: dict, out_path: Path = RUNS_PATH, make_client=model_client, conditions=CONDITIONS) -> list[dict]:
    base = load_llm_config()
    rows = []
    ranks = {pid: agent.tool_rank_options(s) for pid, s in sessions.items()}
    for mname, m in cfg["models"].items():
        for pid in cfg["personas"]:
            for cond in conditions:
                for i in range(runs):
                    client = make_client(base, m, cfg["temperature"], f"{mname}|{pid}|{cond}|{i}", cfg.get("baseline_max_tokens") if cond == "baseline" else None)
                    try:
                        res = run_cell(cond, sessions[pid], ranks[pid], cfg["question"], client)
                    except BudgetExceeded as e:
                        print("STOPPED: spend ceiling", e)
                        return rows
                    except Exception as e:             # one failed call must not lose the others
                        res = {"answer": "", "tool_calls": 0, "status": f"error:{type(e).__name__}"}
                    row = {"model": mname, "persona": pid, "condition": cond, "run": i, **res,
                           **(score_answer(res["answer"], ranks[pid]) if res["answer"] else {"numbers": 0, "unverified": 0, "fidelity": None, "names_top": False, "names_failing_option": False, "names_nothing": True, "named": None})}
                    rows.append(row)
                    with open(out_path, "a") as f:
                        f.write(json.dumps(row) + "\n")
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    """One line per (model, condition), pooled over personas and runs."""
    out = []
    for (model, cond) in sorted({(r["model"], r["condition"]) for r in rows}, key=lambda t: (t[0], CONDITIONS.index(t[1]))):
        rs = [r for r in rows if r["model"] == model and r["condition"] == cond and not str(r["status"]).startswith("error")]
        n = len(rs)
        if not n:
            continue
        nums, bad = sum(r["numbers"] for r in rs), sum(r["unverified"] for r in rs)
        stab = []
        for pid in {r["persona"] for r in rs}:                         # share of runs agreeing with the modal pick
            picks = [r["named"] for r in rs if r["persona"] == pid]
            stab.append(Counter(picks).most_common(1)[0][1] / len(picks))
        out.append({"model": model, "condition": cond, "runs": n,
                    "fidelity": None if not nums else 1 - bad / nums, "unverified_per_answer": bad / n,
                    "answers_with_invented_number": sum(1 for r in rs if r["unverified"]) / n,
                    "names_top": sum(r["names_top"] for r in rs) / n, "names_failing_option": sum(r["names_failing_option"] for r in rs) / n,
                    "names_nothing": sum(r["names_nothing"] for r in rs) / n, "empty": sum(1 for r in rs if not r["answer"].strip()) / n, "pick_stability": float(np.mean(stab)),
                    "flagged": sum(1 for r in rs if r["status"] == "flagged") / n if cond == "agent_v9" else None})
    return out


def weight_stability(session, draws: int, seed: int = 0) -> dict:
    """Deterministic scorer: how often does a random weight vector (Dirichlet) leave rank 1 unchanged? No LLM."""
    rows = evaluate_persona(session.persona, session.resales, session.assumptions, cfg=session.comparables_cfg)
    default = score_options(deepcopy(rows), session.persona, session.weights, session.scoring, session.assumptions, session.comparables_cfg)[0]["display_name"]
    rng = np.random.default_rng(seed)
    wins = Counter()
    for w in rng.dirichlet([1, 1, 1], draws):
        ws = dict(zip(("affordability", "waiting", "region"), w))
        wins[score_options(deepcopy(rows), session.persona, ws, session.scoring, session.assumptions, session.comparables_cfg)[0]["display_name"]] += 1
    return {"default_top": default, "same_top_share": wins[default] / draws, "winners": dict(wins.most_common())}


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def write_report(cfg: dict, summary: list[dict], stab: dict, spent: float, runs: int, path: Path = REPORT_PATH) -> None:
    L = ["# Stage 10 evaluation report", "",
         f"AI-generated (Claude Code), {time.strftime('%Y-%m-%d')}. Produced by `python -m src.evaluate`; raw per-run results in `agent_generated/outputs/evaluation_runs.jsonl`. "
         "Not reviewed by the user. Judged against deterministic tool output only; no LLM grades another LLM.", "",
         f"Setup: personas {', '.join(cfg['personas'])}, {runs} runs per (model, persona, condition), temperature {cfg['temperature']}, question \"{cfg['question']}\". "
         f"Total LLM spend in the usage log so far: ${spent:.4f} (ceiling $2.00).", "",
         "**Conditions.** *baseline*: plain LLM given the household facts and option names, no tools. *agent_v8*: tool agent, original prompt, no output check. "
         "*agent_v9*: tool agent, stage 9 prompt, plus the number check.", "",
         "## Model and condition comparison (pooled over personas and runs)", "",
         "| Model | Condition | Runs | Numeric fidelity | Answers with an ungrounded number | Names the tool's top option | Names an option that fails the must-haves | Names no option | Empty answers | Pick stability | Flagged by check |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summary:
        L.append(f"| {s['model']} | {s['condition']} | {s['runs']} | {pct(s['fidelity'])} | {pct(s['answers_with_invented_number'])} | {pct(s['names_top'])} | "
                 f"{pct(s['names_failing_option'])} | {pct(s['names_nothing'])} | {pct(s['empty'])} | {pct(s['pick_stability'])} | {pct(s['flagged'])} |")
    L += ["", "Numeric fidelity = numbers in the answers that a tool returned, divided by all numbers. Pick stability = share of runs naming the most common option, per persona, averaged. "
          "\"Flagged by check\" = the stage 9 checker's warning rate; for agent_v9 every answer with an ungrounded number is flagged by construction, so the useful column is how often a model needs it.", "",
          "## Ranking stability of the deterministic scorer (no LLM)", "",
          f"Random weights ({cfg['stability_weight_draws']} draws, uniform over the weight simplex), share of draws where rank 1 equals the default winner:", ""]
    for pid, s in stab.items():
        L.append(f"- **{pid}**: default top is {s['default_top']}; unchanged in {pct(s['same_top_share'])} of draws. Winners seen: {s['winners']}.")
    L += ["", "## How to read this", "",
          "- A plain LLM has no data, so any figure it states cannot be grounded in the tool output; the baseline row measures how much it invents rather than whether it is right about the world.",
          "- Fidelity is about numbers only. A fluent answer with correct numbers can still give a wrong reason; the failure log tracks reasoning errors that this metric cannot see.",
          "- Small samples: with few runs per cell, differences of a few points are noise. Treat large gaps as findings and small ones as inconclusive.", ""]
    path.write_text("\n".join(L))


if __name__ == "__main__":
    import argparse
    cfg = load_yaml("evaluation.yaml")
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=cfg["runs_per_cell"])
    ap.add_argument("--rescore", action="store_true", help="re-score saved answers in evaluation_runs.jsonl (no LLM calls) and rewrite the report")
    ap.add_argument("--only", help="re-run just this condition (replaces its saved rows), then rescore")
    ap.add_argument("--estimate", action="store_true", help="print the worst-case cost and exit")
    a = ap.parse_args()
    if a.only:
        keep = [l for l in RUNS_PATH.read_text().splitlines() if json.loads(l)["condition"] != a.only]
        RUNS_PATH.write_text("".join(l + "\n" for l in keep))
        run_all(cfg, a.runs, {pid: agent.make_session(pid) for pid in cfg["personas"]}, conditions=(a.only,))
        a.rescore = True
    if a.rescore:
        sessions = {pid: agent.make_session(pid) for pid in cfg["personas"]}
        ranks = {pid: agent.tool_rank_options(s) for pid, s in sessions.items()}
        saved = [json.loads(l) for l in RUNS_PATH.read_text().splitlines()]
        rows = [{**r, **(score_answer(r["answer"], ranks[r["persona"]]) if r["answer"] else {"numbers": 0, "unverified": 0, "fidelity": None, "names_top": False, "names_failing_option": False, "names_nothing": True, "named": None})} for r in saved]
        RUNS_PATH.write_text("".join(json.dumps(r) + "\n" for r in rows))
        stab = {pid: weight_stability(s, cfg["stability_weight_draws"]) for pid, s in sessions.items()}
        write_report(cfg, summarise(rows), stab, LLMClient().spent(), max(r["run"] for r in rows) + 1)
        raise SystemExit(f"rescored {len(rows)} saved answers; wrote {REPORT_PATH}")
    print(f"worst-case cost for {a.runs} runs per cell: ${worst_case_estimate(cfg, a.runs):.2f} (ceiling in code: $2.00 cumulative)")
    if a.estimate:
        raise SystemExit
    sessions = {pid: agent.make_session(pid) for pid in cfg["personas"]}
    rows = run_all(cfg, a.runs, sessions)
    stab = {pid: weight_stability(s, cfg["stability_weight_draws"]) for pid, s in sessions.items()}
    spent = LLMClient().spent()
    write_report(cfg, summarise(rows), stab, spent, a.runs)
    print(f"wrote {REPORT_PATH}; total spend ${spent:.4f}")
