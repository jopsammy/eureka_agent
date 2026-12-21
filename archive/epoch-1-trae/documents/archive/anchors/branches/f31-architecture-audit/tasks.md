# f31 架构审计与清理 · 执行面（tasks.md）——Eureka Agent

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：f31 四锚「执行面」。**定位**：承载 f31 的**批次 / [P]组 / 三值状态 / 逐次委派台账 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不复述。**
> **生命周期**：滚动；新工作走**追加批**（append-only，§六）。
> **修订记录 v1（2026-10-15）**：初版——13 工作包逐次委派一行台账 + 双通道测试计划（通道 B 原判"不适用"；**现行按 WP 三分类，见 §3.2**）。
> **修订记录 v2（2026-10-15，跨单元一致性就地修正）**：GN-004 T1 台账行（§一 装置台账 + §四 汇总视图两处）回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（批次 §6.1）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **修订记录 v4（2026-10-17，W1 启动首批回填）**：B0 前置两叶完成并回填真实 `task_id`——A-00=`ses_eb6f086a3ffeJbr8vcucZDMvxl`、B-00=`ses_eb6f06991ffevFA60U9R1fQb6h`；§〇 B0 三值 → 已完成；L1/L2 层未单拉（主线程直派叶，见 L3 行）。仅改本支线目录。
> **修订记录 v5（2026-10-17，B1 审计主体首批回填）**：A-01/A-02 两叶完成并回填真实 `task_id`——A-01=`ses_eb602ca33ffe3G2YnN0YMRmwz0`、A-02=`ses_eb602bc4bffesH29fRHUewkGoQ`；§一 A-01/A-02 行 + §四 汇总视图同步（进行中 3/7）。仅改本支线目录。
> **修订记录 v6（2026-10-17，B1 二批回填）**：A-03/A-04/A-05/A-06 四叶完成并回填真实 `task_id`——A-03=`ses_eb5e43e1bffeTB1YWbtTanehw5`、A-04=`ses_eb5cfe5ebffejFRxilT2z7eLRV`、A-05=`ses_eb5b95d9fffeQL7So14tJ6GpEv`、A-06=`ses_eb5b952ddffevRKV90wS1nArqf`。仅改本支线目录。
> **修订记录 v7（2026-10-17，B1 全批完成登记）**：B-01/B-02 两叶完成并回填真实 `task_id`——B-01=`ses_eb5934521ffeMAH4L4IVmYn70L`、B-02=`ses_eb57eea67ffe4QcwqYuVx12n8I`；§〇 B1 三值 → 已完成；§一/§四 汇总视图同步（A 路 7/7、B 路 3/3）。**B1 审计主体批 8 叶全完成（2026-10-17）**；收口级复算见 `test_reports/f31/vb-common/`；CP-f31-1 的 GN-004 T2 待主线程拉起。仅改本支线目录。
> **修订记录 v8（2026-10-18，C-01 完成回填）**：C-01 叶完成并回填真实 `task_id`——C-01=`ses_eb21ffebbffeHFkCAnXM0QJ1VH`；§〇 B2 → 进行中（停 G-f31-2 门）；§一/§四 同步。C-01 产出 = `ledger/reconcile_C01.md`（39 项：保留 4 / 呈裁 32 / 无法判定 3；呈裁题 Q1~Q9，B-00 §七 7 项全折入）+ `test_reports/f31/c01/`（独立核验 41/41 + 断言六检查 + RED×3/GREEN）。仅改本支线目录。
> **修订记录 v9（2026-10-18，G-f31-2 裁定回执落账）**：人类批复 Q1~Q9（2026-10-18）——Q1/Q2/Q4/Q7/Q8 批准（→ 执行期处置清单）；Q5 暂缓（延迟至 S5 收尾收口/分发打包前）；Q6 全保留 + 分发打包指示（单列条目）；Q3/Q9 待补解释重裁。回执区落 `reconcile_C01.md §九`（Q6 全文逐字）。C-02 批次启动（消费裁定 + 32 呈裁项 + B 路 18 项 + Q3/Q9 补解释材料）。仅改本支线目录。
> **修订记录 v10（2026-10-18，C-02/Q3 回填）**：C-02 完成回填——`ses_eb0c88efeffewM23CG4WbJ6r7S`（`cleanup_list.md`：58 项 = 39 C01 + 18 B + 1 指示；闸门分布行计 G-f31-1=21/G-f31-3=21/G-f31-4=14/G-f31-2=4/N-A=24；执行期待办 9）；Q3 补解释完成回填——`ses_eb0c88242ffe2L7tEtVWylb4eI`（`clarify_Q3.md`）；§一 增 1.5 附批表；§〇/§四 同步。仅改本支线目录。
> **修订记录 v11（2026-10-18，Q9 回填 + B2 主体完成）**：Q9 补解释完成回填——`ses_eb0aed351ffezaadQ4UmD8VQn8`（`clarify_Q9.md`：T1~T7 六标签 + 速览表；断言 7/7 + 6/6）；§1.5/§四 同步（2/2）。**B2 主体（C-01 + C-02 + 补解释）全完成**；现待 **G-f31-2 重呈（Q3/Q9）**；C-03 待重裁回流后启动。仅改本支线目录。
> **修订记录 v12（2026-10-18，C02-054 说明回填）**：C02-054 专项说明完成回填——`ses_eb07e53abffep4R8UAB0UGbiLC`（`clarify_C02-054.md`：双树字节级复核 = 公共 113 / 等同 85 / 差异 28，85 口径逐位复现；四选项 a/b/c/d；RED×4/GREEN）；§1.5/§四 同步（3/3）。**重呈材料包 = Q3 + Q9 + C02-054 三件齐**。仅改本支线目录。
> **修订记录 v13（2026-10-18，二轮重呈裁定回执落账）**：Q3/Q9/C02-054 二轮回执入账——`reconcile_C01.md §九` 重呈区 + `cleanup_list.md §九` 改置映射（append 优先）。Q3 = 采纳三项建议 + 附加指示（上游技能清收另立支线，f31 登记）；Q9 = T1~T5/T7 保守档定稿、**T6 核实完成 → 切除呈裁**（2.0 路线确认；`cherry-studio/` = v1.9 的 git 宿主，直接删除将摧毁 v1.9 git 根基 → `ledger/exec_t6_cherry_route.md` 呈 A/B/C）；C02-054 = **a 维持双树**（纪律成文）。人类另指 **D1 视角缺口**（→ 追加批 P1）+ **D2 引导切除** + **D3 MDLT provider**（→ 方案档，执行批待放行）。本轮续批 = 引导案 / Provider 案 / P1 立案。仅改本支线目录。
> **修订记录 v14（2026-10-18，B2 执行批回填）**：T6 核实（内联）/ D2 引导案 / D3 provider 案 / P1 立案 四件完成并回填——D2=`ses_eb040f840ffeEm5mKkqYGrPX7e`、D3=`ses_eb040e0e1ffebgh6pmZ9WoZN7c`、P1=`ses_eb01828a1ffe3Vjsk6IE6WpLcr`（T6=内联）；§1.6 增表、§六 增 P1 立案行、§〇/§四 同步。T6 = 2.0 确认但切除受阻（v1.9 git 宿主）→ 呈裁 A/B/C；D2/D3 方案档在案（执行批待放行）；P1 立案（深审待启）。仅改本支线目录。
> **修订记录 v15（2026-10-19，D2 执行完成）**：Router.tsx 引导门切除落地（4 处；post-SHA256 `8F4B86…3A69`）；LIVE RED→GREEN 两跑 + 核侧命中（session `ses_eaf1c6fa1ffehrK0nVaxM48BVh`）；offset-33 实例已释放；变更档第五章已回填。**共享桥 8770 曾短暂 down（≈29s，05:21:20~05:21:49）已由外部恢复**（本支线未自行重启共享面；见 `test_reports/f31/d2/incident_bridge_8770.md`，含时间线更正）。P1-A1/B1 按「不适则另批」暂缓。仅改本支线目录。
> **修订记录 v16（2026-10-19，T6-A 执行完成）**：人类裁定 T6=①A → 已执行：删 `cherry-studio/` 除 `.git/` 外全部内容（先列后删；nm 先行 93.9s；其余 50/50）；删后核验 = 残余仅 `.git`（384.8MB）；**v1.9 完整**（status 556 行与删前一致 / HEAD `da22fb79` / worktree 链接完好）；回收 ≈2.2GB+；回退法 = `git -C cherry-studio checkout -- .`（全 tracked，可完整还原）。记录 = `test_reports/f31/t6/{pre,post}_delete_records.txt` + `exec_t6_cherry_route.md §六`。仅改本支线目录。
> **修订记录 v17（2026-10-19，GN-004 检查点审（D2）处置）**：GN-004 对 D2 = **警示放行**（`ses_eaf1277d0fferE7ZCt8HSDo4GD`；无 SOFT_BLOCK）。必改 3 项已办：① 静态 S1~S6 补跑（S1/S2/S3/S5/S6 全过；S4 = 2/3 文件全过 + SelfIterationTrigger 2 处几何断言失败〔非 D2 归因〕；`test_reports/f31/d2/static_*`）；② incident 时间线更正（down ≈29s、恢复 05:21:49 他方）；③ 口径更正（变更档 timestamp / 桥表述 / 回退措辞）。Router 注释再校正（S1 token）→ post-SHA256 `E5C84008…`（`Router.post.tsx`/`router_hash_v2.txt` 同步）。probe 加固（instrument gate）+ f30 并行写入登记在案。仅改本支线目录。
> **修订记录 v9b（2026-10-18，W1 续推批：GN-004 T2 + 层委派回填；编号重复更正——原与首条 v9 重号，M5）**：**L1-f31 真实 task_id 回填** = `ses_eb60c3e2affetJR5m75iCl91sH`（2026-10-17 21:01 主线程单拉；B1→C-01 全链）；**GN-004 T2（CP-f31-1 + CP-f31-2 前段）已执行 = 警示放行**，task_id = `ses_eb19fe2b5ffeh9aspy72p0CH5v`；**CP-f31-1 → 已闭合**（详见 checklist §四）。仅改本支线目录。
> **修订记录 v18（2026-10-19，P1 批1 两叶回填）**：P1 批 1 枚举两叶完成并回填真实 `task_id`——P1-A1=`ses_eaefbedf2ffeqo2LRN0IVwlysw`（`ledger/product_A1_kernel_inventory.md`，06:12；114 行 = 64+32+18）；P1-B1=`ses_eaefbeb5bffeslMVtWEDYpM12B`（`ledger/product_B1_renderer_inventory.md`，06:17；102 行 = 14+15+29+4+22+18）。**完整性检查通过**：行号 1..N 连续、无重复；禁词（未归因/待定）0 命中；证据目录（`test_reports/f31/p1/a1` 33 件 / `b1` 24 件）与断言脚本（`assert_a1.py`/`assert_b1.py`）在案。§1.6 增两行；§四 同步。（原载体会话 `ses_eb60c3e2affetJR5m75iCl91sH` 已卡死不再 resume，本轮回填 = 接续会话执行。）仅改本支线目录。
> **修订记录 v19（2026-10-19，新会话异常终止 + D3-A 半成品登记）**：接续会话（`ses_ead3cccf6ffe7xDIoaLU3JNwsQ`）14:17–14:18 产出 **D3-A 半成品**：`test_reports/f31/provider/seed_instance.py`（12274B）/ `assert_provider_ready.py`（9892B）在案；**14:18:47 异常（reason=unknown；tokens 全 0）→ 14:19:13 stop**——验证 battery（run_d3a_verify.py）/ 手册 craft 候选 / D3-A 收尾未完成；**C-03 / GN-004 T2/T3 未启动**。D3-A 与 C-03 待下批（新会话；R1~R6 强制）。仅改本支线目录。
> **修订记录 v21（2026-10-20，GN-004 T3 阻断修正批）**：§1.4 闸门回填（G1=T6-A 已执行、G4=F4 已授权+已实现未部署）、GN-004 T2 回填、T3=阻断→修正批；§四 同步；重复 v9 更正为 v9b；M4 闭合边界挂账（C-f31-1~8 之外四项不并入）。C-03 更新为 16/16 + 真实反证 6 + 对照 1。
> **修订记录 v20（2026-10-20，W1 收口批）**：P1-C1 完成（`ses_ea5dd1f08ffeuNYUUDSrzOundS`；`product_P1_summary.md`，216/64/7/142/3）；C-f31-4 归零（`ledger/cf314_receipt_ledger.md`，17 行、仍待裁 0）；C-03 扩为 14 断言 + 6 反证（`c03/**`）；D3-A 会话级自愈修复（单测 6/6 + 相邻 48/48 + typecheck 0；live 复验被共享核 lease 阻断）；F4 仅边界（部署包清单 + SI 计划，不重启共享面）；§1.7 新增收口批台账、§〇 B3 → 进行中。仅改本支线目录。
> **状态标记三值**：`未开始` / `进行中` / `已完成（闭合）` / `阻塞` / `当前不可判定`（对齐 rules-5 §二）。

