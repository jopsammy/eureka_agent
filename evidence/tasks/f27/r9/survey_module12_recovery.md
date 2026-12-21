# f27 R9 · P4 只读调研：module12 源恢复可行性、构建自指风险与 R9 安全边界

> 调查者：P4（只读叶） | 日期：2026-10-27 | 工程根：`D:\eureka_agent`
> 纪律：**未改任何文件**、**未运行 `vite build`/任何写 `dist` 的命令**、**未重启 dev/核/桥**。
> 唯一执行过的带副作用候选命令：`node node_modules/typescript/bin/tsc --noEmit -p tsconfig.json`（cwd = module12，`noEmit:true`）。事后核对：`src/**` 与工程根下**未新增任何 `.js`/`.tsbuildinfo`**（`dist` 除外，且 `dist` 未被本次写入，见 §3）。
> 依据锚点：`test_reports/f27/r8/p/INCIDENT.md`、`test_reports/f27/r8/p/GREEN.md`、`test_reports/f27/r8/p/source_evidence.md`、`modules/模块12_集群树可视化/**`、`test_reports/f27/r8/p/recovered/**`、cherry 侧等价文件。

---

## 0. 结论先行

1. **恢复前景显著好于 INCIDENT 的表述。** `recovered/`（1070 个缓存文件）**不只有 view 源**：它同时包含 **9 个 domain 真实 TS 源**、多处 **domain 编译产物（Vite dev 已转译、保留原始标识符与中文注释）**，以及 **R1 域迁移生成脚本**（内含 `state.ts` / `identity.ts` / `arbitration.ts` / `domain/index.ts` / `domainParity.r1.test.ts` 全文）。
2. **18 个 domain 文件分级**：**A 可直接恢复（9 个）** / **B 可高置信重建（5 个：`arbitration` / `clusterIso` / `rootInput` / `state` / `domain/index`）** / **C 只能从 dist 反拆（4 个：`clusterIsoLayout` / `time` / `turnContinuation` / `workTime`）**。
3. **dist 无 sourcemap**（`sourcemap:false`；`dist` 下 `.map` 数 = 0；`index.js` 中 `sourcesContent` = 0）⇒ **不能经 sourcemap 还原**；但 bundle **未混淆、保留原始函数名/常量名**，反拆可行且可对账。
4. **dist 完整性有“来历异常”**：`dist` 全部 44 个文件的 `CreationTime = LastWriteTime = 2026-10-26 19:24:21`（**晚于** 18:57 的 shim 落盘），且 `dist/domain/*.d.ts` 是 **shim 形态**（`export * from '../../dist/index.js'`）——说明 19:24:21 发生过一次**整目录重写**；但 `dist/index.js` 与独立备份 **MD5 完全一致**（`65FDEF0E63D126ECD0DA2E5B388A8F2F`，474,121 B），内容含 R5 标记、不含 E3/P 标记。**⇒ 字节可信，目录状态来历 = 当前不可判定（§6-1）**。
5. **构建自指覆盖风险成立**：`vite.config.ts` 库模式默认 `outDir=dist` + `vite-plugin-dts` 默认输出到 `build.outDir` + 当前 `src/domain/*` 全部 `export * from '../../dist/index.js'` ⇒ **再跑 build 必然“读 dist 当输入、再写 dist”**，并会重生成 shim 形态 d.ts。
6. **当前 `npm run typecheck` 实际是红的**：本叶复跑 `tsc --noEmit` = **RC 2 / 23 errors**（全部是测试里的 `TS7006` 隐式 any），与 `GREEN.md:34-36` 记录的“module12 tsc RC=0”不一致；根因是 domain 类型经 shim 退化为 `any`（19:24 重写后 d.ts 变 shim）。**R9 不得以“typecheck 绿”为既有基线。**
7. **建议路线：先做安全备份 + 基线冻结 → 走 A（先恢复 domain，再开 R9-1/R9-3）**；纯视觉 R9-2 / 终止 UI R9-4 可在**写面隔离**下与恢复并行（B）。`build` 与任何 `src/domain/**` 改动在恢复验收前一律禁止。

---

## 1. `dist/` 盘点与逐 domain 文件恢复判定

### 1.1 `dist/` 清单事实

