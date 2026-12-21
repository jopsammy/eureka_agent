# TUI 渲染错位修复 — 独立复核报告（verify_REND）

- 复核对象：2026-12-18 TUI 渲染修复（模块16 Rust 渲染 + Cherry 内嵌 xterm Unicode provider + 构建产物）
- 复核角色：独立复核叶（fresh context；不参与实现；只读源码/测试/产物；未修改任何源码与配置；未重启/未杀进程）
- 变更档：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`
- 报告路径：`test_reports/tui_render_order_20261218/verify_REND.md`
- task_id：由拉起方从 `task` 工具返回捕获（本叶执行时不可见自身 task_id）

## 结论：FAIL

方向正确、基础修复有效（常见 emoji / ZWJ / VS16 / flags / keycap / combining 对齐、`convertEol: false`、`allowProposedApi: true`、注册顺序、宽度感知滚动/search、grapheme-safe 折行/截断均已落地，641 测试与 37 provider 测试现状可复现），但**核心 K1 宽度一致性契约仍未满足**：

1. **阻断/重要：常见「文字默认表现 emoji + 肤色」序列宽度不一致**（`☝🏽`、`✌🏽`、`✍🏽`、`🏋🏽`、`🏌🏽`、`🕵🏽`、`🖐🏽`、`⛹🏽` 以及 standard fully-qualified `✌️🏽`、`☝️🏽`、`✍️🏽`、`🏋️🏽`、`🕵️🏽‍♂️`、`🕴️🏽` 等）。Rust 布局宽度与 xterm 实际光标推进相差 **1 或 2 列**，会在真实模型/用户文本中继续产生错位/残影类症状。独立语料中 `realistic` 22 例有 8 例不一致（含混合句 `好的 ☝🏽 完成`、`好的 ✌️🏽 完成`）。
2. **重要：半角片假名浊音/半浊音（U+FF9E/U+FF9F）三端宽度不一致**。`cjk::grapheme_width("ｶﾞ")=2`、xterm provider 推进 2 列，但渲染器 ratatui `str::cell_width("ｶﾞ")=3`（内部对每个 U+FF9E/FF9F +1）。实测 `"ｶﾞX"` 被 wrap 认为宽 3 可放入视口，ratatui `set_stringn(..., 3)` 却把 `X` 整字丢掉；长行还会逐 dakuten 产生列偏移。属于已知但未闭合的可见缺口。
3. 另有 Khmer coeng、`U+17D8`、引号+FE01、emoji 基字与 VS16 之间夹组合符、畸形 ZWJ/连续肤色等**未在变更档登记的 K1 偏差**（见下）；其中 VS15 shrink、U+17D8、跨 grapheme 连字属可接受/低概率残余，但 Emoji modifier 与半角片假名是现实可触发问题。

---

## 1. 宽度模型一致性独立验证

### 1.1 模块16 测试复跑（真实数字）

命令（workdir `modules/模块16_TUI终端面`，timeout 300s）：

```powershell
cargo test --offline
```

结果：**`641 passed; 0 failed; 1 ignored`**，`finished in 4.68s`，exit 0。与变更档 §5.3/§5.4 声称一致。
（日志副本：`%TEMP%\opencode\verify_REND_cargo_test.log`）

Cherry provider 测试独立复跑（经 Python subprocess 调 `vitest.cmd`，非直接 node）：

```powershell
python -c "... vitest.cmd run src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts --project renderer ..."
```

结果：**`1 file passed; 37 tests passed`**，exit 0（与 `evidence_X/green_vitest.log` 一致）。

### 1.2 红先证抽查

- 证据日志核对：`evidence_R/10_red_before_fix.log` 路线（607 passed / 10 failed / 1 ignored）与定向 `11/12`（0 passed / 1 failed）为新增测试加实现前运行，失败断言直接对应 old char-based 行为；`evidence_R/31_red_before_fix.log` 为 cluster_tree 第二轮 RED（12 passed / 2 failed，`body split cluster`），`evidence_O/round2_red_first_run.log` 为 638 passed / 3 failed / 1 ignored（3 个 fallback 标签反事实断言失败），`evidence_X/red_vitest.log` 为 legacy UnicodeV6 对照 1 failed / 1 passed（22 处不一致）。这些失败不是恒真断言（失败信息指向具体旧行为输出）。
- 独立抽查现有 RED env 反事实开关确实可红（未改源码，仅设置环境变量）：
  - `F42_TABLE_WIDE_RED=1 cargo test --offline table_overwide_truncates_to_region_red_first` → 0 passed / 1 failed，exit 101（`RED: over-wide table must exceed the region`）。
  - `F42_SANITIZE_RED=1 cargo test --offline sanitize_strips_control_chars_red_first` → 0 passed / 1 failed，exit 101。
- 但需指出：**当前 37 个 provider 测试的语料只有 40 条且未覆盖文字默认表现 emoji+肤色、半角片假名浊音、Khmer coeng、FE01 等**，因此「37 全绿」不能证明 K1 全称成立；对同一断言逻辑换用本复核新语料即大量失败（见 1.3）。

### 1.3 provider 表与状态机审查

静态审查结论：

- `WIDTH_RANGES`（531 条）、`WIDEN_RANGES`（113）、`EMOJI_JOIN_RANGES`（79）、`SHRINK_RANGES`（83）与 Rust `unicode-width 0.2.3` 独立重算集合**完全一致**；全码点单字宽度独立核对**0 mismatch**：
  - 遍历全部 1,112,064 个 scalar codepoint，比较 `provider.wcwidth(cp)` 与 Rust `UnicodeCharWidth::width`（控制字符映射 0、宽 3 钳 2）：`single_codepoint_wcwidth_mismatches: 0`。
  - 独立重算 widen/shrink/join/right 集合与 TS 表 diff 全为空；`join` 与 `right` 均为 79 条且一致。
- packed property 编解码与 `UnicodeService.ts` 逐位一致：`((state & 0xffffff) << 3) | ((width & 3) << 1) | shouldJoin`（`xtermUnicodeProvider.ts:848-860` 对照 xterm `UnicodeService.ts:20-31`）。
- `charProperties` 状态机与 `InputHandler.print` 语义（`InputHandler.ts:544-641`）：`oldWidth = shouldJoin ? extractWidth(preceding) : 0`、join 时仅允许 `delta = chW - oldW > 0` 推进光标（`for (let delta = chW - oldWidth; --delta >= 0;)`，负 delta 不执行），与独立模拟器一致。
- **缺陷在状态机特殊序列分支**：
  - `stateForFresh`（`xtermUnicodeProvider.ts:919-926`）把仅 VS16 才变宽的基线（如 U+261D/270C/270D/1F3CB/1F3CC/1F575/1F590/26F9）标为 `ST_TEXT`；
  - skin-tone 分支（`xtermUnicodeProvider.ts:998-1004`）只接受 `ST_EMOJI/ST_SHRINK/ST_ZWJ`，不接受 `ST_TEXT` → `☝🏽` 被拆成宽 1 + 宽 2 = 3，而 Rust `unicode-width 0.2.3` 对该 emoji modifier 序列给宽 2；
  - 反过来 `base + FE0F + modifier`（`☝️🏽`、`✌️🏽`）Rust `unicode-width 0.2.3` 实测给宽 **4**，provider 的 VS16 分支（`:942-954`）把 `ST_TEXT` 转 `ST_EMOJI` 后让 modifier 以 join 并入 → 宽 2（差 2 列）；
  - VS15 shrink 分支（`:956-971`）名义折叠为 1，但 `InputHandler.print` 无法负向 join，实际光标仍 +2（差 +1，已知残余）；
  - 前一码点为 ZWJ 时，`:982-996` 对 `w===1 && isWidenBase` 吸收为 ST_TEXT，导致 `😀‍☀`（无 VS16）provider=2 而 Rust layout=3；`prevState ST_ZWJ` 后 `#` 等非 widen 宽 1 字符的 reset 行为也与 Rust 不完全一致（`😀‍#` 3 vs 2）；连续两个 ZWJ（`👨‍‍👩`）Rust=4 vs provider=2。
  - Khmer coeng 序列（如 `ក្ក` = 1780 17D2 1780）Rust `UnicodeWidthStr::width` 宽 1，provider 按单字 1+1+0/1+1=2；`U+17D8` Rust 单字宽 3 被钳为 2（已知残余）；`U+2018/2019/201C/201D + FE01` Rust=2 而 provider=1。
