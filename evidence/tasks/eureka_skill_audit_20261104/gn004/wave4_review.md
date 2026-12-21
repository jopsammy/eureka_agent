# wave4_review · 修复 diff + 改名 的 T3 交付前闭合审查（最终复核）

> 审查类型：**T3 交付前闭合审查（变更/审计产物）**，非 T1。
> 审查日期：2026-11-07
> 审查者：独立审查叶（只读；唯一写入 = 本文件）
> **T1 裁定：不适用。** 审查对象 = 变更 diff 与审计产物，非 eureka spec 四锚规划本身；按任务令**不加载** `G3-gn004-eurekaspec-review`。`gn004-eurekaspec-review` / `E1-` 旧名问题本次**只报告不改**（写面越界），其中 live 载体单列残余。

---

## 一、审查对象

1. **Wave 4 已应用的两处最小修复**：S3 SKILL 三处（Action Flow 步 7/8、State `已闭合`、Closure Signal）与 `.eureka/rules/rules-4.md:54` 契约变更路由改写。
2. **改名结果**（Wave 1）在授权面内的完整性：两 skill 目录/`name`/标题/refs、`.eureka/README.md`、`.eureka/rules/rules-1.md`、`.opencode/rules/rules-1.md`；旧目录删除。
3. **H5 留痕**：变更档、hash evidence、pre_state。
4. **过度矫正复核**：`validation_record_format` / `hc3_handoff` / `gn004_touchpoints` 未动；只读/helper/单步 skill 未被加门；rules-4 措辞未指 `§C`。
5. **上一轮 5 项 HARD + S-a 的现状重判**。

## 二、读取实体（独立读取，非摘要）

| # | 文件 | 范围 |
|---|---|---|
| 1 | `.eureka/documents/20261104_模块0_eureka-skill改名与GN004纪律审计.md` | 全文 183 行 |
| 2 | `test_reports/eureka_skill_audit_20261104/audit/GN004_addendum.md` | 全文 58 行 |
| 3 | `test_reports/eureka_skill_audit_20261104/gn004/wave3_review.md` | 全文 269 行（作基线） |
| 4 | `.eureka/skills/S3-topology-based-module-splitting/SKILL.md` | 全文 151 行（逐行，含步 7/8=:65/66、State=:89、Closure=:99、`gn004_touchpoints`=:122-127、`validation_record_format`=:135-143、`hc3_handoff`=:102-109） |
| 5 | `.eureka/rules/rules-4.md` | :30-74（含 :54） |
| 6 | `.opencode/rules/rules-4.md` | :54（双本对照，应为未改的 `s0601`） |
| 7 | `.eureka/README.md` | 全文 44 行 |
| 8 | `.eureka/rules/rules-1.md` | G3/X4 命中行（:69,76,111,131） |
| 9 | `.opencode/rules/rules-1.md` | X4 命中行（:67,87） |
| 10 | `.eureka/skills/X4-kongming-spec-forge/SKILL.md` | 旧名/审查 skill 名检索 |
| 11 | `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md` | :1-6 frontmatter |
| 12 | `test_reports/.../rename/pre_state.md`、`result.md`、`hash_evidence.md`、`pre_state_full.md` | 全文 |
| 13 | `.trae/documents/AC核文件/words.md` | :145-158（含 :149,151） |
| 14 | 根 `AGENTS.md` | :103-116（含 :109） |
| 15 | `.eureka/agents/GN-004/prompt.md`、`.opencode/agents/GN-004/prompt.md` | E1 命中行（:149,151） |
| 16 | 目录实体 | `.eureka/skills/` 20 目录全列；旧 `E0-`/`E1-` 存在性 |
| 17 | 9 件只读/helper/单步 skill | GN-004 行机器扫描（过度矫正） |

**未读取**：`.eureka/HISTORY.md` 全文（仅据变更档 §5.5 判其缺沿革行）；`modules/**/agent_config` 全量（仅据 wave3 的 `prompt_ref` 事实）；运行日志/DB/探针。

## 三、核心证据

### 三-0 P0 价值方向软校验

价值目标（取变更档「范围/目标 + §二.4 否决项」）：**用四系编号统一 skill 命名；只消除 clear 缺口/污染（S3 缺门、rules-4 路由）；不越界、不过度矫正（不给只读/helper/单步加门，不把投影设为必经路由）**。方向一致 → 通过。无 A→B 实质漂移；残余 stale 已在 §5.5 显式登记（非静默）；无批量模板化 `[V]`。**无 SOFT_BLOCK。**

### 三-1 Wave 4 修复 diff 逐字对齐（任务检查 1）

**S3 三处**（`S3 SKILL.md`：

