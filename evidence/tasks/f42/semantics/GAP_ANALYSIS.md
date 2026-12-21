# f42 · opencode↔eureka TUI 差距分析（GAP）

> 生成者：f42 语义分析中层。对照基线：opencode TUI (`opencode/packages/tui`) vs eureka-tui (`modules/模块16_TUI终端面`，Rust/ratatui)。
> 机读：`gaps.json`（逐 item 状态，511 条）。本文给结论、5 个点名缺陷根因、P0 缺口与证据。
> 状态定义：`一致` / `部分` / `有缺陷` / `缺失` / `不适用`。

## 一、交叉汇总（511 项）

| 状态 | 数量 | 含义 |
|---|---|---|
| 一致 | 6 | eureka 已对齐（提交、空提交、括号粘贴归一、宽字符宽度、空态留白等） |
| 部分 | 30 | 有近似能力，语义/边界不完整（如键盘滚动有、鼠标无；slash 有解析、无补全） |
| 有缺陷 | 22 | 有实现但行为错误/误导/危险（流式逐帧新行、modal 非弹框、Ctrl-C/Esc 直接退出、右栏固定 28 列…） |
| 缺失 | 450 | eureka 无此能力 |
| 不适用 | 3 | opencode-cloud console 专属（`SH-066`/`DG-144`/`DG-150`），eureka 无对应概念 |

**P0（「看上去可以用」最低集，98 项）**：其中 **缺失/有缺陷 = 69 项**（`gaps.json.summary.p0_gap_missing_or_defective`），部分/一致 = 29 项。→ **「几乎没办法用」在 P0 层面被 69 个缺口坐实。**

按域（P0 缺口占该域 P0 的比例）：
- `session-view` 22 P0：流式/消息分型/鼠标滚动/复制/错误块几乎全缺 → 可用性主战场。
- `stream-sync` 22 P0：增量拼接/结算/取消/会话状态/历史水合缺 → 与 SV 耦合。
- `prompt` 15 P0：仅 4 项对齐/部分，其余编辑能力缺失 → 「打字能反应」但不可编辑。
- `chrome` 16 P0：footer/侧栏/遥测基本缺 → 「右栏怪」「下方提示不完善」的直接来源。
- `shell` 15 P0：无 Home/命令面板/leader/which-key/错误 toast。
- `dialog` 8 P0：仅权限/提问半实现，其余（会话列表/模型）缺。

## 二、人类点名的 5 个缺陷（根因 + 最小复现）

> 说明：以下根因均为**静态读源码**定位（L8 独立基线 + 中层复核），`file:line` 相对 `modules/模块16_TUI终端面/`。复现步骤为可执行按键/观测序列；**本分析阶段未在真实终端逐帧执行**（诚实边界见 §七），但缺陷已由单测/调用点固化。

### 缺陷① 无流式显示 / 不动不刷新

**根因（TUI 侧，确定）**
- `src/bridge/event_adapter.rs:80-82`：每个适配后的事件都 `view.transcript.push_text(&adapted.text)` —— **一条事件 = 一条新逻辑行**。`src/ui/transcript.rs:20-24` 的 `push_text` 只追加整行，**没有「进行中消息/part」在原地增长**的模型。
  - 单测 `event_adapter.rs:320-334` 钉死「1 个 delta 帧 → 1 行」，即流式被结构性拆成多行，长回复会碎成 N 行，而非一段逐字变长的文本。
- `src/ui/layout.rs:205-238` 的 `run_loop` **确实**每轮 `draw → tick → poll(50ms)` 重绘（不是「没有重绘循环」）。所以「屏幕静止」的真实机制是 **①没有可增量呈现的数据形态**（每帧新行，无逐字增长）+ **②等待期无任何可见变化**：`src/ui/layout.rs:126-138` 状态栏是静态字符串，`EC-025` 无 spinner/耗时。
- 上游条件（诚实标注）：若桥/核 `/api/event` 未推 `message.part.delta`，则连「逐帧新行」都不会出现（prokaryon 相位见 Phase-2；见 `phase1/_LIVE/L4_FINDINGS.md`）。

**最小复现**
1. 启动 `eureka-tui.exe --bridge http://127.0.0.1:8770`。
2. 输入 `hi` + Enter（`app.rs:165-191` 惰性建会话并 POST prompt）。
3. 若收到两个 `part.text.delta`（"你"、"好"）：转写出现两行「你」「好」，**不是**一行逐字长成「你好」。
4. 模型工作期间状态栏无 spinner/耗时/连接态 → 肉眼判定「不动、不刷新」。

