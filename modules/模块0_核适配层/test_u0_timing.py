# -*- coding: utf-8 -*-
"""时序故障注入测试族 Batch 1 Wave 2：桥接/适配层 4 条真实缺陷（先红后绿）。

设计父锚点：.trae/documents/20260827_模块0_时序故障注入测试族立项.md
运行方式：工程根目录 `python -m pytest modules/模块0_核适配层/test_u0_timing.py -q`

覆盖缺陷（不变量 => 窗口化判据，「永久」一律转写为有限观察窗口）：
- T-04 治理请示 publish 无订阅即丢：无订阅者的会话定向治理事件必须进每会话
  待投队列，该 session_id 的 SSE 订阅建立时补投；队列有界（64）。
- T-11 SSE 假就绪：connect_event_stream 对核 /event 非 2xx 必须抛错，
  不得构造 EventStreamHandle（否则桥接回 Cherry 200 假就绪）。
- T-12 wait=true 槽位泄漏：等待必须有上限，超时后失败关闭返回明确错误语义
  （KernelTimeoutError -> 504），不得无限阻塞占住 handler 线程与信号量槽位。
- T-17 桥接 SSE 转发无断连重连：核事件流断流（EOF/网络错误）后必须自动重连，
  重连持续进行而非终止流。
"""

import asyncio
import copy
import json
import os
import sys
import threading
import time
import types
import unittest
from typing import Any, Optional

import httpx

# 以包方式导入（保证 u0 包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层 as u0  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SSE_HEADERS = {"content-type": "text/event-stream"}


# ---- 公共 fake 件 -----------------------------------------------------------------


class _FakeSink:
    """内存 SSE sink（wfile 等价物）：write 追加帧，flush 空操作。"""

    def __init__(self) -> None:
        self.frames: list[bytes] = []

    def write(self, data: bytes) -> None:
        self.frames.append(data)

    def flush(self) -> None:
        pass


class _EofHandle:
    """立即 EOF 的核事件流句柄（aiter 首帧即 StopAsyncIteration）。"""

    def __init__(self) -> None:
        self.closed = False

    async def _gen(self):
        if False:
            yield  # pragma: no cover - 使其成为 async generator
        return

    def aiter(self):
        return self._gen()

    async def aclose(self) -> None:
        self.closed = True


class _NoopConnection:
    """W8：`_sse_flow` 写出有界化对 `self.connection.settimeout(...)` 的假件（空操作）。"""

    def settimeout(self, _value: float) -> None:
        pass


class _StreamHandler:
    """_stream_events 最小宿主：绑定真实方法 + 内存 wfile + 可控客户端断开探测。"""

    _stream_events = bridge._BridgeHandler._stream_events
    _client_closed_cached = bridge._BridgeHandler._client_closed_cached
    # W8：静默窗心跳写探并入流循环——宿主绑定真实实现（wfile 为内存 sink）
    _sse_heartbeat = bridge._BridgeHandler._sse_heartbeat

    def __init__(self, close_after_checks: Optional[int] = None) -> None:
        self.wfile = _FakeSink()
        self.checks = 0
        self.close_after_checks = close_after_checks
        self._cc_last = 0.0
        self._cc_result = False

    def _client_closed(self) -> bool:
        self.checks += 1
        return self.close_after_checks is not None and self.checks >= self.close_after_checks


class _SseFlowHandler(_StreamHandler):
    """_sse_flow 最小宿主：额外提供 send_response/send_header/end_headers 假件。"""

    _sse_flow = bridge._BridgeHandler._sse_flow
    _stream_events_with_reconnect = bridge._BridgeHandler._stream_events_with_reconnect

    def __init__(self, close_after_checks: Optional[int] = None) -> None:
        super().__init__(close_after_checks)
        self.status: Optional[int] = None
        self.headers: dict = {}
        self.connection = _NoopConnection()  # W8：settimeout 目标假件
        # 产品演进后 _sse_flow 读取 self.server._metrics（u0_http_bridge.py:2216）：
        # 最小 server 替身（_metrics=None / _keepalive_enabled=False），断言语义不变。
        self.server = types.SimpleNamespace(_metrics=None, _keepalive_enabled=False)

    def send_response(self, code: int) -> None:
        self.status = code

    def send_header(self, key: str, value: str) -> None:
        self.headers[key] = value

    def end_headers(self) -> None:
        pass


