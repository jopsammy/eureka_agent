# TUI 渲染错位修复 — 第二轮独立复核报告（verify_REND_round2）

- 复核对象：2026-12-18 第二轮修复（provider 14 态 + Rust `normalize_visible`/`grapheme_width` ratatui 对齐 + 构建产物）
- 角色：独立复核叶（fresh context；不信任实现者自述；未改任何源码/配置；只写本报告与 `%TEMP%\opencode\verify_REND2\` 临时文件；未动 live 进程；未调用 question）
- 关联：第一轮报告 `test_reports/tui_render_order_20261218/verify_REND.md`（当时结论 FAIL）
- 变更档：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md` §六/§七
- 报告路径：`test_reports/tui_render_order_20261218/verify_REND_round2.md`
- task_id：由拉起方从 `task` 工具结果捕获（本叶不可见自身 task_id）

## 结论：PASS（第二轮范围内；残余已逐项核验为低风险/不可由实际 TUI 输出触发，存在非阻断注意项）

第二轮声称的阻断/重要问题均已独立复验消解：生产 emitted 路径 `realistic` 30/30（本复核语料）与 26/26（发布方语料）**0 mismatch**；`cjk::grapheme_width` vs ratatui `CellWidth` 逐字素 **0 mismatch**；`U+17D8` 4 条 + `😀‍☀` 1 条残余经复核确认属极低风险且已登记；`664 passed / 0 failed / 1 ignored`、`52 passed`、构建产物哈希/时间戳/内容与变更档一致；保护面未触碰。非阻断注意项见 §6。

---

## 1. 独立复跑测试（真实数字）

1. `cargo test --offline`（workdir `modules/模块16_TUI终端面`，timeout 300s）：
   - **`664 passed; 0 failed; 1 ignored`**，`finished in 4.78s`，exit 0（日志：`%TEMP%\opencode\verify_REND2_cargo_test.log`）。
   - 定向复跑 `cargo test --offline halfwidth_kana_at_width3_keeps_trailing_x_red_first` → `1 passed`，exit 0；
   - 定向复跑 `cargo test --offline render_ui_normalizes_visible_text_red_first` → `1 passed`，exit 0。
2. Cherry provider vitest（经 Python subprocess 调 `vitest.cmd`，非直接 node）：
   - `vitest.cmd run src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts --project renderer`
   - **`1 file passed; 52 tests passed`**，exit 0（耗时 2.33s）。
3. 变更档 §7.4 的 Cherry 构建日志耗时与 `build/cherry_build_round2.log` 末尾 `built in 8.46s` 存在文字差异（文档写 15.4s）；**产物哈希/大小/mtime 全部一致**，属非实质证据文字出入。

---

## 2. 宽度一致性独立复算（不依赖发布方脚本/结果）

临时目录 `%TEMP%\opencode\verify_REND2\`：

- 语料：本复核 251 条（上轮 225 条 + 26 条补充：`ｶﾞX`/`ﾊﾟX`/`ﾜﾞ`/`ｳﾞ`/`ｦﾞ`/孤立 marks/realistic 变体/边界 FE 等），另对发布方 `round2/corpus.tsv`（231 条）做独立复跑。
- Rust 探针：用 `rustc` 直接链接仓库 `target/debug/deps` 的 `ratatui_core`/`unicode_width`/`unicode_segmentation` rlib，并用 `#[path = "D:/eureka_agent/modules/模块16_TUI终端面/src/ui/cjk.rs"] mod cjk;` **直接编译真实仓库 `cjk.rs`**（未复制/未改编逻辑），调用真实 `cjk::normalize_visible` / `cjk::grapheme_width` / `cjk::display_width` / `cjk::wrap_text` 及真实 ratatui `CellWidth::cell_width` / `Buffer::set_stringn`。
- JS 侧：`tsx.cmd` 直接 import 仓库 `xtermUnicodeProvider.ts`，按 `InputHandler.print` 语义模拟光标推进（含负向 join 不执行分支）。

关键结果（`%TEMP%\opencode\verify_REND2\compare_r2.json` / `compare_publisher.json`，`rust_r2.json` / `rust_publisher.json`）：

