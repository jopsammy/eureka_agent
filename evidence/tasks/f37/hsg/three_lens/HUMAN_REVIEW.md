# 三镜人类复核包（HUMAN_REVIEW）

> 组级包：`f37/hsg/three_lens` ｜ 组级 owner：`three-lens-middle` ｜ 本文由 T4（scribe 报告整合叶）生成，2026-11-20 由文档整合叶增补「关系回归修复」段
> 输入：`CONTRACT.md`、`PRODUCER/REPORT.md` + `counts.json` + `root.json`、`UI/REPORT.md`、`VERIFY/REPORT.md` + `channel_a.json` + `channel_b.json`、`RELATIONS_FIX/REPORT.md` + `RELATIONS_FIX/VERIFY.md`（均已逐份读原文）
> 强制召回：本节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch，role=leaf）；未拉起子节点。

---

## 一、一句话结论

**机器可复核结论：三镜语义与计数成立**——`global 135 / unclosed 19 / archive 116`、三环 `30 / 18 / 1`、归档带 `86`、root 覆盖 135，由 T3 独立复算（自实现 header 解析 + RFC6962）与 T1/T2 交叉一致，通道 A `PASS 38/38`、通道 B `PASS 35/35`。
**关系回归已修复**：H14 `s3a-power-control` 的 3 条真实 `depends_on` 已恢复（真实 3 / demo 10 / 合计 13；三镜可见 全局 3 / 归档 3 / 未闭合 0），root `d7c02b25…25928` 与三镜计数 `135/116/19/30-18-1/86` 未变；独立复核叶 `ses_e0770b530fferaJ04swHsd84Hh` 判通道 A `PASS`、通道 B `PASS`，并明确「不再存在『真实关系 0』」。
**本结论非人类签收，非全局闭合**；人类观感、价值裁决与最终签收尚未进行。

---

## 二、人类 5 秒三问（照实列出，不替人类回答）

| # | 问题 | 本包能提供的对应材料 |
|---|---|---|
| 1 | **这是什么？** | HSG 锚点「三镜」视图：同一画布上三种范围（全局 135 / 未闭合 19 / 归档 116），中心标「本批」。语义见 §三，页面见 §六。 |
| 2 | **有没有问题？** | 机器侧：通道 A/B 均 PASS、无 BLOCKED / UNDECIDABLE（§七）；关系回归已修复并独立复核 PASS（真实 3 / demo 10 / 三镜可见 3·3·0，§四、§五）。未经人类判定的开放项集中在 `OPEN_ITEMS.md`（死代码旧词、`public/schema` 枚举、serve 动态路径未纳入通道 B、F701 分类等）。 |
| 3 | **先看哪？** | 先看三张截图（`UI/shots/global.png`、`unclosed.png`、`archive.png`；关系修复后的独立重拍见 `RELATIONS_FIX/verify/shots/`）判观感；再看 §九 的 D 项状态（D-1/D-2/D-4 已定，D-3 仍 defer）。 |

> 以上三问的答案**由人类给出**；本包只把材料摆到位。

---

## 三、冻结语义速览（来自 [CONTRACT.md](CONTRACT.md) §一，未改）

- **三环半径**：`closed r=104 / open r=166 / unknown r=232`；中心文案「本批」。
- **三镜 = 同一画布的三种范围（lens）**，不是三张图：`global 135 / unclosed 19 / archive 116`。
- **archive 带不是第四环**：外圈带 `86`（节点半径约 262，带标签约 288，均 > 232），不进三环计数，不画第四圆轨。
- **`active` 永久删除**：新快照 / 发布链不出现 active 镜、active 过滤、active 计数、active label；不得换名（`current` / `fixed` 同样删除）。
- **唯一机械状态 = `status`**；`asserted_status` 只作散文原样展示，**不参与分类 / 环位置 / 计数**。
- **机械映射**：`closed→闭合环`；`declared|reopened→未闭合环`；`unverified→不可判定环`；`archived→归档带`。
- **archive = closed + archived**：H14 `closed 30` + legacy `archived 86` = `116`。
- **未闭合 = H14 14（13 declared + 1 unverified）+ F701 5（declared）= 19**。
- **root = 全局 135 的一个 root**；三镜不各自生成 root。
- **relations 块（修复后新增，add-only）**：v3 顶层 `relations`（`anchor-relation/v2`，CONTRACT §三 允许「可选、无则省略」）承载真实关系；UI 从该块统计与画线，demo 关系（`demo:true`）单独统计、不冒充真实。

