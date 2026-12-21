# f42 · eureka TUI 语义对标实施计划（IMPLEMENTATION PLAN）

> 上游：`INVENTORY.md`（511 项）+ `GAP_ANALYSIS.md`/`gaps.json`（逐项状态）。
> 本文交**新的实施中层（implementation lead）**照做。目标（人类原话）：在「第二阶段完整接线前」把 opencode TUI 的**语义功能**尽可能全部做到，**至少看上去可以用**；无额外要求前全面对标、不留缺陷。
> 写面：`modules/模块16_TUI终端面/src/**`。注意 phase1 冻结（`Cargo.toml`/`main.rs` 冻结、`app.rs` freeze v3/v4）——本波语义改造需人类解冻/授权并补 FREEZE 追加，实施前先核 `test_reports/f42/phase1/p1_0/FREEZE.json`。

## 一、总原则

1. **先结构、后铺功能**：先把「消息模型 + 增量聚合 + 定时/反馈」立住（B0），否则后面所有 UI 都建在「逐帧新行」的流沙上。
2. **对后端解耦**：TUI 侧一律做**容错适配**（未知帧降级、按 message_id/part_id 聚合、part.updated 结算）。后端未接线时用**注入帧**（`surface::server` 或调试注入器）验证，不因 F702 未就绪而停。
3. **红先证**：每个行为级判据先证能红（反事实断言）再判绿（`rules-MDLT` §五）。
4. **双通道**：通道 A（cargo test）+ 通道 B（MDLT 注入真实 dev）都要；纯 UI 形态类可只 UI 收口。
5. **风险键位安全**：任何「Esc/Ctrl-C = 退出」的现有行为，若语义应为中断/清空，先修再谈其他（防试用时误退）。

## 二、批次总览

| 波次 | 批次 | 范围 | 依赖 | 可并行 | 关闭判据 | 估算 |
|---|---|---|---|---|---|---|
| **B0** | B0.1 | 渲染循环/帧/鼠标捕获/Resize + 等待态骨架 | — | 与 B0.2 串行优先 | idle 有 spinner；resize 重排；mouse capture 开关干净 | S |
| **B0** | B0.2 | **Timeline/Message/Part 模型 + 容错流式聚合** | B0.1 | 否（核心） | 两 delta→一段增长；updated 结算；未知帧降级；红先证 | M |
| **B1** | B1.1 | 滚动/跟随/滚动条/鼠标 | B0.2 | 可并行 | 滚轮+键可滚；上滚暂停跟随；偏移可见 | S–M |
| **B1** | B1.2 | Composer 编辑（光标/删除/换行/历史/IME） | B0.2 | 可并行 | 光标左右/行首尾/词；Delete/Backspace@光标；Ctrl+J 换行；↑↓历史 | M–L |
| **B1** | B1.3 | Footer/键位提示/上下文提示/连接·busy 状态 | B0.1 | 可并行 | 常驻键位条 + 上下文提示 + 连接态 | S |
| **B1** | B1.4 | 右侧栏修正（空态/宽度/截断/标题/独立滚动/threshold） | B0.2 | 可并行 | 不跳变、不畸变、可滚、有计数/空态 | M |
| **B1** | B1.5 | 会话管理（列表/切换/新建/当前高亮） | B0.2（bridge GET /session） | 串行偏后 | 能列表+切换+新建 | M |
| **B1** | B1.6 | 错误/中断/retry 反馈（toast/banner/interrupted） | B0.1/0.2 | 可并行 | 错误可见不崩；Esc=中断确认；interrupted 标记 | S–M |
| **B2** | B2.1 | 消息分型渲染（user/assistant/reasoning/tool/code/md/diff 折叠） | B0.2 | 可切分多叶 | 各类 part 可读、工具行可展开 | L |
| **B2** | B2.2 | 对话框族（权限全量/提问选项/help/会话列表/模型/主题…） | B1.3/B1.5 | 可切分多叶 | 权限三选项+反馈；提问多选/自定义；列表/模型可选 | L |
| **B2** | B2.3 | 命令面板/leader/which-key/slash 补全 | B1.3 | 可并行 | ctrl+p 面板；/ 弹补全；leader 序列 | M |
| **B2** | B2.4 | 历史/粘贴摘要/附件/@引用（部分后端起） | B1.2 | 可并行 | 历史持久化；大粘贴可折叠；@ 补全 | M |
| **B3** | B3.x | 主题/语法高亮/遥测(LSP/MCP/token)/通知/插件/fork/timeline/revert/export/workspace | B2 | 可多叶 | 逐项对标 P2 | L |

**P0 批 = B0.1 + B0.2 + B1.1 + B1.2 + B1.3 + B1.4 + B1.5 + B1.6**。做完即达到「看上去可以用」的最小集。

## 三、P0 批细节（做完就能称得上可用）

