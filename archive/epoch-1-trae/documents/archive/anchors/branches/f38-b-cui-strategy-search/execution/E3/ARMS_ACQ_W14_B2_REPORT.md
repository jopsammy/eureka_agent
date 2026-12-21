# f38-b · W14-B2 · 规模续批（续接 W14-AB）

> 执行叶：f38-b W14-B2（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w14_arms_b2_20261125T094225Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（只读未改）。复用 W14-AB 的 X-first 拒绝写空窗驱动。

## 1. 一句话状态

本批跑 **6 子 case**（S0×3、S3×2、S2k1×1）：**5 PASS + 1 TIMEOUT（s3_c）**；空窗全成立（5/5 PASS case）；**窗号全连续 1..T**（PASS case）。**累计（W14-AB + B2）**：**S2 18 窗/42 灾点、S3 14 窗/9 灾点、S0 16 窗/0 灾点** → 仍差 **S2 −2窗/−18灾点、S3 −6窗/−51灾点、S0 −4窗**。**s0_b1 仅 3 窗（<4 turn 要求），如实标记**。

## 2. B2 子 case 明细

| 子case | 臂 | 窗 | bounds/exp | 连续 | tools中位 | 单写maxB | 灾点 | 空窗(0/3) | 四值/备注 |
|---|---|---:|---|---|---|---:|---:|---|---|
| s0_b1 | S0 | **3** | 8/3 | ✅ | 9 | 1416 | 0 | ✅ | PASS（**<4 turn，不满足≥4**） |
| s0_b2 | S0 | 4 | 5/4 | ✅ | 10 | 1416 | 0 | ✅ | PASS |
| s0_b3 | S0 | 4 | 7/4 | ✅ | 9 | 1416 | 0 | ✅ | PASS |
| s3_c | S3k3 | — | — | — | — | — | — | — | **TIMEOUT(290s)** 无数据 |
| s3_d | S3k3 | 5 | 6/5 | ✅ | 9 | 1392 | 2 | ✅ | PASS |
| s2k1_c | S2k1 | 4 | 7/4 | ✅ | 9 | 1368 | 12 | ✅ | PASS |

- 单写 max：S0 1416 / S2k1 1368 / S3 1392（**≤1500**）。
- 空窗：5/5 PASS case `write_ok_delta=0 / write_rejected_delta=3`（拒绝写 `public/schema/_w14reject_*` 被 prokaryon 治理拒 `path_not_allowed`）。
- 窗号连续：5/5 PASS case True（counter==expected，无跳号）。
- **s3_c TIMEOUT**：S3 k3 单 case 超 290s（case 墙）→ 无 summary/不可用，**不伪造**；记为 TIMEOUT。

## 3. 累计表（W14-AB + B2）

| 臂 | W14窗 | B2窗 | 累计窗 | W14灾点 | B2灾点 | 累计灾点 | 空窗累计 | 连续 | 目标≥20/≥60 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| S2(k1+k3) | 14 | 4 | **18** | 30 | 12 | **42** | 4 | ✅ | 差 −2窗/−18灾点 |
| S3(k3) | 9 | 5 | **14** | 7 | 2 | **9** | 3 | ✅ | 差 −6窗/−51灾点 |
| S0 | 5 | 11 | **16** | 0 | 0 | 0 | 4 | ✅ | 差 −4窗 |

## 4. 每臂每 d coverage（W14+B2 合并，连续可算，跨窗 d_w）

| 臂 | d=1 | d=2 | d=5 | d=10 |
|---|---|---|---|---|
| S2 | 0.8571 | 0.8571 | 0.9048 | 0.9048 |
| S3 | 0.5556 | 0.6667 | 0.6667 | 0.6667 |
| S0 | — | — | — | — |

> 样本：S2 n=42、S3 n=9。仅方向性，不作策略/九成结论。

## 5. Provenance + 闸门 + raw_replay + 预计批次

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；5 PASS case exit0；s3_c TIMEOUT（305? 实测 290.5s 触发 case 墙，四值=TIMEOUT，不写空/不 PASS）。
- **raw_replay（落盘）**：每 case `raw_replay/<case>.jsonl`（在各自 case 目录）：s0_b1 / s0_b2 / s0_b3 / s3_d / s2k1_c 各一份（s3_c 无）。聚合 `aggregate.json`（含 W14+B2 合并与 coverage）。
- **窗号跳号：0 例**（PASS case 全连续）。
- 清理：kernel 树(2424,22684,26708,4540)、bridge 树(31820,32740,32168,32772) 精确 kill；24814/24815 FREE；23333 pid10524 未动；默认 off/S0。
- **预计还差几批**：S2 差 −2窗/−18灾点 → ~1–2 case（k1）；S3 差 −6窗/**−51灾点** → 灾点是硬约束（S3 k3 每窗仅 ~1–2 step），需 ~10+ case；S0 差 −4窗 → ~1 case。综合 **≥3 批**（含 S3 灾点累积）。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 复用空窗驱动+采集：M4=叶交付不裁定｜TSL#I-7 只写 W14-B2 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- 规模批/连续性/超时：M4=叶｜TSL#I-7｜lelouch#TIMEOUT 如实、不自审。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
