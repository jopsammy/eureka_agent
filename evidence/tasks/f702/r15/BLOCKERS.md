# F702 面-A / 0-01 R15 收口 · BLOCKERS（闸门包）

> 角色：F702 面-A · 0-01 支线**中层（group lead）**。本件为**闸门包**（证据 + 选项 + 待决问题），不自行裁决、不自闭合。
> 时间：2026-11-24（断面）。V=0（无 git commit）⇒ 回退仅靠文件级快照 `_snapshot_pre/`（见 §六）。
> 本轮不宣称 R15 闭合；不写 `current-note.md`；不重启共享核/桥；未起 dev 实例、未跑 live。
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`。BLOCKED/UNDECIDABLE 不写 PASS。

---

## 〇、R15 现状（已核实，不重复调查）

| 判据 | 现状 | 证据 |
|---|---|---|
| A-1（terminal 按 run 生效） | 契约层已闭合；**机测 BLOCKED(shared_core_restart)** | `checklist.md` §三 A-1:45；`tasks.md` §(2):118 |
| A-2（mirror 不依赖过期清 busy） | **FAIL**（E14：`branch=fast` 0/21，20 bounded-fresh + 1 fallback-fresh） | `checklist.md` §三 A-2:46；`tasks.md` §(2):117 |
| A-3（post_idle p95 ≤100ms） | **UNDECIDABLE(n=8)→方向性 FAIL**；E14 n=21 `post_idle p50 65.0 / p95 196.0` ⇒ FAIL | `checklist.md` §三 A-3:47；`tasks.md`:117 |
| A-4（无 unknown→stopped 假停） | 契约层 PASS（E4）；**机测未进行** | `checklist.md` §三 A-4:48 |
| R16（n≥21 分臂 live） | **未启动**（门槛） | `checklist.md` §十六:238-239；`tasks.md` §十六.3:863 |
| cherry 写面登记 | `cherry-write-surface.md` 原无 R15 W1 停止作用域行（仅 R=R15.5d / S=R15.5g） | `cherry-write-surface.md`:38-39 |

---

## 一、逐条闸门（Q-1 / Q-A / Q-B / Q-C / Q-D）

### Q-1 · cherry 写面授权（R15 W1 E2/E3/E11）

| 项 | 内容 |
|---|---|
| **谁卡谁** | 卡「写面合规留痕」→ 卡面-A 门记录（INV-GATE-1）的写面项；约束所有 cherry 写者的「未列名 = 不可写」判据 |
| **现状** | **write-面 = 人类 2026-11-24 已授逐文件写权**（本中层获授权写面 §1-3）⇒ 实质生效为**选项 A（授令牌）**。此前「未裁」指**权威清单未登记行**（与 Q-D 同源），非写权缺失 |
| **影响面** | `EurekaAgentService.ts`（mirror/stop/bounded-fresh）+ `ChildSessionCoordinator.ts`（poll）；缺登记行则后续支线按 §4.2.1 禁止项 2/3 判违规风险 |
| **选项** | **A** 授单次区段令牌 + 登记行（推荐，本轮落实）；**B** 认定 f39 K 组「F20」已覆盖（需人类明示 + 写者归属说明）；**C** 暂不授（W1 只做模块0，mirror/stop 修复与 A-2/A-3 机测延后） |
| **默认处置** | A（write-面已授）；本轮补登记行（Q-D=A） |
| **不答后果** | 已答（授权在案）；若登记行不补 → 违规判据持续挂账、门记录写面项不合格 |
| **证据** | `cherry-write-surface.md`:38-39（原仅 R/S）；`note.md` §2.5(4):103；`tasks.md` §零.1:78-85（令牌 vs E11 实际落点） |

### Q-A · `session.idle` 作「唤醒信号」是否允许（阻塞 F2 / A-3）

| 项 | 内容 |
|---|---|
| **谁卡谁** | 卡 **A-3 闭合** + **F2 是否实施**；连带卡 W3（C-*）与 INV-GATE-1 |
| **影响面** | A-3 `post_idle p95 ≤100ms`；T2（c07）结构性失效：SSE `session.status(idle)` 相对核真相滞后 0.04–7.2s，`session.idle` 不唤醒 `waitForKernelBusyChange` |
| **选项** | **A** 允许（仅当唤醒、**不作证据**；下一拍 `pollBusy` 仍取 fresh 为唯一证据）；**B** 不允许（A-3 只能靠降拍间隔/降 fresh RTT，更难达）；**C** 先只做 F1+F3、F2 搁置（**默认**） |
| **默认处置** | **C**（F2 搁置） |
| **不答后果** | 维持 C ⇒ 结构性下限 = 拍间隔 50ms + fresh RTT 6–46ms ⇒ 预计 p95 56–96ms + 饥饿余量；叠加 T2/T3 尾 ⇒ **A-3 大概率 FAIL** ⇒ W3 不启动 ⇒ **INV-GATE-1 无法形成** |
| **证据** | `EurekaAgentService.ts` §`applyKernelBusyMirrorEvent` ≈:4463-4521（只消费 `session.status` / terminal；idle 不更新 mirror）；`note.md` §2.5(3) T2:95-96；`spec.md` §2.1 规则 2:73 |

### Q-B · A-3 目标可达性（F1/F3 是否够）

| 项 | 内容 |
|---|---|
| **谁卡谁** | 卡 A-3 判据（≤100）是否需重标定 / 是否必须 F2；连带拍间隔标定（E11 的 `AFTER_BUSY_POLLS=2` / `MAX=3` 预算） |
| **影响面** | A-3 接受线；`STOP_FRESH_RECHECK_*` 行为；停止确认预算 2000ms |
| **选项** | **A** 接受，F1+F2+F3 全做；**B** 只做 F1+F3，届时按实测判（**默认**，可能 FAIL）；**C** 重看 50ms 拍间隔标定（牵动 E11 预算） |
| **默认处置** | **B** |
| **不答后果** | 维持 B 且 Q-A=C ⇒ F2 被搁置 ⇒ A-3 预计仍 FAIL ⇒ A-3 不闭合 ⇒ W3 不启 |
| **证据** | `note.md` §2.5(3) T1/T2/T3:88-97；`checklist.md` §三 A-3:47；`spec.md` §5 A-3:170 |

### Q-C · R16 是否启动

| 项 | 内容 |
|---|---|
| **谁卡谁** | 卡 A/B/C 产品结论收敛与 INV-GATE-1 的 R16 证据；由**主线另排**（默认 C） |
| **影响面** | R16 门槛（n≥21、7 分量、分臂、≤6 例/实例、`post_idle p95≤100`） |
| **选项** | **A** 先跑 `probe_design.md §1` 四臂消融→修→R16；**B** 跳过消融、修 F1+F3 后 R16 两臂（干净/风暴分报）；**C** 只交当前全分量 + 根因，R16 主线另排（**默认**） |
| **默认处置** | **C** |
| **不答后果** | 维持 C ⇒ 本面不产 R16 证据；INV-GATE-1 的机测证据链仍依赖主线/R16 排期 ⇒ 门记录仍缺 |
| **证据** | `note.md` §2.5c R16 门槛:136；`checklist.md` §十六:238；`tasks.md` §十六.3:863 |

### Q-D · 写面登记缺口（`cherry-write-surface.md` 无 R15 W1 行）

| 项 | 内容 |
|---|---|
| **谁卡谁** | 卡「写面合规留痕」→ 门记录写面项 |
| **影响面** | 全 cherry 写者判违规口径；INV-GATE-1 |
| **选项** | **A** 把 R15 W1 行（含实际落点）补进 `cherry-write-surface.md`（**默认，已授权**）；**B** 认定 `tasks.md §零.1` 足够（风险：与 §4.2.1「唯一授权清单」冲突）；**C** 由 Geass 走 s0601 |
| **默认处置** | **A** —— **本轮已执行**（新增行 T，append-only，见 §六产出） |
| **不答后果** | 已答；已补登记 ⇒ 该缺口本轮闭合 |
| **证据** | `cherry-write-surface.md`:38-39（原仅 R/S）+ 本轮新增行 T；`tasks.md` §零.1:78-85；`note.md` §2.5(4):103 |

---

## 二、④ 可推进实现可行性判定（结论：本轮无「不推翻默认」的产品实现可推进 ⇒ 停手）

> 判据：只在**不动 Q-A/B/C/D 默认** ∧ **命中本轮授权写面** ∧ **有可红先证的明确修复** 时才实施。逐候选核查如下，全部不成立 ⇒ 不实施（非「为填表而改」）。

| 候选 | 是否可推进 | 阻断理由 | 证据 |
|---|---|---|---|
| **F1 首拍 fresh**（`AFTER_BUSY_POLLS` 2→1） | **否** | 会打破**写面外**已验证负向契约 `r15Negative` N1（首拍 = 零 fresh，`router.calls` 不增）；改默认常量值亦违 G-07/写面纪律 | `EurekaAgentService.r15Negative.test.ts`:164-167（N1 断言首拍零 fresh）；`EurekaAgentService.ts`:224-237（AFTER_BUSY_POLLS=2 设计标定） |
| **F2 session.idle 唤醒** | **否** | Q-A 默认 **C**（F2 搁置）⇒ 会**推翻默认** | 本件 §一 Q-A；`spec.md` §2.1:73 |
| **F3 定时器到期校正** | **否** | 其根因 T3 = **UNDECIDABLE（待 1 轮消融）**；对未证实根因下手 = 猜测，违「红归因锚」纪律；且机制未定 | `checklist.md` §十一 T3:122；`note.md` §2.5(3) T3:91 |
| **W1 代码面其它项**（E1/E2/E3/E6/E7/E9/E10/E11/E12/E13） | **否（无待办）** | 均**已落码 + 独立复跑闭合**（台账在案），无新增待改 | `tasks.md` §三:141-155；§(2):99-116 |
| **A-1/A-2/A-3 机测** | **否** | 需**共享核重启**（跨支线）+ dev 实例 + >300s 轮次（R15 有 P0 前科）；A-1 = `BLOCKED(shared_core_restart)` | `checklist.md` §三:45-47；§十 P0:110；`tasks.md` §零.4:52 |

**判定**：任一「真能推进 A-3/A-2」的改动都必须 **① 推翻 Q-A 默认 或 ② 改共享核 或 ③ 动 UNDECIDABLE 根因 或 ④ 越写面改测试**。按派单纪律「若有动作必须推翻默认 ⇒ 停手，返回闸门包」⇒ **本轮不实施任何产品代码改动**；红先证**不适用**（未新增判据）。这不是回避：已用 file:line 证明「无处可安全落子」。

---

## 三、未闭合项（本件视角，非 R15 全量）

| # | 项 | 状态 | 卡在谁 |
|---|---|---|---|
| B-1 | A-1 机测 | `未闭合`（BLOCKED） | 跨支线协调 / 人类（共享核重启窗口） |
| B-2 | A-2 FAIL 口径（fast 字面 vs bounded-fresh 意图） | `未闭合` | 人类（Q-A） |
| B-3 | A-3 FAIL / 结构下限 | `未闭合` | 人类（Q-A / Q-B）+ 主线（Q-C/R16） |
| B-4 | A-4 机测（断连注入） | `未闭合` | 装置窗（需 dev 实例；无决策阻塞） |
| B-5 | ④ 产品实现 | `当前不可判定`→判定「本轮不可推进」 | 见 §二 |

---

## 四、资源/纪律

- 快照：`_snapshot_pre/`（4 文件 `.pre` + `MANIFEST.json`，动任何文件前已捕获）。
- 本轮**未起 dev 实例**、**未重启共享核/桥**、**未跑 live**、**未清场他路**；avail=19241.6MB（≥6144）。
- 未写 `current-note.md`；未改 r15 四锚；未改 CodeToolsService.run()/module12/public。

## 五、证据/产出指针

| 事项 | 路径 |
|---|---|
| 快照 | `test_reports/f702/r15/_snapshot_pre/**` |
| 门距分析 | `test_reports/f702/r15/gate_gap.md` |
| 写面登记行 | `.trae/specs/s5-finalization/cherry-write-surface.md`（新增行 T，append-only） |
| 四锚 | `.trae/specs/r15-stop-scope-identity/{spec,topology,tasks,checklist,note}.md` |

## 六、快照与写面核验

- `cherry-write-surface.md` 对比 `.pre`：**新增 1 行、删除 0 行**（append-only，行 T）。
- 4 个 `.pre` 文件 SHA256 见 `_snapshot_pre/MANIFEST.json`（回退：还原 `.pre`）。
