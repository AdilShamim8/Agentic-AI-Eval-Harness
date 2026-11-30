"""Claims: _count_lines is byte-level — CRLF and missing trailing newline safe."""

from agent_eval_harness.reporting.claims import _count_lines


def test_lf_and_crlf_count_identically(tmp_path):
    lf = tmp_path / "a.jsonl"
    crlf = tmp_path / "b.jsonl"
    lf.write_bytes(b"one\ntwo\nthree\n")
    crlf.write_bytes(b"one\r\ntwo\r\nthree\r\n")
    assert _count_lines(lf) == _count_lines(crlf) == 3


def test_no_trailing_newline_and_empty(tmp_path):
    p = tmp_path / "c.txt"
    p.write_bytes(b"a\nb")
    assert _count_lines(p) == 2
    p.write_bytes(b"")
    assert _count_lines(p) == 0