- **步 7（:65）** = 「**GN-004 独立审查**：模块拆分与编排结果（模块拆分表 / 依赖 DAG / 并行组 / 组级 lead / 回退锚点）形成后，可在自身委派范围内自行发起并闭环 GN-004 审查（不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接）；确认无硬阻断后方可宣告 `已闭合`。」**步 8（:66）** = `todowrite` 回填。 → **与 wave3 §三-3 diff ① 逐字一致**。
- **State `已闭合`（:89）** = 「…可组织后续执行，**且已通过 GN-004 审查（无硬阻断）**。」 → **与 diff ② 一致**。
- **Closure Signal（:99）** = 「已在自身委派范围内发起 GN-004 审查并闭环（或越级 / 人类裁决点已返回闸门包经裁决），GN-004 无硬阻断。」，插在「若状态不是 `已闭合`…」（:100）之前。 → **与 diff ③ 一致**。

**rules-4:54（.eureka 侧）** = 「…契约变更必须走治理正途（`governance_submit` contract 型 → Geass，必经人类裁决；契约工艺按点名 skill `G1-geass-contract-forge`），不得直接编辑 public/ 文件。」 → **与 wave3 §三-3 diff 逐字一致；无 `§C`、无 `S7-adapting`**。`.opencode/rules/rules-4.md:54` 仍为 `s0601`（开发侧未 touch）✅。

结论：**检查 1 通过——应用 diff = 批准 diff，无新增/漏改。**

### 三-2 过度矫正复核（任务检查 2）

| 项 | 实测 | 判定 |
|---|---|---|
| S3 `validation_record_format`（:135-143） | 8 字段内**无 GN-004 行** | 未动 ✅ |
| S3 `hc3_handoff`（:102-109） | **无 GN-004 行**（条件在 State） | 未动 ✅ |
| S3 `gn004_touchpoints`（:122-127） | boilerplate「自行发起并闭环」原样，无新增强门 | 未动 ✅ |
| 只读/helper/单步 skill | G0/M4/eureka-migration = **0** GN-004 行；S0=2（boilerplate+EC-4）；S7-scanning=4（可选抽查/boilerplate）；S5/S2/S7-adapt/G2 均与 wave3 基线同形 | **无加门** ✅ |
| rules-4 措辞 | 指 G1 整册 + `governance_submit→Geass`，**未指 §C** | 无过度矫正 ✅ |

结论：**检查 2 通过——无过度矫正。**

### 三-3 改名完整性（授权面内）

| 面 | 实测 | 判定 |
|---|---|---|
| 旧目录 | `E0-` / `E1-` = **不存在**；`.eureka/skills/` 20 目录均新名 | ✅ |
| G3 frontmatter | `name: G3-gn004-eurekaspec-review`、`description: "-"` | ✅ |
| X4 去点名 | X4 SKILL 全文对 `gn004-eurekaspec`/`G3-`/`E1-`/`E0-` **0 命中** | ✅（不点名 review skill） |
| `.eureka/README.md` | :22 G3、:25 X4、:27/:44 更名沿革；:12/:19 20 件 | ✅ |
| `.eureka/rules/rules-1.md` | :69 G3、:76/:111/:131 X4（**均在例外①授权段外**，见 S-j） | ✅ 名正确；授权待追认 |
| `.opencode/rules/rules-1.md` | :67/:87 X4（无 G3，符合开发侧事实） | ✅ |
| 授权面全扫 | `.eureka/skills`/`.eureka/rules`/README/`.opencode/rules/rules-1` 对 `E0-`/`E1-` = **0**；bare 名（无 X4-/G3- 前缀）= **0** | ✅ |

结论：**授权面内改名完整。**

### 三-4 H5 留痕复核

- 变更档存在（183 行，含 rules-6 四章 + 执行结果 + 状态机 `status: 已完成` + `related_files` 7 项）；末项 `[ ] Final GN-004 复核` **如实未勾**（即本审查），非假闭合 ✅。
- `rename/pre_state.md`：两改名 SKILL 的**真实改前 SHA256**（`E0`=B5BF…、`E1`=42AA…），与现 `X4`=AC7A…、`G3`=73DB… **不同** → 真实快照 ✅。
- `hash_evidence.md`：诚实标注「Pre-rename（captured before Move-Item, from pre_state.md）」vs「Post-change（current）」，7 文件现哈希与我复算**逐字一致** ✅。
- **N-1（新观察，SOFT）**：`rename/pre_state_full.md` 的「Pre-state hashes」节 7 文件哈希与「Post-change hashes」节**完全相同**，且等于当前实算值 → 该节并非真实改前快照（`rules-4`/`S3` 明明已被 Wave 4 改过却 pre==post），属标注/取证缺陷。**不阻断**：变更档 §5.3 有逐条 before/after 文本、`hash_evidence.md` 诚实区分、改名件真实改前哈希可复算。

