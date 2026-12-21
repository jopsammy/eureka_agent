# URSL · 统一撤销语义层 —— 结构面（topology.md）

> **锚位**：本文件是 URSL 的**四锚点之「结构面」**（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md），另有 `note.md`。
> **读者**：执行者、GN-004、人类。组织决策住本文件；spec 不重复拓扑，tasks 不重复组织。
> **三值状态**：**未闭合**（P0 规划面；P1–P5 未开工）。
> **当前执行态（2026-11-05）**：T2-R6 / P2c / P3.2 执行态完成；URSL 整体未闭合；GN-004 回修批进行中。
> **写边界**：P0 只写 `.trae/specs/ursl-undo-semantics/**` + `.trae/documents/`。

---

## 〇、单元定位（一个程序，不是一条实现支线）

URSL 是**跨 F38 / F28 的语义程序**：它不拥有机制，也不拥有能力面。P0 冻结语义契约与拓扑；P1–P5 由各 owner 在其写面内执行，URSL 组级 lead 负责跨层契约、收据一致性、集成与人类信号。

```
┌──────────────────────────────────────────────────────────────┐
│ 表现层（cherry / eureka UI，F28 H 组）                        │
│  撤销按钮 / 历史 / 收据面板 / 残留披露 / 重做入口              │
│  只发 intent，不自己回滚（UM-4）                               │
└───────────────────────────┬──────────────────────────────────┘
                            │ UndoIntent / UndoReceipt
┌───────────────────────────▼──────────────────────────────────┐
│ URSL（语义编译器，本支线 P0 定形）                            │
│  kind/scope → τ → R/D(R)/X → comp → residual → supersede      │
│  → receipt；不存储、不哈希、不直接回滚（UM-3）                 │
└───────────────┬───────────────────────────────┬──────────────┘
                │                               │
┌───────────────▼──────────────┐   ┌────────────▼─────────────────┐
│ F38 / cui.core（机制底座）    │   │ F28（能力语义与用户面）       │
│ journal/checkpoint/root/CAS   │   │ revert/unrevert/compact/fork │
│ rollback/coverage/retention   │   │ 幂等类 / 能力键 / 三处同源    │
│ timeline/anti-disaster        │   │ 会话腿 / 桥 / 渲染             │
└───────────────────────────────┘   └───────────────────────────────┘
```

**一句话分工**：F38 = 发动机；F28 = 方向盘；URSL = 传动轴。**频率定默认值，语义定能力集**（推演 §3.5）。

---

## 一、工作图总览

### 1.1 波次图

```
P0 语义契约（本支线，文档）
 ├─ P0.1 spec / P0.2 topology / P0.3 tasks / P0.4 checklist / P0.5 note
 └─ P0.6 GN-004 T1 → V-URSL-1
        │
        ├──────────────────────────────┬─────────────────────────────┐
        ▼                              ▼                             ▼
P1 F38 底座加固（模块14）          P2 F28 能力/UI（模块0/3/cherry）   P3 旁路
 P1a-1 G1 持久化                   P2a-1 编译器内核+能力映射          P3.1 i18n canonicalizer
 P1a-2 G2+G4+G5 rollback           P2a-2 receipt 信息设计            （不在 URSL 判据内）
 P1a-3 G7 DAG                      P2b-1 revert 双腿
 P1a-4 G8 residue                  P2b-2 unrevert=redo
 P1a-5 G10 keep-set                P2b-3 compact 重展开
        │                          P2b-4 fork abandoned
        ▼                          P2c-1 UI 主入口/收据
 P1b-1 G9 control undo/restore     P2c-2 跨层幂等（F28-C6）
 P1b-2 URSL-FC30 验证                    │
        │                          │
        ├──────────────┬───────────┴────────────┐
        ▼              ▼                        ▼
P3.2 DR drill     P4 契约边界               P5 一等体验
 restore(cp_ref)   P4.1 schema 模板          P5.1 历史/收据/重做
 （DR 面，非 undo） P4.2 public/s0601（[V]）   P5.2 六场景人类（B-7=DR 附加）
                   P4.3 跨模块传输（[V]）     P5.3 终验 [V]
```

### 1.2 与既有支线的边界

| 相邻单元 | 关系 | 本支线不做什么 |
|---|---|---|
| **F38 / 模块14** | P1 在此实施；URSL 只提接口 | 不写 `cui.core`；不重开 F38 术语/裁决/FC |
| **F28 / 模块0/3/cherry** | P2 在此实施；URSL 只提映射与收据要求 | 不写 cherry；不夺 f28 H 组/A 组写面 |
| **f25 / f26 / f29** | 共享面避让（模块3 令牌、i18n 命名链） | 不抢 madoka/命名链写面 |
| **f30 / f29（i18n）** | P3.1 旁路 | 不把 i18n 算作撤销语义 |
| **`public/`** | P4.2 经 s0601 | 不直接编辑 |
| **S5 四锚 / current-note** | 只读 | 不改 |

---

## 二、从交付物反推拆点

### 2.1 交付物清单

| # | 交付物 | 消费方 | 候选点 |
|---|---|---|---|
| 1 | 四锚 + note | 人类/GN-004/接续者 | P0.1–P0.5 |
| 2 | `UndoIntent/Plan/Receipt/Residual` 契约 | F38/F28/UI | P0.1, P4.1 |
| 3 | F38 持久化/策略/coverage/DAG/residue/keep-set | URSL/F28 | P1a-1..5 |
| 4 | F38 `cui.control` undo/restore + 验证 | URSL/P2 | P1b-1, P1b-2 |
| 5 | F28 能力→URSL 映射 + 双腿/重做/压缩/分叉 | UI/收据 | P2a-1, P2b-1..4 |
| 6 | 收据信息设计与 UI 接线 | 人类 | P2a-2, P2c-1 |
| 7 | 跨层幂等证据 | GN-004 | P2c-2 |
| 8 | i18n canonicalizer（旁路） | 他支线 | P3.1 |
| 9 | DR 演练（`restore` 面） | 人类/GN-004 | P3.2 |
| 10 | 契约模板 / public / 传输裁决 | F38/F28 | P4.1–P4.3 |
| 11 | 一等体验 + 人类六场景 | 人类 | P5.1–P5.3 |

### 2.2 闭合检验（写不出独立闭合判据者不是点）

- P0 各点：文件存在 + 关键节存在 + 术语 grep 对账（U1）。
- P1a/P1b：对应 U6/U9/U10/U11 + G1–G10 机判用例。
- P2a/P2b/P2c：对应 U3–U5/U7/U8/U11 + F28-C2/C3/C4/C5/C6 回填。
- P3.1：i18n 自身判据（`raw_bytes == canonicalize(parse(raw_bytes))` 等），**不计 URSL U1–U12**；P3.2：DR 自身判据，**不计 undo 判据**。
- P4：U2/U12 + s0601 证据。
- P5：人类 [V]，不替代 GN-004。

### 2.3 冲突面标注

| 冲突面 | 涉及点 | 处置 |
|---|---|---|
| 模块14 `cui/**` | P1a/P1b | F38 内串行令牌；URSL 只读 |
| 模块3 语义文件 | P2a-1/P2b-1..4 | f28 令牌 + 文件级隔离；同文件串行 |
| 模块0 桥 | P2b-1 | f28 WP2 区段避让；不与他支线并写 |
| cherry H 组文件 | P2c-1/P2c-2 | f28 H 组串行；URSL 只交片段 |
| `public/schema/**` | P4.2 | s0601 + Geass + 人类；严格串行 |
| 本支线目录 | P0.1–P0.5/P4.1 | 单写者；P4.1 用 `contract/` 子目录令牌 |

