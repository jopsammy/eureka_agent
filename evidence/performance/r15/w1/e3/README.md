# R15 W1-E3 · 停止确认路径新鲜读取（bridge 500ms / 主进程 120ms bypass）

> 叶：W1-E3（R15 中层派发）。上游：W1-E1（已闭合）/ W1-E2（已闭合）。
> 变更档：`.trae/documents/20261118_模块0_停止确认fresh读.md`（issue_id 模块0-20261118-05）。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（全部 case 走 F40）。

## 0. 结论（先行）

**叶级契约 A–G 全部满足，建议中层验收；本叶不越级宣称 R15 闭合。**
- A 桥侧 fresh bypass + add-only 计数器：成立（实测 `freshRequests=1`、`freshBypasses=1`、fresh 下 `cacheHits=0`）。
- B 主进程 fresh：`getKernelBusySessionIds({fresh:true})` → `?fresh=1`；`Coalesced({fresh:true})` 跳过 120ms 缓存（仍单飞）；probe 回退腿 fresh。
- C 停止确认只用新鲜证据：`probeKernelBusyForStop` = mirror false ⇒ fresh 核快照复核；fresh busy ⇒ true（不结算）；fresh 不可达 ⇒ `'unknown'`。
- D 非停止路径不变：默认请求仍 TTL 命中（桥 `F3`、主进程 `F6` 双证据）。
- E `ChildSessionCoordinator` **零改动**（证据见 §3）。
- F 回归：19 套件全绿（§5），其中 7 个既有套件仅改器械 URL 匹配/状态注入（Guardrail ⑥，§3.3）。
- G 计数器可机判（healthz `bridgeCounters`），日志可区分 `fast-fresh` / `fresh-confirm` / `fallback-fresh` / `fresh-unknown` 与 `cache`。

## 1. 假设 → 证据（file:line） → 判定

| # | 假设 | 证据（实际行段，含漂移修正） | 判定 |
|---|---|---|---|
| H1 | 桥 TTL 内直接返回缓存 | `u0_http_bridge.py:6907-6926`（`fresh=False` 时 done+TTL 内 `return ent["result"]`）；`/api/session/status` `:4617-4645`（改前无 fresh 通道） | 成立 |
| H2 | 主进程 120ms TTL（**漂移**：实际 `:4465-4488`，非派发估计的 ≈8820-8870） | `:4525-4560` 现 `getKernelBusySessionIdsCoalesced`（缓存命中 `:4538-4540`）；常量标定 `:199-206` | 成立 |
| H3 | mirror false 无二次复核 | `:4276-4356`（改前快路径直接 return；回退 `:4292` 无 fresh） | 成立 |
| H4 | 协调器只在明确 false 结算、自身无缓存 | `ChildSessionCoordinator.ts:233-249`（`probe !== 'unknown' && !probe` 才结算）；`:302-323`（拍间仅 sleep/wake） | 成立（E 零改动依据） |
| — | 作者意图非缺陷 | 桥 500ms 标定 `u0_capacity_params.py:146-149`；主进程 120ms 标定 `EurekaAgentService.ts:199-206` | 缓存保留（D） |

## 2. 改动清单（file:line + 语义）

### 2.1 桥（`modules/模块0_核适配层/u0_http_bridge.py`，免检区，本轮唯一写者）

| 行段 | 改动 |
|---|---|
| `4202-4211` | `_FRESH_FLAG_VALUES` + `_is_fresh_flag()`（值集 `1/true/yes/on`；非字符串/其它值 False，不猜） |
| `4476-4485` | `_coalesced_read(..., fresh=False)` 透传 |
| `4617-4645` | `/api/session/status` 解析 `?fresh=1` 与 `X-Eureka-Fresh: 1`；默认路径不变 |
| `6715-6716` | metrics 新字段 `_read_coalesce_fresh_requests/_bypasses` |
| `6812-6818` | `mark_read_coalesce_fresh_request/_bypass()` |
| `6867-6868` | snapshot 暴露 `readCoalesceFreshRequests` / `readCoalesceFreshBypasses`（add-only） |
| `6907-6926` | `_ReadCoalescer.run(..., fresh=True)`：**不复用**已完成缓存载荷（计数 `fresh_bypass`）；**允许加入在途**（in-flight 是新数据） |
| `6973-6980` | `_mark` 新分支 |

### 2.2 主进程（`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`，Q-1 区段）

| 行段 | 改动 |
|---|---|
| `4276-4351` | `probeKernelBusyNearRealTime(sid, {fresh})`：fast 语义不变；fresh 时 mirror idle ⇒ **fresh 复核**；fresh 回退腿 `{fresh}`；分支日志 `fast-fresh/fresh-confirm/fallback-fresh/fresh-unknown` |
| `4353-4355` | 新导出 `probeKernelBusyForStop(sid)`（停止确认专用） |
| `4465-4469` | `KernelBusyReadOptions` |
| `4470-4500` | `getKernelBusySessionIds({fresh})` → `?fresh=1` |
| `4524-4560` | `getKernelBusySessionIdsCoalesced({fresh})`：fresh 跳过 TTL 缓存读、仍单飞；结果照常刷新缓存 |
| `6111-6122` | `stopPollBusy`（短路路径 + unknown 回收腿）改走 `probeKernelBusyForStop`（F02 插桩保留） |

