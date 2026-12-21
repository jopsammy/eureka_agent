# W7N — TUI 布局与配色 急诊叶 交付

> 角色：f42 · 7N 急诊叶（布局断裂 + 配色）。唯一写者：`src/ui/{layout.rs,theme.rs}`（transcript.rs 未改）；`src/app.rs` 未改（新增字段落在 `ViewState`，经 `ViewState::default()` 自动传播）。
> 纪律：先取真实帧再判；一切判定附可复算证据。取证脚本内置代码级时间墙（`test_reports/f42/_harness/deadline.py`），只按自身 PTY pid 清理。

---

## 0. 一句话结论（先行）

对 **当前 release `F0445A7C…`** 在 **80x24 / 100x30 / 120x40** 三尺寸、各 2 帧（首屏 + 输入一行）取证：**4 段纵向布局本已成立**（区域和 == rows、无重叠、无越界），**配色本已是真 Solarized Dark 24-bit**（base03 全屏 100%）。即：任务所述「排布全炸 / 配色显然不对」**在 `F0445A7C` 上不可复现**——相关结构修复（toast 落 hint 行、欢迎屏、4 段切分）已存在于该构建。

**真实存活缺陷（已修）**：① `/theme solarized` 与说明文字粘连（无空格）；② 缺少「终端不支持 truecolor 时显式提示已降级」——这是「配色不对」在**非 truecolor 终端**上的唯一静默路径，已补检测 + 可见提示。
**新增硬化（任务 C）**：布局不变量矩阵测试 + 主题 base03 渲染断言，均红先证两跑。

---

## 1. 取证方法

- 驱动：`test_reports/f42/mdlt/harness/pty_driver.py`（headless ConPTY，pywinpty）。
- 脚本：`test_reports/f42/waves/7N/forensics.py`（三尺寸×2帧）、`extended.py`（窄/宽/多行/resize）、含 `deadline.py` 代码级墙。
- 帧文件：`test_reports/f42/waves/7N/{before,after}/<WxH>_{f1_home,f2_typed}.txt`（含行号/列号网格）、`*.raw`（原始 ANSI 字节，ESC 转 `<ESC>`）。
- 区域矩形：从真实帧的边框角 `┌┐└┘` 实测，而非按代码推算。

---

## 2. 三尺寸 before/after 区域矩形

> before = `F0445A7C…`（sha256 `F0445A7C…249A1792`）；after = `DB15C8F1…`。二者矩形**逐格相同**（布局本就正确）。行区间为闭区间 `[r0..r1]`。

| Size | 区域 | before (r0,c0,r1,c1) | after (r0,c0,r1,c1) |
|---|---|---|---|
| 80x24 | transcript | (0,0,20,79) | (0,0,20,79) |
| 80x24 | sidebar | —（<100 自动隐藏） | — |
| 80x24 | composer | (21,0,21,79) | (21,0,21,79) |
| 80x24 | hint | (22,0,22,79) | (22,0,22,79) |
| 80x24 | status | (23,0,23,79) | (23,0,23,79) |
| 100x30 | transcript | (0,0,26,66) | (0,0,26,66) |
| 100x30 | sidebar | (0,67,26,99) | (0,67,26,99) |
| 100x30 | composer | (27,0,27,99) | (27,0,27,99) |
| 100x30 | hint | (28,0,28,99) | (28,0,28,99) |
| 100x30 | status | (29,0,29,99) | (29,0,29,99) |
| 120x40 | transcript | (0,0,36,79) | (0,0,36,79) |
| 120x40 | sidebar | (0,80,36,119) | (0,80,36,119) |
| 120x40 | composer | (37,0,37,119) | (37,0,37,119) |
| 120x40 | hint | (38,0,38,119) | (38,0,38,119) |
| 120x40 | status | (39,0,39,119) | (39,0,39,119) |

**不变量**（三尺寸 × 2 帧，before 与 after 皆满足）：
- `band_h + composer_h + hint(1) + status(1) == rows`（80=24，100=30，120=40）；
- `borders_contiguous = true`（transcript 底边紧接 composer，无缝隙/无重叠）；
- `last_row_has_content = true`（status 行有内容，未写到 rows 之外）；
- 100/120 两侧栏与 transcript 底边对齐，无覆盖。

补充扩展取证（before，`extended.py`）：40x15 / 60x20 / 200x50 / 100x30 多行输入（Ctrl-J×2）均 `sum == rows`、无重叠（多行 composer_h=3 时 transcript 相应收缩）。
内容态取证（`F42_SNAPSHOT_DIR`，before）：80x24 / 140x40 会话含 markdown/code/diff/工具聚合 `$ ✓ bash done` 全部在 transcript `inner` 内，无溢出、无压输入区。

---

## 3. 断点根因（file:line）

