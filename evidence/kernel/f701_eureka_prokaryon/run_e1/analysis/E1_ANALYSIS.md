# E1 分析草稿（E1-ANALYSIS）

> 角色：`E1-ANALYSIS`（草稿，不判定）。本文件只做**数值汇总、归一化、证据回链与诚实标注**；**不写 verdict / met 结论**，不改证据、manifest 或旧 verdict。证据 JSON 自带的 `status` / `judgement` 字段仅作“引用值”出现，不是本文的判定。
>
> 写面：`test_reports/f701_eureka_prokaryon/run_e1/analysis/**`（本文、`e1_table.json`、`consistency_check.py`、`README.md`）。
> 机读对照表：`run_e1/analysis/e1_table.json`；回读校验：`run_e1/analysis/consistency_check.py`（118/118 PASS，exit 0）。

## 0. 输入与作废清单

**判定输入（只读）**：`threshold_manifest.json` / `.flat.json` / `baseline_reference.json` / `threshold_manifest.secondary_aep.json`；`prereg_e1/E1_prereg.json`；`real_base_r{1,2}/M2LOOP.baseline.json`；`post_real_fixed_r{1,2}/M2LOOP.fixed.json`；`post_real_adaptive_r1/M2LOOP.adaptive.json`；`fake_{base_r1,base_r2,fixed_r1,fixed_r2,adaptive_r1}` + `post_fake_fixed_r1`；`m_{baseline,fixed}_M{1,3}`、`m_{baseline,fixed}_M4`；`sem/compare_r{1,2,3}.json`；`ar03/{AEP.fixed.json,AEP.adaptive.json,scale_evidence.json}`；流式/tool 证据取自 `post_real_*` 的 `treatment.db` 与 `sem/real_fixed_r1/sem_dump.json`。

**作废（不得作判定输入；仅留作对照）**：

| 路径 | 原因 | 本轮是否取值 |
|---|---|---|
| `run_e1/real_fixed_r1` | pre-manifest；由 `post_real_fixed_r1` 取代 | 否 |
| `run_e1/real_fixed_r2` | pre-manifest；由 `post_real_fixed_r2` 取代 | 否 |
| `run_e1/real_adaptive_r1` | pre-manifest；由 `post_real_adaptive_r1` 取代 | 否 |
| `run_e1/m_fixed_M4` | pre-manifest；无 post 对应臂 | **是（仅 M4 值沿用，表内标注）** |

数值差距佐证（H13）：作废臂 `real_fixed_r1` completed_sessions=129 vs post 157；`real_fixed_r2`=137 vs post 151；`real_adaptive_r1`=120 vs post 132（对应 `M2LOOP.*.json#value.completed_sessions`）。

## 1. 门限与 manifest 事实

| 项 | 值 | 回链 |
|---|---|---|
| manifest_id | `f701_e1_primary@1` | `threshold_manifest.json#manifest_id` |
| source_fingerprint | `4e9b0d2f…c034` | 同上 |
| samples_n / min / design-min | 20 / 40 / 40 | `#samples_n`, `#samples_n_min`, `#samples_n_min_design` |
| window_ms | 200 | `#window_ms` |
| model_policy | deepseek / `deepseek-flash` | `#model_policy` |
| baseline_dirty | true（`dirty_diff_sha256=0a6baf4d…`） | `#baseline_dirty` |
| N_scale | N_measured=20；N_50=未跑（baseline 承载不足）；N_100=未跑（overrun 待批） | `#n_scale` |
| manifest mtime | 1794355094827（2026-11-11 07:58:14.827） | 文件系统 stat |

门限（`threshold_manifest.json#metrics`）：M1 `≤360.38`；M2 `≥1.54 cps` 且 `queue≤40`；M3 `≤8.0767 / 1.19 / 1.0`（N=1/10/100）；M4 `≤base 且 fail_closed=true 且 recovery_bounded=true`。secondary AEP：migration `≤5`、scale_events `≤4`、`thrash_max=1`（`threshold_manifest.secondary_aep.json`）。

**mtime gate 事实**（code-level 回读，见 `e1_table.json#mtime_evidence`）：

