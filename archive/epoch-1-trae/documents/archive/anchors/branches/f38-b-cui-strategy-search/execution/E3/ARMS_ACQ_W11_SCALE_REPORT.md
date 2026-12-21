# f38-b · W11-B2 · 多窗采集累积到规模（续接 W11-B）

> **执行叶**：f38-b W11-B2（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：通道A采集（非MDLT正式证据）；`source=live-optin`。
> **run 根**：`test_reports/f38/f38b_w11_arms_scale_20261125T075155Z/`　私端口 kernel 24814 / bridge 24815；真 provider deepseek-flash。
> **前提**：W11-A 已修 producer 多窗（sha `90c336a3…`）。
> **结论（诚实）**：**多窗 producer 生效确认**（本波 S2k3 6-turn 出 `window_index {1,2}` per_k；W11-B 已出 S2k1 {1,2,3}、S3 {1,2}、S0 turn:1,2），**d 可区分**；但 **≥20 窗/臂、≥60 灾点/臂 本次有界运行未达** —— 实测吞吐 **≈29s/窗**，单子 case（≤290s）仅容 **~6–7 turn**；≥20 窗/臂需 **≥3–4 个 ≤5min 子 case/臂**（4 臂合计约 1 小时），超出本有界会话可完成量。**未伪造**。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 吞吐探测/多窗采集：M4=叶交付不裁定｜TSL#I-7 只写 W11-scale 面｜lelouch#code-level deadlines、超时即停。
- 累积评估 + 报告：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

## 一句话状态

**规模未达（如实）**：≥20 窗/臂、≥60 灾点/臂 **未达成**；根因=**吞吐**（≈29s/窗；10 turn 单 case 触 290s TIMEOUT；6 turn 单 case 262s）。**多窗与 d 可区分已由 W11-B 真数据证明**（S2k1 d0=0.625→d1=0.875；S3 d0=0→d1=0.5）；本波补 S2k3 多窗（wi {1,2}, per_k, 4 灾点）。**未伪造**。

## §1 采集表（本波 + 已累积；窗=producer §4 turn）

| 臂 | 子 case（本波/已累积） | 窗(§4) | 每窗 tools | 每窗成功写 | 灾点试验 | d 可区分 | 来源 |
|---|---|---:|---|---|---:|---|---|
| S2(k=1) | W11-B 1×4 + 本波 10-turn TIMEOUT | **3** | 6/7/8 | 6/7/8 | 8 | **是**（d0 0.625→d1 0.875） | W11-B `s2k1/step_trace.jsonl` |
| S3(k=3) | W11-B 1×4 | 2 | 6/6 | 6/6 | 2 | **是**（d0 0→d1 0.5） | W11-B `s3/step_trace.jsonl` |
| S0 | W11-B 1×4 | turn:1,2（2） | 6/6 | 6/6 | 0(idle-only) | 否（无 step 点） | W11-B `s0/step_trace.jsonl` |
| S2(k=3) | 本波 1×6 | **{1,2}**（2） | 6/6 | 6/6 | 4（per_k） | 采样小（本次 note） | 本波 `s2k1_b/step_trace.jsonl` |

> **本波证据（scale 目录）**：`s2k1_b/step_trace.jsonl`（S2k3 6-turn，4 条 per_k，wi{1,2}）；`s2k1_a/...`（10-turn TIMEOUT，无 trace）；`adapter/s2k3_a` PASS、`adapter/s2k1_a` TIMEOUT。
> **W11-B 真数据（多窗 + d 区分）**：`test_reports/f38/f38b_w11_arms_20261125T073344Z/`（不在本波写面，只读引用）。

## §2 每臂每 d 的 coverage（真多窗，供 C/D；来自 W11-B）

| 臂 | n(灾点) | d=0 | d=1 | d=2 | d=5 | d=10 |
|---|---:|---|---|---|---|---|
| S2(k=1) | 8 | **0.625** | **0.875** | 0.875 | 0.875 | 0.875 |
| S3(k=3) | 2 | **0.000** | **0.500** | 0.500 | 0.500 | 0.500 |
| S0 | 0 | 0 | 0 | 0 | 0 | 0 |
> d=0（仅同窗更早）< d=1（含前窗安全点）⇒ **d 之前退化已解**；d≥同会话窗深（3/2）后饱和。Wilson LB 见 W11-B `w11b_coverage.json`。本波 S2k3 灾点 4 采样过小，未单独列 d（不伪造精度）。

