---
timestamp: "2026-10-23 07:12:00"
issue_id: "模块0-20261023-R02"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/contract.md"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/fixtures.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/dom_anchors.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R0RedH3Origin.r0red.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/R0RedH2Terminate.r0red.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/__tests__/R0RedF1Finish.r0red.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R0RedF2ClickV103.r0red.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R0RedF4ParentSurface.r0red.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
  - "d:/eureka_agent/test_reports/f27/red/run_r0_red.py"
affected_modules: ["模块0", "模块8"]
---

# R0-2 · V10.3 + H1~H4 当前代码必红基线（RED）

> **性质**：R0-2 叶交付物（W1-β / G0 组）。只做「契约期望 vs 当前实现」的必红断言与可复跑证据；
> **不改生产代码、不改 `public/`、不启 dev/核/桥、不跑 MDLT、不连 4093/8770/9333**。
> **本文件不自称闭合**；GN-004 独立审查由 G0 / 主线程按闸门拉起。

## 1. 元信息

| 项 | 值 |
|---|---|
| 任务 | W1-β / G0 / R0-2：旧 F1/F2/F4、F3/F4、H2/H3 相关路径改写为当前代码必红断言 |
| 日期 | 2026-10-23 |
| 输入契约 | `test_reports/f27/v10_3_contract/contract.md`（R0-1 定稿）、`fixtures.json`（71 条）、`dom_anchors.json`（51 条） |
| 输入裁决/计划 | `20261023_模块0_V10.3冻结与W1β波次重排.md` §五/§十；`redesign/audit/merged_plan.md` §1.2/§1.3/§1.4；`f27-agent-cluster-tree/checklist.md`（旧 F4 行） |
| 运行环境 | `renderer-browser`（Vitest 3.2.4 + Playwright Chromium，headless）；`node.exe v24.18.0` |
| 生产改动 | **0**（见 §6 哈希/mtime 取证） |
| 测试基础设施改动 | **1 处**：`cherry-studio-v1.9/vitest.config.ts` 的 `renderer-browser.test.include` **追加 5 个新测试文件**（见 §5）；不改任何断言/阈值/生产模块 |
| 闭合状态 | **未闭合**（RED 基线交付；R0-3 / GN-004 / 人类门未完成） |

## 2. 用例矩阵（24 条 RED）

> 所有用例名前缀 `R0RED-`；每条均含真实 `expect(...)`，失败形态 = `AssertionError`。
> 复跑键：`python D:\eureka_agent\test_reports\f27\red\run_r0_red.py <key>`（`h3/h2/f1/f2/f4/all`）。

### 2.1 H3=D / CORE-C1 因果原点（日志 `logs/red_h3.log`，key=`h3`）

| RED id | fixture id | 目标文件:行 | 断言要点 | 当前实际 | 期望 |
|---|---|---|---|---|---|
| R0RED-CORE-C1-01 | F-CORE-C1-ORIGIN-INHERIT-01 | `clusterTree.ts:63-75`（`ClusterTreeNodeVM` 九字段）、`:107-115`（`BuildClusterTreeInput`）、`:225-239`（节点构造） | 父子/后代 `originInputId` = `msg_root_001`；`originSource` = `root_input`/`spawn_inherited`；`newTurn=false`；无 `turnKey` | `originInputId=undefined`、`originSource=undefined` | 继承原点 + 来源正确 |
| R0RED-CORE-C1-02 | F-CORE-C1-MISSING-UNASSIGNED-01 | 同上 | 无根输入证据：`originInputId=null` + `originSource='unassigned'`，不得伪造 | `undefined` / `undefined` | `null` / `unassigned` |
| R0RED-CORE-C1-03 | F-CORE-C1-ROOT-SYNTH-01 | `clusterTree.ts:107-115`（无 synthetic 输入面）、`:225-239` | root synthetic 继承原点、`syntheticContinuation=true`、`newTurn=false`；子节点不得 synthetic | 字段全部缺失 | 见 fixture |
| R0RED-CORE-C1-04 | F-CORE-C1-ROOT-SYNTH-NEW-TURN-NEG-01 | 同上 | synthetic 不得新建原点（R-10）、不得 `newTurn=true` | `originInputId=undefined` | 保持 `msg_root_001`、`newTurn=false` |

### 2.2 H1=A / H2=E（CORE-C2 原子帧 / CORE-C3 回执）（日志 `logs/red_h2.log`，key=`h2`）

