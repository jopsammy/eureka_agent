# W8 · 判据第四波：信息类 toast 退场后的 12 案 CRITERIA_STALE 收口（f42 支线 7K-1 叶）

> 波次：f42 支线 **7K-1 叶（判据收口 + 定向复跑）** · 执行 2026-11-27
> 依据：7J-3 全量（`runs/w8final2_7j3_20261127`，release 二进制 21:26 构建）12 FAIL 归因 **全部 = `CRITERIA_STALE`**——产品已移除「信息类」toast，仅保留错误/警告类（`app.rs:420-423` 主题、`app.rs:981-997` /new、`app.rs:255-263` 文件索引就绪）。
> 判据纪律：**用可观测状态替代 toast 断言，不得放宽到「不崩即过」**；错误/警告类断言不动；每改一案旧 toast 断言必须红（证明判据非恒真）→ 新断言绿。
> 写面：`recipes/{chrome,chrome_w4_a,dialog,dialog_w5_a,dialog_w5_b,shell,shell_w4_a}.yaml` + 本文件。**不改产品代码；不跑全量；不碰 8770；不打印密钥。**

## 〇、范围与写面说明

- 本叶只改 7J-3 列出的 **12 案**，逐案替换其中的 **信息类 toast 断言/等待目标**；同案其余断言（错误/警告、颜色属性、标题、布局、状态行）**一字未动**。
- **为何不跑整份 recipe 全量**：这 7 份文件含 `bridge: real` 的用例（`chrome.yaml::ch.busy_status`、`dialog.yaml::dg.sessions_list`、`shell_w4_a.yaml::sh4.startup_connected_real` 等）会连 **8770**，而本叶硬约束「不碰 8770」。故「跑这 7 份 recipe」的落法 = **用这 7 份文件作为用例来源、只跑被改的 12 案**（全部 `bridge: dead` 或本地 `replay`，见 §五 的 8770 核验）。

## 一、产品依据（file:line，均为 `modules/模块16_TUI终端面/src/`）

| 行为 | 证据 | 结论 |
|---|---|---|
| 主题切换（`/theme`、Ctrl-T） | `app.rs:420-423` `set_theme` 仅 `self.view.theme = t; log_info(...)`；`log_info`（`app.rs:25-30`）只在 `EUREKA_TUI_INFO_LOG` 存在时写文件，**从不渲染 footer toast** | 成功切主题 = 信息类 → **静默** |
| `/new` 回 Home | `app.rs:981-997` `create_new_session` 清 `session_id/current_session/transcript/scroll/composer` 等，**无 `toast`**（`app.rs:996` 注释 "No toast: returning Home is visible from the empty Home screen itself."） | 回 Home = 信息类 → **静默** |
| 文件索引就绪 | `app.rs:255-263` 触发 `log_info(&msg)`；`app.rs:261` 注释 "Startup-class info: silent, never a footer toast." | 启动信息 → **静默** |
| toast 渲染位置 | `ui/layout.rs:908-919` `render_toast` 把 `"提示: {msg}"` 画进 footer 的 `hint_area`（`layout.rs:155`，行 = `rows-2`）；仅错误/警告类仍 `view.toast = Some(...)` | 「提示」字符串出现 ⇔ 存在 toast |
| `/switch` 提示仍在 | `app.rs:973` `self.view.modal.open(&format!("已切换到会话 {sid}"))`（模态，非 toast） | 切会话提示**不受影响** |
| 侧栏自动显示阈值 | `ui/layout.rs:80-86` `width>=100` 自动显示；`layout.rs:183-192` `side_w=(w/3).clamp(20,42)` → 100 列时侧栏占 `67..99` | 100×30 下侧栏 region = 右三分之一 |

> 由此，「提示」只在 toast 出现，故 `not_contains "提示"` 是「无 toast」的可靠判据；主题/Home 状态则由**状态行主题名 + attr + 标题 + home 提示行**等真实渲染钉住。

## 二、12 案：旧断言 → 新断言（逐案）

### 2.1 主题类（valid 不再 toast）——5 案

| case（文件） | 旧断言（stale） | 新断言（可观测状态） |
|---|---|---|
| `ch.a_theme_ctrlt`（chrome_w4_a） | `contains_at "主题: light"` | 删；改 `not_contains "提示"`（silent）+ 保留 attr `256:5/256:7` + `contains_at "light" row 39` |
| `ch.a_theme_cmd_light`（chrome_w4_a） | `contains_at "主题: light"` | 删；改 `not_contains "提示"` + 保留 attr `256:5/256:7` + `contains_at "light" row 39` |
| `w5.theme_command_and_invalid`（dialog_w5_a） | `wait until {contains "主题: light"}` + `contains_at "提示"`（valid 半段） | wait 改 `{regex "FOLLOW.*light"}`；valid 半段改 `not_contains "提示"`；**错误半段 `未知主题: nope` 原样保留** |
| `w5.toast_replace_single`（dialog_w5_a） | `contains_at "提示"` / `contains_at "主题: dark"` / `contains_count "提示" 1..1` | 改 `line_regex FOLLOW.*light`（light 屏）+ `line_regex FOLLOW.*dark`（dark 屏）+ `not_contains "提示"`（两屏）+ `contains_at "输入消息开始"`（仍在 Home） |
| `sh4.home_toast`（shell_w4_a） | `contains_at "提示"` / `contains_at "主题:"` / `region_bounds r28 "提示"` | 改 `line_regex FOLLOW.*light` + `contains_at "light" row 29`（`rows-1`，rows=30）+ `not_contains "主题:"` + `not_contains "提示"` + `contains_at "eureka"` + `contains_at "›"` |

