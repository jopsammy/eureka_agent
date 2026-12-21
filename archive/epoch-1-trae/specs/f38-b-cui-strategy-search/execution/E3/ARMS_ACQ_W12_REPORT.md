# f38-b · W12-B · 规模累积（本批 ≤6 子 case，续接 W12-A）

> **执行叶**：f38-b W12-B（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：通道A采集（非MDLT正式证据）；`source=live-optin`。
> **run 根**：`test_reports/f38/f38b_w12_arms_20261125T081441Z/`　私端口 kernel 24814 / bridge 24815；真 provider deepseek-flash。
> **前提**：W12-A 严格每 turn 一窗（producer sha `12c264b8…`），W12-A 异构 RED `{1,2}`/GREEN `{1,3}` 已验证。
> **结论（诚实）**：**本批跑 2 个子 case（≤6 上限内，因下述可靠性问题提前停，不无界连跑）**；**未达 每臂 ≥20 窗 / ≥60 灾点**（S2k1 累积 ~3 窗/18 灾点，其余臂本批 0）。**未伪造**。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 多窗采集（S2k1 子 case×2）：M4=叶交付不裁定｜TSL#I-7 只写 W12-B 面｜lelouch#code-level deadlines、单 case≤5min、超时即停。
- 结果评估+报告：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

## §1 本批子 case（2 个）

| 子 case | 臂 | turns | 结果 | 窗(§4) | 灾点 | 说明 |
|---|---|---|---:|---|---:|---|
| s2k1_a（首跑，短等待） | S2 k=1 | 5 | PASS(rc0) | **1**（{1}） | 6 | 短等待致 turn 合并，仅 1 窗 ⇒ **无效采集**（器械/等待问题，非产品红） |
| s2k1_a（复跑，W12-A 式等待） | S2 k=1 | 5 | PASS(rc0) | **3**（{1,3,5}） | 18 | 有窗；但**read-only turn2 模型仍写了 6**（writes 6→12）、窗号跳号 {1,3,5}（缺 2,4）⇒ 异构/边界捕获不规则 |

> 每 case ~232–260s（≤5min）。**累积**（本批）：S2k1 = **3 窗 / 18 灾点**；S0/S2k3/S3 = **0**（本批未跑）。

## §2 关键发现（诚实，未达根因）

1. **生产端 W12 修复本身有效**（W12-A 已证 RED `{1,2}` / GREEN `{1,3}`，含读-only 窗 A=0）——本波 `s2k1_a` 也确出现多窗 `{1,3,5}`。
2. **模型不守"只读轮"**：turn2 prompt 要求 6 read、不写，但 `writes_so_far` 6→12（仍写 6）⇒ 异构"读-only turn"在 deepseek-flash 上不可靠（会写）。
3. **窗号跳号 {1,3,5}（缺2,4）**：疑 **W12 仍存"同一 turn 内 idle 与游离 tool 活动交错 ⇒ 多次推进"边界**（`turn_had_activity` 在两次 idle 间被游离活动重新置 True 时会二推进）——属**采集端/生产端待查边缘**（非本叶可擅改；W12-A 的 96 帧受控回放未触发，真实多回合触发）。
4. **吞吐**：每 case 5 turn ~232–260s（≈46–52s/turn，含边界等待）⇒ ≥20 窗/臂需 ~4–5 子 case/臂 ×4 臂 ≈ 16–20 子 case（仅 ≤6/批 ⇒ **需 3–4 批**）。

## §3 距目标差距

| 臂 | 本批窗 | 目标≥20 | 差 | 本批灾点 | 目标≥60 | 差 |
|---|---:|---:|---:|---:|---:|---:|
| S2(k=1) | 3 | 20 | −17 | 18 | 60 | −42 |
| S0 | 0 | 20 | −20 | 0 | 60 | −60 |
| S2(k=3) | 0 | 20 | −20 | 0 | 60 | −60 |
| S3(k=3) | 0 | 20 | −20 | 0 | 60 | −60 |

## §4 四值（本批）

| 对象 | 四值 | 理由 |
|---|---|---|
| s2k1_a 首跑 | **UNDECIDABLE（无效采集）** | 短等待致单窗，未进入多窗路径（器械/等待） |
| s2k1_a 复跑 | **PASS（采集）/ 但异构 intent 未达** | 3 窗/18 灾点真数据；read-only turn 被写、窗号不规则（如实） |
| 规模目标（≥20/≥60） | **未达（未闭合）** | 差见表 §3；需续批 + 先修"读-only/窗号规则" |

## §5 Provenance + 闸门 + 自检

- producer sha `12c264b85f8f8fe3f75c2531b3122be44d691e8c46ae9f1c2c8c70de3c500a8e`（W12-A）；kernel/bridge 同前。
- 闸门（披露）：`test_entry_adapter.py --mdlt-gate hard --manifest .../f38b-trace-acq.md`（非 off）；两子 case adapter 均 **PASS(exit0)**。`mdlt_runner --recipe` 未注册且不能转发 `--` 开头 script-arg/`--overrun`，用 adapter hard 等价（披露）。
- 器械自检：真实回放；s2k1_a 复跑 step 18 条（{1,3,5}）；观测发生。
- 清理：kernel 树(33124,33316,32676,32540)、bridge 树(27720,26680,33328,13368) 精确 kill；**24814/24815 FREE**；23333 pid10524 未动；产品默认 off/S0 未改。

## §6 建议（交 group lead 裁决下批）

1. **先修"读-only turn 模型仍写"**：改为每 turn 都 6 写（不要求读-only），或换更强约束；或**接受无读-only**（异构 d 仍可由多窗提供，但缺 A=0 读-only 窗证据）。
2. **查 W12 窗号跳号边缘**（同一 turn 游离活动致二推进）：建议加"每 turn 边界去重"（按 idle durable_seq 或 turn token），作为 W12-A 的补丁（需授权改 producer.py）。
3. **续批**：在修好 1/2 后，按 每臂 4–5 子 case/批 × 3–4 批 累积到 ≥20/≥60；本批已证多窗可达（3 窗/5 turn）。

## §7 证据索引

- Run 根：`test_reports/f38/f38b_w12_arms_20261125T081441Z/`
- 子 case：`s2k1_a/step_trace.jsonl`（18 条，{1,3,5}）+ `arm_step_summary.json`（turn_info 显示 turn2 写 6）
- adapter：`adapter/s2k1_a`(首跑)、`adapter/s2k1_a2`(复跑) summary PASS
- 清理：kernel/bridge 树精确 kill；24814/24815 FREE；23333 未动

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜本批 2 子 case；S2k1 累积 3 窗/18 灾点；未达 ≥20/≥60（如实，未伪造）｜非 G3/策略/九成/causal**
