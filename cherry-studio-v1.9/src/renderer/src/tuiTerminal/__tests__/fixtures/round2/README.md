# round2 叶 X — xterm Unicode provider 状态机对齐 unicode-width 0.2.3

日期：2026-12-18（第二轮修复，续接叶 X）
共享语料：`round2/corpus.tsv`（231 条，含 verify_REND 225 条 + 6 条补充，26 条 `realistic`）

## 改动文件

- `cherry-studio-v1.9/src/renderer/src/tuiTerminal/xtermUnicodeProvider.ts`
  - 新增 `MOD_BASE_RANGES`（Rust 0.2.3 实测 Emoji_Modifier_Base，40 区间）与 `KHMER_ELIGIBLE`（30 个 coeng 可搭配字母）。
  - 状态机扩展为 14 态（原 5 态）：区分 `ST_EMOJI_MOD_BASE` / `ST_TEXT_MOD_BASE` / `ST_EMOJI_MOD` / `ST_TEXT_BLOCKED` / `ST_EMOJI_VS16` / `ST_VS16_ON_EMOJI` / `ST_SHRINK_MOD_BASE` / `ST_KHMER_PENDING` / `ST_QUOTE` 等，镜像 `unicode-width 0.2.3 lookup.rs` 的 modifier/ZWJ/keycap/VS16/VS15/FE01/coeng 语义。
  - 文本默认 emoji + 肤色并入为宽 2；fully-qualified `base+VS16+modifier` raw=4；组合符阻断 VS16 加宽；双 ZWJ/双肤色/非 emoji ZWJ 组件不错误合并；Khmer coeng 吸收为净宽 0；FE01 引号特例；U+17D8 保持钳 2 残余。
- `cherry-studio-v1.9/src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts`
  - 保留原 37 tests，新增 15 tests（共 52）：round2 全类别 + realistic + blocker 断言 + 231 语料全量 nominal/cursor 残余列表锁定 + emitted 语料断言。
- `main.ts` 本轮未改（首轮已满足 `allowProposedApi: true` / `convertEol: false` / 首次写入前注册激活）。
- 证据（本目录）：`corpus.tsv`（共享，只读）、`run_raw_compare.py`、`compare_raw.mts`、`run_emitted_compare.py`、`compare_emitted.mts`、`run_vitest.py`、日志/JSON/README。

## 根因确认

- verify_REND 判定成立：首轮 provider 仅覆盖 5 状态，缺 Emoji_Modifier_Base 区分（`☝🏽`=3 应为 2）、VS16 后肤色语义（`✌️🏽` raw=2 应为 4）、FE01 引号特例（1 应为 2）、组合符阻断 VS16（2 应为 1）、双 ZWJ/VS16+ZWJ（合并过度）、Khmer coeng（2 应为 1）。
- 另核实：半角片假名 `ｶﾞ` 是 ratatui `CellWidth` 对 U+FF9E/FF9F +1 与 `UnicodeWidthStr` 的口径差，已由叶 R `cjk::grapheme_width`/`normalize_visible` 规范化（`ｶﾞ`→`ガ`）消除；provider 单码点 wcwidth 保持 1 与 Rust 一致。

## 红 → 绿（vitest 经 Python subprocess 调 `vitest.cmd`）

- **RED**（`red_vitest.log`，旧 provider 状态机 + 新 52 tests）：`Test Files 1 failed`，`Tests 12 failed | 40 passed (52)`，退出码 1。
  失败覆盖：text-default+skin、fully-qualified VS16+skin、FE01 quotes、combining-block-VS16、malformed ZWJ/skin、Khmer coeng、realistic nominal/cursor、全量残余列表（raw）+ emitted realistic/residual。
- **GREEN**（`green_vitest.log`，新状态机）：`Test Files 1 passed (1)`，`Tests 52 passed (52)`，退出码 0。
- 首轮 RED 基线亦保留在 `../evidence_X/red_vitest.log`（22 mismatch）。

## 跨语言对照实际执行结果

统一语料 `corpus.tsv`（231 cases / 446 raw graphemes / 444 emitted graphemes）。
Rust 探针临时目录 `%TEMP%\opencode\round2_X\`（`unicode-width =0.2.3`, `unicode-segmentation =1.13.3`；emitted 探针额外 `ratatui =0.30.2` 并只读 `#[path]` include 模块16 `src/ui/cjk.rs`）；仓库内无临时 Rust 工程。

