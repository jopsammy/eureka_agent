---
timestamp: "2026-11-24"
issue_id: "模块0-20261124-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/.eureka/skills/X5-zhongda-control-surface/SKILL.md"
  - "D:/eureka_agent/.eureka/skills/X5-zhongda-control-surface/skill-canvas.md"
  - "D:/eureka_agent/.eureka/skills/X5-zhongda-control-surface/references/人类控制面-md模板.md"
  - "D:/eureka_agent/.eureka/skills/X5-zhongda-control-surface/references/锚点篮子与断面四产物.md"
  - "D:/eureka_agent/.eureka/skills/X5-zhongda-control-surface/references/D3-落地方法论.md"
  - "D:/eureka_agent/.opencode/skills/X5-zhongda-control-surface/SKILL.md"
  - "D:/eureka_agent/.opencode/skills/X5-zhongda-control-surface/skill-canvas.md"
  - "D:/eureka_agent/.opencode/skills/X5-zhongda-control-surface/references/人类控制面-md模板.md"
  - "D:/eureka_agent/.opencode/skills/X5-zhongda-control-surface/references/锚点篮子与断面四产物.md"
  - "D:/eureka_agent/.opencode/skills/X5-zhongda-control-surface/references/D3-落地方法论.md"
  - "D:/eureka_agent/AGENTS.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/landing-methodology.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/landing-methodology-v2.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/landing-methodology-v3.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/gn004-observation.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/gn004-landing-observation.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/gn004-landing-v2-observation.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/gn004-landing-v3-observation.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/n21-recall-report.md"
  - "D:/eureka_agent/test_reports/x5-zhongda/handover-note.md"
affected_modules: ["模块0"]
---

# 模块0 · X5-zhongda 人类控制面 skill 与方法论落地

## 第一章 问题分析

- **背景**：人类要求把"全局规划完成之后，把规划落成人类能直接指挥的控制面"这一方法，固化为 eureka 体系内的 skill（编号 **X5**，别名 **zhongda**，与上游规划 **kongming** 相对）。核心诉求：人类在足够上层但仍清晰的海拔上，用少数可观察面（≈少数终端/实例）指挥一群并行 agent 主线程；人类是决策节点而非被保护者。
- **为什么需要一个 skill**：此前只有"全局规划"（X4-kongming 四锚），缺一层"把四锚二次切分成人类控制面 + 可维护面锚点包"的可执行程序与固定产物。人类要的是**可操作方法**而非上层抽象。
- **经多轮人类打回与增强**，暴露出并逐一解决的结构性缺口：
  1. **输出契约不清 / 篮子不是可维护锚点**：原先"每面 8 节模板"无法让 agent 维护锚点状态 → 改为"每面锚点包镜像四锚（INDEX_f + face-spec/topology/tasks/checklist + 尾部交接/变更）+ 锚点支线清单 k_f"。
  2. **缺上游四锚再生成/映射**：拆解后无"面/支线 ↔ 全局四锚"回灌映射 → 新增 P7。
  3. **缺迭代类任务**：预注册→实施→反馈→改预注册→再实施 的迭代任务若不明说，易被压成一次串行假完成 → 新增 P0 识别 + P5 微断面循环。
  4. **缺三方对齐 review**：钥匙 md ↔ 篮子群 ↔ 上游四锚 无人核 → 新增 P12。
  5. **缺进度最大化自评**：拆完没人判"是否进度最大化、还有没有空间" → 新增 P13。
  6. **缺依赖落位审查**：没人审"伪并行 / 距离过远" → 新增 P14。
  7. **命名**：simayi 与 M4 元纪律等撞名 → 别名改 zhongda（与 kongming 相对）；P13 指标 M1–M4 改名 PM1–PM4。
  8. **治理**：X5 目录未在 AGENTS §4.1.1 白名单、缺变更档 → 本档补齐。

## 第二章 修复方案

