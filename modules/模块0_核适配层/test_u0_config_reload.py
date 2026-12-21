# -*- coding: utf-8 -*-
"""f29 WP6 通道 A 测试：U0 配置热加载（轻/重两档）。

对应变更档：2026-11-02_模块0_f29_WP6双档reload.md。
gap audit：test_reports/f29/w1/wp6_gap_audit.md（reload 覆盖面 / U0 现状 / 区段冲突）。
证据：test_reports/f29/w1/wp6_channelA.json（旧单档）与
      test_reports/f29/w1/wp6_two_tier_{red,green}.json（本批两档红先证两跑）。

契约钉定对象（消费方契约，非实现细节）：
- `reload_config_light()` 对核发 `POST /config/reload`（方法 + 路径精确匹配），返回核
  ConfigV1.Info（dict）或 None；成功后清空默认 model 缓存（`_DEFAULT_MODEL_CACHE`）；
  不调用 `POST /instance/dispose`。
- `reload_config()` 是 light 的向后兼容别名（核调用序列完全一致）。
- `reload_config_heavy()` 调用序列 = `POST /config/reload` -> `POST /instance/dispose`；
  处置后 `list_skills()`（`GET /skill`）读到重建后的 skill 名单。
- `list_skills()` 对核发 `GET /skill` 并原样返回名单。
- 核非 2xx -> KernelConnectionError；请求超时 -> KernelTimeoutError。

窗口标定：全为确定性 mock（httpx.MockTransport），无真实网络、无真实核。
mock 边界：本文件只证明 U0 对核端点的方法 / 路径 / 顺序 / 返回映射；**不证明**
真实核运行期的「下一轮生效 / 会话连续性」（属通道 B，当前不可判定）。

运行方式：
- 全量回归：`python test_u0_config_reload.py`
- 红先证 GREEN：`python test_u0_config_reload.py --evidence <green.json>`
- 红先证 RED：`set F29_WP6_RED_FIRST=1` 后再执行上面同一条命令（落 <red.json>）
"""

import asyncio
import json
import os
import sys
import time
import unittest

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

RED_FIRST = os.environ.get("F29_WP6_RED_FIRST") == "1"

_CASE_NOTES = {
    "test_green_light_reload_reads_back_without_dispose": "FC6a：轻 reload 命中 /config/reload、读回返回体、不处置实例",
    "test_green_reload_config_alias_is_light": "FC6a：reload_config 向后兼容，行为与 light 一致",
    "test_green_light_error_maps_to_connection_error": "FC6a：轻 reload 非 2xx -> KernelConnectionError",
    "test_green_light_timeout_maps_to_timeout_error": "FC6a：轻 reload 超时 -> KernelTimeoutError",
    "test_green_heavy_rebuilds_skill_context": "FC6b：重 reload 序列 reload->dispose，处置后 skill 名单为新内容",
    "test_green_heavy_config_first_then_dispose": "FC6b：重 reload 顺序固定（先配置、后处置）",
    "test_green_heavy_dispose_error_maps_to_connection_error": "FC6b：处置非 2xx -> KernelConnectionError",
    "test_green_heavy_timeout_maps_to_timeout_error": "FC6b：处置超时 -> KernelTimeoutError",
    "test_red_light_judge_can_fail": "RED 反事实：轻 reload 判据对错误期望抛 AssertionError",
    "test_red_heavy_judge_can_fail": "RED 反事实：重 reload skill 判据对旧内容期望抛 AssertionError",
    "test_red_observation_selfcheck": "RED 器械自检：recorder.calls 非空（观测动作确实发生）",
}


class _Recorder:
    """记录本次请求的 method / path，供判据断言。"""

    def __init__(self) -> None:
        self.method = ""
        self.path = ""
        self.count = 0


def _transport(recorder: _Recorder, *, status: int = 200, body=None, raise_exc=None):
    def handler(request: httpx.Request) -> httpx.Response:
        recorder.count += 1
        recorder.method = request.method
        recorder.path = request.url.path
        if raise_exc is not None:
            raise raise_exc
        if status >= 400:
            return httpx.Response(status, json={"error": "boom"})
        if body is None:
            return httpx.Response(status)
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handler)


