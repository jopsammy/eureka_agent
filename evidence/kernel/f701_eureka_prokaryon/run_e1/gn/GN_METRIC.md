# GN-METRIC · 跨轮指标草稿（**draft，不裁决**）

> **角色**：`F1 + GN 草稿 owner`（异手）；本文件 = **GN-METRIC 草稿**。
> **写面**：`test_reports/f701_eureka_prokaryon/run_e1/gn/**`。
> **状态声明**：本文件**不构成裁决**，结论一律 `draft: ...`；终判归人类 / 独立审查（GN-REVIEW / V5）。不改任何 verdict / manifest / 证据。
> **输入（只读）**：`run_0/verdict.json`、`run_e0b/verdict.json`、`run_e0c/verdict.json`、`run_e1/verdict.json`（rev2，`met`），以及各自 `threshold_manifest.json`。
> **生成**：2026-11-11（+08:00）。

---

## 0. 草稿结论

```
draft: 建议 pass（限定：N=20；N=50/100 未测；O3 completion 口径未统一）
```

**依据**：可用轮次（`deepseek-flash` real + 各轮 fake 口径）在**各自 manifest** 下逐轮 `met`；M1 比值逐轮改善（0.1377 → 0.0770 → 0.0464）；M2 在 flash real 上稳定通过（E0c 44.8×、E1 22.0×）；M3 三档均 ≤ 门限；M4 `fail_closed` / `recovery_bounded` 逐轮保持 true。

**不得据此宣称**（硬约束，见 §4）：**M2 世界级**、**新核可替代旧核**、N=50/100 达标、M3 改善、M4 有区分力。

---

## 1. 逐轮表（只列可用轮次；每格带回链）

| 轮次 | verdict（path / sha256 / result） | manifest（id / path / sha256） | 模型 / provider | M1 p50 | M2 | M3（N=1/10/100） | M4 | 可用性 |
|---|---|---|---|---|---|---|---|---|
| **E0** | `run_0/verdict.json` / `d75b7917cb1a93a8e87ccfda35423db5e43b1d74e1ff97d6063ad22c7313d41c` / **not_met** | `f701_e0_primary@1` / `run_0/threshold_manifest.json` / `0807b2dcb5dad823a7b153ecbcc9154472dec80b2eeb56ef8bddd241d41ac162` | **fake**（SEM=BLOCKED）；`run_0/real_*` = v4-pro（exploratory） | `461.0 → 63.5`（r=**0.1377**，pass） | eps `12.0411 → 1.5757`（r=**0.1309**，**fail**；缺口 12.928×） | `2.6836 / 0.5469 / 0.0561`（另有 N=50 `0.1098`；pass） | `1.0 / 1.0`，fc/rb=true（`fixture_limited`，affected 1） | **历史轮**：M2 口径为 tail-window `events/s`，已被 E0c 判定为实验语义缺陷（F0 R1/R2）；只作趋势锚点 |
| **E0b** | `run_e0b/verdict.json` / `192935638dc5bf58bfb0d1f842a5d484155eac38852a6c6a2a775981856fd642` / **met** | `f701_e0b_primary@1` / `run_e0b/threshold_manifest.json` / `de897b1b09348ee7556517ffc42f750e113e82c9316768d032919bc4e8aa2865` | 主臂 **real v4-pro**（**exploratory**）；另 fake analog | `409.0 → 31.5`（r=**0.0770**，fake；pass） | real `0.3 → 17.2`（**57.33×**，**exploratory**）/ fake analog 治疗臂 `39.5` cps | `2.6953 / 0.5480 / 0.0566`（fake；pass） | 继承 E0（`measured_in_e0b=false`），`1.0/1.0` | **仅 fake 可用**；real 臂 v4-pro **不得引用为结论** |
| **E0c** | `run_e0c/verdict.json` / `dbab1130a8d8b0d589ab11b74d03963b0ba9ed6d353426181fbd6487c3cff427` / **met** | `f701_e0c_primary@1` / `run_e0c/threshold_manifest.json` / `bbd7786c923e65025613b570c17def12741e211e765dedd1b738adb8e623ddca` | **real deepseek-flash**（核日志 + `data.model` 双证） | `409.0 → 31.5`（r=**0.0770**；**复用 E0b fake 臂**，无 E0c M1 探针） | cps `0.5 → 22.4`（**44.8×**；queue 20≤40；2 reps 22.4/22.4） | `2.6953 / 0.5480 / 0.0566`（**复用 E0b fake 臂**；pass） | affected `2 / total 4`，ratio **1.0**（**按臂自归一化 = 2/2**，`fixture_limited`）；fc/rb=true；recovery `24 ms/30 000 ms`（首次两臂实探） | **可用**（M2 real；M1/M3 fake 复用；M4 fake） |
| **E1** | `run_e1/verdict.json` / `4c263920cd5a44bdab41bba51e4a91986c2f4ef8e8f92dbf33ccfe00b67e6510` / **met**（rev2） | `f701_e1_primary@1` / `run_e1/threshold_manifest.json` / `fb5763c1fcb484b2749eb2b874152702f863d303ef9225030b94ab4490467737` | **real deepseek-flash**（`policy_match=true`，evidence hits 378） | `388.0 → 18.0`（r=**0.0464**；post-manifest；fake） | cps `1.4 → 30.8`（r1 31.4 / r2 30.2；**22.43×/21.57×**；queue 20≤40） | `2.7305 / 0.5582 / 0.0580`（post-manifest；fake；pass） | affected `2 / total 4` → ratio **0.5**（**分母=total**，与 E0c 自归一化口径不同）；base `2 / 2` = 1.0；fc/rb=true；recovery `19 ms/30 000 ms` | **可用**（M2 real；M1/M3/M4 fake；O2/O3 限定） |