def _clear_sse_state(obj: unittest.TestCase) -> None:
    """清空桥接 SSE 订阅表与待投队列（若存在），测试间隔离。"""
    obj._old_sinks = {sid: set(sinks) for sid, sinks in bridge._active_sse_sinks.items()}
    bridge._active_sse_sinks.clear()
    pending = getattr(bridge, "_pending_governance_events", None)
    if pending is not None:
        obj._old_pending = {sid: list(q) for sid, q in pending.items()}
        pending.clear()
    else:
        obj._old_pending = None


def _restore_sse_state(obj: unittest.TestCase) -> None:
    bridge._active_sse_sinks.clear()
    bridge._active_sse_sinks.update(obj._old_sinks)
    pending = getattr(bridge, "_pending_governance_events", None)
    if pending is not None and obj._old_pending is not None:
        pending.clear()
        for sid, items in obj._old_pending.items():
            pending[sid].extend(items)


# ---- T-04 治理请示 publish 无订阅即丢 ------------------------------------------------


class TestT04GovernancePendingQueue(unittest.TestCase):
    """不变量：发布时无订阅者的会话定向治理事件必须进每会话待投队列，
    该 session_id 的 SSE 订阅建立时补投；队列有界（64）。"""

    def setUp(self) -> None:
        _clear_sse_state(self)

    def tearDown(self) -> None:
        _restore_sse_state(self)

    def test_directed_event_replayed_on_later_subscribe(self) -> None:
        """无订阅时对 session X publish 治理事件 -> session X 订阅建立 -> 断言收到补投。

        红归因锚（对当前缺陷代码）：publish 走 u0_http_bridge.py:146-148 的
        「无活跃订阅 warning 后 return」分支，事件被静默丢弃——订阅建立后
        wfile.frames 为空（无任何补投机制存在）。

        S4.5 T8（2026-09-01）：夹具事件类型换 U6 信号信封 u6_signal.v2.published
        （治理请示的现行载体——旧 governance_question.v2.asked 通道已废除；
        待投队列机制与事件类型无关，本测试钉传输层不变量）。
        """
        event = {
            "type": "u6_signal.v2.published",
            "sessionID": "ses_t04",
            "id": "sig_t04_question",
            "data": {"signal_type": "question_card"},
        }
        # ① 无订阅时 publish（当前缺陷：仅 warning 后丢弃）
        asyncio.run(bridge._sse_bus_publish("ses_t04", event))

        # ② 该 session 的 SSE 订阅建立（_stream_events 注册 sink 即视为建立）
        handler = _StreamHandler()
        asyncio.run(handler._stream_events(_EofHandle(), "ses_t04"))

        # ③ 窗口化判据：订阅建立的同一次调用内必须补投（无需额外等待窗口——
        #    补投发生在注册路径上，同步可见）
        texts = [f.decode("utf-8") for f in handler.wfile.frames]
        self.assertTrue(
            any("u6_signal.v2.published" in t and "sig_t04_question" in t for t in texts),
            "订阅建立后应收到无订阅期间滞留的治理信号补投帧，实际帧=%s" % texts,
        )

    def test_pending_queue_bounded_at_64(self) -> None:
        """容量上界：无订阅连发 70 条 -> 订阅建立后只补投最近 64 条（丢弃最旧）。

        N=64 依据（与修复注释一致）：治理请示为人类裁决节拍的低频事件，64 条/会话
        覆盖任何现实的订阅重建前突发，同时把每会话滞留内存界在 ~64 帧（KB 级）；
        溢出丢最旧+warning 可接受——账本 awaiting_human 与 /session/:sid/submissions
        轮询是第二证据源，丢帧不丢事务。
        """
        capacity = getattr(bridge, "GOVERNANCE_PENDING_QUEUE_CAPACITY", 64)
        total = capacity + 6
        for i in range(total):
            asyncio.run(bridge._sse_bus_publish(
                "ses_t04b",
                {"type": "u6_signal.v2.published", "sessionID": "ses_t04b", "id": "sig_%d" % i},
            ))

        handler = _StreamHandler()
        asyncio.run(handler._stream_events(_EofHandle(), "ses_t04b"))

        ids = []
        for f in handler.wfile.frames:
            payload = json.loads(f.decode("utf-8")[len("data: "):])
            ids.append(payload["id"])
        self.assertEqual(
            len(ids), capacity,
            "补投帧数应受容量 %d 限定（溢出丢最旧），实际 %d 条: %s" % (capacity, len(ids), ids[:5]),
        )
        self.assertEqual(ids[0], "sig_6", "应保留最近 %d 条（最旧 6 条被挤出）" % capacity)
        self.assertEqual(ids[-1], "sig_%d" % (total - 1))

    def test_broadcast_events_not_queued(self) -> None:
        """普通广播事件（无 session_id）语义不变：不进待投队列，无订阅时直接丢弃。"""
        asyncio.run(bridge._sse_bus_publish("", {"type": "subagent-start", "childSessionId": "ses_x"}))
        handler = _StreamHandler()
        asyncio.run(handler._stream_events(_EofHandle(), "ses_any"))
        self.assertEqual(handler.wfile.frames, [], "无归属广播事件不得进入待投补投路径")


