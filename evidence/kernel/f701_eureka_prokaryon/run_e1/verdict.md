# E1-VERDICT — 独立裁判判决（机械判定）· rev2

- **round**: E1
- **role**: `E1-VERDICT`（非 A1.x 实现者、非 E1-ANALYSIS、非 G-M 组长）
- **revision**: 2 —— O1 闭合（M1/M3/M4 改用 post-manifest 重跑）
- **manifest**: `run_e1/threshold_manifest.json`（`f701_e1_primary@1`，sha256 `fb5763c1…0467737`，mtime `1794355094827`）
- **prereg**: `prereg_e1/E1_prereg.json`（`go_no_go = VERDICT met ∧ SEM pass ∧ AEP pass`）
- **判定口径**: 仅按 manifest 机械判定 M1–M4；SEM / AEP 只登记为独立门，**未并入** result
- **result**: **met**
- **自检**: `verdict_selfcheck.py` → **PASS**，161/161，exit `0`；红先证 `--negative-test` → 5/5 RED-OK

---

## 一、四指标（原值 / 门限 / 判定）

| 指标 | 处理臂原值（post-manifest） | 基线 / 门限 | 判定 | pass |
|---|---|---|---|---|
| **M1** A_main_kernel（p50, ms） | **18.0**（`post_m_fixed_M1`，p95 41.55，n=20） | base 388.0；m1_ratio 0.928806；绝对门 ≤360.38ms | 18.0/388.0 = **0.046392** ≤ 0.928806 且 18.0 ≤ 360.38 | ✅ |
| **M2** throughput_queue（cps, N=20） | **31.4**（r1）/ **30.2**（r2）；queue_max **20** | base 1.4；m2_ratio 1.1；cps 下限 1.54；queue ≤40 | ratio 22.429 / 21.571 ≥1.1；cps ≥1.54；queue 20 ≤40 | ✅ |
| **M3** memory_per_session（MB/session） | N=1 **2.73046875**；N=10 **0.558203125**；N=100 **0.0580078125** | 门限 8.0767 / 1.19 / 1.0（manifest 权威） | 三点均 ≤ 门限（余量比 0.338067 / 0.469078 / 0.058008） | ✅ |
| **M4** crash_recovery | affected **2** / total 4（ratio 0.5），fc/rb true，恢复 19ms | base affected **2** / total 2（ratio 1.0） | affected_fixed 2 ≤ affected_base 2；fail_closed **true**；recovery_bounded **true** | ✅ |

M2 的 adaptive 臂（`post_real_adaptive_r1`，cps 26.4）**只作参考**，不参与门判定（门只判 fixed）。

**result = met 的理由**：四项在 manifest 门限下全部 pass，且无数据缺失。全部由 `verdict_selfcheck.py` 用 `Decimal` 独立复算。

---

## 二、时序门（重算：含 M1/M3/M4 post 时间）

规则：`baseline.end < manifest.mtime < min(post_fixed.start)`

| 项 | 取值（epoch ms） | ISO (UTC) | 来源 |
|---|---|---|---|
| baseline.end | `1794354810000` | 2026-11-10T23:53:30 | max(`real_base_r{1,2}/…/time_wall.json#finished_at`) |
| **manifest.mtime** | `1794355094827` | 2026-11-10T23:58:14.827 | manifest `mtime_gate` |
| M2_r1 start | `1794355103000` | 2026-11-10T23:58:23 | `post_real_fixed_r1/…/time_wall.json` |
| M2_r2 start | `1794355117000` | 2026-11-10T23:58:37 | `post_real_fixed_r2/…/time_wall.json` |
| **M1 start** | `1794356326000` | **2026-11-11T00:18:46** | `post_m_fixed_M1/case/post_m_M1/time_wall.json` |
| **M3 start** | `1794356340000` | **2026-11-11T00:19:00** | `post_m_fixed_M3/case/post_m_M3/time_wall.json` |
| **M4 start** | `1794356412000` | **2026-11-11T00:20:12** | `post_m_fixed_M4/case/post_m_M4/time_wall.json` |
| min(post_fixed.start) | `1794355103000` | 2026-11-10T23:58:23 | min(上列五项) |

- `baseline_end_lt_manifest_mtime` = **true**
- `manifest_mtime_lt_post_fixed_start` = **true**
- `all_post_fixed_starts_gt_manifest_mtime` = **true**（M1/M2_r1/M2_r2/M3/M4 逐一为 true）
- `gate_pass` = **true**，**`primary_ok` = true**

交叉互证：`post_m_fixed_M{1,3,4}/case_meta.json` 的 `started_ms` 分别为 `1794356326508` / `1794356340796` / `1794356412875`，**均 > manifest.mtime `1794355094827`**，且三臂 `status=PASS`（老臂已完成，非预发布）。

