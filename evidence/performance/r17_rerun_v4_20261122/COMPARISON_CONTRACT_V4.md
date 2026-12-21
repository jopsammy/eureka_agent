# COMPARISON_CONTRACT_V4 — R17 root-stop vs P5 child-stop（R17-RERUN-V4）

> 状态：**冻结前草案（group lead 冻结基线 v4）**
> 作用：冻结「什么能比、什么不能比、比到什么程度算成立」。任何结论必须逐条引用本契约编号。
> 写面：本文件位于 `test_reports/r17_rerun_v4_20261122/**`（测试域）。不改产品 / public / current-note / dev-77 / 共享面 / Cherry。
> 前置：真实指针 gate 通过（见 §2）。gate 未过 → 本契约不进入采样。

---

## 0. 术语与实例

| 记号 | 含义 |
|---|---|
| R17 | root-stop 臂：被测动作 = composer **pause（停止全部）**；target = **root** session；oracle = **root** terminal / DOM flip |
| P5 | child-stop 臂：被测动作 = 集群 terminate **confirm**；target = **busy child** session；oracle = **child** terminal / DOM flip |
| R17-hist | 历史 R17 root-stop 样本（同 target / 同 click 语义 / 同 oracle） |
| P5-canon | P5 canonical 历史样本（来源 `test_reports/f701a/p5_20261121_final/**`，dev-77 dedicated stack） |
| P5-ss | P5 **same-stack** 样本：本 V4 在 offset-70 栈上用 `stop_pilot_r17.py --mode child-stop` 采得 |
| 真实指针 | CDP `Input.dispatchMouseEvent`：`mouseMoved → mousePressed(left,clickCount=1) → mouseReleased(left,clickCount=1)`，坐标取元素 rect 中心；DOM `element.click()` **不算** |

---

## 1. Scope 对照（不可直接等值）

| 维度 | R17 root-stop | P5 child-stop |
|---|---|---|
| target | root session | busy child session |
| 动作控件 | composer pause（`svg.lucide-circle-pause`） | cluster terminate action + confirm |
| oracle | root terminal + root DOM flip | child terminal + child DOM flip |
| 语义 | 停止全部（stop-all） | 停止单个后代（stop-one） |
| 计时口径 | `t_stop` = 真实指针 pointerdown trusted 时刻 → `t_ui` = target DOM flip | 同左，但 target = child，`t_action` 取 trusted click |

**冻结判定**：R17 与 P5 **不是等值量**，只作 **scope 对照**。任何「R17 == P5」的等值陈述一律无效。
**跨 target 不判回归**：R17 与 P5 的 D_total 差异不构成任一方的回归证据。

---

## 2. REAL-POINTER-P0 gate（采样前强制）

- 3 次 smoke：真实指针点 root pause。
- 每次必须产出 `action_proof`：`pointer_mode=real`、`trusted_n>=2`、`hit_target=true`、`top_tag`、`rect`、`t_action`（来自 trusted click / pointerdown）。
- 通过条件：`isTrusted` 成立 + 顶元素命中 pause（`hit.inAnchor=true`）+ 内核 abort/terminal 或 root 状态证据；**至少 2/3 成立**。
- 未过 → `BLOCKED(real_pointer_gate)`，**不跑 n≥21 采样**。
- DOM click 只能作为对照臂（`pointer_mode=dom_click`、`counts_for_user_path=false`），**不得进 KPI**。

---

## 3. 允许的比较（三组，且仅三组）

| # | 比较 | 条件 | 判读 |
|---|---|---|---|
| C1 | **R17(V4) vs R17-hist** | 同 target(root) / 同 click(pause, real pointer) / 同 oracle(root terminal+DOM) | 同量可比；用于确认 V4 器械未改变 R17 语义 |
| C2 | **P5-canon(dev77) vs P5-ss(dev70)** | 同 child-stop 语义 / 同 confirm real pointer / 同 child terminal+DOM oracle | 同量可比；栈不同，容差见 §4 |
| C3 | 公共分解 `A_main / B_render / D_commit / D_DOM` | **只在同 target 内**比（R17 内或 P5 内） | 跨 target 比较作废 |

