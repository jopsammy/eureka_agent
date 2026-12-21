# -*- coding: utf-8 -*-
"""f26 C9：段栈落盘 sink 机械断言（含红先证两跑）。

运行：
    cd D:\\eureka_agent; python -m pytest modules/模块0_核适配层/test_prompt_segment_sink.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_prompt_segment_sink.py -q -k red_first
"""

import os

import pytest

from 模块0_核适配层 import u0_prompt_segment_sink as sink
from 模块0_核适配层.prompt_segments.command_discipline import (
    COMMAND_DISCIPLINE_TEXT,
    MADNESS_DISCIPLINE_TEXT,
)

SAGE, COMMAND, FRENZY = "常规档", "指挥档", "狂奔档"


def test_sink_seed_file_exists_in_repo():
    assert sink.ACTIVE_SEGMENT_PATH.is_file(), sink.ACTIVE_SEGMENT_PATH
    assert sink.read_active_segment() == ""


def test_sink_command_mode_writes_discipline_segment(tmp_path):
    target = tmp_path / "active.md"
    text = sink.write_active_segment(COMMAND, path=target)
    assert text == COMMAND_DISCIPLINE_TEXT
    assert target.read_text(encoding="utf-8") == COMMAND_DISCIPLINE_TEXT
    assert "委派逐项攻坚" in text


def test_sink_frenzy_mode_writes_madness_discipline_segment(tmp_path):
    target = tmp_path / "active.md"
    text = sink.write_active_segment(FRENZY, path=target)
    assert text == MADNESS_DISCIPLINE_TEXT
    assert target.read_text(encoding="utf-8") == MADNESS_DISCIPLINE_TEXT
    assert "疯狂模式行为纪律" in text
    assert "不得向人类提问或对齐" in text
    assert "G0-zero-mask-meta-discipline-ritual" in text


def test_sink_sage_mode_writes_empty_file(tmp_path):
    target = tmp_path / "active.md"
    text = sink.write_active_segment(SAGE, path=target)
    assert text == ""
    assert target.is_file()
    assert target.read_bytes() == b""


def test_sink_atomic_no_tmp_leftover(tmp_path):
    target = tmp_path / "active.md"
    sink.write_active_segment(COMMAND, path=target)
    sink.write_active_segment(SAGE, path=target)
    assert [p.name for p in tmp_path.iterdir()] == ["active.md"]


def test_sink_ensure_creates_missing_file(tmp_path):
    target = tmp_path / "nested" / "active.md"
    assert not target.exists()
    returned = sink.ensure_active_segment_file(path=target)
    assert returned == target
    assert target.read_bytes() == b""


def test_sink_unknown_mode_writes_empty_not_raises(tmp_path):
    target = tmp_path / "active.md"
    assert sink.write_active_segment("未知档位", path=target) == ""
    assert target.read_bytes() == b""


_RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"
_red = pytest.mark.skipif(
    not _RED_FIRST,
    reason="红先证反事实断言：仅在 F26_RED_FIRST=1 时运行，期望 AssertionError",
)


@_red
def test_red_first_sage_expects_non_empty(tmp_path):
    assert sink.write_active_segment(SAGE, path=tmp_path / "a.md") != ""


@_red
def test_red_first_command_expects_empty(tmp_path):
    assert sink.write_active_segment(COMMAND, path=tmp_path / "b.md") == ""


@_red
def test_red_first_frenzy_expects_empty(tmp_path):
    assert sink.write_active_segment(FRENZY, path=tmp_path / "c.md") == ""
