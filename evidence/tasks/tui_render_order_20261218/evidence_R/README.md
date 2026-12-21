# 叶 R 证据 — 模块16 TUI 渲染正确性（K1 Rust 侧）

日期：2026-12-18
范围：仅 K1 Rust 侧（渲染/折行/截断/宽度上下文/滚动/search 宽度坐标）；不含 K2 历史/身份（叶 O），不含 Cherry xterm provider（叶 X）。

## 1. 根因确认 / 口径

- **A2（确认）**：`wrap_styled`、`cjk.rs`（`display_width` 之外的 `wrap_text` / `truncate_display` / `char_width` 调用路径）、`markdown.rs::fit_cell`、`layout.rs::clip` 按 `char` 计量/折行，会切开 ZWJ / VS16 / emoji modifier / flag 等字素簇；`transcript.rs::truncate_chars` 也按 char 截断。已全部改为 `unicode-segmentation` 1.13.3 的 `graphemes(true)` + `UnicodeWidthStr::width(grapheme)`（`cjk::grapheme_width`）。
- **A3（确认）**：`scroll::tick` 与 `layout.rs` 滚动/鼠标/状态行用 `Transcript::styled_len()`（width=None，表格按 160 默认预算），而渲染用 `styled_logical_lines_opts(..., Some(inner_width))`；窄宽表格退化为 plain 时逻辑行数变化（10 列表格：None=5 行（box）/ 38 列=3 行（plain）），offset/clamp 与渲染坐标系不一致。已新增 `Transcript::styled_len_at(Option<usize>)`、`ViewState::transcript_inner_width` / `transcript_len`（镜像 `plan_bands` 几何，含 sidebar + 2 边框），`scroll::tick`、`layout` 滚动处理器/状态行、`app` 搜索坐标与 `scroll_to_line` clamp 统一使用同一宽度上下文；`Resize` 事件同步更新 `last_width` 后再 clamp。
- **A1（范围外，未推翻）**：已核对本机 `ratatui-core 0.1.2` 源码 `src/buffer/cell_width.rs`：`str::cell_width` 基于 `unicode_width::UnicodeWidthStr::width` 对 grapheme 计时（另含 U+FF9E/U+FF9F 半角浊音补偿）。Rust 侧输出宽度与 ratatui 在共同语料（ASCII/CJK/emoji/ZWJ/VS16/VS15/skin-tone/flags/keycap/combining）一致（测试锁定）；xterm.js v6 侧 provider 对齐与 `allowProposedApi`/`convertEol` 归叶 X，本叶未改 Cherry。
- **A4（Rust 侧缓解）**：宽度上下文统一 + `Resize(cols, _)` 更新 `last_width`；既有 `run_loop` size 变化 `terminal.clear()` 保留；新增 40/60/80/120 宽度渲染测试验证字素不分裂、12 个 family emoji 完整。物理终端 resize 残影需叶 X + 活测确认（本叶不做真实 GUI/TUI 手工活测）。

## 2. 改动文件清单（绝对路径）

- `d:/eureka_agent/modules/模块16_TUI终端面/Cargo.toml`（新增直接依赖 `unicode-segmentation = "1.13.3"`）
- `d:/eureka_agent/modules/模块16_TUI终端面/Cargo.lock`（仅在 `eureka-tui` 的 `dependencies` 增加 `"unicode-segmentation"`；无其他无关改动）
- `d:/eureka_agent/modules/模块16_TUI终端面/src/ui/cjk.rs`
- `d:/eureka_agent/modules/模块16_TUI终端面/src/ui/transcript.rs`（渲染/折行/`styled_len_at`/`truncate_chars`/search 宽度坐标；未动 `insert_part`/`part_index`/`upsert_tool`）
- `d:/eureka_agent/modules/模块16_TUI终端面/src/ui/markdown.rs`（`fit_cell`）
- `d:/eureka_agent/modules/模块16_TUI终端面/src/ui/layout.rs`（`clip`、`composer_cursor` grapheme 列宽、`transcript_inner_width`/`transcript_len`、滚动/状态行/Resize 宽度上下文）
- `d:/eureka_agent/modules/模块16_TUI终端面/src/ui/scroll.rs`（`tick` 使用 `transcript_len()`）
- `d:/eureka_agent/modules/模块16_TUI终端面/src/app.rs`（`search_recompute` 复用 `transcript_inner_width`、`scroll_to_line` clamp width-aware、`agent_entry` 描述截断 grapheme-safe；未动历史/身份函数）
- 测试均写在既有文件内（`cjk.rs`/`transcript.rs`/`markdown.rs`/`layout.rs`/`scroll.rs`/`app.rs` 各自 `mod tests`）；未新建测试文件。
- 未改 `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/documents/**`、cherry/模块8/模块i/bridge；未 git commit；未触碰任何 live 进程。

