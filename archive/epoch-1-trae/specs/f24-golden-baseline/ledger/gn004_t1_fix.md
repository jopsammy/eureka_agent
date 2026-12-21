# GN-004 T1 阻断修正记录（f24-golden-baseline）

> **状态**：**历史修正记录（T1）**｜2026-11-06。**T1-R2 复审已推翻其中 P0-1/P0-4/P0-5 的「已处置」结论**；实际状态以 `ledger/gn004_t1_r2_fix.md` 为准。**不宣称通过/闭合**。
> **输入**：GN-004 T1 结论（阻断）P0-1..P0-5 + P1 + P2；`AGENTS.md §4.13 v46`；`10_机器活测与对账手册.md §B-增补16`。
> **写面**：本文件 + 本支线四锚 + note。**未改** f24/f24-β/current-note/AGENTS/product。
> **纪律**：逐项给「处置 / 落点 / 证据 / 残余」。无证据的处置不计。

---

## 一、P0（必修）

| # | T1 问题 | 处置 | 落点（证据） | 状态 |
|---|---|---|---|---|
| **P0-1** | **28/136 口径失真**：28 **曾被 v2 误写为**「1 路径 executed + 15 全量 + 13 分项」（**权威：15 execution_covered + 13 partial；见 `gn004_t1_r2_fix.md`**）；65 路径仅 **7** 有证据；**6 覆盖点**属 15 内（OB-18 / D-T9C-1 / OB-29 / OB-34 / OB-35 / T17-1）；禁止把 28 当 28 条已执行 | 改为**五段链**：覆盖点→路径→证据→自检→红先证；13 分项逐项重跑（G2 UI 必跑，命中 0 → UNDECIDABLE）；65 路径逐条重跑/四值；6 点**剔除或 BLOCKED**；C-GB-2 与 B2 判据同步 | `spec.md §5.2`、`spec.md §三 C-GB-2`、`topology.md §三 GB-B2`、`tasks.md §3.2`、`checklist.md §一/§二` | **部分修（T1-R2 HARD-1：28 分解仍错；见 `gn004_t1_r2_fix.md`）** |
| **P0-2** | **环境/契约未变不可验证且已证伪**：f39 契约已 2.0.0、undo schema 已落 | 复用改为**可复算前置门**：env fingerprint（实例/端口/核桥 PID/版本）+ 契约 `@version`/SHA-256 + 证据时戳；**任一不一致不得复用**；新增输入契约行与 `reuse_gate.py` 复算 | `spec.md §二 GB-I5`、`spec.md §四 输入 12`、`spec.md §5.2`、`topology.md §九/§十一`、`checklist.md §八` | **已修（计划层）；执行期须落 `reuse_gate.json`（T1-R2 SOFT-10）** |
| **P0-3** | **f39 W7 live FAIL 未入输入/残余**：T10/T11 FAIL、F39-LIVE-1/2/3、T9 frame UNDECIDABLE、S3/S5 root record、S4 未执行、f28 C8 menubar 未执行 | 逐条写入残余 **R10–R17**（四值/原因/owner/失效条件）；输入契约明确「PASS 项可复用，FAIL/UNDECIDABLE 入残余」；note 补 W7 live SUMMARY **全文**读取记录 | `spec.md §六 R10–R17`、`spec.md §四 输入 3`、`checklist.md §六`、`note.md §五` | **部分修（结构入表；值语义见 T1-R3 P1-b/c；v4 已统一六值与风险登记）** |
| **P0-4** | **C-GB-2 放水口**：每条不可消除项须有前置门证据 + ≥1 次消除尝试及失败证据 + owner + V-GB-2 **逐条**裁决；删除「逐组」；136 点↔65 路径逐点映射 | C-GB-2 重写为五段链 + 逐条不可消除证明；V-GB-2 明确「逐条裁决」；删除「逐组」；B2 要求 136↔65 映射 | `spec.md §三 C-GB-2`、`spec.md §2.1 V-GB-2`、`tasks.md §1.3 GB-B2`、`checklist.md §三/§六` | **部分修（T1-R2 HARD-3：残余证据结构/6 点/136↔65 缺口；见 `gn004_t1_r2_fix.md`）** |
| **P0-5** | **MIS=5 不可复算/依赖矛盾** | 明确独立集按**依赖 DAG**（非冲突图）；重算 **|α|=4**（`{M1,A1,B1,RT1}`，等值 `{M2,A2,B2,RT2}`）；GB-LIVE 拆 **prep/inject 两相**；M2 依赖三处统一为 `{M1,RT1}`（删 F1，避免与 M2→F1 成环）；补 **GE16 M2→F1** | `topology.md §四 GE16`、`§五 MIS`、`§三 M2/LIVE`、`tasks.md §二`、`note.md D-07` | **部分修（T1-R2 HARD-2：prep 并行/依赖矛盾；v3 已改调度门）** |

