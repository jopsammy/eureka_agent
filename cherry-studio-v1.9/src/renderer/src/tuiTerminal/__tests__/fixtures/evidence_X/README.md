# 叶 X 证据 — TUI xterm Unicode width provider（2026-12-18）

## 范围 / 改动文件（仅三文件 + 本证据目录）

- `cherry-studio-v1.9/src/renderer/src/tuiTerminal/main.ts`
  - 新增 `allowProposedApi: true`（`terminal.unicode` 需此 proposed API）；
  - `convertEol: true` → `false`（TUI 输出自带 `\r\n`，不得自动回车）；
  - 在 `term.open(container)` 与任何 `onData`/`write` 之前注册并激活 `EurekaUnicodeWidthProvider`
    （`unicodeApi.register(unicodeProvider)` + `activeVersion = version`）；
  - 既有 WCO / fit / ResizeObserver / fonts.ready / DPR 逻辑保持不变。
- `cherry-studio-v1.9/src/renderer/src/tuiTerminal/xtermUnicodeProvider.ts`（新）
  - `EurekaUnicodeWidthProvider` 实现 xterm v6 `IUnicodeVersionProvider` 结构（`version` / `wcwidth` / `charProperties`）；
  - 宽度表由 Rust `unicode-width 0.2.3` 实测导出（`WIDTH_RANGES` / `WIDEN_RANGES` / `EMOJI_JOIN_RANGES` / `SHRINK_RANGES`）；
  - packed property 布局与 `@xterm/xterm@6.0.0` `UnicodeService` 逐位一致：
    `((state & 0xffffff) << 3) | ((width & 3) << 1) | (shouldJoin ? 1 : 0)`；
  - 24-bit `state` 聚类状态机：`ST_NONE / ST_EMOJI / ST_ZWJ / ST_TEXT / ST_SHRINK`，覆盖
    ASCII / CJK / emoji / VS16 / VS15 / ZWJ / skin-tone / RI flags / keycap / combining marks。
- `cherry-studio-v1.9/src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts`（新）
  - provider 分类语义单测 + 跨语言语料逐 grapheme/整串断言 + main.ts 配置静态断言（37 tests）。

## 根因确认

- **确认**：xterm.js v6 默认 `UnicodeV6` 对 >= U+10000 的 emoji 码点返回 width=1，而 Rust
  `unicode-width 0.2.3` 对 emoji / emoji presentation sequence / ZWJ 序列 / keycap 计 2；
  旧 provider 下语料对照出现 **22 处不一致**（见 `red_vitest.log`），每个 emoji 使 xterm 光标
  少走 1 列，与 ratatui MoveTo 列坐标不一致 → 错位/残影。同时 `main.ts` 原为 `convertEol: true`
  且未注册自定义 provider。

## 红先证 → 绿（原始数字）

- **RED**（`red_vitest.log`，2026-12-18 02:52）：旧语义（`UnicodeV6` 原样移植）对同一 Rust 语料
  `expected [ …(22) ] to deeply equal []` → **1 failed / 1 passed / 2 total**，退出码 1。
  典型差异：`😀 rust=2 js(legacy)=1`、`⚠️ rust=2 js(legacy)=1`、`👨‍👩‍👧‍👦 rust=2 js(legacy)=4`、
  `👨🏽‍💻 rust=2 js(legacy)=3`、`1️⃣ rust=2 js(legacy)=1`。
- **GREEN**（`green_vitest.log`，v3.2.4 renderer project）：`Test Files 1 passed (1)`，
  `Tests 37 passed (37)`，退出码 0。
- **跨语言对照实际执行**（`run_cross_language.py`）：
  1. Rust 临时程序仅落在 `%TEMP%\opencode\tui_width_probe`（仓库内无临时代码/Cargo 项目），
     `cargo build --offline --release`（`unicode-width =0.2.3`, `unicode-segmentation =1.13.3`）
     读取 `corpus.tsv` → 重写 `rust_widths.json`；
  2. `compare_corpus.mts`（tsx）用 JS provider 逐条折叠并与 `rust_widths.json` 断言相等 →
     `total_cases: 40, mismatches: 0`，逐条结果落 `corpus_compare.json`（`corpus_summary.md` 摘要）；
  3. vitest 37/37 绿。（`compare_corpus.log` / `green_vitest.log`）

## 语料摘要（每类 Rust vs JS 宽度）

完整 40 条见 `corpus_summary.md` / `corpus_compare.json`；各类代表：

