---
timestamp: "2026-10-24"
issue_id: "模块0-20261024-W1β-G2-R2-2"
status: "已交付；未闭合（不自称闭合，待 lead/GN-004）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts"
affected_modules: ["模块0"]
---

# W1-β / G2 / R2-2「record/证据契约」叶交付报告

> 角色：G2 组第 2 叶（general subagent）。**只做 R2-2；不自称闭合**（闭合由 lead / GN-004 / 人类裁决）。
> 纪律：**不改生产代码、不改 `public/**`、不改 `opencode/**`、不改 `.trae/specs/**`、不改 `vitest.config.ts` / `clusterTree.ts` / `subagentState.ts`**；不启 dev/核/桥，不跑 MDLT/CDP/真机。
> 权威输入：`test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1~§3/§6/§7 + `test_reports/f27/v10_3_contract/m13/contract.md` §2.2/§2.3/§3.2/§6/§7 + `public/schema/subagent/subagent_cluster_actions.schema.json`（1.1.0，只读）。

## 0. 三段交接

- **(1) 工程过程**：读 GROUP_CONTRACT / M13 contract（§2.2 字段表、§2.2.2 actor-state-cause 矩阵、§2.3.3 断言常量、§3.2 投影明细、§6 R-M13 拒绝码）→ 读 1.1.0 schema（`TerminalRecord` / `TerminalEvidence` / `ClusterTerminateRequest` / `ClusterTerminateResult`）→ 只读核对生产三处（`useClusterTreeActions.ts` / `EurekaAgentService.ts` / `sessionStreamIpc.ts`）→ 在**两个既有测试文件**追加 R2-2 判据（纯追加，旧案逐字保留）→ 临时 RED 探针跑红取证 → 删除探针 → GREEN 跑绿 → 落本报告与日志。
- **(2) 交接状态**：本叶产出 = **已交付 / 未闭合**（三值口径：`未闭合`；无「当前不可判定」阻塞项）。R2-1（原子终止帧）已由前序完成并通过 47 hook + 19 main；本叶不重复其范围。
- **(3) 最终结果**：两个测试文件共 **95 案全绿**（旧 17 案零回归 + 新增 78 案），RED 探针 3 案按预期失败。生产代码 0 改动；发现 3 条生产**观测项**（非硬违约，见 §7），未代改，回报 lead。

## 1. 改动清单（file:line，仅测试文件）

| # | 文件（绝对路径） | 改动 | 行锚 |
|---|---|---|---|
| 1 | `d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts` | import 扩列两型（`TerminalEvidence` / `TerminalRecord`） | `:31-32`（import 块 `:26-33`） |
| 2 | 同上 | 追加 R2-2「record / 证据 / actor-state-cause / 投影 / 常量只作断言」判据段（续接修复后 `:219-728`，见 §11.2） | `:219-725` → `:219-728` |
| 3 | `d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts` | 追加 R2-2「4 键可选载荷透传 / record 原样回传 / 3 实参旧锁 / legacy 保留 / 无 catch / 零父留言」判据段 | `:150-286` |

- 未建新文件（无需共享类型；类型全部取自现有 `useClusterTreeActions.ts` 投影，符合「优先不建」）。
- 改后指纹（**续接修复后终态**）：`clusterActionsContract.test.ts` 728 行 / md5 `19bc2b1e758b96abc833d12e2d61aa8c`；`sessionStreamIpc.f27ClusterActions.test.ts` 286 行 / md5 `702f1fc9cfbbd0ee02434bbfa76bb87f`。续接前指纹见 §11.2。

## 2. 旧案保留清单（逐案；零删改、零弱化）

**A `clusterActionsContract.test.ts`（旧 12 案，全部通过）**

1. 顶层文档（namespace + 2 invokeHandlers + 3 错误码）
2. 终止请求/响应（node + subtree 两域；ok=false 非确证）
3. 上级留言请求/响应（含空 text 与 empty 短路结果）
4. scope 非法值：TS 投影拒绝（`@ts-expect-error`）+ ajv 拒绝
5. sessionId 缺失：TS 投影拒绝 + ajv 拒绝
6. 终止响应 ok 非布尔 / 缺 state：TS 投影拒绝 + ajv 拒绝
7. parentSessionId 空串（minLength 1）：ajv 拒绝
8. 留言结果 reason 非法值：TS 投影拒绝 + ajv 拒绝
9. additionalProperties 越界（TS 投影 + ajv 双拒绝）
10. 顶层文档：channel 非法值 / 缺 errorCodes
11. 合法样例侧可红：反事实断言「合法载荷被拒」必抛
12. 非法样例侧可红：反事实断言「非法 scope 通过」必抛

> legacy parent-message（`ClusterParentMessageRequest/Result`、`cluster-send-parent-message` 通道）在 1.1.0 下**仍合法**，旧案 3/8/10 逐字保留。

**B `sessionStreamIpc.f27ClusterActions.test.ts`（旧 5 案，全部通过）**

1. 渠道注册（自检）：cluster-terminate / cluster-send-parent-message 两 handler 均在册
2. 薄委托（终止）：`{sessionId, scope, actorSessionId}` 逐字段透传 + 返回值原样回传
3. 薄委托（留言）：`{parentSessionId, text, actorSessionId}` 逐字段透传 + 返回值原样回传
4. fail-loud 红线：动作段 rejection 原样上抛
5. RED 反事实：注册判据有区分力

## 3. 新增用例矩阵（正例 / 负例 + reject_code）

### 3.1 A 文件新增 71 案

| 组 | 案数 | 正例 | 负例 / reject_code |
|---|---|---|---|
| 合法形态（15 顶层字段） | 4 | human/cancelled/human_terminated 全字段通过；恰好 15 键；`requestedAt` 在字段集且必填；note/tags/reasonCode 可为 null/[]/null 或带值；evidence ≥2 且 ≥2 异源（运行期断言） | 缺 `requestedAt` → `R-M13-09` |
| actor/state/cause 联动 | 13 | guard+failed+timeout、guard+failed+arbitrated、system+failed+failed、system+failed+timeout、system+failed+arbitrated（=「system + subagent 唯一 cause=arbitrated」按 schema 合法）、subagent+cancelled+arbitrated | human+failed → `R-M13-06`；human+cause=timeout / guard+cancelled / guard+human_terminated / system+human_terminated / subagent+failed / subagent+human_terminated → `R-M13-19` |
| 必填字段逐一缺失（12 字段独立成案） | 12 | — | 缺 `frameId`/`idempotencyKey`/`targetSessionId`/`parentSessionId`/`scope`/`affected`/`actor`/`state`/`cause`/`requestedAt`/`confirmedAt`/`evidence` → 各 `R-M13-09` |
| evidence / reasonCode 边界 | 8 | — | `evidence.length<2` → `R-M13-10`；元素缺 `kind`/`id`/`source`/`at` → 各 `R-M13-10`；`kind=task_result` → `R-M13-10`；`reasonCode='human_aborted'` → `R-M13-16`；新增 `reason_code` 字段 → `R-M13-16` |
| record 字段集不扩张（12 字段独立成案） | 12 | — | 加 `parentProjection`/`user_messages_added`/`parent_interrupted`/`promptCalls`/`parent_user_msg_diff`/`parent_turn_state`/`terminal_irreversible`/`delivery`/`transactionId`/`receiptId`/`atomic`/`createdAt` → 各 `R-M13-17` |
| 请求 / 结果 | 4 | 带 `idempotencyKey/note/tags/reasonCode` 的请求通过；`record` 合规通过；record 缺失仍合法（schema 层） | 请求非法 reasonCode → `R-M13-16`；`record` 缺必填 → `R-M13-09` |
| 投影同 frameId（K1/K5/A10） | 3 | M4/M9/M10 三视图 frameId 同值、`result.state === record.state`、`record` 与源 record 同值；每视图恰 1 个 frameId 键 | 并列 `receipt`/`frame`/`terminal` 对象（断言 absent，`R-M13-07`） |
| scope / affected（测试侧运行期断言） | 4 | node ⇒ `affected=[]`；subtree ⇒ 不含 target 且唯一 | node 非空 / subtree 含 target / affected 重复 id → 各抛（`R-M13-20`） |
| record 缺失 ⇒ unknown（测试侧投影契约） | 3 | 缺 record ⇒ `unknown`；record 存在 ⇒ 按 `record.state`（cancelled/failed）；缺 record 的旧 `failed(human_aborted)` 形态仍读 `unknown` | result 不含 `receipt`/`frame`/`terminal` 并列对象（`R-M13-25`） |
| parentProjection 常量只作断言 | 3 | 10 个常量值与契约 §2.3.3 一致；record 与 schema 均不含这些键 | 常量写进 record（`delivery` / `parentProjection`）→ 各 `R-M13-05` |
| 红先证（非恒真） | 5 | 上述判据的反事实断言必抛（两跑制） | — |

### 3.2 B 文件新增 7 案

| # | 判据 | 断言 |
|---|---|---|
| 1 | 4 键可选载荷原样透传 | `terminateClusterNode('d2','subtree','main',{idempotencyKey,note,tags,reasonCode})`（不漏、不改名、不混入多余键） |
| 2 | 返回 `record` 原样回传 | 返回值 `toBe(resolution)`；`r.record` 与夹具同一引用；`frameId` 同值 |
| 3 | 3 实参旧载荷仍恰为 3 实参 | `mock.calls[0]` 长度 = 3（不注入 `undefined` 可选键） |
| 4 | legacy 通道保留且仍委托 | `cluster-send-parent-message` 在册 + `sendClusterParentMessage('d1','legacy','main')` 1 次 |
| 5 | 无 catch：拒绝原样上抛 | `rejects.toBe(rejection)`（同一 Error 实例，不包装） |
| 6 | 终止链零父留言 | 带 4 键调用 terminate 后 `sendClusterParentMessage` 调用 **0** 次（`R-M13-01`） |
| 7 | 红先证：3 实参旧锁非恒真 | 正向 `toHaveLength(3)`；反事实 `expect(call).toHaveLength(4)` 必抛 |

## 4. 运行与证据（main project，无窗，deadline ≤300s）

- 命令（Python `subprocess` 调 `node.exe`，`creationflags=0x08000000`，`cwd=D:\eureka_agent\cherry-studio-v1.9`，`timeout=300`）：
  `[node, "node_modules/vitest/vitest.mjs", "run", "--project", "main", "--reporter=verbose", "--no-color", <两个测试文件>]`
- **RED 跑**：`logs/RED_probe_run.log` — `rc=1`，`3 failed | 95 passed (98)`，2.9s。3 个失败 = **临时 RED 探针**（跑完已删除）：
  - `probe-1`：1.0.0 legacy result（无 record）不满足「record 载体」判据 → `expected undefined to be defined`
  - `probe-2`：human+failed 若被 schema 放过则负例判据无区分力 → `expected false to be true`
  - `probe-B`：3 实参旧载荷若被注入第 4 实参 → `expected ['d2','node','main'] to have a length of 4 but got 3`
- **GREEN 跑**：`logs/GREEN_run.log` — `rc=0`，`Test Files 2 passed (2)`，`Tests 95 passed (95)`，2.5s。
  - 分文件：`clusterActionsContract.test.ts` **83 案**（旧 12 + 新 71）；`sessionStreamIpc.f27ClusterActions.test.ts` **12 案**（旧 5 + 新 7）。
- 器械自检（观测动作发生性）：两文件均以「目标 case 名 + 计数」机判（83+12=95），非空跑；每案均含正向断言，非仅 `expect().toThrow()` 空壳。
- RED 探针删除后两文件 md5 恢复到探针加入前值（`8ccdced…` / `702f1fc…`），证明交付文件不含探针残留。

## 5. 非恒真反证（两跑制）

| 判据 | 反事实断言（必抛） |
|---|---|
| ajv 合法侧 | `expectInvalidWith(terminalRecordValidate, humanTerminalRecord)` → 抛 |
| ajv 非法侧（联动） | `expectValidWith(terminalRecordValidate, human+failed)` → 抛 |
| ajv 必填缺失侧 | `expectValidWith(terminalRecordValidate, 缺 requestedAt)` → 抛 |
| `assertScopeAffected` | 合法 record 不抛；`expect(() => assertScopeAffected(valid)).toThrow()` → 抛 |
| `projectTerminalUiState` | 缺 record ⇒ `unknown`；`expect(...).toBe('cancelled')` → 抛 |
| 3 实参旧锁 | `expect(call).toHaveLength(3)` 通过；`expect(call).toHaveLength(4)` → 抛 |

## 6. 契约对齐点（测试侧口径，明确不越权）

- `evidence` 的「≥2 个不同 source」**不在 schema**（schema 仅 `minItems:2`），本叶以测试断言落地（正例 + `<2` 负例 + 异源断言）。
- `scope/affected` 联动、`record 缺失 ⇒ unknown`、`parentProjection` 常量均按契约要求留在**测试/运行期**，**未写入 schema、未写入 record**（A 组另有「常量写进 record ⇒ ajv 拒绝」负例）。
- `ClusterTerminateResult.record` 是**外层载体**，不属于 15 字段集（A 组以 `Object.keys(record).length === 15` + 投影测试双侧锁定）。

## 7. 生产观测（只读核对，**未代改**，回报 lead 裁决）

> 以下均在任务书写面之外；本叶只登记，不修改。

| # | 文件:行 | 观测 | 与契约的关系 | 建议 |
|---|---|---|---|---|
| O-1 | `EurekaAgentService.ts:5117-5160`（`buildHumanTerminalRecord`）、`:5156` | `note` 原样透传，**无 120 字截断/校验**；schema `note.maxLength=120` | 若 UI 传入 >120 字符，主进程将产出**不合 schema 的 record**（写入端未校验） | 由 R2-3（UI）钳制 + 建议主进程补防守（R2-1 范围，呈 lead 裁） |
| O-2 | `EurekaAgentService.ts:5097-5115` / `:5194` | `scope=subtree` 且无已登记后代时 `affected=[]` | M13 §2.2.1 字段表口述「subtree 必填非空」，但同表未给 `minItems`，且 schema/本叶测试口径（按任务书）只要求「不含 target 且唯一」 | 需 lead 裁决：契约表措辞与实现/schema 对齐（空子树合法）还是要求 non-empty |
| O-3 | `EurekaAgentService.ts:5230-5232` | 无 `parentSessionId` 时返回 `{ok:true, state:'cancelled', scope}`（无 record，即使 `final.state==='failed'`） | 契约只要求「不生成 record、只回 result」，未规定 `ok`；record 缺失下 UI 应为 `unknown` | 记录即可；若 UI 以 `ok:true` 当「已确证终止」需在 R2-3 以 record 缺失优先判 `unknown` |

> 结论：**未发现与 schema 直接冲突的生产违约**；O-1/O-2 属边界口径，需 lead 明确后由对应叶处理。

## 8. 残余 / 当前不可判定

1. **record 缺失 ⇒ UI `unknown` 的真实渲染落点属 R2-3**：本叶只落测试侧投影契约 `projectTerminalUiState`（纯函数，测试内），未改生产 UI；真实 UI/DOM 未验证。
2. **真机未跑**：未启 dev/核/桥，未连 4093/8770/9333，未做 MDLT/CDP；本叶是通道 A（机械化测试）证据，不含通道 B。
3. **未跑 `typecheck:node`**：任务书 §3 只指定 vitest 两文件跑；新增类型均取自现有投影类型，未引入 `@ts-expect-error` 之外的 TS 新面。若 lead 要求 L0-e 全绿，需另行排期（属组长统筹）。
4. **O-1/O-2** 见 §7，当前不可判定其处置归属，待 lead 裁决；不影响本叶判据全绿。
5. **idempotency 重放语义**（同 key 返回同一 record / 只跑一次停链）属 R2-1 生产实现范围，本叶未以 mock 重测（避免与 R2-1 证据重复）。

## 9. 回退

- 回退快照与精确行锚：`test_reports/f27/r2r3/g2/wp-2/rollback/ROLLBACK.md`
- 要点：本仓 `main` 分支**无提交**，不可 `git checkout --`；改动为「A 文件 import 两行 + A:219-725 追加 + B:150-286 追加」，按行锚删除即回退到旧态（A=215 行 / B=148 行）。

## 10. 闭合声明

**本叶不自称闭合。** 已交付 = 判据实现 + RED/GREEN 证据 + 观测登记；闭合判定（含 O-1/O-2/O-3 处置、与 R2-3 的接口确认、typecheck 复跑结果）留给 lead / GN-004 / 人类。

## 11. 续接修复（2026-10-24，lead 裁决后同日）

### 11.1 lead 裁决（本叶 3 项观测的分派，已收悉）

| 观测 | 裁决 |
|---|---|
| O-1 `note` 无 120 字钳制 | 分派 **R2-1**（主进程防守）+ **R2-3**（UI 钳制） |
| O-2 subtree 空 `affected` | 按 schema / A6「实际后代」解释，**接受空数组** |
| O-3 record 缺失 `unknown` 优先 | 归 **R2-3** 消费 |

⇒ O-1/O-2/O-3 在本叶转为**已分派项**，不再列为本叶残余；本叶不代改。

### 11.2 修复：`expectInvalidWith` 未使用局部量（TS6133）

- 文件/位置：`clusterActionsContract.test.ts:288-297`（原 `:289-294`）
- 原状（续接前）：

```ts
const errors = (validate.errors ?? []).map((error) => `${error.instancePath} ${error.message}`).join('; ')
expect(ok, `reject_code=${rejectCode}; expected INVALID but passed: ${JSON.stringify(payload)}`).toBe(false)
```

- 修后：`errors` 纳入失败消息，语义不变（仍先断言 `ok === false`，再断言结构化错误存在）：

```ts
const errors = (validate.errors ?? []).map((error) => `${error.instancePath} ${error.message}`).join('; ')
expect(
  ok,
  `reject_code=${rejectCode}; expected INVALID but passed: ${JSON.stringify(payload)}; ajv=${errors}`
).toBe(false)
expect(validate.errors, `reject_code=${rejectCode}; 拒绝必须有结构化错误`).toBeTruthy()
```

- 负例仍精准：负向断言的双条件未变（`ok=false` + `validate.errors` 非空），仅失败消息新增 `ajv=<结构化错误串>` 便于复算归因。文件行数 725 → **728**，md5 `8ccdced7c1ee0aaf7e7a8a8bab9f9edf` → `19bc2b1e758b96abc833d12e2d61aa8c`。
- **未改其他文件**（`sessionStreamIpc.f27ClusterActions.test.ts` md5 仍 `702f1fc9cfbbd0ee02434bbfa76bb87f`；生产/public 0 改动）。

### 11.3 复跑证据

| 跑次 | 命令 | 结果 | 日志 |
|---|---|---|---|
| 测试（两文件，main project） | `vitest.mjs run --project main --reporter=verbose --no-color <A> <B>` | `rc=0`，`Test Files 2 passed (2)`，**`Tests 95 passed (95)`**，2.9s | `logs/GREEN_rerun_after_fix.log` |
| typecheck（L0-e `typecheck:node`） | `tsgo.js --noEmit -p tsconfig.node.json --composite false` | **`rc=0`**，stdout/stderr 均空（无 `error TS`） | `logs/TYPECHECK_NODE_after_fix.log` |
| 器械自检（负控，证明 typecheck 非空跑） | 同上，临时注入未使用局部量 `const __R22_TYPECHECK_CONTROL__ = 1` | **`rc=2`** + `error TS6133: '__R22_TYPECHECK_CONTROL__' is declared but its value is never read.`；注入后已按字节还原，md5 校验 `match: True` | `logs/TYPECHECK_NODE_negcontrol.log` |

- 运行方式：Python `subprocess` 调 `node.exe`，`cwd=D:\eureka_agent\cherry-studio-v1.9`，`creationflags=0x08000000`（无窗），`timeout=300s`。
- 负控意义：证明 `tsgo` 在本 project/本文件上**确实执行类型检查且能报 TS6133**，故 `rc=0` 不是「什么都没跑」的假绿。

### 11.4 续接后的残余（更新）

1. `record` 缺失 ⇒ UI `unknown` 的真实渲染落点 = **R2-3**（本叶仍只提供测试侧投影契约）。
2. 真机 / MDLT 未跑（本叶仅通道 A）；如需通道 B 由 R5 / lead 统一排期。
3. O-1 / O-2 / O-3 已分派（见 §11.1），本叶无待决项。
4. 本叶仍**不自称闭合**；闭合判定留 lead / GN-004。

