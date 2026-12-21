# f42 · B0/B1 —— eureka-tui「看上去可以用」报告

> 角色：f42 TUI 语义复刻实施中层（implementation lead）。日期：2026-11-26。
> 写面：`modules/模块16_TUI终端面/**` + `test_reports/f42/**` + `.trae/documents/…`。未改 `opencode/**`、`public/**`、`.eureka/**`、cherry、其他 modules、`current-note.md`；未 git；未新增 crate（`Cargo.toml`/`main.rs` 冻结未动）。

## 〇、总结论（四值严格，不宣称整体闭合）

- **B0/B1「可用」里程碑：达成**；**整体 Task：未闭合**（B2/B3 未做，Phase-2 数据面项 BLOCKED）。
- **通道 A**：`cargo test` = **151 passed / 0 failed**；**9 个红先证反事实全部 FAIL**（判据非恒真）。
- **通道 B（headless ConPTY 真机）**：**3/3 PASS**（A 安全键+模态 · B 滚动+流式+右栏 · C 会话管理）。
- **独立复核（GN-004）**：初审 `CAUTION-PASS + SOFT_BLOCK` —— 发现**真实帧下助手回复被重复渲染**（未披露）。**已修复并加真帧 RED 用例**，重跑通道 B 全 PASS。GN-004 task_id = `ses_de8b86a01ffe1VCvnYIHOl4GG6`。

## 一、构建

| 项 | 值 |
|---|---|
| exe | `modules/模块16_TUI终端面/target/release/eureka-tui.exe` |
| bytes | **2,296,320**（2.190 MB） |
| sha256 | **E116C8F7B5A81ECA90F55D1C34A0591385A4AD9E200F3AAB542AE5663323ECB5** |
| version | `eureka-tui 0.1.0` |
| 启动 | `eureka-tui.exe --bridge http://127.0.0.1:8770` |

> 说明：本 exe 是**修复 GN-004 重复渲染之后**的终版；`p0_drive_result.json` 三例即跑在该 exe 上。

## 二、通道 A（过饱和单测 + 红先证）

- 结果：`test_reports/f42/evidence/red_first.txt`
- 红先证（红灯=反事实，必须 FAIL）：`F42_STREAM_RED`×2、`F42_FILTER_RED`、`F42_DUP_RED`、`P11_RED`、`P12_RED`、`P13_RED`、`F42_P1R_RED`、`F42_P13_PASTE_RED` —— **9/9 FAIL**。
- 绿灯：**151 passed**（phase1 v2 基线为 107；新增 44 条，含真帧序列/过滤/语义层/光标/会话/模态）。

## 三、通道 B（真实 ConPTY 真机）

驱动：`test_reports/f42/evidence/p0_drive.py`（pywinpty ConPTY、无窗、按自身 PID 收尸；整轮约 27s < 300s；单例 < 120s）。结果：`p0_drive_result.json`。

| 用例 | 断言（全 true） | 四值 |
|---|---|---|
| **P0-A-safety** | footer FOLLOW / Esc 不退 / **/help 模态可见** / Esc 关模态仍活 / **Ctrl-C 有输入=清空不退出且仍可用** / 空输入双击 Ctrl-C 退出 rc=0 | **PASS** |
| **P0-B-scroll-sidebar-stream** | footer / **右栏自动出现** / **真实 provider 流式**（`streaming…`+`F42STREAMOK` 均出现）/ **滚轮→MANUAL** / End→FOLLOW / PageUp→MANUAL / PageDown→FOLLOW / Ctrl-Q 干净退出 rc=0 | **PASS** |
| **P0-C-session-mgmt** | `/sessions` 列表模态 / `/new` 新会话模态 / `/switch 1` 切换（或不存在提示）/ 退出 | **PASS** |

抓屏：`p0_A_safety.txt` / `p0_B_scroll_stream.txt` / `p0_C_sessions.txt`。
**会话隔离实证**：修复前 B 抓屏 26,919 字节且混入他路 F702 会话流、`streaming` 永不休；修复后 **2,198 字节、无 F702 污染**（`B_has_F702flood=False`）。

