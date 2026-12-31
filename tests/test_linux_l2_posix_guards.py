# -*- coding: utf-8 -*-
"""2026-12-29 review #43 单测：start_dev._kill_tree 的 pid<=0 守卫 / POSIX 返回值语义 /
批量 deadline；kill_eureka_dev 的 psutil 入口 gate 与假成功修复。"""
from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import start_dev  # noqa: E402
import kill_eureka_dev  # noqa: E402

_ON_WINDOWS = os.name == "nt"


def test_kill_tree_pid_zero_returns_false(monkeypatch):
    # POSIX: os.kill(0, SIGTERM) 会打整个进程组 —— 必须拒绝
    called = []
    monkeypatch.setattr(os, "kill", lambda pid, sig: called.append((pid, sig)))
    assert start_dev._kill_tree(0) is False
    assert start_dev._kill_tree(-5) is False
    assert called == [], f"pid<=0 不得发信号: {called}"


@pytest.mark.skipif(_ON_WINDOWS, reason="POSIX branch")
def test_kill_tree_posix_false_when_no_target_signalable(monkeypatch):
    # 全部 os.kill 都失败 → 返回值必须 False（旧实现恒 True）
    def boom(pid, sig):
        raise ProcessLookupError()
    monkeypatch.setattr(os, "kill", boom)
    assert start_dev._kill_tree(999999) is False


@pytest.mark.skipif(_ON_WINDOWS, reason="POSIX branch")
def test_kill_pids_batch_shares_one_deadline(monkeypatch):
    # 批量：所有 pid 均「仍在」 → 只应等待一个 deadline（不按 PID 数线性放大）
    seen_kill = []
    monkeypatch.setattr(os, "kill", lambda pid, sig: seen_kill.append((pid, sig)))
    import time as _t
    t0 = _t.time()
    ok = start_dev._kill_pids([111, 222, 333], force=True, deadline_s=0.1)
    dt = _t.time() - t0
    assert ok is True
    assert dt < 0.6, f"批量等待应共享一个 0.1s deadline，实际 {dt:.2f}s"
    assert sum(1 for _, s in seen_kill if s == 15) == 3
    assert sum(1 for _, s in seen_kill if s == 9) == 3


def test_port_owner_unknown_sentinel_distinct_from_none(monkeypatch):
    if _ON_WINDOWS:
        pytest.skip("POSIX branch")
    # psutil 缺席 → PortOwnerUnknown（不是 None）
    monkeypatch.setitem(sys.modules, "psutil", None)
    got = start_dev.port_owner(12345)
    assert isinstance(got, start_dev.PortOwnerUnknown)


@pytest.mark.skipif(_ON_WINDOWS, reason="POSIX branch")
def test_kill_eureka_dev_psutil_missing_exits_2(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "psutil", None)
    monkeypatch.setattr(sys, "argv", ["kill_eureka_dev.py", "--json"])
    rc = kill_eureka_dev.main()
    assert rc == 2
    out = capsys.readouterr().out
    assert "psutil_required" in out


def test_kill_pid_psutil_failure_is_not_success(monkeypatch):
    # kill 路径失败（psutil_failed）绝不能报 success=True
    def boom(pid):
        raise RuntimeError("no psutil")
    if not _ON_WINDOWS:
        monkeypatch.setattr(kill_eureka_dev, "_pid_alive", lambda pid: False)
        # 模拟 psutil 不可用：让 import psutil 在 kill_pid 内 fail
        monkeypatch.setitem(sys.modules, "psutil", None)
        res = kill_eureka_dev.kill_pid(424242)
        assert res["success"] is False
        assert str(res.get("fallback", "")).startswith("psutil_failed")
