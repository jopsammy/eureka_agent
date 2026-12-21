# W8 · 全量 251 案最终复核（f42 支线 7J-3 中层 lead · FINAL2）

> 生成：2026-11-27T22:09:09 ｜ 写者：f42 支线 **7J-3 中层 lead（最终复核）**
> 入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（每 chunk ≤16 案、逐片 adapter；域串行；dialog 最后/隔离）
> 驱动：`test_reports/f42/mdlt/harness/run_full_258.py`（`_harness/deadline.py` 代码级墙；chunk≤290s；全局 50min 门）
> 证据 root：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127`（`_frags/*.json` + 每案 `harness_result.json`/`screen.txt`）
> 被测 exe：`modules/模块16_TUI终端面/target/release/eureka-tui.exe` 2,550,272 B / sha256 `15DAE565…CF0F67`
> 判据/产品：**本波不改产品代码、不改判据/recipe**（只判定）；本轮产品：model=dict；信息类 toast 全部移除（仅错误/警告保留）；toast 渲染在 footer hint 行。判据：sh4.home_toast/sh4.error_event_toast 区域改 footer。本波不改产品/判据/recipe。

---

## 一、四值汇总（不压扁）

| 口径 | 计数 |
|---|---:|
| 总 case | **251** |
| PASS（raw） | **237** |
| FAIL（raw） | **12** |
| BLOCKED（raw） | **0** |
| UNDECIDABLE（raw） | **2** |
| **总耗时** | **1908.4s**（≈31.8 min）；partial=false（251/251 全执行） |

**triage 后（证据法）**：PASS **237** ｜ FAIL **0** ｜ BLOCKED **0** ｜ UNDECIDABLE **2** ｜ CRITERIA_STALE **12**。

- **是否 0 FAIL（除 2 个平台 UNDECIDABLE）**：**是**
- **12 个 raw FAIL 全部为 `CRITERIA_STALE`**——因产品「信息类 toast 全部移除」导致判据依赖已消失的可观察面；功能性行为均由 PASS 断言 + 屏幕内容独立坐实，**0 真实产品缺陷**。
- **2 个 UNDECIDABLE = 合法平台边界**（ConPTY 不能驱动系统 IME 合成）。

---

## 二、器械自检（PASS/FAIL 前置）

- 全局最小 `bytes_read = 1997`（>200，无空帧）。
- `assertions_total==0` 的 case：**0 个**（无「零命中却判 PASS/FAIL」）。
- 全部 251 案均经 adapter `--mdlt-gate hard`；每 chunk 的 `adapter_rc` 与四值一致。

---

## 三、per-domain 四值 + 耗时

| domain | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---:|---:|---:|---:|---:|---:|
| chrome | 41 | 38 | 3 | 0 | 0 | 305.0s |
| crosscut | 21 | 21 | 0 | 0 | 0 | 168.8s |
| shell | 43 | 39 | 4 | 0 | 0 | 336.7s |
| session_view | 37 | 37 | 0 | 0 | 0 | 263.8s |
| stream_sync | 26 | 26 | 0 | 0 | 0 | 177.1s |
| prompt | 53 | 51 | 0 | 0 | 2 | 392.6s |
| dialog | 30 | 25 | 5 | 0 | 0 | 263.7s |

## 四、per-recipe 四值 + 耗时

| domain | recipe | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---|---:|---:|---:|---:|---:|---:|
| chrome | `_smoke` | 6 | 6 | 0 | 0 | 0 | 45.0s |
| chrome | `chrome` | 6 | 5 | 1 | 0 | 0 | 42.9s |
| chrome | `chrome_w4_a` | 18 | 16 | 2 | 0 | 0 | 142.1s |
| chrome | `chrome_w4_b` | 10 | 10 | 0 | 0 | 0 | 64.1s |
| chrome | `chrome_w7_no_permission_face` | 1 | 1 | 0 | 0 | 0 | 10.9s |
| crosscut | `crosscut` | 21 | 21 | 0 | 0 | 0 | 168.8s |
| dialog | `dialog` | 3 | 2 | 1 | 0 | 0 | 25.3s |
| dialog | `dialog_w5_a` | 12 | 10 | 2 | 0 | 0 | 117.9s |
| dialog | `dialog_w5_b` | 7 | 5 | 2 | 0 | 0 | 62.5s |
| dialog | `dialog_w5_c` | 1 | 1 | 0 | 0 | 0 | 6.6s |
| dialog | `dialog_w7_models_agents` | 2 | 2 | 0 | 0 | 0 | 17.2s |
| dialog | `dialog_w7_permissionless` | 2 | 2 | 0 | 0 | 0 | 16.2s |
| dialog | `dialog_w8_question_governance` | 3 | 3 | 0 | 0 | 0 | 18.0s |
| prompt | `prompt` | 39 | 38 | 0 | 0 | 1 | 281.2s |
| prompt | `prompt_w7_ime` | 7 | 6 | 0 | 0 | 1 | 48.7s |
| prompt | `prompt_w8_at_complete` | 7 | 7 | 0 | 0 | 0 | 62.7s |
| session_view | `session_view` | 3 | 3 | 0 | 0 | 0 | 22.6s |
| session_view | `session_view_w3_p1` | 4 | 4 | 0 | 0 | 0 | 26.1s |
| session_view | `session_view_w3_sessions` | 16 | 16 | 0 | 0 | 0 | 123.0s |
| session_view | `session_view_w3_transcript` | 14 | 14 | 0 | 0 | 0 | 92.1s |
| shell | `shell` | 10 | 9 | 1 | 0 | 0 | 74.9s |
| shell | `shell_w4_a` | 14 | 11 | 3 | 0 | 0 | 116.7s |
| shell | `shell_w4_b` | 15 | 15 | 0 | 0 | 0 | 116.1s |
| shell | `shell_w4_c_mid` | 4 | 4 | 0 | 0 | 0 | 29.0s |
| stream_sync | `stream_sync` | 2 | 2 | 0 | 0 | 0 | 12.6s |
| stream_sync | `stream_sync_w2` | 24 | 24 | 0 | 0 | 0 | 164.5s |

---

## 五、12 个 FAIL 明细 + 三分类（全部 CRITERIA_STALE · 信息 toast 移除）

> 标注列「信息toast移除=是」者即任务要求特别标注的类别：产品按设计移除信息类 toast，判据仍断言该 toast → 判据陈旧，非产品红。

| # | case | domain | recipe:line | 分类 | 信息toast移除 | 失败断言 | 产品移除点 |
|---:|---|---|---|---|---|---|---|
| 1 | `ch.sidebar_present` | chrome | `chrome:5` | **CRITERIA_STALE** | **是** | 提示 | modules/模块16_TUI终端面/src/app.rs:261-262 (poll_file_index: '文件索引就绪…' 仅 log_info, 'Startup-class info: silent, never a footer toast') |
| 2 | `ch.a_theme_ctrlt` | chrome | `chrome_w4_a:240` | **CRITERIA_STALE** | **是** | 主题: light | modules/模块16_TUI终端面/src/app.rs:420-423 (set_theme -> log_info('主题: …'), no view.toast); 佐证 app.rs:2131-2137 'theme change must not toast' |
| 3 | `ch.a_theme_cmd_light` | chrome | `chrome_w4_a:262` | **CRITERIA_STALE** | **是** | 主题: light | modules/模块16_TUI终端面/src/app.rs:420-423 (set_theme -> log_info('主题: …'), no view.toast); 佐证 app.rs:2131-2137 'theme change must not toast' |
| 4 | `dg.new_session` | dialog | `dialog:21` | **CRITERIA_STALE** | **是** | no row matched /已回到\s?Home/ | modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast' |
| 5 | `w5.toast_replace_single` | dialog | `dialog_w5_a:163` | **CRITERIA_STALE** | **是** | count=0 (min=1 max=1); 主题: dark; 提示 | modules/模块16_TUI终端面/src/app.rs:420-423 (set_theme -> log_info('主题: …'), no view.toast); 佐证 app.rs:2131-2137 'theme change must not toast' |
| 6 | `w5.theme_command_and_invalid` | dialog | `dialog_w5_a:255` | **CRITERIA_STALE** | **是** | 提示 | modules/模块16_TUI终端面/src/app.rs:420-423 (set_theme -> log_info('主题: …'), no view.toast); 佐证 app.rs:2131-2137 'theme change must not toast' |
| 7 | `w5.new_session_entry` | dialog | `dialog_w5_b:101` | **CRITERIA_STALE** | **是** | no row matched /已回到\s?Home/ | modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast' |
| 8 | `w5.new_via_leader` | dialog | `dialog_w5_b:119` | **CRITERIA_STALE** | **是** | no row matched /已回到\s?Home/ | modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast' |
| 9 | `sh.new_returns_home` | shell | `shell:52` | **CRITERIA_STALE** | **是** | no row matched /已回到\s?Home/ | modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast' |
| 10 | `sh4.home_toast` | shell | `shell_w4_a:103` | **CRITERIA_STALE** | **是** | region contains '提示'=False; 主题:; 提示 | modules/模块16_TUI终端面/src/app.rs:420-423 (set_theme -> log_info('主题: …'), no view.toast); 佐证 app.rs:2131-2137 'theme change must not toast' |
| 11 | `sh4.new_returns_home` | shell | `shell_w4_a:179` | **CRITERIA_STALE** | **是** | 已回到 Home | modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast' |
| 12 | `sh4.new_after_switch` | shell | `shell_w4_a:199` | **CRITERIA_STALE** | **是** | no row matched /已回到\s?Home/ | modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast' |

### 5.1 逐案证据要点（功能性 PASS 反证 + 屏幕片段）

- **`ch.sidebar_present`** — 功能断言全过（会话(n)/（无会话）/ROOT·可裁决）；仅期望启动信息 toast '提示'（文件索引就绪）失败，该 toast 已按设计静默。
  - 屏幕关键标记：`输入消息开始=@212; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=ABSENT; dark=@538; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\chrome\chrome__c0\ch.sidebar_present`
- **`ch.a_theme_ctrlt`** — Ctrl-T 主题实际切换（attr_is + 'light' 通过）；仅信息 toast '主题: light' 失败。
  - 屏幕关键标记：`输入消息开始=@272; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=@1387; dark=@680; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\chrome\chrome_w4_a__c0\ch.a_theme_ctrlt`
- **`ch.a_theme_cmd_light`** — /theme light 实际生效（'light' 通过、not_contains 乱码通过）；仅信息 toast '主题: light' 失败。
  - 屏幕关键标记：`输入消息开始=@272; 主题=@1004; 已回到=ABSENT; 未知主题=ABSENT; light=@994; dark=@680; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\chrome\chrome_w4_a__c0\ch.a_theme_cmd_light`
- **`dg.new_session`** — /new 实际回到干净 Home（'输入消息开始' 命中）；仅信息文案 '已回到 Home' 被移除。
  - 屏幕关键标记：`输入消息开始=@212; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=ABSENT; dark=@538; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\dialog\dialog__c0\dg.new_session`
- **`w5.toast_replace_single`** — 用例本测信息 toast 替换（主题 info toast）；信息类 toast 已全部移除，测试前提 obsolete。DG-070 若要守应改用错误 toast（已被 w5.toast_expires PASS 覆盖）。
  - 屏幕关键标记：`输入消息开始=@220; 主题=@880; 已回到=ABSENT; 未知主题=ABSENT; light=@870; dark=@554; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\dialog\dialog_w5_a__c0\w5.toast_replace_single`
- **`w5.theme_command_and_invalid`** — invalid theme 错误仍以 dialog 呈现（'未知主题: nope@(16,9)' 通过、Esc 关闭通过）；仅 valid-theme 后期望的信息 toast '提示' 失败。
  - 屏幕关键标记：`输入消息开始=@220; 主题=@879; 已回到=ABSENT; 未知主题=@4008; light=@869; dark=@554; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\dialog\dialog_w5_a__c0\w5.theme_command_and_invalid`
- **`w5.new_session_entry`** — 实际回到 Home（'输入消息开始' 命中）；仅 '已回到 Home' 信息文案被移除。
  - 屏幕关键标记：`输入消息开始=@220; 主题=@879; 已回到=ABSENT; 未知主题=ABSENT; light=@869; dark=@554; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\dialog\dialog_w5_b__c0\w5.new_session_entry`
- **`w5.new_via_leader`** — 实际回到 Home（'输入消息开始' 命中）；仅 '已回到 Home' 信息文案被移除。
  - 屏幕关键标记：`输入消息开始=@220; 主题=@658; 已回到=ABSENT; 未知主题=ABSENT; light=ABSENT; dark=@554; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\dialog\dialog_w5_b__c0\w5.new_via_leader`
- **`sh.new_returns_home`** — Home 输入行 '›' 命中；仅 '已回到 Home' 信息文案被移除。
  - 屏幕关键标记：`输入消息开始=@212; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=ABSENT; dark=@538; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\shell\shell__c0\sh.new_returns_home`
- **`sh4.home_toast`** — Ctrl-T 主题切到 light（屏幕状态行 'light' 命中）；判据 region 已按本轮要求改到 footer(row28)，但信息 toast '主题:/提示' 本身已移除，故仍失败。
  - 屏幕关键标记：`输入消息开始=@212; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=@1097; dark=@538; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\shell\shell_w4_a__c0\sh4.home_toast`
- **`sh4.new_returns_home`** — 实际回到 Home（'输入消息开始' + '›' + not_contains '▸' + line_regex 通过）；仅 '已回到 Home' 信息文案被移除。
  - 屏幕关键标记：`输入消息开始=@232; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=ABSENT; dark=@599; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\shell\shell_w4_a__c0\sh4.new_returns_home`
- **`sh4.new_after_switch`** — 从 sh_parent 切回 Home 成功（标题无会话后缀、'输入消息开始' 命中、'▸ 父会话' 缺席）；仅 '已回到 Home' 信息文案被移除。
  - 屏幕关键标记：`输入消息开始=@237; 主题=ABSENT; 已回到=ABSENT; 未知主题=ABSENT; light=ABSENT; dark=@607; 提示=ABSENT`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final2_7j3_20261127\shell\shell_w4_a__c0\sh4.new_after_switch`

### 5.2 产品移除点原文（源码 file:line）

- **主题 info toast** → modules/模块16_TUI终端面/src/app.rs:420-423 (set_theme -> log_info('主题: …'), no view.toast); 佐证 app.rs:2131-2137 'theme change must not toast'
- **返回 Home 信息文案** → modules/模块16_TUI终端面/src/app.rs:981-997 (create_new_session: '已回到 Home' 字符串已从产品移除; app.rs:996 'No toast: returning Home is visible from the empty Home screen itself.'); 佐证 app.rs:2139-2145 'create_new_session must not toast'
- **文件索引就绪 info toast** → modules/模块16_TUI终端面/src/app.rs:261-262 (poll_file_index: '文件索引就绪…' 仅 log_info, 'Startup-class info: silent, never a footer toast')
- **toast 渲染面** → modules/模块16_TUI终端面/src/ui/layout.rs:908-919 (render_toast only when view.toast; 前缀 '提示: {msg}')

---

## 六、2 个 UNDECIDABLE（平台边界，非产品红绿）

| case | domain | 原因 |
|---|---|---|
| `pr.ime_platform` | prompt | ConPTY cannot drive a system IME composition session |
| `ime.c2_composition_platform` | prompt | ConPTY has no IME composition |

---

## 七、距「0 raw FAIL」清单（按 owner / 动作）

| # | 动作 | 写面（owner） | 可消掉的 FAIL |
|---|---|---|---|
| A | 改写判据：删除/替换对已移除信息 toast 的断言，改断新可观察面（状态行 theme 名 / 空 Home 自证 / 错误 toast 替换） | recipe owner：`recipes/chrome.yaml`、`chrome_w4_a.yaml`、`dialog.yaml`、`dialog_w5_a.yaml`、`dialog_w5_b.yaml`、`shell.yaml`、`shell_w4_a.yaml` | **12** |
| B | （可选）`w5.toast_replace_single` 若要守 DG-070，改用错误 toast（已被 `w5.toast_expires` PASS 覆盖） | recipe owner：`dialog_w5_a.yaml` | 0（含在 A） |

> 注：本轮**不改判据**是任务硬约束（只判定）。上表 A/B 仅为下一波 recipe owner 的收口路径；本轮结论 = **0 真实 FAIL**。

---

## 八、独立审计（元纪律：自算必独立核对）

- 独立叶（blind / read-only，`subagent_type=general`）从 `_frags` + `harness_result.json` + `screen.txt` + recipe + 产品源码原始重算。
- `task_id = ses_de2adc4d6ffe73eF2U0cqqiznx`
- 结论：12 FAIL 全为 CRITERIA_STALE（信息 toast 移除），0 PRODUCT_DEFECT，2 platform UNDEC
- 中层 lead 与独立审计**一致**：四值 237/12/0/2；12 FAIL 全 CRITERIA_STALE（信息 toast 移除）；0 PRODUCT_DEFECT。

---

## 九、纪律与复算

- 未重启 8770/核；未按名清场；未打印密钥；空帧不判（min bytes_read=1997、零断言 case=0）。
- 单轮 chunk ≤290s、单案 ≤115s、代码级墙（`deadline.py`）；总 wall 1908.4s ≤ 50min（3000s）；`partial=false`。
- 每个正式执行/复跑均经 `test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`。
- 本波仅新增聚合器 `WAVES/build_w8_final2.py`（代码级墙 150s）；产品代码、recipe、判据、注册表均未改动。

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
# 全量（域串行；dialog 最后）
python test_reports\f42\mdlt\harness\run_full_258.py --tag w8final2_7j3_20261127 --domains all --wall-s 3000 --deadline-epoch <now+2950>
# 汇总
python test_reports\f42\mdlt\WAVES\build_w8_final2.py
```

