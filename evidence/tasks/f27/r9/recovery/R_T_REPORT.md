# R9 T1 · REC/R-T 交付报告：domain parity / 行为测试（通道 A）

- 日期：2026-10-27
- 叶身份：R9 T1 **REC/R-T**（`subagent_type=general`）
- 工程根：`D:\eureka_agent`
- 写面（严格限定）：`modules/模块12_集群树可视化/src/__tests__/{domainParity.r9.test.ts, turnTimelineWorkTime.r9.test.ts}` + 本报告 + `R_T_RED.md` / `R_T_GREEN.md`
- 纪律声明：**未改**产品代码（`src/domain/**`、`src/view/**`、`src/index.ts`）、**未改** cherry / `public/` / `.trae/` / `AGENTS.md`；**未 build**；**未启停** dev/核/桥；**未触碰** `dist/`；未直接调用 npm/pnpm（一律经 `run_pnpm.py`）。
- **本报告不宣称 domain 全恢复 / 解冻**：只报 parity 结果、失败项与残余。

---

## 一、交付物

| # | 文件 | 性质 |
|---|---|---|
| 1 | `modules/模块12_集群树可视化/src/__tests__/domainParity.r9.test.ts` | 新建（41 用例 / ≈302 组差分输入） |
| 2 | `modules/模块12_集群树可视化/src/__tests__/turnTimelineWorkTime.r9.test.ts` | 新建（22 用例，2026-10-26 真实样本） |
| 3 | `test_reports/f27/r9/recovery/R_T_RED.md` | 红侧证据（反事实两跑制） |
| 4 | `test_reports/f27/r9/recovery/R_T_GREEN.md` | 绿侧证据（rc/计数/墙钟/边界） |
| 5 | `test_reports/f27/r9/recovery/R_T_REPORT.md` | 本报告 |

未写入 `src/__tests__` 之外的任何源码；未新增/删除测试 fixture 文件（`turnTimeline.test.ts` 的丢失 fixture 未重建，本文件用 survey §4.2 真实样本 + 最小重建区间）。

---

## 二、冻结基线核对（写前 / 写后）

| 项 | 期望（`RECOVERY_LOCK.md`） | 写后实测 | 判定 |
|---|---|---|---|
| `dist/index.js` 字节 | 474,121 | 474,121 | ✅ |
| `dist/index.js` SHA-256 | `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f` | 同值 | ✅ |
| `dist/` 文件数 | 44 | 44 | ✅ |

⇒ 未触发"dist 哈希不符即停手"条件。

---

## 三、运行结果（rc / 计数 / 墙钟）

命令（P-2 已验证的等价形式；`--dir` 属 pnpm 参数须在 `exec` 前，无 workspace ⇒ 不用 `--project`）：

```powershell
$env:PYTHONIOENCODING="utf-8"
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" `
  exec vitest run src/__tests__/domainParity.r9.test.ts src/__tests__/turnTimelineWorkTime.r9.test.ts `
  --reporter=default --reporter=json --outputFile=<tmp>\rt_green.json
```

| 跑次 | rc | 用例 | 套件 | 墙钟 |
|---|---|---|---|---|
| **GREEN**（默认期望） | **0** | **63 passed / 63**（41 + 22） | 2 passed | **2.28s** |
| **RED**（`R9_RT_RED=1` 反事实期望） | **1** | 63 总 / **55 failed** / 8 passed | 15 failed | **3.19s** |

- 单次 ≪ §4.16 的 5 分钟上限；只跑本叶两个文件，**未跑全量**（按任务约束）。
- RED 中仍通过的 8 条已逐条给出理由（`R_T_RED.md` §2.1）：均非"恒真判据"，而是不随期望翻转的自检/幂等/时区等价项。

### 3.1 差分函数清单与用例分布（`domainParity.r9.test.ts`）

| 函数 | 差分输入组数 | 附加显式断言 |
|---|---:|---|
| `stateFromBlockStatus` | 17 | 关键映射 4 条（`writing→running` 等） |
| `coerceLegacyState` | 20 | — |
| `deriveProjections` | 11（9 态 + 2 非法） | running 口径 9 条 |
| `isTerminalState` | 14 | — |
| `normalizeAgentKey` | 12 | — |
| `isGovernanceRole` | 12（`ROLES` 7 + 5 非法/大小写） | — |
| `normalizeGovernanceType` | 16 | — |
| `governanceFamilyOf` | 22 | unknown 不回退 homura 4 条 |
| `buildGovernanceGroupVM` | 4（identityOf / classify / 混合 / 空） | — |
| `formatClock` | 14 | — |
| `formatDuration` | 23 | 0/999/1000/60s/1h/负数 6 条 |
| `computeWorkBreakdown` | 18 | — |
| `computeWorkTimeMs` | 18 | — |
| `computeTurnWorkTimeMs` | 18 | `childMs<=0 ⇒ null` 2 条 |
| `isGovernancePushText` | 9 | — |
| `isGovernanceContinuationMessage` | 11 + 11（有/无 blockOf） | — |
| `isGovernanceSubagentContinuation` | 9 | — |
| `planTurnTimeline` | 12（空 / 单回合 / 两回合复用 / 窗口未知 / beforeFirst / 歧义中间 / 重复 id / 坏 id） | 数组顺序 4 条 |
| `buildTurnTimeline` | 3（治理回传不新开回合 / 同 id 去重 / 空） | 边界顺序 2 条 |
| `selectRootTurnBoundaries` | （经 buildTurnTimeline 覆盖） | 跳过 `[治理回传]` + 顺序 2 条 |
| `buildTurnArchive` | 7 + 3（同 origin / 跨原点交集 fail-loud） | — |
| `createTurnSnapshot` | 3 | 深冻结/不共享引用 3 条 |
| `buildClusterTree` | 11（空 / 单节点 / 多级 / 重复 id / 空 parent / 非法 id / 孤儿 / 环 / 原点证据 / synthetic root） | stats 子会话口径 1 条 |
| `buildForestDoc` | 4（最小 / 空 / 孤儿 / 环） | — |
| `spanElapsedMs` / `computeWorkBreakdown` | 18（补充钉住） | — |

