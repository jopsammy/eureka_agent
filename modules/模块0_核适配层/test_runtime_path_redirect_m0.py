# -*- coding: utf-8 -*-
"""运行时路径重定向（打包态 env -> 用户数据目录）定向测试。

只验证路径解析与 env 传递，不启动任何服务 / 不写真实 data。
"""
from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_MODULES_DIR = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_MODULES_DIR)
for _p in (_ROOT, _MODULES_DIR, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import guardian_config as gc  # noqa: E402
import kernel_guardian as kg  # noqa: E402
import u0_anchor_d2 as anchor_d2  # noqa: E402
import u0_bridge_standalone as bridge_standalone  # noqa: E402
import u0_mode_control as mode_control  # noqa: E402
import 模块0_核适配层.u0_prompt_segment_sink as segment_sink  # noqa: E402
import time_wall_grant  # noqa: E402


def test_user_data_derives_all_runtime_surfaces(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))

    kernel = gc.kernel_paths()
    assert kernel["lease"].startswith(str(tmp_path / "kernel"))
    assert kernel["events"].startswith(str(tmp_path / "kernel"))

    bridge = gc.bridge_paths()
    assert bridge["guard_record"].startswith(str(tmp_path / "bridge"))
    assert bridge["stderr"].startswith(str(tmp_path / "bridge"))

    f34 = gc.f34_paths()
    assert f34["pidfile"].startswith(str(tmp_path / "f34"))
    assert f34["grant"].startswith(str(tmp_path / "f34"))

    hsg = gc.hsg_guard_paths()
    assert hsg["guard_record"].startswith(str(tmp_path / "hsg"))
    assert gc.hsg_state_path(8779).startswith(str(tmp_path / "hsg"))

    assert gc.cui_data_dir() == str(tmp_path / "cui")
    assert gc.cui_guard_paths()["guard_record"].startswith(str(tmp_path))


def test_explicit_env_beats_user_data_derivation(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    lease = tmp_path / "custom" / "lease.json"
    monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", str(lease))
    assert gc.kernel_paths()["lease"] == str(lease)


def test_dev_defaults_unchanged_without_user_data(monkeypatch):
    monkeypatch.delenv("EUREKA_USER_DATA_DIR", raising=False)
    assert gc.kernel_paths({}) == gc.KERNEL_PATHS
    assert gc.f34_paths({}) == gc.F34_PATHS


def test_bridge_sanitize_preserves_redirect_only_in_packaged_mode(monkeypatch):
    base = {
        "EUREKA_USER_DATA_DIR": "C:/UDD",
        "EUREKA_LEDGER_PATH": "C:/UDD/events.jsonl",
        "EUREKA_BRIDGE_LOG_DIR": "C:/UDD/bridge",
        "EUREKA_BRIDGE_SIDECAR_PATH": "C:/UDD/bridge/bridge_instance.json",
        "EUREKA_SPECTRUM_OFFSET": "7",
    }
    env = bridge_standalone.sanitize_bridge_env(base, 8770)
    assert env["EUREKA_LEDGER_PATH"] == "C:/UDD/events.jsonl"
    assert env["EUREKA_BRIDGE_LOG_DIR"] == "C:/UDD/bridge"
    assert env["EUREKA_BRIDGE_SIDECAR_PATH"] == "C:/UDD/bridge/bridge_instance.json"
    assert "EUREKA_SPECTRUM_OFFSET" not in env

    dev = bridge_standalone.sanitize_bridge_env(
        {"EUREKA_LEDGER_PATH": "C:/x/events.jsonl", "EUREKA_SPECTRUM_OFFSET": "7"},
        8770,
    )
    assert "EUREKA_LEDGER_PATH" not in dev
    assert "EUREKA_SPECTRUM_OFFSET" not in dev


def test_kernel_sanitize_preserves_redirect_only_in_packaged_mode():
    base = {
        "EUREKA_USER_DATA_DIR": "C:/UDD",
        "EUREKA_LEDGER_PATH": "C:/UDD/events.jsonl",
        "EUREKA_BRIDGE_LOG_DIR": "C:/UDD/bridge",
        "EUREKA_SPECTRUM_OFFSET": "7",
    }
    env = kg.sanitize_kernel_env(base, 4096, None)
    assert env["EUREKA_LEDGER_PATH"] == "C:/UDD/events.jsonl"
    assert env["EUREKA_BRIDGE_LOG_DIR"] == "C:/UDD/bridge"
    assert "EUREKA_SPECTRUM_OFFSET" not in env

    dev = kg.sanitize_kernel_env(
        {"EUREKA_LEDGER_PATH": "C:/x/events.jsonl", "EUREKA_SPECTRUM_OFFSET": "7"},
        4096,
        None,
    )
    assert "EUREKA_LEDGER_PATH" not in dev


def test_truth_db_env_reaches_prokaryon_strategy(monkeypatch, tmp_path):
    truth = tmp_path / "kernel" / "truth_eureka.db"
    monkeypatch.setenv("EUREKA_TRUTH_DB", str(truth))
    monkeypatch.delenv("EUREKA_USER_DATA_DIR", raising=False)
    strategy = kg.ProkaryonBackendStrategy(
        canonical_port=23336,
        port_range_end=23336,
        paths=kg.GuardPaths(),
        kernel_bin=None,
        config_path=None,
        truth_db=None,
        provider_contract=None,
        model_ref=None,
    )
    assert strategy.effective_truth_db == str(truth)


def test_misc_runtime_paths_use_user_data(monkeypatch, tmp_path):
    monkeypatch.setenv("EUREKA_USER_DATA_DIR", str(tmp_path))
    assert segment_sink._resolve_path(None) == (
        tmp_path / "prompt_segments" / "active.md")
    assert mode_control.resolve_token_path() == str(tmp_path / "mode" / "bridge_mode_token")
    assert mode_control.resolve_audit_path() == str(tmp_path / "mode" / "mode_switch.jsonl")
    assert mode_control.resolve_mode_state_path() == str(tmp_path / "mode" / "bridge_mode.json")
    assert time_wall_grant._grant_path() == str(
        tmp_path / "f34" / "time_wall_grants.json")
    assert anchor_d2.default_pending_dir() == str(tmp_path / "anchor_pending")