### B0.1 渲染与反馈骨架
- 范围：`ui/layout.rs`（run_loop/render_ui）、`ui/scroll.rs`。
- 要点：
  - 保持每帧 `draw→tick→poll`（现状 OK），**保证 idle 也持续重绘**并让 spinner 相位按时间推进（`Instant`），等待模型时底部/状态区显示 spinner + 已耗时 + 连接态（EC-025/052）。
  - 开启 `EnableMouseCapture`，退出时 `DisableMouseCapture`（在 `run_terminal` 的 enter/leave 路径，panic 安全）。
  - 处理 `Event::Resize`（或依赖 ratatui `frame.area()` + 每帧重排，显式记录）。
- 验收（红先证）：无输入时 spinner 帧推进（截两帧不同）；resize 后布局随之变化；退出后鼠标恢复。

### B0.2 Timeline/Message/Part 模型 + 容错流式（**核心**）
- 范围：`ui/transcript.rs`（升级为 `Timeline`：`Vec<Message{ id, role, parts: Vec<Part> , meta }>`；保留 `Transcript` 兼容或迁移）、`bridge/event_adapter.rs`。
- 要点：
  - 按 `message_id`/`part_id` **原地聚合** `text.delta`（`part.text += delta`），`part.updated`/`text.ended` **全量替换结算**；同 part 多帧不再新起行。
  - 未知/缺字段帧降级（保留现有 tolerant 策略），不得 panic。
  - 渲染一期：assistant 文本作**一段持续增长的块**；user/tool/thinking 先各占一类块（颜色/前缀可暂简，B2.1 精修）。
- 验收（红先证，注入两帧）：两 `part.text.delta`("你","好") → 恰好一个 assistant 块内容 "你好"（反事实：两行则 RED 失败）；随后 `part.updated`(全量"你好！") → 块变为 "你好！" 不重复。

### B1.1 滚动/跟随
- 范围：`ui/scroll.rs`、`ui/layout.rs`（Mouse + 渲染偏移/滚动条）。
- 要点：Mouse wheel 滚动（默认 3 行/刻度可配）；`scroll_up` 暂停 follow、贴底恢复 follow；右侧 1 列滚动条/或 footer 显示比例；Home/End 跳首末；提交/切会话回底。
- 验收：滚轮可滚；上滚后新内容不强行拽回；回底恢复跟随；有可视偏移。

### B1.2 Composer 编辑
- 范围：`ui/composer.rs`、`ui/layout.rs`（按键路由 + 光标渲染）。
- 要点：光标模型（char index）、←/→/Home/End/Ctrl+←→(词)、Delete/Backspace@光标、`Ctrl+J`/`Shift+Enter` 换行、输入历史（`Alt+↑/↓` 或 `Ctrl+P/N`，避免与滚动冲突）、多行渲染带光标、宽字符定位（复用 `cjk`）。
- 键位安全：`Ctrl-C` 非空=清空、空=退出；`Esc` = 请求中断（确认）而非直接退出；`Ctrl-Q` 保留退出。
- 验收：可在行中插入/删除；能输入多行；上下召回历史；宽字符光标不错位；误退风险消除。

### B1.3 Footer/帮助
- 范围：`ui/layout.rs`（状态区）。
- 要点：常驻一行键位图例（Enter 发送 · ↑↓/PgUp/PgDn 滚动 · Ctrl+J 换行 · Ctrl-O reveal · Ctrl-Q 退出）；上下文提示（输入 `/`→命令、pending→a/d/r、busy→Esc 中断、断线→重连）；状态字段（mode、follow/manual、行数、连接、spinner+耗时）。参考 `CH-017~026`。
- 验收：任意状态都有可读提示；无「不知道该按什么」。

### B1.4 右侧栏
- 范围：`ui/cluster_tree.rs`、`ui/layout.rs`。
- 要点：空态占位（"无会话"）；最小/最大宽度与阈值（如宽>100 才显示，或手动开关 `Ctrl-B`）；标签按显示宽度截断（`cjk`）；标题含计数/当前会话；独立滚动/选择（至少滚动）；可折叠。
- 验收：空集群不跳变；长标题不破版；可滚；标题可读。

### B1.5 会话管理
- 范围：`bridge/client.rs`（GET /session 列表）、`app.rs`、新增 `ui/session_list` 或复用 modal。
- 要点：拉取会话列表（桥 `/session` 或 `/api/session`），列表选择→retarget/进入；`/new` 新建；当前会话高亮；与右栏/`session_id` 一致。
- 验收：能列出、切换、新建；切换后转写与事件按新 session（或至少清屏重连）。