- baseline M2（`real_base_r1/r2`）mtime < manifest mtime：**成立**（1794354780151 / 1794354809194 < 1794355094827）。
- post M2（`post_real_fixed_r1/r2`、`post_real_adaptive_r1`）mtime > manifest mtime：**成立**（1794355116462 / 1794355130508 / 1794355145221）。
- **M1/M3/M4 fixed 的 mtime 早于 manifest**：m1=1794354905029、m3=1794355049977、m4=1794355057014 < 1794355094827（H5/H4；角色输入允许 M1/M3 使用、仅 M4 列作废，但时序事实留痕）。

## 2. 四指标表（原始值）

> “算术比较”列只做减法/比值，**不构成判定**。

| 指标 | 单位 | baseline | fixed | adaptive | 门限 | 算术比较（不构成判定） | 证据自述状态（引用） | 回链 |
|---|---|---|---|---|---|---|---|---|
| M1 A_main_kernel | ms p50（n=20） | **388.0**（p95 429.7） | **47.5**（p95 85.25） | — | ≤360.38 | fixed−base = **−340.5 ms**；比值 **0.1224**（降幅 87.76%）；fixed−门限 = −312.88，base−门限 = +27.62 | `PASS` | `m_baseline_M1/M1.baseline.json#value`；`m_fixed_M1/M1.fixed.json#value` |
| M2 throughput_queue | completed sessions/s | **1.4 / 1.4** | **31.4 / 30.2** | **26.4** | ≥1.54；queue≤40 | 比值 **22.43× / 21.57× / 18.86×**；fixed−门限 = +29.86 / +28.66，adaptive = +24.86，base = −0.14 | `PASS` | `real_base_r{1,2}/M2LOOP.baseline.json`；`post_real_fixed_r{1,2}/M2LOOP.fixed.json`；`post_real_adaptive_r1/M2LOOP.adaptive.json` |
| M3 memory_per_session | MB/session（n=120） | **−0.6367 / 0.1900 / −0.7093** | **2.7070 / 0.5594 / 0.0580** | — | ≤8.0767 / 1.19 / 1.0（N=1/10/100） | Δ = **+3.3438 / +0.3693 / +0.7673**；fixed−门限 = −5.3697 / −0.6306 / −0.9420 | `PASS` | `m_baseline_M3/M3.baseline.json#value`；`m_fixed_M3/M3.fixed.json#value` |
| M4 crash_recovery | affected_ratio | **1.0（2/2）**，fc/rb=true | **0.5（2/4）**，fc/rb=true | — | ≤base 且 fc/rb=true | 比值 **0.5**；**分母 2→4**（affected 均 2） | `PASS` | `m_baseline_M4/M4.baseline.json#value`；`m_fixed_M4/M4.fixed.json#value`（pre-manifest 沿用） |

补充原值：

- M2 queue 三口径（baseline r1/r2 → fixed r1/r2 → adaptive）：local **20/20 → 20/20 → 20**；health **0/1 → 5/4 → 5**；reported **8/14 → 8/8 → 11**；门限 40（`#evidence.detail.queue_depth_max_*`，H10）。
- M2 outcomes：baseline **completed 7 / aborted 13**（r1、r2 同）；fixed **completed 157 / 151**（无 aborted 键）；adaptive **completed 132**（`#evidence.detail.outcomes`，H6）。
- M1 `p50_ratio` 相对 5000ms 占位：baseline 0.0776、fixed 0.0095；`terminal_ok`：baseline `null`、fixed `true`（`M1.*.json#evidence.detail`）。

## 3. 归一化表（M2；公式显式）

> 五个归一化口径：**每会话** = `events_total / completed_sessions`；**每有效事件** = `effective_events / completed_sessions`（每完成一个会话消耗的有效事件数，越低越省）；**每有效事件完成数** = `completed_sessions / effective_events`；**每秒有效事件（窗口）** = `effective_events_in_window / window_s`；**整轮** = `completed_sessions / total_elapsed_s`。cps 为证据原值 `completed_sessions_per_s`。

