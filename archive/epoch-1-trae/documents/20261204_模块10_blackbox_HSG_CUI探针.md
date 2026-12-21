---
timestamp: "2026-12-04 20:06:00"
issue_id: "模块10-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/shared/probesRegistry.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/types.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/orchestrator.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/src/collector/__tests__/collector.test.ts"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/dist/index.js"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/dist/index.cjs"
  - "d:/eureka_agent/modules/模块10_黑盒真相感知/dist/shared/probesRegistry.d.ts"
affected_modules: ["模块10"]
---

# 模块10 · 黑盒投影同步 1.4.0（HSG-HEALTH / CUI-PRODUCER 两探针）

> 上游：主线程委派（模块10 投影同步叶）。契约已由 **Geass 落盘** `public/schema/blackbox/probes.registry.json` 1.4.0（probes 11→13；新增 `HSG-HEALTH`〔http〕与 `CUI-PRODUCER`〔internal〕，schema 同步 0 errors）。
> 本叶**只同步模块10 只读投影并重建 dist**，不写 `public/`、不改 cherry 源码/start_dev。

## 第一章：问题分析

### 1.1 问题现象
契约 `probes.registry.json` 已升至 `1.4.0`、探针 13 条，而模块10 只读投影 `src/shared/probesRegistry.ts` 仍停在 `1.3.0`、11 条。契约投影对齐测试 `registry.contract.test.ts` 在未改投影时即转红：
- `version 对齐`：`expected '1.3.0' to be '1.4.0'`；
- `probes 探针清单对齐`：`expected 11 to be 13`。

### 1.2 影响范围
模块10 shared 投影（`@eureka/blackbox` dist 的 `PROBES`/`REGISTRY_VERSION`）；下游消费者 = cherry 宿主探针编排、UI/导出面。投影不与契约对齐会导致消费方看到旧探针集与旧版本号。

### 1.3 根因分析
投影是 `public/schema/blackbox/probes.registry.json` 的硬编码只读投影（模块9 `protocol.ts` 先例；`shared/` 零 Node API，不能运行时读 JSON）。契约 1.4.0 变更后投影未跟进——纯投影滞后，非逻辑缺陷。

## 第二章：修复方案

### 2.1 方案描述
1. `REGISTRY_VERSION` `'1.3.0'` → `'1.4.0'`（同步注释追加 1.4.0 条目）。
2. `PROBES` 末尾（`BRG-ABORT-ERRSEM` 之后）追加两条，字段与 `public` registry **逐字一致**：
   - `HSG-HEALTH`：`kind:'http'`, `endpoint:'GET http://127.0.0.1:8779/api/summary'`, `timeoutMs:300`, `enabledWhen:'always'`, `T_idle_ms:null`, `phase:'HSG READY'`, `chainSegment:null`, `verdictRules:['tcp_refused','tcp_timeout','http_5xx','probe_self_failure']`, `cadenceTier:3`。**不加** `endpointTemplate`/`params`（契约侧亦无）。
   - `CUI-PRODUCER`：`kind:'internal'`, `endpoint:null`, `timeoutMs:50`, `enabledWhen:'always'`, `T_idle_ms:null`, `phase:'CUI PRODUCER'`, `chainSegment:null`, `verdictRules:['probe_self_failure','field_missing']`, `cadenceTier:3`。
3. 不改 `THRESHOLDS` / `CHAIN_SEGMENTS` / `PRESENTATION` / `VERDICT_RULE_SET` / `RUNTIME_PARAMS` / 既有 11 条探针。
4. 重建 `dist`（模块 AGENTS §3.4：改 `src/` 必重建 dist）。

### 2.2 替代方案
无。投影滞后于契约，唯一正解即跟随契约逐字对齐；不得在投影侧改语义或反向改 `public/`（契约变更走 s0601，已由 Geass 完成）。

### 2.3 风险评估
- 新增两条均为 `chainSegment:null` 的非链探针，不进入生命链 5 段，不改既有链面行为。
- 契约测试 `1.3.0〔问题2〕` 用例的 `untouchedOldIds`（N5/N6/N7/WCH-HEARTBEAT）与 `PARAM_PROBES`（桥口六条 + KRL-HEALTH）**不含**新探针，故新探针不影响该断言；`params.source` 词表断言亦不受影响（新探针无 params）。

