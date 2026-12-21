---
timestamp: "2026-11-07 03:40:00"
issue_id: "模块0-20261107-02"
status: "已完成"
related_files:
  - "D:/eureka_agent/.eureka/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md"
  - "D:/eureka_agent/.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md"
  - "D:/机械化内存整理/.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md"
  - "D:/opencode与deepseek原生输出测试/.opencode/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md"
  - "D:/eureka_agent/.eureka/rules/rules-7-b.md"
  - "D:/eureka_agent/.opencode/rules/rules-7-b.md"
  - "D:/机械化内存整理/.opencode/rules/rules-7-b.md"
  - "D:/opencode与deepseek原生输出测试/.opencode/rules/rules-7-b.md"
  - "D:/eureka_agent/AGENTS.md"
  - "D:/eureka_agent/current-note.md"
  - "D:/eureka_agent/ANCHORSHISTORY.md"
  - "D:/eureka_agent/.eureka/skills/**/SKILL.md"
affected_modules: ["模块0"]
---

# Eureka Skill 全量召回测试与增强 + G0 改名/别名

> 本档为产品侧（`.eureka`）变更留痕。开发侧 G0 改名引用另见 `.trae/documents/20261104_模块0_G0改名与四位置引用.md`。实际执行时间 = 2026-11-07 03:xx（档案名按人类指定 `20261104_...`）。未 git、未启 dev、未碰 `public/`、`cherry-studio-v1.9/`、`opencode/` 源码；G0 改名引用除外。

## 第一章：问题分析

### 1.1 问题现象

1. **G0 名称与别名**：skill 名 `G0-meta-discipline-ritual`，人类要求改为 `G0-zero-mask-meta-discipline-ritual`，并在 description 追加显式别名 `lelouch/suzaku/Zero`，使显式输入这三者可召回。原 `description:` 行（含引号）约 1015 字符，追加别名会超过 1024 上限，必须裁剪重写。
2. **`.eureka/skills` 召回未系统验证**：20 件 skill 中 17 件有 auto-recall description，但从未以分散用例做过统一召回评测；description 是否覆盖真实场景、是否被词法/长度捷径猜出，缺少证据。
3. **点名仪器不得自动召回**：`G1-geass-contract-forge`、`G2-homura-agentsmd-forge`、`gn004-eurekaspec-review` 的 description = `-`，是点名仪器，必须排除，不得加 description。

### 1.2 影响范围

- 召回偏差会导致该规划/治理的复杂任务漏触发，或把一步小任务过度拉入重流程。
- G0 改名影响四位置目录、四仓活动规则引用、`AGENTS.md`、`current-note.md`、`ANCHORSHISTORY.md`。

### 1.3 根因分析

- description 长期未按「四因子 + 分散用例 + 独立聚集性审查」做系统校准。
- G0 改名是人为主导的命名调整（Zero / 零之假面语义），与行为无关。

## 第二章：修复方案

### 2.1 统一召回规格（组级冻结）

- 每 skill **31 例 = 16 should-trigger + 15 should-not**（允许 ≥12/12，总数 31）；跨类型/领域/长度，禁同模板换词。
- **每例 5 次**判定；通过 = trigger 5/5 且 not 0/5；31/31 全过。
- 先构造用例 + 分布矩阵 → **独立 GN-004 聚集性专项审查**（有 HARD 修正并完整重审至无 HARD）→ 基线 → 候选（≤6 轮，仅四因子调 description）→ 写回 → 31×5 终跑。
- 评测经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；API = DeepSeek `deepseek-flash`（`api.deepseek.com/v1`，key 不打印/不落盘）；`--workers 5 --runs 5`，单阶段墙 ≤300s。
- 只改 frontmatter `description` 一行；body 逐字节不动（body_sha256 证明）。
- G0 特别要求：四位置逐字节一致；description 追加别名后 `description:` 原始行 ≤1024；别名 3 例各 5/5。

### 2.2 替代方案与否决理由

- 一次性 102×5 大集重跑：**否决**（上一轮 kongming 已有 51+51；本轮统一 31 例，避免重复与超墙）。
- 给 3 件点名仪器加 description：**否决**（破坏点名仪器语义）。
- 并行改同一 SKILL.md 的 body 与 description：**否决**（写面冲突；本轮只改 description，天然无冲突）。