- 表格与状态机实现均未镜像 Rust `unicode-width 0.2.3` 的全部「整串/序列」语义（`lookup.rs:157-330` 的 modifier/keycap/emoji-joiner/tag/ligature 状态）；K1 作为「逐 grapheme 宽度一致」契约在现实输入上仍有缺口。

### 1.4 独立跨语言宽度对照（全新语料，非复读 evidence_X）

临时 Rust 探针与 JS 运行器均放在 `%TEMP%\opencode\verify_REND\`（未写入仓库；`cargo build --offline --release` 使用离线缓存 `unicode-width=0.2.3` + `unicode-segmentation=1.13.3`；JS 侧用 cherry 的 `tsx.cmd` 直接 import 仓库 `xtermUnicodeProvider.ts`）。语料 225 条 / 430 graphemes，覆盖 ASCII/CJK/emoji/VS16/VS15(含 shrink)/ZWJ/肤色/RI flags/keycap/combining/半角片假名浊音/U+17D8/Khmer/Arabic/Hebrew/Tifinagh/Buginese/OldTurkic/Lisu/Kirat Rai/FE00-FE02/Mixed/realistic。

汇总数字（`%TEMP%\opencode\verify_REND\compare_result.json`）：

```
total_cases: 225
total_graphemes: 430
nominal_total_mismatches (JS nominal vs Rust whole-string total): 54
xterm_cursor_mismatches (xterm cursor advance vs Rust total): 63
layout_grapheme_sum_cursor_mismatches (xterm cursor advance vs Rust per-grapheme layout sum): 48
per_grapheme_mismatches (JS nominal or cursor vs Rust grapheme width): 49
rust_cross_grapheme_width_events (whole-string ligature differs from grapheme sum): 15
single_codepoint_wcwidth_mismatches: 0
```

按类别（失配/总数）：`realistic 8/22`、`skin_tone 11/20`、`vs15 8/15`、`khmer 7/9`、`fevar 5/9`、`zwj 4/29`、`vs16 2/32`、`mixed 3/6`；`ascii 0/3`、`cjk 0/8`、`emoji 0/6`、`flags 0/10`、`keycap 0/13`、`combining 0/10`、`tag 0/3`、`kana 0/9`、`ligature 0/19`、`misc 0/2`。

关键不匹配（Rust 实际布局按逐 grapheme 求和；xterm 光标按 `InputHandler.print` 模拟）：

| 类别 | 样例 | Rust layout | xterm cursor | 差值 | 证据/影响 |
|---|---|---|---|---|---|
| 文字默认 emoji+肤色 | `☝🏽` U+261D U+1F3FD；`✌🏽`、`✍🏽`、`🏋🏽`、`🏌🏽`、`🕵🏽`、`🖐🏽`、`⛹🏽` | 2 | 3 | +1 | 真实 emoji 序列；行内后续列右移 1，导致错位/残影 |
| fully-qualified emoji+肤色 | `✌️🏽` U+270C FE0F 1F3FD；`☝️🏽`、`✍️🏽`、`🏋️🏽`、`🕵️🏽‍♂️`、`🕴️🏽` | 4 | 2 | -2 | 标准 fully-qualified 序列；后续列左移 2，严重错位 |
| VS15 shrink | `⌚︎`、`⌛︎`、`⏩︎`、`🌍︎`、`💻︎`、`🕐︎` | 1 | 2 | +1 | 已知残余（xterm 无法负向 join）；`A⌚︎B` 3→4 |
| Khmer coeng | `ក្ក` 1780 17D2 1780、`ខ្មែរ` 等 | 1/3 | 2/4 | +1 | 单 grapheme 内 coeng 使 Rust 合并宽 1，provider 逐字 2 |
| U+17D8 | `៘` | 3 | 2 | -1 | 已知残余（xterm 值域上限2） |
| 引号+FE01 | `‘︁` 2018 FE01 等 4 个引号 | 2 | 1 | -1 | Rust 特殊 FE01 规则给 2；provider 视 FE01 零宽 |
| emoji 基字+组合+VS16 | `❤́️` 2764 0301 FE0F、`⚠́️` | 1 | 2 | +1 | 组合符阻断 VS16 加宽（provider 在 ST_TEXT 下加宽） |
| 畸形/双 ZWJ、双肤色 | `👨‍‍👩`、`👨️‍👩`、`😀‍#`、`😀‍☀`、`🏽🏽` | 4/4/3/3/4 | 2/2/2/2/2 | -1/-2 | 非标准但 model 文本可出现 |
| 半角片假名浊音 | `ｶﾞ` FF76 FF9E | cjk/UnicodeWidth=2；**ratatui cell_width=3** | 2 | 与 ratatui 差 +1 | 详见 2.4；实际渲染丢字/列偏移 |

