# F701-a-IS · N 修正 A–D 复审报告（续接；2026-11-15）

> 复核叶：N 修正独立复核叶（续接，fresh 视角；非实现者）→ 向 F701-a-PL 汇报。
> 召回：`G0-zero-mask-meta-discipline-ritual` / `popper-sword` / `popper-sword-coding` 每节点显式召回。
> 只读产品；写面 = `test_reports/f701a/is/n_fix/verify_20261115_r2/**`。**不采信实现者自述**。

## 0. 结论

**A–D = `部分关闭`。**

- A1–A4 **字段本身全部通过**，但 **A 未闭合**：冻结生成器 `make_v4_freeze.py` 仍是 r1 内容（含 200 / fps_p50/p95 / 无帧时间字段），按 `v4_record.md §2` 的「复算」说明重跑会**覆盖回退** r2；`v4_record.md §2` 也仍有未标注的 200。
- B **通过**（含 timer 清理 / 不 reject / 守恒 / 行循环预算 / 续采）。
- C **去重/上限/稳定序通过**，但 **丢父缺陷确认**：`resumeParents` 上限 = limit 时会静默丢弃第 limit+1 个 parent，且不回报到 `nextParents` ⇒ 子树展开可丢（实测 `b1` 丢失）。测试只用了不存在的 `zzz/yyy`，未覆盖该形态。
- D **代码注释与 `subs/*` 通过**；`v4_freeze.json` 的 `human_decision_20261115.source` 仍留 `useChildSessions.ts:30`（低风险残片）。

## 1. A1–A4 逐项 + 200 残留扫描

| 项 | 证据 | 判定 |
|---|---|---|
| **A1** `decision_scope` 去 200 + `out-of-scope-200` | `v4_freeze.json:5-13`：`n-levels-10-20-50-100-160` + `out-of-scope-200` | ✅ 通过 |
| **A2** `slo[]` 无 200 行、帧时间字段、旧 FPS 降级 | `v4_freeze.json:105-165`：4 行（10/20·50·100·160），每行 `frame_time_p95_ms_max=16.7` / `frame_time_p99_ms_max=33.3`；`fps_*_legacy{status:deprecated_diagnostic_only}`；`slo_judgement=pending-until-measured` | ✅ 通过 |
| **A3** `frozen_at` / `r2_frozen_at` / `r1_frozen_at` | `frozen_at=2026-11-15T15:28:34Z`、`r2_frozen_at` 同值、`r1_frozen_at=2026-11-15T09:10:52Z`；`revision=r2`、`supersedes=r1` | ✅ 通过 |
| **A4** `v4_record.md §1/§4` 标历史、§9 清理 | `v4_record.md:9`（§1 顶部历史标注）、`:62`（§4 顶部历史标注）、`:123-135`（§9 r2 清理表 + 现行口径） | ✅ 通过 |
| 备份 | `v4_freeze_r2_pre_cleanup.json`（sha256 `b865e58b…`，213 行）与 `v4_freeze_r1_backup.json`（`595d55f8…`，190 行）均存在，未被删/改 | ✅ 通过 |

**200 残留扫描（`grep 200` in `test_reports/f701a/is/v4`，排除历史段/备份）**：

1. **阻断性**：`make_v4_freeze.py:45` 仍有 `{"n":"200",...}`，`:81` `n-levels-…-200`，`:103` `n_levels:[…,200]`；且该脚本 `OUT = v4_freeze.json`（`:22/:125`）会整文件覆写。`v4_record.md:27-28/40` 明确写「生成器 … 会重算并覆写 `v4_freeze.json`」——**按文档复算即回退 A1–A3**。
2. `v4_record.md:31`（§2 冻结指纹表）仍写 `n_levels=[10,20,50,100,160,200]`，**未标历史**（§1/§4 已标，§2 漏标）。
3. 非残留（历史/语义）：`v4_freeze_r1_backup.json`、`v4_freeze_r2_pre_cleanup.json`（备份）；`v4_record.md:120/137-138`（r1 对照/清理 before 列）；`v4_decision_materials.md`（裁决材料历史）；`v4_freeze.json` 的 `d_commit_p95_ms:200`（毫秒值）与 `n_200:"out_of_scope"`（语义）。