### 三-5 H1/H4 是否为「改名前置既有 stale」（任务检查 3）

- 旧目录 = `E1-`/`E0-`；`words.md:149,151` 与根 `AGENTS.md:109` 用的是**bare 名**（`gn004-eurekaspec-review` / `kongming-spec-forge`，无 E 前缀）→ **改名前后都不匹配任何真实目录**，`words.md:151` Read 回退路径本就指向不存在目录。→ **H1/H4 = 改名前置既有 stale，非本次 rename 引入**（与 addendum §五 一致）。
- 反之 **S-a**（两份 `agents/GN-004/prompt.md:149,151`）= `E1-` **旧前缀**，改名前指向真实 `E1-` 目录、改名后断链 → **S-a 由本次 rename 引入**（但落 `.eureka/agents` 只读 + `.opencode/agents` 界外，超授权）。

### 三-6 三值 / 条件映射

| 项 | 状态 | 条件映射 |
|---|---|---|
| S3 三处修复 | 已闭合（逐字对齐批准 diff） | HC-1 / EC-3 |
| rules-4:54 改写 | 已闭合（无 §C、无 S7 必经） | SC-2 / EC-3 |
| H5 变更档 + rename 真实 pre_state | 已闭合 | EC-1 / EC-3 / HC-3 |
| N-1 pre_state_full 标注 | 未闭合（证据质量 SOFT） | EC-3 |
| H1 / H4 / S-a | 未闭合（超授权，登记残余） | EC-2 / SC-3 |
| HISTORY 沿革行 | 未闭合（超授权，登记残余） | EC-1 / HC-3 |

## 四、结论等级

**授权范围内（in-scope）：通过（PASS）。**
**全局（global）：阻断（BLOCKED）——仅因授权面外的 stale 载体未修；非本轮修复缺陷。**

P0：方向一致，无 SOFT_BLOCK。

## 五、未独立验证项

| # | 未验证 | 影响 |
|---|---|---|
| 1 | **未跑运行期测试 / 未做 T1 冒烟**（未用 `test_entry_adapter.py`）。 | 「G3 可按名加载」是**结构推断**（目录名==frontmatter `name`），非运行期实证。 |
| 2 | **N-1**：无法确认真实 Wave-4 改前快照是否存在（`pre_state_full` pre==post）；仅据变更档 §5.3 文本重建。 | 只影响取证完备度，不影响修复内容成立。 |
| 3 | 未通读 `HISTORY.md` 全文，仅据变更档 §5.5 判缺沿革行。 | HISTORY 残余影响面未量化。 |
| 4 | 未逐目录遍历 `modules/**/agent_config`，可能存在第三份 `E1` 副本（wave3 §五-7 同限）。 | 若有，属 S-a 同类，不改结论方向。 |
| 5 | `words.md` / 根 `AGENTS.md` / 两份 agents 的**周边中文语义**经 shell 读取为乱码，仅 **ASCII token**（`gn004-eurekaspec-review` / `E1-`）命中可靠；语义完整性以 wave3 原文+本次 token 命中为准。 | H1/H4/S-a 的「存在 stale」成立，但措辞边界未逐字重校。 |

## 六、后续动作

### 6.1 HARD 现状表（H1-H5 + S-a）

| HARD | 状态 | 证据 | 后续动作 |
|---|---|---|---|
| **H1** `.trae/documents/AC核文件/words.md:149,151` bare 名 + `:151` Read 路径不存在（live `prompt_ref`） | **out-of-scope（前置既有 stale）** | 本次 token 命中 bare `gn004-eurekaspec-review`；目录实为 `G3-`；`GN-004_config.json:4 prompt_ref`→本文件 | 超 `.trae` 写权 → **独立授权后改 G3 名 + 修 Read 路径**（diff 见 6.3）；改后建议一次 T1 冒烟（经适配器） |
| **H2** S3 缺 GN-004 闭门 | **fixed（in-scope）** | `S3:65/66`、`:89`、`:99` 与批准 diff 逐字一致 | 无（已闭合） |
| **H3** `rules-4:54` 契约变更错指投影 S7 | **fixed（in-scope）** | `.eureka/rules-4:54` = `governance_submit→Geass` + `G1` 整册，**无 §C**；双本 rules-4 分侧正确 | 无（已闭合）；双本分歧按 K8 登记 S-k |
| **H4** 根 `AGENTS.md:109` 白名单 bare 名（两目录不存在） | **out-of-scope（前置既有 stale）** | `:109` bare `kongming-spec-forge`/`gn004-eurekaspec-review`；`:111` G0 用新名对照 | 根 AGENTS.md = 人类写权 → **人类执行/单独授权改 X4-/G3-**（diff 见 6.3） |
| **H5** 缺变更档 / pre_state | **fixed（in-scope，含 SOFT N-1 + HISTORY 残余）** | 变更档 183 行 + `hash_evidence.md` 诚实 + `pre_state.md` 真实改前哈希；`pre_state_full` pre==post（N-1） | N-1：修 `pre_state_full.md` 标注（改名「Post-change / 现态」或补真实改前）；HISTORY append 一行（超本期写面，归 f25/f29） |
| **S-a** 两份 `agents/GN-004/prompt.md:149,151` = `E1-` | **out-of-scope（rename 引入）** | `.eureka/agents` + `.opencode/agents` 均 `E1-gn004-eurekaspec-review` 命中 | `.eureka/agents` 只读 + `.opencode/agents` 界外 → **授权后 E1→G3 + 路径同步**（diff 见 6.3） |

