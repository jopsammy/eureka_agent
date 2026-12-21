---
timestamp: "2026-11-26 00:00:00"
issue_id: "模块0-20261126-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/opencode/packages/tui/src"
  - "d:/eureka_agent/modules/模块16_TUI终端面/src"
  - "d:/eureka_agent/test_reports/f42/semantics"
affected_modules: ["模块0", "模块16"]
---

# f42 · opencode TUI 语义清单与 eureka TUI 差距分析

## 第一章：问题分析

- **问题现象**（人类 2026-11-26 原话要点）：「整个 tui 用起来很别扭……只完成了『他是个 tui』，几乎没办法用。没有任何流式显示、滚动也没用，我不动 tui 他自己都不刷新，也没办法上下滚动，右侧也是怪怪的，下方提示也是不完善。骨架打字进去可以有反应，这是可以的。」要求：完整枚举 opencode TUI 的用户可见语义，与现实现（模块16）逐条比对，再据此在语义层面对标复刻，做完呈裁试用，至少「看上去可以用」。
- **影响范围**：模块16 TUI 终端面（`modules/模块16_TUI终端面`，Rust/ratatui）；对标源 `opencode/packages/tui`（`@opencode-ai/tui`，SolidJS + @opentui，基线只读）。
- **根因定位（初步，详见 GAP_ANALYSIS.md）**：
  1. 无流式/不刷新：`run_loop` 虽每帧重绘，但 SSE 增量事件被当作**逐帧独立行**追加（`bridge/event_adapter.rs` 每 delta `push_text` 一次），无「进行中消息」聚合；等待态无 spinner/耗时；若上游未见增量帧则屏幕静止。
  2. 无法滚动：键位已接线（`ui/layout.rs` Up/Down/PgUp/PgDn/Home/End），但**未开启鼠标捕获**、`handle_event` 丢弃 `Mouse`，滚轮无效；且无内容时无可滚。
  3. 右栏怪：`ui/layout.rs` cluster 区固定 28 列、仅在有节点时出现、无空态/无截断/无选择/无滚动；`ui/cluster_tree.rs` 仅缩进文本。
  4. 下方提示不完善：`ui/layout.rs` 仅单行 status（title|mode|permission|follow|off|lines|cluster|Ctrl-C），无键位提示/上下文提示/流式指示。
  5. 整体不可用：composer 仅追加+退格（无光标/删除/换行/历史）；无消息分型渲染；无 spinner/错误条；无会话切换。

## 第二章：修复方案

- 本阶段**只做分析与计划**，不改产品代码。方法：先冻结组级契约（`test_reports/f42/semantics/_CONTRACT.md`），按 6 个语义域并行派叶逐文件读 opencode TUI 产出清单（md+json），再由中层去重/定优先级，并产出 gap/plan/summary。
- 替代方案：单线程自行通读 185 文件 —— 否决：上下文压力大、串行慢、无独立复核。
- 风险评估：不触碰产品代码/契约/共享面，风险为「分析遗漏」；以「逐文件读 + 中层抽查证据 + L8 独立 eureka 基线」缓解。

## 第三章：实现步骤

- [x] 冻结组级契约 `test_reports/f42/semantics/_CONTRACT.md`
- [ ] 派叶 L1 shell / L2 session-view / L3 stream-sync / L4 prompt（Wave 1）
- [ ] 派叶 L5 dialog / L6 chrome / L8 eureka 能力基线（Wave 2）
- [ ] 中层整合：`INVENTORY.md` + `inventory.json`
- [ ] `GAP_ANALYSIS.md` + `gaps.json`（含 5 个点名问题根因 file:line + 最小复现）
- [ ] `IMPLEMENTATION_PLAN.md`（波次/brief）+ `SUMMARY.md`
- [ ] 自检：每条 item 有两侧证据或明确「缺失」；抽查叶证据

## 第四章：预期效果

- **验证方式**：`inventory.json`/`gaps.json` 可机读且字段齐全；条目证据 `file:line` 可核；5 个点名问题有 module16 `file:line` 根因与最小复现；P0 缺口可执行、可派叶。
- **回滚方案**：本阶段产物全部落在 `test_reports/f42/semantics/**` 与本变更档；无产品代码变更，回滚 = 删除该目录。
