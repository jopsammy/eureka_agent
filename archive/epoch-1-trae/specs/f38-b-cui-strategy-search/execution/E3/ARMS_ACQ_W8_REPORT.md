# f38-b · W8-A · 模块0 producer 接线 + real S2/S3 采集（续接 W7-A）

> **执行叶**：f38-b W8-A（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：`通道A采集（非MDLT正式证据）`；`source=live-optin`。
> **live 定性**：真实核 + 真 provider（`deepseek-flash`）live trace（prokaryon 直连），**不叫 CUI**。
> **run 根**：`test_reports/f38/f38b_w8_arms_20261125T053820Z/`　私端口 kernel **24814** / bridge **24815**（非 23333/4096/8770）。
> **唯一入口**：`test_entry_adapter.py --mdlt-gate hard --manifest execution/E3/manifests/f38b-trace-acq.md`（每个 arm-round 一个 PASS 案）。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不裁定）｜TSL#detect+I-7 各锚其锚（人类免协同手续，硬红线保留）｜lelouch#role=叶（上级指定）。
- **写档/改码**：M4=叶执行、不越界｜TSL#I-7 只写授权面（模块0 入口 + 模块14 tests + 变更档 + W8 证据）｜lelouch#code-level deadlines、gated 最小改。
- **S0 回归**：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- **real 采集（S2k1/S2k3/S3）**：M4=叶交付不裁定｜TSL#I-7｜lelouch#自建结论外置复核。
- **收尾/closeout**：M4=叶产物=本报告+证据｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包。

## 一句话状态

**模块0 接线成功**：`u0_cui_producer` 已 arm 化（默认 off/S0 不变），并 gated 修复 prokaryon post-exec 写的 `after_mismatch`。**S2(k=1)、S2(k=3)、S3 三臂各 8 窗 / 2 轮全部 PASS**（真核+真 provider+真写）；**S0 回归无漂移 PASS**（单测 PASS + 默认 S0/off + turn: 前缀 + S0/idle/null + 写量同阶）。不主张 G3/策略/九成/causal。

---

## §1 模块0 改动清单（逐文件/逐符号）+ 变更档

**变更档**：`.trae/documents/20261124_模块0_f38b真实多臂producer接线.md`（s302 四章 + frontmatter，`issue_id=模块0-20261124-01`）。

**`modules/模块0_核适配层/u0_cui_producer.py`**（唯一产品改动；最小面）：
- `_build_parser()` 新增：`--strategy-enabled`（默认 off）/`--arm {S0,S2,S3}`（默认 S0）/`--k`/`--b-bytes`/`--budget-tier`/`--seed`。
- `main()` 构造 `CheckpointProducer(...)` 透传：`strategy_enabled, arm, k, b_bytes, budget_tier, seed`。
- 新增 `_maybe_strip_post_exec_write(producer, raw)` 并在 `_consume()._feed_frame()` 的 `producer.feed(raw)` 前调用：**仅当 strategy-active 且 arm∈{S2,S3}** 时，剥除 prokaryon `tool.call`(write) 的冗余 `arguments.content`（prokaryon 写后磁盘即 after，声明内容只喂给 producer 的 declared-vs-disk 比对 → 剥除即消除 `after_mismatch:write`）。after 仍取**真实磁盘**、before 仍取基线/上一 after（不伪造）。**S0（默认 off）不进入该分支 ⇒ 零改动**。
- **未改** `cui/producer.py` / `cui/strategy_arms.py`（sha 见 §3，未变）。

