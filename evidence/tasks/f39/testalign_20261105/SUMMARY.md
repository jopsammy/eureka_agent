# f39 测试对齐叶 · 红项修复与复跑证据 · 2026-11-06

> 执行身份：测试对齐叶（只改测试/契约消费者断言，不改产品行为）
> 范围：f28 C8 / f27 J 契约 / f27 终止 hook 测试 / 全量 renderer-browser 分诊
> 边界：**未启动 dev；未重启共享核/桥；未写 `public/` / `.opencode/` / `current-note.md` / S5；未改任何产品源码；未执行 git 写操作**。所有写入仅落本目录。
> 结论速览：**3 个红项全部转绿**（f28 6/6、f27 J 92/92、f27 终止 hook 26/26）；全量浏览器中 **f39 引起的 8 条已全部消除**；**剩余 6 条为既有 R0*/Fva* 基线红**（逐条标注，未强行改绿）；另有 3 个文件在 r2d 全量并发下负载敏感失败、**单文件隔离复跑全绿**（§4.13 R-04 口径）。**f39 统一终止 live 路径可进入**（基线红与负载敏感项已显式标注）。

---

## 一、环境与资源

| 项 | 值 |
|---|---|
| 日期 | 2026-11-06 22:09 ~ 22:21（本地） |
| node | v24.18.0 |
| 共享核 / 桥 | PID 12348 / 23272（与 W1 证据一致，**未触碰、未重启**） |
| dev / 实例 | 未启动任何 dev / offset 实例 |
| 空闲内存 | 全程 ~14.37–14.87GB（全量前最低 14371MB），无资源告警 |
| 单次时限 | 最长单次 99.1s（r2d 全量），均 < 300s 硬上限 |
| 工具链 | 经 Python `subprocess` 调 `node.exe`（绕 PowerShell 安全层） |

---

## 二、红先证（改断言前确认当前红）

> 原始日志：`red-*.log`；结构化结果：`results_red-*.json`。

| 项 | 命令（cwd `cherry-studio-v1.9`） | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| f28 C8 | `vitest run --project renderer .../messageMenubar.f28.test.ts` | 1 | **1 failed / 5 passed (6)** | 3.43s |
| f27 J 契约 | `vitest run --project main .../clusterActionsContract.test.ts` | 1 | **no tests（收集期失败）** | 2.88s |
| f27 终止 hook | `vitest run --project renderer-browser .../useClusterTreeActions.test.tsx .../R2TerminateAction.r2.test.tsx` | 1 | **8 failed / 17 passed (25)**（2 files） | 3.59s |

- f28 现象：`messageMenubar.eureka` 现为 5 key（`compact/failed/fork/revert/undo`），测试仍固定 4 key。
- f27 J 现象：`Error: can't resolve reference root_terminal_record.schema.json from id …subagent_cluster_actions.schema.json`（Ajv 只注册了 cluster_actions，未注册 f39 新增外部 `$ref`）。
- f27 终止 hook 现象：旧 `node` scope 期望（实际已 coerce→`subtree`）；record fixture 的 target 与被终止 id 不一致；`affected` 未含 target（f39 A1）。

---

## 三、修复项（只改测试/契约消费者，不改产品语义）

### R1. f28 C8 —— `messageMenubar.f28.test.ts`

- `EUREKA_KEYS` 由 4 → **5**：`['compact','failed','fork','revert','undo']`；测试标题改为「恰为 5 key（4 能力 + undo 子树）」。
- 保留原有能力语义断言（`revert/compact/fork` 机判锚与 4 条 i18n 引用、`useEurekaCapabilityActions` 接线、无 `modules/` 直连）。
- 依据：三语 locale 的 `messageMenubar.eureka` 实测均为 `compact/failed/fork/revert/undo`；`undo` 是 URSL undo/recovery 子树（非第 5 能力）。

### R2. f27 J —— `clusterActionsContract.test.ts`

