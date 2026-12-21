# 独立复核报告（事故修复 2026-12-17 重启后委派/运行态异常）

- 复核角色：独立复核叶（不同主体；未改任何生产源码/测试、未重启/终止任何进程、未写 current-note、未调 Homura）
- 复核时间：2026-12-17（独立执行）
- 复核对象：变更档 `.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md` 所列 7 个源码文件 + 4 个新测试 + `cherry-studio-v1.9/out/` 重建产物
- 证据留痕：本目录 `_run_py.log`、`_run_main_vitest.json`、`_run_main_vitest2.log`、`_run_main_vitest_extra.log`、`_run_renderer_vitest.log`

---

## 0. 复核结论

**复核结论：PASS**（针对本次修复交付物的代码/测试/构建独立复核；无越界改动，指定测试全部独立重跑通过，`out/` 已包含新代码）。

**事故端到端运维闭合：未闭合 / 当前不可判定（UNDECIDABLE）** —— 本次修复需重启内核/桥/Cherry 才能在实际运行进程生效（本复核按约束未重启），且设计分叉（W2/C1）与两项现场症状证据缺口仍未闭合；运行时效果需主线程/人类安排重启后活测确认。

非阻断发现：3 项防御层/边界逻辑缺口（见 §2），以及测试覆盖缺口与文档 closeout 待办（见 §3/§4）。它们不改变本次主路径（K1 durable 快照）与指定测试结论，但建议后续修复跟踪。

---

## 1. 独立重跑证据

### 1.1 Python 测试（命令逐字按任务要求）

```
D:\miniconda3\python.exe -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_redteam_20261217_tail_snapshot.py" "D:\eureka_agent\modules\模块0_核适配层\test_bridge_tail_replay_filter_20261217.py" "D:\eureka_agent\modules\模块0_核适配层\test_bridge_global_sse_tail.py" -q
```

结果：**22 passed in 28.19s**（日志 `verify/_run_py.log`）。

### 1.2 Cherry main vitest（按任务要求三文件）

命令经 `D:\eureka_agent\run_pnpm.py`（cwd 由脚本切到 cherry-studio-v1.9），并额外用 `--reporter=json --outputFile` 固化通过结论：

- `ChildSessionCoordinator.attachBusy.test.ts`：2 passed
- `ChildSessionCoordinator.test.ts`：11 passed
- `EurekaAgentService.delegationBackfill.test.ts`：17 passed
- 合计：**success=true, 30/30 passed, 0 failed**（`verify/_run_main_vitest.json`，`EXIT_CODE = 0`）

补充回归（非任务列名但受 M1/M2 直接影响）：
- `ChildSessionCoordinator.idempotency.redteam.test.ts`：10 passed
- `EurekaAgentService.r15ConcurrentReuse.test.ts`：11 passed
- 合计 21/21 passed，`EXIT_CODE = 0`（`verify/_run_main_vitest_extra.log`）

### 1.3 Cherry renderer vitest（按任务要求三文件）

- `SubagentRestoredReplayMark.test.ts`：1 passed
- `SubagentRestoredReplay.test.ts`：10 passed
- `useSubagentRunning.r7.test.tsx`：22 passed
- 合计：**3 files / 33 tests passed**（`EXIT_CODE = 0`，`verify/_run_renderer_vitest.log`）

### 1.4 `out/` 构建产物核对

- `out/main/index.js`：27,244,202 bytes，mtime **2026/12/17 22:43:10**
  - 含 `EUREKA_CHILD_SESSION_BUSY`（命中 `CHILD_SESSION_BUSY = "EUREKA_CHILD_SESSION_BUSY"`）
  - 含 `skippedRoot`（命中初始化 `skippedRoot: 0,`）
- `out/renderer/assets/useAgentClient-DFv9UkiX.js`：12,500,863 bytes，mtime **2026/12/17 22:43:19**
  - 含 `preserveReplayMark` 与新条件分支（命中 `if (isReplayBlock && !options?.preserveReplayMark) ...`）
  - 含 `eurekaRestored`