> **verdict 自身的完整性回链**：`run_e1/verdict.json#old_verdicts_untouched` 记录的三份旧 verdict sha256 与本次 F1 复算**逐一相同**（d75b… / 1929… / dbab…）；E1 的 26 项输入 sha256 见 `#inputs`。

### 1.1 独立门（不并入 met）

| 轮次 | SEM | AEP | 说明 |
|---|---|---|---|
| E0 | `BLOCKED` | `MISSING` | fake provider → 语义不可判；AEP 轴未跑 |
| E0b | `PARTIAL / BLOCKED` | `MISSING` | `G_ROUND_GO_E0B.md`：条件②③ 不成立 |
| E0c | verdict 内 `partial`（旧 `sem_compare_real.json`）→ **SEM v3 = pass**（`sem3_real_compare.json`） | verdict 内 `undecidable`（旧 bundle）→ **`aep_r2` = 9/9 met** | 两代产物并存；本表按**较新独立门**登记，见 D-GN-M-1 |
| E1 | **3/3 pass** | **9/9 ×2 PASS**（fixed/adaptive；`headroom=1`） | `verdict.json#semantic_gate` / `#aep_gate` |

---

## 2. 趋势（跨轮；只看同口径可比的量）

| 量 | E0 | E0b | E0c | E1 | 读法 |
|---|---|---|---|---|---|
| **M1** p50 base → treat（r） | 461.0 → 63.5（**0.1377**） | 409.0 → 31.5（**0.0770**，fake） | 409.0 → 31.5（**0.0770**，复用） | 388.0 → 18.0（**0.0464**，fake） | 比值逐轮改善；**baseline 绝对值逐轮变化（461/409/388）⇒ 绝对值不可跨轮直比** |
| **M2** | eps 12.0411 → 1.5757（**0.1309**，fail） | real v4-pro 0.3 → 17.2（57.33×，**exploratory**）；fake 治疗 39.5 | cps 0.5 → 22.4（**44.8×**，flash） | cps 1.4 → 30.8（**22.0×**，flash） | **治疗臂绝对 cps 单调上升 17.2 → 22.4 → 30.8**；但**基线 cps 也从 0.5 升到 1.4**、且 E1 换了 completion 口径 ⇒ **比值不可跨轮直比**（O3） |
| **M3** N=1/10/100 | 2.6836 / 0.5469 / 0.0561 | 2.6953 / 0.5480 / 0.0566 | 同 E0b（复用） | 2.7305 / 0.5582 / 0.0580 | 三档均 ≤ 各自门限；**逐轮轻微上升**（N=1 +0.0352、N=10 +0.0102、N=100 +0.0014）⇒ **达标但不改善** |
| **M4** affected/total → ratio | 1/1 → 1.0（fixture_limited） | 继承 E0 | affected 2/total 4 → **1.0（自归一化 2/2）** | affected 2/total 4 → **0.5**（分母=total；base 2/2） | **affected 计数在 E0c/E1 都是 2（无降幅）**；ratio 变化由**分母口径**驱动（E0c 自归一化 → E1 用 total）⇒ **不可读作改善，也不可跨轮直比** |
| M4 recovery | — | — | 24 ms / 30 000 ms | **19 ms / 30 000 ms** | 有界保持；绝对值小幅改善（−5 ms），样本量极小 |

