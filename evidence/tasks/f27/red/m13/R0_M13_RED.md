---
timestamp: "2026-10-23 20:18:00"
issue_id: "模块0-20261023-R02M"
status: "已完成"
review_status: "修复完成 / 待复审"
related_files:
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/contract.md"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/fixtures.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/dom_anchors.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/R0M13TerminateRecord.r0m13.test.tsx"
  - "d:/eureka_agent/test_reports/f27/red/m13/R0M13_kernel_source_red.py"
  - "d:/eureka_agent/test_reports/f27/red/m13/run_r0_m13_red.py"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
affected_modules: ["模块0", "模块8"]
---

# R0-2M · M13 共享终止记录（A）当前代码必红基线（RED）

> **性质**：W1-β / G0-r2 / R0-2M 交付物。按人类已裁 **M13 共享终止记录（A）** 重做 R0-2 红基线：
> 只做「契约期望 vs 当前实现」的必红断言与可复跑证据。**未改生产代码、未改 `public/`、未启 dev/核/桥**。
> **本文件不自称闭合**；GN-004 独立审查 / G0 裁决 / 人类门未完成。
>
> **G0-r2 修复批（本版）**：契约矩阵已按 GN-004 修复（载体统一 `record`、15 public 含 `requestedAt`、
> `reasonCode` 4 字面量、`evidence` 3 kind）。本版同步修复 RED 测试与源码脚本，使 RED 与契约一致并保持「当前必红」。

## 1. 元信息

| 项 | 值 |
|---|---|
| 任务 | W1-β / G0-r2 / R0-2M：按 M13 重做 R0-2 必红基线（G0-r2 修复批） |
| 日期 | 2026-10-23 |
| 契约真相源（唯一） | `test_reports/f27/v10_3_contract/m13/contract.md` + `fixtures.json` + `dom_anchors.json` |
| 外层载体 | **`ClusterTerminateResult.record`**（唯一；旧并列载体已退役） |
| 冻结字段集 | **15 字段**：`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?` |
| `requestedAt` 口径 | **属冻结字段集且为 public 必填**；测试按 **15 字段**断言，不按 14 字段 |
| `reasonCode` 值域 | `direction_drift / insufficient_evidence / human_withdrawal / human_note`（4 字面量）+ `null` |
| `evidence.kind` 值域 | `action_receipt / idle_confirm / cancel_reason`（3 种；不得 `task_result`） |
| `evidence` 运行期断言 | `length >= 2` 且 **至少 2 个不同 `source`**（schema 只表达 `minItems: 2`） |
| `state=failed` 边界 | **只允许 `actor=guard/system`**；`subagent` 不得 failed（只允许 `cancelled + arbitrated`） |
| 运行环境 | `renderer-browser`（Vitest 3.2.4 + Playwright Chromium，headless）；`node.exe` 经 Python `subprocess` 调用 |
| 生产改动 | **0**（见 §6） |
| 测试基础设施改动 | **1 处**：`cherry-studio-v1.9/vitest.config.ts` 的 `renderer-browser.test.include` 末尾追加 1 行（纯新增） |
| 闭合状态 | **未闭合**（RED 基线交付；GN-004 / G0 / 人类门未完成） |

## 2. 用例矩阵

### 2.1 渲染层（`R0M13TerminateRecord.r0m13.test.tsx`，真实 Chromium headless）

**本版关键改写**：`R0M13RED-C3-02` / `R0M13RED-C3-03` 一律改为 **hook 层单步 terminate 驱动**，
**不依赖 legacy `[data-cluster-message-input]` / DOM 两步流程**；`C3-03` 只提供 `clusterTerminateNode`
（不提供 legacy 父留言方法）。**C3-03 主判据 = `probe.error === undefined`（单一断言）**；`probe.attempted`
是独立 diagnostics（只证观测动作发生，不与主判据互斥）。两跑：当前 hook = RED（`resolveStreamApi` 抛错）；
合规单步参考实现 = GREEN（`GREEN-C3-03` 用同一 `probeSingleStep` helper，只调 `clusterTerminateNode`）。

