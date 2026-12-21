# Summary — kongming-spec-forge（A1 叶）

## 结论
- 基线（当前 description，sha `b3df1c98…`）：**trigger 16/16，not 12/15**（失败：ksf-n12、ksf-n13、ksf-n14）。未达 31/31。
- 经 1 轮候选（cand_v1）+ 非回归验证后写回，终跑：**trigger 16/16，not 15/15 = 31/31，failed=[]**。
- 是否改 description：**是**（cand_v1 写回）。仅改 frontmatter description 一行，body 未动。

## 本 skill 两套口径
- **本轮 31 例**：16 trigger / 15 not；终跑 16/16 + 15/15。
- **上一轮 51+51（102 例）非回归**：用 cand_v1 分片复跑 → trigger **51/51**、not **51/51**（`reg_prior_trigger_results.json` / `reg_prior_not_results.json`）。未回退上一轮已证结果。
  - 附注：一次性 102×5 整跑曾触 300s 墙（`aborted=deadline, outstanding=33`，不可判定，非产品红）；改为 51+51 两片分跑后两片均 PASS。

## 指纹
| 项 | 改前 | 改后 |
|---|---|---|
| desc_len | 427 | 539 |
| desc_sha256 | `b3df1c982cde581ba7dac1eb414169225a9d5570e83dc8aaab8edf4f9bcc6b52` | `b8496abd662783c09a0e8651efc6fe1bd45a81df95cc7ae6740454ac15a64ed9` |
| body_sha256 | `2f3058c04a51269cf38791cbd68b3c8fcc7ed2a3e1a0c1878340a0f9d144237e` | `2f3058c04a51269cf38791cbd68b3c8fcc7ed2a3e1a0c1878340a0f9d144237e`（**未变**） |

## 用例
- 31 例，16 trigger / 15 not；长度桶 trigger short2/medium11/long3，not short7/medium6/long2；领域 26 类。
- 构造经 3 轮 GN-004 完整审查（第 3 轮 HARD=0 警示放行）。详见 `gn004_cluster.md`。

## 改动理由（cand_v1）
在 L0 排除句追加语义排除：①方案融合定稿（S1-merging）；②单模块生成 AGENTS.md/规则文件（G2）；③命令行级并行/单次提交回退（命令级动作）。这三条正是基线 over-trigger 的来源（n12 3/5、n13 3/5、n14 5/5），且不命中上一轮任一 trigger（经 A7/F2/H4 复核）。

## 证据
- 用例：`cases.json` / `cases.md`
- GN-004：`gn004_cluster.md`
- 基线：`baseline_desc.txt` / `baseline_results.json` / `baseline_fingerprint.json` / `adapter_baseline/`
- 候选：`cand_v1.txt` / `cand_v1_results.json` / `adapter_cand_v1/`
- 非回归：`reg_prior_trigger_results.json` / `reg_prior_not_results.json` / `adapter_reg_prior_trigger/` / `adapter_reg_prior_not/`（含 `regression_prior102_results.json` 为一次超时未判定，仅留痕）
- 终跑：`final_desc.txt` / `final_results.json` / `final_fingerprint.json` / `adapter_final/`

## 残余/风险
- 第 3 轮 SOFT 未全部处理（S3 负例、无冲突对齐正例等）；不影响本轮 31/31。
- cand_v1 通过追加语义排除修复 over-trigger；上一轮 102 已复跑为 51/51 + 51/51，非回归已证；模型 temp=0 仍有轻微边界抖动可能。
- `regression_prior102_results.json` 为一次 300s 超时（aborted=deadline）留痕，**不计入任何红/绿结论**。
