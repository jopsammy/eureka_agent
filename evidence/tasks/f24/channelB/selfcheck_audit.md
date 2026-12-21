# f24 · 通道 B · B-06 器械自检 + 红先证全案审计（selfcheck_audit.md）

> **锚位**：f24 支线 Route B · 叶工作包 **B-06**（审计；上游 = B-01..B-05 五组案卷 + M-05 映射表）｜交付物 = 本文件 `test_reports/f24/channelB/selfcheck_audit.md`
> **日期**：2026-10-20｜**实例**：dev-11（证据均来自既有案卷；本工作包**未启动** dev/核/桥/CDP）
> **写面**：本文件 + `test_reports/f24/channelB/m06/**`；**只读**其余全部文件。未修改 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、`modules/**`、`opencode/**`、`.trae/specs/f24-*/**`。
> **口径**：`AGENTS.md §4.13`（器械自检四类；红先证 RED=反事实断言期望 `AssertionError` / GREEN=正向断言；不得以 UI 点选代替行为活测）+ `spec.md` §六/§七 C-f24-3/C-f24-6 + `tasks.md` §三 3.2 + `checklist.md` C-f24-3/C-f24-6/CP-f24-3。
> **结论级别**：本文件是**审计结论**，不是闭合声明。B-06 自身闭合仍须 R-05 终检 + GN-004 T3 + 人类裁决。

---

## 〇、结论摘要（可复算）

| 项 | 结果 | 说明 |
|---|---|---|
| 已执行案件（B-01..B-05） | **13 案/轮** | G1/G2/G3（3）· V01 r1/r2（2）· D01 run1/run2（2）· F1/F2/F3（3）· E1/E2/E3（3） |
| 器械自检（观测动作发生性） | **通过 12 / 部分 1 / 缺失 0** | 部分 = B-05/E2 的 M3 腿（未达核）；**无缺失证据** |
| 红先证（RED+GREEN 两跑） | **有证据 13 / 缺失 0** | RED 反事实断言 **74** 条全部如期 `AssertionError`/raised；GREEN **78** 条全部通过 |
| 映射表条目 | **153**（语义 21 / 坑 61 / 动作 71） | 与 V-f24-3 冻结一致 |
| 行为类条目 | **136**（B 87 + A+B 49） | 语义 21 / 坑 44 / 动作 71 |
| 触发路径 | **65**（复用 63 / 新增 2） | B-01 9 / B-02 14 / B-03 11 / B-04 16 / B-05 15 |
| 设计面映射覆盖 | **136/136** | 136/136 均有≥1 条映射路径；**映射为本审计侧构造**（B-00 未给 id 级映射，见 §4.2） |
| 执行证据覆盖 | **28/136（20.6%）** | **有完整路径证据（≥1 路径 executed）15** + 部分 13；**其中 6 项仍有未执行子路径：OB-18 / D-T9C-1 / OB-29 / OB-34 / OB-35 / T17-1** |
| 未获执行证据 | **108** | 未执行 102 + 受限不可判定 5 + 新增路径未产出 1 |
| 「UI 点选代替行为活测」违规 | **0** | 11 案提示词注入 / 1 案 reload 重放 / 1 案只读对账（非行为测试） |
| 审计判据自身红先证 | **5/5 反向控制全部转红 + 基线清白** | 见 §6；证据 `m06/redproof_selftest.json` |

**一句话判读**：**已执行的 13 案在「器械自检 + 红先证」两道上全部成立（E2 为唯一部分项，且已按纪律判不可判定）**；但 **65 条设计路径中仅 7 条有执行证据（3 完全 + 1 等效 + 3 部分）**，因此 **C-f24-3 的「覆盖全部行为类条目」目前只能证明设计面 136/136，执行面仅 28/136，不能声称已闭合**。

---

## 一、方法与复算入口

本审计只做**静态审计 + 可复算计数**，不重跑重型 MDLT、不启动任何实例。

| 动作 | 命令 | 产物 |
|---|---|---|
| 解析映射表 + B-00 路径 + 五组 evidence | `python -X utf8 test_reports/f24/channelB/m06/audit_parse.py test_reports/f24/channelB/m06/parsed.json` | `parsed.json` |
| 审计计数 | `python -X utf8 test_reports/f24/channelB/m06/audit_engine.py test_reports/f24/channelB/m06/audit_result.json` | `audit_result.json` |
| 生成表格片段 | `python -X utf8 test_reports/f24/channelB/m06/report_gen.py`；`python -X utf8 test_reports/f24/channelB/m06/path_table.py` | `coverage_matrix.md` / `selfcheck_table.md` / `redproof_table.md` / `uncovered_groups.md` / `path_status_table.md` |
| 审计判据自身红先证 | `python -X utf8 test_reports/f24/channelB/m06/audit_selftest.py` | `redproof_selftest.json` |

> 所有脚本只读输入、只写 `m06/**`；无 `spawn`、无 CDP、无网络监听；单次运行秒级（≪5min）。

---

## 二、器械自检全案（逐案）

**判据**（`AGENTS.md §4.13`）：reload 类 = `timeOrigin` 已变 + `nav_type=reload`；DOM 类 = 目标锚点 `querySelector` 命中数 >0；注入类 = 注入 marker 在核侧可检索；进程类 = PID/端口 owner 与预期一致（双栈全 owner 去重）。每案至少提交一类。

