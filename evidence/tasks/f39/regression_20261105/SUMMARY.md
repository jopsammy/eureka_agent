# f39 / f28-I4 / f34-G-5 机械化回归（通道 A）· 2026-11-06

> 执行身份：回归执行叶（只读回归，不改代码）
> 范围：module12 全量；cherry typecheck + 定向 vitest（f39 K 组 / f28 C8 / f34）；模块3 capability+undo；模块0 四文件；f39 W0/W1 证据脚本；graph checker；Geass 落位校验
> 边界：**未启动 dev；未重启共享核/桥；未写 `public/` / `current-note.md` / S5；未改代码；未执行 git 写操作**。所有写入仅落本目录。
> 结论速览：**目标面除 1 项本批红（f28 C8 i18n）外全绿；2 项既有基线红（cherry typecheck）与 W2 基线逐条一致、未变化；另有 2 项范围外观察（f27 J 组契约测试收集失败、误跑全量浏览器 14 条）不计入判定。详见 §六。**

---

## 一、环境与资源

| 项 | 值 |
|---|---|
| 日期 | 2026-11-06 21:58 ~ 22:09（本地） |
| node / npm / python / pytest | v24.18.0 / 11.16.0 / 3.13.5 / 9.0.2 |
| 空闲内存（全程） | 起始 ~16.4GB；最低 ~13.5GB（m12-build 时）；结束 ~14.7GB |
| 共享核 | `127.0.0.1:4096` LISTENING，PID **12348**（与 W1 证据一致，未重启） |
| 共享桥 | `127.0.0.1:8770` LISTENING，PID **23272**（与 W1 证据一致，未重启） |
| dev / 实例 | 未启动任何 dev / offset 实例 |
| 器械卫生 | 未残留 playwright 浏览器（现存 chrome.exe 均为用户 Chrome Profile 2 + 预存 MCP node 进程，非本批产生） |
| 单次时限 | 正常用例最大 40.74s（m0-u0-http-bridge）；误跑全量浏览器 99.33s；均 < 300s 硬上限 |
| 工具链 | 按 AGENTS 约束经 Python `subprocess` 调 `node.exe`（避免 PowerShell 安全层拦截） |

---

## 二、逐项命令与结果（rc / 计数 / 墙钟）

> 原始日志：本目录 `<case>.log`；结构化结果：`results_<group>.json`；聚合脚本：`aggregate.py`。

### 2.1 module12（cwd `modules/模块12_集群树可视化`）— 全绿

| case | 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| m12-typecheck | `node node_modules/typescript/bin/tsc --noEmit` | 0 | 无错误输出 | 6.86s |
| m12-build | `node node_modules/vite/bin/vite.js build` | 0 | `dist/index.js 1,126.64 kB`；dts 8010ms | 14.28s |
| m12-vitest-full | `node node_modules/vitest/vitest.mjs run` | 0 | **28 files / 299 tests passed** | 10.95s |

### 2.2 cherry typecheck（cwd `cherry-studio-v1.9`）— 既有基线红，非本批新增

| case | 命令（tsgo） | rc | 错误 | 墙钟 | 归类 |
|---|---|---|---|---|---|
| cherry-typecheck-web | `--noEmit -p tsconfig.web.json --composite false` | 2 | 2 条，均在 `R2C1DetailSafe.r2c1.test.tsx`：`no exported member 'ISO_DEPTH_FACTOR'` / `'ISO_SLOT_FACTOR'` | 2.38s | **既有基线红**（与 f39 W2 记录逐条一致） |
| cherry-typecheck-node | `--noEmit -p tsconfig.node.json --composite false` | 2 | 1 条，`EurekaAgentService.R9BusContract.test.ts(140,26) TS18046` | 1.76s | **既有基线红**（与 W2 一致） |

> 结论：本轮改动文件**零新增 typecheck 错误**；2 腿错误与 2026-11-06 W2 基线完全相同。

### 2.3 cherry vitest 定向（cwd `cherry-studio-v1.9`）