### 6.2 判定

- **In-scope verdict：PASS。** 三处 in-scope HARD（H2/H3/H5）全部按批准 diff 闭环；无过度矫正；授权面内改名完整；无新增 HARD。N-1 为取证标注 SOFT，不阻断交付。
- **Global verdict：BLOCKED（全局未闭合）。** 残余阻塞（均为授权面外，非本轮缺陷）：
  1. **H1** — live GN-004 `prompt_ref` 载体（`words.md`）仪器名断链 → 影响 T1 按名/按路径加载。
  2. **H4** — 根 `AGENTS.md:109` 写权白名单指向两个不存在目录 → 授权表与真实权限面错位。
  3. **S-a** — 两份 GN-004 宪法副本仍 `E1-`（本次 rename 引入的断链）。
  4. **HISTORY** — 缺本次改名沿革行（append-only，超本期写面）。
  5. 可选同批（非阻断）：S-j（rules-1:69,76 授权追认）、S-b（rules-2:75,109 对齐）、S-k（双本 rules-4 差异登记）、N-1（pre_state_full 标注）。

### 6.3 残余精确 diff（供**单独授权后**的 follow-up patch）

```
# H1: .trae/documents/AC核文件/words.md
:149 `gn004-eurekaspec-review` -> `G3-gn004-eurekaspec-review`
:151 `gn004-eurekaspec-review` -> `G3-gn004-eurekaspec-review`
     `.eureka/skills/gn004-eurekaspec-review/SKILL.md`
  -> `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md`

# H4: 根 AGENTS.md:109
`.eureka/skills/kongming-spec-forge/**`、`.eureka/skills/gn004-eurekaspec-review/**`
 -> `.eureka/skills/X4-kongming-spec-forge/**`、`.eureka/skills/G3-gn004-eurekaspec-review/**`

# S-a: .eureka/agents/GN-004/prompt.md:149,151 与 .opencode/agents/GN-004/prompt.md:149,151
E1-gn004-eurekaspec-review -> G3-gn004-eurekaspec-review
`.eureka/skills/E1-gn004-eurekaspec-review/SKILL.md` -> `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md`

# HISTORY（.eureka/HISTORY.md，append-only，超本期写面）
+ 2026-11-07：E0-kongming-spec-forge -> X4-kongming-spec-forge；E1-gn004-eurekaspec-review -> G3-gn004-eurekaspec-review（四系归位）
```

> 说明：`words.md` 属 `.trae/documents/**`（§4.1 允许面）但为治理载体，改前须 rules-6 变更档 + 人类知悉；根 `AGENTS.md` 与 `.eureka/agents` 为人类/治理写权，须人类执行或显式授权；`.opencode/agents` 不在本期边界。全部改后须**完整重审**（重跑改名扫描覆盖根 AGENTS.md / `.trae/documents/AC核文件` / 两份 agents），不得只复核修正点。

---

## 附：本审查自身可证伪性

- 后续审查者按 §二 清单重读原文 + 复算 7 文件 SHA256（已与 `hash_evidence.md` 逐字一致），应得同一结论：S3 三处 / rules-4:54 = 批准 diff；授权面内改名完整；H1/H4/S-a/HISTORY 仍 stale。
- 若 `AGENTS.md:109` 或 `words.md:149` 或两份 agents 已被改，则对应 HARD 应转「已闭合」，本报告等级须相应下调，不得沿用。
- 本审查**未修改**任何 skill/rule/README/specs/agents 文件；唯一写入 = 本文件。
