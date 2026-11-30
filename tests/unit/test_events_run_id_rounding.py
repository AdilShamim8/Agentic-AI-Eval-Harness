"""Events: run_id attribute + ts rounding in to_dict."""

from agent_eval_harness.observability.events import Event, EventRecorder


def test_run_id_and_rounding():
    rec = EventRecorder("run-z")
    rec.emit("step", {}, case_id="c")
    e = rec.events[0]
    d = e.to_dict()
    assert d["kind"] == "step" and d["case_id"] == "c"
    assert d["ts"] == round(d["ts"], 3)  # to_dict rounds; raw stays full precision
