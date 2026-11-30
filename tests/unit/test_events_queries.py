"""EventRecorder queries: by_kind / for_case / counts agree with emits."""

from agent_eval_harness.observability.events import EventRecorder


def test_queries():
    rec = EventRecorder("run-q")
    rec.emit("agent_step", {"n": 1}, phase="agent", case_id="c1")
    rec.emit("tool_call", {"t": "search"}, phase="agent", case_id="c1")
    rec.emit("agent_step", {"n": 2}, phase="agent", case_id="c2")
    assert [e.case_id for e in rec.by_kind("agent_step")] == ["c1", "c2"]
    assert len(rec.for_case("c1")) == 2
    assert rec.counts() == {"agent_step": 2, "tool_call": 1}


def test_empty_recorder_queries():
    rec = EventRecorder("run-empty")
    assert rec.by_kind("x") == []
    assert rec.for_case("y") == []
    assert rec.counts() == {}
    assert rec.run_id == "run-empty"
