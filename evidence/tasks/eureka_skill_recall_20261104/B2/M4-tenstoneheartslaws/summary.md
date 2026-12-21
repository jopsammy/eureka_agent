# M4-tenstoneheartslaws — 召回评测结论

## 1. 用例

- 总数 31 = 16 should-trigger + 15 should-not（比例 16:15，≥12/12）。
- 长度桶：trigger short 8 / medium 6 / long 2；not short 8 / medium 5 / long 2。
- 领域：trigger 15 类、not 15 类。
- 用例文件：`cases.json` / `cases.md`（含分布矩阵）。

## 2. GN-004 聚集性专项审查（基线前）

- 拉起方式：叶独立 `task(subagent_type="GN-004")`，非自审。
- task_id：`ses_e4dc22a9affeJ4l96nn2JY6PPf`
- 结论：**警示放行（CAUTION-PASS）— 无 HARD**；SOFT 6 项（S1 场景近重复 / S2 共享面簇偏重 / S3 术语密度 / S4 个别子场景未成例 / S5 边界待加固 / S6 长负例区分度）。
- 处置：SOFT 记录后放行（SPEC §5）；用例保持被审查版本不变。

## 3. 基线评测（经 F40 唯一入口适配器）

- 命令：`test_entry_adapter.py` + `_shared/eval_trigger.py`，`--workers 5 --runs 5`，`--max-seconds 240`，adapter case 260s / whole 300s（approved-overrun，ref=eureka-skill-recall-20261104）。
- 结果（读 `out.json.summary`，非 adapter PASS）：
  - **trigger 16/16；not 15/15；31/31**
  - failed: `[]`；aborted: `None`；outstanding_runs: `0`；unparsed_runs: `0`；wall 82.5s
- 证据：`baseline_results.json`、`adapter_baseline/`、`baseline_ckpt.jsonl`。

## 4. 是否改 description

**否**。基线 31/31，按 SPEC §1 记录「无需改 description」，保留原文。
- final 证据 = baseline 证据（未改 description，无需复跑；`final_*` 为 baseline 同批复本，已在文件名中如实标注此事实）。

## 5. 指纹

| 项 | 值 |
|---|---|
| desc_sha256（改前=改后） | `205c50b57cc4454954a533340e4d9858827be66e10cd4f9074c024af2eae71b9` |
| desc_len | 1022 |
| body_sha256（基线） | `d9f1e3dc447c15c5f40489556408f3d5b5cf177e7692966dfa2663f1ab512c67` |
| body_sha256（最终复核） | `d9f1e3dc447c15c5f40489556408f3d5b5cf177e7692966dfa2663f1ab512c67`（未变） |

## 6. 最终结果

- **trigger 16/16；not 15/15（31/31）**
- 失败例：无
- 证据根：`D:\eureka_agent\test_reports\eureka_skill_recall_20261104\B2\M4-tenstoneheartslaws\`

## 7. s0401 写前闸门

- 目标：`.eureka/skills/M4-tenstoneheartslaws/SKILL.md`（仅 description 行）
- 判定：路径命中 AGENTS §4.1.1 `.eureka/skills/**` 白名单（轻量判定 `ALLOWED`，只校验路径命中 + 格式），本 skill 实际未写入。
- 记录：本轮未修改该文件，无需写回。

## 8. 残余 / 风险

- GN-004 SOFT 未逐条整改（S1–S6）；基线已 31/31，SOFT 不阻断，但用例 test power 的局限（术语密度、共享面簇偏重）仍在，解读「31/31」时不得宣称 description 已被证明充分。
- skill 名称 `M4-tenstoneheartslaws` 本身不携带语义，召回主要依赖 description；本轮基线通过不代表换名后仍稳定。
- 工作区无 git；证据以文件形式留痕，未做版本控制。
