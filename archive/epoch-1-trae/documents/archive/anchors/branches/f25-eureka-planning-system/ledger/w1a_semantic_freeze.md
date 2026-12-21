# W1-A · f25 语义冻结记录（V4 总 / V4-0~V4-11 + V4-11 状态层级）

> **性质**：**静态语义冻结 + 拓扑修正记录**。按人类 118-ID 裁决（`DECISION_ALIGNMENT.md` / `volume_01_alignment.md` / `S5_REPLAN_v2.md` W1-A）执行，**不重新裁**。**不宣称 C4 闭合、不宣称 f25 整体闭合**；**不跑 live、不起 dev、不测资源**；**不写 `current-note.md` / `public/**` / 用户 `DECISION_SHEET.md`**；不写 `modules/` 产品码。
> **写面**：`f25/ledger/**`（新增本文件 + patches）+ 四锚局部/append（`topology.md` / `tasks.md` / `checklist.md` / `spec.md` / `note.md`）+ 授权内 `.eureka/skills/**`（§4.1.1）+ `words.md §6.1`（V4-5 授权）+ cherry `TabContainer.tsx`（§4.2.1 G 组 f25 单文件区段）。越界项只出 patch（见 `patches/`），不直写。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文（路径 `.trae/specs/f25-eureka-planning-system/`）+ 同目录 `note.md`；读取时间 2026-11-08（静态）。另读 `s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_01_alignment}.md` + `s5-finalization/ledger/branch_gap_audit.md` + `f25/ledger/{s_c1_package,c1_assembly,c1_alignment}.md` + `contracts/t1_trigger_contract.md`。
> **task_id**：本叶 = 主线程内联执行（**未拉叶**，单线程）；无自建 `task_id`。若后续拉叶，由其拉起方从 task 工具结果捕获回填。
> **wall**：纯静态文档/静态资产作业；无 live / 无 dev / 无资源测试 / 无无界循环。工作装置耗时登记为文档整理，不作任何产品判据（§4.13 v46）。

---

## 〇、首屏结论

1. **12 语义点（V4-0~V4-11）全部完成「语义冻结」**（V4 总 = 两阶段：语义先冻、行为后补）。逐点状态/证据/残余见 §二。
2. **V4-1**：canonical 冻结 = `X4-kongming-spec-forge`（K1）/ `G3-gn004-eurekaspec-review`（K5）；短名仅**只读文档别名**。全仓旧名扫描 + 逐条处置见 §三（**0 未归因**）。**H2 三语 load-target 仍为旧名 → 无 cherry i18n token，已出 patch 并登记（`patches/h2_i18n_canonical.patch.md`），未越界直写。**
3. **V4-2**：实测 loader（`opencode/packages/core/src/skill.ts`）`description` 为 `optional`，**`description: "-"` 是普通非空字符串，loader 不把 `-` 当空**；「无描述」= **删去 `description` 字段**（frontmatter 仍合法）。已在授权内 `.eureka/skills/G3/SKILL.md` 执行删除；`.opencode` 副本出 patch（f23 域）。
4. **V4-9**：装配正文已自 `references/生命周期与装配.md §五` **拆至 `references/装配登记.md`（C1 自有写面）**；P2 写 4 深页、C1 写装配登记页，**文件不相交 → MIS-1=6 声明为真**（消除 GN-004 HARD-1）。`.opencode` 副本出 patch（f23 域）。
5. **V4-5**：已在 `words.md §6.1` 追加 **O1 显式句**（只按审查对象判定加载，不按 T1/T2/T3 标签；`word` 仅映射）。
6. **V4-11**：状态层级冻结 = **note 最新段 = 任务现状 / current-note = 全局现状**；本记录 §六 落实任务现状；**不写 current-note（G2 归 Homura）**。
7. **C4 前置可执行性**：H2 命名门（待 patch 应用）+ G3 无描述（`.eureka` 已落 / `.opencode` 待 patch）+ J8/J9/K6/K7 语义冻结 = 就绪；**C4 仍 `未闭合`（未执行）**。

---

## 一、V4（总）/ V4-0 · 冻结粒度与时机

