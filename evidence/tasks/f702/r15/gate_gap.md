# F702 面-A / 0-01 R15 收口 · gate_gap（距 INV-GATE-1 的差口）

> 角色：F702 面-A · 0-01 支线中层（group lead）。不自闭合；最终验收归面-A leader / 人类。
> 时间：2026-11-24。三值口径：`已闭合` / `未闭合` / `当前不可判定`（BLOCKED/UNDECIDABLE 不写 PASS）。
> 本件只做「距门还差哪几条 / 每条卡在谁手里」，不改判据、不判产品红绿。

---

## 〇、INV-GATE-1 定义（判据来源）

- **判据**：`INV-GATE-1 = R15 收口记录存在`。
- **独立证据（双落点）**：主 = `r15 四锚闭合台账`；第二 = `变更档`。
- **来源**：`.eureka/specs/F702-kernel-potential-release/zhongda/01-gate-preflight/face-checklist.md` §一:9（判据→证据）；`face-topology.md` §二:28（0-01 独立闭合判据 = INV-GATE-1）；`face-checklist.md` §二:21（CP-A-gate = INV-GATE-1/2/3 同时成立）。
- 上游定位：`spec.md` §十三-5:315（门批 1 执行/契约含 R15 写权 Q1–Q3）；§十三-7:363（「R15 早闭…现零闭合记录 = 最脆弱单点」）。

> **结论先行（门判据视角）**：**INV-GATE-1 = `未闭合`**。R15 收口记录**不存在**；下述差口头号原因 = A-1/A-2/A-3/A-4 机测未可闭合（含 Q-A/Q-B/共享核重启）+ W2/W3/W4 台账/证据未齐。

---

## 一、差口逐条（判据 / 现状 / 卡在谁 / 证据 file:line）

| # | 差口 | 判据要求 | 现状（三值） | 卡在谁 | 证据 file:line |
|---|---|---|---|---|---|
| G1 | **A-1 机测** | terminal 按 run 生效；旧 run 不封新 run（逐帧 trace + 两回合复用） | 契约层 `已闭合`（E1 13/13 + 红 3/3）；**机测 `未闭合` = BLOCKED(shared_core_restart)** | **跨支线协调 / 人类**（共享核 23336/4096 重启窗口；本中层不得重启） | `checklist.md` §三 A-1:45；`tasks.md` §(2):118、§零.4:52 |
| G2 | **A-2** | mirror 不依赖过期即可清 busy（不得以 mirror-1200 fallback 为唯一解锁） | **`未闭合`（FAIL）**：E14 `branch=fast` 0/21；`bounded-fresh` 20 + `fallback-fresh` 1 | **人类（Q-A 口径）**：fast 字面 vs bounded-fresh 意图；+ 机测复跑被共享面阻塞 | `checklist.md` §三 A-2:46；`tasks.md` §(2):117 |
| G3 | **A-3** | `post_idle p95 ≤100ms`（尾条件行使，≥100ms 逐例归因） | **`未闭合`（UNDECIDABLE n=8→方向 FAIL；E14 n=21 p95 196.0）** | **人类（Q-A 决定 F2 是否许用 session.idle 唤醒；Q-B 决定是否只 F1+F3）+ 主线（Q-C/R16）** | `checklist.md` §三 A-3:47；`tasks.md`:117；`note.md` §2.5c:136 |
| G4 | **A-4 机测** | 停止链无 `unknown→stopped` 假停（断连注入负向） | 契约层 PASS（E4）；**机测 `未闭合`（未进行）** | **装置窗**（需 dev 实例 + 断连注入；**无决策阻塞**，叶可做） | `checklist.md` §三 A-4:48 |
| G5 | **W2 台账一致性（B-1..B-5）** | 四锚闭合台账须反映 W2 真实状态 | **台账不符**：`tasks.md` 记 W2 整合闭合（E1/E2/E3 独立复跑 80/80、10/10、11/11），但 `checklist.md` §四 B-1..B-5 仍全 `未进行` | **R15 四锚写权持有者**（面-A leader / 主线程；**不在本 round 授权写面**） | `tasks.md` §(2):104-108、§三.1:164-166、§四:190-193 **vs** `checklist.md` §四:56-60 |
| G6 | **W3（C-1..C-5）** | R14-C paired A/B（`D_commit p50≤80`；`layout_hash`；`label_count`；不劣化） | `未闭合`（未进行）；前置 W1+W2 全闭合 | **依赖链**：待 G1-G5 收口；无 pair→UNDECIDABLE | `checklist.md` §五:62-72；`tasks.md` §五:486 |
| G7 | **W4（D-1..D-2）** | 人读报告 + 机器 manifest（F40 九件） | `未闭合`（未进行）；前置 W1-W3 | **依赖链**：待 G1-G6 | `checklist.md` §六:74-79；`tasks.md` §五:487 |
| G8 | **G2 全局 closeout** | `current-note.md` 七字段 + `tasks.md` G2 行；note 不替代 | `未闭合`（待主线程） | **主线程**（子代理只读 current-note，本轮不写） | `tasks.md` §四:196、§七:500-502；`spec.md` §8:209-212 |
| G9 | **写面登记行** | `cherry-write-surface.md` 无 R15 W1 行 | （本轮前）**`未闭合`** 缺口 | **本中层（本轮已闭）** | `cherry-write-surface.md`:38-39 原仅 R/S；本轮新增行 T |
| G10 | **变更档（rules-6）** | 代码/写面变更须 `.trae/documents/` 变更档留痕 | 既有：R15.5d/e/g 各有变更档；R15 W1（E11 等）变更档见 note | **本 round 落 `.trae/documents/` 不在授权写面** ⇒ 如需补由面-A leader / 主线程；非阻塞（既有档在案） | `note.md` §2.5:103（E11 档名）；`tasks.md` §十六.1:836 |

---

## 二、本轮已消除 / 未触及

| 项 | 本轮动作 | 结果 |
|---|---|---|
| G9 写面登记行 | 追加 `cherry-write-surface.md` 行 T（append-only） | **已闭合（本轮）** |
| 快照 | `_snapshot_pre/`（4 `.pre` + MANIFEST） | 已闭合（V=0 回退基线） |
| G1-G8、G10 | 未实施（本 round 不写代码、不跑 live、不写四锚/current-note/documents） | 维持 `未闭合` |

---

## 三、结论

- **INV-GATE-1 = `未闭合`**：R15 收口记录不存在。差口 = **G1–G8 + G10**（G9 本轮闭合）。
- **门不可过的最小充分条件**（供面-A leader 排程参考，非本中层裁决）：
  1. 人类裁 **Q-A / Q-B / Q-C**（A-2/A-3 的判据与是否 F2）；
  2. 跨支线协调**共享核重启窗口**解 A-1（并解锁 A-2/A-3 复跑）；
  3. dev 实例装置窗解 **A-4**（无决策阻塞，可先做）；
  4. **回填 W2 台账**（G5，需 r15 四锚写权）；
  5. W3/W4（G6/G7）+ **R16**（Q-C）+ **G2 主线程 closeout**（G8）。
- 本中层**不宣称闭合**；逐级交面-A leader 汇总成门记录。
