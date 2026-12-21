# F35 触发链代码复算——V2 独立验证报告（VERIFY-TRIGGER-CHAIN）

> 角色：独立验证叶 V2。**不采信前序自述**；本轮自己经 F40 唯一入口重跑、自己比对源码与日志。
> 日期：2026-11-09（本地 12:40–12:42）。入口：`test_reports/_harness/test_entry_adapter.py`（F40）。
> 约束遵守：**只读产品码**（未改任何产品文件）；测试全部经 F40；**未启 dev**；**未重启共享核/桥**；
> 生产注入**只用假 session_id**，且严格 **1 次合法注入 + 1 次无令牌 403**。
> **本报告不宣称 F35 全局闭合。**

---

## 0. 结论速览

| # | 待复核项 | 判定 | 证据（本轮回跑） |
|---|---|---|---|
| 1 | 桥路由 `POST /api/u6/signal`（白名单 / 令牌 / `_sse_bus_publish_sync`） | **PASS** | F40 `bridge_route` → `7 passed`，exit 0 |
| 2 | guard 仅 `delivered=true` 发布；无 content；失败不影响起搏 + 既有起搏回归 | **PASS** | F40 `guard_publish` `4 passed` + `guard_regression` `2 passed`，exit 0 |
| 3 | 渲染层仅 `payload.kind==='root_pacing'` 且新 signal 才 emit，幂等 | **PASS** | F40 `vitest_f35` → `8 files / 47 tests passed`，exit 0 |
| 4 | 生产桥 8770 在线（只读健康 + 极简路由验证） | **PASS** | F40 `prod_bridge`：healthz 200 / semantics 200 / 无令牌 **403** / 合法注入 **200 delivered:true** |
| 5 | 无 toast（`U6SignalPresenter` 对无 content 的 notification 跳过） | **PASS（静态）** | 源码 L101-102；guard 测试「F35 publish no content」通过；桥测试断言 payload 无 content |

**总判定**：桥 / guard / 渲染层三段代码路径**成立**；生产桥新路由**在线且白名单正确**。
**未宣称** F35 全局闭合（live/MDLT/GN-004 未做，仍由主线程/其他叶负责）。

---

## 1. 桥路由 `POST /api/u6/signal` —— PASS

源码事实（`modules/模块0_核适配层/u0_http_bridge.py`，只读）：
- 路由**尾部 append**：`(re.compile(r"^/api/u6/signal$"), "POST", "_handle_u6_signal")`（L3104），注释明示不改变既有路由。
- 白名单常量：`U6_SIGNAL_INJECT_WHITELIST_KIND = "root_pacing"`（L2322）；`_U6_SIGNAL_TYPES = {question_card, awaiting_human, notification, governance_status}`（L2319-2321）。
- handler `_handle_u6_signal`（L4427-4487）：
  - 鉴权 `X-Eureka-Mode-Token` + `_mode_control.verify_token`（L4441-4452），缺失/非法 → **403**。
  - 白名单强制 `signal_type=='notification' 且 payload.kind=='root_pacing'`，否则 → **400**（L4459-4469）。
  - 信封 `{"type":"u6_signal.v2.published","id":signal_id,"data":signal}`（L4479-4483）→ `_sse_bus_publish_sync(session_id, envelope)`（L4484）。
  - 成功体 `{"delivered": True, "signal_id", "session_id"}`（L4485-4487）。

F40 复跑（**临时端口**；`_BridgeTestCase.setUpClass` 用 `bridge.create_bridge_server("127.0.0.1", 0)` L229，mock 核 `_start_server` 端口 0 L195，**不触 8770**）：
```
python test_reports/_harness/test_entry_adapter.py --script python \
  --script-arg -m --script-arg pytest \
  --script-arg "modules/模块0_核适配层/test_u0_http_bridge.py::TestBridgeU6SignalRoute" \
  --script-arg -q --case-id bridge_route \
  --evidence-dir test_reports/f35/verify_trigger_chain/bridge_route \
  --case-timeout-s 120 --whole-timeout-s 120
```
结果：**PASS，exit 0，`7 passed in 2.03s`**，wall 3.616s（`bridge_route/bridge_route/result.json`）。
覆盖：定向注入 / 无令牌&错令牌 403 / 非 root_pacing payload 400 / 非 notification 400 / 缺必填 400 / 畸形 signal_type 400 / 无订阅进待投队列。

判定：**加法式路由，白名单正确，鉴权沿用，SSE 信封正确。**

## 2. guard 发布 —— PASS