| 指标 | 本复核 251 语料 | 发布方 231 语料 |
|---|---|---|
| emitted nominal vs Rust cjk 布局 mismatch | **5** | **5** |
| emitted cursor vs Rust cjk 布局 mismatch | **5** | **5** |
| emitted per-grapheme mismatch | **6** | **6** |
| emitted cjk grapheme vs ratatui CellWidth mismatch | **0** | **0** |
| realistic emitted cursor mismatch | **0 / 30** | **0 / 26** |
| raw nominal vs Rust UnicodeWidthStr grapheme sum mismatch | 5（U+17D8×4 + `😀‍☀`×1） | 5（同） |
| raw cursor vs Rust UnicodeWidthStr grapheme sum mismatch | 16（上述 5 + VS15 shrink 11） | 16（同） |
| raw realistic cursor mismatch | 1（仅 `real_vs15_watch`，emitted 已消除） | 1（同） |
| `normalize_visible` 非幂等 | 0 | 0 |
| emitted 仍含 FE00..FE0E / FF9E/FF9F | 0 / 0 | 0 / 0 |
| normalize 改写条目数 | 59 / 251 | 49 / 231 |

按类别（emitted cursor mismatch/总数）：`realistic 0/30`、`skin_tone 0/20`、`kana 0/19`、`vs15 0/15`、`vs16 0/32`、`fevar 0/9`、`zwj 1/29`（唯一 `zwj_grin_sun_text`）、`khmer 4/9`（全部为 `U+17D8` bejyal 4 条；coeng 5 条全 0）、其余 ascii/cjk/emoji/tag/flags/keycap/combining/misc/ligature/mixed 全 0。

上轮全部阻断/重要样例逐条核验（本复核语料 emitted cursor）：
- `☝🏽`、`✌🏽`、`✍🏽`、`🏋🏽`、`🏌🏽`、`🕵🏽`、`🖐🏽`、`⛹🏽`（文字默认 emoji + 肤色）→ 全部 0 mismatch（`☝🏽` emitted=2、`✌🏽`=2）；
- `✌️🏽`、`☝️🏽`、`✍️🏽`、`🏋️🏽`、`🕵️🏽‍♂️`、`🕴️🏽` → normalize 剥离肤色前 FE0F 后 emitted=2，三端 0 mismatch；
- 半角片假名/Latin/语境（`ｶﾞ`、`ﾊﾟ`、`ｶﾞX`、`半角ｶﾞ濁音`、`ﾜﾞ`、`ｳﾞ`、`ｦﾞ`、孤立 `ﾞ`/`ﾟ`、`AﾞB`）→ emitted 全部 0 mismatch；
- VS15（`⌚︎` 等 15 条）、FE01（9 条）、Khmer coeng 5 条、Combining+VS16（`❤́️`/`⚠́️`）、malformed/double ZWJ、双肤色、`😀‍#`、`😀‍☀️`、`zwj_double`、`skin_two_alone`、`emoji_zwj_*` → emitted 0 mismatch；
- realistic 8 句（`好的 ☝🏽 完成`、`好的 ✌️🏽 完成` 等）→ 全部 emitted 0 mismatch。

### 2.1 `ｶﾞX` 宽 3 视口独立验证

- 真实 `cjk::wrap_text("ｶﾞX", 3)` → `["ガX"]`；用真实 ratatui `Buffer::empty(Rect(0,0,3,1))` + `set_stringn(0,0,"ガX",3)` → `end=(3,0)`，cells = `ガX`（不丢 X、不越界）；宽 2 视口 → 行 `["ガ","X"]`，`ガ` 占 2、`X` 占 1 且无越界（`%TEMP%\opencode\verify_REND2\kana_sim.txt`）。
- 仓库 TestBackend 测试 `halfwidth_kana_at_width3_keeps_trailing_x_red_first` 独立复跑通过（1 passed）。

### 2.2 实际显示路径覆盖审计（`normalize_visible` 是否全覆盖）