---

## 三、O1 状态

**O1: CLOSED（post-manifest 重跑）**

- 处理臂改为 `post_m_fixed_M1/M3/M4`；旧 `m_fixed_M{1,3,4}` 全部降级为 `superseded_inputs`（`used=false`，含 sha256 留痕）。
- 旧→新：M1 `47.5 → 18.0 ms`；M3 `2.70703125/0.559375/0.0580078125 → 2.73046875/0.558203125/0.0580078125`；M4 `affected 2/4=0.5、fc/rb true`（不变，但时序合规性由 post 臂承担）。
- 自检已机械约束：`inputs` 中不得出现 `run_e1/m_fixed_M*`；三个 post 臂必须在 `inputs` 声明；`case_meta.started_ms > manifest.mtime`。

---

## 四、独立门（只登记，不并入 result）

### semantic_gate = **pass**（3/3）

| run | owner_conclusion.sem | equivalent_on | differs_on（全部 registered_deviation） | 登记条数 | counted_as_failure |
|---|---|---|---|---|---|
| `sem/compare_r1.json` | pass | `seq_gapless_equal` | text / text_normalized / tool_sequence / terminal / event_types | 9（3 类） | false |
| `sem/compare_r2.json` | pass | `seq_gapless_equal` | 同上 | 9（3 类） | false |
| `sem/compare_r3.json` | pass | `seq_gapless_equal` | 同上 | 9（3 类） | false |

honesty：3/3 两臂均 `honest=true`。登记偏离类别 = `baseline_no_durable_terminal` / `event_vocabulary_wrapper` / `tool_surface_baseline_denied_a0_f701_echo`（每轮 4+4+1=9 条，**3 个 distinct class**，O10）。

### aep_gate = **pass**（9/9 + 9/9）

- fixed：9/9 PASS；adaptive：9/9 PASS。
- **`headroom = 1`**：`aep_scale_events.thrash = 0` vs `thrash_max = 1`（另 scale_events 2 vs max 4，余量 2）。
- **scale 覆盖改善**：fixed `min=max=2`（区间 1，无伸缩面）→ adaptive `min=1 / max=3`，`n_at_max=3`，`directional_events=2`（上行+下行），快速反向被 suppress（`thrash_event_stream=0`）。
- 派生源说明：secondary AEP manifest 来自 `run_e0c/aep_r2 fixed`（E1 复用同一派生规则），仅作独立门登记（O9）。

---

## 五、作废输入（pre-manifest，不进入判定）

| 路径 | 原因 | 使用 |
|---|---|---|
| `run_e1/real_fixed_r1` | pre-manifest，由 `post_real_fixed_r1` 取代（completed 129 → 157） | 否 |
| `run_e1/real_fixed_r2` | pre-manifest，由 `post_real_fixed_r2` 取代（137 → 151） | 否 |
| `run_e1/real_adaptive_r1` | pre-manifest，由 `post_real_adaptive_r1` 取代（120 → 132） | 否 |
| `run_e1/m_fixed_M1` | pre-manifest（23:54:51–23:55:05 < manifest），由 `post_m_fixed_M1` 取代（47.5 → 18.0ms） | 否 |
| `run_e1/m_fixed_M3` | pre-manifest（23:56:20–23:57:30 < manifest），由 `post_m_fixed_M3` 取代 | 否 |
| `run_e1/m_fixed_M4` | pre-manifest（23:57:30–23:57:37 < manifest，且早于其 baseline），由 `post_m_fixed_M4` 取代 | 否 |

---

## 六、旧 verdict（sha256 未变）

| 文件 | sha256 |
|---|---|
| `run_0/verdict.json` | `d75b7917cb1a93a8e87ccfda35423db5e43b1d74e1ff97d6063ad22c7313d41c` |
| `run_e0b/verdict.json` | `192935638dc5bf58bfb0d1f842a5d484155eac38852a6c6a2a775981856fd642` |
| `run_e0c/verdict.json` | `dbab1130a8d8b0d589ab11b74d03963b0ba9ed6d353426181fbd6487c3cff427` |

本判决只读这些文件；`evidence_unchanged` 记录 **26** 项输入 sha256 与写面（仅 `verdict.json` / `verdict.md` / `verdict_selfcheck.py`）。

---

## 七、未决项（O1 已关闭；余项如实保留）