### 缺陷② 无法上下滚动

**根因**
- 键盘滚动**已接线**：`src/ui/layout.rs:321-328`（Up/Down/PgUp/PgDn/Home/End）→ `src/ui/scroll.rs:24-45`。所以「完全没滚」不是键盘路径缺失。
- **鼠标滚轮死**：`run_terminal` 进 alternate screen（`layout.rs:182-187`）但**从未 `EnableMouseCapture`**；`handle_event`（`layout.rs:258-269`）只处理 `Paste`/`Key`，`_ => {}` 丢弃 `Mouse`（`EC-018`）。用户最自然的滚轮操作零响应。
- **内容饥饿**：因缺陷①往往只有寥寥数行，键盘滚动也「看不出效果」；且无滚动条/偏移提示，用户无法判断是否在手动模式（`layout.rs:126-138` 的 `FOLLOW/MANUAL off=` 字号极小）。

**最小复现**
1. 让转写出现多屏内容（或注入多行）。
2. 鼠标滚轮上下 → **无任何变化**（未捕获）。
3. 按 `PageUp`/`PageDown` → 视图跳动（证明键盘路径存在）；若内容不足一屏，则无可见变化。

### 缺陷③ 右侧栏「怪怪的」

**根因**
- `src/ui/layout.rs:70-78`：右列**仅当 `view.cluster` 非空**才分配，且固定 `Constraint::Length(28)`；空时转写全宽 → 面板**时隐时现、宽度突变**（布局跳变）。
- `src/ui/layout.rs:96-109`：用 `Paragraph` 直接渲染 `render_lines()`，**无宽度截断/换行控制**；长标题或深缩进在 28 列内溢出/折行错乱；标题仅英文 `"cluster"`，无计数/空态。
- `src/ui/cluster_tree.rs:116-128`：只产出 `"  ".repeat(depth)+label` 纯文本，**无选择、无独立滚动、无空态**。
- 数据来源弱：cluster 仅由 `session.*` SSE 帧喂（`event_adapter.rs:87-113`），prokaryon 稳态下常为空 → 右栏经常「根本没有」。

**最小复现**
1. 启动 TUI（prokaryon dev-11）→ 初始无右栏。
2. 若 `session.created` 到达 → 右侧弹出 28 列 `cluster` 框。
3. 喂入长标题/多层节点 → 文本被 `Paragraph` 裁切或折行，不能选中/滚动。

### 缺陷④ 下方提示不完善

**根因**
- `src/ui/layout.rs:117-140`：仅**一行** status：`title | mode | permission | FOLLOW/MANUAL off=.. lines=.. cluster:..` + `Ctrl-C quit`；pending/modal 会**替换**该行。**无常驻键位条、无上下文提示、无 spinner/耗时、无连接状态**（`EC-021/025/052`）。
- `src/ui/layout.rs:112-115`：composer 行仅 `› <text>`，无任何键位/cwd/模型提示。
- 对比 opencode：`CH-017~026` 把「目录/分支/权限数/LSP/MCP」放 footer，composer 状态行另有 `CH-025` 键位/用量、`CH-026` busy/esc 提示，并另有 which-key（`SH-031`）/help（`SH-036`）。

**最小复现**
1. 打开 TUI → 底部一行密集状态，无「Enter 发送 / ↑↓ 滚动 / Ctrl-O / Esc 退出」图例。
2. 处 pending 时该行被裁决摘要替换；busy 时无 spinner。

### 缺陷⑤ 「几乎没办法用」（整体交互缺口）

按 P0 缺口聚成 6 类（均可执行，详见 `_p0_gap.txt`）：
1. **流式/等待**：增量上屏 + spinner（`SV-018/019/020`、`SS-033/034`、`EC-010/025`）。
2. **滚动/跟随**：鼠标滚轮 + 滚动条 + follow/manual 可视（`SV-055`、`EC-018`）。
3. **输入编辑**：光标左右/删除/换行/历史（`PR-002/003/006/007/037/038`，`composer.rs:33-45`、`layout.rs:321-335`）。
4. **危险键位**：`Esc`=退出、`Ctrl-C`=退出（应为中断/清空，`layout.rs:275-278,322`；`PR-015/093`）。
5. **会话管理**：列表/切换/新建（`DG-090/092/098`、`SS-011`、`EC-050`、`app.rs:15`）。
6. **反馈/呈现**：消息分型/颜色/markdown/工具/diff（`SV-006/013/014/016/023/035`）、错误 toast/retry/interrupted（`SH-056`、`SS-048/049/045`）、右栏（`CH-001/002/005`）、footer 提示（`CH-017/025/026`）。