任务给的「大概率在 `layout.rs:233-240` 的 `render_toast(hint_area)`」为**陈旧行号**：当前源码中 `render_toast` 定义在 **`ui/layout.rs:1029`（`fn render_toast`）**，调用在 **`ui/layout.rs:279-282`**，目标就是 `hint_area`（非浮动 overlay）。

历史断裂引入点（**在 `F0445A7C` 中已修复，故不可复现**）：
- toast 曾以浮动框横跨整宽覆盖右侧栏 → 现改为写入 footer 的 hint 行：`ui/layout.rs:276-282`（注释 + 调用），并有回归测试 `ui/layout.rs:1933 toast_never_covers_sidebar_region_red_first`。
- 4 段纵向切分现固定为 `ui/layout.rs:187-199`：`[Min(1)=transcript, Length(composer_h)=composer, Length(1)=hint, Length(1)=status]`，`composer_h = text行数.clamp(1,8)`（`layout.rs:186`）；侧栏仅在 `main_area` 内水平切分（`layout.rs:203-213`），不参与纵向和。

**结论**：无存活布局断裂；历史断点（浮动 toast / 非 4 段）已在 `F0445A7C` 修复。真实存活缺陷见 §4、§5。

---

## 4. 配色取证与结论

**24-bit truecolor 实测（原始 ANSI 字节，`38;2;` / `48;2;`）**：

| Size | 24-bit fg 序列 | 24-bit bg 序列 | base03 背景 | 出现过的 RGB |
|---|---|---|---|---|
| 80x24 | 91 | 91 | ✅ | (0,43,54)(131,148,150)(88,110,117)(42,161,152)(181,137,0)(133,153,0)(211,54,130)(220,50,47) |
| 100x30 | 157 | 157 | ✅ | 同上 |
| 120x40 | 197 | 197 | ✅ | 同上 |

- 1080p 案例 120x40：`cell_bg` 4800/4800 全为 `rgb:0,43,54`（base03），`default_bg_cells = 0` → 全屏底色确实被 Solarized base03 铺满，**非**静默退回默认色。
- 出现的 RGB 全部命中官方 Solarized 值：base03 `0,43,54` / base0 `131,148,150` / base01 `88,110,117` / yellow `181,137,0` / cyan `42,161,152` / green `133,153,0` / magenta `211,54,130` / red `220,50,47`。

**主题选择逻辑（file:line）**：
- 默认变体：`ui/theme.rs:14-20`，`#[default]` 落在 `Dark`（`theme.rs:16`），`name()` 返回 `"solarized"`（`theme.rs:38`）。
- 默认 ViewState：`ui/layout.rs:144 theme: Theme::Dark`。
- 背景语义角色：`ui/theme.rs:68 Theme::Dark => BASE03`（全屏底色）。
- `/theme` 解析：`theme.rs::parse`（`solarized|solarized-dark|dark|d|ember` → Dark；`light|l` → Light）。

**「配色不对」四象限判读**：
- (a) 默认没选 solarized？**否**——默认即 solarized，帧内可见「主题 solarized」。
- (b) 选了但调色板非 solarized 值？**否**——值全部为官方 RGB（§4 表）。
- (c) 终端不支持 truecolor 被降级？**这是唯一静默路径（曾存在）**——见下方修复。
- (d) 多处硬编码颜色绕过主题？**否**——`ui/*.rs` + `app.rs`（排除 theme.rs）对 `Color::(Rgb|...|Indexed)` 的 grep **零命中**；所有可见元素走 `theme.*` 语义角色。
- 硬编码颜色清单：**空**。

**已修（c）**：新增 `ui/theme.rs:210 truecolor_supported()` + `:220 classify_color_env()`（`NO_COLOR` / `TERM=dumb` / `COLORTERM` / `WT_SESSION` / `TERM_PROGRAM` / `TERM=*256color|direct` 判定；Windows 无任何正向信号则判降级；`EUREKA_TRUECOLOR=0|1` 显式覆盖）。启动时 `ui/layout.rs:1076 app.view.color_degraded = !truecolor_supported();`，降级时 hint 行**前置**可见提示 `ui/layout.rs:490-495`（前置而非后置，避免被窄宽截断）。

实测（`EUREKA_TRUECOLOR=0`，100x30 hint 行原文）：
```
⚠ 无 truecolor，配色已降级 ·  Enter 发送 · Ctrl-J 换行 · ↑↓/PgUp/PgDn 滚动 · Ctrl-B 侧栏 · Ctrl-P 面
```

---

## 5. 修复 diff 摘要

