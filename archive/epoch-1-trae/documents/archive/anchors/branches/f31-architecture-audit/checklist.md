# f31 架构审计与清理 · 证据面（checklist.md）——Eureka Agent

> **锚位**：f31 四锚「证据面」。**定位**：承载**判据 → 独立证据映射 / 逐工作包证据 + 复算命令 / 三值检查点 / 双通道测试计划 / 重开条件**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版——C-f31-1~8 证据映射 + 13 工作包闭合信号 + 复算命令 + 检查点 + 重开条件。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行后就地修正——F5（§二/§三 注"复算命令示例须执行期固化"）／F6（A-06 判据注"须全枚举根级文件"）／F3（§六 增"写面清单缺位"重开条件）。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：点级矩阵 §三 / 冲突图 §四 / 独立集 §五 / 调度 §六 / brief §八 / 回退 §十）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。
> **修订记录 v4（2026-10-17，B1 执行登记）**：§四 CP-f31-0 → 已闭合、CP-f31-1 → 八叶信号齐备（GN-004 T2 待主线程）。仅改本支线目录。
> **修订记录 v5（2026-10-18，C-01 执行登记）**：§四 CP-f31-2 → C-01 完成（呈裁材料在案）、G-f31-2 人类裁定待续。仅改本支线目录。
> **修订记录 v6（2026-10-18，B2 主体完成登记）**：§四 CP-f31-2 → C-01/C-02 完成、G-f31-2 已裁 7/9（Q3/Q9 补解释在案、待重呈）。仅改本支线目录。
> **修订记录 v7（2026-10-18，C02-054 说明登记）**：§四 CP-f31-2 → 重呈材料扩为 Q3/Q9/C02-054 三件（在案、待重呈）。仅改本支线目录。
> **修订记录 v8（2026-10-18，二轮裁定后 B2 收口登记）**：§四 CP-f31-2 → 已闭合（意图项全数裁定或已呈〔T6 已呈〕）；T6 裁选 / D2·D3 执行 / P1 深审不属本检查点判据。仅改本支线目录。
> **修订记录 v11（2026-10-21，T3 五审修正批）**：C-03 计数统一 **green 16/16 + 真实反证 9 + 检测器对照 1**（R10 后）；C-03 台账内联化；a04 重钉 23/47（并发新增 f36/f27 允许项，删项仍红）；c01 重跑 41/38/3/0（修正 CLAUD-05 方向）；补齐 A-04 注记与 C-f31-6 H3 条件。**未宣称闭合**。
> **修订记录 v10（2026-10-20，GN-004 T3 阻断修正批）**：H1 基准漂移（S15 新基线 BBAC6036… + 结构面复评，loc_audit_base §3.4）；H2 反证改真实判据（R2/R6 临时副本调用真实函数 + R7 基准哈希）；H3 通道 B 按 WP 重划 + §六 结构层/实质来源分列 + S14 直接读源表；M1 闸门记录（ledger/gate_records.md）；M2 cleanup FAIL/typecheck 落盘/登记更正；M3 C-f31-4 第三态；M4 闭合边界挂账；M5 T2/重复 v9/旧命令/§七回指。**未宣称闭合**。
> **修订记录 v9（2026-10-20，W1 收口批）**：新增 §九 —— C-f31-4 **已归零**（`ledger/cf314_receipt_ledger.md`，17 行、仍待裁 0）+ P1-C1 **已完成**（`ledger/product_P1_summary.md`，216/64/7/142/3）；C-03 通道 A 扩为 15 项 + 真实反证 6 + 检测器对照 1（后扩为 **16/9+1**，见 v11）；D3-A S2 部分通过 + 会话级自愈修复（单测 6/6 + 相邻 48/48 + typecheck）。**支线整体仍未闭合**（GN-004 T3 / 执行期清理 / F4 共享面部署）。仅改本支线目录。
> **修订记录 v6b（2026-10-18，GN-004 T2 执行登记；编号重复更正）**：**GN-004 T2（CP-f31-1 + CP-f31-2 前段）已执行 = 警示放行（无阻断、无 `[SOFT_BLOCK]`；观察项 2：OBS-1 spec §十一 状态同步 / OBS-2 vb-common 案卷样式——均并入下一锚点维护批）**，task_id = `ses_eb19fe2b5ffeh9aspy72p0CH5v`；§四 **CP-f31-1 → 已闭合**（八叶信号实质满足）；CP-f31-2 前段（C-01）实质达标、**G-f31-2 人类裁定待续**。仅改本支线目录。

