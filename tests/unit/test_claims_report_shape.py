"""Claims: report shape — every claim carries id/claim/expected/actual/ok."""

from agent_eval_harness.reporting.claims import build_claims_report


def test_report_shape():
    rep = build_claims_report(collect=False)
    assert set(rep) == {"claims", "summary"}
    assert set(rep["summary"]) == {"verified", "failed", "total"}
    assert rep["summary"]["failed"] == 0
    ids = [c["id"] for c in rep["claims"]]
    assert len(ids) == len(set(ids)) == rep["summary"]["total"]
    for c in rep["claims"]:
        assert set(c) == {"id", "claim", "expected", "actual", "ok"}
        assert c["ok"] and c["claim"] and c["expected"] and c["actual"]
