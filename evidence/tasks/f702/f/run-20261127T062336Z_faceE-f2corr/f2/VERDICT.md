# 面-E · F2 插桩点矫正 + child-stop 八段重跑 — VERDICT

> run-scoped: `test_reports/f702/f/run-20261127T062336Z_faceE-f2corr/f2/`
> 实例：dev-62（EUREKA_ISOLATION=full; own kernel 23398 / bridge 8832 / HSG 8841; vite 5235 / cdp 9395 / api 23395 / api1 23396）
> recipe：`f702_f2` v1.0.0；入口：`test_entry_adapter.py`（`--mdlt-gate hard`）；驱动：`stop_pilot_r17.py --mode child-stop`
> 判据：child-stop 八段之和 Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；child-stop only。

## 一、四值：`UNDECIDABLE`（非 PASS / 非 FAIL / 非 BLOCKED）

- **矫正本身成功（RED→GREEN）**：上一波 `store-update` 仅 `mode:deferred`（t_ui 之后 +361~+614ms，路径外）、`commit` 恒 0。本波两处观测点均 **on-path**：4/4 DOM-flip 样本都有 `store-update mode:sse-fast` 与 `commit mode:facts-store`，且 epoch 严格落在 click 与 DOM 之间（单调）。
- **s3 完整八段可组装**：click(…924.700)<main(…939)<bridge(…972.929)<kernel(…974.706)<terminal(…979)<store-sse(…1070.700)<commit(…1168.600)<DOM(…2196.600)，`Σ_8hop=271.9`，`Σ−D_total=0.0ms ≤ max(20,13.6)` ⇒ 该样本八段口径 **PASS**（单调、逐环 on-path）。
- **但 ≥3 有效样本不可达**：`kernel-recv` hop 在 4 个 DOM-flip 样本中**仅 s3 命中（1/4）**，s8/s9/s4 的 kernel-recv 行在核日志中不存在 ⇒ 其余样本只能组装 **7/8**（缺 kernel）。八段 Σ 分布 n=1 < 3 ⇒ **不足以给出分布判定**。
- **根因（架构层，非本叶写面）**：`kernel-recv` 观测点挂在 `SessionRouter.interrupt`（`modules/模块i_EurekaProkaryon/session/router.py:637-671`，无条件打点）；而 child-stop 终止经 `POST /session/{sid}/abort` → `app.service.interrupt`（`http_api.py:652-665`）实际可达 **`ExecutionService.interrupt`**（`session/execution.py:2086`，**未插桩**）。两类 interrupt 并存，abort 路径并非稳定命中被插桩的 router 分支 ⇒ kernel hop 时有时无。这与本叶修复的 renderer `store-update`/`commit`「插桩点挂错路径」是**同型问题，但在核侧**，超出本叶「仅 renderer store/commit、additive」的指派与回归范围，故未擅改。

## 二、本波观测点矫正（逐条 add-only）

| # | 文件 | 观测点 | 说明 |
|---|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts` | `handleSubagentTerminal` 内、`applyStoreFirstTerminalFacts(...)` 之后 push `{hop:store-update, mode:sse-fast, targetId, frameId, ms, epochMs}` | **SSE 终态帧→facts-store 真实首更新点**（DOM flip 由其驱动）。try/catch 全包裹、512 环缓冲、不改控制流。 |
| 2 | `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | `IsoNodeImpl` 新增只读 `useLayoutEffect`，`storedTerminal`（`isUsableNodeFact`）首次可用时 push `{hop:commit, mode:facts-store, nodeId, terminalId, epochMs}` | **facts-store 终态提交点**（per-id 订阅真实活跃节点组件；effect 在 React commit 后、DOM 已 flip）。ref + 环内 `nodeId+terminalId` 去重（防 StrictMode 重挂）。legacy `!factsStoreActive` effect 原样保留。 |

- 均为纯观测新增，不改渲染/语义/契约；不跨模块导入、不碰 public/。

## 三、回归（通道 A 保持绿）

- module12：`nodeFactsStore.p5{,.storeFirst,.canvas}`、`p5RenderNarrow.canvas`、`isTerminalPriority` → **5 文件 / 23 测试 PASS**（`module12_vitest.log`）；`tsc --noEmit` **RC=0**。
- cherry renderer：`subagentTerminal.test.ts` + `useClusterTreeActions.test.tsx` → **2 文件 / 39 测试 PASS**（`cherry_renderer_vitest.log`）。
- 桥：本波无桥侧代码改动（未动）。

