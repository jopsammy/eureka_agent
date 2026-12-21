---
timestamp: "2026-11-07"
issue_id: "模块0-20261107-02"
status: "已完成"
related_files:
  - "D:/eureka_agent/.eureka/skills/X4-kongming-spec-forge/SKILL.md"
  - "D:/eureka_agent/.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md"
  - "D:/eureka_agent/.eureka/skills/S3-topology-based-module-splitting/SKILL.md"
  - "D:/eureka_agent/.eureka/rules/rules-1.md"
  - "D:/eureka_agent/.eureka/rules/rules-4.md"
  - "D:/eureka_agent/.eureka/README.md"
  - "D:/eureka_agent/.opencode/rules/rules-1.md"
affected_modules: ["模块0"]
---

# .eureka skill 改名与 GN-004 纪律/元污染全量审计

> 范围：`.eureka/skills/**`、`.eureka/rules/**`、`.eureka/README.md`、`.eureka/specs` active 引用、`.eureka/documents` 变更档；必要时 `.opencode/rules` active 名称引用。未改 `.trae` 规则/历史、未改 public/cherry/opencode 源码、未 git、未启 dev。
> 方法：反例/缺口审计（确定性文本纪律，**不套用完整 Popper's Sword**）+ 独立 GN-004 复核。理由：本轮对象是可逐行核对的确定性文本纪律，不是「内部不可观测、自我声明不可信」的异步对端，故不满足 Popper's Sword 的对端前提；改用「审计叶只读判定 + GN-004 独立复核」两源交叉。

## 第一章：问题分析

### 1.1 问题现象

1. 两个 eureka 规划/审查 skill 使用 `E0-` / `E1-` 前缀，与 eureka 编号体系（S/G/M/X 四系）不一致；README 预留 `G3-*`（规划审查仪器）与 `X3-*`（迁移工具）。
2. kongming（规划锻造）正文内侧存在「把 GN-004 审查写成具体 review skill 名」的元污染风险；正确逻辑应是「递交 GN-004 独立审查（T1），由 GN-004 侧自主点名审查仪器」。
3. 怀疑 `.eureka` skills 普遍存在「逻辑需要独立审查但纪律未覆盖」的缺口，或反向「全加 GN-004」的过度矫正。

### 1.2 影响范围

- 规划链：skill 名称与 GN-004 T1 仪器加载路径；元污染会让审查路由变成兄弟 skill 硬绑定。
- 纪律完整性：plan/spec/契约/闭合声明类产物若缺独立审查门，可能以自检/声明冒充闭合。
- 过度矫正：给只读/helper/单步 skill 强加 GN-004 会破坏其方法论（如 S5 多证据源闭合、S7 只读扫描）。

### 1.3 根因分析

- 历史 E 系列命名是临时编号（`.eureka/HISTORY.md:70`），未按四系归位。
- kongming 早期直接点名审查 skill，后续虽改为「GN-004 自行点名」，但历史文档与 agent 载体仍有旧名残留。
- 各阶段 skill 的 GN-004 覆盖不一致：S1-merging / S2 / S7-adapt 已有门，S3（独立调用面）漏门。

## 第二章：修复方案

### 2.1 改名（Wave 1）

- `E0-kongming-spec-forge` → `X4-kongming-spec-forge`（X 系 meta/tooling；X3 仍预留迁移工具）。
- `E1-gn004-eurekaspec-review` → `G3-gn004-eurekaspec-review`（README 预留的「规划审查仪器」）。
- 目录 + frontmatter `name` 同步；旧目录删除；active 引用更新（README / rules-1 / `.opencode/rules-1` / skill 内 refs）。
- kongming 去点名：正文/refs 不写 review skill 名，统一「递交 GN-004 / 由 GN-004 自行点名其审查仪器」。

### 2.2 审计（Wave 2，只读三叶并行）

- A：规划/流程类 10 skill；B：方法/元/治理类 10 skill；C：rules-0..8 + README + specs + agents（只读）。
- 判据 A：产物是否 plan/spec/contract/闭合声明/不可逆或高成本结论，且 skill 自身逻辑要求独立审查/人类批准，而纪律未覆盖（rules 已覆盖则不重复）。
- 判据 B：是否把具体 sibling skill/instrument 写成必经路由、复制其内部程序、或把「GN-004 审查」写成具体 review skill 名。
- 严重度 clear / possible / no；只修 clear；只读/helper/单步 skill **不加门**。

### 2.3 复核与修复（Wave 3/4）

