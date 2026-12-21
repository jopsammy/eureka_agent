# GB-A1 · DT5 · 叶1（模块0）结果

日期：2026-11-16 · 角色：叶（未嵌套委派）· 授权 ref：GB-A1-DT5-20261116

## 1. 改动清单（仅测试文件，未改产品码）

### modules/模块0_核适配层/test_u0_blackbox.py
- `_NEW_ROUTES`：21 → 25 条（+4）：
  - L76/77：`("GET", r"^/api/madoka/state$", "_handle_get_madoka_state")`、`("POST", ..., "_handle_set_madoka_state")`（插在 governance/mode GET 之后）
  - L99：`("GET", r"^/api/hsg/header/context$", "_handle_hsg_header_context")`（插在 hsg/signal/log 之后）
  - L103：`("POST", r"^/api/u6/signal$", "_handle_u6_signal")`（插在 capability/semantics 之后）
- L148：`len(actual)` 38 → **42**；注释口径 17 既有 + 25 新增（f26/f28 20261102 段由 11 → 13）。
- L149：新增路由清单断言文案 21 条 → **25 条**。
- L175：`add_only` 增 `"anchorD2"`。
- L183-186：新增 `anchorD2` 结构断言（dict / 含 `wired` / `wired` 为 bool，不锁死键集）。
- 文首 docstring「总数 38」→ **42**。
- `_FROZEN_ROUTES` 17 条零改动。

### modules/模块0_核适配层/test_u0_timing.py
- L302 / L383：两个宿主 stub（`TestT12GovernanceWaitTimeout._SubmitHandler`、模块级 `_SubmitHandlerHost`）各绑定真实 `_reject_if_madoka_off = bridge._BridgeHandler._reject_if_madoka_off`（无 lambda / 无 mock 恒真）。
- L315 / L396：各补 `_send_json(self, status: int, payload: dict) -> None`，追加到 `self.sent`。
- 其余测试逻辑/断言未改。

## 2. RED 先证（独立于 GREEN；均经 F40 适配器）

| 项 | 证据目录 | 适配器 verdict | wall_actual(s) | 观测到的异常 |
|---|---|---|---|---|
| RED-G1 | `red_g1/` | PASS(RED_OK) | 1.063 | `AssertionError: stale expectation: route table length is not 38 (actual=42)` → `RED_OK_ROUTES actual=42` |
| RED-G2 | `red_g2/` | PASS(RED_OK) | 2.622 | `AssertionError: stale allowlist: anchorD2 IS present in healthz payload` → `RED_OK_HEALTHZ`（keys 含 anchorD2） |
| RED-G3 | `red_g3/` | PASS(RED_OK) | 1.066 | `AttributeError: '_LegacyStub' object has no attribute '_reject_if_madoka_off'` → `RED_OK_MADOKA_GATE` |

探针源码：`probes/red_g1_routes.py`、`probes/red_g2_healthz.py`、`probes/red_g3_madoka_gate.py`。

## 3. GREEN（经 F40 适配器）

| 项 | summary.json | verdict | wall_actual(s) | pytest |
|---|---|---|---|---|
| GREEN-BLACKBOX | `green_blackbox/summary.json` | PASS (exit 0) | 9.957 | 17 passed |
| GREEN-TIMING | `green_timing/summary.json` | PASS (exit 0) | 3.683 | 16 passed |

（六值：PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT —— 两轮均 1 PASS / 0 其余。）

## 4. 偏离 / 风险 / 未完成

- 未发现产品红；产品 `_ROUTES` 42 条、healthz `anchorD2`、`_reject_if_madoka_off` 闸门行为均与契约一致。
- `test_u0_timing.py` 真实闸门依赖 madoka 状态文件 `enabled=true`（当前值），若运行环境被切到 chatbox，治理提交测试会得到真实 503（真实闸门信号，非测试缺陷）。
- 未写 `.trae/documents/20261116_模块0_f24GB1_DT5stale测试对齐.md`（不在本叶写面），第五章 5.1 请由中层级回填。