| 项 | 事实 | 证据 |
|---|---|---|
| 文件数 | **44**（`index.js` + `index.d.ts` + `domain/*.d.ts` 18 + `view/*.d.ts` 24） | `Get-ChildItem dist -Recurse -File` |
| `index.js` | 474,121 B；MD5 `65FDEF0E63D126ECD0DA2E5B388A8F2F`（与 `dist_index_backup_20261026.js` **逐字节相同**） | 双文件 `Get-FileHash -Algorithm MD5` |
| sourcemap | **无**：`.map` = 0；`index.js` 内 `sourceMappingURL` = 0、`sourcesContent` = 0 | `Select-String`；`vite.config.ts:26 sourcemap:false` |
| `index.d.ts` | 345 B，仅 `export * from './domain'` / `'./view'` + 版本常量 | 读取原文 |
| `domain/index.d.ts` | 3,877 B，**re-export 自 `../../dist/index.js`**（shim 形态） | 读取原文 |
| `domain/*.d.ts`（17 个） | **各 37 B**，内容 = `export * from '../../dist/index.js';`（shim 形态） | 读取 `domain/arbitration.d.ts` 等 |
| `view/*.d.ts`（24 个） | 真实声明（如 `reportSourceModel.d.ts` 4,587 B、`CubeNode.d.ts` 4,757 B） | 文件尺寸 + 抽样 |
| 时间戳 | **全部 44 文件 `CreationTime = LastWriteTime = 2026-10-26 19:24:21`** | `Get-Item`（对照：`src/domain` shim = 18:57:51） |
| 内容版本标记 | 含 R3-1 `originInputId`；含 R5 `visualMarkOf` / `orbitDelayOf` / `computeTurnWorkTimeMs`；**不含** E3/P `blockDecisionIsTerminationReceipt` | `Select-String` 计数 |

> **关键推论**：`dist/index.js` 可作为“域实现的**唯一存量实现文本**”使用；但它**不是可编译源**，也不是“未被触碰的原始目录”（19:24 有整目录重写事件）。

### 1.2 逐 domain 文件表（18 个 = 17 shim + `index`）

> 分级定义：**A 可直接落盘真实源**（recovered 有完整 TS，内容标记与 dist 一致）；**B 可高置信重建**（有完整实现文本：生成脚本或编译产物；需补类型/注释）；**C 只能反拆**（仅 dist bundle 文本，需逐函数重写）。
> 所有 recovered 文件均已复核：UTF-8 合法（`U+FFFD` = 0）、文件尾完整、导出面与 `dist/domain/index.d.ts` 可对齐。

