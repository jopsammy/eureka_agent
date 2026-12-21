# f38-b · W10-B · 多窗会话 + 扩样 real 采集（续接 W9-B）

> **执行叶**：f38-b W10-B（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：`通道A采集（非MDLT正式证据）`；`source=live-optin`。
> **live 定性**：真实核 + 真 provider（`deepseek-flash`）live trace（prokaryon 直连），**不叫 CUI**。
> **run 根**：`test_reports/f38/f38b_w10_arms_20261125T070306Z/`　私端口 kernel **24814** / bridge **24815**。
> **结论**：**`BLOCKED(real_multi_window_not_producible)`** —— 多窗（同一会话 ≥3 写窗）**未能在 step trace 上落地**：prokaryon producer 对同会话多 turn 仍只产出**单一 window**（step 记录 `window_index` 恒=1），故 `d_w` 仍退化（d>0 跨窗不可用）；连带 **每臂 ≥60 配对灾点 / holdout ≥15 窗未达**。**未伪造**。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7 各锚其锚（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 建栈/多窗试验（P1/P2/P3）：M4=叶交付不裁定｜TSL#I-7 只写 W10 面｜lelouch#code-level deadlines、失败 2 次换方案。
- 划分冻结 + 报告：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包。

## 一句话状态

**多窗 ≥3 未达**（producer 单窗化）；**每臂灾点试验数远 <60**（S2k1 probe n=8）；**holdout ≥15 窗未达**（可用 real 单窗窗数不足）。⇒ `BLOCKED(real_multi_window_not_producible)`。W9-B 单窗 real step trace（d=0）仍有效。FIXTURE_V6 划分规则已冻结（body SHA256 见 §3），但**在补齐 holdout≥15 窗前不得进入 C 拟合**。

---

## §1 多窗采集试验（3 次探测，诚实登记）

| 试验 | 方案 | 结果（实测） | 判读 |
|---|---|---|---|
| **P1** | 同会话多轮发**同一**「写6文件」prompt（3 turn） | turns_sent=3；仅 turn1 写（tools [6,0,0,0,0]；write_ok [6,0,0,0,0]） | 模型对**重复同任务**后续 turn **不再调用工具**（deepseek-flash 视为已完成） |
| **P2** | busy-status 门控逐轮 | turns_sent=1（`/api/session/status` 未观察到本会话 busy → 门控未触发） | 该 idle 信号在本路径不可靠 |
| **P3** | 多轮发**不同**任务（turn≥2 = read 6 旧文件 + write 1 新文件=7 工具） | turns 确有新写：replay 分段见 tools 13/20、write_ok 7/8；**但 producer 的 step 记录 `window_index` 恒=1（8 条）** | **额外写发生了，但 producer 未把多 turn 拆成多窗**（仍单窗） |

**根因**：prokaryon 侧对同会话多 turn 未向 producer 暴露「每 turn 独立 idle/window 边界」（producer 收尾为单窗 `turn:...`），故 `window_index` 全部=1、`d_w≡0`。这不是模型完全不可写（P3 证明后续 turn 可写），而是**窗口边界未被 materialize 成多窗**。

## §2 采集规格达成（如实）

| 指标 | 目标 | 实测 | 四值 |
|---|---|---|---|
| 单会话 ≥3 写窗 | ≥3 | **1**（producer 单窗；P3 多写但同窗） | **未达（BLOCKED）** |
| 每臂配对灾点试验 | ≥60 | S2k1 probe **8**（单窗）；无法在单窗 step trace 上累积到 60 | **未达** |
| holdout 窗数 | ≥15 | 可用 real 单窗窗数（W9 12 + W10 探测若干）；按 60:40 规则 holdout <15 | **未达** |
| step trace 字段齐 | 必产 | 探测 8 条 step 记录字段齐（含 bytes_logical 单次、arm_id/per_k/counted/verified/coverage） | PASS（字段口径） |
| S3 propensity | 必录 | 未在本波出 S3 多窗（precedent W8/W9 已录 1/3）；本波未新增 | 未在本波评估 |
| 产品默认 off/S0 | 不变 | 未改产品；默认 S0/off（W8 已证） | PASS |

## §3 FIXTURE_V6 预注册（划分规则冻结）+ 冻结 body SHA256

