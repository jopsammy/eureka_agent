# W3-H · f37/f40 文档/口径批 · 交付 brief（f40 侧）

```yaml
timestamp: "2026-11-08"
issue_id: "W3H-f37-f40-doc-alignment-f40"
status: "已完成（H 项文档/口径落账；不含人类签收 / 不含 live）"
role: "W3-H 文档/口径批叶（f40 侧）"
scope: "只写 .trae/specs/f40-test-entry-adapter/**；不改根 AGENTS / current-note / public / 用户 DECISION_SHEET / 产品码 / rules；不跑 live / 不跑 F40 测试"
related_files:
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/spec.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/topology.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/tasks.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/checklist.md"
  - "d:/eureka_agent/.trae/specs/f40-test-entry-adapter/ledger/w3h_f40_brief.md"
affected_modules: ["f40-test-entry-adapter"]
```

> **性质**：W3-H 是 `S5_REPLAN_v2 §二 W3-H`（f37/F40 文档/口径批）的静态叶。本文件是 **H-1..H-8 的裁决对齐 / 状态登记 / 排期**，**不宣称 F40 全局闭合**，**不代签人类裁决**。
> **四锚已读**：`f40-test-entry-adapter/{spec,topology,tasks,checklist}.md` + `note.md` + `ledger/s_b3_closeout_package.md`（2026-11-08 本批，逐份原文）。
> **输入**：`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_04_alignment}.md`、`human_review/DECISION_SHEET.md`（只读）。

---

## 〇、首屏结论

1. **G1–G6 = 技术判据接受**（H-1 人类裁决原文「接受签收」）；**G7 = 人类签收 / 全局闭合记录待办**——本叶**不代签、不写成已闭合**。
2. **H-2 = 签收/全局强制（人类明确意图）**：§4.10 / §4.13 / §4.16 的 F40 条款正式全局强制；根 `AGENTS.md` v46 **文本已上提**；后续修改走 GN-004 + 人类。本叶不改根 AGENTS。
3. **H-3 = A（只阻一级事故）**；**H-4 = C（资源不可验降级）**；**H-5 = 不设全局迁移批次**；**H-6 = N0 立即**；**H-7 = R2「非 F40」**；**H-8 = 主线程 closeout 统一文档引用**（只改引用，不改判据，不是 current-note）。
4. **未宣称**：F40 全局闭合 / G7 签收完成 / 迁移完成 / CI 强制 / 非 Windows 移植 / O4·O6 关闭——全部保持「未闭合 / 残余 / 待人类」。
5. **本叶未跑 F40 self-test / trial / live**：H 项为文档/口径落账；技术判据证据沿用既有（**未新增运行期证据**）。

---

## 一、G1–G7 状态（H-1 / H-2 基础）

| # | 判据 | 独立证据（既有） | 本批判定 |
|---|---|---|---|
| **G1** | self-test **15/15** | 最新 run `test_reports/f40_test_adapter/self_test/20261106T173336Z_31060/` = **8.635s / 15 场景**；锚点引用 `20261106T172321Z_28704` = **9.567s / 15**；adapter SHA256 `E7DC5DA8…8BD69E67C1` | **接受（技术判据满足）** |
| **G2** | trial **4/4** | `test_reports/f40_test_adapter/trial/{T1_python_ok,T2_existing_script,T3_parallel}/**`：T1 1 / T2 1 / T3 2，全 `PASS`、`orphans=[]`、`wall_violation=false` | **接受（技术判据满足，范围受限：非 MDLT 实机）** |
| **G3** | GN-004 **R1/R1b/R2** | `test_reports/f40_test_adapter/gn004/{R1_review,R1b_review,R2_review}.md`：三次均 **CAUTION-PASS / 警示放行**；HARD/SOFT_BLOCK = 无；C1–C12 成立 | **接受（独立审查通过 ≠ 闭合）** |
| **G4** | 四锚齐备 | `spec/topology/tasks/checklist` + `note`；`tasks §三` 台账；`G2 = N/A`（spec §十二 / checklist §七） | **接受（结构满足）** |
| **G5** | 证据齐备 | self-test 每 case 13 文件；trial 每 case 9 文件；`summary/time_wall/result/orphans` 可读 | **接受（静态抽检）** |
| **G6** | AGENTS 上提（文本） | 根 `AGENTS.md` v46：§4.10 测试执行纪律 / §4.13 唯一入口适配器段 / §4.16 规则 4 引用 | **接受（文本已上提）** |
| **G7** | 人类签收 / 全局闭合 | **无签收记录落地于 f40 证据面** | **待人类（本叶不代签；不写成已闭合）** |