## 3. 红先证 → 绿证据

工具链：`cargo 1.99.1`；命令均加 timeout（≤5min，实际单次 ~5s）：
`cargo test --offline --manifest-path "modules/模块16_TUI终端面/Cargo.toml"`

- 基线（改前）：`00_baseline_before_edits.log` — **606 passed; 0 failed; 1 ignored**
- RED（新测试加入、实现未改）：`10_red_before_fix.log` — **607 passed; 10 failed; 1 ignored**
  - 失败测试：`cjk::{wrap_text_keeps_grapheme_clusters_intact_red_first, truncate_display_never_splits_grapheme_clusters_red_first}`、`transcript::{wrap_styled_keeps_graphemes_intact_and_fits_width_red_first, wrap_styled_keeps_grapheme_split_across_spans_intact_red_first, styled_tail_grapheme_corpus_rows_fit_width_red_first, truncate_chars_is_grapheme_safe_red_first}`、`markdown::fit_cell_never_splits_graphemes_red_first`、`layout::{clip_never_splits_grapheme_clusters_red_first, resize_render_keeps_graphemes_intact_red_first}`、`scroll::tick_clamps_with_width_aware_logical_line_count_red_first`。
  - 典型 RED 输出：ZWJ family 被拆成 `["👨‍", "👩‍", "👧‍", "👦", ...]`；`fit_cell`/`clip` 产出 `👨‍...`/`👨‍.`；`scroll::tick` 用 None 宽度保持 offset=4 而非 2。
  - 说明：RED 后把 `fit_cell`/`clip` 两处测试断言收紧（避免与显示宽度恰好相等导致未截断）；额外做定向重跑确认收紧后的断言在旧实现上仍红：
    - `11_red_targeted_markdown_fit_cell.log` — 0 passed; 1 failed（旧 `fit_cell` 输出 `👨‍...` vs 期望完整 family）
    - `12_red_targeted_layout_clip.log` — 0 passed; 1 failed（旧 `clip` 输出 `👨‍.` vs 期望完整 family）
- GREEN（修复后全量）：`20_green_after_fix.log` — **622 passed; 0 failed; 1 ignored**（基线 606 + 16 新增测试；未删既有覆盖，未放宽既有断言）
- 新增测试覆盖：ASCII / CJK / emoji / ZWJ / VS16 / VS15 / skin-tone / flags / keycap / combining 的 `wrap_text`/`wrap_styled`/`truncate_display`/`truncate_chars`/`fit_cell`/`clip` 完整性；行宽 ≤ width（`styled_tail` 与表格）；width-aware `styled_len_at`；`scroll::tick` clamp；`transcript_inner_width` 与 `plan_bands`/`Block::inner` 几何一致；40/60/80/120 宽度渲染不变形；`grapheme_width` 与 ratatui `Line::width()` 共同语料一致；搜索在窄宽表格 fallback 坐标系命中 line 2 并 clamp offset。

## 4. 残留 / 未闭合项（如实登记，不宣称全局闭合）

1. （第二轮已收口，见 §6）`src/ui/cluster_tree.rs::truncate_display` 原仍按 char 循环（`cjk::char_width`）；第二轮已改为 `cjk::truncate_display` + `…` 并补红绿测试。
2. 其他非本叶写面的 UI 文件（如 `composer.rs` 的光标仍为 char 索引、`modal.rs` 列表等）未审计/未改；`layout.rs::composer_cursor` 已按 grapheme 计算整簇列宽，光标落在字素簇内部时用前缀宽度近似。
3. A1 xterm.js provider 对齐（emoji=1 vs 2、`convertEol`、`allowProposedApi`）属叶 X；本叶仅完成 Rust 侧并核对 ratatui 宽度源码，未验证 xterm 实际显示。
4. A4 物理终端 resize 残影未做真实 GUI/TUI 手工活测（契约禁止）；Rust 侧宽度一致与渲染测试已绿。
5. ratatui `str::cell_width` 对 U+FF9E/U+FF9F 有 +1 终端兼容补偿，而本契约要求 `UnicodeWidthStr::width(grapheme)`；共同语料不含半角片假名浊音，该边角未纳入对齐测试。
6. `Transcript::styled_len()` 无参兼容方法保留（等价 `styled_len_at(None)`）；全部生产调用点已切到 `styled_len_at(Some(width))` / `ViewState::transcript_len()`；仅既有测试 `thousand_line_tool_output_last_line_reachable_by_scroll_red_first` 仍调用无参方法。
7. 本叶未拉起任何子代理（无 task_id 台账）。