- 源文件 mtime 22:40:23–22:41:49（变更文件）与 22:42:52（SubagentRestoredReplayMark 测试）；**out 产物 mtime 22:43:10/19 > 源码 mtime**。
- `build_out.log` 尾部：`built in 9.77s` / `EXIT_CODE = 0 elapsed=16.86s`（构建日志落盘 22:43:20）。
- 旁注：同窗口另有并发工作线（变更档 `20261217_模块0_会话列表分页修复.md`，22:41:49）修改了 SessionService/useSessions/Sessions 等，其源码修改（22:42）也早于本次 out 构建，因此 out 不是「仅目标改动」；目标三个标记与 mtime 已确认包含本事故修复代码。

---

## 2. 改动审阅与发现（逻辑漏洞/回归风险）

### 2.1 已核对为合理/最小必要

| 文件 | 核对结论 |
|---|---|
| `modules/模块i_EurekaProkaryon/session/router.py:4010-4062` | `event_tail_cursors_snapshot` 合并 durable readmodel 全量会话、逐会话取 head；`_port_latest_event` 异常 fail-closed 抛 `EUREKA_NOT_READY`（http_api `_dispatch` 在发 200 前捕获 ExecutionError → 503 JSON，见 `http_api.py:1842-1845`）。未触碰 W2/C1 冻结语义；未改 public。 |
| `modules/模块0_核适配层/u0_http_bridge.py:6327-6404, 6588-6608` | 仅首次无锚 tail（`tail_fresh=not last_event_id`）启用回放丢弃；Last-Event-ID 续接与 prelude 不启用（`initial_event_id` 设置时 `_tail_fresh=False`；prelude 走 `_accept_raw` 分支不过滤）。`appended_at_ms` 为原生 durable 行顶层字段（`u0_kernel_adapter.py:3028-3037, 3124-3189` / `_iter_sse_raw` 原样产出），字段链路成立。 |
| `ChildSessionCoordinator.ts:247-280` | `attach` 新增对「活跃 run（opening/running/stopping）但无订阅」返回 typed BUSY；返回形状与既有 `StartResult` 联合类型一致；唯一调用方 `EurekaAgentService.ts:5608` 以 `void` 忽略结果（修前该路径同步抛「非法状态迁移」），无类型/调用方不兼容。补充回归测试通过。 |
| `EurekaAgentService.ts:12195-12269` | `DelegationBackfillResult.skippedRoot` 为 additive 字段；全仓无其它构造点/精确对象断言（测试通过）；语义为根会话跳过计数，修正全 0 日志掩盖。 |
| `subagentCallbacks.ts:729-747, 799` | `preserveReplayMark` 仅在 restored 权威状态消费传入；restored 帧不再清 `metadata.eurekaRestored`。 |
| `useSubagentRunning.ts:230,244` / `useRunningDelegatedSessions.ts:49,139` | replay 块不作为 createdAt 新 run 证据，且跳过 fact 驱动的重激活分支。未改动 canonical C1 映射与冻结测试（`EurekaAgentService.canonicalAxes.test.ts` mtime 仍为 2026-12-15）。 |

边界核对：`public/` 下无 2026-12-17 修改文件；本次未改 `.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`。

### 2.2 发现的问题（非阻断，建议跟踪修复）

#### 问题 1（中）桥丢弃回放帧时仍推进 `last_seen_event_id`，重连锚点可被污染
- 位置：`modules/模块0_核适配层/u0_http_bridge.py:6397-6404`（先 `_accept_raw(raw)` 后 `_is_old_replayed_raw(raw)`），`12186-12219`（重连 anchor 取 `handle.last_seen_event_id`）。
- 机制：被丢弃的历史回放帧在 `_accept_raw` 中已更新 `self.last_seen_event_id`（以及 `raw_cursors`/`_seen_raw_ids`）。若流在回放阶段 EOF/断流，重连会用该「未交付的旧历史事件 id」作 `Last-Event-ID` 调 `connect_event_stream(last_event_id=anchor)`；此时 `initial_event_id` 非空 ⇒ `_tail_fresh=False` ⇒ 回放过滤失效；内核按 Last-Event-ID 游标续接会把锚点之后的历史帧再次送到合成器/治理/下游。
- 独立实验证据（不改源码，临时调用类）：
  `delivered=0 last_seen_event_id=evt_old_1 raw_cursors={'ses_old': 0} replayed_skipped=1`
  —— 丢弃帧未交付，却把 `last_seen_event_id` 推进到了旧事件。
