# f27 R9 REC / R-B 叶报告（state / arbitration / rootInput / domain barrel）

- 日期：2026-10-27
- 叶身份：R9 T1 REC/R-B（general 子代理）
- 工程根：`D:\eureka_agent`
- 写面（严格限定）：`modules/模块12_集群树可视化/src/domain/{state,arbitration,rootInput,index}.ts`
- 证据落点：`test_reports/f27/r9/recovery/r_b_manifest.json`（本报告同目录）
- 声明边界：**本报告只报 B 类 3 文件 + barrel 落盘**，不宣称 domain 全恢复，不宣称 typecheck 绿。

## 0. 结论先行

| 项 | 结果 |
|---|---|
| `dist` 完整性 | 未触碰；`index.js` = 474,121 B / SHA-256 `b95bc139…e8732f` / MD5 `65fdef0e…8f2f`，与 `RECOVERY_LOCK.md` 一致 |
| `state.ts` | 已按 R1 生成器全文（`write_r1_files.py:52-152`）落盘；与 `dist/index.js:13-59` 逐项同名同值 |
| `arbitration.ts` | R1 全文 + 补 `ARBITRATION_STATUSES` / `ARBITRATION_STATUS_LABELS`（取 `dist/index.js:5-13` 原值） |
| `rootInput.ts` | 由 `recovered/rootInput.js__cdd53a562357` JS→TS，补 `RootInputMessageLike` / `RootInputMessagesStateLike`；逻辑零改动 |
| `index.ts` | 真实 barrel 已写：显式 re-export 16 个 domain 模块（A/B/C），`clusterIso` 经其两个源模块等价保留 |
| UTF-8 | 4 文件 `U+FFFD = 0` |
| 导出面对账 | dist 114 values / 84 types；当前缺口仅 `layoutClusterIso`（`clusterIsoLayout.ts` 仍是 shim，C 叶未落盘），类型缺口 0 |
| 镜像 typecheck | 用真实 `clusterIsoLayout` 桩替换后：barrel 歧义 = 0、缺失 = 0；仅剩跨叶 `governanceGroup` 缺陷 2 条 |
| 阻断项 | ① `clusterIsoLayout.ts` 仍 shim（不是本叶写面）② `governanceGroup.ts` 落成了 cherry 变体（不是本叶写面）③ `clusterIso.ts` 仍 shim（barrel 不复用它，运行期 view 仍落 dist） |

## 1. 重建依据与来源

### 1.1 `state.ts`（2,872 B，SHA-256 `fd7f73a1…85fc77`）

- 依据：`test_reports/f27/r5/r1_domain/tools/write_r1_files.py:52-152`（`STATE` 常量全文）。
- 互证：`dist/index.js:13-59`。
  - 9 态顺序：`requested / spawning / running / blocked / settling / succeeded / failed / cancelled / unknown`
  - `BASE_STATES` = 前 5；`TERMINAL_STATES` = 后 4（含 `unknown`）
  - `deriveProjections`：running = spawning|running|settling；terminal = TERMINAL_STATES；blocked = blocked；非法态抛 `SubagentStateError`
  - `stateFromBlockStatus`：pending→requested；processing|streaming→spawning；writing→running；paused→blocked；success|done→succeeded；error|failed→failed；unknown/其它→unknown
  - `coerceLegacyState`：非字符串/空→unknown；命中 9 态原样；否则走 block-status 映射
  - `isTerminalState`：类型守卫
- **九态与转移/映射语义未做任何改动**。

### 1.2 `arbitration.ts`（981 B，SHA-256 `74dc7c17…c85e9`）

- 类型依据：R1 `write_r1_files.py:433-451`（`ArbitrationStatus` / `ArbitrationOverlay`）。
- 常量依据：`dist/index.js:5-13` 原文值。
  - `ARBITRATION_STATUSES = ['suspected','arbitrating','terminated']`
  - `ARBITRATION_STATUS_LABELS = { suspected:'疑似卡死', arbitrating:'仲裁中', terminated:'已终止' }`
- 必要性：`src/view/ClusterTreeCanvas.tsx:35`、`ClusterTreeNode.tsx:26`、`GovernanceDock.tsx:19`、`LabelLayer.tsx:25` 直接消费 `ARBITRATION_STATUS_LABELS`；缺则 view 断裂。
- 标签值直接从冻结 bundle 提取（UTF-8 读取），非记忆/推断。

### 1.3 `rootInput.ts`（4,349 B，SHA-256 `f47424e3…39c4f9`）