## 四、人类点名六项 + 会话/错误 → 语义项 · 修法 · 红先证 · 真机 · 四值

| # | 人类症状 | 语义项 | 修法（file:line） | 红先证 | 真机 | 四值 |
|---|---|---|---|---|---|---|
| 1 | 无流式/每帧新行 | SV-018/019/020、SS-033/034 | `transcript.rs:139`(匿名→keyed 归并)/`:230`(append)/`:248`(settle)；`event_adapter.rs:147`(message.assistant→settle)/`:212`(cumulative text settle) | F42_STREAM_RED / F42_DUP_RED | B: streaming+marker | **PASS** |
| 2 | 不动不刷新/等待无反馈 | SH-002、CH-026 | `layout.rs:437`(tick→draw，idle 也重绘)/`:272`(spinner+耗时+连接态) | （渲染帧测试） | B: `streaming…`+spinner | **PASS** |
| 3 | 滚动没用 | SV-055、CH-005 | `layout.rs:406/416`(EnableMouseCapture)/`:489`(Event::Mouse 滚轮)/`:517`(PgUp/PgDn/Ctrl+Home/End/End)；`scroll.rs:31/38`(回底恢复 follow) | — | B: 滚轮 MANUAL、键 MANUAL↔FOLLOW | **PASS** |
| 4 | 右侧怪 | CH-001/002/003/005 | `layout.rs:181`(侧栏)；`cluster_tree.rs:133/139`(计数/CJK 截断)；宽≥100 自动、Ctrl-B 三态、Ctrl+↑↓ 滚动、空态 | — | B: 侧栏出现 | **PASS** |
| 5 | 下方提示不完善 | CH-025/026/017 | `layout.rs:252`(上下文键位提示)/`:272`(连接/会话/档位/follow/行数/模型/spinner) | — | A/B: footer 与 status | **PASS** |
| 6 | 危险键位 | SH-026、PR-015、SS-043/044 | `app.rs:211`(Ctrl-C 忙=中断/有输入=清空/空双击退)/`:234`(Esc 永不退)/`:255`(中断)；`layout.rs:517` 键路由 | F42_P13/… | A: 全绿 rc=0 | **PASS** |
| 7 | 会话管理 | DG-090/092/098 | `client.rs:201`(list)；`command.rs:201`(/new,/sessions,/switch)；`app.rs:279/315/343`；切换重置 timeline/scroll/input | — | C: 三命令 | **PASS** |
| 8 | 错误/中断 | SH-056、SV-016、SS-045/048/049 | `event_adapter` error→错误行+toast；`transcript.rs:299` interrupted；`app.rs:255` 中断 | — | A/B: 中断/错误行 | **PARTIAL**（retry 弹窗 BLOCKED(Phase2)） |

**额外关键修复（GN-004 发现）**：真实帧 `message.assistant`(全量 text) + `part.text` + `session.next.text.delta`(cumulative) 叠加导致同一回复渲染两遍。修法：assistant 信封走 settle；delta 优先用 cumulative `text` 做 settle（幂等）；`ensure_part` 把匿名 part 采纳为 keyed part（一处块）。回归用例 `real_frame_set_renders_reply_once`（真帧序列，`F42_DUP_RED` 可红，绿=恰好 1 次）。

**会话隔离**：`event_adapter.rs:86` accept 过滤 + `:287` frame_session_id；仅当前会话内容入转写、终生命周期喂侧栏；`content_filtered_to_current_session`（`F42_FILTER_RED` 可红）。

## 五、P0 缺口 69 条逐条状态（INVENTORY id）

> DONE=已修；PARTIAL=部分/简化；NOT=本轮未做；BLOCKED(Phase2)=依赖 F702 数据面。