## 5. 证据文件

- `00_baseline_before_edits.log`
- `10_red_before_fix.log`
- `11_red_targeted_markdown_fit_cell.log`
- `12_red_targeted_layout_clip.log`
- `20_green_after_fix.log`
- `README.md`（本文件）

---

## 6. 第二轮（续接收口：cluster_tree.rs + 可见逐 char 残留复查）

日期：2026-12-18；task_id 续接：`ses_d7aac5460ffe254W4V8FozXa3l`（同叶 R）。

### 6.1 改动文件（本轮）

- `modules/模块16_TUI终端面/src/ui/cluster_tree.rs`：私有 `truncate_display` 删除逐 `char` + `cjk::char_width` 循环，改为 `cjk::truncate_display(s, budget)`（budget = max_width-1）后追加 `…`；保留空/`max_width==0`/无需截断分支。新增 `truncate_display_never_splits_grapheme_clusters_red_first` 与 `render_lines_limited_keeps_graphemes_whole_red_first`（family emoji、VS16、combining e+0301/中+0301、keycap、flags）。
- `modules/模块16_TUI终端面/src/ui/layout.rs`：`short_id` 由 `.chars()` 改为 `graphemes(true)`（会话标题/状态栏可见 id）；新增 `short_id_truncation_is_grapheme_safe`。
- `modules/模块16_TUI终端面/src/app.rs`：`short_id` 同上改 grapheme-safe；在既有 `short_id_and_display_title_fall_back_safely` 增加 emoji family 不切开断言。均非叶 O 历史/身份区段。
- 未改 Cargo.toml/Cargo.lock/其他文件。

### 6.2 红→绿证据

- 第二轮基线（改前全量）：`30_baseline_before_round2.log` — **635 passed; 0 failed; 1 ignored**
- `cluster_tree` 定向 RED（新测试加入、实现未改）：`31_red_before_fix.log` — 过滤后 **12 passed; 2 failed**（624 filtered）；失败为 `render_lines_limited_keeps_graphemes_whole_red_first`、`truncate_display_never_splits_grapheme_clusters_red_first`，典型输出 body split cluster `"👨‍"`（body 7 bytes、期望 0 mod 29）。
- `cluster_tree` 定向 GREEN：`32_green_cluster_tree.log` — 过滤后 **14 passed; 0 failed**（624 filtered）。
- `short_id` 定向 RED（临时旧 `.chars()` 实现）：`34_red_targeted_short_id.log` — **0 passed; 2 failed**（637 filtered；layout/app 各一）。
- 第二轮全量 GREEN：`33_full_green_after_round2.log` — **638 passed; 0 failed; 1 ignored**（基线 635 + 本轮 3 个新测试；本轮未出现 perf 测试抖动，无需复跑）。

### 6.3 复查扫描结果（模块16 `src/**/*.rs`）

- 已修复（本叶写面内）：`cluster_tree.rs` 私有 `truncate_display`；`layout.rs::short_id`；`app.rs::short_id`。
- 复核确认非可见宽度问题（结构/匹配/控制字符用途，无需改）：`cjk.rs::sanitize_line`（控制字符剔除，保留 grapheme）；`transcript.rs` 的 search `find_matches`/`highlight_line`（char 索引与 SearchMatch 契约一致）、`sanitize_tool_param`；`markdown.rs` 的标题/列表标记/内联解析 chars 计数（语法识别非显示截断）；`layout.rs` 的 `modal.list_filter().chars().count()`（char 索引过滤退格）；`completion/score.rs`（模糊匹配 char 索引）；`deep_link.rs`（控制字符校验）；`composer.rs`（char 索引缓冲，公开契约已知；`layout::composer_cursor` 显示列宽已 grapheme-safe）；`transcript.rs`/`markdown.rs`/`layout.rs` 剩余 `chars()` 为样式映射/解析/测试。
- 写面外残留（只列不改）：`src/bridge/event_adapter.rs:713` 与 `:796` 对子代理 fallback 标签做 `child.chars().take(12)`，写入 transcript `[子代理] ... 启动/完成` 行；bridge 不在本叶本轮写面，且 child id 通常 ASCII；如后续允许改 bridge 可换 `cjk::truncate_display` / grapheme 截断。

### 6.4 追加证据文件

- `30_baseline_before_round2.log`
- `31_red_before_fix.log`
- `32_green_cluster_tree.log`
- `33_full_green_after_round2.log`
- `34_red_targeted_short_id.log`