| # | 文件 | 现状 | 判定 | 证据路径（可复算） | 风险 / 前置条件 |
|---:|---|---|---|---|---|
| 1 | `arbitration.ts` | shim 36 B | **B** | R1 全文：`test_reports/f27/r5/r1_domain/tools/write_r1_files.py:433-451`；后加常量：`dist/index.js:336-412`（`ARBITRATION_STATUSES`/`ARBITRATION_STATUS_LABELS`） | 低。R1 版只有 `ArbitrationStatus`/`ArbitrationOverlay`，**必须补** 2 个状态数组与中文标签，否则 view 的 `ARBITRATION_STATUS_LABELS` 断裂 |
| 2 | `clusterIso.ts` | shim | **B** | 现 view 从 `../domain/clusterIso` 取 `baseLForWidth/layoutClusterIso/ClusterIsoPoint`（`src/view/ClusterTreeCanvas.tsx`、`ClusterTreeIso.tsx`）；dist 同符号 | **推断为 barrel**（R4-0 拆分后只剩转出）。**反向证据**：`recovered/clusterIso.ts__3b08d9fb76ab`（6,448 B）是 **R5 前**单体版（轴向 = 右向深度/下向先序，与 R5 相反），**不可直接使用** |
| 3 | `clusterIsoGeometry.ts` | shim | **A** | `recovered/clusterIsoGeometry.ts__68ba13d86e3e`（7,226 B；头注 R4-0/R5；导出 `baseLForWidth/worldLOf/betaFor/projectClusterIso/buildClusterIsoObstacles/overlaps` = dist 同面） | 低。落盘后与 dist 行为对账（几何常量/坐标） |
| 4 | `clusterIsoLayout.ts` | shim | **C** | 无 recovered 源；dist 实现：`dist/index.js:29354` 起 `layoutClusterIso`（约 60 行，含 label 求解与包围盒汇总） | **本批最高风险**：R5 轴语义 + 标签预算/包围盒。必须配红先证/对账（可用 `dist` 导出直接跑差分） |
| 5 | `clusterTree.ts` | shim | **A** | `recovered/clusterTree.ts__f4669e5d17e3`（23,662 B；头注 R3-1；含 `originInputId`；imports `./arbitration` `./identity` `./state` `./forest` = module12 变体） | 低-中。**勿错用** `clusterTree.ts__2123e1a188f7`（13,498 B，cherry 迁移前版，imports `./subagentSpec`/`./subagentState`） |
| 6 | `forest.ts` | shim | **A** | `recovered/forest.ts__f6afd88aa835`（14,741 B；`SubagentForest`/`buildForestDoc`/`deriveEnvelope`/`buildLayeredDelegation`） | 低。可与 cherry `services/subagent/subagentTree.ts` 互证 |
| 7 | `governanceGroup.ts` | shim | **A** | `recovered/governanceGroup.ts__d05ba254ce82`（7,575 B，imports `./identity` = module12） | 低。**勿用** `…__efc6e911de40`（imports `./subagentSpec` = cherry 变体） |
| 8 | `identity.ts` | shim | **A** | `recovered/identity.ts__78c2bbc18ee1`（10,433 B；含 `visualMarkOf`/`colorForRole`，与 dist 计数一致） | 中低。该变体额外导出 `visualMarkOf/colorForRole`，**与 `src/view/subagentVisual.ts` 同名实现重复**——恢复时须二选一（否则语义双源） |
| 9 | `labelSolver.ts` | shim | **A** | `recovered/labelSolver.ts__2732e1cf0ded`（10,745 B；含 `LABEL_MAX_FULLSCREEN`/`labelBudgetFor` = dist 同面） | 低。同名旧版 `__b212a6b2eb79`（9,457 B）缺 `LABEL_MAX_FULLSCREEN`，勿用 |
| 10 | `navPath.ts` | shim | **A** | `recovered/navPath.ts__c46ac8cb9b74`（7,469 B）**与 cherry `services/subagent/navPath.ts` 逐字节相同** | 低 |
| 11 | `rootInput.ts` | shim | **B** | 编译产物全文：`recovered/rootInput.js__cdd53a562357`（3,589 B，Vite dev 输出，逻辑完整）；类型 `RootInputMessageLike`/`…StateLike` 见 `dist/domain/index.d.ts` | 低。JS→TS 只差类型注解；`blockLookupOf` 在该文件内定义 |
| 12 | `state.ts` | shim | **B** | 全文：`write_r1_files.py:52-152`（9 态、`deriveProjections`、`stateFromBlockStatus`、`coerceLegacyState`、`isTerminalState`）；互证：cherry `services/subagent/subagentState.ts`、dist `index.js` 同段 | 低。R1 后未见变更证据（dist 同语义） |
| 13 | `time.ts` | shim | **C** | 无 recovered 源；dist：`dist/index.js:44599` `formatClock`、`44778` `formatDuration`（+ `pad2`/`toTime`，合计约 15 行） | 低-中。`formatDuration(<1000ms) => null` 是**既有口径**（`20261025_模块12_动效工时与筛选文案.md:72` 明确记录与某测试期望冲突），恢复时须保留原口径而非“修正” |
| 14 | `turnArchive.ts` | shim | **A** | `recovered/turnArchive.ts__be4d1b6ede89`（10,941 B；含 `replay`/`unassignedNodeIds`/跨 origin fail-loud） | 低 |
| 15 | `turnContinuation.ts` | shim | **C** | 无 recovered 源；dist：`index.js:1225-1232`（`GOVERNANCE_PUSH_PREFIX`、`firstMainTextContent`、`isGovernancePushText`、`isGovernanceContinuationMessage`、`isGovernanceSubagentContinuation`） | 低（体量最小，约 10 行），但 **`rootInput`/`turnTimeline` 都依赖它**，必须最先恢复 |
| 16 | `turnTimeline.ts` | shim | **A** | `recovered/turnTimeline.ts__a921115250a8`（10,807 B；`selectRootTurnBoundaries`/`planTurnTimeline`/`buildTurnTimeline`/`messageStartTimeOf`） | 低-中。R9-3（同 session 跨回合）**直接依赖**此文件；恢复后须与 `dist` 区间/未定源语义对账 |
| 17 | `workTime.ts` | shim | **C** | 无 recovered 源；dist：`index.js:1345-1371`（`toMs`/`spanElapsedMs`/`computeWorkBreakdown`/`computeWorkTimeMs`/`computeTurnWorkTimeMs`，约 25 行） | 中。语义细分（“无有效子工时 ⇒ null”）只有变更档文字 + dist 代码；对应测试已丢 |
| 18 | `index.ts`（domain barrel） | 手写 shim（3,880 B，全量 re-export） | **B** | R1 版：`write_r1_files.py:454-474`；现行全集：`dist/domain/index.d.ts`、`src/domain/index.ts` 的导出清单 | 低。需在 R1 清单上追加 `turnTimeline/turnContinuation/time/workTime` |

