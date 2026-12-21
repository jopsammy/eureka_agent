# f42 · W7Q 系统性鲁棒性批（1–6 逐条结论）

> 角色：f42 支线 7Q **中层 lead**（系统性鲁棒性批）。
> 日期：2026-11-28 ｜ 桥：`http://127.0.0.1:8770`（pid 31656，**全程未重启**；kernel `23336` up）
> 元纪律：本节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（middle-layer 参考）。
> 脚本纪律：`w7q_probe.py` / `w7q_live_skill.py` 均内建代码级时间墙（`test_reports/f42/_harness/deadline.py` 的 `Deadline` + `run_with_wall`），打印 pid，`finally` / `on_timeout` **只清理本实例自起 PTY pid 与自有 replay server**。
> 真实模型调用：**2 次**（均为同一 prompt 的 C2 skill 实测；第 1 次暴露测量谓词缺陷后重跑，见 §4）。
> 硬约束合规：未改 `Cargo.toml` / `src/main.rs`（sha 与 W7M 基线一致）；未新增 crate；未重启 8770/核；未打印密钥；未按名清场；捕获里**无他人会话正文**（只渲染、不导出）。

---

## 0. 六条速览

| # | 人类反馈 | 结论 | 四值 |
|---|---|---|---|
| 1 | 主题默认要**亮**，不要暗 | **已修**：默认改 **Solarized Light**（base3 `#fdf6e3` 全屏铺底，非 Reset）；保留 Solarized Dark；`/theme` 与 `Ctrl-T` 切换 | **PASS**（单测红绿 + 真机 24-bit 帧） |
| 2 | Markdown（尤其**表格**）不能正确适配？ | **确认缺陷并已修**：原表格按纯文本 `\| a \| b \|` 原样输出（且旧构建里还出现列错位）；现按 GFM 解析 → **ASCII 框线对齐**，列宽按**显示宽度**（CJK=2），超宽按列截断 `...`，总宽 ≤ 区域宽，畸形/空表回落纯文本 | **PASS**（单测 + before/after 同源帧） |
| 3 | 思考（reasoning）是否被完全隐藏？能否合理存在？ | **TUI 侧本已接收 reasoning，但显示形态不合格**（旧构建 `·` 前缀逐行全量刷屏，未折叠）；现改为**弱化缩进块**（`思考` 小标题 + dim 正文），**默认折叠 6 行 + `… (+N 行，Ctrl-R 展开)`**，`Ctrl-R` 展开/折叠。**live 关键发现：当前 provider/桥链路在本部署下根本不产出 reasoning 帧**（2 次真实回合 0 次 `思考`），所以人类「完全看不到」是**上游无内容**，不是 TUI 丢弃 | **PASS（显示形态）**；live「能否看到」= **上游不供给（既非红也非绿，记为能力事实）** |
| 4 | 试试能不能加载 skill？ | **TUI 本身能跑完整回合并正确呈现工具失败**；但**当前会话 agent 工具集没有 `skill` 工具**（仅 `f701_echo/task/bash/read/write/governance_submit`），模型诚实拒绝（原文见 §4）。这是**能力/装配缺口，不是 TUI 渲染缺陷** | TUI 处理 **PASS**；skill 加载能力 **FAIL（缺失）** |
| 5 | 又炸了（进程仍活，疑似大内容/CJK 撑坏渲染） | **未在合成对抗集复现「进程活但界面炸」**（旧 exe：RSS 64.5MB、无 panic、CPU 峰值 106.6% 单核突发）。但**确认了系统性机制**：旧构建对工具输出/思考**无任何上限**（200 行→全渲染、1MB 单行→全折行），且**每帧重算整段历史**。已加**硬上限 + 清洗 + 每行显示宽度钳制 + 线性折行**；修后同一对抗集 **PASS** | 修复 **PASS**；**精确复现 = UNDECIDABLE**（需人类当时的真实场景/输入） |
| 6 | 大概率不是独立问题，有大量系统性鲁棒性缺陷 | **成立**：本轮归纳出 8 类系统性缺陷（§6），其中 3 类已修、1 类需人类裁决、4 类列为残余（§10） | 见 §6/§10 |

---

## 1. Q1 · 默认亮主题（A1）