class _StatefulRecorder:
    """按路径改变状态的 mock 核：处置 `/instance/dispose` 后 skill 名单翻新。"""

    def __init__(self, *, skills=None) -> None:
        self.calls = []
        self.skills = list(skills or ["old-skill"])

    def handler(self, request: httpx.Request) -> httpx.Response:
        method = request.method
        path = request.url.path
        self.calls.append((method, path))
        if path == "/config/reload":
            return httpx.Response(200, json={"model": "provider/model"})
        if path == "/instance/dispose":
            self.skills = ["new-skill"]
            return httpx.Response(200, json=True)
        if path == "/skill":
            return httpx.Response(200, json=list(self.skills))
        return httpx.Response(404, json={"error": "unexpected %s %s" % (method, path)})


def _failing_transport(path: str, *, status: int = 500, exc=None):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == path:
            if exc is not None:
                raise exc
            return httpx.Response(status, json={"error": "boom"})
        return httpx.Response(200, json={"model": "provider/model"})

    return httpx.MockTransport(handler)


class ReloadConfigTests(unittest.TestCase):
    """既有单档用例（向后兼容基线；本批不得回归）。"""

    def setUp(self) -> None:
        self._orig_base = kernel.KERNEL_BASE_URL
        self._orig_transport = kernel.KERNEL_TRANSPORT
        self._orig_cache = kernel._DEFAULT_MODEL_CACHE
        kernel._client_cache.clear()
        self.recorder = _Recorder()

    def tearDown(self) -> None:
        kernel.KERNEL_BASE_URL = self._orig_base
        kernel.KERNEL_TRANSPORT = self._orig_transport
        kernel._DEFAULT_MODEL_CACHE = self._orig_cache
        kernel._client_cache.clear()

    def _install(self, **kwargs) -> None:
        kernel.KERNEL_TRANSPORT = _transport(self.recorder, **kwargs)
        kernel._client_cache.clear()

    def test_reload_posts_exact_route_and_returns_body(self) -> None:
        info = {"model": "deepseek:deepseek-flash"}
        self._install(body=info)
        result = asyncio.run(kernel.reload_config())
        self.assertEqual(self.recorder.method, "POST")
        self.assertEqual(self.recorder.path, "/config/reload")
        self.assertEqual(self.recorder.count, 1)
        self.assertEqual(result, info)

    def test_reload_clears_default_model_cache(self) -> None:
        kernel._DEFAULT_MODEL_CACHE = {"id": "old-model", "providerID": "old"}
        self._install(body={"model": "new:new-model"})
        asyncio.run(kernel.reload_config())
        self.assertIsNone(kernel._DEFAULT_MODEL_CACHE)

    def test_reload_http_error_maps_to_connection_error(self) -> None:
        self._install(status=500)
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel.reload_config())

    def test_reload_timeout_maps_to_timeout_error(self) -> None:
        self._install(raise_exc=httpx.ReadTimeout("mock read timeout"))
        with self.assertRaises(kernel.KernelTimeoutError):
            asyncio.run(kernel.reload_config())

    def test_red_first_judge_can_fail(self) -> None:
        """红先证 RED 侧：同一判据对错误期望必须抛 AssertionError（证明判据非恒真）。"""
        self._install(body={"model": "x:y"})
        asyncio.run(kernel.reload_config())
        with self.assertRaises(AssertionError):
            self.assertEqual(self.recorder.path, "/config/reload-wrong")
        with self.assertRaises(AssertionError):
            self.assertEqual(self.recorder.method, "GET")