---

## 四、逐项计数表（机器证据）

来源：**T3 独立复算**（[VERIFY/REPORT.md](VERIFY/REPORT.md) §二 + [channel_a.json](VERIFY/channel_a.json)）为主，**T1 [counts.json](PRODUCER/counts.json) / [root.json](PRODUCER/root.json)** 与 **T2 [UI/REPORT.md](UI/REPORT.md)** 交叉比对。

| 指标 | 冻结值 | T3 独立实测 | 交叉来源 | 状态 |
|---|---:|---:|---|---|
| global documents / claims | 135 / 135 | **135 / 135** | T1 counts、T2 DOM 135 节点 | 成立 |
| unclosed lens | 19 | **19** | T1、T2 `{open:18, unknown:1}` | 成立 |
| archive lens | 116 | **116** | T1、T2 `{closed:30, archived:86}` | 成立 |
| rings closed / open / unknown | 30 / 18 / 1 | **30 / 18 / 1** | T1、T2 `data-ring-*` | 成立 |
| archive band | 86 | **86** | T1、T2 `data-lane=archive-band` 86 | 成立 |
| corpus f701 / legacy / h14 | 5 / 86 / 44 | **5 / 86 / 44** | T1 单跑核对 | 成立 |
| by_status closed / declared / archived / unverified | 30 / 18 / 86 / 1 | **30 / 18 / 86 / 1** | T1 counts | 成立 |
| root | — | `sha256:d7c02b25…25928` | T1 root.json 逐字一致；T3 自算 = 核心第二源 | 成立 |
| root_leaf_count | 135 | **135** | T1 / T3 双算 | 成立 |
| 真实关系（relations） | 3（全 `depends_on`） | **3 / resolved 3 / unresolved 0** | 修复包 `RELATIONS_FIX/VERIFY.json`；独立复核 `RELATIONS_FIX/verify/channel_a_recompute.json` + `RELATIONS_FIX/VERIFY.md` §一 | 成立 |
| demo 关系 | 10 | **10（全部 `demo:true`，不计入真实）** | 同上 | 成立 |
| 关系合计（UI 口径） | 13 | **13**（`depends_on 6 / implements 1 / refines 3 / supports 3`） | 同上 + 通道 B DOM 实测 | 成立 |
| 真实关系三镜可见 | 全局 3 / 归档 3 / 未闭合 0 | **3 / 3 / 0** | `RELATIONS_FIX/verify/channel_b_live.json` + `RELATIONS_FIX/verify/shots/*.png` | 成立 |
| 关系修复后 root 与计数 | 不变 | **root 未变；`135/116/19/30-18-1/86` 未回归** | 独立复核与修复前基线 `PRODUCER/counts.json` 对比 | 成立 |

> legacy `archived` 86 条全部 `status=archived`、`lens=archived`，**不进三环**（T3 独立核）。

---

## 五、实际改动（只列各叶报告中的真实改动，不夸大）

**T1 producer（[REPORT.md](PRODUCER/REPORT.md) §一）**
- `modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`：改写为 v3/135（默认三语料、lens 只由 status 推导、root 覆盖 135、provenance 七字段）。
- `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json`：重新生成（`hsg-real-snapshot/v3`，135 members）。
- 新增：`PRODUCER/fixture_v2_44.json`（改前 v2/44 回归 fixture）、`PRODUCER/test_producer_v3.py`、`PRODUCER/counts.json`、`PRODUCER/root.json`。

**T2 UI（[REPORT.md](UI/REPORT.md) §一）**
- UI 三文件：`ui/src/real_model.js`（新增 v3 lens API）、`ui/src/constellation.js`（同画布三镜、归档带非环、坐标不重排）、`ui/constellation.html`（`filterbar`→`lensbar`）。
- `ui/serve.py`：`ALLOWED_SNAPSHOT_SCHEMAS` 加 v3；`/api/summary` v3 分支输出 `claims/global/unclosed/archive/rings/archive_band`，不输出 `active/settled/conflict`。
- `ui/README.md`：重写为 v3 / 135 / 三镜 / 4 views。
- tests：`ui/tests/real_model.test.mjs`（v3 lens 化，保留 `stateGroup` 兼容测试）、`ui/tests/three_lens.test.mjs`（新增 13 项）、`ui/tests/three_lens.redfirst.mjs`（6 对 RED/GREEN）。
- 探针/包装：`UI/probe_three_lens.py`、`UI/run_node_tests.py`、`UI/test_serve_summary.py`、`UI/make_fixture_v3.py`。