**趋势结论（draft）**：**"不劣化"成立**（M3 三档均 ≤ 门限；M4 `fail_closed`/`recovery_bounded` 逐轮 true；M1/M2 均 pass）；**"改善"只在 M1 有跨轮同向证据**（r 0.1377 → 0.0770 → 0.0464，但均为 fake 内核路径）；M2 的跨轮"改善"被**基线漂移 + 口径更换**污染，不可直读。

---

## 3. 口径与限定清单

| # | 限定 | 事实 | 影响 |
|---|---|---|---|
| Q1 | **N=20 单点** | `samples_n=20 < samples_n_min=40`；N=50 未跑（baseline 承载不足）、N=100 未跑（overrun 待批） | 支持 N=20 点判定，**不支持规模外推** |
| Q2 | **O3 completion 口径未统一** | baseline `state != busy AND message_count >= 2`；fixed/adaptive `state == terminal`；fixed `completed_sessions=157/151 > n=20` | 22× 不可读作同义吞吐提升 |
| Q3 | **O2 M4 分母不同** | base total=2，fixed total=4；affected 均 2；且跨轮口径变化（D-GN-M-6） | ratio 下降 ≠ 受影响会话减少 |
| Q4 | **M1/M3/M4 为 fake** | `legacy-loop` / `f701-fake/fake-1` | 差分不承载 flash 模型证据 |
| Q5 | **M3 基线含负值** | N=1 −0.6367、N=100 −0.7093；门限 R4 用 `max(0,base)` | 门限含噪声底，可解释性弱 |
| Q6 | **baseline dirty** | `baseline_dirty.dirty=true`，`dirty_diff_sha256=0a6baf4d…` | 非上游 clean 核 |
| Q7 | **AEP 门限派生源跨轮** | E1 复用 E0c 的 secondary 派生规则（E0c 派生自 `aep_r2 fixed`） | AEP 只作独立门 |
| Q8 | **SEM 样本少** | 每轮 4 prompt × 每臂 n=1 | 语义层覆盖有限（见 GN-SEM §4） |
| Q9 | **E0 的 M2 口径已废弃** | tail-window `events/s`；12.928× 缺口由窗口位置/事件粒度造成（F0 R1/R2） | E0 的 not_met **不是容量结论** |
| Q10 | **exploratory 排除** | E0b real 主臂与 `run_0/real_*` = `deepseek/deepseek-v4-pro` | 本表已标注，**不作结论** |

---

## 4. 不得据此宣称（硬约束）

- ❌ **不得宣称「M2 世界级」**——N=20 单点；基线 1.4 cps 且 CV 小但绝对低；per-turn 工作负载不等价（F0 R6 未重测）；O3 口径未统一。
- ❌ **不得宣称「新核可替代旧核」**——V6 未到；baseline 为 dirty dev 树（Q6）；M1/M3/M4 为 fake（Q4）；读模型产品可见性未验（F1 AR1-5）。
- ❌ 不得宣称 N=50 / N=100 达标（Q1）。
- ❌ 不得宣称 M3 改善（Q5 + 趋势：N=1/N=10 绝对值上升）。
- ❌ 不得宣称 M4 有区分力（Q3）。
- ❌ 不得把 E0b real / `run_0/real_*`（v4-pro）当结论（Q10）。
- ❌ 不得把 E1 `result=met` 读作「全部未决项已闭合」——O2/O3/O5/O7/O9 仍保留（`run_e1/verdict.json#open_items`）。

