# R15 收口记录（program-level 候选 · 待人类签收）

> **性质**：F702 面-A「0-01 R15 收口」的**闭合主张件**。本文由面-A 权威主线程（lelouch）整合产出，**不代替人类签收**。
> **基线**：`.trae/specs/r15-stop-scope-identity/{spec,topology,tasks,checklist}.md` + `note.md`。
> **三值**：`已闭合（program-level，人类签收 2026-11-25）`；**不宣称技术全绿**，残差 R-1..R-5 原值保留见 §四。

## 一、判据 → 实测 → 证据

| 项 | 判据（R15 原文口径） | 实测 | 三值 | 证据 |
|---|---|---|---|---|
| **A-1（送达）** | 核发 terminal ↔ live 送达，不得「durable 有 / live 无」 | **24/24**：`truth.terminal` 存在 24/24；live `F20 terminal frame` 24/24；`canonical=2` 24/24；`durable_but_no_live=[]` | `已闭合`（送达面） | `test_reports/f702/r15/round10/strict6/**`、`round9/r16/**` |
| **A-2（解锁不依赖过期）** | stop 解锁**不来自** `ageMs≥1200` | 结算拍 **`branch=fresh-confirm` ∧ `result=false` = 24/24**；`expired=0`；**红先证两跑**：RED 4/4 AssertionError、GREEN 24/24 | `已闭合` | `round10/strict6/a2_lastpoll.json`、`round10/strict6/redfirst/**` |
| **A-3（时延）** | `post_idle p95 ≤ 100ms` | strict6 **n=24：p50 31.0 / p95 57.35 / max 60.0 / min 8.0** | `已闭合`（窄口径：主进程 post_idle 窗） | `round10/strict6/RESULT.json`（GN-004 独立复算逐字节一致） |
| **R16（复跑门槛）** | n≥21、干净臂/风暴臂分报、≤6 例/实例、seq/attr 分落盘、HTML | 干净臂 **4 实例 × exactly 6 = 24**（truth nonce 各 6、12 会话/实例）；风暴臂 **n=6**（151 历史会话）；HTML 齐；attr **30/30**；**seq 全 null** | `已闭合`（结构面）；`seq` 项未闭合 | `round10/strict6/**`、`round9/r16/{REPORT.html,RESULT_both_arms.json}` |

### 本批代码变更（授权写面内，逐文件）
| 文件 | 变更 | 红先证 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | **F1**（`forceFreshFirstOnBusy` 生产路径传 true、函数默认 false 保 N1）+ **F2**（`session.idle` 只唤醒、不写 mirror 不作证据）+ **F4**（user stop 前独立入口有界 fresh → seed 首拍；幂等/超时/回落） | 三轮 RED→GREEN 均落盘；N1 self-check `{polls:2, busyFetches:1}` 原样绿 |
| `.../__tests__/EurekaAgentService.w2BusyPush.test.ts` | 新增/更新用例 | 同上 |
| `.trae/specs/s5-finalization/cherry-write-surface.md` | 新增 R15 行（append-only，+1/−0） | GN-004 difflib 复核 |
| `ChildSessionCoordinator.ts` | **未改**（hash 未变） | — |

## 二、口径更正（诚实登记，不覆写历史）
1. `round9` 曾以「4×≤6=24」呈现，实为 **inst1 attempted=16 / valid=8** → 已 append `correction` 块 + `CORRECTION.md` + `REPORT.html` 红字标注（GN-004 SB-B 触发，**已整改并复验**）。
2. `A-2` 曾以 `fallback=0` 作判据（**断言非测量**，旁路探针 10/24）→ **撤销该判据**，改 `fresh-confirm ∧ result=false` 并补红先证。
3. `A-1` 曾称「无 `run_start_seq` ⇒ 不可判定」→ **更正**：字段存在但**48 行恒 0** ⇒ `runId` 不可区分。