### raw（`raw_compare.json` / `raw_compare.log`；修复前基线 `raw_compare_pre_fix.*`）

| 指标 | 修复前 | 修复后 |
|---|---|---|
| nominal vs Rust grapheme_sum mismatches | 41 | **5** |
| cursor vs Rust grapheme_sum mismatches | 51 | **16** |
| per-grapheme mismatches | 52 | **18** |
| realistic nominal mismatches (26) | 10 | **0** |
| realistic cursor mismatches (26) | 11 | **1**（仅 `real_vs15_watch`） |

修复后 raw 残余：
- nominal 5 = `bejyal`/`bejyal_a`/`bejyal_ctx`/`bejyal_pair`（U+17D8 宽 3 钳 2；-1/-2）+ `zwj_grin_sun_text`（-1）。
- cursor 16 = 上述 5 + VS15 shrink 11 条（`vs15_watch/hourglass/fast_forward/earth/laptop/clock/watch_context/watch_pair`、`mixed_watch_offset`、`mixed_all_bad`、`real_vs15_watch`）。
- 其余类别 raw nominal/cursor mismatch 均为 0：ascii/cjk/emoji/tag/vs16/flags/keycap/combining/fevar/kana/khmer 中非 bejyal 条目/ligature/misc/skin_tone/mixed 非 shrink 条目。
- blocker 修复数：skin_tone raw 20/20 通过；fully-qualified raw 4（`✌️🏽` 等，另 normalized `✌🏽`=2 已测）；FE01 fevar 9/9；vs16 32/32；khmer coeng 5/5（`ក្ក`=1、`khmer_word`=3 等）；kana raw provider=2 vs Rust grapheme 2、ratatui 3 归 R 规范化；malformed 双 ZWJ/双肤色/非 emoji 组件均按 lookup.rs 对齐（`zwj_double`=4、`zwj_emoji_vs16_zwj`=4、`zwj_grin_hash`=3、`skin_two_alone`=4、`zwj_grin_sun_vs16`=2）。

### emitted（`emitted_compare.json` / `emitted_compare.log`；叶 R `normalize_visible` + `cjk::display_width`/`grapheme_width` + ratatui `Line::width`）

| 指标 | 数值 |
|---|---|
| total cases | 231 |
| emitted nominal mismatches | **5** |
| emitted cursor mismatches | **5** |
| per-grapheme mismatches | 6 |
| R `cjk::grapheme_width` vs ratatui per-grapheme CellWidth | **0** |
| realistic nominal mismatches (26) | **0** |
| realistic cursor mismatches (26) | **0** |

- R 规范化已消除：VS15 shrink（FE00..FE0E 剥离 → emitted 0）、FE01 引号（剥离 → 1）、fully-qualified VS16+skin（FE0F before skin 剥离 → `✌🏽`=2，`real_mixed_victory_vs16_skin` emitted=12）、半角片假名（`ｶﾞ`→`ガ`=2，`real_kana_ga_x`=12，ratatui 一致）。
- emitted 残余 5 与 raw 一致：U+17D8 4 条（R normalize 未处理该码点）+ `zwj_grin_sun_text` 1 条。
- `ratatui_whole_line_diff_events = 15`：为 Rust 整串 `UnicodeWidthStr::width` 的跨 grapheme 连字（Arabic/Hebrew/Tifinagh/Lisu/RI+ZWJ 等）与逐 grapheme `display_width` 差；TUI 布局走 per-grapheme `display_width`/`grapheme_width`，逐 grapheme 与 ratatui `Line::width` 均 0 mismatch（`emitted_grapheme_width_vs_ratatui_mismatches=0`），不构成可见错位。

## 残余清单（逐条原因 / 可否触发）

1. **VS15 shrink 光标残差（raw only；emitted 已由 R 剥离 FE00..FE0E 消除）**
   - 例：`⌚︎`/`⏳︎`/`⏩︎`/`🌍︎`/`💻︎`/`🕐︎` 及上下文串；raw `⌚︎` Rust 宽 1，provider nominal=1，但 xterm `InputHandler.print` 在基线已按宽 2 前进后，负向 join（`chW-oldW=-1`）不执行回退，cursor=2（+1）。
   - 触发条件：TUI 直接输出未规范化的 U+FE0E shrink 序列；叶 R 的 `normalize_visible` 已剥离 FE00..FE0E，emitted 0 mismatch，**实际 TUI 输出不会触发**。