---

## 一、判据 ↔ 工作包双向覆盖（无漏无余）

### 1.1 判据 → 工作包（无漏）

| 判据 | 承载工作包 | 说明 |
|---|---|---|
| **C-f31-1**（落位审计闭合） | A-00, A-01..A-06 | A-00 产出基准/口径；A-01..A-06 逐域对账 |
| **C-f31-2**（无用功能清点闭合） | B-00, B-01, B-02 | B-00 口径；B-01/B-02 分区扫描 |
| **C-f31-3**（清理清单闭合） | C-02 | 清单 + 分级 + 闸门登记 |
| **C-f31-4**（意图不符已裁定/已呈） | C-01 | 偏差汇总 + 裁定 |
| **C-f31-5**（跨支线协调边界闭合） | C-02 | 协调边界清单 |
| **C-f31-6**（受保护资产未擅改 + 闸门） | 全体（A/B 只读；执行期 G-f31-1~4） | 核验留痕 + 闸门记录 |
| **C-f31-7**（双通道） | C-03 | 通道 A + **通道 B 三分类**（静态不适用 / D3-A live = 已执行 / P1 探针待执行） |
| **C-f31-8**（无未归因 + GN-004） | 全体 | 审计总表 + 审查记录 |

### 1.2 工作包 → 判据（无余）

| 工作包 | 承载判据 |
|---|---|
| A-00 基准/范围 | C-f31-1 |
| A-01 核侧落位 | C-f31-1 |
| A-02 表现层落位 | C-f31-1 |
| A-03 modules 落位 | C-f31-1 |
| A-04 public 落位 | C-f31-1 |
| A-05 `.trae`+`.opencode` 落位 | C-f31-1 |
| A-06 根级游离落位 | C-f31-1 |
| B-00 debt intake | C-f31-2 |
| B-01 冗余/重复扫描 | C-f31-2 |
| B-02 失效/入口扫描 | C-f31-2 |
| C-01 偏差+意图裁定 | C-f31-4（并喂给 C-f31-1/2 汇总） |
| C-02 清理清单+闸门+协调 | C-f31-3, C-f31-5 |
| C-03 双通道+收口 | C-f31-7 |

> **核对结论**：8 判据 ↔ 13 工作包双向覆盖。**无漏**（每判据≥1 承载）；**无余**（每 WP≥1 承载）。C-f31-6/C-f31-8 为**全体性判据**（不独占 WP，横切 A/B/C 及执行期门）。

---

## 二、逐工作包证据 + 复算命令

> 证据落点 = `.trae/specs/f31-architecture-audit/ledger/`（分册）+ `test_reports/f31/`（脚本输出/快照）；每包须含**器械自检证据** + 正向断言结果。**清理执行另加改前快照**。

### 2.1 Route A

