# f24 · 全局双通道测试套装 + 全工程语义映射表 · 执行面（tasks.md）

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：f24 支线**四锚点之「执行面」**（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md / 交接=note.md）。
> **定位**：承载 f24 的**批次 / [P]组 / 三值状态 / 逐次委派台账 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only）。
> **修订记录 v1（2026-10-15）**：初版——逐次委派台账（L1/L2/L3 当前台账层标签，非深度上限；共 34 委派行）+ 逐工作包级双通道测试计划。
> **修订记录 v2（2026-10-15，GN-004 T1 阻断修正 F1/F5）**：B1 主体 **M-01→M-02→M-03 改为串行**（非 [P]）；跨路依赖带 2→**3** 条（新增 R-02→M-05）；M-05 增列 R-02 依赖；`I3`→`L-I3`。
> **修订记录 v3（2026-10-15，GN-004 T1 复审修正 H1–H6）**：B1 主体 **B-00 改为串行前置**（`B-00 → B-01..B-05`，E15），**R-02 提前至 B0**；A-07 增列 A-01..06、B-06 增列 B-01..05、R-01 增列 A-00/B-00 依赖（E17/E18/E19，统一 §三依赖/§九接口口径）；跨路依赖带 3→**4** 条；检查点与 [V] 落点统一（H6）。
> **修订记录 v3.1（2026-10-15，GN-004 T1 复审〔警示放行〕就地修正 F5/F6/F7）**：**F5** L3 台账 **R-02 行 `[P]组` B1 → B0**（对齐权威处 §一/§三/E16/checklist §四）；**F6** **R-04 归一至单一批次 B5**（§一 B1 行剔除 R-04，仅留 B5；§三 B1 内容 `R-01..04` → `R-01, R-03`）；**F7** 见 checklist（CP-f24-1 `R-01..04` → `R-01, R-03`）。**α=18 未变。**
> **修订记录 v4（2026-10-15，跨单元一致性就地修正）**：**G4**——GN-004 T1 台账行状态统一为 **已执行 = 警示放行（v3）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）；同步 spec/note/topology/checklist 各锚 T1 状态表述。仅改本支线目录，未触 core。
> **修订记录 v5（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（批次 §6.1；修订记录内既有指向 topology 的裸节号一并归一为 §三/§四/§五/§6.1/§九）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **修订记录 v6（2026-10-17，W1 启动首批回填）**：B0 前置三叶完成并回填真实 `task_id`——M-00=`ses_eb6f0d676ffe8oMk1GRPsq4ji9`、R-00=`ses_eb6f0bea1ffeIBSc6oVddy69cy`、R-02=`ses_eb6f0a2dfffeNHU3OVaZOp4kbD`；§〇 B0 三值 → 已完成；L1/L2 层未单拉（主线程直派叶，见 L3 行）。仅改本支线目录。
> **修订记录 v7（2026-10-18，B1 主体批次收口回填）**：B1 全部 18 叶执行完毕并回填真实 `task_id` + 三值状态（M-01/02/03、A-00..A-06、B-00..B-05、R-01、R-03）；§〇 B1 三值 → **已完成（携已归因红/受限登记/未执行清单；全绿未整体达成）**。**lineage 登记**（前驱 → 重开，retry_count=1，failure_reason）：M-02 前驱 `ses_eb5e540cbffemnXI3OLLyBoCzr`（证书校验失败）→ `ses_eb5cb1c20ffe5wcQHGRU5XNT4P`；A-01 前驱 `ses_eb5e5274cffethabMeqQ0GoJ5X`（证书校验失败）→ `ses_eb5bd95a0ffep0FKcXHQ4tcBNx`；B-02 前驱 `ses_eb5331692ffeOgQrmEUrPVGJJ7`（任务取消/人类中断）→ `ses_eb21ec58effezeqYLmcmUSaDqF`。M-04/M-05、A-07/A-08、B-06/B-07、R-04/R-05 属后续批（B2~B5），保持待启动。仅改本支线目录。
> **修订记录 v8（2026-10-18，包圆攻坚批启动）**：人类裁定「升级缺陷调查，要包圆」——**B1 收口顺延**，新增 **`ledger/close_gap_ledger.md`**（全部未绿项逐项分类 a/b/c/d + 横向扫查 + 二次证明 + 闸门包）。已实证：A 侧 reanchor/共享核假阳性族隔离重跑绿（L2-a-1/a-3、L5-a test1、L5-b I-06/I-01）；黑盒契约 shadow **58/58 绿**；GN-004 runtime/A3 验证 **30/30 绿**（并发现 module5 旧声明分叉）；B02-V02 prompt 修正后重开绿（awaiting_human + 账本 accepted→question_asked + 请示卡 DOM）。B 侧 65 路径全量分类：已绿 10 / 不可判定 1（E02 机制特征化）/ 待执行 54（按 §六 批次日程）。仅改本支线目录。
> **修订记录 v9（2026-10-21，T3 修正批）**：O1 三值压缩（执行面 28/136 无红 + E2 不可判定 + 未执行面 108 三值登记，不写“全绿”）；O2 CP-f24-3 → **条件闭合（T-2 口径；不含 CP-f24-1 三项未决 + V-f24-2）**；O3 m9 规范化待 B-07b 对账；O4 更新 B4/B5 状态；SB-1 C-f24-5 → 条件通过；SB-2 补 2026-10-20 人类裁 SI 私面替代覆盖（W1 §9.1 / current-note 字段1）。仅改本支线目录。
> **修订记录 v9b（2026-10-19，人类授权落地 + CG 执行；原 v9 重号，按 T3 复审改 v9b）**：**W1–W8 全部落地并复跑绿**（tests/contract 114P；test_u0_blackbox 17P；test_u0_timing 单案绿；module5 115P；r8 24P；ghost include 清零；gn004_chain 1P；fault bridge_restart 1P）；**P1 已落地**（产品源 fail-close + 测试 spy 修正，2P + 同类回归 28P）；**P3 已落地**（module5 GN-004 声明 E3，115P）。**新发现 P4（c）**：GN-004 `write sandbox/public/**` A3+runtime 双侧 allow（治理红线缺口，待产品面修复）；**新发现 P5（c 候选）**：Homura 锚点闸门合规倒挂（B02-V03 批准链部分通过）。**CG-C1 5/5 绿**（V04/V14/D08/V05/V06）；**CG-C2**：B01-G02 绿、B01-G04 edit/webfetch 绿 + apply_patch 不可判定（b 候选）、B02-V03 部分通过 + P5。CG-C3/C4 待续（SI/双实例窗口）。仅改本支线目录。
> **修订记录 v10b（2026-10-21，T3 四审；原 v10 重号，按五审改 v10b）**：L2 四行/L1-f24/B1 状态按 §〇 现状重写（均已完成/条件完成，非“攻坚中”互斥）；T3 四审/五审=警示放行 + SB-A′ 知悉；S-1~S-4 已修正；待人类收尾。仅改本支线目录。
> **修订记录 v12（2026-10-21，人类终裁；原拟 v11 与历史 v11 重号，改 v12）**：B5/CP-f24-0/1/final 已闭合（条件闭合；T3 五审警示放行 + SB-A′ 知悉 + 残余挂账）；R-04 批准（已写 AGENTS，引用）；F24-β 预留；残余 = B-07b / G2 UI / P5 R3/R5/R9。仅改本支线目录。
> **修订记录 v10（2026-10-19，P4/P5 复核 + CG-C3 完成）**：**P4/P5 呈裁材料落盘** `ledger/p4_p5_review.md`（P4：A3 具体组优先 × 核 findLast 键序双证；方案 A 补 GN-004 组 write/edit sandbox/public deny 后置 + 验证判据。P5：U2 gate anchor_ref+claimed 等值 × U3 批准 submission_id+已闭合 键位错位；A/B/C 方案 + 验证判据）。**CG-C3 双腿 PASS**（SI 私面 F-KILL-KERNEL / F-KILL-BRIDGE + 红先证 + 器械自检）；**连带共享面事故已登记**（停 dev-11 连带核 4096/桥 8770；桥 f31 守护 28s 自愈，核经 ensureReady 恢复；全文 `close_gap/cg_c3/00_incident_sharedface_cascade.md`）。**CG-C4 资源门未执行**（avail 8059 < 双栈+硬余量；第二手段与前置见 ledger §九）。known_diffs 追加 §九。仅改本支线目录。
> **修订记录 v11（2026-10-19，P4/P5 修复批推进 + case C 卡死登记）**：人类裁「按 A 修复」+ GN-004 审=警示放行（必改 F3〔P4 canonical 落地〕/F8〔P5 closure 同源〕）。**P4 代码阶段完成**：a3_declaration 补 GN-004 `write sandbox/public/** deny`（后置）+ 测试更新 → **module3 333 passed / module5 115 passed**；变更档 = `20261019_模块3_P4_GN004沙盒保护修复.md`。**P4 内核 config 阶段（F3 落地）执行中卡死**——case C：单条 task 调用（「P4 内核 config canonical 落地」）返回 error 后父会话不恢复（归因 = `.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`）；**未完成**。**P5 未开始**（变更档已写 = `20261019_模块0_P5_锚点准备升格对象.md`）。P4/P5 预快照在案（`close_gap/p4p5_presnap/`）。L1（`ses_eb60c5603ffeoRjgNFUFR5qEKj`）依 R4 卡死弃用，后继按新会话接续。仅改本支线目录。
> **编号说明（2026-10-20）**：本文件出现两个 `v8`（前一条 2026-10-18 包圆攻坚批 / 本条 2026-10-18 W1 续推批）——为历史原样保留，不覆写；后续编号以内容为准。 本轮另见 `v10`（2026-10-19 P4/P5+CG-C3）与 `v10b`（2026-10-21 T3 四审）——后者为原 v10 重号改名，历史原样保留，不覆写；编号以内容为准。
> **修订记录 v8（2026-10-18，W1 续推批：GN-004 T2 + 层委派回填）**：**L1-f24 真实 task_id 回填** = `ses_eb60c5603ffeoRjgNFUFR5qEKj`（2026-10-17 21:01 主线程单拉；B1 全链 → 10-18 续推收尾批 6 叶〔A-05/A-06/B-02..B-05〕）；**GN-004 T2（CP-f24-1）已执行 = 警示放行（观察项 6）**，task_id = `ses_eb19ffb41ffewGp3vPUgit0qrA`；**CP-f24-1 保持未闭合**（三项待人类裁决，详见 checklist §四）。仅改本支线目录。