**未改**：`isGovernanceChildBusy`（治理事务状态腿，`:5103-5111`，本就 `bypassNegativeCache`，不经 120/500ms 缓存）；`getSessionRunningState`（非停止）；mirror 消费区段（E2）；`pollKernelSessionIdle` 级联腿（f39 区段，见 §7-R1）。

### 2.3 新增测试

- `modules/模块0_核适配层/test_r15_stop_fresh_read.py`（4 例）。
- `cherry-studio-v1.9/.../__tests__/EurekaAgentService.r15StopFresh.test.ts`（7 例）。

### 2.4 既有测试器械连带修改（Guardrail ⑥ 论证）

仅**器械**（fetch 路由匹配 / 单一用例 busy 真值注入），**零断言放宽**：

| 文件 | 改动 | 必然连带理由 |
|---|---|---|
| `EurekaAgentService.w2BusyPush.test.ts` | busy 路由正则覆盖 `?fresh=1`；E2E-1 的 busy 路由随 interrupt 置 idle | 停止确认新增「mirror idle ⇒ fresh 复核」，器械必须提供第二证据源；断言 `failed/human_aborted` 不变 |
| `EurekaAgentService.b6_6StopRetry.test.ts` | 同上（路由正则） | 回收腿不再读旧缓存 ⇒ 必须真实请求 fresh |
| `EurekaAgentService.b8Coalesce.test.ts` | 同上 | 同上 |
| `EurekaAgentService.c13ShortCircuit.test.ts` | 同上 | 同上（P-4 busy 拍数回到 6） |
| `EurekaAgentService.e1e2.test.ts` | 同上 | 同上 |
| `EurekaAgentService.m13AbortTerminal.test.ts` | 同上 | 同上 |
| `EurekaAgentService.w1PreflightDedup.test.ts` | 同上 | 同上 |

## 3. 契约 E：协调器零改动

`ChildSessionCoordinator.ts` 停止确认循环 `:233-249` 只消费 `pollBusy` 三态，无缓存/无反查；拍间等待 `:302-323` 仅 sleep + 可选 wake。新鲜度责任全部落在 `pollBusy`（本叶已改为 `probeKernelBusyForStop`）。**结论：零改动 + 理由如上；不为改而改。**

## 4. 红先证（两跑制）与红归因锚

### 4.1 RED（实现前跑测试）

- 桥：`test_reports/r15/w1/e3/red/bridge_red.stderr.log` — 4 tests → **3 failures + 1 error**；主断言 `AssertionError: Lists differ: ['ses_busy'] != []`（F1：`?fresh=1` 仍命中缓存）。
- 主进程：`red/cherry_red.stdout.log` — 7 tests → **6 failed / 1 passed**（F1 `expected ['ses_busy'] to deeply equal []`；F2 URL 无 `fresh=1`；F3 `expected false to be true`；F4 `expected false to be 'unknown'`；F5/F7 `expected undefined to be type of 'function'`；通过项 = F6 非停止路径对照）。

**红归因锚三件套**
- 缺陷栈：桥 `u0_http_bridge.py:6914-6925`（fresh 未区分 ⇒ 走 cache-return）；主进程 `EurekaAgentService.ts:4290-4300`（mirror false 直接 return）/`:4538-4540`（120ms 缓存命中）。
- 日志行：桥 stdout `fetchCalls=2`（改前 F1 实为 1，第二次未实算）；主进程 `busyFetches` 在 F1 中 2 次调用仅 1 次 fetch（RED 断言输出）。
- 状态快照：桥 F1 响应体 `['ses_busy']`（期望 `[]`）；主进程 mirror 快照 `busy=['ses_x']→terminal 后 []` 而 probe 仍 `false`（证明 mirror idle 直接结算）。
- 归因论证：触发路径正是 `_ReadCoalescer` 的 TTL 复用与 probe 快路径提前 return；三件套排除测试自身（同一断言在 GREEN 通过且计数同步变化）。

### 4.2 GREEN（同一断言）

- 桥：`f40/green_bridge/**`（PASS，4.19s；`Ran 4 tests ... OK`）。
- 主进程：`f40/green_cherry2/**`（PASS，3.67s；`Tests 7 passed (7)`）。

## 5. 回归数字（全部经 F40）