| WP | 独立证据 | 复算命令（**示例**——执行期须**固化**为正式命令，见 §三注） |
|---|---|---|
| A-00 | `loc_audit_base.md`（基准快照 + 六域清单 + 判定口径三级） | `Select-String .trae/specs/f31-*/ledger/loc_audit_base.md -Pattern "域\|口径"`；基准快照哈希比对 `.trae/specs/工程目录拓扑.md` |
| A-01 | `loc_A01_kernel.md`（核侧对账条目 + 偏差登记） | `Get-ChildItem opencode -Recurse -File | Measure-Object`（对象计数）；对账条目数 = 该域基准对象数 |
| A-02 | `loc_A02_presentation.md`（cherry 对账 + `cherry-studio/` 落位判定） | `Test-Path cherry-studio`；`Test-Path cherry-studio-v1.9`；对账条目数对基准 |
| A-03 | `loc_A03_modules.md`（模块树/命名/所有权/AGENTS 生成时机/空模块） | `Get-ChildItem modules -Directory | Measure-Object`（应 = 12）；命名正则 `^模块\d+_.+$` |
| A-04 | `loc_A04_public.md`（三层契约对账 + 只读核验） | `Get-ChildItem public -Recurse -File`；`git`/快照核验 public/ 审计期零改写 |
| A-05 | `loc_A05_spec_rule.md`（rules 双本/skills/specs/documents 对账） | `(Get-ChildItem .trae/rules -File).Count` 与 `.opencode/rules`（应各 9）；`.opencode/skills` 目录计数 |
| A-06 | `loc_A06_root.md`（根级游离对象对账 + `evidence/` vs `test_reports/` + 隐藏域；**须全枚举根级文件**，不得据 topology §十二候选清单穷尽） | `Get-ChildItem . -File -Force`（根级游离，**全枚举**）；`Test-Path evidence`/`.anchors`/`.eureka`/`.dbg`/`skill_tune_env` |

### 2.2 Route B

| WP | 独立证据 | 复算命令 |
|---|---|---|
| B-00 | `debt_intake.md`（范围/优先级/证据口径） | 字段完整性断言；`Select-String debt_intake.md -Pattern "范围\|优先级\|证据"` |
| B-01 | `debt_B01_redundant.md` + `test_reports/f31/b01/`（引用扫描输出） | 运行 `test_reports/f31/b01/` 脚本；每项须有证据路径列 |
| B-02 | `debt_B02_stale.md` + `test_reports/f31/b02/`（零引用 grep 结果） | `rg -n "<candidate>"`（零引用证据）；条目字段完整性断言 |

### 2.3 Route C

| WP | 独立证据 | 复算命令 |
|---|---|---|
| C-01 | `reconcile_C01.md`（偏差汇总 + 裁定/待裁） | 偏差计数 = A 路偏差合计；`Select-String reconcile_C01.md -Pattern "未归因"`（期望 0） |
| C-02 | `cleanup_list.md`（清单 + 分级 + 闸门登记 + 协调边界） | 每项含闸门列断言；协调边界逐条可核对 |
| C-03 | `test_reports/f31/`（通道 A 报告 + **通道 B 三分类**） | 通道 A 全绿 + 红先证 + **静态=不适用 / D3-A live=已执行 / P1 3 探针=待执行（当前不可判定）** |

---

## 三、复算命令速查（PowerShell · 示例）

> **注（v2/F5）**：§二 与本节复算命令均为**示例**——**执行期须固化为正式复算命令**（绑定实际路径、断言阈值与期望值），固化后落 `test_reports/f31/`。**固化前不得作为闭合证据**。

```powershell
# 1) 落位域清单齐（应 6）
Select-String .trae/specs/f31-architecture-audit/ledger/loc_*.md -Pattern "^## 域" | Measure-Object

# 2) 禁词：新产出 0；历史存量 1 条等值登记（d3_settings_api_mdlt.md:37）
Select-String -Path ".trae/specs/f31-architecture-audit/ledger/*.md" -Pattern "未归因|待定"

# 3) modules 模块数（应 12）
(Get-ChildItem modules -Directory).Count

# 4) rules 双本各 9
(Get-ChildItem .trae/rules -File).Count; (Get-ChildItem .opencode/rules -File).Count

# 5) 清理清单每项含闸门类别（期望命中行数 = 清单项数）
Select-String -Path ".trae/specs/f31-architecture-audit/ledger/cleanup_list.md" -Pattern "G-f31-"

# 6) 根级游离对象盘点（核对 A-06）
Get-ChildItem . -File -Force | Select-Object Name, Length, LastWriteTime
```

