# R15.5e · F3（module12 label/canvas 布局降本）· 组级契约（冻结）

> 角色：**R15.5e F3 修复中层**（group lead）。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 上游：`test_reports/r15_5d/R15_5D_REPORT.md`（F2：`D_DOM p50` 339.2→199.7，未达 ≤100）、`test_reports/r15_5c/R15_5C_REPORT.md`（承重 `ClusterTreeTrigger.tsx:1520/1590-1596`；label 布局 ~105ms）。
> **R16 不启动**。不碰共享面 / E4b / IS。不写 `current-note.md`。

---

## 1. 本轮目标（单一）

在**不新增平行 UI、不改产品默认开关值、不碰 `public/`** 的前提下，降低 module12 label/canvas 布局成本，并重建 module12 `dist`；使同输入 A_clean 的 `D_DOM p50` 从现状（≈199.7，F2 后）趋向 ≤100。

**非目标**：F1（nplus 默认值）、F4、R16、E4b/IS。

## 2. 冻结环境（与 R15.5c/5d 逐字一致，禁止漂移）

| 项 | 值 |
|---|---|
| offset / tag | **65** / `dev-65` |
| 实例端口 | vite **5239** / cdp **9398** / api **23398** |
| 专属桥 / 隔离核 | **8775** / **23335** |
| 共享面（只读 attach，绝不重启） | **8770 / 23336 / 23333 / 4096** |
| 证据根 | `test_reports/r15_5e/**`（harness 副本已把 `r15_5d` 路径改为 `r15_5e`） |
| arm | `clean`（sessions 0 + 新 truth DB + `EUREKA_F02R9B_INSTRUMENT=0`） |
| 渲染层仪器 | `EUREKA_F02_INSTRUMENT=on`（marks 必需） |
| 模型 | `deepseek:deepseek-flash`（v47 纪律，禁止换） |
| 墙 | 单案 ≤120s / `--cases` 批 ≤215s / step ≤30s / stall ≤30s；无 retry 同号；唯一入口 = `test_reports/_harness/test_entry_adapter.py` |
| 清理 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；桥 `--stop`；核 `--stop`（仅实际占 23335 的记录 PID） |

## 3. 写面（唯一授权，逐文件）

### 3.1 module12（Q-2 逐文件清单 = `topology.md §4.1`，**清单外不可写**）

```
modules/模块12_集群树可视化/src/
  domain/clusterTree.ts, domain/forest.ts, domain/identity.ts,
  domain/state.ts, domain/turnArchive.ts,
  view/usageInstances.ts, view/usageView.ts,
  view/ClusterTreeNode.tsx, view/ClusterTreeCardModel.ts,
  view/ClusterTreePanel.tsx, view/intentGhosts.ts, view/NodeActionPanel.tsx
  src/__tests__/{clusterTree,usageInstances.r9,stableNodes.r10,f39CrossTurn,ghostHover.r9,intentGhosts.r9}.test.*
```

**🔴 写面缺口（必须显式处理，不得静默越界）**：F3 的候选热点 `src/view/LabelLayer.tsx`、`src/view/ClusterTreeCanvas.tsx`、`src/domain/labelSolver.ts`、`src/domain/clusterIsoGeometry.ts` **不在** Q-2 清单内。若 F3 必须改这些文件 ⇒ 返回闸门包（证据 + 选项），**不得直写**；若可在清单内（如 `ClusterTreePanel.tsx` / `ClusterTreeCardModel.ts`）达成等价降本，方可实施并登记。

### 3.2 构建产物

- `modules/模块12_集群树可视化/dist/**`：**允许重建**（本轮任务显式要求），须登记构建命令、时间、`dist/index.js` sha256、与 `src` 一致性。
- 不重新引入新依赖；不改 `package.json` 依赖面（除非人类批准）。

### 3.3 证据与锚点

- `test_reports/r15_5e/**`（本轮全部证据）。
- `.trae/specs/r15-stop-scope-identity/{tasks,checklist,note}.md`：**追加** R15.5e 区段（不改历史行）。
- `.trae/documents/YYYYMMDD_模块12_F3 label canvas 降本.md`（rules-6 变更档；先写文档再改代码）。
- **禁止**：`public/`、cherry 产品代码（F2 三文件已闭合，本轮不改）、主进程、产品默认开关值（nplus / facts-store / flushSync）、`current-note.md`、他支线证据目录。

## 4. 判据（红 / 绿）

```yaml
pre_fix_red:
  arm: clean（fresh provision，sessions=0）
  n_min: 6 valid
  assert: "D_DOM p50 > 100"        # 现状未达标；若 ≤100 则红不成立（F3 无必要）
  record: [D_DOM, D_total, D_commit, post_idle]   # 四值逐样本；缺失 = null + null_reason

post_fix_green:
  arm: clean（fresh provision，sessions=0，同输入同档）
  n_min: 3 valid（目标 ≥3/6 样本 D_DOM ≤100）
  assert_all:
    - "D_DOM p50 <= 100"
    - "D_commit p50 不劣化（<= max(red D_commit p50, red D_commit p95)）"
    - "post_idle 不劣化（clean 臂 F02R9B=0 ⇒ null + null_reason，不作绿证，不得伪造 0）"
    - "attr_term / attr_state 仍终态；completed/unknown 不得合并；过期值不得调小"
  器械自检_每案:
    - "DOM 锚点命中 > 0"
    - "注入 needle 核侧可检索"
    - "端口 owner ∈ 自起树"
    - "raw/stages 非空（或五分量齐）"
```

**四值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`。前置不满足 → `BLOCKED`；观测未发生 → `UNDECIDABLE`。**不得把 BLOCKED/UNDECIDABLE 写成产品红/绿**。
**资源门**：`avail < 6144MB` 或本进程 RSS > 1GB ⇒ 立即停手/降载，不得混算。

**停手条件（冻结）**：F3 后 `D_DOM p50` 仍 > 100 ⇒ 标 `NOT_GREEN` 停手汇报；不叠加 F1/F4；不启动 R16。

## 5. 回滚

- 改前备份：`test_reports/r15_5e/backup/<file>.bak` + sha256 留痕。
- dist：保留改前 `dist` 快照（sha256 + 备份目录）；回滚 = 备份覆盖。
- 禁止把 A/B 标志写进产品默认值。

## 6. 委派台账

| 节点 | 角色 | subagent_type | actual task_id | 交付 |
|---|---|---|---|---|
| M1 干净红测（A_clean） | 叶 | `general` | 待回填 | `r15_5e/arms/clean/**` + `red/` |
| D1 F3 静态成本定位 + 写面合规 | 叶 | `general` | 待回填 | `r15_5e/analysis/f3_cost.md` |
| I1 F3 实施 + 单元回归 | 叶 | `general` | 待回填 | 变更档 + 备份 + 测试日志 |
| G1 绿测（A_clean） | 叶 | `general` | 待回填 | `r15_5e/green/**` |
| V1 独立复核 | 独立观察 | `GN-004` | 待回填 | `r15_5e/review/gn004.md` |

> 拓扑复核：M1 ∥ D1（重装置 + 纯只读，互不争写面）；I1 依赖 D1 结论与写面判定；G1 依赖 I1（同一重栈串行）；V1 在 G1 后（避免与延迟敏感测量争 CPU）。不建下级中层：本轮无跨支线的组级共享契约。