### 2.3 风险评估

- 过拟合风险：31 例已由独立 GN-004 审聚集性，仍可能边界抖动（temp=0 下偶发）。
- 改名风险：四位置不一致 / 活动引用残留；已用 sha256 与旧名扫描核验。
- 密钥风险：评测器只打印 `key=***`，证据扫描无 `sk-`。

## 第三章：实现步骤

- [x] 组级定义统一规格与共享评测器；smoke test 验证适配器 + DeepSeek 链路（10 calls / 5.1s / oracle 正确）。
- [x] 5 叶并行：G0、A1（5 skill）、A2（5 skill）、B1（3 skill）、B2（3 skill）。
- [x] G0 叶：四位置改名 + description 别名（≤1024）+ 活动引用更新 + 31 例 + GN-004。
- [x] 召回 4 叶：逐 skill 用例 → GN-004 → 基线 → 候选/写回 → 终跑。
- [x] 组级独立复核：17 skill 终跑 31/31、body 未变、磁盘指纹一致、排除 3 件仍为 `-`、G0 四位置一致。
- [x] 主线程同步 `current-note.md`（子代理只读），并写本档。

## 第四章：预期效果

- 17 件有 description 的 skill 均在分散的 31 例上达到 31/31，且用例经独立 GN-004 判定无 HARD。
- G0 四位置改名一致，显式别名 `lelouch/suzaku/Zero` 可召回（各 5/5）。
- 3 件点名仪器保持无 description。

## 第五章：执行结果

### 5.1 G0 改名 / 别名 / 引用

| 项 | 结果 |
|---|---|
| 新名 | `G0-zero-mask-meta-discipline-ritual` |
| 四位置 SKILL.md sha256 | **全等** `8EDDC49AB4DE5D07F92407DAE8DFFB268A49FEBA9F0C67BAF8FC74D62C0E3E49` |
| 四位置 references | 随目录迁移，存在 |
| 旧目录 | 四位置 `Test-Path=False` |
| description | `desc_len=1007`；`description:` 原始行 `len=1022`（≤1024）；含 `lelouch` / `suzaku` / `Zero` |
| body | 除 `# ` 标题改名外逐字节不变（body-without-title sha `c8f43790…`） |
| 活动引用 | 四仓 `rules-7-b.md` L75 = 新名（各 0 旧 / 1 新）；`AGENTS.md` = 0 旧 / 2 新；`current-note.md` 已由主线程同步 = 0 旧 / 2 新 |
| 历史 | `ANCHORSHISTORY.md` 追加「v45+ G0 改名」；v40~v44 历史行旧名保留；`.trae/documents/**` 与 `.trae/specs/**` 历史旧名保留（约 73 文件 / 189 处） |

**G0 召回**：基线 16/16 + 15/15；终跑 **16/16 + 15/15**；别名 t01=lelouch / t02=suzaku / t03=Zero 各 **5/5**。

### 5.2 17 skill 基线/最终表

| 叶 | skill | 基线 (T/16, N/15) | 最终 (T/16, N/15) | 改 description | 终跑失败 |
|---|---|---|---|---|---|
| A1 | kongming-spec-forge | 16, 12 | 16, 15 | 是 | 无 |
| A1 | S0-requirement-closure-structuring | 16, 9 | 16, 15 | 是 | 无 |
| A1 | S1-generating-multiple-schemes | 15, 15 | 16, 15 | 是 | 无 |
| A1 | S1-merging-schemes | 16, 15 | 16, 15 | 否 | 无 |
| A1 | S2-generating-stable-mocks | 16, 15 | 16, 15 | 否 | 无 |
| A2 | S3-topology-based-module-splitting | 16, 15\* | 16, 15 | 否 | 无 |
| A2 | S5-multi-evidence-closure | 16, 10 | 16, 15 | 是 | 无 |
| A2 | S7-adapting-contract-changes | 16, 15\* | 16, 15 | 否 | 无 |
| A2 | S7-scanning-technical-debt | 16, 14 | 16, 15 | 是 | 无 |
| A2 | eureka-migration | 14, 15 | 16, 15 | 是 | 无 |
| B1 | M1-popper-sword | 16, 15 | 16, 15 | 否 | 无 |
| B1 | M2-popper-sword-coding | 16, 13 | 16, 15 | 是 | 无 |
| B1 | M3-popper-sword-agent | 16, 13 | 16, 15 | 是 | 无 |
| B2 | M4-tenstoneheartslaws | 16, 15 | 16, 15 | 否 | 无 |
| B2 | X1-anchor-purification | 16, 15 | 16, 15 | 否 | 无 |
| B2 | X2-acp-skill-creator | 13, 14 | 16, 15 | 是 | 无 |
| G0 | G0-zero-mask-meta-discipline-ritual | 16, 15 | 16, 15 | 是（改名+别名） | 无 |