| id | 状态 | 备注 |
|---|---|---|
| SH-002 | PARTIAL | busy spinner+耗时；无「启动加载态 500ms 淡出」专用 |
| SH-007 | NOT | 无 Home 路由（Logo+输入） |
| SH-010 | NOT | 无 Home 可返回 |
| SH-019 | NOT | 无 keymap 模式栈（键位按上下文分派，非模式栈） |
| SH-020 | NOT | 无 leader 键 |
| SH-024 | DONE | 光标插入/删除/左右/行首尾/Ctrl-J 换行/历史 |
| SH-026 | DONE | Esc 不退；Ctrl-C 空输入双击才退 |
| SH-027 | NOT | 无命令面板 |
| SH-031 | NOT | 无 which-key |
| SH-056 | DONE | session.error → 错误行+右上 toast |
| SV-006 | NOT | 无用户竖线/agent 配色 |
| SV-013 | PARTIAL | part 分型分组；未知 kind 降级 |
| SV-014 | PARTIAL | ▣ model·mode·interrupted 摘要（时长未测） |
| SV-015 | DONE | interrupted 标记 |
| SV-016 | PARTIAL | 错误以 ✗ 行呈现（无红框块/配色） |
| SV-018 | PARTIAL | 增量同块增长；无 markdown 渲染 |
| SV-019 | PARTIAL | reasoning 同块；无 md code |
| SV-020 | DONE | delta 原地聚合 |
| SV-023 | PARTIAL | 通用工具块（名/state/输出）；非按 tool 专用 |
| SV-025 | PARTIAL | 工具 state 可见；无 pending 动画 |
| SV-035 | NOT | 无 diff |
| SV-055 | DONE | 鼠标滚轮（3 行/刻度） |
| SV-060 | NOT | 无鼠标选择保护 |
| SV-070 | PARTIAL | /switch 不存在给提示；无回 home |
| SS-006 | NOT | 无两阶段引导 |
| SS-011 | NOT | 会话删除事件未处理 |
| SS-013 | BLOCKED(Phase2) | 历史水合（GET messages）未接 |
| SS-015 | PARTIAL | busy/idle 事件驱动；无落库 |
| SS-016 | PARTIAL | working/idle 派生；无 compacting |
| SS-021 | BLOCKED(Phase2) | 水合去重 |
| SS-022 | BLOCKED(Phase2) | 空历史不覆盖 |
| SS-023 | BLOCKED(Phase2) | 实时优先 |
| SS-028 | DONE | 消息就地聚合/结算 |
| SS-033 | DONE | 累积增量上屏 |
| SS-034 | DONE | part 全量结算替换 |
| SS-043 | PARTIAL | Esc 即中断（无双击门） |
| SS-044 | PARTIAL | toast「已请求中断」+interrupted；无首按文案切换 |
| SS-045 | DONE | interrupted 标记 |
| SS-048 | PARTIAL | 错误行（无红框） |
| SS-049 | BLOCKED(Phase2) | retry 状态/弹窗 |
| PR-002 | DONE | 光标处插入 |
| PR-003 | DONE | 光标左右 |
| PR-006 | DONE | Delete@光标 |
| PR-007 | DONE | Ctrl-J/Shift+Enter 换行 |
| PR-015 | DONE | Ctrl-C 清空非空输入 |
| PR-037 | DONE | Ctrl-P 上翻历史 |
| PR-038 | DONE | Ctrl-N 下翻历史 |
| PR-052 | PARTIAL(platform) | IME 状态机在；键循环未产 preedit（ConPTY 平台限） |
| PR-056 | NOT | 无 `/` 补全弹窗（仅提交解析） |
| PR-057 | NOT | 无 `@` 补全 |
| DG-050 | PARTIAL | pending 裁决框（单答一次）；无多选/tab |
| DG-070 | DONE | 右上 toast，5s，新替旧 |
| DG-090 | DONE | /sessions 列表（编号/当前）；未按日期分组 |
| DG-092 | DONE | /switch 跳转 |
| DG-098 | DONE | /new 新建并切换 |
| DG-120 | BLOCKED(Phase2) | 模型选择（列表未接） |
| CH-001 | DONE | 自适应 20–42 列、满高 |
| CH-002 | DONE | 宽≥100 自动；无 subagent 区分 |
| CH-003 | DONE | Ctrl-B 三态（自动/显/隐） |
| CH-005 | PARTIAL | Ctrl+↑↓ 独立滚动；无主题色滚动条 |
| CH-010 | BLOCKED(Phase2) | token/占用/花费 |
| CH-014 | NOT | 无 modified files |
| CH-017 | PARTIAL | 状态栏含 mode/会话/follow/行数/连接/模型；无 cwd/分支 |
| CH-019 | BLOCKED(Phase2) | LSP |
| CH-020 | BLOCKED(Phase2) | MCP |
| CH-024 | NOT | 无 subagent Parent/Prev/Next |
| CH-025 | DONE | composer idle 键位/用量提示 |
| CH-026 | DONE | busy spinner+Esc；retry 无 |
| CH-052 | NOT | 无终端标题设置 |