| case | 目标 | 命令要点 | rc | 计数 | 墙钟 | 判定 |
|---|---|---|---|---|---|---|
| cherry-k-main | f39 K 组 main（7 文件）+ f39W2Pure | `vitest run --project main <8 files>` | 0 | **8 files / 85 tests passed** | 11.04s | 绿 |
| cherry-f39-w2-renderer | f39 W2 渲染层（subagentState / terminalFacts） | `--project renderer <2 files>` | 0 | **2 files / 81 tests passed** | 4.37s | 绿 |
| cherry-k-r2termination-browser | f39 K 组 R2TerminationAtomic | `--project renderer-browser <file>` | 0 | **1 file / 23 tests passed** | 5.26s | 绿 |
| cherry-k-clustertreeactions-browser | f39 K 组 ClusterTreeActions.f27f | `--project renderer-browser <file>` | 0 | **1 file / 9 tests passed** | 4.20s | 绿 |
| cherry-k-r5label-browser-wrapped | f39 K 组 R5LabelHoverAudit（用其专用证据侧 config） | `--config test_reports/f27/r5/r2d/vitest.r2d.config.ts --project renderer-browser <file>` | 0 | **1 file / 9 tests passed** | 11.64s | 绿 |
| cherry-f34-main | f34：F34EMainActionServer + sessionStreamIpc.arbitration + preloadActorForward | `--project main <3 files>` | 0 | **3 files / 34 tests passed** | 2.90s | 绿 |
| cherry-knownred-f27ClusterActions | 复核 W2 已知红 | `--project main EurekaAgentService.f27ClusterActions.test.ts` | 0 | **43 passed**（W2 曾 13 failed / 30 passed） | 3.62s | **已知红已转绿** |
| cherry-f28-renderer | f28 C8（4 文件） | `--project renderer <4 files>` | 1 | **1 failed / 39 passed（40）** | 23.25s | **本批红（见 §三）** |

> 说明 1：`cherry-k-main` 命令附带 2 个 renderer 文件（subagentState / terminalFacts），被 `--project main` 过滤未执行；已由 `cherry-f39-w2-renderer` 单独覆盖（81/81）。
> 说明 2：`R5LabelHoverAudit.r2d` 文件头声明其为**证据侧**、由 `test_reports/f27/r5/r2d/vitest.r2d.config.ts` 注册，不在产品 `vitest.config.ts` 的 renderer-browser include 内。直接 `--project renderer` 会报 `@vitest/browser/context can be imported only inside Browser Mode`（见下“误配示例”）；用其专用 config 后 9/9 绿。
> 误配示例（不计入判定）：`cherry-k-r5label-hover` 以 `--project renderer` 跑同一文件 → rc=1、no tests（环境级不适用，非产品红）。

### 2.4 模块3（cwd `modules/模块3_控制面闸门`）— 全绿

| case | 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| m3-capability | `pytest -q test_capability_semantics.py test_capability_semantics_projection.py test_capability_keys.py` | 0 | **43 passed, 3 skipped** | 1.57s |
| m3-undo | `pytest -q test_undo_semantics_{boundary,compiler,contract,mapping,orchestrator,p0_repair,p2b,receipt,residue,transport}.py` | 0 | **186 passed, 12 skipped** | 2.93s |

### 2.5 模块0（cwd `modules/模块0_核适配层`）— 全绿

| case | 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| m0-f28-consumer | `pytest -q test_f28_capability_semantics_consumer.py` | 0 | **23 passed** | 2.71s |
| m0-f34-limits | `pytest -q test_f34_subagent_limits_timeouts.py` | 0 | **12 passed, 1 skipped** | 1.59s |
| m0-u0-http-bridge | `python test_u0_http_bridge.py` | 0 | **Ran 72 tests — OK** | 40.74s |
| m0-u0 | `python test_u0.py` | 0 | **Ran 79 tests — OK** | 1.13s |

### 2.6 f39 W0/W1 证据脚本 + graph checker（cwd 工程根）— 全绿

| case | 结果 | 墙钟 |
|---|---|---|
| w0-validate-schemas | **TOTAL 34 / FAILED 0 / ALL_OK=True**（含 4 红先证翻转） | 0.43s |
| w0-root2-reverify | **TOTAL 38 / FAILED 0 / ALL_OK=True** | 0.27s |
| w0-root2-oneof | **TOTAL 4 / FAILED 0 / ALL_OK=True** | 0.24s |
| w0-invariants | **TOTAL 4 / FAILED 0 / ALL_OK=True** | 0.07s |
| w0-activity | **TOTAL 11 / FAILED 0 / ALL_OK=True** | 0.07s |
| w0-truthiness | **TOTAL 3 / FAILED 0 / ALL_OK=True** | 0.07s |
| w0-semantic | **TOTAL 20 / FAILED 0 / ALL_OK=True** | 0.07s |
| w0-diff-vs-public | rc 0；**semantic 差 = 0**（cluster 3 doc-only / root 0 / state 0 / tree 0） | 0.07s |
| graph-all / graph-order / graph-P0-recheck | **RESULT: PASS**（coverage PASS；strict_order 19 edges；P0 WP1,WP2 conflict 0） | 各 0.07~0.08s |