> `*` S3 / S7A 叶首轮发现有 2 例 / 1 例属**用例错标**（缺前置/未说明纯目录搬运），经 GN-004 预警修正用例后基线重跑；表中为修正后用例集的基线。原始首轮数与修正在各 `summary.md` / `gn004_cluster.md` 留痕。
>
> 改 description 的 9 件（kongming、S0、S1-gen、S5、S7S、eureka-migration、M2、M3、X2）+ G0；未改 7 件（S1-merge、S2、S3、S7A、M1、M4、X1）。

### 5.3 排除 3 件（点名仪器）

| skill | description | 处理 |
|---|---|---|
| G1-geass-contract-forge | `-` | 排除，未加 description |
| G2-homura-agentsmd-forge | `-` | 排除，未加 description |
| gn004-eurekaspec-review | `-` | 排除，未加 description |

### 5.4 GN-004 聚集性专项审查（每 skill，独立拉起）

| skill | 最终 GN-004 task_id | 结论 |
|---|---|---|
| G0 | `ses_e4dc386adffe8raslVimxpBnDg` | 警示放行（CAUTION-PASS），无 HARD |
| kongming-spec-forge | `ses_e4db881c0ffem5Sq9jTgVXVLCO` | HARD=0（SOFT=8）警示放行 |
| S0-requirement-closure-structuring | `ses_e4d9e0635ffekLUNbdFj1eEJzt` | HARD=0 警示放行 |
| S1-generating-multiple-schemes | `ses_e4d8f0543ffeUgBeA67O6Ul0dd` | HARD=0 警示放行 |
| S1-merging-schemes | `ses_e4d83e362ffeUkXmanAlmtpScj` | HARD=0 警示放行 |
| S2-generating-stable-mocks | `ses_e4d77b391ffeJWsIRcDdNq2Wa7` | HARD=0 警示放行 |
| S3-topology-based-module-splitting | `ses_e4dc2101effeRsxt1uOTVmhVUd` | 末轮无 HARD（SOFT） |
| S5-multi-evidence-closure | `ses_e4dbcd155ffeGHiPJ89QFDim9Q` | 末轮无 HARD（SOFT） |
| S7-adapting-contract-changes | `ses_e4db679c2ffe3ThSdCisBvDcuf` | 无 HARD（SOFT） |
| S7-scanning-technical-debt | `ses_e4db48550ffe7ZDUyqCJEwUVn0` | 末轮无 HARD（SOFT） |
| eureka-migration | `ses_e4db29ed3ffeDrTwP2TbGHnhpx` | 无 HARD（SOFT） |
| M1-popper-sword | `ses_e4dc13396ffe4JpfInBFWoUj3P` | 次轮无 HARD（首轮 HARD 已修） |
| M2-popper-sword-coding | `ses_e4dbb9bdcffebT7kLm3b8BOED5` | 无 HARD 警示放行 |
| M3-popper-sword-agent | `ses_e4dafb3fdffeYLE9FiFtb0GhUz` | 无 HARD 警示放行 |
| M4-tenstoneheartslaws | `ses_e4dc22a9affeJ4l96nn2JY6PPf` | 警示放行，无 HARD |
| X1-anchor-purification | `ses_e4dbbe492ffegzE0tLQWDlnHKm` | 警示放行，无 HARD（首轮 HARD 已修） |
| X2-acp-skill-creator | `ses_e4db4cc92ffe2cxcT1ALkqLQ8e` | 警示放行，无 HARD（首轮 HARD 已修） |

### 5.5 子代理 task_id 台账（组级捕获）