2. **U+17D8 KHMER SIGN BEYYAL（raw + emitted 各 4 条：`bejyal`/`bejyal_a`/`bejyal_ctx`/`bejyal_pair`）**
   - Rust/ratatui 单码点宽 **3**；xterm `UnicodeCharWidth` 值域仅 `0|1|2` → provider 钳为 2（delta -1，双字符串 -2）。
   - 触发条件：文本含 U+17D8（极罕见 Khmer 符号）；R `normalize_visible` 当前未处理该码点（若 R 后续剔除/替换即 emitted 0）；`realistic` 0 影响。属契约 #6 允许的可接受残余。
3. **`zwj_grin_sun_text` = `😀‍☀`（raw + emitted 1 条，delta -1）**
   - Rust 宽 3（`☀` 无 VS16 不构成 emoji presentation）；但同一前缀 `😀‍` 后接 `☀️`（Rust 宽 2）要求把 `☀`+`FE0F` 并入为宽 2。xterm `charProperties` 是流式逐码点回调、无前瞻/无负向游标收缩：前缀 `😀‍` 的返回无法同时满足两种续接（若把 `☀` 作为新格宽 1 → `😀‍☀`=3 正确但 `😀‍☀️`=4 错；若并入 → `😀‍☀️`=2 正确但 `😀‍☀`=2 错）。
   - 本实现优先保证合法/常见序列与 `realistic`：`zwj_grin_sun_vs16`=2、`emoji_zwj_pirate_flag`=2、`real_fullyq_cloud_face`/`polar_bear`/`weight_zwj_male`/`detective_zwj` 等 26 条 realistic emitted 0 mismatch；`zwj_grin_sun_text` 是唯一牺牲项。
   - 触发条件：模型输出畸形 ZWJ 序列（`😀` 后 ZWJ 接无 VS16 的默认文本 emoji `☀`）；导致后续列 +1 偏移。若 R `normalize_visible` 对畸形文本 emoji ZWJ 做规范化（删 ZWJ 或补/统一处理）即可 emitted 0。
4. **半角片假名（raw 口径差，非 provider 缺陷）**
   - raw `ｶﾞ`：Rust `UnicodeWidthStr::width`=2 / provider=2；ratatui `CellWidth`=3（对 FF9E/FF9F +1）。R `normalize_visible` 组合为 `ガ`（宽 2）或丢弃孤立 marks；emitted `kana` 11/11、`real_kana_ga_x`=12 全 0 mismatch。
   - 触发条件：未规范化半角浊音/半浊音直接渲染；已被 R sanitize/normalize 拦截，更底层的 `cjk::grapheme_width` 也已加 +1 对齐。
5. **跨 grapheme 连字整串宽度事件 15 条（ligature/flags）**
   - Rust 整串 `UnicodeWidthStr::width` 比逐 grapheme `width(grapheme)` 小 1-4（Arabic/Hebrew/Tifinagh/Buginese/OldTurkic/Lisu/RI+ZWJ）；TUI 布局使用逐 grapheme `display_width` 与 provider per-grapheme 一致（`ligature` raw/emitted per-grapheme 0 mismatch），非可见错位。

## 复算命令（均经 Python subprocess，命令超时 ≤5min）

```powershell
# raw：重建 %TEMP% Rust 探针 → rust_raw_widths.json → raw_compare.json/log
python D:\eureka_agent\test_reports\tui_render_order_20261218\round2\run_raw_compare.py

# emitted：需模块16 cjk.rs 含 pub fn normalize_visible（当前已存在）
python D:\eureka_agent\test_reports\tui_render_order_20261218\round2\run_emitted_compare.py

# vitest（52 tests；日志写 round2/）
python D:\eureka_agent\test_reports\tui_render_order_20261218\round2\run_vitest.py green_vitest.log
```

## 证据文件

- `corpus.tsv`（共享语料，只读）
- `rust_raw_widths.json` / `raw_compare.json` / `raw_compare.log` / `raw_compare_pre_fix.json` / `raw_compare_pre_fix.log`
- `rust_emitted_widths.json` / `emitted_compare.json` / `emitted_compare.log`
- `red_vitest.log` / `green_vitest.log`
- `run_raw_compare.py` / `compare_raw.mts` / `run_emitted_compare.py` / `compare_emitted.mts` / `run_vitest.py` / `README.md`
