# f31 · CP6 前静态清单与「剩余 59」复算报告（2026-11-10）

> **叶身份**：S5 残余机器面 lane · f31 CP6 静态清单叶（只做文书与静态证据整理）。
> **日期**：2026-11-10（本地 +08:00）。
> **写面**：仅 `test_reports/f31/cp6_static_20261110/**`。**未写** `.trae/specs/**`（四锚/ledger）、`current-note.md`、`public/**`、`.anchors/**`、`rules`、产品码、F701/F34 路径。
> **动作边界**：未启 dev、未连 CDP、未跑 live/MDLT、未碰共享核 4096 / 桥 8770 / 23333、未按名杀进程。
> **口径**：**接受 ≠ 闭合**；**审计闭合（C-f31-1~8）≠ f31 闭合**；本报告不把任何"接受"写成"闭合"。

---

## 〇、f31 四锚已读（原文）

| 锚 | 路径 | 读取日期 |
|---|---|---|
| 定形面 | `D:\eureka_agent\.trae\specs\f31-architecture-audit\spec.md` | 2026-11-10 |
| 结构面 | `D:\eureka_agent\.trae\specs\f31-architecture-audit\topology.md` | 2026-11-10 |
| 执行面 | `D:\eureka_agent\.trae\specs\f31-architecture-audit\tasks.md` | 2026-11-10 |
| 证据面 | `D:\eureka_agent\.trae\specs\f31-architecture-audit\checklist.md` | 2026-11-10 |
| 交接 | `D:\eureka_agent\.trae\specs\f31-architecture-audit\note.md` | 2026-11-10 |

另读（原文）：`ledger/f31_rem_brief.md`、`ledger/second_decision_f31_rem.md`、`ledger/w3g_p1_67_triage.md`、`ledger/f31_a_removal_brief.md`、`ledger/f31_a_removal_batch2_brief.md`、`test_reports/f31/f31rem/**`、`test_reports/f31/f31a_removal_batch2/verify/**`、`s5-finalization/checklist.md`（C12/CP6 行）。

> 记录：`f31 四锚已读: spec.md / topology.md / tasks.md / checklist.md`（2026-11-10，逐份原文）。

---

## 一、复算结论（两套口径，均给）

| 口径 | 结果 | 来源 |
|---|---|---|
| **账本口径**（`f31_rem_brief.md` 表格解析） | **59 = 54 核侧 + 5 渲染侧**；四类 = **真问题 1 / 历史残留 56 / 重复过期 2 / 需架构裁决 0** | `recount59.py` 解析 `ledger/f31_rem_brief.md` §3.1/§3.2/§3.3 |
| **现盘口径**（2026-11-10 静态核验） | **58 在盘**；**1 项漂移：P1-B-082（`pages/settings/SkillsSettings/`）已不存在** | `recount59.json.on_disk_remaining=58`、`missing=[P1-B-082]` |
| 已消解 | **8**（SD-1=A：B-011/012/016/025/037/039/056/057；路由/侧栏/启动台 0，两页面目录不存在） | `recount59.json.resolved_checks` + `f31a_removal/verify_grep.txt` |

> **重要**：**59 是 2026-11-08 账本值，不是 2026-11-10 现盘值**。B-082 空壳目录在 W3-G（2026-11-08 existence=true）与本次（2026-11-10 absent）之间消失，**无已登记的删除记录**（`f31_a_removal_batch2_brief.md` 删除清单不含 B-082；`.trae/documents/**` 无 B-082/SkillsSettings 执行留痕）⇒ **不得静默按 59 计数**，须主线程确认归因（空目录挥发 / 未留痕删除 / 他批清理）。

---

## 二、四类逐类列清单（证据 + 复核方式）

### 2.1 真问题（real）——**1 项**

| ID | 对象 | 现状 | 证据 | 复核方式 |
|---|---|---|---|---|
| **P1-B-091** | claude-code 契约残留 | `CodeToolsService.ts` 在盘（58474B；`claude` 命中：case-sensitive **33** / case-insensitive **44**；`async run(` **L950**，红线未触）；UI 面已消解（`pages/code` 不存在） | `test_reports/f31/f31rem/state_checks.txt §二/§三`；本次 `recount59.json.b091` | `Select-String CodeToolsService.ts -Pattern claude` + grep `async run(`；入口 `Test-Path pages/code`=False |