# ---- T-11 SSE 假就绪（connect_event_stream 不校验状态码） ----------------------------


class TestT11ConnectEventStreamStatusCheck(unittest.IsolatedAsyncioTestCase):
    """不变量：核 /event 非 2xx 必须抛 KernelConnectionError，不得构造 handle。"""

    def setUp(self) -> None:
        self._old_transport = kernel.KERNEL_TRANSPORT
        kernel.KERNEL_TRANSPORT = None

    def tearDown(self) -> None:
        kernel.KERNEL_TRANSPORT = self._old_transport

    async def test_500_raises_instead_of_fake_ready_handle(self) -> None:
        """mock transport 返回 500 -> 断言抛错。

        红归因锚（对当前缺陷代码）：u0_kernel_adapter.py:716-738 仅 catch
        Timeout/HTTPError，不检查 response.status_code（对照 _request_json
        L282-284 有 >=400 检查）——500 照常返回 EventStreamHandle（假就绪），
        本测试以 "KernelConnectionError not raised" 失败，即缺陷本身。
        """
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(500, json={"error": "kernel event stream broken"})

        kernel.KERNEL_TRANSPORT = httpx.MockTransport(handler)
        with self.assertRaises(u0.KernelConnectionError):
            await kernel.connect_event_stream()

    async def test_404_raises_too(self) -> None:
        """核 /event 404（路由不存在/核版本不符）同样必须抛错，不得假就绪。"""
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(404, json={"error": "not found"})

        kernel.KERNEL_TRANSPORT = httpx.MockTransport(handler)
        with self.assertRaises(u0.KernelConnectionError):
            await kernel.connect_event_stream()

    async def test_200_still_returns_handle(self) -> None:
        """基线守护：2xx 正常返回 handle（修复不得误伤就绪屏障正常路径）。"""
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text='data: {"type": "session.next.text.ended"}\n\n', headers=SSE_HEADERS)

        kernel.KERNEL_TRANSPORT = httpx.MockTransport(handler)
        handle = await kernel.connect_event_stream()
        self.assertEqual(handle.response.status_code, 200)
        await handle.aclose()


# ---- T-12 wait=true 客户端断开槽位泄漏 ------------------------------------------------