| 类别 | 样本 | Rust | JS | 结果 |
|---|---|---|---|---|
| ascii | `A` / `Hello, Eureka!` | 1 / 14 | 1 / 14 | 一致 |
| cjk | `中` / `中文测试` | 2 / 8 | 2 / 8 | 一致 |
| emoji | `😀` / `🚀🔥` | 2 / 2,2 | 2 / 2,2 | 一致 |
| VS16 | `⚠️` / `❤️` / `☀️` / `©️` | 2 | 2 | 一致 |
| VS15 | `☀︎` / `❤︎` / `⌚︎`(nominal) / `😀︎` | 1 / 1 / 1 / 2 | 1 / 1 / 1 / 2 | 一致（见残余 1） |
| ZWJ | `👨‍👩‍👧‍👦` / `❤️‍🔥` / `😀‍😀` / `👩‍💻` | 2 | 2 | 一致 |
| skin-tone | `👍🏽` / `👨🏽‍💻` / `🏽` | 2 | 2 | 一致 |
| flags(RI) | `🇨` / `🇨🇳` / `🇨🇳🇺🇸` | 1 / 2 / 2,2 | 1 / 2 / 2,2 | 一致 |
| keycap | `1️⃣` / `#️⃣` / `*️⃣` / `1⃣` | 2 / 2 / 2 / 1 | 2 / 2 / 2 / 1 | 一致 |
| combining | `e\u0301` / `e\u0301\u0302` / `中\u0301` / `😀\u0301` | 1 / 1 / 2 / 2 | 1 / 1 / 2 / 2 | 一致 |
| tag | `🏴󠁧󠁢󠁥󠁮󠁧󠁿` | 2 | 2 | 一致 |
| mixed | `工具 🚀 完成 ✅` / 混合串 | 15 / 13 | 15 / 13 | 一致 |

## 残余 / 未闭合项（机制限制，如实记录）

1. **VS15 收缩类（SHRINK_RANGES，如 `⌚︎` U+231A+FE0E）**：
   - Rust 宽度 = 1；
   - provider 的 xterm `getStringCellWidth` 折叠（`width - precedingWidth` 允许负增量）名义结果 = 1，
     语料断言一致；
   - 但 xterm `InputHandler.print` 在基线已按宽 2 前进光标后，join 收缩（delta<0）只更新 cell width、
     **无法把光标回退 1 列**（`for (let delta = chWidth - oldWidth; --delta >= 0;)` 对负值不执行）。
     实际缓冲区游标仍为 2 列 → 该稀有序列存在 1 列潜在漂移。除非 R 侧输出此类 VS15 收缩序列，否则不影响；
     需要时由渲染侧避免该组合或等待上游 API 支持。
2. **`U+17D8` KHMER SIGN BEYYAL（unicode-width 单码点宽 3）**：xterm `UnicodeCharWidth` 值域仅
   0|1|2 → 运行时钳为 2（残余 1 列）。TUI 不会输出该字符。
3. **跨 grapheme 连字（Arabic Lam-Alef、Hebrew Alef-ZWJ-Lamed、Tifinagh/Lisu/Buginese/Old Turkic/Kirat Rai 等）**：
   Rust `UnicodeWidthStr::width(整串)` 会跨 grapheme 合并计 1；K1 契约的宽度口径是
   `width(grapheme)`（逐 grapheme），provider 与逐 grapheme 宽度一致；R 侧按 grapheme 折行即可保持一致。
4. **未做真实 GUI / 重启 Cherry 活测**：按契约由组级 lead / 主线程重启 Cherry 后负责真实 TUI 活测；
   本叶只验 provider 语义、main.ts 配置静态断言与跨语言语料。
5. main.ts 未在 jsdom 中实跑 `Terminal`（xterm DOM renderer 需真实浏览器环境）；注册顺序通过源码
   位置断言 + `allowProposedApi`/`convertEol` 断言覆盖，真实运行由后续活测确认。

## 复算命令

```powershell
# 一键复算：重建 %TEMP% Rust 探针 → 重写 rust_widths.json → JS 对照 → vitest
python D:\eureka_agent\test_reports\tui_render_order_20261218\evidence_X\run_cross_language.py

# 仅 JS 对照（需已有 rust_widths.json）
python D:\eureka_agent\test_reports\tui_render_order_20261218\evidence_X\run_compare.py

# 仅 vitest（经 Python subprocess 调 vitest.cmd，单次 ≤5min）
python D:\eureka_agent\test_reports\tui_render_order_20261218\evidence_X\run_vitest.py green_vitest.log
```

## 证据文件清单

- `corpus.tsv`：共同语料（id / category / 码点十六进制）
- `rust_widths.json`：Rust `unicode-width 0.2.3 + unicode-segmentation 1.13.3` 实测结果
- `corpus_compare.json` / `corpus_summary.md`：Rust vs JS 逐条对照
- `compare_corpus.mts` / `run_compare.py` / `run_vitest.py` / `run_cross_language.py`：可复算脚本
- `red_vitest.log` / `green_vitest.log` / `compare_corpus.log`：原始输出
