# P1.2 VERDICT — 渲染核心（分区布局 / 流式 transcript / 虚拟滚动 / CJK 宽度）

- 判据：**FC1**（`spec.md §六`：Rust TUI 构建 + 连桥流式（对话/工具/thinking、**CJK 宽度**）；FC1 横切 P1.0/P1.1/P1.2）
- 三值（**本叶贡献项 = FC1 的“CJK 宽度快照”一项**）：**已闭合**
- 三值（**FC1 整体**）：**未闭合**（尚缺 P1.1 的固定帧回放这一支）
- 时间：2026-11-26

## 1. 边界与交付物

- 写面（严格）：仅 `src/ui/{layout,transcript,scroll,cjk}.rs`（含 `#[cfg(test)]`）+ `test_reports/f42/phase1/p1_2/**`。
- 未触碰：`src/main.rs` / `src/app.rs` / `Cargo.toml`（冻结）；`src/ui/{mod,cluster_tree,composer,command,modal}.rs`（属 P1.3）；`bridge/ surface/ decision/ glue/`（属其他叶）。
- 公共接口保持：
  - `ViewState { title, transcript, scroll, cluster }` + `Default`（4 字段类型未变）。
  - `ui::layout::run_terminal(&mut crate::app::App) -> Result<(), String>`。
  - `Transcript`：`Default` / `push_text(&mut self,&str)` / `len` / `is_empty`。
  - `ScrollState`：`Default`。
  - `ui::scroll::tick(&mut crate::ui::layout::ViewState)`。
  - `ui::cjk::display_width(&str)->usize`。
- 新增可测纯渲染函数：`ui::layout::render_ui(frame: &mut ratatui::Frame, view: &ViewState)`。
- **不引入新依赖**（ratatui 0.30.2 / crossterm 0.29.0 / unicode-width 0.2.3 已在冻结 Cargo）。

## 2. 命令与结果

构建隔离：`$env:CARGO_TARGET_DIR="target\leaf_p12"`，dev profile。

| 项 | 命令 | 结果 |
|---|---|---|
| GREEN（全量） | `cargo test` | `test result: ok. 44 passed; 0 failed`（含本叶 20 项 + 兄弟叶既有项） |
| RED（反事实） | `$env:P12_RED="1"; cargo test snapshot_red_first` | `FAILED. 0 passed; 1 failed`，`CARGO_EXIT=101` |

- 本叶测试覆盖：`cjk`（4）/ `transcript`（5）/ `scroll`（5）/ `layout`（6，含 RED 门 + 快照 + 虚拟滚动 + follow + 微面积不崩）。
- 证据：`green_run.log`、`red_run.log`。

## 3. 红先证（两跑制，同一判据能红）

- 判据载体：`ui::layout::tests::snapshot_red_first`（确定性 `TestBackend` 快照）。
- **RED**：置 `P12_RED=1` 时期望一个反事实子串 `"错误快照EXPECTED"`，实际缓冲区含真实 `你好世界`（换行成 `你好世`/`界`）而不含该反事实串 → `panicked: expected "错误快照EXPECTED" ... got: ...你好世...`，`CARGO_EXIT=101`（见 `red_run.log`）。
- **GREEN**：不置 `P12_RED` 时正向断言缓冲区**包含** `"你好世界"` → 通过（见 `green_run.log` 中 `snapshot_red_first ... ok`）。
- 结论：判据非恒真（能红），两跑成立。

## 4. 实现要点（对照 spec §八 P1.2 / topology 行 P1.2）