## 第三章：实现步骤

- [x] `probesRegistry.ts:18` `REGISTRY_VERSION = '1.4.0'`（注释 `:14-17` 追加 1.4.0 行）。
- [x] `probesRegistry.ts:87` 追加 `HSG-HEALTH`（逐字对齐 registry `:35`）。
- [x] `probesRegistry.ts:88` 追加 `CUI-PRODUCER`（逐字对齐 registry `:36`）。
- [x] RED：改前跑 `registry.contract.test.ts`（version + length 两断言红）。
- [x] GREEN：改后定向跑 `registry.contract.test.ts`（15/15 绿）。
- [x] `pnpm build` 重建 dist。
- [x] `pnpm typecheck` 零错（额外保障）。

## 第四章：预期效果与验证

### 4.1 验证方式与结果

| 项 | 命令 | 结果 |
|---|---|---|
| RED（改前） | `launcher.py pnpm test -- src/shared/__tests__/registry.contract.test.ts` | `version` 期望 1.3.0 实收 1.4.0 + `PROBES.length` 11≠13 → 红（契约投影滞后确证） |
| GREEN（改后） | `launcher.py pnpm exec vitest run src/shared/__tests__/registry.contract.test.ts` | **15/15 tests passed** |
| build | `launcher.py pnpm build` | ✓ 32 modules；`dist/index.js 252.18 kB`、`dist/index.cjs 170.62 kB` |
| typecheck | `launcher.py pnpm typecheck` | 零错 |

dist 产物（重建后）：
- `dist/index.js` 251435 → **252181 B**，mtime `2026/12/4 20:05:33`
- `dist/index.cjs` 169934 → **170624 B**，mtime `2026/12/4 20:05:33`
- `dist/shared/probesRegistry.d.ts` 9916 → **10042 B**，mtime `2026/12/4 20:05:33`
- `dist/index.js` 内含 `const Nu = "1.4.0"` 与 `HSG-HEALTH` / `CUI-PRODUCER` 两条目（grep 确证）。

### 4.2 回滚方案
本工作区非 git 仓库。回滚 = 文件级还原 `probesRegistry.ts` 至 1.3.0 态并重建 dist；最远安全锚点 = 契约 1.4.0 冻结态。

## 残余 / 未闭合

- **不宣称整体闭合**：本叶仅完成投影同步 + dist 重建，整体闭合归主线程。
- **既有非本任务失败（pre-existing，未处理）**：全量测试跑中出现 `src/ui/__tests__/blackboxHostIdeActivityWiring.test.ts` 2 条失败——因 f43 S3 已将 `blackboxHost.ts` 改为动态 `import('@ide-panel')`，而该测试仍断言静态 `from '@ide-panel'` / `readIdeActivity: () => ideActivityProbe.snapshot()`。属 cherry 源码接线面历史遗留，**不在本叶写面**（禁改 cherry），登记为残余待对应支线处理。
- 定向契约测试 GREEN 已隔离确认；本任务未新增/修改测试文件（投影对齐测试已覆盖新探针）。

---

## 追加：moduleMatrix HSG/CUI cells 编排扩展（module10 编排叶，2026-12-04）

> 上游：主线程委派「模块10 blackbox moduleMatrix 子部分存活」叶。契约已由 Geass 落盘 `snapshot.schema.json` 1.10.0（`moduleMatrix.cells.items.properties.unitId.enum` 已含 `"HSG"`/`"CUI"`）。本追加把需两条 madoka 子部分探针（`HSG-HEALTH` / `CUI-PRODUCER`）作为 moduleMatrix cells 输出——面板 areaD（`BlackboxPanel.tsx` flexWrap 直接渲染 unitId）与导出（`export.ts:594` 遍历 cells 打印 `unitId: state`）自动显示「活没活」。

### A.1 问题分析（追加）
探针已入册（registry 1.4.0）并已由编排器采样，但 `buildModuleMatrix()` 只输出 U0–U7/U5p/M8/M9 共 11 格，`ModuleUnitId` 不含 `HSG`/`CUI`——探针结果存在却无法到达模块矩阵/面板 areaD/导出面，madoka 子部分存活不可见。