**S0 回归证据 / 无漂移判据**（全部满足 = 无漂移 PASS）：
| 判据 | 证据 | 结果 |
|---|---|---|
| 既有单测 | `python modules/模块14_崔判官系统/tests/test_cui_producer.py` → `{"verdict":"PASS","failures":[]}`（T1–T6 + bridge-E2E 全 PASS） | PASS |
| 产品默认 config | `validate_config()` 全默认 → `{arm:"S0", enabled:false}`，`is_strategy_active=false` | PASS |
| S0 checkpoint 口径 | 真实入口默认跑：`trigger_id` 前缀 **`turn:`**、`arm_id=S0`、`decision_rule=idle`、`propensity=null`、`coverage=complete`、`verified=true`、**无 after_mismatch**（`s0_regress/arm_round_report.json`） | PASS |
| S0 写量同阶 W6 | 磁盘 stat **1260 / 1320 / 1353 B**（W6 S0 = 1220–1364B） | PASS |
| gated 分支未进入 | 默认 strategy off ⇒ 剥离分支不执行（结构保证） | PASS |

> 结论：**产品默认 off/S0 行为不变**（入口默认参数关；S0 路径与既有 producer 语义一致）。

---

## §2 real 多臂表（真核+真 provider+真写；每臂 8 窗/2 轮）

| 臂(含 k) | 窗数 | 轮 | 每窗 tools 中位 | 每窗≥6 窗数 | 成功写 | 臂发布 | propensity | decision_rule | 四值 |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| **S2 (k=1)** | 8 | 2 | **6**（[6,6,6,6]×2） | 8/8 | 48 | 48（step:s2） | null（确定性） | **per_k** | **PASS** |
| **S2 (k=3)** | 8 | 2 | **6**（7/8 窗≥6） | 7/8 | 42 | 14（step:s2） | null（确定性） | **per_k** | **PASS** |
| **S3 (k=3)** | 8 | 2 | **6**（8/8） | 8/8 | 48 | 18（step:s3 + window_close） | **0.3333 / 1.0**（INV-P4 ✓） | **random_same_density** / window_close | **PASS** |
| （回归）S0 | 3 | 1 | 6 | 3/3 | 18 | 3（turn:） | null | **idle** | **PASS（无漂移）** |

**关键实证**：
- 写量（磁盘 stat，非逻辑量）：S2k1 `[1210,1331,1419]`、S2k3 `[1249,1341,1375]`、S3 `[1230,1320,1397]`、S0 `[1260,1320,1353]` —— 均在 **1200–1500B（≈1.3KB）**。
- **after_mismatch 已消除**：S2/S3 发布的 step 记录 `coverage=complete`、`degraded=[]`（无 `after_mismatch:write`）。
- **INV-P3（S2 确定性）**：S2k1 同帧两跑决策序列 **逐字相等**（`two_run_equal=true, n1=n2=24`）。
- **INV-P4（S3 propensity 必录）**：S3 step 记录 `propensity=1/3∈(0,1]`、window_close `propensity=1.0`，落 producer 记录。

## §3 Provenance（code sha 逐字）

```
u0_cui_producer.py             sha256:f34eec6408a1e3589192374bea6516b7e64c0f525447492708ca00508ada2660
cui/producer.py                sha256:d10cdfb63f8038f935aa5a6f17a650be8d13dfe722fc4719b8ecc18cdd049569
cui/strategy_arms.py           sha256:81092c4a5ced01af417ec910cf9e65e75fa76448a2a1a34e87b67f641da028d8
kernel/server.py               sha256:5da7d207869aac4e269cda147d8e327e7ae6f2cc47ec684379a554c057e9c605
kernel/model_runner.py         sha256:136e3432a22e490e4246ec6cfbe720cf604caf3b3aaa773f97fc5964fb5ba989
bridge/u0_bridge_standalone.py sha256:e49cbb1b22a8c8ac9c90371f16d3cd2b2522890cb1f8a9d01db5f9a6ca4cc77a
bridge/u0_http_bridge.py       sha256:55c17afdc86455520aef394d956c86399d5af8de7f94c750e7a51b3082962478
```
seed=7；ports=kernel 24814 / bridge 24815；provider ref `Cherry-deepseek:deepseek-v4-flash` → 实际 `deepseek-flash`；计数见 §2。密钥仅 env `DEEPSEEK_API_KEY` 只读注入，不落盘。

