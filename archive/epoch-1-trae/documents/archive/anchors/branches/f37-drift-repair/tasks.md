# f37 漂移修复 · 执行面（tasks.md）

> **状态**：规划（L2）。WP0（规划）已完成；WP1–WP8 未启动。**本文件只登记任务与台账，不代表任何闭合。**

---

## 〇、三段交接

### (1) 工程过程

1. 依据 spec §二~§八 拆 WP1–WP8；每 WP 单一写面、单一 owner、可机判闭合。
2. 本批实际执行 = WP0：取证（叶 A/B/C）+ 四锚成文 + GN-004 审四锚。
3. 标串并行、失败回退、人类门与 GN-004 时点。

### (2) 交接状态

- WP0 **已完成**（四锚 + note + 变更档 + 证据）；
- 人类 `[V]-1` **未发生**；WP1–WP8 **未启动**。

### (3) 最终结果

- 本批实体产出：`.trae/specs/f37-drift-repair/{spec,topology,tasks,checklist,note}.md`、`.trae/documents/20261110_模块13_f37机械头部漂移修复.md`、`test_reports/f37/drift/{A,B,C}/**`。
- **无产品改动、无迁移、无 live。**

---

## 一、委派台账

### 1.1 本批（WP0）实际拉起

| 阶段 | `[P]组` | subagent_type | 内容 | 预期产物 | 第二落点 | 组级包/owner | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| GL-DR | W0 | `general` | 组级语义层（规划/集成/残差） | 四锚 + note + 变更档 | 本目录 + `.trae/documents/20261110_模块13_f37机械头部漂移修复.md` | `anchor-header/v1` 口径 + AH 码表 + 迁移不变式 | 回四锚 v1 | **缺失（系统崩溃中断，未捕获）**（P1-13；不得写"本会话自身"） | 已完成（规划；承载证据缺失） |
| GL-FIX | W0 | `general` | P1-1…P1-14 修复 + P2 处置 + 多轮 GN-004 复审 | 四锚 v2/v3 + `drift/wp0/**` | 本目录 + `.trae/documents/20261110_模块13_f37机械头部漂移修复.md` | 修复口径 + 复审链 | 回四锚 v1 | `ses_e3617268cfferWA3Ea13MuEK2k` | 已完成（复审 #5 P1=0、P2=3） |
| 叶 A | W0 | `general` | 语料/位置/哈希盘点（只读） | `drift/A/{census.json,REPORT.md,commands.md,tools/**}` | `test_reports/f37/drift/A/` | 语料事实 | 标记 BLOCKED（不猜） | `ses_e36570bebffeGGjmPdMSoinHWk` | 已完成（只读） |
| 叶 B | W0 | `general` | 接口/生产者/消费者扫描（只读） | `drift/B/{interface_map.json,REPORT.md,commands.md}` | `test_reports/f37/drift/B/` | 接口事实 | 标记 BLOCKED | `ses_e3656ecbaffeN3R9RzeL0im4ZP` | 已完成（只读） |
| 叶 C | W0 | `general` | **独立**复核 V1–V12（不采信 A/B 数字） | `drift/C/{verification.json,REPORT.md,commands.md,probe_*}` | `test_reports/f37/drift/C/` | 独立核验结论 | `UNDECIDABLE` | `ses_e364da66dffetaF8KY72Cp7Cir` | 已完成（12/12 复算一致；**辅助证据，非 F40 闭合证据**） |
| G-DRIFT-0 | W0 | `GN-004` | 四锚独立审查 | 审查结论 | 本目录 | — | 修正后复审 | 见 §1.3 | 见 §1.3 |

> **独立核验声明**：叶 C 未采信叶 A/B 的数字，从原始文件独立复算 12 项（V1–V12）；其对 V4 的残余（126 万文件未扫完）已如实标注为覆盖率残余，不冒充"全仓 0 命中"的绝对断言。

### 1.2 计划拉起（WP1–WP8 + WP4-G，未启动 = 待回填）