> 状态三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（对齐 rules-5 §二）。

---

## 〇、执行模型与批次总览

- **执行模型（人类裁决㉓）**：主线指挥、**委派**执行；f24 内部**四路并行委派 + 深度嵌套**（裁决㉔）。
- **批次（依 topology §6.1）**：

| 批次 | 内容 | [P] | 三值 |
|---|---|---|---|
| B0 前置 | M-00, R-00, **R-02** | [P]×3 | 已完成（2026-10-17） |
| B1 主体 | A-00..A-06；**B-00（串行前置，待 R-02）**；**B-01..B-05**（待 B-00）；R-03（[P]）；**R-01（待 A-00/B-00）**；M-01 → M-02 → M-03（**串行**，非 [P]） | 大量 [P]（M 路内部串行；**B-00 为 B 路串行前置**） | **已完成（携已归因红/条件完成；B1 收口 2026-10-18；CP-f24-1 三项未决）** |
| B2 覆盖合并 | M-04 | — | **已完成（2026-10-20，表侧；待 GN-004 复审）** |
| B3 表定稿 | M-05（[V] V-f24-3） | — | **已完成（表侧，2026-10-20；V-f24-3 已批准知悉并冻结）** |
| B4 审计+复跑 | A-07（依赖 M-05 + **A-01..06**）；B-06（依赖 M-05 + **B-01..05**）；A-08；B-07 | 部分 [P] | **已完成（2026-10-21；A-08 全量补口 + B-07a 13 案 + R-04/R-05 见 B5）** |
| B5 终检 | R-05；R-04（[V] V-f24-1） | — | **已完成（2026-10-21 人类终裁）**——R-04 批准（已写 AGENTS，引用）；R-05 条件通过；CP-f24-final 条件闭合；残余挂账 = B-07b / G2 UI / P5 R3/R5/R9 |

