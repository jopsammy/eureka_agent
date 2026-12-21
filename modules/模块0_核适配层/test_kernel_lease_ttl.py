# -*- coding: utf-8 -*-
"""lease 旁路 TTL 心跳 —— 写方（kernel_guardian）与消费方（u0_kernel_adapter）。

隔离声明：不启真实进程 / 不触真实端口；lease / TTL 文件落在 `tmp_path`，
`now` 与 `pid_alive` 注入，覆盖「缺席兼容 / 有效 / 过期 / leaseId 不一致 / 写方续约 /
单点一致」六项。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULES_DIR)
for _p in (HERE, ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kernel_guardian as kg  # noqa: E402
import guardian_config as gc  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as adapter  # noqa: E402

LEASE_ID = "lease-abc"
NOW_MS = 1_000_000


def _lease_file(tmp_path: Path, lease_id: str = LEASE_ID) -> str:
    path = tmp_path / "kernel_instance.json"
    path.write_text(json.dumps({
        "kind": "kernel_lease",
        "leaseId": lease_id,
        "state": "ready",
        "pid": 1234,
        "actualPort": 4096,
        "generation": 2,
    }), encoding="utf-8")
    return str(path)


def _ttl_file(tmp_path: Path, *, renewed_at_ms, ttl_ms,
              lease_id: str = LEASE_ID, kind: str = "kernel_lease_ttl") -> str:
    path = str(tmp_path / "kernel_instance.json") + ".ttl.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({
            "schema": "eureka-kernel-lease-ttl/v1",
            "kind": kind,
            "leaseId": lease_id,
            "guardPid": 55,
            "generation": 2,
            "ttlMs": ttl_ms,
            "renewedAtMs": renewed_at_ms,
            "asOf": "2026-01-01T00:00:00+00:00",
            "state": "ready",
        }, fh)
    return path


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", _lease_file(tmp_path))
    monkeypatch.setattr(adapter, "_pid_alive", lambda pid: True, raising=False)
    monkeypatch.setattr(adapter, "_now_ms", lambda: NOW_MS, raising=False)
    return tmp_path


def test_ttl_absent_keeps_lease_port(env):
    assert not os.path.isfile(adapter.kernel_lease_ttl_path())
    assert adapter.lease_kernel_port() == 4096


def test_ttl_valid_keeps_lease_port(env):
    _ttl_file(env, renewed_at_ms=NOW_MS - 1000, ttl_ms=30000)
    assert adapter.lease_kernel_port() == 4096


def test_ttl_expired_returns_none(env):
    _ttl_file(env, renewed_at_ms=NOW_MS - 60000, ttl_ms=30000)
    assert adapter.lease_kernel_port() is None


def test_ttl_lease_id_mismatch_returns_none(env):
    _ttl_file(env, renewed_at_ms=NOW_MS - 1, ttl_ms=30000, lease_id="other-lease")
    assert adapter.lease_kernel_port() is None


def test_guard_writes_ttl_heartbeat(tmp_path, monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH",
                       str(tmp_path / "kernel_instance.json"))
    paths = kg.GuardPaths(
        lease=str(tmp_path / "kernel_instance.json"),
        guard_record=str(tmp_path / "guard.json"),
        lock=str(tmp_path / "kernel_shared.lock"),
        launch_lock=str(tmp_path / "kernel_launch.lock"),
        reset_flag=str(tmp_path / "reset.flag"),
        events=str(tmp_path / "events.log"),
        birth_dir=str(tmp_path / "birth"),
        stdout=str(tmp_path / "stdout.log"),
        stderr=str(tmp_path / "stderr.log"),
        guard_stdout=str(tmp_path / "gout.log"),
        guard_stderr=str(tmp_path / "gerr.log"),
    )
    g = kg.KernelGuardian(
        paths=paths,
        now_fn=lambda: 5000.0,
        spawn_fn=lambda port, spawn_env: None,
        health_fn=lambda port: None,
        port_scan_fn=lambda: None,
    )
    g.seq = 7
    g._lease = {
        "kind": "kernel_lease",
        "leaseId": LEASE_ID,
        "state": "ready",
        "generation": 3,
        "pid": 4242,
        "actualPort": 4096,
    }
    assert g._write_lease(state="ready") is True
    ttl_path = g.lease_ttl_path()
    assert os.path.isfile(ttl_path)
    ttl = json.loads(Path(ttl_path).read_text(encoding="utf-8"))
    assert ttl["kind"] == "kernel_lease_ttl"
    assert ttl["leaseId"] == LEASE_ID
    assert ttl["renewedAtMs"] == 5_000_000
    assert ttl["ttlMs"] == gc.lease_ttl_ms()
    assert ttl["generation"] == 3
    assert ttl["state"] == "ready"


def test_miss_threshold_single_point(monkeypatch):
    assert kg.DEFAULT_MISS_THRESHOLD == gc.kernel_miss_threshold({})
    monkeypatch.setenv("EUREKA_KERNEL_MISS_THRESHOLD", "4")
    assert gc.kernel_miss_threshold() == 4