> `w0-diff-vs-public` 的语义差由落位前的 15/21/5/0 变为 **0/0/0/0**：这是 Geass 落位后 public 已等于 W0 草案的**预期结果**（该脚本只报告、不断言，rc 0）。

### 2.7 Geass 落位校验 — 全绿

| case | 命令 | rc | 结果 | 墙钟 |
|---|---|---|---|---|
| geass-validate-landing | `python test_reports/f39/geass_landing_20261105/validate_landing.py` | 0 | **TOTAL 75 / FAILED 0 / ALL_OK=True** | 0.39s |

---

## 三、目标面红项（本批）— 1 项

### R1. f28 C8：`messageMenubar.f28.test.ts` i18n key 集断言过时

- **文件/用例**：`src/renderer/src/pages/home/Messages/__tests__/messageMenubar.f28.test.ts` → `i18n 三语 messageMenubar.eureka key 集 (f28 WP3) > zh-cn / en-us / zh-tw 三语 key 集一致且恰为 4 key`
- **现象**：`AssertionError: expected [ 'compact', 'failed', 'fork', …(2) ] to deeply equal [ 'compact', 'failed', 'fork', …(1) ]`
- **最小归因**：三语 locale 的 `messageMenubar.eureka` 现含 **5 个顶层 key**：`['compact','failed','fork','revert','undo']`；测试 `EUREKA_KEYS` 仍固定为 4 个（`['compact','failed','fork','revert']`）。新增的 `undo` 是一个子树（含 `receipt.*` / `dialog.*` / `confirmTitle` 等），由 `MessageMenubar.tsx` 的 URSL undo/recovery 功能引用。
- **性质**：**测试断言滞后于实现**（非产品运行逻辑缺陷）。`git status` 显示三语 locale 与 `MessageMenubar.tsx` 均为未提交大幅改动，测试文件为未跟踪新文件 → 属**本批（f28 I4/undo）集成面**。
- **复现**：`node node_modules/vitest/vitest.mjs run --project renderer src/renderer/src/pages/home/Messages/__tests__/messageMenubar.f28.test.ts`
- **最小修复方向（不改代码，仅建议）**：把 `EUREKA_KEYS` 扩为 `['compact','failed','fork','revert','undo']`（或改为“包含 4 能力 key + undo 子树”的集合断言）。**未执行修改。**
- **同批其余 f28 文件**：`useMessageOperations.f28`（16）、`useTopicState.f28`（12）、`topics.f28`（6）均绿。

---

## 四、既有基线红（非本批新增，未变化）

| # | 项 | 证据 | 基线对照 |
|---|---|---|---|
| B1 | cherry `typecheck:web` rc2：`R2C1DetailSafe.r2c1.test.tsx` 缺 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR` 导出（2 条） | `cherry-typecheck-web.log` | 与 `test_reports/f39/w2/cherry_20261105/typecheck_web.log` 逐条一致 |
| B2 | cherry `typecheck:node` rc2：`EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（1 条） | `cherry-typecheck-node.log` | 与 `test_reports/f39/w2/cherry_20261105/typecheck_node.log` 一致 |

> 除以上两条，**无任何新增 typecheck 错误**。

### 4.1 已转绿的旧基线

- `EurekaAgentService.f27ClusterActions.test.ts`：f39 W2 记录为 **13 failed / 30 passed（KNOWN_RED）**；本轮实测 **43 passed / 0 failed**。该已知红在 HEAD 已被消除（非本批引入）。仍建议 f27/AUTH-TEST owner 复核断言口径（A1 target 入 affected）是否已按 spec 更新。

---

## 五、范围外观察（不计入本轮判定，供 owner 分诊）

| # | 项 | 事实 | 判定 |
|---|---|---|---|
| X1 | `clusterActionsContract.test.ts`（**f27 J 组**，非本轮 K/C8/f34 范围） | rc=1，收集期失败：`Error: can't resolve reference root_terminal_record.schema.json from id …subagent_cluster_actions.schema.json`（测试用裸 `new Ajv()`，只 `addSchema(cluster_actions)`，未注册新外部 `$ref`） | **f39 落位引起的下游适配缺口**；`CHANGELOG.md` 已把该文件列入下游适配清单，但测试未同步。建议 f27/J owner 补 Ajv 外部 schema 注册（或 `addSchema(root_terminal_record)`）。 |
| X2 | 误跑全量 renderer-browser（136 files / 1092 tests） | **6 files / 14 tests failed**：`R0RedF4ParentSurface`(1)、`R0M13TerminateRecord`(1)、`Fva2B3UnknownRunningEdge`(2)、`useClusterTreeActions`(2)、`R0RedH2Terminate`(2)、`R2TerminateAction`(6) | **范围外、未用于本轮判定**（证据：`cherry-renderer-browser-FULLSWEEP-accidental.log`）。R0*/Fva* 属红基线资产；`useClusterTreeActions`/`R2TerminateAction` 为 f27 终止 hook，若 live 路径触达建议先行分诊。 |

