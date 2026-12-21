# 叶 R Round2 证据 — Rust 侧 K1 宽度一致 + normalize_visible

日期：2026-12-18；续接 task_id：`ses_d7aac5460ffe254W4V8FozXa3l`（同叶 R）。
输入复核：`test_reports/tui_render_order_20261218/verify_REND.md`（FAIL；§1.3/§1.4/§2.2/§4）。
共享语料：`test_reports/tui_render_order_20261218/round2/corpus.tsv`（231 case）。
不宣称全局闭合；仅本叶 Rust 侧收口。

## 1. 根因确认 / 修复摘要

- **宽度函数与 ratatui `CellWidth` 不一致（确认）**：`cjk::grapheme_width` 原为 `UnicodeWidthStr::width(grapheme)`，但 ratatui-core 0.1.2 `str::cell_width` 对每个 `U+FF9E/U+FF9F` 额外 `+1`。已改为 `UnicodeWidthStr::width(grapheme) + count(U+FF9E/U+FF9F)`。
  - 实测 raw `ｶﾞ`: `grapheme_width=3`、`display_width=3`，与 ratatui `CellWidth::cell_width("ｶﾞ")=3` 一致；`ﾞ` 单字宽 2；`ｶﾞX` 宽 4。
  - `display_width`/`char_width`/`wrap_text`/`truncate_display` 及 transcript/markdown/layout 消费同步（`char_width` 控制字符仍为 0）。
- **半角片假名渲染丢字（确认）**：`ｶﾞX` 在 3 列视口下 ratatui raw 需 4 列而丢弃 `X`。现在可见渲染流经 `normalize_visible` 将 `ｶﾞ` 合成为 `ガ`（宽 2），`ｶﾞX → ガX`（宽 3）；新增 width-3 TestBackend 与 40 列真实 `render_ui` 边界测试均断言 `X` 不丢。
- **文字默认 emoji + 肤色 / base+VS16+modifier（确认）**：`normalize_visible` 剥离紧跟肤色修饰符的 `U+FE0F`，`✌️🏽→✌🏽`、`☝️🏽→☝🏽`、`🕵️🏽‍♂️→🕵🏽‍♂️`、`🕴️🏽→🕴🏽`；规范化后宽 2。
- **VS15/FE00–FE0E（确认）**：剥离 `U+FE00..=U+FE0E`（保留 `FE0F`）；`⌚︎→⌚`（宽 2）、`‘︁→‘`（宽 1）。
- **组合符 + VS16**：`❤́️`/`⚠́️` 经 corpus 核对：Rust/ratatui/unicode-width 宽 1；当前叶 X provider 已含 `ST_TEXT_BLOCKED` 语义且 emitted provider 对照 0 mismatch（vs16 类 32/32），故 **不** 在 Rust 侧剥离 FE0F（保留原语义）。
- **规范化接入**：所有可见文本渲染路径经过 `normalize_visible`：
  - `cjk::sanitize_line`/`wrap_text`/`truncate_display`；
  - `transcript`：plain `logical_rows` 行、styled 动态行（tool/aggregate/error/meta/summary）、`wrap_styled` 每 span、search query；
  - `markdown`：`render_block_width` 输入与 `fit_cell`；
  - `layout`：`clip`/`short_id`/`fit_badge`/`composer_cursor`、`transcript_title`/`hint_text`/`status_line`（span 级）、home tier、sidebar cluster labels（经 clip）、composer 文本、pending body、info/confirm/list modal、palette、whichkey、toast；`wrap_text` 路径（too_small/modal）经 cjk 规范化。
  - 宽度计算使用同一规范化后字符串（clip/fit_cell/truncate/wrap_text 先规范化再量宽/折行；layout 动态文本在构造时规范化）。

## 2. `normalize_visible` 规则清单（纯函数，幂等）

1. 剥离 `U+FE00..=U+FE0E`（含 VS15/FE01 等），保留 `U+FE0F`。
2. 剥离紧跟肤色修饰符 `U+1F3FB..=U+1F3FF` 之前的 `U+FE0F`（连续多个也剥离）。
3. 半角片假名 + `U+FF9E/U+FF9F` 合成全角浊音/半浊音假名（定义映射：ｳﾞ→ヴ、ｶﾞ→ガ… ｻﾞ→ザ… ﾀﾞ→ダ… ﾊﾞ→バ… ﾊﾟ→パ… ﾜﾞ→ヷ、ｦﾞ→ヺ）。
4. 无可合成目标的配对（如 `ﾝﾞ`、`Aﾞ`）保留基字并丢弃标记；孤立 `U+FF9E/U+FF9F` 直接丢弃。
- 未改写：Khmer coeng、`U+17D8`、跨 grapheme 连字、组合符+VS16（见残余）。

