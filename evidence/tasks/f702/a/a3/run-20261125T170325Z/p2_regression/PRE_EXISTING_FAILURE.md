# PRE-EXISTING FAILURE（非 A3 回归）

`test_u0_bridge_terminal_routes.py::TestBridgeNativeRoutes::test_green_no_bridge_aggregation_or_aep`
断言 `self.assertEqual(0, self._request_count("/session"))` 失败 `AssertionError: 0 != 1`。

## A/B 对照（同一测试，单 method 直跑）

| 版本 | sha256 | 结果 |
|---|---|---|
| before（A3 前） | 55C17AFDC86455520AEF394D956C86399D5AF8DE7F94C750E7A51B3082962478 | `AssertionError: 0 != 1` / FAILED |
| after（A3 后） | 33FFFFECC6509D87F4B34A4430537D2FB32971E05C792EBDBD5889B59BF1D3A9 | `AssertionError: 0 != 1` / FAILED |

两版**完全相同失败** ⇒ 非 A3 改动引入（A3 diff 纯 additive 162/0，且未触及路由/handler）。

## 归因（环境性）

- 失败判据 `_request_count("/session")==0` 断言的是一次 SSE/handler 期间 fake 核收到 `/session` 请求数；返回 1。
- 并行支线 W2（C4b→A5，写 `http_api.py`/`router.py`）与 W3（B1，写 `execution.py`）正在并行改动共享模块（mtime 17:02–17:05Z，接近本 run 起点），可能改变某处 `/session` 探测/回退触发；或该断言对跨用例全局 `_FakeKernel.captured` 状态敏感（既有 flake）。
- 与本叶 A3 功能无关：A3 只新增 `_DurableTextMapper` + `_stream_events` 文本帧 `_enqueue`，不发起任何 `/session` 请求。

## 本叶相关关键回归（全 PASS）

- `test_u0_bridge_compat_reconcile.py` — PASS（旧事件整链 + text.started/delta/ended）
- `test_r15_native_terminal.py` — PASS（原生 terminal 通道 / 非 terminal 不重复）
- `test_u0_bridge_terminal_projection.py` — PASS（terminal 投影 / post-terminal 抑制）