> **证据口径小注**：`f31_rem_brief.md` / `state_checks.txt` 记 `CodeToolsService.ts`「1332 行 / claude 41 命中」；本次实测字节数同为 **58474B**，但 `\n` 行数 **1500**、`claude` 计数为 33（cs）/44（ci）。⇒ 行数与命中数属**旧记录计数口径偏差**（不影响「残余仍在」结论）；建议后续以 bytes+锚点（`async run(` L950）为准，不再引用 1332。

### 2.2 历史残留（residue）——**56 项 = 核侧 53 + 渲染侧 3**

**核侧 53**（`opencode/**` 基线零改动，不可删）：
- **K-CUT-1「分发不携带」非重复 42**：`P1-A-015`（artifacts/）、`P1-A-033`–`P1-A-055`（23 项：22 README.* + screenshot-uk.png）、`P1-A-057`（sdks/）、`P1-A-065`（packages/app，构建输入不可删）、`P1-A-066`、`P1-A-067`、`P1-A-069`、`P1-A-072`、`P1-A-073`、`P1-A-075`、`P1-A-076`、`P1-A-077`、`P1-A-080`、`P1-A-090`、`P1-A-091`、`P1-A-092`、`P1-A-093`、`P1-A-094`（packages/tui，硬依赖不可删）、`P1-A-095`、`P1-A-096`。
- **K-CUT-2「接入不暴露」11**：`P1-A-097`/`098`/`099`/`101`/`103`/`104`/`108`/`110`/`112`/`114`（protocol groups 10 文件，桥/适配器 0 命中）+ `P1-A-068`（packages/codemode，仍被 `tool/code-mode.ts` import）。

**渲染侧 3**：`P1-B-086`（PermissionModeDisplay.tsx）、`P1-B-089`（EurekaQuickStartButton.tsx）、`P1-B-098`（UpdateAppButton.tsx）——均在盘，**JSX/import 挂载 = 0/0/0**。

| 证据 | 复核方式 |
|---|---|
| `f31_rem_brief.md §3.1/§3.2/§3.3`；`state_checks.txt §二`；`w3g/existence.json`（`all_exist=true`） | `recount59.py`：逐 ID 解析对象列并 `Test-Path`/`IsFile`；死挂载用 `<Component`/`import …Component` 全 renderer 扫描 |

### 2.3 重复过期（dup）——**2 项（账本）**

| ID | 对象 | 现状 | 证据 | 复核方式 |
|---|---|---|---|---|
| **P1-A-020** | `opencode/dist_backup_20260925/` | 在盘；`edit.ts.debugstub.bak` 678 行（现行 `edit.ts` 208 行） | `state_checks.txt §二`；`recount59.py` 在盘核验 | `Test-Path` + 行数比对；删除触 `opencode/**`，须 C-02 + 授权 |
| **P1-B-082** | `pages/settings/SkillsSettings/` 空壳 | **2026-11-10 已不存在（drift）**；2026-11-08 为「存在、递归文件数 0」 | 本次 `recount59.json.b082_state="absent"`；对照 `w3g/existence.json`（true） | `Test-Path`；归因须主线程确认（见 §一） |

### 2.4 需架构裁决（sd）——**0 项（原 67 内）**

原 8 项「需设计裁决」已由 SD-1=A 移除 code/openclaw 两簇（B-011/012/016/025/037/039/056/057），故原 67 内 sd = 0。
**但另有 SD-2**（B-091 残余 + R1–R8 孤儿面 + preload 暴露）——**不计入 67/59**，属新增残余面呈裁。

### 2.5 计数一致性

```
54 + 5 = 59
1 + 56 + 2 + 0 = 59
residue 56 = kernel 53 + renderer 3
dup 2 = A-020 + B-082
resolved 8 (SD-1=A)
```
（`recount59.json.asserts` 全部 OK；解析来自 ledger 表格，非硬编码。）