- 文件：`execution/E3/FIXTURE_V6_PREREG.md`。
- **确定性划分规则（冻结）**：对窗口键 `W=(arm_id, session_id, window_index)`，`h=sha256("FIXTURE-V6|"+arm_id+"|"+session_id+"|"+str(window_index))`，`桶=h%100`；`桶<60 → calib`，否则 `holdout`（60:40，确定性，**无事后挑选**）；holdout 目标 ≥15 窗，不足则按同规则继续采集直至 ≥15，**不得改规则/重挑**。
- **冻结 body SHA256（markers 间 strip 后 UTF-8）= `sha256:caa9fcbe44b7b47c750cb49211349648f6d4beb68b876124091cc7e0a5dd98cb`**（`<!-- FIXTURE-V6-BEGIN/END -->` 之间 578 字节正文，已 REVERIFY STABLE）。
- **calib/holdout 样本量现状**：因多窗受阻 + 样本量不足，**holdout ≥15 窗当前未达**；按规则可对已采单窗窗数做确定性划分，但**在补齐前不进入 C 拟合**（预注册 §四已登记）。

## §4 Provenance（sha 逐字）+ 闸门 + 器械自检

```
u0_cui_producer.py  sha256:f34eec6408a1e3589192374bea6516b7e64c0f525447492708ca00508ada2660
cui/producer.py     sha256:d10cdfb63f8038f935aa5a6f17a650be8d13dfe722fc4719b8ecc18cdd049569
cui/strategy_arms.py sha256:81092c4a5ced01af417ec910cf9e65e75fa76448a2a1a34e87b67f641da028d8
kernel/server.py    sha256:5da7d207869aac4e269cda147d8e327e7ae6f2cc47ec684379a554c057e9c605
bridge/u0_bridge_standalone.py sha256:e49cbb1b22a8c8ac9c90371f16d3cd2b2522890cb1f8a9d01db5f9a6ca4cc77a
```
- **闸门（披露）**：本波各探测经 `test_entry_adapter.py --mdlt-gate hard --manifest .../f38b-trace-acq.md`（**非 off**）。`mdlt_runner.py --recipe f38b_trace_acq` 未注册 skills manifests（写面外）且其 argparse 不能转发以 `--` 开头 `--script-arg` 值与 `--approved-overrun`；故用 adapter hard+manifest 等价路径（W8/W9 同口径，已披露）。
- **器械自检三源**：① step-trace 行（probe）**8**；② replay 分段工具/写（P3：turns tools 13/20、write_ok 7/8）；③ 核 DB `event` **160 行**（run_terminal 9）。观测确实发生（非 UNDECIDABLE-器械）。

## §5 可落地替代（交 group lead / 人类裁决；均超本叶写面或需换法）

1. **方案 A（推荐）**：让 prokaryon 对同会话每 turn 暴露独立 idle/window 边界（`模块i_EurekaProkaryon`/桥侧按 turn 发 `session.status idle` 或 `session.idle`），使 producer finalize 多窗 → `window_index` 1..T、`d_w` 可 1,2,…（改模块 i/桥，**超本叶写面**，需授权 + 时序验证）。
2. **方案 B（换 agent/模型）**：用会**在后续 turn 重执行工具**的 agent/模型（P3 显示「不同任务」可触发后续写；同任务不触发）；或每 turn 用不同子任务维持 ≥6 工具。
3. **方案 C（不修 d，接受单窗）**：每会话=1 窗（W9 口径），逐窗独立会话累积 ≥60 灾点/≥15 holdout；但 **d 仍退化（d_w=0）**，只解样本量不解 d。
4. **方案 D（降级/离线）**：在真实 trace 上做 model-based 多窗合成用于机制筛选——**非 real 臂**，不得据出 G3/排序。

## §6 证据索引

- Run 根：`test_reports/f38/f38b_w10_arms_20261125T070306Z/`
- 探测：`probe/`（`step_trace.jsonl` 8 条 window_index=1 / `arm_step_summary.json` / `windows.jsonl`）；adapter：`adapter/probe,probe2,probe3,probe4/`
- 预注册：`execution/E3/FIXTURE_V6_PREREG.md`（冻结 body SHA256=caa9fcbe…98cb）
- 驱动：`driver/{w5a_launch_prokaryon.py,w6_launch_bridge.py,w10_step_driver.py,w10_fixture_sha.py,w10_gather.py}`
- 清理：kernel 树(2576,5248,4976,13712)、桥树(26228,7816,29556,25256) 精确 kill；**24814/24815 FREE**；23333 pid10524 未动。
- 栈/provenance：`logs/kernel_prokaryon_report.json`、`logs/bridge_launch_report.json`

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜非 CUI｜BLOCKED(real_multi_window_not_producible)｜未伪造｜非 G3/策略/九成/causal**