| 臂 | cps | 每会话 events | 每有效事件 events | 每有效事件完成数 | 窗口有效事件/s | 整轮完成/s | 整轮耗时 s | 回链 |
|---|---|---|---|---|---|---|---|---|
| baseline_r1 | 1.4 | 36.142857 | 18.428571 | 0.054264 | 14.0 | 0.436491 | 16.037 | `real_base_r1/M2LOOP.baseline.json` |
| baseline_r2 | 1.4 | 36.0 | 18.428571 | 0.054264 | 12.4 | 0.435784 | 16.063 | `real_base_r2/M2LOOP.baseline.json` |
| fixed_r1 | 31.4 | 5.0 | 5.0 | 0.2 | 132.6 | 23.457343 | 6.693 | `post_real_fixed_r1/M2LOOP.fixed.json` |
| fixed_r2 | 30.2 | 5.0 | 5.0 | 0.2 | 128.6 | 22.420193 | 6.735 | `post_real_fixed_r2/M2LOOP.fixed.json` |
| adaptive_r1 | 26.4 | 5.0 | 5.0 | 0.2 | 114.8 | 18.420318 | 7.166 | `post_real_adaptive_r1/M2LOOP.adaptive.json` |

分母原值：sessions 7/7/157/151/132；effective_events 129/129/785/755/660；events_total 253/252/785/755/660（各文件 `#value`）。**per-session 事件数不可跨臂直接等价**：baseline 是 opencode 包装事件词表，fixed/adaptive 是 A0 词表（H7）。整轮完成/s 与 cps 的差异来自 `completed_sessions_per_s` 的窗口口径 vs `total_elapsed_s` 的全轮口径。

## 4. fake vs real

| 臂 | provider | cps | completed_sessions | events_total | events/session | invalid_events | queue local | 回链 |
|---|---|---|---|---|---|---|---|---|
| baseline_r1 | fake | 0.4 | 2 | 250 | 125.0 | 127 | 20 | `fake_base_r1/M2LOOP.baseline.json` |
| baseline_r2 | fake | 0.4 | 2 | 248 | 124.0 | 126 | 20 | `fake_base_r2/M2LOOP.baseline.json` |
| fixed_r1 | fake | 50.0 | 250 | 1500 | 6.0 | 750 | 15 | `fake_fixed_r1/M2LOOP.fixed.json` |
| fixed_r2 | fake | 47.0 | 235 | 1410 | 6.0 | 705 | 15 | `fake_fixed_r2/M2LOOP.fixed.json` |
| fixed_post | fake | 39.8 | 199 | 1194 | 6.0 | 597 | 14 | `post_fake_fixed_r1/M2LOOP.fixed.json` |
| adaptive_r1 | fake | 34.2 | 171 | 1026 | 6.0 | 513 | 15 | `fake_adaptive_r1/M2LOOP.adaptive.json` |
| baseline_r1 | real | 1.4 | 7 | 253 | 36.142857 | 124 | 20 | `real_base_r1/M2LOOP.baseline.json` |
| baseline_r2 | real | 1.4 | 7 | 252 | 36.0 | 123 | 20 | `real_base_r2/M2LOOP.baseline.json` |
| fixed_r1 | real | 31.4 | 157 | 785 | 5.0 | 0 | 20 | `post_real_fixed_r1/M2LOOP.fixed.json` |
| fixed_r2 | real | 30.2 | 151 | 755 | 5.0 | 0 | 20 | `post_real_fixed_r2/M2LOOP.fixed.json` |
| adaptive_r1 | real | 26.4 | 132 | 660 | 5.0 | 0 | 20 | `post_real_adaptive_r1/M2LOOP.adaptive.json` |

对照要点（仅陈述）：fake fixed 50.0/47.0、post 39.8、adaptive 34.2，均高于同臂 real（31.4/30.2、26.4）；fake baseline 0.4/0.4 低于 real 1.4/1.4。fake 的 invalid_events 显著（750/1410/1194），real post fixed 为 0；fake baseline 词表为 `message.*.updated.1`，fake fixed 为 `part.text.delta`，与 real 的 `message.assistant/part.text` 不同（H7）。