| 阶段 | `[P]组` | subagent_type | 内容 | 预期产物 | 第二落点 | 组级包/owner | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 叶 P1 | W1 | `general` | WP1 契约与策略层 | `anchor_header.schema.json` 草案 + `header_policy.py` + AH 码表 | `drift/wp1/**` + `drift/schema/**` | 契约口径/1 | 删新文件 | 待回填 | 未启动 |
| 叶 P2 | W1 | `general` | WP2 捕获+校验 | `extract_declared` + AH 七码 + `legacy_carrier`/`AH-RETIRED-MANIFEST` + `--carrier` + fixture | `drift/wp2/**` | 捕获校验/1 | 还原原文件 | 待回填 | 未启动 |
| 叶 P2b | W1 | `general` | WP2b 活跃过滤（P1-G） | `RETIRED_CARRIERS` 排除 @v2 + 正反测试 | `drift/wp2b/**` | 活跃过滤/1 | 还原 `state_vector.py`/`fold.py` | 待回填 | 未启动 |
| 叶 P3 | W1 | `general` | WP3 模板 + Homura 双落点 | 头部模板 + 两处 prompt 增补 | `drift/wp3/**` | 规范文本/1 | 还原基线 | 待回填 | 未启动 |
| 叶 P4a | W2 | `general` | WP4 M1 迁移（86） | 86 份头部化 + 哈希对照 | `drift/migration/m1/**` | 迁移/1 | 按 backup 还原 | 待回填 | 未启动 |
| 叶 P4G | W2 | `general` | WP4-G 生成器对齐（三份） | 顶部 header + 散文一致 + 重生成 AH-* 域 0 block（L-03 残留 24 不计入） | `drift/wp4g/**` | 生成器/1 | 还原三份生成器 | 待回填 | 未启动（P1-7） |
| 叶 P4b | W2 | `general` | WP4 M2 迁移（44） | 44 份头部化 + 哈希对照 | `drift/migration/m2/**` | 迁移/1（共享不变式） | 同上 | 待回填 | 未启动 |
| **Homura** | W2 | 治理面（非 `general`） | WP4 M3：`F701@v3` 新目录 | 新目录 + 2 claims + 前后 sha256 | `drift/migration/m3/**` | 迁移/2 | 删除新目录 | 待回填 | 未启动（需人类逐路径授权） |
| 叶 P5 | W2 | `general` | WP5 注入层 | 捕获/拼接/预算/去重 + 桥最小接线 | `drift/wp5/**` | 注入/1 | `EUREKA_HSG_HEADER=off` | 待回填 | 未启动 |
| Geass | W2 | 治理面 | WP6 public 落位（CH-DRIFT-1/2/3） | `anchor_header.schema.json` + `anchor_adapter.interface.json` 的 `input_kind` 新枚举 | `drift/wp6/**` | 契约/2 | 未批前内置 schema | 待回填 | 未启动（s0601 + 人类） |
| 叶 V1 | W3 | `general` | WP7 独立只读核验 | 核验报告（不采信实现叶） | `drift/verify/v1/**` | 核验/1 | UNDECIDABLE | 待回填 | 未启动 |
| 叶 V2 | W3 | `general` | WP7 通道 B（MDLT） | 注入证据 + 红先证 + 清理 | `drift/verify/v2/**` | 双通道/1 | BLOCKED（前置门） | 待回填 | 未启动 |
| G-DRIFT-W1 | W1 | `GN-004` | 契约/策略/捕获/校验审查 | 结论 | 本目录 | — | 修正后复审 | 待回填 | 未启动 |
| G-DRIFT-W2 | W2 | `GN-004` | 模板/Homura/迁移审查 | 结论 | 本目录 | — | 复审 | 待回填 | 未启动 |
| G-DRIFT-T3 | W3 | `GN-004` | 全量收口审查 | 结论 | 本目录 | — | 复审 | 待回填 | 未启动 |

- **【2026-11-12 校正 · append-only · M3 台账】** 人类裁决**删除 FIXATION、删除 @v2、五份 F701 固定文档就地加机械头、不建 @v3**。上表 `Homura` 行「WP4 M3：`F701@v3` 新目录」**已被替换**为：**WP4 M3 = 五份固定文档就地各加 `anchor-header/v1` + 删除 `FIXATION.md` + 删除 `F701_eureka-prokaryon@v2/`（Homura 执行；无 @v3）**；本叶（M3 准备）只产出 `test_reports/f37/drift/migration/m3/**` payload 与 `.eureka/specs/` 草稿同步。原行保留作历史。

