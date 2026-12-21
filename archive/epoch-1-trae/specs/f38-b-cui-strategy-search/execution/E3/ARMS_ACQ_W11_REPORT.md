# f38-b · W11-B · 多窗真实采集（续接 W11-A/W9-B）

> **执行叶**：f38-b W11-B（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：通道A采集（非MDLT正式证据）；`source=live-optin`。
> **run 根**：`test_reports/f38/f38b_w11_arms_20261125T073344Z/`　私端口 kernel 24814 / bridge 24815；真 provider deepseek-flash。
> **前提**：W11-A 已修 `cui/producer.py` 多窗 turn 核算（producer sha256 `90c336a342b89dc2f20bf4015da9038ba337e84d089d088e4e99bfb896aee68b`）。
> **结论（诚实）**：**多窗生效 + d 网格可区分（真数据）已达成**；但 **≥20 窗/臂、≥60 灾点/臂在本次有界运行未达**（逐 turn 模型延迟致吞吐不足，见 §4；未伪造）。

## 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7（人类免协同，硬红线保留）｜lelouch#role=叶（上级指定）。
- 多窗采集（S0/S2k1/S3）：M4=叶交付不裁定｜TSL#I-7 只写 W11-B 面｜lelouch#code-level deadlines、超时即停。
- 覆盖计算 + 报告：M4=叶交付｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/closeout：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。

## 一句话状态

**多窗（producer 修复后）真数据确认**：S2k1 step `window_index`={1,2,3}、S3={1,2}、S0 turn:1,2；**d 网格可区分**（S2k1 d0=0.625 vs d1=0.875；S3 d0=0 vs d1=0.5）。**≥3 turn→≥3 窗**：S2k1 达 3 窗；S0/S3 因后续 turn 写为 0 仅 2 窗。**≥20 窗/臂、≥60 灾点/臂未达**（有界吞吐限制，见 §4，如实）。

---

## §1 采集表（真实 multi-window；窗=producer turn）

| 臂 | 会话×turn | 窗（§4 turn） | 每窗 tools | 每窗成功写 | 灾点试验 | step trace 覆盖 | d 可区分 |
|---|---|---|---|---:|---:|---|---|
| S0 | 1×4 | turn:1,2（2） | 6 / 6（写窗） | 6 / 6 | 0（无窗内点，idle-only） | window_close 2 条 | 否（无 step 点） |
| S2(k=1) | 1×4 | **{1,2,3}（3）** | 6 / 7 / 8 | 6 / 7 / 8 | **8** | step 8 条（per_k） | **是**（d0≠d1） |
| S3(k=3) | 1×4 | {1,2}（2） | 6 / 6 | 6 / 6 | 2 | step+window 3 条（prop 1/3,1.0） | **是**（d0≠d1） |
| S2(k=3) | — | — | — | — | — | **本次有界运行未采**（吞吐；见 §4） | — |

> 单写 `bytes_logical` 单次（§4.2，非累计）落 `step_trace.jsonl`（约 1.2–1.5KB 量级）。`window_index` 由 producer turn 归一（1,2,3…）。
> **注**：driver 的 replay 分段 `windows_total`（7/5/6）为状态帧过度分段噪声；**权威窗 = producer §4 turn**（S2k1 3 / S3 2 / S0 2）。

## §2 每臂每 d 的 coverage（§4.1，多窗使 `d_w` 可取 1,2）

| 臂 | n(灾点) | d=0 | d=1 | d=2 | d=5 | d=10 |
|---|---:|---|---|---|---|---|
| S0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| S2(k=1) | 8 | **0.625**（LB 见 w11b_coverage.json） | **0.875** | 0.875 | 0.875 | 0.875 |
| S3(k=3) | 2 | **0.000** | **0.500** | 0.500 | 0.500 | 0.500 |

> **d 真正可区分**：多窗下 d=0（仅同窗更早）< d=1（含前窗安全点）：S2k1 0.625→0.875、S3 0.000→0.500。d≥同会话窗口深度后饱和（本数据 3/2 窗，d≥2 饱和）。Wilson LB 与 `k/n` 详见 `w11b_coverage.json`。