- **分区布局**：`render_ui` 竖向 `Layout`＝主 transcript 区（`Block::bordered`，title=view.title）+ 状态栏（1 行：模式/offset/行数/集群数/键位提示）。
- **流式 transcript**：`Transcript` 追加逻辑行（`push_text`，P1.1 event adapter 即调此口）；渲染期按宽度投影为显示行，不修改历史。
- **虚拟滚动**：`render_ui` 仅渲染可视窗口——follow 模式 `tail_window` 自尾部反向取足高度行（O(可视)）；手动模式 `window(offset,..)` 取 offset 起窗口。**不整段历史每帧重排**。`scroll::tick` 每帧仅做 offset 夹取（不遍历历史）。
- **CJK 宽度**：`cjk::display_width` 用 unicode-width；`cjk::wrap_text` 按显示列换行（宽字符不跨行拆分、超宽单字不丢弃、`\n` 强制换行）。快照断言验证 `你好世界` 在宽 4 内层列时换行为 `你好`/`世界`。
- **真实终端循环**：`run_terminal` 执行 raw mode + alternate screen + `Terminal::new(CrosstermBackend)` + 事件循环（draw→`app.tick()`→100ms poll）；键位 `q/Esc` 退出、`↑↓/j/k` 滚动、`PgUp/PgDn` 翻页、`g/G` 到顶/到底(follow)；退出/错误均**无条件恢复**终端（disable_raw_mode + LeaveAlternateScreen + Show cursor）。

## 5. opencode TUI pin（结论）

见 `OPENCODE_TUI_PIN.md`：`@opencode-ai/tui` **v1.18.11**，参考仓库 commit `1882c33827cf0ce5c948b69ab5a87ed8f6790cf8`（branch `dev`，2026-08-02）。语义参照=通用交互/分区/滚动/CJK；**排除其 IDE 特性**（编辑器/diff/文件树/PTY）。

## 6. 通道 B（MDLT）— 当前不可判定

- 原因（三项同时不满足，未进入被测路径）：① 8770 桥未运行；② `f42.p12` manifest 未登记（`mdlt-machinery` 注册表无该 recipe）；③ 无人类终端可供注入（本叶在无人终端环境执行，且**禁止真跑交互式 `run_terminal` 以免挂起**）。
- 故按 `rules-MDLT.md` 记 **`BLOCKED`（当前不可判定）**，**不得**写产品红/绿。`run_terminal` 已实现但**未经真实终端活测**——留待 Phase1 整合期由组级 lead 在有桥+终端时随 FC1 整体验收。

## 7. 诚实边界

- 交互式 `run_terminal` 未在真实终端跑过（避免挂起）；其正确性目前只由**编译通过 + 纯 `render_ui` 确定性快照**背书，属“构件级”取证，非端到端活测。
- 快照断言的行提取需**宽度感知**（ratatui 为宽字符占两格：头格存字形、尾格为空）；测试 `row()` 已按显示宽度跨过尾格，否则会出现伪负。
- `ScrollState.offset` 语义＝**逻辑行**粒度（非显示行）；CJK 逻辑行可折多显示行，属已声明的设计取舍。
- 执行期曾遇兄弟叶（P1.1 `src/bridge/client.rs`）**半成品编译错误**（E0499），按纪律等待+重试后其修复，本叶未改其文件。
- 状态栏为最小实现（计数/模式/键位提示），非最终视觉；主题/更丰富面板属后续叶/阶段。

## 8. 证据文件

- `green_run.log`、`red_run.log`、`OPENCODE_TUI_PIN.md`、本 `VERDICT.md`。
- 源码：`modules/模块16_TUI终端面/src/ui/{layout,transcript,scroll,cjk}.rs`。
- 构建目录：`modules/模块16_TUI终端面/target/leaf_p12/`（隔离，不入库）。

## FINAL closure-package block (2026-11-26)
- judgement: FC1
- three_value: NOT_CLOSED
- key_command: cargo test ; conpty scroll probe (V3)
- red_first: snapshot red-first (p1_2/red_run.log, p1_2/green_run.log)
- evidence: p1_2/VERDICT.md ; p1_2/OPENCODE_TUI_PIN.md ; p1_2/green_run.log ; p1_2/red_run.log ; _LIVE/evidence/V3_scroll.json ; _LIVE/evidence/V3_scroll_rejudge.json
- residual/unproven: R2 manual-mode follow-latest not directly observed (test-observation limit -> UNDECIDABLE)
- NOTE: closure = human ruling + G2; NOT a closure declaration.
