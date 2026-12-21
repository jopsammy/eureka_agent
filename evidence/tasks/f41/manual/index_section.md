## 〇、索引（MDLT 体系升级 2026-11-20）

> **性质**：本册为实现工艺锚点（`rules-8 §四②`）——**描述性、非规范性**，**不得作合规判据**。
> **三层分工**：MDLT 的**规范性条文** = `.opencode/rules/rules-MDLT.md`（义务层）；**操作细则** = `.opencode/skills/mdlt-machinery/references/runbook.md` + `recipes.yaml`（作业卡）；**本册 = 历史经验与手法明细**。
> **互斥声明**：同一事项若在 rules / runbook / 本册三处出现，**以 rules 为规范、runbook 为操作、本册为历史经验**；本册与 rules 冲突处，**以 rules 为准**。
> **计数口径**：B-ID 唯一数 = 条目标题 ID 尾部 `B-<n>` 的编号并集（n∈[1,110] ⇒ **110**）；同号可由多条条目复用（见 `source_ids`）。机读映射 = `test_reports/f41/manual/index_map.json`；复算 = `python test_reports/f41/manual/build_index_map.py`。

| 主题 | 相关 B-ID | 对应 runbook 节 | 对应 recipe | 备注 |
|---|---|---|---|---|
| 前置门与目标身份 | B-1, B-7, B-37, B-45, B-85, B-88, B-101, B-103..B-104, B-108 | P0·preflight / 通用约束 | `eureka_toggle_live` / `gov_skill_visibility` | 10 个编号 |
| 端口与实例归属 | B-5, B-66, B-68, B-70, B-73, B-75, B-88 | P0·preflight / 通用约束 | `eureka_toggle_live` | 7 个编号 |
| 注入与输入驱动 | B-2..B-4, B-8, B-24, B-27, B-47, B-72, B-86 | P1·drive | `eureka_toggle_live` / `render_correctness_three_layer` | 9 个编号 |
| 判据·四值·器械自检·红先证 | B-4, B-6, B-11, B-15, B-18, B-23, B-25, B-30, B-33, B-39, B-43, B-51, B-53, B-55, B-57, B-59, B-77, B-82, B-84, B-86, B-89, B-91, B-93, B-96, B-106..B-107 | P0·preflight / P1·drive / P2·judge / 通用约束 | `eureka_toggle_live` / `gov_skill_visibility` / `render_correctness_three_layer` | 26 个编号 |
| 时间墙·节拍·卡死·资源 | B-1..B-5, B-67, B-76, B-87, B-90..B-92, B-94, B-109..B-110 | P0·preflight / P1·drive / P2·judge / P3·closeout / 通用约束 | `render_correctness_three_layer` | 14 个编号 |
| 唯一入口·适配器·manifest·证据 | B-5, B-26, B-34, B-36, B-42, B-54, B-81, B-87, B-94..B-96, B-98..B-100, B-102, B-105..B-106, B-108..B-109 | P0·preflight / P2·judge / P3·closeout / 通用约束 | `gov_skill_visibility` / `render_correctness_three_layer` | 19 个编号 |
| 多开并行与共享核桥 | B-5..B-6, B-9, B-14, B-19, B-35, B-38, B-44..B-46, B-65..B-71, B-73..B-76, B-78..B-79, B-97, B-104, B-110 | P0·preflight / P3·closeout / 通用约束 | `eureka_toggle_live` | 26 个编号 |
| 进程端口生命周期与清理 | B-6..B-7, B-9, B-12, B-14, B-37, B-41, B-44, B-46, B-48, B-50, B-52, B-60..B-64, B-69, B-71, B-87, B-97 | P0·preflight / P3·closeout / 通用约束 | — | 21 个编号 |
| 渲染层·CDP·playwright | B-1..B-4, B-6..B-9, B-17, B-24, B-27..B-28, B-32, B-53, B-56, B-58, B-77, B-83 | P0·preflight / P1·drive / P2·judge / 通用约束 | `render_correctness_three_layer` | 18 个编号 |
| 主进程·构建·vitest/mock | B-1..B-2, B-5, B-9..B-11, B-15, B-19..B-20, B-31..B-33, B-54 | P0·preflight / 通用约束 | — | 13 个编号 |
| 幂等性对账与会话登记 | B-29, B-42, B-74, B-77..B-78, B-83 | P2·judge | `render_correctness_three_layer` | 6 个编号 |
| 委派与治理子代理 | B-1..B-2, B-81, B-92, B-98, B-107 | P0·preflight / P2·judge / P3·closeout / 通用约束 | `gov_skill_visibility` | 6 个编号 |
| 环境工具链陷阱 | B-3, B-7..B-8, B-10, B-13, B-16, B-21, B-31, B-40, B-49, B-61..B-62 | P0·preflight / P1·drive | — | 12 个编号 |
| 假绿假红与归因纪律 | B-1, B-4, B-6, B-8, B-10..B-11, B-15, B-18, B-20..B-23, B-25..B-30, B-35..B-36, B-38, B-41, B-43, B-47..B-48, B-50..B-53, B-55..B-57, B-59..B-60, B-64, B-80, B-82, B-84, B-93, B-100, B-102, B-105 | P0·preflight / P2·judge / P3·closeout / 通用约束 | `gov_skill_visibility` | 42 个编号 |

> **覆盖自检**：本表覆盖 B-1..B-110 全部编号（110/110，`unmapped` 为空）；一行可含多编号，同一编号可跨多主题。原条目正文一律保留，索引不替代原文。

### 〇-1、deprecated 登记表（2026-11-20）

> **登记层归档**：被标条目的**正文与标题行零改动**（`rules-8 §5.6②` 改写留旧表述引文）；本表只登记取代关系，遇冲突以「取代者」为准。
> **收入判据**：仅收「实现内明细被同域更完整条目完全覆盖」者（依据 = `§B-增补16` 来源声明明示「把既有 B-1~B-4 与 B-85~B-89 升级为统一的时间墙 v2 施工模板」）；语义交叠但各含独立要件的进「待观察」。
> **定位口径**：`节名 · 改前 L行号`（2026-11-20 索引插入前基线快照，冻结不漂移）。

| B-ID | 取代者 | 理由 | 标注日期 | 原文定位 |
|---|---|---|---|---|
| B-1 | B-90 | 单步 deadline 已并入三段式时间墙骨架（§B-增补16 明示将 B-1~B-4 升级为时间墙 v2 模板） | 2026-11-20 | §B-增补3 · 改前 L492 |
| B-3 | B-91 | no-progress/stall 判据由 B-91 细化（观察面选取 + 窗口 + STALL 落盘） | 2026-11-20 | §B-增补3 · 改前 L508 |
| B-4 | B-91 | 超时三值口径由 B-91 完整给出（HIT / CONFIRMED_EMPTY / TIMEOUT_UNDECIDABLE） | 2026-11-20 | §B-增补3 · 改前 L516 |

> **待观察**：8 组 + B-2（组内部分）——语义交叠但各自含独立要件，**不标 deprecated**；逐组裁决见 `test_reports/f41/manual/duplicate_candidates.md`。
> **残余**：被标条目正文仍在原位、仍可被 runbook / 他条引用（原理层表述保留）；runbook 中 B-1 / B-3 的引用重定向不在本波次写面（`.opencode/**` 禁写）。