| ID | 级别 | 事项 | 影响 | 需要 |
|---|---|---|---|---|
| **O2** | medium | M4 分母不同（base total 2 vs fixed total 4） | affected 计数两臂均 2（无降幅）；ratio 1.0→0.5 由分母驱动 | 等分母 seed 设计 |
| **O3** | high | M2 两臂 completion_rule 不同（`state!=busy∧msg≥2` vs `state==terminal`） | fixed `completed_sessions` 157/151 **> 并发 n=20**（terminal 按次累计），baseline 为 20 会话中 7 completed / 13 aborted；22× 比值不可直接读作同义吞吐提升 | 统一完成判定后复测或明确口径 |
| **O4** | medium | M3 baseline 负值（N=1 −0.6367 / N=100 −0.7093） | 门限含噪声底（8.0767 / 1.0），可解释性弱 | 更长采样窗 / 更强隔离 |
| **O5** | medium | M1/M3/M4 两臂均为 fake provider（含 post 重跑臂） | 差分不承载 deepseek-flash 模型证据 | 如需 real 证据另批 real 臂 |
| **O6** | low | `post_m_fixed_M3` 内部 `mem_threshold=1024`、已作废 `m_fixed_M1` 内部 `p50_base_ms=5000` 为占位 | 其内部 judgement 不具权威性；本判决按 manifest 重算 | 已留痕 |
| **O7** | medium | `samples_n=20 < samples_n_min=40`；N=50/100 未跑 | 单点 N=20 支持本轮判定，不支持规模外推 | 承载扩容 + overrun 批文 |
| **O8** | medium | `baseline_dirty.dirty=true`（`dirty_diff_sha256=0a6baf4d…`） | 基线建立在 dirty 工作树 | 记录 dirty diff 或 clean 基线复核 |
| **O9** | low | AEP 门限派生源为 e0c fixed（同规则） | 仅独立门登记 | 留痕 |
| **O10** | low | SEM 每轮 9 条 registered_deviations（3 个 distinct class） | 「3 条」应读作「3 类」，均 counted_as_failure=false | 口径留痕 |

### model_policy（未变）

`deepseek` + `deepseek-flash`（与 manifest / prereg 一致，无换模型）；证据命中 **378**：baseline 核日志 40+40、A0 `data.model` 157+151+132、case_meta 5、SEM 3。范围限制见 O5。

---

## 八、自检（真跑）

```text
python run_e1/verdict_selfcheck.py
  → checks: 161/161 ok ; elapsed 0.025s ; SELFCHECK RESULT: PASS ; exit 0

python run_e1/verdict_selfcheck.py --negative-test
  → [RED-OK] M1 absolute-gate red / M2 cps red / M3 threshold red / M4 fail_closed red / input sha red
  → NEGATIVE RESULT: PASS (oracle can fail) ; exit 0
```

覆盖：Decimal 重算四项 + per_metric 逐字段与 pass 一致性 + 26 项输入 sha256 + 时序门（5 个 post 起跑逐一 > manifest，并取 min 复算）+ O1 闭合机械约束（禁止旧臂入 inputs、post 臂 case_meta 起跑 > manifest、status PASS）+ 3 个旧 verdict sha256 + 必填字段 / `inputs_judged` / result 枚举与一致性 + SEM 3/3 与 AEP 9/9 独立复算 + SEM/AEP 不入 per_metric 的分离检查 + manifest 回链 sha。

---

## 九、与 rev1 的差异

| 项 | rev1 | rev2 |
|---|---|---|
| M1 | 47.5ms（`m_fixed_M1`，pre-manifest） | **18.0ms**（`post_m_fixed_M1`） |
| M3 | 2.70703125 / 0.559375 / 0.0580078125 | **2.73046875 / 0.558203125 / 0.0580078125** |
| M4 | affected 2/4=0.5（pre-manifest） | 同值，但取 `post_m_fixed_M4`（时序合规） |
| 时序门 | gate 仅覆盖 real M2 两轮；M1/M3/M4 pre-manifest 登记为 O1 | gate 覆盖 **全部 5 个 post 起跑**，`all_post_fixed_starts_gt_manifest_mtime=true` |
| O1 | open（high） | **CLOSED（post-manifest 重跑）** |
| superseded | 3 条（M2 real 臂） | **6 条**（+ `m_fixed_M{1,3,4}`） |
| inputs | 23 项 | **26 项**（+3 post 指标 JSON +3 time_wall，−0；旧臂移入 superseded） |
| 自检 | 127/127 | **161/161** |

---

## 十、给委托方的结论

- **机械判定 `result = met`**（M1–M4 全 pass；SEM pass；AEP pass；时序门三段成立、`primary_ok=true`；O1 已闭合）。
- **仍不得据此宣称全局闭合**：remaining qualifiers = **O3（M2 完成判定跨臂不等价）** 与 **O2（M4 分母 2 vs 4）**；两者按 manifest 字面不阻断判定，但影响幅度解读，需委托方 / 人类裁决口径。