| 案 | 组 | 自检类 | 结论 | 证据 |
|---|---|---|---|---|
| B-01/G1 | B-01 | 注入类+DOM类+一致性 | pass | golden/cases/g1.json selfcheck.inject.hit=1 / dom.hit=2 |
| B-01/G2 | B-01 | 注入类+DOM类+一致性 | pass | golden/cases/g2.json selfcheck.inject.hit=1 / dom.hit=2（UI 环待核另计） |
| B-01/G3 | B-01 | 注入类+DOM类+一致性 | pass | golden/cases/g3.json selfcheck.inject.hit=1 / dom.hit=2 |
| B-02/r1 | B-02 | 注入类+DOM类+deny对齐 | pass | governance/case_results.json rounds[0].selfcheck |
| B-02/r2 | B-02 | 注入类+DOM类+deny对齐 | pass | governance/case_results.json rounds[1].selfcheck |
| B-03/run1 | B-03 | 注入类+DOM类+运行时父源 | pass | delegation/evidence/run1.json selfcheck_* |
| B-03/run2 | B-03 | 注入类+DOM类+运行时父源 | pass | delegation/evidence/run2.json selfcheck_* |
| B-04/F1 | B-04 | 注入类+DOM类+进程类+重连类 | pass | fault/evidence/F1.json selfcheck |
| B-04/F2 | B-04 | reload类+DOM类+进程类 | pass | fault/evidence/F2.json selfcheck（timeOrigin 变 + nav_type=reload） |
| B-04/F3 | B-04 | 进程类+环可读类 | pass | fault/evidence/F3.json selfcheck（进程 owner 前后一致） |
| B-05/E1 | B-05 | 注入类+DOM类 | pass | edge/case_results.json E1 selfcheck_inject.hit=1 / dom=2 |
| B-05/E2 | B-05 | 注入类(部分)+DOM类 | partial | E2 M2 hit=1；M3 hit=0（该腿观测未发生→当前不可判定） |
| B-05/E3 | B-05 | 注入类+DOM类 | pass | edge/case_results.json E3 selfcheck_inject.hit=2 / dom=2 |

**统计**：通过 **12** / 部分 **1** / 缺失 **0** / 不可判定 **0**（共 13 案/轮）。
**逐组**：

| 组 | 已执行案/轮 | 自检 pass | partial | missing | 另计不可判定（含未执行受限） |
|---|---:|---:|---:|---:|---|
| B-01 黄金路径 | 3 | 3 | 0 | 0 | 1（G2 UI 环待核） |
| B-02 治理链 | 2 | 2 | 0 | 0 | 0 |
| B-03 并发/委派 | 2 | 2 | 0 | 0 | 0 |
| B-04 故障/破坏 | 3 | 3 | 0 | 0 | 2（F-10/F-11 未执行） |
| B-05 边缘/组合 | 3 | 2 | 1 | 0 | 1（E2） |
| **合计** | **13** | **12** | **1** | **0** | **4** |

**关键注记**：
- **B-01/G2**：自检成立（注入 hit=1、DOM textarea=2、UI↔核一致性 ok），但 **UI 环（PinnedTodoPanel）0 命中**——该案判决为「核侧 PASS；UI 环待核」，**不计为自检缺失**，但 UI 环列不可判定（§7）。
- **B-04/F3**：自检为「进程类 + 环可读类」（owner 前后一致），符合四类至少一类；本案是只读三方对账，不是行为活测。
- **B-05/E2**：M2 注入 hit=1；M3 hit=0（60s 轮询 + DOM 0 + 草稿保留三重互证）——**M3 腿的观测动作未发生**，故自检记「部分」，案件判 `undecidable`（不硬判产品红）。
- **未执行路径不存在「自检缺失」**：54 条 unexecuted + 2 条 restricted + 2 条 new_missing 是**未执行/未产出**，不是「做了但没交自检」。二者在 §4 分开计数。

---

## 三、红先证全案（逐案）

**判据**：RED = 故意断言错的期望，**必须收到 `AssertionError`**；GREEN = 正向断言必须通过；两跑同时成立才算判据非恒真。**纸面预期不算红先证。**

| 案 | RED/GREEN 两跑 | 证据 | RED 条数 | GREEN 条数 |
|---|---|---|---:|---:|
| B-01/G1 | pass | golden/redproof.json R1-R3 (AssertionError) + C1-C3 | 3 | 3 |
| B-01/G2 | pass | golden/redproof.json R4-R5 (AssertionError) + C4 | 2 | 1 |
| B-01/G3 | pass | golden/redproof.json R6 (AssertionError) + C5-C6 | 1 | 2 |
| B-02/r1 | pass | governance/redproof.json r1 R1-R6 + G1-G6 | 6 | 6 |
| B-02/r2 | pass | governance/redproof.json r2 R1-R6 + G1-G6 | 6 | 6 |
| B-03/run1 | pass | delegation/evidence/redproof_run1.json 5 counterfactual + 7 green | 5 | 7 |
| B-03/run2 | pass | delegation/evidence/redproof_run2.json 5 counterfactual + 7 green | 5 | 7 |
| B-04/F1 | pass | fault/evidence/redproof.json F1 counterfactual_asserts (8 raised) | 8 | 8 |
| B-04/F2 | pass | fault/evidence/redproof.json F2 counterfactual_asserts (10 raised) | 10 | 10 |
| B-04/F3 | pass | fault/evidence/redproof.json F3 counterfactual_asserts (9 raised) | 9 | 9 |
| B-05/E1 | pass | edge/evidence/redproof_edge.json E1 (6 raised) + green 6 | 6 | 6 |
| B-05/E2 | pass | edge/evidence/redproof_edge.json E2 (8 raised; observed-fact set) + green 8 | 8 | 8 |
| B-05/E3 | pass | edge/evidence/redproof_edge.json E3 (5 raised) + green 5 | 5 | 5 |

**统计**：有证据 **13/13**；缺失 **0**。RED 反事实断言合计 **74** 条（全部 raised/AssertionError）；GREEN 正向断言合计 **78** 条（全部通过）。

