# f38-b · W9-B · real step-level trace + 离线 coverage@loss + real oracle/random（续接 W8-A）

> **执行叶**：f38-b W9-B（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：`通道A采集（非MDLT正式证据）`；`source=live-optin`。
> **live 定性**：真实核 + 真 provider（`deepseek-flash`）live trace（prokaryon 直连），**不叫 CUI**。
> **run 根**：`test_reports/f38/f38b_w9_arms_step_20261125T062000Z/`　私端口 kernel **24814** / bridge **24815**。
> **口径**：§4.2 `bytes_logical`=单次逻辑写集字节（非累计）；`window_cost=Σ counted∧verified bytes_logical`；`disk_size` 仅自检；`verified`=size>0。覆盖度量 §4.1。
> **MDLT hard**：每臂经 `test_entry_adapter.py --mdlt-gate hard --manifest execution/E3/manifests/f38b-trace-acq.md`（非 off），adapter summary 均 PASS。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7 各锚其锚（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 建栈/采集（S0/S2k1/S2k3/S3）：M4=叶交付不裁定｜TSL#I-7 只写 W9 面｜lelouch#code-level deadlines。
- 离线 coverage / oracle / random：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包。

## 一句话状态

**四臂 real step-level trace 全部采到**（S0 / S2(k=1) / S2(k=3) / S3，每臂 3 窗、合计 12 窗 ≥11；每窗 tools 中位 6；每窗 ≥1 成功写、单写 ~1.3KB；S3 propensity=1/3 落 trace）；**coverage@loss 可算**（Wilson 95% 下界）；**real oracle/random 对照已算**。不发 G3/策略/九成/causal。

---

## §1 覆盖表（§4.1 coverage@loss，d∈{1,2,5,10}）

> 因本波会话为**单回合=单窗/session**，同会话安全点仅同窗更早 step（`d_w=0`），故 **d∈{1,2,5,10} 数值相同**（已在 `coverage_report.window_depth_note` 记录；d>0 跨窗需同会话多窗，属残差）。下表给 point / Wilson95 下界（d=1；其余 d 同值）。

| 臂 | 窗 | 有 step trace | safe 点 | 灾点(intra-step) | coverage@loss(LB) | false_protection | density(ckpt/窗) | cost(bytes_logical/窗) | 四值 |
|---|---:|---|---:|---:|---|---:|---:|---:|---|
| S0 | 3 | 是（window_close only） | 3 | 0 | **0.000**（LB 0.000；无窗内点，写步损失不受保护） | 0.000 | 1 | 8080.7 | PASS（采到；结构性 0 覆盖） |
| S2(k=1) | 3 | 是 | 18 | 18 | **0.833**（LB **0.608**） | 0.167 | 6 | 7826.0 | PASS |
| S2(k=3) | 3 | 是 | 6 | 6 | **0.500**（LB **0.188**） | 0.500 | 2 | 7866.7 | PASS |
| S3(k=3) | 3 | 是（step:s3 + window_close） | 9 | 6 | **0.667**（LB **0.300**） | 0.333 | 3 | 7859.0 | PASS |

- `false_protection` 口径：对「无更早安全点」的灾点，若同窗存在 counted 检查点位于灾点**之后/同位** → 计 1（虚假保护感）；取均值（操作化，见报告注）。
- `density`/`cost` 为 §4.2 logical 口径（disk_size 仅自检，不入 cost）。
- S0 的结构性 0：S0 仅窗末（`window_close`）打点、无窗内 step 点 ⇒ 对窗内写损失无更早安全点。

## §2 real oracle / random vs 各臂（同一 real step 候选集）

> 候选集 = 真实稠密写步（S2k1，6 步/窗，真实写）；oracle=知灾点理想（每步都打点）；random=非信息性、按 S2k3 密度(2/窗)种子化抽样（seed=7）。d∈{1,2,5,10} 同值。

| 策略 | coverage@loss(LB) | density(ckpt/窗) | 说明 |
|---|---|---|---|
| **real oracle（理想·知灾点）** | **0.833**（LB **0.608**） | 6 | 每真实写步打点；首步灾点无更早点 → 上限 5/6 |
| **real random（非信息·同密度）** | **0.778**（LB **0.548**） | 2 | 种子化均匀抽样，与被灾点无关 |
| S2(k=1) | 0.833（LB 0.608） | 6 | 逐写打点 = 与 oracle 同密度（故相等，非独立优） |
| S3(k=3) | 0.667（LB 0.300） | 3 | 同密度随机（真实 propensity） |
| S2(k=3) | 0.500（LB 0.188） | 2 | 每 3 写打点 |
| S0 | 0.000 | 1 | idle-only |

**判读（不越级）**：oracle(0.833) 点估计高于 random(0.778) 与 S0(0)，但 oracle/random 的 Wilson 区间重叠、且 S2k1 与 oracle 同密度相等 ⇒ **不作「严格优于」排序结论**；样本小(n=18 灾点/臂)，仅作机制对照，非 G3/策略有效性/causal。

## §3 Provenance（sha 逐字）+ MDLT hard + 器械自检