- 依据：`test_reports/f27/r8/p/recovered/rootInput.js__cdd53a562357`（Vite dev 转译全文，65 行）。
- 互证：`dist/index.js:1232-1248` 同构（含 `blockLookupOf` 内联）。
- 逻辑逐条保留：
  - 仅取 `role === 'user'`；从尾向头扫；
  - `[治理回传]` user 消息跳过（`isGovernanceContinuationMessage`，R5-22 同回合续接）；
  - 命中即返回；id 非字符串或 trim 空 ⇒ `null`，**不回溯更早 user**；
  - 空数组/非法入参 ⇒ `null`；
  - `selectRootInputIdFromState`：`messageIdsByTopic[topicId]` → `entities[id]` 过滤 → 传给 resolve；block 源 = 显式 `blockEntities` 优先，否则 `state.blockEntities`。
- JS→TS 只补类型，未改任何分支/顺序/返回。
  - 新增 `RootInputMessageLike`（`id? / role? / blocks?`，与 `TurnMessageLike` 同风格）
  - 新增 `RootInputMessagesStateLike`（`messageIdsByTopic / entities / blockEntities`）
  - `blockEntities` 复用 `turnContinuation` 的 `ContinuationBlockLike` / `ContinuationBlockLookup`
    （已核 `src/domain/turnContinuation.ts` 现为真实实现并导出这两个类型）

### 1.4 `index.ts`（1,199 B，SHA-256 `8c24b214…7448f`）

- 由 3,880 B 的 shim（`export … from '../../dist/index.js'`）替换为真实 barrel。
- 显式 re-export 16 个模块（原 R1 清单 11 个 + R1 后新增 `navPath` / `time` / `turnContinuation` / `turnTimeline` / `workTime`）：

```
arbitration, state, identity, forest, clusterTree,
clusterIsoGeometry, clusterIsoLayout, labelSolver, navPath,
turnArchive, governanceGroup, rootInput, time,
turnContinuation, turnTimeline, workTime
```

- **`clusterIso` 的处理**：`src/view/ClusterTreeIso.tsx:24` 从 `../domain/clusterIso` 同时取 `baseLForWidth`（几何模块）与 `layoutClusterIso`（布局模块），可证 `clusterIso.ts` 是二者的纯 barrel。若 barrel 再 `export * from './clusterIso'`，会同名二次导出（`TS2308`）。因此 barrel **直接导出 `clusterIsoGeometry` + `clusterIsoLayout`**，`clusterIso` 的导出面被逐符号等价保留。
- `clusterIso.ts` / `clusterIsoLayout.ts` 的**文件内容本叶未改**（遵守「不修改 clusterIso.ts / clusterIsoLayout.ts」）。

## 2. 导出面对账（dist/domain/index.d.ts）

`dist/domain/index.d.ts`（3,877 B）本身已是 shim 形态，但其 value/type 名单仍是冻结导出面基准：

| 项 | 数量 | 当前缺口 |
|---|---:|---|
| value | 114 | `layoutClusterIso`（唯一） |
| type | 84 | 0 |

- 缺口归属：`layoutClusterIso` 属 `clusterIsoLayout.ts`（C 类，当前仍是 36 B shim）。
- 其余 A/B/C 文件（含本轮 `time` / `turnContinuation` / `workTime`）落盘后，名单已全部覆盖。
- 同名冲突扫描：16 个模块间 `duplicate_names = {}`。
- 逐模块导出数（当前）：arbitration 4 / state 10 / identity 24 / forest 17 / clusterTree 27 / clusterIsoGeometry 23 / clusterIsoLayout 0(shim) / labelSolver 26 / navPath 16 / turnArchive 8 / governanceGroup 9 / rootInput 4 / time ? / turnContinuation ? / turnTimeline 14 / workTime ?（具体见 manifest `coverage.per_module`）。

## 3. 验证证据（可复算）

1. **dist 哈希（写前 + 写后）**
   ```powershell
   python -c "import hashlib,pathlib; p=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js'); b=p.read_bytes(); print(len(b), hashlib.sha256(b).hexdigest(), hashlib.md5(b).hexdigest())"
   ```
   → `474121 b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f 65fdef0e63d126ecd0da2e5b388a8f2f`（`RECOVERY_LOCK.md` 值）。

2. **UTF-8 / U+FFFD**：manifest `written_files[*].ufffd_count` 全为 0。