## 三、eureka 已有但「有缺陷」的 22 项（先修这一批，性价比最高）

| id | 语义 | 根因（module16） |
|---|---|---|
| SV-018/020、SS-028/033 | 流式增量 | `event_adapter.rs:80-82` 每帧新行，无 part 聚合 |
| SV-019 | reasoning 流式 | `event_adapter.rs:256-262` 单行 `[thinking]` |
| SV-023 | 工具分派渲染 | `event_adapter.rs:240-254` 仅 `[tool] name state` |
| SH-037、DG-001 | modal 非弹框 | `layout.rs:118-120` 仅状态栏一行 |
| DG-011 | confirm 未接线 | `modal.rs:42-47` 状态机存在、无生产调用 |
| DG-050 | 提问半实现 | `app.rs:212-217` 用字面 once/reject 当答案 |
| SH-024/072、PR-002 | composer 仅尾插 | `composer.rs:33-45` |
| SH-026、PR-015、PR-093、CH-055 | 退出/中断键危险 | `layout.rs:275-278,322` |
| PR-052 | IME 未接线 | `composer.rs:100-136` 状态机存在、事件循环未喂 |
| PR-056 | slash 无补全 | `layout.rs:329` 提交时才解析 |
| CH-001/002 | 右栏布局 | `layout.rs:70-78` |
| CH-017 | footer 信息缺失 | `layout.rs:126-138` |

## 四、eureka「部分」的 30 项（语义在，但边界不足）

转换写为纯文本行（SV-001）；follow 贴底有、上滚暂停未验证（SV-047）；键盘滚动有、无 ctrl+alt 组合（SV-049/050）；slash 命令极小集（SH-028）；/help 状态栏式（SH-036）；SSE 有重连无退避（SS-003）；每 50ms drain 近似批处理（SS-002）；part delta/text/tool 有适配无状态机（SS-032）；工具失败可见不可展开（SS-042）；权限/提问从 SSE 填 pending 但上游 prokaryon 不产帧（SS-053/055）；多行显示无框内滚动（PR-001）；退格仅删末字（PR-005）；composer 状态行/侧栏标题头局部（CH-006/018/057）等。

## 五、eureka「一致」的 6 项

`PR-008` Enter 提交；`PR-011` 空提交 no-op；`PR-043` 括号粘贴 + CRLF 归一；`PR-099`/`CH-048` 宽字符按 display width；`SV-072` 空转态留白。

## 六、与前序 f42 证据的关系

- `phase1/_LIVE/L4_FINDINGS.md` 已证：prokaryon 核不产 permission/question（fail-closed 501），故 `SS-053/055` 的「部分」在本后端下**不可达**；这是后端相位问题，不是 TUI 语义问题。
- 本分析补充了此前未系统覆盖的 **TUI 语义全量清单 + 逐项 gap**；`phase1` 的 P1.x 是「接线正确性」取证，本报告是「语义完整性」对标，二者互补。

## 七、诚实边界

1. 根因为**静态阅读**定位（含 L8 独立基线 + 中层抽查命中源行）；**未在真实终端逐帧复现** 5 个缺陷（分析阶段 ≤5min、不跑 dev/核/桥）。复现步骤可直接交实施中层在通道 B 执行。
2. 「流式是否真能收到 delta」取决于 `bridge/prokaryon → SSE` 的相位（Phase-2）；TUI 侧缺陷（逐帧新行、无 spinner）独立成立，不依赖后端是否存在。
3. `部分/缺失` 的大量判定基于 eureka 极小表面（57 条 EC）+ 源码阅读；P1/P2 未逐条人工复核每个边界（P0 已逐条裁定）。
4. `SH-002/003`（OPENCODE_FAST_BOOT）、`DG-142/143`（OAuth/API key 流程）等与后端/平台强相关，复刻时可能需 F702 接线或降级。
5. 未把「opencode 有」写成「eureka 有」；状态以 `gaps.json` 为准。