交叉项说明：`ligature` 类别（Arabic `لا`、Hebrew `א‍ל`、Tifinagh、Buginese、Old Turkic、Lisu 等）Rust `UnicodeWidthStr::width(whole)` 比 grapheme 求和少 1（15 条 cross 事件），但 TUI 实际布局 `cjk::display_width`/`wrap_styled` 是逐 grapheme 求和，provider 也与 grapheme 求和一致（19/19 ligature 无 layout mismatch）；因此**跨 grapheme 连字在当前 Rust 路径不构成用户可见错位**，属可接受残余（前提是不引入整串 width 作为布局口径）。

### 1.5 `main.ts` 与构建产物

- `cherry-studio-v1.9/src/renderer/src/tuiTerminal/main.ts`：
  - `convertEol: false`（61 行）、`allowProposedApi: true`（62 行）；
  - provider 在 `term.open(container)`（85 行）与 `api?.onData?.(...)`/`term.write`（98-99 行）之前 `register` + `activeVersion`（76-81 行）；
  - xterm `Terminal.ts:65-69` 确认 `unicode` getter 在 `allowProposedApi` 为真时才不抛错，`UnicodeService.ts:52-63` 注册/激活语义吻合。
- 构建产物 `cherry-studio-v1.9/out/renderer/assets/tuiTerminal-DgtEBYVZ.js`（26,184 bytes，mtime 2026-12-18 03:11:43）实测包含 `createEurekaUnicodeWidthProvider`、`eureka-unicode-width-0.2.3`、`allowProposedApi: true`、`convertEol: false`，且注册/激活位于 `term.open` 与 `onData` 之前（Python 读取 bundle 片段核对）；源码 mtime 02:51 < out 03:11，一致。
- TUI release `modules/模块16_TUI终端面/target/release/eureka-tui.exe`：size **2,930,176**，mtime **2026-12-18 03:20:56**；最后源码修改 `event_adapter.rs` 03:19:02 / `app.rs` 03:17:02，exe 晚于源码；`build/tui_build_round2.log` 显示 `Compiling eureka-tui` / `Finished release ... in 45.34s`，与产物 mtime 一致。未覆盖该产物、未重跑 release build。

