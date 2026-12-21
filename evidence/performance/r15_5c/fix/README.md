# R15.5c L5 · 修复包（**未实施产品修复** —— 按停手条件交付设计）

> 判据来源：`../ddom_ablation.md` §0/§2/§3；数值以 `../ddom_ablation.json` 为准。
> 停手依据（任务书 + `CONTRACT.md` §7）：「若需要主进程 / 契约 / module12 dist 改动 ⇒ 停手，只出补丁包与红先证设计，回人类」。

---

## 1. 为什么不在本叶落地补丁

承重结构（已证）：

1. **属性在第一次 commit 已落地**（默认臂 2/2 `seen`；另 3 例来自 nplus 诊断臂，不可判该命题）⇒ 不存在「补一次 flushSync 就能提前 DOM」的空间；X1/X2 两臂实测**不变/更慢**（X3 UNDECIDABLE，n=1）。
2. `D_DOM` = **终态事件所在长任务在 commit 之后的剩余段**（20/20 样本 `t_ui = LT_end`，最坏 1.0ms）⇒ 要降 `D_DOM` 只能**缩短该任务**（减少同任务渲染/布局次数或单次成本）。
3. 该任务的成本分布在两处：
   - `nplus=off`（**产品默认**）⇒ `vm` 每渲染换引用，同任务内出现 3–4 轮全树渲染+布局；p2c01 单例内部分解为首轮 ~130ms（其中 label 布局 ~105ms，`label_start 19.1 → label_layout 126.3`）；其余样本 label_layout 99.7–181.2ms ⇒ **不是每轮常数**。
   - 即使 `nplus=on`（单次提交），commit 后仍有 **280–333ms** 的其它同任务工作（未逐组件归因，禁止猜）。

⇒ 可落地的最小改动要么是**产品默认值变更**（F1，架构取舍面），要么是**跨文件行为改动**（F2），要么是 **module12 dist 重建**（F3）。三者都超出 L5 单叶写面，故只出设计。

---

## 2. 候选补丁（按风险/收益排序）

### F1（局部、低风险）· `nplus` 默认 ON

- **file:line**：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1105-1110`（`isR13NPlusEnabled()`，当前语义 = `globalThis.__eureka_r13_nplus === true`，默认 false）。
- **改法（示例，未实施）**：
  ```ts
  const isR13NPlusEnabled = (): boolean => {
    const g = globalThis as unknown as Record<string, unknown>
    const value = g.__eureka_r13_nplus
    if (value === false) return false           // 显式关闭仍可用（A/B 需要）
    return true                                 // 默认开
  }
  ```
- **实测收益**：`D_DOM p50 441.1 → 320.7`（n=3；去掉可见提交级联）；`D_commit p50 172.0 → 111.8`。
- **未达绿**：仍 >100；且 `A_main` 在 2/3 样本升高（380.7 p50，n=3，噪声大）⇒ 需更大 n 与回归。
- **风险**：默认值变更触及 F34-R13 决策面（`DECISION_NPLUSPLUS_R13.md`），须人类裁决；不允许把它当「已修复」。

### F2（主线、中风险）· 终态 fan-out 合并为单次渲染

- **file:line**：
  - `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts:274-286`（`f02SetTerm` → `bridgeTerminalFrameFact` → 全量扫 `messageBlocks.entities`）
  - 同文件 `:300-339`（逐块 `updateOneBlock` dispatch）
  - `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts:527-604`（`f02Mark('store_pre')` → `setFacts(...)` + 写 `localStorage` → `f02Mark('store_post')`；flushSync 门在 `:596-604`）
- **改法方向（未实施）**：把该 tick 内的 N 次块更新 + facts 更新收敛为**一次** store 通知 / 一次 render（例如：批量收集 block patch，单次 `applyBlocks`；facts 与 blocks 用同一 `unstable_batchedUpdates`/同一 store 事务边界落地），并避免在更新路径里同步写 `localStorage`（移到 idle / 微任务后）。
- **验收目标**：同一长任务内**只有 1 次** `commit`（当前 3–4 次）且 `D_DOM p50 ≤ 100`。
- **边界**：改动落在终止/结算路径（R15.5c 的 `post_idle`、`D_commit` 面），必须独立红绿 + 全量回归，不能在 L5 内顺手做。

### F3（成本、需重建 dist）· label/canvas 布局 ~105ms/次

- **file:line**：`modules/模块12_集群树可视化/src/view/LabelLayer.tsx`、`ClusterTreeCanvas.tsx`（布局计算处；`r12Mark` 在 `:604/801/1426`、`:604`）。
- **现象**：1–3 节点的小树，`label_start 19.1 → label_layout 126.3`（≈105ms）⇒ 成本与树规模不成比例（疑似随 **全部会话/blocks 规模** 增长）。
- **约束**：module12 为独立构建产物（`@eureka/cluster-tree` dist），本叶**禁改 dist**；改动需 module12 owner 在其支线重建并回归。

---

## 3. 红/绿设计（交给实施方，可直接用）

```yaml
pre_fix_red:
  input:  "同 clean 实例 / --tier single / 同 viewport / deepseek:deepseek-flash / nplus 默认值"
  assert: "D_DOM p50 < 100"
  expect: AssertionError          # 当前实测 p50 = 441.1（n=7）
  evidence: "ddom_ablation.json arms.X0.D_DOM.vals = [429.5,441.1,509.9,478.6,421.0,400.9,513.0]"
post_fix_green:
  - "D_DOM p50 <= 100（**每臂 n>=5**，无 retry 同 case；恢复 CONTRACT §2 硬门）"
  - "A_main / B_render / D_commit / D_total 的 p50 不劣化（<= 各自 pre-fix p95）"
  - "attr_term / attr_state 两个独立布尔仍为终态（不得只落析取；属性不得后移）"
  - "同任务内 commit 次数（marks commit1..4）<= 1（F2 专用判据）"
  - "器械 4 项自检全 1（DOM 命中 / 注入可检索 / 端口 owner ∈ 自起树 / raw 非空）"
recompute: "python test_reports/r15_5c/analyze_ablation_l5.py"
rollback: "cherry renderer-only 改动：Copy-Item .bak 覆盖回原文件（两仓均无 VCS commit，git checkout 不可用）；禁止把 A/B 标志留在产品默认值上"
```

---

## 4. 回滚 / 本叶已还原清单

| 项 | 状态 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | **已还原**（sha256 `C846C3CC8736B6D20F10C3741A254D0C22CE0D369D56C2CD03168FB65719E9CA` = 备份逐字一致） |
| `test_reports/r15_5c/instrument/probe_A.patch` | 保留（探针 A 补丁，供 R16 复现/对比） |
| `test_reports/r15_5c/instrument/backup/ClusterTreeTrigger.tsx.bak` | 保留（改前原文） |
| `public/` / 主进程 / module12 dist | **未改动** |
| `test_reports/r15_5c/arms/clean/cases/c01..c11`（L3 冻结证据） | **未改动**（新样本一律带 `x0*/x1*/x2*/x3*/x4*/p2*` 前缀） |
| 还原核对 | 备份 sha256 == 现文件 sha256（`C846C3CC…9CA`）；两仓无 VCS commit ⇒ 以备份为唯一基线 |
| `_harness/run_r155c.py` | 追加 `--case-prefix` / `--probe-arg`（默认行为不变） |
