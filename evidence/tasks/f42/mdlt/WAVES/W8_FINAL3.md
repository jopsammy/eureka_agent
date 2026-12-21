# W8 · 全量 251 案最终确认跑（f42 支线 7K-2 中层 lead · FINAL3）

> 生成：2026-11-27T23:04:25 ｜ 写者：f42 支线 **7K-2 中层 lead（最终确认跑）**
> 入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（每 chunk ≤16 案、逐片 adapter；域串行；dialog 最后/隔离；`--parallel 1`）
> 驱动：`test_reports/f42/mdlt/harness/run_full_258.py`（`_harness/deadline.py` 代码级墙；chunk≤290s；全局 deadline ≤50min）
> 证据 root：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final3_7k2_20261127`（`_frags/*.json` + 每案 `harness_result.json`/`screen.txt`）
> 被测 exe：`modules/模块16_TUI终端面/target/release/eureka-tui.exe` 2,550,272 B / sha256 `15DAE5654424F6E8F7366E8CA1B75600609FD1402BCF8E5E18F8C2A44ACF0F67`
> 判据/产品：**本波不改产品代码、不改判据/recipe**（只判定）；判据为判据第四波（`W8_CRITERIA4.md`）收口后的版本。

---

## 一、四值汇总（不压扁；raw 与 triage 并列）

| 口径 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---:|---:|---:|---:|
| **raw（单次全量跑）** | **247** | **2** | **0** | **2** |
| triage 后（2 FAIL 经隔离重跑证实为 FLAKY → 计 PASS） | 249 | 0 | 0 | 2 |
| 任务期望 | 249 | 0 | 0 | 2 |

| 口径 | 值 |
|---|---:|
| 总 case | **251** |
| 总耗时（wall） | **1950.5s**（≈32.5 min）|
| partial | false |
| ran_chunks | 31 |
| exe sha 核验 | **通过**（size=2,550,272, sha256=15DAE565…CF0F67） |

- **raw 与期望的差异**：raw 为 **247 PASS / 2 FAIL**，比期望（249 PASS / 0 FAIL）少 **2 PASS**、多 **2 FAIL**。
- **差异解释**：2 个 raw FAIL 均为 **`FLAKY_TRANSIENT`**（环境/时序），**非产品缺陷、非判据陈旧**——两案在隔离环境下经 adapter `--mdlt-gate hard` **各重跑 2 轮全部 PASS**（见 §五 / §六）。故 flaky-resolved 后 = **249/0/0/2**，**与期望一致（是）**。
- **0 真实产品 FAIL**（triage 后 FAIL=0）；**0 BLOCKED**；**2 UNDECIDABLE = 合法平台边界**。

---

## 二、器械自检（PASS/FAIL 前置）

- 全局最小 `bytes_read = 1997`（>200；**空帧数 = 0**）。
- `assertions_total==0` 的 case：**0 个**（零断言数，应为 0）。
- 自检结论：**成立（无空帧、无零断言）**。
- 全部 251 案均经 adapter `--mdlt-gate hard`；每 chunk 的 `adapter_rc` 与该片四值一致（见 §七）。

---

## 三、判据第四波（CRITERIA4）12 案回归（确认未回退）

> 这 12 案是 7K-1 叶改判据收口的对象；7K-2 全量跑须确认它们**全部 PASS**（无回归）。

| case | domain | verdict |
|---|---|---|
| `ch.sidebar_present` | chrome | PASS |
| `ch.a_theme_ctrlt` | chrome | PASS |
| `ch.a_theme_cmd_light` | chrome | PASS |
| `dg.new_session` | dialog | PASS |
| `w5.toast_replace_single` | dialog | PASS |
| `w5.theme_command_and_invalid` | dialog | PASS |
| `w5.new_session_entry` | dialog | PASS |
| `w5.new_via_leader` | dialog | PASS |
| `sh.new_returns_home` | shell | PASS |
| `sh4.home_toast` | shell | PASS |
| `sh4.new_returns_home` | shell | PASS |
| `sh4.new_after_switch` | shell | PASS |

- **12/12 PASS：是**。**判据第四波收口在本全量跑中未回退。**

---

## 四、per-domain 四值 + 耗时

| domain | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---:|---:|---:|---:|---:|---:|
| chrome | 41 | 41 | 0 | 0 | 0 | 305.7s |
| crosscut | 21 | 21 | 0 | 0 | 0 | 171.4s |
| shell | 43 | 43 | 0 | 0 | 0 | 327.3s |
| session_view | 37 | 36 | 1 | 0 | 0 | 283.8s |
| stream_sync | 26 | 26 | 0 | 0 | 0 | 200.1s |
| prompt | 53 | 50 | 1 | 0 | 2 | 412.7s |
| dialog | 30 | 30 | 0 | 0 | 0 | 248.5s |

## 五、per-recipe 四值 + 耗时

| domain | recipe | cases | PASS | FAIL | BLOCKED | UNDEC | 耗时 |
|---|---|---:|---:|---:|---:|---:|---:|
| chrome | `_smoke` | 6 | 6 | 0 | 0 | 0 | 44.9s |
| chrome | `chrome` | 6 | 6 | 0 | 0 | 0 | 43.1s |
| chrome | `chrome_w4_a` | 18 | 18 | 0 | 0 | 0 | 142.0s |
| chrome | `chrome_w4_b` | 10 | 10 | 0 | 0 | 0 | 64.9s |
| chrome | `chrome_w7_no_permission_face` | 1 | 1 | 0 | 0 | 0 | 10.8s |
| crosscut | `crosscut` | 21 | 21 | 0 | 0 | 0 | 171.4s |
| dialog | `dialog` | 3 | 3 | 0 | 0 | 0 | 21.2s |
| dialog | `dialog_w5_a` | 12 | 12 | 0 | 0 | 0 | 109.9s |
| dialog | `dialog_w5_b` | 7 | 7 | 0 | 0 | 0 | 56.7s |
| dialog | `dialog_w5_c` | 1 | 1 | 0 | 0 | 0 | 6.8s |
| dialog | `dialog_w7_models_agents` | 2 | 2 | 0 | 0 | 0 | 17.5s |
| dialog | `dialog_w7_permissionless` | 2 | 2 | 0 | 0 | 0 | 16.5s |
| dialog | `dialog_w8_question_governance` | 3 | 3 | 0 | 0 | 0 | 19.9s |
| prompt | `prompt` | 39 | 37 | 1 | 0 | 1 | 296.8s |
| prompt | `prompt_w7_ime` | 7 | 6 | 0 | 0 | 1 | 50.9s |
| prompt | `prompt_w8_at_complete` | 7 | 7 | 0 | 0 | 0 | 65.0s |
| session_view | `session_view` | 3 | 3 | 0 | 0 | 0 | 22.9s |
| session_view | `session_view_w3_p1` | 4 | 4 | 0 | 0 | 0 | 26.2s |
| session_view | `session_view_w3_sessions` | 16 | 15 | 1 | 0 | 0 | 136.0s |
| session_view | `session_view_w3_transcript` | 14 | 14 | 0 | 0 | 0 | 98.7s |
| shell | `shell` | 10 | 10 | 0 | 0 | 0 | 72.1s |
| shell | `shell_w4_a` | 14 | 14 | 0 | 0 | 0 | 108.0s |
| shell | `shell_w4_b` | 15 | 15 | 0 | 0 | 0 | 117.8s |
| shell | `shell_w4_c_mid` | 4 | 4 | 0 | 0 | 0 | 29.4s |
| stream_sync | `stream_sync` | 2 | 2 | 0 | 0 | 0 | 14.3s |
| stream_sync | `stream_sync_w2` | 24 | 24 | 0 | 0 | 0 | 185.8s |

---

## 六、全部非 PASS 明细 + 三分类（2 FAIL + 2 UNDECIDABLE）

### 6.1 2 个 raw FAIL —— 全部 `FLAKY_TRANSIENT`（环境/时序），非产品、非判据

| # | case | domain | recipe:line | 分类 | spawn_ok | bytes_read | 失败断言 | 隔离重跑 |
|---:|---|---|---|---|---|---:|---|---|
| 1 | `pr.type_insert` | prompt | `prompt:10` | **FLAKY_TRANSIENT** | True | 3541 | hello; › hello | 2/2 PASS（隔离 adapter rerun，同 --mdlt-gate hard） |
| 2 | `sv.sessions_list_missing` | session_view | `session_view_w3_sessions:181` | **FLAKY_TRANSIENT** | True | 2896 | ghost; 会话不存在; 会话列表 | 2/2 PASS（隔离 adapter rerun，同 --mdlt-gate hard） |

**逐案签名与证据：**

- **`pr.type_insert`**（prompt）——— **FLAKY_TRANSIENT**
  - 失败签名：bridge:dead; send_text 'hello' settle_ms=250 -> observe. 屏幕 composer 为空、raw 尾部仅 'hell'（5 字符中 4 个已落地）=> PTY 写入/回帧在负载下滞后于采集窗口。spawn_ok=True, bytes_read=3541（非空帧），无 product 逻辑断言失败。
  - 屏幕关键标记：`输入消息开始=@212; 会话列表=ABSENT; 会话不存在=ABSENT; ghost=ABSENT; hello=ABSENT; Enter 发送=@402; idle=@491 || tail='00%) · dark · eureka_agent·main⠙⠹⠸⠼⠴hell'`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final3_7k2_20261127\prompt\prompt__c0\pr.type_insert`
  - 隔离重跑：2/2 PASS（隔离 adapter rerun，同 --mdlt-gate hard）
- **`sv.sessions_list_missing`**（session_view）——— **FLAKY_TRANSIENT**
  - 失败签名：replay sva_sessions_seed.json, cols=120 rows=30；/sessions 后 wait 400ms 观察。list 屏仅反映侧栏 会话(3)（父/子/其他会话），/sessions 模态未在 400ms 内挂载；err 屏已回 Home（'输入消息开始' 命中、not_contains '会话列表' 通过）。spawn_ok=True, bytes_read=2896（非空帧）。=> replay/模态挂载时序在负载下超窗。
  - 屏幕关键标记：`输入消息开始=@237; 会话列表=ABSENT; 会话不存在=ABSENT; ghost=ABSENT; hello=ABSENT; Enter 发送=@456; idle=@560 || tail=' ·FOLLOW(100%) ·dark ·eureka_gent·main  '`
  - 证据：`D:\eureka_agent\test_reports\f42\mdlt\runs\w8final3_7k2_20261127\session_view\session_view_w3_sessions__c0\sv.sessions_list_missing`
  - 隔离重跑：2/2 PASS（隔离 adapter rerun，同 --mdlt-gate hard）

> 结论：两案 `spawn_ok=True`、`bytes_read` 远高于空帧阈值（3541 / 2896），失败均为**采集窗口早于渲染/挂载完成**，隔离重跑各 2/2 PASS。**归因 `FLAKY_TRANSIENT`；0 `PRODUCT_DEFECT`，0 `CRITERIA_STALE`。**

### 6.2 2 个 UNDECIDABLE（平台边界，非产品红绿）

| case | domain | bytes_read | 原因 |
|---|---|---:|---|
| `pr.ime_platform` | prompt | 3601 | ConPTY cannot drive a system IME composition session |
| `ime.c2_composition_platform` | prompt | 3678 | ConPTY has no IME composition |

---

## 七、chunk 与 adapter rc 自洽性

| domain | recipe | adapter_rc | 四值 | 耗时 |
|---|---|---:|---|---:|
| chrome | `_smoke` | 0 | {"PASS": 6, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 44.9s |
| chrome | `chrome` | 0 | {"PASS": 6, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 43.1s |
| chrome | `chrome_w4_a` | 0 | {"PASS": 16, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 124.1s |
| chrome | `chrome_w4_a` | 0 | {"PASS": 2, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 17.9s |
| chrome | `chrome_w4_b` | 0 | {"PASS": 10, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 64.9s |
| chrome | `chrome_w7_no_permission_face` | 0 | {"PASS": 1, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 10.8s |
| crosscut | `crosscut` | 0 | {"PASS": 16, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 128.8s |
| crosscut | `crosscut` | 0 | {"PASS": 5, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 42.6s |
| dialog | `dialog` | 0 | {"PASS": 3, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 21.2s |
| dialog | `dialog_w5_a` | 0 | {"PASS": 12, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 109.9s |
| dialog | `dialog_w5_b` | 0 | {"PASS": 7, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 56.7s |
| dialog | `dialog_w5_c` | 0 | {"PASS": 1, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 6.8s |
| dialog | `dialog_w7_models_agents` | 0 | {"PASS": 2, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 17.5s |
| dialog | `dialog_w7_permissionless` | 0 | {"PASS": 2, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 16.5s |
| dialog | `dialog_w8_question_governance` | 0 | {"PASS": 3, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 19.9s |
| prompt | `prompt` | 1 | {"PASS": 15, "FAIL": 1, "BLOCKED": 0, "UNDECIDABLE": 0} | 129.0s |
| prompt | `prompt` | 4 | {"PASS": 15, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 1} | 118.8s |
| prompt | `prompt` | 0 | {"PASS": 7, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 49.0s |
| prompt | `prompt_w7_ime` | 4 | {"PASS": 6, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 1} | 50.9s |
| prompt | `prompt_w8_at_complete` | 0 | {"PASS": 7, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 65.0s |
| session_view | `session_view` | 0 | {"PASS": 3, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 22.9s |
| session_view | `session_view_w3_p1` | 0 | {"PASS": 4, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 26.2s |
| session_view | `session_view_w3_sessions` | 1 | {"PASS": 15, "FAIL": 1, "BLOCKED": 0, "UNDECIDABLE": 0} | 136.0s |
| session_view | `session_view_w3_transcript` | 0 | {"PASS": 14, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 98.7s |
| shell | `shell` | 0 | {"PASS": 10, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 72.1s |
| shell | `shell_w4_a` | 0 | {"PASS": 14, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 108.0s |
| shell | `shell_w4_b` | 0 | {"PASS": 15, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 117.8s |
| shell | `shell_w4_c_mid` | 0 | {"PASS": 4, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 29.4s |
| stream_sync | `stream_sync` | 0 | {"PASS": 2, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 14.3s |
| stream_sync | `stream_sync_w2` | 0 | {"PASS": 16, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 122.0s |
| stream_sync | `stream_sync_w2` | 0 | {"PASS": 8, "FAIL": 0, "BLOCKED": 0, "UNDECIDABLE": 0} | 63.8s |

> `adapter_rc` 语义：0=全 PASS；1=有 FAIL；4=有 UNDECIDABLE。均与四值自洽。

---

## 八、纪律与复算

- 未重启 8770/核；未按名清场；未打印密钥；空帧不判（min bytes_read=1997、零断言 case=0）。
- 单轮 chunk ≤290s、单案 ≤115s、代码级墙（`deadline.py`）；总 wall 1950.5s ≤ 50min（3000s）；`partial=false`。
- 每个正式执行/复跑均经 `test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`。
- 本波新增：`WAVES/build_w8_final3.py`（聚合，代码级墙 150s）+ `WAVES/rerun_fails_7k2.py`（2 案隔离重跑，代码级墙 640s）；产品代码、recipe、判据、注册表均未改动。

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
# 全量（域串行；dialog 最后）
python test_reports\f42\mdlt\harness\run_full_258.py --tag w8final3_7k2_20261127 --domains all --wall-s 2950 --deadline-epoch <now+2900>
# 2 案隔离重跑（各 2 轮）
python test_reports\f42\mdlt\WAVES\rerun_fails_7k2.py
# 汇总
python test_reports\f42\mdlt\WAVES\build_w8_final3.py
```