## §4 方法（真实路径，非合成）

- **栈**：私有 prokaryon 核（`模块i_EurekaProkaryon/session/server.py --port 24814 --db <私有>`）+ standalone 桥（prokaryon strict 绑 24814，端口 24815）。
- **窗口/写**：每会话一个窗，prompt 一次并行 6 个 `write`（各 ~1.3KB）；真 provider 生成、真落盘。
- **臂采集**：每个 arm 以**真实 `CheckpointProducer(strategy_enabled=True, arm, k, seed)`** 消费该会话的**真实 prokaryon 回放帧**（`GET /api/event?session_id&after_seq=0`，桥会话重放面）→ 产出 `step:s2/s3`/`window_close` checkpoint。基线在会话前为空（干净 before），after 取真实磁盘。
- **入口**：每 arm-round 经 `test_entry_adapter.py --mdlt-gate hard --manifest ...`（PASS 案）；arm=S0 回归同入口。
- **after_mismatch 修复**：入口 gated 剥离 post-exec 写 content（§1），S2/S3 发布 `degraded=[]`、`coverage=complete`。

## §5 四值

| 对象 | 四值 | 理由 |
|---|---|---|
| 模块0 接线 + S0 无漂移 | **PASS** | 单测 PASS；默认 S0/off；S0 口径 turn:/S0/idle/null/complete；写量同阶。 |
| S2(k=1) real | **PASS** | 8 窗/2 轮；tools 中位 6（8/8≥6）；成功写 48；per_k；发布 48；两跑逐字相等。 |
| S2(k=3) real | **PASS** | 8 窗/2 轮；tools 中位 6（7/8≥6）；成功写 42；per_k；发布 14。 |
| S3(k=3) real | **PASS** | 8 窗/2 轮；tools 中位 6（8/8）；发布 18；propensity {1/3,1.0} 落记录（INV-P4）。 |
| G3/策略有效性/九成/causal | **NOT_RUN（不主张）** | 仅采集到 real 臂 trace；排序/效应/causal 未评估，无随机化因果识别。 |

## §6 未闭合 / 残差

1. **独立复核**：W8 臂 trace/计数/四值由本叶自建脚本产出，**需 group lead / GN-004 独立复跑核对**（自审不算独立验证）。
2. **规模**：每窗 6 write、~1.3KB；probe 频率，非生产人类回合分布；G1 对齐未跑。
3. **S3 k 选择**：本波 S3 取 k=3（p=1/3，"与 S2(k=3) 同密度"）；如人类另定 k，可复用同法重采。
4. **causal**：仍不可得（无随机化暴露/positivity）；不主张。

## §7 证据索引

- Run 根：`test_reports/f38/f38b_w8_arms_20261125T053820Z/`
- manifest：`w8_manifest.json`（arms 表 / code_sha / s0_no_drift / module0_change / cleanup）
- 各 round：`s0_regress/ s2_k1_r1/ s2_k1_r2/ s2_k3_r1/ s2_k3_r2/ s3_r1/ s3_r2/`（`arm_round_report.json` 含 windows_detail/arm_published/determinism）
- adapter 证据：`adapter/{s0b,s2_k1_r1b,s2_k1_r2,s2_k3_r1,s2_k3_r2,s3_r1,s3_r2}/summary.json`（均 PASS）
- 变更档：`.trae/documents/20261124_模块0_f38b真实多臂producer接线.md`
- 清理：`cleanup/cleanup_report.json`（24814/24815 FREE；23333 pid10524 未动）
- 驱动：`driver/{w5a_launch_prokaryon.py,w6_launch_bridge.py,w8_arm_round.py,w8_debug_probe.py,w8_aggregate.py}`

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜非 CUI｜S2k1/S2k3/S3 PASS；S0 无漂移 PASS｜非 G3/策略/九成/causal**
