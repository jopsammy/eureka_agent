# f38-b · W30-B · validity 先算后采（续接 W29-A/C）

> 执行叶：f38-b W30-B（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w30_arms_20261126T041148Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。

## 1. 一句话状态

**先算 n≈50（≤200，成本不高）**，故补采 **1 批 / 2 子 case（S3）**（+10 窗 / +12 灾点，n 42→54）；**但复算显示盲补稀释 Δ（.0715→.0556）、CI 下界仍 0、n_req 反升 50→66 ⇒ 停止续批**（继续同法不收敛）。结论：**validity 仍 UNDECIDABLE；需定向增加 discordant 对或改判据（呈 group lead 裁决）**。详见 `VALIDITY_PRECISION_W30.md`。

## 2. 补采表（本批）

| 子case | 臂 | 窗 | 灾点 | 连续 | step字段 | 四值 | 耗时 |
|---|---|---:|---:|---|---|---|---|
| s3_u | S3@k3 | 5 | 7 | ✅ | 齐 | PASS | 265s |
| s3_v | S3@k3 | 5 | 5 | ✅ | 齐 | PASS | 233s |

合计 **+10 窗 / +12 灾点**；空窗 2/2 成立；窗号连续 2/2；单写 ≤1500；tools 中位 ≥6（驱动同 W14）。
window_keys：`test_reports/f38/f38b_w30_arms_20261126T041148Z/window_keys.jsonl`（17 行 step 记录；供 holdout-limited 对账）。

## 3. n / 精度（要点）

| 阶段 | n | a(+1) | b(−1) | Δ | σ_d | paired CI | n_req |
|---|---:|---:|---:|---:|---:|---|---:|
| 原始（W29） | 42 | 3 | 0 | .071429 | .257539 | [0.0, .1667] | **50** |
| +W30 | 54 | 3 | 0 | .055556 | .229061 | [0.0, .1296] | **66** |

- 公式：`n_req=(1.96σ_d/Δ)²`（Δ−1.96σ_d/√n>0）。
- **盲补只增 c0（concordant），Δ 稀释 → n_req 上升；CI 下界仍 0**。

## 4. Provenance + 闸门 + raw_replay + 剩余

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；2 子 case 均 PASS(exit0)。
- **raw_replay**：`s3_u/raw_replay/s3_u.jsonl`、`s3_v/raw_replay/s3_v.jsonl`；`window_keys.jsonl`；`aggregate.json`；`precision.json`/`precision2.json`。
- 空窗：2/2 write_ok=0/write_rejected=3。窗号跳号 0 例。
- 清理：kernel 树(25440,1152,23716,25140)、bridge 树(25484,25048,24820,25388,24708) 精确 kill；24814/24815 FREE；（23333 现为 none，非本叶操作）；默认 off/S0。
- **剩余**：validity strict 未达成（CI 下界 0，Δ 稀释）。若要 strict 需**定向 discordant**（+a 而非 +c0）；盲补已证无效（n_req 50→66）。或按 §VALIDITY_PRECISION_W30 §3 走 group lead 裁决路径。**未跑第 2–3 批**（证据驱动 stop）。

## 5. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 精度分析（先算）：M4=叶交付不裁定｜TSL#I-7 只写 W30 面｜lelouch#code-level、只读源/自建目录。
- 先算后采+复算：M4=叶｜TSL#I-7｜lelouch#证据驱动 stop、不自审。
- 收尾/报告：M4=叶产物=两份报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