逐路径核对结果：**所有实际渲染入口都经过 normalize/wrap/clip 或 sanitize_line**：
- transcript：`logical_rows`（`transcript.rs:1000-1114`）与 `styled_logical_lines_opts`（`:1205-1320`）对各 part 的 head/正文/工具输出/错误/meta 均 `normalize_visible`/`sanitize_text`；`push_styled_part`（`:1513-1555`）User/Assistant/Reasoning/Tool/System/Error 全部走 `sanitize_text` 或 `push_prefixed_styled`；markdown `render_block_width`（`markdown.rs:92-176`）整段 normalize；`wrap_styled`（`transcript.rs:1711-1742`）对每个 span 再 normalize；
- markdown/table：`render_block_width`/`fit_cell`（`markdown.rs:93,382-400`）；`render_table` 输入已规范化；
- status/banner/hint：`status_line` 末尾统一 `normalize_span`（`layout.rs:1146-1155`）；`hint_text`（`:889-899`）；`error_banner` 在 status span 中规范化；
- sidebar/cluster_tree：`render_sidebar` 用 `clip`（`layout.rs:717,1236-1248`）；`cluster_tree.rs::render_lines_limited` 仅在测试中使用，实际 sidebar 不走它（见 §6 注意项）；
- modal/pending/palette/whichkey/toast：`render_pending` body normalize + id `short_id` normalize（`layout.rs:1250-1293,1224-1233`）；`render_info/confirm/list_modal`（`:1307-1465`）；`render_palette`（`:1467-1527`）；`render_whichkey`（`:1529-1578`）；`render_toast` 经 `clip`（`:1584-1595`）；
- composer/badge/cursor：`clip`（`:1236-1248`）、`fit_badge` normalize（`:763-781`）、`composer_cursor` normalize prefix/g（`:855-887`）；
- home/title：`transcript_title`（`:597-607`）、`render_home` tier（`:611-616`）、`desired_title` 经 `short_id`；`render_too_small` 经 `wrap_text`；`render_home` 其余为静态字面量；
- 未发现 `Span/Line/Paragraph` 直接把未规范化用户文本送入 ratatui 的路径（grep + 逐函数阅读）；直接 `stdout` 仅 `--version` 静态输出，其余写日志/文件。
- 搜索：`search_transcript`（`transcript.rs:159-185`）同时 normalize query 与 styled lines；高亮坐标在规范化后的行文本上，与显示一致。

### 2.3 文本语义/搜索/复制维度

- 原始数据未改写：`Part.text` / composer buffer 保留原文；`normalize_visible` 只作用于显示层（wrap/truncate/sanitize_line/render 路径）；composer 提交仍发送原始 buffer（半角假名输入上游仍为原文）。搜索在规范化等价类上工作（query 也 normalize）。
- 规范化是**有损显示变换**：半角假名→全角（视觉等价，已接受）；剥离 U+FE00..FE0E（VS15/FE01 等）；剥离肤色前 FE0F；孤立/不可合成 U+FF9E/FF9F 被丢弃（`normalize_visible("AﾞB") == "AB"`、`normalize_visible("ﾞ") == ""`，见 `cjk.rs:124-137` 与测试 `:401-411`）。因此终端内选中复制得到的是规范化文本（非原始字节）；代码块/文件名/工具输出若含半角假名，显示字形/宽度变为全角；搜索对 `ｶ` 等未合成半角前缀不再命中已显示的 `ガ`（查询 `ｶﾞ` 会 normalize 为 `ガ` 正常命中）。这些属已声明的视觉等价/低概率内容保真代价，非阻断；若要求逐字节保真显示/复制需另行设计（见 §6）。

---

## 3. provider 状态机与残余逐条核验

- 14 态状态机（`xtermUnicodeProvider.ts:915-1172`）新增 `MOD_BASE_RANGES`（40 区间，`:850-891`）、`KHMER_ELIGIBLE`（30 码点，`:895-899`）；raw 对照实测：`skin_tone` 20/20、`vs16` 32/32、`fevar` 9/9、`kana` raw provider 逐码点与 UnicodeWidthStr 一致（kana raw `UnicodeWidthStr=2`、provider=2；cjk/ratatui 因 +1 规则=3，由 normalize 解决）、Khmer coeng 5/5、双 ZWJ/双肤色/`😀‍#` 均与 Rust 一致。
- raw 残余严格复现发布方声明：nominal 5 = U+17D8 4 条 + `😀‍☀` 1 条；cursor 16 = 上述 5 + VS15 shrink 11 条。
- emitted 残余：与 raw 相同 5 条（U+17D8×4、`😀‍☀`×1），其余全部 0。逐条判断：
  1. **U+17D8（4 条，raw+emitted）**：Rust/ratatui 单字宽 3，xterm `UnicodeCharWidth` 上限 2 → provider 钳 2（delta -1，连续两字 -2）。极罕见 Khmer SIGN BEYYAL，TUI 静态 chrome 不产生；`normalize_visible` 未处理。属**可接受残余**（若要求全称 0 需对拒绝/替换该码点做产品决策；有损替换可能损正文，保留有理由）。位置：`cjk.rs:33-141`、`xtermUnicodeProvider.ts:953-965`。
  2. **`😀‍☀` = U+1F600 U+200D U+2600（无 VS16，1 条，raw+emitted）**：Rust=3（`☀` 无 VS16 非 emoji presentation），provider 需同时支持合法 `😀‍☀️`=2；xterm 流式 `charProperties` 无前瞻，不能两者兼得；当前优先合法序列。畸形 ZWJ + 文本默认 emoji 无 VS16，模型正常输出概率极低。**可接受残余**；位置 `xtermUnicodeProvider.ts:1107-1122` / `cjk.rs:94-141`（normalize 未改写）。
  3. **VS15 shrink（raw-only 11 条 cursor）**：生产路径 normalize 剥离 FE00..FE0E（`cjk.rs:103-109`），emitted 已 0；已审计所有显示入口均过 normalize；实际 TUI 输出不触发。位置：`cjk.rs:94-141`、`xtermUnicodeProvider.ts:1076-1088`。
  4. **跨 grapheme 连字整串宽度事件**：`ratatui Line::width()` 整串 vs 逐 grapheme 有差异（本复核 `emitted_cursor_vs_rat_line` 20 条含残余+连字；`emitted_rat_cjk_mismatch=0`）；实际 ratatui `Buffer::set_stringn`/Paragraph 按 grapheme `CellWidth` 放置，TUI 折行用逐 grapheme `display_width`，三端放置一致；非可见错位。