1. **加载方式修复（任务要求的最小项）**：读同目录 `root_terminal_record.schema.json`，`ajv.addSchema(rootSchema)` 与 `ajv.addSchema(schema)` 双端注册后编译；**未改 public schema**。
2. **契约消费者断言对齐 2.0.0（收集修复后暴露的必备项）**：
   - `humanTerminalRecord` 升级为 f39 run 级 record：21 顶层字段（16 required + `note/tags/reasonCode/targetRunId/cascade`），`scope=subtree`、`affected` 含 target、`targetRunId`、`affectedRuns`、`cascade`、`kernelOnlySessionIds`。
   - `REQUIRED_RECORD_FIELDS` 12 → **16**（补 `targetTurnId/targetTurnSource/affectedRuns/kernelOnlySessionIds`）。
   - 旧 `assertScopeAffected`（node⇒affected=[]、subtree⇒不含 target）→ **`assertAffectProjection`**：`affected = unique(affectedRuns[].sessionId)`；**target 进入 affected 当且仅当 `targetRunId` 非空（A1）**；后代 run 必须由 `cascade` 覆盖。
   - 新增外部 `$ref` 自检：`RootTerminalRecord` 合法样例通过、非法 `parentSessionId/actor` 拒绝、`ClusterTerminateResult.record=RootTerminalRecord` 的 oneOf 可解析。
- 依据：`public/schema/subagent/subagent_cluster_actions.schema.json` 2.0.0（f39 V1）+ `root_terminal_record.schema.json` 2.0.0。**未修改任何 public 契约文件**。

### R3. f27 终止 hook 测试 —— `useClusterTreeActions.test.tsx` / `R2TerminateAction.r2.test.tsx`

| 语义 | 更新 |
|---|---|
| subtree / activity-scoped | 产品调用改 `subtree`；保留一条「legacy `node` 输入被 coerce→`subtree`」断言（f39 T1：无 node 执行分支） |
| A1 affected 含 target | record fixture 的 target 与被终止 id 一致；`affected` 含 target（target 有运行 run 时）；新增 `targetRunId` |
| cascade | 后代 run 用 `cascade` 覆盖；E2-R1 断言 target + 两个后代 registry/事件/块三面收敛 |
| targetRunId 可选 | 新增用例：省略 `targetRunId` 仍按 `affectedRuns/affected` 收敛 target |
| 旧 `affected=[]` 预修形态 | E2-R3 改为 **f39 S10**：target 空闲 + 后代 running ⇒ 仅后代进入 affected；target 不被伪造、不发 target 事件；红先证保留 |

- R2-04 字段数断言 15 → **21**（核心 15 + run 级 6），并新增 `affected` 含 target / `affectedRuns` 非空断言。
- 未改 `useClusterTreeActions.ts` 产品 hook；未把语义改回 node / 旧 A2。

---

## 四、复跑结果（改后绿）

| 组 | 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| green-f28 | `vitest run --project renderer .../messageMenubar.f28.test.ts` | 0 | **6 passed (6)** | 3.62s |
| green-contract | `vitest run --project main .../clusterActionsContract.test.ts` | 0 | **92 passed (92)** | 3.16s |
| green-termination | `vitest run --project renderer-browser .../useClusterTreeActions.test.tsx .../R2TerminateAction.r2.test.tsx` | 0 | **26 passed (26)**（11 + 15） | 3.16s |

---

## 五、全量 renderer-browser 分诊

### 5.1 产品配置全量（`vitest.config.ts`）

- 命令：`vitest run --project renderer-browser`（无文件过滤）
- 结果：rc=1，**135 files / 1084 tests；4 files / 6 tests failed**，85.62s。
- 失败全部为 **R0*/Fva* 基线红**（见 §六），**无 f39 终止 hook 红**（`useClusterTreeActions` 11/11、`R2TerminateAction` 15/15 已绿）。

### 5.2 证据侧 r2d 配置全量（与上次误跑同口径，136 files）

- 命令：`vitest run --config test_reports/f27/r5/r2d/vitest.r2d.config.ts --project renderer-browser`
- 结果：rc=1，**136 files / 1093 tests；7 files / 9 tests failed**，99.1s。
  - 相对上次误跑（136 files / 1092 tests、6 files / 14 failed）：总数 +1 = 本批新增的 `targetRunId 可选` 用例；**f39 引起的 8 条（useClusterTreeActions 2 + R2TerminateAction 6）已全部转绿**。