---

## 三、点级矩阵（六列，每行填满）

> 列：点 / 交付物 / 闭合判据 / 依赖 / 写面 / 证据。**"待定" 不允许。**

| 点 | 交付物 | 闭合判据 | 依赖 | 写面 | 证据 |
|---|---|---|---|---|---|
| **P0.1** | spec.md | U1/U2/U3/U4 语义契约 | 推演 §十一 | `.trae/specs/ursl.../spec.md` | 本文件 §三 |
| **P0.2** | topology.md | U1 + 拓扑自检 | P0.1 | `.../topology.md` | 本文件 §十一 |
| **P0.3** | tasks.md + 双通道计划 | U1 + 测试计划完整 | P0.1/P0.2 | `.../tasks.md` | §三/§四 |
| **P0.4** | checklist.md | U1 + 判据↔WP 双向 | P0.1–P0.3 | `.../checklist.md` | §一/§三 |
| **P0.5** | note.md + F1–F9 登记 | U1 | P0.1–P0.4 | `.../note.md` | `note.md §二` |
| **P0.6** | GN-004 T1 + V-URSL-1 包 | U1 | P0.1–P0.5 | 只读；结论落 note | GN-004 记录 + 人类裁决 |
| **P1a-1** | G1 reverse delta / before OID 持久化 | U6（进程重启后可撤销） | P0 | 模块14 `cui/core/runtime.py` + 适配器 | `test_reports/ursl/p1a-1/` |
| **P1a-2** | G2 protected 注入 + G4 skipped 降级 + G5 OID 统一 | U6/U10 | P0 | 模块14 `cui/core/rollback.py` + adapter | `test_reports/ursl/p1a-2/` |
| **P1a-3** | G7 checkpoint DAG：`branch_id`/`supersedes`/多亲 | U9/U10 | P0 | 模块14 `cui/core/checkpoint.py` + storage | `test_reports/ursl/p1a-3/` |
| **P1a-4** | G8 residue ledger（append-only） | U4/U7 | P0 | 模块14 `cui/core/residue.py`（新）+ journal kind | `test_reports/ursl/p1a-4/` |
| **P1a-5** | G10 keep-set 含 receipt/open branch | U11 | P0 | 模块14 `cui/core/retention.py` | `test_reports/ursl/p1a-5/` |
| **P1b-1** | G9 `cui.control.undo/restore` + `cui.undo/1.0.0` | U2/U6 | P1a-3/P1a-4 | 模块14 `cui/api.py`（组合根）+ control | `test_reports/ursl/p1b-1/` |
| **P1b-2** | URSL-FC30 撤销底座验证 | U6/U9/U10/U11 | P1a-1..5 + P1b-1 | 模块14 测试/证据 | `test_reports/ursl/p1b-2/` |
| **P2a-1** | **URSL 编译器内核**（τ/R/D(R)/comp/residual/supersede）+ 能力映射 + 幂等类分派 | U3/U4/U11 | P0 + **H-2 落位已裁（并入 V-URSL-1）** | 模块3 `undo_semantics/`（dto + mapping + compiler + receipt + residue） | `test_reports/ursl/p2a_compiler_20261104/` |
| **P2a-2** | receipt 信息设计 + 机器收据样例 | U7 | P0/P4.1 | `test_reports/ursl/p2a-2/`（设计/样例） | `test_reports/ursl/p2a-2/` |
| **P2b-1** | revert 双腿 `UndoPlan` + 单收据 | U5/U10 | P1b-1 + P2a-1 + V-URSL-3 | 模块3 + 模块0（f28 令牌） | `test_reports/ursl/p2b-1/` |
| **P2b-2** | unrevert = redo + UI 触发点 | U11 | P2b-1 | 模块3 + 模块0 | `test_reports/ursl/p2b-2/` |
| **P2b-3** | compact 撤销 = 重展开 + 摘要 superseded | U8/U11 | P1a-1 + P1b-1 + P2b-2 | 模块3 + 模块0 | `test_reports/ursl/p2b-3/` |
| **P2b-4** | fork/branch 撤销 = abandoned + terminal tombstone restore | U8/U11 | P1a-3 + P1b-1 + P2b-3 | 模块3 + 模块0 | `test_reports/ursl/p2b-4/` |
| **P2c-1** | UI 主入口（上下文按钮）+ 高级（检查点/选区）+ 收据面板 | U3/U4/U7/U8 | P2a-2 + P2b-1..4 | cherry（f28 H 组；URSL 只交片段） | `test_reports/ursl/p2c-1/` |
| **P2c-2** | 跨层幂等（F28-C6 回填） | U6/U11 | P2c-1 | 模块3/0 + cherry 片段 | `test_reports/ursl/p2c-2/` |
| **P3.1** | i18n canonicalizer（旁路） | 旁路判据（**不计 U1–U12**；仅为 U12 提供边界反例） | 无 | 工具/脚本（非 URSL 写面） | 他支线 |
| **P3.2** | DR drill `restore(checkpoint_ref)` | DR 自身判据（**不计 undo 判据**；U12 分列） | P1a-1 + F38 FC27 | 模块14 测试/证据 | `test_reports/ursl/p3.2/` |
| **P4.1** | `UndoPlan/Receipt` schema 模板（三层投影） | U1/U2/U12 | P0 | `.../contract/` | `test_reports/ursl/p4_1_contracts_20261104/` |
| **P4.2** | `public/` 暴露（条件） | U8/U12 | P4.1 + 人类 | `public/schema/**`（s0601） | s0601 + 指纹 |
| **P4.3** | 跨模块传输方案对比（[V] 前**不建通道**；批准后实现） | U2/U12 | P4.1 + [V] | 模块3/14 边界 | `test_reports/ursl/p4.3/` |
| **P5.1** | 全局撤销历史 / 收据 / 重做入口 | U7/U8/U11 | P2c + P4 | cherry 片段（f28） | `test_reports/ursl/p5.1/` |
| **P5.2** | 六场景人类活测（B-1/2/4/5/6/7；B-7=DR 附加观感） | 终验验证（不新增承载） | P5.1 | 活测 | `test_reports/ursl/p5.2/` |
| **P5.3** | 终验包 + [V] | 终验验证（不新增承载） | P5.2 | 本目录 | `test_reports/ursl/p5.3/` |

---

## 四、冲突图（边型四分类）

### 4.1 节点

`P0`；`P1a-1..5`；`P1b-1..2`；`P2a-1..2`；`P2b-1..4`；`P2c-1..2`；`P3.1`；`P3.2`；`P4.1..3`；`P5.1..3`。

### 4.2 严格依赖边（必须串行）

| 边 | 理由 |
|---|---|
| P0 → 全部 | 无契约不开工 |
| P1a-3, P1a-4 → P1b-1 | G9 组合根需要 DAG + residue |
| P1a-1..5, P1b-1 → P1b-2 | URSL-FC30 覆盖全部机制 |
| P1b-1 → P2b-1..4 | 双腿/重做/压缩/分叉需要 control undo；**P2b-1 另需 P2a-1（编译器接口冻结）+ V-URSL-3（传输）已裁** |
| P2b-1 → P2b-2 → P2b-3 → P2b-4 | 同 `undo_semantics/` 语义文件串行；redo→compact→fork 依次接线 |
| P1a-1 → P2b-3 | compact 重展开需要持久化原文 |
| P1a-5 → P2b-2 | redo 需要 keep-set 保留旧分支/receipt |
| P2a-2 → P2c-1 | 收据信息设计是 UI 接线输入 |
| P2b-1..4 → P2c-1 | UI 只消费已存在的 receipt/端点 |
| P2c-1 → P2c-2 | 跨层幂等需要 UI 接线 |
| P4.1 → P2a-2 | receipt 信息设计需要 schema 模板 |
| P4.1 → P4.2 | 无模板不 s0601 |
| P4.1 → P4.3 | 无契约不裁传输 |
| P1a-1 + F38 FC27 → P3.2 | DR 依赖持久化与抗灾 |
| P2c-2, P3.2, P4.2/4.3 → P5.1 | 一等体验需全部前置 |
| P5.1 → P5.2 → P5.3 | 人测在体验后 |

