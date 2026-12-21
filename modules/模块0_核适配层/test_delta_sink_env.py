# -*- coding: utf-8 -*-
"""P0-core 单测：`ProkaryonBackendStrategy.prepare_env` 必须持久化 delta_sink 开启。

背景（`test_reports/perf_resp_20261130/iso/` 隔离核实测）：
- OFF（未注入 EUREKA_DELTA_SINK）：长答首可见中位 ≈ 3.88s ≈ 整段生成（单条 part.text/reasoning）。
- ON（注入 EUREKA_DELTA_SINK=1，阈值沿用执行器默认 180/48）：长答首可见中位 ≈ 0.94s ≈ 直链 TTFT，
  且短答自适应保持单条 part.text（零额外 delta 行）。

决策：持久化**仅**注入 `EUREKA_DELTA_SINK=1`，不覆盖阈值 env（保留 execution.py 默认常量，
短答零额外写）。本测试断言该注入存在、且阈值键未被覆盖。

红先证：本文件在改码前运行 → `EUREKA_DELTA_SINK` 缺失断言 RED；改码后 GREEN。
"""
from __future__ import annotations

import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kernel_guardian as kg  # noqa: E402


def _make_paths(tmp_path):
    return kg.GuardPaths(
        lease=str(tmp_path / "kernel_instance.json"),
        guard_record=str(tmp_path / "kernel_guard.json"),
        lock=str(tmp_path / "kernel_shared.lock"),
        launch_lock=str(tmp_path / "kernel_launch.lock"),
        reset_flag=str(tmp_path / "kernel_reset.request"),
        events=str(tmp_path / "kernel_events.log"),
        birth_dir=str(tmp_path / "kernel_birth"),
        stdout=str(tmp_path / "kernel_stdout.log"),
        stderr=str(tmp_path / "kernel_stderr.log"),
        guard_stdout=str(tmp_path / "guard_stdout.log"),
        guard_stderr=str(tmp_path / "guard_stderr.log"),
    )


def _strategy(tmp_path):
    contract = tmp_path / "provider_contract.json"
    contract.write_text('{"providers": {}}', encoding="utf-8")
    truth_db = tmp_path / "truth.db"
    return kg.ProkaryonBackendStrategy(
        canonical_port=kg.PROKARYON_CANONICAL_PORT,
        port_range_end=kg.PROKARYON_CANONICAL_PORT,
        paths=_make_paths(tmp_path),
        kernel_bin=None,
        config_path=str(contract),
        truth_db=str(truth_db),
        provider_contract=str(contract),
        model_ref=None,
    )


def test_prepare_env_injects_delta_sink_on(tmp_path):
    """持久化 delta_sink=1（隔离核 ON 实测依据）。改码前此断言 RED。"""
    env = _strategy(tmp_path).prepare_env(
        {"DEEPSEEK_API_KEY": "secret", "EUREKA_SPECTRUM_OFFSET": "1"},
        kg.PROKARYON_CANONICAL_PORT,
    )
    assert env.get("EUREKA_DELTA_SINK") == "1", (
        "prepare_env 必须持久化 EUREKA_DELTA_SINK=1（否则核与 shard 子进程均默认 OFF，"
        "长答首可见=整段生成）: got=%r" % env.get("EUREKA_DELTA_SINK"))


def test_prepare_env_keeps_default_thresholds(tmp_path):
    """选定的阈值策略 = 沿用 execution.py 默认常量（短答零额外写，不走激进档）。"""
    env = _strategy(tmp_path).prepare_env({}, kg.PROKARYON_CANONICAL_PORT)
    for key in ("EUREKA_DELTA_START_MS", "EUREKA_DELTA_START_CHARS",
                "EUREKA_DELTA_FLUSH_MS", "EUREKA_DELTA_FLUSH_BYTES",
                "EUREKA_DELTA_MAX_ROWS"):
        assert key not in env, "阈值键不应被覆盖（保留代码默认为回退基线）: %s" % key


def test_prepare_env_preserves_sanitization(tmp_path):
    """既有消毒契约不回归：实例偏移键剔除、密钥保留。"""
    env = _strategy(tmp_path).prepare_env(
        {"DEEPSEEK_API_KEY": "secret", "EUREKA_SPECTRUM_OFFSET": "1",
         "EUREKA_INSTANCE_TAG": "x"},
        kg.PROKARYON_CANONICAL_PORT,
    )
    assert env["DEEPSEEK_API_KEY"] == "secret"
    assert "EUREKA_SPECTRUM_OFFSET" not in env
    assert "EUREKA_INSTANCE_TAG" not in env
    assert env["F701_MODEL_STREAM"] == "1"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
