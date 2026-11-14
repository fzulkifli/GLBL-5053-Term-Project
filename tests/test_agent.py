"""Stage 8 tests with a scripted fake transport: no network, no key, no spend."""
import json

import pytest

from src import agent, llm

CFG = {**llm.load_config(), "max_tool_rounds": 2}


class Script:
    """Fake OpenRouter: returns queued responses and counts calls."""
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), 0

    def __call__(self, payload, cfg):
        self.calls += 1
        return self.responses.pop(0)


def tool_call(name, args=None, id="c1"):
    return {"choices": [{"message": {"content": None, "tool_calls": [{"id": id, "function": {"name": name, "arguments": json.dumps(args or {})}}]}}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 50}}


def final(text):
    return {"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 2000, "completion_tokens": 100}}


def client(tmp_path, transport, cfg=CFG):
    return llm.LLMClient(cfg, transport, tmp_path / "cache", tmp_path / "usage.jsonl")


def test_agent_calls_registered_tool_then_answers(tmp_path):
    t = Script(tool_call("rank_options"), final("Sembawang BTO ranks first."))
    out = agent.run_agent(agent.make_session("P1"), "Which option?", client(tmp_path, t))
    assert out["answer"] == "Sembawang BTO ranks first." and out["tool_calls"] == [("rank_options", {})] and not out["refused_tools"]
    tool_msg = json.loads(next(m for m in out["messages"] if m["role"] == "tool")["content"])
    assert tool_msg["options"][0]["name"] == "Sembawang BTO (4-room)" and tool_msg["options"][0]["meets_must_haves"]


def test_unregistered_tool_is_refused_not_run(tmp_path):
    t = Script(tool_call("delete_everything"), final("done"))
    out = agent.run_agent(agent.make_session("P1"), "q", client(tmp_path, t))
    assert out["refused_tools"] == ["delete_everything"] and out["tool_calls"] == []
    assert "not registered" in next(m for m in out["messages"] if m["role"] == "tool")["content"]


def test_runaway_tool_loop_stops(tmp_path):
    t = Script(*[tool_call("rank_options", id=f"c{i}") for i in range(5)])
    out = agent.run_agent(agent.make_session("P1"), "q", client(tmp_path, t))
    assert "round limit" in out["answer"] and t.calls == CFG["max_tool_rounds"] + 1


def test_cache_hit_costs_nothing_and_skips_network(tmp_path):
    t = Script(final("hello"))
    c = client(tmp_path, t)
    msgs = [{"role": "user", "content": "hi"}]
    first, second = c.chat(msgs), c.chat(msgs)
    assert first["_cached"] is False and second["_cached"] is True and t.calls == 1
    expected = (2000 * CFG["price_per_million_tokens"]["input"] + 100 * CFG["price_per_million_tokens"]["output"]) / 1e6
    assert c.spent() == pytest.approx(expected)
    rows = [json.loads(l) for l in (tmp_path / "usage.jsonl").read_text().splitlines()]
    assert [r["cached"] for r in rows] == [False, True] and rows[0]["prompt_tokens"] == 2000


def test_hard_ceiling_blocks_the_call(tmp_path):
    t = Script(final("never"))
    c = client(tmp_path, t, {**CFG, "budget": {"hard_ceiling_usd": 0.000001}})
    with pytest.raises(llm.BudgetExceeded):
        c.chat([{"role": "user", "content": "hi"}])
    assert t.calls == 0


def test_ceiling_counts_earlier_spend(tmp_path):
    c = client(tmp_path, Script(final("a"), final("b")), {**CFG, "budget": {"hard_ceiling_usd": 0.0045}})
    c.chat([{"role": "user", "content": "one"}])                       # costs 0.0025; worst-case of a second would exceed 0.0045
    with pytest.raises(llm.BudgetExceeded):
        c.chat([{"role": "user", "content": "two"}])


def test_key_is_read_from_env_file_without_exposing_it(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    env = tmp_path / ".env"
    assert not llm.key_available(env)
    env.write_text("OPENROUTER_API_KEY='abc123'\n")
    assert llm.read_key(env) == "abc123" and llm.key_available(env)


def test_sensitivity_tool_reports_flips():
    out = agent.tool_sensitivity(agent.make_session("P1"))
    assert out["top_option_now"] == "BTO SBW01 Sembawang" or "Sembawang BTO" in out["top_option_now"]
    assert any("discount" in f["assumption"].lower() for f in out["flip_points"])


def test_explain_option_and_unknown_name():
    s = agent.make_session("P1")
    assert agent.tool_explain_option(s, "sembawang bto (4-room)")["benchmark_confidence"] == "high"   # town 'tight' step since 2026-11-14
    assert "error" in agent.tool_explain_option(s, "Nowhere BTO")