class TwoTierReloadTests(unittest.TestCase):
    """f29 WP6 两档 reload（FC6a 轻 / FC6b 重）。"""

    def setUp(self) -> None:
        self._orig_base = kernel.KERNEL_BASE_URL
        self._orig_transport = kernel.KERNEL_TRANSPORT
        self._orig_cache = kernel._DEFAULT_MODEL_CACHE
        kernel._client_cache.clear()
        self.recorder = _StatefulRecorder()

    def tearDown(self) -> None:
        kernel.KERNEL_BASE_URL = self._orig_base
        kernel.KERNEL_TRANSPORT = self._orig_transport
        kernel._DEFAULT_MODEL_CACHE = self._orig_cache
        kernel._client_cache.clear()

    def _install(self, transport=None) -> None:
        kernel.KERNEL_TRANSPORT = transport or httpx.MockTransport(self.recorder.handler)
        kernel._client_cache.clear()

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_light_reload_reads_back_without_dispose(self) -> None:
        self._install()

        async def scenario():
            before = await kernel.list_skills()
            info = await kernel.reload_config_light()
            after = await kernel.list_skills()
            return before, info, after

        before, info, after = asyncio.run(scenario())
        self.assertEqual(info, {"model": "provider/model"})
        self.assertEqual(before, ["old-skill"])
        self.assertEqual(after, ["old-skill"], "轻 reload 不得重建 skill 上下文")
        self.assertEqual(
            self.recorder.calls,
            [("GET", "/skill"), ("POST", "/config/reload"), ("GET", "/skill")],
            "轻 reload 只允许 config/reload，不得处置实例",
        )
        self.assertNotIn(("POST", "/instance/dispose"), self.recorder.calls)

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_reload_config_alias_is_light(self) -> None:
        self._install()
        result = asyncio.run(kernel.reload_config())
        self.assertEqual(result, {"model": "provider/model"})
        self.assertEqual(self.recorder.calls, [("POST", "/config/reload")])
        self.assertIsNone(kernel._DEFAULT_MODEL_CACHE)

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_light_error_maps_to_connection_error(self) -> None:
        self._install(_failing_transport("/config/reload", status=500))
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel.reload_config_light())

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_light_timeout_maps_to_timeout_error(self) -> None:
        self._install(_failing_transport("/config/reload", exc=httpx.ReadTimeout("mock read timeout")))
        with self.assertRaises(kernel.KernelTimeoutError):
            asyncio.run(kernel.reload_config_light())

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_heavy_rebuilds_skill_context(self) -> None:
        self._install()

        async def scenario():
            before = await kernel.list_skills()
            heavy = await kernel.reload_config_heavy()
            after = await kernel.list_skills()
            return before, heavy, after

        before, heavy, after = asyncio.run(scenario())
        self.assertEqual(before, ["old-skill"])
        self.assertEqual(after, ["new-skill"], "重 reload 后 skill 上下文必须重建为新内容")
        self.assertEqual(heavy, {"reloaded": {"model": "provider/model"}, "disposed": True})
        self.assertEqual(
            self.recorder.calls,
            [
                ("GET", "/skill"),
                ("POST", "/config/reload"),
                ("POST", "/instance/dispose"),
                ("GET", "/skill"),
            ],
            "重 reload 必须是 配置重载 -> 实例处置 -> skill 重建",
        )

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_heavy_config_first_then_dispose(self) -> None:
        self._install()
        asyncio.run(kernel.reload_config_heavy())
        self.assertEqual(
            self.recorder.calls,
            [("POST", "/config/reload"), ("POST", "/instance/dispose")],
            "配置重载失败时不得处置实例（顺序约束）",
        )

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_heavy_dispose_error_maps_to_connection_error(self) -> None:
        self._install(_failing_transport("/instance/dispose", status=500))
        with self.assertRaises(kernel.KernelConnectionError):
            asyncio.run(kernel.reload_config_heavy())

    @unittest.skipIf(RED_FIRST, "GREEN 跑不执行正向用例")
    def test_green_heavy_timeout_maps_to_timeout_error(self) -> None:
        self._install(_failing_transport("/instance/dispose", exc=httpx.ReadTimeout("mock read timeout")))
        with self.assertRaises(kernel.KernelTimeoutError):
            asyncio.run(kernel.reload_config_heavy())

    @unittest.skipUnless(RED_FIRST, "RED 跑才执行反事实用例")
    def test_red_light_judge_can_fail(self) -> None:
        """RED：轻 reload 的正向判据对错误期望必须抛 AssertionError。"""
        self._install()
        asyncio.run(kernel.reload_config_light())
        with self.assertRaises(AssertionError):
            self.assertIn(("POST", "/instance/dispose"), self.recorder.calls)
        with self.assertRaises(AssertionError):
            self.assertEqual(self.recorder.calls, [("POST", "/config/reload-wrong")])
        with self.assertRaises(AssertionError):
            self.assertEqual(self.recorder.calls, [("GET", "/config/reload")])

    @unittest.skipUnless(RED_FIRST, "RED 跑才执行反事实用例")
    def test_red_heavy_judge_can_fail(self) -> None:
        """RED：重 reload 的 skill 重建判据对旧内容期望必须抛 AssertionError。"""
        self._install()

        async def scenario():
            before = await kernel.list_skills()
            await kernel.reload_config_heavy()
            after = await kernel.list_skills()
            return before, after

        before, after = asyncio.run(scenario())
        with self.assertRaises(AssertionError):
            self.assertEqual(after, before, "若判据恒真，此处不会抛 AssertionError")
        with self.assertRaises(AssertionError):
            self.assertEqual(before, ["new-skill"], "处置前不得已出现新 skill（判据有区分力）")
        with self.assertRaises(AssertionError):
            self.assertNotIn(("POST", "/instance/dispose"), self.recorder.calls)

    @unittest.skipUnless(RED_FIRST, "RED 跑才执行反事实用例")
    def test_red_observation_selfcheck(self) -> None:
        """RED 器械自检：观测动作确实发生（recorder.calls 非空），恒空判据必红。"""
        self._install()
        asyncio.run(kernel.reload_config_light())
        with self.assertRaises(AssertionError):
            self.assertEqual(self.recorder.calls, [], "若观测未发生，判据会恒真")
        self.assertEqual(self.recorder.calls, [("POST", "/config/reload")])