3. **范围 typecheck（只读，节点经 python subprocess 调用）**
   - `tsc --noEmit`，files = `src/domain/*.ts`，`types: []`。
   - RC 2 / 199 errors：
     - `state.ts` / `arbitration.ts` / `rootInput.ts` = **0 error**；
     - `index.ts` = 197 × `TS2308`，**全部**由仍为 shim 的 `clusterIsoLayout.ts`（整面 re-export `dist/index.js`）造成；
     - `governanceGroup.ts` = 2 × `TS2307`（`./subagentSpec` / `./subagentState`）。

4. **镜像 typecheck（证明 barrel 自身无歧义）**
   - 把 `src/domain/*.ts` 复制到 `%TEMP%\opencode\rb_mirror_domain`（仓库零改动），用**最小真实 `clusterIsoLayout` 桩**替换 shim 后跑同一 tsc。
   - 结果：`barrel_ambiguity_errors = 0`，`uncovered = 0`；仅剩 step 3 的 `governanceGroup` 2 条 `TS2307`。
   - 结论：`index.ts` 的 197 条 `TS2308` 不是 barrel 设计缺陷，唯一成因是 `clusterIsoLayout` shim；该文件落真后歧义应自动消失。

5. **未跑**：全量 `tsc`（HD10 基线红 / README 口径）、`vitest`（R-T 测试未就绪）、任何 build、任何 dev/核/桥启停。

## 4. 阻断项 / 跨叶事项（不在本叶写面，未修改）

| # | 事项 | 影响 | 建议归属 |
|---|---|---|---|
| B-1 | `governanceGroup.ts` 落成了 cherry 变体：`import { … } from './subagentSpec'`、`import type { SubagentState } from './subagentState'` | module12 内解析失败（2 × TS2307），`turnContinuation` 也依赖它 | A 类落盘叶（应改用 `./identity` + `./state`，参考 `recovered/governanceGroup.ts__d05ba254ce82`） |
| B-2 | `clusterIsoLayout.ts` 仍是 36 B shim | 197 × TS2308；`layoutClusterIso` 导出缺口；最终 barrel 无法全绿 | C 类反拆叶 |
| B-3 | `clusterIso.ts` 仍是 36 B shim | 本 barrel 不复用它，故无歧义；但 view 直接 import 它，类型仍退化 `any`（运行期落 dist 行为一致） | B 类 barrel 叶 |
| B-4 | `rootInput.ts` 的类型依赖 `turnContinuation` 的 `ContinuationBlockLike` / `ContinuationBlockLookup` | 已核当前真实定义存在且结构匹配；若后续重命名需同步 | C 叶 / R-T 复核 |
| B-5 | `clusterIsoLayout` 落盘后若 re-export `clusterIsoGeometry` 的同名符号 | 会与本 barrel 的 `export *` 形成 TS2308 | C 叶注意：只导出 `layoutClusterIso`（+ 自身本地类型） |

## 5. 复算命令

```powershell
$env:PYTHONIOENCODING="utf-8"
# 1) dist 哈希（应为 474121 / b95bc139… / 65fdef0e…）
python -c "import hashlib,pathlib; p=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js'); b=p.read_bytes(); print(len(b), hashlib.sha256(b).hexdigest(), hashlib.md5(b).hexdigest())"
# 2) 本叶 4 文件哈希 / U+FFFD
python -c "import pathlib,hashlib; d=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\src\domain'); [print(f, (lambda b:(len(b),hashlib.sha256(b).hexdigest(),b.decode('utf-8').count(chr(65533))))((d/f).read_bytes())) for f in ['state.ts','arbitration.ts','rootInput.ts','index.ts']]"
# 3) 导出面差异 / 记录复算（读 r_b_manifest.json 对应字段）
python -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f27\r9\recovery\r_b_manifest.json',encoding='utf-8'));print(d['coverage']['uncovered_values'],d['coverage']['uncovered_types'],d['coverage']['duplicate_names'])"
```

## 6. 交接状态

- 工程过程：读锁/调研/write_r1_files/rootInput JS→TS 与 dist 三处对账 → 先写 state/arbitration/rootInput → 最后写 barrel → 范围 tsc + 镜像 tsc + 导出面 diff → manifest/报告落盘。
- 交接状态：本叶 4 文件**已落盘并自检通过**；domain 整体**未闭合**（B-1 / B-2 / B-3 未解决）。
- 接续入口：C 叶落 `clusterIsoLayout.ts`（只导出 `layoutClusterIso`）→ A 叶修正 `governanceGroup.ts` 导入 → R-T 跑范围 tsc + vitest → 复核本 manifest 的 `uncovered_values` 归零。