- **X5-zhongda = 全局规划之后的"二次规划切分器"**：输入 X4-kongming 四锚（或等价已完成规划）；产出 **D1 人类钥匙 md（≤1 页）** + **D2 锚点篮子（1 总索引 + N 套面锚点包，每套 5 件，N=3–5）**。
- **可执行方法论 P0–P14（落 D3）**：任务类识别 → 原子抽取 → 面聚类（含迭代单元归并）→ 面数落位 → 面锚点包派生 → 迭代循环纪律 → 人类钥匙 md 投影 → 上游四锚再生成/映射 → 断面四产物 → 执行前验证（V1–V8 三值）→ CE-A → 终止性 → 三方对齐 → 进度最大化自评（P13：PM1–PM4 + 收敛式 + 改进算子 Δ + 三态）→ 依赖落位审查（P14：伪并行四条件 + 距离过远分型）。
- **单一真相源**：D3=how（怎么推）/ D2=形（面锚点包、断面、7 列 GN-004 提醒）/ D1=人类 md 形；互不复述。
- **SKILL.md 薄骨架**：只承载程序骨架 + 深页指针；执行流 0–13 步，验证 V1–V8；C.1–C.8 与 §六 篮子结构为"形/规则"，不承载 how。

## 第三章 实现步骤

1. 用 `acp-skill-creator-6-1` 锻造 X5（原 simayi）skill 骨架：SKILL.md + canvas + D1/D2。
2. 方法论 v1（P1–P9）落 `test_reports/x5-zhongda/landing-methodology.md`，经 GN-004 无阻断后接入为 D3。
3. 人类 4 点打回 → 方法论 v2（输出契约/ 面锚点包 / 上游映射 / 迭代类 / 三方对齐）→ 接入 D2/D3/SKILL/D1。
4. 人类 2 点增强 → 方法论 v3（P13 进度最大化自评 / P14 依赖落位审查 + 7 列 GN-004 提醒 + V8）→ 接入 D3/D2/SKILL。
5. 改名 simayi → **zhongda**（目录/frontmatter/镜像/证据全量）。
6. P13 指标 M1–M4 → **PM1–PM4**（避开 M4 元纪律撞名；MIS 保留）。
7. AGENTS.md §4.1.1 追加 `.eureka/skills/X5-zhongda-control-surface/**` 白名单行（人类 2026-11-24 授权）。
8. 本变更档落盘。

## 第四章 预期效果 / 结果

- **产物**：`.eureka/skills/X5-zhongda-control-surface/`（SKILL/canvas/D1/D2/D3，5 文件） + 同文镜像 `.opencode/skills/X5-zhongda-control-surface/`（SHA256 逐文件一致）。
- **GN-004**：各阶段（骨架 / D3 / v2 / v3 / 改名）独立观察均 **无硬阻断、无 SOFT_BLOCK**；证据见 `test_reports/x5-zhongda/gn004-*.md`。
- **元污染**：skill 正文无元话/讨论史/本仓专有路径编号/过度形式化（深度上限·owner·基准·三闸）扫描 0。
- **n21 召回**：静态 description 覆盖审计 12 正/9 负 → Recall 100% / Precision 100%（**非真实模型火测**，见残留）。
- **AGENTS §4.1.1**：X5-zhongda 已列入 `.eureka/skills/**` 白名单（仅该目录 + 双侧同文 + 变更留痕）。

### 残留（accepted residual，不宣称已验证）

- **R1**：n21 为静态 description 覆盖审计，非真实 provider 火测（真实火测需真实 `deepseek-flash` + trigger harness）。
- **R2**：`.opencode` 为 dev 侧镜像（本仓双习惯，可撤）。
- **R3（关键）**：P0–P14 方法论为**结构上可执行**，但**未经真实任务实例回放**——"真拿一份真实四锚按 P0–P14 跑通可维护控制面"当前 **`当前不可判定（缺实例回放）`**。建议以"含 1 迭代面 + 1 非对称单消费者跨面接口 + 1 伪并行 [P] 组 + 1 跨阶段未冻结依赖"的最小实例做首次回放，可把 R3 推向"已验证"。

### 台账（task_id）