---

## 2. Rust 折行/截断/滚动一致性审查

### 2.1 已闭环（代码阅读 + 现有测试）

- `cjk.rs:7-15` 全部以 `UnicodeWidthStr::width(grapheme)` 为宽度源，`wrap_text/truncate_display/display_width` 均为 grapheme-safe；
- `transcript.rs:1709-1739` `wrap_styled` 按 grapheme 折行，跨 span 的 ZWJ/组合簇不切（测试 2609-2618）；`truncate_chars` 为 grapheme 截断（1821-1835）；`window/tail_window` 走 `cjk::wrap_text`；
- `markdown.rs:381-398` `fit_cell` 使用 `display_width` + `truncate_display`（不切簇）；表格 `fit_widths`/预算检查 341-345 行；
- `layout.rs:1224-1235` `clip` grapheme-safe；`layout.rs:1213-1221` `short_id` grapheme-safe；`render_sidebar` 用 `clip`；`composer_cursor`（853-885）整簇按 `grapheme_width` 计算显示列；
- `cluster_tree.rs:148-159` 私有 `truncate_display` 已改走 `cjk::truncate_display`（不再 char 循环），新增 family/VS16/combining/keycap/flags 测试；
- 滚动/search 宽度上下文：
  - `ViewState::transcript_inner_width` / `transcript_len()`（`layout.rs:179-192`）镜像 `plan_bands`（含 sidebar + 2 边框）；
  - `scroll.rs:71-80` `tick`、Layout 鼠标/PageUp/PageDown（`layout.rs:1734-1739,1971-1976,2128-2144`）全部走 `transcript_len()`；
  - `app.rs:2065-2069` `scroll_to_line` clamp 与 `app.rs:2077-2093` `search_recompute` 使用 `inner_w`；`layout.rs:1645-1662` resize 时更新 `last_width`、`terminal.clear()` 并 `search_refresh()`；`layout.rs:1743-1746` Resize 事件同步 `last_width`；
  - 渲染入口 `styled_window_opts/styled_tail_opts` 传入 `Some(width)`（`transcript.rs:1377,1441`），状态行 `layout.rs:1115` / `548` 同宽上下文；`styled_len_at(Some(38))` 与渲染逻辑行数一致测试（2666-2684）。