- 三份审计交独立 GN-004（T3 交付审查，非 T1 spec 审查）复核。
- 只修 GN-004 确认的 clear gap / clear pollution；修后 final GN-004 复核 diff。

### 2.4 替代方案与否决理由

- 全套 Popper's Sword：**否决**。对端是确定性文本，不是不可观测机制；审计叶只读 + GN-004 两源已足够，全套会过度工程化。
- 全量给所有 skill 加 GN-004：**否决**。会破坏 S5（多证据源按缺口升配）、S7-scanning（只读）、S0（输入级）等设计，属过度矫正。
- 保留 E0/E1 旧目录做别名：**否决**。人类明确「旧目录删除；active 引用更新」；别名会制造双源。

## 第三章：实现步骤

- [x] Wave 1：改名两目录 + frontmatter `name` + 标题 + refs；README 清单/预留；rules-1（`.eureka` + `.opencode`）active 名。
- [x] Wave 1 验证：active 旧名 0（正则排除 X4-/G3- 前缀）；历史旧名清单登记。
- [x] Wave 2：三审计叶并行（只读），证据落 `test_reports/eureka_skill_audit_20261104/audit/`。
- [x] Wave 3：GN-004 独立复核，HARD=5 / SOFT=11，写 `gn004/wave3_review.md`。
- [x] Wave 4：修 H2（S3 三处）+ H3（rules-4:54，按 GN-004 去掉 §C 指针）。
- [x] 修订审计结论：`audit/GN004_addendum.md`（含超授权残余精确 diff）。
- [x] 写本变更档 + hash evidence + `.trae/documents` 改名引用档。
- [x] Final GN-004 复核修复 diff（in-scope PASS；2026-11-07 授权收尾后 global active 旧名 0）。

## 第四章：预期效果

- 两个 skill 以新名活跃，旧目录不存在；active 旧名 0（含授权收尾）。
- kongming 不再点名 review skill；GN-004 侧自主点名 G3。
- S3 与兄弟规划件对齐：Action Flow / Closure / State 均有 GN-004 闭门。
- rules-4 契约变更路由与 rules-0:421 / rules-5:240 一致（governance_submit→Geass / G1），消除双路由。
- 未给只读/helper/单步 skill 加门（无过度矫正）。

## 第五章：执行结果

### 5.1 改名映射

| 旧 | 新 |
|---|---|
| `.eureka/skills/E0-kongming-spec-forge` | `.eureka/skills/X4-kongming-spec-forge` |
| `.eureka/skills/E1-gn004-eurekaspec-review` | `.eureka/skills/G3-gn004-eurekaspec-review` |

- frontmatter `name`、标题、内部 refs 同步；kongming 正文/refs 不含 review skill 名。
- active 引用更新：`.eureka/README.md`（清单/20 件/预留）、`.eureka/rules/rules-1.md`、`.opencode/rules/rules-1.md`。
- active 旧名 0（验证：Python 正则在 skills/README/rules 中排除 `X4-`/`G3-` 前缀后 0 命中）。
- 历史旧名保留：`.eureka/HISTORY.md:36,58,69,70`；`.eureka/documents/` 两份 2026-11-04 变更档。

### 5.2 审计矩阵摘要（20 skill + 9 rules 全覆盖）

| 审计 | 范围 | A 维（缺口） | B 维（元污染） |
|---|---|---|---|
| A | 规划/流程 10 skill | clear=1（S3）/ possible=0 / no=9 | clear=0 / possible=3（S2→G1、S5→T1、S7-adapt→G1） |
| B | 方法/元/治理 10 skill | clear=0 / possible=1（G2）/ no=9 | clear=0 / possible=0 / 合法 10 |
| C | rules-0..8 + README + specs + agents | clear=0 / possible观察=1（checklist CP2）/ no=其余 | clear=1（rules-4:54）/ possible≈4 / 合法其余 |
| GN-004 | 三审计复核 | HARD=5 / SOFT=11 | 过度矫正 2 项纠偏 |

### 5.3 修复清单（只列 clear / HARD 且本次授权内）

1. **S3-topology-based-module-splitting（缺 GN-004 闭门，H2）** — 三处镜像 S1-merging：
   - Action Flow 新增第 7 步 GN-004 独立审查；原第 7 步 todowrite 顺延为第 8 步。
   - State `已闭合` 追加「且已通过 GN-004 审查（无硬阻断）」。
   - Closure Signals 新增「已发起 GN-004 审查并闭环……无硬阻断」。
   - 未改 `validation_record_format` / `hc3_handoff` / `gn004_touchpoints` boilerplate（防过度矫正）。