---

## 三、CP6 材料缺口 G1–G5（G6 非 f31）

> 依据：`s5-finalization/checklist.md` **C12**「f31 执行残余（P1 67 项）不并入审计闭合，须在 CP6 前关闭或人类显式接受」；**CP6**「C1–C12 + C2b + C8 + CP6b；未闭合；剩余 = 人类集中裁决/签收 + F24-β + GN-004 T3 + 人类活测/新问题回归 + V6」。

| # | 缺口 | 当前状态（2026-11-10） | 需谁 | 前置 | 「接受 ≠ 闭合」 |
|---|---|---|---|---|---|
| **G1** | 剩余 59「关闭或显式接受」 | **未闭合**；账本 59 / 现盘 58（B-082 drift）；已消解 8；已修实体 0 | **人类** | 59 口径确认 + B-082 归因 + 本报告 §二 | 是 |
| **G2** | 核侧 53 项无动作接受 | **待人类显式接受**；口径 =「源码=构建输入 / 运行时=编译二进制」；A-065/A-094 不可删 | **人类** | 本报告 §2.2；无代码变更 | 是 |
| **G3** | 执行批 5（A-020 / B-082 / B-086 / B-089 / B-098） | **部分变化**：A-020 在盘、B-086/089/098 在盘（挂载 0）；**B-082 已 absent（未留痕）**；**未按 G3 授权执行** | f31 + **人类授权** | G-f31-1 快照 + cherry/opencode 写面授权 + G-f31-3 跨线（f30/f26/f25） | 是 |
| **G4** | B-091 契约残余 | **未显式终裁**；2026-11-09 **F-01=A** 已执行「保留 `CodeToolsService.ts`（含 `run()` 红线）+ 注销其 IPC 调用方」；服务仍在盘、无入口 | **人类**（SD-2 / 显式接受残余） | `second_decision_f31_rem.md` + `f31_a_removal_batch2_brief.md §二/§五` | 是 |
| **G5** | R1–R8 孤儿服务/死映射 | **机器面大部分已执行**（2026-11-09 batch2：删 OpenClawService/store.openclaw/store.codeTools/useCodeTools/openClawParsers 等 6 文件；清 IPC/preload/死映射；typecheck 0）；**R1 `CodeToolsService` 保留**；**四锚/CP6 材料未回写 batch2** | f31 文书回写 + **人类知情/接受** | batch2 证据 `test_reports/f31/f31a_removal_batch2/**`；G6 除外 | 是 |
| **G6** | CP6b / F37-SYS、C1–C12 其余、V6、F24-β、GN-004 T3 | **非 f31 面** | 各 owner | — | — |

> **G5 状态更新（关键）**：`f31_rem_brief.md`（2026-11-08）记 G5「未裁」，但 2026-11-09 人类 **F-01=A** 已授权并执行继续退役；该执行**只写 ledger + documents**，未回写 `tasks/note/checklist` 与 `second_decision_f31_rem.md`。⇒ CP6 材料必须补登「G5 = 已执行（R2–R8 大部分）+ R1 保留为红线残余」，否则 CP6 会按旧口径误判为「未裁」。

---

## 四、CP6 前静态 checklist（可勾选）

> 勾选态：`[ ]` = 未完成/待确认；`[x]` = 仅表示本报告已完成的**静态核对**，不代表 CP6 闭合。

### A. 本叶已完成（静态证据）

- [x] A1 四锚原文已读（spec/topology/tasks/checklist + note）— 证据：本报告 §〇。
- [x] A2 账本 59 = 54+5 / 1+56+2+0 解析复算 — 证据：`recount59.json.asserts`。
- [x] A3 8 项已消解核验（路由/入口 0，两目录不存在）— 证据：`recount59.json.resolved_checks`。
- [x] A4 59 项逐项在盘核验（58 在盘，1 drift）— 证据：`recount59.json.missing`。
- [x] A5 B-086/089/098 死挂载 0 核验 — 证据：`recount59.json.dead_code_mounts`。
- [x] A6 B-091 残余核验（claude 33 / run() 在盘）— 证据：`recount59.json.b091`。
- [x] A7 G1–G5 现状与 owner 表 — 证据：本报告 §三。