| 项 | 冻结内容 |
|---|---|
| **V4-0 两阶段** | **阶段一（本轮）= 语义冻结**：12 语义点的定义/判据/写边界/触发语义/状态层级冻结为基线。**阶段二（后补）= 行为证据**：C4 真实拉起、H3 通道 B 闭合判据、（G7）治理信封终态另案——作为显式行为残余，另行取证。 |
| **禁止** | 不得把「语义已冻」写成「C4 已闭合」「FC10 已闭合」「f25 整体已闭合」。 |
| **残余清单（行为面，显式）** | ① C4 未执行（`未闭合`）；② H3 通道 B「新会话/DUT 追认/G7/样本」未满足（`当前不可判定`）；③ G7（`execution_failed` 信封 vs 已落锚）归 U0/治理层；④ `.opencode` 镜像与 H2 i18n 待 f23/f26 协同应用。 |

---

## 二、12 语义点冻结清单（逐点：已落 / 未落 / 证据 / 残余）

> 状态词：**已落** = 本轮已冻结并（在授权内）落地相应资产；**未落** = 冻结已定但落资产需越界权限（出 patch/登记）；**残余** = 行为证据/另案。

| 点 | 冻结语义（基线） | 状态 | 证据 | 残余 |
|---|---|---|---|---|
| **V4-0** | 两阶段：语义先冻、行为后补 | **已落** | 本文件 §一 | C4/H3/G7 行为残余显式 |
| **V4-1** | canonical = `X4-kongming-spec-forge`；短名 `kongming-spec-forge` 仅只读文档别名；H2 注入必须命中 canonical；全仓扫描 0 未归因 | **已落（语义+扫描+TabContainer 注释）/ 未落（H2 三语）** | §三；`.eureka/skills/X4-kongming-spec-forge/`；`TabContainer.tsx:258` 已改 canonical；H2 patch | H2 三语 i18n 需 f26 token（patch 已出） |
| **V4-2** | 先格式合法、再「无描述」；实测 loader `"-"` 非空 → 删字段达成无描述 | **已落（`.eureka`）/ 未落（`.opencode`）** | `.eureka/skills/G3/SKILL.md` frontmatter 现仅 `name`；loader = `packages/core/src/skill.ts:33-38`（description optional） | `.opencode/skills/G3/**` f23 域（patch 已出）；dev 侧召回隔离待两副本同改后成立 |
| **V4-3** | 四锚 = spec 四件套（spec/topology/tasks/checklist）；**note / current-note 非第五锚**；note 是断面锚；草案 `.eureka/specs/`、固定后 `.eureka/.anchors/specs/` 权威 | **已落** | 本文件 §四；与 rules-5 §一/§1.4 一致 | runtime `ANCHOR_FILES` 含 note（5 件）= **完成件**语义，非「第五锚」；术语见 §四 |
| **V4-4** | 三问结论行固定格式 `规划三问结论：Q1=…｜Q2=…｜Q3=…｜定档=L…`；H1（rules-1 §四）与 H2（i18n inject）同源（同一段「进入规划模式」指令） | **已落（格式已冻结）** | `.opencode/rules/rules-1.md §四` + `.eureka/rules/rules-1.md §四`（双本同段） | H2 inject 的 canonical 名随 V4-1 patch；「同源」= 两入口引用同一 inject 段 |
| **V4-5** | K6 **按审查对象**加载（审查对象含 eureka spec 规划产物才加载；仅作基线读不加载）；**O1 显式句**：不按 T1/T2/T3 标签判定；`word` 仅映射别名 | **已落** | `words.md §6.1` 追加 O1 段（2026-11-08）；`words.md:151-153`；改后 SHA256 = `E420EB4F7D219FF32E4C6E3136175553DA3423FE487CA213E7129414E508D85D`（10343 bytes） | 35 样本回归/消融因果仍 `当前不可判定`（既有 K6 残余，不反卡语义）；O1 落码后建议随 C4 门做一次 GN-004 复审（本轮为语义冻结，未拉 GN-004） |
| **V4-6** | `EV-PLAN-LANDED`（TR-T1-FULL/LITE）= **唯一自动触发源**；手工 `governance_submit` 仅过渡降级，须显式 `degraded=true`，**不得冒充 C4 自动触发闭合** | **已落（语义）** | `contracts/t1_trigger_contract.md §一~§三/§四`；本文件 §二 | 桥载新码（8770 协同窗口）→ C4 R6 `当前不可判定` |
| **V4-7** | J8：规划态**只写 `.eureka/specs/<task>/`**；禁区 = `public/`、`.eureka/rules/`、`.eureka/skills/`、`.eureka/config/`、`.eureka/.anchors/`、`.trae/rules/`、根 `AGENTS.md`、`modules/`；越界 →「计划落盘完成」不成立。**仅语义冻结，发生性后补** | **已落（语义）** | `X4 SKILL.md §写边界(J8)`；`spec.md J8`；`contracts/t1_trigger_contract.md` C1 | J8 发生性（runtime 真观测）= `当前不可判定`（C4 未执行）；后补登记 |
| **V4-8** | J9 冻结现状：**一份判据正本 + 两投影**（P1 自检视图 / T1 审查视图），逐条一致，**差异清单为空**；零动作确认 | **已落（零动作）** | `test_reports/f25/w1/fc12_reconciliation.*`（差异清单空）；`topology.md §四`；`G3 references/判据执行卡.md` = 正本 | 定期核对机制保留（不改结构） |
| **V4-9** | C1 装配语义冻结（D1/D2/D5/D6 硬约束 + D9/D10 已接受观察）；**拆 P2/C1（优先拆文件保 MIS-1=6）**；不得改 f23 源件；topology 声明必须为真 | **已落（`.eureka` 拆分 + topology MIS-1=6 真）/ 未落（`.opencode`）** | `references/装配登记.md`（新，C1 自有）；`生命周期与装配.md §五` 改为指针；`topology.md §三 C1 / §五 MIS-1 / §六` 同步；§七 见下 | `.opencode` 镜像 f23 域（patch 已出）；C1 行为面 live `当前不可判定`；不宣称 C1 整体闭合 |
| **V4-10** | K7/H3 语义冻结：固定 prompt → Homura 子会话 → 三件事（对齐结论 / 更新锚点 / 净化判断）；**G7 另案**（`execution_failed` vs 已落锚 = 治理层缺陷候选，不反卡规划语义）；不采用「成功 = 锚点已写」放宽判据 | **已落（语义）** | `spec.md §三 K7`/`§十二`；`note §三十`；本文件 §五 | G7 → U0/治理层另案；H3「新会话/DUT 追认/样本」残余 |
| **V4-11** | 状态层级：**note 最新段 = 任务现状**；**current-note = 全局现状**；checklist = 证据面；tasks = 执行面；旧行只作历史；**主线程不代写 current-note（G2 归 Homura 更新/主线程验收）** | **已落** | 本文件 §六；note 末尾 W1-A 段（最新段 = 任务现状） | current-note 对齐 = G2（Homura）；本叶不改 |

