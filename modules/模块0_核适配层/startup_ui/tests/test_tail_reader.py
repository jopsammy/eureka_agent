import json

from startup_ui.events import TailReader


def test_tail_reads_incrementally(tmp_path):
    p = tmp_path / "e.jsonl"
    p.write_text('{"a":1}\n', encoding="utf-8")
    reader = TailReader(p)
    assert reader.read_new() == ['{"a":1}']
    assert reader.read_new() == []


def test_tail_partial_line_waits_for_newline(tmp_path):
    p = tmp_path / "e.jsonl"
    p.write_text('{"a":1}\n{"b"', encoding="utf-8")
    reader = TailReader(p)
    assert reader.read_new() == ['{"a":1}']
    with p.open("a", encoding="utf-8") as fh:
        fh.write(':2}\n')
    assert reader.read_new() == ['{"b":2}']


def test_tail_truncation_resets(tmp_path):
    p = tmp_path / "e.jsonl"
    p.write_text('{"a":1}\n', encoding="utf-8")
    reader = TailReader(p)
    assert reader.read_new() == ['{"a":1}']
    p.write_text('{"z":9}\n', encoding="utf-8")
    assert reader.read_new() == ['{"z":9}']
    assert reader.reset_count >= 1