| RED id | 必覆盖项 | fixture id | 目标生产面 | 断言要点 | 当前实际 → 期望 | 失败形态 |
|---|---|---|---|---|---|---|
| `R0M13RED-C2-01` | ①单步 terminate 同帧字段 | `F-CORE-C2-NOTE-TAGS-REASON-01` | `useClusterTreeActions.ts` 的 `terminateNode` | 同一 次 IPC 的对象载荷必须含 `note/tags/reasonCode/idempotencyKey` | 实参仅字符串，无对象载荷 → 需同帧结构化载荷 | `AssertionError` |
| `R0M13RED-C2-02` | ②严格 `record`（15 字段含 `requestedAt`） | `F-CORE-C2-FULL-RECORD-01` | 同上 `terminateNode` / `ClusterTerminateResult` | `result.record` 存在；15 字段齐备、不扩张、`frameId` 单一、`evidence>=2` 且 ≥2 个不同 `source`；人类终止 `cancelled + human_terminated` | `result.record=undefined` → 完整 record | `AssertionError` |
| `R0M13RED-C3-01` | ③动作面不得再暴露父留言 | `F-CORE-C2-SENDPARENT-NEG-01` | `useClusterTreeActions.ts` 导出面 | 动作面键位不含 `sendParentMessage` / `clusterSendParentMessage`，无 `/parent_?message/i` 键 | `['terminateNode','sendParentMessage']` → `['terminateNode']` | `AssertionError` |
| `R0M13RED-C3-02` | ③单步 terminate 不得有第二步父留言 | `F-CORE-C2-NOTE-SECOND-TXN-NEG-01` | `useClusterTreeActions.ts`（hook 层） | **同一** `clusterTerminateNode` 调用携带 `note/tags/reasonCode/idempotencyKey`；且 `clusterSendParentMessage` 调用次数 = 0 | 第 3 参被丢弃、无对象载荷（payload 断言红）；hook 单步路径未调父留言但同帧字段契约未满足 → 需单步同帧载荷 + 零父留言 | `AssertionError` |
| `R0M13RED-C3-03` | ⑥仅 terminate 面即可成功（单步 API 独立性） | `F-CORE-C3-ZERO-PARENT-MSG-01` | `useClusterTreeActions.ts` 的 `resolveStreamApi()` | 只提供 `clusterTerminateNode` 时 `terminateNode` 仍须成功返回（**唯一主判据** `probe.error===undefined`；`probe.attempted` 仅作独立 diagnostics） | `resolveStreamApi()` 强制要求 legacy 父留言方法 → 抛错（diagnostic 记录 `Error: ...`） | `AssertionError`；**合规单步实现同 helper 为 GREEN** |
| `R0M13RED-H1-01` | 补充：H1=A | `F-CORE-C2-HUMAN-CANCELLED-01` | `useClusterTreeActions.ts` 的 `reconcileTerminalFromAction` | 人类终止投影 `state='cancelled'`、`failureKind≠human_aborted` | `failed` + `human_aborted` → `cancelled` + `human_terminated` | `AssertionError` |

GREEN 对照（同一断言函数 + 本地契约合规夹具，证明判据**可满足、非恒真**）：

| GREEN id | 对照对象 | 结果 |
|---|---|---|
| `R0M13GREEN-C2-01` | `COMPLIANT_CALL_ARGS`（同帧 4 字段载荷） | passed |
| `R0M13GREEN-C2-02` | `COMPLIANT_RESULT.record`（15 字段含 `requestedAt` / `evidence>=2` / `frameId` 单一） | passed |
| `R0M13GREEN-C2-03` | 双来源 evidence 通过；**同源 2 条负例被拒** | passed |
| `R0M13GREEN-C2-04` | `guard + failed` 合规；**`subagent + failed` 被拒** | passed |
| `R0M13GREEN-C2-05` | **`reasonCode` 4 字面量逐一可接受**；**`evidence.kind` 3 种逐一可接受** | passed |
| `R0M13GREEN-C3-01` | `['terminateNode']`（无父留言键位） | passed |
| `R0M13GREEN-C3-02` | `[]`（零父投递） | passed |
| `R0M13GREEN-C3-03` | **合规单步参考实现**（仅 `clusterTerminateNode`，同一 `probeSingleStep` helper） | passed（两跑：当前 RED / 合规 GREEN） |