| RED id | fixture id | 目标文件:行 | 断言要点 | 当前实际 | 期望 |
|---|---|---|---|---|---|
| R0RED-CORE-C2-01 | F-CORE-C2-SENDPARENT-NEG-01 | `useClusterTreeActions.ts:66-71`（导出面）、`:122-133`（实现） | 动作面 key 不含 `sendParentMessage`/`clusterSendParentMessage`，且无 `/parent_?message/i` 键 | `['terminateNode','sendParentMessage']` | `['terminateNode']` |
| R0RED-CORE-C2-02 | F-CORE-C2-NOTE-TAGS-SAME-FRAME-01 | `useClusterTreeActions.ts:104-120`（`:107` 调用） | **同一 IPC 调用**携带 `note/tags/reason_code/reason_text/atomic:true/frameId/transactionId/idempotencyKey`（Y-1：理由字段 snake 规范名；frame 的 `idempotencyKey` 保持 camelCase） | 仅位置参数 `('id','scope','actor')`，无对象载荷 | 同帧结构化载荷 |
| R0RED-CORE-C3-01 | F-CORE-C3-FULL-RECEIPT-01 | `useClusterTreeActions.ts:51-57`（`ClusterTerminateResult`）、`:107` | 结果含 `receipt`：`receiptId/frameId/idempotency_key/actor/cause/confirmedAt/evidence≥2/scope/affected/delivery/terminal_irreversible`（Y-5：回执含 `idempotency_key`） | `receipt=undefined` | 完整回执 |
| R0RED-CORE-C3-02 | F-CORE-C3-ZERO-SIDE-EFFECTS-01 | 同 C3-01 | `receipt.delivery='tool_result'`、`user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0`、`parent_user_msg_diff=0`、`parent_turn_state='continued'` | `receipt=undefined` | 零副作用回执 |
| R0RED-CORE-C3-03 | F-CORE-C3-ACTOR-CAUSE-01 | 同 C3-01 | 人类终止 `receipt.actor='human'`、`receipt.cause='human_terminated'` | `receipt=undefined` | `human` / `human_terminated` |
| R0RED-CORE-C2-03 | F-CORE-C2-HUMAN-ABORTED-NEG-01（H1=A） | `useClusterTreeActions.ts:110-116`（`reconcileTerminalFromAction(...,'human_aborted')`）；`subagentState.ts:659-685` | 人类终止后 registry `state='cancelled'` | `state='failed'` | `state='cancelled'` |
| R0RED-CORE-C2-04 | F-CORE-C2-HUMAN-ABORTED-NEG-01（H1=A） | 同上 | `cause='human_terminated'` 且 `failureKind !== 'human_aborted'` | `failed` + `failureKind='human_aborted'` | `cancelled` + `human_terminated` |

### 2.3 F1 状态真相（C1）（日志 `logs/red_f1.log`，key=`f1`）

| RED id | fixture id | 目标文件:行 | 断言要点 | 当前实际 | 期望 |
|---|---|---|---|---|---|
| R0RED-C1-01 | F-C1-FINISH-EVIDENCE-01 | `subagentCallbacks.ts:409-451`（`:417-426` 终态映射） | finish 缺省 `status` ⇒ 块 `unknown` | 块 `done` → 投影 `succeeded` | `unknown` |
| R0RED-C1-02 | F-C1-FINISH-EVIDENCE-01 | 同上 | finish `status='running'`（非完成证据）⇒ `unknown` | `done` | `unknown` |
| R0RED-C1-03 | F-C1-FINISH-EVIDENCE-01 | 同上 | 词表外 token（`已闭合`）⇒ `unknown`（禁止默认成功） | `done` | `unknown` |
| R0RED-C1-04 | F-C1-UNKNOWN-NOT-SUCCESS-NEG-01 | 同上 + `subagentState.ts:196-221` | 无 finish 证据时投影不得为 `succeeded` | `succeeded` | `unknown`（或非 succeeded） |

### 2.4 F2 点击语义 + V10.3 视觉（C6/C2）（日志 `logs/red_f2.log`，key=`f2`）