---

## 〇、执行模型与批次总览

- **执行模型（人类裁决㉓）**：主线指挥、**委派**执行；f31 内部**三路（Route A/B/C）并行 + 串行收口**（裁决㉔）。
- **静态审计纪律**：本支线**规划期只产出审计报告 + 清理清单 + 证据**；**实际清理动作是执行期独立断面**，逐项过 `ec7_action_gate`（G-f31-1~4）。
- **批次（依 topology §6.1）**：

| 批次 | 内容 | [P] | 三值 |
|---|---|---|---|
| B0 前置 | A-00, B-00 | [P]×2 | 已完成（2026-10-17） |
| B1 审计主体 | A-01..A-06；B-01；B-02 | [P]×8 | 已完成（2026-10-17） |
| B2 汇总裁定 | C-01 → C-02 | 串行（含 G-f31-2/G-f31-3 门） | 已完成（C-01/C-02；二轮裁定落账；T6-A/D2 已执行；D3-A S2 部分通过；P1 批1/批2 完成） |
| B3 收口 | C-03 | — | **已完成（审计范围闭合；T3 警示放行；M4 人类确认）**（通道 A 16/16 + 真实反证 9 + 对照 1；P1 67/7/142/0） |

- **检查点**：CP-f31-0（前置齐）｜CP-f31-1（B1 收口）｜CP-f31-2（B2 收口）｜CP-f31-final（B3 收口 + 交付前）。
- **M4 闭合边界（需人类最终确认）**：审计闭合 = **C-f31-1~8**；**不并入** D3-A agent 行/UI 门、F4 共享面部署、P1 64 项执行、P1 3 项探针——四项为收口后残余/转交（spec §8.1）。

