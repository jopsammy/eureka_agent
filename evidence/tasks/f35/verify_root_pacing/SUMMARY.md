# F35 root_pacing 跨支线接线——独立复核报告（VERIFY-ROOT-PACING）

> 角色：独立复核叶。不采信前序自述；本轮自己重跑、自己比对；**未改产品码**。
> 日期：2026-11-09。入口：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。
> 本报告**不宣称 F35 全局闭合**。

## 0. 结论速览

| 项 | 判定 | 说明 |
|---|---|---|
| A 桥路由加法式 + 白名单 + 鉴权 + SSE | **PASS** | 尾部新增路由；仅 `notification + payload.kind=root_pacing`；`X-Eureka-Mode-Token`；`_sse_bus_publish_sync`；全文件回归 79 passed |
| B guard 仅 delivered=true 发布；失败不影响起搏；无 content | **PASS** | 源码 + 4 用例（含无令牌/http_error/异常不打断/失败不发布）+ 2 回归 |
| C 渲染层接通（notificationIds / kind gate / 幂等） | **PASS** | adapters.test.ts 定向复跑，root_pacing 两用例显式通过；全量 47 passed |
| D 无 toast 副作用 | **PASS（静态）** | U6SignalPresenter 对无 content 的 notification 跳过；下游 store/buildU6SignalPart 不拒；目标路径无 toast |
| E 写面合规 | **PASS（任务列名面）** | 本轮仅 6 个文件改动，均在允许面；受保护面 mtime 未变（见 §E） |
| F 共享面未重启 | **PASS** | 8770 pid=22904 起 11:15:46；4096 pid=26016 起 11:15:50；均早于本轮 12:16–12:20；23333 无监听 |
| G 部署状态 | **PASS（结论）** | 代码级完成、**生产未生效**（长驻桥先于编辑启动） |
| H stale 文案 | **REPORTED** | `catalog.test.ts` 仍为旧标题/注释「no trigger (BLOCKED)」；另 module15 变更档仍标 BLOCKED |

**偏差/缺口（不掩饰）**：
1. **rules-6 变更档缺口**：本轮（12:16–12:20）改 module0 桥/guard + adapters，但 `.trae/documents/` 下**没有**对应本轮的变更档；现存 `20261109_模块15_V4全景接入root_pacing闸门.md`（12:06:47，早于本轮）仍写 `root_pacing 触发器 BLOCKED`，且 `related_files` 未含 module0 两文件。→ 追溯性缺口，非写面越界。
2. **桥层未强制剥离 payload.content（可加固点，非本轮要求）**：白名单只校验 `payload.kind=='root_pacing'`，未拒绝/剥离 `payload` 内额外 `content` 字段。guard 生产者不带 content，故**目标路径无 toast**；但持令牌调用方可注入 `{kind:'root_pacing', content:'x'}` 触发 toast。属残留加固项。
3. **执行注记**：首次以 `--whole-timeout-s 300` 运行被审批门正确拒绝（exit 2，`approval_required`，未 spawn）；随后改用 `case=whole=120` 复跑。此过程如实保留。

---

## A. 桥路由（本独立复跑 PASS）

源码事实（`modules/模块0_核适配层/u0_http_bridge.py`）：
- 路由表**尾部 append**：`(re.compile(r"^/api/u6/signal$"), "POST", "_handle_u6_signal")`（L3104），注释明示「尾部 append，不改变既有 17 条」。
- 新增符号仅两处使用，未污染既有行为：`_U6_SIGNAL_TYPES`（L2319/4459）、`U6_SIGNAL_INJECT_WHITELIST_KIND='root_pacing'`（L2322/4466）、`_handle_u6_signal`（L3104/4427）。
- 鉴权：`X-Eureka-Mode-Token` + `_mode_control.verify_token`（L4441-4452），缺失/非法 → 403。
- 白名单：先 `signal_type in {question_card,awaiting_human,notification,governance_status}`，再强制 `signal_type=='notification' 且 payload.kind=='root_pacing'`，否则 400（L4459-4469）。
- 发布：`envelope={type:"u6_signal.v2.published", id:signal_id, data:signal}` → `_sse_bus_publish_sync(session_id, envelope)`（L4479-4484）。

复跑命令（临时端口，不触 8770）：
```
python test_reports/_harness/test_entry_adapter.py --script python \
  --script-arg -m --script-arg pytest \
  --script-arg "modules/模块0_核适配层/test_u0_http_bridge.py::TestBridgeU6SignalRoute" \
  --script-arg -q --case-id bridge_route \
  --evidence-dir test_reports/f35/verify_root_pacing/bridge_route \
  --case-timeout-s 120 --whole-timeout-s 120
```
结果：`PASS`，exit 0，7 passed，wall 2.601s（证据：`bridge_route/`）。
覆盖：注入到定向会话 / 无令牌&错令牌 403 / 非 root_pacing payload 400 / 非 notification 400 / 缺必填字段 400 / 畸形 signal_type 400 / 无订阅进待投队列。

