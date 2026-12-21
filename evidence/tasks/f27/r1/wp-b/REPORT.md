# R1-2 finish 证据门（W1-β / G1 叶）证据报告

> 叶身份：W1-β / G1（状态真相组）叶 R1-2。**本报告只覆盖本叶**；不宣称 W1-β / G1 组闭合。
> 日期：2026-10-23。写面：`subagentCallbacks.ts` + `callbacks/__tests__/**`（未改 `subagentState.ts`、未改 `vitest.config.ts`、未改 schema/public/opencode/.trae/AGENTS/current-note）。
> 回退点：`test_reports/f27/r1/snapshots/pre/`（`MANIFEST.sha256.json`；含 `subagentCallbacks.ts` 与相关测试原件）。

---

## 1. 组级契约映射

| 组级契约 | 本叶落地 | 证据 |
|---|---|---|
| 出生不得产生 `completed/succeeded` 证据 | 本轮不改出生路径（R1-1 桥侧职责）；本叶只保证 finish 不得把无证据帧洗成完成 | R0RED-C1-01..03 GREEN |
| `busy` 只能来自真实 `session.status=busy` 观测 | 本叶不新增 busy 来源；`consumeRestoredAuthorityStatus` 只消费帧内已有 `status` | 无 busy 伪造写面 |
| `completed/succeeded` 仅在显式完成词表（或独立证据）时成立 | `eventCompleted = completed/succeeded/done/success` 才 `DONE` | `subagentCallbacks.ts:429-441`；R1-2-A4 |
| `undefined`/`running`/词表外/无证据 idle ⇒ `UNKNOWN`（fail-closed） | `nextStatus` 其余分支一律 `UNKNOWN`；restored 缺省/词表外不伪造 | `subagentCallbacks.ts:435-441`；R0RED-C1-01..03 / R1-2-A6 / R18J2 R7b |
| 不把 `unknown` 洗成 `succeeded` | `unknown` 既非完成族也不默认 DONE（落 `UNKNOWN`） | `projectSubagentState` 断言（C1-04、R7b、A6） |
| 不新增 `cause`、不改 schema、不新增第二状态源 | 复用 `subagentStateRegistry` 既有 `ingestMadokaStatus` / `reopenMadokaStatus` / `isTerminalState`；`subagentState.ts` 零改动 | `subagentCallbacks.ts:484-519` |

---

## 2. 改动（改前 → 改后）

### 2.1 `subagentCallbacks.ts`

| 位置（改前快照 → 改后） | 改动 |
|---|---|
| 导入 `@renderer/services/subagent/subagentState`（:9）→ `:9-14` | 追加 `isTerminalState`（`deriveProjections` / `mapMadokaStatus` / registry 原样保留） |
| `settleFinishOnBlock`（:409-467）→ `:414-472`；`nextStatus`（:417-426）→ `:423-441` | 新增显式 `eventCompleted` 完成词表；其余（缺省/undefined、running/pending/processing/streaming/idle、词表外如「已闭合」）统一 `UNKNOWN`。失败族 `FAILED`、显式 `unknown` ⇒ `UNKNOWN`、`priorTerminal && !correctionAllowed` 幂等保持、correction 仅失败路径 —— 全部保留 |
| 新增 `consumeRestoredAuthorityStatus`（`:484-519`） | restored 早退的权威消费：`running` ⇒ registry 运行态（已是终态/unknown 时用既有 `reopenMadokaStatus` 走 legal path）；`succeeded`/`failed` ⇒ `ingestMadokaStatus`；缺省/词表外不伪造。不改 `TRANSITIONS`、不新增状态源 |
| `handleSubagentStart` ① `existingBlockId` 早退（:711-727 → `:763-783`） | 早退前若 `event.restored === true` 调用 `consumeRestoredAuthorityStatus(..., 'duplicate-in-message')`（`:780-782`） |
| `handleSubagentStart` ② `hasRestoredBlockInTopic` 早退（:731-739 → `:787-796`） | 早退前调用 `consumeRestoredAuthorityStatus(..., 'restored-duplicate-in-topic')`（`:795`） |