### 4.3 共享写面边（串行令牌或占位避让）

| 边 | 共享面 | 处置 |
|---|---|---|
| P1a-1 ↔ P1a-4 | 若 G8 需改 `journal.py` 记录 schema | 默认不改；若需改 → 串行令牌（P1a-1 先） |
| P1a-2 内部 G2/G4/G5 | 同 `rollback.py` | **合并为一个叶**，不并行 |
| P2a-1 ↔ P2b-1..4 | 模块3 语义文件 | f28 组内文件级隔离；同文件串行 |
| P2b-1..4 ↔ P2c-1 | cherry 同文件 | **UI 一律经 P2c（f28 单写者）**，mechanism 叶不改 cherry |
| P4.2 ↔ P2/P5 | `public/**` | 严格串行 + s0601；未冻结前 P5 不签收 |
| P0 ↔ P4.1 | 本支线目录 | P0 完成后 P4.1 用 `contract/` 子目录令牌 |

### 4.4 并行边（无关系）

- `P1a-2 ∥ P1a-3 ∥ P1a-5` 默认并行；`P1a-1` 与 `P1a-4` **默认串行**（推断不得用于拆分）。仅当 W1 前实证「G8 不改 `journal.py` schema」时，二者才并行。
- `P1a-* ∥ P2a-1 ∥ P4.1 ∥ P3.1`（不同模块/不同写面；P2a-2 依赖 P4.1，**不在首波**）。
- `P1b-1 ∥ P3.2`（不同证据面；P3.2 依赖 P1a-1 已先完成）。
- `P2a-2 ∥ P2b-1`（设计 vs 机制；P2a-2 只写 test_reports）。
- `P4.1 ∥ P3.2`（契约模板 vs DR 演练）。

### 4.5 冲突图（文字邻接，**仅主干摘要；完整边以 §4.2 为准**）

```
P0 ──▶ 全部
P1a-1 ──▶ P1b-2, P3.2
P1a-2 ──▶ P1b-2
P1a-3 ──▶ P1b-1, P1b-2, P2b-4
P1a-1 ──▶ P2b-3
P1a-4 ──▶ P1b-1, P1b-2
P1a-5 ──▶ P1b-2, P2b-2
P1b-1 ──▶ P1b-2, P2b-1..4
P2a-1 ──▶ P2b-1
P2b-1 ──▶ P2b-2 ──▶ P2b-3 ──▶ P2b-4
P2b-3 ──▶ P2c-1
P2b-4 ──▶ P2c-1
P2a-2 ──▶ P2c-1
P2c-1 ──▶ P2c-2 ──▶ P5.1
P4.1 ──▶ P4.2, P4.3, P2a-2
P3.2 ──▶ P5.1
P4.2/4.3 ──▶ P5.1
P5.1 ──▶ P5.2 ──▶ P5.3
```

---

## 五、最大独立集（MIS）+ 宽度声明

### 5.1 计算

- **P0 后首波候选**：`{P1a-1, P1a-2, P1a-3, P1a-4, P1a-5, P2a-1, P2a-2, P4.1, P3.1}`。
- 冲突剔除：P2a-2 依赖 P4.1（receipt schema），故**不在首波**，移至第二波；P3.1 是旁路（不计 URSL 主干），可作为外部并行。
- **主干 MIS（首波，保守基线）= {P1a-1 或 P1a-4（串行）, P1a-2, P1a-3, P1a-5, P2a-1, P4.1} = 6**；仅当「G8 不改 journal schema」实证通过后，P1a-1/P1a-4 才并行，宽度扩到 7。
- **第二波 MIS**：{P1b-1, P2a-2, P3.2}（P3.2 依赖 P1a-1 已完成）；若 P4.1 已完成，P4.3 可并行但需 [V]。
- **第三波**：{P1b-2, P2b-1, P4.2 准备}；P2b-2..4 串行跟随。
- **第四波**：{P2c-1, P4.2（若批准）}；P2c-2 跟随。
- **第五波**：P5.1 → P5.2 → P5.3。

### 5.2 逐对复算（主干首波）

| 对 | 共享面？ | 结论 |
|---|---|---|
| P1a-1 × P1a-2 | 无（runtime vs rollback） | 独立 |
| P1a-1 × P1a-3 | 无（runtime vs checkpoint） | 独立 |
| P1a-1 × P1a-4 | 默认无；若改 journal schema 则冲突 | 独立（附条件） |
| P1a-1 × P1a-5 | 无 | 独立 |
| P1a-2 × P1a-3 | 无 | 独立 |
| P1a-2 × P1a-4 | 无 | 独立 |
| P1a-2 × P1a-5 | 无 | 独立 |
| P1a-3 × P1a-4 | 无（checkpoint vs residue） | 独立 |
| P1a-3 × P1a-5 | 无 | 独立 |
| P1a-4 × P1a-5 | 无 | 独立 |
| P1a-* × P2a-1 | 模块14 vs 模块3 | 独立 |
| P1a-* × P4.1 | 模块14 vs 本支线目录 | 独立 |
| P2a-1 × P4.1 | 模块3 vs 本支线 | 独立 |

### 5.3 宽度声明

- **理论宽度基线 = 6**（P1a-1/P1a-4 串行），旁路 P3.1 另计；**实证「G8 不改 journal schema」通过后才扩到 7**。
- **建议实际宽度 = 5–6（实证后 7）**：按 F38/f28 owner 可用子代理与资源门（AGENTS §4.15/§4.16）动态决定；资源紧张时**减宽度、串行化，不删语义层**。
- **不得**以「方便」压平 P1 的 5 个机制叶或把 P2 的 UI/机制混为一个叶——它们共享组级契约但写面不同。

---

## 六、调度设计（共享面令牌表）

> **规则**：冲突一律「排程」，不因共享而砍点；同文件用串行令牌，不同文件用隔离。P0 不起 dev、不碰共享面。

