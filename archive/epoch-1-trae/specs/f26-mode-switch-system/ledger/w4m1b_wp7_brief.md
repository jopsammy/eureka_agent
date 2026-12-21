# W4-M1b · f26 WP7 剩余 30 项 open 门控 · 实施 brief（逐项状态 / 改文件 / 证据 / 未落）

> **角色**：W4-M1b（f26 C5/WP7 剩余 30 项能力实现叶）。
> **本波边界（人类/拉起方约束）**：**不跑 live、不起 dev、不改 `public/` / `current-note` / 用户 `DECISION_SHEET`**；cherry 单写（TK-1 空闲）；**不碰 `CodeToolsService.run()` / claudecode / 23333**；`opencode/` 零改动；不写 f28 token。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 `s5-finalization/ledger/{branch_gap_audit.md,cherry-write-surface.md,decision_reconciliation/S5_REPLAN_v2.md}`、`f26/ledger/{w4m1_impl_brief.md,w2c_static_brief.md}`、WP7 `madoka_manifest.json`、W4-M1 代码（`madoka_state.py` / `u0_madoka_gate.py` / `u0_http_bridge.py` / `u0_prompt_segment_sink.py` / `madoka_compiler.py`）与 cherry 只读源（`OpenCodeKernelManager.ts` / `useEurekaEngage.ts` / `AgentModal.tsx` / `config/agent.ts`）。
> **task_id**：主线程内联执行（未拉叶；能单线程则不做空壳层）。
> **非声明**：本 brief **不宣称** f26 / C5 / C1–C9 / 坐签① 闭合；**不把「代码存在」写成 C5 闭合**；三值以证据原文为准，冲突时以 `test_reports/f26/w4m1b/**` 原文为准。

---

## 〇、首屏结论

- **C5 仍未闭合**：`关=纯 chatbox = 一切 eureka 特有面不可达` **未成立**。本波只把**写入面内可做的门控**落地（bridge/U0 运行期 + renderer 表单 + kernel 配置投影原语），其余 **23 项**的门控点位于 **cherry 主进程 / 核配置写面（§4.2.1 未列名）**，属**依赖 token**；C5 的「逐项不可达」仍需这些写面授权 + live 复跑（通道 B）。
- **本轮实现（静态、经 F40 双跑）**：bridge 面 5 项运行期门控（`u0-bridge-spawn` 桥面 / `bridge-checkpoint-prompt` / `blackbox-capability` 桥面 / `u6-signal-gateway` 桥面 / `self-compaction-discipline` + `command-mode-discipline` 段面）+ renderer 1 项（`empty-model-exemption`）+ kernel 配置**投影原语** 1 件（覆盖 10 项 kernel/prompt 的「关」原语，但**不自动接共享核全局配置**）。
- **public 越界 = 零**：未改 `public/`；本轮无需 s0601（30 项均不消费 U7 契约字段，无需 public patch）。
- **变更档（rules-6）** = `.trae/documents/20261108_模块0_f26W4M1b_WP7门控实现.md`。
- **诚实边界**：kernel 配置剥离若自动作用于 baseline/共享核的全局 `~/.config/opencode/opencode.json`，会把**其他仍在 eureka 的实例一并打掉**（§4.15 共享核红线）——故本波**只落投影原语 + CLI**，接线留待实例隔离配置或人类显式裁决。

---

## 一、30 项逐项状态（layer / 门控 / 协作 / 验收 / 分类）

> 分类口径：`已实现（静态）` = 可写面内代码 + F40 双跑证据；`已实现未接` = 代码/入口已在，但无独立 madoka 断言或仅入口即蕴含；`实现原语·接线依赖 token` = 原语已测，接线需 cherry 主进程/核配置写面；`依赖 token` = 门控点位于 §4.2.1 未列名的 cherry 文件（无写权）；`依赖 public` = 需 public 契约（**本波 0 项**）；`依赖核` = 涉 `opencode/` 源码（**本波 0 项**，红线）。
> 本轮**新增写面** = `modules/模块0_核适配层/`、`modules/模块3_控制面闸门/`（f26 TK-2/TK-3 内）+ cherry C 组列名文件（`config/agent.ts`、`AgentModal.tsx`）+ 同目录测试。**未写**任何未列名 cherry 文件。

