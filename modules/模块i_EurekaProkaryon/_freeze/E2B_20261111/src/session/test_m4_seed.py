"""M4 等分母：``_seed_sessions(count=4)`` 两臂种子数一致（A0 2/shard×2；baseline 4/1）。

被测对象 = harness 的种子分配器（``test_reports/f701_eureka_prokaryon/arms/run_case.py``）。
本测试只替换 HTTP 观测面（``_get_json`` / ``_post_json``），不改被测逻辑；
断言两臂 ``total_sessions`` 相等（4 == 4），消除 ``seed_mismatch``。
"""

from __future__ import annotations

import os
import sys

import pytest

_ARMS_DIR = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
    "test_reports", "f701_eureka_prokaryon", "arms"))
if _ARMS_DIR not in sys.path:
    sys.path.insert(0, _ARMS_DIR)

run_case = pytest.importorskip("run_case")


def _fake_http(monkeypatch, shard_ids: list[str]) -> dict:
    calls: dict[str, list] = {"session": [], "prompt": []}

    def _get_json(url: str):
        return {"pool": {"shards": [{"shard_id": sid} for sid in shard_ids]}}

    def _post_json(base_url: str, path: str, body: dict):
        if path == "/session":
            calls["session"].append(dict(body))
            return 201, {"session_id": body["session_id"]}
        if path.endswith("/prompt"):
            calls["prompt"].append(path)
            return 202, {}
        return 404, {}

    monkeypatch.setattr(run_case, "_get_json", _get_json)
    monkeypatch.setattr(run_case, "_post_json", _post_json)
    return calls


def test_baseline_single_executor_seeds_four(monkeypatch):
    calls = _fake_http(monkeypatch, ["opencode-executor"])
    records = run_case._seed_sessions("http://fake", seed_per_shard=2, count=4)
    assert len(records) == 4, "baseline 单 executor 必须种 4 个会话"
    assert {row["shard_id"] for row in records} == {"opencode-executor"}
    assert {row["target_shard_id"] for row in records} == {"opencode-executor"}
    assert len(calls["session"]) == 4
    assert len(calls["prompt"]) == 4


def test_a0_two_shards_seed_two_each(monkeypatch):
    calls = _fake_http(monkeypatch, ["shard-1", "shard-2"])
    records = run_case._seed_sessions("http://fake", seed_per_shard=2, count=4)
    assert len(records) == 4, "A0 2 shards × 2 = 4"
    per_shard: dict[str, int] = {}
    for row in records:
        per_shard[row["target_shard_id"]] = per_shard.get(row["target_shard_id"], 0) + 1
    assert per_shard == {"shard-1": 2, "shard-2": 2}, per_shard
    assert len(calls["session"]) == 4


def test_equal_denominator_both_arms_total_four(monkeypatch):
    """两臂同一 count → total_sessions 相等（4 == 4）。"""
    _fake_http(monkeypatch, ["opencode-executor"])
    baseline = run_case._seed_sessions("http://fake", seed_per_shard=2, count=4)
    _fake_http(monkeypatch, ["shard-1", "shard-2"])
    fixed = run_case._seed_sessions("http://fake", seed_per_shard=2, count=4)
    assert len(baseline) == len(fixed) == 4
    assert len(baseline) != 2, "旧口径 baseline=2 会触发 seed_mismatch"


def test_default_legacy_count_preserved(monkeypatch):
    """count=None 保留旧口径：每 shard seed_per_shard 个。"""
    _fake_http(monkeypatch, ["shard-1", "shard-2"])
    records = run_case._seed_sessions("http://fake", seed_per_shard=2)
    assert len(records) == 4
