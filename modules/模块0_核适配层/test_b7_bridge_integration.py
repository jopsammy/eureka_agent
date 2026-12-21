# -*- coding: utf-8 -*-
"""f37 W3B 集成测试：桥宿主 / outbox 轻提交器 / healthz / reconcile / 日志轮转接线。

范围（f37 `tasks.md` W3B-01..07；`checklist.md` A-L3-01/02、A-L6-01..03、A-L8-03/04）：
1. outbox → U1 单写（2 条注入 → 账本恰 2 行，outbox 清空）
2. 幂等（同 `idempotency_key` 重复 / 重启重放 → 账本不增；提交后未清 outbox 的崩溃不重复）
3. 失败重发（ledger.append 抛错 → 行保留 → 下轮成功提交）
4. consumer kick（step.ended + ldr → 不调 reconcile_all、tick ≤2 次落盘/100 kick；legacy → submit(reconcile_all)）
5. healthz 形状（合法 status → 11 字段 + pid 透传；缺失/坏 JSON/超限 → 200 + failed 块）；
   `/api/governance/reconcile` → results 映射 + `X-B7-Lag`
6. 静态 grep（桥源无 `reconcile_anchors` 调用；ldr 分支无 reconcile_all）
7. 一键停 worker（spawn 的 worker 随桥 stop 被精确停；只杀自有 PID；无可见窗）

纪律：每案先 RED（反事实断言必须 AssertionError）→ 器械自检 → GREEN；证据写
`test_reports/f37/w3/bridge/`（`red_green.jsonl` / `selfcheck.jsonl`）。临时目录 +
临时账本，不碰真账本；不启 dev / 不碰共享桥核；单文件远低于 5 min。
"""

import ctypes
import http.client
import json
import logging
import os
import subprocess
import sys
import threading
import time

import pytest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_log_rotation as log_rotation  # noqa: E402
import 模块2_状态投影引擎.u2_checkpoint_detection as u2_detection  # noqa: E402
from 模块0_核适配层 import b7_shared_guard as _b7_shared_guard  # noqa: E402

_B7_GUARD_BEFORE: dict = {}


def setup_module(module):  # noqa: ARG001 - pytest xunit 钩子
    """防回归守卫：清空测试 PID + 快照真实 data/b7/shard.lock（归因感知）。"""
    _b7_shared_guard.module_guard_hooks()[0](_B7_GUARD_BEFORE)


def teardown_module(module):  # noqa: ARG001 - pytest xunit 钩子
    # 外部/产品写入（pid 非本测试登记）记 external 不失败；仅本测试 PID 写入失败。
    _b7_shared_guard.module_guard_hooks()[1](_B7_GUARD_BEFORE)

_EVIDENCE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "evidence", "tasks", "f37", "w3", "bridge",
)

_ISO = "2026-10-29T00:00:00+00:00"
# f37 W7 D3（2026-10-29）：healthz 新增 worker pid 存活判定后，健康态 fixture 必须用
# 真实存活 PID（父进程），否则死 pid 会被正确降级为 failed。仍保持 != 本进程 pid。
_LIVE_PID = os.getppid() or os.getpid()


@pytest.fixture(autouse=True)
def _isolate_b7_env(tmp_path_factory, monkeypatch):
    """每案隔离 B7 侧车/日志目录，避免测试写入模块 `data/b7`（仓内污染）。"""
    root = tmp_path_factory.mktemp("b7_env")
    monkeypatch.setenv("EUREKA_B7_DIR", str(root / "b7"))
    monkeypatch.setenv("EUREKA_B7_LOG_DIR", str(root / "logs"))
    yield


# ---------------------------------------------------------------------------
# 证据与红先证（两跑制）
# ---------------------------------------------------------------------------


def _append_jsonl(path: str, record: dict) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:  # pragma: no cover - 证据面失败不影响判据
        pass


def _record(label: str, measure: dict, self_checks: dict) -> None:
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    _append_jsonl(
        os.path.join(_EVIDENCE_DIR, "red_green.jsonl"),
        {
            "label": label,
            "ts": stamp,
            "red_first": "AssertionError",
            "green": "pass",
            "measure": measure,
            "self_checks": self_checks,
        },
    )
    _append_jsonl(
        os.path.join(_EVIDENCE_DIR, "selfcheck.jsonl"),
        {"label": label, "ts": stamp, "self_checks": self_checks},
    )


def _red_green(label: str, red, green, self_check) -> dict:
    red_fired = False
    try:
        red()
    except AssertionError:
        red_fired = True
    assert red_fired, "RED 未触发（判据恒真）: %s" % label
    self_checks = self_check()
    assert self_checks, "器械自检失败: %s" % label
    assert isinstance(self_checks, dict)
    green()
    _record(label, self_checks.pop("_measure", {}), self_checks)
    return self_checks


# ---------------------------------------------------------------------------
# 临时账本（鸭子类型 replay/append，与 U1 契约同形）
# ---------------------------------------------------------------------------