**质量注记（不改变「有证据」结论，但供 B-07/R-05 复核）**：
1. **B-01**：RED 6/6、GREEN 6/6；`redproof.md` 如实记录首跑 GREEN 出现 2 项**器械假红**（单侧窗口混入后续回合），修正为有界回合窗后复跑通过——器械假红修正留痕完整。
2. **B-03 / B-04**：`redproof_*.json` 的 `judge_true`/`judges` 字段在 RED 模式下仍记录真实判据值（全 true），**这是展示口径歧义**；权威 RED 证据是 `counterfactual_asserts`（全部 `raised=true`）+ `mutated_conjunction_false=true`。不构成红先证缺失，但建议 B-07 统一字段语义。
3. **B-04**：RED 27 条 + GREEN 27 条；`mutated_conjunction_false` F1/F2/F3 均 true。
4. **B-05/E2**：RED 8 条覆盖的是「已坐实观测事实集」（M2 送达 / M3 未达 / 草稿保留 / 补发送达），**不是**对「风暴双送达」判绿；E2 verdict 仍为 `undecidable`，口径正确。
5. **B-05/E3**：曾因链探针恒假 + 括号形态判红，修订后以「唯一载荷全串」判据重跑 RED/GREEN；原始证据副本 `E3_run1_pre_recheck.json` 保留，修订透明（§七 of edge summary）。

---

## 四、映射表 → 通道 B 覆盖

### 4.1 口径

- 对照面 = `semantic_map.md` **已冻结**条目（153；行为类 136 = B 87 + A+B 49）。
- 路径面 = `channelB/runbook.md` **65 条**（63 复用 + 2 新增；B-01 9 / B-02 14 / B-03 11 / B-04 16 / B-05 15）。
- **覆盖判定分两层**：
  1. **设计面覆盖** = 该 id 至少映射到 1 条 runbook 路径；
  2. **执行面覆盖** = 映射路径中至少 1 条在本批 B-01..B-05 有真实执行证据（`executed`/`equivalent`/`partial`）。
- 路径执行态：`executed`（按 runbook 行执行）· `equivalent`（同语义新探针）· `partial`（仅覆盖部分语义）· `unexecuted` · `restricted`（共享核/桥禁杀，默认不可判定）· `new_missing`（B-00 新增路径尚未产出）。

### 4.2 映射构造声明（诚实边界）

**B-00 没有提供 id 级映射**（只有组级：`CS-01/02/03/19 → B-01` 等）。本审计按以下可复核规则构造 id→path 映射：

1. **动作类 `caseN`**：优先映射到 runbook 中脚本含 `caseN` 的路径（如 case15→B02-V01、case25→B03-D01、case56→B05-E01、case50→B04-F11）；runbook 未直接引用者按同组语义就近映射（如 case4→B01-G03、case8→B01-G07、case30→B03-D10）。
2. **语义类 `CS-xx`**：按 spec §6.3 组归属 + runbook 路径判据映射（如 CS-04→B02-V01、CS-12→B03-D01、CS-18→B04-F07/F08）。
3. **坑类 `D-*`/`OB-*`**：按缺陷证据中的脚本/机制与 runbook 路径语义映射（如 D-B6-A/B→B04-F07、OB-12→B04-F11、D-B5-1→B03-D02/D03/D07）。
4. 一条 id 可映射多条路径；**不为了凑 136/136 而强行映射**——本轮构造后无设计面空洞，但**执行面空洞如实保留**（见 4.5）。
5. 该映射是**审计产物**，不是既有冻结真相源；R-05 终检 / GN-004 T3 应复核映射规则，若否决须回到 M-05 追加批修订，不得静默改表。

### 4.3 计数与分组

| 指标 | 数值 |
|---|---:|
| 映射表总条目 | 153 |
| 行为类（B + A+B） | 136 |
| ├ B | 87 |
| └ A+B | 49 |
| 设计面已映射 | **136** |
| 设计面未映射 | **0** |
| 执行面有证据（完整+部分） | **28**（**有完整路径证据（≥1 路径 executed）15** / 部分 13；6 项仍有未执行子路径：OB-18/D-T9C-1/OB-29/OB-34/OB-35/T17-1） |
| 执行面未覆盖 | **108** |

**65 条路径执行态汇总**：

| 执行态 | 条数 |
|---|---:|
| executed（按 runbook 行执行） | 3 |
| equivalent（同语义新探针） | 1 |
| partial（仅部分语义） | 3 |
| unexecuted | 54 |
| restricted（共享面默认不可判定） | 2 |
| new_missing（新增路径未产出） | 2 |
| **合计** | **65** |

**有执行证据的 7 条路径**：`B-01 G01`（等效，G2）、`B-01 G02/G03/G05`（部分，G1/G3）、`B-02 V01`（2 轮 PASS）、`B-03 D01`（2 轮 green）、`B-04 F14`（F3 green）。
**完全按 runbook 行执行 = 3 条**（B02-V01 / B03-D01 / B04-F14）；**其余 58 条无执行证据**。

### 4.4 65 条路径执行态明细

