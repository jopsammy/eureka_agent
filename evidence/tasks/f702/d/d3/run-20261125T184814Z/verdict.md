# D3（W4-02 看门狗证据源改 canonical `/state`）· verdict — 四值逐条

> **判定 owner ≠ 实现者 → 整体 `待独立复核`（非产品 PASS 声明）。**
> run = `20261125T184814Z`；证据目录 = `test_reports/f702/d/d3/run-20261125T184814Z/`。
> 判据来源 = 面 `face-checklist` §二 D3 行 + 父 `topology` §八 D3 brief + 任务书 m1–m4。
> 写面 = `EurekaAgentService.ts`（T-cherry-main）+ 3 既有测试（迁移）+ 1 新测试 + 本证据目录 + 变更档。
> **未写 `modules/**` / `public/**` / 冻结区段内容**（见 `p4/integrity.txt`）。

## P0 现状量化（改前）

| 指标 | 改前 | 证据 |
|---|---|---|
| 看门狗证据源 | 重放整段 `GET /api/session/:id/message`（`EAS:1879`） | `p0/static_forensics.md` §1 |
| 对账四态 | completed / busy / stalled / unreachable（看门狗消费） | `EAS:1731-1769`（未改） |
| 失败关闭 | 四条分支齐备（stalled / busy 上限 / retry 上限 / 读取异常） | `p0/static_forensics.md` §2 |
| 改前 EAS sha256 | `C882ED87E23D757818C6F0CB9419BE53125F61B8FBC44DE77CEA1668761C5C37` | `p4/integrity.txt` |

## 改动行号 + diff 摘要

- `reconcileTurnState`（改后 `EAS:1856-1899`）：证据源 `requestJson('/api/session/:id/state')` +
  `parseKernelSessionStateData(...)`（契约校验）；四态映射按 `state`/`terminal`/`terminal_confirmed`。
- 看门狗注释（`EAS:1682-1684`）：证据源改 `/state`，明示不再重放 `/message`。
- 删除仅旧映射使用的 `readMessageFinishValue`（改前 `EAS:3158-3169`）。
- 净行数：`10267 → 10231`（LINE_DELTA `-36`；仅位于冻结区段之前的本叶编辑）。
- 四态映射（改后）：
  - `completed` ← `state='terminal'`（confirmed）或 `state='idle'` + confirmed terminal；
  - `busy` ← `state='running'/'stopping'`；
  - `stalled` ← `state='idle'` 且无 confirmed terminal；
  - `unreachable` ← `state='unavailable'` 或 `/state` 读取失败（网络/超时/形状）。

## 逐条（四值）

| 判据 | 四值 | 证据（可复算） |
|---|---|---|
| **m1** 90s 零事件不重放 `/message`（请求计数=0） | **PASS（机制级）** | `p3/green_d3_vitest.txt` m1：零事件窗口触发看门狗 → 仅 GET `/state`，`messageFetches===0`、`stateFetches>=1`。RED `p1/red_d3_vitest.txt`：改前 `messageFetches>0`（重放）。 |
| **m2** 失败关闭仍在（证据源不可用 → fail-closed） | **PASS（机制级）** | `p3/green_d3_vitest.txt` m2：`/state` 不可达 + 旧 `/message` 有“假完成”证据 ⇒ 3 次重试后 `outcome='rejected'`（settleReject），`messageFetches===0`、`stateFetches===3`。RED：改前 `outcome='settled'`（静默放行）⇒ 断言失败。 |
| **m3** canonical 终态语义不被改写（只读消费） | **PASS（机制级）** | `p3/green_d3_vitest.txt` m3：confirmed terminal ⇒ completed；running/pending ⇒ busy（不把 pending 硬写 completed）；`stateFetches===1`、`messageFetches===0`、method 全 `GET`（无写）。 |
| **m4** live 腿（真栈观测） | **BLOCKED(kernel_window)** | 本叶无分配 live 窗口，未起真栈。静态/单测子结构（m1–m3）已执行通过。 |

## 红先证两跑

- RED 跑在**逐字改前**代码上（还原后 sha256 = `C882...` 校验一致）：`p1/red_d3_vitest.txt` `3 failed`。
- GREEN：`p3/green_d3_vitest.txt` `3 passed`。
- 详见 `red_first.md`。

## 正式机测入口（adapter）口径 — 诚实登记

- 通道 A 正式执行经 `test_reports/_harness/test_entry_adapter.py`（`p2/adapter_run/`）。
- 结果：**`BLOCKED(resource_rss_high)`**——vitest main boot 子进程 RSS 峰值 **1229.945MB > 1024MB 默认门**
  （`p2/adapter_run/d3_m123/resources.json`）。同 D2 前科。