class _FileLedger:
    def __init__(self, path: str) -> None:
        self.path = path
        self.failures_left = 0
        self.append_calls: list = []

    def replay(self, checkpoint_ref: str) -> list:
        rows = []
        if os.path.isfile(self.path):
            with open(self.path, "r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(row, dict):
                        rows.append(row)
        return [row for row in rows if row.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        if self.failures_left > 0:
            self.failures_left -= 1
            raise RuntimeError("injected ledger append failure")
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        self.append_calls.append(event)


def _gov_event(ref: str, decision: str, basis_key: str, event_id: str) -> dict:
    return {
        "event_type": "状态_标注",
        "checkpoint_ref": ref,
        "decision": decision,
        "rationale": "[b7:%s] W3B 集成测试依据" % basis_key,
        "source": "系统自动",
        "closure_status": "当前不可判定",
        "id": event_id,
        "timestamp": _ISO,
    }


def _outbox_record(ref: str, decision: str, basis_key: str, event_id: str):
    return proto.OutboxRecord.build(basis_key, _gov_event(ref, decision, basis_key, event_id))


def _file_lines(path: str) -> int:
    if not os.path.isfile(path):
        return 0
    with open(path, "r", encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def _make_outbox_fixture(tmp_path, tag: str, records) -> dict:
    b7dir = os.path.join(str(tmp_path), "b7_%s" % tag)
    os.makedirs(b7dir, exist_ok=True)
    proto.append_outbox(b7dir, [record.to_dict() for record in records])
    return {
        "b7dir": b7dir,
        "outbox": os.path.join(b7dir, proto.OUTBOX_FILENAME),
        "ledger": os.path.join(str(tmp_path), "events_%s.jsonl" % tag),
    }


# ---------------------------------------------------------------------------
# 1. outbox → U1 单写
# ---------------------------------------------------------------------------


def test_outbox_commit_single_writer(tmp_path):
    records = [
        _outbox_record("S2:brobe", "open", "b7:" + "a" * 64, "evt_b7_1"),
        _outbox_record("S2:brobe2", "open", "b7:" + "b" * 64, "evt_b7_2"),
    ]

    def measure():
        fixture = _make_outbox_fixture(tmp_path, "case1_%d" % time.time_ns(), records)
        ledger = _FileLedger(fixture["ledger"])
        before = _file_lines(fixture["outbox"])
        committer = bridge._B7OutboxCommitter(
            b7_dir=fixture["b7dir"], ledger_provider=lambda: ledger,
        )
        stats = committer.run_once()
        return {
            "before": before,
            "committed": stats["committed"],
            "ledgerLines": _file_lines(fixture["ledger"]),
            "outboxLines": _file_lines(fixture["outbox"]),
            "appendCalls": len(ledger.append_calls),
            "outbox": fixture["outbox"],
            "ledger": fixture["ledger"],
        }

    result = {}

    def red():
        measured = measure()
        result["m"] = measured
        assert measured["committed"] == 0, "反事实：不提交时 committed 才为 0"

    def green():
        measured = result["m"]
        assert measured["before"] == 2
        assert measured["committed"] == 2
        assert measured["ledgerLines"] == 2
        assert measured["appendCalls"] == 2
        assert measured["outboxLines"] == 0

    def self_check():
        measured = result["m"]
        return {
            "outbox_exists": os.path.isfile(measured["outbox"]),
            "ledger_exists": os.path.isfile(measured["ledger"]),
            "outbox_lines_before": measured["before"],
            "ledger_lines_after": measured["ledgerLines"],
            "pid": os.getpid(),
            "_measure": measured,
        }

    _red_green("W3B-T1-outbox-single-writer", red, green, self_check)


# ---------------------------------------------------------------------------
# 2. 幂等：账本回读去重 / 提交后未清 outbox 的「崩溃」重放
# ---------------------------------------------------------------------------


def test_outbox_idempotent_replay_and_crash(tmp_path):
    record = _outbox_record("S3a:Case8:anchor-01", "open", "b7:" + "c" * 64, "evt_b7_3")

    def measure_replay():
        fixture = _make_outbox_fixture(tmp_path, "case2a_%d" % time.time_ns(), [record])
        ledger = _FileLedger(fixture["ledger"])
        # 账本已有该 basis 的注记（上一进程已提交）
        ledger.append(dict(record.event))
        seeded = _file_lines(fixture["ledger"])
        committer = bridge._B7OutboxCommitter(
            b7_dir=fixture["b7dir"], ledger_provider=lambda: ledger,
        )
        stats = committer.run_once()
        return {
            "seeded": seeded,
            "committed": stats["committed"],
            "deduped": stats["deduped"],
            "ledgerLines": _file_lines(fixture["ledger"]),
            "outboxLines": _file_lines(fixture["outbox"]),
        }

    def measure_crash():
        fixture = _make_outbox_fixture(tmp_path, "case2b_%d" % time.time_ns(), [record])
        ledger = _FileLedger(fixture["ledger"])
        first = bridge._B7OutboxCommitter(
            b7_dir=fixture["b7dir"], ledger_provider=lambda: ledger,
        )
        first.run_once()
        # 模拟「提交成功但 outbox 未原子移除即崩溃」：把同一行写回 outbox
        proto.append_outbox(fixture["b7dir"], [record.to_dict()])
        reopened = _file_lines(fixture["outbox"])
        fresh = bridge._B7OutboxCommitter(
            b7_dir=fixture["b7dir"], ledger_provider=lambda: ledger,
        )
        stats = fresh.run_once()
        return {
            "reopened": reopened,
            "committed": stats["committed"],
            "deduped": stats["deduped"],
            "ledgerLines": _file_lines(fixture["ledger"]),
            "outboxLines": _file_lines(fixture["outbox"]),
        }

    result = {}

    def red():
        result["replay"] = measure_replay()
        result["crash"] = measure_crash()
        assert result["replay"]["committed"] == 1, "反事实：若不做账本回读去重，才会重复提交"
        assert result["crash"]["ledgerLines"] == 2, "反事实：若崩溃后不去重，账本会增到 2 行"

    def green():
        replay = result["replay"]
        crash = result["crash"]
        assert replay["seeded"] == 1
        assert replay["committed"] == 0
        assert replay["deduped"] == 1
        assert replay["ledgerLines"] == 1
        assert replay["outboxLines"] == 0
        assert crash["reopened"] == 1
        assert crash["committed"] == 0
        assert crash["deduped"] == 1
        assert crash["ledgerLines"] == 1
        assert crash["outboxLines"] == 0

    def self_check():
        return {
            "replay_seeded_lines": result["replay"]["seeded"],
            "crash_reopened_lines": result["crash"]["reopened"],
            "ledger_delta": result["crash"]["ledgerLines"] - 1,
            "pid": os.getpid(),
            "_measure": {**result["replay"], **{"crash_" + k: v for k, v in result["crash"].items()}},
        }

    _red_green("W3B-T2-outbox-idempotent", red, green, self_check)


# ---------------------------------------------------------------------------
# 3. 失败重发：append 抛错 → 行保留 → 下一轮成功
# ---------------------------------------------------------------------------


def test_outbox_failure_keeps_row_then_retries(tmp_path):
    record = _outbox_record("S5:test:anchor-01", "open", "b7:" + "d" * 64, "evt_b7_4")

    def measure():
        fixture = _make_outbox_fixture(tmp_path, "case3_%d" % time.time_ns(), [record])
        ledger = _FileLedger(fixture["ledger"])
        ledger.failures_left = 1
        committer = bridge._B7OutboxCommitter(
            b7_dir=fixture["b7dir"], ledger_provider=lambda: ledger,
        )
        first = committer.run_once()
        after_fail = {
            "failed": first["failed"],
            "depth": first["depth"],
            "outboxLines": _file_lines(fixture["outbox"]),
            "ledgerLines": _file_lines(fixture["ledger"]),
            "error": first["lastError"],
        }
        second = committer.run_once()
        after_retry = {
            "committed": second["committed"],
            "outboxLines": _file_lines(fixture["outbox"]),
            "ledgerLines": _file_lines(fixture["ledger"]),
        }
        return {"afterFail": after_fail, "afterRetry": after_retry,
                "outbox": fixture["outbox"], "ledger": fixture["ledger"]}

    result = {}

    def red():
        result["m"] = measure()
        assert result["m"]["afterFail"]["outboxLines"] == 0, "反事实：失败若不保留行才会清空"

    def green():
        failed = result["m"]["afterFail"]
        retried = result["m"]["afterRetry"]
        assert failed["failed"] == 1
        assert failed["depth"] == 1
        assert failed["outboxLines"] == 1
        assert failed["ledgerLines"] == 0
        assert "injected" in failed["error"]
        assert retried["committed"] == 1
        assert retried["outboxLines"] == 0
        assert retried["ledgerLines"] == 1

    def self_check():
        return {
            "outbox_exists": os.path.isfile(result["m"]["outbox"]),
            "ledger_exists": os.path.isfile(result["m"]["ledger"]),
            "failed_row_kept": result["m"]["afterFail"]["outboxLines"] == 1,
            "pid": os.getpid(),
            "_measure": result["m"],
        }

    _red_green("W3B-T3-outbox-failure-retry", red, green, self_check)


# ---------------------------------------------------------------------------
# 4. consumer kick：ldr 不调 reconcile_all + 200ms 节流；legacy 保留旧 submit
# ---------------------------------------------------------------------------


class _FakeExecutor:
    def __init__(self) -> None:
        self.calls: list = []

    def submit(self, fn, *args, **kwargs):
        self.calls.append(fn)
        return None


def _kernel_event(event_type: str, event_id: str) -> dict:
    return {"id": event_id, "type": event_type, "data": {"sessionID": "ses_w3b_mock"}}


def _reset_consumer(anchors_dir: str) -> _FileLedger:
    ledger = _FileLedger(os.path.join(anchors_dir, "events_consumer.jsonl"))
    gov.b7_reset()
    gov.configure(stage_id="S2", anchors_dir=anchors_dir, homura_mode="direct")
    gov._STATE["ledger"] = ledger
    gov._PENDING_ANCHORS.clear()
    gov._AWAIT_OWNERSHIP_BACKFILL.clear()
    gov._SEEN_EVENT_IDS.clear()
    u2_detection.reset_checkpoint_round()
    gov._STATE["ready"] = False
    assert gov._ensure_ready()
    return ledger


def test_consumer_step_ended_engine_switch(monkeypatch, tmp_path):
    b7dir = os.path.join(str(tmp_path), "b7_kick")
    monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    _reset_consumer(str(tmp_path))
    gov.b7_arm_runtime()  # 模拟桥 `_b7_start_runtime()` 武装

    fake = _FakeExecutor()
    monkeypatch.setattr(gov, "_RECONCILE_EXECUTOR", fake)
    monkeypatch.setattr(gov, "reconcile_all", lambda: {"spy": True})

    gov.feed_kernel_event(_kernel_event("session.next.step.ended", "evt_w3b_ldr_1"))
    ldr_generation = gov.b7_tick_stats()["generation"]
    ldr_calls = list(fake.calls)

    # 100 次 burst kick：tick 落盘 ≤2 次（容量 1 / 200 ms 节流）
    gov.b7_reset()
    gov.b7_arm_runtime()
    writes = {"n": 0}
    original_write = gov._b7_protocol.write_tick

    def _counting_write(path, tick):
        writes["n"] += 1
        return original_write(path, tick)

    monkeypatch.setattr(gov._b7_protocol, "write_tick", _counting_write)
    for index in range(100):
        gov.b7_kick("burst-%d" % index)
    time.sleep(0.55)
    gov.b7_force_flush()
    tick = proto.read_tick(b7dir)
    burst_writes = writes["n"]

    # legacy 方向：仍走旧后台执行器（唯一回退口）
    monkeypatch.setenv("EUREKA_B7_ENGINE", "legacy")
    gov.b7_reset()
    gov._SEEN_EVENT_IDS.clear()
    u2_detection.reset_checkpoint_round()
    gov.feed_kernel_event(_kernel_event("session.next.step.ended", "evt_w3b_legacy_1"))
    legacy_calls = list(fake.calls)

    def red():
        assert ldr_calls == [], "反事实：ldr 若仍调 reconcile_all，此处才有调用"
        assert burst_writes == 100, "反事实：若不做 200ms 节流/容量 1，100 kick 会落盘 100 次"
        assert legacy_calls == [], "反事实：legacy 若不提交，才会为空"

    def green():
        assert ldr_generation >= 1
        assert ldr_calls == []
        assert burst_writes <= 2
        assert tick is not None
        assert tick.generation == 100
        assert tick.reason == "burst-99"
        assert legacy_calls == [gov.reconcile_all]

    def self_check():
        return {
            "ldr_generation": ldr_generation,
            "burst_writes": burst_writes,
            "tick_file_exists": os.path.isfile(os.path.join(b7dir, proto.TICK_FILENAME)),
            "tick_generation": tick.generation if tick else None,
            "legacy_submit_calls": len(legacy_calls),
            "pid": os.getpid(),
            "_measure": {
                "ldr_generation": ldr_generation,
                "burst_writes": burst_writes,
                "ldr_calls": len(ldr_calls),
                "legacy_calls": len(legacy_calls),
            },
        }

    _red_green("W3B-T4-consumer-kick-engine-switch", red, green, self_check)


# ---------------------------------------------------------------------------
# 5. healthz 形状 + /api/governance/reconcile 快照 + X-B7-Lag
# ---------------------------------------------------------------------------


def _valid_status(pid: int = _LIVE_PID, lag_ms: int = 321) -> dict:
    return {
        "state": "running",
        "lagMs": lag_ms,
        "queueDepth": 1,
        "coalesced": 7,
        "annotationsEmitted": 3,
        "persistentInconsistencies": 12,
        "supportedCount": 0,
        "watermark": {"last_seq": 42, "committed_bytes": 1024},
        "integrity": "ok",
        "pid": pid,
        "startedAt": _ISO,
    }


def test_healthz_b7_block_and_failed_fallback(monkeypatch, tmp_path):
    b7dir = os.path.join(str(tmp_path), "b7_healthz")
    os.makedirs(b7dir, exist_ok=True)
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
    status_path = os.path.join(b7dir, proto.STATUS_FILENAME)

    def _write(doc) -> None:
        with open(status_path, "w", encoding="utf-8") as handle:
            if isinstance(doc, str):
                handle.write(doc)
            else:
                json.dump(doc, handle, ensure_ascii=False)

    _write(_valid_status())

    server = bridge.create_bridge_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]

    def _get(path: str):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def _post(path: str):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            conn.request("POST", path, body=b"")
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    result = {}
    try:
        status_code, headers, body = _get("/healthz")
        healthy = json.loads(body.decode("utf-8"))["data"]
        result["healthy"] = {"http": status_code, "block": healthy.get("b7")}

        os.remove(status_path)
        status_code_missing, _, body_missing = _get("/healthz")
        result["missing"] = {
            "http": status_code_missing,
            "block": json.loads(body_missing.decode("utf-8"))["data"].get("b7"),
        }

        _write("{not json")
        status_code_bad, _, body_bad = _get("/healthz")
        result["badJson"] = {
            "http": status_code_bad,
            "block": json.loads(body_bad.decode("utf-8"))["data"].get("b7"),
        }

        _write(json.dumps({"state": "running", "padding": "x" * (bridge.B7_STATUS_MAX_BYTES + 10)}))
        status_code_big, _, body_big = _get("/healthz")
        result["oversized"] = {
            "http": status_code_big,
            "block": json.loads(body_big.decode("utf-8"))["data"].get("b7"),
        }

        # reconcile 快照：result.json + status.lagMs
        _write(_valid_status(lag_ms=321))
        with open(os.path.join(b7dir, bridge.B7_RESULT_FILENAME), "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "protocol": 1,
                    "ts": _ISO,
                    "lagMs": 999,
                    "policyVersion": "w4-cut/1",
                    "watermark": {"last_seq": 42, "committed_bytes": 1024},
                    "gauge": {"anchorCount": 12, "supportedCount": 0,
                              "persistentInconsistencies": 12},
                    "results": {
                        "S2:probe": {
                            "checkpoint_ref": "S2:probe",
                            "anchor_status": "未闭合",
                            "projected_status": "未闭合",
                            "consistent": False,
                            "has_governance_record": True,
                            "human_intervention": False,
                            "logged_event_id": "evt_b7_1",
                            "evidence_state": "UNVERIFIED",
                            "reason_code": "R-UNVERIFIED",
                            "basis_key": "b7:" + "e" * 64,
                        }
                    },
                },
                handle,
                ensure_ascii=False,
            )
        status_code_reconcile, headers_reconcile, body_reconcile = _post("/api/governance/reconcile")
        result["reconcile"] = {
            "http": status_code_reconcile,
            "lagHeader": headers_reconcile.get("X-B7-Lag"),
            "data": json.loads(body_reconcile.decode("utf-8"))["data"],
        }

        os.remove(os.path.join(b7dir, bridge.B7_RESULT_FILENAME))
        status_code_empty, headers_empty, body_empty = _post("/api/governance/reconcile")
        result["reconcileMissing"] = {
            "http": status_code_empty,
            "lagHeader": headers_empty.get("X-B7-Lag"),
            "data": json.loads(body_empty.decode("utf-8"))["data"],
        }

        def red():
            assert result["healthy"]["block"]["pid"] == 0, "反事实：pid 必须透传 worker PID（非桥 pid）"
            assert result["reconcile"]["lagHeader"] == "0", "反事实：X-B7-Lag 必须等于 status.lagMs"

        def green():
            block = result["healthy"]["block"]
            assert result["healthy"]["http"] == 200
            for field in bridge._B7_BLOCK_FIELDS:
                assert field in block, "缺字段 %s" % field
            assert block["pid"] == _LIVE_PID
            assert block["lagMs"] == 321
            assert block["queueDepth"] == 1
            assert block["coalesced"] == 7
            assert block["annotationsEmitted"] == 3
            assert block["persistentInconsistencies"] == 12
            assert block["supportedCount"] == 0
            assert block["watermark"] == {"last_seq": 42, "committed_bytes": 1024}
            assert block["integrity"] == "ok"
            assert block["startedAt"] == _ISO
            assert block["pid"] != os.getpid()
            for key in ("missing", "badJson", "oversized"):
                assert result[key]["http"] == 200
                failed = result[key]["block"]
                assert failed["state"] == "failed"
                assert failed["integrity"] == "failed"
                assert failed["pid"] == 0
                assert failed["startedAt"] == ""
            assert result["reconcile"]["http"] == 200
            assert result["reconcile"]["lagHeader"] == "321"
            assert "S2:probe" in result["reconcile"]["data"]
            assert result["reconcile"]["data"]["S2:probe"]["evidence_state"] == "UNVERIFIED"
            assert result["reconcileMissing"]["http"] == 200
            assert result["reconcileMissing"]["lagHeader"] == "0"
            assert result["reconcileMissing"]["data"] == {}

        def self_check():
            return {
                "status_file_exists": os.path.isfile(status_path),
                "status_file_size": os.path.getsize(status_path) if os.path.isfile(status_path) else 0,
                "http_healthy": result["healthy"]["http"],
                "http_missing": result["missing"]["http"],
                "http_bad": result["badJson"]["http"],
                "http_reconcile": result["reconcile"]["http"],
                "bridge_pid": os.getpid(),
                "worker_pid_reported": result["healthy"]["block"]["pid"],
                "_measure": {
                    "healthy": {k: v for k, v in result["healthy"].items() if k != "block"},
                    "lagHeader": result["reconcile"]["lagHeader"],
                    "failed_fallbacks": [result[k]["block"]["state"] for k in ("missing", "badJson", "oversized")],
                },
            }

        _red_green("W3B-T5-healthz-reconcile", red, green, self_check)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


# ---------------------------------------------------------------------------
# 5b. healthz b7：startedAt 严格 ISO（W5 D1）+ legacy 缺 status 省略块（W5 D2）
# ---------------------------------------------------------------------------


def _write_status_file(status_path: str, doc: dict) -> None:
    with open(status_path, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, ensure_ascii=False)


def test_healthz_b7_started_at_strict_iso(monkeypatch, tmp_path):
    b7dir = os.path.join(str(tmp_path), "b7_iso")
    os.makedirs(b7dir, exist_ok=True)
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
    status_path = os.path.join(b7dir, proto.STATUS_FILENAME)

    def measure():
        base = _valid_status()
        _write_status_file(status_path, {**base, "startedAt": "2026-10-29 00:00:00+00:00"})
        space = bridge.b7_healthz_block()
        _write_status_file(status_path, {**base, "startedAt": "2026-10-29T00:00:00Z"})
        z_suffix = bridge.b7_healthz_block()
        _write_status_file(status_path, {**base, "startedAt": "2026-10-29T00:00:00"})
        naive = bridge.b7_healthz_block()
        _write_status_file(status_path, base)
        normal = bridge.b7_healthz_block()
        return {"space": space, "z": z_suffix, "naive": naive, "normal": normal,
                "statusSize": os.path.getsize(status_path)}

    result = {}

    def red():
        result.update(measure())
        assert result["space"]["startedAt"] == "2026-10-29 00:00:00+00:00", (
            "反事实：空格分隔的 startedAt 被原样透传才成立"
        )

    def green():
        space = result["space"]
        assert space["state"] == "failed"
        assert space["integrity"] == "failed"
        assert space["startedAt"] == ""
        assert result["z"]["startedAt"] == "2026-10-29T00:00:00+00:00"
        assert result["naive"]["startedAt"] == "2026-10-29T00:00:00+00:00"
        normal = result["normal"]
        assert normal["startedAt"] == "2026-10-29T00:00:00+00:00"
        for field in bridge._B7_BLOCK_FIELDS:
            assert field in normal
        assert normal["pid"] == _LIVE_PID

    def self_check():
        return {
            "status_file_exists": os.path.isfile(status_path),
            "status_file_size": result.get("statusSize", 0),
            "space_separator_state": result["space"]["state"],
            "z_suffix_started_at": result["z"]["startedAt"],
            "naive_started_at": result["naive"]["startedAt"],
            "pid": os.getpid(),
            "_measure": {
                "space": result["space"]["state"],
                "z": result["z"]["startedAt"],
                "naive": result["naive"]["startedAt"],
                "normal": result["normal"]["startedAt"],
            },
        }

    _red_green("W3B-T5b-started-at-strict-iso", red, green, self_check)


def test_healthz_b7_engine_absence_semantics(monkeypatch, tmp_path):
    b7dir = os.path.join(str(tmp_path), "b7_engine")
    os.makedirs(b7dir, exist_ok=True)
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    status_path = os.path.join(b7dir, proto.STATUS_FILENAME)

    def measure():
        monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
        ldr_missing = bridge.b7_healthz_block()
        monkeypatch.setenv("EUREKA_B7_ENGINE", "legacy")
        legacy_missing = bridge.b7_healthz_block()
        monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
        _write_status_file(status_path, _valid_status())
        normal = bridge.b7_healthz_block()
        return {"ldrMissing": ldr_missing, "legacyMissing": legacy_missing,
                "normal": normal, "statusSize": os.path.getsize(status_path)}

    result = {}

    def red():
        result.update(measure())
        assert result["legacyMissing"] is not None, (
            "反事实：legacy 缺 status 若仍输出 failed 块（未启用被误报为故障）才成立"
        )

    def green():
        assert result["legacyMissing"] is None
        assert result["ldrMissing"]["state"] == "failed"
        assert result["ldrMissing"]["integrity"] == "failed"
        assert result["ldrMissing"]["pid"] == 0
        normal = result["normal"]
        for field in bridge._B7_BLOCK_FIELDS:
            assert field in normal
        assert normal["pid"] == _LIVE_PID
        assert normal["state"] == "running"

    def self_check():
        return {
            "status_file_exists": os.path.isfile(status_path),
            "status_file_size": result.get("statusSize", 0),
            "ldr_missing_state": result["ldrMissing"]["state"],
            "legacy_missing_is_none": result["legacyMissing"] is None,
            "normal_fields": len(result["normal"]),
            "pid": os.getpid(),
            "_measure": {
                "ldrMissing": result["ldrMissing"]["state"],
                "legacyMissing": result["legacyMissing"],
                "normalPid": result["normal"]["pid"],
            },
        }

    _red_green("W3B-T5c-engine-absence-semantics", red, green, self_check)


# ---------------------------------------------------------------------------
# 6. 静态 grep：桥无 reconcile_anchors；consumer ldr 分支无 reconcile_all
# ---------------------------------------------------------------------------


def _step_ended_block(source: str) -> str:
    # F37 D2 重构（2026-10-29）：事件类型先归一到 `_event_type`，step.ended 分支保留
    # 同一语义；标记随重构更新，判定对象仍是「step.ended 分支块」。
    marker = 'if _event_type == "session.next.step.ended":'
    index = source.find(marker)
    assert index >= 0, "未找到 step.ended 分支"
    indent = len(source[:index].splitlines()[-1]) - len(
        source[:index].splitlines()[-1].lstrip()
    )
    lines = source[index:].splitlines()
    block = [lines[0]]
    for line in lines[1:]:
        if not line.strip():
            block.append(line)
            continue
        current = len(line) - len(line.lstrip())
        if current <= indent:
            break
        block.append(line)
    return "\n".join(block)


def _turn_boundary_block(source: str) -> str:
    """抽取 `_b7_turn_boundary` 函数体（F37 D2 后 ldr/legacy 扇出收敛于此）。"""
    marker = "def _b7_turn_boundary("
    index = source.find(marker)
    assert index >= 0, "未找到 _b7_turn_boundary"
    lines = source[index:].splitlines()
    block = [lines[0]]
    for line in lines[1:]:
        if not line.strip():
            block.append(line)
            continue
        if not line[:1].isspace():
            break
        block.append(line)
    text = "\n".join(block)
    # 去 docstring：静态断言只看代码体（注释里提到 legacy 提交不算热路径调用）。
    start = text.find('"""')
    if start >= 0:
        end = text.find('"""', start + 3)
        if end >= 0:
            text = text[:start] + text[end + 3:]
    return text


def test_static_hot_path_no_reconcile():
    bridge_source = open(bridge.__file__, "r", encoding="utf-8").read()
    consumer_source = open(gov.__file__, "r", encoding="utf-8").read()
    block = _step_ended_block(consumer_source)
    boundary = _turn_boundary_block(consumer_source)

    def red():
        assert "reconcile_anchors" in bridge_source, "反事实：桥源码若含 reconcile_anchors 调用才成立"
        assert "_RECONCILE_EXECUTOR.submit(reconcile_all)" not in boundary, (
            "反事实：ldr 分支若已完全移除 legacy 提交，此处才不出现"
        )

    def green():
        assert "reconcile_anchors" not in bridge_source
        # step.ended 分支仍走统一回合边界（D2 后不再内联 kick/legacy 判断）
        assert '_b7_turn_boundary("step.ended"' in block
        # 统一边界内：ldr 只 kick（经 _b7_kick_quiet 包装），legacy 才提交 reconcile_all
        assert "b7_kick" in boundary
        assert "b7_engine_is_legacy()" in boundary
        assert boundary.index("_RECONCILE_EXECUTOR.submit") > boundary.index("b7_engine_is_legacy()")
        assert boundary.count("_RECONCILE_EXECUTOR.submit") == 1

    def self_check():
        return {
            "bridge_source_bytes": len(bridge_source.encode("utf-8")),
            "step_block_lines": len(block.splitlines()),
            "boundary_block_lines": len(boundary.splitlines()),
            "reconcile_anchors_in_bridge": bridge_source.count("reconcile_anchors"),
            "legacy_submit_in_block": boundary.count("_RECONCILE_EXECUTOR.submit"),
            "pid": os.getpid(),
            "_measure": {
                "bridge_reconcile_anchors": bridge_source.count("reconcile_anchors"),
                "boundary_b7_kick": boundary.count("b7_kick"),
            },
        }

    _red_green("W3B-T6-static-hot-path", red, green, self_check)


# ---------------------------------------------------------------------------
# 7. 一键停 worker：只杀自有 PID + 无可见窗 + 宿主开关
# ---------------------------------------------------------------------------


def _visible_window_count(pid: int) -> int:
    if os.name != "nt":  # pragma: no cover - 本机 win32
        return 0
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    count = [0]

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def _callback(hwnd, _lparam):
        window_pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(window_pid))
        if int(window_pid.value) == int(pid) and user32.IsWindowVisible(hwnd):
            count[0] += 1
        return True

    user32.EnumWindows(_callback, 0)
    return count[0]


