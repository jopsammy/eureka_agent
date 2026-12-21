# f38-b · W7-A · Real 多臂采集（S2/S3）尝试报告

> **执行叶**：f38-b W7-A（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：`通道A采集（非MDLT正式证据，recipe未注册）`；`source=live-optin`。
> **live 定性**：真实核 + 真 provider live trace（prokaryon 直连），**不叫 CUI**。
> **run 根**：`test_reports/f38/f38b_w7_arms_20261124T163559Z/`　**私端口** kernel 24814 / bridge 24815（非 23333/4096/8770）。
> **结论**：**`BLOCKED(real_arm_not_wired)`** —— S2(k=1)、S2(k=3)、S3 全部**无法在真实路径被驱动**；**未用任何合成/伪造数据冒充 real**；产品默认保持 **S0 / off**（未改产品源码/契约/config）。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不裁定）｜TSL#detect + I-7 各锚其锚（人类免协同手续，硬红线保留）｜lelouch#role=叶（上级指定，读 leaf.md）。
- **建栈/preflight**：M4=叶执行｜TSL#I-7 只写 W7 写面｜lelouch#code-level deadlines。
- **勘察/探针（S0 会话 / u0_cui_producer / --arm / Producer+S2）**：M4=叶交付不裁定｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- **收尾/closeout**：M4=叶产物=本报告+证据｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包。

## 一句话状态

**S2/S3 均未达且不可驱动 = `BLOCKED(real_arm_not_wired)`**：(1) 产品 live 入口 `u0_cui_producer` 把 `CheckpointProducer` 硬编码为 **S0（enabled=false）**、无 `--arm`/env/config；(2) 即便用真实 `CheckpointProducer(arm=S2,k=1)` 消费真实桥回放帧（47 帧 / 15 tool call / 2 真实写 1210–1290B），仍 **0 发布**、`after_mismatch:write`（prokaryon post-exec 写与 producer before/after 重建不兼容）⇒ S2/S3 在当前接线不可落地。S0 real trace 已由 W6 提供（不在本波重复）。

---

## §1 臂表（S2/S3）

| 臂(含 k) | 窗数 | tools 中位 | 成功写(臂) | propensity 覆盖 | 四值 | 证据路径 |
|---|---:|---|---|---|---|---|
| S2 (k=1, per_k) | 0 | N/A | N/A | N/A | **BLOCKED(real_arm_not_wired)** | `w7_probe_summary.json`、`s2_probe/producer_snapshot.json` |
| S2 (k=3, per_k) | 0 | N/A | N/A | N/A | **BLOCKED(real_arm_not_wired)** | 同上（同因：k 只是 S2 参数，整体臂不可驱动） |
| S3 (k, random_same_density) | 0 | N/A | N/A | 0（无 s3_decision 记录） | **BLOCKED(real_arm_not_wired)** | 同上（producer S3 仅在可计数写步触发；本路径 0 触发） |
| （参考）S0 real | 13（W6） | 6 | 82 | null（非随机） | PASS（W6，非本波） | `test_reports/f38/f38b_w6_trace_20261124T161218Z/` |

> 臂表空白不是"未测"，而是**真实路径不可驱动**：S2/S3 的 per-step 决策发生在 CUI `CheckpointProducer` 内，而该 producer 在产品 live 路径未被 arm 化驱动、且对 prokaryon 事件不产生可计数写步。

## §2 根因（两处硬阻断，均有实证）

**阻断 1 —— 产品 live 入口硬编码 S0，无 arm 开关**
- `modules/模块0_核适配层/u0_cui_producer.py:426` 构造 `CheckpointProducer(args.workspace, args.data_dir, bridge_url=..., baseline_prefixes=..., max_attempts=..., retry_base_s=...)` —— **不传任何 arm 参数**。
- 实跑该入口（真实私桥 live）读回 `producer.arm = {arm:"S0", enabled:false, k:0, b_bytes:0, seed:0}`（`producer_s0/report.json`）。
- 其 argparse 无 `--arm`：`--arm S2 --k 1` → **rc=2 `unrecognized arguments: --arm S2 --k 1`**（`w7_probe_summary.arm_arg_attempt`）。
- `modules/模块14_崔判官系统/cui/producer.py` **不读 os.environ/config** 取 arm（仅 ctor 传参）。
- `start_dev` 不引用 `cui_producer`/`CheckpointProducer`/`strategy_enabled`（本私栈根本不跑 CUI producer）。