- 可见路径逐 char 检查：`app.rs:3544` 仅 git HEAD hash fallback（ASCII 7 字符）；`markdown.rs:426/438/445` 仅 ASCII `#`/数字 marker 解析；`layout.rs:1809` modal filter char 计数（退格键索引）；`composer.rs` 光标仍 char 索引（已知残余，非显示宽度主路径）；`bridge/event_adapter.rs:696-699` fallback label 已 grapheme-safe（`child_fallback_label`）。

### 2.2 缺陷：半角片假名浊音 ratatui 实际 cell 宽度 +1（重要）

- `cjk.rs:7-8` `grapheme_width("ｶﾞ") = UnicodeWidthStr::width("ｶﾞ") = 2`，`wrap_text` 也按 2 计；
- 但渲染走 ratatui `Paragraph` → `Buffer::set_stringn`，其 `str::cell_width()`（`%USERPROFILE%\.cargo\registry\src\index.crates.io-1949cf8c6b5b557f\ratatui-core-0.1.2\src\buffer\cell_width.rs:34-45,66-75`）对每个 U+FF9E/U+FF9F 额外 `+1`；
- 我用仓库已编译的 `libratatui_core` 做了独立探针（`%TEMP%\opencode\verify_REND\ratatui_probe.rs`，`rustc` 直接链接 debug deps，未改仓库）：

