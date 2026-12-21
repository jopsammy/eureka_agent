# f38-b · W33-B · S2 臂 holdout 扩样（续接 W32）

> 执行叶：f38-b W33-B（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w33_arms_20261126T054239Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。S2 dense = `--arm S2 --k 1`。

## 1. 一句话状态

**8 子 case（S2 dense）全 PASS**，新增 **31 real 窗 / 115 灾点**（连续 8/8、step 字段齐、空窗 8/8、单写≤1500）。**但 holdout/calib 归属不可按 SPLIT_V8 忠实判定**：SPLIT_V8 **冻结为 79 窗**（`protocol_split_meta.json`：calib41/holdout38；**S2 holdout=11 / calib=13**），题述 `sha256(window_key)[-1]<128` 规则**不复现**该冻结（38/79≈随机），且 SPLIT_V8 明确"不重划"。⇒ **S2 holdout 仍 = 11（冻结口径）；新增 31 窗为未纳入 SPLIT_V8 池的 real 数据，须 group lead 裁决（SPLIT_V9 定义 / 记账方式）；不能声称 11→82**。

## 2. 采集表（本波）

| 子case | 窗 | 灾点 | 连续 | step字段 | 空窗 | 四值 | 耗时 |
|---|---:|---:|---|---|---|---|---|
| s2d1 | 4 | 6 | ✅ | 齐 | ✅ | PASS | 257s |
| s2d2 | 3 | 18 | ✅ | 齐 | ✅ | PASS | 242s |
| s2d3 | 5 | 24 | ✅ | 齐 | ✅ | PASS | 275s |
| s2d4 | 4 | 18 | ✅ | 齐 | ✅ | PASS | 226s |
| s2d5 | 4 | 18 | ✅ | 齐 | ✅ | PASS | 240s |
| s2d6 | 4 | 18 | ✅ | 齐 | ✅ | PASS | 258s |
| s2d7 | 2 | 1 | ✅ | 齐 | ✅ | PASS | 231s |
| s2d8 | 5 | 12 | ✅ | 齐 | ✅ | PASS | 207s |

合计 **31 窗 / 115 灾点**；窗号连续 8/8；step 字段 `window_index/step.seq/decision_event/arm_id/propensity/counted/verified/bytes_logical` 全齐。

## 3. holdout/calib 归属（关键，按 SPLIT_V8）

- **冻结 SPLIT_V8**：`f38b_w22_split_20261125T164049Z/report/protocol_split_meta.json` → `current_protocol_windows=79, calib=41, holdout=38, per_arm{S0:21,S2:24,S3:34}`，`split_v8_sha256=eeab72d5…`。⇒ **S2 holdout=11 / calib=13（已冻结）**。
- **题述哈希规则核验失败**：`sha256(window_key)[-1]<128 → calibration` 对冻结 79 窗仅命中 **38/79**（≈随机；`>=128` 变体 41/79；首字节/取模变体同样失败）。⇒ 该规则**不是**生成冻结 split 的规则，**用它给新窗分 holdout/calib 不忠实**。
- **新窗（31）均为新 session，不在冻结 split 文件中** ⇒ **无权威归属**。按"SPLIT_V8 冻结、不重划"，本叶**不臆分**：新增 31 窗记为 `unknown_split`。
- **结论**：**S2 holdout 仍 = 11（冻结口径）**；距 82 的"扩样"**不能靠追加窗在冻结 79 窗协议内完成**（冻结集不可扩）。要达 ≥82 必须**定义 SPLIT_V9**（含扩展规则 + 重算 `split_v8_sha`/新 sha），属**契约级/裁决级**变更，需 group lead 决策——**非本叶可裁**。

## 4. window_keys + 归属清单

- 路径：`test_reports/f38/f38b_w33_arms_20261126T054239Z/window_keys.jsonl`
- 每行：`{case, window_key="S2|<sid>|<wi>", split_frozen(null=不在冻结集), hash_pred_unverified, session_id, window_index, step_records}`。
- 共 31 行（window 粒度，1..T）。`split_frozen` 全 null（新 session）；`hash_pred_unverified` 仅供将来规则确认后参考，**当前不采信**。

## 5. Provenance + 闸门 + raw_replay + 剩余

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；8 子 case 均 PASS(exit0)。
- producer sha `6b61d411…`（只读未改）；真核+真 provider+真写。
- **raw_replay**：每 case `raw_replay/<case>.jsonl`（8 份）；`window_keys.jsonl`；`aggregate.json`。
- 空窗 8/8 write_ok=0/rejected=3；窗号跳号 0 例。
- 清理：kernel 树(4604,15208,26608,25184)、bridge 树(16684,22200,5156,3032) 精确 kill；24814/24815 FREE；23333 现 none（非本叶操作）；默认 off/S0。
- **剩余 / 阻塞**：S2 holdout 冻结=11，目标 82 **在 SPLIT_V8 下不可达**；需 SPLIT_V9（裁决）。新增 31 real 窗已备好（可纳入 V9）。预计：定义 V9 扩展规则后，按每波 ~31 窗（8 case）~3 波可至 ~104 窗池（S2 ~40 holdout，视 V9 分法）。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 采集（S2 dense）：M4=叶交付不裁定｜TSL#I-7 只写 W33 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- SPLIT_V8 归属核验：M4=叶｜TSL#I-7｜lelouch#只读核验、规则不复现即标不可判定（不臆分）。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包（SPLIT_V9 需裁决）。