### 2.2 `subagentState.ts`

**零改动**（既有原语已足够：`reopenMadokaStatus` = remove + re-ingest，显式绕开未授权的 `unknown→running` 边）。

---

## 3. 先红先证证据

### 3.1 `R0RedF1Finish.r0red.test.ts`（强制基线复跑）

- RED 日志：`wp-b/red_r0red_f1.log` — 命令 = `node.exe node_modules/vitest/vitest.mjs run --project renderer-browser --reporter=verbose --no-color <file>`，exit **1**，**4 failed | 2 passed (6)**，墙钟 **5.464s**（deadline 280s）。4/4 均 `AssertionError`：
  - C1-01/02/03：`AssertionError: F-C1-FINISH-EVIDENCE-01：无 finish 证据必须 unknown（fail-closed）: expected 'done' to be 'unknown'`
  - C1-04：`AssertionError: unknown 是合法一等终态，不得被读成成功: expected 'succeeded' not to be 'succeeded'`
- GREEN 日志：`wp-b/green_r0red_f1.log` — exit **0**，**6 passed (6)**，墙钟 **4.935s**。

### 3.2 新增 `R1FinishEvidence.r1.test.ts`（A4/A5/A6）

- 文件由 G1 lead 预登记于 `vitest.config.ts` include（本叶未改配置）。
- **RED（对改前快照产品跑）**：`wp-b/red_r1_new_A4A5A6.log` — 将 `snapshots/pre/.../subagentCallbacks.ts` 临时回填后运行（运行后已恢复改后文件），exit **1**，**3 failed | 1 passed (4)**，墙钟 **5.588s**，3/3 均 `AssertionError`：
  - `restored 权威 running 必须被消费，registry 不得停留 succeeded: expected 'succeeded' not to be 'succeeded'`（message 级早退 A5）
  - `topic 级早退同样不得丢弃权威 running: expected 'succeeded' not to be 'succeeded'`（topic 级早退 A5）
  - `expected 'done' to be 'unknown'`（A6：finish 先到 + 无 status）
  - 1 passed = A4 正例（显式 `completed` ⇒ DONE + succeeded；改前后均过，作为非恒真对照）。
- **GREEN（改后产品）**：`wp-b/green_r1_new_A4A5A6.log` — exit **0**，与 R0RedF1Finish 合跑 **10 passed (10)**，墙钟 **5.305s**；单文件复跑 `wp-b/rerun_02_R1FinishEvidence_r1_test_ts.log` = **4 passed (4)**。

> 说明：C1-01..03 的「缺省/running/词表外 ⇒ UNKNOWN」由 R0RedF1Finish 覆盖；新文件不重复，仅补 A4 正例、A5 两处早退、A6 孤儿缓冲。

---

## 4. 既有测试复跑（逐文件）

命令统一：`node.exe node_modules/vitest/vitest.mjs run --project <project> --reporter=verbose --no-color <file>`（Python `subprocess` + `creationflags=0x08000000`，cwd = `D:\eureka_agent\cherry-studio-v1.9`，单次 deadline 280s）。

### 4.1 `--project renderer-browser`（7 个已登记文件；全绿）

