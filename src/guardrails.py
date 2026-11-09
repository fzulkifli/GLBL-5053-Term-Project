"""Stage 9: guardrails around the LLM explainer. Deterministic checks; no extra LLM calls.

1. Number fidelity: every figure in the answer must match a number the tools returned (within rounding).
   Anything else is reported as unverified (the live run on P2 produced "$30,821 remaining savings", which no tool returned).
2. Sparse data: if the tools have no usable price for any option, or the top option rests on low-confidence comparables,
   refuse (before any LLM call) or add a caveat.
3. No tool call: an answer given without calling any tool cannot be grounded, so it is flagged.

`guarded_run` returns the agent output plus `status` ("ok", "flagged", "refused"), `unverified_numbers` and `notes`.
"""
import json
import re

from src.agent import Session, run_agent

NUM = re.compile(r"(?<![\w.])\$?\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s?(million|k|m|%)?(?![A-Za-z])", re.I)
REL_TOL = 0.006   # 0.6%: allows "$395,500" vs 395499.7 and "$396k" vs 395500; far tighter than any real invention


def _numbers_in(text: str) -> list[float]:
    out = []
    for m in NUM.finditer(text):
        v = float((m.group(1) + (m.group(2) or "")).replace(",", ""))
        suf = (m.group(3) or "").lower()
        out.append(v * 1000 if suf == "k" else v * 1e6 if suf in ("m", "million") else v)
    return out


def tool_numbers(tool_results: list[dict]) -> set[float]:
    """Every number in the tool outputs, including those inside strings (option names, flip descriptions)."""
    found: set[float] = set()

    def walk(x):
        if isinstance(x, bool) or x is None:
            return
        if isinstance(x, (int, float)):
            found.add(float(x))
        elif isinstance(x, str):
            found.update(_numbers_in(x))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for r in tool_results:
        walk(r)
    return found


def _supported(v: float, known: set[float]) -> bool:
    for k in known:
        if k == v or (k and abs(v - k) <= REL_TOL * abs(k)):
            return True
        if k and abs(v - k * 100) <= REL_TOL * abs(k * 100):      # 0.30 reported as "30%"
            return True
    return False


def unverified_numbers(answer: str, tool_results: list[dict]) -> list[float]:
    """Figures in the answer that no tool returned. """
    known = tool_numbers(tool_results)
    return [v for v in _numbers_in(answer) if not _supported(v, known)]


def tool_outputs(messages: list[dict]) -> list[dict]:
    out = []
    for m in messages:
        if m.get("role") == "tool":
            try:
                out.append(json.loads(m["content"]))
            except (json.JSONDecodeError, TypeError):
                pass
    return out


def sparse_data_check(session: Session) -> str | None:
    """Return a refusal reason if no option has a usable price, else None."""
    ranked = session.ranked()
    if not ranked or all(r.get("price") is None for r in ranked):
        return "No option has enough comparable resale sales to give a price benchmark, so I can't responsibly explain a ranking."
    return None


def guarded_run(session: Session, question: str, client=None) -> dict:
    refusal = sparse_data_check(session)
    if refusal:
        return {"answer": refusal, "status": "refused", "unverified_numbers": [], "notes": ["sparse data"], "tool_calls": [], "refused_tools": [], "messages": []}
    out = run_agent(session, question, client)
    results = tool_outputs(out["messages"])
    notes, bad = [], []
    if not out["tool_calls"]:
        notes.append("the model answered without calling any tool, so none of its figures are grounded")
    else:
        bad = unverified_numbers(out["answer"], results)
        if bad:
            notes.append("figures not returned by any tool: " + ", ".join(f"{v:,.0f}" if v >= 100 else f"{v:g}" for v in bad))
    ranked = session.ranked()
    if ranked and ranked[0].get("bench_confidence") == "low":
        notes.append("the top option rests on a low-confidence benchmark (few comparables)")
    status = "flagged" if (bad or not out["tool_calls"]) else "ok"
    if status == "flagged":
        out["answer"] += "\n\n⚠️ Check before relying on this: " + "; ".join(notes) + ". The ranking table above is the authoritative result."
    return {**out, "status": status, "unverified_numbers": bad, "notes": notes}