| # | 路径 ID | 组 | 执行态 | 证据/缺口 |
|---:|---|---|---|---|
| 1 | `B01-G01` | B01 | equivalent | golden G2（CS-03 todo，同语义新探针） |
| 2 | `B01-G02` | B01 | partial | golden G1（单轮；多轮未跑） |
| 3 | `B01-G03` | B01 | partial | golden G3（read+bash；四工具未跑） |
| 4 | `B01-G04` | B01 | unexecuted | —（本批未执行） |
| 5 | `B01-G05` | B01 | partial | golden G3（会话/消息 K2C；agents.db+DOM 未跑） |
| 6 | `B01-G06` | B01 | unexecuted | —（本批未执行） |
| 7 | `B01-G07` | B01 | unexecuted | —（本批未执行） |
| 8 | `B01-G08` | B01 | unexecuted | —（本批未执行） |
| 9 | `B01-G09` | B01 | unexecuted | —（本批未执行） |
| 10 | `B02-V01` | B02 | executed | governance r1/r2 PASS（2 轮） |
| 11 | `B02-V02` | B02 | unexecuted | —（本批未执行） |
| 12 | `B02-V03` | B02 | unexecuted | —（本批未执行） |
| 13 | `B02-V04` | B02 | unexecuted | —（本批未执行） |
| 14 | `B02-V05` | B02 | unexecuted | —（本批未执行） |
| 15 | `B02-V06` | B02 | unexecuted | —（本批未执行） |
| 16 | `B02-V07` | B02 | unexecuted | —（本批未执行） |
| 17 | `B02-V08` | B02 | unexecuted | —（本批未执行） |
| 18 | `B02-V09` | B02 | unexecuted | —（本批未执行） |
| 19 | `B02-V10` | B02 | unexecuted | —（本批未执行） |
| 20 | `B02-V11` | B02 | unexecuted | —（本批未执行） |
| 21 | `B02-V12` | B02 | unexecuted | —（本批未执行） |
| 22 | `B02-V13` | B02 | unexecuted | —（本批未执行） |
| 23 | `B02-V14` | B02 | unexecuted | —（本批未执行） |
| 24 | `B03-D01` | B03 | executed | delegation run1/run2 green |
| 25 | `B03-D02` | B03 | unexecuted | —（本批未执行） |
| 26 | `B03-D03` | B03 | unexecuted | —（本批未执行） |
| 27 | `B03-D04` | B03 | unexecuted | —（本批未执行） |
| 28 | `B03-D05` | B03 | unexecuted | —（本批未执行） |
| 29 | `B03-D06` | B03 | unexecuted | —（本批未执行） |
| 30 | `B03-D07` | B03 | unexecuted | —（本批未执行） |
| 31 | `B03-D08` | B03 | unexecuted | —（本批未执行） |
| 32 | `B03-D09` | B03 | unexecuted | —（本批未执行） |
| 33 | `B03-D10` | B03 | unexecuted | —（本批未执行） |
| 34 | `B03-D11` | B03 | unexecuted | —（本批未执行） |
| 35 | `B04-F01` | B04 | unexecuted | —（本批未执行） |
| 36 | `B04-F02` | B04 | unexecuted | —（本批未执行） |
| 37 | `B04-F03` | B04 | unexecuted | —（本批未执行） |
| 38 | `B04-F04` | B04 | unexecuted | —（本批未执行） |
| 39 | `B04-F05` | B04 | unexecuted | —（本批未执行） |
| 40 | `B04-F06` | B04 | unexecuted | —（本批未执行） |
| 41 | `B04-F07` | B04 | unexecuted | —（本批未执行） |
| 42 | `B04-F08` | B04 | unexecuted | —（本批未执行） |
| 43 | `B04-F09` | B04 | unexecuted | —（本批未执行） |
| 44 | `B04-F10` | B04 | restricted | restricted_f10_f11.md（共享桥禁杀） |
| 45 | `B04-F11` | B04 | restricted | restricted_f10_f11.md（共享核禁杀） |
| 46 | `B04-F12` | B04 | unexecuted | —（本批未执行） |
| 47 | `B04-F13` | B04 | unexecuted | —（本批未执行） |
| 48 | `B04-F14` | B04 | executed | fault F3 三方对账 green |
| 49 | `B04-F15` | B04 | unexecuted | —（本批未执行） |
| 50 | `B04-F16` | B04 | unexecuted | —（本批未执行） |
| 51 | `B05-E01` | B05 | unexecuted | —（本批未执行） |
| 52 | `B05-E02` | B05 | unexecuted | —（本批未执行） |
| 53 | `B05-E03` | B05 | unexecuted | —（本批未执行） |
| 54 | `B05-E04` | B05 | unexecuted | —（本批未执行） |
| 55 | `B05-E05` | B05 | unexecuted | —（本批未执行） |
| 56 | `B05-E06` | B05 | unexecuted | —（本批未执行） |
| 57 | `B05-E07` | B05 | unexecuted | —（本批未执行） |
| 58 | `B05-E08` | B05 | unexecuted | —（本批未执行） |
| 59 | `B05-E09` | B05 | unexecuted | —（本批未执行） |
| 60 | `B05-E10` | B05 | unexecuted | —（本批未执行） |
| 61 | `B05-E11` | B05 | unexecuted | —（本批未执行） |
| 62 | `B05-E12` | B05 | new_missing | P-N3 未产出 |
| 63 | `B05-E13` | B05 | new_missing | P-N4 未产出 |
| 64 | `B05-E14` | B05 | unexecuted | —（本批未执行） |
| 65 | `B05-E15` | B05 | unexecuted | —（本批未执行） |

### 4.5 136 条行为类 → 路径映射矩阵（逐 id）

> 状态列：`execution_covered`（完整）/ `execution_covered_partial`（部分）/ `unexecuted`（映射路径未执行）/ `undecidable_restricted`（只映射到共享面受限路径）/ `uncovered_new_path`（只映射到未产出的新增路径）。

