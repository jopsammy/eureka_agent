# -*- coding: utf-8 -*-
"""时序故障注入测试族 Batch 3：跨进程集成实证（2026-08-27）。

父锚点：.trae/documents/20260827_模块0_时序故障注入测试族立项.md（§四 Batch 3 +
harness 扩展点 O-5）；修复细节锚点：20260827_模块0_时序测试族Batch1治理链修复.md。

目的：Batch 1/2 在单测/服务层修掉的缺陷，用真核（opencode serve 子进程）+ 进程内
真桥接 + 真账本在集成层实证「修复在真实进程拓扑下成立」。六条用例均为对已修复
缺陷的集成层**正向断言**——若跑出红 = 修复在集成层不成立，如实上报红证据，
禁止改断言迁就。

纪律（继承立项 §三）：窗口全部 env/monkeypatch 缩到测试值，禁止 sleep 撞概率；
「永久」类断言一律转写为有限观察窗口判据并在注释记录窗口依据。

覆盖映射：
- I-01 ↔ T-17 桥接 SSE 断流重连（杀核→核恢复→事件帧仍到达 + 重连日志证据）
- I-02 ↔ T-04 治理请示不丢失（S4.5 T8 改写：U6 通道三层等价断言——gateway 捕获
  awaiting_human/question_card + 降级 warning 落账 + 「无订阅不丢失」由 T6 钉子用例承载）
- I-03 ↔ T-12 wait=true 超时失败关闭（窗口缩 2s→504 + 桥接不死）
- I-04 ↔ T-08 submitted/decision_approved 崩溃窗口恢复（recover_unconfirmed）
- I-05 ↔ T-09 投影冷重建（重启桥接实例→断面含重启前 checkpoints）
- I-06 ↔ T-06 终态观察器核重启收口（上限缩 3→execution_failed 非死循环）
"""
from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from typing import Optional

import httpx
import pytest

# ---- 公共件 -----------------------------------------------------------------------


def _envelope(submission_id: str, **extra) -> dict:
    """最小合法治理上交信封（gn004 型无需 contract/anchor payload）。"""
    env = {
        "submission_type": "GN-004",
        "submission_id": submission_id,
        "initiator": "itest",
        "target": "probe-targets/itest-timing-target.txt",
        "what": "时序故障注入集成实证产出物",
        "why": "Batch 3：已修缺陷在真核+真桥接进程拓扑下的集成层实证",
        "excluded_alternatives": ["不做跨进程集成实证（修复在真实进程拓扑下无证据）"],
    }
    env.update(extra)
    return env


def _submission_status(client: httpx.Client, base_url: str, submission_id: str) -> dict:
    r = client.get(f"{base_url}/api/governance/submission/{submission_id}/status")
    assert r.status_code == 200, r.text
    body = r.json()
    return body.get("data") if isinstance(body, dict) and "data" in body else body


def _wait_submission_status(
    client: httpx.Client, base_url: str, submission_id: str, want: str, timeout: float
) -> dict:
    """条件等待事务到指定状态（窗口化判据；非 sleep 撞概率）。"""
    deadline = time.monotonic() + timeout
    last: dict = {}
    while time.monotonic() < deadline:
        last = _submission_status(client, base_url, submission_id)
        if last.get("status") == want:
            return last
        time.sleep(0.25)
    raise AssertionError(
        f"窗口 {timeout}s 内事务未到 {want}：实际 {last.get('status')} "
        f"（{json.dumps(last, ensure_ascii=False, default=str)[:400]}）"
    )