| 文件 | exit | Tests | 墙钟 | 日志 |
|---|---|---|---|---|
| R0RedF1Finish.r0red.test.ts | 0 | 6 passed (6) | 6.276s | `wp-b/rerun_01_R0RedF1Finish_r0red_test_ts.log` |
| R1FinishEvidence.r1.test.ts | 0 | 4 passed (4) | 4.993s | `wp-b/rerun_02_R1FinishEvidence_r1_test_ts.log` |
| R18J2OrphanFinishBuffer.test.ts | 0 | 11 passed (11) | 5.320s | `wp-b/rerun_03_R18J2OrphanFinishBuffer_test_ts.log` |
| SubagentBlockPersistIdempotency.test.ts | 0 | 9 passed (9) | 4.970s | `wp-b/rerun_04_SubagentBlockPersistIdempotency_test_ts.log` |
| SubagentCallbacks.f20b4framestamp.test.ts | 0 | 4 passed (4) | 5.075s | `wp-b/rerun_05_SubagentCallbacks_f20b4framestamp_test_ts.log` |
| Fva1B1ReconcileUnknown.test.ts | 0 | 2 passed (2) | 5.051s | `wp-b/rerun_07_Fva1B1ReconcileUnknown_test_ts.log` |
| SubagentOwnershipKeys.test.ts | 0 | 6 passed (6) | 4.990s | `wp-b/rerun_11_SubagentOwnershipKeys_test_ts.log` |

### 4.2 未登记于 `renderer-browser` include 的 11 个文件（`renderer` project 复跑；全绿）

> **口径偏离（必须登记）**：以下 11 个文件**不在 `vitest.config.ts` 的 `renderer-browser.include` 白名单内**（该 project 为显式 allowlist，不是 glob）。以 `--project renderer-browser` 运行会得到 `No test files found, exiting with code 1`（证据：`wp-b/rerun_06...18` 日志）。本叶**不得修改 `vitest.config.ts`**，故改以 `--project renderer`（glob 覆盖全部 `src/renderer/**`）复跑。这些是 service/state 非 DOM 测试；`renderer` project 在 jsdom 下运行通过，不涉及 AGENTS §4.8 的组件双实例问题。**该口径偏离须由 G1 lead 收口时确认**。

| 文件 | exit | Tests | 墙钟 | 日志 |
|---|---|---|---|---|
| SubagentRestoredReplay.test.ts | 0 | 10 passed (10) | 4.685s | `wp-b/rendererproj_fix_SubagentRestoredReplay_test_ts.log` |
| SubagentBatchParallel.test.ts | 0 | 3 passed (3) | 4.319s | `wp-b/rendererproj_02_SubagentBatchParallel_test_ts.log` |
| SubagentCoverageConsistency.test.ts | 0 | 5 passed (5) | 4.525s | `wp-b/rendererproj_03_SubagentCoverageConsistency_test_ts.log` |
| SubagentNestedRetention.f19r4.test.ts | 0 | 3 passed (3) | 4.359s | `wp-b/rendererproj_04_SubagentNestedRetention_f19r4_test_ts.log` |
| SubagentReloadRestoreDedup.f19r4b.test.ts | 0 | 4 passed (4) | 4.698s | `wp-b/rendererproj_fix_SubagentReloadRestoreDedup_f19r4b_test_ts.log` |
| SubagentTopicScopeStaleMessageId.f21r13c.test.ts | 0 | 3 passed (3) | 4.225s | `wp-b/rendererproj_06_SubagentTopicScopeStaleMessageId_f21r13c_test_ts.log` |
| F20B6F1OnErrorSubagentGuard.test.ts | 0 | 3 passed (3) | 3.619s | `wp-b/rendererproj_07_F20B6F1OnErrorSubagentGuard_test_ts.log` |
| F20B6SubagentRePutGuards.test.ts | 0 | 7 passed (7) | 4.176s | `wp-b/rendererproj_08_F20B6SubagentRePutGuards_test_ts.log` |
| R12BOnCompleteSubagentGuard.test.ts | 0 | 2 passed \| 1 skipped (3) | 3.922s | `wp-b/rendererproj_09_R12BOnCompleteSubagentGuard_test_ts.log` |
| subagentState.test.ts | 0 | 41 passed (41) | 4.024s | `wp-b/rendererproj_10_subagentState_test_ts.log` |
| subagentStateWiring.test.ts | 0 | 7 passed (7) | 4.587s | `wp-b/rendererproj_11_subagentStateWiring_test_ts.log` |