def _wait_dead(pid: int, timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not proto.pid_alive(pid):
            return True
        time.sleep(0.05)
    return not proto.pid_alive(pid)


def test_worker_host_spawn_and_stop_only_own_pid(monkeypatch, tmp_path):
    b7dir = os.path.join(str(tmp_path), "b7_host")
    monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
    monkeypatch.setenv("EUREKA_B7_WORKER_HOST", "bridge")
    monkeypatch.delenv("EUREKA_B7_GUARD", raising=False)
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    # 路径确定性守卫（主判据）：桥的 b7 目录必须在本次 tmp_path 下、绝不落真实 data/b7
    _b7_shared_guard.assert_isolated(
        bridge.b7_dir_path(), [str(tmp_path)], label="bridge.b7_dir_path"
    )
    bridge.b7_stop_worker_host()

    guard_env = dict(os.environ)
    guard_env["EUREKA_B7_GUARD"] = "1"
    guard_decision = bridge.b7_should_host_worker(guard_env)
    off_env = dict(os.environ)
    off_env.pop("EUREKA_B7_GUARD", None)
    off_env["EUREKA_B7_WORKER_HOST"] = "off"
    off_decision = bridge.b7_should_host_worker(off_env)

    command = [sys.executable, "-c", "import time; time.sleep(120)"]
    bridge_pid = os.getpid()
    result = {}
    try:
        start = bridge.b7_start_worker_host(command=command)
        pid = int(start.get("pid") or 0)
        _b7_shared_guard.record_test_pid(pid)
        alive = pid > 0 and proto.pid_alive(pid)
        log_path = log_rotation.b7_worker_log_path(bridge.b7_log_dir())
        windows = _visible_window_count(pid) if pid > 0 else -1
        result.update({"start": start, "pid": pid, "alive": alive,
                       "windows": windows, "logPath": log_path,
                       "logExists": os.path.isfile(log_path)})

        def red():
            assert result["alive"] is False, "反事实：worker 尚未启动时存活判定才为 False"

        def green():
            assert result["start"].get("started") is True
            assert result["pid"] > 0 and result["pid"] != bridge_pid
            assert result["alive"] is True
            assert result["windows"] == 0, "worker 必须无可见窗"
            assert result["logExists"] is True, "worker stdout/stderr 应落 b7_worker.log"
            assert guard_decision is False, "EUREKA_B7_GUARD=1 时桥不得 spawn"
            assert off_decision is False, "host=off 时桥不得 spawn"

        def self_check():
            return {
                "worker_pid": result["pid"],
                "bridge_pid": bridge_pid,
                "pid_differs": result["pid"] != bridge_pid,
                "visible_windows": result["windows"],
                "log_path": result["logPath"],
                "log_exists": result["logExists"],
                "_measure": {"worker_pid": result["pid"], "windows": result["windows"]},
            }

        _red_green("W3B-T7-worker-host-spawn-window", red, green, self_check)
    finally:
        stop = bridge.b7_stop_worker_host(timeout_s=5.0)
        dead = _wait_dead(result["pid"]) if result.get("pid") else True
        snapshot = bridge.b7_worker_host_snapshot()
        assert stop["pid"] == result["pid"]
        assert dead, "stop 后自有 worker PID 必须已退出"
        assert snapshot["pid"] == 0 and snapshot["running"] is False
        assert proto.pid_alive(bridge_pid), "桥自身不得被停"
        _record(
            "W3B-T7b-worker-host-stop",
            {"stoppedPid": stop["pid"], "dead": dead},
            {"bridgeAlive": proto.pid_alive(bridge_pid), "snapshotPid": snapshot["pid"]},
        )


# ---------------------------------------------------------------------------
# 8. 日志轮转接线（writer 线程 + W5 helper；归档不删）
# ---------------------------------------------------------------------------


def test_async_log_writer_rotates_and_archives(tmp_path):
    log_path = os.path.join(str(tmp_path), "bridge.log")
    policy = log_rotation.RotationPolicy(max_bytes=512, backup_count=2)
    writer = bridge._AsyncLogWriter(log_path, policy)
    for index in range(40):
        writer.emit(
            logging.LogRecord(
                name="u0.bridge", level=logging.INFO, pathname=__file__, lineno=index,
                msg="w3b-log-rotation-line-%03d-%s" % (index, "x" * 40),
                args=(), exc_info=None,
            )
        )
        if index % 5 == 4:
            time.sleep(0.25)  # 让 writer 线程按批落盘（多批才有轮转）
    deadline = time.monotonic() + 6.0
    archives: list = []
    while time.monotonic() < deadline:
        archives = log_rotation.list_archives(log_path)
        if archives:
            break
        time.sleep(0.1)
    time.sleep(0.3)
    writer.close()
    live_size = os.path.getsize(log_path) if os.path.isfile(log_path) else 0

    def red():
        assert not archives, "反事实：不做轮转时归档区才为空"

    def green():
        assert archives, "应至少产生一个归档（归档不删）"
        assert all(os.path.getsize(path) > 0 for path in archives)
        assert os.path.isfile(log_path)
        assert live_size <= policy.max_bytes * 4, "活动文件必须保持有界（单批上限内）"
        assert writer._rotations >= 1

    def self_check():
        return {
            "archive_count": len(archives),
            "archives": archives[:3],
            "live_size": live_size,
            "rotations": writer._rotations,
            "dropped": writer._dropped,
            "_measure": {"archive_count": len(archives), "live_size": live_size},
        }

    _red_green("W3B-T8-log-rotation", red, green, self_check)


# ---------------------------------------------------------------------------
# 8b. 宿主死亡看护：桥 spawn 的 worker 必须带 parent pid（防孤儿）
# ---------------------------------------------------------------------------


def test_worker_env_carries_parent_pid():
    env = bridge._b7_worker_env()

    def red():
        assert env.get("EUREKA_B7_PARENT_PID") == "0", "反事实：未注入 parent pid"

    def green():
        assert env.get("EUREKA_B7_PARENT_PID") == str(os.getpid())
        assert env.get("EUREKA_B7_DIR")

    def self_check():
        return {
            "parentPid": env.get("EUREKA_B7_PARENT_PID"),
            "b7Dir": env.get("EUREKA_B7_DIR"),
            "ledger": env.get("EUREKA_B7_LEDGER"),
            "_measure": {"parentPid": env.get("EUREKA_B7_PARENT_PID")},
        }

    _red_green("W3B-T8b-worker-parent-pid", red, green, self_check)


# ---------------------------------------------------------------------------
# 9. 端到端：worker 求值 → outbox → 桥轻提交器 → U1（本支线的真实链路）
# ---------------------------------------------------------------------------


_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def test_worker_outbox_to_u1_end_to_end(tmp_path):
    """真实 worker 子进程推理出 outbox，桥提交器把它写成 U1；第二趟不重复。"""
    module_root = os.path.dirname(os.path.abspath(__file__))
    worker_path = os.path.join(module_root, "b7_worker.py")
    ledger = os.path.join(str(tmp_path), "u1_events.jsonl")
    open(ledger, "w", encoding="utf-8").close()
    anchors = os.path.join(str(tmp_path), "anchors")
    os.makedirs(anchors, exist_ok=True)
    # W4 r3 发射范围：只有 UNVERIFIED / CONTRADICTED 开 span。本 E2E 用 2 个
    # `未闭合`（UNVERIFIED）fixture 保留「多行单写 + 幂等」覆盖；NO_CLAIM 不发射
    # 由 test_b7_worker.py::test_no_claim_and_supported_do_not_open_spans 专项钉死。
    for ref, status in (("S2:probe", "未闭合"), ("S3a:Case6:步1", "未闭合")):
        payload = {"id": ref, "status": status, "checkpoint_ref": ref}
        name = ref.replace(":", "_") + ".json"
        with open(os.path.join(anchors, name), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
    b7dir = os.path.join(str(tmp_path), "b7")
    proto.ensure_b7_dir(b7dir)
    proto.write_tick(b7dir, proto.Tick(generation=1, reason="step.ended"))
    env = dict(os.environ)
    env.update({
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "PYTHONPATH": os.path.dirname(module_root),
    })
    proc = subprocess.run(
        [sys.executable, "-u", worker_path, "--once", "--b7-dir", b7dir,
         "--ledger", ledger, "--anchors", anchors, "--json"],
        cwd=str(tmp_path), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120,
        creationflags=_CREATE_NO_WINDOW,
    )
    outbox_rows_before = _file_lines(os.path.join(b7dir, proto.OUTBOX_FILENAME))
    committer = bridge._B7OutboxCommitter(
        b7_dir=b7dir, ledger_provider=lambda: _FileLedger(ledger), poll_s=0.05
    )
    stats_first = committer.run_once()
    ledger_lines_after = _file_lines(ledger)
    outbox_rows_after = _file_lines(os.path.join(b7dir, proto.OUTBOX_FILENAME))
    stats_second = committer.run_once()
    ledger_lines_second = _file_lines(ledger)

    def red():
        assert outbox_rows_before == 0, "反事实：worker 未产出时必须为空"

    def green():
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert outbox_rows_before == 2, "worker 应推出 2 条开放证据"
        assert stats_first["committed"] == 2
        assert ledger_lines_after == 2, "桥提交器必须把 2 条写进 U1"
        assert outbox_rows_after == 0, "提交成功后 outbox 必须清空"
        assert stats_second["committed"] == stats_first["committed"] and ledger_lines_second == 2, (
            "重放不得重复（committed 为累计计数，二跑应不增）"
        )

    def self_check():
        return {
            "worker_pid_line": (proc.stdout or "").strip().splitlines()[-1][:160],
            "outbox_rows_before": outbox_rows_before,
            "committed_first": stats_first["committed"],
            "ledger_lines_after": ledger_lines_after,
            "outbox_rows_after": outbox_rows_after,
            "committed_second_cumulative": stats_second["committed"],
            "_measure": {"outbox_rows_before": outbox_rows_before,
                         "ledger_lines_after": ledger_lines_after},
        }

    _red_green("W3B-T9-worker-outbox-u1-e2e", red, green, self_check)