**阻断 2 —— 真实 Producer 对 prokaryon post-exec 写重建失败（after_mismatch）**
- 实跑真实 `CheckpointProducer(strategy_enabled=True, arm="S2", k=1, seed=7)` 消费同一真实会话桥回放（`frames=47`，会话 DB `tool.call=15/tool.result=15`，磁盘真实写 `w7a_1.txt=1210B`,`w7a_2.txt=1290B`）。
- 结果：`published=0`、`s2_per_k_published=0`、`checkpoints.jsonl` 0 行；snapshot `history=[{kind:skipped, reason:session.idle, degraded:["after_mismatch:write"], ...}]`，`sessions.<sid>.tool_events_since_cp=0`、`carried=["after_mismatch:write","uncheckpointed_window"]`。
- 含义：producer 的 before/after 重建（prokaryon `tool.call` 是**执行后**，需从基线/上一 after 重建 before 并与磁盘 after 核对）在此工作区/事件序下判 `after_mismatch`，故**无可计数写步** → S2 不触发；S3 同样 0 触发 → 无 `s3_decision`/propensity。

## §3 Provenance（sha 逐字）

```
cui/producer.py                    sha256:d10cdfb63f8038f935aa5a6f17a650be8d13dfe722fc4719b8ecc18cdd049569
cui/strategy_arms.py               sha256:81092c4a5ced01af417ec910cf9e65e75fa76448a2a1a34e87b67f641da028d8
u0_cui_producer.py                 sha256:41bea71e5edc7fd63de28487767276a2ab67d0ad99f682496e3ce6cdced1c978
kernel/server.py                   sha256:5da7d207869aac4e269cda147d8e327e7ae6f2cc47ec684379a554c057e9c605
kernel/model_runner.py             sha256:136e3432a22e490e4246ec6cfbe720cf604caf3b3aaa773f97fc5964fb5ba989
bridge/u0_bridge_standalone.py     sha256:e49cbb1b22a8c8ac9c90371f16d3cd2b2522890cb1f8a9d01db5f9a6ca4cc77a
bridge/u0_http_bridge.py           sha256:55c17afdc86455520aef394d956c86399d5af8de7f94c750e7a51b3082962478
bridge/u0_kernel_adapter.py        sha256:dcaac1c2b977747f1546925dda0a8a859117ec71fa9c36c661cfb105089974cf
```
seeds=7；ports=kernel 24814 / bridge 24815；时间见 `w7_probe_summary.ts` / `logs/*`；计数见 §1/§2。

## §4 复原文证据（产品默认保持 off / arm=S0，未改产品）

| 项 | 证据 | 值 |
|---|---|---|
| 产品默认 arm（未改） | `validate_config()`（全默认，`w7_manifest.product_default_unchanged`） | `{arm:"S0", enabled:false, k:0, b_bytes:0, seed:0}`，`is_strategy_active=false` |
| 产品 live 入口 arm 读回 | `producer_s0/report.json`（真实入口实跑） | `{arm:"S0", enabled:false, ...}` |
| 入口无 arm 开关 | `arm_arg_attempt` | `rc=2 unrecognized arguments: --arm S2 --k 1` |
| 产品源码/契约/config 改动 | `w7_manifest.write_face` | 全部 `false`（product_source/config/cui_default/public/eureka 均未改） |

> 说明：本波**从未打开任何 flag**（无 config 可打开）；因此"复原"在语义上=**保持产品默认 S0/off**，并由上述读回与"未改"清单证明前后一致。探针使用的 S2 arm 仅存在于**私进程内存**（临时 `CheckpointProducer` 实例，data-dir 在 W7 证据目录），未写入任何产品路径。