## 3. 改动文件（本轮）

- `modules/模块16_TUI终端面/src/ui/cjk.rs`：宽度对齐 ratatui `CellWidth`；新增 `needs_normalize`/`normalize_visible`；`sanitize_line`/`truncate_display`/`wrap_text` 接入规范化；新增 8 个测试（raw 半角宽、三类规范化、幂等、combining vs16、sanitize、wrap/truncate）。
- `modules/模块16_TUI终端面/src/ui/transcript.rs`：`logical_rows`/styled 动态行/`tool_param_summary`/`wrap_styled`/search query 规范化；新增 2 个测试；更新既有 `wrap_styled_keeps_graphemes_intact_and_fits_width_red_first` 断言为规范化后字素（理由：渲染边界现在剥离 FE0E；未删覆盖）。
- `modules/模块16_TUI终端面/src/ui/markdown.rs`：`render_block_width`/`fit_cell` 规范化；新增 1 个测试。
- `modules/模块16_TUI终端面/src/ui/layout.rs`：可见文本路径规范化 + composer 光标/宽度经规范化；新增 5 个测试（width-3 TestBackend、40 列真实 render_ui、layout helpers、sidebar cluster label、composer cursor）。
- 未改 Cargo.toml/lock（直接用已有 `unicode-segmentation`/`unicode-width`/`ratatui`）；未改 app.rs/cluster_tree.rs/scroll.rs/bridge/cherry/readmodel/保护面；未 git commit。
- 仅更新既有 cjk 测试 `wrap_text_keeps_grapheme_clusters_intact_red_first` 的期望为 `normalize_visible(g)`（理由同上：wrap_text 现为规范化输出；仍覆盖原 corpus 全部簇）。

## 4. 红→绿与全量测试

命令：`cargo test --offline --manifest-path "modules/模块16_TUI终端面/Cargo.toml"`（timeout ≤5min，单次 ~5s）。

- 基线（改前全量）：`00_baseline_before_round2.log` — **648 passed; 0 failed; 1 ignored**（任务描述基线 641；本轮实测起点已被其他叶补测至 648，如实记录）。
- RED（新增测试加入、实现未改/stub）：`10_red_before_fix.log` — **650 passed; 12 failed; 1 ignored**（失败：半角宽 1、normalize 半角/VS15/VS16-skin/sanitize/wrap-truncate 共 6、layout 3、markdown 1、transcript 2；idempotent/composer_cursor 在旧行为下恰好通过）。
- GREEN（全量）：`20_green_after_fix.log` — **664 passed; 0 failed; 1 ignored**（基线 648 + 本轮 16 个新增测试；无 perf 抖动）。
- 更新断言理由：`cjk::wrap_text_keeps_grapheme_clusters_intact_red_first` 与 `transcript::wrap_styled_keeps_graphemes_intact_and_fits_width_red_first` 原期望保留 raw `❤︎`；按新契约 `wrap_text`/`wrap_styled` 输出规范化文本（`❤︎→❤`），断言改为 `normalize_visible(g)` 后逐簇/宽度校验，覆盖未减少。

## 5. corpus 量化（231 例）

探针：`%TEMP%\opencode\round2_R\probe.rs` + `run_probe.py`（`#[path]` include 仓库 `cjk.rs`；离线链接 debug rlibs `ratatui_core`/`unicode_width`/`unicode_segmentation`；不提交仓库）。
输出：`test_reports/tui_render_order_20261218/round2/rust_emitted.json`（schema `tui_render_round2_rust_emitted/v1`；含 `id/category/raw_hex/raw/emitted/emitted_hex/raw_graphemes/raw_grapheme_widths/raw_ratatui_grapheme_widths/raw_unicode_width_sum/raw_layout_width/raw_ratatui_width/emitted_graphemes/emitted_grapheme_widths/emitted_ratatui_grapheme_widths/emitted_unicode_width_sum/emitted_display_width/emitted_ratatui_width/changed_by_normalization/mismatches` 及 summary）。日志：`rust_emitted_probe.log`。