---

## 4. 构建产物与配置核验

- `modules/模块16_TUI终端面/target/release/eureka-tui.exe`：size **2,937,856**，mtime **2026-12-18 03:59:01**；SHA256 `0E3E3D793A5E47B305CA40C0C159BAC7FD419F3A463D64C2CAC60D6B6F946EB6`。最后修改源码 `layout.rs` 03:55:29 / `cjk.rs` 03:55:27，exe 晚于全部源码；`build/tui_build_round3.log` 显示 `Finished release ... in 52.13s`（与产物 mtime 一致）。
- Cherry `out/`：`out/main/index.js` size 27,255,656 / mtime **03:59:14** / SHA256 **`F0807E88212C3AD37FF3B117266A48E1C6335A0E67B4FCF889F9FE585B93F757`**；`out/renderer/assets/tuiTerminal-CogJeKV5.js` size **29,802** / mtime **03:59:22** / SHA256 **`57EE44A6E89D8A394E5FAE60713CA8DB9AA46005F53A3BA9CF707DA8CA166144`**，与变更档 §7.4 一致。
- 新资产仅 `tuiTerminal-CogJeKV5.js`（旧 `tuiTerminal-DgtEBYVZ.js` 已不存在，替换完成）；bundle 实测含 `allowProposedApi: true`、`convertEol: false`、`createEurekaUnicodeWidthProvider`、`eureka-unicode-width-0.2.3`、`MOD_BASE_RANGES`、`ST_KHMER_PENDING`、`ST_TEXT_BLOCKED`、`ST_EMOJI_MOD_BASE`、`activeVersion`、`register(`，注册/激活在 `term.open` 与 `api?.onData?.(...)` 之前。
- `main.ts` 本轮未改（mtime 02:51:39），`convertEol: false` / `allowProposedApi: true` / 首次写前注册激活仍成立；provider 源 mtime 03:52:24、测试 03:56:10 早于新 out 03:59:22。
- 证据目录 `round2/` 文件齐全（`corpus.tsv` 231 条、`raw_compare.json`、`emitted_compare.json`、`green_vitest.log`、`red_vitest.log`、`README.md` 等）；我独立复跑结果与其关键数字一致（raw 5/16、emitted 5/5/6、realistic 0、cjk vs ratatui 0）。

---

## 5. 写面/保护面核查

- 03:30 之后扫描：`public/**`、`.trae/rules/**`、`.eureka/rules|specs|skills|.anchors/**` **均无修改**；根 `AGENTS.md` mtime 2026-12-10；根 `current-note.md` mtime 2026-12-18 01:46（早于本轮 03:30）；`cherry-write-surface.md` mtime 02:45:57 未改。
- `cherry-studio-v1.9/src` 03:30 后仅改 `tuiTerminal/xtermUnicodeProvider.ts`（03:52:24）与 `__tests__/xtermUnicodeProvider.test.ts`（03:56:10）；`main.ts` 未改；均在 `cherry-write-surface.md` §BL（TUI 三文件逐文件列名）范围内。
- 模块16 03:30 后改动：`ui/{layout,cjk,transcript,markdown}.rs`、`app.rs`、`bridge/event_adapter.rs`（均属变更档 §5.2/§6.3 写面）；未触碰 `module8`/`vitest.config.ts`/`public`/`.eureka`；未重启/未杀进程（本复核未执行任何进程操作）。