- §4.16 `--rss-limit-mb 2048` 永久例外**仅限 cherry renderer-browser / web typecheck**，**不含 main 单测**；本叶**不自提门**。
- 故 adapter 正式证据口径 = **`UNDECIDABLE(entry_not_applicable: rss_gate_1gb < vitest_main_boot_~1230mb)`**，附单测原始输出。
  **不写 adapter PASS。**

## 五、c13ShortCircuit P-1 归因（移交本叶复核的既有失败）

- **复跑**：改前 `p0/c13_baseline_vitest.txt`（delta **159ms**）、改后 `p4/c13_post_vitest.txt`（delta **161ms**）——
  `1 failed | 12 passed`，两次一致。C1 叶原报 162ms。
- **归属结论 = 既有、非 D3 引入、亦非 D3 范围可修**：
  1. P-1 断言测「治理 status（首访）与 busy（首访）差 < 100ms」。实测差 ≈150ms = **一次被 await 的 HTTP 延迟**，
     而非 `Promise.all`（`EAS:5924`）腿②③ 失并发。
  2. 具体机制：`stopGovernanceChild` 入口先 `await readKernelBusyFreshBounded(...)`（`EAS:6535`，F4 入口 fresh seed）
     —— 该 `?fresh=1` busy 读取消费了 busy 路由 **call#1**；governance status 的 **call#1** 在其后（~150ms）
     由 `shouldShortCircuitTaskStop` 触发 ⇒ 观测点被「入口 seed」与「预检腿」错配，差值 ≈ seed 延迟 150ms。
     即：腿②③ 在 `Promise.all` 内实为并发，是**测试观测点错配 + 入口 seed 串行前置**，非并发缺陷。
  3. c13 及 f4 seed 均为 R15 时代既有代码（早于 F702/D3）；D3 改动（`reconcileTurnState` / 删除 `readMessageFinishValue`）
     不触及 `stopGovernanceChild`/`shouldShortCircuitTaskStop`/`readKernelBusyFreshBounded`。
- **处置**：登记为**非 D3 归属的既有残差**，移交 stop-precheck / T-cherry-main 车道（建议修法 = 测试观测点对齐
  leg②③ 而非受 f4 seed 干扰的 route-call#1，或排除 entry seed 计数）。不计入 D3 判据；D3 不修（越 D3 范围 + 机制无关）。

## 完整性 / 未触碰证据

- `p4/integrity.txt`：EAS `pre=C882...` → `post=67CBBC...`（D3 合法改动）；**四个冻结区段内容逐字 UNCHANGED**（行号漂移感知，
  LINE_DELTA `-36`，`mirror_4243_4540`/`stop_fresh_4573_4765`/`ttl_120ms_4942_4946`/`stop_governance_6500_6700` 全 MATCH）；
  `FROZEN_ALL_UNCHANGED=True`；本叶未写 `modules/**`、`public/**`（显式写入清单 `LEAF_TOUCHED_MODULES_OR_PUBLIC=False`）。
- 行号漂移说明：本叶编辑（看门狗对账 ~1900 / 删除 `readMessageFinishValue` ~3149）均在首个冻结区段（4243）之前，
  故冻结区段整体上移 36 行、内容不变（按平移比对哈希逐一 MATCH）。**此处规则口径 = 冻结区段内容逐字不变**（非绝对行号不变）。

## 结论（不夸大）

- **机制级（静态 + 单测）= PASS**：m1–m3 全绿；红先证两跑成立（改前 3F → 改后 3P）。
- **live 腿 = `BLOCKED(kernel_window)`**；adapter 正式入口 `UNDECIDABLE(entry_not_applicable)`。
- **整体 = `待独立复核`**（判定 owner ≠ 实现者）。**不宣称产品全绿。**

## 残余 / 依赖提示

- **D5 依赖**：D5 主进程映射（TYPE_MAPPERS / idle GetHistory）代码已具备（D-pre 判定），D3 未动 D5 写面；
  D5 可 verify-only（D5 需 A3 已落地：A3 已于 2026-11-26 机制级完成，bridge `_DurableTextMapper` 接线就位）。
- **语义边界（供独立复核）**：`state='idle'` 且 `terminal_confirmed` 沿用「沿用上一 run 的 confirmed terminal ⇒ completed」判定；
  极端情况下「新 run 未起 + 上一 run confirmed terminal 残留」会被判 completed 而非 stalled。当前 canonical `/state` 的 `state`
  区分 `terminal`/`idle` 已能覆盖主要路径；若独立复核认为需更严，可加 `terminal.confirmed_at >= turnStartedAt` 归属守卫
  （本叶为保「零回退 / 不改写语义」暂未加，登记为可选项）。
- **c13 P-1 既有残差**：见 §五，移交 stop-precheck / T-cherry-main 车道。