- X5 锻造中层（含返修）：`ses_df8dc535fffe3gvqVAlnWjrWDq`
- 方法论锻造中层（v1–v3）：`ses_df3c5548bffek8bNT1lfKkUoYJ`
- GN-004：骨架 `ses_df8d7b74bffeHC3CrvUf7175dh`；D3 `ses_df3b2d7ebffeBOPrYj6FRlyuA4`；v2 `ses_df392cd64ffe9KxbrMwXzrkHaV`；v3 `ses_df379fd99ffeT2FdTe0C8wszOv`；接入 v2 `ses_df38a1de1ffek9XMh7ujtDC6o7`；接入 v3 `ses_df360d02fffeojO3j8JFnVrYmb`；改名 `ses_df34261c8ffeyqLg7XJ599c3je`；路由强化 `ses_df2d9b01fffeYYSCWasw37opYA`

### 补充（2026-11-24 · 路由强化，防行为漂移）

- **实践问题**：agent 加载后只读 SKILL.md body、未读 references 方法论（D3 P0–P14），按原则拍脑袋 → 行为漂移。根因 = SKILL.md「按需展开/按需读」被当"可不读"。
- **修改（SKILL.md 仅路由区，未搬方法论正文）**：
  1. 新增 `## 〇、强制阅读前置（硬门，不可跳过）`：开工前必须按序读完 D3 全文（P0–P14）→ D2 → D1；**只读 body 未读 references = 未加载 = 违规，不得进入任何步骤**（点名行为漂移高危）。
  2. `§一 深页索引`「按需展开」→「**强制读（见 §〇 硬门）**」；三页标"必须已读 / 程序本体非附录"。
  3. `§八 执行流` 新增**第 0 步 = 强制加载 references**（未读不得进第 1 步）；10 处「见 D3 Pk」步骤加**漂移自检**（须已读原文，凭骨架=违规）。
  4. `§十一 交接` 增必填 `references 已读: D1 / D2 / D3（路径 + 时间）`。
- **未动**：C.1–C.8 / §五 / §六 逐字未动；镜像 SHA256 一致。
- **GN-004**：无 HARD、无 SOFT_BLOCK（task_id `ses_df2d9b01fffeYYSCWasw37opYA`）。
- **残留**：description 未加"先读 references"（body 硬门已足）；未做实例回放（R3 沿用）。

### 补充（2026-11-24 · 全压融合：body 自足、删 refs）

- **人类决策**：「融汇贯通地全压；不要有来回重复，但 body 本身自包含所有知识。」
- **改动**：把 D1（人类 md 模板）/ D2（面锚点包·断面·7 列点）/ D3（P0–P14）三页**融汇贯通压进 SKILL.md body**（非拼接、每概念去重到唯一处）；**删除 references/ 三文件**（两树 references 目录移除）；SKILL.md 重构为 §1–§10 单一自足文件（386 行）。
- **融合后结构**：§1 定位/意图（含记号 + 面内深宽不设约束）｜§2 输出契约 DoD（篮子 = 1 总索引 + N×面锚点包 5 件 + 三级 L0/L1/L2 + 权威序）｜§3 G1–G11（**吸收原 C.1–C.8，无独立第二套规则表**）｜§4 P0–P14（每程序六段；P4/P6/P8 指针到 §5/§6/§7 形，不复述）｜§5 面锚点包 5 件形 + 7 列点 GN-004 提醒 + 落地校验｜§6 断面 B1–B4 形｜§7 人类 md 形｜§8 护栏 + 两认知前提｜§9 hc_sc_ec_mapping｜§10 交接（去 references 已读）。
- **删掉的机制**：§〇 强制阅读前置、§一 深页索引、references 已读、漂移自检—全删（body 自足，不再有 refs 要读）。
- **概念去重（唯一位置）**：面数落位（<3/3–5/>5/CE-A）→ **仅 P3 决策表**；断面 B1–B4 → **仅 §6**（P8 派生规则+指针）；面锚点包 5 件 → §2 总览 + **§5** 每件最少承载（P4 派生指针）；7 列点 GN-004 → **仅 §5**（P4 指针）；人类 md（段序/状态词/复制区/60s/禁项）→ **仅 §7**（P6 指针）；值得切 → **仅 P2**；事后假面信号 → **仅 P3**；C.1–C.8 → 折进 G1–G11 + 程序（无 C.x 字面）。
- **镜像**：两树仅 SKILL.md + skill-canvas.md（references 已删），SHA256 全一致。
- **GN-004**：融合后独立观察 → **无 HARD、无 SOFT_BLOCK**，task_id `ses_df2d01af3ffeTU1zz8u0TzH893`。
- **验收 grep**：references/=0、见 D1/D2/D3=0、强制阅读前置=0、references 已读=0、漂移自检=0；面数落位表/7 列点/B1–B4/人类 md 形/值得切/事后假面 各唯一；C.1~C.8=0；MIS 保留、PM1–PM4、无裸 M1–M4。
- **残留**：R3 沿用（P0–P14 结构可执行，未经真实任务实例回放 = 当前不可判定）；上方 related_files 中 D1/D2/D3 路径为历史（已融合删除）。