> **无 TypeError / SyntaxError**：C3-03 使用单一主判据 `expect(probe.error).toBeUndefined()`；
> `probe.attempted` 仅作独立 diagnostics（恒 true，不与主判据互斥）。当前生产抛出的 `Error`
> 被断言判为 `AssertionError`，不是 `TypeError`。6 条 RED 全部为真实 `AssertionError`；
> `GREEN-C3-03` 证明同一判据在合规单步实现上可通过（非恒假）。

### 2.2 内核 / 源码静态（`R0M13_kernel_source_red.py`，两跑制：GREEN=合规片段 / RED=当前生产源码）

| RED id | 必覆盖项 | 目标文件 | 断言要点（函数） | 当前实际（RED 证据） | 两跑结果 |
|---|---|---|---|---|---|
| `R0M13RED-K1` | ④M2 `source=human` | `opencode/packages/schema/src/cancel-reason.ts` | `CancelReason.Source` 字面量含 `"human"` | `['arbiter','engine','interrupted']` → 缺 `human` | GREEN pass / RED `AssertionError` |
| `R0M13RED-K2` | ④M2 `CancelReason.terminal` | 同文件 `Info` | `Info` 含 `terminal: optional(...)` 子结构 | `Info` 五字段，无 `terminal` | GREEN pass / RED `AssertionError` |
| `R0M13RED-K3` | ⑤M3 后台 `cancelled` 注入 | `opencode/packages/opencode/src/tool/task.ts` | `inject` 状态联合含 `"cancelled"` | `"completed" \| "error"` | GREEN pass / RED `AssertionError` |
| `R0M13RED-K4` | ⑤M3 notify 处理 cancelled | `task.ts` | `notify` 有 `status === "cancelled"` 分支 | 其它状态直接 `Effect.void`（被吞） | GREEN pass / RED `AssertionError` |
| `R0M13RED-K5` | ⑤M3 **producer 身份** + 标记 | `task.ts` 后台 `injectBackgroundResult` / `notifyBackgroundResult` | 注入点必须位于该两函数段内（producer=kernel task.ts）；`synthetic:true` + `taskResult:true` + `frameId` | `synthetic:true` 已有；`taskResult`、`frameId` 均缺 | GREEN pass / RED `AssertionError` |
| `R0M13RED-K6` | ⑥父 `/prompt` | `.../services/EurekaAgentService.ts` | `sendClusterParentMessage` 函数体 `/prompt` 命中 = 0 | **命中 1**（`POST /api/session/:sid/prompt`） | GREEN pass / RED `AssertionError` |
| `R0M13RED-K7` | ③/⑥ hook 父留言通道 | `useClusterTreeActions.ts` | `sendParentMessage` 命中 = 0（去注释后） | **命中 4** | GREEN pass / RED `AssertionError` |
| `R0M13RED-K8` | ③/⑥ UI 父留言调用 | `ClusterTreeIso.tsx` + `ClusterTreeNode.tsx` | **分别**读取两份文件，`sendParentMessage` 命中 = 0（去注释后） | **ClusterTreeIso=1 + ClusterTreeNode=1，合计 2** | GREEN pass / RED `AssertionError` |
| `R0M13RED-K9` | 补充：H1=A | hook + `EurekaAgentService.ts` | 终止链 `human_aborted` 新写 = 0（去注释后） | hook **1**；Eureka `reason: 'human_aborted'` **2** | GREEN pass / RED `AssertionError` |

**K8 传参修复**：旧实现 `check_components_no_send_parent_message(t[0], t[0])` 误把 `ClusterTreeIso.tsx`
内容传给两个形参；本版改为 `t[0], t[1]`（分别读取 `ClusterTreeIso.tsx` 与 `ClusterTreeNode.tsx`），
RED 证据已输出分文件命中数（iso=1 / node=1），不再复用同一参数。

**数据面 / 反向 guard（当前应 PASS，防误改与防契约漂移）**：