**加法式回归复跑**（全文件）：
```
python ... --script python --script-arg -m --script-arg pytest \
  --script-arg "modules/模块0_核适配层/test_u0_http_bridge.py" -q \
  --case-id bridge_full --evidence-dir .../bridge_full --case-timeout-s 120 --whole-timeout-s 120
```
结果：`PASS`，exit 0，**79 passed**，wall 44.745s（证据：`bridge_full/`）。

判定：**桥路由为加法式，白名单正确，鉴权沿用，SSE 信封正确**。

## B. guard 发布（本独立复跑 PASS）

源码事实（`modules/模块0_核适配层/f34_eureka_guard.py`）：
- `_attempt_root_repacing`：`delivered=bool(outcome.get("delivered"))`；**仅** `if delivered:` 分支内调用 `self._publish_root_pacing_signal(...)`（L1357-1361）。失败分支只登记重试，不发布。
- `_publish_root_pacing_signal`：信号 payload = `{kind, attempt, root_session_id}`，**无 content**（L1241-1253）；`publish_signal` 抛异常被 `except` 捕获 → 计 `root_pacing_signal_failed` + WARN，返回 outcome，**不向上抛断**（L1254-1271）。
- `publish_signal`：sidecar 缺/port 无效 → `delivered:False`（不回退 8770）；无 `modeControlTokenPath`/读失败 → `token_unavailable`；非 2xx → `http_error`；均 **delivered:False**（L340-408）。

复跑命令：
```
python ... --script python --script-arg -m --script-arg pytest \
  --script-arg "...test_f34_eureka_guard.py::test_bridge_prompt_client_publishes_u6_signal_with_machine_token" \
  --script-arg "...::test_bridge_prompt_client_publish_signal_requires_token" \
  --script-arg "...::test_bridge_prompt_client_publish_signal_http_error" \
  --script-arg "...::test_root_repacing_publishes_root_pacing_only_on_delivered" \
  --script-arg -q --case-id guard_publish --evidence-dir .../guard_publish \
  --case-timeout-s 120 --whole-timeout-s 120
```
结果：`PASS`，exit 0，4 passed，wall 4.165s（证据：`guard_publish/`）。

回归复跑（既有起搏语义）：
```
... ::test_root_repacing_failure_exhausts_budget ::test_root_repacing_marks_synthetic_continuation
```
结果：`PASS`，exit 0，2 passed，wall 5.195s（证据：`guard_regression/`）。

判定：**仅在成功起搏（delivered=true）发布；失败/无令牌/非2xx 不投递且不打断起搏；signal 无 content**（guard 生成的 signal payload 无 content）。

## C. 渲染层（本独立复跑 PASS）

源码事实（`servers/.../soundscape/adapters.ts`，实为 `cherry-studio-v1.9/src/renderer/src/services/soundscape/adapters.ts`）：
- Snapshot 增 `notificationIds`（L43 定义、L85 读取 `state.u6Signal.notifications`）。
- 新增 root_pacing 环（L203-212）：仅当 `payload?.kind==='root_pacing'` 才 `emit('root_pacing', 'root-pacing:'+signalId)`；使用 `prevNotifications` 差分 + `isFreshSignal`（回放不回响）+ dedupeKey 幂等。

复跑命令（全量 soundscape vitest）：
```
python ... --script test_reports/f35/w4p4/run_vitest.py \
  --script-arg run --script-arg --config --script-arg scripts/f35/vitest.f35.config.ts \
  --script-arg --reporter=dot --case-id vitest_f35 --evidence-dir .../vitest_f35 \
  --case-timeout-s 120 --whole-timeout-s 120
```
结果：`PASS`，exit 0，**8 files / 47 tests passed**，wall 2.602s（证据：`vitest_f35/`）。

定向复跑（仅 adapters.test.ts，verbose，名字级证据）：
```
... --script-arg run --script-arg src/renderer/src/services/soundscape/__tests__/adapters.test.ts \
  --script-arg --config --script-arg scripts/f35/vitest.f35.config.ts --script-arg --reporter=verbose ...
```
结果：`PASS`，6 passed。显式命中：
- `emits root_pacing once for a root_pacing notification only (kind-gated, idempotent)` ✓
- `ignores replayed root_pacing notifications (created_at older than install)` ✓
（证据：`vitest_adapters_only/` 的 stdout.log 逐条列出。）

判定：**渲染层已接通；kind 白名单正确；幂等/回放门保留**。

## D. 无 toast 副作用（静态 PASS）

- `U6SignalPresenter.tsx` L101-102：`const content = signal.payload?.content; if (typeof content!=='string' || !content) continue;` → 无 content 的 notification **跳过 toast**（且 `presentedRef` 先登记但不呈现，无副作用）。
- 下游不拒：`buildU6SignalPart`（`EurekaAgentService.ts` L274-292）仅要求 data 对象且 `signal_id`/`session_id` 非空——guard 信号具备；`u6Signal` reducer（`store/u6Signal.ts` L72-79）按 `signal_type` 分桶，`notification` 入 `notifications`，**不要求 content**，按 signal_id 幂等。
- 结论：目标路径（guard 生产 → 桥转 → store → adapter）**无 toast**，且信号能进 `notifications` 桶供 adapter 消费。
- 残留加固点见 §0-2（桥层未剥离 payload.content；不属本轮要求）。