---

## 6. 残余与非阻断注意项（建议登记，不影响 PASS）

1. **`normalize_visible` 的有损边界**：孤立 `U+FF9E/FF9F` 被静默丢弃（`AﾞB`→`AB`、`ﾞ`→``）；`U+FE00..FE0E` 全部剥离（VS15/FE01/部分变体选择符）；半角假名→全角在代码块/工具输出/文件名也生效；复制/搜索基于规范化文本（原始存储不变，composer 提交仍原始）。已确认与用户要求中「半角假名→全角属可接受视觉等价」一致，但 `AﾞB`/`ﾞ` 的内容保真损失建议在残余登记中注明；若后续要求正文逐字保真，可改为映射可见占位/仅在渲染层处理而非改字形集合。
2. **`cluster_tree.rs::truncate_display` 早返未 normalize**（`:148-159`）：`if display_width(s) <= max_width { return s.to_string(); }` 对**未规范化**的 `ｶﾞ` 等会原样返回（raw cjk 宽 3 与 provider2 不一致）；但 `render_lines_limited` 当前仅测试调用，实际 sidebar 走 `layout.rs::render_sidebar` → `clip`（已 normalize），故当前不可触发；建议后续让该 helper 先 normalize 保持公共 API 一致。
3. **`composer_cursor` 簇内光标**：光标落在多字符 grapheme 中间（如 `ｶ`/`ﾞ` 之间）时以规范化前缀近似，与规范化后 `ガ`(宽2) 可能差 1 列；正常整簇/末尾光标正确，低风险既有边角。
4. **`wrap_styled` 跨 span 合并**：规范化把跨 span 的 `ｶ`+`ﾞ` 合成 `ガ` 时取首 span 样式（样式归属边角，不影响宽度）。
5. **残余实测**：`U+17D8` 4 条、`😀‍☀` 1 条（§3）；均 realistic 0、极低风险；VS15 raw-only 已由生产 normalize 拦截。

---

## 7. 实际命令与关键输出汇总

1. `cargo test --offline`（模块16）：**664 passed; 0 failed; 1 ignored**（4.78s，exit 0）；定向 `halfwidth_kana_at_width3_keeps_trailing_x_red_first`、`render_ui_normalizes_visible_text_red_first` 各 1 passed。
2. `vitest.cmd run src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts --project renderer`（经 Python subprocess）：**52 passed / 1 file**，exit 0。
3. 独立探针 `python %TEMP%\opencode\verify_REND2\run_probe.py`（rustc 链接仓库 debug rlib + 直接 `#[path]` 编译真实 `cjk.rs`）→ 251 语料 / 231 发布方语料；`compare_r2.mts`（tsx）输出见 §2 表；关键：`emitted_nominal=5`、`emitted_cursor=5`、`emitted_per_grapheme=6`、`emitted_rat_cjk_mismatch=0`、`realistic=0/30`（发布方 0/26）；`%TEMP%\opencode\verify_REND2\kana_sim.txt` 验证 `ガX` 宽 3。
4. 产物：exe 2,937,856 / 03:59:01；out main index hash `f0807e...` / 03:59:14；asset `tuiTerminal-CogJeKV5.js` 29,802 / 03:59:22 hash `57ee44a6...`，旧资产已移除，bundle 含新状态机符号与正确配置。
5. 保护面：public/.eureka(rules|specs|skills|.anchors)/.trae/rules 03:30 后 0 修改；AGENTS.md 12-10；current-note.md 01:46；BL 登记三文件。

## 8. 复算入口/临时证据

- `%TEMP%\opencode\verify_REND2\my_corpus_r2.tsv`（251 条新语料）
- `%TEMP%\opencode\verify_REND2\rust_r2.json` / `rust_publisher.json`（真实 cjk.rs + ratatui CellWidth 实测）
- `%TEMP%\opencode\verify_REND2\compare_r2.json` / `compare_publisher.json`（provider raw/emitted 对照）
- `%TEMP%\opencode\verify_REND2\kana_sim.txt`（`ｶﾞX` 宽 2/3/4/5 wrap + ratatui Buffer 放置）
- `%TEMP%\opencode\verify_REND2\r2_probe.rs` / `run_probe.py` / `compare_r2.mts`（可复算；不写仓库）
- `%TEMP%\opencode\verify_REND2_cargo_test.log`