## 三、独立观察
| 轮次 | 结论 | 记录 |
|---|---|---|
| Wave A-1 | `CAUTION-PASS`，HARD 0 / SOFT_BLOCK 0 | `test_reports/f702/review/gn004_waveA1.md` |
| R15 收口 #1 | HARD 0；**SOFT_BLOCK SB-B（≤6 子门）** | `test_reports/f702/review/gn004_r15_closure.md` |
| R15 收口 #2 | HARD 0；**SOFT_BLOCK SB-B（A-2 fallback 口径）**，整改后复验「整改真实」 | `test_reports/f702/review/gn004_r15_closure_r2.md` |

## 四、残差（显式登记，不得沉默）
| # | 残差 | 性质 | 处置 |
|---|---|---|---|
| **R-1** | A-1 **run 级 live 复用**（同 session 两回合、旧 run 不封新 run）= `UNDECIDABLE`：`run_start_seq` 恒 0 ⇒ runId 不可区分；harness 无 run2 tier | 内核字段未填充（非本支线写面） | 机制证据 = 核 E7 契约 + `r15ConcurrentReuse.test.ts` 11/11（unit）；live 留待内核侧修复后复测 |
| **R-2** | 三组数据 `mdlt_gate=off / manifest=null` | 按 `rules-MDLT §四.3` **不构成 MDLT 正式证据** | 需 `mdlt-machinery` owner 登记 `f702_r15_*` recipe 后 `--mdlt-gate hard` 复跑（**未自行改 skill 资产**） |
| **R-3** | `seq` 全 null（既存，非本轮引入） | 内核事件未带 `seq` | 与 R-1 同源，登记 |
| **R-4** | dev userData 共享（`start_dev` 硬编码 `dev-64`，agents.db 会话 577） | harness 限制；kernel 层 4 实例独立 | clean 定义 = **kernel 会话面（sessions=0）**；renderer 暖态影响已登记 |
| **R-5** | A-3 为**窄口径**（主进程 `post_idle` 窗）；`D_total` 仍可 ~200ms | 判据口径 | 若需 D_total 级结论，属另一判据，另行预注册 |

## 四·补 类型与静态检查回归披露（2026-11-26，append）

| 项 | 内容 |
|---|---|
| **发现** | `typecheck:node` 报 `EurekaAgentService.ts(6558): TS2322` —— 由 **R15 round3 的 F4** 引入（非 instrument 分支 arrow 漏写 `async`，却声明返回 `Promise<...>`，seed 分支返回裸 `boolean`）。 |
| **为什么漏检** | round2–round10 只跑 vitest（行为）+ runtime 采样，**未跑 `tsgo -p tsconfig.node.json`**；`electron.vite build` 不做类型检查。 |
| **修复** | 该分支加 `async`（一行）；`typecheck:node` **rc=0**、`typecheck:web` **rc=0**。 |
| **回归验证** | R15 全套 **7 files / 64 tests PASS**（`run_vitest_r15.py --rss-limit-mb 2048`，approval-ref `human-20261124-rss2048`，peak 1418.3MB / avail 13GB）；N1 self-check 保持 `{"polls":2,"busyFetches":1}`；B1「首拍不取 fresh」保持。 |
| **对本记录数据的影响** | **无**。A-1/A-2/A-3/R16 的数值来自 runtime 采样，与类型注解无关。 |
| **证据** | `test_reports/f702/pkg/typecheck_web_20261126/**`、`test_reports/f702/r15/round12_asyncfix_rss2048/**`、变更档 `.trae/documents/20261126_模块0_R15F4类型回归修复.md` |

## 五、结论
- **主张**：R15 在 **program-level** 上收口——A-1 送达面 / A-2 / A-3 / R16 结构面均达判据，残差 R-1..R-5 显式保留、不伪填。
- **不宣称**：技术全绿；`run` 级 live 复用闭合；MDLT 正式凭据齐全。
- **人类裁决（2026-11-25）**：**签收本收口口径，按 program-level 收口处理**；残差 R-1..R-5 原值保留、不伪填、不宣称技术全绿。
- **效力边界**：本次签收**仅及于 R15 收口口径**，不构成对 R-1（run 级 live 复用）/ R-2（MDLT 正式凭据）的豁免——二者仍需后续支线分别处理。