## 5. SEM（3/3 文件自述 pass）

| 运行 | sem（引用） | honesty A/B | prompts | registered_deviations | equivalent_on | differs_on | 回链 |
|---|---|---|---|---|---|---|---|
| r1 | pass | true / true | 4 | 9（3 distinct） | `seq_gapless_equal` | text、text_normalized、tool_sequence、terminal、event_types | `sem/compare_r1.json` |
| r2 | pass | true / true | 4 | 9（3 distinct） | `seq_gapless_equal` | 同上 | `sem/compare_r2.json` |
| r3 | pass | true / true | 4 | 9（3 distinct） | `seq_gapless_equal` | 同上 | `sem/compare_r3.json` |

**登记偏离 3 条（distinct id）**，每文件各 9 条（4+4+1），均 `counted_as_failure=false`（H16）：

1. `baseline_no_durable_terminal`（×4）：baseline 无 durable `session.terminal`；fixed 有 1 条 `completed`。
2. `event_vocabulary_wrapper`（×4）：baseline 事件为 `message.part.updated.1` / `message.updated.1` / `session.created.1` / `session.updated.1`；fixed 为 `session.created` / `message.user` / `message.assistant` / `part.text` / `session.terminal`（prompt 2 另有 `tool.call` / `tool.result`）。
3. `tool_surface_baseline_denied_a0_f701_echo`（×1，prompt 2）：baseline 无 `f701_echo`（a_tool_calls=0，文本 “No `f701_echo` tool is available to me.”）；fixed 调用 1 次、结果 ok=true、回复 `DONE`。

**4 条 prompt 文本对照**（`compare_r1.json#prompts[*].text`）：`Reply with exactly: OK` → a=`OK`, b=`OK`；`What is 2+2?` → `4`/`4`；tool prompt → a=无工具声明, b=`DONE`；`Reply with the single word: ECHO` → `ECHO`/`ECHO`。`text_equal_on_non_tool_prompts=true`、`semantic_proxy=true`（`owner_conclusion.semantic_effective`）。

## 6. AEP（fixed / adaptive 各 9/9 键 PASS）

| 键 | fixed | adaptive |
|---|---|---|
| AEP-1 .. AEP-5 | PASS ×5 | PASS ×5 |
| aep_migration | PASS | PASS |
| aep_oom | PASS | PASS |
| aep_scale_events | PASS | PASS |
| aep_split_brain | PASS | PASS |

回链：`ar03/AEP.fixed.json#value`、`ar03/AEP.adaptive.json#value`（`samples_n=9`）。

**scale 证据**（`ar03/scale_evidence.json`）：`initial_n=2`、`max=3`、`min=1`、`n_at_max=3`、`directional_events=2`、`scale_events=2`（2→3、3→2）、`thrash=1`、`thrash_event_stream=0`、`rapid_reverse_suppressed=true`、`lease_unchanged=true`、`seq_unchanged=true`、`status=PASS`。

**门限对照**（`threshold_manifest.secondary_aep.json`）：migration 门限 5、observed_fixed=3；scale_events 门限 4、observed_fixed=2；`thrash_max=1`。注意派生源为 **e0c** fixed（`source_fingerprint_detail.fixed_json` 指向 `run_e0c/aep_r2/fixed/AEP.fixed.json`），E1 复用同一规则（H11）；manifest 记录 observed_fixed `thrash=0`，E1 adaptive scale 证据 `thrash=1`（反向被 suppress，事件流 0 条；H12）。

## 7. 流式 / 工具证据摘要

**流式**（`treatment.db` 的 `event` 表；`message.assistant.data` 含 `stream` / `ttft_ms` / `chunks`，单条 `part.text`）：

| 臂 | message.assistant | stream=true | ttft_ms n | ttft min/max/mean | chunks | part.text | latency mean | 回链 |
|---|---|---|---|---|---|---|---|---|
| post_real_fixed_r1 | 157 | 157 | 157 | 288 / 1224 / 577.36 | [1] | 157 | 584.0 | `post_real_fixed_r1/treatment.db` |
| post_real_fixed_r2 | 151 | 151 | 151 | 276 / 1104 / 614.42 | [1] | 151 | 621.7 | `post_real_fixed_r2/treatment.db` |
| post_real_adaptive_r1 | 132 | 132 | 132 | 327 / 1116 / 642.55 | [1] | 132 | 648.5 | `post_real_adaptive_r1/treatment.db` |