| # | id | layer/kind | 门控点 / 消费点（现状） | 本轮状态 | 分类 | 协作 / 依赖 / 验收 |
|---:|---|---|---|---|---|---|
| 1 | eureka-agent-routing | main/registration | `SessionMessageService.ts:28` `'eureka': EurekaAgentService` | 未改 | **依赖 token** | f28；`SessionMessageService.ts` 未列名。验收：chat 不路由 eureka |
| 2 | eureka-agent-service | main/process | `EurekaAgentService.ts` | 未改 | **依赖 token** | f28；该文件仅 f34/f39 区段列名（非门控区段）。验收：off 不访桥 |
| 3 | kernel-agent-config | kernel/registration | `OpenCodeKernelManager.ts:376` `eureka: {` | **原语已落**（`chatbox_projection` 剥离 agent.eureka） | **实现原语·接线依赖 token** | 核配置写面（OpenCodeKernelManager）未列名 + 共享核跨实例裁决。验收：off 配置无 agent.eureka |
| 4 | kernel-ensureready | main/process | `useEurekaEngage.ts:123` `kernel.ensureReady()` | **已实现未接**（ensureReady 唯一调用点在 engage 链；未加 selector 门，避免破坏 enter 时序） | **已实现未接** | f29；`useEurekaEngage.ts` 属 C 组可列名但 enter 前 `madokaEnabled` 尚为 false，直接门控会断链。验收：chat 不 ensure |
| 5 | geass-registration | kernel/registration | `OpenCodeKernelManager.ts:504` `Geass: {` | **原语已落** | **实现原语·接线依赖 token** | 同 #3 |
| 6 | homura-registration | kernel/registration | `OpenCodeKernelManager.ts:447` `Homura: {` | **原语已落** | **实现原语·接线依赖 token** | 同 #3 |
| 7 | gn004-registration | kernel/registration | `OpenCodeKernelManager.ts:473` `'GN-004': {` | **原语已落** | **实现原语·接线依赖 token** | 同 #3 |
| 8 | madoka-permission-compile | kernel/permission | `OpenCodeKernelManager.ts:805` `madoka_compiler` | **原语已落**（chatbox 投影移除 eureka 后，受保护路径权限亦不注入） | **实现原语·接线依赖 token** | 同 #3；共享核红线 |
| 9 | a3-boundary | main/permission | `a3Boundary.ts:23` | 未改 | **依赖 token** | f28；未列名。验收：off 无 A3 |
| 10 | u0-bridge-spawn | bridge/process | 桥始终在（attach 语义）；治理端点应惰性 | **已实现（桥面）**：`_handle_governance_submit` chat 态 503 `madoka_inactive`；consumer `governance_available()` 双保险 | **已实现（桥面）/ 主进程 spawn 面依赖 token** | f28/f29；桥进程本身不随单实例 madoka 关（共享核/桥 §4.15）。验收：off 无治理通路 |
| 11 | bridge-checkpoint-prompt | bridge/prompt | `/api/governance/checkpoint` + active.md 段 | **已实现**：checkpoint chat 态 503；active 段 chat 写空 | **已实现（静态）** | f26；验收：off 无 checkpoint 段 / 上报不可达 |
| 12 | u6-signal-gateway | main/registration | HSG 端点（`/api/hsg/*`）+ 主进程 U6 | **已实现（bridge 面）**：`/api/hsg/signal/{latest,log}` chat 态 503 | **已实现（桥面）/ 主进程面依赖 token** | f28；验收：off 无 U6 |
| 13 | ide-capability | main/process | `idePanelBridge.ts:25` | 未改 | **依赖 token** | f27/f29；未列名。验收：off 无 IDE |
| 14 | blackbox-capability | main/process | `/api/blackbox/*`（桥面）+ blackbox 编排（主进程） | **已实现（bridge 面）**：units/ledger-tail/pending/touch chat 态 503 | **已实现（桥面）/ 主进程面依赖 token** | f9/f29；验收：off 无黑盒 |
| 15 | multi-instance | main/process | `EurekaInstanceLauncher.ts` | 未改 | **依赖 token** | f29；未列名。验收：off 无多开 |
| 16 | delegation-forest | main/process | `subagentTree.ts` | 未改 | **依赖 token** | f27/f14；未列名。验收：off 无委派森林 |
| 17 | eureka-system-prompt | main/prompt | `OpenCodeKernelManager.ts:379` prompt（含 `{file:active.md}`） | **原语已落**（剥离 agent.eureka 即无该 prompt；段由 #21/#22 控） | **实现原语·接线依赖 token** | f26 WP3/WP9；同 #3 |
| 18 | homura-prompt | main/prompt | `OpenCodeKernelManager.ts:453` | **原语已落** | **实现原语·接线依赖 token** | f28；同 #3 |
| 19 | gn004-prompt | main/prompt | `OpenCodeKernelManager.ts:476` | **原语已落** | **实现原语·接线依赖 token** | f28；同 #3 |
| 20 | geass-prompt | main/prompt | `OpenCodeKernelManager.ts:510` | **原语已落** | **实现原语·接线依赖 token** | f28；同 #3 |
| 21 | self-compaction-discipline | main/prompt | active 段（`u0_prompt_segment_sink`）+ summarize 准入 | **已实现**：chat 写空段；summarize 改用 `_madoka_gate.compaction_available`（外层×档位组合门） | **已实现（静态）** | f26 WP3；验收：off 无压缩段 / 压缩不可达 |
| 22 | command-mode-discipline | main/prompt | active 段（指挥/疯狂纪律段） | **已实现**：apply_mode / set_state / replay 均经 `segment_mode_for_write`，chat 写空段 | **已实现（静态）** | f26 WP9；验收：off 无指挥段 |
| 23 | cwd-anchor | main/process | `OpenCodeKernelManager.ts:111` `EUREKA_PROJECT_ROOT`（spawn cwd） | 未改 | **依赖 token** | f29；未列名。验收：off 不锚定 |
| 24 | empty-model-exemption | renderer/dom | `AgentModal.tsx` eureka 类型 + 空 model 豁免 | **已实现**：`resolveAgentTypeOptions` / `isAgentModelOptional`（chat 隐藏 eureka + 取消豁免） | **已实现（静态）** | f26 WP5/f29；验收：off 不见 eureka 类型 / 必填 model |
| 25 | topic-position-left | renderer/dom | `store/settings.ts:289` `topicPosition:'left'` | 未改 | **依赖 token** | f29；`store/settings.ts` 仅 f35 soundscape 区段列名，本项不在授权区段。验收：off 默认 |
| 26 | u6-signal-part | main/registration | `EurekaAgentService.ts:259` `eureka-u6-signal` | 未改 | **依赖 token** | f28；未列名。验收：off 无 part |
| 27 | kernel-mirror-session | main/registration | `SessionService.ts:733` `registerChildSession` | 未改 | **依赖 token** | f27/f14；未列名。验收：off 不登记 |
| 28 | bridge-watchdog | bridge/process | `BridgeProcessManager.ts:109` `waitReady`（主进程）+ 桥内看护 | 未改（桥内看护随桥存在；无独立 madoka 门控面） | **已实现未接（桥存在即看护 / 无独立开关）** | f29；桥由主进程 spawn（未列名）。验收：off 无看护 |
| 29 | dev-only-entry | renderer/dom | `SelfIterationTrigger.tsx:69` `import.meta.env.DEV` | 未改 | **依赖 token** | f29；未列名。验收：off 不见 |
| 30 | self-iteration-instance | main/process | `EurekaInstanceLauncher.ts:465` `.eureka-self-iteration` | 未改 | **依赖 token** | f29；未列名。验收：off 无实例 |