## §3 Provenance + 闸门 + 器械自检

- producer 多窗修复 sha：`cui/producer.py` = `sha256:90c336a342b89dc2f20bf4015da9038ba337e84d089d088e4e99bfb896aee68b`（W11-A）。kernel `5da7d207…`、bridge `e49cbb1b…`、u0_cui_producer `f34eec64…`（同前）。
- 闸门（披露）：经 `test_entry_adapter.py --mdlt-gate hard --manifest .../f38b-trace-acq.md`（非 off）。本波 `adapter/s2k3_a` **PASS**；`adapter/s2k1_a` TIMEOUT(290s)（10-turn 超时，非产品红）。`mdlt_runner --recipe` 未注册且不能转发 `--` 开头 script-arg/`--overrun`，用 adapter hard 等价（披露）。
- 器械自检：真实回放；本波 S2k3 step 4 条（wi{1,2}）；W11-B step s2k1 8 / s3 3 / s0 2。观测发生。
- 清理：kernel 树(11684,21648,27912,2408)、bridge 树(26560,14140,27216,30052) 精确 kill；**24814/24815 FREE**；23333 pid10524 未动。产品默认 off/S0 未改。

## §4 残差（根因 + 已累积量）

- **吞吐实测**：10-turn 单 case = 290s TIMEOUT；6-turn 单 case = 262s（S2k3 得 2 写窗/4 灾点）。⇒ 每窗 ≈29s（6 个并行 write 的模型延迟 + 边界等待），单 case ≤5min 只容 ~6–7 turn。
- **达 ≥20 窗/臂所需**：S2k1 每 turn 1 窗 → 需 ~20 turn/臂 ≈ **3–4 个 ≤5min 子 case/臂**；4 臂合计 **~12–16 子 case ≈ 40–55 分钟**（串行），远超本有界会话单次可完成。
- **S3/S0 每 turn 1 写**：窗深更低；同样需多子 case。
- **已累积（真）**：S2k1 3 窗/8 灾点、S3 2 窗/2 灾点、S0 2 窗、S2k3 2 窗/4 灾点。**未达 ≥20/≥60**（如实，不伪造）。

## §5 建议（交 group lead）

1. **续跑本 same 驱动**（`w11c_driver.py`，强 6-write/turn）按 **每臂 3–4 个 ≤5min 子 case** 串行累积，合流 `step_trace.jsonl` 后重算覆盖（脚本可复用 W11-B `w11b_coverage.py`，支持跨窗 `d_w`）。预计每臂约 15–20 分钟。
2. 或**降 per-turn 开销**：bridge/核侧无改动前提下，减小边界等待与 settle（当前 8s+）；或提高模型并发（受限 provider）。
3. 或**并行多子 case**（多开 offset 实例，受 §4.15 资源预算），压缩总时长。
4. S2k3/S3 灾点需真实写更多窗才能到 ≥60；建议 prompt 每 turn 恒定 6 write（本波已用）并确保后续 turn 也执行。

## §6 证据索引

- 本波：`test_reports/f38/f38b_w11_arms_scale_20261125T075155Z/`（`s2k1_b/step_trace.jsonl`、`s2k1_a/`（TIMEOUT）、`adapter/{s2k1_a,s2k3_a}`、`logs/`、`driver/{w11c_driver.py,...}`）
- 多窗+d 区分真数据（只读引用）：`test_reports/f38/f38b_w11_arms_20261125T073344Z/`（`w11b_coverage.json`、各臂 step_trace）
- 清理：`/logs` 与上面 PID 精确 kill；24814/24815 FREE；23333 未动。

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜多窗 producer 生效、d 可区分（W11-B 真数据 S2k1 d0=0.625/d1=0.875；S3 d0=0/d1=0.5）｜≥20窗/≥60灾点因吞吐未达（如实残差，未伪造）｜非 G3/策略/九成/causal**