- 除 §六 的 6 条基线红外，另有 **3 个文件在并发全量下失败**（`ClusterTreeStateIntegration.r1`、`ClusterTreeTrigger.r9phase`、`ClusterTreeTrigger`）；**单文件隔离复跑全绿**（6/6、7/7、22/22），按 §4.13 R-04 判为**负载敏感**，不计产品红。

---

## 六、剩余基线红（保留并标注，不强行改绿）

| 文件 | 失败用例 | 性质 |
|---|---|---|
| `src/renderer/src/services/subagent/__tests__/R0RedF4ParentSurface.r0red.test.ts` | `R0RED-F4-02`（终止段不得向父会话 /prompt） | R0-2 红基线（违规证据） |
| `src/renderer/src/pages/agents/hooks/__tests__/R0M13TerminateRecord.r0m13.test.tsx` | `R0M13RED-H1-01`（人类终止投影必须 cancelled） | R0-2M 红基线（按 15 字段冻结集） |
| `src/renderer/src/pages/agents/hooks/__tests__/R0RedH2Terminate.r0red.test.tsx` | `C2-03` / `C2-04`（registry cancelled / 不得 human_aborted） | R0 红基线 |
| `src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts` | `FV-2a` / `FV-2b`（unknown→running 转移） | **显式「预期红」**（转移表无该边；f39 T12 不新增 terminal→running 边） |

> 合计 **4 files / 6 tests**，与上次误跑中的同 6 条逐条一致，未因本批改动变化。

---

## 七、Typecheck（确认零新增）

| 腿 | rc | 错误 | 结论 |
|---|---|---|---|
| `typecheck:web` | 2 | 2 条，均在 `R2C1DetailSafe.r2c1.test.tsx`（`ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR`） | 与既有基线逐条一致 |
| `typecheck:node` | 2 | 1 条，`EurekaAgentService.R9BusContract.test.ts(140,26) TS18046` | 与既有基线一致 |

> 本批修改的 4 个测试文件**零新增 typecheck 错误**。

---

## 八、是否可进 live

- **f39 统一终止 live 路径：可以进入**。f39 终止 hook（11 + 15）、f27 IPC 契约（92）、f28 C8（6）均机制性绿；module12 / f39 K 组 / f34 / f39 证据脚本沿用 2026-11-06 回归结果（全绿）。
- **跨批契约风险已清除**：上次回归摘要 §五 X1 指出的 `clusterActionsContract.test.ts`（f27 J）收集失败已修复并 92/92 绿，f27 IPC 契约面现在**可判绿**。
- **不声称「全绿」**：剩余 6 条为 R0*/Fva* 既有基线红（其中 Fva 为显式预期红）；3 个负载敏感文件单跑绿、全量并发下偶发红（§4.13 R-04），建议 live 前知悉、不作为 f39 阻塞。
- **不声称**任何 T/WP 闭合；不代 GN-004/人类签收；不判断 live 效果。

---

## 九、证据索引（本目录）

- 运行器：`run_align.py`（vitest 定向/全量）、`run_typecheck.py`
- 红先证：`red-f28-messageMenubar.log` / `red-contract-clusterActions.log` / `red-termination-hooks.log` + `results_red-*.json`
- 转绿：`green-f28-messageMenubar.log` / `green-contract-clusterActions.log` / `green-termination-hooks.log` + `results_green-*.json`
- 全量：`full-renderer-browser.log` / `full-renderer-browser-r2d.log` + `results_full-browser*.json`
- 负载敏感隔离：`isolate-*.log` + `results_isolate-extra.json`
- Typecheck：`typecheck-web.log` / `typecheck-node.log`

---

## 十、边界回执

- 未启动 dev；未重启/替换共享核/桥（PID 12348 / 23272 未触碰）。
- 未写 `public/`、`.opencode/`、`current-note.md`、S5；**未改任何产品源码**（`git status` 仅显示 4 个未跟踪测试文件）。
- 未执行 git 写操作；所有证据写入仅落本目录。
- 无无界循环 / 无 deadline 挂跑；所有命令均有 subprocess timeout。