---

## 5. 偏离登记（本文件自身）

| id | 事项 | 事实 | 处理 |
|---|---|---|---|
| D-GN-M-1 | E0c 的 SEM/AEP 存在两代产物 | `verdict#semantic_gate=partial` / `#aep_gate=undecidable`（旧 bundle） vs `sem3_real_compare.json=pass` / `aep_r2=9/9 met` | 本表对独立门按较新产物登记，并保留两代并存事实；**不改 verdict** |
| D-GN-M-2 | E0c M1/M3 为 E0b 复用 | `verdict#per_metric.M1.raw.p50_fixed_source=run_e0b/m1m3/a0/M1.fixed.json`；`reuse` 字段明示 | 趋势表标注「复用」，不计为独立新测量 |
| D-GN-M-3 | E0b real 主臂为 v4-pro | `run_e0b/baseline/arm_state.json#model=deepseek/deepseek-v4-pro` | 标 exploratory；只用其 fake analog |
| D-GN-M-4 | E1 baseline cps 从 0.5 升至 1.4 | E0c base 0.5（0.6/0.4）；E1 base 1.4/1.4（completed 7/7、aborted 13/13） | 比值不可跨轮直比；只比治疗臂绝对值 |
| D-GN-M-5 | M3 跨轮轻微上升 | E1 相对 E0b/E0c：+0.0352 / +0.0102 / +0.0014 MB/会话 | 记为「达标非改善」，不写成"不劣化即无漂移" |
| D-GN-M-6 | M4 ratio 跨轮口径变化 | E0c：`affected_ratio_fixed=1.0` 但 `affected=2 / total=4`（**按臂自归一化 2/2**，`fixture_limited`，见 `run_e0c/verdict.json#per_metric.M4.caveat`）；E1：`affected=2 / total=4 → 0.5`（分母=total） | E0c→E1 的 `1.0→0.5` **是口径变化，不是新观测到的改善**；M4 ratio 不可跨轮直比 |

---

## 6. 未测项（`[UNMEASURED]`）

| # | 项 | 状态 |
|---|---|---|
| U1 | N=50（两臂，real） | 未跑（Q1） |
| U2 | N=100（两臂，real） | 未跑（overrun 待批） |
| U3 | 统一 completion 口径后的 M2 | 未跑（AR1-1） |
| U4 | 等分母 M4 | 未跑（AR1-3） |
| U5 | real-provider 的 M1/M3/M4 | 未跑（Q4） |
| U6 | 长回复 p95 / TTFT | 未测（F1 R1） |
| U7 | ≥2 tool_calls 场景 | 未覆盖（F1 R2） |
| U8 | per-turn 工作负载受控对照（N=1） | 未测（F1 R6） |
| U9 | 读模型端到端可见性 | 未验（AR1-5） |
| U10 | clean 上游核基线 | 未测（Q6） |
| U11 | AEP 压力缩容（真实缩容路径） | 部分覆盖（E1 adaptive 有下行 3→2；OOM 缩容未验） |
| U12 | healthz lag 分位 | 未测（AR1-4） |

---

## 7. 自检与 wall

| 项 | 内容 | 结果 |
|---|---|---|
| 器械自检 | 回读 4 份 verdict + 4 份 manifest 的 `result` / `manifest_id` / sha256 / 各指标原值 | 全部吻合 |
| 红先证 ① | 把 E1 M2 比值期望写成 10.0 | **AssertionError（RED-OK）** |
| 红先证 ② | 把 E1 `result` 期望写成 `not_met` | **AssertionError（RED-OK）** |
| 交叉一致性 | 三份旧 verdict sha256 与 `run_e1/verdict.json#old_verdicts_untouched` 比对 | **逐一相同** |
| wall | 只读取证 + 复算 + 撰写 | ≈6 min（全部只读，无长循环） |

> **回链口径**：本表每个数值均来自对应 `verdict.json#per_metric.*`；原始值可在同目录 `threshold_manifest.json` 与各 `M*.json` 复核。唯一例外已在表内显式标注（E0c 的 M1/M3 复用、E0b 的 real 臂 exploratory）。