> **修复批 GL-FIX（本批）**：由主线程派发；子代理自身 `task_id` 由**主线程**从 task 工具结果捕获回填（子代理不得自报）。前身 **GL-DR 的 `task_id` = 缺失（系统崩溃中断，未捕获）**；本表不写"本会话自身"（P1-13）。
> **F40 取证（P1-12）**：`wp0/adapter_A_census/**`（A 盘点 PASS）与 `wp0/adapter_corpus/**`（载体清单 PASS）为适配器入口证据；B/C 为辅助只读取证，不构成闭合证据。

### 1.3 G-DRIFT-0 回填

| 项 | 值 |
|---|---|
| `task_id` | `ses_e361f14dfffeHJ6HUjehVEFVPH` |
| 结论 | **警示放行（CAUTION-PASS；P0=0、P1=14、P2=17）**；当前版本不可进 `[V]-1`，先修 P1-1…P1-14 后完整复审 |
| 处理 | 修复批（GL-FIX，`ses_e3617268cfferWA3Ea13MuEK2k`）已逐条关闭 P1-1…P1-14 并处理 P2-1…P2-17；GN-004 复审链：#1 `ses_e360833a0ffe4whTUpd6ri1FXn`（CAUTION-PASS；N-01(P1)+N-02…N-14(P2)）；#2 `ses_e35f3fbfaffekZaok8dxcC4Vby`（CAUTION-PASS + SOFT_BLOCK SB-B；P1-A…P1-E）；#3 `ses_e35dc2bf4ffeFZU5Tmb6fB5ork`（CAUTION-PASS；P1-F/P1-G + 12 P2）；#4 `ses_e35cbc96dffemmfFhaSM8jsIjc`（CAUTION-PASS；P1=1 + 7 P2）；**#5 `ses_e35bbd5e6ffeilgNm3Mt8DoVne`（最终：CAUTION-PASS；P0=0、P1=0、P2=3）** ⇒ **可进 `[V]-1`（带前置知情项）**（见 note §六/§九/§十） |

---

## 二、任务清单（WP 级）

### WP1 契约与策略层

- **写面**：`modules/模块13.../core/header_policy.py`（新）、`modules/模块13.../core/retired_carriers.py`（新，单 owner）；`test_reports/f37/drift/schema/**`。
- **交付**：`anchor_header.schema.json` 草案（顶层 `schema/scope/claims`，`additionalProperties:false`，claim 14 必填，与 `anchor/v1` 结构等价仅 discriminator 不同）；`header_policy.py`（`EUREKA_HSG_HEADER` 单点读取，`off|warn|enforce`，缺省 `warn`）；AH 七码 + 2 信息级常量表；`retired_carriers.py`（`RETIRED_CARRIERS` 物化，含 `F701@v2` 路径 + 后继 `@v3` + 原 sha256 + 理由）。
- **闭合判据**：合法/非法 fixture 双通过/双拒绝；策略三档取值可枚举且无第二读取点（grep 证据）；红先证 2 条。
- **回退**：删两个新文件。

### WP2 捕获 + 校验

- **写面**：`modules/模块13.../extractors/**`、`validators/**`。
- **交付**：`DeclaredDoc` 捕获（双载体 + AH-POS 五条判定 + `position_ok`）；`anchor_validate` 增 AH-SCHEMA/AH-MISSING/AH-POSITION/AH-DUAL/AH-RETIRED/AH-MULTI + `legacy_carrier` / `AH-RETIRED-MANIFEST` 与 `--carrier`；archive 豁免谓词 `is_archived_legacy_doc` **复用 `is_archived_legacy`**（claim_type ∈ {closure,evidence} + status archived + provenance structured + authority none + evidence 全为 file 且 ref ∈ `.anchors/`；**文档级 = 全部 claim 满足**）。
- **闭合判据**：位置矩阵 11 fixture 精确 `rule+pointer`；豁免谓词只对 archived/structured/file/none 放行，活跃 claim 反例必拒；131 份真语料在 `enforce` 下（迁移后）AH-* 域 0 block（L-03 残留 24 不计入）；红先证 ≥5 条。
- **回退**：还原原文件（备份 sha256）。

### WP2b 活跃过滤（P1-G 新增）

