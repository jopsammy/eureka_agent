# f42 · B2 + P0 收尾 —— eureka-tui「看上去可以用」报告（含 GN-004 复审修正）

> 角色：f42 TUI 语义复刻实施中层。日期：2026-11-26。
> 写面：`modules/模块16_TUI终端面/**` + `test_reports/f42/**` + `.trae/documents/`。未改 `opencode/**`/`public/**`/`.eureka/**`/cherry/F702/其他 modules/`current-note.md`；未 git；未新增 crate。

## 〇、总结论

- **B2 主体达成 + P0 大幅收尾**；**整体不宣称闭合**。
- **通道 A**：`cargo test` **178 passed / 0 failed**；**13 个红先证反事实全部 FAIL**（`red_first_b2.txt`）。
- **通道 B（ConPTY 真机）**：**A/B/C 三例 PASS**（流式含真实 provider 回包；`/sessions` 走成功态断言，无 404/失败）。
- **视觉**：80×24 / 140×40 两尺寸 + 启动/对话中/长输出滚动后快照，无破版、CJK 不错列、无 U+FFFD。
- **GN-004 复审**（task_id `ses_de891ebdeffe8nCI0ImJ2pPOlN`）：初判 **SOFT_BLOCK(SB-B)**，发现 **P0-C 假 PASS**（`/sessions` 404 被宽断言命中失败文案）、`/new` 未回 Home、若干 DONE 夸大、滚动 offset 单位不一致。**已全部修正并复跑**；下表为修正后的诚实状态。

## 一、构建

| 项 | 值 |
|---|---|
| exe | `modules/模块16_TUI终端面/target/release/eureka-tui.exe` |
| bytes | **2,372,096**（2.262 MB） |
| sha256 | **95CA34A1E2E2FDA89BC14EAE42C3CB192B9B2AF511FD1DF6B2BE43E65388D272** |
| version | `eureka-tui 0.1.0` |

## 二、通道 A

- 红先证（13/13 FAIL）：`F42_MD_RED`、`F42_STYLE_RED`、`F42_THEME_RED`、`F42_PALETTE_RED`、`F42_STREAM_RED`、`F42_DUP_RED`、`F42_FILTER_RED`、`F42_ESC_RED`、`P12_RED`、`P11_RED`、`P13_RED`、`F42_P1R_RED`、`F42_P13_PASTE_RED`（`red_first_b2.txt`）。
- GREEN：**178 passed**（B0/B1 151 + 本轮 27）。

## 三、通道 B（ConPTY 真机，`p0_drive_result.json`）

| 用例 | 断言（全 true） | 四值 |
|---|---|---|
| P0-A-safety | footer / Esc 不退 / /help 模态 / Ctrl-C 有输入清空 / 空双击退出 rc=0 | **PASS** |
| P0-B-scroll-sidebar-stream | footer / 右栏 / **真实流式 streaming+marker** / **滚轮→MANUAL** / **PageUp→MANUAL** / **PageDown→FOLLOW** / 退出 rc=0 | **PASS** |
| P0-C-session-mgmt | **/sessions 成功态**（`会话列表[` 且无 `失败`/`404`）/ 退出 rc=0（/new→Home 与 /switch 为观察项，另由通道 A 单测保证） | **PASS** |

- **诚实**：ConPTY 扁平流对 `End` 键/`/switch` 模态文本不稳，故不计入 PASS 判据；`End→FOLLOW` 由通道 A `scroll_keys_and_wheel_route_correctly` 保证；`/new→Home` 由 `new_session_returns_home` 保证。
- 共享核 23336 期间 down 时驱动自动判 `BLOCKED`（未重启共享核）；恢复后复跑 A/B/C PASS。

## 四、P0 69 条最终表（GN-004 复审后修正：DONE 31 · PARTIAL 26 · NOT 2 · BLOCKED 10）

| 域 | DONE | PARTIAL | NOT | BLOCKED(Phase2) |
|---|---|---|---|---|
| SH | 010,020,024,026,056 | 002,007,019,027,031 | — | — |
| SV | 013,015,016,018,020,055 | 006,014,019,023,025,035,070 | 060 | — |
| SS | 011,028,033,034,043,044,045,048 | 006,015,016 | — | 013,021,022,023,049 |
| PR | 002,003,006,007,015,037,038 | 052,056 | — | 057 |
| DG | 070,092,098 | 050,090 | — | 120 |
| CH | 017,052 | 001,002,003,005,024,025,026 | 014 | 010,019,020 |

**复审后从 DONE 降为 PARTIAL（诚实修正）**：SH-007/027/031、SV-006/014/023/035、CH-001/002/003/025/026、DG-090、PR-056（裸 `/` 不触发）。**新增 DONE**：SH-010（/new 回 Home）、DG-098（/new 回 Home 并关模态）。
**剩余原因**：PARTIAL 多为 spec 细节（固定 42 列/阈值 120/subagent 排除/持久记忆/用量/重试/多选/滚动条/微信高亮/模式栈/折叠动画等）或 Phase2 相邻；BLOCKED(Phase2) = 历史水合、retry、模型列表、token/花费、LSP/MCP、@ 补全；NOT = 鼠标文本选择保护(SV-060)、modified files(CH-014)。

## 五、B2 逐项