**T3 verifier**：仅新增 `VERIFY/**`（独立脚本、证据、截图），**未改任何产品代码 / 快照 / CONTRACT / T1/T2 报告**。

**关系回归修复叶（[RELATIONS_FIX/REPORT.md](RELATIONS_FIX/REPORT.md) §三）**
- `modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`：新增 `build_relations()`，v3 顶层输出 `relations`（`anchor-relation/v2`，含 `source/target/type/source_generation/target_generation/unresolved`），并加关系校验与红先证 R8/R9。
- `ui/data/real_snapshot.json`：重新生成（含 `relations`；`135/116/19/30/18/1/86` 与 root 不变）。
- `ui/src/real_model.js`：新增 `relationEdges(snapshot)`（target 缺失即 `unresolved`，不静默丢弃）。
- `ui/src/constellation.js`：v3 `objectRelationStats` 不再直接返回 empty，改为统计真实关系；新增 `drawRealEdges()`（`data-relation-real="true"`，两端在当前镜可见才画）；badge/stats 显示真实 3；demo 仍单独标记。
- `ui/constellation.html`：新增 `.real-edge` 样式（不改三镜几何/计数）。
- tests：`ui/tests/relations.v3.test.mjs`（新增）、`ui/tests/relations.v3.redfirst.mjs`（5 条反事实）、`ui/tests/real_model.v2.test.mjs`（原「真实 0 关系」断言改为 v3 真实 3）。
- 包装：`RELATIONS_FIX/run_relations_node_tests.py`、`RELATIONS_FIX/probe_relations_live.py`。
- **未改**：三镜计数/root/archive band、`active/current/fixed` 语义、H14/legacy/F701 源文档、`public/**`、`current-note.md`、f37 spec/tasks。

**关系修复独立复核叶**：仅新增 `RELATIONS_FIX/verify/**`（独立复算脚本、证据、截图），**未改**产品代码 / `ui/data/**` / 修复包 `REPORT.md` / 修复叶 `shots/`。

---