**域外补充**：`src/index.ts`（334 B）现文件完整（版本常量 + `export * from './domain'` + `'./view'`），恢复时通常无需改动，仅需最终复核导出面与 `src/domain/index.ts` 一致。

### 1.3 恢复路径小结（按可用证据源）

| 证据源 | 覆盖 | 用途 |
|---|---|---|
| `recovered/*.ts__*`（Chromium HTTP 缓存中的 Vite `sourcesContent`） | 9 个 domain（A）+ 16 个 view（已在事故恢复中使用） | **真实源**，逐字节落盘 |
| `recovered/*.js__*`（Vite dev 转译产物，`/@fs/.../src/domain/*.js`） | `rootInput`/`clusterTree`/`forest`/`identity`/`governanceGroup`/`turnTimeline`/`CubeNode`/`useRootTurnMeta` | 交叉验证 + `rootInput` 重建 |
| `write_r1_files.py`（R1 域迁移生成器） | `state`/`identity`/`arbitration`/`domain/index`/`domainParity.r1.test.ts` 全文 | **可直接重放**（identity 需用 recovered 新版覆盖） |
| cherry 原始域实现 | `subagentState.ts`(28.8 KB)/`arbitrationState.ts`(9.0 KB)/`subagentSpec.ts`(20.8 KB)/`subagentTree.ts`(14.9 KB)/`navPath.ts`(7.5 KB) | 语义互证（module12 为其子集迁移） |
| 冻结 bundle `dist/index.js`（= 备份） | 全部域 + view | **最后仲裁者**：任何恢复结果逐函数对账 |

> 结论：**真正的“不可恢复”只剩 4 个 C 类文件，且都属小体量纯函数**（合计约 110 行）。INCIDENT 中“6 测试 + 域不可恢复”的判断，是因为**只检索了 view 的缓存条目**，未识别 `recovered/` 中的 domain TS 与生成脚本。

---

## 2. 6 个丢失测试（INCIDENT：6 files / 48 tests）

| # | 测试文件 | INCIDENT 标称 | 最近可用日志计数 | 可恢复性结论 | 证据 |
|---:|---|---:|---:|---|---|
| 1 | `domainParity.r1.test.ts` | 8 | 8（`r5/r1_domain`、`r5/r3ui`） | **可逐字恢复** | `write_r1_files.py:496-635` 含 8 个 `it` 全文（rootInput 2 / state 1 / identity 1 / governanceGroup 2 / turnArchive 2） |
| 2 | `workTime.test.ts` | 10 | **5**（R5-2a，`r5/r2_integration_module12.log:6`）→ **10**（R5-3ui，`r5/r3ui/logs/module12_focus.log:8`） | **不可逐字恢复；可重写等价** | `20261025_模块12_动效工时与筛选文案.md:29-51,74-78` 给出语义与判据；实现见 `dist/index.js:1345-1371` |
| 3 | `turnTimeline.test.ts` | 8 | 8 | **不可逐字恢复；可重写等价** | `r5/r2a/REPORT.md`（R5-01/R5-02 判据）；**其 fixture `src/__tests__/fixtures/twoTurnTrajectory.ts` 同样丢失**（`recovered` 中 `twoTurnTrajectory` 命中 = 0） |
| 4 | `cardModel.r2c2.test.ts` | 4 | 4 | **不可逐字恢复；可重写等价** | `r5/r2c2/REPORT.md`：覆盖 `mode / live / lastTool / emptyText` 4 项；实现 `src/view/ClusterTreeCardModel.ts` 已恢复（另有 recovered 版本 `__84f74ec9a5f1` 7,882 B / `__cf7c0781f1e2` 5,496 B） |
| 5 | `cubeOrbit.r5c.test.ts` | 3 | 3 | **不可逐字恢复；可重写等价** | 变更档 §四第 3 条判据：同一 nodeId 两次调用逐字相同 / 不同节点错落 / 不再调用 `performance.now` / running·settling·reduced 语义不变；实现 `CubeNode.orbitDelayOf` 现存 |
| 6 | `hudMeta.r5c.test.ts` | 2 | 2 | **不可逐字恢复；可重写等价** | 变更档 §四第 8 条：`BUCKET_TITLE` 全部不含“点击筛选”、`BUCKET_ZH` 不变；`ClusterTreeHudMeta.ts` 现存（2,051 B） |