class TestT12GovernanceWaitTimeout(unittest.TestCase):
    """不变量：wait=true 等待必须有上限，超时后失败关闭（KernelTimeoutError->504），
    不得无限阻塞占住 handler 线程与 BoundedSemaphore(16) 槽位。"""

    # 窗口依据：生产超时 300s（与核读超时 KERNEL_READ_TIMEOUT=300 对齐，见修复注释）；
    # 测试用 monkeypatch 缩短为 0.3s。观察窗口 WINDOW=3s：>> 测试超时 0.3s+调度底噪，
    # << fake 的「永不到终态」阻塞 8s——窗口内拿到 504 才算失败关闭成立。
    TEST_TIMEOUT_S = 0.3
    WINDOW_S = 3.0
    FAKE_BLOCK_S = 8.0

    class _SubmitHandler:
        """_handle_governance_submit 最小宿主：真实方法 + 内存 body/响应捕获。"""

        _handle_governance_submit = bridge._BridgeHandler._handle_governance_submit
        # f26 W4-M1b WP7：绑定真实 madoka 能力闸门（不得 lambda 恒 False / mock 恒真）
        _reject_if_madoka_off = bridge._BridgeHandler._reject_if_madoka_off

        def __init__(self, body: dict) -> None:
            self._body = body
            self.sent: list[tuple] = []
            self.raised: Optional[BaseException] = None

        def _read_json_body(self) -> dict:
            return dict(self._body)

        def _send_success(self, result: Optional[dict]) -> None:
            self.sent.append((200, result))

        def _send_json(self, status: int, payload: dict) -> None:
            self.sent.append((status, payload))

    def test_wait_true_times_out_with_error_semantics(self) -> None:
        """构造永不到终态的事务 -> 断言 wait 在超时后返回错误而非永久阻塞。

        红归因锚（对当前缺陷代码）：u0_http_bridge.py:588-592 对 wait=true 走
        asyncio.to_thread(governance_wait_submission_terminal, submission_id, None)
        —— None=无超时，submission_store.py:169-174 Condition.wait_for 无限阻塞。
        当前代码下本测试耗时 ≈FAKE_BLOCK_S(8s) 且最终以 200/ok=False 收场
        （非 504 错误语义），窗口判据与状态码判据双红。
        """
        old_timeout = getattr(bridge, "GOVERNANCE_WAIT_TIMEOUT_S", None)
        old_submit = bridge.governance_submit
        old_wait = bridge.governance_wait_submission_terminal

        def _fake_submit(body: dict, session_id: str = "") -> dict:
            return {"ok": True, "message": "上交已提交", "wait": True, "submission_id": "sub_t12", "status": "awaiting_human"}

        def _fake_wait(submission_id: str, timeout: Optional[float] = None) -> dict:
            # 模拟真实 wait_terminal 语义：timeout=None 时「永久」阻塞（测试用
            # FAKE_BLOCK_S 代表，>> 观察窗口）；有超时时睡满超时后返回非终态快照
            # （与 wait_submission_terminal 超时的真实返回形状一致：ok=False +
            # 「等待尚未完成」）。
            if timeout is None:
                threading.Event().wait(self.FAKE_BLOCK_S)
                return {"ok": False, "message": "等待尚未完成", "submission_id": submission_id, "status": "awaiting_human"}
            time.sleep(timeout)
            return {"ok": False, "message": "等待尚未完成", "submission_id": submission_id, "status": "awaiting_human"}

        bridge.governance_submit = _fake_submit
        bridge.governance_wait_submission_terminal = _fake_wait
        if old_timeout is not None:
            bridge.GOVERNANCE_WAIT_TIMEOUT_S = self.TEST_TIMEOUT_S
        try:
            handler = self._SubmitHandler({"submission_id": "sub_t12", "session_id": "ses_t12", "wait": True})
            started = time.monotonic()
            try:
                handler._handle_governance_submit({})
            except BaseException as exc:  # noqa: BLE001 —— 收集端点抛出的异常
                handler.raised = exc
            elapsed = time.monotonic() - started
        finally:
            bridge.governance_submit = old_submit
            bridge.governance_wait_submission_terminal = old_wait
            if old_timeout is not None:
                bridge.GOVERNANCE_WAIT_TIMEOUT_S = old_timeout

        # 窗口判据：必须在 WINDOW_S 内返回（失败关闭），不得逼近 FAKE_BLOCK_S
        self.assertLess(
            elapsed, self.WINDOW_S,
            "wait=true 应在超时（%.1fs）后失败关闭，实际耗时 %.2fs（永不到终态事务悬挂 handler）"
            % (self.TEST_TIMEOUT_S, elapsed),
        )
        # 错误语义判据：KernelTimeoutError -> error_status 504（网关超类语义）
        self.assertIsNotNone(handler.raised, "超时后应抛出明确错误语义，而非 200/ok=False 静默收场（sent=%s）" % handler.sent)
        self.assertIsInstance(handler.raised, u0.KernelTimeoutError)
        self.assertEqual(bridge.error_status(handler.raised), 504)


# ---- S3b Task 3：P2-4 结构化超时判别 + U6 治理等待信号注入 ---------------------------


class _SubmitHandlerHost:
    """_handle_governance_submit 最小宿主：真实方法 + 内存 body/响应捕获。"""

    _handle_governance_submit = bridge._BridgeHandler._handle_governance_submit
    # f26 W4-M1b WP7：绑定真实 madoka 能力闸门（不得 lambda 恒 False / mock 恒真）
    _reject_if_madoka_off = bridge._BridgeHandler._reject_if_madoka_off

    def __init__(self, body: dict) -> None:
        self._body = body
        self.sent: list[tuple] = []
        self.raised: Optional[BaseException] = None

    def _read_json_body(self) -> dict:
        return dict(self._body)

    def _send_success(self, result: Optional[dict]) -> None:
        self.sent.append((200, result))

    def _send_json(self, status: int, payload: dict) -> None:
        self.sent.append((status, payload))