- **写面**：`modules/模块13.../core/state_vector.py`、`core/fold.py`（必要时 `ui/live_snapshot.py`）、`test_reports/f37/drift/wp2b/**`。
- **交付**：在活跃入口按 `RETIRED_CARRIERS` **显式排除** `F701@v2`（不改 v2 文件、不改 `status`）；`@v3` 的 `generation=2 + supersedes` 由 L-06 校验；正反测试（去掉过滤 → 同键 `uniqueness_violations` 必报冲突）。
- **闭合判据**：`state_vector.active_leaves` 中 `@v2` 缺席、`@v3` 在；同键 `uniqueness_violations=0`；A-D9-10 红先证两跑；既有 86 组三重重复（status=archived）不受影响。
- **回退**：还原 `state_vector.py`/`fold.py`（备份 sha256）；不影响 `.anchors`。

### WP3 模板 + Homura 双落点

- **写面**：`modules/模块13.../templates/**`；`modules/模块2.../Homura_prompt.md`；`.opencode/agents/Homura/prompt.md`。
- **交付**：模板改为"顶部唯一 `anchor-header` + 迁移注记"；11 条**编号不变**，仅 rule 1/10 增补位置与捕获口径 + 小节头版本行；两处 prompt 逐字节同文。
- **闭合判据**：11 条仍逐条可检索（编号 1–11 齐全）；两文件 sha256 相等；非法写入（缺头/错位）被 validator 拒绝并有红先证。
- **回退**：还原模板与两处 prompt（基线 sha256 `50617F1A…4A23`）。

### WP4-G 生成器对齐（P1-7 新增）

- **写面**：`test_reports/f37/hsg/new_standard/tools/build_documents_v2.py`（块写入 `:204`）、`build_new_standard.py`（`:134`）、`test_reports/f37/hsg/h14/c/tools/gen_documents.py`（`:230/:288-290`）、`test_reports/f37/drift/wp4g/**`。
- **交付**：三份生成器改为**顶部唯一 `anchor-header`**；散文定位词与头部一致（支撑 P1-6 的 (a) 路径；若 `[V]-1` 选 (b)，新件仍生成正确散文，旧件残留登记）；**重生成只在沙箱副本进行，不覆盖 M1/M2 语料**（否则破 I-MIG-1/2/6）；重生成脚本与 dry-run。
- **闭合判据**：沙箱重生成后 `enforce` 档 **AH-* 域 0 block（L-03 残留 24 不计入）**；生成物块在顶部（AH-POS 合规）；二次重生成幂等；**未对齐前 M1/M2 语料冻结**（不得重生成覆盖）；**若选择覆盖 M1/M2，必须走 P1-6 (a) 增量例外并重新定代，不能同时声称 I-MIG-1/2/6 成立**。
- **回退**：还原三份生成器（备份 sha256）；语料保持冻结。

### WP4 迁移（M1/M2/M3）

- **写面**：`test_reports/f37/hsg/new_standard/documents/**`（86）、`test_reports/f37/hsg/h14/documents/**`（44）、`.eureka/.anchors/specs/F701_eureka-prokaryon@v3/**`（**Homura + 人类授权**）、`test_reports/f37/drift/migration/**`。
- **交付**：131 份头部化；dry-run 报告（逐文件前后 `body_hash` + 行数 + sha256 + 块 JSON 深度相等）；守恒表（**目标态 219 = 131 + 87 + 1；迁移前 218**）；例外清单；`RETIRED_CARRIERS` 清单（仅 `F701@v2`；**非活跃由 WP2b 的 `RETIRED_CARRIERS` 显式过滤（`state_vector`/`fold`）判定，判据见 D-16/A-D9-10**）；`F701@v3` = `generation=2` + `supersedes` 逐条指向 v2。
- **闭合判据**：I-MIG-1..7 全成立（含 I-MIG-6 块 JSON 深度相等 / I-MIG-7 跨文档 `(id,generation)` 唯一）；`body_hash` 131/131 不变；archive 87/87 字节零改动；`F701@v2` 零改动且后继 `@v3` 存在；幂等（二次运行 0 变化）；CP-F37-SYS as-of 复跑留痕；**逐文件分类计数**（非恒等式）。
- **回退**：`backup/<sha256>.md` 逐文件还原（先校验 sha256）。