> **A 判定：A1–A4 字段通过；A 修复整体不闭合（生成器 + §2 未同步）。**

## 2. B 判定（单次 await 超时）

| 断言 | 证据 | 判定 |
|---|---|---|
| `withQueryTimeout` 真正包住单个 `await list()` | `useChildSessions.ts:185`：`await withQueryTimeout(list(agentId, current), remainingMs)`；`remainingMs` 由 deadline 现算 `:183` | ✅ |
| Symbol 哨兵、不 reject | `QUERY_TIMEOUT` `:106`；race 内 timer `resolve(Symbol)` `:118-120`；超时分支 `if (response === QUERY_TIMEOUT)` `:186-192`（无 throw/reject） | ✅ |
| timer 清理（不泄漏） | `finally { if (timer !== null) clearTimeout(timer) }` `:122-124`；探针实测 `created=1, cleared=1, leaked=0`（M5 反证：去掉 clear ⇒ `created=1, cleared=0, leaked=1`） | ✅ |
| 超时父不计 seen/omitted/orphans（守恒） | 超时直接 `break`（`:186-192`），未进行循环；探针：B1 `seen=0` 守恒 0；B2 `seen=1`（根子 a）守恒 1；B3 行循环 `seen=0` 守恒 0 | ✅ |
| 行循环预算 | `:199-205`：每 64 行检查（`(rowIndex++ & 0x3f)===0 && now()>=deadline`），超时记 deferred 父并 break | ✅ |
| `queryTimeouts` / `deferredParents` 进结果/续采 | `queryTimeouts` 进 collector 结果 `:86-87/:171/:243`；超时父进 `deferredParents` `:191/:203` → `nextParents` `:232`。**`queryTimeouts` 未在 hook 返回面透出（仅 collector；已由实现者在 checklist §17.5 自登记）** | ✅（附注：hook 未透出） |
| 预算内返回 | 悬挂 list + 60ms 预算实测 71/75ms 返回（<2000ms 断言） | ✅ |

> **B 判定：通过**（hook 未透出 `queryTimeouts` 是已登记残余，不阻断）。

## 3. C 判定（resumeParents 去重/上限/稳定序）

| 断言 | 证据 | 判定 |
|---|---|---|
| Set 去重 + 保持输入序 | `resumeSeen` Set `:156`；按输入序 push `:158-164`；探针 `['p-1','p-1','a','a','b','zzz','yyy']` → calls `p-1/a/b` | ✅ |
| 上限 `≤ max(1,limit)` | `resumeCap = Math.max(1, maxNodes)` `:157`；`if (resumeParents.length >= resumeCap) break` `:163` | ✅（按规格） |
| 稳定序 | 输入序 + 去重；探针 calls 顺序 `['p-1','a','b']` | ✅ |
| 是否可能重复 | 传 `visited` 时无重复（原续采测试 160 唯一）；不传 `visited` 仍有重复（设计上由调用方负责，红先证保留） | ✅ |
| **是否可能丢** | **确认可丢**：`nextParents` 在 limit 截断时长度可为 `limit+1`（`[root, c1..cL]`），回传后 `resumeCap=limit` 丢掉第 `limit+1` 个 parent，且**不放入新的 `nextParents`**。独立构造：`root→{a,b,c}`，`a→a1,b→b1,c→c1`，limit=2 两轮续采 ⇒ `first.nextParents=['p-1','a','b']`，second 只取 `p-1/a`；**`b1` 丢失**，`second.nextParents=['c','a1']` 不含 `b` | ❌ 残留缺陷 |

> **C 判定：规格项通过；「续采不丢」不成立（上限静默丢父，未回报）。** 新测试 `resumeParents=['…','zzz','yyy']` 只覆盖「被丢的是不存在的父」，未覆盖「被丢的是真实父」。

## 4. D 判定（行号口径）

| 断言 | 证据 | 判定 |
|---|---|---|
| 代码注释不再以 `:30` 为据 | `useChildSessions.ts:33-36`：「原常量即下方 `DEFAULT_SUBTREE_COLLECT_LIMIT`；**行号会漂移，以符号为准**；deprecated 别名 `MAX_SUBTREE_NODES`…」 | ✅ |
| `subs/*` 改符号 | `checklist.md:603`、`tasks.md:548`；grep `:30` 在 `subs/*` 无命中 | ✅ |
| 残片 | `v4_freeze.json:229` `human_decision_20261115.source` 仍含 `"useChildSessions.ts:30"`（历史裁决来源字段，非代码注释） | ⚠ 低风险残片 |