源码事实（`modules/模块0_核适配层/f34_eureka_guard.py`，只读）：
- `_attempt_root_repacing`：`delivered=bool(outcome.get("delivered"))`；**仅** `if delivered:` 分支内调用 `self._publish_root_pacing_signal(...)`（L1357-1361）；失败分支只登记重试，不发布。
- `_publish_root_pacing_signal`：payload = `{kind, attempt, root_session_id}`，**无 content**（L1241-1253）；`publish_signal` 抛异常被 `except` 捕获 → 计 `root_pacing_signal_failed` + WARN，**不向上抛断**（L1254-1271）。
- `publish_signal`：sidecar 缺/port 无效 → delivered:False（不猜 8770）；无令牌/读失败 → `token_unavailable`；非 2xx → `http_error`；均 delivered:False（L340-408）。令牌经 `headers={"X-Eureka-Mode-Token": token}`（L381）。

F40 复跑（mock 桥/核，临时端口）：
```
... --script python --script-arg -m --script-arg pytest \
  --script-arg "...test_f34_eureka_guard.py::test_bridge_prompt_client_publishes_u6_signal_with_machine_token" \
  --script-arg "...::test_bridge_prompt_client_publish_signal_requires_token" \
  --script-arg "...::test_bridge_prompt_client_publish_signal_http_error" \
  --script-arg "...::test_root_repacing_publishes_root_pacing_only_on_delivered" \
  --script-arg -q --case-id guard_publish ...
```
结果：**PASS，exit 0，`4 passed in 3.06s`**，wall 4.642s。
起搏回归（既有语义）：
```
... ::test_root_repacing_failure_exhausts_budget ::test_root_repacing_marks_synthetic_continuation ...
```
结果：**PASS，exit 0，`2 passed in 4.11s`**，wall 5.674s。
用例内含红先证式断言：delivered 才发；无令牌/http_error 不发；发布抛异常起搏仍返回 True 且计数 +1；payload 无 content。

判定：**仅在 delivered=true 发布；失败/无令牌/非2xx 不投递且不打断起搏；signal 无 content。**

## 3. 渲染层 —— PASS

源码事实（`cherry-studio-v1.9/src/renderer/src/services/soundscape/adapters.ts`，只读，L203-212）：
- 遍历 `next.notificationIds` 与 `prev.notificationIds` 差分（新 signal），`isFreshSignal` 过滤回放；
- **仅当** `payload?.kind !== 'root_pacing'` 时 `continue`；命中则 `emit('root_pacing', 'root-pacing:'+signalId)`；
- dedupeKey `root-pacing:<signalId>` → 同 signal 重复观察不双响（幂等）。

F40 复跑（全量 soundscape vitest，经 `test_reports/f35/w4p4/run_vitest.py` shim）：
```
... --script test_reports/f35/w4p4/run_vitest.py \
  --script-arg run --script-arg --config --script-arg scripts/f35/vitest.f35.config.ts \
  --script-arg --reporter=dot --case-id vitest_f35 ...
```
结果：**PASS，exit 0，`Test Files 8 passed (8) / Tests 47 passed (47)`**，Duration 1.53s。
其中显式命中：`emits root_pacing once for a root_pacing notification only (kind-gated, idempotent)` 与
`ignores replayed root_pacing notifications (created_at older than install)`（`adapters.test.ts` L173-259）。

判定：**渲染层接通；kind 白名单正确；差分 + dedupeKey 幂等保留。**

## 4. 生产桥 8770 在线 + 白名单 —— PASS

**只读/健康 + 极简注入**（经 F40；不启 dev、不重启共享核/桥、假 session_id）：
- 生产实例：`8770` LISTEN owner = **PID 8400**；sidecar `bridge_instance.json` = pid 8400 / port 8770 / kernel `http://127.0.0.1:4096`。
- 代码加载判定：`u0_http_bridge.py` mtime **12:20:30** < 桥启动 **12:35:18**（`/healthz.data.startedAt`） ⇒ 运行中桥**已加载新代码**（含 `/api/u6/signal`）。
- `/healthz` → **200**，`data.pid=8400 == sidecar.pid`（实例归属自检通过），`kernelChannel/kernelBaseUrl` 正常。
- `/api/capability/semantics` → **200**（含 `capabilities`）。
- 无令牌 `POST /api/u6/signal`（假 session）→ **403**。
- 合法注入（唯一 1 次，`X-Eureka-Mode-Token`，假 session `ses_f35v2probe_do_not_use_20261109`，`notification+payload.kind=root_pacing`）→ **200 `{"delivered": true}`**。