### 2.1 计数算术不自洽（重要）

- `GREEN.md:11` 记事故前 **10 files / 117 tests**；当前 4 files / **69 tests**（8+35+3+23）⇒ 丢失 6 文件应为 **48 tests**。
- 但 INCIDENT 给出的逐文件数（10+8+4+3+2+8）= **35**，与 48 差 **13**。
- `r5/r3ui/logs/module12_full.log`（R5-3ui，9 文件 96 tests）与 `r5/r2_integration_module12.log`（7 文件 86 tests）可复算：`workTime` 在 R5-2a 是 5 tests、R5-3ui 是 10 tests，说明**计数随批次增长**。
- ⇒ **“48 tests 的逐文件分解”在证据上不可确定**（差 13 个），只能确认“总数 48”。因此**不能承诺“恢复到 117 tests 且逐文件等值”**，只能承诺“重写等价用例并通过 → 总数达到 ≥ 目标”。

---

## 3. 构建配置是否会在 build 时自指覆盖 `dist`？

### 3.1 证据链（成立）

| 环节 | 证据 | 含义 |
|---|---|---|
| 库模式默认输出 | `vite.config.ts:18-27`：`build.lib.entry = src/index.ts`，**未设 `build.outDir`** | Vite lib 默认 `outDir = 'dist'`，且 `emptyOutDir` 默认 true（root 下） |
| d.ts 输出 | `vite.config.ts:12-17`：`dts({ include:['src'], exclude:['src/**/__tests__/**'] })`，**未设 outDir** | `vite-plugin-dts` 默认写到 `build.outDir`（即 `dist`） |
| 源码反向依赖产物 | `src/domain/index.ts:44-45` 及 17 个 shim：`export * from '../../dist/index.js'` | **构建输入依赖构建输出**（自指） |
| 无 sourcemap | `vite.config.ts:26 sourcemap:false` | 不能事后从产物还原源码（本次盘点据此排除 sourcemap 路径） |
| 已发生的痕迹 | `dist` 全 44 文件时间戳统一 = `19:24:21`，`domain/*.d.ts` 为 shim 形态 | 事故后确有一次整目录重写；`index.js` 却与独立备份同 MD5 |

**判定：若在完成恢复前运行 `npm run build` / `vite build`：**
1. Rollup 会把 `src/domain/*` 的 shim 当作输入，**读入 `dist/index.js` 自身** → 产物膨胀/循环，或直接在 `emptyOutDir` 清空 `dist` 后失败；
2. `vite-plugin-dts` 会**重写 `dist/**/*.d.ts`**（当前已是 shim 形态，继续保留失去类型的错误状态）；
3. 无论成功或失败，**唯一完整的域实现副本都可能被清空/覆盖** ⇒ 与 INCIDENT 的禁令一致，**必须继续禁止**。

> 附注：这也解释了当前 typecheck 变红——`dist/domain/*.d.ts` 已被重写成 shim，域类型经循环 re-export 退化为 `any`（实测 23 处 `TS7006` 全部出现在测试的回调参数上，`src/view/**` 0 报错，但那是“any 掩盖”而非“类型正确”）。

### 3.2 安全备份步骤（只给方案，本叶未执行）

