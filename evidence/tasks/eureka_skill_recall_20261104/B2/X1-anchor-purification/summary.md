# X1-anchor-purification — 召回评测结论

## 1. 用例

- 总数 31 = 16 should-trigger + 15 should-not（比例 16:15，≥12/12）。
- 长度桶：trigger short 10 / medium 4 / long 2；not short 12 / medium 2 / long 1。
- 领域：trigger 9 类、not 13 类。
- 用例文件：`cases.json` / `cases.md`（含分布矩阵）。

## 2. GN-004 聚集性专项审查（基线前，两轮）

- 拉起方式：叶独立 `task(subagent_type="GN-004")`，非自审。

### 轮次 1（首审）
- task_id：`ses_e4dc05b54ffe2yJY1eOxZzIVPf`
- 结论：**阻断** — HARD-1 按 description/SKILL 原文逐条换词、词法可判；HARD-2 not 侧缺「含 X1 词汇但对象错误」伪触发陷阱。
- 处置：重写 X1 全量 31 例（trigger 以用户自然语言为主；not 增加代码归档 / 数值收敛 / JSON 压缩 / 文档区 scan-only / 泛整理 / X2 等「双胞胎」负例；补长例）。

### 轮次 2（完整重审）
- task_id：`ses_e4dbbe492ffegzE0tLQWDlnHKm`
- 结论：**警示放行（CAUTION-PASS）— 无 HARD**
- 独立证据：关键词密度最高者为 NOT 例 N04（5 命中）、5 条 trigger 密度为 0；task↔description 最长公共子串为 N08 的 `current-note`（12 字符），无整段搬运；not 侧 8 对同词汇异对象双胞胎成立。
- SOFT：S1 语义层残留 6 条近 1:1 改写；S2 T12 无对象；S3 锚点资格/受保护路径/拆分去重子域未覆盖；S4 T14/T16 距离例归因规则预登记；S5 缺 S5 对照；S6 分布轻度失衡；S7 证据目录待落 `gn004_cluster.md`（本轮已落）。

## 3. 基线评测（经 F40 唯一入口适配器）

- 命令：`test_entry_adapter.py` + `_shared/eval_trigger.py`，`--workers 5 --runs 5`，`--max-seconds 240`，adapter case 260s / whole 300s（approved-overrun，ref=eureka-skill-recall-20261104）。
- 结果（读 `out.json.summary`，非 adapter PASS）：
  - **trigger 16/16；not 15/15；31/31**
  - failed: `[]`；aborted: `None`；outstanding_runs: `0`；unparsed_runs: `0`；wall 94.4s
- 证据：`baseline_results.json`、`adapter_baseline/`、`baseline_ckpt.jsonl`。

## 4. 是否改 description

**否**。基线 31/31，按 SPEC §1 记录「无需改 description」，保留原文。
- final 证据 = baseline 证据（未改 description，无需复跑；`final_*` 为 baseline 同批复本，已在文件名中如实标注此事实）。

## 5. 指纹

| 项 | 值 |
|---|---|
| desc_sha256（改前=改后） | `07170a78659310538f43b5ef0fe2bde5dae4d3295fa464991ff420ed6363ed87` |
| desc_len | 777 |
| body_sha256（基线） | `d15a6e44fecc976aed243df5f157b1f756db9e30d4f96cf1aa543db3d341ea88` |
| body_sha256（最终复核） | `d15a6e44fecc976aed243df5f157b1f756db9e30d4f96cf1aa543db3d341ea88`（未变） |

## 6. 最终结果

- **trigger 16/16；not 15/15（31/31）**
- 失败例：无
- 证据根：`D:\eureka_agent\test_reports\eureka_skill_recall_20261104\B2\X1-anchor-purification\`

## 7. s0401 写前闸门

- 目标：`.eureka/skills/X1-anchor-purification/SKILL.md`（仅 description 行）
- 判定：路径命中 AGENTS §4.1.1 `.eureka/skills/**` 白名单（轻量判定 `ALLOWED`），本 skill 实际未写入。
- 记录：本轮未修改该文件，无需写回。

## 8. 残余 / 风险

- GN-004 SOFT 未逐条整改（S1–S7）；基线已 31/31，SOFT 不阻断，但 trigger 侧仍有 6 条与 description 子句近 1:1 的语义邻近（S1），test power 的局限须在解读时注明。
- GN-004 指出 S3 缺锚点资格 / 受保护路径 / 拆分去重子域；本轮未补，属覆盖缺口而非错标。
- 首审用例原文未单独归档（仅保留修订后版本与 `_gen/rewrite_x1.py` 留痕），「修订幅度」无法由证据目录逐条复核。
- 工作区无 git；证据以文件形式留痕，未做版本控制。