| # | id | 通道 | 映射路径 | 路径执行态 | 审计状态 | 归因 |
|---:|---|---|---|---|---|---|
| 1 | `CS-01` | A+B | B01-G02, B01-G06, B05-E09 | B01-G02:partial, B01-G06:unexecuted, B05-E09:unexecuted | execution_covered_partial | partial path evidence only |
| 2 | `CS-02` | A+B | B01-G03, B01-G04 | B01-G03:partial, B01-G04:unexecuted | execution_covered_partial | partial path evidence only |
| 3 | `CS-03` | A+B | B01-G01 | B01-G01:equivalent | execution_covered | full path evidence |
| 4 | `CS-04` | A+B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 5 | `CS-05` | A+B | B02-V02 | B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 6 | `CS-06` | A+B | B02-V03, B02-V05 | B02-V03:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 7 | `CS-07` | A+B | B02-V04 | B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 8 | `CS-08` | A+B | B02-V04, B02-V05 | B02-V04:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 9 | `CS-09` | A+B | B02-V06 | B02-V06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 10 | `CS-10` | A+B | B02-V07 | B02-V07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 11 | `CS-11` | A+B | B02-V08 | B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 12 | `CS-12` | A+B | B03-D01 | B03-D01:executed | execution_covered | full path evidence |
| 13 | `CS-13` | A+B | B03-D06, B05-E05 | B03-D06:unexecuted, B05-E05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 14 | `CS-14` | A+B | B03-D04 | B03-D04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 15 | `CS-15` | A+B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 16 | `CS-16` | A+B | B03-D05, B03-D10 | B03-D05:unexecuted, B03-D10:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 17 | `CS-17` | A+B | B01-G07, B01-G08 | B01-G07:unexecuted, B01-G08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 18 | `CS-18` | A+B | B04-F07, B04-F08 | B04-F07:unexecuted, B04-F08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 19 | `CS-19-a` | A+B | B03-D07, B04-F02 | B03-D07:unexecuted, B04-F02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 20 | `CS-19-b` | A+B | B01-G08, B05-E07 | B01-G08:unexecuted, B05-E07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 21 | `CS-19-c` | A+B | B01-G05 | B01-G05:partial | execution_covered_partial | partial path evidence only |
| 22 | `D-3` | A+B | B04-F02, B04-F05 | B04-F02:unexecuted, B04-F05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 23 | `D-3a'` | A+B | B04-F02 | B04-F02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 24 | `D-B4-A` | A+B | B02-V04, B02-V08 | B02-V04:unexecuted, B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 25 | `D-B4-B` | A+B | B02-V03, B02-V05, B02-V09 | B02-V03:unexecuted, B02-V05:unexecuted, B02-V09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 26 | `D-B5-1` | A+B | B03-D02, B03-D03, B03-D07 | B03-D02:unexecuted, B03-D03:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 27 | `D-B5-2` | A+B | B03-D05, B03-D07 | B03-D05:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 28 | `D-B6-A` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 29 | `D-B6-B` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 30 | `D-B6-C` | A+B | B04-F06, B01-G03 | B04-F06:unexecuted, B01-G03:partial | execution_covered_partial | partial path evidence only |
| 31 | `D-B6-D` | B | B02-V02, B04-F07 | B02-V02:unexecuted, B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 32 | `D-B6-E` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 33 | `D-B6-F` | A+B | B04-F07, B04-F09 | B04-F07:unexecuted, B04-F09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 34 | `D-B6-G` | B | B04-F07, B04-F08 | B04-F07:unexecuted, B04-F08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 35 | `D-B7-A` | A+B | B04-F08, B04-F10 | B04-F08:unexecuted, B04-F10:restricted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 36 | `D-T9-1` | A+B | B04-F08, B04-F09 | B04-F08:unexecuted, B04-F09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 37 | `OB-3` | B | B04-F08, B04-F09 | B04-F08:unexecuted, B04-F09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 38 | `OB-6` | B | B04-F02, B05-E09 | B04-F02:unexecuted, B05-E09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 39 | `OB-7` | B | B02-V06 | B02-V06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 40 | `OB-8` | B | B05-E11 | B05-E11:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 41 | `OB-9` | B | B02-V02, B03-D03 | B02-V02:unexecuted, B03-D03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 42 | `OB-11` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 43 | `OB-12` | B | B04-F11 | B04-F11:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 44 | `OB-16` | B | B02-V07, B02-V08 | B02-V07:unexecuted, B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 45 | `OB-17` | A+B | B04-F06 | B04-F06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 46 | `OB-18` | B | B03-D01, B03-D02 | B03-D01:executed, B03-D02:unexecuted | execution_covered | full path evidence |
| 47 | `D-T9B-2` | A+B | B03-D01 | B03-D01:executed | execution_covered | full path evidence |
| 48 | `OB-19` | B | B01-G05 | B01-G05:partial | execution_covered_partial | partial path evidence only |
| 49 | `OB-20` | B | B04-F06, B04-F08 | B04-F06:unexecuted, B04-F08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 50 | `D-T9C-1` | A+B | B03-D01, B03-D02 | B03-D01:executed, B03-D02:unexecuted | execution_covered | full path evidence |
| 51 | `D-T9C-2` | A+B | B03-D03, B03-D07 | B03-D03:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 52 | `D-T9B-1` | A+B | B04-F10, B04-F11 | B04-F10:restricted, B04-F11:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 53 | `D-T9D-1` | A+B | B01-G05, B01-G08 | B01-G05:partial, B01-G08:unexecuted | execution_covered_partial | partial path evidence only |
| 54 | `D-T9D-2` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 55 | `OB-25` | A+B | B03-D03, B03-D07 | B03-D03:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 56 | `OB-26` | A+B | B04-F08, B04-F10 | B04-F08:unexecuted, B04-F10:restricted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 57 | `D-T9H-1` | A+B | B04-F10 | B04-F10:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 58 | `OB-28` | A+B | B05-E06, B04-F07 | B05-E06:unexecuted, B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 59 | `OB-29` | B | B03-D01, B01-G08 | B03-D01:executed, B01-G08:unexecuted | execution_covered | full path evidence |
| 60 | `OB-30` | B | B01-G02, B05-E09 | B01-G02:partial, B05-E09:unexecuted | execution_covered_partial | partial path evidence only |
| 61 | `OB-31` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 62 | `OB-32` | B | B02-V03, B02-V05 | B02-V03:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 63 | `OB-33` | B | B02-V09, B02-V04 | B02-V09:unexecuted, B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 64 | `OB-34` | B | B02-V06, B03-D01 | B02-V06:unexecuted, B03-D01:executed | execution_covered | full path evidence |
| 65 | `OB-35` | B | B01-G07, B05-E06, B04-F14 | B01-G07:unexecuted, B05-E06:unexecuted, B04-F14:executed | execution_covered | full path evidence |
| 66 | `T17-1` | B | B02-V01, B02-V02, B02-V03, B02-V05, B02-V06, B02-V07, B02-V08, B02-V09 | B02-V01:executed, B02-V02:unexecuted, B02-V03:unexecuted, B02-V05:unexecuted, B02-V06:unexecuted, B02-V07:unexecuted, B02-V08:unexecuted, B02-V09:unexecuted | execution_covered | full path evidence |
| 67 | `T17-2` | B | B01-G08, B03-D07, B04-F07 | B01-G08:unexecuted, B03-D07:unexecuted, B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 68 | `T17-3` | B | B04-F07, B02-V02 | B04-F07:unexecuted, B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 69 | `T17-4` | B | B04-F07, B03-D07, B02-V02 | B04-F07:unexecuted, B03-D07:unexecuted, B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 70 | `case1` | B | B01-G01 | B01-G01:equivalent | execution_covered | full path evidence |
| 71 | `case2` | B | B01-G02 | B01-G02:partial | execution_covered_partial | partial path evidence only |
| 72 | `case3` | B | B01-G03 | B01-G03:partial | execution_covered_partial | partial path evidence only |
| 73 | `case4` | B | B01-G03 | B01-G03:partial | execution_covered_partial | partial path evidence only |
| 74 | `case5` | B | B02-V07 | B02-V07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 75 | `case6` | B | B04-F02, B03-D07 | B04-F02:unexecuted, B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 76 | `case7` | B | B01-G05 | B01-G05:partial | execution_covered_partial | partial path evidence only |
| 77 | `case8` | B | B01-G07 | B01-G07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 78 | `case9` | B | B01-G06 | B01-G06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 79 | `case10` | B | B05-E09 | B05-E09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 80 | `case11` | B | B01-G04 | B01-G04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 81 | `case12` | B | B01-G04 | B01-G04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 82 | `case13` | B | B01-G04 | B01-G04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 83 | `case14` | B | B01-G03 | B01-G03:partial | execution_covered_partial | partial path evidence only |
| 84 | `case15` | B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 85 | `case16` | B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 86 | `case17` | B | B02-V01 | B02-V01:executed | execution_covered | full path evidence |
| 87 | `case18` | B | B02-V02 | B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 88 | `case19` | B | B02-V03, B02-V05 | B02-V03:unexecuted, B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 89 | `case20` | B | B02-V04 | B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 90 | `case21` | B | B02-V05 | B02-V05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 91 | `case22` | B | B02-V06 | B02-V06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 92 | `case23` | B | B02-V07 | B02-V07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 93 | `case24` | B | B02-V08 | B02-V08:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 94 | `case25` | B | B03-D01 | B03-D01:executed | execution_covered | full path evidence |
| 95 | `case26` | B | B03-D02 | B03-D02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 96 | `case27` | B | B03-D03 | B03-D03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 97 | `case28` | B | B03-D03 | B03-D03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 98 | `case29` | B | B03-D03, B03-D06 | B03-D03:unexecuted, B03-D06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 99 | `case30` | B | B03-D10 | B03-D10:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 100 | `case31` | B | B01-G02, B04-F02 | B01-G02:partial, B04-F02:unexecuted | execution_covered_partial | partial path evidence only |
| 101 | `case32` | B | B03-D07 | B03-D07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 102 | `case33` | B | B03-D04 | B03-D04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 103 | `case34` | B | B03-D04 | B03-D04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 104 | `case35` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 105 | `case36` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 106 | `case37` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 107 | `case38` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 108 | `case39` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 109 | `case40` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 110 | `case41` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 111 | `case42` | B | B04-F07, B02-V02 | B04-F07:unexecuted, B02-V02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 112 | `case43` | B | B04-F07, B02-V04 | B04-F07:unexecuted, B02-V04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 113 | `case44` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 114 | `case45` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 115 | `case46` | B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 116 | `case47` | A+B | B04-F07 | B04-F07:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 117 | `case48` | B | B04-F07, B05-E12 | B04-F07:unexecuted, B05-E12:new_missing | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 118 | `case49` | B | B04-F07, B05-E15 | B04-F07:unexecuted, B05-E15:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 119 | `case50` | B | B04-F11 | B04-F11:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 120 | `case51` | A+B | B04-F10 | B04-F10:restricted | undecidable_restricted | shared kernel/bridge restricted (§4.15) |
| 121 | `case52` | B | B04-F02 | B04-F02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 122 | `case53` | B | B04-F04 | B04-F04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 123 | `case54` | B | B04-F07, B04-F10 | B04-F07:unexecuted, B04-F10:restricted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 124 | `case55` | B | B03-D05 | B03-D05:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 125 | `case56` | B | B05-E01 | B05-E01:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 126 | `case57` | B | B05-E02 | B05-E02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 127 | `case58` | B | B05-E02 | B05-E02:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 128 | `case59` | B | B05-E03 | B05-E03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 129 | `case60` | B | B05-E03 | B05-E03:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 130 | `case61` | B | B05-E04 | B05-E04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 131 | `case62` | B | B05-E04 | B05-E04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 132 | `case63` | B | B05-E04 | B05-E04:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 133 | `case64` | B | B05-E05, B03-D06 | B05-E05:unexecuted, B03-D06:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 134 | `case65` | B | B05-E09 | B05-E09:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 135 | `case66` | B | B05-E11 | B05-E11:unexecuted | unexecuted | mapped path(s) not executed in B-01..B-05 |
| 136 | `case67` | B | B05-E13 | B05-E13:new_missing | uncovered_new_path | new path not produced (P-N3/P-N4) |

