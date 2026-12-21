# f38-b · W28-A · 补 S2k3 holdout 窗（续接 W25-A）

> 执行叶：f38-b W28-A（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w28_arms_20261125T175756Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（只读未改）。S2@k3 = `producer --k 3`（W25 已验证原生支持）。

## 1. 一句话状态

**6 子 case（S2@k3）全 PASS**；**W28 新增 +28 窗 / +36 灾点**；**S2k3 pooled（W25 21/22 + W28 28/36）= 49 窗 / 58 灾点 ⇒ ≥15 窗 ✓、≥30 灾点 ✓**。窗号全连续、step 字段齐、空窗成立、单写 ≤1500。

## 2. 补采集表

| 子case | 臂 | 窗 | 灾点 | 连续 | step字段 | step 窗 | 四值 | 耗时 |
|---|---|---:|---:|---|---|---|---|---|
| s2k3_f | S2@k3 | 4 | 6 | ✅ | 齐 | [2,4] | PASS | 215s |
| s2k3_g | S2@k3 | 5 | 2 | ✅ | 齐 | [2] | PASS | 236s |
| s2k3_h | S2@k3 | 5 | 6 | ✅ | 齐 | [2,4] | PASS | 216s |
| s2k3_i | S2@k3 | 5 | 8 | ✅ | 齐 | [2,3,5] | PASS | 239s |
| s2k3_j | S2@k3 | 5 | 8 | ✅ | 齐 | [2,3,4,5] | PASS | 258s |
| s2k3_k | S2@k3 | 4 | 6 | ✅ | 齐 | [2,3,4] | PASS | 240s |

**汇总：+28 窗 / +36 灾点**（6/6 连续；step 字段 `window_index/step.seq/decision_event/arm_id/propensity/counted/verified/bytes_logical` 全齐）。

## 3. window_key 清单（供 holdout-limited 对账）

- 路径：`test_reports/f38/f38b_w28_arms_20261125T175756Z/window_keys.jsonl`
- 每行：`{case, session_id, window_index, step_seq, decision_event, arm_id, window_key="<session>|<window>"}`。
- 本批 distinct_window_key = **15**（各 case 的 step 窗；sample: `ses_6qqhz46…|2`, `…|4`, `ses_ejl3zde…|2`, `ses_ikvf7dwz…|2/3/5`, …）。

## 4. S2k3 覆盖结论

| 指标 | 基线(W25) | +W28 | pooled | 目标 | 达成 |
|---|---:|---:|---:|---|---|
| 窗 | 21 | 28 | **49** | ≥15 | ✅ |
| 灾点 | 22 | 36 | **58** | ≥30 | ✅ |

## 5. Provenance + 闸门 + raw_replay + 剩余

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；6 子 case 均 **PASS(exit0)**。
- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- **raw_replay**：每 case `raw_replay/<case>.jsonl`（6 份）；`window_keys.jsonl`；聚合 `aggregate.json`。
- 空窗：6/6 write_ok=0 / write_rejected=3（拒写 `public/schema/_w28reject_*`）。窗号跳号 0 例。
- 清理：kernel 树(41424,31768,43784,43992)、bridge 树(13428,39176,33232,38752) 精确 kill；24814/24815 FREE；23333 pid10524 未动；默认 off/S0。
- **剩余**：S2k3 ≥15窗/≥30灾点已达成；**holdout38 精确逐窗覆盖需 W24 侧用 `window_keys.jsonl` 对账**（本叶无 holdout38 清单，不冒充全覆盖）。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 多 case 采集（S2k3）：M4=叶交付不裁定｜TSL#I-7 只写 W28 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- 连续性/字段/空窗：M4=叶｜TSL#I-7｜lelouch#如实、不自审。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