2. **rules-4.md:54（契约变更路由污染，H3）** — 由「契约变更必须走 S7-adapting-contract-changes 流程」改为：
   > 契约变更必须走治理正途（`governance_submit` contract 型 → Geass，必经人类裁决；契约工艺按点名 skill `G1-geass-contract-forge`），不得直接编辑 public/ 文件。
   - **未按初版建议指 `G1 §C`**：§C 只覆盖「变更后适配编排」，不是「变更执行工艺」；改指 G1 整册，与 rules-0:421 同句口径。
3. **H5 留痕** — 本变更档 + `test_reports/eureka_skill_audit_20261104/**`（审计表、GN-004 结论、hash、rename 验证）。

### 5.4 未修项（possible / 明确不修及理由）

| 项 | 级别 | 不修理由 |
|---|---|---|
| S2→G1（:13,30） | possible | 投影标注 + 显式「不替代声明」；属能力承载点，删改牵动合册治理 |
| S5→T1（:70） | possible→**no** | GN-004 复核：原文只说「GN-004 T1」，未写 skill 名；审计计级偏高 |
| S7-adapt→G1（:15） | possible | 同 S2，投影标注/合册治理，单点删除代价高于收益 |
| G2 无 GN-004 | possible | G2:56 显式把 AGENTS.md 划出 GN-004 域；§C 人类批准 + §D 稽核已覆盖 |
| rules-2:75,109 | possible | 同句已含「由 Geass 承接」，方向与 rules-0 一致；与 rules-4 同批对齐属后续 |
| rules-0:25→S5 | possible | S5 是该纪律方法论正本，属合法 cross-contract |
| rules-1:69 G3 硬编 | possible | 阶段→skill 映射清单；GN-004 仍自行点名；无行为危害 |
| rules-6:124-166 伪代码 | possible | 作为 GN-004 rubric 规格消费，非取代 GN-004 |
| checklist CP2 未显式 T3 | possible | 已由 spec.md §九 + checklist §七实质覆盖，追加会重复 |
| eureka-migration 状态标签 | possible | 与 README 已落地标签矛盾，非紧急；不影响 20 计数 |
| 根 AGENTS.md:109 / words.md / agents E1 | HARD（已收尾） | 见 5.5（2026-11-07 已修） |

### 5.5 超授权残余（原）→ 2026-11-07 人类授权收尾

> 2026-11-07 人类追加授权「把改名闭环，不只 `.eureka`」：下列 active 引用已按精确 diff 修复；历史正文不改。

| ID | 位置 | 原问题 | 处置（2026-11-07） |
|---|---|---|---|
| H1 | `.trae/documents/AC核文件/words.md:149,151` | live GN-004 prompt（module5 config `prompt_ref`）用 bare `gn004-eurekaspec-review`，Read 路径不存在。**改名前置既有 stale**（旧目录 `E1-`） | **已修**：bare → `G3-gn004-eurekaspec-review`；路径 → `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md` |
| H4 | 根 `AGENTS.md:109` | 白名单写 bare `kongming-spec-forge` / `gn004-eurekaspec-review`（两目录均不存在）。**改名前置既有 stale**（旧目录 `E0-`/`E1-`） | **已修**：→ `X4-kongming-spec-forge` / `G3-gn004-eurekaspec-review` |
| S-a | `.eureka/agents/GN-004/prompt.md:149,151`；`.opencode/agents/GN-004/prompt.md:149,151` | GN-004 宪法自名仪器仍为 `E1-` | **已修**：`E1-` → `G3-`；路径同步 |
| S-j | `.eureka/rules/rules-1.md:69,76` | 落在 AGENTS §4.1.1 例外①授权段外，需追认 | **已追认**（本轮改名闭环授权） |
| — | `.eureka/HISTORY.md` | 缺本次改名沿革行 | **已追加**：2026-11-04 E 系列→四系归位行（append-only，旧行未改） |

> 说明：H1/H4 是**改名之前就已存在**的 bare 旧名（旧目录带 E0-/E1-，bare 名从未匹配）；S-a 是本次改名引入。四者均已按 active 引用修复；历史正文（`.trae/documents` 旧档、HISTORY 旧行）保留不重写。收尾后 active 面旧名 grep = 0（见 §5.8）。

### 5.6 任务台账（actual task_id）

