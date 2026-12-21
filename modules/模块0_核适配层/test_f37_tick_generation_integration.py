# -*- coding: utf-8 -*-
"""f37 W7 组长集成（G-2）：tick 换代对账端到端——旧 tick 存在时，重启后第一趟真实 tick 不被吞。

覆盖（变更文档 20261029_模块0_F37事件活性与健康判定修复.md §2.4 / §三 G-2）：
1. 盘上遗留 `tick.json{generation:109}` → 桥 `_b7_archive_stale_tick()` 归档（证据保留）+ 原文件消失；
2. 桥 `_b7_reset_tick_generation()` + `b7_kick` → 首个真实 tick generation = 1；
3. 新 `b7_worker.RuntimeState(last_generation=0)` 经**真实 `run_once`** 消费该 tick →
   `last_generation == 1`（修复前会被盘上 109 抬升而吞掉）；
4. worker 侧代际兜底：同一进程启动后的「上一代际遗留 tick」跳过且**不抬** `last_generation`，
   随后 generation 更小的真实 tick 仍可处理。

隔离：临时 `EUREKA_B7_DIR` / `EUREKA_B7_LOG_DIR`；不触碰共享桥 8770 / 共享核 / 共享 worker。
"""

import json
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402
import 模块0_核适配层.b7_worker as worker  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

_EVIDENCE = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "evidence", "tasks", "f37", "w7", "fix"))


def _append_evidence(record: dict) -> None:
    try:
        os.makedirs(_EVIDENCE, exist_ok=True)
        with open(os.path.join(_EVIDENCE, "integration_g2.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:  # pragma: no cover - 证据写失败不影响判据
        pass


@pytest.fixture()
def b7_env(tmp_path, monkeypatch):
    b7dir = os.path.join(str(tmp_path), "b7")
    os.makedirs(b7dir, exist_ok=True)
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    monkeypatch.setenv("EUREKA_B7_LOG_DIR", os.path.join(str(tmp_path), "logs"))
    monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
    gov.b7_reset()
    gov.b7_arm_runtime()
    yield b7dir
    gov.b7_reset()


def _worker_cfg(b7dir: str, tmp_path) -> worker.WorkerConfig:
    return worker.WorkerConfig(
        b7_path=b7dir,
        ledger=os.path.join(str(tmp_path), "ledger.jsonl"),
        anchors=os.path.join(str(tmp_path), "anchors"),
        evaluate_sleep_ms=0,
        deadline_s=1.0,
    )


def test_stale_tick_archive_then_first_real_tick_is_consumed(b7_env, tmp_path, monkeypatch):
    b7dir = b7_env
    monkeypatch.setattr(bridge, "b7_dir_path", lambda: b7dir)

    # 1. 上一代际遗留 tick（现场 generation=109）
    proto.write_tick(b7dir, proto.Tick(generation=109, reason="si-after-kill"))
    assert proto.read_tick(b7dir).generation == 109

    archived = bridge._b7_archive_stale_tick()
    assert archived and os.path.isfile(archived), "遗留 tick 必须归档保留证据"
    with open(archived, "r", encoding="utf-8") as fh:
        assert json.load(fh)["generation"] == 109
    assert not os.path.exists(proto.protocol_path(b7dir, proto.TICK_FILENAME))

    # 2. 桥换代重置 + 首个真实 tick（现场 step.ended 的真实 generation=1）
    bridge._b7_reset_tick_generation()
    assert gov.b7_kick("step.ended") == 1
    tick = gov.b7_force_flush()
    assert tick is not None and tick.generation == 1

    # 3. 真实 worker 消费：last_generation 从 0 → 1（修复前读到遗留 109 会吞掉真实 tick）
    state = worker.RuntimeState(started_at=proto.utc_now_iso())
    assert state.last_generation == 0
    worker.run_once(_worker_cfg(b7dir, tmp_path), state)
    assert state.last_generation == 1, "重启后第一趟真实 tick 不得被吞"

    _append_evidence({
        "case": "G2-stale-tick-archive-first-real-tick",
        "archived": os.path.basename(archived),
        "archivedGeneration": 109,
        "firstRealTickGeneration": tick.generation,
        "workerLastGeneration": state.last_generation,
        "verdict": "pass",
    })


def test_worker_previous_generation_tick_skipped_without_raising_floor(b7_env, tmp_path):
    b7dir = b7_env
    state = worker.RuntimeState(started_at=proto.utc_now_iso())
    cfg = _worker_cfg(b7dir, tmp_path)

    # 上一代际遗留：ts 远早于本进程启动（> 5s grace），generation 远大于新值
    stale_ts = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
    proto.write_tick(b7dir, proto.Tick(generation=109, reason="stale", ts=stale_ts))
    worker.run_once(cfg, state)
    assert state.last_generation == 0, "遗留 tick 跳过时不得抬升 last_generation"

    # 随后更小的真实 tick 必须仍可处理
    proto.write_tick(b7dir, proto.Tick(generation=1, reason="step.ended"))
    worker.run_once(cfg, state)
    assert state.last_generation == 1, "遗留 skip 后更小的真实 generation 仍须可处理"

    _append_evidence({
        "case": "G2-worker-previous-generation-skip",
        "staleGeneration": 109,
        "floorAfterStale": 0,
        "realGeneration": 1,
        "workerLastGeneration": state.last_generation,
        "verdict": "pass",
    })