### B. 待 f31 文书回写（可后续批处理，不需人类逐项）

- [ ] B1 回写 batch2（2026-11-09 F-01=A）到 `tasks.md` / `note.md` / `checklist.md`；在 SD-2 补「G5 已执行、R1 保留」— owner：f31（主线程授权写面）。
- [ ] B2 更新 `f31_rem_brief.md` 的 G3/G5 状态与 59/58 口径（append-only，保留旧值引文）— owner：f31。
- [ ] B3 在 CP6 材料显式写「接受 ≠ 闭合」与「审计闭合 ≠ f31 闭合」— owner：f31。

### C. 只能人类显式接受/裁决（不可由机器代签）

- [ ] C1 **G1**：剩余 59（现盘 58）关闭或显式接受 — owner：**人类**。
- [ ] C2 **G2**：核侧 53 项无动作接受（构建输入/运行时二进制口径）— owner：**人类**。
- [ ] C3 **G4**：B-091 残余显式接受（或另案）— owner：**人类**。
- [ ] C4 **G5**：R1–R8 处置结果知情 + R1 红线残余接受 — owner：**人类**。
- [ ] C5 **B-082 归因确认**：空壳目录消失是否记为「已消解」— owner：**人类/主线程**。
- [ ] C6 **G3 执行批授权**（A-020 + B-086/089/098）— owner：**人类**（G-f31-1 + 写面 + G-f31-3）。

### D. 非 f31 面（CP6 仍需，但不归本叶）

- [ ] D1 CP6b / F37-SYS — owner：f37。
- [ ] D2 C1–C12 其余 / V6 / F24-β — owner：S5 主线程/各支线。
- [ ] D3 GN-004 T3 — owner：GN-004（后续）。
- [ ] D4 人类活测 / 新问题回归 — owner：人类。

---

## 五、人类项 vs 可批处理（汇总）

| 只能人类显式接受/裁决 | 可后续执行批处理（f31 内部） |
|---|---|
| G1 剩余项接受；G2 核侧 53；G4 B-091；G5 R1–R8 + R1 残余；B-082 归因；G3 四项执行授权 | batch2 四锚/note/checklist 回写；f31_rem_brief G3/G5 append 更新；CP6 材料「接受≠闭合」登记；SD-2 与 F-01 的关系补注 |

---

## 六、证据与执行记录

| 项 | 值/路径 |
|---|---|
| 复算脚本 | `test_reports/f31/cp6_static_20261110/recount59.py`（代码级 deadline 120s；从 ledger 表格解析计数） |
| 结构化结果 | `test_reports/f31/cp6_static_20261110/recount59.json`（59/54/5、1/56/2/0、on_disk 58、missing B-082） |
| CP6 checklist 机读 | `test_reports/f31/cp6_static_20261110/cp6_checklist.json` |
| F40 正式跑 | `runs2/recount59/**`（run `20261110T063839Z_23272`，status=PASS，`total_wall=6.161s`；外层实测 **6.72s**） |
| 首跑（保留） | `runs/recount59/**`（run `20261110T063707Z_24412`，FAIL）——**测试缺陷**：脚本把 `packages/**.ts` 误判为目录 + 假定 B-082 在盘；已修正为文件系统判型 + 显式 drift 登记，`runs2` 重跑。首跑 FAIL 保留为 D-T1 器械缺陷留痕。 |
| 资源 | adapter RSS ≈27MB；avail ≥16.8GB；orphans=[] |
| 共享面 | 未触核/桥/端口；无进程启停 |

---

## 七、不宣称

- 不宣称 **f31 闭合**；不宣称 **CP6 闭合**；不宣称 **P1 67 整体闭合**。
- **审计闭合（C-f31-1~8，2026-10-21）= 审计范围闭合，不等于 f31 闭合**；P1 67 执行残余不并入审计闭合，须按 CP6 规则关闭或人类显式接受。
- **接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态。**
