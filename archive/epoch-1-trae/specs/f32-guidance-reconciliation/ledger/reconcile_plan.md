---
timestamp: "2026-10-17"
wp: "W4 差异裁定与补丁计划"
status: "已执行（V-f32-2 人类 2026-10-17 指令授权）"
---

# f32 · W4 差异裁定与补丁计划

| # | 发现（来自 W2/W3） | 类别 | 处置 | 补丁落点 | 回退点 |
|---|---|---|---|---|---|
| R1 | `.opencode/rules/rules-7.md` 旧 v6：无嵌套/集群/闸门续接语义 | 修复 | 追加「f32 canonical 语义」节 K1–K10 | `.opencode/rules/rules-7.md` | pre_patch 快照 |
| R2 | `.eureka/rules/rules-7.md` 有集群语义但无「不得≠不能」与闸门续接显式条款 | 修复 | 追加「f32 canonical 语义」节 K1–K10 | `.eureka/rules/rules-7.md` | pre_patch 快照 |
| R3 | `.opencode/rules/rules-0.md` / `.eureka/rules/rules-0.md`「主线程专属/不得自行拉取」无续接限定 | 修复 | 加 §8.1 f32 canonical 补注（纪律≠能力；闸门包→主线程→task_id 续接） | 两侧 rules-0 | pre_patch 快照 |
| R4 | `.trae` / `.opencode` 压测指南「`parallel-sub-agent` 无 Task 工具」被当普适事实 | 修复 | 旧结论限定为 Trae 时代；`→ general` 映射；加 f32 canonical 补注 | 两侧 stress-test guide | pre_patch 快照 |
| R5 | `.opencode`/`.eureka` skills 的 GN-004 提醒缺「不得≠不能」限定 | 修复 | 在标准 GN-004 行后加 f32 canonical 补注（19+2 文件） | 两侧 skills | pre_patch 快照 |
| R6 | `AGENTS.md` §3.1 仍指 `.trae/rules` 为规则体系 | 修复 | 改为 `.opencode/rules`（实际加载面）+ `.eureka/rules`（产品侧）；`.trae` 标历史副本 | `AGENTS.md` §3.1 | pre_patch 快照 |
| R7 | S5 W1 四支线仍用 `parallel-sub-agent` / `general_purpose_task`，无续接注记 | 修复 | 每支线 spec/tasks/topology 顶部加 f32 canonical 对齐注记（不重写计划） | 12 文件 | pre_patch 快照 |
| R8 | S5 上游未登记 f32 / W1 状态未记暂停 | 修复 | S5 spec §六 + topology §一 登记 f32；W1 暂停 | S5 spec/topology | pre_patch 快照 |
| R9 | `.eureka` 侧无事故留痕 | 修复 | `.eureka/HISTORY.md` 新增 §二-补 | `.eureka/HISTORY.md` | 文件级快照（本批） |
| R10 | 需要防复发证据 | 验证 | lint + sync + 认知探针（GREEN/RED） | `test_reports/f32/` | — |

> **补丁原则**：不删除历史、不改写 W1 计划、不放开 subagent 自拉 GN-004；只加 canonical 语义与限定。所有目标文件改前快照 = `test_reports/f32/snapshots/pre_patch/`。