**合计**：DONE 26 · PARTIAL 18 · BLOCKED(Phase2) 9 · NOT 16 = 69。

## 六、B2/B3 进度

- 已做（顺带）：part 分型（user/assistant/reasoning/tool/error）、工具块、interrupted、toast、会话列表模态、/new /switch、侧栏截断/空态、摘要行。
- 未做：markdown/code/diff/语法高亮、权限全量对话框、提问多选、命令面板/leader/which-key、`/`与`@` 补全、主题、遥测(LSP/MCP/token/花费)、通知、fork/timeline/revert/export、Home 路由、启动加载态、终端标题、modified files、retry UI、模型选择。
- BLOCKED(Phase2)：历史水合、模型/agent 列表、token/cost、LSP/MCP、retry 生产、permission/question 真实生产、IME 平台。

## 七、回归

- `cargo test` 151/151；phase1 旧快照（CJK 换行、虚拟滚动、follow、paste、决策键、集群树、深链、surface）仍全绿。
- 未触碰 `public/`、其他模块、cherry、`current-note.md`；`Cargo.toml`/`src/main.rs` 未改（无新依赖）。

## 八、下游 task_id 台账（逐字）

| 节点 | 类型 | task_id | 用途 |
|---|---|---|---|
| GN-004 复核 | GN-004 | `ses_de8b86a01ffe1VCvnYIHOl4GG6` | 独立核验 B0/B1（发现重复渲染 + 悬空引用） |

> 未派写叶：全改动在**单一 Rust 编译单元**（一个 bin crate）内，模块间共享编译与 `app.rs/layout.rs` 单写装配面——并发写叶会互相打断构建。故由实施中层串行集成，独立核对外置给 GN-004（如上）。

## 九、诚实边界

1. **B2/B3 未完成**；本报告只主张 B0/B1「可用」。
2. **无配色/富文本**：纯文本（ratatui 默认样式），"能用不精美"。
3. **历史水合 / 模型列表 / token / LSP / MCP / retry / permission·question 真实生产** = BLOCKED(Phase2)。
4. 跨会话隔离仅在**单 TUI + 共享桥**下实证（B 抓屏无他路污染）；未做「两 TUI 并发、只看各自」的独立隔离驱证。
5. ConPTY 抓屏是**拍平流**，CJK 需去 ANSI 后连续；行数数字判据不可靠（用 token/状态词）。
6. IME preedit 未接线（平台限制）；只验证最终 CJK 字符。
7. GN-004 初审曾判「重复渲染未披露」；**已修复并用真帧 RED 用例闭环**，报告如实保留该过程。

## 十、一句话：现在能不能给人类试？

**可以试**：`target/release/eureka-tui.exe --bridge http://127.0.0.1:8770` —— 流式/自动刷新/滚轮+键滚动/右栏/上下文底栏/安全键/会话管理均已真机 PASS，151 单测绿；但**配色、markdown/diff、命令面板/补全、历史水合、token/LSP/MCP、retry** 等 B2/B3 未做，属「能用但不精美」。