`R12BOnCompleteSubagentGuard` 的 1 skipped 为既有跳过（未放宽/未删除）。

---

## 5. 反向锁处理（旧期望引文 + 意图保真）

### 5.1 `R18J2OrphanFinishBuffer.test.ts`

- 旧夹具（逐字引文，保留于 :144-149）：`status: '已闭合'`（词表外）；R1/R2/R3/R6/R7 多处 `expect(block.status).toBe(MessageBlockStatus.DONE)`。旧口径：finish 缺省/词表外 ⇒ DONE；R1-2 反转为 UNKNOWN。
- 处理：夹具改显式完成证据 `status: 'completed'`（:156），配对/字段级/幂等/TTL/容量意图零变化；另加 **R7b 负例**（:365-384）：词表外「已闭合」与缺省 status ⇒ `UNKNOWN`，且 registry 不得 `succeeded`。
- 结果：11 passed（原 9 + 新 2）。

### 5.2 `SubagentBlockPersistIdempotency.test.ts`

- 旧夹具（逐字引文，保留于 :191-195 / :223-224）：`{ type: 'subagent-finish', ref: REF, anchorPath: 'a.md', decision: 'ok' }`（无 status）+ 期望 `DONE`（原 :191 / :218 处）。旧口径：finish 缺省 ⇒ DONE；R1-2 反转为 UNKNOWN。
- 处理：两处置为显式 `status: 'completed'`（:196 / :225），字段级合并/不覆盖他人字段/幂等意图零变化；另加 **负例**（:314-321）：缺省 status ⇒ `UNKNOWN`。
- 结果：9 passed（原 8 + 新 1）。

### 5.3 `SubagentReloadRestoreDedup.f19r4b.test.ts`（复跑中新发现的同族反向锁）

- 旧夹具（逐字引文，保留于 :283-289）：`subagent-finish` 无 status + `expect(block?.status).toBe(DONE)`（配对回归用例 T4）。旧口径：缺省 ⇒ DONE。
- 处理：补显式 `status: 'completed'`（:296）；T4 的「确定性重键后按 childSessionId 配对」意图零变化。
- 结果：4 passed。

### 5.4 `SubagentRestoredReplay.test.ts`（预存红，非 R1-2 引入）

- 改前快照复跑证据：`wp-b/pre_subagentRestoredReplay_renderer.log` — 同一文件在**改前产品**上亦 **1 failed | 9 passed**（`C4-非终态（running）`）。故非本叶产品回归。
- 旧期望（逐字引文，保留于 :279-282）：`expect(ctx.smartBlockUpdate).not.toHaveBeenCalled()` + registry `unknown`；该期望与 F20 批4 R-1/B1 的「权威 running 写回」已矛盾（陈旧锁）。
- 处理：按现行组级契约更新为「权威 running 被消费 ⇒ 块写回 `WRITING` + registry `running`」（:274-291）。未删测试、未放宽断言。
- 结果：10 passed。

---

## 6. 静态检查

- 命令：`node.exe node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false`（cwd = cherry，Python `subprocess` + 无窗旗标）。
- 结果：exit **0**，墙钟 **3.15s**，stdout 空（tsgo 成功无输出）；日志 `wp-b/typecheck_web.log`。
- `L0-e typecheck:web` 腿 = **0 error**。

---

## 7. 残留 / 当前不可判定

1. **口径偏离（须 G1 lead 确认）**：11 个必跑文件未登记于 `renderer-browser` include，无法用指定 project 运行；本叶以 `renderer` project 替代并全绿。若要严格 `renderer-browser`，须由 G1 lead 单点登记 include（本叶不得改 `vitest.config.ts`）。
2. **restored 早退只消费 registry，不重写块状态**：A5 判据（组级要求）是 registry 不得停留 `succeeded`；块层 `DONE` 状态未回写 `WRITING`。本叶按目标 3-2「在 registry 消费权威戳」执行；块层一致性建议在 R1-4 集成面复核（登记为残余，不冒充已闭合）。
3. **`consumeRestoredAuthorityStatus` 仅在 `event.restored === true` 时消费**：live 重复 start 不消费 `status`（与权威戳「仅 restored 帧携带」的帧契约一致；防 live 帧新语义）。
4. **反向锁改动的审查**：§5.1-5.4 的夹具补 `status:'completed'` 属测试意图保真改写（非放宽）；GN-004 收口审查应复核引文与意图。
5. **未跑**：MDLT/CDP/真机/playwright 真机、dev/核/桥启动、git commit（均按叶约束不做）。

