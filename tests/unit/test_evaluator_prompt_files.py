"""Judge prompts: versioned artifacts exist and carry their semantics."""

from pathlib import Path

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"


def test_prompt_files_present():
    files = sorted(PROMPTS.glob("judge_*.md"))
    assert len(files) == 4
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert len(text.splitlines()) >= 10


def test_answer_rubric_forbids_verbosity_bias():
    text = (PROMPTS / "judge_answer_correctness_v1.md").read_text(encoding="utf-8")
    assert "verbosity" in text.lower()