| 节点 | subagent_type | task_id | 状态 |
|---|---|---|---|
| Audit A（规划 10 skill） | general | `ses_e4d50e7bdffeH8Fi42eo155pEB` | 已完成（只读） |
| Audit B（方法/元/治理 10 skill） | general | `ses_e4d50dc3fffe2gVMvR7AxcnjTx` | 已完成（只读） |
| Audit C（rules/README/specs） | general | `ses_e4d50cc9bffer8jGtMvihp00S1` | 已完成（只读） |
| GN-004 Wave 3 复核 | GN-004 | `ses_e4d4dc4d8ffekUrKuu6BUUL6Qs` | BLOCKED（HARD=5/SOFT=11） |
| Final GN-004 复核 | GN-004 | `ses_e4d461d94ffeCjUTviFof7v6fw` | in-scope PASS；收尾后 global active 旧名 0 |

### 5.7 串并行说明

- **Wave 1 先做**：改名是 Wave 2 读新名的前提，串行。
- **Wave 2 三叶并行**：A/B/C 写面互不相交（各自独立证据文件），只读，无共享写面；并行最大化进度。
- **Wave 3 串行**：GN-004 必须读三份审计汇总后判定。
- **Wave 4 串行/组级最小编辑**：两处 clear 分属不同文件（S3 / rules-4），但改动小且需与 GN-004 批准 diff 逐字对齐，由组级层最小编辑，避免并行写冲突。
- **Wave 5 收尾（2026-11-07 授权）**：H1/H4/S-a/HISTORY 串行最小改（4 文件），不改历史正文；收尾后全局 active grep。

### 5.8 收尾验证与 hash（2026-11-07）

**active 旧名 grep（收尾后）**：`.eureka` / `.opencode` / 根 `AGENTS.md` / `.trae/documents/AC核文件/words.md` 的 active 面，`E0-kongming` / `E1-gn004` / bare `kongming-spec-forge` / bare `gn004-eurekaspec-review` 命中 = **0**（历史 `.eureka/documents` 旧档与 `.eureka/HISTORY.md` 旧行保留，见 §5.9）。

**收尾改动文件 hash（SHA256，改后）**：见 `test_reports/eureka_skill_audit_20261104/rename/closeout_hashes.md`。

**HISTORY 追加行**：`.eureka/HISTORY.md:71`（2026-11-04 E 系列 → 四系归位 · 收尾 2026-11-07）；旧行 1–70 未改（append-only）。

## 第六章：验收与合规

- [x] 改名：两 skill 目录/`name` 新；旧目录删除；active 旧名 0（全 active 面）；历史旧名清单在案。
- [x] kongming（X4）正文/refs 无 review skill 点名；统一「递交 GN-004 / GN-004 自主点名」。
- [x] 审计覆盖：20 skill + 9 rules 全覆盖；每项 clear/possible/no；元污染表在案。
- [x] GN-004 复核 task_id 在案；修复按批准 diff；纠正 §C 过度矫正。
- [x] 修复清单只列 clear/HARD；possible 不修及理由在案；未给只读/helper/单步加门。
- [x] 证据落点：`test_reports/eureka_skill_audit_20261104/**`。
- [x] 全局无 stale（active 面旧名 0，含 2026-11-07 授权收尾 H1/H4/S-a/HISTORY）。

## 第七章：残余与风险

1. ~~超授权 stale（H1/H4/S-a）~~：**已于 2026-11-07 人类授权后修复**（words.md / 根 AGENTS.md / 两个 agents prompt 均改为 G3/X4）。
2. ~~`.eureka/HISTORY.md` 未更新~~：**已 append-only 追加 2026-11-04 改名沿革行**；旧行未改。
3. **rules-2 未同批对齐**：rules-2:75,109 的 S7 措辞仍与 rules-4:54 旧措辞同向，属 possible，未修。
4. **eureka-migration 状态标签矛盾**：README:23 已落地 vs README:27/rules-1:77「未落地/X3 预留」，possible，未修。
5. **未跑运行期测试**：本次只做确定性文本审计；「改名后 G3 可按名加载」为结构推断（目录名与 `name` 一致），未做 T1 冒烟；如需运行期实证，走 F40 适配器单独执行。

### 5.9 历史旧名保留清单（不改写）

- `.eureka/HISTORY.md:36,58,69,70`（历史中枢旧行；新增行 :71 为本次沿革）。
- `.eureka/documents/20261104_模块0_eureka-skill召回与G0改名.md`、`20261104_模块0_kongming-eurekaspec审查与召回.md`（历史变更档旧名）。
- `.trae/documents/` 其它历史档中如涉旧名，保留。