- **检查点**：CP-f24-0 **已闭合（V-f24-4 批准冻结）**｜CP-f24-1 **已闭合（V-f24-2 批准；T-2 三项关闭）**｜CP-f24-2 **已闭合（V-f24-3 批准冻结）**｜CP-f24-3 **条件闭合（T-2；CP-f24-1 已闭合）**｜CP-f24-final **已闭合（条件闭合；T3 五审警示放行 + SB-A′ 知悉 + 残余挂账）**。**F24-β 预留** = `.trae/specs/f24-beta-final-freeze/`（未启动）。**攻坚台账 = `ledger/close_gap_ledger.md`**。
- **资源纪律（`§4.15/§4.16`）**：单次测试 **≤5min**；脚本内建 **deadline + 迭代上限 + 资源阈值断言**；测试装置 **禁可见窗**；多开按 **offset 领用**；spawn 前检查空闲内存 ≥6144MB。

---

## 一、逐次委派台账（`rules-0 §四-11` / `rules-7`）

> **层标签说明**：本节 L1/L2/L3 = **当前台账层标签，非深度上限**；委派深度自定、不设上限（`rules-7 §十一` / 本支线 topology §七）。

> **字段不可删减。** `actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；**禁止填状态描述**。主线程内联任务注明"主线程（非subagent）"。

### 1.1 L1 — 支线级委派

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L1-f24 | — | `parallel-sub-agent` | 执行 f24 全局双通道套装 + 映射表（委派四路） | 隔离启动；仅传受保护上下文（本四锚 + f13 原料路径 + 双通道纪律）；不带未闭合判断 | 映射表 + 通道 A/B 套装 + 基线 + 探针索引 | `.trae/specs/f24-*/` | 回退 F13 一次性扫测台账 | ses_eb60c5603ffeoRjgNFUFR5qEKj | B1 已完成（携已归因红/条件完成；CP-f24-1 三项未决） |

### 1.2 L2 — 四路委派（并行）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L2-M | [P]① | `parallel-sub-agent` | Route M：全工程语义映射表 | 隔离；仅传 f13 覆盖矩阵/缺陷台账/案卷 + 条目 schema §6.1 | semantic_map.md | `.trae/specs/f24-*/ledger/` | f13 覆盖矩阵（既有） | 未单拉（主线程直派叶，见 L3 行） | 已完成（M-00..M-05；M-05 定稿；V-f24-3 已批准冻结） |
| L2-A | [P]② | `parallel-sub-agent` | Route A：通道 A 全局套装 | 隔离；仅传 f13 B0–B6 资产 + `§4.10` 分层 | channelA/ 六层 + runbook | `test_reports/f24/channelA/` | f13 B0 基线 | 未单拉（主线程直派叶，见 L3 行） | 已完成（A-00..A-08；A-07 66/66 补口；A-08 全量含 L5 SI） |
| L2-B | [P]③ | `parallel-sub-agent` | Route B：通道 B 全局套装 | 隔离；仅传既有探针索引 + `§4.13` + 触发路径 | channelB/ 五组 + runbook | `test_reports/f24/channelB/` | f13 B3–B7 案卷 | 未单拉（主线程直派叶，见 L3 行） | 已完成（B-00..B-07；B-06 审计；B-07a 12 pass/green（G2 UI 环待核）+ E2 undecidable + 0 red；B-07b 独立） |
| L2-R | [P]④ | `parallel-sub-agent` | Route R：回归基线 + 复跑入口 + 协调 | 隔离；仅传 test_reports 现状 + 各支线目录清单 | baseline + runbook + 索引 + 边界 + 请求 | `test_reports/f24/` + `ledger/` | test_reports 现状 | 未单拉（主线程直派叶，见 L3 行） | 已完成（R-00..R-05；R-04 待批；R-05 条件通过，未闭合） |

### 1.3 L3 — 叶工作包委派（逐次委派一行）

> 每行 = 一次委派（叶）。`上下文隔离 brief` 列给出该叶的隔离要点；`预期产物` = 该叶交付物；字段同 L2。

**Route M（6 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-M-00 | B0 | `parallel-sub-agent` | 映射表口径与骨架（轴/schema/覆盖口径/**覆盖边界 = f13 ∪ T17**） | 只传备忘点 2 + f13 覆盖矩阵结构 | semantic_map.md（骨架 + 覆盖边界 + 边界外抽样反向核对） | ledger | 无 | ses_eb6f0d676ffe8oMk1GRPsq4ji9 | 已完成 |
| L3-M-01 | B1（**串行**） | `parallel-sub-agent` | 语义条目抽取（机制/传导/渲染/逻辑） | 只传 f13 CS-01..CS-19 + 骨架 | 语义条目段 | ledger | f13 覆盖矩阵 | ses_eb60960eeffeEjpYxgJVdHO2OS | 已完成（§5.1 = 21 行） |
| L3-M-02 | B1（**串行**，接 M-01） | `parallel-sub-agent` | 坑条目抽取（缺陷台账/红锚/历史坑） | 只传 f13 `D-*`/`OB-*` + 骨架 | 坑条目段 | ledger | f13 缺陷台账 | ses_eb5cb1c20ffe5wcQHGRU5XNT4P | 已完成（§5.2 = 61 行；lineage：前驱 ses_eb5e540cbffemnXI3OLLyBoCzr 证书失败） |
| L3-M-03 | B1（**串行**，接 M-02） | `parallel-sub-agent` | 动作条目抽取（T17 人类 + MDLT 案卷 + 探针动作） | 只传 T17 四场 + case1~67 清单 + 骨架 | 动作条目段 | ledger | f13 案卷 | ses_eb5bd87a1ffeULCv7GThnxOxQX | 已完成（§5.3 = T17 4 + case1~67 = 71 行；41 行携未归因简语，M-04/M-05 处置） |
| L3-M-04 | B2 | `parallel-sub-agent` | 覆盖断言（每条挂通道/判据/复算/基线值） | 只传三谱条目段 + 判据口径 | 覆盖断言段 | ledger | 三谱条目 | 主线程（非subagent；2026-10-20 内联执行） | 已完成（§七 + `test_reports/f24/m04/m04_audit.py`；153/153 四要素；来源 21/61/71 全对齐；红先证 **RED×10 + GREEN×1**；套件侧已执行：A-07/B-06（设计面 136/136、执行面 28/136（15 完整 + 13 部分））） |
| L3-M-05 | B3 | `parallel-sub-agent` | 映射表定稿 + 复用说明 | 只传覆盖断言段（+ R-02 索引，**E14**） | 定稿 + 复用说明（写 `reuse_index.md` 引用段） | ledger | 覆盖断言段 | 主线程（非subagent；2026-10-20 内联执行） | 已完成（表侧定稿 + `reuse_index.md §五之二`；**[V] V-f24-3 人类 2026-10-20 批准知悉并冻结**；套件侧已执行：A-07/B-06（设计面 136/136、执行面 28/136（15 完整 + 13 部分））） |

> **Route M 内部次序（v2 / E1/E2/E13）**：M-00 →〔M-01 → M-02 → M-03（**串行**，同写 `semantic_map.md`）〕→ M-04 → M-05；三者**不得**并行委派。M-05 另须待 **R-02**（E14）。

**Route A（9 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-A-00 | B1 | `parallel-sub-agent` | 通道 A runbook + L0–L5 分层清单 | 只传 `§4.10` 分层 + 分片纪律 | runbook.md | channelA | 无 | ses_eb6094ebaffeU2ap8gOkRw0H9x | 已完成（channelA/runbook.md；六层清单 + 115 片计划） |
| L3-A-01 | B1 | `parallel-sub-agent` | L0 静态/契约层套件 | 只传 f13 B0/B1 资产 | L0 输出 | channelA/L0 | f13 B0 | ses_eb5bd95a0ffep0FKcXHQ4tcBNx | 已完成（部分：3/4 绿 + L0-a 9F 已归因黑盒契约债务；lineage：前驱 ses_eb5e5274cffethabMeqQ0GoJ5X 证书失败） |
| L3-A-02 | B1 | `parallel-sub-agent` | L1 进程内逻辑层套件 | 只传 f13 B0 基线（modules/模块8·9·10/cherry4/renderer） | L1 输出 | channelA/L1 | f13 B0 基线 | ses_eb5bd7645ffek541sOfqaC0f0u | 已完成（部分：96 片 89 绿 + 7 红全归因；0 不可判定） |
| L3-A-03 | B1 | `parallel-sub-agent` | L2 跨进程契约层套件 | 只传 f13 B0/B2（桥/U6/IPC/消费方 schema） | L2 输出 | channelA/L2 | f13 B0 | ses_eb5e50f6affeYvNNmpAJZW6wuq | 已完成（部分：8 片 4 绿 + 4 红全归因；双拒绝成对 + 红先证在案） |
| L3-A-04 | B1 | `parallel-sub-agent` | L3 真实进程集成层套件 | 只传 f13 B2（tests/integration） | L3 输出 | channelA/L3 | f13 B2 | ses_eb562f9dbffe91ngBGJLivOhOh | 已完成（部分：L3-a/c 绿 + L3-b 1 红已归因；coldstart 排除登记；私有核/桥，共享面零触碰） |
| L3-A-05 | B1 | `parallel-sub-agent` | L4 全栈 E2E 黄金路径 | 只传黄金路径集 | L4 输出 | channelA/L4 | f13 B2/B3 | ses_eb1e97f59ffeqMMai4tAoffpG6 | 已完成（offset-11 适配版；g1/g2/g3 绿；自检 3/3 + 红先证 6/6） |
| L3-A-06 | B1 | `parallel-sub-agent` | L5 故障注入层 | 只传 f13 B6 故障注入族 | L5 输出 | channelA/L5 | f13 B6 | ses_eb21eaf7effeFXoDMZ4Nn2S5N6 | 已完成（部分：L5-a 2 红/L5-b 4P+2F 全归因；L5-c 共享面=当前不可判定登记） |
| L3-A-07 | B4 | `parallel-sub-agent` | 通道 A 覆盖审计（矩阵三态 + 盲区 + 红先证） | 只传六层输出 + M-05 映射表 | coverage_audit.md | channelA | f13 B1 矩阵 | ses_ea8d5ac67ffeb0tOVo2vmIrods | 已完成（189 格 0 空；✅49/⛔42/➖97/➠1；A 覆盖 63/66；RED7/GREEN7；F-01/F-02/OB-15/22/24 未闭合；C-f24-2 待 A-08） |
| L3-B4-lead | B4 | `general`（group lead） | B4 组级包：R-00b + A-08 静态片 + B-07a 准备 | 只传 A-01..06/B-01..05 + R-00 + M-05 | `b4/package.md` | `test_reports/f24/b4/` | R-00 基线 | ses_ea8248caaffeZi0YJg6YeGkEoE | 已完成（组级包；0 子叶内联） |
| L3-A-08 | B4 | `general`（B4 组内叶） | 通道 A 全局复跑（一键 + 数字链核对） | 只传 A-01..06 + R-00 基线 | rerun.md | channelA | R-00 基线 | ses_ea8248caaffeZi0YJg6YeGkEoE（lead） | **条件完成（T-2 口径）**：L0–L2 5112 tests；Live L3/L4 绿；L5 SI 替代绿（a 2P/b 6P/c 核桥杀复起）；L1-g 81/5 组 80 pass + FV-2；m9 35 命令 0 red；A-07 66/66 |

**Route B（8 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-B-00 | B1（**串行前置**，待 R-02） | `parallel-sub-agent` | 通道 B runbook + 触发路径清单 | 只传既有探针索引（R-02）+ `§4.13` | runbook.md（触发/判据/陷阱） | channelB | 无 | ses_eb6093a45ffeFZeIt92lCQGZGB | 已完成（channelB/runbook.md；65 路径 = 63 复用 + 2 新增） |
| L3-B-01 | B1（**待 B-00**） | `parallel-sub-agent` | 黄金路径组 MDLT（CS-01/02/03/19） | 只传黄金路径触发+判据 | golden/ 案卷 | channelB/golden | f13 B3 | ses_eb56309bfffegCeOzORFOe75Mm | 已完成（G1/G2/G3 3/3 PASS；G2 UI 环待核登记；自检+红先证在案） |
| L3-B-02 | B1（**待 B-00**） | `parallel-sub-agent` | 治理链组 MDLT（CS-04~CS-11） | 只传治理链触发+判据 | governance/ 案卷 | channelB/governance | f13 B4 | ses_eb21ec58effezeqYLmcmUSaDqF | 已完成（B02-V01 两轮 4/4 PASS；V02~V14 未执行登记；lineage：前驱 ses_eb5331692ffeOgQrmEUrPVGJJ7 中断取消） |
| L3-B-03 | B1（**待 B-00**） | `parallel-sub-agent` | 并发/委派组 MDLT（CS-12~CS-16, CS-19-a） | 只传委派触发+判据 | delegation/ 案卷 | channelB/delegation | f13 B5 | ses_eb1fa8983ffe6RsVpphJKY9Rlf | 已完成（CS-12 两轮绿 + 三方对账 K2C/C2K=0；嵌套/并发等子案未执行登记） |
| L3-B-04 | B1（**待 B-00**） | `parallel-sub-agent` | 故障/破坏组 MDLT（CS-18 + 注入 + 对账） | 只传故障触发+判据 | fault/ 案卷 | channelB/fault | f13 B6 | ses_eb1b876dcffeoBfcL44glzhqBE | 已完成（F1 断连/F2 重放/F3 三方对账绿；F-10/F-11 杀核杀桥=当前不可判定登记；红先证 27/27） |
| L3-B-05 | B1（**待 B-00**） | `parallel-sub-agent` | 边缘/组合组 MDLT（X-1~X-8 + 深度/长会话/大文件/风暴/账本） | 只传边缘清单+判据 | edge/ 案卷 | channelB/edge | f13 B7 | ses_eb1d4a0c9ffeo7ZNHvln5h0Skx | 已完成（E1/E3 绿；E2 高频=当前不可判定（M3 未达核，机制特征化）；15 项未执行登记） |
| L3-B-06 | B4 | `parallel-sub-agent` | 器械自检 + 红先证全案审计 | 只传五组案卷 + M-05 映射表 | selfcheck_audit.md | channelB | f13 案卷记录 | ses_ea8d59d04ffeTh2RQcsUQEb3VS | 已完成（13 案；自检 pass12/partial1；红先证 13/13；136 设计面全覆盖 / 执行面 28/136；65 路径执行 7；C-f24-3 未闭合） |
| L3-B-07 | B4 | `general`（B4 组内叶） | 通道 B 全局复跑（分片 ≤5min/片） | 只传 B-01..05 + R-00 基线 | rerun.md | channelB | R-00 基线 | ses_ea8248caaffeZi0YJg6YeGkEoE（lead） | **条件完成（T-2 口径）**：B-07a 12 pass/green（G2 UI 环待核） + E2 undecidable + 0 red；**执行面 28/136 无红（15 完整 + 13 部分）；E2 当前不可判定；未执行面 108 条三值登记（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）**；B-07b 独立批次 |

**Route R（6 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-R-00 | B0 | `parallel-sub-agent` | 改前基线快照（数字链 + 环境指纹） | 只传 f13 B0 基线 + 环境探测口径 | baseline/ | `test_reports/f24/` | 无 | ses_eb6f0bea1ffeIBSc6oVddy69cy | 已完成 |
| L3-R-01 | B1 | `parallel-sub-agent` | 可复跑入口（runbook，内建护栏/分片） | 只传 A-00/B-00 runbook + `§4.16` 护栏 | runbook.md | `test_reports/f24/` | 无 | ses_eb533086affe3XeGeq2CLSpJPr | 已完成（test_reports/f24/runbook.md 在案；full/incremental 两档 + 三值状态表） |
| L3-R-02 | B0 | `parallel-sub-agent` | 可复用探针资产索引 | 只读 `test_reports/**`（标来源/路径/触发/判据） | reuse_index.md | ledger | 无 | ses_eb6f0a2dfffeNHU3OVaZOp4kbD | 已完成 |
| L3-R-03 | B1 | `parallel-sub-agent` | 局部/全局协调边界声明（**[V] V-f24-2**） | 只传各支线目录清单 + L-I3 分工铁律 | coordination_boundary.md | ledger | 无 | ses_eb6092c90ffeH2uPZG1WuAQQb2 | 已完成（coordination_boundary.md；B-1~B-9/C-1~C-5/RQ-5；V-f24-2 待主线程裁决） |
| L3-R-04 | B5 | `general`（单叶） | AGENTS 变更请求（只出请求） | 只传 §4.10/4.13 现状 | agents_change_request.md | ledger | 现行 AGENTS.md | 主线程（收口批内联） | 已完成（7 条请求；待 s0401 + V-f24-1 人类批准） |
| L3-R-05 | B5 | `general`（收口批） | 终检（表↔双通道 + 零劣化 + 复用） | 只传 M-05/A-07/A-08/B-06/B-07/R-00 | final_check.md | ledger | — | 主线程（收口批内联） | 已完成（条件通过；f24 总体待 T3/V-f24-1） |

> **降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（`general_purpose_task`）并保持台账可追溯。
> **lineage**：同阶段重开时，新 `actual agent id` 保留前驱为 `previous_id`，追加 `retry_count` / `failure_reason`。

### 1.4 审查装置台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| GN-004-T1（本支线规划） | — | `GN-004` | 组织审查结论 | 本目录 | 缺失（主线程直接拉起，未回填真实 ID） | 已执行=警示放行（v3） |
| GN-004-T2（CP-f24-1） | — | `GN-004` | 检查点审查 | 本目录 | ses_eb19ffb41ffewGp3vPUgit0qrA | 已执行=警示放行（CP-f24-1 待三项人类裁决） |
| GN-004-T2b（CP-f24-2 / M-04+M-05） | — | `GN-004` | 覆盖断言 + 表定稿审查（三轮） | 本目录 + `test_reports/f24/m04/` | R1=ses_eaa60fc51ffeG32iCjfCXg5ig1；R2=ses_eaa5524dfffeFt60RDNMbWZ15D；R3=ses_eaa4c0b8effeR0AhTye8CozjmY | R3=警示放行（无 SOFT_BLOCK；剩 4 项文档修正后呈 V-f24-3） |
| GN-004-P5-R2（P5 修复实现复审） | — | `GN-004` | P5 4 项缺陷 + 分级闸门 + 红先证独立复审 | 本目录 + `ledger/close_gap_ledger.md §十二` | ses_eaadf49cdffeC7uaFGlXSh3prW | 已执行 = **阻断**（H1/H2 已修；H3 待人类裁） |
| GN-004-T3（交付前） | — | `GN-004` | 交付前审查 | 本目录 | **当前不可判定**（主线程未回填；rules-7 §三） | **已执行 = 五审警示放行；SB-A′ 已送达/知悉；task_id 当前不可判定** |

---

## 二、Task Dependencies（任务依赖）

- B0（M-00, R-00, **R-02**）→ B1（M-01..03, A-00..06, **B-00 → B-01..05**, R-01, R-03）
- M-00 → **M-01 → M-02 → M-03（串行，同写 `semantic_map.md`，E13）** → M-04 → M-05
- M-05 → A-07, B-06, R-05；A-01..06 → A-08；B-01..05 → B-07；R-00 → A-08, B-07；**R-02 → M-05（E14）**
- **B-00 → B-01..05（E15，B-00 串行前置）**；**R-02 → B-00（E16）**
- **A-01..06 → A-07（E17）**；**B-01..05 → B-06（E18）**；**A-00, B-00 → R-01（E19）**
- {M-05, A-07, B-06, A-08, B-07} → R-05（终检，E5 五输入）
- **跨路依赖带（4 条）**：映射表 M-05 → 审计/终检 A-07/B-06/R-05；基线 R-00 → 复跑 A-08/B-07；**索引 R-02 → B-00/M-05（E16/E14）**；**{A-00, B-00} → 复跑入口 R-01（E19）**
- f24 依赖 f23（规则类判据对齐）；f24 是其余支线的**测试装置基线**（交付 = C-f24-5）

---

## 三、双通道测试计划（逐工作包级）

> **原则**：两通道全绿才进（人类）终验；缺通道 B = 计划不完整（`AGENTS.md §4.10/§4.13`）。**每案先做器械自检 + 红先证**。
> **本支线的特殊性**：f24 **本身就是双通道套装的建造者**——其"被测试对象"= 全局套件的**可复跑性与完整性**；其"测试手段"= 下述逐 WP 的通道 A（一致性/静态断言）+ 通道 B（复跑时观察行为链是否与映射表一致）。

### 3.1 通道 A（过饱和机械化）

| WP 组 | 机械化断言 | 复算命令 | 红先证 |
|---|---|---|---|
| M-00..M-05 | 条目 schema 必填字段齐；覆盖性计数（语义/坑/动作三谱条目数 vs 来源计数）；无未标注开放项 | `python test_reports/f24/m04/m04_audit.py`（期望 `issues=[]`；`--selftest` RED×10+GREEN） | 预删一条条目 / 清空字段 / 注入余项 → 审计须红 |
| A-01..A-06 | 各层套件输出数字链 vs R-00 基线零劣化 | 各层 runbook 命令（分片 ≤5min） | 预植入一处劣化 → 断言须红 |
| A-07 | 覆盖矩阵三态无空格；盲区扫描 ≥3 格反向验证 | 矩阵计数（格数 vs 三态行数） | 预删一格三态 → 空断言须红 |
| B-01..B-05 | 触发路径清单覆盖映射表行为类条目；判据为机判型（等值/计数/结构） | 路径清单 vs 映射表核对 | 预删一条触发路径 → 红 |
| R-00..R-05 | 基线快照字段齐（数字链+环境指纹）；索引路径有效；请求格式合规 | 字段清单断言 + 路径存在性 | 预删一字段 → 红 |
| 全局 | 表↔双通道**双向覆盖**：语义条目 ↔ 通道判据（无漏无余） | 交叉计数断言 | 预删一条映射 → 红 |

### 3.2 通道 B（MDLT · 提示词注入 → 端到端行为链 → 逐环机判）

| WP 组 | 触发路径 | 机判判据（等值/计数/结构） | 已知陷阱规避 |
|---|---|---|---|
| B-01 黄金路径 | 受控 textarea 原生 setter + input + Enter 注入会话消息 | 提示词 → 事件流行与内容 → 会话状态迁移 → 账本/治理事件 → UI 呈现 → 导出产物，**逐环等值/计数** | 器械自检（注入内容核侧可检索）；DOM 文本无分隔连读（`seq` 正则不可靠）；rAF 节流 ~1Hz |
| B-02 治理链 | 注入触发 A3/EC-7/裁决/上交 的提示词 | 信封 schema 对齐 + 状态机段序单调 + deny 落账 + MD5 不变，逐环机判 | 主进程 bundle 不热加载（改 collector/orchestrator 须重启）；锚点命中 0 不得报"渲染缺陷" |
| B-03 并发/委派 | 注入触发嵌套委派/并发/异步的提示词 | children 计数 + parentID 链 + 状态互不覆盖（计数/结构） | 深度命令；UI 下钻依赖登记（不可满足须形式化登记） |
| B-04 故障/破坏 | 故障注入（杀核/杀桥/断连/重连/重放/超时） | 恢复后账实一致（三方对账核/DB/环等值/计数） | 判据须区分"压缩"与"裁剪"（overflow:hidden 陷阱） |
| B-05 边缘/组合 | 边缘/组合触发路径（X-1~X-8 等） | 三值结论 + 无新分叉（或逐条归因） | 环境不可测项 → 形式化登记"当前不可判定" |
| **全局复跑 B-07** | 一次按分片复跑全部触发路径 | 各片 ≤5min 内全绿；对照 R-00 一致 | 装置禁可见窗；offset 领用；spawn 门前查内存 |

> **红线**：`器械自检`（reload/DOM/注入/进程 四类，至少一类可证"观测动作确实发生"）+ `红先证两跑制`（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）。任一项不成立 → 该案判"当前不可判定"。**不得以"UI 点选通过"代替行为系统活测。**

### 3.3 证据落点

`test_reports/f24/`（`channelA/`、`channelB/`、`baseline/`、`runbook.md`：通道 A 输出、通道 B 探针记录、红先证两跑记录、器械自检证据、基线快照）+ `.trae/specs/f24-*/ledger/`（映射表、探针索引、协调边界、AGENTS 请求、终检）。

---

## 四、追加批（append-only）

> f24 执行中若暴露**新语义/新坑/新动作**（人类反馈、修正、局部功能追加——备忘点 2 明示"不断追加"），以**新追加批**入场（自带闭合判据/负责人/回退点），**追加进映射表（append-only）+ 补对应通道判据**，**不覆写既有基线**。
> **契约/受保护面变更**（`public/`、`.trae/rules/`、`AGENTS.md`）不在本支线写面内——只登记为请求，走 s0601 / s0401 / 人类流程。

| 批号 | 日期 | 来源 | 登记内容（不覆写既有基线） |
|---|---|---|---|
| B1-收口 | 2026-10-18 | B1 主体批次执行暴露的未执行/受限项 | ① 通道 B 组内未执行路径：B02-V02..V14、B03 嵌套/并发/异步/二次召回、B04 F-01..F-09/F-12..F-16、B05 15 项——均在各自 `summary.md` 未执行清单登记；② 通道 A：L5-c 共享面注入 = 当前不可判定登记；A-01 L0-a 9F / A-02 7 红 / A-03 4 红 / A-04 1 红 / A-06 红族 = 已归因（既有债务/环境条件/测试资产滞后），非劣化；③ B-04 F-10/F-11 杀核杀桥 = 当前不可判定登记（共享面禁单方杀）。以上后续以追加批推进；M-04/M-05、A-07/A-08、B-06/B-07、R-04/R-05 为既有批次（B2~B5），不属追加批。 |
| CG-包圆攻坚 | 2026-10-18 | 人类裁定（B1 收口顺延） | 新增 `ledger/close_gap_ledger.md`：A 侧 18 条目 a/b/c/d 分类（a 类假阳性隔离重跑绿 9 项〔含跨层〕；b 类 shadow 58/58 + 验证 30/30 + 8 项变更请求；c 类 P1/P2/P3）；B 侧 65 路径分类（已绿 10 / 不可判定 1 / 待执行 54）与 CG-C1..C4 批次日程；横向扫查矩阵 7 族。 |
| P5 修复批 | 2026-10-19 | 人类裁 ③=A / ④分级闸门 | P5 4 项缺陷全处置 + 分级锚点闸门（T0/T1/T2 + deny + escalate）；`ses_eab3d1d0dffeGCpVEVmGvlhlWa`；测试 22 新增 + module2 164 + module3 333 + module0 治理四文件 99 全绿（module0 全目录另有 3F = 既有 reanchor×共享核假阳性族）；`ledger/close_gap_ledger.md §十三`。**2026-10-20 更正**：原记「module0 治理 115」与证据不符，按 `p5_fix/evidence.md` 更正为 99。 |