- 逐函数**差分 = 0**（local vs dist 规范化 JSON 全等；规范化保留 `undefined` / `NaN` / `±Infinity` / `-0`，数组顺序参与比较，对象键排序不参与）。
- 错误路径同样对位：`deriveProjections` 非法态、`buildClusterTree`/`buildForestDoc` 孤儿/环、`buildTurnArchive` 三类 fail-loud，两侧的 `Error.name` 与 `message` 全等。
- 导出面：`dist/domain/index.d.ts` 的 **114 值名**在本地 barrel 全部存在；本地相对 dist 的额外值**恰为** `['colorForRole','visualMarkOf']`（已知 W-1）；`layoutClusterIso` 由窄 shim 提供且为函数。

### 3.2 跨回合样本（`turnTimelineWorkTime.r9.test.ts`，22 用例）

取自 `survey_cross_turn.md` §4.2（2026-10-26 人类实测会话）：3 个真实根回合 + `[治理回传]` 第 4 条 user 消息；child A/B/C/D 的 cherry `created_at` 均落在 turn1，turn2 新建 child = 0。

| # | 判据 | 结果 |
|---:|---|---|
| 1 | 边界 3 个、`[治理回传]` 不新开回合、summary 原文 | ✅ |
| 2 | `isGovernanceContinuationMessage` 对 turn4 push 判真 | ✅ |
| 3 | origin 不变：`history[0].originInputId = msg_178e2172…`、`currentOrigin = msg_178fe393…` | ✅ |
| 4 | 两回合复用：A/B/C/D 全落 turn1 历史，`currentChildIds = []` | ✅ |
| 5 | 复用不迁移节点（A/B 不出现于 current；`currentTreeChildIdSet` 不含 A） | ✅ |
| 6 | 幂等：两次规划 `toEqual` 且 `not.toBe`（无内存态） | ✅ |
| 7 | 历史降序：turn2 前、turn1 后 | ✅ |
| 8 | 最后边界起点缺失 ⇒ `currentWindowKnown=false` 且不吸收 child | ✅ |
| 9 | 无 `created_at`／早于首边界 ⇒ `unassigned` / `beforeFirst`（不伪造归属） | ✅ |
| 10 | `buildTurnTimeline` 与 `planTurnTimeline` 口径一致、边界数 3 | ✅ |
| 11 | 空输入：无边界/无 child/窗口不可判定 | ✅ |
| 12 | turn1 两 span 求和（6366 + 9462 = 15828；total 362102） | ✅ |
| 13 | turn2 无新建 child ⇒ `computeTurnWorkTimeMs = null`（HUD 不显示）、`computeWorkTimeMs = 346274` | ✅ |
| 14 | 复用“本次使用”区间 1931ms ≠ 用 `created_at` 起算的 344366ms（虚高反例） | ✅ |
| 15 | `running` 取 `now`；缺终点 / 终点早于起点 / 非法时间 ⇒ null | ✅ |
| 16 | 任一 span 缺源 ⇒ 整体 null（不跳过、不估算、非 0） | ✅ |
| 17 | root 边界 0 / 999 / 1000 / 负数 + `childMs=0` 双判据 | ✅ |
| 18 | `formatDuration`：999→null、0→null、1000→`00:01`、15828→`00:15`、346274→`05:46` | ✅ |
| 19 | `formatClock`：同瞬时不同时区表示逐字相同（TZ 无关等价） | ✅ |
| 20–22 | 三条器械自检（AssertionError 可观测 / null≠0 / RED 开关） | ✅ |

> `endedAt` 为**最小重建**（survey 只提供 child 起点与第二次 prompt 时刻），仅用于区间求和口径验证，不冒充取证值；已在文件头注明。

---

## 四、失败归因

| 项 | 结论 |
|---|---|
| parity 差分 | **0**（无失败项；35 个函数面/导出面判据全绿） |
| RED 55 failed | **预期**：反事实期望开关所致，证明判据非恒真；非产品缺陷 |
| 首轮 GREEN | 首轮即 62/62 绿（后补 1 条差分管线自检 → 63/63）；**无"先红后修"的实现返工**，因 R9 子集已由 A/B/C 叶落盘 |

