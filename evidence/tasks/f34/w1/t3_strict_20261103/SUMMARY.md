# f34 · T3 严格口径证据包（S5 W1 · 2026-11-03）

> 叶：f34 车道（独立闭包）。**不使用 dev UI**；只读共享核 4096 产物 + 记录/DB 证据。
> 未重启共享面（核 4096 owner 30864 / 桥 8770 owner 25880）、未触碰人类 Cherry 23333、未 git 写。
> 判据正本：`.trae/specs/f34-subagent-hang-guard/spec.md`（2026-11-03 口径更正）+ 本包 `three_valued.json`。
> 变更档：`.trae/documents/20261103_模块0_f34T3逐层证据与fallback门.md`。

---

## 一、本波交付

| # | 目标 | 落地 | 证据 |
|---|---|---|---|
| 1 | **T3-1 逐层计量**：子树逐层、每层 ≥2 证据（不是总数 ≥2） | `judge_t3_1_layered()`（`modules/模块0_核适配层/f34_t3_criteria.py`） | `*_layered_table.md` / `three_valued.json` / `QUERIES.md` |
| 2 | **T3-2 判据**：delivered + 零裸父消息；**禁止 fallback 顶替** | `judge_t3_2()` 增加 `fallback_count == 0` 门 + `bare_parent_message` 明细 | `red_first_strict.json` / `GREEN_run.log` |
| 3 | **T3-4 既有绿项回归**（防回退） | fix_r3_live 判绿复算 + 主进程/守卫回归全量 | `three_valued.json` / `REGRESSION.md` |
| 4 | **红先证 + 器械自检** | 8 组判据两跑（RED 必 `AssertionError` + GREEN 必过）；8/8 自检 | `RED_run.log` / `GREEN_run.log` / `SELFCHECK.md` |
| 5 | **cherry 是否需改** | **不需要**：`driver=guard` 归因已于 fix_r3（§4.2.1 I 组）落地，本轮只回归 | `REGRESSION.md` / `three_valued.json` |

---

## 二、逐层计数表（T3-1 严格口径）

判据：required layer = `0 .. target_depth-1`；每层**独立证据** ≥ 2；
证据面 = `arbitration`（守卫账本）/ `kernel_terminal`（核真值）/ `projection`（主进程投影），
按 `(会话, 证据面)` 去重；同父兄弟/旁支**不计**。

### 2.1 `fix_r3_live`（guard 驱动 · 2026-11-03 05:06）

artifact：`test_reports/f34/w1_live/fix_r3_live/T3/result.json`
target：`ses_e61ea0e5cffe6DWsy16C5j1NW1` / depth=2 / subtree=3

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 1 | 1 | 1 | 1 | **3** | PASS |
| 1 | Y | 2 | 0 | 0 | 0 | 0 | **0** | **FAIL** |

- `excluded`（子树外终止，不计证据）：`ses_e61e9b8c6ffetU21kUmDO7tWVP`（同父兄弟）
- 旧口径 legacy（层数 ≥ depth）：`subtree_terminated_layers=1 < 2` ⇒ `ok=false`
- **T3-1 = 未闭合**：layer1 两后代为 `succeeded`（核 DB 无 terminal 证据）。

### 2.2 `guard_map_20261103`（human 驱动 · 2026-11-03 03:41）

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 1 | 1 | 1 | 1 | **3** | PASS |
| 1 | Y | 2 | 0 | 0 | 0 | 0 | **0** | **FAIL** |

- **T3-1 = 未闭合**（同形：后代 succeeded）；`T3-4 = 未闭合`（record = `human/cancelled/human_terminated`，`mismatch=true`，用于证明判据区分力）。

### 2.3 `retry_20261103_013544`（UI node 驱动 · 无 guard 账本）

| layer | required | sessions | terminated_sessions | arbitration | kernel_terminal | projection | evidence_total | meets_min |
|---|---|---|---|---|---|---|---|---|
| 0 | Y | 1 | 0 | 0 | 1 | 0 | **1** | **FAIL** |
| 1 | Y | 1 | 0 | 0 | 0 | 0 | **0** | **FAIL** |