| guard id | 内容 | 结果 |
|---|---|---|
| `R0M13GUARD-G1` | cherry/UI 不得含 `taskResult: true` 注入（M3 producer=kernel）；当前 0 命中 | PASS |
| `R0M13GUARD-G2` | `fixtures.json` 存在 `F-CORE-C2-EVIDENCE-LT2-NEG-01`（<2 负例）、`F-CORE-C2-EVIDENCE-SAME-SOURCE-NEG-01`（同源 ≥2 负例）、`F-CORE-C2-EVIDENCE-DISTINCT-SOURCES-01`（正例） | PASS |
| `R0M13GUARD-G3` | `state=failed` 范围 fixtures：`F-CORE-C2-NON-HUMAN-BOUNDARY-01`（guard/system + failed）、`F-CORE-C2-SUBAGENT-FAILED-NEG-01`（subagent failed → R-M13-19） | PASS |

> **非恒真证据**：每个 K 用例先对 `COMPLIANT[...]` 契约合规片段跑（必须通过），再对生产源码跑
> （✅ `AssertionError`）。若生产已合规（`PASSED_ON_PRODUCTION`）或合规片段失败（GREEN=fail），均计 **INVALID**，
> 不得充当产品红。本版 **9/9 GREEN=pass + RED=AssertionError，invalid=0；3/3 guard PASS**。

## 3. 运行汇总

| 批次 | 命令 | deadline | 墙钟 | exit | Test Files | Tests | 失败形态 |
|---|---|---|---|---|---|---|---|
| `file`（单文件，「规范化全量」唯一口径） | `node.exe vitest.mjs run --project renderer-browser --reporter=verbose --no-color <R0M13…tsx>` | 240s | **4.84s** | `1` | 1 failed (1) | **6 failed \| 8 passed (14)** | 6/6 `AssertionError`；0 `TypeError`；0 `SyntaxError` |
| `source`（源码静态） | `python R0M13_kernel_source_red.py` | 120s | **0.17s** | `0` | — | 9 cases + 3 guards | 9/9 `AssertionError`（RED）；9/9 GREEN pass；3/3 guard PASS |
| `recheck_same_file`（**同一单文件的稳定性复跑，不是全量**） | 同 `file` 命令 | 240s | **4.83s** | `1` | 1 failed (1) | **6 failed \| 8 passed (14)** | 6/6 `AssertionError` |
| **总墙钟** | `python run_r0_m13_red.py all` | — | **9.85s** | — | — | — | 远低于 §4.16 5min |

**批次标签口径（严格分离）**：

- `file` = 单文件执行，**「规范化全量」仅指 `file` 一次执行**。
- `recheck_same_file` = **同一单文件的稳定性复跑**（不是全量）；**不得把 `file` + `recheck_same_file` 相加当全量**。
- 旧「合并批」标签已废止；`run_meta.json` / 日志 / 本报告统一使用 `recheck_same_file`。

- 机器可读元信息：`D:\eureka_agent\test_reports\f27\red\m13\logs\run_meta.json`（selection = `file / source / recheck_same_file`）
- 日志：`logs/r0m13_file.log` / `logs/r0m13_source.log` / `logs/r0m13_recheck_same_file.log`
- 源码两跑结构化结果：`D:\eureka_agent\test_reports\f27\red\m13\m13_source_red_result.json`（9 cases / 3 guards / 0 invalid）
- **失败截图**：复跑会生成 `__tests__/__screenshots__/R0M13TerminateRecord.r0m13.test.tsx/**`（Vitest 自动运行产物，
  不是生产文件、不计入生产集）；取证后已清理。

**L0-e typecheck（附带取证）**：`tsgo --noEmit -p tsconfig.web.json --composite false --tsBuildInfoFile <temp>`
（清缓存重跑，含新增测试文件）→ **exit 0 / 0 error / 14.59s**（≤300s；经 Python subprocess 调用 `node.exe` + `tsgo.js`）。

## 4. 六项必覆盖逐项结论