---

## 一、逐次委派台账（`rules-0 §四-11` / `rules-7`）

> **字段不可删减。** `actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；**禁止填状态描述**。主线程内联任务注明"主线程（非subagent）"。

### 1.1 L1 — 支线级委派

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L1-f31 | — | `parallel-sub-agent` | 执行 f31 架构审计与清理（委派三路） | 隔离启动；仅传受保护上下文（本四锚 + 落位基准路径 + 备忘 18/19）；不带未闭合判断 | 落位审计报告 + s0602 清理清单 + 协调边界 | `.trae/specs/f31-*/` | 不做清理（保留现状） | ses_eb60c3e2affetJR5m75iCl91sH | 进行中（B1 已收口 + C-01 完成；停 G-f31-2 门） |

### 1.2 L2 — 三路委派

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L2-A | [P]① | `parallel-sub-agent` | Route A：落位审计（对账 工程目录拓扑.md） | 隔离；仅传落位基准路径 + 域清单 + 判定口径 | 落位审计报告（六域） | `.trae/specs/f31-*/ledger/` | 只读对账（不改现状） | 未单拉（主线程直派叶，见 L3 行） | 进行中（A-00..A-06 完成） |
| L2-B | [P]② | `parallel-sub-agent` | Route B：无用功能清点（s0602） | 隔离；仅传 s0602 skill + 扫描范围 | 债扫描报告 + 债务清单 | 同上 + `test_reports/f31/` | 只读扫描（不改现状） | 未单拉（主线程直派叶，见 L3 行） | 进行中（B-00..B-02 完成） |
| L2-C | [P]③ | `parallel-sub-agent` | Route C：汇总裁定 | 隔离；仅传 A/B 分册 + 裁定口径 | 偏差裁定 + 清理清单 + 双通道证据 | 同上 | 回退逐域原文 | 未单拉（主线程直派叶，见 L3 行） | 未开始 |

### 1.3 L3 — 叶工作包委派（逐次委派一行）

> 每行 = 一次委派（叶）。`上下文隔离 brief` 列给出该叶的隔离要点；`预期产物` = 该叶交付物；字段同 L2。

**Route A（落位审计 · 7 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-A-00 | B0 | `parallel-sub-agent` | 审计基准/范围/口径 + 基准快照 | 只读基准；只写 ledger | `loc_audit_base.md` + 快照 | ledger | 无 | ses_eb6f086a3ffeJbr8vcucZDMvxl | 已完成 |
| L3-A-01 | B1 | `parallel-sub-agent` | 核侧落位审计（`opencode/**`） | 隔离；只读核侧 + 传 A-00 基准 | `loc_A01_kernel.md` | ledger | 无（只读） | ses_eb602ca33ffe3G2YnN0YMRmwz0 | 已完成 |
| L3-A-02 | B1 | `parallel-sub-agent` | 表现层落位审计（`cherry-studio-v1.9/**` + 异常 `cherry-studio/**`） | 隔离；只读表现层 | `loc_A02_presentation.md` | ledger | 无（只读） | ses_eb602bc4bffesH29fRHUewkGoQ | 已完成 |
| L3-A-03 | B1 | `parallel-sub-agent` | modules/ 落位审计 | 隔离；只读 modules | `loc_A03_modules.md` | ledger | 无（只读） | ses_eb5e43e1bffeTB1YWbtTanehw5 | 已完成 |
| L3-A-04 | B1 | `parallel-sub-agent` | public/ 落位审计 | 隔离；只读 public | `loc_A04_public.md` | ledger | 无（只读） | ses_eb5cfe5ebffejFRxilT2z7eLRV | 已完成 |
| L3-A-05 | B1 | `parallel-sub-agent` | `.trae`+`.opencode` 落位审计 | 隔离；只读 spec/rule 域 | `loc_A05_spec_rule.md` | ledger | 无（只读） | ses_eb5b95d9fffeQL7So14tJ6GpEv | 已完成 |
| L3-A-06 | B1 | `parallel-sub-agent` | 根级与游离落位审计（含嵌套：按对象分批） | 隔离；只读根级 | `loc_A06_root.md` | ledger | 无（只读） | ses_eb5b952ddffevRKV90wS1nArqf | 已完成 |

**Route B（无用功能清点 · 3 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-B-00 | B0 | `parallel-sub-agent` | s0602 债扫描 intake（范围/优先级/证据口径） | 只读 s0602 + 目录；只写 ledger | `debt_intake.md` | ledger | 人工 checklist 口径 | ses_eb6f06991ffevFA60U9R1fQb6h | 已完成 |
| L3-B-01 | B1 | `parallel-sub-agent` | 冗余/重复扫描（复用引用扫描脚本） | 隔离；只传扫描范围 | `debt_B01_redundant.md` + 脚本输出 | `test_reports/f31/b01/` | 无（只读） | ses_eb5934521ffeMAH4L4IVmYn70L | 已完成 |
| L3-B-02 | B1 | `parallel-sub-agent` | 失效/入口扫描 + 零引用交叉取证 | 隔离；只传扫描范围 | `debt_B02_stale.md` + 引用结果 | `test_reports/f31/b02/` | 无（只读） | ses_eb57eea67ffe4QcwqYuVx12n8I | 已完成 |

**Route C（汇总裁定 · 3 委派）**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-C-01 | B2 | `parallel-sub-agent` | 偏差汇总 + 架构意图裁定（呈 G-f31-2 待裁） | 只传 A/B 分册 | `reconcile_C01.md` | ledger | 逐域原文 | ses_eb21ffebbffeHFkCAnXM0QJ1VH | 已完成（叶级；停 G-f31-2 门） |
| L3-C-02 | B2 | `parallel-sub-agent` | 清理清单 + 分级 + 闸门登记 + 协调边界 | 只传 C-01 + 债务清单 | `cleanup_list.md` | ledger | 债务清单原文 | ses_eb0c88efeffewM23CG4WbJ6r7S | 已完成（叶级） |
| L3-C-03 | B3 | f31 L1（内联，非subagent） | 双通道证据 + 收口 | 只传 C-01/C-02 | `test_reports/f31/` + 锚点回填 | `test_reports/f31/` | 逐 WP 证据原文 | f31 L1（内联，非subagent） | 已完成（内联，见 §1.7 / :142） |

> **降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（`general_purpose_task`）并保持台账可追溯。
> **lineage**：同阶段重开时，新 `actual agent id` 保留前驱为 `previous_id`，追加 `retry_count` / `failure_reason`。

### 1.4 执行期闸门 / 审查装置台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|
| G-f31-1 破坏性清理门（逐项） | — | **主线程（非subagent）**（`ec7_action_gate` + AskUserQuestion） | 逐项闸门记录 | `ledger/gate_records.md` | 主线程（非subagent） | **T6-A 已执行并记录**；其余执行期待办 |
| G-f31-2 意图不符裁定门 | — | **主线程（非subagent）**（AskUserQuestion） | 裁定记录 | `ledger/reconcile_C01.md §九` | 主线程（非subagent） | **已执行（Q1~Q9 二轮）** |
| G-f31-3 跨支线协调门 | — | **主线程（非subagent）**（`cross-branch-coordination`） | 协调结论 + ack | 本目录 | 主线程（非subagent） | 待执行期（C-02 项） |
| G-f31-4 受保护资产门 | — | **主线程（非subagent）**（人类授权） | 授权记录 | `ledger/gate_records.md` | 主线程（非subagent） | **F4 已授权+已实现（8 文件）、未部署**；其余如触发再记 |
| GN-004 T1（本支线规划） | — | `GN-004` | 组织审查结论 | 本目录 | 缺失（主线程直接拉起，未回填真实 ID） | 已执行=警示放行（2026-10-15） |
| GN-004 T2（CP-f31-1 / CP-f31-2） | — | `GN-004` | 检查点审查 | 本目录 | `ses_eb19fe2b5ffeh9aspy72p0CH5v` | 已执行=警示放行（2026-10-18） |
| GN-004 T3（交付前） | — | `GN-004` | 交付前审查 | 本目录 | 待回填（本轮阻断：H1/H2/H3 + M1~M5，修正批已提交复审） | **阻断 → 修正批** |

### 1.5 补解释材料（B2 附批，2026-10-18 增；G-f31-2 Q3/Q9 重呈材料）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-CLARIFY-Q3 | B2 | `general` | Q3 补充分解释（`.claude`/`.agents` skills / vite 声明 / cherry 树内 eureka 资产） | 隔离；只传 A-02 分册 + reconcile Q3 | `clarify_Q3.md` | `test_reports/f31/clarify/q3/` | 逐项原文 | ses_eb0c88242ffe2L7tEtVWylb4eI | 已完成 |
| L3-CLARIFY-Q9 | B2 | `general` | Q9 补充分解释（B-00 §七 T1~T7 平实语言版） | 隔离；只传 debt_intake §七 + B 分册 | `clarify_Q9.md` | `test_reports/f31/clarify/q9/` | 逐项原文 | ses_eb0aed351ffezaadQ4UmD8VQn8 | 已完成 |
| L3-CLARIFY-C02-054 | B2 | `general` | C02-054 专项说明（双树收敛策略） | 隔离；只传 B-01 §四 D-B01-015 + f23 对照物 + A-05 §六 | `clarify_C02-054.md` | `test_reports/f31/clarify/c02_054/` | 逐项原文 | ses_eb07e53abffep4R8UAB0UGbiLC | 已完成 |

### 1.6 B2 执行批（2026-10-18 二轮裁定后）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| L3-T6-VERIFY | B2 | f31 L1（内联，非subagent） | Q9-T6 核实（cherry 2.0 路线；快照/切除条件评估） | 只读预检 + git 探针（`precheck_t6.py`） | `exec_t6_cherry_route.md` | `test_reports/f31/t6/` | 快照/`git checkout -- .` 还原 | f31 L1（内联，非subagent） | 已完成（核实 + T6-A 执行 2026-10-19） |
| L3-D2-GUIDE | B2 | `general` | D2 cherry 新手引导切除（定位+方案+判据） | 隔离；只传人类指令 + cherry 挂点边界 | `plan_cherry_guide_cut.md` | `test_reports/f31/guide/` | 方案原文 | ses_eb040f840ffeEm5mKkqYGrPX7e | 已完成（方案档；执行待放行） |
| L3-D2-EXEC | B2 | f31 L1（内联，非subagent） | D2 执行：Router.tsx 引导门切除 + LIVE RED/GREEN + 核侧检索 | 已放行方案（b）；offset-33 fresh 实例 | `Router.tsx`（post-SHA256 `8F4B86…3A69`）+ `test_reports/f31/d2/**` | `test_reports/f31/snapshots/d2_pre/` | 快照回滚 | f31 L1（内联，非subagent） | 已完成（RED/GREEN/核侧命中；实例已释放） |
| L3-D3-PROVIDER | B2 | `general` | D3 MDLT provider 注入/继承缺口（排查+方案） | 隔离；只传人类指令 + 实例/env 排查面 | `plan_mdlt_provider_fix.md` | `test_reports/f31/provider/` | 方案原文 | ses_eb040e0e1ffebgh6pmZ9WoZN7c | 已完成（方案档；执行待放行） |
| L3-P1-CASE | B2 | `general` | 追加批 P1 立案（产品视角补审计划+采证方法） | 隔离；只传人类 D1 原话 + f31 分册职责 | `append_P1_product_plan.md` | `test_reports/f31/p1/` | 计划原文 | ses_eb01828a1ffe3Vjsk6IE6WpLcr | 已完成（立案；深审待启） |
| L3-P1-A1 | B2（P1 批1） | `general` | P1 批1：核侧功能面枚举（114 行；只登记不定性） | 隔离；只传立案档 §三.1/§四.2/§五 + A-01 基准 | `product_A1_kernel_inventory.md` + `test_reports/f31/p1/a1/**` | `test_reports/f31/p1/a1/` | 逐项原文 | ses_eaefbedf2ffeqo2LRN0IVwlysw | 已完成（2026-10-19 06:12） |
| L3-P1-B1 | B2（P1 批1） | `general` | P1 批1：cherry 渲染表现层枚举（102 行；不产四值判定） | 隔离；只传立案档 §三.2/§四.3/§五 + A-02/D2 参照 | `product_B1_renderer_inventory.md` + `test_reports/f31/p1/b1/**` | `test_reports/f31/p1/b1/` | 逐项原文 | ses_eaefbeb5bffeslMVtWEDYpM12B | 已完成（2026-10-19 06:17） |

### 1.7 W1 收口批（2026-10-20；C-03 / C-f31-4 / P1-C1 / D3-A 修复）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| L3-P1-C1 | B3 | `general` | P1-C1 汇总 + 去重 + 六方接口（216 → 64/7/142/3） | `ledger/product_P1_summary.md` + `test_reports/f31/p1/summary/**` | 同左 | ses_ea5dd1f08ffeuNYUUDSrzOundS | 已完成（GREEN 10/10；RED 5/5；叶内 GN-004 三轮警示放行） |
| C-f31-4 归零 | B3 | f31 L1（内联） | 逐条核对 Q1~Q9 / T6 / D1-D3 回执并落证据 | `ledger/cf314_receipt_ledger.md`（17 行、仍待裁 0） | 同左 | f31 L1（内联，非subagent） | 已完成 |
| C-03 收口 | B3 | f31 L1（内联） | 16 项断言 + 真实反证 9 + 对照 1（旧记 14/6、后记 15/8，均已作废） + 并入 C-f31-4/P1-C1 | `test_reports/f31/static_lead/c03/**` | 同左 | f31 L1（内联，非subagent） | 已闭合（审计范围；T3 警示放行；M4 确认） |
| D3-A 修复 | B3 | f31 L1（内联） | 空绑定自愈（EurekaAgentService）+ 单测/红先证/回归/typecheck | `EurekaAgentService.ts` + `__tests__/EurekaAgentService.d3aModelSelfHeal.test.ts` + `test_reports/f31/d3a/fix/**` | `.trae/documents/20261020_模块31_D3A自动绑定修复.md` | f31 L1（内联，非subagent） | 已完成（单测 6/6；相邻 48/48；typecheck 0） |
| F4 边界 | B3 | f31 L1（内联） | F4 已验证部署（`POST /config/reload` 200 / 43040B / 59ms；no restart；exe 2026-10-21 01:53） | `test_reports/f31/f4/deploy_package.md` + `reload_verify.json` | 同左 | f31 L1（内联，非subagent） | 已完成（已验证部署） |

---

## 二、Task Dependencies（任务依赖）

- B0（A-00, B-00）→ B1（A-01..A-06, B-01, B-02）
- {A-01..A-06, B-01, B-02} → C-01 → C-02 → C-03
- **跨路汇总带**：A/B 分册 → C-01（汇总）→ C-02（清单）
- f23（W0）→ f31（W1）：接收 f23 落位/退役判定（供审计参照）
- f31 清理执行 ↔ 他支线在产写面（f24/f27/f30 同波；f25/f26/f28/f29 后续）→ **G-f31-3 协调门**（不误删）
- 三段交接由 `spec.md §十一` + `note.md` 承载

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

> **原则**：任何支线的测试计划必含通道 A + 通道 B。**f31 通道 B 按 WP 三分类**（不得全域「不适用」）：静态 A/B/C-01/C-02 = 不适用；D3-A live = 已执行；P1 3 探针 = 已执行 3/3 → 可切（原待执行终结）。

### 3.1 通道 A（过饱和机械化）

| WP 组 | 机械化断言 | 复算命令 | 红先证（两跑制） |
|---|---|---|---|
| A-00 | 基准快照存在 + 六域清单齐 + 判定口径三级 | 文件存在性 + 域计数 = 6 | 预删一域 → 断言须红 |
| A-01..A-06 | 每域对账条目数 = 该域基准所列对象数；无"未归因/待定"字样 | `Select-String ledger/loc_*.md -Pattern "未归因\|待定"`（期望 0）；域对象计数对账 | 预植入一条"未归因" → 红 |
| B-00 | intake 范围/优先级/证据口径三要素在案 | 字段完整性断言 | 预删一要素 → 红 |
| B-01,B-02 | 每项债务含{类型/证据/影响/优先级/建议动作}；零引用有 grep 证据 | 字段完整性断言 + 引用扫描脚本 | 预植一条无证据项 → 红 |
| C-01 | 偏差项数 = A 路偏差合计；每项有裁定或已呈 | 计数对账 + 裁定字段断言 | 预删一条裁定 → 红 |
| C-02 | 每项含闸门类别；协调边界逐条登记 | 字段完整性断言 | 预删闸门列 → 红 |
| C-03 | 通道 A 全绿 + 红先证记录在案 | 汇总断言 | — |
| 全局 | **覆盖性**：落位域数 = 6、扫描类齐；**一致性**：偏差↔裁定/清单双向 | 计数断言 + 交叉核对 | 预删一条偏差 → 红 |

### 3.2 通道 B —— **按 WP 三分类**

| WP 组 | 判定 | 证据 / 说明 |
|---|---|---|
| 静态 A（A-00..A-06） | **不适用** | 落位对账为静态事实；替代取证 = 对账 + 引用扫描 |
| 静态 B（B-00..B-02） | **不适用** | 债扫描/零引用为静态事实 |
| C-01 / C-02 | **不适用** | 汇总裁定/清单为静态文档 |
| C-03 | **不适用** | 静态断言与证据收口 |
| **D3-A live** | **已执行** | `d3a/live/d3a_live_result.md`、`d3a/fix/live_selfheal_inject.json`；会话级 PASS（V8），agent 行/UI 门残余 |
| **P1 3 探针** | **已执行 3/3 → 可切**（原待执行终结） | `test_reports/f31/p1_probes/result.md`：A-068 / A-075 / B-098 |

> **理由**：静态审计不驱动 agent 行为链；D3-A live 与 P1 探针属行为系统验证，必须按 MDLT 记录。**边界**：清理后行为回归归各功能支线（f24 / 相关支线），不属 f31。

> **红线纪律（每案）**：**器械自检**（观测动作发生性：文件确被读取/脚本确跑出输出/计数非零）+ **红先证两跑制**（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）。任一项不成立 → 该案判"当前不可判定"。

### 3.3 证据落点

`test_reports/f31/`（通道 A 输出、引用扫描脚本与输出、红先证两跑记录、器械自检证据、清理改前快照）+ `.trae/specs/f31-architecture-audit/ledger/`（审计分册 + 清单）。

---

## 四、subagent 执行台账（`rules-0 §四-11`，字段不可删减）

> 与 §一 同源，汇总视图（`actual agent id` 禁止填状态描述；未启动保持"待回填"）。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| L1-f31 | — | `parallel-sub-agent` | 审计报告 + 清理清单 | 未单拉（主线程直派叶，见 §一） | `.trae/specs/f31-*/` | 不做清理（保留现状） | 进行中 |
| L2-A/B/C | [P]①/②/③ | `parallel-sub-agent` | 三路产物 | 未单拉（主线程直派叶，见 §一） | `.trae/specs/f31-*/ledger/` | 只读（不改现状） | 进行中（A-00..A-06/B-00..B-02 完成；C 路未启动） |
| L3-A-00..A-06 | B0,B1 | `parallel-sub-agent` | 六域审计分册 | A-00=ses_eb6f086a3ffeJbr8vcucZDMvxl；A-01=ses_eb602ca33ffe3G2YnN0YMRmwz0；A-02=ses_eb602bc4bffesH29fRHUewkGoQ；A-03=ses_eb5e43e1bffeTB1YWbtTanehw5；A-04=ses_eb5cfe5ebffejFRxilT2z7eLRV；A-05=ses_eb5b95d9fffeQL7So14tJ6GpEv；A-06=ses_eb5b952ddffevRKV90wS1nArqf | `ledger/loc_*.md` | 无（只读） | 已完成（7/7） |
| L3-B-00..B-02 | B0,B1 | `parallel-sub-agent` | 债扫描分册 | B-00=ses_eb6f06991ffevFA60U9R1fQb6h；B-01=ses_eb5934521ffeMAH4L4IVmYn70L；B-02=ses_eb57eea67ffe4QcwqYuVx12n8I | `ledger/debt_*.md`+`test_reports/f31/` | 无（只读） | 已完成（3/3） |
| L3-C-01..C-03 | B2,B3 | `parallel-sub-agent`（C-03 内联） | 裁定 + 清单 + 双通道 | C-01=ses_eb21ffebbffeHFkCAnXM0QJ1VH；C-02=ses_eb0c88efeffewM23CG4WbJ6r7S；**C-03=f31 L1（内联，非subagent）** | `ledger/`+`test_reports/f31/` | 逐域原文 | 已完成（3/3；C-03 16/16 + 真实反证 9 + 对照 1；整体待 GN-004 T3） |
| G-f31-1~4（执行期门） | — | **主线程（非subagent）** | 闸门记录 | 主线程（非subagent） | `ledger/gate_records.md` | — | **G1=T6-A 已执行；G2=已裁；G4=F4 已授权（未部署）**；G3 待执行期 |
| GN-004 T1 | — | `GN-004` | 组织审查结论 | 缺失（主线程直接拉起，未回填真实 ID） | 本目录 | — | 已执行=警示放行（2026-10-15） |
| GN-004 T2 | — | `GN-004` | 检查点审查 | `ses_eb19fe2b5ffeh9aspy72p0CH5v` | 本目录 | — | 已执行=警示放行（2026-10-18） |
| GN-004 T3 | — | `GN-004` | 交付前审查 | 待回填（本轮阻断；修正批已提交复审） | 本目录 | — | **阻断 → 修正批** |
| L3-CLARIFY-Q3/Q9/C02-054 | B2附批 | `general` | 补解释材料（重呈） | Q3=ses_eb0c88242ffe2L7tEtVWylb4eI；Q9=ses_eb0aed351ffezaadQ4UmD8VQn8；C02-054=ses_eb07e53abffep4R8UAB0UGbiLC | `ledger/clarify_*.md` | 逐项原文 | 已完成（3/3） |
| L3-T6/D2/D3/P1（执行批） | B2附执行批 | 混合（内联 + `general`×3） | T6 核实 / D2 引导案 / D3 provider 案 / P1 深审 | T6=内联；D2=ses_eb040f840ffeEm5mKkqYGrPX7e；D3=ses_eb040e0e1ffebgh6pmZ9WoZN7c；P1=ses_eb01828a1ffe3Vjsk6IE6WpLcr | `exec_t6_*` / `plan_*` / `append_P1_*` | — | 已完成（4/4；T6 已执行/D2 已执行/D3-A S2 部分通过+会话级自愈/P1-C1 完成） |
| L3-P1-A1/B1（P1 批1 枚举） | B2（P1 批1） | `general`×2 | 产品视角枚举两册（A1 核侧 114 行 / B1 cherry 渲染 102 行） | A1=ses_eaefbedf2ffeqo2LRN0IVwlysw；B1=ses_eaefbeb5bffeslMVtWEDYpM12B | `ledger/product_*.md` + `test_reports/f31/p1/**` | 逐项原文 | 已完成（2/2；06:12 / 06:17） |
| L3-D3-SETAPI（G-SET-API 设置面板 API key MDLT） | D3（执行批） | `general` | 设置面板录入/更新 API key 的真实 MDLT（缺口 G-SET-API 覆盖） | ses_eab7b57d4ffef7hXe63t4JBwF2（主线程拉起，逐字回填） | `test_reports/f31/provider/settings_api/**` + `ledger/d3_settings_api_mdlt.md §五` | 无（只读产品；仅写证据域） | 已完成（G-SET-API 确认为真缺口：L1 PASS / L2 key-only FAIL / L3 归属=全局残留；实例 offset 12 收尾 CLEAN） |
| L3-SEC-SCAN（密钥/凭据落盘面只读排查） | D3 衍生 | `general` | `ledger/secret_persistence_scan.md`（命中清单 + 根因 + 修复建议） | 当前不可判定（本子代理无法读取自身 task_id；由拉起方回填） | `.trae/specs/f31-architecture-audit/ledger/secret_persistence_scan.md` + `note.md §⑩` | 无（只读） | 已完成（只读扫描；未改产品代码 / 未输出完整密钥） |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（`general_purpose_task`）并保持台账可追溯。

---

## 五、执行期清理流程（仅登记，不在本规划内联做）

> f31 规划期**不执行清理**（I1）。执行期清理按下列**逐项**流程（每项独立断面）：

1. 取 C-02 清理清单中某项 → 确认闸门类别（G-f31-1~4）。
2. 落**改前快照**（`test_reports/f31/snapshots/`）。
3. 过闸门：破坏性 → `ec7_action_gate`（人类选择题）；涉他支线 → 协同通告（G-f31-3）；涉受保护资产 → 人类授权（G-f31-4）。
4. 执行动作 → 复算（引用扫描/对账）验证未破坏。
5. 登记结果（成功/回滚）+ 更新台账。
6. 失败 → 从快照恢复（I2）。

---

## 六、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。执行期清理若暴露新对象（如批量游离文件），以新追加批入场。

- **P1（产品视角补审）· 2026-10-18 立案**：范围 = (a) 核侧 `opencode/**` 产品视角可切/可适配；(b) cherry 渲染表现层（界面 / 未做到的功能 / eureka 语境不兼容部分）。立案档 = `ledger/append_P1_product_plan.md`（含补审计划 + 采证方法 + 判据/回退/负责人建议）；分批 = P1-A1/B1 枚举 → P1-A2/B2 判定 → P1-C1 汇总（1~2 叶/批）；**入场 = 本 §六**；不污染既有闭合（不改 C-02 58 项口径）；台账行见 §1.6（L3-P1-CASE）。
- **P1 批 1（枚举）· 2026-10-19 完成**：A1=`ses_eaefbedf2ffeqo2LRN0IVwlysw`（114 行）/ B1=`ses_eaefbeb5bffeslMVtWEDYpM12B`（102 行）；两册 = `ledger/product_A1_kernel_inventory.md` / `ledger/product_B1_renderer_inventory.md`；完整性检查通过（行号连续无重 / 禁词 0 / 证据与断言脚本在案）。**批 2（判定）已完成（2026-10-20，见 §2026-10-20 静态语义层批）**：216 项 = 可切 64 / 需适配 7 / 保留 142 / 不可判定 3；**P1-C1 汇总已完成（2026-10-20；`ledger/product_P1_summary.md`，NEW 208 + REF 8）**。

### 2026-10-19 深夜批（W1 并行 · task_id 回填）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| D3-B / F4（核运行时 reload 源码实现） | general | `ses_eab3d3680ffeIkXrwxMtcNoB2U` | `opencode/**` config/provider/agent reload + `POST /config/reload` + 测试；结论入 note/变更档 | 已完成（build/部署待办） |
| 密钥落盘面排查（安全面只读） | general | `ses_eab3d0837ffeVas4GB5sM0gpwc` | `ledger/secret_persistence_scan.md` + note §⑩ | 已完成（P0 待人类裁） |

> 密钥排查子代理报告「task_id 当前不可判定」——由拉起方（主线程）此处回填为 `ses_eab3d0837ffeVas4GB5sM0gpwc`。

### 2026-10-20 静态语义层批（W1-a P 通道）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| f31 静态语义层 group lead | general | `ses_ea8248417ffef8tMSB4EaW6eY1` | `test_reports/f31/static_lead/package.md`；C-03 初版（原记 12/12 + 反证 5/5，已作废；现行 16/16 + 真实反证 9 + 对照 1）；P1 216 项四值；D3-A 推荐 S2 | 已完成（组级包；支线 C-03 整体未闭合） |
| P1-A2 核侧判定（叶） | general | `ses_ea8216f8fffeqIz00rT92CUDYm` | `static_lead/p1_a2/**`（114 行） | 已完成（叶级） |
| P1-B2 渲染层判定（叶） | general | `ses_ea821689bffeM4MjlPSxNschJW` | `static_lead/p1_b2/**`（102 行） | 已完成（叶级） |
| D3-A seed 来源方案（叶） | general | `ses_ea8215ce6ffeF54sTd0QIctVA1` | `static_lead/d3a/**`（S1/S2/S3 + R1~R6/V1~V9） | **S2 运行期 = 部分通过**（seed 写入/首启/删除/store/核/端到端 true；**agent 自动绑定 false**；安全扫描 0；offset 12 已清） |

> 首次启动 f31 lead `ses_ea82c8d0effeVaJ6HSgM9Rnpee` 因 provider content filter 失败，仅落 `_heads.py`；已重开并完成。**收口批后剩余：GN-004 T3（主线程）、64 项可切候选执行批、D3 agent 行/UI 门、3 处不可判定探针、F4 共享面部署（W1-β/T2 协同窗）。C-f31-4/P1-C1/C-03 通道 A = 已完成。**

### 2026-11-08 W3-G 批（f31 P1 67 调查；S5_REPLAN_v2 W3-G）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| W3-G · f31 P1 67 调查叶 | general | 待回填（由拉起方从 task 工具结果逐字捕获） | `ledger/w3g_p1_67_triage.md`（67 行矩阵 + 四类 + 统计 + 已修/待修/呈裁）；`ledger/second_decision_f31.md`（SD-1 code/openclaw 8 项）；`test_reports/f31/w3g/**`（verify_triage.py + counts/existence + green/red 两跑） | 已完成（叶级；67/67 有归属；对象实体修复 0/不伪造；SD-1 待人类裁决） |

- **输入**：`product_P1_summary.md §三/§七.2`（67 = K-CUT-1 43 + K-CUT-2 11 + 渲 13）；`volume_01_alignment.md §f31 P1 67`；`DECISION_ALIGNMENT.md §六`；`S5_REPLAN_v2.md §W3-G`。
- **结论**：四类 = **真问题 1 / 历史残留 56 / 重复过期 2 / 需设计裁决 8**；67/67 在盘；死代码挂载 0/0/0。
- **关键纠正**：P1「可切」= **分发口径**（运行时 = 编译二进制 `dist/opencode-windows-x64/bin/opencode.exe`），**≠ 可删**；**A-065(app) / A-094(tui) 为活动构建输入（不可删）**，A-068(codemode) 为「接入不暴露」但 `tool/code-mode.ts` 仍 import（不可删源码）。
- **呈裁**：code/openclaw 8 项 → `second_decision_f31.md`（SD-1；§4.11）。
- **待执行**：A-020/B-082（C-02）+ B-086/B-089/B-098（组件移除）+ B-091（契约残留）；均需 cherry 写面授权 + 快照 + G-f31-1。
- **证据**：`test_reports/f31/w3g/counts.json`、`existence.json`、`runs/{green,red}/**`；适配器 GREEN 1.59s / RED 0.56s。

### 2026-11-08 F31-A 批（SD-1=A 移除 code/openclaw 两簇；执行叶）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| F31-A · SD-1=A 移除两簇 | general（执行叶） | 待回填（由拉起方从 task 工具结果逐字捕获） | `ledger/f31_a_removal_brief.md`；`.trae/documents/20261108_模块0_f31移除外部agent入口.md`；`test_reports/f31/snapshots/20261108_code_openclaw/**`；`test_reports/f31/f31a_removal/**` | 已完成（叶级；对象实体删除已执行） |

- **授权**：人类二次裁决 SD-1 = A（`ledger/second_decision_f31.md`）；写面为 F31-A 任务包逐文件列名的一次性授权；s0401 = ALLOWED（受控 cherry 写面 + 跨簇破坏性删除）。
- **删除**：`Router.tsx` `/code`+`/openclaw` 路由/import；`pages/code/**`、`pages/openclaw/**`（含测试）；`Sidebar.tsx` code_tools/openclaw 入口 + 映射；`LaunchpadPage.tsx` 两卡片；`store/codeTools.ts` `claude-code` 选项。
- **修改**：`utils/__tests__/lazyWithReload.test.ts` Router 契约 12→10。
- **验证**：`python run_pnpm.py typecheck:web` = EXIT_CODE 0；入口 grep 0；目录 False/False；测试引用 0；未跑 live。
- **禁触遵守**：`CodeToolsService.run()`（L950）、claudecode 服务本体、`opencode/**`、`public/**`、23333/核/桥、`current-note.md`、`DECISION_SHEET.md` 均未动。
- **残余**：主进程 `CodeToolsService`/`OpenClawService`+IPC、`store/openclaw`、`useCodeTools`、config/types/i18n/TabContainer/SidebarIconsManager/migrate/NavigateTool/SVGIcon 死映射（brief §六 R1–R8），另批。
- **不宣称**：f31 / CP6 / P1 67 整体闭合；接受 ≠ 闭合。

### 2026-11-08 F31-REM 批（剩余项复算 + 处置登记）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| F31-REM · 剩余项复算 | general（执行叶） | 待回填（由拉起方从 task 工具结果逐字捕获） | `ledger/f31_rem_brief.md`（59 剩余项总表）、`ledger/second_decision_f31_rem.md`（SD-2）、`test_reports/f31/f31rem/**` | 已完成（叶级；复算 + 处置登记；已修 0 / 已消解 8 / 剩余 59；SD-2 待人类裁决） |

- **输入**：`w3g_p1_67_triage.md`（67 = 1/56/2/8）、`f31_a_removal_brief.md`（SD-1=A 已消解 8）、`second_decision_f31.md`、`DECISION_ALIGNMENT.md §六`、`S5_REPLAN_v2.md §W3-G`。
- **复算**：67 − 8 = **59**（54 核侧 + 5 渲染侧）；剩余四类 = **真问题 1 / 历史残留 56 / 重复过期 2 / 需架构裁决 0（原 67 内）**。
- **已修 = 0**（不伪造）：核侧 54 触 `opencode/**` 禁写；B-082/B-086/B-089/B-098 触 G-f31-1 + 未列写面 + 跨支线；B-091 触 `CodeToolsService.run()` 永久红线。
- **条件升 R = 已触发**：`second_decision_f31_rem.md`（SD-2：B-091 残余 + R1–R8 孤儿面 + preload 暴露面）。
- **F40 证据**：`test_reports/f31/f31rem/runs/green/**`（PASS 6/6，1.071s）、`runs/red/**`（PASS 4/4，0.542s）、`counts.json`、`state_checks.txt`、`verify_rem.py`。
- **不宣称**：f31 / CP6 / P1 67 整体闭合；接受 ≠ 闭合；已修对象实体 = 0。

### 2026-11-16 CP6 残余收口决策包批（append-only）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| F31-CP6-CLOSEOUT · CP6 残余收口决策包 | general（执行叶） | `ses_e1bd71c54ffe0U8uGzDqWeY0g7`（拉起方从 task 工具结果逐字回填） | `test_reports/f31/cp6_closeout_20261116/{DECISION_PACKAGE.md,matrix.json,no_write_verify.json,snapshot_t0.json,snapshot_t1.json,build_package.py,verify_decision_package.py,runs/{green,red}/**}`；`note.md §⑮` | 已完成（叶级；决策材料 + 无写入取证；CP6/f31 未闭合） |

- **输入**：`cp6_residual_20261112/res59.json`（59 = 53 static + 5 human + 1 void）、`s5_global_20261113/f31_cp6_static_candidates/candidates.json`（53）、`s5_parallel_20261113/f31_closeout/{disposition.json,human_items.md}`、`ledger/{f31_rem_brief,second_decision_f31_rem,w3g_p1_67_triage,f31_a_removal_brief}.md`。
- **产出**：53 项登记包（`register_no_action` 53；BI 4 / NE 16 / BL 33；53/53 `opencode/**`）+ G2 聚合接受模板；5 项人类选择题（H1–H4 各 2 选项 / H5 四选项）+ 影响面/回退/默认建议；`P1-B-082` void 三选项；授权矩阵（可立即执行 0 / 需逐文件授权 3 / 永久禁触 55 / void 1）。
- **no-write**：53 对象 `changed=0`；git status 摘要（root 51 行 / opencode 39 行）T0==T1；`opencode_write_ops=0`；`conclusion=PASS`。
- **F40 证据**：GREEN **PASS 9/9**（run `20261116T114830Z_25776`，1.066s）；RED **PASS 6/6**（`static_count_54` / `human_single_option` / `static_outside_opencode` / `void_marked_closed` / `snapshot_change_detected` / `actionable_now_nonzero`，0.545s）。`--approved-overrun --approval-ref` = 委派 time_wall（整轮 300s）。
- **batch2 live**：**未执行**（待 CP6 live 门；不冲抵 59 中任何一条）。
- **未闭合**：53 项 G2 聚合接受、H1–H5 裁决、B-082 归因、batch2 live、跨支线协调；本批 `task_id` 待拉起方回填。
- **不宣称**：f31 / CP6 / P1 67 整体闭合；可静态关闭 ≠ 签收；接受 ≠ 闭合；已修对象实体 = 0。

### 2026-11-16 D7=A 聚合接受批（append-only）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| F31-CP6-D7 · 53 项聚合接受落账 | general（执行叶） | 当前不可判定（子代理无法自取 task_id；由拉起方逐字回填） | `matrix.json`（53 项 `human_accepted_no_action` + `decisions[D7]`）；`DECISION_PACKAGE.md §2.1`（勾选①）；`apply_d7.py`；`verify_decision_package.py`（+`check_d7`）；`no_write_verify.json`；`runs/{green_d7,red_d7}/**`；`note.md §⑯` | 已完成（叶级；D8/D9 未裁；CP6/f31 未闭合） |

- **人类裁决**：**D7 = A** —— 聚合接受 53 项 `candidate_static`（保留 / 无动作 / 不可删）；**不是删除授权**；**不等于 CP6 闭合**。
- **落账字段**：`disposition=human_accepted_no_action`、`decided_by=human`、`decision_ref="2026-11-16 D7=A"`、`prior_disposition=register_no_action`（原证据字段保留）；`counts.human_accepted_no_action=53`；`decisions[D7].not_decided=[D8,D9]`。
- **本批不处置**：H1–H5（`A-020`/`B-086`/`B-089`/`B-098`/`B-091`）、`P1-B-082`（仍 void）、batch2 live（仍归 CP6 live 门）。
- **F40 证据**：GREEN **PASS 10/10**（run `20261116T131406Z_20500`，1.078s；含 `CHECK 2b D7=A`）；RED **PASS 9/9**（`20261116T131413Z_12540`，0.541s；新增 `d7_decided_by_not_human` / `d7_decision_ref_mismatch` / `d7_deletion_executed`）。
- **no-write**：53 对象 `changed=0`；git 摘要 T0==T1；`opencode_write_ops=0`；`conclusion=PASS`；未删除任何文件。
- **不宣称**：CP6 / f31 整体闭合；接受 ≠ 闭合；聚合接受 ≠ 删除授权。

### 2026-11-17 CP6 残余 H1–H5 删除 + D9 追溯批（append-only）

| 阶段标签 | subagent_type | actual_agent_id | 产物 | 状态 |
|---|---|---|---|---|
| F31-CP6-H1 · H1 opencode 死备份删除（叶） | general（执行叶） | `ses_e18f31e7bffeqYJoUy2nTIEH28` | `opencode/dist_backup_20260925/edit.ts.debugstub.bak` 删除（+ 空目录）；`test_reports/f31/deletions_20261116/leaf1_delete.json` | 已完成（叶级；文件/目录 absent；0 引用） |
| F31-CP6-H2H5 · H2–H5 cherry 死组件/孤儿服务删除（叶） | general（执行叶） | `ses_e18f0fd8effeWW4NaXuvyxD1BM` | 4 组件/服务 + `__tests__/CodeToolsService.test.ts` 删除；`leaf2_delete.json` | 已完成（叶级；5/5 deleted；真实 import 0） |

- **人类裁决**：**2026-11-16 H1–H5=切干净、不保留**；D9 = 直接追溯一次，追溯不到即记「已删干净（归因未留痕）」。
- **快照**：`test_reports/f31/deletions_20261116/{snapshots/**,manifest.json}`（6/6 sha256 复核；`take_snapshot.py` 可复算）。
- **删除**：H1 `edit.ts.debugstub.bak`（+ 空目录）；H2 `PermissionModeDisplay.tsx`；H3 `EurekaQuickStartButton.tsx`；H4 `UpdateAppButton.tsx`；H5 `CodeToolsService.ts` + `__tests__/CodeToolsService.test.ts`。**不删** `MadokaSwitch.tsx` / 其他 Eureka 组件 / `public/**` / `.eureka/**`。
- **红线事项**：H5 删除 = 解除 `AGENTS §4.2 / §4.2.1 禁止项-1`（`run()` L950 永久禁触）→ **待人类追认后修订条款**（本叶无 rules 写面）。
- **D9**：`P1-B-082` → `resolved_deleted_unattributed`（HEAD `da22fb7973` 受跟踪 + 工作区未提交删除 + 无批次归属）；证据 `d9_trace.json` / `d9_trace_raw.txt`。
- **验证**：残留真实引用 0；`typecheck:web` / `typecheck:node` = exit 0；器械自检（`--listFiles` 真实覆盖 + tsgo 红先证 exit 2→0）；受影响测试 **12 passed / 2 failed**，2 条为前置 stale（对照实验：恢复 5 文件后失败逐字相同）→ `D-T5`，非删除所致。
- **矩阵/计数**：`matrix.json` H1–H5 = `deleted`、`P1-B-082` = `resolved_deleted_unattributed`；**53 accepted + 5 deleted + 1 resolved = 59**；`prior_*` 留原值；`decisions[D8+D9]` 追加。
- **未闭合**：CP6 live 门（batch2 运行期冒烟）；`AGENTS §4.2.1` 追认；2 条 stale 测试（另批）；跨支线协商未发起（低风险，0 引用/0 挂载）。
- **不宣称**：CP6 / f31 整体闭合；**静态残余归零 ≠ live 门过 ≠ 签收**；已修对象实体 = 6 个文件（删除），其余 53 项保持「聚合接受 / 无动作」。
- **写面**：6 列名删除对象 + `test_reports/f31/deletions_20261116/**` + `cp6_closeout_20261116/{matrix.json,DECISION_PACKAGE.md}` + `.trae/documents/20261116_模块0_f31残余H1-H5清除.md` + 本 `note.md`/`tasks.md`（append）；**未写** `public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`。
- **墙**：F40 唯一入口；单案 120s / 整轮 300s（`--approved-overrun --approval-ref`） / stall 30s；`rss-limit 1536`（重载运行器例外）；`orphans=[]`。