---

## 二、P1（应修）

| # | T1 问题 | 处置 | 落点 | 状态 |
|---|---|---|---|---|
| P1-1 | 交付物 runbook 无 WP | 新增 **GB-RUN**（静态初版 + live 刷新；入口/护栏/分片） | `topology.md §三/§八`、`tasks.md §1.3`、`checklist.md §二` | 已处置 |
| P1-2 | GB0 无判据 | GB0 判据 = 五件齐 + T1-R2 通过/警示放行 + 人类进入执行 | `topology.md §三 GB0`、`tasks.md §〇`、`checklist.md §三 CP-GB-0` | 已处置 |
| P1-3 | 缺 G2 closeout | 新增 G2 节点/任务/判据：主线程 GB3 同步 current-note；未过 G2 不得全局闭合 | `spec.md §8.1`、`topology.md §三 GB-0（G2）`、`tasks.md §1.3`、`checklist.md §九` | 已处置 |
| P1-4 | F24-β 触发被越权取代 | 改为「**为 F24-β 提供前置黄金基线**」；F24-β 触发条件不变；不改其目录、不宣称已启动 | `spec.md §四 行2`、`spec.md §八`、`note.md D-02` | 已处置 |
| P1-5 | RT 45 复用与执行口径冲突 | RT-F38 标注 **oracle 来源**；历史 PASS 仅作基线，**GB live 未重跑前不计 PASS**；双真值 `baseline_verdict`/`expected_verdict` | `spec.md §5.3`、`tasks.md §3.3/§四`、`checklist.md §4.1/§4.2` | 已处置 |
| P1-6 | 残余表缺新发现 | 补 **R10–R18**（f39 W7 + f28 4→5 key） | `spec.md §六`、`checklist.md §六`、`tasks.md §五` | 已处置 |
| P1-7 | SI 私面未纳入窗口调度 | GB-LIVE 调度明确 SI（24096/28770）；SI 绿注明「替代覆盖，非共享面执行」 | `topology.md §6.2`、`tasks.md §六`、`spec.md §四 行13` | 已处置 |
| P1-8 | RT oracle 双真值/不可机判 | 单案模板加 `oracle_source` / `baseline_verdict` / `expected_verdict`；不可机判 → UNDECIDABLE，不判 PASS | `checklist.md §4.1`、`tasks.md §四`、`spec.md §5.3` | 已处置 |
| P1-9 | 红先证未覆盖 external/live | `GB-I7` 明确 external/live 必须真实两跑；`pending_harness`/`not_run` 不作非恒真证据；模板同步 | `spec.md §二 GB-I7`、`checklist.md §7.3`、`tasks.md §3.4` | 已处置 |
| P1-10 | typecheck R7/R8 缺复现/错误码/行号/失效条件 | 补「当前可复现（两次一致）+ TS18046@140,26 / TS2305@17 + 失效条件（该行修复）」 | `spec.md §六 R7/R8`、`checklist.md §六` | 已处置 |
| P1-11 | note 读取记录未区分全文/关键段/grep | §五 改为三粒度表（全文 / 关键段 / grep），补 W7 live SUMMARY 全文读取 | `note.md §五` | 已处置 |
| P1-12 | 缺规划变更档/ledger 修正记录（PR-06） | 新增本文件 | `ledger/gn004_t1_fix.md` | 已处置 |
| P1-13 | 新增 GB-WALL 硬闸门 | 新增 WP：每案 `time_wall.json`+`selfcheck.json`+`red_first.json`+`defects.json`；缺一不得 PASS；委派缺 `time_wall` 无效 | `spec.md §5.4`/`§三 C-GB-7`、`topology.md §三 GB-WALL`、`tasks.md §3.4`、`checklist.md §七` | 已处置 |
| P1-14 | tasks 台账缺 `time_wall` 列 | 1.1/1.2/1.3 均加 `time_wall` 列 | `tasks.md §一` | **部分修（T1-R3 P1-d：缺 case/overrun；v4 已补）** |
| P1-15 | checklist 缺 CP-GB-WALL / D-T 登记 | 新增 CP-GB-WALL；D-T1~D-T5 表 | `checklist.md §三/§7.5` | 已处置 |

