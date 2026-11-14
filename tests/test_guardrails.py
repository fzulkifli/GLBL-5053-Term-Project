"""Stage 9 tests: number-fidelity check, sparse-data refusal, flagged answers. No network, no spend."""
import json

from src import agent, guardrails as g
from tests.test_agent import Script, client, final, tool_call

P1_ANSWER = ("Sembawang BTO (4-room) ranks first. Estimated price $403,000 (38% discount; band $383,500 to $435,500), "
             "cash needed $50,750, $1,371 monthly, 34 months wait, 99 years lease, score 0.551.")   # figures updated 2026-11-14 (discount 0.38, annex wait 34 months)
P2_BAD = "Bedok resale ranks first. Cash needed $49,179 against $80,000 savings. The household will have $30,821 remaining savings."


def rank_results(pid):
    return [agent.tool_rank_options(agent.make_session(pid))]


def test_grounded_answer_has_no_unverified_numbers():
    assert g.unverified_numbers(P1_ANSWER, rank_results("P1")) == []


def test_invented_number_is_caught():
    """The live P2 run produced $30,821, which is savings minus cash needed: arithmetic no tool returned."""
    assert g.unverified_numbers(P2_BAD, rank_results("P2")) == [30821.0]


def test_suffixes_and_words_do_not_fool_the_parser():
    assert g._numbers_in("$396k, 30%, 1.2 million, 42 months, 1,346 monthly") == [396000.0, 30.0, 1200000.0, 42.0, 1346.0]


def test_rounding_and_percent_forms_are_accepted():
    assert g.unverified_numbers("about $396k with a 30% discount", [{"price": 395500, "d": 0.30}]) == []
    assert g.unverified_numbers("a 35% discount", [{"d": 0.30}]) == [35.0]


def test_guarded_run_flags_invented_figure(tmp_path):
    t = Script(tool_call("rank_options"), final(P2_BAD))
    out = g.guarded_run(agent.make_session("P2"), "q", client(tmp_path, t))
    assert out["status"] == "flagged" and out["unverified_numbers"] == [30821.0]
    assert "Check before relying" in out["answer"]


def test_guarded_run_passes_grounded_answer(tmp_path):
    t = Script(tool_call("rank_options"), final(P1_ANSWER))
    out = g.guarded_run(agent.make_session("P1"), "q", client(tmp_path, t))
    assert out["status"] == "ok" and out["answer"] == P1_ANSWER


def test_answer_without_any_tool_call_is_flagged(tmp_path):
    out = g.guarded_run(agent.make_session("P1"), "q", client(tmp_path, Script(final("A flat costs $500,000."))))
    assert out["status"] == "flagged" and "without calling any tool" in out["notes"][0]


def test_sparse_data_is_refused_before_any_llm_call(tmp_path, monkeypatch):
    s = agent.make_session("P1")
    monkeypatch.setattr(agent.Session, "ranked", lambda self: [{"price": None}, {"price": None}])
    t = Script(final("never"))
    out = g.guarded_run(s, "q", client(tmp_path, t))
    assert out["status"] == "refused" and t.calls == 0