### 2.2 `/new` 类（不再 toast）——6 案

| case（文件） | 旧断言（stale） | 新断言（可观测状态） |
|---|---|---|
| `dg.new_session`（dialog） | `wait until {regex "已回到\\s?Home"}` + `line_regex` 同 | wait 改 `ms 500`；断言修 `输入消息开始` + `not_contains "已回到"` + `not_contains "提示"` |
| `w5.new_session_entry`（dialog_w5_b） | `wait until {regex "已回到\\s?Home"}` + `line_regex` 同 | 同上（3 断） |
| `w5.new_via_leader`（dialog_w5_b） | `wait until {regex "已回到\\s?Home"}` + `line_regex` 同 | **强化**：先 `send_text "abc"` → `observe typed`；`Ctrl-X` `n` 后 `observe home`；断言 `contains "abc"@typed`（草稿确实进入输入框）+ `not_contains "abc"@home`（/new 清空 composer）+ `输入消息开始` + `not_contains "已回到"` + `not_contains "leader:"`（leader 已解除） |
| `sh.new_returns_home`（shell） | `wait until {regex "已回到\\s?Home"}` + `line_regex` 同 | wait 改 `ms 500`；断言 `输入消息开始` + `›` + `not_contains "已回到"` + `not_contains "提示"` |
| `sh4.new_returns_home`（shell_w4_a） | `wait until {contains "已回到 Home"}` + `contains_at "已回到 Home"` | wait 改 `ms 500`；断言 `输入消息开始` + `›` + `not_contains "▸"` + `not_contains "已回到"` + `not_contains "提示"` + `line_regex idle` |
| `sh4.new_after_switch`（shell_w4_a） | `wait until {regex "已回到\\s?Home"}` + `line_regex` 同 | wait 改 `ms 500`；断言 `not_contains "eureka-tui · sh_parent"`（标题后缀消失）+ `输入消息开始`（transcript 清空回 Home）+ `eureka-tui` + `not_contains "▸ 父会话"` + `not_contains "已回到"` + `not_contains "提示"`（session 屏两条原样保留） |

### 2.3 侧栏类——1 案

| case（文件） | 旧断言（stale） | 新断言（可观测状态） |
|---|---|---|
| `ch.sidebar_present`（chrome） | `contains_at "提示"`（=「文件索引就绪」toast） | 删；加 `region_bounds r0:0 c0:67 r1:0 c1:99 mode:contains "会话 (0)"`（侧栏 region 存在）+ `not_contains "提示"`；保留 `会话 \(\d+\)` / `（无会话）` / `ROOT · 可裁决` |

## 三、红先证（每案旧 toast 判据必须 FAIL → 新判据 PASS）

**RED（改前，旧 toast 判据，经 adapter `--mdlt-gate hard`，串行 `--parallel 1`）** —— 12/12 FAIL，且**唯一失败项就是被替换的 toast 断言**（其余断言全过，证明是该判据过期、非产品红）：

| case | 改前四值 | passed/total | 失败项（逐字） |
|---|---|---|---|
| `ch.sidebar_present` | **FAIL** | 3/4 | `contains_at '提示' not found` |
| `ch.a_theme_ctrlt` | **FAIL** | 6/7 | `contains_at '主题: light' not found` |
| `ch.a_theme_cmd_light` | **FAIL** | 4/5 | `contains_at '主题: light' not found` |
| `dg.new_session` | **FAIL** | 0/1 | `line_regex /已回到\s?Home/ 无行匹配` |
| `w5.theme_command_and_invalid` | **FAIL** | 3/4 | `contains_at '提示' not found` |
| `w5.toast_replace_single` | **FAIL** | 2/5 | `contains_at '提示'`、`contains_at '主题: dark'`、`contains_count '提示' count=0` |
| `w5.new_session_entry` | **FAIL** | 1/2 | `line_regex /已回到\s?Home/ 无行匹配` |
| `w5.new_via_leader` | **FAIL** | 1/2 | `line_regex /已回到\s?Home/ 无行匹配` |
| `sh.new_returns_home` | **FAIL** | 1/2 | `line_regex /已回到\s?Home/ 无行匹配` |
| `sh4.home_toast` | **FAIL** | 2/5 | `contains_at '提示'`、`contains_at '主题:'`、`region_bounds r28 '提示'=False` |
| `sh4.new_returns_home` | **FAIL** | 4/5 | `contains_at '已回到 Home' not found` |
| `sh4.new_after_switch` | **FAIL** | 5/6 | `line_regex /已回到\s?Home/ 无行匹配` |