```
str="ｶﾞ" str.width=2 symbol.cell_width=3 set_stringn_end=(3, 0)
str="ｶﾞX" str.width=3 set_stringn_end=(3, 0)  # max_width=3 时 X 被丢弃
str.width=3 但 cells: [0]="ｶﾞ"(w3) [1]=" " [2]=" " [3]=" "(无 X)
"半角ｶﾞ濁音" width=10，set_stringn(max10) end=(9,0)（超出计算宽）
```

即：折行/滚动认为行宽 3 可放入视口，ratatui 却需要 4 格；行尾字符会被静默丢弃，行中后续列偏移。`cjk.rs` 侧比 `UnicodeWidthStr` 多做 ratatui 兼容补偿，或 token 侧对半角浊音规范化，二者需统一；当前属于 K1/Rust 渲染闭环未闭合（`README_R` 第 5 条已登记该边角，但仍未收口）。

### 2.3 已知/新发现其他 Rust 边界

- `wrap_styled`/`cjk::wrap_text` 对 `cw > width` 的单个 grapheme 允许单独成行超过视口（`cjk.rs:94-100`，`transcript.rs:1728` 仅在 `cur_w>0` 时换行）；正常最小终端宽度下不触发，但严格「每行宽≤视口」在 width=1/2 极窄场景不成立（低风险）。
- `composer_cursor` 光标落在 grapheme 内部时用 `chars().take(partial)` 前缀宽度近似（`layout.rs:863-866`），`composer.rs` 光标为 char 索引；输入框光标位于 ZWJ/组合簇中间时可能偏差（已知残余）。
- `event_adapter` 的 child fallback label 用 `graphemes(true).take(12)`，按 12 个 grapheme 而非显示宽度截断；与本次宽度错位无直接关系，但若标签超宽可能截断长度语义不同（低风险）。

---

## 3. 写面/保护面核查

- **未触碰保护面**：按 2026-12-18 02:40 之后 mtime 扫描：
  - `public/**`：无近期修改（0 项）
  - `.trae/rules/**`：无（0 项）
  - `.eureka/rules|specs|skills|.anchors/**`：02:40 之后无修改（0 项）
  - 根 `AGENTS.md`：mtime 2026-12-10 12:15:33，未改
  - 根 `current-note.md`：mtime 2026-12-18 01:46:00（早于本批 02:45 开始），未被本批修改
- `cherry-write-surface.md` §BL（第 234-235 行）已登记 TUI 写面，逐文件列名恰为 3 个改动文件：
  - `main.ts`、`xtermUnicodeProvider.ts`（新）、`__tests__/xtermUnicodeProvider.test.ts`（新）；mtime 02:51-02:52，与扫描一致；
  - 边界包含不改 `modules/模块8_IDE协同面/**`、不改 `vitest.config.ts`、不写 `public/**`/`.eureka/**`、不重启/终止 live 进程——扫描未见越界文件。