**修法**（`src/ui/theme.rs`）
- `Theme` 默认变体改为 `Light`；`Light.name() = "solarized-light"`。
- Light 使用官方 Solarized Light RGB：**base3 `(253,246,227)` 全屏底色**、base2 `(238,232,213)` 次级面（code/selection）、base00 `(101,123,131)` 正文、base01 `(88,110,117)` 强调、base1 `(147,161,161)` 弱化；**8 个官方 accent** 全量（yellow/orange/red/magenta/violet/blue/cyan/green）。
- `bg()` **两种主题都不再返回 `Reset`**（旧 Light 返回 Reset → 跟随终端、配色不可复现）。
- 保留 Dark：`/theme solarized-dark`（别名 `solarized`/`dark`/`d`），`Ctrl-T` 循环。
- `ViewState::default().theme = Theme::Light`。

**证据**
- 单测：`default_theme_is_solarized_light_red_first`、`solarized_light_uses_real_palette_values`、`theme_default_renders_solarized_light_surface_red_first`（全帧 base3 铺满 + Dark 仍铺 base03）。
- 真机帧（同一 replay 输入，before/after 同源）：
  - before：`before/before_display_frame.txt`（状态行 `solarized`、深底）
  - after：`after/after_display_frame.txt`（状态行 `solarized-light`、浅底）

---

## 2. Q2 · Markdown 表格（A2）

**根因**：`markdown.rs::classify_plain` 只认标题/列表/代码，表格行一律按 Plain 原样输出；旧帧里还可见 `| 名称 | 数量| 备注 |` 的错位。

**修法**（`src/ui/markdown.rs`）
- 新增 GFM 表格识别：表头行 + 分隔行（`\|---\|:--:\|`）列数一致 → 表格；否则回落纯文本。
- 新增 `render_block_width(text, Option<usize>)`：由 transcript 传入**视口宽度**。
- 渲染为 **ASCII 框线**（`+---+---+` / `| cell |`）：避免 `─│┌` 等 **East-Asian-Ambiguous** 字形在 CJK 终端被当 2 列而错位。
- **列宽按 `cjk::display_width`**（CJK=2，组合符=0）；超宽按列截断并加 ASCII **`...`**；`fit_widths` 保证总宽 ≤ 区域宽；畸形/空/单列表回落纯文本、零宽不 panic。
- `MdRow` 新增 `TableBorder / TableHeader / TableRow`，主题色分别 border / heading+bold / assistant。

**before / after（真机 100×30，页面上翻到历史）**

```
BEFORE (old exe, C93D6053)              AFTER (new exe, AE07CFA1)
| 名称 | 数量| 备注 |                  +--------+------+--------+
| --- | ---: | :--- |                  | 名称   | 数量 | 备注   |
| 苹果 | 3 | 红色|                     +--------+------+--------+
| banana | 12 | yellow |               | 苹果   | 3    | 红色   |
| 西瓜 | 1 | 大 |                      | banana | 12   | yellow |
                                       | 西瓜   | 1    | 大     |
                                       +--------+------+--------+
```

帧：`before/before_display_scrolled.txt`、`after/after_display_scrolled.txt`、`after/snap/06_w7q_reason_table_100x30.txt`。
单测：`table_renders_aligned_box_red_first`、`table_overwide_truncates_to_region_red_first`、`table_malformed_falls_back_to_plain`、`table_zero_width_is_safe`、`table_inside_assistant_text_is_boxed`。

---

## 3. Q3 · 思考（reasoning）可见性（B1）

**事实判定**
1. **TUI 不是「完全隐藏」**：`event_adapter` 的 7 号分支接收 `thinking/reasoning`（cumulative `text` 或 `delta`），transcript 也一直有 `PartKind::Reasoning`。旧形态是 `· ` 前缀 + 斜体 + **全量逐行**。
2. **live 两次真实回合均未出现 `思考`**：`saw_thinking_live=false`（`after/live2/live_result.json`）。桥侧仅把 `session.next.reasoning.*` 直通，本部署 provider 未产生 reasoning 帧 → 人类「完全看不到」是**上游无内容**。
3. 因此「合理形式存在」= **形态已实现，等上游供给即生效**。

**修法**（`transcript.rs`）
- 默认：`思考` 小标题（dim）+ 缩进 `│` 正文（dim/italic，弱于正文）。
- **默认折叠到 6 行**，末尾 `… (+N 行，Ctrl-R 展开)`；**不隐藏、不刷屏**。
- `Ctrl-R` 展开/折叠（`ViewState.expand_reasoning`）；展开上限 400 行；无思考时明确提示「当前无思考内容」，不做静默 no-op。
- 不影响流式：仅渲染层折叠，part 文本仍按 delta 聚合。

**before / after（真机，同一 20 行 reasoning）**