class _SseStream:
    """桥接 SSE 客户端：后台线程逐帧解析 JSON 事件，主线程按窗口轮询断言。

    httpx 流式读取（trust_env=False 直连），帧格式 data: <json>\\n\\n；
    close() 关 client 使读取线程退出（daemon 双保险）。
    """

    def __init__(self, url: str) -> None:
        self.url = url
        self.events: list[dict] = []
        self.status: Optional[int] = None
        self.error: Optional[BaseException] = None
        self._client = httpx.Client(trust_env=False, timeout=None)
        self._thread = threading.Thread(target=self._run, daemon=True, name="itest-sse-reader")
        self._thread.start()

    def _run(self) -> None:
        try:
            with self._client.stream("GET", self.url) as resp:
                self.status = resp.status_code
                if resp.status_code != 200:
                    return
                data_lines: list[str] = []
                for line in resp.iter_lines():
                    if line == "":
                        if data_lines:
                            try:
                                self.events.append(json.loads("\n".join(data_lines)))
                            except ValueError:
                                pass  # 非 JSON 帧跳过（与核侧解析器口径一致）
                            data_lines = []
                    elif line.startswith("data:"):
                        data_lines.append(line[len("data:"):].lstrip())
        except Exception as exc:  # noqa: BLE001 —— 读取失败留痕供断言取证
            self.error = exc

    def wait_for(self, predicate, timeout: float, desc: str) -> dict:
        """窗口内等待满足条件的事件帧；超时即 FAIL（有限观察窗口判据）。"""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for evt in list(self.events):
                if predicate(evt):
                    return evt
            time.sleep(0.1)
        raise AssertionError(
            f"窗口 {timeout}s 内未等到事件（{desc}）；已收 {len(self.events)} 帧: "
            f"{[e.get('type') for e in self.events]}；reader 状态: status={self.status} error={self.error}"
        )

    def close(self) -> None:
        try:
            self._client.close()
        except Exception:
            pass


# ---- I-01（T-17 集成实证）：桥接 SSE 断流重连 --------------------------------------


def test_i01_bridge_sse_reconnect_after_kernel_kill(kernel_proc, bridge_stack_factory, monkeypatch, caplog):
    """真桥接订阅真核事件流 → 杀核 → 核同端口恢复 → 断流后事件帧仍能到达订阅者，
    且桥接侧重连日志证据明确。

    硬证据设计：核只在「新 SSE 连接」建立时发 server.connected（opencode
    event.ts 源码锚点）——杀核恢复后订阅者收到**第二个** server.connected，
    即断流重连真实发生的不可伪造证据（旧连接不可能再产出该帧）。
    窗口收缩：重连退避 monkeypatch 缩到测试值（生产 base=1s/attempts=3 会被核
    冷启动 ~10s 耗尽——那不是缺陷而是参数口径）；断言窗口 45s >> 重连退避底噪。
    """
    from 模块0_核适配层 import u0_kernel_adapter as kernel

    monkeypatch.setattr(kernel, "RECONNECT_BASE_DELAY", 0.2)
    monkeypatch.setattr(kernel, "MAX_RECONNECT_ATTEMPTS", 60)
    caplog.set_level(logging.INFO)

    stack = bridge_stack_factory(kernel_url=kernel_proc.url)
    stream = _SseStream(f"{stack['url']}/api/event")
    try:
        first = stream.wait_for(
            lambda e: e.get("type") == "server.connected", 20.0, "首连 server.connected"
        )
        assert first, "首连应收到 server.connected"
        connected_before = sum(1 for e in stream.events if e.get("type") == "server.connected")

        # 故障注入：硬杀核（桥接核流 EOF → _stream_events_with_reconnect 进退避重连）
        kernel_proc.kill()
        kernel_proc.restart()

        # 核恢复后：第二个 server.connected 必须到达（断流后事件帧仍能到达订阅者）
        stream.wait_for(
            lambda e: sum(1 for x in stream.events if x.get("type") == "server.connected") > connected_before,
            45.0,
            "核恢复后的第二个 server.connected（重连硬证据）",
        )
    finally:
        stream.close()

    # 桥接侧重连日志证据（u0.bridge logger）
    assert "SSE 桥接流断流" in caplog.text, (
        "断流后桥接侧应有重连日志（_stream_events_with_reconnect），实际日志无该记录"
    )