| # | 必覆盖项 | 判定 | RED 证据一句话 |
|---|---|---|---|
| 1 | 单步 terminate 携带 `note/tags/reasonCode/idempotencyKey` | **RED** | `clusterTerminateNode` 实参仅字符串（无对象载荷），`expected undefined to be defined` |
| 2 | 严格 `record`（15 字段含 `requestedAt`、`frameId` 单一、evidence 双来源） | **RED** | 结果无 `record`，`expected undefined to be defined` |
| 3 | 不再调用 `sendParentMessage`（hook/UI/主进程） | **RED（多证）** | 动作面暴露 `sendParentMessage`；hook 命中 4；UI 命中 2；Eureka `:/prompt` 命中 1 |
| 4 | M2 `CancelReason.terminal` / `source=human` | **RED（双证）** | `Source` 无 `"human"`；`Info` 无 `terminal` 子结构 |
| 5 | M3 后台 `cancelled` 注入（producer=task.ts + `synthetic:true` + `taskResult:true` + `frameId`） | **RED（三证）** | inject 联合无 `"cancelled"`；notify 无 cancelled 分支；metadata 缺 `taskResult`/`frameId` |
| 6 | 父会话零 user message / 零 `/prompt` | **RED（双证）** | hook 父留言通道仍在；`sendClusterParentMessage` 函数体 `/prompt` 命中 1 |

## 5. 测试文件 / 复跑脚本清单

**新增 / 修改（允许写面内）**：

1. `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\__tests__\R0M13TerminateRecord.r0m13.test.tsx`
   （渲染层 14 用例 = 6 RED + 8 GREEN；覆盖 ①②③⑥ + H1 补充；`C3-02/C3-03` 为 hook 层单步 terminate）
2. `D:\eureka_agent\test_reports\f27\red\m13\R0M13_kernel_source_red.py`（源码静态 9 用例 + 3 guard + 两跑制）
3. `D:\eureka_agent\test_reports\f27\red\m13\run_r0_m13_red.py`（复跑器：deadline / 无窗旗标 / Python→node.exe；批次标签 `recheck_same_file`）
4. `D:\eureka_agent\test_reports\f27\red\m13\logs\{r0m13_file.log, r0m13_source.log, r0m13_recheck_same_file.log, r0m13_typecheck.log, run_meta.json}`
5. `D:\eureka_agent\test_reports\f27\red\m13\m13_source_red_result.json`

**唯一既有文件改动（测试基础设施，纯新增）**：`D:\eureka_agent\cherry-studio-v1.9\vitest.config.ts` —
`renderer-browser.test.include` 数组**末尾追加**：

```ts
'src/renderer/src/pages/agents/hooks/__tests__/R0M13TerminateRecord.r0m13.test.tsx'
```

不改任何既有条目、不改其它 project、不改断言/阈值/生产模块。

## 6. 生产代码 diff = 0 取证

被测生产文件（本轮**零写**；mtime 全部早于本轮修复）：

| 文件 | mtime | SHA256 |
|---|---|---|
| `cherry-studio-v1.9/.../hooks/useClusterTreeActions.ts` | 2026-10-21 23:51:44 | `cc1a063a1abe7c14b3e68b5e4ec87b383785f2e34ff8019e1b14bf9f37150acf` |
| `cherry-studio-v1.9/.../components/ClusterTreeIso.tsx` | 2026-10-22 02:40:15 | `df631c9ebc00208d48da0c20fed35ea62b01616b729b99e2954bce0457b3ef72` |
| `cherry-studio-v1.9/.../components/ClusterTreeNode.tsx` | 2026-10-22 02:03:09 | `e0125ba1f904c170405a8cbf4515ebe3e94a7f91a68cb3dacc5ac0506bac31ab` |
| `cherry-studio-v1.9/.../services/EurekaAgentService.ts` | 2026-10-22 00:09:35 | `bd81583b15be8ff59d27e682bac4a005cfa8b6864b44a3203ecdbd1267e43e85` |
| `opencode/packages/schema/src/cancel-reason.ts` | 2026-10-20 01:44:21 | `ca1fdd244c012d6b40c48a0c4d5a8dbd7991640224e2eb18ae1fec465e216b8e` |
| `opencode/packages/opencode/src/tool/task.ts` | 2026-10-22 02:37:58 | `9c001a5bf52e5d7184d425ae3629e3b2d786f6a3eb15eaf853ee6a932a4cf914` |

本轮**仅有的两处写**（均为允许面）：

| 文件 | 性质 |
|---|---|
| `cherry-studio-v1.9/vitest.config.ts` | include 末尾追加 1 行 |
| `.../__tests__/R0M13TerminateRecord.r0m13.test.tsx` | 测试文件（重写/修订） |

**生产集 / 测试文件计数口径（G0-r2 统一说明）**：