## §5 器械自检（真实路径确实可达，排除"连不上"）

- 私栈真实：kernel `24814` `/api/health {ok:true,ready:true}`、桥 `24815` `/healthz` 200 且 `kernelBaseUrl=24814`（`logs/kernel_prokaryon_report.json`、`logs/bridge_launch_report.json`）。
- 真实写入：会话 `ses_zgtfm4desdchr6zpcsmjqplc` 磁盘 `w7a_1.txt=1210B`、`w7a_2.txt=1290B`；DB `tool.call=15/tool.result=15`、`session.terminal=1`。
- 结论：BLOCKED **不是**"连不上/没写"，而是**arm 未接线 + producer 对 prokaryon 写步 after_mismatch**。

## §6 四值

| 对象 | 四值 | 理由 |
|---|---|---|
| S2(k=1)/(k=3) real 采集 | **BLOCKED** | 产品路径不消费 arm（入口 S0 硬编码、无 --arm/env/config）；class 驱动 0 发布（after_mismatch）。未进入被测 arm 路径。 |
| S3 real 采集 | **BLOCKED** | 同上；无 s3_decision/propensity（0 可计数写步）。 |
| S0 real | 见 W6（PASS，非本波） | W6 13 窗/6 轮，S0 idle-only。 |
| G3/策略/九成/causal | **NOT_RUN（不主张）** | 臂不可驱动，不能出任何排序/效应结论。 |

## §7 可落地替代方案（交 group lead / 人类裁决，均需产品代码改动、超出本叶写面）

1. **方案 A（推荐，最小接线）**：在 `模块0_核适配层/u0_cui_producer.py` 增加 `--strategy-enabled/--arm/--k/--b-bytes/--budget-tier/--seed` 并透传 `CheckpointProducer(...)`；**同时修复** `cui/producer.py` 对 prokaryon post-exec 写的 before/after 重建（`after_mismatch:write`）——例如以 opencode pending/running pre_exec 帧或写前基线快照为 before。代价：改 2 个产品文件（模块0 入口 + 模块14 producer），需授权 + 回归；随后可用本 W7 私栈同法采 S2(k=1,3)/S3。
2. **方案 B（利用 opencode pre_exec 帧）**：若事件源可提供 opencode `session.next.tool.called`（pending/running，pre_exec=True）再喂 producer，可走 producer 已支持的 `pre_exec=True` 直读盘 before；避免 after_mismatch。代价：需在桥侧/采集侧暴露 pre_exec 帧（模块0 改动或直接消费 kernel 的 opencode 事件），并验证时序。
3. **方案 C（降级，仅机制研究）**：保持 S0 real 为唯一 live 臂；S2/S3 仅在离线 bench 用真实 trace 回放（既有 bench 路径）——但那是 model-based/回放，**非 real 臂**，不得据此出 G3/排序结论。

## §8 证据索引

- Run 根：`test_reports/f38/f38b_w7_arms_20261124T163559Z/`
- 探针总表：`w7_probe_summary.json`（create/idle/u0_cui_producer_default/arm_arg_attempt/s2_feasibility_probe）
- 产品入口真实跑：`producer_s0/report.json`（`producer.arm = S0/off`）
- S2 可行性探针：`s2_probe/producer_snapshot.json`（published=0, degraded after_mismatch:write）
- manifest：`w7_manifest.json`（code_sha / product_default_unchanged / write_face 全 false / cleanup）
- 栈/provenance：`logs/kernel_prokaryon_report.json`、`logs/bridge_launch_report.json`、`logs/pids*.json`
- 清理：`cleanup/cleanup_report.json`（24814/24815 FREE；23333 pid10524 未动）
- 驱动：`driver/{w5a_launch_prokaryon.py,w6_launch_bridge.py,w7_probe.py,w7_inspect.py,w7_finalize.py}`

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜非 CUI｜BLOCKED(real_arm_not_wired)｜未伪造｜非 G3/策略/九成/causal**
