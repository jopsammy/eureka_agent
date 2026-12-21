# GB-M1 映射增量 · brief（m1_brief.md）

> **WP**：GB-M1（f24-golden-baseline · 映射增量口径 + S5 新语义条目）
> **日期**：2026-11-07（+08:00）
> **状态**：**M1 本叶静态闭合候选**；**不宣称 M2 / GB1 / 黄金基线整体闭合**。
> **写面**：`.trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md` + 本文件 + `test_reports/f24gb/m1/**`。未写四锚、current-note、public、产品代码、rules。
> **测试声明**：本叶**未跑 live / 产品测试 / dev 实例**；仅运行 1 个静态审计脚本（经 F40 适配器）。

---

## 一、交付物

| # | 产物 | 路径 |
|---|---|---|
| 1 | 映射增量（append-only） | `.trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md` |
| 2 | 本 brief | `.trae/specs/f24-golden-baseline/ledger/m1_brief.md` |
| 3 | 计数/哈希断言 | `test_reports/f24gb/m1/counts.json` |
| 4 | 静态审计器 | `test_reports/f24gb/m1/audit_delta.py` |
| 5 | 适配器证据 | `test_reports/f24gb/m1/evidence/gb_m1_r3/**` |

---

## 二、增量条目数

| 来源域 | 条目数 | id 前缀 | 已实现 / 待实现 / 仅规划 |
|---|---:|---|---|
| f39 终止 / run / turn | 8 | `S5-F39-` | 4 / 4 / 0 |
| URSL undo / recovery | 8 | `S5-URSL-` | 6 / 2 / 0 |
| f28 幂等 | 4 | `S5-F28-` | 3 / 1 / 0 |
| f34 guard | 5 | `S5-F34-` | 5 / 0 / 0 |
| f37 HSG | 6 | `S5-F37-` | 5 / 1 / 0 |
| f38 红队新语义 | 6 | `S5-F38-` | 4 / 0 / 2 |
| **合计** | **37** | — | **27 / 8 / 2** |

- **类型分布**：语义 31 / 坑 0 / 动作 6。
- **通道分布**：A 2 / B 0 / A+B 35。
- **重复 id**：0；**空字段**：0；**未知前缀**：0。
- **f24 §8.1 `IDEM-CAP-01`**：已在 f24 表内，**不重复登记**；本节 `S5-F28-01` 以引用方式承接。

---

## 三、来源计数与 f24 基线差异

| 项 | f24 基线（只读） | 本增量 | 差异 |
|---|---|---|---|
| 表侧条目 | 153（语义 21 / 坑 61 / 动作 71） | +37（语义 31 / 坑 0 / 动作 6） | **新增 37，不覆写 153** |
| 行为类条目 | 136（B 87 + A+B 49） | +35 行为类（A+B），+2 纯 A | **行为类增量 35；不改 136 冻结值** |
| 通道分布 | A 17 / B 87 / A+B 49 | A 2 / B 0 / A+B 35 | **仅增量统计；f24 分布不变** |
| 设计面覆盖 | 136/136 | 不重算（GB-B1/B2 职责） | **本叶不改覆盖数字** |
| 执行面覆盖 | 28/136（15 + 13 partial） | 不重算（GB-B2 职责） | **本叶不改覆盖数字** |
| f24 主表 SHA-256 | `5D26E63D...4B0A` | 首部登记同值 | **一致；不一致即 BLOCKED** |

> **append-only 声明**：本增量未改写 f24 `semantic_map.md` 的任何条目、计数或冻结口径；f24 文件字节未变（哈希断言通过）。

---

## 四、未标注开放项

**未标注开放项 = `[]`（0 条）**。

- 37/37 条目的 `未归因` 列 = `无`。
- 37/37 条目的 `来源证据` / `消费者` / `owner` / `状态` 均非空。
- 无「存疑但未登记」项。

### 显式未闭合（已标注，不属未标注开放项）

| 状态 | 条目 | 说明 |
|---|---|---|
| 待实现 | `S5-F39-01/02/03/04` | f39 终止聚合 / activity-scoped / affected-cascade / root 主链；W0 契约草案已交付，W1 未开工 |
| 待实现 | `S5-URSL-05` | 双腿单收据（P2b 未完成） |
| 待实现 | `S5-URSL-08` | 保留/redo/compact/fork/terminal 对称（P2b/P3 未完成） |
| 待实现 | `S5-F28-03` | 跨层幂等：新码 28770 PASS，8770 部署面仍旧码 |
| 待实现 | `S5-F37-05` | 信任锚 / 回滚纪元 / 证据依赖失效 |
| 仅规划 | `S5-F38-03` | RT-H0–H3 回归 case 已定义；external oracle 未接线，live 执行未开展 |
| 仅规划 | `S5-F38-04` | RT-NEW-01..05 已定义；live 执行未开展 |