# ---- I-02（T-04 集成实证）：治理请示 U6 通道不丢失 ----------------------------------


def test_i02_governance_question_via_u6_channel(kernel_proc, bridge_stack_factory, monkeypatch, caplog):
    """S4.5 T8 改写（主线程裁决 1 三层等价断言）：治理请示经 U6 publish 投递后，
    原断言锚点 `_pending_governance_events`（桥接内部待投队列）对 question_card
    已无生产者——integration 层不再断言 U6 内部队列结构（防再次锚内部实现），
    改为三层等价断言：

    1. 正向：gateway 替身（带 publish）捕获 awaiting_human 信号——state=enter +
       payload.submission_id 键存在（寻址正确性）；治理请示本体（question_card）
       同经该出口投递且寻址齐备（source=governance_submission + submission_id）；
    2. 降级：gateway 未注入 → awaiting_human 落 `_notify_governance_wait` warning +
       question_card 降级跳过 warning（事件不静默丢失，fail-down 落账语义，
       不回退旧通道——双轨红线）；
    3. 「无订阅不丢失」契约级保证：由 T6 钉子用例承载——
       modules/模块6_人机信号网关/test_u6.py::SseEnvelopeLinkTest::
       test_publish_without_subscriber_replayed_on_subscribe
       （F-F 选型复用桥接待投队列三层保证：定向投递→全局回退→每会话待投队列 +
       订阅建立补投），不在 integration 层重复断言。
    """
    from 模块0_核适配层 import u0_governance_consumer as gov_mod
    from 模块0_核适配层 import u0_http_bridge as bridge_mod

    monkeypatch.setattr(bridge_mod, "GOVERNANCE_WAIT_TIMEOUT_S", 2)

    class _RecordingGateway:
        """U6 出口替身：publish 捕获结构化信号，并模拟 U6 入口的标识生成
        （signal_id/question_id 缺失时回填——真实现为 uuid4，见
        u6_human_signal_gateway._ensure_identifiers；写法对齐
        test_u0_governance_submission._FakeU6Gateway）。notify 为 set_signal_gateway
        鸭子类型校验所需的最小实现（gateway 未注入路径走 warning 降级）。"""

        def __init__(self) -> None:
            self.signals: list[dict] = []
            self._seq = 0

        def publish(self, signal: dict) -> None:
            signal = json.loads(json.dumps(signal))
            self._seq += 1
            if not signal.get("signal_id"):
                signal["signal_id"] = f"sig_itest_{self._seq}"
            if signal.get("signal_type") == "question_card":
                question = (signal.get("payload") or {}).get("question") or {}
                if not question.get("question_id"):
                    question["question_id"] = f"q_itest_{self._seq}"
            self.signals.append(signal)

        def notify(self, level: str, content: str) -> None:  # pragma: no cover —— 校验占位
            pass

    stack = bridge_stack_factory(kernel_url=kernel_proc.url)
    client = stack["client"]
    sid_x = f"itest-i02-{uuid.uuid4().hex[:8]}"
    sub_id = f"itest-i02-sub-{uuid.uuid4().hex[:8]}"

    # ① 正向：双注入点接 gateway 替身（consumer question_card + bridge awaiting_human
    #    共享同一 U6 出口——与生产 run_bridge 注入同一 u6 模块同构）
    gateway = _RecordingGateway()
    old_bridge_gw = bridge_mod._SIGNAL_GATEWAY
    old_consumer_gw = gov_mod._STATE.get("signal_gateway")
    bridge_mod.set_signal_gateway(gateway)
    gov_mod._STATE["signal_gateway"] = gateway
    try:
        # 无 SSE 订阅窗口，wait=true 提交（P2a 进入等待时点发 awaiting_human enter；
        # 2s 窗口超时失败关闭 504——超时语义由 i03 钉死，此处仅借用触发信号时点）
        r = client.post(
            f"{stack['url']}/api/governance/submit",
            json={**_envelope(sub_id), "session_id": sid_x, "wait": True},
            timeout=20.0,
        )
        assert r.status_code == 504, f"wait=true 超时应失败关闭 504，实际 {r.status_code}: {r.text[:300]}"
        # 事务不丢：仍持账本 awaiting_human（可续查——原用例「不静默丢事务」语义保留）
        _wait_submission_status(client, stack["url"], sub_id, "awaiting_human", 15.0)

        enters = [
            s for s in gateway.signals
            if s.get("signal_type") == "awaiting_human"
            and (s.get("payload") or {}).get("state") == "enter"
        ]
        assert enters, (
            f"gateway 应捕获 awaiting_human(state=enter) 信号，实际信号类型="
            f"{[s.get('signal_type') for s in gateway.signals]}"
        )
        enter = enters[0]
        assert enter["session_id"] == sid_x, "enter 信号必须按发起会话寻址"
        assert enter["payload"]["submission_id"] == sub_id, "寻址正确性：payload.submission_id 必须命中事务"
        # 治理请示本体（原用例意图）：question_card 经同一 U6 出口投递且寻址齐备
        cards = [s for s in gateway.signals if s.get("signal_type") == "question_card"]
        assert len(cards) == 1, f"上交受理应投递恰好一张 question_card，实际 {len(cards)}"
        assert cards[0]["payload"]["source"] == "governance_submission"
        assert cards[0]["payload"]["question"]["submission_id"] == sub_id
        assert cards[0]["payload"]["question"]["question_id"], "question_id 应由 U6 入口生成（非空）"
    finally:
        bridge_mod._SIGNAL_GATEWAY = old_bridge_gw
        gov_mod._STATE["signal_gateway"] = old_consumer_gw

    # ② 降级：gateway 未注入（恢复 factory 初始无接线态）→ warning 落账不静默
    caplog.set_level(logging.WARNING)
    sid_y = f"itest-i02d-{uuid.uuid4().hex[:8]}"
    sub_y = f"itest-i02d-sub-{uuid.uuid4().hex[:8]}"
    r2 = client.post(
        f"{stack['url']}/api/governance/submit",
        json={**_envelope(sub_y), "session_id": sid_y, "wait": True},
        timeout=20.0,
    )
    assert r2.status_code == 504, f"降级路径不得改变超时失败关闭语义，实际 {r2.status_code}"
    assert "U6 信号网关未注入（set_signal_gateway），治理等待信号降级为日志记录" in caplog.text, (
        "gateway 未注入时 awaiting_human 应落 _notify_governance_wait warning（fail-down 落账不静默）"
    )
    assert "U6 信号网关未注入（configure signal_gateway），question_card 降级跳过" in caplog.text, (
        "gateway 未注入时 question_card 应落降级跳过 warning（不回退旧通道——双轨红线）"
    )


