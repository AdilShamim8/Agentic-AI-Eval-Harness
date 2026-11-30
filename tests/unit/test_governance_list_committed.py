"""Governance: the committed main baseline is attributed and listed."""

from pathlib import Path

from agent_eval_harness.regression.governance import list_baselines

BASES = str(Path(__file__).resolve().parents[2] / "evals" / "baselines")


def test_main_listed_with_author():
    entries = list_baselines(BASES)
    main = next(e for e in entries if e["name"] == "main")
    assert main["author"]  # attribution present (the drift agent-eval claims caught)
    assert main["run_id"]
    assert main["benchmark"] == "react_basic"
    assert abs(main["pass_rate"] - 50 / 56) < 1e-6  # 50/56, rounded to 6dp by the listing