---

## 三、V4-1 · 全仓旧名扫描与逐条处置（0 未归因）

**扫描范围**：`.trae/` / `.eureka/` / `.opencode/` / cherry `src/` / `modules/` / `public/`（排除 `node_modules`、`.git`、`out-*/` 构建产物）。`test_reports/` / `evidence/` / `sandbox/` / `tools/` 为**证据 / 实验 / 工具域**（历史证据与一次性产物），不属命名统一写入面，按「历史证据保真」处置（不逆改）。关键词：bare `kongming-spec-forge`（非 `X4-` 前缀）、bare `gn004-eurekaspec-review`（非 `G3-` 前缀）。

**别名规则（V4-1 冻结）**：canonical = `X4-kongming-spec-forge` / `G3-gn004-eurekaspec-review`；**短名仅只读文档别名，不得作加载目标**。故「文档中作为别名出现」合法；**加载目标（H2 注入 / GN-004 点名 / skill 工具名）必须 canonical**。

| 面 | 位置（代表） | 性质 | 处置 |
|---|---|---|---|
| **cherry i18n（load target）** | `zh-cn/en-us/zh-tw.json:1994`（`eureka.f25.planEntry.inject`） | **加载目标**，写旧名 → 规划态入口找不到 skill | **必须改 canonical**。无 f26 i18n token → 出 patch（`patches/h2_i18n_canonical.patch.md`），登记 f26 应用 |
| cherry 渲染源（注释） | `TabContainer.tsx:258` | 注释旧名 | **已改 canonical**（§4.2.1 G 组 f25 单文件区段，授权内） |
| cherry 构建产物 | `out-offset-*/main/index.js`、`out/**` | 派生构建产物（由 i18n 源重生成） | 排除；源改后重建即同步（不手改产物） |
| `.eureka/` 技能/规则/README | `.eureka/skills/**`、`.eureka/rules/rules-1.md`、`.eureka/README.md` | 已是 canonical | 无需改 |
| `.eureka/` 历史 | `.eureka/HISTORY.md`、`.eureka/documents/**` | 历史留痕（append-only） | 保留原文；HISTORY:71 已登记 canonical 归位 |
| `.opencode/` | `.opencode/rules/rules-1.md`、`.opencode/skills/**` | 已是 canonical | 无需改 |
| f25 四锚/ledger/plan | `spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`note.md`、`i1_i2_offline_plan.md`、`c1_assembly.md`、`c1_alignment.md` | 结构路径/历史证据混用 | **别名保留 = 合法**（V4-1 只读别名）；**结构路径**已在本轮 topology §三/§六 关键行更新 canonical；历史观测证据（如「textarea 含 kongming-spec-forge」）**保留原文不改**（保真证据） |
| 跨支线上游 | `.trae/specs/s5-finalization/**`、`f26-mode-switch-system/**`、`f24-golden-baseline/**`、`f23-ac-paradigm-migration/**` | 他支线/上游锚点（历史或别名） | **不改**（跨面）；登记 canonical 映射；由各自 owner 按需扫尾 |
| 历史变更档 | `.trae/documents/**` | 历史留痕 | 保留原文 |
| 产品码 | `modules/**/*.py` | 无命中 | 无需改 |
| 治理事件账本（历史证据） | `modules/模块1.../data/events.jsonl`、`modules/模块3.../data/submission_events.jsonl(.bak_*)` | GN-004 历史结论原文（append-only 证据）；命中内容为「kongming 内」等旧名引用 | **保留原文**（历史证据不可改）；不改写、不回填 |
| 契约权威 | `public/**` | **0 命中** | 无需改（契约权威干净） |

**结论**：旧名残留 = **0 未归因**——非「（a）canonical」即「（b）合法只读别名」/「（c）历史证据保真」/「（d）派生构建产物」/「（e）跨支线登记」。**唯一必须改的加载目标 H2 已出 patch**。

---

## 四、V4-3 · 四锚 / note / 断面锚术语（冻结）

- **四锚 = spec 四件套**：`spec.md`（定形）/ `topology.md`（结构）/ `tasks.md`（执行）/ `checklist.md`（证据）。
- **note**（任务断面交接锚）与 **current-note**（全局现状）**不是「第五锚」**；它们是**瞬时断面状态锚**。note 与四锚同族同目录，承担三段交接，但**不构成第五个规划锚点**。
- **完成件 vs 锚点**：runtime 的 `ANCHOR_FILES` 把 `note.md` 计入**五件完成件**（L2 产物集），这是「计划落盘完成」的**文件齐备判据**，**不等于**术语上的「第五锚」。二者口径同时成立、不得混称。
- **草案/固定权威**：草案 = `.eureka/specs/<task>/`（规划态写面）；人类 `[V]` 后由 **Homura** 固定到 `.eureka/.anchors/specs/<task>/`（权威）。
- **依据**：`rules-5 §一/§1.4`、`AGENTS §4.3`、人类 V4-3 裁决原文。

---

## 五、V4-10 · K7 / H3 语义（冻结）+ G7 另案

- **K7/H3 语义（冻结）**：**固定提示词 → 新会话拉起 Homura 子会话 → 三件事**（① 对齐现状结论 ② 更新锚点 ③ 判断是否需锚点净化，必要时拉起 `anchor-purification`）。「新会话」是语义；若改用「复用当前 eureka 会话 + 新 Homura 子会话」，须显式裁决，不得静默接受。
- **信封终态不作为语义成功判据**：`execution_failed` 信封 vs「Homura 已落 `.anchors/current-note.md.json`」并存 = **G7**，归 **U0/治理层**另案，**不反向阻塞** K7 语义冻结。
- **不采用**「成功 = 锚点已写」的放宽判据（会漏检信封异常）。
- **残余**：H3 通道 B 作为**闭合判据**仍 `当前不可判定`（DUT 345.4s 未追认 / 「新会话」未复证 / G7 / 样本 1/1）；**语义冻结 ≠ 通道 B 闭合**。

---

## 六、V4-11 · 状态层级冻结 + 现状对齐（不写 current-note）

**状态层级（冻结）**：

| 层 | 承载 | 读者 |
|---|---|---|
| **任务现状** | `note.md` **最新段** | 跨断面接续者 |
| **全局现状** | `current-note.md`（七字段，**仅主线程在 closeout 经 Homura 更新**） | 全局 |
| 证据面 | `checklist.md` | GN-004 / 验证者 |
| 执行面 | `tasks.md` | 执行者 |
| 历史 | 旧行/旧段 | 只回溯，不作现状 |

**本轮任务现状（不宣称 C4 闭合）**：

| 项 | 三值 | 说明 |
|---|---|---|
| V4 语义冻结（12 点） | **已落（语义）** | 本文件 §二 |
| C4（规划体系实际拉起） | **`未闭合`**（未执行） | 前置：H2 命名门（patch 待应用）+ G3 无描述（`.eureka` 已落）+ J8/J9/K6/K7 语义已冻 |
| H3 通道 B（闭合判据） | **`当前不可判定`** | 有 PASS 证据；新会话/DUT/G7/样本未满足 |
| C1（装配 + 对齐） | 语义**已冻结** + P2/C1 **已拆（`.eureka`）**，**行为面 `当前不可判定`** | MIS-1=6 为真；不宣称 C1 整体闭合 |
| V4 | **`未闭合`（语义已冻，人类 [V] 记录见裁决输入；不作 f25 整体闭合）** | 语义已冻结不改变「未闭合」总口径 |
| f25 整体 | **`未闭合`** | — |

> **current-note**：本叶 **不写**。G2 全局锚点同步 = 主线程提交现状包 → **Homura 对齐/更新** → 主线程验收（`rules-5 §1.4`）。**未过 G2 不得宣称全局闭合。**

---

## 七、V4-9 · P2/C1 拆分明细（MIS-1=6 为真）

**原问题**：C1 装配正文合并入 `X4-kongming-spec-forge/references/生命周期与装配.md §五`，而该文件属 **P2**（references 深页）写面；`topology.md` 声明「P2/C1 写面不相交 + MIS-1=6」→ 声明失真 → GN-004 HARD-1「伪并行 + 拓扑矛盾」。

**处置（方案 A：拆文件，保 MIS-1=6）**：

| 项 | 改前 | 改后 |
|---|---|---|
| P2 写面 | `references/{拆点与拓扑,四锚规范,自检视图,生命周期与装配}.md`（§五 含装配正文） | 同 4 深页，**不含装配正文**（`生命周期与装配.md §五` = 指针） |
| C1 写面 | 无独立文件（寄生在 P2 的 §五） | **`references/装配登记.md`（新建，C1 自有）** |
| MIS-1 | 声明 6 但失真 | **6 为真**（{P1,P2,P3,T1,C1,H1} 写面两两不相交） |

**已落（`.eureka`，授权内）**：
1. 新建 `.eureka/skills/X4-kongming-spec-forge/references/装配登记.md`（装配正文：A1~A6 + 装配顺序 + D1/D2/D5/D6 + 加载降级 + 可核对结论）。
2. `references/生命周期与装配.md §五` → 指针（拆分说明 + 指向 `装配登记.md`）；§六 结论同步。
3. `SKILL.md` 深页索引：D4 改为「生命周期 + 装配接缝指针」，新增 **D5 装配登记**；§七 尾部指针同步。
4. `topology.md`：§三 C1 写面 / §五 MIS-1 复算 / §六 `.eureka/skills/` 调度行 + §十四 v10 已同步。

**未落（`.opencode`，f23 域）**：`.opencode/skills/X4-kongming-spec-forge/{SKILL.md, references/生命周期与装配.md, references/装配登记.md}` → 出 patch（`patches/opencode_mirror.patch.md`），由 f23 owner 应用（s0401 闸门 + 双副本同文纪律）。

**C1 三值**：装配语义 = 已冻结；P2/C1 写面 = 已拆开（`.eureka`）；**行为面 live = `当前不可判定`**；**不宣称 C1 整体闭合**。

---

## 八、越界 patch 登记（不直写，待 owner 应用）

| # | 目标 | 变更 | owner / 令牌 | patch 文件 |
|---|---|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json:1994` | `kongming-spec-forge` → `X4-kongming-spec-forge`（仅 load-target 文案值） | f26（§4.2.1 C 组 i18n `eureka.*`）；需 token | `patches/h2_i18n_canonical.patch.md` |
| 2 | `.opencode/skills/G3-gn004-eurekaspec-review/SKILL.md` | 删 `description: "-"` 行 | f23（`.opencode/skills` 独占）；s0401 | `patches/opencode_mirror.patch.md` |
| 3 | `.opencode/skills/X4-kongming-spec-forge/SKILL.md` + `references/生命周期与装配.md` + 新增 `references/装配登记.md` | V4-9 拆分镜像（与 `.eureka` 同文） | f23；s0401 | `patches/opencode_mirror.patch.md` |

> **纪律**：patch 未应用前，`.eureka` 与 `.opencode` 两副本在 V4-2/V4-9 上**不同文**——此差异为**显式登记残余**，不得以「已同文」宣称；亦不得由 f25 直接写 `.opencode`（越界）。

---

## 九、C4 前置可执行性（只声明前置，不宣称 C4）

| C4 前置 | 状态 | 说明 |
|---|---|---|
| 命名门（H2 注入命中 canonical） | **未落**（patch 待 f26 应用） | 应用后 R1/R3 命名断言可判 |
| G3 无描述（隔离召回） | **`.eureka` 已落 / `.opencode` 待 patch** | 两副本同改后 dev 侧隔离成立 |
| J8 写边界语义 | **已冻结** | 发生性待 C4 |
| J9 判据镜像（差异空） | **已闭合（静态）** | FC12 证据 |
| K6 按审查对象 + O1 | **已落** | `words.md §6.1` |
| K7/H3 语义 | **已冻结** | G7 另案 |
| 桥载 `EV-PLAN-LANDED` 新码 | **未确认**（协同窗口） | 未确认 → R6 `当前不可判定` |

**结论：C4 前置「可执行」（前置定义齐、缺口显式化）≠ C4 已执行/已闭合。**

---

## 十、不宣称

- 本记录**不宣称** C4、C1、H3、V4、FC10/11、f25 整体或任何 S5 支线/基线闭合。
- **语义冻结 ≠ 行为闭合**；`未闭合` / `当前不可判定` / `BLOCKED` 不得写成 PASS。
- 本叶未跑 live / 未起 dev / 未测资源 / 未写 `current-note` / 未写 `public/**` / 未写用户 `DECISION_SHEET.md` / 未改 `modules/` 产品码 / 未直写 `.opencode` 或 cherry i18n（越界项出 patch）。

---

## 十一、三段交接

### (1) 工程过程
读 118-ID 裁决对齐输入（DECISION_ALIGNMENT / volume_01 / S5_REPLAN_v2）+ f25 四锚/note + s_c1_package + c1_assembly/alignment + t1_trigger_contract + 两 skill 双副本 + loader 源码 + H2 三语 + words.md §6.1 → 逐点冻结 → 授权内落资产（V4-2 `.eureka` / V4-5 O1 / V4-9 拆分 / V4-1 TabContainer 注释）→ 越界项出 patch → topology/tasks/checklist/spec/note 同步 → 本记录。

### (2) 交接状态
12 语义点**语义已冻**；C4 未执行；H3 `当前不可判定`；C1 行为面 `当前不可判定`；`.opencode`/H2 patch 待 f23/f26；current-note 未写（G2→Homura）。**f25 整体 `未闭合`。**

### (3) 最终结果
产物：本文件 + `patches/{h2_i18n_canonical,opencode_mirror}.patch.md`；`.eureka` G3/X4 资产（V4-2/V4-9）；`words.md §6.1` O1；`TabContainer.tsx:258` 注释；四锚/note 追加登记。**不宣称任何闭合。**