> **D 判定：通过（代码/锚点）；freeze 历史来源字段残留 1 处。**

## 5. 独立重跑（F40；120/120/30/30）

| 用例 | run_id | 状态 | 墙 | 证据 |
|---|---|---|---|---|
| Node regression（B/C/160/丢父探针） | `20261115T153134Z_20024` | **PASS** | 2.118s 整轮 | `runs/adapter_node/` |
| Node mutants（M1–M5） | 同上（第 2 case） | **PASS**（5/5 红确认） | 同上 | 同上 |
| 第二跑（一致性） | `20261115T153310Z_24748` | **PASS**（结果逐字一致） | 2.118s | `runs/adapter_node_r2/` |
| 实现者 B/C 两测试（真实文件+真实 hook，node 环境，`-t`） | `20261115T153304Z_25688` | **PASS**（collected 26 / passed 2 / failed 0 / pending 24） | 2.107s | `runs/adapter_bc_r2/` |
| 浏览器全量（一次，未重试） | `20261115T153141Z_23672` | **BLOCKED(resource_rss_high)**（峰值 1036.6MB；avail_min 9631MB） | 6.144s | `runs/adapter_browser/` |

- 红先证：**原 3 变异仍红**（M1 default=64→采集 64；M2 silent→`truncated=false/reason=null`；M3 忽略 visited→200/100）；**新增 2 变异也红**（M4 去掉 timeout→悬挂 `hung`；M5 去掉 clearTimeout→`created=1,cleared=0,leaked=1`）。
- 浏览器 BLOCKED 按指令**未重试、未降墙**；不据 Node 探针替代浏览器绿。

## 6. 器械自检

- 被核文件：hook `26a817e9bde8679e62c35b5831012dcceb8450669051ad62adcf32ae4104e06c`（419 行 / 19988B）；test `3ff2aeab3357a76f5f3356a14b831d110b958ed82abfcdfe97293c0d6700be6d`（518 行 / 23387B）；`v4_freeze.json` `dc70d8be96f3ee5eae95ea322b053989d88a67c0547e50335625917d006ec4bb`（238 行）；`v4_freeze_r2_pre_cleanup.json` `b865e58b…`；`v4_freeze_r1_backup.json` `595d55f8…`；`v4_record.md` `b25ea85568…`。
- 副本/变异 provenance：`m0_r2` 与真实源仅 import specifier 1 行差；m1–m5 与 m0_r2 各仅 1 处语义差（见 `instrument_selfcheck.json`）。
- 器械自检：B1 实测 71/75ms 返回证明超时确实抢占（非恒真）；M4/M5 证明「无超时/无清理」会变红（判据有区分力）；B/C 真实测试 2/2 PASS 与 Node 副本结论一致。

## 7. 必改项（按严重度）

- **A（阻断）**：更新 `make_v4_freeze.py` 为 r2 生成逻辑（去 200、帧时间字段、legacy 降级、`out_of_scope`、`r1_frozen_at/r2_frozen_at`），或显式将其标记为 r1 历史并禁止覆写 r2；同步修正 `v4_record.md §2` 的 `n_levels` 与「复算」说明。
- **C（功能）**：`resumeCap` 改为 `max(1, maxNodes + 1)`（覆盖 `nextParents` 的 `limit+1` 形态）或把被丢弃的 resume parent 并入 `nextParents`；补一条「被丢的是真实父且其子树非空」的用例。
- **D（文档）**：`v4_freeze.json.human_decision_20261115.source` 的 `useChildSessions.ts:30` 改符号口径或标注历史。
- **B（可选）**：hook 返回面是否透出 `queryTimeouts`（当前仅 collector；已登记残余）。

## 8. 边界声明

- **未起 live**；**未改产品/契约/public**（本目录仅复核资产；一次 runner 误写的 `cherry-studio-v1.9/test_reports/…/vitest.json` 已删除并复跑）。
- **F701-a 未闭合**；**R14 未跑**。
- 浏览器全量 = `BLOCKED(resource_rss_high)`（一次；不重试、不降墙）。