## E. 写面合规

本轮（12:16–12:20）改动文件（mtime 佐证）：
| 文件 | mtime | 面 |
|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | 12:20:30 | 允许（module0） |
| `modules/模块0_核适配层/f34_eureka_guard.py` | 12:16:57 | 允许（module0） |
| `modules/模块0_核适配层/test_u0_http_bridge.py` | 12:20:33 | 允许（module0 测试） |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | 12:20:53 | 允许（module0 测试） |
| `.../soundscape/adapters.ts` | 12:20:05 | 允许（soundscape adapters） |
| `.../soundscape/__tests__/adapters.test.ts` | 12:17:14 | 允许（soundscape 测试） |
| `test_reports/f35/**`（coord + verify 证据） | 12:16:28 起 | 允许（test_reports/f35） |

受保护面核验（**均早于本轮，未变**）：
- `public/**` 最新 2026-11-08；`current-note.md` **12:06:18**（早于本轮 12:16:57，本轮未写）；`DECISION_SHEET.md` 2026-11-08；`AGENTS.md` 2026-11-07；`.opencode/rules`、`.eureka/rules` 最新 2026-11-07，`.trae/rules` 2026-10-15；V1–V4 资产/manifest/REVIEW 最新 2026-11-09 **11:39:35**（早于本轮）；`CodeToolsService.ts` 2026-08-04；`claudecode` 目录 2026-08-07；`U6SignalPresenter.tsx` 2026-09-03。
- 其它 soundscape 文件（catalog.ts/settings.ts/types.ts/migrate.ts/store index.ts、catalog.test.ts）mtime 11:57–11:59，属**更早 V4 批次**，非本轮；且都在 f35 soundscape 面内。

判定：**本轮仅在任务列名面写入；public/current-note/DECISION_SHEET/V1-V4/rules/AGENTS/CodeToolsService.run()/claudecode 未改**。另见 §0-1 rules-6 变更档缺口。

## F. 共享面未重启（PASS）

实测（本轮只读查询，未重启）：
| 端口 | owner pid | 进程 | StartTime |
|---|---|---|---|
| 8770（共享桥） | 22904 | python（`-m 模块0_核适配层.u0_http_bridge`） | 2026-11-09 **11:15:46** |
| 4096（共享核） | 26016 | opencode | 2026-11-09 **11:15:50** |
| 23333（人类 Cherry） | — | 无 LISTEN owner（当前未运行） | — |
| 9333（dev CDP） | — | 无 LISTEN owner | — |

两长驻共享进程启动时间均**早于本轮编辑**（12:16–12:20），说明**本轮未重启共享桥 8770 / 核 4096**；23333 当前未运行，无从被本轮重启（我亦未启停）。本轮所有测试均用临时端口（`ThreadingHTTPServer(("127.0.0.1",0),...)`）与临时令牌目录，未对 8770 发请求。

## G. 部署状态（结论 PASS）

- 运行中的桥 pid=22904 起于 **11:15:46**，而 `u0_http_bridge.py` mtime **12:20:30** → 运行中的桥是**旧代码**，新 `POST /api/u6/signal` 路由**尚未加载**。
- 当前**无运行中的 `f34_eureka_guard` 进程** → guard 的 `publish_signal`/delivered 分支亦未在长驻进程生效。
- 故口径：**代码级完成；生产未生效；需重启桥（并启动/重启 guard 载体）后才生效**。重启共享桥=影响全部支线，须走跨支线协同窗口（本轮未执行）。

## H. stale 文案（仅报告，未改）

`cherry-studio-v1.9/src/renderer/src/services/soundscape/__tests__/catalog.test.ts`：
- L58 `it('root_pacing is catalogued but explicitly has no trigger (BLOCKED channel)', ...)`
- L61 `// Trigger remains BLOCKED: see adapters.ts header + wiring evidence.`
（该文件 mtime 11:57:42，本轮未改。其测试断言仅校验 inventoryId=P-12 / className=notification，与触发无关，故 stale 文案不影响测试通过，但已过时。）

附加：`.trae/documents/20261109_模块15_V4全景接入root_pacing闸门.md` 仍写 `root_pacing 触发器 BLOCKED`（12:06:47，早于本轮），同样 stale（见 §0-1）。

## 证据目录

`test_reports/f35/verify_root_pacing/`：
`bridge_route/` `bridge_full/` `guard_publish/` `guard_regression/` `vitest_f35/` `vitest_adapters_only/`（各含 F40 的 `result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）+ 本 `SUMMARY.md` + `_change_doc_snapshot.md`。