| RED id | fixture id | 目标文件:行 | 断言要点 | 当前实际 | 期望 |
|---|---|---|---|---|---|
| R0RED-C6-01 | F-C6-CLICK-FOCUS-CARD-01（R-20） | `ClusterTreePanel.tsx:55-70`（`onNavigate` 直通）、`ClusterTreeIso.tsx:379-385` | 点击节点 **不得** 触发 `onNavigate` | `onNavigate` 调用 1 次 | 0 次（聚焦+开卡） |
| R0RED-C6-02 | F-C6-CLICK-FOCUS-CARD-01 | 同上 | 点击后出现节点卡 `[data-panel="input"]` | `null` | 卡存在 |
| R0RED-C2-01 | F-C2-NO-LEGEND-GLYPH-01（DOM-CUBE-GRAMMAR） | `ClusterTreeIso.tsx` 全文件无 `data-state-grammar`（grep 0） | `body[data-state-grammar="material"]` | `null` | `material` |
| R0RED-C2-02 | F-C2-NO-LEGEND-GLYPH-01（P-DOM-LEGEND） | `ClusterTreeIso.tsx:346-362`（`:354-360` `LegendCube`） | 图例计数 = 0 | 1 | 0 |
| R0RED-C2-03 | F-C2-NO-LEGEND-GLYPH-01 | 同上 | 状态 glyph 计数 = 0（`[data-cluster-stat="legend"] [data-iso-state]`） | 5 | 0 |
| R0RED-C2-04 | F-C2-NO-LEGEND-GLYPH-01（P-DOM-MESSAGE-INPUT / R-01） | `ClusterTreeIso.tsx:311-320`（`data-cluster-message-input`） | 终止确认面父留言输入 = 0 | 1 | 0 |

### 2.5 F4 旧父 user 消息通道 = **违规证据**（日志 `logs/red_f4.log`，key=`f4`）

> ⚠️ **口径（契约 §1.3 / §7 G-25）**：旧 F4 以「父会话 kernel user 消息命中」判通过 —— **该判据已作废**。
> 本条只断言「终止新路径的父留言通道命中数 = 0」；**命中即违规证据（RED）**。
> 本报告与测试中**不存在**、也不得新增「父 user 消息命中 = 通过」的相反判据。

| RED id | fixture id | 目标文件:行 | 断言要点 | 当前实际 | 期望 |
|---|---|---|---|---|---|
| R0RED-F4-01 | F-CORE-C2-SENDPARENT-NEG-01（R-01） | `useClusterTreeActions.ts:122-131` | `sendParentMessage`/`clusterSendParentMessage`/`parent-message` 命中 = 0（去注释后） | 7 | 0 |
| R0RED-F4-02 | F-CORE-C1-CHILD-PARENT-PROMPT-NEG-01（R-02） | `EurekaAgentService.ts:5035-5087`（`:5058` `/prompt`） | 终止段 `sendClusterParentMessage`/`/api/session/*/prompt` = 0 | 3 | 0 |
| R0RED-F4-03 | F-CORE-C2-SENDPARENT-NEG-01（R-01/R-02） | `f34_eureka_guard.py:468-478`、`:750-796` | `send_parent_message`/`parent_notification_fallback` = 0 | 4 | 0 |

## 3. RED 批次汇总

**完整 RED 批次**（一次命令跑 5 文件）：`test_reports/f27/red/logs/red_batch_all.log`

**Y-1~Y-6 对齐后复跑（2026-10-23）**：`python test_reports/f27/red/run_r0_red.py all` → **5 failed (5) / 24 failed | 16 passed (40) / 24 AssertionError / 0 TypeError**，墙钟 **3.768s**，日志 = `logs/red_batch_all_after_yfix.log`（对齐前旧日志保留于 `logs/red_batch_all_pre_yfix.log`）。仅改字段名（`reasonCode/reasonText → reason_code/reason_text`、回执补 `idempotency_key`），断言语义与计数不变。

| 项 | 值 |
|---|---|
| 命令 | `node.exe node_modules/vitest/vitest.mjs run --project renderer-browser --reporter=verbose --no-color <5 files>` |
| exit | `1` |
| Test Files | **5 failed (5)** |
| Tests | **24 failed \| 16 passed (40)** |
| 墙钟 | **3.768s**（deadline 280s，远低于 §4.16 ≤5min） |
| 失败形态 | 24/24 均为 `AssertionError`（含 `expected undefined to be ...` / `expected 'done' to be 'unknown'` / `expected 'failed' to be 'cancelled'` 等） |
| L0 静态（附带取证） | `tsgo --noEmit -p tsconfig.web.json --composite false`（`typecheck:web` 同命令）**exit 0 / 0 error**（含 5 个新测试文件） |

逐文件：

| 批次 | exit | 文件 | Tests | 墙钟 | 日志 |
|---|---|---|---|---|---|
| h3 | 1 | R0RedH3Origin.r0red.test.ts | 4 failed / 4 passed | 2.554s | `logs/red_h3.log` |
| h2 | 1 | R0RedH2Terminate.r0red.test.tsx | 7 failed / 6 passed | 2.775s | `logs/red_h2.log` |
| f1 | 1 | R0RedF1Finish.r0red.test.ts | 4 failed / 2 passed | 2.659s | `logs/red_f1.log` |
| f2 | 1 | R0RedF2ClickV103.r0red.test.tsx | 6 failed / 3 passed | 2.968s | `logs/red_f2.log` |
| f4 | 1 | R0RedF4ParentSurface.r0red.test.ts | 3 failed / 1 passed | 2.508s | `logs/red_f4.log` |
| all | 1 | 5 files 合并 | 24 failed / 16 passed | 3.768s | `logs/red_batch_all.log` |