- 模块16 改动文件均在变更档 §5.2 清单内（Cargo.toml/lock、ui 6 文件、app.rs、bridge/client.rs、bridge/event_adapter.rs）；readmodel 3 文件与 bridge `u0_http_bridge.py` 属叶 K 写面（非本复核主对象），同样未见 protected 面改动。
- 本轮复核未执行任何重启/杀进程/写仓库（除本报告）；临时探针仅在 `%TEMP%\opencode\verify_REND\`。

---

## 4. 残余评估

### 可接受/非阻断残余（有依据）

- **跨 grapheme 连字**（Arabic Lam-Alef、Hebrew Alef-ZWJ-Lamed、Tifinagh、Buginese、Old Turkic、Lisu、Kirat Rai 等）：Rust 整串 `UnicodeWidthStr::width` 会小于逐 grapheme 求和（本复核 15 条 cross 事件），但实际 TUI 布局 `display_width/wrap_styled` 是逐 grapheme 求和，provider 与逐 grapheme 求和一致（19/19 ligature 类别无 layout mismatch）；当前不造成用户可见错位。**失效条件**：未来若任何路径改用 `UnicodeWidthStr::width(整串)` 作布局/截断口径，则重新暴露。
- **U+17D8 单字宽 3**：xterm `UnicodeCharWidth` 值域仅 0/1/2，provider 钳为 2 与 Rust 差 1；TUI 不会主动生成该高棉符号，属可接受残余；若要全称一致需渲染侧剔除/替换或明确 note（`xtermUnicodeProvider.ts:23,889-899`）。
- **VS15 shrink 收缩类**（`⌚︎`、`⌛︎`、`⏩︎`、`🌍︎`、`💻︎`、`🕐︎` 等 SHRINK_RANGES + FE0E）：名义 provider 折叠=1 与 Rust 一致，但 `InputHandler.print` 无法负向 join，实际光标推进 2（+1 列）。属**低概率但真实可见**残余：仅显式控制符 U+FE0E 触发，模型/普通聊天文本很少输出文本呈现选择符；xterm API 无负向 join，单独 provider 侧不可修。判断：**不单独阻断，但需登记；如要消除，应在 Rust 侧规范化/剥离 FE0E 或避免输出缩宽序列**。`xtermUnicodeProvider.ts:956-971`，`InputHandler.ts:605-615`。
- **组合符夹在 emoji 基字与 VS16 之间**（`❤́️`/`⚠́️`）、**畸形 ZWJ/双肤色**（`😀‍#`、`😀‍☀`、`👨‍‍👩`、`👨️‍👩`、`🏽🏽`）：非标准/畸变序列；但若模型输出此类文本仍会造成 1-2 列漂移。当前归为**中低概率残余（非主阻断）**，建议 provider 状态机对 `ST_ZWJ` 后的非 emoji 宽 1 字符/双 ZWJ 做 Rust 语义对齐。

### 不能接受的可见缺口（必须修）

1. **Emoji modifier 文字默认基线 + 肤色**（+1 列）与 **base+VS16+modifier**（-2 列）：见 §1.3/§1.4。`xtermUnicodeProvider.ts:919-926`（`stateForFresh`）、`:942-954`（VS16）、`:998-1004`（skin tone）。复现：独立语料 `real_mixed_index_skin`（`好的 ☝🏽 完成` Rust layout 12 / xterm 13）、`real_mixed_victory_vs16_skin`（`好的 ✌️🏽 完成` Rust 14 / xterm 12）、`real_fullyq_victory_skin` 等。影响：真实聊天文本含带肤色手势/运动 emoji 时列坐标漂移 → 叠加 ratatui diff 仍产生错位/残影/偶发半字，正是本修复主诉症状。
2. **半角片假名浊音/半浊音 ratatui +1**：见 §2.2。`cjk.rs:7-8` 与 ratatui `cell_width.rs:34-45` 不一致；复现 `ｶﾞX` 在预算 3 下 X 被丢弃。影响：日文半角片假名文本行错位/截断。
3. **Khmer coeng 簇**（`ក្ក` Rust 1 vs xterm 2；`ខ្មែរ` 类）+1：`xtermUnicodeProvider.ts` 未实现 unicode-width 的 Khmer coeng 合并规则（`unicode-width-0.2.3/src/lookup.rs:186-189`）；高棉文文本可见错位（低频但确定）。
4. **U+2018/2019/201C/201D + FE01**（Rust 2 vs provider 1，-1）以及 **few rare sequences** 已登记为未覆盖；其中 FE01 属 Unicode 特殊规则，建议 provider 补表或 Rust 侧做字符归一化/剔除（`unicode-width` 规则见 `lookup.rs:142-147`）。

---

## 5. 建议