**禁止**：
- R17 × P5 直接等值 / 直接比值作为回归或改进结论；
- 把 root-stop 样本并入 P5 分布（P5 判据的 `<300ms` 门只属于 child-stop）；
- 用 DOM-click 结果进入任何 KPI 比较。

---

## 4. 容差与判读阈值（冻结）

| 项 | 规则 |
|---|---|
| C2 同量容差 | 允许差 = `max(±50ms, ±20%)` **取宽者**（相对各自 p50） |
| root/child 量级 | root D_total 预期为该栈上 child 的 **>2×**（scope 差异的表现）；若 **<1.2×** → 先查 **target/oracle 混淆**（是否把 child 样本记成 root，或 oracle 取错对象），**不得**据此判回归 |
| identity | 每样本 `identity` 误差 **≤2ms**（同一事件在两证据源的时刻差）；超限即该样本 `UNDECIDABLE` |
| 样本量 | 每组 **n≥21**；`n<21` → `BLOCKED` / `UNDECIDABLE`，**不判 PASS/FAIL** |
| R17 阈值 | root-stop **不设** `<300ms` 门；只报 D_total 分布（p50/p95/min/max/mean，nearest-rank） |
| P5 阈值 | child-stop 沿用 canonical 判据（p50/p95 <300ms）；只在 P5 同 target 内使用 |

---

## 5. 样本有效性定义（冻结，逐字段）

一个样本 `valid` 当且仅当：

```text
verdict == "PASS"
and pointer_mode == "real"
and dom_click_used is False
and trusted_n >= 2
and hit.inAnchor is True
and t_stop_from_trusted is True
and terminal_count == 1
and D_total is not None
and (R17: max_node >= 10)      # child-stop: 控制臂不需 >=10 代表门，但仍需 target 唯一 terminal
and identity_ms <= 2
```

无效分类（冻结，不得新增未登记类）：
`invalid(wall_artifact)` / `invalid(dom_flip_missing)` / `invalid(cdp_unstable)` / `invalid(gate_not_reached)` / `invalid(other:<raw>)` / `invalid(identity_exceeded)` / `invalid(pointer_not_real)`。

---

## 6. 四值（冻结，不得压扁）

| 值 | 条件 |
|---|---|
| `PASS` | 前置 + 器械自检成立，且该组 valid_n≥21 并满足该组阈值口径 |
| `FAIL` | 器械自检成立，某逐环判据确实不满足（且样本量足够判） |
| `BLOCKED` | 前置 / 资源 / 实例 / 真实指针 gate 不满足，未进入被测路径 |
| `UNDECIDABLE` | 观测未发生 / 器械自检不成立 / valid_n<21 且预算耗尽 / 判据冲突 |

`STALL` / `TIMEOUT` 是过程态，最终归四值之一，不得新增第五值。适配器 rc 不作产品结论。

---

## 7. 证据与独立性

- 每组样本 run-scoped 唯一目录：`runs/<batch>/<case_id>/`；禁固定文件名跨 run 覆盖。
- 正式执行唯一入口：`test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate hard` + 注册 manifest）。
- 比较结论由**独立比较叶**复核原始 samples / identity / scope 后给出；**执行者不自审**。
- 红先证：本轮新增/修改判据必须两跑制（RED 反事实 AssertionError + GREEN 正向通过）。

---

## 8. 本轮结论边界

- 只回答：R17(V4) 在真实指针下 D_total 分布；P5 same-stack 在真实指针下 D_total 分布；三组允许比较的结论。
- 不回答：产品性能回归定论、F701-a 声明、全局闭合、人类活测结论。
- `BLOCKED(instance_cdp_unstable)`（V3 已实证的 DevTools-HTTP wedge）复现时：停手报告，不做盲目重启；fresh-profile 清洁室需人类显式授权（旧 profile 只归档不删除）。