---

## 五、残余 / 未做（不得视为闭合）

| # | 项 | 归属 / 说明 |
|---|---|---|
| 1 | **`src/domain/index.ts` 2 × `TS2308`**：`ClusterIsoLayout`、`ClusterIsoLabelPlacement` 被 `clusterIsoGeometry` 与 `clusterIsoLayout`（窄 shim 的双 `export`）重复导出 | **非本叶写面**（domain barrel / C 类 shim）。定向 `tsc` 仅剩此 2 条；本叶 2 测试文件 **0 error**。建议 lead 在 C 类落真时收窄 shim 的 type 导出 |
| 2 | `layoutClusterIso` **几何/标签预算差分未做** | 后置批（RECOVERY_LOCK 规则 6）；本叶只证 `typeof === 'function'` |
| 3 | `identity.ts` 的 `visualMarkOf` / `colorForRole` 与 `src/view/subagentVisual.ts` 双源 | 已知 W-1；本叶只断言"额外导出恰为此二者"，不裁决二选一 |
| 4 | `governanceGroup.ts` 的 import 变体 | **已由 lead 修为 module12 变体**：当前文件 `import { isGovernanceRole, normalizeAgentKey, safeResolve } from './identity'` + `import type { SubagentState } from './state'`（实测确认；R_A B-1 已解除）。本叶以当前文件为准，未改动 |
| 5 | `buildTurnArchive` 的**宿主端到端**（usage/复用实例与 archive 的交集 0） | P-4 / V3；本叶只证 domain VM 层 fail-loud 与分组 |
| 6 | 通道 B（MDLT）/ UI / 宿主接线 / live 证据 | 不在本叶；R9-3 未闭合 |
| 7 | 117 用例精确计数 | 不宣称；本叶按"≥目标用例数 + 等价判据"口径（survey §2.1） |
| 8 | 全量 `tsc` / `build` / 全量测试 | 全量 tsc 为 HD10 基线红（P-2 记 50 条，含 `src/index.ts` 等）；build 仍禁 |

---

## 六、三段交接

- **(1) 工程过程**：读 RECOVERY_LOCK / survey §1.2/§2/§4/§5 / R_A·R_B·R_C 报告 / `dist/index.js` 与 `dist/domain/index.d.ts` / 16 个 domain 源 / 既有测试风格 → 先写 `domainParity.r9.test.ts`（41 例，≈302 组差分）→ 写 `turnTimelineWorkTime.r9.test.ts`（22 例，survey §4.2 样本）→ GREEN 首跑 62/62 → 补差分管线自检（63）→ RED 两跑（55/63 红）→ 定向 tsc（修掉本叶 2 条 TS2352 后本叶 0 error）→ 基线复核（dist 哈希/44 文件不变）。
- **(2) 交接状态**：**两个测试文件已完成并全绿**；domain parity 在 R9 子集面 0 差分。**仍不闭合**：`index.ts` 2 × TS2308（非本叶）、`layoutClusterIso` 几何差分为后置批、通道 B/UI/live 未做。
- **(3) 最终结果**：GREEN rc=0 / 63 passed / 2.28s；RED rc=1 / 55 failed（反事实）；证据 = 本报告 §三 + `R_T_RED.md` + `R_T_GREEN.md`；diff 0。

---

## 七、复算命令（只读）

```powershell
$env:PYTHONIOENCODING="utf-8"

# 1) 冻结基线（须为 474121 / b95bc139…e8732f / 44 文件）
python -c "import hashlib,pathlib,os; p=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js'); b=p.read_bytes(); print(len(b), hashlib.sha256(b).hexdigest()); print('files', sum(len(f) for _,_,f in os.walk(p.parent)))"

# 2) GREEN
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run src/__tests__/domainParity.r9.test.ts src/__tests__/turnTimelineWorkTime.r9.test.ts --reporter=default

# 3) RED（反事实，期望 rc=1）
$env:R9_RT_RED="1"
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" exec vitest run src/__tests__/domainParity.r9.test.ts src/__tests__/turnTimelineWorkTime.r9.test.ts --reporter=default
Remove-Item Env:\R9_RT_RED

# 4) 定向 tsc（本叶 2 文件；预期仅剩 src/domain/index.ts 的 2 条 TS2308）
python -c "import subprocess; base=r'D:\eureka_agent\modules\模块12_集群树可视化'; fs=[base+r'\src\__tests__\domainParity.r9.test.ts',base+r'\src\__tests__\turnTimelineWorkTime.r9.test.ts']; a=['node',base+r'\node_modules\typescript\bin\tsc','--noEmit','--strict','--skipLibCheck','--moduleResolution','bundler','--module','esnext','--target','es2022','--jsx','react-jsx','--types','node']+fs; r=subprocess.run(a,capture_output=True,text=True,encoding='utf-8',cwd=base); print(r.returncode); print(r.stdout)"
```
