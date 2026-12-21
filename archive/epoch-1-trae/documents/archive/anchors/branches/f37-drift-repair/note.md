# f37 漂移修复 · 交接 note（2026-11-11）

> **状态**：规划（L2）已完成；**修复批 GL-FIX 已关闭 P1-1…P1-14 并处理 P2，待 GN-004 完整复审**；未进入实现。本 note **不宣称任何闭合**；"漂移诊断"已按 P1-12 降级为**辅助只读取证 / 当前不可判定**。
> **性质**：任务四锚同族同目录的交接锚点（note 不是第五锚）。四锚 = `spec.md` / `topology.md` / `tasks.md` / `checklist.md`。
> **不替代**：不替代 `current-note.md`（主线程 G2；子代理只读，未写）。
> **写面**：仅本目录 + `.trae/documents/20261110_模块13_f37机械头部漂移修复.md` + `test_reports/f37/drift/wp0/**`（修复批）；`test_reports/f37/drift/{A,B,C}/**` 由前身三个只读叶各写各自子目录。未写 `public/**`、`.anchors/**`、`.eureka/**`、`modules/**`、cherry、rules、根 `AGENTS.md`、`current-note.md`、`.opencode/agents/**`；未删除/移动/改写任何受保护文件；未跑 live/dev。

---

## 一、三段交接

### (1) 工程过程

1. 逐份读 f37 四锚原文（`spec.md` 704 行 / `topology.md` 402 / `tasks.md` 864 / `checklist.md` 358）+ `note.md`（134）+ 人类裁决档 `.trae/documents/20261031_模块13_legacy86新标准迁移与样张.md` L59（文件名已按实物校正，P2-3）。
2. 读实现/契约原文：模板、`l0_declared.py`、`anchor_validate.py`、`live_snapshot.py`、`push.py`、`scopes.yaml`、`public/schema/anchor/anchor.schema.json`、`Homura_prompt.md`、`u0_hsg_signal.py`、`u0_http_bridge.py`、`OpenCodeKernelManager.ts`。
3. 拉三叶：叶 A（语料/位置/哈希）、叶 B（接口/生产者/消费者）、叶 C（**独立**复核 V1–V12）。
4. 依据人类已裁 fork（形态 = 顶部 fenced `anchor-header`；关系 = 头=块、单一载体上移）定形契约、迁移与验收。
5. 产出四锚 + 本 note + 变更档；拉 GN-004 审四锚。

### (2) 交接状态（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| 漂移诊断（E1–E10） | **整包当前不可判定（辅助只读取证，不构成闭合证据）**；分列：E5=已闭合(F40)，E1–E4/E7–E10=已复算可判（辅助），E6=限定域成立+残余不可判定 | P1-12：A 盘点 + 载体清单已过 F40 适配器（PASS，`wp0/adapter_A_census/**`、`wp0/adapter_corpus/**`）；B 手工只读、C 脚本 150/83.94/238s 超默认墙未获特批 → 辅助证据。**限定域 = 只读取证** |
| 目标契约 `anchor-header/v1`（D-1） | **已定稿（草案）** | `spec.md §二`；schema 文件未建（WP1） |
| 四锚（G-DRIFT-0 修复版） | **未闭合（待完整复审）** | G-DRIFT-0 = CAUTION-PASS；P1-1…P1-14/P2 已修，**复审未回** |
| 产品实现（WP1–WP8 + WP4-G） | **未启动** | `tasks.md §二` |
| 迁移（M1/M2/M3） | **未执行**（dry-run 亦未跑） | `spec.md §五` |
| 双通道 A/B | **未运行** | `checklist.md §二/§三` |
| 人类 `[V]` | **未发生** | — |
| f37 本体（H-14f / C-HSG-6 / C-HSG-12 / 最终签收） | **状态不变（未闭合）** | 本批零改动 f37 四锚 |

### (3) 最终结果

- 实体产出：本目录五件 + 变更档 + 只读证据三组；**修复批新增** `test_reports/f37/drift/wp0/**`（载体清单 + F40 适配器证据 + h05 补验）。
- **无产品改动、无契约改动、无 `.anchors`/账本写入、无删除/移动、无 live。**

