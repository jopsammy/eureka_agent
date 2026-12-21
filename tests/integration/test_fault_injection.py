# -*- coding: utf-8 -*-
"""L5 故障注入（2026-08-26 策略文档 §八 Batch 3）。

两类恢复不变量：
1. 核被杀 → 调用面报清晰连接错误（不悬挂）→ 核重启后调用面自愈。
2. 桥接 HTTP 面重启 → 事务账本（文件 JSONL）零丢失：投影从文件完整重建，
   事务可继续推进到终态（本测试用 GN-004 自动路由 + 离线父会话，快速确定性）。

2026-11-18（f24 GB1 · A2 D-T5）：GN-004 自 2026-11-16 语义切薄后**不再经人类裁决**
（`madoka_orchestrator.is_human_review_required()` 对 GN-004 恒 False，自动
`decision_approved` + 异步 dispatch；`build_submission_question()` 对 GN-004 raise）。
本用例按 2.0.0 真实语义断言：spawn 失败必须收口 `execution_failed`（G-21 修复后为绿；
修复前为产品红，见 test_reports/f24gb/gb1_static_20261116/dts5_a2/PRODUCT_RED_GATE.md）。

边界登记：桥接「进程级」重启需要 submission store 路径的环境变量支持
（当前仅代码 API reset_submission_store），本测试用「新 SubmissionStore 实例
从同一账本文件重建投影」等价模拟进程冷启动的状态重建语义。
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import tempfile
import threading
import time
import uuid
from unittest import mock

import pytest

from conftest import KERNEL_LOG, REPO_ROOT, _free_port, _wait_health, KERNEL_BIN, OPENCODE_CONFIG

import httpx


def _spawn_kernel() -> tuple[subprocess.Popen, str, object]:
    if not os.path.exists(KERNEL_BIN):
        pytest.skip(f"核二进制不存在: {KERNEL_BIN}")
    if not os.path.exists(OPENCODE_CONFIG):
        pytest.skip("核配置不存在——先跑 Cherry dev 或 madoka production-apply")
    port = _free_port()
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")}
    env["NO_PROXY"] = "*"
    log = open(KERNEL_LOG, "a", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [KERNEL_BIN, "serve", "--port", str(port)],
        cwd=REPO_ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
     creationflags=(0x08000000 if os.name == "nt" else 0))
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_health(f"{url}/api/health", timeout=30.0)
    except Exception:
        proc.terminate()
        log.close()
        raise
    return proc, url, log


def _stop_kernel(proc, log) -> None:
    proc.kill()
    try:
        proc.wait(timeout=10)
    except Exception:
        pass
    log.close()


def test_kernel_kill_and_restart_recovers():
    """核被杀：调用面报连接错误（不悬挂）；核重启：调用面自愈。"""
    from 模块0_核适配层 import u0_kernel_adapter as kernel

    old_base = kernel.KERNEL_BASE_URL
    proc, url, log = _spawn_kernel()
    try:
        kernel.KERNEL_BASE_URL = url
        # 核活着：建会话成功（create_session 返回裸 Session.Info dict）
        session = asyncio.run(kernel.create_session())
        assert session["id"]

        # 杀核：调用面必须快速报连接错误，不得悬挂
        _stop_kernel(proc, log)
        with pytest.raises(kernel.KernelConnectionError):
            asyncio.run(kernel.create_session())

        # 核重启（新端口）：调用面自愈
        proc2, url2, log2 = _spawn_kernel()
        try:
            kernel.KERNEL_BASE_URL = url2
            session2 = asyncio.run(kernel.create_session())
            assert session2["id"]
        finally:
            _stop_kernel(proc2, log2)
    finally:
        kernel.KERNEL_BASE_URL = old_base


def test_bridge_restart_rebuilds_projection_from_ledger():
    """桥接 HTTP 面重启 + 账本冷重建：投影零丢失（version 不变）+ 失败收口不变量。

    2026-11-18（f24 GB1 · A2 D-T5）：GN-004 2.0.0 语义切薄——观察入口无授权语义，
    上交即 madoka 自动 `decision_approved`（decision.value=allow）并异步 dispatch；
    不再有 awaiting_human / 批准请示卡，deny 路径对 GN-004 不适用。
    本用例据 2.0.0 真实语义断言（2026-11-19 G-21 修复后）：
      ① 事务终止于 `execution_failed`（spawn 失败收口；修复前滞留 decision_approved）；
      ② 核心 oracle：冷重建后 `version` 与收口前一致（账本零丢失、投影可重建）；
      ③ 账本链 = accepted → question_asked → human_approved → dispatch_started
         （未派生哨兵）→ execution_failed（事务留痕完整、可审计）；
      ④ `decision.value == "allow"` 在冷重建前后保持一致。
    闸门包：test_reports/f24gb/gb1_static_20261116/dts5_a2/PRODUCT_RED_GATE.md；
    变更档：20261119_模块0_G21_GN004spawn失败收口.md。

    隔离说明：核基址钉到「私有未监听端口」复现核不可达（不触碰共享核 4096/桥 8770）；
    U1 ledger 注入内存替身，防真实 U1 落盘；madoka 能力门控钉 eureka 态（不与外部
    dev 的持久化开关耦合），只验证事务收口/账本重建。
    """
    from 模块0_核适配层 import u0_governance_consumer as gov
    from 模块0_核适配层 import u0_http_bridge as bridge_mod
    from 模块0_核适配层 import u0_kernel_adapter as kernel

    class _MemoryLedger:
        """内存 U1（append + replay 鸭子类型；防止失败留痕写入真实 U1 数据域）。"""

        def __init__(self) -> None:
            self.events: list = []

        def append(self, event: dict) -> None:
            self.events.append(event)

        def replay(self, checkpoint_ref: str) -> list:
            return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    tmp = tempfile.TemporaryDirectory()
    store_path = os.path.join(tmp.name, "submission_events.jsonl")
    anchors_dir = os.path.join(tmp.name, ".anchors")
    sid = f"itest-restart-{uuid.uuid4().hex[:8]}"

    old_base = kernel.KERNEL_BASE_URL
    # 离线父会话 + 核不可达：free_port 返回时已释放监听 → 确定性连接拒绝
    kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{_free_port()}"

    gov.configure(stage_id="ITEST", anchors_dir=anchors_dir, homura_mode="real")
    gov._STATE["ledger"] = _MemoryLedger()
    gov._STATE["ready"] = False
    gov.reset_submission_store(store_path)
    assert gov._ensure_ready()

    # 隔离：`/api/governance/submit` 受 madoka 门控（chat 态返回 503 madoka_inactive）。
    # 本用例验证事务收口 + 账本冷重建，与被测门控无关——显式钉 eureka 态，
    # 不依赖外部 dev 进程的持久化 madoka_state（避免环境耦合导致假红/不可判定）。
    from 模块3_控制面闸门 import madoka_state as _madoka_state

    _cap_patcher = mock.patch.object(
        _madoka_state, "is_capability_available", return_value=True
    )
    _enabled_patcher = mock.patch.object(
        _madoka_state, "is_enabled", return_value=True
    )
    _cap_patcher.start()
    _enabled_patcher.start()

    server1 = bridge_mod.create_bridge_server("127.0.0.1", 0)
    threading.Thread(target=server1.serve_forever, daemon=True).start()
    url1 = f"http://127.0.0.1:{server1.server_address[1]}"
    client = httpx.Client(trust_env=False, timeout=10.0)

    def _status(url: str) -> dict:
        r = client.get(f"{url}/api/governance/submission/{sid}/status")
        assert r.status_code == 200, r.text
        body = r.json()
        return body.get("data") if isinstance(body, dict) and "data" in body else body

    try:
        # 1. 提交（GN-004：自动 allow+decision_approved，随即异步 dispatch → spawn 失败）
        #    （2026-08-26 实证：桥接 200 也可能包 data.ok=false——必须断言业务层 ok）
        envelope = {
            "submission_type": "GN-004",
            "submission_id": sid,
            "initiator": "itest",
            "target": "probe-targets/itest-restart-target.txt",
            "what": "桥接重启故障注入测试产出物",
            "why": "L5：验证桥接重启后账本投影零丢失 + spawn 失败必须收口",
            "excluded_alternatives": ["不做重启故障注入（恢复不变量无锚）"],
            "session_id": "itest-offline-parent",
        }
        r = client.post(f"{url1}/api/governance/submit", json=envelope)
        assert r.status_code == 200, r.text
        submit_body = r.json().get("data") or {}
        assert submit_body.get("ok"), f"上交被业务层拒绝: {r.text}"

        # 1b. G-21（2026-11-19 修复）：spawn 失败（离线核连接拒绝）必须收口终态。
        #     修复前事务滞留 decision_approved（产品红，见 PRODUCT_RED_GATE.md）；
        #     修复后 decision_approved --哨兵 dispatch_started--> dispatching
        #     --execution_failed--> execution_failed。
        deadline = time.monotonic() + 20.0
        before = _status(url1)
        while time.monotonic() < deadline and str(before.get("status") or "") != "execution_failed":
            time.sleep(0.2)
            before = _status(url1)
        assert before.get("status") == "execution_failed", (
            "产品红：GN-004 spawn 失败未收口终态——事务滞留 "
            f"{before.get('status')!r}（期望 execution_failed）；"
            f"全量投影: {json.dumps(before, ensure_ascii=False, default=str)}"
        )
        assert str((before.get("decision") or {}).get("value") or "") == "allow", (
            f"GN-004 自动批准值必须为 allow（无授权语义观察入口），实际 {before.get('decision')}"
        )
        version_before = before.get("version")

        # 2. 关桥接 HTTP 面（模拟进程重启的 socket 层）
        # R17-B1 keep-alive 语义（2026-10-11 变更档 20261011_模块0_R17桥槽位解耦实施.md）：
        # shutdown()+server_close() 只关闭监听套接字；已建立的 keep-alive 连接仍会被
        # 存活 handler 响应（旧「关桥后请求必拒」断言因此失效）。新语义 = 「新连接必失败」：
        # 先关闭旧 client（含连接池），再新建连接发起请求。
        server1.shutdown()
        server1.server_close()
        client.close()  # 关闭旧 keep-alive 连接（不依赖存活 handler 的善后时机）
        probe_client = httpx.Client(trust_env=False, timeout=3.0)
        try:
            with pytest.raises(Exception):
                probe_client.get(f"{url1}/api/governance/submission/{sid}/status", timeout=3.0)
        finally:
            probe_client.close()

        # 3. 账本冷重建（新 SubmissionStore 从同一 JSONL 重建投影 = 进程冷启动语义）
        gov.reset_submission_store(store_path)

        # 4. 新桥接实例：投影与重启前完全一致（核心 oracle：版本不漂移）
        server2 = bridge_mod.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=server2.serve_forever, daemon=True).start()
        url2 = f"http://127.0.0.1:{server2.server_address[1]}"
        client = httpx.Client(trust_env=False, timeout=10.0)
        after = _status(url2)
        assert after.get("status") == "execution_failed", json.dumps(after, ensure_ascii=False, default=str)
        assert str((after.get("decision") or {}).get("value") or "") == "allow", (
            f"冷重建后自动批准语义丢失/漂移，实际 {after.get('decision')}"
        )
        assert after.get("version") == version_before, (
            f"重启后投影版本漂移: before={version_before} after={after.get('version')}"
        )

        # 4b. 账本文件完整链：accepted → question_asked → human_approved
        #     → dispatch_started（未派生哨兵）→ execution_failed（G-21 收口）。
        with open(store_path, encoding="utf-8") as f:
            events = [json.loads(line) for line in f if line.strip()]
        types = [e["event_type"] for e in events if e.get("submission_id") == sid]
        assert types == [
            "accepted", "question_asked", "human_approved",
            "dispatch_started", "execution_failed",
        ], f"账本链不完整/未收口: {types}"

        # 6. 终态收口不变量（G-21 修复后为绿断言；修复前为产品红）：
        #    spawn 失败必须收口 execution_failed（不再滞留 decision_approved）。
        #    观察窗口 10s 仅防异步观察器延迟。
        settle_deadline = time.monotonic() + 10.0
        final = _status(url2)
        while time.monotonic() < settle_deadline:
            if str(final.get("status") or "").startswith("execution_"):
                break
            time.sleep(0.5)
            final = _status(url2)
        assert final.get("status") == "execution_failed", (
            "GN-004 spawn 失败未收口终态——事务滞留 "
            f"{final.get('status')!r}（期望 execution_failed）。"
            "根因（修复前）：u0_governance_consumer.py 在 decision_approved 直接 "
            "report_execution(False)，被 submission_store 迁移表拒绝且被 "
            "except Exception: pass 吞掉；修复 = 复用哨兵 dispatch_started。"
            f"（核心 oracle 已通过：version {version_before}=={after.get('version')}，"
            f"decision.value={before.get('decision', {}).get('value')!r}）"
            f" 全量投影: {json.dumps(final, ensure_ascii=False, default=str)}"
        )

        server2.shutdown()
        server2.server_close()
    finally:
        _enabled_patcher.stop()
        _cap_patcher.stop()
        client.close()
        kernel.KERNEL_BASE_URL = old_base
        gov._STATE["ledger"] = None
        gov._STATE["ready"] = False
        gov.reset_submission_store(None)
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")
        # 还原 U2 的 ledger 接线（内存替身仅本用例隔离用，不外溢到后续用例）
        try:
            from 模块1_治理事件日志 import u1_governance_ledger
            from 模块2_状态投影引擎 import set_ledger

            set_ledger(u1_governance_ledger)
        except Exception:  # noqa: BLE001 —— 还原失败不阻断清理
            pass
        tmp.cleanup()