```
BEFORE (20 行全量)                    AFTER (折叠 6 行)
· 思考第0步：…                       思考
· 思考第1步：…                       │ 思考第0步：…
· …（共 20 行，把历史顶走）           │ …
· 思考第19步：…                      │ 思考第5步：…
                                     … (+14 行，Ctrl-R 展开)
```

帧：`before/before_display_scrolled.txt`、`after/after_display_scrolled.txt`、`after/snap/08_w7q_expanded_reason_table_100x30.txt`（展开态）。
单测：`reasoning_visible_but_folded_to_six_red_first`（含展开断言）。

---

## 4. Q4 · 能不能加载 skill？（C2 · 真实 provider）

**实测（新 exe + 真桥 8770，1 次 prompt = 1 次真实模型回合）**
- 回合完整：`pre_idle=true → streaming → idle`，`saw_tool_live=true`，工具行出现。
- **真实回复（TUI 帧原文，`after/live2/live_settled.txt`）**：

```
▎ 请调用 skill 工具加载 G0-zero-mask-meta-discipline-ritual，然后只回复一行：已加载。
$ · bash
  ▣ · 3.4s
无法执行：当前会话没有 skill 工具（可用工具仅有 f701_echo、task、bash、
read、write、governance_submit），因此 G0-zero-mask-meta-discipline-ritual
未被加载，我不能回复“已加载”——那会是未执行而谎报执行。
```

**结论**
- **TUI 表现 PASS**：工具行/耗时/正文正常，UI 继续可操作（Ctrl-R / Ctrl-O 均改变帧），无 panic、无溢出、RSS 56.9MB。
- **skill 加载能力 FAIL（缺失）**：eureka 会话的 agent `tools` 配置没有 `skill`，属**装配/权限缺口**，越出本批写面（`modules/模块16` 之外），列为 §10 第 4 项上报。
- 测量诚实性：第 1 次运行（`after/live/`）的 `transcript_grew` 谓词把「上一会话历史长度」与「新会话」比较，误判 FAIL；第 2 次改为「新会话 ≥3 非空行」并观察到完整回合（`after/live2/`，原始 JSON `verdict` 由修正后脚本生成）。两次均未改动桥/核。

---

## 5. Q5 · 「又炸了」— 对抗探针（C1）

### 5.1 对抗场景（replay server → 真实 TUI，无模型调用）

| # | 注入 | before（old exe） | after（new exe） |
|---|---|---|---|
| ① | 1MB 工具输出（单行） | 全量折行渲染（~10k 行材料） | **每行显示宽度钳 4096** + 工具体 80 行 / 8KB 上限 |
| ② | 2000 列单行 | 折行、无横向溢出 | 折行 + 每行钳制，无溢出 |
| ③ | 1000 行表格 | 1002 行纯文本 | 1004 行 ASCII 框线（受 2000 行渲染上限约束） |
| ④ | emoji/CJK/组合符混排 | 无重叠/无溢出 | 无重叠/无溢出（显示宽度计算） |
| ⑤ | 200 层 subagent 事件链 | 无 panic（祖先链步数上限 64） | 无 panic（同上） |
| ⑥ | 1 秒 2000 个 delta | 存活、帧持续更新 | 存活、帧持续更新（`live_frames_distinct=39`） |
| ⑦ | 控制字符 `ESC[31m` / `\r` / `\0` / DEL | 直接进网格（由终端解释） | **渲染层清洗**（单测断言网格无控制字符） |

### 5.2 四值（每项）

| 项 | before | after | 四值 |
|---|---|---|---|
| ① 1MB 工具输出 | 不 panic，但**无上限**（违反「有界」） | 80 行 / 8KB + `… (+N 行，已截断 · Ctrl-O 展开)` | before **FAIL(无界)** / after **PASS** |
| ② 2000 列单行 | 折行通过 | 折行 + 钳制通过 | **PASS / PASS** |
| ③ 1000 行表格 | 纯文本通过 | 框线通过 | **PASS / PASS** |
| ④ emoji/CJK | 无溢出 | 无溢出 | **PASS / PASS** |
| ⑤ 200 层链 | 无 panic | 无 panic | **PASS / PASS** |
| ⑥ 2000 delta/s | 存活、帧更新 | 存活、帧更新 | **PASS / PASS** |
| ⑦ 控制字符 | 未清洗（终端侧解释） | 清洗（单元级证据） | before **FAIL** / after **PASS** |
| **「进程活但界面炸」精确复现** | 合成集**未复现** | — | **UNDECIDABLE**（不冒充实测） |

### 5.3 资源实测（同源对照）