| 套件 | 结果 | 基线 |
|---|---|---|
| `test_u0_http_bridge.py` | 79/79 OK（32.5s） | 79/79（改前 35.6s） |
| `test_u0_bridge_compat_reconcile.py` | 39/39 OK | 39/39 |
| `test_u0_bridge_terminal_projection.py` | 24/24 OK | 24/24 |
| `EurekaAgentService.w2BusyPush.test.ts` | 8/8 | 8/8（E2 记录） |
| `EurekaAgentService.r15MirrorTerminal.test.ts` | 10/10 | 10/10（E2 记录） |
| `EurekaAgentService.b6_6StopRetry.test.ts` | 8/8 | —（新增覆盖） |
| `EurekaAgentService.b8Coalesce.test.ts` | 6/6 | — |
| `EurekaAgentService.c13ShortCircuit.test.ts` | 13/13 | — |
| `EurekaAgentService.e1e2.test.ts` | 8/8 | — |
| `EurekaAgentService.m13AbortTerminal.test.ts` | 6/6 | — |
| `EurekaAgentService.terminalFrame.test.ts` | 11/11 | — |
| `EurekaAgentService.timing.test.ts` | 32/32 | — |
| `EurekaAgentService.w1PreflightDedup.test.ts` | 4/4 | — |
| `EurekaAgentService.wp4MirrorWake.test.ts` | 4/4 | — |
| `EurekaAgentService.actorGate.test.ts` | 16/16 | — |
| `EurekaAgentService.d4runningstate.test.ts` | 19/19 | — |
| `EurekaAgentService.f19e2.test.ts` | 9/9 | — |
| `test_r15_run_scope_terminal.py`（E1 回归） | 13/13 | 13/13（E1 记录） |
| `test_u0_bridge_slot_decouple.py`（β 微合流回归） | 14/14 | — |

日志：`regress/*.stdout.log`、`regress/*.stderr.log`；F40 九件：`f40/regress_*/**`、`f40/baseline_*/**`。

> **superseded 首跑**（`_superseded/**`）：7 个既有套件首跑因器械路由只匹配 `/api/session/status$`（未覆盖 `?fresh=1`）而落 unknown；按 Guardrail ⑥ 仅修正器械匹配/单例 busy 真值后复跑全绿。**断言零改动**；首跑日志保留供复核（证明失败来自器械而非产品，且修正后可复算）。

## 6. 器械自检（机判）

| 项 | 数值 | 来源 |
|---|---|---|
| 桥 fresh 请求数 | 1 | `green/bridge_green.stdout.log` |
| 桥 fresh bypass 数 | 1 | 同上 |
| bridge cache-hit（fresh 后） | 0 | 同上 |
| 桥 F4 在途合流实算次数 | 1（fresh 加入在途） | `green/bridge_green.stderr.log` |
| 主进程 fetch 序列 | `.../api/session/status` → `...?fresh=1` | `green/cherry_green.stdout.log`（F1/F3 selfcheck） |
| mirror 复核动作 | `mirrorAfterTerminal=[]` → fresh fetch → `busy` | 同上（F3） |

## 7. 未闭合项 / 需中层裁决（选择题）

| # | 事项 | 选项 |
|---|---|---|
| R1 | **级联停止腿仍读 120ms 快照**：`pollKernelSessionIdle`（`EurekaAgentService.ts:5319-5335`，被 `:7891/:7921/:7963/:7981` 使用）属 f39 级联区段，超出本叶「stopPollBusy / stop 调用」授权面 | **A（推荐）** 接受：A-2/A-3 验收面 = 常规停止链；另立 f39 协同叶补 fresh。**B** 扩展本叶写面到该 4 调用点并传 `{fresh:true}`（需 f39 区段令牌 + 重跑 f39 套件）。**C** 永久不修（需在 spec 注明 A-3 只覆盖 stopGovernanceChild）。 |
| R2 | 全量 typecheck 未跑（单命令 ≤30s 墙 vs `typecheck:node` 项目级） | **A（推荐）** W4 按 R-04 分片执行并留证据。**B** 现在授权一次 >30s 的 typecheck 例外。 |
| R3 | 7 个既有测试器械改动是否全部认定为「缺陷修复必然连带」 | **A（推荐）** 认可（断言零放宽，仅补第二证据源/URL 形态）。**B** 要求对某文件改为新增独立用例而非改器械。 |
| R4 | fresh 请求可能加入**非 fresh 发起**的在途桥请求（最坏 ≤500ms 微缓存窗口） | **A（推荐）** 接受（「in-flight 是新数据」；停止逐拍重试）。**B** 按 fresh/非 fresh 拆分 in-flight（复杂度↑，不推荐）。 |

锚点漂移提示（叶不写锚点）：`tasks.md §零.1 ④` 写 `≈8820-8870`，实际 120ms 缓存位于 `EurekaAgentService.ts:4465-4488`；请中层在 tasks.md 修正。

## 8. time_wall

- 单命令均 ≤30s；单测试进程：桥 4.19s / 主进程 3.67s；最长 case = `test_u0_http_bridge.py` 32.5s（case 墙 120s）。
- 无 `stall` / `TIMEOUT` / `BLOCKED`；无越过 120s/300s 墙；未使用审批通道。
- 未启动 dev、未触碰共享核/桥（4096/8770/23333）；`public/` 计数/字节/最新 mtime 前后一致（86/801042/2026-11-17T10:30:17）。