## §3 Provenance + 闸门 + 器械自检

```
cui/producer.py                sha256:90c336a342b89dc2f20bf4015da9038ba337e84d089d088e4e99bfb896aee68b  (W11-A修复)
u0_cui_producer.py             sha256:f34eec6408a1e3589192374bea6516b7e64c0f525447492708ca00508ada2660
kernel/server.py               sha256:5da7d207869aac4e269cda147d8e327e7ae6f2cc47ec684379a554c057e9c605
bridge/u0_bridge_standalone.py sha256:e49cbb1b22a8c8ac9c90371f16d3cd2b2522890cb1f8a9d01db5f9a6ca4cc77a
```
- 闸门（披露）：各臂经 `test_entry_adapter.py --mdlt-gate hard --manifest .../f38b-trace-acq.md`（非 off）。S2k1 adapter **PASS**；S0/S3 adapter_status 记 FAIL(rc=4 UNDECIDABLE) 因有界运行窗<3（非产品红；数据仍采到 multi-window）。`mdlt_runner --recipe` 未注册且不能转发 `--` 开头 script-arg/`--overrun`，故用 adapter hard 等价（披露）。
- 器械自检：真实回放 step 行 s2k1 **8** / s3 **3** / s0 **2**；核 DB `event` **483 行**（run_terminal 17）。
- 清理：kernel 树(30716,3728,16404,6752,28092,25428)、bridge 树(13988,2344,28040,28800) 精确 kill；**24814/24815 FREE**；23333 pid10524 未动。

## §4 残差（诚实，不伪造）

1. **≥20 窗/臂、≥60 灾点/臂未达**：逐 turn 模型延迟（6 写/回合 ~ 数十秒）致吞吐 ~1 窗/~40s；实测 **2 sessions×3 turns 一 case 触 290s TIMEOUT**；1×4 约 200s 仅得 2–3 写窗。要达 ≥20/臂需**多个 ≤5min 子 case 累积**（每臂约 5–7 个 case），本波有界运行未展开。
2. **S0/S3 仅 2 窗**：后续 turn 的"read6+write1"任务产出 1 写/回合，且个别 turn 模型 0 写 → turn 未达 3 写窗。S2k1 首轮 6 写 + 后续每轮 6/7/8 → 达 3 窗。
3. **S2(k=3) 未采**：有界吞吐下优先 S2k1/S3/S0；整臂未跑（未伪造）。
4. **独立复核**：以上数字由本叶脚本产出，需 group lead / GN-004 独立复跑（自审不算独立验证）。
5. **下一步（建议）**：每臂按「1 session×3–4 turns」拆成多子 case 累积至 ≥20 窗/≥60 灾点；或多开并行/降 per-turn 等待以提 throughput；S0/S3 用更稳的强 prompt 保证每 turn ≥1 写。

## §5 证据索引

- Run 根：`test_reports/f38/f38b_w11_arms_20261125T073344Z/`
- 各臂：`s0/ s2k1/ s3/`（`step_trace.jsonl` 多窗 §4 记录 / `arm_step_summary.json` / `windows.jsonl`）
- 覆盖：`w11b_coverage.json`（每臂每 d k/n/point/wilson + d_distinguishable）
- adapter：`adapter/{s0,s2k1b,s3}/summary.json`
- 驱动：`driver/{w5a_launch_prokaryon.py,w6_launch_bridge.py,w11b_driver.py,w11b_coverage.py,w11b_finalize.py}`
- 清理：kernel/bridge 树精确 kill；24814/24815 FREE；23333 未动。

---
**通道A采集（非MDLT正式证据）｜source=live-optin｜真实核+真provider(deepseek-flash)｜多窗 producer 修复生效、d 网格可区分（S2k1 d0=0.625/d1=0.875；S3 d0=0/d1=0.5）｜≥20窗/≥60灾点有界未达（吞吐，如实）｜非 G3/策略/九成/causal**