- RED 证据：`test_reports/f42/mdlt/runs/crit4_red_7k1_before/`（`crit4_red_summary.json` + 每案 `harness_result.json`/`screen`）；`wall=132.6s`。

**GREEN（改后，新判据，adapter rc=0，3 个 domain 各一次 invocation，串行）**：

| case | 改后四值 | passed/total |
|---|---|---|
| `ch.sidebar_present` | **PASS** | 5/5 |
| `ch.a_theme_ctrlt` | **PASS** | 7/7 |
| `ch.a_theme_cmd_light` | **PASS** | 5/5 |
| `dg.new_session` | **PASS** | 3/3 |
| `w5.theme_command_and_invalid` | **PASS** | 4/4 |
| `w5.toast_replace_single` | **PASS** | 5/5 |
| `w5.new_session_entry` | **PASS** | 3/3 |
| `w5.new_via_leader` | **PASS** | 5/5 |
| `sh.new_returns_home` | **PASS** | 4/4 |
| `sh4.home_toast` | **PASS** | 6/6 |
| `sh4.new_returns_home` | **PASS** | 6/6 |
| `sh4.new_after_switch` | **PASS** | 8/8 |

- GREEN 证据：`test_reports/f42/mdlt/runs/crit4_green_7k1_after/`（`crit4_green_summary.json` + 每案完整 adapter 证据：`preflight.json`/`time_wall.json`/`result.json`/`phases.jsonl`/`manifest_validation.json`/`harness_result.json`/`screen`）；`wall=95.9s`；12/12 `manifest_validation.ok=true`；`orphans=0`；`verdict_conflict=0`。

> 红先证成立：同一判据在旧形态下确能红（探针有效，非恒真），换成可观测状态后转绿；两跑的产品版本一致（release `eureka-tui.exe` 2026-11-27 21:26:46；RED 用同二进制，早于改判据）。

## 四、四值汇总（本叶执行结果）

| 阶段 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---|---|---|
| RED（改前 12 案） | 0 | **12** | 0 | 0 |
| GREEN（改后 12 案） | **12** | 0 | 0 | 0 |

**改后是否仍余 FAIL：无。** 12 案全部 PASS。

## 五、自检与边界

- **YAML**：7 文件 `yaml.safe_load` 全通过；文件内 case 总数 = 70（未增删 case，仅改 12 案的 steps/assertions）。
- **不改产品代码**：本叶只改 `test_reports/f42/mdlt/recipes/**.yaml` + 本文件。
- **不碰 8770（核验）**：12 案实际启动参数——11 案 `--bridge http://127.0.0.1:1`（dead），`sh4.new_after_switch` 走**本地 replay** `127.0.0.1:14951`（`progress.txt`："replay started url=...:14951; spawn ok args=--bridge ...:14951"）。**未连接 8770**。
  - ⚠️ 器械口径杂讯（非产品问题）：`runner.build_args` 在结果 `args` 字段里对 `replay` 用例会重算成 dead/default 默认值（`sh4.new_after_switch` 的 `harness_result.args` 显示 `8770`），与实际 spawn（replay 端口）不一致；以 `progress.txt` 的实际 spawn 为准。此为 harness 元数据瑕疵，不改产品、不改本叶写面。
- **不打印密钥**：全程 `bridge: dead` / 本地 replay，无 provider 调用、无密钥。
- **单次/整轮时限**：每案 `--case-timeout-s 120`；3 个 domain invocation 各 `--whole-timeout-s 290`；整轮 RED 132.6s / GREEN 95.9s，均 ≤5min/轮；编排脚本内建 `_harness/deadline.py::run_with_wall`（代码级 900s 墙）。
- **DG-070 覆盖残差（诚实边界）**：`w5.toast_replace_single` 原语义 = 「toast 出现并被替换」，但有效主题切换已不再出 toast，故本叶按「主题 = 信息类静默」改写为**静默 + 状态行翻转**判据。DG-070 的 **单条 toast + 自动消失**仍由 `w5.toast_expires`（错误类 `ERRTOAST42`）覆盖；**「替换」这一具体时序**当前无专属判据（因唯一稳定信息类 toast 来源已移除），登记为残差，未静默丢弃。

## 六、发现的真产品问题

- **无新增产品缺陷。** 12 案的失败 100% 是 `CRITERIA_STALE`（判据仍在断言已移除的信息类 toast），改判据后全绿；产品行为（静默切主题、`/new` 清态回 Home、启动索引静默、错误 toast 保留）与源码一致，未发现与语义不符的产品行为。

---

> 本叶职责边界：收口这 12 案的过期判据并定向复跑证明转绿；**不宣称整体批次/全局闭合**（全量复跑归后续批次）。