## 四、8 段实际采集（target child-stop only）

| 段 | 采集 |
|---|---|
| click / main / bridge | ✅ 4/4 |
| **kernel | ⚠️ 1/4（仅 s3；s8/s9/s4 核日志无 `hop=kernel-recv`）** |
| terminal（truth DB event.appended_at_ms, reason=interrupted） | ✅ 4/4 |
| **store-update（sse-fast）** | ✅ 4/4（on-path，已矫正） |
| **commit（facts-store）** | ✅ 4/4（on-path，已矫正；另有 2 条 subtree nodeId） |
| DOM | ✅ 4/4 |

- 样本有效性：s3 / s8 / s9 = harness `PASS(same_round_stop_measured)`；s4 = harness `UNDECIDABLE(selfcheck_failed)`（真 DOM flip、D=259.1，但 harness 核态自检 terminal count=0）。场景段另有 6 次 `UNDECIDABLE(pointer_trusted_evidence_missing)`/disabled-terminate（终止按钮 `不可终止`）之传输抖动，不计入。

## 五、Σ_8hop − D_total 实测分布

- 完整八段：**n=1**（s3），`Σ_8hop=271.9`，`Σ−D_total=0.0ms`（≤ max(20,13.6)），单调 ⇒ 该样本 PASS。
- 7/8（缺 kernel）：s8 `D=364.5`、s9 `D=321.2`、s4 `D=259.1` —— store/commit 均 on-path，但 kernel hop 缺 ⇒ **不计入八段 Σ**（拒绝望远镜折叠冒充）。
- D_total（4 DOM-flip 样本）：249? 无——**259.1 / 271.9 / 321.2 / 364.5 ms**（p50≈296.6）。
- ⇒ 八段 Σ 分布因 n=1 无法形成（≥3 要求未达）⇒ **F2 = UNDECIDABLE**（非产品红/绿；D_total 健康）。

## 六、缺什么 / 下一波建议（供父层裁决，不在本叶擅改）

- **确切缺**：可稳定采集的 `kernel-recv` hop（child-stop abort 路径）。
- **修法（核侧，additive-only，需独立回归 + 重启 dev 专属核）**：在 `session/execution.py:interrupt`（真正被 `/abort` 命中的 `ExecutionService.interrupt`）补一行 `hop=kernel-recv` 结构化 stderr（与 `router.interrupt` 同格式），或者令 `/abort` 稳定走 `SessionRouter.interrupt`。修后重启 dev-62 专属核（非共享）即可使 4/4 样本组装八段、形成 ≥3 样本分布。
- 本叶**未擅自扩面至核**：`execution.py` 为核心大文件、需核独立回归与核重启协调；任务明确限定 renderer store/commit 且给出「仍不可组装→UNDECIDABLE」出口。

## 七、三段交接

- **(1) 过程**：读四锚前置（本叶为父层派发叶，按指派执行）→ 改 2 处观测点（add-only）→ 通道 A 回归绿（module12 23 + cherry 39 + tsc RC0）→ 领用 offset62（IN USE）→ `EUREKA_ISOLATION=full`+`EUREKA_LEGACY_BRIDGE_GUARD=1` 启动 dev-62 就绪（provider present）→ CDP preflight（`#/agents`, tree_prompt_v3=2104）→ 经 adapter 真驱动 child-stop 多轮（9 次：3 PASS+1 selfcheck UNDECIDABLE+5 场景抖动）→ 回读 `window.__eurekaTiming`（sse-fast 4 / facts-store 6）→ 组装八段（s3 全；其余缺 kernel）→ 判 UNDECIDABLE。
- **(2) 交接状态**：**F2 = 未闭合（`UNDECIDABLE`）**；**矫正成功已证**（store/commit on-path，s3 八段 Σ−D=0.0）；剩 `kernel-recv` hop 覆盖缺口（核侧，非本叶写面）。
- **(3) 证据**：`RESULT.json` / `SEGMENTS_TABLE.md` / `SEGMENTS_SUMMARY_8HOP.json` / `window_eurekaTiming_all.json` / `s3,s4,s8,s9/stop_pilot.json` + `s1,s2,s5,s6,s7,s10/stop_pilot.json`（抖动留痕）/ `module12_vitest.log` / `cherry_renderer_vitest.log` / `start_dev_launch.log` / `cleanup.json`。
