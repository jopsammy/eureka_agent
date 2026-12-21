# F34-R13 Brief（N++ 工程落地 + 极限优化 + R13 实测）

> 四锚+note 已读（2026-11-13）。人类裁 **N++（DOM/SVG 增量）**；依据 `test_reports/f34/r12_equiv3/decision/DECISION_NPLUSPLUS_R13.md`。
> **不得修改 `test_reports/f34/r12_equiv3/**` 冻结区**；R13 证据只写 `test_reports/f34/r13/**` + `decision/R13.json`。

## 0. 组级契约（冻结）

- **A/B 开关**：所有 N++ 改动默认 **OFF**（`__eureka_r13_nplus=false`），OFF 必须逐字回退旧行为；R13 正式测量跑 **ON** 臂，OFF 臂仅作同实例对照。
- **公共 API（已落盘，签名冻结）**：`modules/模块12_集群树可视化/src/domain/structureState.ts`
  - `structuralKeyOf(vm)`：只含 root/order/parent/children/depth（布局键）
  - `stateKeyOf(vm)`：只含 state/terminated/displayName（状态键）
  - `reuseEqualClusterNodes(prev,next)`：等值节点对象复用；全等返回 prev
  - `descendantCountsOf(vm)`：一次 O(N) 预计算后代数
- **口径（R13 七项）**：见决策 §4.2；`A_main = t_frame_emit − t_decide` 必测；`D_commit = t_commit − t_store_post`；`D_DOM = t_ui − t_commit`。
- **路径**：iso ≤160 与 fallback-large >160 必须分别记录；不得混算。
- **禁止**：worker/OffscreenCanvas/canvas 主路径；synthetic 数字冒充 live；`A_main_renderer` 冒充 A_main；改 public/ / 核 / 桥 / F701 freeze。

## 1. 写面（逐文件，防冲突）

| 叶 | 文件 |
|---|---|
| A 域/测试 | `src/domain/clusterTree.ts`、`src/__tests__/r13StructureState.test.ts`（新）、`src/__tests__/r13DomainParity.test.ts`（新） |
| B 画布/ISO | `src/view/ClusterTreeCanvas.tsx`、`src/view/ClusterTreeIso.tsx`、`src/view/CubeNode.tsx`、`src/view/ClusterTreeCardModel.ts` |
| C 标签 | `src/view/LabelLayer.tsx`、`src/domain/labelSolver.ts` |
| D 宿主/面板 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`、`modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx` |
| E 装置 | `test_reports/f34/r13/harness/**`、`test_reports/f34/r13/**` |

## 2. 目标分解（决策 §3）

1. 结构/状态分离（A）：布局 memo 按 `structuralKey`；状态-only 不重算（B/D 落实）。
2. 稳定对象/回调/memo（A/B/D）：节点复用；`IsoNode` memo 生效（comparator 按状态字+几何）；`points` state-only 引用稳定；回调 ref。
3. per-node bail（B/C）：未变化节点不 re-render/commit（memo 等价实现，禁止跨 step 合并）。
4. descendants 预计算（A/B）；labels 增量（C）；rails 按 edge 缓存（B）；保留 parity。
5. camera/fit：state-only 不 fit；setCamera 前比较；避免 layout-effect setState 级联（B）。
6. batch/对象池/复活；保留 `data-*`（B/D）。
7. n>160 fallback 不破坏；R13 记录实际路径（B/E）。
8. 禁止项见 §0。

## 3. R13 判据

- `A_main` 必测（缺 = R13 无效）；七项齐全；`single n≥21`；iso 与 fallback 各 ≥1 组；`D_total single p50 <300ms`；未达 `NOT_MET`。
- F40 唯一入口；单案 ≤120s、每片 ≤300s、单步 ≤30s、stall 30s；avail≥6144（可 trim，不降阈值）；本实例 RSS<1GB（测试进程）。
- 产出：`r13/R13_SUMMARY.json`、`r13/F02_TERMINATION_REPORT_ROUND13.html`、`decision/R13.json`、运行 `make_r1_r13_chart.py`；GN-004 独立审查。
