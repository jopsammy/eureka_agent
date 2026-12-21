# 面-D · 渲染消费与集群树面 · face-spec（定形面，派生）

> **派生**：派生自 F702 v2.2 spec（§三 FC4(D6–D8)、§七红线、§二 J8）。

## 一、契约 7 项（P4 派生）

| 项 | 内容 |
|---|---|
| **角色 / 边界** | 面-D leader 门后落地渲染消费与集群树。**可写白名单**：`subagentState.ts`（T-render-sub）、`turnConvergenceSentinel.ts`（T-render-sentinel）、`useChildSessions.ts`/`api/agent.ts`/`routes/agents/index.ts`（T-render-hooks）、`public/schema` 子树契约（D7 若改，经 Geass s0601）；门后承接 1-01d（renderer onboarding，renderer 域）。**禁写**：`EurekaAgentService.ts`/`OpenCodeKernelManager.ts`/`u0_http_bridge.py`/`u0_kernel_adapter.py`/`session/**`（面-B）、`builtin_tools`/子代理模块0（面-C）、module12 本体（面-E）、public 直改。 |
| **交付物** | D6 注入 canonical terminal→状态机进 terminal（非 settling），runId 门，生产 caller 存在；D7 集群树批量/增量无 256/2s 截断、事件→全量重扫消除；D8 哨兵单会话/订阅 ≤374B、无假终态。 |
| **消费者** | 面-E（测量 UI 可达性/座签）、主线程（G2）、cherry 用户。 |
| **验收（面闭合判据）** | 原子全闭合 AND 接口按版本交付（canonical terminal / 子树契约 / busy 接口）。原子 = FC4 的 D6/D7/D8。 |
| **失败回退** | D6→legacy 分支；D7→256 BFS（记录成本）；D8→全表 busy（记录成本）。 |
| **拓扑依赖** | 上游：面-B canonical terminal（D6←A2/A3）、busy（D8←C1）、子树契约（D7 s0601）。面内：D6/D8 文件级隔离可并行；D7 文件级独立。下游：面-E。 |
| **成本窗口** | D6/D7/D8 聚合 ≈0.6 活日；renderer-browser 2048MB 永久例外（人类 2026-11-16，仍需 avail≥6144MB）；单案 ≤120s、整轮 ≤300s。 |

## 二、面不变量

- **INV-D-R1（单一真相源）**：渲染层只投影 canonical 状态，不写第二真相（J8）。
- **INV-D-R2（runId 门）**：旧 run 不封新 run；注入 canonical terminal → 进 terminal 而非 settling（D6）。
- **INV-D-R3（BFS 可控）**：目标深度不因 256 节点/2s 预算截断；事件不触发全量重扫（D7）。
- **INV-D-R4（哨兵定向）**：哨兵单会话或订阅，不用全表 busy；无假终态（D8）。

## 三、面闭合判据（FC(S_f) ∪ 面级）

- 原子：FC4 的 D6/D7/D8。
- 面级：**原子全闭合 AND 接口按版本交付（canonical terminal / 子树契约 / busy 接口）**。

## 四、面接口契约

| 接口 | 提供方 | 消费方 | 版本 / 冻结 |
|---|---|---|---|
| canonical terminal（A2/A3） | 面-B | 面-D（D6） | R15 收口版本（B2） |
| busy（C1） | 面-B | 面-D（D8） | 定向 busy 接口 |
| 子树契约（D7） | 面-D | 面-D（D7）/ 模块12 | 若改 public → s0601 |

## 五、面红线

- 不直改 public（D7 子树契约走 s0601）。
- 不写 cherry-main/session/bridge（面-B 写面）；不写 module12 本体（面-E）。
- 不用全表 busy / 256 截断冒充达标。
- renderer 2048MB 例外须审批并记录实际 RSS。
- `BLOCKED/UNDECIDABLE` 不得写成 PASS。

## 六、面人裁点（真 `[V]`）

- **D7 子树契约变更**（s0601 + Geass）。
- **D6 生产接线点**（若越 R15 Q-1 已列文件 → 闸门包）。
- **renderer 2048MB 例外**（须审批引用）。

## 六bis、人裁结果（人类 2026-11-26）