---

## 三、P2（尽量修）

| # | 问题 | 处置 | 落点 | 状态 |
|---|---|---|---|---|
| P2-1 | 三值/四值口径混用 | 统一：交接三值 / 执行六值（v4 F40）/ `SKIP` 计划态不计 verdict | `spec.md §二 GB-I8`、`checklist.md §六/§7.4` | **已修（v4 六值）** |
| P2-2 | checkpoint 命名不一致 | 统一 `CP-GB-0/1/2/WALL/3/final` | `tasks.md §〇`、`checklist.md §三` | **部分修（v3 旧命名；v4 统一为 `CP-GB-0/A/B/RT/WALL/F/3/final`）** |
| P2-3 | CP-final 缺 V-GB-1/2 | CP-GB-final 含 V-GB-1 + V-GB-2 + V-GB-3 + G2 | `checklist.md §三`、`topology.md §6.1` | 已处置 |
| P2-4 | chunk 粒度不清 | chunk = 单案/单片，必带 time_wall | `topology.md §6.2`、`tasks.md §六` | 已处置 |
| P2-5 | 复算脚本归属不清 | checklist §二每行标 owner；§八命令归属 WP | `checklist.md §二/§八` | 已处置 |
| P2-6 | known_diffs 无 schema | 补 `{id,layer,case,rc,counts,reason,owner,evidence,expires_when,type}` | `checklist.md §五` | 已处置 |
| P2-7 | 负载敏感例外缺失 | 补 D-T4：并发红/隔离连续 ≥2 次绿 → 不计产品红 | `tasks.md §3.1`、`checklist.md §7.5` | 已处置 |
| P2-8 | f24 主表只读断言缺失 | 增量首部记 f24 `semantic_map.md` SHA-256；变化即 BLOCKED | `spec.md §一/§8`、`checklist.md §八` | 已处置 |
| P2-9 | 写面未统一 | 三处统一：`.trae/specs/f24-golden-baseline/**` + `test_reports/f24gb/**` + `OFFSET_REGISTRY.md` append | `spec.md §7.2`、`topology.md §八`、`tasks.md §一` | 已处置 |
| P2-10 | f28 4→5 key 测试变更证据缺失 | 补 R18：改前 1 failed / 改后 6 passed + 三语 5 key 依据 | `spec.md §六 R18`、`checklist.md §六` | 已处置 |

---

## 四、证据索引

- 四锚 v2：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`
- note v2：`note.md`
- 关键上游：`test_reports/f24/channelB/selfcheck_audit.md`（28/136 口径）、`test_reports/f39/w7/live_20261105/SUMMARY.md`（W7 四值）、`test_reports/f39/{testalign,regression}_20261105/SUMMARY.md`（typecheck）
- 新增约束：`AGENTS.md §4.13 v46`（主线程落地）、`10_机器活测与对账手册.md §B-增补16`

---

## 五、残余（不在本批宣布解决）

- T1-R2 未执行（复审可能提出新问题）。
- P0/P1 的「已处置」= 文档与计划层修正，**非执行验证**；执行期仍需真实证据。
- f39 W7 FAIL 项、f28 menubar UI、P5 R3/R5/R9、typecheck 基线、R0*/Fva* 等仍为残余（checklist §六 R1–R18）。
- 所有 actual id 待回填。