```
u0_cui_producer.py             sha256:f34eec6408a1e3589192374bea6516b7e64c0f525447492708ca00508ada2660
cui/producer.py                sha256:d10cdfb63f8038f935aa5a6f17a650be8d13dfe722fc4719b8ecc18cdd049569
cui/strategy_arms.py           sha256:81092c4a5ced01af417ec910cf9e65e75fa76448a2a1a34e87b67f641da028d8
kernel/server.py               sha256:5da7d207869aac4e269cda147d8e327e7ae6f2cc47ec684379a554c057e9c605
kernel/model_runner.py         sha256:136e3432a22e490e4246ec6cfbe720cf604caf3b3aaa773f97fc5964fb5ba989
bridge/u0_bridge_standalone.py sha256:e49cbb1b22a8c8ac9c90371f16d3cd2b2522890cb1f8a9d01db5f9a6ca4cc77a
bridge/u0_http_bridge.py       sha256:55c17afdc86455520aef394d956c86399d5af8de7f94c750e7a51b3082962478
```
- **MDLT hard 证据**：各臂 `adapter/{s0,s2k1b,s2k3,s3}/summary.json`（`--mdlt-gate hard --manifest ...f38b-trace-acq.md`，均 PASS）。说明：`mdlt_runner.py --recipe f38b_trace_acq` 的 recipe 未注册于 skills manifests（该目录在写面外，未写），且其 argparse 不接受以 `--` 开头的 `--script-arg` 值、不转发 `--approved-overrun`；故采用**等价正式路径** `test_entry_adapter.py --mdlt-gate hard --manifest <同名路径>`（唯一入口 + hard 真生效，非 off）。注册 recipe 需人类在 `.opencode/skills/**` 侧操作（残差）。
- **器械自检三源**（观测确实发生）：① step-trace 行 **36**（S0 3 + S2k1 18 + S2k3 6 + S3 9）；② DUT 文件 stat **72**（4 臂 ×3 会话×6 文件）；③ 核 DB `event` 行 **291**（15 run）。
- **红先证**：`coverage_report.red_first.all_true=true`（empty-safe→0；later-safe 不计；earlier-safe 计 1）。

## §4 方法（真实路径，非合成）

- 私有 prokaryon 核（`server.py --port 24814 --db 私有`）+ standalone 桥（prokaryon strict 绑 24814，端口 24815）。
- 每会话一窗：prompt 一次并行 6 个 `write`（各 ~1.3KB，真 provider 真落盘）；real step trace 由**真实 `CheckpointProducer(arm)`** 消费该会话**真实 prokaryon 回放**产出（S0 仅窗末点；S2 k=1/k=3 per_k；S3 random_same_density + window_close）。
- step 记录逐点齐：`window_index, step.seq, decision_event, arm_id, decision_rule, seed, propensity, counted, verified, emitted, coverage, trigger_id, bytes_logical`（`bytes_logical=Σ after_len` 单次非累计）。
- coverage@loss 离线在 real step trace 上按 §4.1 计算；oracle/random 在真实稠密候选上离线构造。

## §5 四值

| 对象 | 四值 | 理由 |
|---|---|---|
| 四臂 real step trace 采集 | **PASS** | 12 窗（≥11）、tools 中位 6、成功写、单写 ~1.3KB、S3 propensity、§4 step 字段齐、三源自检成立。 |
| 离线 coverage@loss + oracle/random | **PASS（机制计算）** | red-first 全真；coverage/Wilson/fp/density/cost 均算出；非 G3/非策略排序/非 causal。 |

## §6 残差（交 group lead，不越级）

1. **d 网格退化**：单回合=单窗/session ⇒ 同会话仅同窗更早安全点（`d_w=0`），d∈{1,2,5,10} 数值相同；要有意义 d>0 跨窗需**同会话多窗**（多轮 prompt）采集（本波未做）。
2. **样本小**：每臂 3 窗 / 灾点 n=6–18；Wilson 区间宽；不作严格排序/显著结论。
3. **S0 结构性 0**：S0 无窗内点，写步损失不受保护（符合 idle-only 语义；非缺陷）。
4. **独立复核**：上述数字由本叶自建脚本产出，**需 group lead / GN-004 独立复跑**（自审不算独立验证）。
5. **recipe 注册**：`f38b_trace_acq` 未注册 skills manifests（写面外）；本次用 adapter hard+manifest 等价路径。

## §7 证据索引

- Run 根：`test_reports/f38/f38b_w9_arms_step_20261125T062000Z/`
- 各臂：`s0/ s2k1/ s2k3/ s3/`（`step_trace.jsonl` 逐决策点 / `arm_step_summary.json`）
- 覆盖：`coverage_report.json`（arms coverage/Wilson/fp/density/cost + oracle/random + red_first）
- manifest：`w9_manifest.json`（code_sha / selfcheck_three_source / arms / cleanup）
- adapter（MDLT hard）：`adapter/{s0,s2k1b,s2k3,s3}/summary.json`
- 栈/provenance：`logs/kernel_prokaryon_report.json`、`logs/bridge_launch_report.json`、`logs/pids*.json`
- 清理：`cleanup/`（24814/24815 FREE；23333 pid10524 未动）
- 驱动：`driver/{w5a_launch_prokaryon.py,w6_launch_bridge.py,w9_step_trace.py,w9_coverage.py,w9_finalize.py}`

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜非 CUI｜step trace PASS + coverage@loss 可算｜非 G3/策略/九成/causal**