- 修 provider 状态机：`stateForFresh` 区分 `ST_TEXT` 中同时属于 Emoji_Modifier_Base 的码点（或增加 `ST_TEXT_MOD_BASE`），让 `ST_TEXT + skin-tone` 按 Rust 规则以宽 2 合并，同时保持非 modifier 文本基线不误合并；对 `base + FE0F + modifier` 镜像 `unicode-width 0.2.3` 的实测 4 列语义（或在 Rust 侧对这类序列做宽度规范化，但需与 provider 同步）。
- 修 Rust/ratatui 半角片假名：`cjk::grapheme_width` 需考虑 ratatui `cell_width` 对 U+FF9E/FF9F 的 +1，或改走与 ratatui 同源的宽度函数，并同步 provider/测试；至少补「半角浊音 + 行尾字符」回归测试（用 `Buffer::set_stringn`/真实 render 断言）。
- 补上 Khmer coeng、FE01 引号、emoji 基线+组合+VS16、ZWJ/双肤色等边界到跨语言语料，扩展 `xtermUnicodeProvider.test.ts` 的 corpus；评估是否接受 VS15 shrink 残余并在 Rust 侧规避。
- 保持本次已通过的宽度感知滚动/search/折行修复；在这些缺口闭合前不应宣称 K1 全称闭合或进入人类最终签收。

---

## 6. 实际运行命令与关键输出数字（复算入口）

1. `cargo test --offline`（workdir `modules/模块16_TUI终端面`，timeout 300s）：`641 passed; 0 failed; 1 ignored`（4.68s，exit 0）。
2. 经 Python subprocess：`vitest.cmd run src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts --project renderer`：`37 passed`（1 file，exit 0）。
3. RED env 抽查：`F42_TABLE_WIDE_RED=1 cargo test --offline table_overwide_truncates_to_region_red_first` → 0 passed/1 failed/exit 101；`F42_SANITIZE_RED=1 cargo test --offline sanitize_strips_control_chars_red_first` → 0 passed/1 failed/exit 101。
4. 独立跨语言对照：`python %TEMP%\opencode\verify_REND\run_verify.py`（构建临时 Rust 探针 offline：`unicode-width=0.2.3` + `unicode-segmentation=1.13.3`；225 条新语料 / 430 graphemes；TS 用 `xtermUnicodeProvider.ts`）→ `layout_grapheme_sum_cursor_mismatches: 48`、`nominal_total_mismatches: 54`、`per_grapheme_mismatches: 49`、`single_codepoint_wcwidth_mismatches: 0`、sets diff 全空；`realistic 8/22` 不一致。结果文件：`%TEMP%\opencode\verify_REND\compare_result.json`。
5. ratatui 独立探针：`python %TEMP%\opencode\verify_REND\run_ratatui_probe.py`（`rustc` 链接现有 debug deps，未改仓库）→ `ｶﾞ` symbol.cell_width=3（width=2）、`ｶﾞX` max_width=3 时 X 被丢弃。
6. 产物核对：`eureka-tui.exe` size 2,930,176 / mtime 2026-12-18 03:20:56；`tuiTerminal-DgtEBYVZ.js` size 26,184 / mtime 2026-12-18 03:11:43，bundle 含修复配置与 provider；源码 mtime 均早于对应产物。
7. 保护面扫描：public/.trae/rules/.eureka(rules|specs|skills|.anchors) 02:40 后 0 修改；AGENTS.md 12-10、current-note.md 01:46（早于本批）。

## 7. 复算入口/临时证据

- `%TEMP%\opencode\verify_REND\my_corpus.tsv`（新语料 225 条）
- `%TEMP%\opencode\verify_REND\rust_out.json`（Rust UnicodeWidthStr 逐 grapheme/整串实测）
- `%TEMP%\opencode\verify_REND\compare_result.json`（逐项 mismatch + summary）
- `%TEMP%\opencode\verify_REND\run_verify.py` / `compare.mts`（可重复执行；不写仓库）
- `%TEMP%\opencode\verify_REND\ratatui_probe.rs` / `run_ratatui_probe.py`（ratatui cell_width 探针）
- `%TEMP%\opencode\verify_REND_cargo_test.log`
