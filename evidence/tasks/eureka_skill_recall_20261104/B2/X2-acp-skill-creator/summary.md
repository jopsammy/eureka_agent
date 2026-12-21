# X2-acp-skill-creator — 召回评测结论

## 1. 用例

- 总数 31 = 16 should-trigger + 15 should-not（比例 16:15，≥12/12）。
- 长度桶：trigger short 10 / medium 4 / long 2；not short 11 / medium 2 / long 2。
- 领域：trigger 13 类、not 15 类。
- 用例文件：`cases.json` / `cases.md`（含分布矩阵）。

## 2. GN-004 聚集性专项审查（基线前，两轮）

- 拉起方式：叶独立 `task(subagent_type="GN-004")`，非自审。

### 轮次 1（首审）
- task_id：`ses_e4db76a77ffebOWD5bcYUOM1eq`
- 结论：**阻断** — HARD-1 T08↔T14 同模板换词（「X 该不该/值得做成技能，还是 Y 就够了」）；另 S-9 T03/T16 近重复、S-4 弱锚点、S-5 缺反证等。
- 处置：重写 T14 为「多技能触发边界拆分」、T16 改为「质量回归抽检」、T07 补技能锚点、T04 补非专有语境；not 侧补含 skill 词汇错位负例（只读/翻译/校对/license/S7 扫描/业务方差）。

### 轮次 2（完整重审）
- task_id：`ses_e4db4cc92ffe2cxcT1ALkqLQ8e`
- 结论：**警示放行（CAUTION-PASS）— 无 HARD**
- 独立证据：T08/T14 句式与对象均不同、同构解除；T03/T16 已差异化；单 token / 关键词袋判定器最高 23/31，无法通过；31 例两两最大相似度 0.311。
- SOFT：S1 T12/T05 vs N11 薄边界；S2 T06 弱锚（无「技能」语汇，可能被判 not）；S3 T14 范围外延；S4 缺 X1-SKILL.md 净化 / S7-adapting 负例；S5 部分子场景未单列；S6 质量工程 4/16 集中；S7 证据目录待落 `gn004_cluster.md`（本轮已落）。
- 观察：O-1 T04/N15 为有意受控最小对；O-2 skill 名称先验为全组协议特性；O-3 部分长例偏规格化书写。

## 3. 基线评测（经 F40 唯一入口适配器）

- 命令：`test_entry_adapter.py` + `_shared/eval_trigger.py`，`--workers 5 --runs 5`，`--max-seconds 240`，adapter case 260s / whole 300s（approved-overrun，ref=eureka-skill-recall-20261104）。
- 结果（读 `out.json.summary`，非 adapter PASS）：
  - **trigger 13/16；not 14/15（27/31）**
  - failed: `X2-T06`（0/5）、`X2-T08`（3/5）、`X2-T15`（4/5）、`X2-N11`（5/5 误触发）
  - aborted: `None`；outstanding_runs: `0`；unparsed_runs: `0`；wall 89.9s
- 证据：`baseline_results.json`、`adapter_baseline/`、`baseline_ckpt.jsonl`。

### 失败归因（先判 description 缺陷 vs 用例缺陷）
- `X2-T08`、`X2-T15`、`X2-N11`：**description 缺陷** —— baseline 缺少「是否该做成技能」「打包成可安装目录」的正向覆盖，且未排除「单纯校对/翻译/只读查询」，导致 T08/T15 漏触发、N11 误触发。
- `X2-T06`：**用例弱锚（GN-004 S-2 已预警）** —— 原任务「给这套流程补一份操作手册」无「技能」语汇，被判普通文档撰写。按 SPEC §2 允许修正弱锚用例并留痕：已最小化改为「给这个技能补一份操作手册，放到它的引用资料目录里」，随后完整重跑。
- 留痕：`cases.json` 在本轮基线后仅此一处改动（T06 加锚），已重新生成 `cases.md` 与分布矩阵；其余 30 例不变。

## 4. 是否改 description

**是**（candidate v1，1 轮，≤6 轮）。
- 改动范围：仅 frontmatter `description` 一行；`name` 与 body 逐字节不变。
- 写回后 `skill_desc.py` 复核：`body_sha256` 与基线一致（见 §5）。
- 新增正向覆盖：判断提示词/经验该不该做成技能、补 references/操作手册/脚本、打包成可安装目录、多技能触发边界与调用顺序、质量回归。
- 新增负向排除：普通文档/提示词撰写、单纯翻译/校对/只读总结/查询技能说明、应用单元测试、业务数据分析、技术债扫描（归 S7-scanning）。

## 5. 指纹

| 项 | 改前（baseline） | 改后（final） |
|---|---|---|
| desc_sha256 | `41304331c58439549fb6ddf675289be36584d99574bc5b0bd6ffe2efa136f945` | `942c301e1aeba1ca478a122bcd502b9b5ebac9084b7021c9405d9ed775b6a7d0` |
| desc_len | 329 | 730 |
| body_sha256 | `075a0df88b0be21559833a73bfc585ff5aad815e61f3246b59451ffc6291a360` | `075a0df88b0be21559833a73bfc585ff5aad815e61f3246b59451ffc6291a360`（**未变**） |

## 6. 最终评测（写回后 31×5）

- 命令同 §3，description 使用 `cand_v1.txt` / `final_desc.txt`（sha `942c301e…`）。
- 结果：**trigger 16/16；not 15/15；31/31**
  - failed: `[]`；aborted: `None`；outstanding_runs: `0`；unparsed_runs: `0`；wall 80.7s
- 证据：`cand_v1_results.json`、`adapter_cand_v1/`、`cand_v1_ckpt.jsonl`；`final_*` 为写回后同批运行（final = cand_v1，非另起一轮重复跑）。
- 失败例：无

## 7. s0401 写前闸门

- 目标：`.eureka/skills/X2-acp-skill-creator/SKILL.md`（仅 description 行）
- 判定：路径命中 AGENTS §4.1.1 `.eureka/skills/**` 白名单（轻量判定 `ALLOWED`，只校验路径命中 + 格式），未升级 `ASK_USER`。
- 记录：仅替换 frontmatter `description:` 一行；`body_sha256` 前后一致可证 body 未动。

## 8. 残余 / 风险

- GN-004 SOFT 未逐条整改（S1–S7）；最终 31/31 不宣称 description 已被证明充分。
- T06 用例弱锚修正在 GN-004 重审之后（基线失败触发、SPEC §2 允许留痕修正）；最终用例集与该轮 GN-004 审查集仅差 T06 一处。
- 描述由 329 字增至 730 字（仍远低于 G0 的 1024 限制；非 G0 无硬限）；负向排除句是为 N09–N12 类误触发所加，若后续新增「技能文档类」负例，需复核是否过度收窄。
- 工作区无 git；证据以文件形式留痕，未做版本控制。