# ---- I-03（T-12 集成实证）：wait=true 超时失败关闭 ----------------------------------


def test_i03_wait_true_timeout_fails_closed(bridge_stack_factory, monkeypatch):
    """GOVERNANCE_WAIT_TIMEOUT_S 缩到 2s → wait=true 提交永不到终态的上交 →
    断言 504 语义返回 + 桥接不死（随后其他端点正常响应）。

    无需核：submit→awaiting_human→超时失败关闭全在桥接/账本侧。窗口判据：
    端到端 < 15s（超时 2s + 调度底噪），>> 即槽位悬挂嫌疑；事务不丢
    （仍持账本 awaiting_human，可经 /status 续查——与修复注释口径一致）。
    """
    from 模块0_核适配层 import u0_http_bridge as bridge_mod

    monkeypatch.setattr(bridge_mod, "GOVERNANCE_WAIT_TIMEOUT_S", 2)

    stack = bridge_stack_factory()
    client = stack["client"]
    sid = f"itest-i03-{uuid.uuid4().hex[:8]}"
    sub_id = f"itest-i03-sub-{uuid.uuid4().hex[:8]}"

    started = time.monotonic()
    r = client.post(
        f"{stack['url']}/api/governance/submit",
        json={**_envelope(sub_id), "session_id": sid, "wait": True},
        timeout=20.0,
    )
    elapsed = time.monotonic() - started

    # 504 语义（KernelTimeoutError 映射）+ 有界返回
    assert r.status_code == 504, f"wait=true 超时应失败关闭为 504，实际 {r.status_code}: {r.text[:300]}"
    error = (r.json().get("error") or {})
    assert error.get("name") == "KernelTimeoutError", f"错误语义应为 KernelTimeoutError: {r.text[:300]}"
    assert "超时" in str(error.get("message")), f"错误消息应含超时语义: {r.text[:300]}"
    assert elapsed < 15.0, f"wait=true 应在超时（2s）后快速失败关闭，实际 {elapsed:.2f}s"

    # 桥接不死：其他端点正常响应 + 事务未丢（仍 awaiting_human，可续查）
    after = _submission_status(client, stack["url"], sub_id)
    assert after.get("status") == "awaiting_human", (
        f"超时失败关闭后事务不应丢状态（应仍可续查 awaiting_human）: {json.dumps(after, ensure_ascii=False, default=str)[:300]}"
    )
    r2 = client.get(f"{stack['url']}/api/governance/cross-section")
    assert r2.status_code == 200, f"超时后桥接其他端点应正常响应: {r2.status_code}"


