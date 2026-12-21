# VERIFY — RELATIONS_FIX 独立验证报告（relationships-fix-verifier）

> 角色：**独立验证叶**，不是修复作者。全程只读 / 复算：**未修改**产品代码、`ui/data/**`、三镜快照，**未修改** `RELATIONS_FIX/REPORT.md` 与修复叶的 `shots/`。
> 边界：**不宣称全局闭合，不代签人类验收**。本报告只回答「修复包自述是否与独立实测一致」。

- 验证时间：2026-11-20（UTC）
- 验证对象：`test_reports/f37/hsg/three_lens/RELATIONS_FIX/`
- 三镜包：`test_reports/f37/hsg/three_lens/`
- 输入指纹（sha256）：
  - `ui/data/real_snapshot.json`：`b7c6c8b59736135f1680bb1764a50aa21b7578b30828fe8a989cf0040275860e`
  - `ui/data/relations_demo.json`：`11661e74a3a52e7d7b3062c7a4bef5c85de50b0a511e17e1a0c42edf6eadd87b`
  - `ui/src/real_model.js`：`8995736ab5c71b32ec657df5c4930066eb07e930c55aab69aea500a8da8cab90`
  - `ui/src/constellation.js`：`a6d09204b523015845725e018e682edfce4ea89a612b0e1ce758739eea9dbb1b`
  - `RELATIONS_FIX/REPORT.md`：`dc127993e10ae120873257db36e688fc19c6844014b64454d6aed16092d43e39`

## 一、结论摘要

| 项 | 实测 | 判定 |
|---|---|---|
| 真实关系 | **3** 条，全部 `depends_on`，`resolved=true` | PASS |
| demo 关系 | **10** 条，全部 `demo:true`，未计入真实 | PASS |
| 合计（UI 统计口径） | **13**（`depends_on 6 / implements 1 / refines 3 / supports 3`） | PASS |
| 全局镜真实可见 | **3** | PASS |
| 归档镜真实可见 | **3** | PASS |
| 未闭合镜真实可见 | **0**（closed 端点不可见） | PASS |
| root | `sha256:d7c02b2576043edcb97bf2a3ec4a055896f752c55a4efec7be3e808766525928`（**未变**） | PASS |
| root_leaf_count | **135**（未变） | PASS |
| 三镜计数 | `135 / 116 / 19 / 30-18-1 / 86`（未回归） | PASS |
| 通道 A | **PASS**（独立 Python 复算 62 checks / 3 RED；独立 node 23 checks / 4 RED） | PASS |
| 通道 B | **PASS**（静态真实页面 22 checks / 3 RED） | PASS |
| 是否仍存在「真实关系 0」 | **否** | PASS |

## 二、独立复算（通道 A）

### A-1 Python 只读复算（不 import producer）

脚本：`RELATIONS_FIX/verify/verify_snapshot_independent.py`
方法：直接读 `real_snapshot.json` / `relations_demo.json`，按 `member.lens` 独立重算三镜计数、按 `LENS_VISIBLE` 独立重算三镜真实可见数、按页面语义独立映射 demo（`subject.id || id` → anchor 节点）、与修复前基线 `PRODUCER/counts.json` 对比 root/计数。

- 结果：**PASS**（62 checks，0 失败；3 条 counterfactual 全部按预期抛 `AssertionError`）
- 红先证：`RED-R1.drop_one_real_relation` / `RED-R2.demo_counted_as_real` / `RED-R3.unclosed_draws_closed`
- 覆盖：schema v3、135 members、`135/116/19/30-18-1/86`、root/root_leaf_count、3 条关系逐字三元组、generation=1、`unresolved=false`、无重复、端点存在且 `status=closed`、demo 10 且零拒绝、demo 未混入真实、三镜可见 `3/3/0`、总 13 与 byType、无 `active/current/fixed` 键、与修复前基线全字段一致。

### A-2 独立 node 模型测试（只读 import `real_model.js`）

脚本：`RELATIONS_FIX/verify/verify_model_independent.mjs`（经 `run_verify_node.py` 调 `node.exe`）
结果：**PASS**（23 checks，0 失败；4 条 RED 全部按预期抛出）

- 覆盖：`assertRealSnapshot`、`lensCounts`、`relationEdges`（3 条逐字 + generation + resolved + 无重复）、`relationSummary`、`memberRelations`、demo 文件 10 条且不泄漏进 real、模型调用不修改快照（只读性）。
- 红先证：`RED-R1.drop_one_real_relation` / `RED-R2.demo_counted_as_real` / `RED-R3.relations_lost_reports_zero` / `RED-R4.relationSummary_zero`

## 三、静态真实页面活测（通道 B）

脚本：`RELATIONS_FIX/verify/verify_live_static.py`
方法：短生命周期本地 HTTP 服务（**临时端口，0 绑定；本次观测为 8783，未使用 8779**），Playwright Chromium headless 加载真实 `constellation.html` + 真实 `ui/data/real_snapshot.json`；**未启动 dev / 桥 / 核**。

- 结果：**PASS**（22 checks，0 失败；3 条 RED 全部按预期抛出）
- 实测：
  - badge：`样例关系 10 · 真实 3 · 待正式录入`
  - `edgeLayer` 属性：`data-real-relation-count=3`、`data-demo-relation-count=10`
  - 真实线：3 条，`data-relation-real="true"` 且无 `data-relation-demo`；端点可见；三元组逐字匹配
  - demo 线：10 个唯一 `data-edge-index`，全部 `data-relation-demo="true"`；DOM 行数 11（`implements` 双线，见残余）
  - 统计行：`13 条对象关系（样例） · 样例 10 / 真实 3 / 待正式录入 · depends_on 6 · implements 1 · refines 3 · supports 3`；附注 `样例关系：真实 3 条，待正式录入`
  - 三镜：global 3 / unclosed 0 / archive 3；计数 `135/19/116/30/18/1/86` 全程不变
  - 坐标：global→unclosed→archive→global 往返后，135 个 claim 的 `transform` 逐字不变
  - 页面文本无 `active/current/fixed`；无 page error
