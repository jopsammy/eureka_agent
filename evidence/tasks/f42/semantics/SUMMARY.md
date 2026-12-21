# f42 · opencode TUI 语义对标 —— 一页纸结论（SUMMARY）

## 结论一句话

opencode TUI 的全部用户可见语义已枚举为 **511 条（6 域，P0 98 / P1 246 / P2 167）**；eureka-tui 当前只有 **6 条一致、30 条部分、22 条有缺陷、450 条缺失**（3 条不适用）。**「几乎没办法用」被 P0 层面 69 个缺口坐实**；五个点名症状全部定位到 module16 的 `file:line` 根因。按 `IMPLEMENTATION_PLAN.md` 的 P0 批（B0+B1）做完即可达到「看上去可以用」。

## 关键数字

| 指标 | 值 |
|---|---|
| opencode 语义条目 | **511**（SH 80 / SV 88 / SS 74 / PR 102 / DG 93 / CH 74） |
| 覆盖域 | **6** |
| 优先级分布 | P0 **98** / P1 **246** / P2 **167** |
| eureka 对齐 | 一致 **6** / 部分 **30** / 有缺陷 **22** / 缺失 **450** / 不适用 **3** |
| **P0 缺口（缺失/有缺陷）** | **69** |
| eureka 现状能力基线 | 57 条（`EC-*`） |

## 五个点名问题的根因（module16）

1. **无流式/不刷新**：`bridge/event_adapter.rs:80-82` 每 delta `push_text` 新行，无 part 聚合（`transcript.rs:20-24`）；`run_loop` 其实每 50ms 重绘（`layout.rs:205-238`），但等待期无 spinner（`layout.rs:126-138`）→ 屏幕「看起来静止」。
2. **无法滚动**：键盘滚动有（`layout.rs:321-328`），但**未 `EnableMouseCapture`**、`handle_event` 丢弃 `Mouse`（`layout.rs:258-269`）→ 滚轮死；叠加内容饥饿。
3. **右栏怪**：仅非空才出现、固定 28 列（`layout.rs:70-78`）、无截断/空态/滚动（`layout.rs:96-109`、`cluster_tree.rs:116-128`）。
4. **下方提示不完善**：单行 status 无键位条/上下文/spinner/连接态（`layout.rs:117-140`），composer 行仅 `› text`（`layout.rs:112-115`）。
5. **整体不可用**：P0 缺口 69 项，聚为「流式/等待、滚动/跟随、输入编辑、危险键位、会话管理、反馈呈现」六类。

## P0 缺口清单（可执行，节选）

- 流式：`SV-018/019/020`、`SS-033/034`。
- 滚动：`SV-055`（鼠标）、`CH-005`（侧栏滚动）。
- 输入：`PR-002/003/006/007/037/038`、`SH-024/072`。
- 危险键位：`SH-026`、`PR-015/093`、`CH-055`。
- 会话：`DG-090/092/098`、`SS-011`。
- 呈现：`SV-006/013/014/016/023/035`、`SH-056`、`SS-048/049/045`、`CH-001/002/017/025/026`。
（完整 69 项见 `_p0_gap.txt` / `gaps.json`。）

## 实施批次概览

- **B0**（核心）：B0.1 渲染/反馈骨架（spinner/mouse/Resize）→ B0.2 **Timeline+容错流式聚合**。
- **B1**（P0 可用）：滚动/跟随 · composer 编辑 · footer 提示 · 右栏修正 · 会话管理 · 错误/中断反馈（可并行）。
- **B2**（P1 对标）：消息分型渲染 · 对话框族 · 命令面板/leader/补全 · 历史/粘贴/附件。
- **B3**（P2）：主题/语法/遥测/通知/插件/fork/timeline/revert/export/workspace。
- **Phase-2 前可做**：全部纯 TUI 语义（注入帧本地验证）；**须等 F702**：真实 provider delta 流、permission/question 生产、历史水合、模型/agent/token/LSP/MCP。

## 产物

- `INVENTORY.md` + `inventory.json`（511 项）
- `GAP_ANALYSIS.md` + `gaps.json`（逐项状态 + 5 缺陷根因 + 复现）
- `IMPLEMENTATION_PLAN.md`（波次/依赖/验收/逐批 brief）
- `domains/{SH,SV,SS,PR,DG,CH}.{md,json}` + `domains/eureka_capability.{md,json}`
- 变更档：`.trae/documents/20261126_模块0_f42_opencodeTUI语义清单.md`

## 下游 task_id 台账（逐字）

| 叶 | 域 | task_id |
|---|---|---|
| L1 | shell（SH，80） | `ses_de8e3f213ffeIMjESp8r52aajf` |
| L2 | session-view（SV，88） | `ses_de8e3d727ffe7sRm0U83O4ABm1` |
| L3 | stream-sync（SS，74） | `ses_de8e3b6b1ffeB4mSsaTxswrZdz` |
| L4 | prompt（PR，102） | `ses_de8e3a5a2ffeN0TrOkzYtBvces` |
| L5 | dialog（DG，93） | `ses_de8de5a78ffeI7LwgY4Z5IJRy0` |
| L6 | chrome（CH，74） | `ses_de8de3a72ffeW6QAJzkqVdlft0` |
| L8 | eureka 能力基线（EC，57） | `ses_de8de1a0cffeXiueZ669nkBqTa` |

## 诚实边界

1. 根因为**静态阅读**定位（含 L8 独立基线 + 中层抽查命中源行）；未在真实终端逐帧复现 5 缺陷（分析阶段约束），复现步骤可直接交通道 B 执行。
2. 流式「能否真收到 delta」取决于 prokaryon→bridge SSE（Phase-2）；TUI 侧缺陷（逐帧新行/无 spinner）独立成立。
3. P0 逐条裁定；P1/P2 的「部分/缺失」基于 eureka 57 条能力基线 + 源码阅读，未逐条复核每个边界。
4. `@opentui` 内部（stickyScroll/textarea 核心）与 theme assets 未全读；V1(sync)/V2(data) 双模型主路径未确认。
5. `不适用` 仅 3 条（opencode-cloud console 专属）。