class _RecordingGateway:
    """U6 mock：publish(signal_dict) 捕获结构化信号（S4.5 T8 主路径），
    notify(level, content) 记录降级 L2 落账调用（gateway 无 publish 时的兜底通道）。"""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.signals: list[dict] = []

    def publish(self, signal: dict) -> None:
        self.signals.append(copy.deepcopy(signal))

    def notify(self, level: str, content: str) -> None:
        self.calls.append((level, content))


class TestS3bStructuredTimeoutAndU6Injection(unittest.TestCase):
    """S3b 修正分支 Task 3（2026-08-31）+ S4.5 T8 awaiting_human 结构化（2026-09-01）：

    - P2-4：governance_submit 超时判别改结构化错误码——以核返回快照 status 键
      存在性判别「仍在处理中」，不再依赖 "尚未完成" in message 文案匹配；
      504 错误体携带机器可读 error.code = SUBMISSION_PENDING_TIMEOUT。
    - U6 注入（T8 新口径）：P2a-d 四时点经 set_signal_gateway 注入的 U6 出口
      publish awaiting_human 结构化信号（state=enter/clear，submission_id 入
      payload 载荷，UiSignal.session_id 寻址）；终态时点附加 governance_status。
      gateway 无 publish 或未注入时降级 _notify_governance_wait（L2 落账），
      reason 文案不内嵌 submission_id（寻址键只入 publish 载荷）。
    """

    def setUp(self) -> None:
        self._old_submit = bridge.governance_submit
        self._old_wait = bridge.governance_wait_submission_terminal
        self._old_gateway = bridge._SIGNAL_GATEWAY
        self._old_timeout = bridge.GOVERNANCE_WAIT_TIMEOUT_S
        bridge.GOVERNANCE_WAIT_TIMEOUT_S = 0.3

    def tearDown(self) -> None:
        bridge.governance_submit = self._old_submit
        bridge.governance_wait_submission_terminal = self._old_wait
        bridge._SIGNAL_GATEWAY = self._old_gateway
        bridge.GOVERNANCE_WAIT_TIMEOUT_S = self._old_timeout

    def _install_fakes(self, waited: dict) -> None:
        """安装 fake submit（wait=true 受理）与 fake wait（直接返回给定结果）。"""

        def _fake_submit(body: dict, session_id: str = "") -> dict:
            return {"ok": True, "message": "上交已提交", "wait": True,
                    "submission_id": body["submission_id"], "status": "awaiting_human"}

        def _fake_wait(submission_id: str, timeout: Optional[float] = None) -> dict:
            return dict(waited)

        bridge.governance_submit = _fake_submit
        bridge.governance_wait_submission_terminal = _fake_wait

    def _run_handler(self, body: Optional[dict] = None) -> _SubmitHandlerHost:
        handler = _SubmitHandlerHost(body or {"submission_id": "sub_s3b", "session_id": "ses_s3b", "wait": True})
        try:
            handler._handle_governance_submit({})
        except BaseException as exc:  # noqa: BLE001 —— 收集端点抛出的异常
            handler.raised = exc
        return handler

    def test_timeout_discriminated_by_structured_status(self) -> None:
        """P2-4：message 不含「尚未完成」但 status 键存在 -> 仍判超时（结构化判别成立）。"""
        self._install_fakes({
            "ok": False,
            "message": "wait deadline exceeded",  # 故意不含「尚未完成」文案
            "submission_id": "sub_s3b",
            "status": "awaiting_human",
        })
        handler = self._run_handler()
        self.assertIsInstance(handler.raised, u0.KernelTimeoutError,
                              "status 键存在（事务仍在处理中）应判超时而非 RuntimeError")
        self.assertEqual(bridge.error_status(handler.raised), 504)
        # 机器可读错误码：异常属性 + 错误体 error.code 双通道
        self.assertEqual(getattr(handler.raised, "error_code", None), "SUBMISSION_PENDING_TIMEOUT")
        payload = bridge._error_payload(handler.raised)
        self.assertEqual(payload["error"].get("code"), "SUBMISSION_PENDING_TIMEOUT")

    def test_non_timeout_failure_not_misjudged(self) -> None:
        """P2-4 不误判：ok=False 且无 status 键、无兜底文案 -> RuntimeError(500)，非超时。"""
        self._install_fakes({"ok": False, "message": "等待失败：账本损坏"})
        handler = self._run_handler()
        self.assertIsInstance(handler.raised, RuntimeError)
        self.assertNotIsInstance(handler.raised, u0.KernelTimeoutError,
                                 "真实等待失败不得误判为超时")
        self.assertEqual(bridge.error_status(handler.raised), 500)
        payload = bridge._error_payload(handler.raised)
        self.assertNotIn("code", payload["error"], "非超时错误不得携带 SUBMISSION_PENDING_TIMEOUT")

    def test_legacy_message_fallback_still_works(self) -> None:
        """P2-4 兜底：旧版核响应（无 status 键、含「尚未完成」文案）仍判超时。"""
        self._install_fakes({"ok": False, "message": "等待尚未完成"})
        handler = self._run_handler()
        self.assertIsInstance(handler.raised, u0.KernelTimeoutError,
                              "旧版核响应的文案兜底判别不得失效")
        self.assertEqual(getattr(handler.raised, "error_code", None), "SUBMISSION_PENDING_TIMEOUT")

    def test_u6_signals_on_enter_and_terminal_exit(self) -> None:
        """U6 注入（T8 新口径）：enter/terminal 两时点 awaiting_human 信号经
        publish 投递（payload 含 submission_id/state），终态附加 governance_status；
        主路径改道后不再走 notify L2 落账。"""
        gateway = _RecordingGateway()
        bridge.set_signal_gateway(gateway)
        self._install_fakes({
            "ok": True, "submission_id": "sub_s3b", "status": "execution_succeeded",
        })
        handler = self._run_handler()
        self.assertIsNone(handler.raised, "终态到达路径不应抛错：%s" % handler.raised)
        awaiting = [s for s in gateway.signals if s.get("signal_type") == "awaiting_human"]
        self.assertEqual(len(awaiting), 2, "进入/离开等待两时点应各投递一条 awaiting_human 信号")
        enter_sig, clear_sig = awaiting
        self.assertEqual(enter_sig["signal_type"], "awaiting_human")
        self.assertEqual(enter_sig["session_id"], "ses_s3b")
        self.assertEqual(enter_sig["payload"]["state"], "enter")
        self.assertEqual(enter_sig["payload"]["submission_id"], "sub_s3b")
        self.assertIn("进入人类裁决等待", enter_sig["payload"]["reason"])
        self.assertEqual(clear_sig["payload"]["state"], "clear")
        self.assertEqual(clear_sig["payload"]["submission_id"], "sub_s3b")
        self.assertIn("等待结束", clear_sig["payload"]["reason"])
        self.assertIn("execution_succeeded", clear_sig["payload"]["reason"])
        # 新口径：submission_id 入 publish 载荷，reason 文案不内嵌（T8 §2.2）
        for sig in awaiting:
            self.assertNotIn(
                "sub_s3b", sig["payload"]["reason"],
                "submission_id 应入 publish 载荷而非 reason 文案",
            )
        # 终态时点附加 governance_status 信号（渲染层治理状态条数据源）
        status_sigs = [s for s in gateway.signals if s.get("signal_type") == "governance_status"]
        self.assertEqual(len(status_sigs), 1, "终态时点应附加一条 governance_status 信号")
        self.assertEqual(status_sigs[0]["payload"]["status"], "execution_succeeded")
        self.assertIn("sub_s3b", status_sigs[0]["payload"]["detail"])
        # 主路径（publish 可用）不得再走 notify L2 落账降级通道
        self.assertEqual(gateway.calls, [], "publish 可用时不得走 notify L2 落账")

    def test_u6_signals_on_timeout_exit(self) -> None:
        """U6 注入（T8 新口径）：超时离开等待投递 awaiting_human(state=clear)，
        reason 含「超时」，submission_id 入载荷（不内嵌 reason 文案）。"""
        gateway = _RecordingGateway()
        bridge.set_signal_gateway(gateway)
        self._install_fakes({
            "ok": False, "message": "wait deadline exceeded",
            "submission_id": "sub_s3b", "status": "awaiting_human",
        })
        handler = self._run_handler()
        self.assertIsInstance(handler.raised, u0.KernelTimeoutError)
        awaiting = [s for s in gateway.signals if s.get("signal_type") == "awaiting_human"]
        self.assertEqual(len(awaiting), 2, "进入等待 + 超时离开应各投递一条 awaiting_human 信号")
        enter_sig, clear_sig = awaiting
        self.assertEqual(enter_sig["payload"]["state"], "enter")
        self.assertEqual(enter_sig["payload"]["submission_id"], "sub_s3b")
        self.assertEqual(clear_sig["payload"]["state"], "clear")
        self.assertIn("超时", clear_sig["payload"]["reason"])
        self.assertEqual(clear_sig["payload"]["submission_id"], "sub_s3b")
        self.assertNotIn("sub_s3b", clear_sig["payload"]["reason"],
                         "新口径：submission_id 入 publish 载荷，reason 文案不内嵌")
        # 超时（非终态）时点不投递 governance_status
        self.assertEqual(
            [s for s in gateway.signals if s.get("signal_type") == "governance_status"], [],
            "超时非终态不得投递 governance_status",
        )

    def test_gateway_without_publish_degrades_to_notify_l2(self) -> None:
        """降级口径（T8 §2.2）：gateway 仅有 notify 无 publish → 主路径不可用，
        降级 _notify_governance_wait L2 落账；reason 文案不内嵌 submission_id
        （寻址键只入 publish 载荷——降级路径文案与主路径口径一致）。"""

        class _NotifyOnlyGateway:
            def __init__(self) -> None:
                self.calls: list[tuple] = []

            def notify(self, level: str, content: str) -> None:
                self.calls.append((level, content))

        gateway = _NotifyOnlyGateway()
        bridge.set_signal_gateway(gateway)
        self._install_fakes({
            "ok": True, "submission_id": "sub_s3b", "status": "execution_succeeded",
        })
        handler = self._run_handler()
        self.assertIsNone(handler.raised, "降级路径不得阻断治理主链路")
        self.assertEqual(handler.sent[0][0], 200)
        self.assertEqual(len(gateway.calls), 2, "无 publish 网关应降级 L2 notify（enter/terminal 两时点）")
        (level_enter, content_enter), (level_exit, content_exit) = gateway.calls
        self.assertEqual(level_enter, "L2")
        self.assertEqual(level_exit, "L2")
        self.assertIn("进入人类裁决等待", content_enter)
        self.assertIn("等待结束", content_exit)
        self.assertIn("execution_succeeded", content_exit)
        self.assertNotIn("sub_s3b", content_enter + content_exit,
                         "降级 reason 文案不得内嵌 submission_id（新口径：寻址键只入 publish 载荷）")

    def test_no_gateway_degrades_without_blocking(self) -> None:
        """U6 未注入：降级为 warning 不阻断（fail-down 落账不静默——T8 §2.2），
        wait=true 成功路径照常返回。"""
        bridge._SIGNAL_GATEWAY = None
        self._install_fakes({
            "ok": True, "submission_id": "sub_s3b", "status": "execution_succeeded",
        })
        with self.assertLogs("u0.bridge", level="WARNING") as captured:
            handler = self._run_handler()
        self.assertIsNone(handler.raised, "未注入 gateway 不得阻断治理主链路")
        self.assertEqual(handler.sent[0][0], 200)
        self.assertEqual(handler.sent[0][1]["status"], "execution_succeeded")
        # 降级不静默：gateway 未注入必须落 warning 账（接线缺陷暴露口径）
        self.assertTrue(
            any("U6 信号网关未注入" in line for line in captured.output),
            "gateway 未注入应落降级 warning 账，实际日志=%s" % captured.output,
        )

    def test_set_signal_gateway_invalid_raises(self) -> None:
        """set_signal_gateway 注入缺 notify 的对象 -> ValueError（鸭子类型校验）。"""

        class _NoNotify:
            pass

        with self.assertRaises(ValueError):
            bridge.set_signal_gateway(_NoNotify())
        with self.assertRaises(ValueError):
            bridge.set_signal_gateway(None)