- 已知边界：该 artifact 的 `terminal_events` 为 **DOM id**（`session_*`），未做 DOM→kernel 映射，
  故 projection 面计 0；T3 正本就是 guard 驱动，此项仅作对照。

> 结论：**既有三个 artifact 均不能在严格口径下判 T3-1 成立**。这是如实结论——
> 不是判据无法满足，而是既有 live 样本的目标后代都跑完了（`succeeded`），
> 没有形成「逐层挂起 → 逐层终止」的形态。**未改阈值、未改口径、未补事件。**

---

## 三、T3-2 判据（delivered + 零裸父消息 + 禁 fallback）

| artifact | delivered | skipped | fallback | parent_delta | root_delta | parent_message_calls | ok |
|---|---|---|---|---|---|---|---|
| fix_r3_live | 2/2 | 0 | **0** | 0 | 0 | 0 | **成立** |
| guard_map | 0 | 1 | 0 | 0 | 0 | 0 | 不成立（无 delivered） |
| retry v4 | 0 | 0 | 0 | 0 | 0 | 0 | 不成立（无 guard 账本） |

- 严格门：`fallback_count == 0`（`forbid_fallback=True` 默认）；
  `forbid_fallback=False` 仅作对照，证明门是区分器（见红先证 6）。
- 「零裸父消息」= 父/根 `user_message_delta == 0` 且 `parent_message_calls == 0`
  且 `fallback_events == 0`（`bare_parent_message` 明细）。

---

## 四、T3-4 回归（不回退）

| artifact | record (actor/state/cause) | mismatch | ok |
|---|---|---|---|
| fix_r3_live | `guard / failed / arbitrated` | false | **成立（不回退）** |
| guard_map | `human / cancelled / human_terminated` | true | 不成立（旧 human 驱动样本，预期） |

---

## 五、三值判定

| 项 | 三值 | 依据 |
|---|---|---|
| T3-1 判据 + 逐层计量（离线实现） | **已闭合** | 红先证 3/3 + 单测 5/5（`test_f34_eureka_guard.py` t3 子集） |
| T3-1 对既有 live artifact | **未闭合** | `fix_r3_live` layer1 evidence=0（如实） |
| T3-2 判据（delivered + 零裸父消息 + 禁 fallback） | **已闭合（离线）**，对 fix_r3_live **成立** | 红先证 3/3 + 单测 |
| T3-4（既有绿项回归） | **已闭合（不回退）** | fix_r3_live 判绿 + 回归 22/68 passed |
| T3-5 | 未改变（N6/N7 既有口径） | — |
| C-f34-3 / CP-f34-2 | **未达成 / 未闭合** | T3-1 产品 live 待新样本 |
| **产品 live 结论（严格 T3-1 新样本）** | **当前不可判定** | 本轮无新 live；既有样本已被严格口径如实判否 |

---

## 六、cherry 是否需要改

**不需要。** 证据：

1. `EurekaAgentService.ts`：`ClusterTerminateDriver = 'human' | 'guard'`（:4975）、
   `GUARD_TERMINAL_ATTRIBUTION`（:4989）、`resolveTerminalAttribution()`（:4997）、
   `terminateClusterNode` 的 `driver` 校验与归因（:5615/:5682）。
2. `F34EMainActionServer.ts`：`F34ETerminateDriver`（:33）、`optionalTerminateDriver()`（:238）、
   请求透传（:267/:378）。
3. fix_r3_live live 产物中真实 record = `guard/failed/arbitrated`、`mismatch=false`
   （`criteria.attribution`），并由主进程 vitest 22 + 68 passed 覆盖 human 缺省回归。

---

## 七、复算入口（一跳）

```powershell
# 1) 逐层表 + 三判据（对任一 artifact）
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\analyze_t3_strict.py `
  --artifact D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\result.json `
  --json-out D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\fix_r3_live_strict.json `
  --md-out D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\fix_r3_live_layered_table.md

# 2) 器械自检 + 两跑红先证
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\red_first_strict.py

# 3) 回归（pytest 4 套件 + vitest 22/68 + typecheck:node）
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\run_regression.py

# 4) 三值汇总
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\assemble_verdicts.py
```

> 原始取数命令（SQL / jsonl）→ `QUERIES.md`。
