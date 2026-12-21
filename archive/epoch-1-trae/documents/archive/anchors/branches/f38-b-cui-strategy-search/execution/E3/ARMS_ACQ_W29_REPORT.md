# f38-b · W29-A/C · S3 holdout 补采 + holdout validity real trace（续接 W28-A）

> 执行叶：f38-b W29-A/C（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w29_arms_20261125T182622Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（只读未改）。S3 = `producer --k 3`（原生支持）。

## 1. 一句话状态

**6 子 case（S3）全 PASS**；**W29 新增 +26 窗 / +28 灾点**；**S3 holdout 灾点 14→42（≥30 ✓）**。**holdout validity real trace：26 窗 / 32 step 记录，step 字段齐 ⇒ oracle/random 可离线计算（oracle_random_computable=true）**。窗号连续、空窗成立、单写≤1500。

## 2. 补采集表

| 子case | 臂 | 窗 | 灾点 | 连续 | step字段 | step窗 | 四值 | 耗时 |
|---|---|---:|---:|---|---|---|---|---|
| s3_o | S3@k3 | 4 | 4 | ✅ | 齐 | [2] | PASS | 255s |
| s3_p | S3@k3 | 5 | 1 | ✅ | 齐 | [2] | PASS | 206s |
| s3_q | S3@k3 | 4 | 4 | ✅ | 齐 | [2] | PASS | 243s |
| s3_r | S3@k3 | 3 | 3 | ✅ | 齐 | [2] | PASS | 228s |
| s3_s | S3@k3 | 5 | 7 | ✅ | 齐 | [2,4,5] | PASS | 253s |
| s3_t | S3@k3 | 5 | 9 | ✅ | 齐 | [2,4] | PASS | 191s |

**汇总：+26 窗 / +28 灾点**（6/6 连续；`window_index/step.seq/decision_event/arm_id/propensity/counted/verified/bytes_logical` 全齐）。

## 3. 覆盖结论

| 指标 | 基线 | +W29 | 合计 | 目标 | 达成 |
|---|---:|---:|---:|---|---|
| S3 holdout 灾点 | 14 | 28 | **42** | ≥30 | ✅ |
| holdout validity real trace 窗 | 0/缺 | 26 | **26**（32 step 记录） | 可离线算 oracle/random | ✅ |

## 4. window_keys 清单（供 holdout-limited 对账）

- 路径：`test_reports/f38/f38b_w29_arms_20261125T182622Z/window_keys.jsonl`
- 每行：`{case, session_id, window_index, step_seq, decision_event, arm_id, window_key="<session>|<window>"}`。
- 本批 distinct_window_key = **9**（sample: `ses_4jhdmcj4…|2`, `ses_jnba3v5h…|2/4`, `ses_kj5srfvh…|2/4`, …）。

## 5. Provenance + 闸门 + raw_replay + 剩余

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；6 子 case 均 **PASS(exit0)**。
- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- **raw_replay**：每 case `raw_replay/<case>.jsonl`（6 份）；`window_keys.jsonl`；聚合 `aggregate.json`。
- 空窗：6/6 write_ok=0 / write_rejected=3（拒写 `public/schema/_w29reject_*`）。窗号跳号 0 例。
- 清理：kernel 树(40944,14296,38036,34784)、bridge 树(38072,35316,34568,39704) 精确 kill；24814/24815 FREE；23333 pid10524 未动；默认 off/S0。
- **剩余**：A（S3 holdout ≥30）已达成（42）；C（validity real trace）已可算；**holdout38 精确逐窗覆盖需 W24 侧用 window_keys.jsonl 对账**（本叶无 holdout38 清单，不冒充全覆盖）。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 多 case 采集（S3）：M4=叶交付不裁定｜TSL#I-7 只写 W29 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- 连续性/字段/空窗：M4=叶｜TSL#I-7｜lelouch#如实、不自审。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