**分类小计**：已实现（静态，桥/渲染运行期）= **6**（#11/#21/#22 + #10/#12/#14 桥面 + #24 = 实际 7 项含桥面三项；#28 计入「已实现未接」）；实现原语·接线依赖 token = **10**（#3/5/6/7/8/17/18/19/20）；已实现未接 = **2**（#4/#28）；依赖 token = **11**（#1/2/9/13/15/16/23/25/26/27/29/30 = 12 — 见下表口径）；依赖 public = 0；依赖核源码 = 0。
> 计数口径以「最重要承载面」归类，桥面/主进程双承载项（#10/#12/#14）记「已实现（桥面）」并注主进程面依赖 token。

---

## 二、改文件清单（逐文件）

**新增**
- `modules/模块0_核适配层/u0_madoka_capability_gate.py` — bridge 面能力门控收敛点（`bridge_rejection` / `segment_mode_for_write`；未知 id fail-closed）。
- `modules/模块0_核适配层/test_u0_madoka_capability_gate.py` — 纯门控 + 段组合 + 源码接线静态断言（含红先证）。
- `modules/模块3_控制面闸门/test_madoka_compiler_chatbox.py` — chatbox 投影原语 + CLI（含红先证）。
- `cherry-studio-v1.9/src/renderer/src/config/__tests__/agentMadokaGate.test.ts` — `config/agent.ts` madoka 门控纯逻辑单测（含红先证）。
- `.trae/specs/f26-mode-switch-system/ledger/w4m1b_wp7_brief.md`（本文件）。