| 文件 | 位置 | 变更 | 目的 |
|---|---|---|---|
| `ui/layout.rs` | `:363` | `format!("    {cmd:<16}")` → `format!("    {cmd:<16} ")` | 修 `/theme solarized切换主题` 粘连（加 1 空格） |
| `ui/theme.rs` | `:210-` | 新增 `truecolor_supported()` / `classify_color_env()` | 检测 24-bit 能力（纯函数可测） |
| `ui/layout.rs` | `:58-` | `ViewState` 新增 `color_degraded: bool`（默认 false） | 承载降级态 |
| `ui/layout.rs` | `:145` | default `color_degraded: false` | 测试稳定（默认不变） |
| `ui/layout.rs` | `:490-495` | `hint_text` 包装：降级时**前置**提示 | 提示始终可见 |
| `ui/layout.rs` | `:1076` | `run_terminal` 启动时设置 `color_degraded` | 仅真实启动求值，单测不受环境干扰 |

未改：`Cargo.toml`、`main.rs`、`transcript.rs`、`app.rs`。未新增 crate。

---

## 6. 测试与红先证（两跑）

- `cargo test --bin eureka-tui` → **350 passed; 0 failed; 1 ignored**（基线 344 → +6 新测试）。
- 新增 4 个带红先证钩子的测试（`ui/layout.rs` / `ui/theme.rs`）：
  - `layout_four_band_fills_rows_no_overlap_matrix_red_first`（11 尺寸矩阵：band+composer+hint+status==rows、composer 紧贴 transcript、无重叠、status/hint 非空）— RED `F42_LAYOUT_RED`。
  - `theme_default_renders_solarized_base03_red_first`（默认=solarized；80x24 全部**有墨**单元格 bg==base03 `(0,43,54)`；宽字符尾格按无墨跳过）— RED `F42_THEMEBG_RED`。
  - `color_degraded_notice_red_first`（降级时 hint 含 truecolor+降级；正常不含）— RED `F42_DEGRADE_RED`。
  - `home_command_column_has_gap_red_first`（`/theme solarized 切换主题` 有空格、不粘连）— RED `F42_SPACING_RED`。
  - `classify_color_env_positive_and_negative_signals` / `classify_color_env_windows_no_signal_is_degraded`（纯函数，无环境篡改）。

**红先证两跑结果**（RED=反事实必须失败，GREEN=正向必须通过）：

| Gate | 正向（无 env） | 反事实（env=1） |
|---|---|---|
| `F42_LAYOUT_RED` | PASS | **FAILED（如期）** |
| `F42_THEMEBG_RED` | PASS | **FAILED（如期）** |
| `F42_DEGRADE_RED` | PASS | **FAILED（如期）** |
| `F42_SPACING_RED` | PASS | **FAILED（如期）** |

---

## 7. 产物 / 构建 / sha

- before 构建：`target/release/eureka-tui.exe`，sha256 `F0445A7CA8EFE38CE1A06EDD63A21888900C595EFA8679BEE4F31A3B349A1792`（mtime 2026-11-28 18:59:25）。
- **after 构建**：sha256 **`DB15C8F112586A4F0E82E6C2FD749916964EC70E843BCCD5261289EAF416FDE1`**（mtime 2026-11-28 20:08:25，size 2582528，`cargo build --release --bin eureka-tui`）。
- 帧与报告：`test_reports/f42/waves/7N/before/`、`.../after/`（含 `forensics.json`、`<WxH>_{f1_home,f2_typed}.txt/.raw`、`after/degraded/100x30_degraded.txt`）。

---

## 8. 残余风险 / 未闭合

1. **resize-in-place 未判定（UNDECIDABLE，驱动限制）**：应用已处理 resize（`ui/layout.rs:1170 Event::Resize` + `terminal.draw` autoresize）；但 pywinpty 的 `set_size` 后本 harness 的 VT 网格出现 NUL 尾格/旧内容残影（驱动侧 VT 同步伪影），无法作为应用证据。**fresh 启动 6 尺寸全部正确**。建议后续用能感知 `Event::Resize` 的驱动或 TestBackend 做 resize 回归。
2. **真实 streaming/工具流布局**：未向共享 8770/核注入 prompt（遵守硬约束）；以 `F42_SNAPSHOT_DIR` 的确定性会话帧（含工具聚合/code/diff）替代验证，已通过。
3. **truecolor 检测为启发式**：`EUREKA_TRUECOLOR` 可显式覆盖；极少数既无 env 又实为 truecolor 的终端可能误报「已降级」（仅影响提示文字，不影响渲染）。
4. **前置提示占用 hint 首段宽度**：降级态下 hint 尾部更快裁剪（可接受，提示优先可见）。

## 9. 纪律足迹

- 未改 `Cargo.toml` / `main.rs`；未新增 crate。
- 未重启 8770 / 核；未按名清场。构建前发现一个**孤儿** `eureka-tui --bridge`（PID 41592，父进程已消失，非本轮脚本产生）占用 release exe，仅按**精确 PID** 停止该孤儿（非按名），未触碰共享桥/核/他人实例。
- 所有探针内置代码级时间墙；结束后无 residual `eureka-tui` 进程。
