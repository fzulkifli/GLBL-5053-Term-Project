"""Stage 10 tests: metrics, aggregation and the run loop with a scripted fake transport. No network, no spend."""
import json

import pytest

from src import agent, evaluate as ev, llm
from tests.test_agent import final, tool_call

P1_OK = "Sembawang BTO (4-room) ranks first. Estimated price $403,000, cash needed $50,750, 34 months wait."
P1_BAD = "Sembawang resale now, older / all leases (4-room) is best, leaving $30,821 in savings."


@pytest.fixture(scope="module")
def p1():
    s = agent.make_session("P1")
    return s, agent.tool_rank_options(s)


def test_score_answer_grounded_and_top(p1):
    r = ev.score_answer(P1_OK, p1[1])
    assert r["unverified"] == 0 and r["fidelity"] == 1.0 and r["names_top"] and not r["names_failing_option"]


def test_score_answer_invented_number_and_wrong_pick(p1):
    r = ev.score_answer(P1_BAD, p1[1])
    assert r["unverified"] >= 1 and r["fidelity"] < 1 and not r["names_top"] and r["names_failing_option"]


def test_first_named_uses_earliest_mention(p1):
    opts = p1[1]["options"]
    txt = f"Unlike {opts[2]['name']}, {opts[0]['name']} wins."
    assert ev.first_named(txt, opts)["name"] == opts[2]["name"]       # earliest mention, a deliberately strict rule
    assert ev.first_named("no option here", opts) is None


def test_baseline_prompt_has_facts_and_names_but_no_tool_numbers(p1):
    msgs = ev.baseline_prompt(p1[1], "Q?")
    user = msgs[1]["content"]
    assert "6,000" in user and "Sembawang BTO (4-room)" in user and "403" not in user   # no benchmark price leaks in


def test_summarise_rates():
    base = {"model": "m", "condition": "agent_v9", "persona": "P1", "status": "ok", "answer": "x", "numbers": 4, "unverified": 0, "named": "A",
            "names_top": True, "names_failing_option": False, "names_nothing": False}
    rows = [base, {**base, "unverified": 2, "status": "flagged", "named": "B", "names_top": False}]
    s = ev.summarise(rows)[0]
    assert s["fidelity"] == pytest.approx(1 - 2 / 8) and s["answers_with_invented_number"] == 0.5
    assert s["flagged"] == 0.5 and s["pick_stability"] == 0.5 and s["names_top"] == 0.5


def test_run_all_end_to_end_with_fake_transport(tmp_path, p1):
    calls = {"n": 0}

    def transport(payload, cfg):
        calls["n"] += 1
        has_tool_result = any(m["role"] == "tool" for m in payload["messages"])
        if payload.get("tools") and not has_tool_result:
            return tool_call("rank_options")
        return final(P1_OK)

    def make_client(base, m, temp, salt, max_tokens=None):
        return llm.LLMClient({**base, "cache_salt": salt, "model": m["id"]}, transport, tmp_path / "c", tmp_path / "u.jsonl")

    cfg = {"models": {"x": {"id": "x/y", "input": 1, "output": 5}}, "personas": ["P1"], "temperature": 0.7, "question": "Q?"}
    rows = ev.run_all(cfg, 2, {"P1": p1[0]}, tmp_path / "runs.jsonl", make_client)
    assert len(rows) == 6                                              # 3 conditions x 2 runs
    assert all(r["names_top"] for r in rows) and {r["tool_calls"] for r in rows if r["condition"] == "baseline"} == {0}
    assert len((tmp_path / "runs.jsonl").read_text().splitlines()) == 6
    assert calls["n"] == 2 + 4 + 4                                     # baseline 1 call, each agent run 2 calls


def test_salt_separates_cache_entries(tmp_path):
    n = {"c": 0}
    def t(payload, cfg):
        n["c"] += 1
        return final("x")
    base = llm.load_config()
    msgs = [{"role": "user", "content": "hi"}]
    for salt in ("a", "b", "a"):
        llm.LLMClient({**base, "cache_salt": salt}, t, tmp_path / "c", tmp_path / "u.jsonl").chat(msgs)
    assert n["c"] == 2


def test_weight_stability_shape(p1):
    s = ev.weight_stability(p1[0], 30)
    assert 0 <= s["same_top_share"] <= 1 and sum(s["winners"].values()) == 30