机器可读运行元信息：`test_reports/f27/red/logs/run_meta.json`。

## 4. 非恒真对照（GREEN）

做法：把 RED 断言抽成**同一组断言函数**，再对「本地契约合规夹具」运行；GREEN 通过 ⇒ 断言可被满足（非恒真），RED 失败 ⇒ 当前实现违约。**未修改生产代码**。

| GREEN id | 对照对象 | 结果 | 日志 |
|---|---|---|---|
| R0GREEN-CORE-C1-01..04 | 本地合规 VM（origin/synthetic 字段齐备） | 4 passed | `red_h3.log` |
| R0GREEN-CORE-C2-01（无父留言面）、C2-02（同帧载荷）、C3-01（完整回执）、C3-02（零副作用）、C3-03（actor/cause）、C2-03/04（human terminal） | 本地合规 actions/receipt/record | 6 passed | `red_h2.log` |
| R0GREEN-C1-01（unknown-not-success）、C1-02（显式 unknown 现有行为 guard） | 本地合规观测 / 现有行为 | 2 passed | `red_f1.log` |
| R0GREEN-C6-01（点击聚焦开卡）、C2-01（材质/零图例/零父留言输入） | 本地合规观测 | 2 passed | `red_f2.log` |
| R0GREEN-F4-01（零父留言通道） | 合规命中计数全 0 | 1 passed | `red_f4.log` |

**另有 1 条当前已满足的防回归 guard（不计入 RED）**：
`R0GREEN-C2-05 F-C2-RECT-ZERO-01` —— 生产节点内 `<rect>` 实测 0（`red_f2.log` 通过）。契约 `current_code_red=false`，保留为防回归锁定。

## 5. 测试文件清单与改动声明

新增测试（绝对路径）：

1. `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\__tests__\R0RedH3Origin.r0red.test.ts`
2. `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\__tests__\R0RedH2Terminate.r0red.test.tsx`
3. `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\callbacks\__tests__\R0RedF1Finish.r0red.test.ts`
4. `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\__tests__\R0RedF2ClickV103.r0red.test.tsx`
5. `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\__tests__\R0RedF4ParentSurface.r0red.test.ts`

新增证据/复跑：

6. `D:\eureka_agent\test_reports\f27\red\run_r0_red.py`（内建 deadline：单文件 240s / 合并 280s；无窗旗标 `0x08000000`）
7. `D:\eureka_agent\test_reports\f27\red\logs\red_*.log`（8 份：5 单批 + `red_batch_all.log` + `red_batch_all_pre_yfix.log` + `red_batch_all_after_yfix.log`）+ `logs/run_meta.json`

**Y-1~Y-6 字段名对齐（只改字段名，不改断言语义 / 被测实现 / 生产代码）**：
- `R0RedH2Terminate.r0red.test.tsx`：`TERMINATION` 与 `assertSameFramePayload` 的 `reasonCode`/`reasonText` → `reason_code`/`reason_text`（`reason` 未引入/未改名）。
- `assertFullReceipt` 增 `receipt.idempotency_key`（CORE-C3 必填）；`COMPLIANT_RECEIPT` 补 `idempotency_key`。
- frame 的 `frameId`/`transactionId`/`idempotencyKey` 保持 camelCase 不变。
- 其余 4 个测试文件无终态理由字段引用，未改动。

**唯一既有文件改动（测试基础设施）**：
`D:\eureka_agent\cherry-studio-v1.9\vitest.config.ts` —— 在 `renderer-browser.test.include` 数组**追加**下列 5 行（纯新增，未改任何既有条目）：

```ts
'src/renderer/src/services/subagent/__tests__/R0RedH3Origin.r0red.test.ts',
'src/renderer/src/pages/agents/hooks/__tests__/R0RedH2Terminate.r0red.test.tsx',
'src/renderer/src/services/messageStreaming/callbacks/__tests__/R0RedF1Finish.r0red.test.ts',
'src/renderer/src/pages/agents/components/__tests__/R0RedF2ClickV103.r0red.test.tsx',
'src/renderer/src/services/subagent/__tests__/R0RedF4ParentSurface.r0red.test.ts'
```