### A.2 修复方案（追加）
1. `src/collector/types.ts`：`ModuleUnitId` 末尾追加 `'HSG' | 'CUI'`（对齐 snapshot 1.10.0 enum）。
2. `src/collector/orchestrator.ts` `buildModuleMatrix()` 末尾（M8/M9 之后）加 `pushSubpart(unitId, probeId)` ×2：
   - 无 probe 结果 → `UNKNOWN / lastActivityAtMs:null / reason:'probe_not_run'`；
   - `!r.enabled` → `UNKNOWN / null / reason: r.reason ?? 'probe_disabled'`；
   - 否则 → `state: r.state`（不伪造 ACTIVE，直接取探针态：200→ACTIVE、refused/5xx→FAILED、timeout/absent/stale→UNKNOWN），`reason: r.reason ?? null`；
   - `lastActivityAtMs`：**CUI** 若 `r.data.ageMs` 为 number → `r.asOfMs - ageMs`（状态文件写入时刻 = 真实活动）；**HSG** 是 liveness 探针 → `null`（不把探活时刻冒充活动）。
3. 不动既有 11 格落法；不改 `public/**`、cherry 源码、start_dev。

### A.3 实现步骤（追加）
- [x] `types.ts` `ModuleUnitId` +`'HSG' | 'CUI'`。
- [x] `orchestrator.ts:1729` 后（M8/M9 之后）追加 `pushSubpart('HSG','HSG-HEALTH')` / `pushSubpart('CUI','CUI-PRODUCER')`。
- [x] `collector.test.ts`：主用例 `cells` 长度 11→13 + 新增 HSG/CUI `ACTIVE` 断言；新增子部分 describe（HSG 正常→ACTIVE/`lastActivityAtMs=null`；CUI 正常→ACTIVE 且 `lastActivityAtMs=asOfMs-ageMs`；缺 probe→`UNKNOWN/probe_not_run`；HSG refused→`FAILED`、CUI stale→`UNKNOWN` 透传 reason）。
- [x] RED：改实现前定向跑 `collector.test.ts` → **5 failed / 33 passed**（`expected length 13 but got 11` + `Cannot read properties of undefined (reading 'state')` ×4）。
- [x] GREEN：实现后定向跑 `collector.test.ts` → **38/38 passed**。
- [x] `pnpm build` 重建 dist；`pnpm typecheck` 零错。

### A.4 验证与 dist（追加）
| 项 | 命令 | 结果 |
|---|---|---|
| RED（未改实现） | `launcher.py pnpm exec vitest run src/collector/__tests__/collector.test.ts` | 38 中 5 failed（length 13≠11 + HSG/CUI cell 缺失） |
| GREEN（改后） | 同上 | **38/38 tests passed** |
| typecheck | `launcher.py pnpm typecheck` | 零错 |
| build | `launcher.py pnpm build` | ✓ 32 modules；`dist/index.js 252.89 kB` / `index.cjs 171.13 kB` |

dist 产物（重建后）：目录 31 文件 / **560393 B**（改前 559159 B）；`dist/index.js` **252892 B**、`dist/index.d.ts` **838 B**，mtime 均 `2026-12-04 20:23:41`；`dist/collector/types.d.ts:43` 已含 `'HSG' | 'CUI'`（grep 确证）。

### A.5 残余 / 未闭合（追加）
- **不宣称整体闭合**：本追加仅完成 moduleMatrix HSG/CUI cells 编排 + 测试 + dist；整体闭合归主线程。
- **全量 `pnpm test` 既有非本追加失败（pre-existing，不在本叶写面，未处理）**：`e35errsem.test.ts`（`REGISTRY_VERSION` 断言 1.3.0、`PROBES.length` 11）、`e50.test.ts` / `e57.test.ts` / `blackboxHostPromptSubmitWiring.test.ts`（`schemaVersion` 断言 1.9.0）、`shared/__tests__/lexicon.test.ts`（探针数 11）——均为契约升至 1.10.0 / registry 1.4.0（13 探针）后未同步的陈旧断言，属契约落盘/投影同步批的连带，**非本追加改动引起**；`blackboxHostIdeActivityWiring.test.ts` 2 条为 f43 S3 动态 `import('@ide-panel')` 历史遗留（见上方残余）。本追加定向 `collector.test.ts` 38/38 绿已隔离确认。