| 令牌 | 共享面 | owner | URSL 权限 | 规则 |
|---|---|---|---|---|
| **T0** | `.trae/specs/ursl-undo-semantics/**` | URSL 组级 lead | 写 | P0 单写者；P4.1 只写 `contract/` 子目录，先取令牌 |
| **T1** | `modules/模块14_崔判官系统/{cui,evidence}/**` | F38 owner | **只读** | P1 在 F38 内串行；URSL 不得写；G1–G10 由其自排 |
| **T2** | `modules/模块3_控制面闸门/**` | f28 owner | 只读 | P2a-1/P2b 在 f28 令牌内写；不与他支线并写同文件 |
| **T3** | `modules/模块0_核适配层/**` | f28 owner（WP2） | 只读 | P2b-1 桥区段避让；与 f29 占位避让 |
| **T4** | cherry `src/renderer/src/**` | f28 H 组 + 集成叶 A 组 | **不写** | P2c/P5 只交片段；URL 不直写 |
| **T5** | `public/schema/**` | Geass + 人类 | **不写** | P4.2 仅经 s0601；未批准逐字节不变 |
| **T6** | `test_reports/ursl/**` | URSL 组级 lead | 写 | 每 WP 子目录；append-only；不覆盖历史。**P1/P2 执行叶只写自己的窄子目录**（`p1a-*/`、`p1b-*/`、`p2a-*/`、`p2b-*/`、`p2c-*/`）；F38 自有证据可同时落 `modules/模块14_崔判官系统/evidence/ursl/**`，双向链接 |
| **T7** | `.trae/documents/**` | URSL 组级 lead | 写 | 每变更一档；命名 `YYYYMMDD_模块N_...` |
| **T8** | F28/F38 既有锚点 | 各自 owner | 只读 | URSL 不改；只引用 |
| **T9** | 共享核 4096 / 桥 8770 | 全机 | **不碰** | P0 不启动；P2/P5 只用 offset 实例 |
| **T10** | `current-note.md` / S5 四锚 | 主线程/人类 | 不写 | 只读引用 |