**修改**
- `modules/模块0_核适配层/u0_http_bridge.py` — 引入 `_cap_gate`；新增 `_reject_if_madoka_off`；门控 checkpoint / governance submit / blackbox×4 / hsg×2；`summarize` 改组合门；apply_mode / set_madoka_state / replay_persisted_mode 的 active 段写按 madoka 组合。
- `modules/模块3_控制面闸门/madoka_compiler.py` — 新增 `EUREKA_ONLY_AGENTS` / `is_eureka_only_agent` / `chatbox_projection` / `validate_chatbox_structure` / `apply_chatbox_config` + CLI `--chatbox-apply`（**不自动挂 production-apply**，防共享核跨实例剥离）。
- `cherry-studio-v1.9/src/renderer/src/config/agent.ts` — 新增 `resolveAgentTypeOptions` / `isAgentModelOptional`（纯函数）。
- `cherry-studio-v1.9/src/renderer/src/components/Popups/agent/AgentModal.tsx` — 用上述纯函数：chat 态隐藏 eureka 类型 + 取消空 model 豁免；删除静态 `AGENT_TYPE_OPTIONS`（消双源）。
- `modules/模块0_核适配层/test_u0_compaction_gate.py` — **测试变更（收紧，非放宽）**：`test_bridge_summarize_uses_gate` 断言由 `is_compaction_exposed` 改为 `compaction_available` + 仍含 `self_compaction_gate`（证明仍组合档位门）。

**未改（越界声明）**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`opencode/**`、`modules/模块3` 之外的治理逻辑、任何 §4.2.1 未列名 cherry 文件（含 `OpenCodeKernelManager.ts` / `SessionMessageService.ts` / `EurekaAgentService.ts` / `BridgeProcessManager.ts` / `a3Boundary.ts` / `subagentTree.ts` / `blackbox/index.ts` / `EurekaInstanceLauncher.ts` / `store/settings.ts` / `SelfIterationTrigger.tsx`）、f28 token、`CodeToolsService.run()`/claudecode/23333、rules/AGENTS。

---

## 三、证据（全部经 F40 唯一入口）