| 运行 | verdict | RSS max | CPU max | 持续 100% | 键响应 | panic | 溢出 |
|---|---|---|---|---|---|---|---|
| before display | PASS(取证) | 56.2MB | 29.1% | 否 | Ctrl-R **无** / Ctrl-O 有 | 无 | 无 |
| after display | PASS | 56.1MB | 19.0% | 否 | Ctrl-R 有 / Ctrl-O 有 | 无 | 无 |
| before stress | FAIL（Ctrl-R 缺） | 64.5MB | **106.6%** | 否 | Ctrl-R **无** / Ctrl-O 有 | 无 | 无 |
| after stress | **PASS** | 57.9MB | 28.9% | 否 | 有 / 有 | 无 | 无 |
| live skill（真桥） | 见 §4 | 56.9MB | 14.5% | 否 | 有 / 有 | 无 | 无 |

> 判读：旧构建的代价是**单核突发 106.6%** 与**无界输出**；新构建在同一输入下降到 29.1% 且输出有界。**未观察到硬崩/内存失控**，所以「炸了」的精确机制仍未坐实（UNDECIDABLE）；但「大内容撑坏渲染」的**结构性入口**（无界打印 + 每帧全量重算）已封堵。

---

## 6. Q6 · 系统性缺陷归纳（成立）

| # | 缺陷类 | 位置 | 状态 |
|---|---|---|---|
| S1 | 工具/思考输出**无上限**（行数/字节/单行） | `transcript.rs` 渲染 | **已修**（80 行/8KB/4096 列；Ctrl-O 展开） |
| S2 | 每帧**全量重算**整段 styled 历史（无缓存/无脏区） | `styled_tail/window` 调用链 | **部分缓解**（每 part 有界）；根治需渲染缓存 → 残余 R1 |
| S3 | 控制字符/ANSI 直通网格 | 全渲染路径 | **已修**（`cjk::sanitize_line`） |
| S4 | 折行函数 O(n²) 退化（逐字符重建 span 字符串） | `wrap_styled`/`push_char` | **已修**（按行缓冲、线性累积） |
| S5 | Markdown 表格缺失 + 宽度按 char 数而非显示宽度 | `markdown.rs` | **已修** |
| S6 | 主题偏暗 / 背景 `Reset` 不可复现 | `theme.rs` | **已修** |
| S7 | `Ctrl-O` 与 reveal 语义冲突（旧构建按下弹模态） | `layout.rs` | **已修**（有工具输出时展开，否则回退 reveal） |
| S8 | 会话 agent 工具集无 `skill` | 装配层（非本模块） | **未修**（越面，上报） |

---

## 7. 测试与红先证

- `cargo test --bin eureka-tui --no-fail-fast` → **`376 passed; 0 failed; 1 ignored`**（基线 360 → +16）。日志：`test_reports/f42/waves/7Q/cargo_test_final.log`。
- 红先证（两跑制，RED 必须真实失败）：**8/8 全部 RED_FAILED_AS_EXPECTED，GREEN 全过**（`redfirst.log`）：

| 门 | 结果 |
|---|---|
| `F42_THEME_DEFAULT_RED` | RED FAILED / GREEN PASS |
| `F42_THEMEBG_RED` | RED FAILED / GREEN PASS |
| `F42_TABLE_RED` | RED FAILED / GREEN PASS |
| `F42_TABLE_WIDE_RED` | RED FAILED / GREEN PASS |
| `F42_REASON_FOLD_RED` | RED FAILED / GREEN PASS |
| `F42_TOOL_CAP_RED` | RED FAILED / GREEN PASS |
| `F42_CTRL_CLEAN_RED` | RED FAILED / GREEN PASS |
| `F42_SANITIZE_RED` | RED FAILED / GREEN PASS |

- 确定性网格帧（TestBackend，无 ConPTY 伪影）：`after/snap/`（含 `06–09` 的表格/思考/裁剪/展开四态）。

---

## 8. 构建与不可变审计