> **H-1 口径**：人类裁决原文 =「接受签收」；本叶据此登记 **G1–G6 = 接受**。**G7 的独立签收记录**未由本叶生成、也未见已落地 → 登记为 **「G7 人类签收待（记录待主线程/人类落盘）」**，**不伪造、不写成「已签收」**。
> **H-2 口径**：人类裁决原文 =「签收，全局强制。这是人类的明确意图」→ §4.10/§4.13/§4.16 F40 条款**正式全局强制**；根 AGENTS 文本已上提，本叶**只登记效力**，不改根 AGENTS。

---

## 二、H-1..H-8 逐条

### H-1 · F40 全局闭合签收（D；接受签收）

- **人类裁决**：接受 G1–G6 + 签收 G7；F40 全局强制。
- **本批动作**：G1–G6 **接受**（证据见 §一）；**G7 签收记录待**（不代签）。
- **边界**：签收的是「适配器自身的 G1–G7」，**不是**「所有残余都完成」；CI / 迁移 / 非 Windows / O4 / O6 仍标残余。
- **状态**：**G1–G6 接受；G7 待人类落记录；F40 未全局闭合**。

### H-2 · AGENTS 全局强制正式化（D；签收/全局强制）

- **人类裁决**：「签收，全局强制。这是人类的明确意图」。
- **本批动作**：登记 **§4.10 / §4.13 / §4.16 的 F40 条款正式全局强制**；绕过适配器 = 违规的纪律在案；后续修改走 **GN-004 + 人类**。
- **文本事实**：根 `AGENTS.md` v46 已含 §4.10「测试执行纪律（2026-11-07 F40 补）」、§4.13「唯一测试入口适配器（F40；2026-11-07 人类授权；强制）」、§4.16 规则 4 适配器引用——**文本已上提**。
- **边界**：本叶**不改根 AGENTS**；「已上提」≠ 本叶「已代签」。

### H-3 · O4 残余：只保「阻断一级事故」（D=A）

- **口径**：维持 **A**——root 自然退出**只报告、不自动清扫**；唯一硬底线 = **不得因残留导致整个集群卡死（一级事故）**；`PASS` 语义不因「有 orphan」自动改。
- **detached 对抗红先证**：只需证明该底线（非扩展清扫策略）。
- **其他语义归因**：下沉给 agent / 中层 / 叶自主判断。
- **禁止**：实现未裁决的 B/C 清扫/严格门。
- **证据**：`orphans.json` 报告在案；一级事故阻断证据（后续按需补）。

### H-4 · O6 avail 未知：C（显式覆盖；D=C）

- **口径**：默认 `BLOCKED(resource_unverifiable)`；`--allow-unknown-avail` 时放行并标 **`degraded=true`**；随 **N3** 落地；CI / 闭合门更严口径**按支线另定**（不自动等同 B）。
- **验收**：CLI 行为 + `degraded` 标记 + 红先证；未知 avail 不再静默 fail-open。
- **注**：用户只写「C」；「CI/闭合门 B」不是逐字裁决，标为执行建议。

### H-5 · 适配器迁移：就地调优，不设全局批次门（A）

- **口径**：**不设全局 B0/B1 迁移批次门**；各支线 owner 在使用 F40 适配器时**自行适配**（配方/参数/兼容入口），并在各自证据中留痕；**F40 侧只保「唯一入口 + 墙执行」**，不扩范围、不代改他支线脚本本体。
- **本批动作**：删除「全局适配器迁移批次」排期；登记各支线就地适配（不在本叶执行）。
- **验收**：无新增全局迁移门；各支线适配记录可查；F40 不被扩权。

### H-6 · 非 Windows：N0 立即（D）

- **口径**：**N0 政策立即生效**——当前 **Windows-only**；非 Windows 结果只能 `BLOCKED` / `UNDECIDABLE`；**N1/N2/N3 不在本轮排期**（后续按需）。
- **验收**：平台口径文本；非 Windows 无闭合证据；N1–N3 标后置。
- **注**：N1/N2/N3「后」是从「N0 立即」推出的排序，不是逐字裁决其具体时间。

### H-7 · O8 mtime：接受 R2「非 F40」（D）

- **口径**：登记残余：`.eureka/skills/**` mtime **非 F40 写入**；**具体写者当前不可判定**，不假装坐实；如需追查另立取证。
- **验收**：残余登记；**无**「具体写者 = X」断言。
- **证据**：R2 已判「非 F40 外部写入」（`gn004/R2_review.md`；`checklist §六`）。