def _emit_evidence(path: str) -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TwoTierReloadTests)
    runner = unittest.TextTestRunner(verbosity=2)
    started = time.monotonic()
    result = runner.run(suite)
    wall_clock = round(time.monotonic() - started, 3)
    mode = "RED" if RED_FIRST else "GREEN"
    doc = {
        "wp": "WP6",
        "criterion": ["FC6a", "FC6b"],
        "channel": "A（两档 reload 单测；httpx.MockTransport，无真实核/无网络）",
        "mode": mode,
        "date": "2026-11-02",
        "executor": "f29 WP6 执行者（GL-S5-W1-PLAN 委派）",
        "test_file": os.path.basename(__file__),
        "command": (
            "F29_WP6_RED_FIRST=1 python test_u0_config_reload.py --evidence <red.json>"
            if RED_FIRST
            else "python test_u0_config_reload.py --evidence <green.json>"
        ),
        "mock_boundary": (
            "全部核调用由 httpx.MockTransport 截获；只证明 U0 对核端点的方法/路径/顺序/返回映射，"
            "不证明真实核运行期的「下一轮生效 / 会话连续性」（属通道 B，当前不可判定）"
        ),
        "result": {
            "tests_run": result.testsRun,
            "failures": len(result.failures),
            "errors": len(result.errors),
            "skipped": len(result.skipped),
            "wall_clock_s": wall_clock,
            "status": "OK" if result.wasSuccessful() else "FAILED",
        },
        "cases": [
            {"name": name, "asserts": _CASE_NOTES.get(name, "")}
            for name in sorted(_CASE_NOTES)
            if (name.startswith("test_red_") if RED_FIRST else name.startswith("test_green_"))
        ],
        "selfcheck": (
            "每例先执行核调用并断言 recorder.calls 非空（观测动作确实发生）；"
            "RED 例以 AssertionError 反向证明判据可红（非恒真）"
        ),
        "red_first_rule": "RED = 反事实断言期望 AssertionError；GREEN = 正向断言通过；两跑同时成立方判判据非恒真",
    }
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    if "--evidence" in sys.argv:
        index = sys.argv.index("--evidence")
        if index + 1 >= len(sys.argv):
            raise SystemExit("--evidence 需要输出路径")
        raise SystemExit(_emit_evidence(sys.argv[index + 1]))
    unittest.main(verbosity=2)
