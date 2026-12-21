# -*- coding: utf-8 -*-
"""f43 P0 · eureka-runtime-event/v0.1 契约红先证 + 正向断言。

运行：python test_reports/f43/p0/test_runtime_events.py
退出码 0 = 全过；非 0 = 失败。纯标准库，无外部依赖，代码级时间墙由外层适配器/本脚本断言保证。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, 'modules', '模块0_核适配层'))

import runtime_events as re  # noqa: E402


def _ok(msg):
    print('PASS %s' % msg)


def _tmpdir():
    return tempfile.mkdtemp(prefix='f43p0_rt_')


def test_green_sequence():
    d = _tmpdir()
    w = re.RuntimeEventWriter(tag='dev-default', base_dir=d, current_run='run-green')
    w.start_run()
    w.chatbox_ready(ts_renderer='perf:12.3', elapsed_ms=420)
    w.emit('prewarm_step', 'kernel', 'ok', 'kernel up', ['state.kernel'], elapsed_ms=900)
    w.finish('ok', 'done')
    events = re.read_runtime_events(w.events_path)
    valid, problems = re.validate_runtime_sequence(events)
    assert valid, problems
    assert events[1]['event'] == 'chatbox_ready'
    assert events[1]['status'] == 'ok'
    assert events[1]['ts_renderer'] == 'perf:12.3'
    assert events[1]['elapsed_ms'] == 420
    assert events[-1]['terminal'] is True
    for req in re.REQUIRED_FIELDS:
        assert req in events[0], 'missing %s' % req
    _ok('green: 序列连续 + chatbox_ready 字段齐 + terminal 收口')


def test_red_broken_seq_detected():
    d = _tmpdir()
    w = re.RuntimeEventWriter(tag='t', base_dir=d, current_run='run-redseq')
    w.emit('chatbox_ready', 'chatbox', 'ok', 'x', ['p'])
    events = re.read_runtime_events(w.events_path)
    events[1]['seq'] = 99  # 反事实：破坏连续性
    valid, problems = re.validate_runtime_sequence(events)
    assert valid is False
    assert any(p.startswith('seq@1') for p in problems), problems
    _ok('red: 断开 seq 被识别（validate 非恒真）')


def test_red_invalid_status_and_event():
    d = _tmpdir()
    w = re.RuntimeEventWriter(tag='t', base_dir=d, current_run='run-redbad')
    w.start_run()
    try:
        w._base_event('chatbox_ready', 'chatbox', 'bogus', 'x', ['p'])
        raise AssertionError('非法 status 未被拒绝')
    except ValueError:
        pass
    try:
        w._base_event('not_an_event', 'p', 'ok', 'x', ['p'])
        raise AssertionError('非法 event 未被拒绝')
    except ValueError:
        pass
    n_before = len(re.read_runtime_events(w.events_path))
    assert w.emit('not_an_event', 'p', 'ok', 'x', ['p']) is None  # fail-open 返回 None
    n_after = len(re.read_runtime_events(w.events_path))
    assert n_before == n_after, '非法事件不得写盘'
    _ok('red: 非法 status/event 被拒；emit fail-open 不写盘')


def test_red_missing_required_field():
    d = _tmpdir()
    w = re.RuntimeEventWriter(tag='t', base_dir=d, current_run='run-miss')
    w.emit('chatbox_ready', 'chatbox', 'ok', 'x', ['p'])
    events = re.read_runtime_events(w.events_path)
    del events[1]['evidence_ref']
    valid, problems = re.validate_runtime_sequence(events)
    assert valid is False
    assert any('missing:evidence_ref' in p for p in problems), problems
    _ok('red: 缺必填字段被识别')


def test_terminal_idempotent():
    d = _tmpdir()
    w = re.RuntimeEventWriter(tag='t', base_dir=d, current_run='run-term')
    w.finish('ok', 'a')
    w.finish('fail', 'b')
    events = re.read_runtime_events(w.events_path)
    terminals = [e for e in events if e.get('terminal')]
    assert len(terminals) == 1, terminals
    _ok('terminal 幂等：只一条收口')


def main():
    test_green_sequence()
    test_red_broken_seq_detected()
    test_red_invalid_status_and_event()
    test_red_missing_required_field()
    test_terminal_idempotent()
    print('ALL PASS (5/5)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
