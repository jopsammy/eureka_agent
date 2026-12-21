# E2b 独立判定（E2B-VERDICT）

- 轮次：**E2b**（处理臂 = `e2b/treatment_v2/*`，v2 = AR1 修复后）
- 判定者：`E2B-VERDICT`（∉ {A1.2, E2B-ANALYSIS, E2B-REPORT, E2B-METER, G-M lead}）
- 模型策略：`deepseek/deepseek-flash`（`v4pro_hits=0`；证据见 `verdict.json#model_policy.evidence`）
- 判据源：`e2b/threshold_manifest.json`（`f701_e2b_primary@1`，只读）+ `e2b/baseline_reference.json`
- 判定范围：**只判 M1–M4（W1/W2 分列）**；SEM / AEP 仅登记为独立门，不并入 `result`
- superseded：`e2b/treatment/*`（AR1 修复前，real_loop `turns_failed` 158–170）**只登记、不判定**
- 结果：**`met`**

---

## 一、四指标（原值 / 门限 / 判定）

### W1（fake provider，核架构）

| 指标 | 原值 | 门限 | 判定 |
|---|---|---|---|
| **M1 停止确证 p50** | base 380.0 ms → treat **95.5 ms**（ratio **0.2513**） | ≤ `0.767678` 且 treat ≤ 291.72 ms | **PASS** |
| **M2 吞吐/队列** | cps base `[1.2,1.2,1.0]` → treat `[44.0,40.2,48.0]`（mean ratio **38.88**），`qmax=15` | ratio ≥ `1.247` 且 queue ≤ 40 | **PASS** |
| **M3 每会话内存** | N=20 `0.28555` / N=50 `0.11703` / N=100 `0.05977` MB | ≤ `1.208` / `1.1618` / `1.0` MB | **PASS** |
| **M4 崩溃恢复** | affected **2** vs base 4；fc=true；rb=true；total 4==4（recovery 47 ms ≤ 30 s） | affected≤base ∧ fc ∧ rb ∧ total 相等(=4) | **PASS** |

> W1:M2 单位 = `completed_turns_per_s`（`prereg.load.completion` 指定主量）。辅助口径 `effective_events_per_s` 比值 = **5.2184**，同样 ≥ 1.247，方向不因口径反转。

### W2（real deepseek-flash，产品路径）

| 指标 | 原值 | 门限 | 判定 |
|---|---|---|---|
| **M1 停止确证 p50** | base 390.5 ms → treat **223.0 ms**（ratio **0.5711**） | ≤ `0.940132` 且 treat ≤ 367.12 ms | **PASS** |
| **M2 吞吐/队列** | cps base `[1.8,2.0,1.6]` → treat `[23.4,23.6,22.6]`（mean ratio **12.89**），`qmax=20` | ratio ≥ `1.98` 且 queue ≤ 40 | **PASS** |
| M3 / M4 | — | prereg W2 指标集不含 M3/M4 | UNMEASURED |

## 二、结果与理由

**`result = met`**

六格全 PASS：`M1_W1 0.2513≤0.767678`；`M1_W2 0.5711≤0.940132`；`M2_W1 38.88≥1.247 ∧ qmax 15≤40`；`M2_W2 12.89≥1.98 ∧ qmax 20≤40`；`M3` 三个 N 全部 ≤ 门限；`M4 affected 2≤4 ∧ fc ∧ rb ∧ 4==4`。

派生（**不并入 result**）：`G-ROUND-GO = (met) ∧ (SEM pass) ∧ (AEP pass) = true`。

## 三、时序门（pass）

| 断言 | 证据 | 结果 |
|---|---|---|
| `prereg.mtime < baseline.start` | 1794383976152 < 1794383985000 | ✅（早 8.8 s） |
| `baseline.end < manifest.mtime` | 1794384339000 < 1794384354893 | ✅（早 15.9 s） |
| `manifest.mtime < fixed.start` | 1794384354893 < 1794385607000 | ✅（早 1252.1 s） |

来源：`e2b/{baseline,treatment_v2}/<case>/case/<case>/time_wall.json` + 文件 mtime 复算。
manifest 声明 `mtime_ms=1794384354894`，实际 `1794384354893`（1 ms 取整差，不影响判序）。

## 四、独立门（只登记）

| 门 | 结果 | 证据 |
|---|---|---|
| **SEM** | **pass 3/3** | `e2b/sem_compare_r{1,2,3}.json`；两臂 honesty 全 true；text/terminal/event_types 差异为 registered deviation（不计失败），仅 `seq_gapless_equal` 真实相等 |
| **AEP** | **pass 9/9** | `treatment_v2/{aep_fixed,aep_adaptive}/AEP.*.json`；含 `aep_scale_events`（阈值 6，实测 1/1，thrash 0≤1）；secondary 时序 `fixed_end < manifest < adaptive_start` ✅ |