# ---- I-04（T-08 集成实证）：崩溃窗口恢复 --------------------------------------------


def test_i04_crash_window_recover_marks_recovery_required(bridge_stack_factory):
    """账本直接构造 submitted 与 decision_approved 两崩溃窗口态 → 桥接进程内重建
    （共享 store_path）→ recover_unconfirmed 标 recovery_required（HTTP 面可见）。

    重建语义对齐生产冷启动：reset_submission_store（新 SubmissionStore 从同一
    JSONL 冷加载投影）+ 显式 recover_unconfirmed（= _submission_store() 首建时
    执行的恢复步骤，u0_governance_consumer.py:902）。
    """
    from 模块0_核适配层 import u0_governance_consumer as gov
    from 模块3_控制面闸门.submission_store import SubmissionStore

    stack1 = bridge_stack_factory()
    store_path = stack1["store_path"]
    sub_a = f"itest-i04-a-{uuid.uuid4().hex[:8]}"
    sub_b = f"itest-i04-b-{uuid.uuid4().hex[:8]}"

    # ① 账本直接构造两崩溃窗口态（submit 后 ask 前崩溃 / decide 后 dispatch 前崩溃）
    store = SubmissionStore(store_path)
    snap_a = store.submit(_envelope(sub_a), session_id="ses_i04", wait=False)
    assert snap_a["status"] == "submitted"
    store.submit(_envelope(sub_b), session_id="ses_i04", wait=False)
    store.ask_question(sub_b)
    snap_b = store.decide(sub_b, "allow", "I-04 构造 decision_approved 崩溃窗口")
    assert snap_b["status"] == "decision_approved"

    # ② 桥接进程内重建（共享 store_path）+ 冷启动恢复步骤
    gov.reset_submission_store(store_path)
    gov._submission_store().recover_unconfirmed()

    # ③ 新桥接实例：HTTP 面断言两态均标 recovery_required
    stack2 = bridge_stack_factory()
    client2 = stack2["client"]
    for sub_id in (sub_a, sub_b):
        snap = _submission_status(client2, stack2["url"], sub_id)
        assert snap.get("status") == "recovery_required", (
            f"{sub_id} 崩溃窗口重建后应标 recovery_required，实际 {snap.get('status')}"
        )

    # ④ 账本链取证：两事务均有 recovery_required 事件落账
    with open(store_path, encoding="utf-8") as f:
        events = [json.loads(line) for line in f if line.strip()]
    recovered = {
        e["submission_id"] for e in events if e.get("event_type") == "recovery_required"
    }
    assert {sub_a, sub_b} <= recovered, f"账本缺 recovery_required 落账: {recovered}"