- 截图（独立重拍，未覆盖修复叶 shots）：
  - `RELATIONS_FIX/verify/shots/global.png`（sha256 `1124fe1c…`）
  - `RELATIONS_FIX/verify/shots/unclosed.png`（sha256 `592f5a02…`）
  - `RELATIONS_FIX/verify/shots/archive.png`（sha256 `f737eff1…`）

## 四、F40 唯一入口证据

| 通道 | run_id | 证据目录 | 结论 |
|---|---|---|---|
| A-Python | `20261120T105230Z_20476` | `RELATIONS_FIX/verify/evidence/channel_a_recompute_20261120_105230/` | PASS（summary counts PASS=1，exit 0） |
| A-Node | `20261120T105238Z_27432` | `RELATIONS_FIX/verify/evidence/channel_a_node_20261120_105238/` | PASS（summary counts PASS=1，exit 0） |
| B-Live | `20261120T105244Z_42232` | `RELATIONS_FIX/verify/evidence/channel_b_live_20261120_105244/` | PASS（summary counts PASS=1，exit 0） |

- 三轮均使用 `--case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --mdlt-gate off`；单案实际墙 `0.5s / 0.6s / 3.2s`，无超时、无 stall。
- `case_result.json` 语义判决均为 PASS；失败列表为空。
- 适配器只执行墙/资源/证据结构，判据由本验证脚本自身断言与红先证承担。

## 五、`RELATIONS_FIX/REPORT.md` 自述核对（含夸大排查）

| 自述 | 核对 | 结论 |
|---|---|---|
| root 未变、root_leaf_count 135 | 与修复前 `PRODUCER/counts.json` 对比一致 | **属实** |
| 135/116/19/30-18-1/86 未回归 | 独立 lens 重算 + 基线对比一致 | **属实** |
| 3 条 s3a `depends_on` 逐字正确（source/target/type/gen/resolved） | 快照、node 模型、DOM 三处一致 | **属实** |
| 无 duplicates / ghost | 3 条唯一三元组；端点均在 135 内且 `closed` | **属实** |
| demo 恒 10、`demo:true`、不冒充真实 | 文件 10/10；真实边仅 3；DOM real/demo 属性分离 | **属实** |
| badge / 统计行文案 | 与 DOM 实测逐字一致 | **属实** |
| 全局 3 / 未闭合 0 / 归档 3 | DOM 三镜实测一致 | **属实** |
| 三镜计数、坐标不变 | B18/B19 实测一致 | **属实** |
| 7 套件 / 91 node 用例 / 15 反事实 | `node_suites.json`：56+16+13+6=91；RED 6+4+5=15；F40 PASS | **属实** |
| producer selfcheck PASS / red 9/9 | `evidence/channel_a_producer` stdout：`red_first cases=9 passed=9 green=True`，F40 PASS | **属实** |
| producer 回归 12/12 | `evidence/channel_a_producer_suite` stdout：`passed=12 total=12`，F40 PASS | **属实** |
| live 16/16 checks + 3/3 RED | `live_result.json`：checks=16、redfirst=3，全 ok；F40 PASS | **属实** |
| 首轮 300s 被 `BLOCKED(approval_required)`、未产生产品结论 | `evidence/channel_a_node/result.json`：status=BLOCKED、wall_actual=0、无 case_result | **属实** |
| 无 active/current/fixed 新语义 | 无禁用字段名；UI 文本干净；快照内 1 处既有散文含 `current-note.md` | **属实（有既有散文残余，非修复引入）** |

**未发现夸大**：报告中的可量化自述（数量、文案、三镜可见性、证据路径、BLOCKED 说明）均与独立实测一致；报告也明确声明「未做独立复核 / 未全局闭合 / 未人类签收」，该自述同样属实。

## 六、残余与观察项

1. **既有散文残留**：`snapshot.members[37].asserted_status` 的既有文本含字面 `current-note.md`（引用文件名），非 `active/current/fixed` 字段名、非新语义；UI 正文不含这些词。不构成修复缺陷。
2. **demo DOM 行数 11 vs 关系数 10**：`implements` 关系按既有样式绘制为对称双线（同一 `data-edge-index`），关系数仍为 10；报告写「demo 10 条」正确，非夸大。
3. **截图字节相同**：独立重拍的三张图与修复叶截图字节一致（静态页面确定性渲染）。修复叶 `shots/` 未被覆盖；验证者使用 `verify/shots/`。
4. **通道 B 范围**：静态 UI + headless Chromium，未启动 dev/桥/核、未连 8779；不等同于完整 dev 栈 E2E，也不含人类观感签收。
5. **node 覆盖边界**：`objectRelationStats` 未导出，通道 A node 只覆盖 `real_model.js`；UI 统计/可见性由通道 B DOM 与独立 Python 重实现共同覆盖。
6. **快照重新生成**：`generated_at` 由修复前 `10:04:13Z` 变为 `10:40:07Z`，但所有对比计数与 root 完全一致。

## 七、判定与非声明

- 通道 A：**PASS**；通道 B：**PASS**。
- 修复目标达成：真实关系从 0 恢复为 **3**；demo 仍 **10** 且不冒充真实；三镜可见 **3 / 3 / 0**；root 与三镜计数**未回归**。
- **不再存在「真实关系 0」**。
- 本验证**不宣称全局闭合**、**不代签人类验收**；最终签收仍归人类。