## 8. 结论

本叶（R1-2）可判**闭合**：组级契约映射齐备；`R0RedF1Finish` 4 RED → 全绿；新增 A4/A5/A6 两跑（3 RED AssertionError → 4 GREEN）；18 个必跑文件全绿（7 个 `renderer-browser` + 11 个 `renderer` 替代，口径偏离已登记）；`typecheck:web` exit 0。**不宣称 W1-β / G1 组闭合**。

---

## 9. 追补：registry.has（R1-4 集成前置）

> 动机：`get()` / `project()` 对**未登记** id 返回默认 `requested`（+ 当期 asOf）。R1-4 集成若以投影直接分桶，**缺席节点（冷启动 / DB-only 行）会被误放进 requested 桶**，违反组级契约「未知 / 缺席 ⇒ unknown（fail-closed）」。本追补只加**只读查询**，不改状态机语义、不改 schema、不新增状态源。

### 9.1 改动（file:line）

| 文件 | 位置 | 内容 |
|---|---|---|
| `src/renderer/src/services/subagent/subagentState.ts` | `:469-476` | 新增 `has(sessionId: string): boolean` ⇒ `this.records.has(sessionId)`；纯查询、零副作用（不造记录）。`TRANSITIONS` / `get` / `project` / ingest 全部零改动 |
| `src/renderer/src/services/subagent/__tests__/subagentState.test.ts` | `:322-340` | 新增用例：未登记 ⇒ `has=false` 且 `size` 不变；`apply('c1','spawning')` 后 ⇒ `true`；`remove` 后 ⇒ `false`；另一 registry `ingestBlockStatus('c2','writing')` 后 ⇒ `true` |

### 9.2 两跑（先红先证）

- **RED**：`wp-b/followup_subagentState_red.log` — 命令 = `node.exe node_modules/vitest/vitest.mjs run --project renderer --reporter=verbose --no-color src/renderer/src/services/subagent/__tests__/subagentState.test.ts`（该文件未登记于 renderer-browser include），exit **1**，**1 failed | 41 passed (42)**，墙钟 **3.652s**；失败原文 `TypeError: reg.has is not a function`（属「方法未加」的预期红形态，非 `AssertionError`）。
- **GREEN**：`wp-b/followup_subagentState.log` — exit **0**，**42 passed (42)**，墙钟 **3.944s**。

### 9.3 追补复跑

| 文件 | project | exit | Tests | 墙钟 | 日志 |
|---|---|---|---|---|---|
| R0RedF1Finish.r0red.test.ts | renderer-browser | 0 | 6 passed (6) | 3.555s | `wp-b/followup_R0RedF1Finish.log` |
| R1FinishEvidence.r1.test.ts | renderer-browser | 0 | 4 passed (4) | 3.409s | `wp-b/followup_R1FinishEvidence.log` |

`typecheck:web`：exit **0**，墙钟 **15.429s**，日志 `wp-b/typecheck_web_followup.log`（stdout 空 = 0 error）。

### 9.4 残余

- `has()` 为只读在场判定；R1-4 集成须以 `has(id) ? project(id) : 'unknown'` 的口径分桶（本叶不写集成代码）。
- 未改 `vitest.config.ts` / 其他叶文件 / schema；`subagentState.ts` 其余部分与 R1-2 结束时一致（仅追加 `has` 与其注释）。