# ---- I-05（T-09 集成实证）：投影冷重建 ----------------------------------------------


def test_i05_projection_cold_rebuild_after_bridge_restart(bridge_stack_factory):
    """运行期落若干 checkpoint 事件 → 重启桥接实例 → /api/governance/cross-section
    断面含重启前 checkpoints（非静默空）。

    落账走真实消费链：gov.feed_kernel_event（桥接每帧转发前的治理消费入口）
    喂 step.ended「步骤 N 已完成」事件 → B2 检测 → emit_checkpoint_signal →
    U2 投影 + U1 落盘文件。重启模拟：桥接 server 关闭 + U2 投影注册表清空
    （进程级内存随进程消亡）+ 惰性重接线（_ensure_ready → 冷重建）。
    反向锚：若无 T-09 修复（初始化不重建），新实例断面必为空 → 本用例红。
    """
    import 模块2_状态投影引擎.u2_state_projection as u2
    from 模块0_核适配层 import u0_governance_consumer as gov

    stack1 = bridge_stack_factory(u1_file_backed=True, homura_mode="direct")
    client1 = stack1["client"]
    run_tag = uuid.uuid4().hex[:6]

    def _feed_step_done(step_no: int) -> None:
        gov.feed_kernel_event({
            "id": f"evt_i05_{run_tag}_{step_no}",
            "type": "session.next.step.ended",
            "sessionID": f"ses_i05_{run_tag}",
            "data": {"text": f"步骤 {step_no} 已完成"},
        })

    # ① 运行期落两个 checkpoint 事件（经真实消费链入 U1 落盘文件）
    _feed_step_done(1)
    _feed_step_done(2)
    refs = [f"ITEST:步{n}" for n in (1, 2)]

    # ② 重启前 sanity：断面经桥接 HTTP 可见（投影已被运行期事件喂入）
    r = client1.get(f"{stack1['url']}/api/governance/cross-section")
    assert r.status_code == 200, r.text
    before_ids = [c["id"] for c in (r.json().get("data") or {}).get("checkpoints", [])]
    for ref in refs:
        assert ref in before_ids, f"运行期断面应含 {ref}（实际 {before_ids}）"

    # ③ 桥接进程重启：HTTP 面关闭 + 进程级投影注册表消亡（U2 注册表为内存态）
    stack1["server"].shutdown()
    stack1["server"].server_close()
    u2._PROJECTOR_REGISTRY.clear()

    # ④ 新桥接实例（共享 U1 落盘文件）：惰性接线 → 冷重建
    stack2 = bridge_stack_factory(u1_file_backed=True, homura_mode="direct")
    r2 = stack2["client"].get(f"{stack2['url']}/api/governance/cross-section")
    assert r2.status_code == 200, r2.text
    after_ids = [c["id"] for c in (r2.json().get("data") or {}).get("checkpoints", [])]
    for ref in refs:
        assert ref in after_ids, (
            f"重启后断面必须含重启前 checkpoint {ref}（静默空 = T-09 回归），实际 {after_ids}"
        )
    assert u2.last_rebuild_status()["status"] == "已重建", (
        f"冷重建状态应为「已重建」（非静默空），实际 {u2.last_rebuild_status()}"
    )

    # ⑤ 隔离清理：注入的 checkpoint 从共享投影器弹出（防污染进程内其他用例）
    projector = u2._PROJECTOR_REGISTRY.get("state-projection")
    if projector is not None:
        for ref in refs:
            projector._checkpoints.pop(ref, None)


# ---- I-06（T-06 集成实证）：观察器核重启收口 ----------------------------------------