---

## 四、检查点（三值）

| 检查点 | 判据 | 状态（三值） |
|---|---|---|
| **CP-f31-0** 前置齐 | A-00, B-00 闭合信号满足 | **已闭合（2026-10-17）**——A-00/B-00 完成（tasks §一）；正式复算并入 B1 叶级红先证与 C-03 批量复算 |
| **CP-f31-1** B1 收口 | A-01..A-06 + B-01,B-02 闭合信号满足；GN-004 T2 | **已闭合（2026-10-18）**——八叶信号实质满足（收口级复算见 `test_reports/f31/vb-common/`）；GN-004 T2 = **警示放行**（task_id = `ses_eb19fe2b5ffeh9aspy72p0CH5v`；观察项 OBS-1/OBS-2 并入下一锚点维护批） |
| **CP-f31-2** B2 收口（含 G-f31-2 意图裁定门） | C-01, C-02 闭合信号满足；意图不符项已裁定/已呈 | **已闭合（2026-10-18；2026-10-20 收口批追加）**——C-01/C-02 信号满足；**C-f31-4 已归零（17 行、仍待裁 0，§九）**；T6 已裁 A 并执行（T6-A）；GN-004 T2 已执行 |
| **CP-f31-final** 交付前 | C-f31-1~8 全满足 + 通道 A 全绿 + **通道 B 三分类** + GN-004 T3 | **已闭合（审计范围；2026-10-21 人类终裁）**——C-f31-1~8 全满足；GN-004 T3 = 警示放行；M4 挂账边界人类确认；C-f31-6 H3 已解除（D3 最小修复追认）；P1 3 探针已执行；残余（不并入审计闭合）= 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 已验证部署（no restart）；执行期清理 / D3 agent 行 / 64 项为收口后残余 |

> 三值 = 已闭合 / 未闭合 / 当前不可判定。标"已完成"但缺验证结论 → 假闭合嫌疑（GN-004 复核）。
> **执行期清理**不计入本支线规划检查点（执行期独立断面，见 tasks §五）。

---

## 五、双通道测试计划与机测纪律