> 目标：在**任何恢复写盘/任何 build** 之前，把“唯一实现副本”与“当前可工作树”做成可校验、可回滚的双份快照；快照本身不得依赖 `dist` 原地有效。

1. **冻结声明**：在 `test_reports/f27/r9/RECOVERY_LOCK.md` 写明“`dist` 视为只读产物；恢复完成前禁止 `vite build` / `vite preview --build` / 任何写 `dist` 的命令”。
2. **备份 `dist`（最重要）** → `test_reports/f27/r9/backup/dist_20261027/`
   - 含 `index.js`、`index.d.ts`、`domain/**`、`view/**` **全 44 文件**；
   - 同时把 `test_reports/f27/r8/p/dist_index_backup_20261026.js` 复制进同目录（作为**独立第二副本**，防单点）。
3. **备份当前源树** → `test_reports/f27/r9/backup/src_20261027/`（47 文件：`src/index.ts`、`domain` 18、`view` 24、`__tests__` 4）。
4. **备份构建配置** → 同目录 `config/`：`package.json`、`pnpm-lock.yaml`、`vite.config.ts`、`vitest.config.ts`、`tsconfig.json`、`R0_CONTRACT.md`。
5. **生成清单**：对备份目录与原地目录分别 `Get-FileHash -Algorithm SHA256 -Recurse`，输出 `manifest_sha256.json`（路径/大小/SHA256/UTC 时间）+ 一份 `manifest.md` 人读版。
6. **完整性验证（三条硬判据，缺一不算备份完成）**：
   - 文件数：`dist` 备份 = **44**，`src` 备份 = **47**；
   - `dist/index.js`：size = **474,121** 且 **MD5 = `65FDEF0E63D126ECD0DA2E5B388A8F2F`**；
   - 两份 `index.js`（原地 vs 备份 vs r8 备份）**三方 MD5 相同**；对 `manifest_sha256.json` 做一次**回读重算**（逐条比对，0 差异）。