## 六、怎么打开（供人类观感）

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py
# 然后访问
http://127.0.0.1:8779/
```

- 页面：`ui/constellation.html`；默认数据 = v3 / 135。
- **三镜切换**：全局 135 / 未闭合 19 / 归档 116（同一画布，只改显隐与强调，坐标不变）。
- **4 个视图**：全局 / 状态锚点 / 工艺锚点 / 其他锚点；视图计数按当前镜统计。
- 截图索引：
  - T2：[UI/shots/global.png](UI/shots/global.png)、[UI/shots/unclosed.png](UI/shots/unclosed.png)、[UI/shots/archive.png](UI/shots/archive.png)（1440×900，真实快照）
  - T3：[VERIFY/shots/global.png](VERIFY/shots/global.png)、[VERIFY/shots/unclosed.png](VERIFY/shots/unclosed.png)、[VERIFY/shots/archive.png](VERIFY/shots/archive.png)（1280×800，独立探针）
  - 关系修复后（独立重拍，含真实关系线）：[RELATIONS_FIX/verify/shots/global.png](RELATIONS_FIX/verify/shots/global.png)（真实 3 可见）、[unclosed.png](RELATIONS_FIX/verify/shots/unclosed.png)（无真实边）、[archive.png](RELATIONS_FIX/verify/shots/archive.png)（真实 3 可见）
- 归档带位置：节点半径约 262、带标签约 288（均 > 232），页面呈现为外圈带而非第四圆轨。
- 关系呈现：badge `样例关系 10 · 真实 3 · 待正式录入`；真实线 `data-relation-real="true"`，demo 线 `data-relation-demo="true"`（不互相冒充）。

---

## 七、通道 A / 通道 B 结论

| 通道 | 判定 | 证据 | 说明 |
|---|---|---|---|
| A（过饱和机械化，独立） | **PASS** | [channel_a.json](VERIFY/channel_a.json)：**38/38** checks；[evidence 摘要](VERIFY/evidence/run_channel_a_20261120_181624/summary.json) | T3 自实现 header 解析 + RFC6962 root，不 import producer；`core.merkle` 仅作第二源 |
| B（MDLT 静态 UI DOM，独立） | **PASS** | [channel_b.json](VERIFY/channel_b.json)：**35/35** checks；[evidence 摘要](VERIFY/evidence/run_channel_b_20261120_181631/summary.json) | 真实 `ui/data/real_snapshot.json`；三镜 / 半径 / 归档带 / 坐标 / 4 views；器械自检（reload `timeOrigin` 变化、DOM 锚点 138、server `finally` 关闭） |
| A（关系修复，修复包） | **PASS** | `RELATIONS_FIX/node_suites.json`（91 node 用例 + 15 反事实）、`RELATIONS_FIX/evidence/channel_a_node_120/**`、`RELATIONS_FIX/evidence/channel_a_producer/**`（selfcheck red 9/9）、`RELATIONS_FIX/evidence/channel_a_producer_suite/**`（12/12） | 7 套件（real_model 56 / real_model.v2 16 / three_lens 13 / relations.v3 6） |
| B（关系修复，修复包） | **PASS** | `RELATIONS_FIX/live_result.json`（16/16 checks + 3/3 RED）、`RELATIONS_FIX/evidence/channel_b_live2/**`、`RELATIONS_FIX/shots/*.png` | 真实 v3 页面 DOM：badge、stats、三镜真实线、demo 分离、计数 |
| A（关系修复，**独立复核**） | **PASS** | `RELATIONS_FIX/verify/channel_a_recompute.json`（62 checks / 3 RED）、`RELATIONS_FIX/verify/channel_a_node.json`（23 checks / 4 RED）、`RELATIONS_FIX/verify/evidence/channel_a_recompute_20261120_105230/**`、`RELATIONS_FIX/verify/evidence/channel_a_node_20261120_105238/**` | 独立 Python 复算（不 import producer）+ 独立 node 模型测试（只读 import `real_model.js`） |
| B（关系修复，**独立复核**） | **PASS** | `RELATIONS_FIX/verify/channel_b_live.json`（22 checks / 3 RED）、`RELATIONS_FIX/verify/evidence/channel_b_live_20261120_105244/`、`RELATIONS_FIX/verify/shots/*.png` | 静态真实页面 headless Chromium；临时端口（观测 8783，未用 8779）；未启动 dev / 桥 / 核 |

- 两通道均经 F40 唯一入口执行；`BLOCKED = 0`、`UNDECIDABLE = 0`。
- **边界**：通道 B 为**静态 UI DOM** + **短生命周期本地静态 server**（随机端口，`finally` 关闭）；**不启动 dev / 桥 / 核**，不连 8779 长期实例。
- **关系修复的独立复核结论**：[RELATIONS_FIX/VERIFY.md](RELATIONS_FIX/VERIFY.md) §一 / §七 —— 真实 3 / demo 10 / 合计 13、三镜可见 `3/3/0`、root 与计数未回归、**不再存在「真实关系 0」**；复核同时确认修复包自述无夸大（§五）。
- 复核残余（如实登记）：一条既有 `asserted_status` 散文含 `current-note.md`（非字段名、非修复引入）；demo 10 条因 `implements` 双线渲染 11 个 `<line>`（关系数仍 10）。

---

## 八、未做什么 / 不宣称什么

- **无人类观感签收**：5 秒三问与最终签收未做（§二只列问题）。
- **无全局闭合**：本包是组级包；f37 任务级闭合与全局状态同步不在本包。
- **无 f37 四锚更新**：`spec / topology / tasks / checklist` 未改（本包禁写）。
- **无 `current-note.md` 更新**：G2 全局锚点同步归主线程（本包禁写）。
- **无 `public/**` 契约变更**：`public/schema` 的 `active` 枚举清理仅登记 s0601 候选（见 `OPEN_ITEMS.md` OI-2）。
- **无死代码清理（D-3 = defer）**：历史死代码仍含旧 `active` 词（见 `OPEN_ITEMS.md` OI-1），**本次未删、未改**，保留为后续清理项，不阻断本次机器/观感签收；不得视为 active 语义复活。
- **无关系设计改向**：关系修复只补 v3 `relations` 投影与 UI 统计（CONTRACT §三 允许的 add-only 块），**未重开三镜设计**、未改三镜计数 / root / 归档带 / `active` 删除决定。
- **无 serve 动态面独立活测**：`serve.py` v3 `/api/summary` 仅由 T2 测试证明，未纳入 T3 通道 B 动态路径（OI-3）。
- **不宣称**：机器断言不替代人类观感与价值裁决。

---

## 九、人类待裁决点（选择题；D-1/D-2/D-4 已定，D-3 = defer）

> 现状：D-1 / D-2 / D-4 已按冻结决定处理；D-3 保留为后续清理（defer），**未修**。以下选项保留为原始提呈记录，人类如需改判可指认对应选项。

### D-1 archive 带作为外圈带（非第四环）——**已按决定 A 处理（接受）**
- 现状：接受 archive 带为外圈带（半径 > 232，不画第四圆轨、不进三环计数）；T2/T3 与关系修复均按此实现，独立复核 `35/35` 与通道 B 实测「`circle[data-ring]` 仅 3 条且 `r≤232`」。无需再裁决。
- 选项 A：**接受** archive 带为外圈带（半径 > 232，不画第四圆轨、不进三环计数）。
- 选项 B：不接受，要求改为其他呈现（请指出期望形态）。
- 选项 C：暂停，稍后决定。

### D-2 `asserted_status` 原文含 `current-note.md` 文件名——**已按决定 A 处理（接受原样保留）**
- 现状：接受散文原样保留，不改源 claim 数据；A7 只拦字段名。独立复核 §六-1 确认该文本为既有散文（`members[37].asserted_status`），非修复引入、非字段名。
- 选项 A：**接受原样保留**（不改源 claim 数据）。
- 选项 B：要求清洗该散文文本（需人类裁定「散文保真 vs 词表洁净」，并指定改写口径）。
- 选项 C：暂停，稍后决定。

### D-3 是否现在清理旧死代码——**defer（后续清理项，本次未修）**
- 现状：**不在本次清场范围**；死代码仍在（见 `OPEN_ITEMS.md` OI-1），保留为后续清理任务，不阻断本次机器/观感签收；不构成 active 语义复活。
- 范围：`ui/src/{state,scene,dom}.js`（实际含旧 `active`）、`ui/dist/**`、`ui/react/**`、`ui/h14_snapshot.py`、`ui/live_snapshot.py`（非发布链，未被加载）。
- 选项 A：现在清理（另立清理任务，按写面与测试纪律执行）。
- 选项 B：**暂不清理，仅登记（当前状态）**。
- 选项 C：只清理其中一部分（请指定文件）。

### D-4 F701 5 篇全部落在「其他锚点」view——**已按决定 A 处理（接受）**
- 现状：接受机械映射结果（`family=other`，`evidence`×4 / `custom`×1），不新增 family 规则。无需再裁决。
- 选项 A：**接受**全部归「其他锚点」（机械映射即可）。
- 选项 B：要求单独分类（需人类/后续任务给出 family 规则）。
- 选项 C：暂停，稍后决定。

---

## 十、task_id 台账（逐字，不得改写）

| 节点 | 角色 | task_id（逐字） |
|---|---|---|
| T1 producer | 叶 | `ses_e07b799c6ffeAmpFU4poQNXQyv` |
| T2 UI | 叶 | `ses_e07b76c4fffe8hFfmf9t5hFbad` |
| T3 verifier | 独立叶 | `ses_e0791894dffeUfdN3a3mE9b9dU` |
| T4 scribe | 报告整合叶 | `ses_e07882845ffem3ag3NpXyqFEPm` |
| 关系修复叶（RELATIONS_FIX） | 修复叶 | `ses_e0782beafffeqKL8CnSiG4q3Xz` |
| 关系修复独立复核叶 | 独立验证叶 | `ses_e0770b530fferaJ04swHsd84Hh` |
| 文档整合叶（本次增补） | 文档整合叶 | `当前不可判定`（本次调用未见 task 工具返回的 `task_id`；由主线程按拉起链回填） |

> 说明：`CONTRACT.md` §九 台账为组级冻结文件，本包**禁写**，故上述关系修复两叶的 `task_id` 只登记在本表与 `OPEN_ITEMS.md`；组级台账如需同步由 owner 执行。

---

## 十一、边界声明

本文件为**组级包产物**，非全局闭合；机器断言不替代人类观感与价值裁决。开放项与 owner 建议见 [OPEN_ITEMS.md](OPEN_ITEMS.md)。

- **关系修复的边界**：修复包与其独立复核均**未宣称全局闭合、未代签人类验收**；修复只把真实关系从 0 恢复为 3，未改变三镜计数 / root / 归档带语义。
- **本文件不宣称人类已签收**：D-1 / D-2 / D-4 的「已按决定处理」指**主线程/人类已冻结的口径已落实**，不等于人类对本包完成签收；签收仍归人类。