### B1.6 错误/中断反馈
- 范围：`ui/modal.rs` 升级为 toast/banner、`app.rs`、`event_adapter.rs`。
- 要点：错误/断线/建会话失败以可见 banner 或 toast（非仅状态栏一行）；`interrupted` 标记（若收到取消/终止帧）；retry 状态占位（后端可达时）。
- 验收：错误不静默；中断有可见标记。

## 四、Phase-2 前 vs 接线后（关键切分）

**Phase-2 前（纯 TUI 语义，本计划 B0–B2 主体可做）**：布局/路由壳、消息模型与容错聚合、滚动、composer、footer、右栏、会话列表（GET 已有则接）、对话框 UI、命令面板/补全、错误/中断 UI。验证用**注入帧 / 本地状态**。

**必须等 F702 接线（数据面）**：真实 provider 的 `message.part.delta`/`part.updated` 经 prokaryon→bridge→SSE 稳定流动；permission/question 生产（prokaryon 现 501）；历史水合（GET messages）；模型/agent 列表；token/cost；LSP/MCP。→ 到位前 TUI 仍应显 spinner/占位并可切会话。

**风险/回退**：B0.2 改动 `transcript.rs` 结构，牵动 `layout.rs` 渲染与所有测试 → 先加新模型、保留旧 `push_text` 适配层，测试通过后再迁移；任一阶段失败回退到上一波次（保留 `ViewState` 冻结四字段不破坏 P1.1/P1.2 快照）。

## 五、给实施中层的逐批 brief（可直接派叶）

> 每份叶 prompt 必须**逐字**携带 G0 元纪律召回块（主线程要求），叶显式召回后再动手；契约（交付物/验收/失败回退/拓扑）按 `rules-7-a §八` 写清。

- **叶 B0.1**：「在 `ui/layout.rs`/`ui/scroll.rs` 加：idle spinner 相位推进、等待耗时、连接态、`EnableMouseCapture`/`DisableMouseCapture`、`Event::Resize` 处理。验收：两帧 spinner 不同、resize 重排、退出恢复鼠标。红先证、不改 `ViewState` 冻结四字段。」
- **叶 B0.2**：「把 `ui/transcript.rs` 升级为 Timeline(Message/Part)，改 `bridge/event_adapter.rs` 按 message_id/part_id 原地聚合 delta、part.updated 结算；保留兼容层。验收：两 delta→一个增长块；updated→替换不重复；未知帧降级；红先证（注入帧）。」
- **叶 B1.1**：「鼠标滚轮滚动 + follow 暂停/恢复 + 滚动条/偏移提示 + Home/End + 提交回底。验收：见 §三-B1.1。」
- **叶 B1.2**：「composer 光标模型 + 左右/行首尾/词移动 + Delete/Backspace@光标 + Ctrl+J 换行 + 输入历史 + 多行带光标渲染；Ctrl-C 清空/退出二分，Esc=中断确认。验收：行中编辑、多行、历史、宽字符光标。」
- **叶 B1.3**：「footer 常驻键位图例 + 上下文提示 + 状态字段（mode/follow/行数/连接/spinner+耗时）。验收：任意态有可读提示。」
- **叶 B1.4**：「右栏空态/宽度阈值/截断/标题计数/独立滚动/折叠。验收：不跳变不破版可滚。」
- **叶 B1.5**：「`bridge/client` 拉 `/session` 列表；列表/切换/新建/当前高亮；与 session_id 一致。验收：可列表+切+新建。」
- **叶 B1.6**：「错误/断线 banner 或 toast；interrupted 标记；retry 占位。验收：错误可见不静默。」

## 六、验收总闸门（「看上去可以用」）

1. 打开即见正确三段布局 + 右栏（或不突兀地空态）。
2. 输入可多行、可光标编辑、可粘贴；`Enter` 发送。
3. 发送后出现 spinner/耗时；模型文本**在一段里逐字增长**（注入帧可验）。
4. 鼠标滚轮 + 键可滚；上滚暂停跟随、回底恢复。
5. footer 有键位图例与上下文提示；pending/busy/断线可辨识。
6. 能列出/切换/新建会话。
7. 错误/中断有可见反馈；`Esc`/`Ctrl-C` 不再误退。
8. 通道 A（cargo test 全绿，红先证齐）+ 通道 B（MDLT 注入真实 dev 的黄金路径）双绿后呈裁试用。

## 七、工作量与并行建议

- P0（B0+B1）：核心 2–3 个中层周期；B1 的 6 个批次可 4–6 叶并行（B1.2 最重）。
- P1（B2）：可 4–6 叶按「消息分型 / 对话框 / 命令与补全 / 历史粘贴」切。
- P2（B3）：按域多叶，但优先级低于「先让 P0 上人类桌面试用」。
- 依赖排序：B0.1 ≺ B0.2 ≺ {B1.1,B1.2,B1.4,B1.6}；B1.5 依赖 bridge GET；B2 依赖 B1.3/B1.5。
