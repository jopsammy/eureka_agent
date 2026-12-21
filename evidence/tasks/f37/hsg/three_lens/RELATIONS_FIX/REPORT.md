# RELATIONS_FIX — 三镜后真实关系回归修复（叶交付包）

> 角色：关系回归修复叶。**不重开设计**，只修复已证实回归：`ui/data/real_snapshot.json` 为 `hsg-real-snapshot/v3` 却无 `relations` 块，页面显示「真实关系 0」，H14 `s3a-power-control` 的 3 条 `depends_on` 丢失。
> 本报告为**修复包**，不宣称全局闭合、不代签人类验收；独立复核由主线程另行指派。

- 生成时间：2026-11-20（UTC）
- 快照：`modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json`
- 快照 schema：`hsg-real-snapshot/v3`
- root：`sha256:d7c02b2576043edcb97bf2a3ec4a055896f752c55a4efec7be3e808766525928`（**未变**）
- root_leaf_count：135（**未变**）

## 一、根因

1. `ui/real_snapshot.py` 的 v3 投影不输出 `relations`；H14 v2 header 中的 `relations` 虽被 `extract_declared` 捕获，但 `_member` 未投影、顶层无块。
2. `ui/src/constellation.js` 的 `objectRelationStats` 对 v3 **直接返回 empty**（`if (isV3Snapshot(snapshot)) return emptyRelationStats();`），页面因此恒为「真实关系 0」。

两处均已修：producer 新增 v3 顶层 `relations`（沿用 CONTRACT §三 允许的 `anchor-relation/v2`，add-only），UI 改为从该块统计/画线。

## 二、3 条真实关系（逐字）

| source | target | type | source_gen | target_gen | unresolved |
|---|---|---|---|---:|---|
| `h14.task.s3a-power-control` | `h14.task.s1-activation` | `depends_on` | 1 | 1 | false |
| `h14.task.s3a-power-control` | `h14.task.s2-b-delegation` | `depends_on` | 1 | 1 | false |
| `h14.task.s3a-power-control` | `h14.task.s2-continuity` | `depends_on` | 1 | 1 | false |

- 三个 target 均在 135 全局镜内且 `status=closed`（闭合环），全部 resolved（3/3）。
- 若 target 不在 135 内，producer 会标 `unresolved=true`，不伪造。

## 三、实际改动