每会话 1 条 assistant + 1 条 part.text（157/151/132），`chunks` 恒为 1（即单 chunk 流式）。baseline 臂词表无 `message.assistant/ttft_ms`，故流式统计不覆盖 baseline（H14）。

**工具路径**：SEM prompt 2（`Use the f701_echo tool…`）fixed 侧有 `tool.call` + `tool.result`，`f701_echo`、`ok=true`、结果 `{"text":"ping"}`；baseline 侧 0 调用（登记偏离 #3）。**多 tool 并发**：E1 全部 loop 臂 `message.assistant.tool_calls` 无 ≥2 条的非空记录（H15）——本轮只能给“单 tool 往返”证据，不能声明多 tool 并发已覆盖。

## 8. 诚实标注（H1–H16 摘要）

| ID | 事项 | 关键事实 |
|---|---|---|
| H1 | N=50/100 未跑 | N=20 < design-min 40；N_50/N_100 均“未跑”，非 0 |
| H2 | M3 baseline 负值噪声 | −0.6367 / −0.7093（N=1/100）；门限 R4 以 `max(0,base)` 抬升噪声底 |
| H3 | M4 分母不同 | baseline 2/2 vs fixed 2/4；affected 均 2 |
| H4 | M4 fixed 为 pre-manifest 沿用 | `m_fixed_M4` mtime 早于 manifest；无 post 对应臂 |
| H5 | M1/M3 fixed 早于 manifest | 07:55:05 / 07:57:29 < 07:58:14 |
| H6 | M2 completion rule 按臂不同 | baseline `state != busy AND message_count>=2`；fixed/adaptive `state == terminal`；baseline 13/20 aborted |
| H7 | M2 事件词表不同 | baseline 包装事件；fixed/adaptive A0 事件；per-session 不可直接等价 |
| H8 | baseline 源 dirty | `dirty=true` + `dirty_diff_sha256` |
| H9 | warmup_ready_all=false | 五个 M2 臂均 false；warmup_wait 1.0~1.02 s |
| H10 | queue 三口径并存 | local 20 / health 0~5 / reported 8~14，门限 40 |
| H11 | AEP 门限派生源为 e0c | `secondary_aep.source_fingerprint_detail` 指向 e0c；E1 复用规则 |
| H12 | AEP thrash 1 vs observed 0 | E1 adaptive thrash=1（suppressed），thrash_max=1 |
| H13 | 作废臂与 post 差显著 | 129/137/120 vs 157/151/132 |
| H14 | 流式仅 treatment 臂 | baseline 无 `message.assistant` |
| H15 | 多 tool 并发缺席 | loop 臂无 ≥2 tool_calls |
| H16 | SEM 偏离口径 | 每文件 9 条、3 distinct id；均不计失败 |

详细文本与回链见 `e1_table.json#honesty_annotations`。

## 9. 未决项

| ID | 未决 | 需要什么 |
|---|---|---|
| U1 | N=50/100 | baseline 承载扩容 + overrun 批文 |
| U2 | 多 tool 并发覆盖 | 多工具 prompt 的 MDLT 或 SEM 扩展 |
| U3 | M3 负 baseline 噪声校正 | 更长采样窗/更强基线隔离，或绝对值口径 |
| U4 | M4 同分母 | equal-denominator seed 设计或补充运行 |
| U5 | M1/M3 fixed 早于 manifest 的时序合规 | 由 E1-VERDICT 裁决接受或重跑 |
| U6 | queue 口径选择 | 判定文档指定唯一口径或全列 |

## 10. 复算

```powershell
python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\run_e1\analysis\consistency_check.py"
```

预期：`CONSISTENCY: PASS 118/118 checks`，exit 0（本次实测一致）。脚本只读证据、不回写；内置 120s 硬墙 / 90s 检查墙。