| 项 | 裁决 | 落地 |
|---|---|---|
| **U-1 D6 生产接线点** | **A** = 接 `AgentChat.tsx` 既有 `ingestMadokaStatus/ingestBlockStatus` 收口点 | 已接线（`runHygienePass` 自愈反查 `.then` 区段 +1 行 `probeCanonicalTerminalIngest`，走既有 `window.api.agentSessionStream.getKernelSessionState`，未新建通道）；生产 caller 静态扫描命中；正式两跑 `BLOCKED(resource_avail_low)` 待资源恢复 |
| **U-2 D8 字节口径** | **A** = 按「renderer 消费层 + N 无关」判满足；752B 记口径残差（395B 为核原生裸帧） | D8 字节项判 PASS（口径裁定）；bridge V2 视图 ≈752B 记残差 |
| **U-3 装置与 2048 门** | **A** = 纯逻辑套件（无 React/DOM）用 jsdom `renderer` project 属合法；2048 例外登记扩展至此类（记录实际 RSS + 审批引用） | 面内登记；`AGENTS §4.16` 正文补充建议由主线程/人类落地（本面不擅自改根 AGENTS） |
| **U-4 写权登记** | **A** = append-only 补登记 | 已落 `cherry-write-surface.md` **V 组**（逐文件列名）+ 头部批注 |
| **U-6 B5/G20 归属（2026-11-26）** | **A** = 扩大面-D 写面，面-D 修 | F1 BLOCKED(ui_unreachable) 证实：renderer 将 `message.assistant`/`part.text` 物化成 `unknown` 空块 + 新会话订阅竞态。已扩 `cherry-write-surface.md` **W 组**（`AiSdkToChunkAdapter.ts` + `AgentSessionMessages.tsx`）；面-D 委派中层修 renderer，上游 A3/D5/A4 面-B 协同 |
| **U-7 B5/G20 面-B 越面修（2026-11-26）** | **A** = 授权面-D 越面修面-B | 实测 renderer 物化正确（W 组**零改动**），真根因在面-B：① `EurekaAgentService.ts:2372 isTurnComplete` 不认 terminal-bearing compat `session.idle`（H2 不 settle）；② `u0_http_bridge.py:8596` 桥 A3 `_DurableTextMapper` 文本帧在 `_bp3_forward` 假时被抑制（H1 文本空）。面-D 委派中层修此两处 + F1 复测 |

## 七、三段交接（强制）

- **(1) 工程过程**：派生自 spec §三/§七/§二 + topology §三 D6–D8/§六 + tasks + checklist FC4。
- **(2) 交接状态**：`未闭合`（待独立复核/终裁）——三叶证据均齐：D6 正式两跑 PASS（`run-20261126T120259Z` GREEN 19/19 / RED 4/4 / D6.1–D6.5）；D7 过程 PASS；D8 实质 PASS（U-2=A 口径）。四项人裁 U-1..U-4 已落地（§六bis）。
- **(3) 最终结果**：契约 7 项+不变量+判据+接口+红线+人裁点在案；执行证据 `test_reports/f702/d/d{6,7,8}/**`；接续 = ① 人类终裁 D6/D7/D8 + CP-D-render；② 主线程落地 `AGENTS §4.8/§4.16` 对齐 U-3=A；③ 新裁点 U-5（D6 wiring 的 jsdom 覆盖范围，见 face-checklist §八）。

## 八、变更区（append-only）

> v0（2026-11-24）：新建面-D 渲染消费（D6/D7/D8 从原面-B 拆出）。
> v1（2026-11-26）：门后首波执行；新增 4 项待裁（U-1 D6 接线 / U-2 D8 字节口径 / U-3 装置+2048 门 / U-4 写权登记）。契约 7 项与不变量未改。
> v2（2026-11-27）：U-7 越面修落地（中层 B5/G20 面-B 修复组）——H1 `_resolve_run_start_seq` monotonic max；H2 `isTurnComplete` 认 durable terminal 并排除 native-pump 合成早投影；通道 A 红先证 + 通道 B F1 复测 3/3 PASS（`test_reports/f702/f/f1fix/run-20261127T004247Z/adapter7`，hard manifest ok）。verdict `待独立复核`；残差：F1 21/21 未跑、全局 submission ledger 缺口隔离绕过、kernel lag 重启缓解。
> v3（2026-11-27）：F1 全量 21/21 复跑 **PASS**（`test_reports/f702/f/f1fix/run-20261126T171856Z/full21/**`；attempted 21 / visible 21 / settled 21 / skipped 0；first p50 1544.7 / p95 3064.0ms；done p50 3148.3 / p95 4840.1ms；`f702_f1` hard manifest ok）。v2 的「F1 21/21 未跑」残差已闭；其余残差（ledger 缺口隔离、kernel lag 缓解、KB-2b）保留。verdict `待独立复核`。