> 详表见 [tasks.md §三](file:///d:/eureka_agent/.trae/specs/f31-architecture-audit/tasks.md)。

- **通道 A（过饱和机械化）**：落位对账（域 × 基准）+ 零引用引用扫描 + 结构化字段断言；每案红先证。
- **通道 B（MDLT，按 WP 三分类）**：① 静态 A/B/C-01/C-02 = **不适用 + 理由**（无提示词行为链）；② **D3-A live = 已执行**（`d3a/live/d3a_live_result.md`、`d3a/fix/live_selfheal_inject.json`；会话级 PASS，agent 行残余）；③ **P1 3 探针 = 已执行 3/3 → 可切（原待执行终结）**（`product_P1_summary.md` 探针 3）。**边界**：清理后行为回归归各功能支线。
- **红线**：器械自检（观测动作发生性：文件确被读/脚本确输出/计数非零）+ 红先证（两跑制）；不得以"看过了"代替机判。

---

## 六、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 落位基准 `.trae/specs/工程目录拓扑.md` 变更 | 重评 A 路全部分册与 C-01 |
| f23 落位/退役判定变化 | 重评 f23→f31 接口与相关审计项 |
| 现有支线增减（f24–f30 写面变化） | 重算跨支线协调边界（C-02/E9） |
| 人类意图裁定变化（G-f31-2 结论） | 重评 C-02 清理清单与优先级 |
| 清理执行暴露新对象 | 以追加批入场（不污染既有闭合） |
| **各支线在产写面清单缺位**（v2/F3） | **执行期 C-02 前先落写面清单**，否则清理项将大片落到"不触"（对齐 topology §十三） |
| s0602 不可用 | 降级人工 checklist，登记理由并重评 B 路 |

---

## 七、T1 对照物清单（GN-004 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面，工作包级）
- [x] tasks.md（执行面，逐次委派台账）
- [x] checklist.md（证据面，本文件）
- [x] note.md（三段交接）
- [x] 工作包级点级矩阵（topology §三，六列）
- [x] 工作包级冲突图（topology §四）
- [x] 工作包级最大独立集（topology §五，|α|=8）
- [x] 调度设计（topology §六）
- [x] 逐工作包委派 brief（topology §八）
- [x] 逐次委派台账（tasks §一/§四）
- [x] 双通道测试计划（tasks §三 / 本文件 §五）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案。**

---

## 八、锚点闭合校验清单（交付前）

- [ ] 四锚 + note 闭合信号全部满足
- [ ] note 终态处理已标注
- [ ] `.trae/documents/` 变更记录已填最终结果（如有变更）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 支线锚点更新含 `topology.md`（S5 起 I7）
- [ ] 无未归因分歧（C-f31-8）
- [ ] 受保护资产未擅改（C-f31-6）

---

## 九、C-f31-4 归零 + P1-C1 汇总证据（2026-10-20 收口批）

| 判据 | 独立证据 | 复算命令 | 状态 |
|---|---|---|---|
| **C-f31-4** 意图不符已裁定/已呈 | `ledger/cf314_receipt_ledger.md`（17 行：Q1~Q9 / T6 / C02-054 / D1-D3 / B-00 / T8 / 无法判定 3；状态 ∈ {已裁,已裁+已执行,已执行,已登记}） | `python -X utf8 test_reports/f31/static_lead/c03/assert_c03.py green` → `[S13]` | **已归零（仍待裁 0）** |
| **P1-C1** 汇总 + 去重 | `ledger/product_P1_summary.md` + `test_reports/f31/p1/summary/{counts.json,assert_p1c.py,green.txt,red.txt}` | `python -X utf8 test_reports/f31/p1/summary/assert_p1c.py`；C-03 `[S14]` | **已完成（10/10；RED 5/5）** |
| **C-03** 双通道 | `test_reports/f31/static_lead/c03/c03_static_closure.md` | `assert_c03.py green`（16/16）+ `red`（真实判据 9 + 检测器 1） | **已闭合（审计范围；S14=216/67/7/142/0）** |
| **D3-A S2** | `d3a/live/d3a_live_result.md` + `d3a/fix/{unit_selfheal.txt,regression_adjacent.txt,live_selfheal.json,live_selfheal_inject.json}` | 见 `20261020_模块31_D3A自动绑定修复.md` | **部分通过**（V8 两次 PASS；会话级自愈 live PASS；agent 行/UI 门未解） |
| **F4 边界** | `test_reports/f31/f4/deploy_package.md` + `reload_verify.json` | `POST /config/reload` 实测 | **已验证部署（200 / 43040B / 59ms；no restart；exe 2026-10-21 01:53）** |

> **检查点影响**：CP-f31-2 追加「C-f31-4 已归零」；**CP-f31-final 已闭合（审计范围；2026-10-21 人类终裁）**；残余 = 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 已验证。

**A-04 并发新增注记（2026-10-21）**：public/schema 实计 23（基线 21 + **2 项他支线新增**：f36 kernel/kernel_sidecar.schema.json、f27 subagent/subagent_cluster_actions.schema.json）；非 f31 写面。归因 = `test_reports/f31/vb-a/a04/new_schema_attribution.md`；断言已重钉（47 文件 / schema 23，允许项缺失仍红）。

**M4 闭合边界（需人类最终确认）**：f31 审计闭合 = **C-f31-1~8**。**不并入**：D3-A agent 行/UI 门、F4 共享面部署、P1 64 项执行、P1 3 项探针（见 spec §8.1；挂账为收口后残余/转交）。

---

## 十、W3-G · P1 67 调查证据（2026-11-08，S5_REPLAN_v2 W3-G）

> 人类指令：先调查 67 项是什么、真问题还是历史残留、就地修复或独立呈裁。本批**只调查/分类/记档**，不执行清理、不跑 live。

| 判据 | 独立证据 | 复算命令（经 F40 唯一入口） | 状态 |
|---|---|---|---|
| 67 行 / ID 唯一 | `test_reports/f31/w3g/verify_triage.py` `[CHECK 1]` | adapter `--script-arg=--green` | **PASS** |
| 四类计数 1/56/2/8 | `test_reports/f31/w3g/counts.json` | 同上 `[CHECK 2]` | **PASS** |
| 67/67 对象在盘 | `test_reports/f31/w3g/existence.json`（`missing=[]`） | 同上 `[CHECK 3]` | **PASS** |
| 死代码挂载 0（B-086/089/098） | `counts.json.dead_code_mounts` = 0/0/0 | 同上 `[CHECK 4]` | **PASS** |
| 构建输入误标纠正（A-065/A-094/A-068） | `counts.json.build_input_evidence` | 同上 `[CHECK 5]` | **PASS** |
| 判据非恒真（红先证 4/4） | `test_reports/f31/w3g/runs/red/**` | adapter `--script-arg=--red` | **PASS（4/4）** |
| 分类矩阵 + 处置 | `ledger/w3g_p1_67_triage.md`（67 行） | 人工/机读对照 | **已完成（叶级）** |
| 需设计裁决独立成卷 | `ledger/second_decision_f31.md`（SD-1） | — | **待人类裁决（8 项）** |

- **四类**：真问题 1（B-091）/ 历史残留 56 / 重复过期 2（A-020、B-082）/ 需设计裁决 8（code/openclaw）。
- **已修（对象实体）= 0**（不伪造）；**已更正（判定/文档）= 3**（A-065、A-094、B-098 陈旧）；**待修（执行批+授权）= 6**；**未决 = 0**。
- **C12 影响**：P1 67 项不再「性质不明」；C12「CP6 前关闭或人类显式接受」的输入已齐：**8 项须人类裁决（SD-1）**，6 项执行批，其余为无动作/域外（可显式接受）。
- **不宣称**：本批不宣称任何项已修复/闭合；接受 ≠ 闭合。

---

## 十一、F31-A · SD-1=A 移除 code/openclaw 证据（2026-11-08）

> 人类二次裁决 SD-1 = A；F31-A 执行叶执行。证据落点 = `test_reports/f31/f31a_removal/**` + 快照 `test_reports/f31/snapshots/20261108_code_openclaw/**`；执行件 = `ledger/f31_a_removal_brief.md`。

| 判据 | 独立证据 | 复算命令 | 状态 |
|---|---|---|---|
| 改前快照（17 文件 + SHA256） | `snapshots/20261108_code_openclaw/SHA256_MANIFEST.json` + 副本 | `Get-ChildItem -Recurse` / 哈希复核 | **已完成** |
| `/code`、`/openclaw` 路由 0 | `f31a_removal/verify_grep.txt`（Router 4 项 = 0） | `Select-String Router.tsx -Pattern 'path=\"/code\"\|\"/openclaw\"\|pages/code\|pages/openclaw'` | **PASS（0）** |
| 侧栏/启动台入口 0 | `verify_grep.txt`（Sidebar/Launchpad 各 4 项 = 0） | 同上 | **PASS（0）** |
| 两页面目录不存在 | `verify_grep.txt`（`pages/code`=False / `pages/openclaw`=False） | `Test-Path pages/code ; Test-Path pages/openclaw` | **PASS** |
| 测试引用 0 | `verify_residual.txt`（test_hits = 0） | 全 `*.test.*` 扫 `pages/code\|pages/openclaw\|CodeToolsPage\|OpenClawPage` | **PASS（0）** |
| 类型检查 | `summary.json`（typecheck_web） | `python run_pnpm.py typecheck:web` | **EXIT_CODE 0** |
| B-091（claude-code 选项）消解 | `store/codeTools.ts` grep `claude` = 0；页面目录删除 | `Select-String store/codeTools.ts -Pattern claude` | **PASS（0）** |
| 相关契约测试同步 | `lazyWithReload.test.ts` Router 契约 12→10 | 读取断言 | **已完成（typecheck 覆盖）** |
| 禁触面未动 | `CodeToolsService.ts run()` / claudecode 服务 / `opencode/**` / `public/**` / 核桥 / `current-note` / `DECISION_SHEET` | 未产生写操作 | **PASS** |

- **通道 A（静态）**：grep 入口 0 + typecheck 0 = 通过。
- **通道 B（live）**：**不适用**（UI 面删除，无提示词行为链；未起 dev/实例）。
- **残余**：brief §六 R1–R8（主进程服务 / store.openclaw / useCodeTools / 死映射死类型 / NavigateTool / SVGIcon 图标 / Claude 模型 API 无关项），**未处置**。
- **不宣称**：f31 / CP6 / P1 67 整体闭合；未跑 electron-vite 全量 build 与 live；接受 ≠ 闭合。

---

## 十二、F31-REM · 剩余项复算证据（2026-11-08）

> 复算目标：67 − 已消解 8 = **59**；剩余四类 = 真问题 1 / 历史残留 56 / 重复过期 2 / 需架构裁决 0（原 67 内）。执行件 = `ledger/f31_rem_brief.md`；SD-2 = `ledger/second_decision_f31_rem.md`。

| 判据 | 独立证据 | 复算命令（经 F40 唯一入口） | 状态 |
|---|---|---|---|
| 已消解 8（入口 0 / 目录不存在） | `test_reports/f31/f31rem/state_checks.txt §一` + `f31a_removal/verify_grep.txt` | `verify_rem.py --green` `[CHECK 1]` | **PASS** |
| 剩余 == 59（1/56/2） | `test_reports/f31/f31rem/counts.json` | 同上 `[CHECK 2]` | **PASS** |
| 核侧 54 对象在盘 | 同上 | 同上 `[CHECK 3]` | **PASS** |
| 渲染侧 5 对象在盘（B-091 残余） | 同上 | 同上 `[CHECK 4]` | **PASS** |
| R1–R4 孤儿面在盘（服务/store/hook/IPC） | 同上 | 同上 `[CHECK 5]` | **PASS** |
| B-086/089/098 死代码挂载 0 | 同上 | 同上 `[CHECK 6]` | **PASS** |
| 判据非恒真（红先证 4/4） | `test_reports/f31/f31rem/runs/red/**` | `verify_rem.py --red` | **PASS（4/4）** |
| 处置矩阵 + 二次裁决 | `ledger/f31_rem_brief.md`；`ledger/second_decision_f31_rem.md` | 人工/机读对照 | **已完成（叶级）** |

- **F40 跑次**：GREEN `run_id=20261108T012634Z_23344`（PASS，1.071s）；RED `run_id=20261108T012637Z_39120`（PASS，0.542s）。
- **已修对象实体 = 0**（不伪造）；**已消解 8** 仅指 SD-1=A 移除入口/页面。
- **条件升 R = 已触发**：SD-2（B-091 残余 + R1–R8 孤儿面 + preload 暴露面）。
- **CP6 材料缺口**：G1 剩余 59 关闭/显式接受；G2 核侧 53 无动作接受；G3 执行批 5 授权；G4 B-091 裁；G5 R1–R8 裁（G6 非 f31）。
- **不宣称**：f31 / CP6 / P1 67 整体闭合；接受 ≠ 闭合。