def test_i06_observer_fails_closed_after_kernel_kill(kernel_proc, bridge_stack_factory, monkeypatch):
    """_OBSERVE_MAX_CONSECUTIVE_FAILURES 缩到 3 → 真实上交 dispatch（真核拉起
    gn004 子会话）后杀核使子会话不可查 → 断言上限处结算 execution_failed 而非
    死循环（事务永久 executing = T-06 旧缺陷本体）。

    窗口依据：观察器轮询间隔 1s × 3 次失败 ≈ 3-4s 结算；断言窗口 30s >>
    该值。红归因锚区分：必须先观测到 executing（dispatch 真实成功、观察器
    已调度），再杀核——否则 execution_failed 可能来自拉起失败路径（T-05 口径），
    不构成 T-06 的集成实证。
    """
    from 模块0_核适配层 import u0_governance_consumer as gov

    monkeypatch.setattr(gov, "_OBSERVE_MAX_CONSECUTIVE_FAILURES", 3)

    stack = bridge_stack_factory(kernel_url=kernel_proc.url)
    client = stack["client"]

    # ① 真核建父会话（spawn gn004 需 parentID 存在于核）
    r = client.post(f"{stack['url']}/api/session", json={})
    assert r.status_code == 200, r.text
    parent_sid = (r.json().get("data") or {}).get("id")
    assert parent_sid, f"父会话创建失败: {r.text}"

    # ② 真实上交（wait=false）→ GN-004 2.0.0 自动 allow/decision_approved →
    #    madoka 直接 dispatch（无人类裁决环节、无请示卡）；随后重复 allow = 幂等 no-op
    sub_id = f"itest-i06-sub-{uuid.uuid4().hex[:8]}"
    r = client.post(
        f"{stack['url']}/api/governance/submit",
        json={**_envelope(sub_id), "session_id": parent_sid},
    )
    assert r.status_code == 200 and (r.json().get("data") or {}).get("ok"), r.text
    approved = _wait_submission_status(client, stack["url"], sub_id, "decision_approved", 15.0)
    assert str((approved.get("decision") or {}).get("value") or "") == "allow", (
        f"GN-004 自动批准值必须为 allow（无授权语义观察入口），实际 {approved.get('decision')}"
    )

    # ③ dispatch 真实推进到 executing（观察器已调度）——T-06 红归因前提
    snap = _wait_submission_status(client, stack["url"], sub_id, "executing", 30.0)
    child_sid = (snap.get("dispatch") or {}).get("child_session_id")
    assert child_sid, "executing 事务应带治理子会话 id"

    # ③b 重复 allow = 幂等 no-op（已在 dispatch 白名单窗口内，不产生新人类批准语义）
    r = client.post(
        f"{stack['url']}/api/governance/submission/{sub_id}/reply",
        json={"decision": "allow", "rationale": "I-06 重复批准（幂等 no-op 验证）"},
    )
    assert r.status_code == 200, r.text
    assert (r.json().get("data") or {}).get("ok") is True, f"重复 allow 应为幂等 no-op: {r.text}"

    # ④ 故障注入：杀核使子会话不可查（fetch 持续连接错误/404）
    kernel_proc.kill()

    # ⑤ 上限处必须失败关闭结算 execution_failed（死循环 = 窗口内不到终态 = 红）
    final = _wait_submission_status(client, stack["url"], sub_id, "execution_failed", 30.0)
    error_text = str((final.get("execution") or {}).get("error") or "")
    assert "终态观察连续失败" in error_text, (
        f"结算应来自观察器失败上限路径（T-06 修复语义），实际 error={error_text[:200]}"
    )

    # ⑥ 桥接不死：核已死，账本/查询端点（纯本地）仍须正常响应
    r = client.get(f"{stack['url']}/api/governance/session/{parent_sid}/submissions")
    assert r.status_code == 200, f"核死结算后桥接本地端点应正常: {r.status_code}"