### 4.6 未覆盖 / 不可判定逐项清单

| 归因 | 条数 | id |
|---|---:|---|
| unexecuted | 102 | `CS-05`, `CS-06`, `CS-07`, `CS-08`, `CS-09`, `CS-10`, `CS-11`, `CS-13`, `CS-14`, `CS-15`, `CS-16`, `CS-17`, `CS-18`, `CS-19-a`, `CS-19-b`, `D-3`, `D-3a'`, `D-B4-A`, `D-B4-B`, `D-B5-1`, `D-B5-2`, `D-B6-A`, `D-B6-B`, `D-B6-D`, `D-B6-E`, `D-B6-F`, `D-B6-G`, `D-B7-A`, `D-T9-1`, `OB-3`, `OB-6`, `OB-7`, `OB-8`, `OB-9`, `OB-11`, `OB-16`, `OB-17`, `OB-20`, `D-T9C-2`, `D-T9D-2`, `OB-25`, `OB-26`, `OB-28`, `OB-31`, `OB-32`, `OB-33`, `T17-2`, `T17-3`, `T17-4`, `case5`, `case6`, `case8`, `case9`, `case10`, `case11`, `case12`, `case13`, `case18`, `case19`, `case20`, `case21`, `case22`, `case23`, `case24`, `case26`, `case27`, `case28`, `case29`, `case30`, `case32`, `case33`, `case34`, `case35`, `case36`, `case37`, `case38`, `case39`, `case40`, `case41`, `case42`, `case43`, `case44`, `case45`, `case46`, `case47`, `case48`, `case49`, `case52`, `case53`, `case54`, `case55`, `case56`, `case57`, `case58`, `case59`, `case60`, `case61`, `case62`, `case63`, `case64`, `case65`, `case66` |
| uncovered_new_path | 1 | `case67` |
| undecidable_restricted | 5 | `OB-12`, `D-T9B-1`, `D-T9H-1`, `case50`, `case51` |