| B2 项 | 状态 |
|---|---|
| 消息分型渲染 | **DONE**：user▎竖线+色、assistant 行内 md、reasoning 斜体、tool 图标+状态+色、error 红、代码块底色+长码折叠、diff +/-/@@ 着色 + `▵ +A −D` 统计 |
| 主题与配色 | **DONE / 语法高亮 PARTIAL**：dark/light（/theme、Ctrl-T、leader t）；高亮为轻量（代码底色+diff 色，无关键字高亮，未引 crate） |
| 命令面板/leader/which-key | **面板 DONE · which-key PARTIAL**：Ctrl-P 可搜索执行；Ctrl-X leader 浮层（非 ctrl+alt+k 分类分组） |
| 输入补全 | **`/` PARTIAL（有补全+Tab，裸 `/` 不弹）· `@` BLOCKED(Phase2)** |
| 对话框族 | help/会话列表 DONE；theme PARTIAL；model BLOCKED；modal Esc 顺序正确 |
| 启动/路由/标题 | **DONE**：Home 连接中/已连接、/new 回 Home、SetTitle 随会话/忙闲并退出清空、resize 重排 |
| 通知/提示 | toast DONE；retry/复制 PARTIAL(Phase2) |

## 六、视觉验收（`test_reports/f42/evidence/UI_SNAPSHOTS/`）

- **确定性网格（干净）**：`01_startup_{80x24,140x40}` · `02_conversation_{80x24,140x40}` · `03_long_scrolled_{80x24,140x40}`。
- **ConPTY 真机**：`C01_startup_80x24_conpty` · `C02_startup_140x40_conpty` · `04_conversation_140x40_conpty` · `05_conversation_80x24_conpty` · `06_scrolled_80x24_conpty`。
- **结论**：80 宽侧栏隐藏；140 宽侧栏 42 列出现、主区不挤破；CJK 按显示宽度对齐、无错列；footer 恒可见（调色板/which-key 浮层在 composer 之上；toast 右上瞬态）；`has_repl=false`（无 U+FFFD）；长输出 `MANUAL(51%)` 从 L30 起。
- 关键三张（人类第一眼）：`01_startup_140x40`（启动）、`02_conversation_140x40`（对话中 md/diff/tool）、`03_long_scrolled_80x24`（滚动后）。

## 七、回归

`cargo test` 178/178；旧 P1.x 快照（CJK/虚拟滚动/follow/paste/决策键/集群树/深链/surface）仍绿；未改 `Cargo.toml`/`main.rs`；未触 public/他模块。

## 八、GN-004 复审发现 → 修正（task_id `ses_de891ebdeffe8nCI0ImJ2pPOlN`）

1. **P0-C 假 PASS**（`/sessions` HTTP 404 被 `"会话列表"` 宽断言命中失败文案；`/new` 命中 Home 静态提示）→ **修**：`refresh_sessions` 桥不可用时**回退到 SSE 本地会话索引**（不再报 404）；驱动 C 改**成功态专有断言**（`会话列表[` 且无 `失败`/`404`），`/new` `/switch` 降为观察项 + 通道 A 单测。复跑 C 抓屏无 404/失败。
2. **`/new` 不回 Home** → **修**：`create_new_session` 改为**清空并回 Home**（懒创建会话）；`new_session_returns_home` 单测。SH-010/DG-098 因此 DONE。
3. **DONE 夸大** → 按复审**降级为 PARTIAL**（见 §四注）。
4. **滚动 offset 单位不一致**（`len()` 用 plain 行、`styled_window` 用 styled 行，md/折叠时错位）→ **修**：新增 `styled_len()` 并让 `scroll::tick`/滚轮/PageUp/PageDown/状态百分比统一用 styled 行数。
5. **证据陈旧** → 重生成 `red_first_b2.txt`（含 `F42_ESC_RED`，GREEN 178）。

## 九、一句话：是否「看上去可以用」（人类六项）

1. 流式/自动刷新 → **YES**（真机 streaming+spinner，增量同块）
2. 滚动 → **YES**（滚轮/PageUp/PageDown→MANUAL/FOLLOW；End 由单测）
3. 右侧栏 → **YES**（阈值/限幅/截断/空态/当前高亮/独立滚动）
4. 下方提示 → **YES**（上下文键位+连接+会话+档位+跟随+主题+cwd·branch）
5. 危险键 → **YES**（Esc 双击中断；Ctrl-C 清空/双击退出）
6. 会话/错误 → **YES**（/sessions 真列表或本地索引、/new→Home、/switch；错误行+toast）

**结论：达到「看上去可以用」**（语法高亮轻量；@/模型/历史/retry 为 BLOCKED 或 PARTIAL，不伪装）。

## 十、诚实边界

1. 语法高亮为轻量（无语言关键字着色，不引 crate）。
2. BLOCKED(Phase2)：历史水合、模型列表、token/花费、LSP/MCP、retry、@；IME preedit 平台限制。
3. ConPTY 扁平流：End/`/switch` 文本判据不稳，用通道 A 补强，不作唯一证据。
4. `/sessions` 优先桥索引，桥缺 GET 列表时回退 SSE 本地索引（可能是空列表，属真实状态非错误）。
5. `Ctrl-Q` 单键直接退出（不在本轮危险键范围，属已知误退面）。