> **T1 追认脚注（2026-11-05）**：人类 2026-11-05 追认 URSL 对模块14 `cui/core/runtime.py` 的 DR-F1/F2 两处最小修复写权（F38 owner 授权）；代码保留、不撤不改；**不扩大为 T1 全树可写**。见 `.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一、`.trae/documents/20261105_模块0_URSLGN004回修.md`。

**串行令牌补充**：

- 模块14：F38 内部按文件（runtime/rollback/checkpoint/residue/retention）切分；同文件后写不覆盖先写。
- 模块3：P2a-1 与 P2b-1..4 若落同一 `undo_semantics/` 文件，按「mapping → revert → unrevert → compact → fork」顺序令牌；能拆文件则拆文件。
- cherry：P2c 是唯一 UI 写者；P2b 不改 cherry；P5 若需新 UI，仍经 f28 H 组令牌。
- `public/`：P4.2 严格串行，未获 [V] 不进入 P5 签收。

---

## 七、委派树与组级语义层

### 7.1 委派树（角色标签，不是固定级数）

```
URSL 组级 lead（本支线；P0 规划 + 跨层契约 + 收据一致性 + 人类信号）
├─ P0 叶（同一写面，串行）：spec / topology / tasks / checklist / note
├─ G2 主线程 closeout（V-URSL-1 后；current-note 七字段 + 闭合登记；子代理只读）
├─ P1 组级 lead（F38 owner，子代理承载）
│  ├─ P1a-1 G1 持久化
│  ├─ P1a-2 G2+G4+G5 rollback
│  ├─ P1a-3 G7 DAG
│  ├─ P1a-4 G8 residue
│  ├─ P1a-5 G10 keep-set
│  └─ P1b-1 G9 → P1b-2 URSL-FC30
├─ P2 组级 lead（f28 owner，子代理承载）
│  ├─ P2a-1 编译器内核/映射；P2a-2 receipt 设计（依赖 P4.1）
│  ├─ P2b-1 → P2b-2 → P2b-3 → P2b-4（同语义文件串行；cherry 由 P2c 单写）
│  └─ P2c-1 → P2c-2（UI/幂等）
├─ P3 旁路（i18n owner，不进 URSL 判据）
├─ P3.2 DR lead（单叶；`restore` 面）
├─ P4 组级 lead（契约/Geass）
│  ├─ P4.1 → P4.2（public）
│  └─ P4.3（传输，[V]）
└─ P5 产品/人类（P5.1 UI 由 f28 lead 执行；P5.2/P5.3 主线程 + 人类）
```

### 7.2 组级语义层准入三问（逐层证据）

| 层 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| **URSL 组级 lead** | P0 五档 + U1–U12 + 收据契约 | 产 `UndoIntent/Plan/Receipt`；被 P1/P2/P5 消费 | 跨 F38/F28 的语义唯一性必须有人持有 | **建层（本支线）** |
| **P1 F38 lead** | G1–G10 + URSL-FC30 有独立判据 | 产 `cui.undo/1.0.0` + control；被 P2 消费 | 5 个机制叶同模块、同组包，必须组级 | **建层（子代理）** |
| **P2 f28 lead** | U3–U5/U7/U8/U11 + F28-C2..C6 | 产编译器内核/映射/双腿/redo/compact/fork/receipt；被 P5 消费 | 机制/桥/渲染同源 + cherry 单写面 | **建层（子代理）** |
| **P4 契约 lead** | U2/U12 + s0601 | 产模板/public；被 P2/P5 消费 | 契约边界与 public 闸门独立 | **建层（子代理）** |
| **P3.1 i18n** | 自身判据 | 无 URSL 接口 | 单叶、独立 | **不建层（直派）** |
| **P3.2 DR** | DR 判据 | 产证据；被 P5 引用 | 单叶 | **不建层（直派）** |

### 7.3 深度纪律

- 深度自定、不设上限；本图是当前估计，不是固定级数。P1/P2 可在自身范围内再拆叶（如 P1a-2 的 G2/G4/G5 子步骤、P2b 的能力分项）。
- 每加一层须过「闭包/接口/净收益」三问；无组级契约、无共享窗口的单 WP（P3.1/P3.2）才直派叶。
- **写面 owner 与拉起方**：P1 叶必须由 **F38 owner** 拉起（持模块14令牌）；P2 叶必须由 **f28 owner** 拉起（持模块3/0/cherry令牌）。URSL 组级 lead **不直接拉起写产品码的叶**，只拉起 P0/P4.1/复核/GN-004；若必须跨界拉起，先走 `cross-branch-coordination` 协同锚点 + 显式授权，否则门状态 `BLOCKED(need_human_decision)`（计划门，非执行 DTO）。
- 每级 `task_id` 由拉起方从 `task` 工具结果捕获并逐字上交；沿拉起链登记；续接用该节点 `task_id`。
- 子代理可在自身委派范围内自行发起并闭环 GN-004；不得越级宣称闭合；越级/人类裁决点返回闸门包。

---

## 八、逐点 brief（干净任务 + 隔离上下文 + 明确禁区）

### P0（本支线，已执行）

- **任务**：产出五档；术语单点；F1–F9 逐条登记；拓扑/令牌/波次/双通道计划。
- **禁区**：本会话不写产品码/public/cherry/F28/F38/S5 四锚；current-note 仅主线程 G2 写；不 git；不起 dev。
- **闭合**：U1 + GN-004 T1 + V-URSL-1。

### P1a-1（G1 持久化）

- **输入**：`cui/core/runtime.py` `_build_reverse`；journal/CAS 端口；F38 `_contract §14` 错误码。
- **产物**：reverse delta / before OID 持久化；fresh-process 撤销用例。
- **禁区**：不改 rollback/checkpoint/retention；不新建存储；不写 public。
- **闭合**：进程重启后撤销成功；无 `no_delta`；证据 `p1a-1/`。

### P1a-2（G2+G4+G5）

- **输入**：`cui/core/rollback.py`；`ScopePolicy.protected`；OID 表示。
- **产物**：protected 由 policy/adapter 注入；`coverage` 对 skipped 降级；OID 统一 `sha256:`。
- **禁区**：不改 runtime/checkpoint；不删 `is_protected` 的安全默认（只改为可注入）。
- **闭合**：eureka 文件可撤销 + `public/` 仍拒绝；全 skipped → `partial`；守卫/verify 不假阴性。

### P1a-3（G7 DAG）

- **输入**：`cui/core/checkpoint.py` `publish`；storage schema。
- **产物**：`branch_id` / `supersedes` / 多亲；旧分支保留；同 seq 异 root 保留（不抛掉）。
- **禁区**：不重写历史；不改 journal 链；不破坏 F38 既有 FC19。
- **闭合**：分叉撤销 + 重做用例；旧分支可查。

### P1a-4（G8 residue）

- **输入**：journal append；`Residual` DTO（spec §4.3）。
- **产物**：`cui/core/residue.py`（新）+ journal `kind=residual`；append-only；`disposition` 两类。
- **禁区**：不写 `OUT_OF_SCOPE` 到 coverage；不自动执行 `proposed_compensation`。
- **闭合**：外部副作用登记 + receipt 双字段；AUDIT 不被当失败。

### P1a-5（G10 keep-set）

- **输入**：`cui/core/retention.py`；receipt/open branch 标识。
- **产物**：keep-set 含 undo receipt/open branch；GC 后仍可 redo。
- **禁区**：不改保留策略默认值；不做无界扫描。
- **闭合**：GC 后 redo 用例；不误删旧分支。

### P1b-1（G9 control）

- **输入**：P1a-3/4 产物；`cui/api.py` 组合根。
- **产物**：`cui.control.undo/restore` + `cui.undo/1.0.0`；不新增核心语义。
- **禁区**：不在 core 里实现 URSL 语义；不绕组合根。
- **闭合**：API 级 undo/restore；contract 测试。

### P1b-2（URSL-FC30）

- **输入**：P1a/P1b-1 全部。
- **产物**：URSL-FC30（撤销底座）可机判；红先证；进程重启/崩溃窗口/skip 降级/DAG/keep-set 用例。
- **禁区**：不把 FC27 抗灾口径当撤销 UI 口径；不宣称 FC27 已实测。
- **闭合**：URSL-FC30 全绿 + 红先证两跑 + 器械自检。

### P2a-1（编译器内核 + 映射，**URSL 编译器单一 owner**）

- **输入**：F28 `capability_semantics` + `capability_matrix_frozen §五`；spec §3.2/§4。
- **产物**：`modules/模块3_控制面闸门/undo_semantics/`：`compiler.py`（τ/R/D(R)/comp/residual/supersede，纯函数）+ `mapping.py`（能力→kind/scope/mode/幂等类）。
- **禁区**：不另立能力名；不复制 F28 值；不写 cherry/public；不 import `cui.core`；不自建存储/回滚。
- **闭合**：τ 真值表 + R/D 性质测试 + 12 能力映射 + 幂等类矩阵；无第二套定义。

### P2a-2（receipt 设计）

- **输入**：spec §4.4；P4.1 模板（若已出）。
- **产物**：`test_reports/ursl/p2a-2/` 收据样例/字段说明（机器+人话）。
- **禁区**：不改产品码；不宣称 UI 已实现。
- **闭合**：字段覆盖 applied/conflict/skipped/residuals/out_of_scope/undecidable/verdict/new_ref/cognitive/redo_ref。

### P2b-1..4（f28 能力）

- **输入**：P1b-1 control；F28 现有 revert/unrevert/compact/fork 语义。
- **产物**：双腿 revert、redo、compact 重展开、fork abandoned、terminal tombstone restore；每条一个 receipt。
- **禁区**：不建第二套回滚；不改 F38 core；不写 cherry（UI 交 P2c）；无 tombstone 不猜。
- **闭合**：U5/U11 + F28-C2/C3/C4/C5 回填。

### P2c-1/2（UI/幂等）

- **输入**：P2a-2 + P2b + cherry f28 写面。
- **产物**：主入口上下文按钮 + 高级检查点/选区 + 收据面板；跨层幂等。
- **禁区**：URSL 不直写 cherry；由 f28 执行；i18n 只增 key（`messageMenubar.*` / `topics.*`；`eureka.*` 属 f26，需追加授权，不得默认跨支线写）。
- **闭合**：U3/U6/U7/U8/U11 + F28-C4/C5/C6。

### P3.1（i18n 旁路）

- **输入**：C8 PROPOSAL；i18n 文件。
- **产物**：canonicalizer + 一次性迁移 + 值零变更证明。
- **禁区**：**不得**写成撤销语义；不得进入 U1–U12；不得由 URSL 组级 lead 直接改他支线文件。
- **闭合**：`raw_bytes == canonicalize(parse(raw_bytes))`；红先证。

### P3.2（DR）

- **输入**：P1a-1；F38 FC27；C8 drill P1–P4。
- **产物**：`restore(checkpoint_ref)` 演练证据：目标 MD5、邻域/排除面、applied==affected、capability、tombstone、journal/ROOT、coverage。
- **禁区**：不得写成 `undo(intent)`；不得写成产品撤销验收；不碰 4096/8770。
- **闭合**：DR 自身判据 + 独立证据。
- **执行态（2026-11-05）**：4 场景（坏模型/崩溃掉电/torn tail/分支分叉）× 53 检查 PASS；证据 `test_reports/ursl/p3_2_dr_20261105/**`；发现并修复 DR-F1（空 preempt ≠ cancel）/ DR-F2（reverse_delta checkpoint seq 覆盖）于模块14 `cui/core/runtime.py`；RTO/SA=`null`，**FC27 未闭合**。

### P4.1/4.2/4.3（契约）

- **P4.1**：三层投影（值权威/结构权威/派生投影）；只钉结构，不复制值；模板落 `contract/`。
- **P4.2**：若需 public → s0601 + Geass + 人类；未批逐字节不变。
- **P4.3**：跨模块传输方案对比（in-process facade vs IPC/HTTP），[V] 裁决；不得先建通道。
- **禁区**：不直接编辑 public；不把 URSL 变成第二语义源。

### P5.1/5.2/5.3（体验）

- **P5.1**：全局历史/收据/重做/OUT_OF_SCOPE 醒目披露。
- **P5.2**：六场景人类活测（误输入→后悔→分叉→压缩→外部副作用→崩溃；崩溃=DR 附加观感，不计 undo 判据）；八场景机测 = 通道 B 全量；P5.2 人类六场景另作终验。
- **P5.3**：终验包 + [V]；不替代 GN-004。

### 8.1 证据双落点

- 主落点：`test_reports/ursl/<wp>/`。
- 第二落点：`note.md`（七字段 + 决策登记）或本目录对应锚点（append-only）。
- 代码/契约变更：`.trae/documents/YYYYMMDD_模块N_变更简述.md`（rules-6）。

---

## 九、接口表（跨界边）

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| F38 / 模块14 | `cui.control/1.1.0` + G9 undo/restore | 语义契约/收据要求；P1 验收 | 模块14（F38 写） | **严格接口边** |
| F28 / 模块3 | 能力键/幂等类/会话腿 | 映射/双腿/redo/compact/fork | 模块3（f28 写；令牌） | **严格接口边** |
| F28 / 模块0 | 桥端点 | 双腿 artifact 腿要求 | 模块0（f28 写；避让） | **接口边** |
| cherry | 呈现挂点 | 收据字段/交互要求（片段） | cherry（f28 写） | **弱边（只交片段）** |
| `public/` | schema 模板 | 条件暴露 | public（Geass/人类） | **强边（s0601）** |
| 模块6（U6 人机信号） | 人机信号 | 残留确认 2–4 选项 | 人机信号协议 | **接口边** |
| 模块3（U3 控制面闸门） | 控制面闸门 | 撤销触发前置 | 闸门 | **接口边** |
| GN-004 | 独立审查 | 四锚/证据/收据 | 无写面 | **审查边** |
| f30/f29 | i18n/命名链 | 只读 | i18n/命名链 | **弱边（P3.1 旁路）** |

---

## 十、P1–P5 可并行性判断（结论）

| 阶段 | 可并行 | 必须串行 | 理由 |
|---|---|---|---|
| **P0** | 无（单写者） | P0.1→P0.5→P0.6 | 同一目录、同一术语；并行会漂移 |
| **P1a** | **默认 3 叶并行**（P1a-2/3/5）+ **P1a-1/P1a-4 串行** | 同文件（rollback）合并；P1a-1→P1a-4（未实证 G8 不改 journal schema） | 推断不得用于拆分；实证通过后才 5 叶并行 |
| **P1b** | P1b-1 ∥ P3.2（P3.2 依赖 P1a-1） | P1b-1→P1b-2 | G9 组合根需全部机制；URSL-FC30 覆盖全 |
| **P2a** | P2a-1（需 H-2 落位已裁）∥ P2a-2（需 P4.1） | P4.1→P2a-2；H-2→P2a-1 | 收据模板是设计输入；落位未裁则 P2a-1 BLOCKED |
| **P2b** | 机制语义与 UI 设计可并行 | P2b-1→2→3→4（同语义文件）；P2b→P2c | 同文件串行；cherry 只由 P2c 写 |
| **P2c** | 可与 P4.3 并行（不同写面） | P2c-1→P2c-2 | UI 接线在幂等前 |
| **P3** | **P3.1 全程并行（旁路）** | P3.2 在 P1a-1 后 | i18n 独立；DR 依赖持久化 |
| **P4** | P4.1 可与 P1/P2 并行；P4.3 可与 P2c 并行 | P4.1→P4.2（public）；P4.1→P4.3（[V]） | public 严格闸门；传输是架构分叉 |
| **P5** | 无 | P5.1→P5.2→P5.3 | 体验/人测/签收链条 |

**一句话**：P1 先解锁底座；P2a/P4.1/P3.1 可在 P1 期间并行；P2b/P3.2 等底座 API；P5 严格最后。

---

## 十一、首波派发建议（V-URSL-1 后）

### 11.1 首波（保守 6 叶，主干；P3.1 另计旁路）

| 波 | 叶 | 拉起方 | 组级包 / owner | 说明 |
|---|---|---|---|---|
| W1 | P1a-1 G1 | P1 组 lead | `cui.undo/1.0.0` 持久化包 / F38 | 模块14 runtime |
| W1 | P1a-2 G2+G4+G5 | P1 组 lead | rollback 加固包 / F38 | 同文件合并 |
| W1 | P1a-3 G7 | P1 组 lead | DAG 包 / F38 | checkpoint |
| W1（串行） | P1a-4 G8（在 P1a-1 后） | P1 组 lead | residue 包 / F38 | 新模块；未实证 G8 不改 journal schema 时不得与 P1a-1 并行 |
| W1 | P1a-5 G10 | P1 组 lead | keep-set 包 / F38 | retention |
| W1 | P2a-1 编译器内核+映射 | P2 组 lead | 编译器/映射包 / F28 | 模块3；消费 P0 + F28 冻结矩阵；**须 H-2 落位已裁（并入 V-URSL-1）**，否则 `BLOCKED(compiler_location)` |
| W1 | P4.1 契约模板 | P4 组 lead | 契约模板包 / URSL+P4 | 本支线 `contract/` |
| （W1） | P3.1 i18n | 他支线 owner | 旁路包 / f30/f29 | **不计 URSL 主干**；不占 URSL 子代理预算 |

### 11.2 第二波

- P1b-1 G9（依赖 P1a-3/4）→ P1b-2 URSL-FC30（依赖全部；**P1b-2 在第三波**）。
- P2a-2 receipt 设计（依赖 P4.1）。
- P3.2 DR 演练（依赖 P1a-1 + FC27）。
- P4.3 传输方案（依赖 P4.1；[V] 前只出对比，不建通道）。

### 11.3 第三/四/五波

- 第三波：P2b-1→2→3→4（f28 串行）+ P4.2 准备。
- 第四波：P2c-1→P2c-2 + P4.2（若批准）。
- 第五波：P5.1→P5.2→P5.3。

### 11.4 首波资源与门

- **资源门**：起子代理前检查 avail ≥6144MB；单次测试 ≤5min；无窗；不碰共享核/桥。
- **必过门**：V-URSL-1（P0 冻结）+ P1 的 F38 写面令牌 + P2 的 f28 令牌；缺一即 `BLOCKED`。
- **失败回退**：每叶回到 P0 契约（不改产品码）；P1 失败回到 F38 现状；P2 失败回到 F28 现状；不得自建第二套。

---

## 十二、树级自检（A–G）

| # | 自检 | 结论 |
|---|---|---|
| A | 每个 WP 有独立闭合判据？ | 是（§三；P3.1/P3.2 为旁路自有判据） |
| B | 每个判据有承载 WP？ | 是（U1–U12 ↔ 点；P3 不计 URSL 判据） |
| C | 每个共享面有令牌？ | 是（§六 T0–T10） |
| D | 每个依赖有方向、无环？ | 是（§四：P0→P1/P2/P4；P1→P2；P2/P3/P4→P5） |
| E | 每个点有回退？ | 是（§八 + §十一.4） |
| F | 组级语义层有证据？ | 是（§七.2：P1/P2/P4 均 ≥2 叶共享组包/写面） |
| G | 无固定级数/无压平？ | 是（§七.3：深度自定；P3.1/P3.2 单叶直派） |

---

## 十三、假设清单（推断项不得用于合并/拆分）

### 13.1 已验证

- F38 `cui.core` 模块存在且 `rollback.execute` / `checkpoint.publish` 可用（只读核对）。
- `rollback` 的 `coverage = "partial" if conflict else "complete"` **忽略 skipped**（G4 实证）。
- `checkpoint.publish` 只有 `parent_root` 单亲（G7 实证）。
- F28 能力矩阵/幂等键已冻结（`capability_matrix_frozen.md §五`）。
- F1–F9 人类裁决已回灌（推演 §十一）。

### 13.2 推断（不得用于合并/拆分，须执行期取证）

- G8 residue 可在**不改 `journal.py` schema** 的前提下通过通用 append 实现（否则 P1a-1/P1a-4 串行）。
- `cui.control/1.1.0` 可扩展 undo/restore 而不破 F38 现有六方法契约。
- URSL 编译器可落模块3且不 import `cui.core`（经 control 端口）。
- cherry f28 H 组文件足以承载收据面板（无需新写面）——**未验证**；若需新组件文件，超出 AGENTS §4.2.1 逐文件授权，必须走追加授权/人类裁决，不得默认新建。
- 跨会话/共享面审批可直接复用 F38/TSL capability（无需新治理通道）——**未验证**；若需新通道，走 V-URSL-3/TSL。
- **ACCEPT-RISK（P1-6，2026-11-05）**：**plan 必须来自受信 P2a 编译器**；transport/DTO 只校验结构（legs 覆盖/不相交、字段形状），**不校验路径语义身份**。raw plan 显式把 session 对象放进 `artifact`+`reversible` 属未受信输入，产品路径不使用；不新增编译器/签名机制。证据：`test_reports/ursl/gn004_fix_20261105/ACCEPT_RISK.md` + `accepted_risk_probe.py`。

---

## 十四、重开条件

| 触发 | 动作 |
|---|---|
| V-URSL-1 未批 / 裁决变化 | 冻结 P1；重评 U1–U12 |
| F38 V1/V1.2 范围变化 | 重评 P1a 叶与 P1b 依赖 |
| F28 I4/令牌变化 | 重评 P2a/P2b 与 P4 |
| `OUT_OF_SCOPE` 白名单变化 | 重评 U4/U7 与八场景 |
| 跨模块传输裁决变化 | 重评 P4.3 与 P2c |
| 发现需自建机制 | **阻断**；回 UM-1/UM-3 |
| 资源不足（avail <6144） | 减宽/串行化；**不删语义层** |
| 共享面冲突 | 走 `cross-branch-coordination`；不私了 |

---

## 十五、交接状态（三段）

- **(1) 工程过程**：读推演 §十一 + F28/F38 + 模块14 代码 → 抽 G1–G10/U1–U6 → 定 P0–P5 → 画工作图/冲突图/MIS → 定令牌与首波。
- **(2) 交接状态**：**P0 规划面完成候选**；拓扑齐备；P1–P5 未开工。三值 = `未闭合`。
- **(3) 最终结果**：本文件 + spec/tasks/checklist/note；本会话未写产品码/public/cherry/F28/F38/S5 四锚；current-note 中的 URSL 状态块（mtime 23:52）归属待主线程确认；未起 dev、未碰共享面、未 git。

---

## 十六、执行注记（append-only；P2a-1，2026-11-05）

- **WP**：P2a-1（W1-P2a），落位 `modules/模块3_控制面闸门/undo_semantics/`（H-2 已裁）。
- **实际结构**：`dto.py`（DTO + 输入视图）/ `mapping.py`（12 能力映射 + fail-closed）/ `compiler.py`（τ/R/D(R)/X/legs/plan）/ `receipt.py`（verdict 唯一计算点）/ `residue.py`（append-only 账本）；测试 5 文件。
- **写面**：模块3 `undo_semantics/**` + 本批测试 + URSL 四锚 + `.trae/documents/` + `test_reports/ursl/p2a_compiler_20261104/`；未触 T1（F38）/T3（模块0）/T4（cherry）/T5（public）/T9（共享核桥）/T10（current-note）。
- **拓扑复核**：P2a-1 为单叶、无组级下游产物、无共享装置窗口；不建中层语义层（符合 §七.2 准入）。
- **状态**：实现 + 本叶自测 `已闭合`（本叶范围）；P2a-1 整体与 U3/U4/U11 `未闭合`（待独立 GN-004 / 上级复核）。
- **残余**：真实 F38 DAG（P1a-3）/ F38 capability_id（P1b-1）/ `cui.undo/1.0.0` 传输（V-URSL-3）/ 执行期 verify 与守卫（P1/P2b）/ cognitive refs 自动推导（P2b-3/4）。

























---

## 十七、P0 修复 + 单编译器重构执行注记（append-only，2026-11-05）

- **组级 lead**：本批由 URSL 组级 lead 内联执行（未拉起子叶；无下级 `task_id`）。
- **拓扑**：P2a 编译器（模块3）为唯一语义 owner；F38（模块14）为唯一执行器；组合根 `undo_semantics/orchestrator.py` 只注入 `PlanExecutor`，不 import F38。
- **调用链**：`intent → compile_intent/compile_recovery → ExecutionRequest → ControlServer.undo/recovery → ExecutionResult → apply_plan_result/apply_recovery_result → Receipt`。
- **写面**：模块3 `undo_semantics/**`、模块14 `cui/**`（api/cli/core/runtime/residual/retention/checkpoint）、两侧测试、URSL 四锚、F38 四锚、`.trae/documents/`、`test_reports/ursl/p0_repair_20261104/**`。未改 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享面；未 git。
- **拓扑复核**：本批是跨模块修复，P2a/F38 两侧写面不同、无并行写同一文件；组级 lead 持有跨层契约与收口。未建立中层语义层（无 ≥2 叶共享组级产物）。
- **失败回退**：P2a 侧回退到 P2a-1 原内核；F38 侧回退到 G1–G10 执行态；不得恢复 `api.undo` 第二编译器。
- **状态**：**未闭合**；交主线程再拉 GN-004 T2。

---

## 十八、P4.1 契约扩展执行注记（append-only，2026-11-05）

- **WP**：P4.1（W1-P4a 追加批），写面 = 本支线 `contract/**` + `test_reports/ursl/p4_1_contracts_20261104/**` + URSL 四锚/note + `.trae/documents/`。
- **拓扑**：单叶、无下级子代理（未拉起 subagent；无下级 `task_id`）；无组级下游产物、无共享装置窗口，不建中层语义层（符合 §七.2 准入）。
- **变更面**：新增 `blocked_outcome` / `recovery_intent` / `recovery_receipt` / `retention` 四个 schema；`undo_intent` 增 `policy.priority`；`undo_receipt` 按 DTO 事实不加 `preempted`/`superseded_by_recovery`；validator 10 schema + 29 新 fixtures。
- **边界**：未写 `public/`（T5）、模块3（T2）、模块14（T1）、模块0（T3）、cherry（T4）、`current-note.md`/S5 四锚（T10）；未起 dev、未碰共享核/桥（T9）、未 git。
- **状态**：P4.1 扩展模板 + 校验 = **已完成（执行态，待上级验收）**；U2 / public / U1–U12 = **未闭合/未触发**。
- **残余**：A-GAP-1..6（见 checklist §14.4）；V-URSL-2 / V-URSL-3 未裁。

---

## 十九、单写锁 / 默认阻塞 / 抢占执行注记（append-only，2026-11-05）

- **WP**：URSL 单写锁叶；写面 = 模块14 `cui/**`、模块3 `undo_semantics/**`、F38/URSL 四锚、`test_reports/ursl/lock_20261104/**`、`.trae/documents/`。
- **拓扑**：单叶、无下级子代理；无组级共享产物、无共享装置窗口，不建中层语义层（符合 §七.2 准入）。
- **锁层级**：`cui/lock.py`（composition，OS/文件锁）→ `cui/core/lock.py`（core 契约 re-export）→ `WorkspaceRuntime`（写会话 + op 帧）→ `ControlServer`（默认阻塞/preempt）。core 只依赖 re-export，`check_imports` 四零保持。
- **取消安全点**：`RollbackExecutor` 每条路径前、`_execute_plan` marker 发布前；原子写 + verify 中间不检查。
- **边界**：未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；不自报 `task_id`。
- **失败回退**：`enable_write_lock=False` / `TrackARuntime(acquire_lock=False)` 退回单实例约束；产品入口保持不暴露。
- **状态**：本批执行态完成；URSL 整体 **未闭合**（待独立 GN-004）。

---

## 二十、T2 阻断回修执行注记（append-only，2026-11-05）

- **WP**：T2 阻断回修叶；写面 = 模块3 `undo_semantics/**`、模块14 `cui/**`、URSL `contract/**`、URSL/F38 锚点、`test_reports/ursl/t2_repair_20261104/**`、`.trae/documents/`。
- **拓扑**：单叶、无下级子代理；无组级共享产物、无共享写面/装置窗口，不建中层语义层。
- **变更面**：取消收据链（DTO/receipt/schema）、validator 回写、residue 窗口、restore skipped、priority envelope、RTO/SA null、retention OR、P2 建议项。
- **边界**：未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；不自报 `task_id`。
- **状态**：本批执行态完成；URSL 整体 **未闭合**（待主线程再拉 GN-004 T2）。

---

## 二十一、T2-R3 回修批执行注记（append-only，2026-11-05）

- **WP**：T2-R3 回修批叶；写面 = 模块3 `undo_semantics/**` + `test_undo_semantics_*.py`、URSL `contract/**`、URSL/F38 四锚 + note、`test_reports/ursl/t2r4_repair_20261104/**`、`.trae/documents/`。
- **拓扑**：单叶、无下级子代理；无组级共享产物、无共享写面/装置窗口，不建中层语义层。
- **变更面**：`confirm_receipt` fail-closed（cancelled/preempted/coverage/leg 证据）、verify 失败 residual 持久化、schema 投影反例、P1 文档状态/§13 交叉引用、P2 一致性（15 reason / bool 默认 false / write_locked 正样例 / 42 命令）。
- **边界**：未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；不自报 `task_id`。
- **状态**：本批执行态完成；URSL 整体 **未闭合**（待主线程再拉 GN-004 T2-R4 复审轮）。

---

## 二十二、T2-R5 终修批执行注记（append-only，2026-11-05）

- **WP**：T2-R5 终修批叶；写面 = 模块3 `undo_semantics/**` + `test_undo_semantics_*.py`、URSL `contract/**`、URSL/F38 四锚 + note、`test_reports/ursl/t2r5_repair_20261104/**`、`.trae/documents/`。
- **拓扑**：单叶、无下级子代理；无组级共享产物、无共享写面/装置窗口，不建中层语义层。
- **变更面**：P1-1 `status=partial` 持久化为 `coverage=partial`（confirm fail-closed）；P1-2 `preempted` 审计属性 + `coverage∈{partial,undecidable}` partial 证据三处同源；schema complete/partial 分支对齐 + 3 个 fixture；文档 P2（重复 `## 十六`、T2-R3/T2-R4 措辞、§13.5→§4.3、§13.1 被抢占的 recovery）。
- **边界**：未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；不自报 `task_id`。
- **状态**：本批执行态完成；URSL 整体 **未闭合**（待主线程做最终 GN-004 确认与 G2）。

---

## 二十三、P2b + V-URSL-3 执行注记（append-only，2026-11-05）

- **WP**：P2b-1..4 + V-URSL-3（V-URSL-3 人类裁 C 混合）。组级 lead 由 URSL 组级持有；独立复核下拉 3 叶（task_id 逐字见 `test_reports/ursl/p2b_20261105/SUMMARY.md`）。
- **拓扑**：P2b 语义（模块3 编译器/收据）与 F38 双腿（模块14）写面不同；传输为模块3 新文件。3 个复核叶只写各自 `leaf_v*/` 证据目录，无共享写面；不建中层语义层（组级 lead 直接持有收口）。
- **写面**：模块3 `undo_semantics/{dto,compiler,receipt,transport,__init__}.py` + 模块3 测试；模块14 `cui/{api,session_leg}.py` + 测试；URSL/F38 四锚 + note；`test_reports/ursl/p2b_20261105/**`；`.trae/documents/20261105_模块0_URSLP2b映射与混合传输.md`。
- **边界**：未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；未自报 `task_id`。
- **失败回退**：删除 `transport.py`/`session_leg.py` 并停止注入 session executor；`session_ops` 仅存于 `meta`，可无副作用移除；回退到 P2a/F38 P0 执行态。
- **状态**：本批执行态完成；P2b/V-URSL-3/URSL 整体 **未闭合**（待主线程 GN-004 + G2）。

---

## 二十四、P2c 一等撤销 UI 执行注记（append-only，2026-11-05）

- **WP**：P2c-1（W4-P2c）UI 入口 + 收据面板。写面 = cherry f28 H 组（`MessageMenubar.tsx` / `useMessageOperations.ts` / `messageMenubar.*` i18n）+ 本批 browser 测试 + `test_reports/ursl/p2c_ui_20261105/**`。
- **拓扑**：单叶、无下级子代理（主线程内联；无下级 `task_id`）；收据面板内联于 `MessageMenubar.tsx`，未新建产品组件文件；无组级下游产物、无共享装置窗口，不建中层语义层。
- **接线边界**：渲染层只构造 `UndoIntent`/`RecoveryIntent` 并 POST 桥路径；`toUrslReceiptView` 只做字段投影，不重算 verdict；无第二编译器/无回滚。
- **未闭合 / 闸门**：桥缺 `/undo` `/recovery` 端点（G-P2C-1）；`vitest.config.ts` browser include 未登记（G-P2C-2，A 组集成叶）；live MDLT 前置 BLOCKED。
- **失败回退**：删除撤销/重做/恢复菜单项、收据 Modal、`useUrslUndoActions` 与 helper；回退到 f28 WP3 现状（revert/compact/fork）。
- **状态**：本批执行态完成；P2c/URSL 整体 **未闭合**（待桥端点 + GN-004 + G2）。

---

## 二十五、T2-R6 回修批执行注记（append-only，2026-11-05）

- **WP**：T2-R6 回修叶；写面 = 模块3 `undo_semantics/dto.py` + `test_undo_semantics_p2b.py`、模块14 `cui/api.py` + `tests/test_cui_ursl_p2b.py`、URSL/F38 四锚 + note、`test_reports/ursl/t2r6_fix_20261105/**`、`test_reports/ursl/p2b_20261105/{SUMMARY.md,leaf_v2_transport/commands.txt}`、f28 i18n 证据、`.trae/documents/`。
- **拓扑**：单叶、无下级子代理；无组级共享产物、无共享写面/装置窗口，不建中层语义层。
- **变更面**：`_plan_paths` 去回落 + 入口 legs 校验（missing/extra/overlap → blocked）；`RecoveryPlan` legs 对称不变量；证据计数与 i18n TS5102 说明。
- **边界**：未写 `public/`、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；不自报 `task_id`。
- **失败回退**：撤回 `_plan_legs_violation` 与入口两处调用、`_plan_paths` 恢复声明式读取、`RecoveryPlan` 断言与新增测试；证据/文档按 rules-6 回退。
- **状态**：本批执行态完成；URSL 整体 **未闭合**（待主线程最终确认与 G2）。

---

## 二十六、W4-URSL 静态实现执行注记（append-only，2026-11-08）

- **WP**：W4-URSL（U2–U12 静态实现 / 证据）。组级 lead **内联执行**（未拉起子叶；无下级 `task_id`），未超过「最多 2 叶」上限；无组级共享窗口，不建中层语义层（符合 §七.2 准入）。
- **拓扑**：单叶内联；写面 = 模块3 `undo_semantics/{state,bridge,__init__}.py` + `test_reports/ursl/w4_20261108/**` + `.trae/documents/` + URSL 四锚/note/ledger。
- **新增静态内核**：`state.py`（状态机 + append-only `ReceiptIndex`）；`bridge.py`（P2c 路由内核 `/api/session/<sid>/undo|recovery` + 失败隔离）。
- **边界**：未写 `public/`、模块0、模块14、cherry、`current-note.md`、`DECISION_SHEET.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git；未自报 `task_id`。
- **失败回退**：删除 `state.py` / `bridge.py` 与 `__init__` 对应导出，回到 P2a/P2b 现状；s0601 patch 文本删除即可，public 未变。
- **BLOCKED**：F38 `_contract` 登记（F38 owner）；public `sa` PATCH（V-URSL-2 + Geass + 人类）；module0 桥注册（f28 WP2；模块0 不 import 模块3）；session 腿真实执行器（f28 C3/C4）；live。
- **状态**：本批静态实现 + 证据 = 已完成（执行态）；URSL 整体 **未闭合**。