**归因说明**：
- **102 条 unexecuted**：映射路径在本批未执行（绝大多数集中在 B-02 V02..V14、B-03 D02..D11、B-04 F01..F13/F15/F16、B-05 E01..E11/E14/E15，以及 B-01 未跑的 G04/G06..G09）。**这是执行缺口，不是设计缺口。**
- **5 条 undecidable_restricted**：`OB-12` / `D-T9B-1` / `D-T9H-1` / `case50` / `case51` 只映射到 `B04-F10`（杀共享桥）或 `B04-F11`（杀共享核）；按 `§4.15` 共享面禁单方杀，默认判「当前不可判定」，替代覆盖见 `fault/restricted_f10_f11.md`。
- **1 条 uncovered_new_path**：`case67`（账本高频）只映射到 `B05-E13`（P-N4 薄件未产出）；`case48` 同时映射 `B04-F07`（未执行）与 `B05-E12`（未产出），已在 102 条中按未执行计。
- **边界外归因 = 0**：136 条均落在 V-f24-3 冻结的 `f13 ∪ T17` 边界内；本审计未把任何边界外项静默计入。
- **设计面未映射 = 0**：全部 136 条至少有一条路径映射；但该结论依赖 §4.2 的审计侧映射，须 R-05/GN-004 复核。

---

## 五、范式纪律稽查（「UI 点选代替行为活测」）

| 案件类型 | 条数 | 判读 |
|---|---:|---|
| 提示词注入驱动端到端行为链 | 11 | 合规（受控 textarea 原生 setter + input + Enter） |
| reload/状态重放（非提示词注入） | 1（B-04/F2） | **不构成「UI 点选代替」**：被测对象是 reload 后状态/幂等，不是 agent 行为 |
| 只读三方对账 | 1（B-04/F3） | **不是行为测试**：属证据核对，不得单独充当行为活测通过 |
| UI 点选代替行为活测 | **0** | **未发现违规** |

**补充**：B-01/G2 的 UI 环只做了面板探测（0 命中），已登记「待核」，**没有**把 UI 点选当作行为通过；B-05 明确规避了「点击链面 toggle」陷阱（未点击任何面板/按钮）。故 C-f24-6 的「无 UI 点选代替」一项在已执行案范围内成立。

---

## 六、审计判据自身红先证（反向控制 ≥3 例）

审计判据本身也可能恒真/恒假，故对「缺自检 / 缺红先证 / 未覆盖 / UI 点选」四类判据做**故意缺失 → 审计必须红**的反向验证。

| # | 反向控制 | 期望 | 实测 | 结论 |
|---|---|---|---|---|
| G0 | 基线（未注入缺失） | 无 missing / 无 violation / 无 design-uncovered | 自检 missing=0、红先证 missing=0、violation=0、design-uncovered=0 | 基线清白 |
| N1 | 移除 B-01/G1 自检证据 | `B-01/G1` 进入 missing/partial 列表 | 命中 | 判据能红 |
| N2 | 移除 B-01/G2 红先证记录 | `B-01/G2` 进入 redproof missing 列表 | 命中 | 判据能红 |
| N3 | 追加无映射的行为类 id | 进入 `design_uncovered_ids` | 命中 | 判据能红 |
| N4 | 追加只映射未执行路径的 id | 进入 `execution_uncovered_ids` | 命中 | 判据能红 |
| N5 | 追加「UI 点选代替」案 | `policy.violations >= 1` | 命中 | 判据能红 |

**结果：5/5 反向控制全部转红，基线无假红。** 证据 = `m06/redproof_selftest.json`（所有变异均为内存副本，未改动任何案卷）。

---

## 七、诚实边界（不可判定 / 未闭合项逐项）

### 7.1 案件级