> X2 为误操作（本意为跑单个 R5LabelHoverAudit，首次未加文件过滤导致全量）。已保留证据并明确不并入目标结论。

---

## 六、判定与是否可进 live

### 6.1 目标面统计

| 组 | 结果 |
|---|---|
| module12 typecheck / build / vitest | **全绿**（28 files / 299 tests） |
| cherry f39 K 组（main + 3 renderer 文件 + W2 渲染层） | **全绿**（85 + 81 + 23 + 9 + 9） |
| cherry f34 相关 | **全绿**（34 tests） |
| cherry f27ClusterActions（旧已知红） | **已转绿**（43） |
| 模块3 capability / undo | **全绿**（43+3skip / 186+12skip） |
| 模块0 四文件 | **全绿**（23 / 12+1skip / 72 OK / 79 OK） |
| f39 W0 证据 + graph | **全绿**（34/38/4/4/11/3/20/3×PASS） |
| Geass 落位校验 | **全绿**（75/75） |
| cherry typecheck | **2 腿既有基线红**（web 2 条 / node 1 条，未变化） |
| cherry f28 C8 | **1 红**（i18n 断言滞后于 `undo` key） |

### 6.2 结论

- **全绿项**：module12 全量；f39 K 组（main/renderer/browser）；f39 W2 渲染层；f34；模块3；模块0；f39 W0 证据与 graph；Geass 落位校验；旧已知红 `f27ClusterActions` 已转绿。
- **红项**：
  1. **本批红（目标面）**：f28 C8 `messageMenubar.f28.test.ts` 1 条（i18n 4-key 断言 vs 新增 `undo`）。
  2. **既有基线红**：cherry typecheck:web（2 条），typecheck:node（1 条）。
  3. **范围外红**：f27 J 组 `clusterActionsContract.test.ts` 收集失败（f39 落位 `$ref` 适配缺口）；误跑全量浏览器 14 条（未并入判定）。
- **是否可进 live**：
  - **若 live 目标是 f39 统一终止 / f34（本批主线）**：**可以进入**——终止链路 K 组、module12、f34、f39 证据与 Geass 落位均机制性绿；但需知悉 §五 X2 的 f27 终止 hook 全量扫测红，若 live 路径覆盖 `useClusterTreeActions`/`R2TerminateAction` 需先分诊。
  - **若 live 要求“全绿”或需同时闭合 f28 C8**：**暂不可**——f28 C8 有 1 条本批红，需先把测试 `EUREKA_KEYS` 与 `undo` key 对齐（或人类裁定该断言不阻塞）。
  - **跨批契约风险**：`clusterActionsContract.test.ts`（f27 J）需在进入包含 f27 IPC 契约的 live/合流前修复，否则该契约面不可判绿。
- **不声称**：本轮不声称任何 T/WP 闭合；不代 GN-004/人类签收；不判断 live 效果。

### 6.3 资源占用回执

- 峰值内存占用约 **2.9GB**（起始 16.4GB → 最低 13.5GB），结束后 ~14.7GB；
- 共享核 PID 12348 / 桥 PID 23272 **未重启、未触碰**；
- 未启动 dev；未残留测试浏览器；无无界循环/无 deadline 挂跑；所有命令均有 subprocess timeout。

---

## 七、证据索引（本目录）

- 运行器：`run_regression.py`；聚合：`aggregate.py`
- 结构化结果：`results_module12.json`、`results_cherry-typecheck.json`、`results_cherry-vitest-main.json`、`results_cherry-vitest-renderer.json`、`results_cherry-extra.json`、`results_module3.json`、`results_module0.json`、`results_f39-evidence.json`、`results_geass.json`
- 原始日志：各 `<case>.log`（含 CMD/CWD/RC/DURATION/AVAIL 头）
- 范围外全量浏览器证据：`cherry-renderer-browser-FULLSWEEP-accidental.log` + `results_cherry-extra-FULLSWEEP-accidental.json`
- 重点红日志：`cherry-f28-renderer.log`（f28 C8）、`cherry-extra-clusterActionsContract.log`（f27 J `$ref`）、`cherry-typecheck-web.log` / `cherry-typecheck-node.log`（既有基线）