- 建议：把 `_is_old_replayed_raw` 判定移到 `_accept_raw` 之前（被丢弃帧不更新 seen/cursors/anchor），或在 `_accept_raw` 中区分「已交付/已跳过」，并补一条「丢弃后断流重连」测试。

#### 问题 2（中）24h 年龄豁免与时钟偏差边界
- 位置：`u0_http_bridge.py:6327-6357`。
- `_is_old_replayed_raw` 在 `age > 24h` 时**返回 False（放行）**（为兼容固定 2023 时钟的既有测试夹具）。真实历史回放中超过 24h 的旧会话事件会直接绕过 B1 过滤；这与「历史应被丢弃」方向相反，只是主路径 K1 通常已先阻止回放。
- 时钟偏差：仅当 `appended_at_ms` 早于桥建连墙钟 >5s 且 <24h 才丢弃。同机通常同钟；若系统时钟回拨/跨机偏差 >5s，真实 live 帧会被误丢；若 `appended_at_ms` 缺失或非 int 则放行（fail-open，旧核/形状漂移时静默失效）。
- 建议：用显式回放标记/游标而非 24h 豁免区分测试夹具（如测试注入开关或只对 `tail_fresh` 与显式测试时钟豁免），并补 >24h 帧与时钟偏差用例。

#### 问题 3（中）内核 fail-closed 未覆盖「readmodel 可用但 catch_up 失败/空投影」
- 位置：`modules/模块i_EurekaProkaryon/session/router.py:4026-4044`；`3728-3770`；`2836-2873`。
- 判定条件只有 `if rm_rows is None and not meta_ids: raise`。但 `_readmodel_catch_up()` 在 `projector.catch_up()` 抛异常时仍返回 `rm`（仅记 `_readmodel_last_error`），`_readmodel_enumerate_all_sessions()` 在 query 返回空页时返回 `[]`（list，不是 None）。冷启动场景（内存 `_meta` 空）若 readmodel 初始化成功但 catch_up 失败/投影为空，`rm_rows == []` 不触发 fail-closed，返回 `{}` → http_api `default_after=-1` → 历史全量回放的静默路径复活（随后只能依赖 B1 启发式拦截，而 B1 本身有上述边界）。
- 建议：把「readmodel 本次 catch_up 是否成功 / 是否可能不完整」纳入快照健康判据（例如返回 None 或显式健康位；或在 `_meta` 空且 readmodel catch_up 抛错时 fail-closed），并补 catch_up 异常 / 空列表（有 durable 账本）测试。零会话合法场景需用可区分信号而非静默 `{}`。

#### 问题 4（低）prelude 与 tail_fresh 组合边界
- 位置：`u0_http_bridge.py:12060-12086, 12134-12144` 与 `6359-6396`。
- `prepend_raw` 行不经 `_is_old_replayed_raw`（有意设计：Last-Event-ID/隐性续接的缺口补偿不得过滤）。但「remembered 锚点 HTTP 400 → 回落 `connect_event_stream()`（tail_fresh=True）」路径下 `auto_resume_cursors` 仍为真，prelude 会被加到 tail_fresh 句柄上并绕过过滤。现有测试只覆盖 `tail_fresh=False + prelude`。
- 风险低（桥重启后 remembered 游标内存清零；且 prelude 以 per-session 已交付游标为下界，不会全量历史），但属未覆盖组合，建议补测并在回落分支显式决定 prelude 是否仍应应用/过滤。