| # | 项 | 状态 | 缺什么 |
|---|---|---|---|
| 1 | **B-04/F-10**（杀共享桥 8770） | 当前不可判定（未执行） | 共享面禁单方杀（§4.15）；缺协调授权或 SI 私有桥。替代：A-06 L5 私有面 + f13 B6 case51 + T9H B1 |
| 2 | **B-04/F-11**（杀共享核 4096） | 当前不可判定（未执行） | 同上；缺协调授权或 SI 私有核。替代：A-06 L5-a/b + f13 B6 case50-54 |
| 3 | **B-05/E2**（高频风暴 lite） | 当前不可判定 | M3 腿未达核（60s 轮询 0、DOM 0、草稿保留）；缺「M3 送达」观测动作。补发已送达但**不改变风暴案判决** |
| 4 | **B-01/G2 UI 环** | 待核 | PinnedTodoPanel 0 命中（`taskTitleHits=0`）；缺面板挂载/渲染证据。核侧 todo 已绿，**不得以消息流复述代替面板证据** |

> **O-1 口径注**：audit_result.json 的 missing_ids 语义 = **缺失或部分**（E2 partial 计入自检缺失/部分），建议读作 missing_or_partial_ids；本审计不改写生成 JSON，只在此注明。

### 7.2 条目级

- **108 条**未获执行证据（见 §4.6 逐项）：其中 **102** 是映射路径未执行、**5** 是共享面受限、**1** 是新增路径未产出。**不能把它们计为「通道 B 已覆盖」。**
- **设计面 136/136** 仅表示「有路径可映射」，**不等于「真实行为链已被验证」**；C-f24-3 的执行面闭合**当前不可判定**。
- **B-00 无 id 级映射**：本审计的映射为构造性，§4.2 规则须经 R-05/GN-004 复核；若映射规则被否决，覆盖率须按新规则重算。

### 7.3 结构性观察（不是缺陷，但影响闭合判读）

1. **已执行案 ID 与 runbook ID 不一一对应**：B-01 执行的是 `b01_golden.py` 的 G1/G2/G3（组代表案），不是 runbook 的 G01..G09；B-04 执行的是 F1/F2/F3（断连/重放/对账），不是 runbook 的 F01..F16；B-05 执行的是 E1/E2/E3（长输入/风暴/召回），不是 runbook 的 E01..E15。**因此「13 案通过」不能推出「65 条路径通过」。**
2. **B-02 仅 V01**、**B-03 仅 D01** 有执行证据；其余子案在 summary 中已显式登记「本批未执行」，本审计确认该登记**没有静默放行**。
3. **B-04/F3 是只读对账**，其「绿」只证明三通道数据一致，不证明故障注入行为链；F1/F2 才是行为观测。台账不得把 F3 计入故障注入行为的全覆盖。
4. **B-03/B-04 红先证 JSON 的 `judge_true/judges` 语义**建议 B-07 修正；当前不影响 `counterfactual_asserts` 的成立性。

---

## 八、产物与复算

| 产物 | 路径 | 内容 |
|---|---|---|
| 主产物 | `test_reports/f24/channelB/selfcheck_audit.md` | 本文件 |
| 解析快照 | `m06/parsed.json` | 153 条目 / 136 行为类 / 65 路径 / 五组 evidence 的结构化快照 |
| 审计结果 | `m06/audit_result.json` | 自检/红先证/路径/映射全量计数与逐 id 状态 |
| 覆盖矩阵 | `m06/coverage_matrix.md` | 136 行逐 id 映射 |
| 路径表 | `m06/path_status_table.md` | 65 行逐路径执行态 |
| 未覆盖分组 | `m06/uncovered_groups.md` | 102+1+5 逐 id |
| 审计红先证 | `m06/redproof_selftest.json` | G0 + N1~N5 反向控制 |
| 复算脚本 | `m06/audit_parse.py` / `audit_engine.py` / `report_gen.py` / `path_table.py` / `audit_selftest.py` | 只读、无 spawn、秒级 |

**复算命令（cwd=`d:\eureka_agent`）**：

```powershell
python -X utf8 test_reports/f24/channelB/m06/audit_parse.py test_reports/f24/channelB/m06/parsed.json
python -X utf8 test_reports/f24/channelB/m06/audit_engine.py test_reports/f24/channelB/m06/audit_result.json
python -X utf8 test_reports/f24/channelB/m06/report_gen.py
python -X utf8 test_reports/f24/channelB/m06/path_table.py
python -X utf8 test_reports/f24/channelB/m06/audit_selftest.py
```

**关键期望值**：`selfcheck = pass 12 / partial 1 / missing 0`；`redproof = pass 13 / missing 0`；`policy violations = 0`；`paths = executed 3 / equivalent 1 / partial 3 / unexecuted 54 / restricted 2 / new_missing 2`；`mapping design 136/136 / execution 28/136 / uncovered 108`；`selftest passed = true`。

---

## 九、三段交接（rules-5 §二）

- **(1) 工程过程**：读 spec §六/§七 + tasks L3-B-06/§三 3.2 + checklist C-f24-3/C-f24-6/CP-f24-3 → 读 B-00 runbook（65 路径）→ 读 B-01..B-05 五组 summary/case_results/redproof 原文 → 解析 semantic_map（153 条目，136 行为类）→ 构造 id→path 映射（§4.2 五条规则）→ 逐案核自检/红先证 → 逐 id 核设计/执行覆盖 → 对审计判据做 G0+N1~N5 反向控制。
- **(2) 交接状态**：**审计已执行，B-06 未闭合**（待 R-05 终检 + GN-004 T3 + 人类裁决）。三值：**自检/红先证审计 = 已闭合（13 案）**；**覆盖审计 = 未闭合（执行面 28/136）**；**受限/未执行项 = 当前不可判定（已逐项登记）**。
- **(3) 最终结果**：自检 12 通过 / 1 部分 / 0 缺失；红先证 13/13 有证据（74 RED + 78 GREEN）；设计映射 136/136；执行覆盖 28/136；未覆盖 108（102 未执行 + 5 受限 + 1 新增路径未产出）；UI 点选违规 0；审计判据反向控制 5/5 转红、基线清白。**明确不声称 C-f24-3 已闭合。**