> 说明：`renderer-browser` include 是显式白名单；不登记则新测试不会被选中。该文件属测试基础设施，不是生产代码。
> 自动生成的失败截图目录（`__screenshots__/R0Red*`）为 vitest 产物，已在取证后清理；如需重看，复跑即重建。

## 6. 生产代码 diff = 0 取证

| 文件 | mtime | SHA256（前 16） |
|---|---|---|
| `clusterTree.ts` | 2026-10-22 01:00:40 | `b60b55684886831f` |
| `subagentState.ts` | 2026-10-22 00:29:09 | `9b54aa5779d878c0` |
| `subagentCallbacks.ts` | 2026-10-22 00:30:06 | `9ac916afc2c59a7b` |
| `useClusterTreeActions.ts` | 2026-10-21 23:51:44 | `cc1a063a1abe7c14` |
| `ClusterTreePanel.tsx` | 2026-10-21 21:11:38 | `bcf6a167737b14ab` |
| `ClusterTreeIso.tsx` | 2026-10-22 02:40:15 | `df631c9ebc00208d` |
| `ClusterTreeNode.tsx` | 2026-10-22 02:03:09 | `e0125ba1f904c170` |
| `EurekaAgentService.ts` | 2026-10-22 00:09:35 | `bd81583b15be8ff5` |
| `f34_eureka_guard.py` | 2026-10-22 02:37:50 | `80236825e8fd5c30` |

全部 mtime 早于本轮（2026-10-23 07:06 起）⇒ 生产文件零写入。仓库当前无 git 跟踪（`git status` 全 `??`、`git diff` 为空），故以 mtime + SHA256 + 文件清单为准。

## 7. 未覆盖 / 不可判定项（显式，不沉默）

| 项 | 状态 | 原因 / 缺什么 |
|---|---|---|
| F-C6 点击「320ms 聚焦动画」 | **未断言** | 静态 DOM/事件层无法机判动画时长；不编造。`navigateEmitted=false` + `cardOpened=true` + `selected` 已断言；320ms 需 R4 动画实现后以时间序列探针（通道 B）取证 |
| F-C6 `selected` 的 DOM 锚点名 | **暂定** | `dom_anchors.json` 未冻结聚焦态 selector（DOM-PANEL-INPUT 只冻结卡）；本叶用最小提案 `[data-cluster-focused="true"]`。RED 主因（直接 `onNavigate`，R-20）不依赖该 selector；R0-3/R4 冻结命名后需对齐测试 |
| CORE-C2 其余不变量（A1 同帧 id 相等、A5 scope、A6 幂等、A9 拆帧负例） | **未纳入本叶最低集** | 属于 R0-1 已冻结 fixture（`F-CORE-C2-ATOMIC-SAME-FRAME-01` / `SCOPE-*` / `IDEMPOTENT-01` / `SPLIT-FRAME-NEG-01`），R2 实现后按批补齐；本叶只做 prompt 指定最低集 |
| CORE-C3 `evidence` 来源多样性 / 终态不可逆 / 幂等重放 | **未纳入** | 同上（R2/R5） |
| C3 归档/M0M1M2、C4 治理聚合、C5 预设、C7 标签预算/跟手、C8 动效、C9 380/全屏 | **未纳入本叶** | 需 dev 实例/浏览器交互/时间序列；R4/R5 双通道（§4.13）承接。本叶不冒充实测 |
| 旧 F4「父会话 user 消息命中」 | **永久不可作为通过判据** | 只作违规证据（见 §2.5）。任何下游把它写成通过 = 违反契约 §1.3/§7 G-25 |
| F1 `withEvidence → completed` 正例 | **未单独 RED** | 生产 `status='succeeded'` 直接 DONE，恰好与期望同值；不制造伪红。其“缺证据门”由 C1-01..04 覆盖 |
| 全量过饱和（通道 A 全谱） | **不属于 R0-2** | 本叶只交付红基线；R5-1 通道 A 全量另立 |

## 8. 复跑

```powershell
# 全量（逐个文件 + 合并批，deadline 内）
python D:\eureka_agent\test_reports\f27\red\run_r0_red.py all

# 单批
python D:\eureka_agent\test_reports\f27\red\run_r0_red.py h3
python D:\eureka_agent\test_reports\f27\red\run_r0_red.py h2
python D:\eureka_agent\test_reports\f27\red\run_r0_red.py f1
python D:\eureka_agent\test_reports\f27\red\run_r0_red.py f2
python D:\eureka_agent\test_reports\f27\red\run_r0_red.py f4
```

预期：exit=1、24 failed / 16 passed；失败均 `AssertionError`。若某条转绿，说明生产已按契约修复，应在 R1~R4 对应批次登记转绿证据。