#### 问题 5（低）restored `status=running` 无 fact 时仍会重开 replay 块并驱动 registry running
- 位置：`subagentCallbacks.ts:763-807`。
- `preserveReplayMark` 只保住 `metadata.eurekaRestored=true`，但 `consumeRestoredAuthorityStatus(status='running')` 在无 terminal fact 时仍调用 `reopenChildBlocksAsRunning` 把终态 replay 块改回 WRITING，并 `reopenMadokaStatus/ingestMadokaStatus('running')`。hooks 读侧 `project().isRunning` 仍会把它计入运行集合。事故断面 restored 帧缺 status（A/B 线已证实），故本次修复场景不触发；若后续 restored 帧携带 running（或 C1 设计分叉不改），仍可能显示运行中直至出现 terminal fact。属既有权威消费语义 + 设计分叉关联残余，不是本次 R1 范围违约，建议记录/跟踪。

---

## 3. 测试覆盖缺口

- 无 HTTP 级集成测试覆盖 `tail=1` + readmodel 不可用 → 503 `EUREKA_NOT_READY`（当前只有 `RouterService.event_tail_cursors_snapshot` 单测，http_api 侧由代码阅读确认 503 JSON 路径）。
- 无「dropped replay frame 后断流重连」测试（问题 1）。
- 无 >24h 旧帧/时钟偏差/缺失 `appended_at_ms` 用例（问题 2）。
- 无 `tail_fresh=True` + `prepend_raw` 组合用例（问题 4）。
- 无 `_readmodel_catch_up` 异常 / 空 readmodel 但 durable 有会话的用例（问题 3）。
- 无运行时冷启动后「不再出现 20 个 session.created / 18 个 subagent-start」的通道 B / MDLT 证据（本复核无重启权限，未执行）。

---

## 4. 未闭合项 / 残余风险（交付主线程/人类）

1. **设计分叉未改（有意）**：W2「陈旧 busy 自愈」写 `interrupted(resumable=true)` 且不入 resume 队列，与 Cherry C1 将其映射为 `running/等待自动续跑` 的语义冲突仍在；G-B4 类子会话永久 running / 停止后核真相仍判 running 的问题未由本次修复消除，需人类裁决 W2 或 C1 取舍。冻结测试未动。
2. **生效条件未满足/未验证**：内核（`router.py`）、桥（`u0_http_bridge.py`）改动需重启内核与桥；Cherry `out/` 已重建（22:43，含新代码），需下次 Cherry 重启生效。本次未重启任何进程，实际运行态仍为旧代码；运行时是否不再重放未实证。
3. **两项现场症状证据缺口仍为「当前不可判定」**：主会话「首条原始指令召回异常」缺 GetHistory 首帧原文与触发源；「停止按钮常驻」缺 renderer 运行时 runIntent/hasActiveAssistant 快照（与 A 线结论一致，未由本次改动直接覆盖/证实）。
4. **变更档 closeout 未完成**：`.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md` 当前 `status: "修复中"`、第三章检查项未勾选、第四章无最终结果；需主线程按 rules-6/rules-5 补结果与 closeout（非本复核叶写权）。
5. **同窗口并发工作线提示**：`20261217_模块0_会话列表分页修复.md` 相关文件（SessionService/useSessions/Sessions 等）在 22:42–22:44 被并行修改，`out/` 构建也包含这些改动；归属各自变更档，不在本次复核范围，但合并留痕需分别对应。

---

## 5. 复核清单（逐项）

- [x] 改动最小必要、无越界（未改 `public/**`、未改 canonical C1/W2 冻结语义）
- [x] Python 关键测试独立重跑：22 passed
- [x] Cherry main vitest 独立重跑：30/30 passed（补充 21/21 passed）
- [x] Cherry renderer vitest 独立重跑：33/33 passed
- [x] `out/main/index.js` 与 `out/renderer/assets/*.js` 含新代码标记且 mtime 晚于源码、构建日志 rc=0
- [x] 逻辑审阅：主路径成立；发现 3 项中等问题 + 1 项低问题 + 1 项关闭语义残余（见 §2.2）
- [ ] 端到端运行时闭合（需重启 + MDLT/活测 + 设计分叉裁决）——未执行，当前不可判定