F40 复跑：
```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f35/verify_trigger_chain/probe_prod_bridge_u6_signal.py \
  --script-arg --out --script-arg test_reports/f35/verify_trigger_chain/prod_bridge_probe_result.json \
  --case-id prod_bridge --evidence-dir test_reports/f35/verify_trigger_chain/prod_bridge \
  --case-timeout-s 120 --whole-timeout-s 120
```
结果：**PASS，exit 0**，`verdict=PASS`，elapsed 0.098s（`checks` 全 true；`prod_bridge_probe_result.json`）。

**独立第二证据源（桥自身请求日志，只读）** `modules/模块0_核适配层/data/logs/bridge.log`：
```
2026-11-09 12:41:17,547 [INFO] "POST /api/u6/signal HTTP/1.1" 403 -     ← 我的无令牌请求
2026-11-09 12:41:17,563 [INFO] "POST /api/u6/signal HTTP/1.1" 200 -     ← 我的合法注入
2026-11-09 12:41:17,563 [WARNING] ... 定向投递无活跃订阅，已入待投队列：session_id=ses_f35v2probe_do_not_use_20261109 type=u6_signal.v2.published
```
说明：合法注入确实经 `_sse_bus_publish_sync` 以 `u6_signal.v2.published` 信封进入每会话待投队列（假会话无订阅，故入队，符合既有三层投递语义）。
另：启动时 **12:35:19** 已有两条 `POST /api/u6/signal` **400**，错误体为 `ValueError: U6 signal 注入白名单仅接受 notification(root_pacing)`（**非本轮所发**）——这独立证明生产桥的白名单**在线生效**（拒绝非 root_pacing）。

判定：**生产桥 8770 新路由在线；鉴权门（403）与白名单（400 拒绝非白名单、200 接受 root_pacing）均正确；核未动。**

> 合规注记：本轮对生产仅 2 次 POST（1 次无令牌 403 + 1 次合法假会话注入），未发第 3 次，未使用真实 session id，未重启共享面。

## 5. 无 toast —— PASS（静态）

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/u6/U6SignalPresenter.tsx`（只读，mtime 2026-09-03 未变）：
  L101-102 `const content = signal.payload?.content; if (typeof content !== 'string' || !content) continue;`
  ⇒ **无 content 的 notification 直接跳过 `window.toast`**（guard 产生的 root_pacing 无 content）。
- 上游佐证：guard 单测「F35 publish no content」断言 `content not in payload` 通过（§2）；桥单测断言注入帧 `assertNotIn("content", payload)` 通过（§1，`test_u0_http_bridge.py` L1303）。
- 残留说明：现有 `U6SignalPresenter.test.tsx` **未**覆盖此跳过分支；本项为**源码静态判定 + 上游可执行断言**，非专门组件测试。属诚实边界。

---

## 6. 写面与只读证明

- 本轮**只读**产品码，未改任何产品文件；相关文件 mtime 保持：
  `u0_http_bridge.py` 12:20:30 / `f34_eureka_guard.py` 12:16:57 / `adapters.ts` 12:20:05 /
  `U6SignalPresenter.tsx` 2026-09-03 22:00:33 / 两个 pytest 测试 12:20:33、12:20:53 / `adapters.test.ts` 12:17:14。
- 本轮新增仅 `test_reports/f35/verify_trigger_chain/**`（证据域）：探针脚本、`prod_bridge_probe_result.json`、5 组 F40 证据（九件套）、本 `SUMMARY.md`。
- 测试**全部**经 `test_reports/_harness/test_entry_adapter.py`；未直跑 pytest/vitest。

## 7. 证据目录（`test_reports/f35/verify_trigger_chain/`）

- `bridge_route/`（F40 九件套）→ PASS，7 passed
- `guard_publish/`（F40 九件套）→ PASS，4 passed
- `guard_regression/`（F40 九件套）→ PASS，2 passed
- `vitest_f35/`（F40 九件套）→ PASS，8 files / 47 tests
- `prod_bridge/`（F40 九件套）+ `probe_prod_bridge_u6_signal.py` + `prod_bridge_probe_result.json` → PASS
- 本 `SUMMARY.md`

## 8. 未闭合 / 边界

- **F35 未全局闭合**：live 全链、MDLT 通道 B、GN-004 独立审查、人类听感签收均不在本叶范围。
- 生产注入仅验「路由在线 + 鉴权 + 白名单 + 入队」，**未验证**渲染层在生产真机消费该信号（需 dev/live，本叶不做）。
- 「无 toast」为静态判定（§5 已申明）。