- **生产集 = 2024 文件**，本轮 **added / removed / changed = 0**。
- `skipped_test_files`：基线 **963** → 修复批复跑 **993** → 本次复审修复复跑 **999**。差值来自
  `__tests__` 下新增测试文件与 **Vitest 自动截图**等测试产物（每次失败用例会生成 1 张截图），
  **不计入生产集**；三个数不参与 diff，diff 只比较固定的 2024 文件集合。
- 本叶不要求重算全量哈希（G0 会复算）；口径以 `production_baseline.json` 与 G0 当前快照为准。

**未触碰**：`public/**`、其它生产源、旧测试文件、`.trae/documents/**`、`test_reports/f27/v10_3_contract/m13/**`。
仓库无有效 git 跟踪，故以 mtime + SHA256 + 文件清单为准（同 R0_RED §6 口径）。

## 7. 拒绝条件覆盖状态（R-M13-17 ~ R-M13-25）

> 本节只登记**本叶实际做到的程度**；**不得把未做项写成已转 RED**。

| 编号 | 拒绝条件（机判） | 本叶状态 | 证据 / 原因 |
|---|---|---|---|
| **R-M13-17** | record 字段集扩张（>15）或删除字段 | **已 RED 覆盖** | `assertTerminalRecord`：`extras=[]`、`Object.keys(record).length===15`、缺失字段=[]；当前无 record ⇒ RED；GREEN 15 字段夹具通过 |
| **R-M13-18** | 同一 `idempotencyKey` 重放产生新 record / 新副作用 | **部分覆盖** | 仅断言同帧载荷含 `idempotencyKey`（字符串）；**重放语义当前无 record 载体，留 R2 补运行期断言** |
| **R-M13-19** | actor/state/cause 不匹配（human 越界 / subagent failed / 冒充 human_terminated） | **已 RED 覆盖** | `assertActorStateCause`（failed 仅 guard/system；subagent 仅 cancelled+arbitrated；human=cancelled+human_terminated）；GREEN `guard+failed` 通过、`subagent+failed` 被拒；`GUARD-G3` 钉 fixtures |
| **R-M13-20** | `scope`/`affected` 不一致（node 非空 / subtree 越界或漏后代） | **留 R2** | 当前无 record 载体；本叶未做 scope/affected 运行期断言（fixtures 有 `F-CORE-C2-SCOPE-SUBTREE-01`），R2 实现后补 |
| **R-M13-21** | 对根生成 record / 把自然完成写进 terminate record | **留 R2** | 当前 UI 禁止终止根（`parentId !== null`）；无 record 可观测；R2 单事务落地后补 |
| **R-M13-22** | C3 视图发明 record 之外字段 / 把视图当第二契约对象 | **部分覆盖** | `assertTerminalResult` 禁并列 `terminal`/`frame`/`receipt` 且严格 15 字段；**C3 各视图字段发明未逐一覆盖**，留 R2 |
| **R-M13-23** | record 当状态机用（state 超 `cancelled/failed`）/ 终态被逆转 | **部分覆盖** | `assertActorStateCause` 隐式限定 `state` 值域（failed 仅 guard/system；human/subagent 必须 cancelled）；**终态不可逆**未测，留 R2 |
| **R-M13-24** | 用 M11/M12（文件/DB/question/notify）替代终止投影 | **留 R2** | M11/M12 不在本叶执行面；无运行期通道可观测 |
| **R-M13-25** | `record` 缺失时伪造终态 / `unknown` 读成已终止 / 回退旧父留言 | **部分覆盖** | 严格 `record` 断言使「缺 record 仍报成功」当前必红；**`record` 缺失时 UI 显示 `unknown` 的渲染路径未覆盖**，留 R2 双通道 |

## 8. 未覆盖 / 当前不可判定（显式，不沉默）