| 文件 | 改动 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py` | 新增 `build_relations()`；v3 顶层输出 `relations`（`anchor-relation/v2`，items[].relations[] 含 `source/target/type/source_generation/target_generation/unresolved`）；新增 relation 校验与红先证 R8/R9；全批硬校验 3 条 s3a 关系且 resolved。 |
| `ui/data/real_snapshot.json` | 重新生成（含 `relations`；135/116/19/30/18/1/86 与 root 不变）。 |
| `ui/src/real_model.js` | 新增 `relationEdges(snapshot)`：读取 relation 块，解析 target，缺失即 `unresolved`（不静默丢弃）。 |
| `ui/src/constellation.js` | v3 `objectRelationStats` 不再直接 empty，改为统计真实关系；`anchorNodeSet` 支持 v3 members（demo 仍单独统计）；新增 `drawRealEdges()`（真实关系线，`data-relation-real="true"`，仅两端在当前镜可见时画）；`applyLens` 重画；badge/stats 显示真实 3。 |
| `ui/constellation.html` | 新增 `.real-edge` 样式（不改三镜几何/计数）。 |
| `ui/tests/relations.v3.test.mjs` | 新增：真实 3、demo 10、demo 不冒充真实、generations/unresolved、三镜计数与 root 不回归、无 active/current/fixed 字段。 |
| `ui/tests/relations.v3.redfirst.mjs` | 新增 5 条反事实（真实关系丢失、demo 计入真实、关系块被读成 none、summary 归零、v3 early-return 复活）。 |
| `ui/tests/real_model.v2.test.mjs` | 原「真实快照 0 关系」断言改为 v3 真实快照 3 条（与修复后的契约一致）。 |
| `RELATIONS_FIX/run_relations_node_tests.py` | 通道 A 的 Python 入口（经 F40 适配器跑 node 套件）。 |
| `RELATIONS_FIX/probe_relations_live.py` | 通道 B 活测（临时本地端口 + Playwright headless，真实页面）。 |

**未改**：三镜计数/root/archive band、active/current/fixed 语义、H14/legacy/F701 源文档、`public/**`、`current-note.md`、f37 spec/tasks、其他产品模块。

## 四、UI 统计与三镜行为

- Badge：`样例关系 10 · 真实 3 · 待正式录入`（真实与样例分开，不冒充）。
- 统计面板关系行：`13 条对象关系（样例） · 样例 10 / 真实 3 / 待正式录入 · depends_on 6 · implements 1 · refines 3 · supports 3`；附注 `样例关系：真实 3 条，待正式录入`。
- 真实关系线（DOM 实测）：
  - 全局镜：3 条（端点可见）；
  - 未闭合镜：0 条（closed 端点不显示，不画）；
  - 归档镜：3 条（closed 环 + 归档带均可见）。
- demo 10 条仍带 `demo:true`/`data-relation-demo="true"` 单独显示。
- 三镜计数全程不变：`135 / 116 / 19 / 30-18-1 / 86`。

## 五、测试与 F40 证据

所有正式执行均经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s、整轮 ≤120s。

| 通道 | 内容 | 结论 | 证据 |
|---|---|---|---|
| A（node） | 7 个套件：real_model 56 / real_model.v2 16 / three_lens 13 / relations.v3 6；红先证 6+4+5 | **PASS**（91 个 node 用例 + 15 条反事实） | `node_suites.json`、`evidence/channel_a_node_120/**`、`channel_a_node_summary.json` |
| A（producer） | `real_snapshot.py --selfcheck`（build + validate + 红先证） | **PASS**（red 9/9，green 通过） | `evidence/channel_a_producer/**`、`channel_a_producer_summary.json` |
| A（producer 回归） | 既有 `PRODUCER/test_producer_v3.py` 全 12 例 | **PASS**（12/12） | `evidence/channel_a_producer_suite/**`、`channel_a_producer_suite_summary.json` |
| B（live） | 真实 v3 页面 DOM：badge、stats、全局/未闭合/归档真实线、demo 分离、计数 | **PASS**（16/16 checks + 3/3 RED） | `live_result.json`、`shots/{global,unclosed,archive}.png`、`evidence/channel_b_live2/**`、`channel_b_live_summary.json` |

- 截图：`shots/global.png`（真实 3 可见）、`shots/unclosed.png`（无真实边）、`shots/archive.png`（真实 3 可见）。
- 说明：首次以 `--whole-timeout-s 300` 调用被适配器审批门判 `BLOCKED(approval_required)`（未 spawn、未产生产品结论）；随后按 ≤120s 重跑为 PASS。该次 BLOCKED 记录保留于 `evidence/channel_a_node/`，不是产品红/绿。

**复算命令（示意）**

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/three_lens/RELATIONS_FIX/run_relations_node_tests.py \
  --evidence-dir <new-run-dir> --json-out <summary> \
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --mdlt-gate off
```

```text
python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py --selfcheck
```

## 六、未闭合项 / 交接

- **未做独立复核**：本叶不自称独立 PASS；如需，由主线程另派 verifier（本包只提供可复算输入）。
- **未做全局闭合 / 人类签收**。
- 观察项：统计面板 `byType` 沿用既有「真实+样例合并」口径（`depends_on 6`），但同一行已明确 `真实 3 / 样例 10`；若后续要求 `byType` 仅真实，需另行调整（本次未改既有合并语义）。
- 归档截图中真实线位于闭合环内，归档带仅显示 archived 标记（符合「归档带不是第四环」）。

## 七、接续入口

- 快照复算：`python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`
- 页面活测：`python test_reports/f37/hsg/three_lens/RELATIONS_FIX/probe_relations_live.py`
- 节点套件：`python test_reports/f37/hsg/three_lens/RELATIONS_FIX/run_relations_node_tests.py`