## 五、n_scale

- N=20 实测（M1–M4 全门通过）。
- N=50 / N=100：`BLOCKED(resource)`（声明 `avail 5280 MB < 6144 MB`）。
  **证据状态 = `unverified_declaration`**：e2b 内未找到该次尝试的资源门证据；20-例运行实测 `avail_min` 7609.9–8602.2 MB。按声明登记，**不外推 50/100 比值**。

## 六、自检（真跑）

```
python e2b/verdict_selfcheck.py                  -> RESULT: PASS, exit 0
python e2b/verdict_selfcheck.py --negative-test  -> RESULT: PASS (11/11 变异均 AssertionError), exit 0
```

- 11 项实测检查全绿：manifest 派生式 / Decimal 指标复算 / result / 必填字段 / 30 件输入 sha / 时序门 / SEM / AEP / superseded 排除 / n_scale / 5 旧 verdict sha。
- 红先证 11/11 必红：`result_not_met`、`m1_w1_gate`、`m2_w1_gate`、`m3_n20_gate`、`m4_equal_denominator`、`timing_prereg_before_baseline`、`old_verdict_sha`、`input_sha`、`superseded_excluded`、`aep_not_in_result`、`manifest_derivation`。
- 代码级时间墙：whole 120 s / step 30 s / stall 30 s / RSS ≤1024 MB / avail ≥6144 MB；实测 whole ≈0.05–0.06 s，RSS ≈22 MB。

## 七、旧 verdict（sha256 未变）

| 文件 | bytes | sha256 |
|---|---|---|
| `run_0/verdict.json` | 17244 | `d75b7917cb1a93a8e87ccfda35423db5e43b1d74e1ff97d6063ad22c7313d41c` |
| `run_e0b/verdict.json` | 14174 | `192935638dc5bf58bfb0d1f842a5d484155eac38852a6c6a2a775981856fd642` |
| `run_e0c/verdict.json` | 29714 | `dbab1130a8d8b0d589ab11b74d03963b0ba9ed6d353426181fbd6487c3cff427` |
| `run_e1/verdict.json` | 27757 | `4c263920cd5a44bdab41bba51e4a91986c2f4ef8e8f92dbf33ccfe00b67e6510` |
| `e2/verdict.json` | 19687 | `a3b38e50164641acf053b2e72998564197ccc35ddc6ec98a2ee9886a8bd1796a` |

本判定只写 `e2b/verdict.json` / `e2b/verdict.md` / `e2b/verdict_selfcheck.py`；30 件输入 sha256 已钉在 `verdict.json#evidence_unchanged`。

## 八、差异 / 未决（不改变 result）

| # | 事项 | 处理 |
|---|---|---|
| L1 | W1:M2 用 `completed_turns_per_s`（prereg 指定），与 E2 HARD-1 撤回的完成率口径不同 | 登记；辅助 `effective_events_per_s` = 5.2184× 同向 |
| L2 | M3 证据内 `mem_threshold=1024.0` 为占位（近恒真，D-T1） | 只按 manifest 真门限判定 |
| L3 | M4 selfcheck 明细不自洽：`instance_not_shared_kernel` 列 `shared_pids=[3084,19804,23248]` 却 `ok=true`（D-T2 候选） | 该字段不参与 M4 判据；被判量（2/2、fc 2/2、recovery 2/2、total 4）自洽 |
| L4 | 样本量低于设计下限（M1 W1 n=20 / W2 n=10 < 40） | 不报 p 值、不声称统计显著性 |
| L5 | W1 为 fake 非语义代理（baseline `f701-fake/fake-1` vs treatment `legacy-loop`） | 只证核架构 |
| L6 | N=50/100 `BLOCKED(resource)` 无证据件（声明 avail 5280） | 标 `unverified_declaration`，不外推 |
| L7 | secondary AEP 派生实例（`obs/runs/aep_fixed`，08:11:52，scale_events=4）≠ 门禁实例（`treatment_v2/aep_fixed`，08:30:39，scale_events=1） | 同 source_fingerprint `726f0799…`；两者均 ≤ 阈值 6；时序仍成立 |
| L8 | manifest mtime 声明 1 ms 差 | 不影响判序 |

## 九、wall

| 项 | 值 |
|---|---|
| 自检 actual | whole ≈ 0.05–0.06 s（limit 120 s） |
| 本判定作业 wall | 约 40 min（含全量输入读取、sha 复算、三轮自检） |
| 未跑 | N=50 / N=100（BLOCKED(resource)） |