| 项 | 状态 | 原因 |
|---|---|---|
| 各 record 多投影 `frameId` 一致（M2/M3/M4/M9/M10） | **未纳入本叶执行断言** | 生产侧 M2/M3/M4/M9/M10 投影载体均不存在；仅以 fixture `F-CORE-C3-SAME-FRAME-MULTI-01` 冻结。R2 实现后按批补（需真实 record） |
| H4 root 例外 vs 子→父禁止 | **部分覆盖** | 「子→父禁止」由 K6/K7/K8 + C3-02/03 覆盖；「root 自身 continuation 允许 user message」需真实核路径，留 R2/MDLT |
| `evidence` 来源多样性、幂等重放、scope/affected 一致性 | **部分覆盖** | `evidence` 双来源已由同一断言函数覆盖（正/负例）；幂等重放 / scope/affected 留 R2 |
| M2/M3 端到端（父 LLM 实际可见 terminal 文本） | **当前不可判定** | 需真实核 + 桥 + 会话（本叶禁启 dev/核/桥）；只做源码形状静态断言 |
| `requestedAt` 的 public 形态 | **已按 G0-r2 统一** | 本叶按 15 字段（含 `requestedAt`）断言，不按 14 字段 |
| 视觉 / 动效 / 标签预算（C7/C8） | **不属本叶** | 归 R4 视觉批 + MDLT 通道 B |

## 9. 三段交接

### (1) 工程过程

1. 只读核对 M13 契约三件与 G0-r2 修复口径（载体 `record`、15 字段含 `requestedAt`、`reasonCode` 4 字面量、`evidence` 3 kind）。
2. 重写渲染层测试：删除 legacy DOM 两步驱动，`C3-02/C3-03` 改为 hook 层单步 terminate；严格 `record` 断言；补 evidence 双来源 / state=failed 边界 / reasonCode 4 字面量。
3. 修复源码脚本 K8 传参（分别读取 `ClusterTreeIso.tsx` 与 `ClusterTreeNode.tsx`）；补 M3 producer 身份断言（`synthetic:true + taskResult:true + frameId`）；新增 3 个 guard（cherry 零注入 / evidence fixtures / state=failed fixtures）。
4. 复跑器批次标签改为 `recheck_same_file`；`run_meta.json` 记录 `file / source / recheck_same_file`。
5. 复跑：`file` 4.96s / `source` 0.13s / `recheck_same_file` 4.79s / 总墙钟 9.89s；清缓存 typecheck:web **exit 0 / 0 error / 14.59s**；清理失败截图运行产物。

### (2) 交接状态

| 项 | 状态 |
|---|---|
| 六项必覆盖 RED | **已闭合（本叶范围内）**：①②③④⑤⑥ 均有真实 `AssertionError` 证据 |
| GREEN 非恒真对照 | **已闭合（本叶范围内）**：7 组断言 + 9 组源码 check + 3 guard |
| 生产写面 | **已闭合**：0 写入（mtime/SHA256 取证） |
| R-M13-17~25 | **部分覆盖 / 留 R2**（见 §7；未做项未声称已转 RED） |
| 本叶整体 | **未闭合**（GN-004 / G0 / 人类门未完成） |
| 未决项 | R-M13-18/20/21/22/23/24/25 的 R2 运行期补测；M2/M3 端到端待真实核 |

### (3) 最终结果

- RED 基线可复跑：`exit=1` / **15 项 RED 判据（渲染层 6 + 源码面 9；③/⑥ 为双面覆盖）** / **15 项 RED 全为 `AssertionError`**，`0 TypeError / 0 SyntaxError / 0 INVALID`。
- GREEN 对照全绿（6 断言组 + 9 源码 check），3/3 guard PASS，判据非恒真。
- L0-e typecheck exit 0 / 0 error。
- 产物路径见 §5；复跑命令见 §10。

## 10. 复跑

```powershell
# 三批（file → source → recheck_same_file）
python D:\eureka_agent\test_reports\f27\red\m13\run_r0_m13_red.py all

# 单批
python D:\eureka_agent\test_reports\f27\red\m13\run_r0_m13_red.py file
python D:\eureka_agent\test_reports\f27\red\m13\run_r0_m13_red.py source
python D:\eureka_agent\test_reports\f27\red\m13\run_r0_m13_red.py recheck_same_file
```

预期：vitest → `exit=1` / **6 failed | 8 passed (14)**，失败均 `AssertionError`；source → `exit=0` /
`cases=9 green_pass=9 red_assertion=9 invalid=0 guards=3 guards_pass=3 guards_invalid=0`。
若某条 RED 转绿，说明生产已按 M13 修复，应转 R2 批次登记转绿证据。