7. **可还原性演练（不触碰真 `dist`）**：把备份复制到 `%TEMP%\opencode\m12_restore_drill\`，在演练目录重算 SHA256 与文件数，通过后才允许后续恢复写盘。
8. **（恢复后、可选，需人类批准）配置加固**，仅提议不改：
   - `build.outDir: 'dist-next'`（+ `emptyOutDir:true`），`vite-plugin-dts` 显式 `outDir: 'dist-next'`；
   - `package.json` 增 `prebuild` 守卫脚本：若 `src/domain/*.ts` 命中 `../../dist/index.js` 或 `src/domain` 缺实现 → **直接 fail**；
   - 发布/消费仍显式指向 `dist`（由人工批准后原子替换），**构建永不复用 `dist` 作为输入/输出**。
9. **删除/清理禁令**：恢复期间禁止任何 `Get-ChildItem -Recurse -Include … | Remove-Item` 形式的批量清理（本次 P0 即由该模式触发，`-Include` 在 `-LiteralPath + -Recurse` 下未按预期过滤）。

---

## 4. R9 在 domain 仍为 shim 时的安全边界

现状事实：cherry 的 `electron.vite.config.ts:157` 把 `@eureka/cluster-tree` 指到 **`modules/模块12_集群树可视化/src/index.ts`（源码，不是 dist）**，且 cherry `useRootTurnMeta.ts` 直接 import 模块12 `src/domain/time`、`src/domain/turnTimeline`。⇒ **dev 热载走源码**，但 domain 源码目前是 shim → 运行时落到 `dist/index.js`（真实实现）。

| R9 动作 | 当前可行性 | 依据 / 约束 |
|---|---|---|
| **R9-2 预委派视觉/交互**（只改 `src/view/**`，只读现有 domain 导出） | ✅ 可安全推进 | `tsc` 对 `src/view` 0 报错；4 files/69 tests 运行通过；cherry dev 直接加载源码，可 live 验证。**但类型不设防**（domain 全 `any`），需靠运行时测试 + 结构断言 |
| **R9-4 终止后 UI**（`TerminationModal`/`ReceiptDrawer`/`reportSourceModel`/文案） | ✅ 可安全推进（纯 view） | 同上；`reportSourceModel.ts` 已恢复（5,709 B）且测试在位（8 tests） |
| **R9-2/R9-4 中涉及新增 domain 导出**（如新 selector/新常量） | ❌ 必须先恢复 | shim 文件只有一行 re-export，**无处加实现**；往 shim 加代码会被 `dist` 重导出冲突，且 build 自指 |
| **R9-1 预委派事件/状态层**（T0/T1 生命周期 id、原子替换失败、失联、快照） | ❌ 阻塞 | 大概率需改 `clusterTree`/`state`/`turnArchive` 的派生语义；且 `turnPlan`/`run identity` 类新契约在 `dist` 中不存在 |
| **R9-3 同 session 跨回合显示**（“新回合复用旧 child 可见”） | ⚠️ 条件可行 | 若仅消费现有 `turnTimeline/turnArchive`（`originInputId` 已在 dist）→ view-only 可试；**一旦需要新 `origin`/`reuse` 派生或新 selector → 阻塞** |
| `npm run typecheck` 作为闸门 | ⚠️ 不可直接用 | 当前 **RC 2 / 23 errors**（基线）。R9 期间只能以“**不新增错误**（基线 23、且不新增于 `src/view`）”或“临时 tsconfig 排除 `__tests__`”作为口径，并在 note 登记 |
| `npm run build` | ❌ 绝对禁止 | §3.1 |
| 修改 `src/domain/**`（含 `domain/index.ts`） | ❌ 绝对禁止（恢复前） | 会污染恢复基线；且当前 shim 是唯一让运行期走冻结 bundle 的机制 |

**建议**：
- 在 `src/view/**` 内先落 R9-2 / R9-4，并把“需要 domain 支持的接口点”抽成**单一的、可替换的 view 适配层**（如 `view/turnPlanPort.ts`），恢复后一次性接入真实 domain，避免恢复期间反复改 view。
- R9-1 / R9-3 的 domain 部分**挂起**，等 §5-A 完成后按同一 `task_id` 续接。

---

## 5. 恢复路线选项

| 选项 | 内容 | 工作量（估） | 风险 | 对 R9 关键路径 | 需人类裁决 |
|---|---|---|---|---|---|
| **A. 先恢复再开发**（推荐） | 备份 → 落盘 A 类 9 个 → 重建 B 类 5 个 → 反拆 C 类 4 个 → 重建 domain barrel → 重跑/重写测试 → 与 `dist` 逐函数对账 → 解冻 R9 | 2.5–3.5 人日（A/B 落盘与对账 ~0.5–1；C 反拆 0.5–1（`clusterIsoLayout` 占大头）；测试恢复+重写 1；校验/红先证/证据 0.5） | 中：C 类行为偏差（几何/工时）；恢复后 typecheck 可能暴露既有 view 的隐式 any | **全量解锁** R9-1/R9-3，R9-2/R9-4 无返工 | ① 是否接受“C 类=反拆重写、非原源”；② 测试验收是否要求 117 精确（建议否，见 §2.1）；③ 是否批准恢复期改 `vite.config`（outDir 加固） |
| **B. view-only 前进 + 恢复并行** | 立即开 R9-2/R9-4（仅 view）；同时另一支线做 A 的恢复 | 并行；view 0.5–1 人日，恢复同上 | 中高：写面相邻（同模块）、typecheck 基线漂移、恢复后 view 适配点返工；R9-1/R9-3 仍阻塞 | 部分解锁（视觉/终止 UI 先行），R9-1/R9-3 延后 | ① 写面隔离方案（view vs domain 分属不同叶 + 合并顺序）；② 是否接受 R9-5 双通道验收分两次（view 先行、domain 后补） |
| **C1. 放弃 domain 源，永久以 dist 为唯一实现** | 保留 shim，仅补类型声明（手写 `.d.ts`） | 0.5 人日 | **高**：域不可维护、后续任何域改动需反拆补丁、build 永久禁用、类型双源漂移 | 永久阻塞 R9-1/R9-3 及后续所有域演进 | 不建议；若选需人类明确接受“域冻结” |
| **C2. 从 cherry 原始实现重新迁移** | 用 `subagentState/subagentSpec/arbitrationState/subagentTree/navPath` 重跑 R1 迁移，再叠加 R3/R5 | 1.5–2 人日 | 中高：R3/R5 增量（`originInputId`/`turnTimeline`/`labelSolver`/几何 R5 轴）不在 cherry 版内，需从 dist 回补 → 与 A 工作量接近但证据链更弱 | 同 A（更慢） | 仅在 A 的 recovered 源被证伪时启用 |

**推荐**：**A**，但先执行 §3.2 的备份与基线冻结（0.5 人日内可完成），并把 R9-2/R9-4 的**纯视觉部分**作为 A 的并行轻支线（等价于 A+B 的受控组合，前提：view 与 domain 写面分属不同叶、合并顺序固定为 domain→view 适配）。

**R9 关键路径影响一句话**：R9-1（预委派事件/状态）与 R9-3（跨回合显示中的“复用旧 child”语义）**不可能**在 shim 态完成；R9-2/R9-4 可以，但类型保护缺失，验收只能依赖运行时/结构断言。

---

## 6. 当前不可判定项

1. **`dist` 19:24:21 重写事件的性质**：是 `vite build`、`tsc` 带 emit、还是“备份还原 + d.ts 重生成”？证据只能确定“目录被整体重写且 d.ts 来自 shim 源”，**无法确定 `index.js` 是否在该事件中被写入过**（其字节与独立备份一致，但 `CreationTime` 同为 19:24:21）。
2. **`recovered/*.ts` 变体是否为事故前“最后一版”**：缓存条目的生成时间不可得；只能按内容标记（R3-1/R4-0/R5 头注）与 dist 符号面判定。已发现同一文件多版本（`clusterTree` 2 版、`labelSolver` 2 版、`governanceGroup` 2 版、`identity` 2 系）。
3. **`clusterIso.ts` 当前应为 barrel 属推断**：直接源缺失；`recovered/clusterIso.ts` 是 R5 前单体版，不能作为“当前版”证据。
4. **48 tests 的逐文件分解**：与 INCIDENT 列出的 10/8/4/3/2/8 差 13（见 §2.1），**无法确定丢失时各文件真实 test 数**。
5. **cherry `typecheck:web` 当前状态**：本叶未运行（避免长任务与资源占用）。module12 已 RC2，cherry 共用同一 alias→shim 链，**很可能同步变红**；需后续实跑确认。
6. **R9-1/R9-3 是否必然需要新增 domain 导出**：取决于 R9 计划的接口细化（`turnPlan`/`run identity` 的落点）。若最终可全部在 view 侧派生，则阻塞面收窄——需 R9 设计确认。
7. **`index.js` 是否等于“事故前 10-25 23:02 的构建产物”**：`INCIDENT.md:26` 如此声明；本叶只能证实“含 R5、不含 E3/P、与备份同 MD5”，**无法独立证实时间戳**（文件时间已被 19:24 事件覆盖）。

---

## 7. 本次调查方法与复算命令（只读）

```powershell
# dist 完整性 / 双备份互证
Get-FileHash "D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js" -Algorithm MD5
Get-FileHash "D:\eureka_agent\test_reports\f27\r8\p\dist_index_backup_20261026.js" -Algorithm MD5
Get-ChildItem "D:\eureka_agent\modules\模块12_集群树可视化\dist" -Recurse -File | Measure-Object   # 44

# sourcemap 缺失
Select-String "…\dist\index.js" -Pattern "sourceMappingURL|sourcesContent"   # 0 命中

# 时间戳（19:24:21 vs shim 18:57:51）
Get-Item "…\dist\index.js" | Select-Object CreationTime,LastWriteTime

# 类型退化证据（只读，不写文件）
node "…\node_modules\typescript\bin\tsc" --noEmit -p "…\tsconfig.json"      # RC=2，23 × TS7006

# recovered 域源识别
# - 头注/导入面：clusterTree.ts__f4669e5d17e3 含 originInputId、import ./identity
# - 编译产物引用：clusterTree.js__fc39f18c8f97 内 "/@fs/D:/eureka_agent/modules/模块12…/src/domain/identity.js"
```

**证据缺口声明**：本报告所有“A/B/C”判定均基于**文本证据**（源全文 / 编译产物 / dist 实现 / 变更档判据），**未做行为级对账**（对账需恢复后执行，且不得触碰 `dist`）。任何“恢复完成”的结论必须以“逐函数与 `dist` 差分 + 测试红先证”为前提。