> 上述 10 条是**显式状态**，不是未归因、不是沉默搁置。它们不阻断「映射增量补全」，但阻断「对应机制已在产品面闭合」的宣称。

### 口径差登记（已标注，D-T5 候选）

- f39 `spec.md` 头部 = **未实现、未闭合**；2026-11-07 run-state 线 T10/T11/T13 B/root/LIVE-1/2/3 已经 F40 适配器 PASS（T11 当前子集因 D-T3 fixture 为 `UNDECIDABLE`）。本增量按条目分别记 `待实现`（终止主链）与 `已实现`（run/turn 投影链），不据此宣称 f39 支线闭合。该差异属 **stale/契约漂移候选（D-T5）**，须 GB-B2/GB-RT2 复跑时复核。

---

## 五、f24 主表 SHA-256

```
5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A
```

- 文件：`.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`
- 已登记于 `semantic_map.delta.md` 首部；`counts.json.f24_main_table.match = true`。
- 任一变化 ⇒ 本增量 `BLOCKED`（GB-I4 / C-GB-5）。

---

## 六、复算命令

```powershell
# 1) f24 主表哈希（只读断言）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 2) 静态审计（正式执行经 F40 适配器；已执行，PASS）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/m1/audit_delta.py --case-id gb_m1_delta --evidence-dir test_reports/f24gb/m1/evidence/gb_m1_r3 --case-timeout-s 120 --whole-timeout-s 120

# 3) 单条复算
python test_reports/f24gb/m1/audit_delta.py --id S5-F39-01

# 4) 计数复核（PowerShell）
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md" -Pattern '^\| S5-').Count
```

**本次执行结果**：适配器 `exit_code=0`、`PASS=1`、`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`、`total_wall=0.575s`、`run_id=20261106T214129Z_26388`；`counts.json.issues=[]`。

---

## 七、M1 独立闭合判据（C-GB-5）判定

| C-GB-5 条件 | 判定 | 证据 |
|---|---|---|
| S5 新语义（f39 / URSL / f28 / f34 / f37 / f38）全部有映射条目 | **满足** | 37 条，六域计数 8/8/4/5/6/6 |
| append-only，不覆写 f24 冻结值 | **满足** | f24 哈希一致；153/136/21-61-71/28-15-13 均未改 |
| f24 主表哈希断言 | **满足** | 首部登记 + `counts.json.match=true` |
| 无未标注开放项 | **满足** | `unlabeled_open_items=[]`；37/37 `未归因=无` |
| 计数断言可复算 | **满足** | `counts.json` + `audit_delta.py` + 上述命令 |
| 审计脚本 | **满足（M1 叶级）** | `test_reports/f24gb/m1/audit_delta.py` 经 F40 适配器 PASS |

**结论**：**GB-M1 的独立闭合判据（C-GB-5 在 M1 范围内的条件）已满足**；本叶可标记为「静态闭合候选」，待 GB-M2 对账定稿与 GN-004 复核后进入 C-GB-5 支线级闭合。

**明确不宣称**：
- 不宣称 **GB-M2** 闭合（对账定稿未做）；
- 不宣称 **GB1** 整体闭合（A1/B1/RT1 未纳入本叶）；
- 不宣称 **黄金基线 / S5** 闭合；
- 不宣称 10 条 `待实现/仅规划` 条目的机制已在产品面闭合。

---

## 八、三段交接

- **(1) 工程过程**：读 f24 四锚 + note + `semantic_map.md` + `selfcheck_audit.md §4.2/§4.5` + f39/URSL/f28/f34/f37/f38 相关段落 + `AGENTS.md §4.10/§4.13/§4.15/§4.16` → 产出 37 条增量 → 写静态审计器 → 经 F40 适配器执行 → 生成 `counts.json`。
- **(2) 交接状态**：**M1 静态闭合候选（未宣称支线级闭合）**；37 条已落盘；`counts.json` 全绿；10 条显式未闭合（8 待实现 + 2 仅规划）；未写四锚/current-note。
- **(3) 最终结果**：f24 哈希 `5D26E63D...4B0A` 一致；条目 37（f39 8 / URSL 8 / f28 4 / f34 5 / f37 6 / f38 6）；未标注开放项 0；适配器 PASS（0.575s，墙内）。