探针断言结果（raw / emitted 分开）：
- `total_cases: 231`
- **raw**：`raw_cases_cjk_vs_ratatui_mismatch = 0`；`raw_cases_cjk_vs_unicode_width_mismatch = 11`（半角片假名标记项：raw 按 ratatui +1 后与旧 `unicode-width` 逐 grapheme 不同）。
- **emitted**：`emitted_cases_cjk_vs_ratatui_mismatch = 0`；`emitted_cases_cjk_vs_unicode_width_mismatch = 0`；`changed_cases = 49`（分类：fevar 8、kana 10、mixed 2、realistic 11、skin_tone 2、vs15 15、zwj 1）。
- **realistic**：26 例，changed 11，`realistic_emitted_mismatch = 0`（全部 raw→emitted 宽与 ratatui/provider 一致）。
- 自查：emitted 中无 `FE00..FE0E`、无 `FF9E/FF9F`、无 `FE0F` 紧邻肤色修饰符。

**当前叶 X provider 只读对照**（`check_emitted_provider.mts`，通过 cherry `tsx.cmd` import `xtermUnicodeProvider.ts`，不修改 Cherry；日志 `emitted_provider_check.log`）：
- emitted 231 例：`emitted_cursor_mismatches = 5`（`emitted_nominal_mismatches = 5`）；**realistic 26/26 一致**。
- 5 例残余：`bejyal`、`bejyal_a`、`bejyal_ctx`、`bejyal_pair`（U+17D8，Rust/ratatui 3 vs xterm 上限 2，4 例）；`zwj_grin_sun_text`（`😀‍☀`，malformed ZWJ+text-presentation ☀；Rust/ratatui/unicode-width 3 vs 当前 provider cursor 2，1 例）。
- `khmer` 仅上述 4 例 bejyal 不一致；coeng 例当前 provider 已与 Rust 一致（0 mismatch）。`vs16` 类 32/32 一致（含 `❤́️`/`⚠́️`）。`ligature` 类 layout/provider 0 mismatch。

## 6. 残余 / 未闭合（逐条）

1. **U+17D8（bejyal，4 例）**：Rust/ratatui 宽 3，xterm `UnicodeCharWidth` 值域 0..2 钳为 2；保留原文（不替换/不丢失），属可接受残余。
2. **malformed ZWJ + text-presentation emoji `😀‍☀`（1 例，zwj 类）**：Rust/ratatui/unicode-width 宽 3，当前叶 X provider cursor=2；未做有损规范化（保留原文）；`realistic` 不受影响；如 lead 要求可考虑 Rust 剥离无效 ZWJ 或由叶 X 状态机对齐 unicode-width。
3. **跨 grapheme 连字（ligature 19 例）**：整串 `UnicodeWidthStr::width` 可小于逐 grapheme 求和，但 TUI 布局/ratatui/provider 均逐 grapheme 相加（emitted provider 对照 0 mismatch）；保留原文，登记为可接受残余（失效条件：未来任何路径改用整串宽度）。
4. **Khmer coeng**：Rust/ratatui 宽 1，当前叶 X provider 已对齐（emitted provider 0 mismatch）；若 X 回退/换实现需复核。
5. **物理终端/完整 xterm 活测**未执行（本叶禁止真实 GUI/TUI 手工活测）；`emitted_provider_check.log` 为 provider 模拟器只读对照，非真实终端。
6. `cluster_tree::render_lines_limited` fits 分支仍返回原始 label（本叶本轮禁改 cluster_tree.rs）；实际 TUI 侧栏渲染走 `layout::render_sidebar` → `clip`（已规范化）并有测试覆盖。`scroll.rs`/`app.rs` 未改（滚动/search 宽度上下文沿用前轮，本轮无回归）。
7. 本叶未拉起子代理（无新增 task_id 台账）。

## 7. 证据文件

- `00_baseline_before_round2.log`
- `10_red_before_fix.log`
- `20_green_after_fix.log`
- `rust_emitted_probe.log`
- `emitted_provider_check.log`
- `README.md`（本文件）
- 上级目录 `round2/rust_emitted.json`（交付叶 X/lead 的 emitted 语料）
- 临时探针（不入仓）：`%TEMP%\opencode\round2_R\{probe.rs,run_probe.py,check_emitted_provider.mts,run_check.py}`