### H-8 · 文档引用统一更新（D；主线程 closeout）

- **口径**：主线程 closeout 统一更新：最新 self-test `173336Z_31060` = **8.635s**；根 AGENTS `9.567s → 8.635s`；R2-N2 变更档终态；**只改文档引用，不改判据，不是 current-note**。
- **本批动作**：**登记待主线程执行**（本叶不改根 AGENTS / current-note）。
- **验收**：grep 无 stale `9.567s`（作为唯一当前值）；引用一致；判据未改；current-note 未被本项改写。

---

## 三、W7-5 残余排期（H 裁决后）

> `S5_REPLAN_v2 §二 W7-5` = **F40 残余：脚本迁移 / CI / 非 Windows / O4 / O6**。本批只登记口径与排期，**不执行**。

| 残余 | 口径 | 排期 | 状态 |
|---|---|---|---|
| 现有脚本迁移 | **H-5：不设全局批次；各 owner 就地适配** | W7-5（按支线使用） | 未开始 |
| CI 强制拦截（禁止绕过适配器） | 未裁决；本批不做 | W7-5 / 后续 | 未开始 |
| 非 Windows（N1–N3） | **H-6：N0 立即；N1–N3 后置** | 后续按需 | 后置 |
| O4（后代清理） | **H-3=A：只保一级事故底线；不自动清扫** | W7-5 按需 | 残余（R2 接受） |
| O6（avail 未知） | **H-4=C：默认 BLOCKED；`--allow-unknown-avail` → degraded=true** | 随 N3 | 残余（R2 接受） |
| O8（`.eureka/skills/**` mtime） | **H-7：非 F40；写者不可判定** | 另立取证（如需） | 残余 |

---

## 四、本批改动文件（f40 侧）

| 文件 | 动作 | 内容 |
|---|---|---|
| `f40-test-entry-adapter/spec.md` | append §十四 | H-1..H-8 定形口径 + G1–G7 状态 |
| `f40-test-entry-adapter/topology.md` | append §九 | H 裁决后的状态/排期/残余结构 |
| `f40-test-entry-adapter/tasks.md` | append §七 | H 裁决登记 + W7-5 排期 |
| `f40-test-entry-adapter/checklist.md` | append §十 | H-1..H-8 → 证据/状态映射 |
| `f40-test-entry-adapter/ledger/w3h_f40_brief.md` | 新建 | 本文件 |
| `f37-homura-s-gun/**` | append | F37-2..8（见 `f37/ledger/w3h_f37f40_brief.md`） |
| `f38-cui-panguan-system/01_理论推导.md` | append §2.2 勘误块 | D-10 记录缺失/双层标签 |

---

## 五、未落 / 待人类 / 待主线程

1. **G7 人类签收记录**：待人类/主线程落盘；本叶不代签。
2. **H-8 文档引用统一更新**：待主线程 closeout（根 AGENTS `9.567→8.635`；R2-N2 终态）；本叶不改。
3. **H-2 根 AGENTS 正式强制**：文本已上提；本叶不改根 AGENTS。
4. **迁移 / CI / 非 Windows / O4 / O6**：W7-5 或后续；本批未执行。
5. **F40 全局闭合**：未发生（G7 未落记录）。

---

## 六、纪律与 wall

- **未跑 live / 未起 dev / 未跑 F40 self-test 或 trial / 未接核桥 Cherry**；本轮为纯静态文档/口径。
- **未写** `current-note.md` / 根 `AGENTS.md` / `public/**` / 用户 `DECISION_SHEET.md` / 产品码 / rules / `.eureka/**` / `.anchors/**`。
- **未删除 / 移动 / 覆盖** 任何受保护资源。
- **wall**：文档批，无长循环、无子进程等待；所有读写一次性完成；**无 >5min 操作、无 STALL/TIMEOUT 语义**。单次文件读写秒级；整批 < 5min。
- **s0401 写前闸门判定**：目标 = 工程交接锚点（`.trae/specs/` 四锚 + ledger）；路径未命中 `public/` / `.trae/rules/` / 根 `AGENTS.md` / 入口文件 / current-note；命名与格式合规 → **ALLOWED**。

---

## 七、不宣称

本文件**不宣称** F40 全局闭合、**不宣称** G7 或任何人类签收已完成、**不宣称** H-2 已由本叶代为落根 AGENTS、**不宣称** 迁移/CI/非 Windows/O4/O6 已完成。接受 ≠ 闭合；签收意图 ≠ 已落签收记录；残余登记 ≠ 残余关闭。
