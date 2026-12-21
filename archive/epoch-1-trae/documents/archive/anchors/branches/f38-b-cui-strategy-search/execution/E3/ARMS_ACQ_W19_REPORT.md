# f38-b · W19-C · 补 1 个 S3 小 case（收口 S3 灾点 ≥30；续接 W18-D2）

> 执行叶：f38-b W19-C（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w19_arms_20261125T161809Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（只读未改）。复用 W14 X-first 拒绝写空窗驱动。

## 1. 一句话状态

**1 子 case（S3）PASS**；**S3 灾点 29→33（≥30 ✓）**；**pooled 85→89 窗**（S0 21/S2 26/S3 42）。窗号连续、空窗成立、单写 ≤1500、tools 中位 ≥6。

## 2. 扩样表（W19）

| 子case | 臂 | 窗 | 连续 | 空窗(write_ok/rej/win) | tools中位 | 单写maxB | 灾点 | 四值 | 耗时 |
|---|---|---:|---|---|---|---:|---:|---|---|
| s3_k | S3k3 | 4 | ✅ | 0/3/1 (i6_a0) | 10 | 1380 | 4 | PASS | 247s |

## 3. pooled 累计（W18-D2 后 + W19）

| 臂 | W18-D2后窗 | +W19 | **pooled窗** | W18-D2后灾点 | +W19 | **pooled灾点** | 3-bin(≥20) |
|---|---:|---:|---:|---:|---:|---:|---|
| S0 | 21 | 0 | **21** | 0 | 0 | 0 | ✅ |
| S2 | 26 | 0 | **26** | 84 | 0 | **84** | ✅ |
| S3 | 38 | 4 | **42** | 29 | 4 | **33** | ✅ |

**总窗 = 89**（≥ ~80 ✓）；**S3 灾点 33 ≥30 ✓**；3 类每类 ≥20（21/26/42）⇒ 3-bin Cochran 窗维满足。

## 4. Provenance + 闸门 + raw_replay + 清理

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；s3_k **PASS(exit0)**。
- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- **raw_replay**：`s3_k/raw_replay/s3_k.jsonl`。
- 空窗：`write_ok=0 / write_rejected=3 / window_index=1 / i6_a0=true`（拒绝写 `public/schema/_w19reject_s3k`，prokaryon `path_not_allowed`）。
- 窗号跳号 0 例（连续 True）。
- 清理：kernel 树(31828,35464,33872,22340)、bridge 树(5720,34068,8908,34184) 精确 kill；24814/24815 FREE；23333 pid10524 未动；默认 off/S0。

## 5. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 单 case 采集：M4=叶交付不裁定｜TSL#I-7 只写 W19 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- 连续性/空窗：M4=叶｜TSL#I-7｜lelouch#如实、不自审。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