### 补充（2026-11-24 · 输出落位规则：跟上游锚点同域）

- **人类增强**：产出应回灌到上游锚点所在目录、额外开 `zhongda/` 子夹保存（如 `Fxxx/zhongda/{*}`），避免文件收纳引起人类意识不一致。
- **改动（SKILL.md，仅 §2 + P7 + P12 A1；仍自足单文件无 refs）**：
  1. §2 新增「输出落位（位置，固定）」：产出（人类钥匙 md + 锚点篮子**全部**）必须落 `<上游锚点目录>/zhongda/…`（例：上游四锚在 `Fxxx/` → 产出落 `Fxxx/zhongda/…`）；**固定文件名** `zhongda/INDEX.md` + `zhongda/<NN>-<face-slug>/`（每面 5 件：INDEX_f / face-spec / face-topology / face-tasks / face-checklist）+ `zhongda/<task>-control-surface.md`；`<NN>`=01..；`<3` 回退 N=1–2；**不在别处另存、不另起平行目录**。
  2. P7 回灌指针须指向 `<上游>/zhongda/…`（面锚点包路径 = zhongda 子夹内实际路径）。
  3. P12 A1 折入「输出落位校验」：md 与篮子确在 `<上游>/zhongda/` 下、上游 append 区有指向 `zhongda/` 的指针、无产出散落别处/无平行目录；失败 → 回 P4/P6/P7 重落位。
- **未动**：G1–G11 语义、P0–P14 其它程序、§5/§6/§7 形；A1–A6 / V1–V8 未重编号（A7=0/V9=0）。
- **镜像**：两树 SKILL.md + skill-canvas.md SHA256 一致。
- **GN-004**：无 HARD、无 SOFT_BLOCK（task_id `ses_df296fb4bffe8HCR9oBDbhBTqo`）。
- **残留**：R3 沿用（P0–P14 结构可执行，未经真实任务实例回放 = 当前不可判定）。
### 补充（2026-11-24 · 基于 F702 真实回归产物优化：并行图/瓶颈一等输出 + 交付过程分离）

- **触发（真实回归诊断，父层已核）**：用 F702 回归产出（当时 `.trae/documents/zhongda_F702_20261124/`；现落 `.eureka/specs/F702-kernel-potential-release/zhongda/`）发现：4 面被呈现"整体串行、只开 1 面、看不出瓶颈"；细并行（F702 8 个 [P] 组 / 宽度 3）被 4 粗面藏；过程件 P0–P13 与 md + 篮子混放在交付根；人类 md 无 NOW/NEXT/LATER + 瓶颈；未质疑门可否放宽。**真成分** = F702 上游 R15 收口门（真硬约束）；**skill 缺陷** = 把门串行呈现成整体串行、缺并行结构。
- **改动（skill-creator：Canvas→SKILL→Smoke→GN-004；自足单文件、无 refs）**：
  1. **并行图/关键路径/瓶颈 = 一等输出**：§2 增「并行结构（一等输出）」，INDEX 含并行图/关键路径/瓶颈表；P13 输出增「并行结构解析」（就绪面集 / 阻塞面集及阻塞者 / 关键路径 / 瓶颈 / 门后并行宽度）。
  2. **人类 md §7 增段②「NOW/NEXT/LATER + 并行图 + 瓶颈」**（NOW=现开终端+首支线动作+产出；NEXT=门后并行；LATER；瓶颈是谁+"上游硬约束非 skill 限制"+问门可否放宽）；模板含该段；P6 投射指向。
  3. **门质疑/不伪装**：P3「上游硬门→阶段结构+瓶颈+问门可否放宽/pre-gate 更多并行」，明文"不得把门串行伪装成面并行、不得藏进收敛 PASS"；§8 护栏同。
  4. **面内细并行不摊平**：P2 明文保留上游 [P]。
  5. **交付/过程分离**：§2 过程件落 zhongda/process/、不与交付混放；新增 **G12（并行结构显式可见）/ G13（交付过程分离）**；G1–G11 语义不倒退；§3 题改 G1–G13、核心命题合并为一条。
