# f31 · A-05 `.trae` + `.opencode` 落位审计（loc_A05_spec_rule.md）

> **锚位**：f31 支线（架构审计与清理）Route A 工作包 **A-05「`.trae`+`.opencode` 落位审计」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §三` A-05 行独立闭合判据（「当对账 `.trae/**`+`.opencode/**`，应核对 `rules` 双本（9 对）/`skills`/`specs`/`documents` 落位与形态及 `AGENTS.md §4.3` 锚点体系，偏差逐条登记」）；`tasks.md §3.1` 通道 A；`checklist.md §二` A-05 行；`loc_audit_base.md`（域5 节 + §二 判定口径与 §2.4 字段 + §一 规则4「f23 第二对照物」）。
> **第二对照物（f23，不重判）**：`closure_20261017.md` / `renumber_map.md` / `landing_changeset.md` / `rules_diff_ledger.md` / `redirect_20261016.md` / `verdict_S-16.md` / `verdict_S-18.md`——rules/skills 对象**对账「实际 vs f23 判定」**，不重做落位/退役判定。
> **基准指纹复核（2026-10-17）**：`.trae/specs/工程目录拓扑.md` SHA256 = `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C` = A-00 §3.1 冻结值（**MATCH**；不符即触发重开条件）。
> **纪律**：只读审计（I1/I3——审计期未写 `.trae/**`、`.opencode/**` 任何对象）；判定挂依据行 + 实体证据（I6）；A 路只登记不定性，意图裁定归 C-01（loc_audit_base §2.3-3）。本册用「当前不可判定」「待裁」表述未闭合态（保持全局占位词扫描零命中，机制见 §十一）。
> **撰写时间**：2026-10-17（T1）；执行者：f31·B1·A-05 委派 subagent（只读 `.trae/**`+`.opencode/**`；只写本册 + `test_reports/f31/vb-a/a05/`）。

---

## 一、审计范围与口径

- **范围（域5）**：`.trae/**` + `.opencode/**`（loc_audit_base §一 域5 行；域间归属以其为唯一口径，跨域关联归 C-01 去重）。
- **对账单位**（loc_audit_base 域5 原文口径）：rules 双本逐对标 + skills 清单 + specs/documents 顶层结构 + `.opencode` 形态（agents/tool/opencode.json）。
- **计数基准（T0 → T1）**：rules 9+9（不变）；skills 29（`.opencode`）/27（`.trae`）（不变）；specs 43→**44**；documents 642→**647**（顶层计数，不深展；漂移归因见 §二）。
- **判定三级**：合规 / 偏差 / 违例（定义与边界见 loc_audit_base §二-2.2/2.3）；证据不足 → `当前不可判定`（三值纪律）。
- **f23 第二对照物口径**：rules/skills/.eureka 相关对象以 f23 判定为对照（loc_audit_base §一 规则4 + §二 前置 6）；**只对账、不重判**；f23 判定未覆盖的差异按实登记（§六/§十）。

## 二、T0 → T1 计数与漂移对账

| 对象 | T0（A-00，17:06） | T1（本册） | 漂移归因（证据） |
|---|---|---|---|
| `.trae` 顶层 | 6 | 6 | — |
| `.opencode` 顶层 | 9 | 9 | — |
| rules 双本 | 9+9 | 9+9 | — |
| skills | 29 / 27 | 29 / 27 | — |
| specs | 43 | **44** | +1 = `f32-guidance-reconciliation/`（T0 后 17:15 创建；一级事故整改支线，AGENTS §六）——**已完全解释** |
| documents | 642 | **647** | +5 = 同日多批在产写入；其中 4 件为 T0 后**新建**档（在案：`规则载体误导一级事故`（17:14）/ `f27WP-D终止与上级留言`（17:25）/ `S5W1波次启动`（19:09）/ `f32传染源清除`（20:20））；余量未见直接证据（或含移入/计数口径差）——**清单级观测登记**（不逐件判；性质归 C-01 如需精确对账） |

注：上表漂移均为观测登记（§十 O-01）。specs +1 与 documents +5 均为同日活跃支线写入语境（f24/f27/f30/f31/f32 多批并行）。

## 三、`.trae` 顶层逐项登记（TR-1 .. TR-6）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| TR-1 | `AC范式架构pipeline/` | 无现行基准条款（AGENTS §4.1 白名单未含；§4.3 未列） | 19 项；含自述说明文档 / 自辖 `AGENTS.md` / `current-note.md` / `README.md` / 脚本 / `config/` / `interfaces/` / `modules/` / `report_v1.md`；部署留痕 = `documents/部署进度-note.md`（2026-08-02 脚本部署「Pipeline 目录树」） | **偏差** | E1 枚举 + tree 回执（19 entries）+ `provenance_grep.txt` | 历史部署子系统（Trae 时代整装目录）；性质与去留归 C-01（§十 D-02） |
| TR-2 | `documents/` | AGENTS §4.3（变更与过程留痕锚点；第四级工艺锚点族/理论存档落点见 §八） | 647 项（files 636 + dirs 11）；今日在产写入活跃（6 档修改、4 新建） | 合规 | E5 + documents_form | 计数漂移见 §二（+5，部分归因）；清单级不逐件判 |
| TR-3 | `rules/` | AGENTS §3.1（`.trae/rules/` = 原始 Trae 时代副本，历史对照）；f23 RG-1/Q1 期模型背景 | 9 本（`rules-0..8.md`）；9/9 sha == f23 B1 登记值；mtime = 2026-10-15 12:43:02（f23 登记后未变） | 合规 | E3 + mtime 复算 | 逐对登记见 §五（RP-0..RP-8） |
| TR-4 | `skills/` | AGENTS §3.1 / §4.3；f23（S-16/S-18 对照面） | 27 目录，各含 `SKILL.md`（缺件 0） | 合规 | E4 + 形态核验 | 与 `.opencode/skills` 差异见 §六（SD-1/SD-2） |
| TR-5 | `specs/` | AGENTS §4.3（spec 锚点唯一落点） | 44 项（41 目录 + 3 文件；其中 4 个空壳目录） | 合规 | E2 枚举 | 逐条登记见 §七（SP-01..SP-44）；空壳项判偏差、见 D-01 |
| TR-6 | `tmp_leveldb/` | 无现行基准条款 | 7 项（`gn004_*.log` ×6 + `node_modules/`） | **偏差** | E1 枚举 + tree（7 entries）+ `provenance_grep.txt`（锚点净化升级档 OV-9 曾以之为示例级默认） | 生成物/工作残留（L1 典型形态）；去留归 C-01（§十 D-03） |

## 四、`.opencode` 顶层逐项登记（OC-1 .. OC-9）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| OC-1 | `.gitignore` | 运行时形态 | 63 B | 合规 | E1 枚举 | — |
| OC-2 | `agents/` | 运行时形态（T0 即 0 项） | 0 项（空目录） | 合规 | E1 枚举 | 形态在册（治理 agent 面在 `.eureka/agents/` 与 `modules/*/agent_config/`；此处空目录不构成缺件） |
| OC-3 | `node_modules/` | 基建（随宿主登记，不逐文件对账；loc_audit_base §二-1 规则1） | 28 顶层项 | 合规 | E1 枚举 | 基建登记 |
| OC-4 | `opencode.json` | AGENTS §3.1（激活面声明）；f23 RG-1（背景事实：`instructions=[".opencode/rules/*.md"]`） | 95 B；JSON 可解析；keys = [`$schema`, `instructions`] | 合规 | E6（可解析性回执） | — |
| OC-5 | `package.json` | 运行时形态 / 基建 | 65 B；JSON 可解析；keys = [`dependencies`] | 合规 | E6 | — |
| OC-6 | `package-lock.json` | 基建 | 14760 B | 合规 | E1 枚举 | — |
| OC-7 | `rules/` | AGENTS §3.1（开发侧实际加载面） | 9 本（`rules-0..8.md`）；2026-10-17 f32 晚轮更新（§五逐对登记 + §十一回执） | 合规 | E3 + mtime 复算 | 逐对登记见 §五 |
| OC-8 | `skills/` | AGENTS §3.1（按需加载）；f23 判定面 | 29 目录，各含 `SKILL.md`（缺件 0） | 合规 | E4 + 形态核验 | 差异见 §六 |
| OC-9 | `tool/` | 运行时形态（自定义工具扫描面） | 4 件：`governance_query.ts`(3222 B) / `governance_submit.ts`(7405 B) / `probe_log_proj.ts`(955 B) / `proj_tool_probe.ts`(794 B) | 合规 | E1 枚举 + tree | governance 双工具 + 探针双工具（形态登记） |

## 五、rules 双本逐对登记（RP-0 .. RP-8）

> **双本性质**：`.trae` 侧 = trae 环境原生词汇版（AGENTS §3.1 现行口径 = 原始 Trae 时代副本、历史对照）；`.opencode` 侧 = opencode 适配版/运行时活性面。**平台词表映射**（`AskUserQuestion`→`question` 等）为 f23 登记的设计内差异（rules_diff_ledger §头注）。
> **对账方法**：sha256 + 字节 + 行数逐对复核（E3）；双本差异用 unified diff 统计（n=1；块数 = `@@` 计数，为**有界统计口径**，与 git diff 块数可不逐一同值）；**与 f23 B1 登记册（rules_diff_ledger §二/§六）逐对对照**；f23 登记后变更引 §十一 归因证据链（redirect → f32 晚轮）。
> **关键事实（T1）**：**9/9 `.trae` 侧 sha == f23 B1 登记值**（自 2026-10-15 12:43:02 后未变——mtime 证据）；**9/9 `.opencode` 侧 sha ≠ f23 B1 登记值**（全部由 2026-10-17 f32 晚轮更新覆盖：v6 元污染清除 + rules-0/7 canonical 补丁 + 二次更正；对比档 `opc_post_register_diffs.txt`）。

| ID | 对象 | 基准依据 | 实际观测（trae | opc；sha 前 16） | 判定 | 证据 | 备注（差异归因） |
|---|---|---|---|---|---|---|---|
| RP-0 | `rules-0.md` | AGENTS §3.1 + f23 rules_diff_ledger §二行1/§3.1（DIFF 27 块 = 映射 26 + 语义 1） | trae `01A9ADFCB6EB5DD1`（26549 B/477 行，== f23 登记）｜opc `AFBB619D0B4419A4`（28526 B/475 行，≠ f23 登记 `3145F7F47868F4`）；双本 diff 36 块（+69/−71）；探针：MAX_PARALLEL 3/2、解锁 0/2、`assert len(tasks)` 1/0、AskUserQuestion 13/0、parallel-sub-agent 5/1 | 合规 | E3 + `pair_diff_dump.txt` + `opc_post_register_diffs.txt` + `evidence_a05.json` | f23 登记差异（映射 26 块 + 语义 1 处「§四-4 并行上限」）＋ R-01 拟 trae 侧对齐——后由 redirect（开发侧零改动）承接为**不触**（trae 留旧态；f23 已登记语义差异点）＋ opc 侧 f32 晚轮（§8.1 canonical 补注 + 种子句就地替换 + v6 元污染清除；传染源清除档 §五/§六）——差异全部归因 |
| RP-1 | `rules-1.md` | 同上 §二行2/§3.2（DIFF 1 块，工具名映射） | trae `30F74BB329195861`（2756 B/42 行，== 登记）｜opc `F043AC392C2AE0D0`（2781 B/42 行，≠ 登记）；diff 3 块（+3/−3） | 合规 | 同上 | f23 登记映射块 ＋ opc 侧 v6 清除（描述/标题） |
| RP-2 | `rules-2.md` | 同上 §二行3（SAME，字节全同） | trae `3D90CD16DBB8B9DC`（2479 B/59 行，== 登记）｜opc `B361E9C350506248`（2528 B/59 行，≠ 登记）；diff 2 块（+2/−2） | 合规 | 同上 | f23 登记 SAME → 现差异**全部**来自 opc 侧 v6 元污染清除（描述/标题；内容层零改） |
| RP-3 | `rules-3.md` | 同上 §二行4（SAME） | trae `658870F14AD9C505`（4823 B/128 行，== 登记）｜opc `372CF666FB74D36B`（4916 B/128 行，≠ 登记）；diff 5 块（+5/−5） | 合规 | 同上 | opc 侧 v6 清除（描述/标题/「(v6新增)」×2/表头「v6 Skill」） |
| RP-4 | `rules-4.md` | 同上 §二行5（SAME） | trae `718E0B1CA755928B`（6144 B/96 行，== 登记）｜opc `68EE0A80554409E1`（6191 B/95 行，≠ 登记）；diff 3 块（+2/−3） | 合规 | 同上 | opc 侧 v6 清除（描述/标题 + 移除「继承自」注 1 行） |
| RP-5 | `rules-5.md` | 同上 §二行6/§3.3（DIFF 3 块，3×工具名映射） | trae `36B78A232D3DBFE1`（9201 B/168 行，== 登记）｜opc `22F281CCA7D7BF4F`（9299 B/167 行，≠ 登记）；diff 6 块（+5/−6） | 合规 | 同上 | f23 登记映射块 ＋ opc 侧 v6 清除（含移除「继承自」注） |
| RP-6 | `rules-6.md` | 同上 §二行7（SAME）+ 表 C #17（R-07 可选 micro-fix） | trae `7D3DC8AA71A5AB8F`（7691 B/185 行，== 登记）｜opc `8C567179C15A161E`（7775 B/183 行，≠ 登记）；diff 5 块（+3/−5）；探针：`rubic` 1/1、`rubric` 0/0 | 合规 | 同上 | opc 侧 v6 清除（描述/标题 + 移除「继承自」×2 + 「（v6 新增）」部分）；**R-07 可选 micro-fix（`rubic`→`rubric`）未采纳**——两侧 `rubic` 各仍 1 处，与 f23 3B「已于闭合、预案留档不做」一致 |
| RP-7 | `rules-7.md` | 同上 §二行8/§3.4（DIFF 17 块，全篇平台机制适配） | trae `DAADFBA88BFC78FC`（7503 B/226 行，== 登记）｜opc `F48433B939E7B4BA`（10478 B/240 行，≠ 登记）；diff 19 块（+91/−77） | 合规 | 同上 | f23 登记 17 块平台适配（三类→两类 subagent、`Agent ID`+`resume`→`task_id` 全套）＋ opc 侧 f32 P1 追加 §八 K1–K10（含 2026-10-17 晚二次更正：可在自身委派范围内自行发起并闭环 / 深度自定、不设上限）＋ v6 清除 |
| RP-8 | `rules-8.md` | 同上 §二行9（SAME） | trae `EF92DF10E3370C12`（20440 B/276 行，== 登记）｜opc `256F11967FC92748`（20730 B/276 行，≠ 登记）；diff 3 块（+9/−8） | 合规 | 同上 | opc 侧 v6 清除（「AC v6 本体」→「既有规则体系」等 3 处） |

> **汇总**：9 对标全部逐条登记、无漏；判 L2（违例）= 0。双本当前为「历史副本（trae）vs 活性面（opc）」形态，**非逐字节镜像**——RG-1 期「同文镜像（C 模型）」为历史背景表述；现行操作口径 = redirect（2026-10-16，开发侧零改动）+ AGENTS §3.1（`.trae/rules` = 历史对照）→ 本册按现行口径判合规；表述层张力登记 §十 O-03（归 C-01 知悉，本册不裁）。

## 六、skills 对账（SD-1 / SD-2 + .eureka 第二对照核验）

### 6.1 计数与清单

- `.opencode/skills` = **29**（目录，各含 `SKILL.md`）；`.trae/skills` = **27**（同）；交集 27；差集：`.opencode` 独有 = {`cross-branch-coordination`, `trae-to-opencode-migration`}；`.trae` 独有 = ∅（E4 复核）。
- 两差异对象与 f23 判定对照如下（**f23 判定书覆盖面**：S-16 = verdict_index 行47 / landing_changeset #5+#6；S-18 = verdict_S-18 全篇；两者均载「无 trae 源」——`Test-Path .trae/skills/<name>` = False 实测口径）。

### 6.2 差异逐项登记

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| SD-1 | `.opencode/skills/cross-branch-coordination/`（仅 opencode 侧） | f23 S-16（D1 + **必需 micro-fix**：description 合规压缩 1311→1009；「闭合必需（不落地则 scan RED 持续）」；落地挂 V-f23-4）+ redirect（原编排废止/开发侧零改动）+ AGENTS §4.15（本对象被规则指定执行） | `SKILL.md` sha256 = `2E8B49AA66503BA3573AB64B326DBF92C8FE7A8A7F706930F6092DB4B8A2C700`（**== f23 landing 表快照值 `2E8B49AA…A2C700`**）；description 长度 **1311**（未压缩）；`HISTORY.md` 在位、未追加；`port_check.py scan` 实测 = **RED（1 hard：description 1311 > 1024）** | **偏差** | E4 + spot（`evidence_a05.json`）+ `port_check_cross_branch.txt`（a05） | 成因可归因 = redirect「原编排（含 `.opencode/skills` 批）逐项废止 + 开发侧零改动」→ 该落地项不执行；**S-16 落地项的逐项处置句未见**（对账张力）——是否补落或正式登记不施行 → 归 C-01/上级（§十 D-04） |
| SD-2 | `.opencode/skills/trae-to-opencode-migration/`（仅 opencode 侧） | f23 S-18（D1 零写保留；升级判定 + `eureka-migration` 前瞻登记；B1/B2 固定路径保护：**在 f23 存续期不得改名/移动/删除**）+ 传染源清除档 §六 | 6 文件；**5/6 sha == S-18 基线**（`SKILL.md` `718AF7C9…E819B84C` / `skill-canvas.md` / `update-mode-protocol.md` / `scripts/port_check.py` / `evals/trigger-evals.json` 全等——零写主体保持）；`references/mapping-table.md` **2026-10-17 22:19:09 被修改**（≠ 基线 `D5E31F82…5A3B7A`）；无预像可寻（f32 `snapshots/p0b/` 为空目录 + 全库检索无匹配） | 合规（主体零写保持；B1 禁项未触）＋附注 | E4 + spot + `f23_S16_refs.txt` | mapping-table 修改可归入传染源清除档 §六「二次更正（全部 skill 相关句）」（对齐「可在自身委派」——文件内 1 处；**未点名到文件级**）；B1 禁项（改名/移动/删除）未触；如需文件级逐条覆盖核对 → C-01（§十 O-02） |

### 6.3 `.eureka` 第二对照核验（f23 落位面；详域归 A-06/域6）

| 项 | f23 判定口径 | 实际观测（T1） | 对账结论 |
|---|---|---|---|
| `.eureka/skills` | 闭合登记：「落位 16 件〔现 14 活性 + 2 融合归档，另 S4 于 E5c 吸收归档 → archive 共 3〕」 | **13 活性**（S2/S3/S5/S7×2/G1/G2/M1/M2/M3/M4/X1/X2）＋ **3 归档**（`S4-safe-file-writing` / `s0201-generating-global-contracts` / `s0301-generating-agent-rules`）= 16 总量 | **一致**（终态解读：S4 吸收后 = 13 活性 + 3 归档 = 16）；「14 活性」为 E5c 吸收前图景——数字-措辞口径观察（物件无差） |
| `.eureka/rules` | f23 落点「rules 9 本」 | 9 本（`rules-0..8.md`） | 一致 |
| `.eureka/archive` | 归档区（S4 吸收 + 2 融合归档） | `archive/skills/` = 3 件 | 一致 |

## 七、specs 对账（逐条登记 SP-01 .. SP-44）

> **全列表**：44 项 = 41 目录 + 3 文件；**空壳目录 4**（SP-16/17/20/22，判偏差）；**双目录族 4 对**（f23/f24/f25/f26 各 ×2 = 一活一空壳）；族级依据 = AGENTS §4.3（spec 三/四件套任务级锚点唯一落点）。计数漂移 +1（f32，已解释）见 §二。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| SP-01 | `converge-s3a-runtime/` | §4.3 | 3 项目录族 | 合规 | E2 枚举 | S3a 收敛 task 族（保留） |
| SP-02 | `converge-s45-render-alignment/` | §4.3 | 3 项 | 合规 | E2 | S4.5 收敛 task 族（保留） |
| SP-03 | `converge-s45-unified/` | §4.3 | 3 项 | 合规 | E2 | S4.5 统一闭合 task 族（保留） |
| SP-04 | `f10-website-progress-tree/` | §4.3 | 1 项 | 合规 | E2 | 支线 spec 族 |
| SP-05 | `f12-anchor-system/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-06 | `f13-infra-sweep/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-07 | `f14-session-abstraction/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-08 | `f16-human-viewpoint-livetest/` | §4.3 | 4 项 | 合规 | E2 | 支线 spec 族 |
| SP-09 | `f17-core-render-consistency/` | §4.3 | 4 项 | 合规 | E2 | 支线 spec 族 |
| SP-10 | `f18-delegation-area-presentation/` | §4.3 | 4 项 | 合规 | E2 | 支线 spec 族 |
| SP-11 | `f19-delegation-state-lifecycle/` | §4.3 | 5 项 | 合规 | E2 | 支线 spec 族 |
| SP-12 | `f20-abort-and-subagent-tooling/` | §4.3 | 5 项 | 合规 | E2 | 支线 spec 族 |
| SP-13 | `f21-ide-workbench/` | §4.3 | 4 项 | 合规 | E2 | 支线 spec 族 |
| SP-14 | `f22-cross-branch-coordination/` | §4.3 | 4 项 | 合规 | E2 | 支线 spec 族（协同纪律源头） |
| SP-15 | `f23-ac-paradigm-migration/` | §4.3 | 6 项（四锚 + ledger + note） | 合规 | E2 | f23 已闭合族（第二对照物来源） |
| SP-16 | `f23-rules-reconciliation/` | f24 coordination_boundary §二 + current-note ④（「旧试点空目录」登记） | **0 项（空壳）** | **偏差** | E2 + tree（0 entries） | 双目录族之空壳；内容已并入 `f23-ac-paradigm-migration/`；处置随波次/清理批 → C-01/C-02（§十 D-01） |
| SP-17 | `f24-ac-skill-alignment/` | verdict_S-07（「目录当前为空：无现行接口」）+ 上引登记 | **0 项（空壳）** | **偏差** | E2 + tree | 同上（历史立项残留；处置随 f24 波次或清理批） |
| SP-18 | `f24-dual-channel-suite/` | §4.3 | 6 项 | 合规 | E2 | 双目录族之活族（W1 在产） |
| SP-19 | `f25-eureka-planning-system/` | §4.3 | 5 项 | 合规 | E2 | 双目录族之活族 |
| SP-20 | `f25-prompt-methodology-unify/` | f24 coordination_boundary §二 登记 | **0 项（空壳）** | **偏差** | E2 + tree | 内容已并入现行支线；→ C-01/C-02 |
| SP-21 | `f26-mode-switch-system/` | §4.3 | 5 项 | 合规 | E2 | 双目录族之活族 |
| SP-22 | `f26-s-cluster-generalization/` | f24 coordination_boundary §二 登记 | **0 项（空壳）** | **偏差** | E2 + tree | 内容已并入现行支线；→ C-01/C-02 |
| SP-23 | `f27-agent-cluster-tree/` | §4.3 | 6 项 | 合规 | E2 | W1 在产族 |
| SP-24 | `f28-capability-fusion/` | §4.3 | 5 项 | 合规 | E2 | 支线 spec 族 |
| SP-25 | `f29-runtime-config/` | §4.3 | 5 项 | 合规 | E2 | 支线 spec 族 |
| SP-26 | `f30-brand-presentation/` | §4.3 | 5 项 | 合规 | E2 | W1 在产族 |
| SP-27 | `f31-architecture-audit/` | §4.3 | 6 项 | 合规 | E2 | 本支线族 |
| SP-28 | `f32-guidance-reconciliation/` | AGENTS §六（一级事故整改支线）+ §4.3 | 6 项 | 合规 | E2 + ctime（17:15） | **T0 后创建**；specs 43→44 之 +1 |
| SP-29 | `f7-watcher-optimization/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-30 | `f8-delegation-presentation/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-31 | `f9-blackbox/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-32 | `popper-sword/` | §4.3 | 4 项 | 合规 | E2 | 方法系技能开发 spec 族 |
| SP-33 | `s0-preparation/` | §4.3 | 3 项 | 合规 | E2 | 阶段史 spec 族（回溯用） |
| SP-34 | `s1-activation/` | §4.3 | 3 项 | 合规 | E2 | 同上 |
| SP-35 | `s2-b-delegation/` | §4.3 | 3 项 | 合规 | E2 | 同上 |
| SP-36 | `s2-continuity/` | §4.3 | 3 项 | 合规 | E2 | 同上 |
| SP-37 | `s3a-power-control/` | §4.3 | 3 项 | 合规 | E2 | 同上 |
| SP-38 | `s3b-idempotency-branch/` | §4.3 | 3 项 | 合规 | E2 | 同上（冻结被吸收） |
| SP-39 | `s3b-independent-review/` | §4.3 | 3 项 | 合规 | E2 | 同上（v4 冻结参照） |
| SP-40 | `s5-finalization/` | §4.3 | 6 项 | 合规 | E2 | S5 上游四锚族 |
| SP-41 | `S阶段_spec模板.md` | 拓扑 §七（S0 Task-8 产出） | 7602 B | 合规 | E2 + 锚点核验 | 模板文件（阶段族） |
| SP-42 | `S阶段缝接表.md` | AGENTS §4.3（阶段交付契约）+ 拓扑 §七（S0 Task-3） | 39957 B | 合规 | E2 + 锚点核验 | 阶段交付契约载体 |
| SP-43 | `unfreeze-tune-anchor-purification/` | §4.3 | 3 项 | 合规 | E2 | 支线 spec 族 |
| SP-44 | `工程目录拓扑.md` | AGENTS §4.3（模块目录与所有权锚点）+ f31 I4（对账基准） | 26161 B；SHA256 = `298B7B5B…B9171C`（MATCH） | 合规 | E2 + 指纹复算 | f31 对账基准本体（只读；防私改见 A-00 §3.3） |

## 八、documents 对账（清单级）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| DOC-1 | `.trae/documents/` | AGENTS §4.3（变更与过程留痕锚点）；第四级工艺锚点族收纳点（§4.3 第四级） | 顶层 647（files 636 + dirs 11）；今日活跃写入（6 档修改、4 新建）；`工艺锚点族/10_机器活测与对账手册.md`（262487 B 在位）/ `理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md`（30980 B 在位） | 合规 | E5 + documents_form + 锚点在位探测 | 计数漂移见 §二（+5，部分归因）；**清单级不逐件判**（域5 口径） |

## 九、锚点体系对账（AGENTS §4.3）

| ID | 项 | 观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|
| AN-1 | 本域承载：rules / skills / specs / documents | 四类承载面逐条登记在案（§五/§六/§七/§八）；根级锚点（README / ANCHORSHISTORY / current-note）= 域6 归 A-06（不在本册） | 合规 | 本册 + A-06 域界（loc_audit_base §一） | 域界互不重复登记 |
| AN-2 | 永久结构性锚点（本域部分）：`specs/工程目录拓扑.md` / `specs/S阶段缝接表.md` / `specs/S阶段_spec模板.md` | 三者均在位（26161 B / 39957 B / 7602 B）；拓扑指纹 MATCH | 合规 | E2 + 指纹复算 + 锚点在位探测 | — |
| AN-3 | 第四级实现工艺锚点落点：`documents/工艺锚点族/` 与 `documents/理论存档_锚点体系/` | 两落点在位（族实例 `10_机器活测与对账手册.md` + 族纲 `00_核心理论_锚点分析与分类理论.md`） | 合规 | E5 + 锚点在位探测 | 收纳/路由纪律正本 = `rules-8`（范本级，跨域） |

## 十、偏差与观察项汇总（本域）

| ID | 项 | 级 | 摘要 | 去向 |
|---|---|---|---|---|
| D-01 | 四个空壳 spec 目录（`f23-rules-reconciliation` / `f24-ac-skill-alignment` / `f25-prompt-methodology-unify` / `f26-s-cluster-generalization`） | 偏差（L1） | 旧试点残留、内容已并入现行支线；已登记（f24 coordination_boundary + current-note ④ + verdict_S-07） | C-01/C-02（清理清单与处置随波次） |
| D-02 | `.trae/AC范式架构pipeline/`（19 项） | 偏差（L1） | 历史部署子系统（2026-08-02 部署留痕）；无现行基准条款 | C-01（性质与去留） |
| D-03 | `.trae/tmp_leveldb/`（7 项） | 偏差（L1） | 生成物/工作残留（gn004 日志族 + node_modules） | C-01（去留） |
| D-04 | S-16 必需 micro-fix 未落 + `cross-branch` scan 现状 RED | 偏差（L1） | dev 侧落地项未执行（redirect 覆盖面可归因）；逐项处置句未见 | C-01/上级（补落 or 正式登记不施行） |
| O-01 | 计数漂移（specs +1 已解释；documents +5 部分归因） | 观察 | §二 登记（清单级） | C-01（如需精确对账） |
| O-02 | `mapping-table.md` 后批修改（覆盖未点名到文件级） | 观察 | §六 SD-2 | C-01（如需文件级核对） |
| O-03 | 双本非镜像现状 vs RG-1 期「同文镜像」表述 | 观察 | §五汇总注；现行口径 = redirect + AGENTS §3.1 | C-01 知悉（本册不裁） |
| O-04 | f32 二次更正后活载体（`rules-0 §8.1` / `rules-7 §八` / 根 `AGENTS.md §六`）与 f32 spec §三表 / closure 旧文（K3「不得自行发起」/ K5「根→分支→叶」）表述差异 | 观察 | 二次更正已由传染源清除档 §六 登记；spec/closure 表文为更正前文本（未同步） | f32/C-01 知悉（本册不裁） |

> **违例（L2）汇总：0 项**——本域未发现触碰硬约束的差异（各差异均未违反禁写面/禁止依赖/命名强制/契约单一真相源；对照 loc_audit_base §2.2 L2 判据）。

## 十一、器械自检与复算

| 项 | 回执 |
|---|---|
| 基准指纹复算 | SHA256 `298B7B5B…B9171C` = A-00 冻结值（MATCH；Python hashlib 与 Get-FileHash 双法口径见 A-00 §3.1） |
| 枚举非空与计数回显（证据编号 E1–E6：E1=顶层枚举 / E2=specs 枚举 / E3=rules 双本指纹表 / E4=skills 差集与形态 / E5=documents 计数 / E6=JSON 可解析性） | `.trae` 顶层 6 / `.opencode` 顶层 9 / rules 9+9 / skills 29、27 / specs 44 / documents 647 / tool 4 / agents 0；tree 回执 8 份（`tree_trae_top.txt` / `tree_opencode_top.txt` / `tree_trae_skills.txt` / `tree_opencode_skills.txt` / `tree_trae_specs.txt` / `tree_trae_rules.txt` / `tree_opencode_rules.txt` / `tree_opencode_tool.txt`） |
| diff 统计回执 | `pair_diff_dump.txt`（trae×opc 9 对；块数/±行）；`opc_post_register_diffs.txt`（L-A_pre×opc 9 对——f23 登记后变更全貌）；`evidence_a05.json`（sha256/bytes/lines/hunks/探针） |
| 扫描回执（E12 单点工具） | `scan_ledger_banned_pre.txt`：FILES_SCANNED=8、MATCHES=0（占位词零命中）；`scan_positive_control.txt`：FILES_SCANNED=9、MATCHES=9（**扫描器活性证明**——非恒零） |
| f23 扫描器回执 | `port_check_cross_branch.txt`：`RESULT: RED (1 hard…)`（description 1311 > 1024） |
| 时间线与归因证据链 | mtime 复算：`.trae/rules/*` = 2026-10-15 12:43:02（f23 登记后未变）；`.opencode/rules/*` = 2026-10-17 21:22:24（7 件）/ 22:17:11–12（2 件）；f32 `snapshots/pre_patch/manifest.json`（rules-0/7 + `.eureka` rules-0/7 预像）；`20261017_模块0_f32传染源清除.md`（模块0-20261017-03，§六「v6 元污染清除」与二次更正）；`redirect_20261016.md`（开发侧零改动） |
| 红先证两跑 | `red.txt` / `green.txt`（a05；5 RED + 1 GREEN；RED = 变异体必须 `AssertionError`；GREEN = 原 ledger 全过——见 §十二） |

## 十二、案卷状态（三值）与未闭合项

- 本件（A-05 产出）：**已落盘**；闭合信号逐条核对：
  1. rules 双本 9 对逐条登记（RP-0..RP-8）✅ + T0/T1 sha 与 f23 登记值对照 ✅
  2. skills 计数 29/27 + 差异逐条登记（SD-1/SD-2）✅ + `.eureka` 第二对照核验 ✅
  3. specs 44 项全列表逐条登记 ✅（含 4 空壳 + f32 增量）
  4. documents 顶层计数与结构形态登记 ✅
  5. `.opencode` 形态（opencode.json 可解析 / agents / tool / package.json / node_modules）✅
  6. 锚点体系对账（AGENTS §4.3）✅
  7. 偏差逐条登记 ✅（D-01..D-04 + O-01..O-04；L2 = 0）
  8. 器械自检 + 红先证两跑 ✅（§十一）
- **三值：已闭合**（本 WP 级；上游 CP-f31-1 汇总与 GN-004 T2 由主线/上游执行）。
- 未闭合项（显式）：
  1. D-01..D-04 的处置（C-01/C-02 流程；涉及是否补落/是否不施行）。
  2. O-01..O-04 的知悉与核定（C-01/f32）。
  3. 通道 A 正式并卷（C-03 收口）。

## 十三、append 区（修订留痕）

- v1（2026-10-17）：初版——A-05 产出（T1 对账：RP-0..RP-8 / SD-1..SD-2 / SP-01..SP-44 / DOC-1 / OC-1..OC-9 / TR-1..TR-6 / AN-1..AN-3；偏差 D-01..D-04 + 观察 O-01..O-04；红先证两跑）。

## 域7 · 合成变异标题（RED fixture）
