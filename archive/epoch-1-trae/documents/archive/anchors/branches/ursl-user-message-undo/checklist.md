# 用户消息撤回 · 证据面（checklist.md）

> 承接 `spec.md` / `topology.md` / `tasks.md`；本文件给闭合判据→独立证据映射、硬闸门、停手条件与三值。
> 三值：**代码已落地；通道 A U1–U6 PASS；通道 B `BLOCKED(no_recipe)`；未宣称整体闭合**。证据缺失即不得 `PASS`。

---

## 一、闭合判据 → 独立证据映射（U1–U6）

> 主证据源：`test_reports/ursl-user-message-undo/VERIFICATION.md`（§〇.5 W2 修复复审 / §六 三值表）与 `test_reports/ursl-user-message-undo/channel_a/`。

| 判据 | 独立证据（可复算 / 可机判） | 证据落点 | 状态 |
|---|---|---|---|
| **U1 撤回边界** | 事件/读模型/模型回放只留 `seq<k`（Part A a/b/c + Part B b/c）；红先证两跑 | `VERIFICATION.md §六` + `channel_a/w4_composition_result.json` | **PASS** |
| **U2 单事务 + 豁免** | 故障注入零半删；守卫静态扫描仍存在、rewind 为唯一删除路径 | `VERIFICATION.md §六` + `channel_a/`（Part A2、`pytest_guard_static.log` R3 3 passed） | **PASS** |
| **U3 隐藏耦合** | `outbox` / `event_run_terminal`(+`event_run_terminal_once`) / `event_sequence` / `rm_watermark` 全一致 + 再 append 无冲突 | `VERIFICATION.md §六`（Part A d/e） | **PASS（有前提 D3）** |
| **U4 上下文失效** | `_model_messages` 不含被删文本 + 8 字段复位 | `VERIFICATION.md §六`（Part B） | **PASS** |
| **U5 桥收据诚实** | artifact `blocked`/`skipped` → `verdict=partial`（≠complete）+ `skipped`/`residuals` 可见；`target{seq,root,coverage}` 可解析；内核 400→桥 400 | `VERIFICATION.md §〇.5 / §六` + `channel_a/bridge_receipts_w2fix.json` + `receipt_shape_w4_w2fix.log`（4 passed） | **PASS（R1）** |
| **U6 渲染入口** | Session scope user 有按钮、assistant 无；点击→confirm→`rewind`；i18n 三语 key 齐 | `VERIFICATION.md §六` + `channel_a/cherry_f28_jsdom.log`（15 passed）/ `cherry_f702_browser.log`（12 passed） | **PASS（残余 D4）** |
| 通道 B / MDLT | 需新增 recipe + manifest | `mdlt/BLOCKED_no_recipe.md` | **BLOCKED(no_recipe)** |

> 每条判据必须有 **红先证**（反事实断言先红 + 正向断言后绿），记录复算命令。U3/U6 的残余见 `spec.md §7.2`（D3 / D4），U5 残余 R1（`target.coverage` 固定 complete）不改变 PASS。

---

## 二、硬闸门（任一不满足 = 不得宣称闭合）

1. **G-U1**：U1 边界断言全绿 + 红先证成立。
2. **G-U2**：事务原子性故障注入零半删 + 守卫仍在（豁免仅 rewind）。
3. **G-U3**：五张隐藏耦合表 + event_sequence + rm_watermark 全部一致。
4. **G-U4**：模型上下文不含被删内容 + 8 个执行态字段复位。
5. **G-U5**：收据 `verdict` 与 artifact 腿证据一致，无假 complete。
6. **G-U6**：user-only 按钮 + 刷新生效 + i18n 前缀正确。
7. **G-双通道**：通道 A 与通道 B（MDLT）均通过，方进入人类活测（AGENTS §4.13）。
8. **G-写面**：各 W 仅在 isolations 白名单内写；未越界。
9. **G-append-only 例外**：人类裁决记录在案（变更档 2.2）+ 收据记录截断范围。

---

## 三、停手条件（命中即停手上报）

1. 事务无法收敛为单事务（需要拆事务才能实现）→ **停**，回 `spec.md §五-2` 与人类裁决。
2. 隐藏耦合表无法在同一事务内一致（如 schema 约束阻塞）→ **停**，登记 `undecidable`，不硬改。
3. 守卫必须被删除才能实现 → **停**，改走受控豁免登记；不得删守卫。
4. artifact 腿无法诚实区分 blocked/ok → **停**，回 W2 设计。
5. 资源门/时间墙超限（AGENTS §4.16 / rules-MDLT）→ **停手**，精确清理本实例 PID/端口。
6. 出现跨面写（需改他 W 写面）→ **停**，返回闸门包逐级请示。
7. 撤裁 append-only 例外 → **停**，按 `topology.md §五 R4` 回退。

---

## 四、三值

- W0：已完成（文档 + AM 行）。
- W1–W4：已完成（通道 A PASS；通道 B `BLOCKED(no_recipe)`）。
- U1–U5：**PASS**。
- U6：**PASS（有残余 D4）**。
- 通道 B / MDLT：**`BLOCKED(no_recipe)`**。
- 能力整体：**未宣称闭合**（待人类活测/裁决；D3/D4/R1 见 `spec.md §7.2`）。

> 本锚点只回填 W4 独立验证后的三值与台账；不构成整体闭合，也不替代人类活测/人类裁决。