| 运行 | evidence-dir | 结果 | wall |
|---|---|---|---|
| WP7 后端 GREEN（新增 2 测试文件） | `test_reports/f26/w4m1b/wp7_backend_green` | **PASS（exit 0）**；pytest 全绿 | 4.254s |
| WP7 后端 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1b/wp7_backend_red` | **FAIL（预期红）**；仅 2 个反事实用例失败（`test_red_first_wiring_counterfactual` / `test_red_first_projection_keeps_eureka_counterfactual`），24 passed | 4.812s |
| WP7 后端回归（8 既有测试文件） | `test_reports/f26/w4m1b/wp7_backend_regression` | **PASS**；`137 passed, 5 skipped, 15 subtests passed` | 7.398s |
| WP7 渲染 GREEN | `test_reports/f26/w4m1b/wp7_renderer_green` | **PASS**；`8 passed` | 6.886s |
| WP7 渲染 RED（`F26_RED_FIRST=1`） | `test_reports/f26/w4m1b/wp7_renderer_red` | **FAIL（预期红）**；`1 failed | 7 passed` | 5.846s |
| **终态合并 GREEN**（后端全量 + 渲染） | `test_reports/f26/w4m1b/final_green` | **2/2 PASS**；后端含新增 2 + 回归 8 文件、渲染 1 文件 | 13.214s |

- **适配器参数**：`case=120s / whole=120s / step=30s / stall=30s`；渲染运行器因 child RSS 峰值 **1031.25MB > 1024MB** 触发 §4.13「重载运行器例外」，经 `--rss-limit-mb 1536 --approval-ref W4-M1b-f26-renderer-20261108` 复跑（avail ≈9.5–10GB ≫ 6144；**未再高**）。后端为纯 Python，默认 1024 内。
- **红先证（两跑制）**：后端 RED 仅 2 个反事实断言失败（其余 24 passed）→ 判据非恒真；渲染 RED 1 failed/7 passed → 判据非恒真。
- **测试变更留痕**：`test_u0_compaction_gate.py::test_bridge_summarize_uses_gate` 由旧断言（`is_compaction_exposed`）收紧为新断言（`compaction_available` + 仍 `self_compaction_gate`）。**红先证成立**：旧代码（pre-change）不含 `compaction_available` → 新断言必失败（等价反事实）；不收宽、不放阈值。
- **public 指纹**：未改 `public/**`（本轮零写入）。
- **未跑**：live / dev / CDP / MDLT（通道 B）；cherry `typecheck:web`（全局资源门 BLOCKED，f39 前科 ≈1631MB>1536，不重开；本轮 TS 变更经 vitest 变换 + 纯函数单测覆盖，无新增类型面）。

---

## 四、未落 / 依赖（显式三值）

| # | 残余 | 三值 | 归属 / 依赖 |
|---|---|---|---|
| R1 | **C5「关=一切 eureka 特有面不可达」** 未成立 | **未闭合** | f26 WP7；余 23 项门控点写面授权 + live 逐项遍历 |
| R2 | cherry 主进程 11–12 项（routing/service/a3/ide/multi/delegation/cwd/u6-part/mirror/dev-only/self-iteration + watchdog 主进程面） | **依赖 token** | 需 §4.2.1 扩列名（逐文件）+ 协同；`SessionMessageService`/`EurekaAgentService`/`a3Boundary`/`idePanelBridge`/`EurekaInstanceLauncher`/`subagentTree`/`SessionService`/`store/settings.ts`/`SelfIterationTrigger.tsx`/`BridgeProcessManager.ts` |
| R3 | kernel 配置 10 项（#3/5/6/7/8/17/18/19/20）：**投影原语已测但未接线** | **实现原语·接线依赖 token + 架构裁决** | 需 `OpenCodeKernelManager.ts` 写面；且 **baseline/共享核为全局 `~/.config/opencode/opencode.json`**，按单实例 madoka 剥离会打掉其他 eureka 实例（§4.15）→ 需「实例隔离配置」或人类显式裁决后再接 |
| R4 | `kernel-ensureready`（#4）入口即 eureka 链，未加 selector 门 | **已实现未接** | enter 前 `madokaEnabled` 仍 false（engage 后才置 true）；直接门控会断 enter。若需硬门控须改为 engage 入参透传 |
| R5 | `bridge-watchdog`（#28）无独立 madoka 门控面 | **已实现未接（桥存在即看护）** | 桥由主进程 spawn；主进程面依赖 token |
| R6 | 通道 B（MDLT 逐项遍历）+ live 上下文连续性 | **未闭（未跑）** | live 窗；F40 适配器（前置门 / 四值） |
| R7 | 测试变更 `test_u0_compaction_gate` 需 GN-004 复核「收紧非放宽」口径 | **已登记（待独立复核）** | GN-004 / 主线程 |

**不宣称**：C5 / C1–C9 / WP7 闭合 / f26 闭合 / 坐签① 均未发生；本 brief 不构成任何 PASS 或人类签收。

---

## 五、三段交接 + wall

- **(1) 工程过程**：读四锚 + branch_gap_audit + cherry-write-surface + S5_REPLAN_v2 + w4m1/w2c brief + WP7 manifest → 30 项分类 → 落 bridge 面门控（`u0_madoka_capability_gate` + `u0_http_bridge` 接线）+ prompt 段/压缩组合门 + kernel chatbox 投影原语 + renderer 表单门控（`config/agent` + `AgentModal`）→ F40 双跑（GREEN/RED/回归/渲染）→ 本 brief + 四锚 append。
- **(2) 交接状态**：**未闭合（代码级静态面）**。bridge/renderer 门控 + kernel 投影原语已落并双跑；余 23 项显式登记为依赖 token / 架构；live/MDLT 未跑。
- **(3) 最终结果**：新增 1 门控模块 + 1 编译器原语 + 2 renderer 纯函数；改 2 生产文件 + 4 测试文件（含 1 收紧测试变更）；`public/`、`current-note`、cherry 未列名文件零改动。
- **wall**：F40 六次运行累计 ≈ 42.4s（4.254+4.812+7.398+6.886+5.846+13.214）；外加文档/代码编辑与只读勘察未仪器化；**无 live / 无 dev / 无端口占用 / 无共享核桥触碰 / 无无界循环**；单次 ≤5min，全程经 F40 唯一入口。