| 节点 | subagent_type | task_id | 状态 |
|---|---|---|---|
| G0 叶 | general | `ses_e4dc53380ffeeqeeHIqHvuWQ3d` | 已完成，组级已复核 |
| A1 叶（5 skill） | general | `ses_e4dc51d56ffeoUSxF4poALDBsr` | 已完成，组级已复核 |
| A2 叶（5 skill） | general | `ses_e4dc50df6ffer6Aw2ukIE7pQx9` | 已完成，组级已复核 |
| B1 叶（3 skill） | general | `ses_e4dc4ff16ffeh6QOHHL92HFyB3` | 已完成，组级已复核 |
| B2 叶（3 skill） | general | `ses_e4dc4f0ecffecJ2kWV24uEQATr` | 已完成，组级已复核 |

### 5.6 上一轮 kongming 合并摘要（不重做）

- **A 门纪律修后**：必须提交 T1、自检/摘要/声明不可替代；有 HARD 修正并完整重审；**至少无 HARD（通过/警示放行）才可上交人类**；人类 [V] 为第二闸门。
- **B 召回调优**：基线 49/51 + 40/51 → 最终 **51/51 + 51/51**（每例 5 次）。
- **GN-004 最终聚集性复核**：`ses_e4def7f15ffeT5g2pUovvnzrbt` = CAUTION-PASS（无 HARD）。
- **最终 description sha256**：`b3df1c982cde581ba7dac1eb414169225a9d5570e83dc8aaab8edf4f9bcc6b52`。
- **变更档**：`.eureka/documents/20261104_模块0_kongming-eurekaspec审查与召回.md`。
- **本轮接口**：kongming 已在本轮 A1 做 31 例回归（16/16 + 15/15），并复跑上一轮 51+51（51/51 + 51/51，未回退）；102×5 整跑曾触 300s 墙 → 记为「当前不可判定」，后按 51/51 两片复跑通过。

## 第六章：验收与合规

- [x] G0：四位置改名/别名 ≤1024、四份 SKILL.md sha 一致、旧目录不存在、活动旧名 0、历史旧名清单在案、别名 3 例 5/5。
- [x] 17 skill：各自 31 例基线/最终；最终均 31/31；仅 description 改动、body_sha256 未变；每 skill GN-004 末轮无 HARD。
- [x] 排除 3 件：无 description，未加。
- [x] 组级独立复核脚本 `test_reports/eureka_skill_recall_20261104/_shared/verify.py`：`OVERALL: PASS`。
- [x] 只改授权写面：`.eureka/skills/**`（description）、G0 四位置与引用、`current-note.md`、两份变更档；未 git、未启 dev、未碰 public/cherry/opencode 源码（G0 引用除外）。
- [x] 密钥：评测器仅 `key=***`；证据目录无 `sk-`。
- [x] s0401：`.eureka/skills/**` 写面 = §4.1.1 白名单轻量 `ALLOWED`；G0 改名/AGENTS/rules 引用 = 核心资产 + 人类显式授权 → `ALLOWED`；`.eureka/documents` 与 `.trae/documents` = 工程交接锚点，格式合规放行。

## 第七章：残余与风险

1. **模型非严格确定性**：temp=0 下边界样例仍可能轻微抖动；本轮所有 skill 终跑一次 31/31，未做多轮方差分析。
2. **用例设计性偏斜**：GN-004 SOFT 普遍存在（如 G0 缺别名负例/自主触发未测、部分 not 为排除条款逐字实例）；SOFT 未逐条整改，不构成 HARD。
3. **G0 别名 fail-open 风险**：`Zero` 为高频词，15 条 not 未覆盖「含别名但非元任务」；若后续要更强保证，需补别名负例并重测。
4. **S3/S7A 用例修正**：首轮错标用例已修正，基线以修正后用例集为准；原始首轮数保留在叶证据。
5. **`eureka-migration` 边界**：「迁成 .opencode 适配副本」被判 not，若组级/人类要求判 trigger，需另行裁边界。
6. **上一轮 kongming 102×5 整跑**：曾超 300s 墙，已如实记为「当前不可判定」；分片复跑通过。
7. **current-note 同步**：由主线程完成（子代理只读）；`ANCHORSHISTORY.md` 历史行旧名按人类要求保留。
