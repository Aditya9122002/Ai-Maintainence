import pytest

from maintenance_agent.agent import MAX_STEPS, build_graph, run_loop, share_evidence
from maintenance_agent.versions import MAX_EVIDENCE

ANSWER = {"answer": "the pump", "found": "yes", "sources": ["records", "made up"]}


def go(tool, text="q"):
    return {"tool": tool, "input": text}


def in_langgraph(llm, tools, question):
    return build_graph(llm, tools).invoke({"question": question})["result"]


# Both versions of the agent must behave the same, so every test runs on both.
@pytest.fixture(params=[run_loop, in_langgraph], ids=["loop", "langgraph"])
def run(request):
    return request.param


def test_uses_tools_then_answers_and_drops_invented_sources(run, fake_llm):
    llm = fake_llm(go("query_records"), go("finish"), ANSWER)
    result = run(llm, {"query_records": lambda q: "[records] flow is 62%"}, "Why?")
    assert result.answer == "the pump"
    assert result.sources == ["records"]
    assert [s["tool"] for s in result.steps] == ["query_records"]


def test_stops_at_the_step_limit(run, fake_llm):
    choices = [go("query_records", f"q{n}") for n in range(MAX_STEPS)]
    result = run(fake_llm(*choices, ANSWER), {"query_records": lambda q: "[records] x"}, "Why?")
    assert len(result.steps) == MAX_STEPS


def test_stops_when_it_repeats_itself(run, fake_llm):
    llm = fake_llm(go("query_records"), go("query_records"), ANSWER)
    assert len(run(llm, {"query_records": lambda q: "[records] x"}, "Why?").steps) == 1


def test_a_broken_tool_does_not_stop_the_answer(run, fake_llm):
    def broken(_):
        raise ConnectionError("down")

    llm = fake_llm(go("query_records"), go("finish"), ANSWER)
    result = run(llm, {"query_records": broken}, "Why?")
    assert "unavailable" in result.evidence


def test_long_evidence_cannot_push_out_other_evidence():
    shared = share_evidence(["a" * 50_000, "[records] short"])
    assert "[records] short" in shared
    assert len(shared) <= MAX_EVIDENCE + 1