# ---- T-17 桥接 SSE 转发无断连重连 ----------------------------------------------------


class TestT17BridgeSseReconnect(unittest.TestCase):
    """不变量：桥接转发路径断流后必须自动重连（复用 subscribe_events 等价逻辑），
    重连持续进行而非终止流。"""

    class _FakeStreamHandle:
        """可控核事件流句柄：产出 events 后 EOF，或随后阻塞（模拟长连接静默）。"""

        def __init__(self, events: list, block_after: bool = False) -> None:
            self.events = events
            self.block_after = block_after
            self.closed = False

        async def _gen(self):
            for event in self.events:
                yield event
            if self.block_after:
                await asyncio.sleep(30)

        def aiter(self):
            return self._gen()

        async def aclose(self) -> None:
            self.closed = True

    def test_stream_reconnects_after_kernel_eof(self) -> None:
        """fake 核 SSE：第一次连接发 1 帧后断流（EOF）、第二次连接正常发 2 帧
        -> 断言桥接流在断流后自动重建连接继续收帧。

        红归因锚（对当前缺陷代码）：u0_http_bridge.py:702-726 _sse_flow 直调
        connect_event_stream 一次性建连；_stream_events 对 EOF 仅 break、对异常
        仅 warning 后终止（L811-814）——带指数退避重连的 subscribe_events
        （u0_kernel_adapter.py:741-774）在桥接路径从未被调用。当前代码下
        connect 只被调 1 次，第二连接的 evt_b1/evt_b2 永远到不了客户端。
        """
        evt_a1 = {"type": "session.next.text.delta", "sessionID": "ses_t17", "data": {"delta": "A1"}}
        evt_b1 = {"type": "session.next.text.delta", "sessionID": "ses_t17", "data": {"delta": "B1"}}
        evt_b2 = {"type": "session.next.step.ended", "sessionID": "ses_t17", "data": {"finish": "stop"}}
        calls = {"n": 0}
        handles = [
            self._FakeStreamHandle([evt_a1]),                    # 连接 1：1 帧后 EOF（断流）
            self._FakeStreamHandle([evt_b1, evt_b2], block_after=True),  # 连接 2：正常后静默
        ]

        async def _fake_connect():
            calls["n"] += 1
            return handles[min(calls["n"] - 1, len(handles) - 1)]

        old_connect = bridge.connect_event_stream
        old_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
        old_delay = kernel.RECONNECT_BASE_DELAY
        from 模块0_核适配层 import u0_governance_consumer as gov

        old_reconcile_submit = gov._RECONCILE_EXECUTOR.submit
        _clear_sse_state(self)
        bridge.connect_event_stream = _fake_connect
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 5  # 5ms 探测周期，测试不等 15s 生产值
        kernel.RECONNECT_BASE_DELAY = 0.01       # 退避加速，测试不等 1s 生产值
        # evt_b2（session.next.step.ended）会触发 B7 全局对账（重放生产 U1 账本，
        # 随账本增大而变慢，进程退出时被 executor join 拖尾）——与 T-17 不变量无关，隔离。
        gov._RECONCILE_EXECUTOR.submit = lambda _fn: None
        try:
            handler = _SseFlowHandler(close_after_checks=20)  # 连接 2 静默后判定客户端断开
            # C′（2026-10-10）：_sse_flow 会把 wfile 换成 _CoalescingWriter（泵线程按批
            # 写底层 sink）；close() 最终冲刷回原 sink——先留住原内存 sink 读帧。
            sink = handler.wfile
            asyncio.run(handler._sse_flow("ses_t17"))
        finally:
            gov._RECONCILE_EXECUTOR.submit = old_reconcile_submit
            bridge.connect_event_stream = old_connect
            bridge.SSE_CLIENT_CHECK_INTERVAL_MS = old_interval
            kernel.RECONNECT_BASE_DELAY = old_delay
            _restore_sse_state(self)

        self.assertEqual(handler.status, 200, "就绪屏障：首连成功后应回 200")
        deltas = []
        # C′ 写泵按批合并写 sink：单次 write 可含多帧，按 SSE 帧分隔符拆分。
        for chunk in b"".join(sink.frames).split(b"\n\n"):
            chunk = chunk.strip()
            if not chunk or chunk == b":hb":
                continue  # W8：静默窗心跳注释帧（非业务帧，跳过）
            payload = json.loads(chunk.decode("utf-8")[len("data: "):])
            deltas.append(payload.get("data", {}).get("delta") or payload["type"])
        self.assertGreaterEqual(
            calls["n"], 2,
            "断流后应自动重建核连接（connect 调用 >=2），实际 %d 次" % calls["n"],
        )
        self.assertIn("A1", deltas, "第一连接的帧应已透传")
        self.assertIn("B1", deltas, "断流重连后第二连接的帧应继续透传（当前缺陷：流在 EOF 处终止）")
        self.assertIn("session.next.step.ended", deltas)


if __name__ == "__main__":
    unittest.main(verbosity=2)
