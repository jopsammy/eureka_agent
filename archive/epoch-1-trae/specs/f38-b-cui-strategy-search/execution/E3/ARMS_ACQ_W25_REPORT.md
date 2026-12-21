# f38-b · W25-A · 补采集（S3 + 新建 S2@k3；续接 W24）

> 执行叶：f38-b W25-A（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w25_arms_20261125T165851Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（只读未改）。复用 W14 X-first 拒绝写空窗驱动。

## 1. 一句话状态

**8 子 case（S2@k3 ×5、S3 ×3）全 PASS**；step-level 字段齐（8/8 无缺失）、窗号全连续、空窗成立、单写 ≤1500、S3 propensity 有值。**S2@k3 新增 +21 窗（≥15 ✓）/+22 灾点（<30，差 −8）**；**S3 新增 +15 窗（补齐缺的 10 ✓）/+11 灾点（S3 pooled 33+11=44 ≥30 ✓）**。**持 out38 精确逐窗覆盖无法在本叶核验**（W24 的 holdout38 清单不在本叶上下文）——按题述缺口填补，如实。

## 2. 补采集表

| 子case | 臂 | 窗 | 灾点 | 连续 | step级字段 | 单写maxB | 四值 | 耗时 |
|---|---|---:|---:|---|---|---:|---|---|
| s2k3_1 | S2@k3 | 4 | 4 | ✅ | 齐 | 1379 | PASS | 235s |
| s2k3_2 | S2@k3 | 4 | 2 | ✅ | 齐 | 1379 | PASS | 197s |
| s2k3_3 | S2@k3 | 5 | 8 | ✅ | 齐 | 1380 | PASS | 244s |
| s2k3_4 | S2@k3 | 4 | 2 | ✅ | 齐 | 1416 | PASS | 235s |
| s2k3_5 | S2@k3 | 4 | 6 | ✅ | 齐 | 1390 | PASS | 224s |
| s3_n1 | S3@k3 | 5 | 6 | ✅ | 齐 | 1380 | PASS | 220s |
| s3_n2 | S3@k3 | 5 | 2 | ✅ | 齐 | 1390 | PASS | 201s |
| s3_n3 | S3@k3 | 5 | 3 | ✅ | 齐 | 1392 | PASS | 264s |

**汇总：S2@k3 +21 窗/+22 灾点；S3 +15 窗/+11 灾点；总 +36 窗/+33 灾点**（8/8 连续；step 字段 `window_index/step.seq/decision_event/arm_id/propensity/counted/verified/bytes_logical` 全齐；S3 propensity ∈ {0.3333, 1.0}）。

## 3. producer 能力（S2@k3）

**原生支持（非 BLOCKED）**，证据：
- `cui/producer.py:387` `k: int = 0`（构造参数）；`:414` `self._k = self._arm_config.k`；`:673` `decide_s2(..., k=self._k, ...)`；`:689` `decide_s3(..., k=self._k)`。
- `strategy_arms.py:127` S2 校验 `k>=1 or b_bytes>=1`（k=3 合法）；`:173 def decide_s2(..., k: int, ...)`。
- 现场：本批 5 个 `--arm S2 --k 3` 均产出 `per_k` step，`decision_rule=per_k`，验证 k=3 生效。

## 4. 缺口 / 剩余量

- **S2@k3 灾点 22 <30（差 −8）**：k=3 每 checkpoint=3 写 → step 稀疏，5 case 未达 30。建议再 **2–3 个 S2@k3 case**（每 case ~2–8 灾点）补到 ≥30。
- **S0 / S2@k1**：本批未跑（题述"若 holdout 覆盖缺则补齐"；本叶无 holdout38 精确清单，未擅自判缺）。
- **holdout38 逐窗覆盖**：本叶只按"S3 缺 10/17 窗、S2@k3 新建 ≥15 窗/≥30 灾点"填补；**逐窗是否全 38 覆盖需 W24 侧对账**（本叶无该清单，不冒充全覆盖）。

## 5. Provenance + 闸门 + raw_replay

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；8 子 case 均 **PASS(exit0)**。
- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- **raw_replay**：每 case `raw_replay/<case>.jsonl`（8 份）；聚合 `aggregate.json`。
- 空窗：8/8 `write_ok=0 / write_rejected=3`（拒写 `public/schema/_w25reject_*`）。窗号跳号 0 例。
- 清理：kernel 树(37864,22484,36368,33824)、bridge 树(35588,34848,33676,29544) 精确 kill；24814/24815 FREE；23333 pid10524 未动；默认 off/S0。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- k 能力探测 + 多 case 采集：M4=叶交付不裁定｜TSL#I-7 只写 W25 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- 连续性/字段/空窗：M4=叶｜TSL#I-7｜lelouch#如实、不自审。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