- **【2026-11-12 校正 · append-only · WP4/M3】** 人类裁决替换 M3：**五份 `.eureka/.anchors/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist,note}.md` 就地各加 `anchor-header/v1`（`generation=1`、`supersedes=null`、`provenance=declared`、`body_hash` 剔头实算）；删除 `FIXATION.md`；删除 `F701_eureka-prokaryon@v2/`；不建 `@v3`**。写面随之变为：`test_reports/f37/drift/migration/m3/**`（本叶）+ `.eureka/.anchors/specs/F701_eureka-prokaryon/**` 五份就地加头与两处删除（**Homura + 人类逐路径授权**）。**守恒新算 = 135 header（86+44+5）+ 87 archive + 0 retired = 222**；原 `131`/`219` 保留作历史、不作验收值。闭合判据同步：`body_hash` 5/5 不变；`FIXATION.md` 与 `@v2/` 不存在；5 份 payload 过 `anchor_header` schema；`FIXATION` 草稿残留（除「已移除」说明）= 0。

### WP5 注入层

- **写面**：`modules/模块0.../u0_hsg_signal.py`、`u0_http_bridge.py`（最小接线）。
- **交付**：`DeclaredDoc` 捕获调用 + `format_header_context` + 分段预算（**声明头段 ≤20 行 = 1+3×6+1；卡片段沿用 62；总 ≤82**）+ 文档集合/枚举源（`scopes.yaml` 路径映射 + 显式批次清单；选择优先级见 spec §4.1）+ `还有 K 个` + 去重（path, body_hash, generation）+ 四边界注入；空转修复（数据源 = 文件，不依赖未接线的 `leaf_provider`）。
- **闭合判据**：注入文本含 scope / claim id / asserted_status / authority / body_hash 前缀；预算与 remainder 正确；不产出 meaning/action（结构断言）；`off` 档完全回退；单测 + 契约测试红先证。
- **回退**：`EUREKA_HSG_HEADER=off` + 删声明头段路径。

### WP6 public 契约落位（CH-DRIFT-1/2/3）

- **写面**：`public/schema/anchor/**`（**仅 Geass**）。
- **交付**：`anchor_header.schema.json` 1.0.0 + `anchor.schema.json` 的 `@deprecated` 注释 + `anchor_adapter.interface.json` 的 `input_kind` 新增 `markdown_anchor_header_block`（**CH-DRIFT-3**，MINOR）；s0601 文档 + CHANGELOG 条目。
- **闭合判据**：契约测试双通过/双拒绝；H-01 草案与正式契约一致；GN-004 + 人类批准。
- **回退**：未批前不写；已落位删除需单独 public 授权。

### WP7 独立核验与双通道

- **写面**：`test_reports/f37/drift/verify/**`。
- **交付**：独立只读核验（V1 叶，不采信实现叶自证）；通道 A（A-D1~A-D15，经适配器入口）；通道 B（B-D1/B-D2，MDLT v2 前置门）。
- **闭合判据**：两通道全绿；红先证两跑；器械自检成立；B 前置门全 PASS（否则 `BLOCKED`）；精确清理。
- **回退**：不全绿不进入 WP8；登记残余。

### WP8 收口

- **写面**：`.trae/specs/f37-drift-repair/**`（GL-DR）+ 变更档终稿。
- **交付**：`warn→enforce` 切换记录；四锚同步（结果/证据/三值）；变更档填写"实际修改 + 测试结果 + 经验教训"。
- **闭合判据**：D-1~D-15 全满足；GN-004 + 人类 `[V]`；`current-note` 由**主线程**更新（G2）。
- **回退**：保持 `warn`；四锚回滚到本规划版。

---

## 三、依赖

- WP1 → WP2、WP3（策略单点先于判定实现与文本规范）。
- WP2 → WP4-G（生成器需用新捕获/校验自检）。
- WP4-G → WP4（**硬前置**：生成器未对齐前迁移会被重生成覆盖）。
- WP2 → WP5（注入需用新捕获器）。
- WP2 → WP2b（活跃过滤需新捕获/校验口径）。
- WP1 → WP6（schema 草案先于落位）。
- WP2/4/5 → WP7（核验对象先存在）。
- WP7 → WP8。
- **M3（F701@v3）额外依赖**：人类逐路径写授权（`.eureka/.anchors/**` 默认只读）。
- **【2026-11-12 校正】** 上条 `M3（F701@v3）` 已被人类裁决替换为 **M3 = 五份 F701 固定文档就地加头 + 删除 FIXATION/@v2（无 @v3）**；依赖不变：仍须人类逐路径写授权 + Homura 执行（`.eureka/.anchors/**` 本叶只读）。

---

## 四、波次

