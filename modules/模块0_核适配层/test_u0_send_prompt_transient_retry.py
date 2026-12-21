# -*- coding: utf-8 -*-
"""U0 send_prompt 瞬态 503 有界重试（红先证 + 反例）。

背景：dev-58 B_run1 —— Geass child 已建，`POST /session/{child}/prompt_async` 返回
HTTP 503 EUREKA_NOT_READY（body 含 `[WinError 10048] transient_exhausted`）→ U0 直接
上抛 → 治理提交 execution_failed。并发窗口过后同请求可成功，属瞬态可自愈。

修复契约（本文件即回归资产）：
- 仅 `KernelConnectionError` 且错误串同时含 `HTTP 503` 与
  （`EUREKA_NOT_READY` | `WinError 10048` | `transient_exhausted`）触发重试；
- 最多 3 次重试，退避 0.2 / 0.5 / 1.0s；重试不重新 create session；
- 其他 4xx/5xx、超时、无 503 签名网络错误：一次即上抛（不重试）。

运行：`python test_u0_send_prompt_transient_retry.py`（亦经 F40 适配器）。
"""

import os
import sys
import unittest
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层 as u0  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _err_503(marker: str = "EUREKA_NOT_READY") -> kernel.KernelConnectionError:
    return kernel.KernelConnectionError(
        "核返回错误状态 POST /session/ses_child/prompt_async: HTTP 503 "
        f'{{"error":{{"name":"EUREKA_NOT_READY","message":"[WinError 10048] {marker}"}}}}'
    )


def _err_503_port() -> kernel.KernelConnectionError:
    # 实际 dev-58 形态：503 + WinError 10048 + transient_exhausted 同串
    return kernel.KernelConnectionError(
        "核返回错误状态 POST /session/ses_child/prompt_async: HTTP 503 "
        '{"error":{"name":"EUREKA_NOT_READY","message":'
        '"[WinError 10048] transient_exhausted (write channel /internal/lease/acquire)"}}'
    )


class _FakeSleep:
    def __init__(self) -> None:
        self.delays: list[float] = []

    async def __call__(self, delay: float) -> None:
        self.delays.append(delay)


class TestSendPromptTransientRetry(unittest.IsolatedAsyncioTestCase):
    async def test_first_503_then_204_retries_and_succeeds(self) -> None:
        """RED：修前仅调用一次且失败；修后第二次成功。"""
        fake = mock.AsyncMock(side_effect=[_err_503(), None])
        with mock.patch.object(kernel, "_request_json", new=fake), \
                mock.patch.object(kernel, "SEND_PROMPT_TRANSIENT_RETRY_DELAYS", (0, 0, 0)), \
                mock.patch.object(kernel, "create_session", new=mock.AsyncMock()) as create_spy:
            session = await u0.send_prompt("ses_child", "hello")

        self.assertEqual(session, {"id": "ses_child"})
        self.assertEqual(fake.await_count, 2, "瞬态 503 后应重试一次")
        self.assertEqual(create_spy.await_count, 0, "重试不得重新 create session")
        # 两次 payload 逐字一致（同一目标会话，不切换）
        first = fake.await_args_list[0]
        second = fake.await_args_list[1]
        self.assertEqual(first.args[:2], ("POST", "/session/ses_child/prompt_async"))
        self.assertEqual(second.args[:2], ("POST", "/session/ses_child/prompt_async"))
        self.assertEqual(first.kwargs.get("json_payload"), second.kwargs.get("json_payload"))

    async def test_transient_marker_winerror_port_exhausted(self) -> None:
        """dev-58 实际串：WinError 10048 + transient_exhausted 触发重试。"""
        fake = mock.AsyncMock(side_effect=[_err_503_port(), None])
        with mock.patch.object(kernel, "_request_json", new=fake), \
                mock.patch.object(kernel, "SEND_PROMPT_TRANSIENT_RETRY_DELAYS", (0, 0, 0)):
            await u0.send_prompt("ses_child", "hello")
        self.assertEqual(fake.await_count, 2)

    async def test_backoff_sequence_is_0_2_0_5_1_0(self) -> None:
        """退避序列契约 + 最多 3 次重试（总调用 4 次）。"""
        self.assertEqual(kernel.SEND_PROMPT_TRANSIENT_RETRY_DELAYS, (0.2, 0.5, 1.0))
        sleep = _FakeSleep()
        fake = mock.AsyncMock(side_effect=[_err_503(), _err_503(), _err_503(), None])
        with mock.patch.object(kernel, "_request_json", new=fake), \
                mock.patch.object(kernel.asyncio, "sleep", new=sleep):
            session = await u0.send_prompt("ses_child", "hello")

        self.assertEqual(session, {"id": "ses_child"})
        self.assertEqual(fake.await_count, 4)
        self.assertEqual(sleep.delays, [0.2, 0.5, 1.0])

    async def test_three_consecutive_retries_all_503_still_fails(self) -> None:
        """连续 3 次重试仍 503（初始 + 3 重试全失败）→ 原异常上抛，不无限重试。"""
        fake = mock.AsyncMock(side_effect=[_err_503() for _ in range(4)])
        with mock.patch.object(kernel, "_request_json", new=fake), \
                mock.patch.object(kernel, "SEND_PROMPT_TRANSIENT_RETRY_DELAYS", (0, 0, 0)):
            with self.assertRaises(kernel.KernelConnectionError):
                await u0.send_prompt("ses_child", "hello")
        self.assertEqual(fake.await_count, 4, "应为 1 次初始 + 3 次重试后放弃")

    async def test_http_400_not_retried(self) -> None:
        fake = mock.AsyncMock(side_effect=kernel.KernelConnectionError(
            "核返回错误状态 POST /session/ses_child/prompt_async: HTTP 400 bad request"))
        with mock.patch.object(kernel, "_request_json", new=fake):
            with self.assertRaises(kernel.KernelConnectionError):
                await u0.send_prompt("ses_child", "hello")
        self.assertEqual(fake.await_count, 1)

    async def test_http_401_not_retried(self) -> None:
        fake = mock.AsyncMock(side_effect=kernel.KernelConnectionError(
            "核返回错误状态 POST /session/ses_child/prompt_async: HTTP 401 unauthorized"))
        with mock.patch.object(kernel, "_request_json", new=fake):
            with self.assertRaises(kernel.KernelConnectionError):
                await u0.send_prompt("ses_child", "hello")
        self.assertEqual(fake.await_count, 1)

    async def test_network_error_without_503_not_retried(self) -> None:
        fake = mock.AsyncMock(side_effect=kernel.KernelConnectionError(
            "核不可达 POST /session/ses_child/prompt_async: connection refused"))
        with mock.patch.object(kernel, "_request_json", new=fake):
            with self.assertRaises(kernel.KernelConnectionError):
                await u0.send_prompt("ses_child", "hello")
        self.assertEqual(fake.await_count, 1)

    async def test_timeout_not_retried(self) -> None:
        fake = mock.AsyncMock(side_effect=kernel.KernelTimeoutError(
            "核 HTTP 请求超时 POST /session/ses_child/prompt_async: timed out"))
        with mock.patch.object(kernel, "_request_json", new=fake):
            with self.assertRaises(kernel.KernelTimeoutError):
                await u0.send_prompt("ses_child", "hello")
        self.assertEqual(fake.await_count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
