"""Benchmark cards: one card per registered benchmark, each naming real files."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_card_per_benchmark():
    from agent_eval_harness.registry.registry import list_benchmarks

    cards = sorted((ROOT / "docs" / "benchmarks").glob("*.md"))
    names = {c.stem for c in cards} - {"README"}
    registered = {e["name"] for e in list_benchmarks(str(ROOT / "benchmarks"))}
    assert names == registered, (names, registered)


def test_cards_reference_real_datasets():
    for card in (ROOT / "docs" / "benchmarks").glob("*.md"):
        for ds in re.findall(r"datasets/([a-z_]+)/golden.jsonl", card.read_text(encoding="utf-8")):
            assert (ROOT / "datasets" / ds / "golden.jsonl").is_file(), (card.name, ds)