---

## 二、五字段（跨断面接续）

| # | 字段 | 内容 |
|---|---|---|
| 1 | **做到哪了** | 规划批完成 + 修复批完成（P1-1…P1-14 关闭、P2-1…P2-17 处理）；目标契约/ Homura 规范/捕获拼接/迁移计划/验收/回退已定稿；G-DRIFT-0 复审待回。产品实现 0/9 WP（WP1–WP8 + WP4-G）。 |
| 2 | **为什么** | 意图"头部有声明 + 系统从文档抽取"从未实装；三处位置口径互相矛盾且无人校验；且注入链路当前空转（生产未接 `leaf_provider`）——只挪块不改捕获/注入等于没修。修复批另发现生成器会把块写回中部/尾部（P1-7）与 h05 证据链 8 条 L-03（P2-16）。 |
| 3 | **未闭合项** | ① GN-004 完整复审；② 人类 `[V]-1`（含 V-DRIFT-1..6 六裁）；③ WP1–WP8 + WP4-G；④ `public/schema/anchor/anchor_header.schema.json` + adapter `input_kind` 落位（CH-DRIFT-1/2/3，s0601+Geass+人类）；⑤ 131 份迁移与守恒复算；⑥ 双通道 A/B；⑦ `warn→enforce` 切换；⑧ F701 `@v3` 需 `.eureka/.anchors/**` 人类逐路径授权；⑨ f37 本体四项人类门（不变）。 |
| 4 | **接续入口** | 先读四锚 + 本 note + `drift/{A,B,C}/REPORT.md` + `drift/wp0/REPAIR_EVIDENCE.md`；实现从 `tasks.md §二 WP1` 起；生成器先对齐（WP4-G）再迁移；迁移前置 = WP2 绿 + `[V]-2`；注入前置 = WP2 绿；一切测试经 `test_reports/_harness/test_entry_adapter.py`。 |
| 5 | **四锚读取** | `spec.md` / `topology.md` / `tasks.md` / `checklist.md`：GL-DR 于 2026-11-11 逐份读原文（路径 `D:\eureka_agent\.trae\specs\f37-drift-repair\`）；f37 本体四锚（`f37-homura-s-gun`）亦逐份读原文。 |

---

## 三、证据索引

| 组 | 路径 | 内容 |
|---|---|---|
| 叶 A | `test_reports/f37/drift/A/{census.json,REPORT.md,commands.md,tools/f37drift_census_A.py}` | 5 来源语料逐文件盘点（3 组目录 + 2 单件；位置/块数/body_hash/schema/scope/claims） |
| 叶 B | `test_reports/f37/drift/B/{interface_map.json,REPORT.md,commands.md}` | 生产者/消费者矩阵、push/pull、注入链路、Homura、cherry、public |
| 叶 C | `test_reports/f37/drift/C/{verification.json,REPORT.md,commands.md,probe_*}` | **独立**复核 **12 项（V1–V12）**结论一致（P2-5：不是"120 项"），含覆盖率残余显式标注；**辅助证据（非 F40 闭合证据）** |
| 修复批 | `test_reports/f37/drift/wp0/{corpus_manifest.json,corpus_manifest.py,adapter_A_census/**,adapter_corpus/**,adapter_h05/**,h05_draft_validate.json}` | 载体清单（218/219）+ 适配器 PASS + h05 补验（8 条 L-03） |
| 本批 | `.trae/documents/20261110_模块13_f37机械头部漂移修复.md` | 变更档（分析/方案/步骤/预期） |

**关键实测数字（可复算，修复批 manifest）**：载体 **218** = 86 legacy + 86 new_standard + 44 h14 + 1 h05 draft + 1 F701@v2；`legacy ≡ new_standard` 86/86 sha256 相同；legacy 块恒 27–68（其后 22 行正文）；h14 块 83–110（44/44 延伸到文末）；F701 块 55、2 claims、scope `s5`、authority `none`；h05 draft canonical 块 `start=12`。**AH-POS 合规头部块 = 0/218；迁移目标 131 份块在头部者 = 0。**（P2-1 口径校正）

---

## 四、本批方法学留痕（供后续复用）

- **独立核验叶的必要性实证**：叶 A 报"位置实测"、叶 B 报"接口缺失"、叶 C 独立复算 12 项，其中 **V8（块重定位 body_hash 不变）** 是迁移 oracle 的成立前提——若只看 A/B，会漏掉这条"迁移可无损"的关键判据。
- **两类陷阱**：
  1. 用 `archive/anchors/legacy/index.md:3`（散文说"头部"）当证据会得出"已经头部化"的错误结论；必须以**实测块位置**为准。
  2. 只看 push/pull 契约会以为"注入存在"；必须查到 `u0_http_bridge.py:5774-5777` 未传 `leaf_provider` 才能发现**空转**。

---

## 五、待人类裁决（6 项，不代裁）

| # | 议题 | 选项 | 推荐 |
|---|---|---|---|
| **V-DRIFT-1** | 位置严格度 | A 严格（front matter + 单个 H1 之后，块前只允许空行）/ B 允许 H1 后至多 N 行人读前言 | **A** |
| **V-DRIFT-2** | archive 豁免 | A 86 份历史档案字节冻结 + 谓词豁免 / B 强制迁移档案（改写历史字节） | **A** |
| **V-DRIFT-3** | `anchor/v1` 去留 | A 保留并标 `@deprecated` / B public 授权删除 | **A** |
| **V-DRIFT-4** | 是否一并修"注入空转"（E9） | A 一并修（否则 I-c 不成立）/ B 另立支线 | **A** |
| **V-DRIFT-5** | P1-6 正文散文变假 | A 最小正文改写（"下方/文末"→"顶部"）+ 新 `generation` + `supersedes` / B 保持正文 + 登记已知残留 | **A** |
| **V-DRIFT-6** | P2-15 push/pull 并存语义 | A push/pull 契约不改，声明头段为注入前独立段 / B 卡片内也可见（`signal/v2`）/ C 迁移期两者并存（双写双预算） | **A** |

---

## 六、G-DRIFT-0（GN-004 审四锚）

| 项 | 值 |
|---|---|
| `task_id` | `ses_e361f14dfffeHJ6HUjehVEFVPH` |
| 结论 | **警示放行（CAUTION-PASS）**：P0=0、P1=14、P2=17；方向（顶部 fenced `anchor-header` + 头=块、单一载体上移）成立，问题在执行口径与验收判据 |
| 处理 | **原版本不可进 `[V]-1`**；先关闭 P1-1…P1-14（同时处理 P2），再拉 GN-004 **完整复审**（不得只审改动点）；P1-6（正文散文变假）与 P2-15（push/pull 并存语义）在 `[V]-1` 时一并呈人类判 |
| 修复批 | GL-FIX 已逐条关闭 P1-1…P1-14、处理 P2-1…P2-17；**不宣称"四锚已过 GN-004"** |
| 复审 #1 | `task_id` = `ses_e360833a0ffe4whTUpd6ri1FXn`；**CAUTION-PASS**：P0=0；原 P1 14/14 已关闭；新增 **N-01（P1）**；新增 P2 N-02…N-14；**不可进 `[V]-1`**（N-01 + N-12 必修） |
| 复审 #2 | `task_id` = `ses_e35f3fbfaffekZaok8dxcC4Vby`；**CAUTION-PASS + SOFT_BLOCK(SB-B)**：P0=0、P1=5（P1-A…P1-E）、P2=13；**不可进 `[V]-1`**（P1-A…E 必修） |
| 复审 #3 | `task_id` = `ses_e35dc2bf4ffeFZU5Tmb6fB5ork`；**CAUTION-PASS**：P0=0、P1=2（P1-F / P1-G）、P2=12；**不可进 `[V]-1`** |
| 复审 #4 | `task_id` = `ses_e35cbc96dffemmfFhaSM8jsIjc`；**CAUTION-PASS**：P0=0、P1=1（P1-1：残留"链判定"表述）、P2=7；**不可进 `[V]-1`** |
| 复审 #5 | `task_id` = `ses_e35bbd5e6ffeilgNm3Mt8DoVne`；**CAUTION-PASS**：**P0=0、P1=0**、P2=3（P2-1° 已修；P2-2°/P2-3° 登记为 `[V]-1` 知情项 + T-MIG-0 复算）；**可进 `[V]-1`（带前置知情项）** |

> **台账（P1-13）**：GL-DR（前身组级 lead）`task_id` = **缺失（系统崩溃中断，未捕获）**；修复批 GL-FIX 自身 `task_id` 由主线程捕获回填（子代理不得自报）。不得把"本会话自身"写成 `actual agent id`。
>
> 本节由主线程在 GN-004 返回后逐字回填（防中断丢失）；未回填前不得宣称"四锚已过 GN-004"。

---

## 七、边界声明

1. **不宣称**：四锚闭合、实现完成、迁移完成、双通道通过、f37 本体任何闭合、漂移诊断"已闭合"（P1-12 已降级）。
2. **未写**：`current-note.md` / `public/**` / `.anchors/**` / `.eureka/**` / 产品码 / rules / 根 `AGENTS.md` / cherry / `.opencode/agents/**`。
3. **未执行**：dev、live、共享核/桥重启、git、任何删除/移动/覆盖。
4. **接续第一步**：GN-004 复审 #5 = **P1=0, CAUTION-PASS（可进 `[V]-1`）**；人类再裁 V-DRIFT-1..6（含 P2-2°/P2-3° 知情项）并给 `[V]-1`；之后从 WP1 派发。
5. **写面归因（P2-7）**：仓库无 VCS 基线；窗口内 `.eureka/**` / `modules/模块i_EurekaProkaryon/session/**` 有并行支线变动，**无法归因本批**（当前不可判定）。`[V]-1` 时请人类确认归属；本批自证写面仅 `.trae/specs/f37-drift-repair/**` + 变更档 + `test_reports/f37/drift/**`。

---

## 八、P2 逐条处置（修复批，留痕）

| # | 处置 | 落点 |
|---|---|---|
| P2-1 | **修正**：E5 改为 218 载体口径 + 131 迁移目标；manifest 证据 | spec §1.2 E5；note §三 |
| P2-2 | **修正**：`:158` → `:204`（`:158` 为函数起点） | spec §1.2 E10；变更档 §1.3 |
| P2-3 | **修正**：裁决档文件名 → `20261031_模块13_legacy86新标准迁移与样张.md` | spec §〇/§1.1；note §一；变更档 §1.1 |
| P2-4 | **修正**：E6 "全仓" → 限定域 + 残余域如实标注 | spec §1.2 E6 |
| P2-5 | **修正**：`120 项` → `12/12`（V1–V12） | note §三；tasks §1.1 |
| P2-6 | **修正**：AH 码表补 `legacy_carrier` / `AH-RETIRED-MANIFEST` | spec §2.5 |
| P2-7 | **修正**：A-D5 "6 组合" → **9 格** | checklist A-D5；spec D-5 |
| P2-8 | **修正**：A-D2-08 唯一主码 `AH-RETIRED` + 主码优先级 | checklist A-D2；spec §2.5 |
| P2-9 | **修正**：A-D7-04 / A-D4-03 去"?/视域判"，给确定期望 | checklist A-D7/A-D4 |
| P2-10 | **修正**：A-D9-01 恒真 → 逐文件分类计数（互斥/并集/清单） | checklist A-D9 |
| P2-11 | **修正**：A-D10/A-D11/A-D7-02 补红先证与自检 | checklist A-D7/A-D10/A-D11 |
| P2-12 | **修正**：legacy index 口径（87 文件 = 86 载体 + 1 索引；archive 豁免 87 载体 = 86 + h05） | checklist §九；spec §5.1 |
| P2-13 | **修正**：变更档 `related_files` 改实际文件 | 变更档 frontmatter |
| P2-14 | **修正**：`.opencode/agents` 覆盖需显式授权；未授权时只改 modules 侧并登记未闭合 | spec §3.4；topology §三 |
| P2-15 | **登记（价值判断，待 `[V]-1`）**：push/pull 并存语义三选项，推荐 A | note §五 V-DRIFT-6；spec §9.2 |
| P2-16 | **登记为已接受残留（P1-D 修正）**：既有 **24 条 L-03**（ns 8 + legacy 8 + h05 8），同源于 8 个 `.anchors/S2_步1..步8.json` 证据文件漂移；h05 的 8 条 claims 34–41 不是 h05 特有。旧 `validate_draft_result.json` 的 0 violations 属历史/不同 hash-scope 口径（现用 `--hash-scope all` 默认）。h05 不迁移、字节冻结；相关 claim 不进活跃集。证据：`wp0/adapter_ns_S2/**`、`wp0/adapter_legacy_S2/**`、`wp0/adapter_h05/**` | note §三；checklist §七；REPAIR_EVIDENCE §3 |
| P2-17 | **修正**：三值限定域 = 只读取证（不含实现/迁移/双通道）；漂移诊断降级为当前不可判定 | note §一(2)；checklist §七 |
| P2-18（新增观察） | `new_standard/legacy-86.anchor.md` 为 staging 大数组源、带 86-claim 块但**未计入 218**；已在排除清单显式登记（若未来纳入须重列并撤销 219 口径） | checklist §九；manifest `excluded_artifacts` |

---

## 九、GN-004 复审 #1 新发现（N-01…N-14）处置

| # | 级别 | 处置 | 落点 |
|---|---|---|---|
| N-01 | **P1** | **已修**：拆两份清单——迁移前 `corpus_manifest.json`（219 路径 = 218 载体 + index excluded）/ 目标态 `target_manifest.json`（220 路径 = 219 载体 + index excluded）；A-D9-01 并集对象固定后者 | spec §4.1；checklist A-D9-01/§九；REPAIR_EVIDENCE §2 |
| N-02 | P2 | **已修**：`F701@v3` 不进入会话注入域（`.eureka/` 无 scope 前缀；要注入须 H-04 注册前缀）；A-D7-04 加断言 | spec §4.1；checklist A-D7-04 |
| N-03 | P2 | **已修**：`AH-BODYHASH` 仅 header 载体；旧载体仍 L-03；二者由 carrier 互斥、不双报 | spec §2.5 |
| N-04 | P2 | **已修**：统一为 AH 七码 + 2 信息级 | spec §2.5；topology WP2/门；tasks WP2 |
| N-05 | P2 | **已修**：h05 块前 = 8 行 blockquote（第 3–10 行）+ 标题/空行 | spec E5；变更档 E5；REPAIR_EVIDENCE |
| N-06 | P2 | **已修**：改引 `wp0/adapter_h05/**`；旧 `validate_draft_result.json` 仅取 `archived_legacy_all` 字段，不采信其 violations | spec §2.4 |
| N-07 | P2 | **已修**：C 三个脚本 150.0/83.94/238.0s；聚合依赖 150s 脚本，83.94s 分片不能闭合整组 | REPAIR_EVIDENCE §1 |
| N-08 | P2 | **已修**：topology 恢复"必须由子代理承载"原文；单列未满足事实 + 证据缺失 | topology §二 |
| N-09 | P2 | **已修**：`related_files` 改具体文件（summary/result/time_wall 等） | 变更档 frontmatter |
| N-10 | P2 | **已修**：M3 必须沿用 v2 的 `id` 与 `subject` 原值（`v2` 为历史标识，非 generation） | spec §5.1 M3 |
| N-11 | P2 | **已修**：WP2 必须同步修订 `is_archived_legacy` docstring/契约说明并加反例测试；条件不放宽 | spec §2.4 |
| N-12 | P2 | **已修**：`index.md` classification = `excluded`（manifest 已重跑） | `wp0/corpus_manifest.json` |
| N-13 | P2 | **已修**：新增假设清单 A-1…A-7 + 重开条件 | spec §9.4 |
| N-14 | P2 | **已修**：三值按断言分列（E5 已闭合 / E1–E4·E7–E10 已复算可判 / E6 限定域+残余不可判定） | checklist §七；note §一(2) |

---

## 十、GN-004 复审 #2/#3/#4/#5 新发现处置

> #2（`ses_e35f3fbfaffekZaok8dxcC4Vby`）= P1-A…P1-E + 13 P2；#3（`ses_e35dc2bf4ffeFZU5Tmb6fB5ork`）= P1-F/P1-G + 12 P2；#4（`ses_e35cbc96dffemmfFhaSM8jsIjc`）= P1-1 + 7 P2；#5（`ses_e35bbd5e6ffeilgNm3Mt8DoVne`）= **P1=0** + 3 P2（P2-1° 已修；P2-2°/P2-3° 知情项）。

| # | 级别 | 处置 | 落点 |
|---|---|---|---|
| **P1-A** | P1（SOFT_BLOCK SB-B） | **已修**：A-3 改为"部分验证"（H1=1/front matter=0 130/130；44/44 h14 块前有 ```` ```text ```` 围栏）；迁移不受阻（迁顶后成为首围栏）；重开动作 = WP4 dry-run 逐文件确认 | spec §9.4 A-3 |
| **P1-B** | P1 | **已修**：文档级豁免加**路径护栏**（仅 legacy archive 路径或精确 h05 draft）；`new_standard/documents/**` 86 份归档副本不得豁免；A-D4-04 反例 | spec §2.4；checklist A-D4-04 |
| **P1-C** | P1 | **已修**：I-MIG-7 改为"活跃唯一 `(scope,subject,claim_type)` + 新增载体不得引入新 `(id,generation)` 冲突"；既有 86 组三重重复登记为基线；A-D9-08 断言冲突集合 == 86 键且新增 0，单次调用 + `--max-files 240 --max-claims 512` | spec I-MIG-7；checklist A-D9-08 |
| **P1-D** | P1 | **已修**：I-MIG-4 重写——131 AH 域 0 block；**既有 L-03 = 24 条**（ns 8 + legacy 8 + h05 8，同源 8 个 `.anchors/S2_步N.json`）登记为已接受残留并从 block 计数扣除；retired @v2 的 5/6 陈旧 evidence 单独登记；@v3 用 fresh 非 `.anchors/` 证据，否则闸门包；调用口径钉死 | spec I-MIG-4/§5.1 M3/§5.3/§5.4；REPAIR_EVIDENCE §3 |
| **P1-E** | P1 | **已修**：`[V]-1` 议程 4 项 → **6 项（V-DRIFT-1..6）** | topology §七；checklist §六 |
| **P1-F** | P1 | **已修**：全部 `enforce 0 violations` 改为 **AH-* 域 0 block**；L-03 既有残留 24 条独立判据；停止/重开条件改为 `AH-* 非 0 或 L-03 ≠ 24` | spec/topology/tasks/checklist/变更档 全量 |
| **P1-G** | P1 | **已修**：新增 **WP2b**（`core/state_vector.py` / `core/fold.py`，必要时 `ui/live_snapshot.py`）：`RETIRED_CARRIERS` 显式排除 `@v2`；I-MIG-7 ① / A-D9-08 ④ 改用 `state_vector.active_leaves` / `uniqueness_violations`；D-16/A-D9-10 正反测试 | spec §4.3/§5.1/§5.2；topology/tasks WP2b；checklist D-16/A-D9-10 |
| P2（13 项） | P2 | **已修/登记**：N-01 残差（target_manifest 标 planned + T-MIG-4 后产出）、N-04 残留（AH 七码）、N-06 引用倒置（旧文件只作字段旁证）、交叉引用 D-15/A-D15、A-D9-08 口径钉死、`--hash-scope all` 措辞、AH-POSITION 分支、A-4 已验证、manifest 字段改名（`head_15_paths`/`ahpos_compliant_paths` + AH-POS 计算/自检）、P2-16 归因（24 条同源 8 文件）、progress 心跳（corpus 已写；其余 stdout heartbeat 登记）、变更档元数据、语料语义登记；另修 P2-1 A-D4-04 期望码 / P2-2 旧码 `DOC-UNIQUE` / P2-3 AH-BODYHASH / P2-4 AH-POS 计算 / P2-5 签名 / P2-6 `S2_步N` / P2-7 E6 排除规划自身 / P2-8 五来源 / P2-9 证据清单 / P2-10 push/pull 默认 A / P2-11 沙箱重生成 / P2-12 FAIL 语义 | 见各节 |

| **P1-1（#4）** | P1 | **已修**：`tasks.md` WP4 交付删"非活跃由 @v3 supersedes 链判定"→"WP2b `RETIRED_CARRIERS` 显式过滤"；spec §十追加 v3 条目修正 v2 表述 | tasks WP4；spec §十 |
| P2-1（#4） | P2 | **已修**：停止/重开条件改为 `AH-* 非 0 或 L-03 ≠ 24（131+87 集）或 retired @v2 ≠ 5 或 L-06 重复基线 ≠ 172` | spec §八/§9.4；topology §八；checklist §八 |
| P2-2（#4） | P2 | **已修**：口径改为 **3 组目录 + 2 单件 = 5 来源**（不再写"4 组"） | spec §〇/§1.2/§9.4；note §三；manifest scope_note |
| P2-3（#4） | P2 | **已修**：`RETIRED_CARRIERS` 物化于 `core/retired_carriers.py`（单 owner 叶 P1/WP1；WP2b/WP4 只读） | spec §4.3/§5.1；topology §三；tasks WP1 |
| P2-4（#4） | P2 | **已修**：spec/checklist 追加 v3 修订条目（append-only） | spec §十；checklist §十 |
| P2-5（#4） | P2 | **已修**：A-D2 补 A-D2-10 `AH-MISSING` / A-D2-11 `AH-BODYHASH`（11 fixture） | checklist A-D2 |
| P2-6（#4） | P2 | **已修**：topology §4.0 冲突图 + 每波最大独立集（可复算口径） | topology §4.0 |
| P2-7（#4） | P2 | **登记（当前不可判定）**：无 VCS 基线，窗口内 `.eureka/**` / `modules/模块i...` 变动无法归因；`[V]-1` 请人类确认 | spec §9.3；note §七 |
| O-1 / O-2 | 观察 | **登记**：`apply_text_fixes.py` 写为 CRLF（语义无影响，字节基线前需 LF 归一）；CH-DRIFT-3 的 s0601 须列 exhaustive 消费者影响 | REPAIR_EVIDENCE §5；spec §4.3 |

| P2-1°（#5） | P2 | **已修**：变更档 §三 步骤 3 "4 组（87/44/86/1）" → **5 来源（3 组目录 + 2 单件）** | 变更档 §三 |
| P2-2°（#5） | P2 | **已登记**：I-MIG-7 显式推导 **L-06 重复基线 = 86×3 − 86 = 172** | spec I-MIG-7 |
| P2-3°（#5） | P2 | **已登记**：L-03=24 为"已知 8 源"外推（h14 未实跑）；**T-MIG-0 用 131+87+1 全集单次调用实测替换 24** | spec I-MIG-4；checklist A-D9-09；REPAIR_EVIDENCE §3 |
| O-1/O-2（#5） | 观察 | **已登记**：A/REPORT "四组"为历史辅助表述（以 5 来源为准）；D-8 证据形态改 A-D8 | REPAIR_EVIDENCE §2；spec D-8 |

**结论**：复审 #5 = **CAUTION-PASS，P1=0**；P2-1° 已修，P2-2°/P2-3° 作为 `[V]-1` 知情项 + T-MIG-0 复算。**可进 `[V]-1`（带前置知情项）；不宣称四锚闭合。**