- **Smoke（F702）**：	est_reports/x5-zhongda/smoke-F702.md —— 改后 skill 对 F702 能显式产出：现在并行 1 面(F1) / 瓶颈=R15 门(上游硬约束) / 门后 F2∥F3(宽度 2) / LATER F4 / 面内 [P] 不摊平 / 过程件 process/。**结构 smoke 通过；非 F702 产品执行回放**。
- **行数**：SKILL.md 387 → **401**。
- **镜像**：两树 SKILL + canvas SHA256 一致。
- **GN-004**：无 HARD、无 SOFT_BLOCK（CAUTION-PASS），task_id `ses_df28c8a5cffedmCkzi7PizoNkb`；抓到"双核心命题（G1–G13 vs G1–G11）"重复，已删旧版（现核心命题=1、G1–G11 仅 P13 语境=1）。
- **残留**：R3 仍不可判定（smoke 为结构演示，非真实实例回放；未以"改完/smoke"当回放通过）。
### 补充（2026-11-24 · 基于新版 F702 产物复核增强：全局 GN-004 闸门 + 段②/并行图表硬验证 + 门质疑/宽度上限）

- **触发**：复核新版 F702 zhongda 产物（.eureka/specs/F702-kernel-potential-release/zhongda/）：落位/命名桥接已对；仍缺 ① md 段②（NOW/NEXT/LATER+并行图+瓶颈）② INDEX 并行图表 ③ 门质疑 + 有效宽度≈3→最多3终端。目标：让 agent **稳定**产出。
- **人类增强**：新增「全局 GN-004 闸门」——全部 zhongda 产物完成后须先 GN-004 **全局审查**无 HARD/无 SOFT_BLOCK 才呈裁；per-face 观察不能替代。
- **改动（skill-creator：Canvas→SKILL→Smoke→GN-004；自足单文件无 refs）**：
  1. **全局 GN-004 闸门**：G14 不变量 + 执行序末「全局 GN-004 闸门→无阻断→呈裁；有阻断→回修复审」+ §8/§10「未过不得呈裁/不得宣称可交付」+ md 呈裁处注「本版已经全局 GN-004 无阻断」。
  2. **段②/INDEX 并行图表硬性可验证**：P6「段②必须产、缺=不达标回本步」；P9 V4「md 必含段②、INDEX 必含并行图/关键路径/瓶颈表，缺→FAIL 回 P6」；P12 A4 收口再核；§2 INDEX 最少含并行图表。
  3. **门质疑 + 宽度上限显式**：§7 段②/INDEX 含门质疑（pre-gate 更多可并行 / 门可否放宽；上游硬约束非 skill 限制）+ 有效并行宽度上限（≈3→最多同开 3 终端，4 面不全并行）。
  - **修**：§3 题改 G1–G14、**核心命题唯一**（删除本轮误加产生的旧版重复核心命题；现核心命题=1、G1–G13=0）。
- **行数**：SKILL.md 401 → **403**。
- **Smoke**：`smoke-F702.md` 更新 —— md 段②含 F1 首支线 / 瓶颈 R15 门 / 门后 F2∥F3(宽 2) / LATER F4 / 门质疑 / 有效宽度≈3→最多 3 终端；INDEX 并行图表；流程含全局 GN-004 闸门→呈裁；标注非回放。
- **镜像**：两树 SKILL+canvas SHA256 一致。
- **GN-004**：无 HARD、无 SOFT_BLOCK，task_id `ses_df27746f2ffeN2xp4SdStmPZ04`；确认全局闸门 5 落点 / 段②硬验证 / 门质疑+宽度 / 核心命题唯一(G1–G14) / 自足 / 不宣言回放。
- **残留**：R3 仍不可判定（smoke 为结构演示，非真实实例回放）。