| 波 | 任务 | 门 |
|---|---|---|
| W0 | WP0 + G-DRIFT-0 + 人类 `[V]-1` | 无实现 |
| W1 | WP1 →（WP2 ∥ WP3）→ WP2b | 契约口径 + 策略单点 + 活跃过滤正反测试 |
| W2 | WP4-G → WP4；WP5 ∥ WP4；WP6 独立队列 | 捕获/校验绿 + 生成器重生成 AH-* 域 0 block（L-03 残留 24 不计入） |
| W3 | WP7（独立核验 + A/B） | 迁移守恒 + 注入可见 |
| W4 | WP8 | 双通道全绿 + GN-004 + 人类 `[V]-3/[V]-4` |

---

## 五、闭合判据（任务级最低）

- 每 WP：产物存在 + 正反 fixture/测试 + 红先证（如适用）+ 器械自检 + 第二落点证据。
- 契约类：schema/签名/字段一致；无放宽既有断言（尤其 L-04/L-08 与 archive 豁免不得被复用放宽）。
- 迁移类：守恒 + `body_hash` 不变 + archive 零改动 + 幂等 + 人类预览确认。
- 治理类：GN-004 独立读取四锚原文，不得只接收摘要。

---

## 六、失败回退

- 通用：回上一绿 + 关闭开关（`EUREKA_HSG_HEADER=off`）+ 按 sha256 备份还原；账本/`.anchors` 从不回写。
- WP2/WP3：校验器与 prompt 可独立回退。
- WP4：逐文件还原；**archive 永不改动**故无需回退。
- WP5：删声明头段路径即可回到"仅卡片"。
- WP7/WP8：未闭合项显式登记；不宣称闭合。

---

## 七、停止条件

单次 >5min（未获批）、无界循环、可见窗、`avail < 6144MB`、RSS >1GB、`body_hash` 漂移、archive 字节漂移、双载体出现、契约未批先写 `public/`、校验器自身死循环 → **立即停手上报**。

---

## 八、`task_id` 捕获与回填（rules-7）

1. 每级 `task_id` 由**拉起方**从 `task` 工具结果逐字捕获；未看到写「当前不可判定」。
2. 首次看到 → 立即回填本表 + 第二落点。
3. 续接用同一 `task_id`；不得新建"回忆上一次"。
4. 子代理不得越级宣称闭合；越级/人类裁决点返回闸门包 → 上级 → 同一 `task_id` 续接。
5. 组级 lead 可在自身委派范围内再拆叶并自行发起 GN-004；不得越级闭合。
6. **GL-DR `task_id` = 缺失（系统崩溃中断，未捕获）**；修复批 GL-FIX 自身 `task_id` 由主线程捕获回填。**不得把"本会话自身"写成 `actual agent id`**（P1-13）。

---

## 九、修订记录（append-only）

- **v1（2026-11-11）**：执行面首版。WP0 台账（A/B/C + GN-004）+ WP1–WP8 计划台账 + 依赖/波次/闭合/回退/停止。**WP1–WP8 未启动；未宣称任何闭合。**
- **v2（2026-11-11，修复批 GL-FIX）**：P1-13 修正台账（GL-DR `task_id` = 缺失，不写"本会话自身"；GL-FIX 由主线程回填）；P1-7 新增 WP4-G（生成器对齐，先于 WP4）与 W2 门；P1-8 迁移/WP5 口径（219/218、I-MIG-6/7、预算 20/62/82）；P1-2 WP2 豁免谓词复用；P1-12 F40 取证口径。**仍未启动任何 WP。**
- **v3（2026-11-11，复审 #2/#3 修复）**：P1-G 新增 **WP2b**（活跃过滤，写面 `state_vector.py`/`fold.py`）+ 台账/依赖/W1 门；P1-F 所有 `enforce 0 violations` 改 AH-* 域 0 block + L-03 24 独立判据；P1-E 议程 1..6。**仍未启动任何 WP。**
- **v4（2026-11-12，M3 人类裁决 · append-only）**：M3 由「新建 `@v3`」改为「五份 F701 固定文档就地加 `anchor-header` + 删除 `FIXATION.md` + 删除 `@v2/`，不建 `@v3`」；台账/WP4/依赖同步校正；守恒 **135 + 87 + 0 = 222**。本叶只做 payload 与草稿同步。**未启动任何实现 WP。**