| 物件 | 值 |
|---|---|
| before exe | 本批基线 = **`C93D6053…2182E8`**（2,601,472 B，2026-11-28 21:23:27，人类当时运行的那份；副本 `before/eureka-tui.before.exe`） |
| **after exe（最终）** | **`AE07CFA14B7FA1F3950421284DEFB6F6BE364C82FBCD3972EC7CD3CAAD52F4DB`**（2,619,904 B，2026-11-28 23:25:25） |
| after exe（探针/live 采集时） | `974A83D2…5E2A66`（2,619,392 B，23:20:13）——与最终版仅差「本地 system/user 文本入口钳制 + 1 条单测」，不影响探针与 live 回合结论；display/stress 已在最终版复跑 PASS |
| `Cargo.toml` | `35AC5808963DC4CE1137208FC82B08B841B4E11F8B795F59CFD87769836D5AB8`（与 W7M 一致，未改） |
| `src/main.rs` | `4BC703B484E43BFC49712E6BB03500056DA7A73EC7CA2513F1F8EB8E8D013F6A`（未改） |
| 构建 | 先 `--target-dir target/w7q_fix` 验证；再**按精确 PID 17468**（我方 `eureka-tui --bridge 8770`，21:23 起）停止后 `cargo build --release` 覆盖 canonical。全程未按名清场、未触碰桥/核/他人实例。 |

---

## 9. 证据索引

- before（旧 exe）：`test_reports/f42/waves/7Q/before/`（`eureka-tui.before.exe`、`before_display_{frame,scrolled,ctrl_r,ctrl_o,final}.txt`、`before_stress_*.txt`、`*_result.json`）
- after（新 exe）：`test_reports/f42/waves/7Q/after/`（同构帧 + `snap/` 确定性网格 + `live/`、`live2/` 真实回合）
- 探针：`test_reports/f42/waves/7Q/w7q_probe.py`、`w7q_live_skill.py`
- 测试日志：`cargo_test_final.log`、`redfirst.log`

---

## 10. 残余系统性风险（按优先级）

1. **每帧全量重算渲染（无缓存）**——`styled_tail` 每次绘制都遍历**全部** messages/parts 并按宽度折行；长会话（数千部件）时长随总量线性增长，仍可能表现为卡顿/掉帧。本轮只做了「单 part 有界」，**未做增量缓存/脏区**。（最高）
2. **reasoning 上游不供给**——2 次真实回合 0 次 `思考`。显示形态已就绪但无法在真实路径验收；需确认 provider/桥是否应产出（否则该特性永远不可见）。
3. **会话 agent 无 `skill` 工具**——skill 体系在当前 eureka 会话装配中不可用；需装配层裁决（是否下沉 `skill` 到 eureka agent 的 tools）。
4. **`ctrl_junk_fg` 不可作为控制字符证据**：ConPTY 先把 `ESC[31m` 解释掉，帧面文本两版相同（`a[31mred[0m`）；控制字符的强证据是**单元级网格断言**（`F42_CTRL_CLEAN_RED`），不是帧面截图。
5. **CJK 模糊宽度字形仍在 transcript**（`…`、`▎`、`▵`、`│`）——`unicode-width` 记 1，CJK 终端可能渲染 2 列，造成正文右移（不影响边框矩形）。建议后续统一北移为 ASCII 或 `unicode-width` 的 ambiguous 处理。
6. **展开态滚动钳制**：`styled_len()` 用默认折叠 opts 计算长度，而视口可能是展开态 → 展开时滚动上限略偏小（视觉可达，非崩溃）。
7. **表格列数上限**：列数过多且区域过窄时回落纯文本（设计如此），非缺陷；但宽表在高分辨率下的列宽分配是「按需填格」，与 GitHub 的等宽留白不同（观感取舍）。
8. **truecolor 降级**：Light 全屏底色依赖 24-bit；老 conhost 会降级（W7N 已有提示）。本轮未改变降级路径。

---

## 11. 纪律足迹

- 未改 `Cargo.toml` / `main.rs`；未新增 crate。
- 桥 8770 未重启（uptime 由 ~85,457s → ~87,162s 单调增长）。
- 未打印密钥；探针不导出会话正文（只钉帧面）。
- 所有探针 ≤120s/案、≤300s/轮；`run_with_wall` 硬墙 + `on_timeout` 精确清理自有 PTY；结束后 **0 个残留 `eureka-tui`**。
- 写面：`modules/模块16_TUI终端面/src/ui/{theme,markdown,transcript,cjk,layout}.rs`、`src/app.rs`、`test_reports/f42/waves/7Q/**`。**未写** `event_adapter.rs`（本轮未观察到需要改其归属/裁剪逻辑；字节钳制落在 transcript 写入口）。

> 资源门说明（诚实留痕）：开工时 `avail ≈ 4889MB < 6144MB` 硬门，**未按原计划 spawn 3 叶**；按 `rules-7-b §四`「资源紧张减宽度/串行化、不删语义层」收缩为**单线程串行**执行 A/B/C 三个互斥工作包（写面与证据目录仍按 A/B/C 分离）。开工后内存回升至 11.8GB，但为避免二次抖动未追补 spawn。
