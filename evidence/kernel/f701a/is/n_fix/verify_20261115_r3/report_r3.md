# F701-a-IS · N 修正 A/C/D(+B) 终检报告（第三轮续接；2026-11-15）

> 复核叶：N 修正独立复核叶（第三轮续接，fresh 视角；非实现者）→ 向 F701-a-PL 汇报。
> 召回：`G0-zero-mask-meta-discipline-ritual` / `popper-sword` / `popper-sword-coding` 每节点显式召回。
> 只读 + 可跑测试；写面 = `test_reports/f701a/is/n_fix/verify_20261115_r3/**`。**不采信实现者自述**。

## 0. 结论

**A / C / D（+B）= `全部关闭`。**

- A：生成器已 r2 化；两次生成 sha 不变；`--check` 无 drift；人为篡改可报 `CHECK_FAIL`；当前 freeze/生成器/§2 无 200 残留（仅备份/历史段/裁决材料保留）。
- C：`resumeCap=max(1,maxNodes+1)`；独立 4 分支结构多轮续采 `a1/b1/c1/d1` 全在且无重复；旧 cap 模拟与 M6 变异均实际丢 `c1`（RED 成立）。
- D：`human_decision_20261115.source` 已符号化；`v4` 目录仅 `v4_freeze_r2_pre_cleanup.json`（历史备份）保留 `useChildSessions.ts:30`。
- B（可选）：`queryTimeouts` 已进 collector 结果 + hook interface/state/applyEmpty 重置/return。
- 非阻断事实：浏览器全量重跑一次 `BLOCKED(resource_rss_high)`（未重试/未降墙）；不以 Node 证据替代浏览器绿。

## 1. A：生成器 / 幂等 / `--check` / 200 残留

| 项 | 实测 | 判定 |
|---|---|---|
| 生成器 r2 化 | `make_v4_freeze.py:86-160`：`n_levels=[10,20,50,100,160]`、`out_of_scope=[200]`、`slo_frame_time_*`、`fps_*_legacy{deprecated_diagnostic_only}`、`frozen_at=R2_FROZEN_AT`、`r1_frozen_at/r2_frozen_at`、`source` 符号口径 | ✅ |
| 幂等（两次生成） | run1 exit 0 → sha `f029345275d8105d606c9d85933e1d898dc8bbea282e2cc787545e1cdf0d9781`；run2 exit 0 → **同 sha**；与生成前同 sha | ✅ |
| `--check` 无 drift | `python make_v4_freeze.py --check` → `CHECK_PASS r2 (no drift)`，exit 0 | ✅ |
| `--check` 能报 drift | 临时把 `n_levels[0]` 改为 11 → `CHECK_FAIL drift_fields=['n_levels']`，exit 1；随后从本目录备份恢复，sha 回到 `f029…`，再 check → PASS | ✅ |
| 生成器与 freeze 一致 | 两次生成后 freeze sha 与生成前一致；`--check` 语义相等 | ✅ |
| `v4_record.md §2` | `:31` 改为 `[10,20,50,100,160] / 21（out_of_scope=[200]；r2 现行）`；`:40-43` 给出生成/校验/幂等命令且实测可用 | ✅ |

**200 / fps_p50 残留扫描**（`v4` 目录，排除历史段/备份）：

- **当前 `v4_freeze.json` / `make_v4_freeze.py` / `v4_record.md §2`：无违规残留**。命中项均为语义/诊断：
  - `out_of_scope:[200]`、`out-of-scope-200`、`n_200:"out_of_scope"`（A1/A2 要求）；
  - `d_commit_p95_ms:200`（毫秒值，非 N 档）；
  - `fps_p50_legacy`（A2 要求降级字段）。
- 历史/备份（允许保留）：`v4_freeze_r1_backup.json`、`v4_freeze_r2_pre_cleanup.json`（含 200/`fps_p50`）；`v4_record.md` §1/§4（已标「历史（r1）」）、§8.1 r1 对照列、§9 before 列；`v4_decision_materials.md`（裁决材料历史）。

## 2. C：resumeCap 与「续采不丢」

| 项 | 证据 | 判定 |
|---|---|---|
| cap = `max(1,maxNodes+1)` | `useChildSessions.ts:158`；`:164` 达 cap break | ✅ |
| 去重 + 稳定序 | `resumeSeen` Set `:157`；输入序 push `:160-165`；探针 limit=3 → calls `p-1/a/b/zzz`（cap=4，`yyy` 被 caps 丢弃） | ✅ |
| 多轮续采不丢/不重复（实现者用例） | `R3TruncationOrphan.r3.test.ts:473-521`：root→{a,b,c}、limit=2 多轮 ⇒ `a1/b1/c1` 全在、无重复；旧 cap slice 红先证 | ✅ |
| 独立构造（4 分支，limit=3） | 本目录 `probe_r3.node.ts`：root→{a,b,c,d} 各一子；多轮 3 轮 ⇒ ids=`[a,a1,b,b1,c,c1,d,d1]`，唯一 8/8；`first.nextParents=[p-1,a,b,c]`（=limit+1） | ✅ |
| RED（旧 cap 真会丢） | 同探针旧 cap 模拟（slice 到 limit=3）⇒ partial 缺 `c1`；**M6 变异**（`maxNodes+1 → maxNodes`）多轮后 `ids=[a,a1,b,b1,c,d,d1]` **缺 c1**、3 轮后 `nextParents=[]` 且 `truncated=false`（静默丢） | ✅ RED 实际红 |
| 重复检查 | 传 `visited` 时无重复（原 160 续采用例 160 唯一；独立多轮 8 唯一） | ✅ |

## 3. D：行号口径

| 项 | 证据 | 判定 |
|---|---|---|
| `v4_freeze.json.human_decision_20261115.source` | 现为 `"符号 DEFAULT_SUBTREE_COLLECT_LIMIT（行号会漂移，以符号为准）"` 等 3 条 | ✅ |
| `grep "useChildSessions.ts:30"` in `v4` | 仅 `v4_freeze_r2_pre_cleanup.json:206`（清理前历史备份） | ✅（历史备份允许） |
| hook 注释 | `useChildSessions.ts:33-36` 符号口径 | ✅ |

## 4. B（可选）：`queryTimeouts` 透出

| 层 | 证据 | 判定 |
|---|---|---|
| collector result | `useChildSessions.ts:87`、`:172/:190/:244` | ✅ |
| hook interface | `:260`（`UseChildSessionsResult.queryTimeouts: number`） | ✅ |
| hook state | `:275` `useState(0)` | ✅ |
| applyEmpty 重置 | `:297` `setQueryTimeouts(0)` | ✅ |
| reload 写入 | `:324` `setQueryTimeouts(result.queryTimeouts)` | ✅ |
| return | `:424` 返回 `queryTimeouts` | ✅ |

## 5. 独立重跑（F40；120/120/30/30）

| 用例 | run_id | 状态 | 墙 | 证据 |
|---|---|---|---|---|
| Node regression（B/C/160/多轮/旧 cap） | `20261115T153809Z_15228` | **PASS** | 4.198s 整轮（3 case） | `runs/adapter_node/` |
| Node mutants（M1–M6） | 同上（第 2 case） | **PASS**（6/6 红确认） | 同上 | 同上 |
| 实现者 B/C 三测试（真实文件+真实 hook，node env） | 同上（第 3 case） | **PASS**：collected 27 / passed 3 / failed 0 / pending 24 | 同上 | 同上 |
| 第二跑（一致性） | `20261115T153907Z_4100` | **PASS**（除 b1 elapsed 66/70ms 外逐字一致；mutants 逐字一致） | 2.116s | `runs/adapter_node_r2/` |
| 浏览器全量（一次，未重试） | `20261115T153819Z_9436` | **BLOCKED(resource_rss_high)**（峰值 1019.7MB；avail_min 9624MB） | 6.28s | `runs/adapter_browser/` |

- RED/GREEN：M1 old64→采集 64；M2 静默→`truncated=false/reason=null`；M3 忽略 visited→200/100；M4 无 timeout→`hung`；M5 无 clearTimeout→`created=1,cleared=0,leaked=1`；**M6 旧 cap→缺 c1（静默）**。全部实际红；正向 regression/B/C 全绿。
- 六值：Node/BC = PASS×3；浏览器 = BLOCKED×1（不写成产品红/绿）。

## 6. 器械自检

- 被核文件：hook `d272ae8dcb6d85103d1a5ceab0a1c29d4f5ea6de494203b0a4a0cf048e16b920`（425 行 / 20415B）；test `ce051c31761294ac74febf6c2bae85566d6f066baf19ef22ed38be1e8b9dc5eb`（570 行 / 25650B，27 个 `it`）；`make_v4_freeze.py` `21f2b310d570f9ab50fae0c56680163d177aeac3b031580a9525ceed932cdbef`（204 行）；`v4_freeze.json` `f029345275d8105d606c9d85933e1d898dc8bbea282e2cc787545e1cdf0d9781`（238 行）；`v4_record.md` `339cf0f8f26c65cb2124455f52b4063a8a55986c14a70d53ef5487fc9e7b2ec3`（138 行）。
- 生成器执行前备份：`verify_20261115_r3/v4_freeze.before.json`（sha `f029…`）；drift 测试后已恢复，最终 sha 与执行前一致。
- 变异 provenance：`m0_r3` 与真实源仅 import specifier 1 行差；m1–m6 与 m0_r3 各仅 1 处语义差（hash/diff 见 `instrument_selfcheck.json`）。
- 器械自检：B1 66–70ms 返回（预算 60ms）证明超时抢占；M4/M5/M6 证明「无超时/无清理/旧 cap」会变红（判据有区分力）；真实 B/C 3/3 与 Node 副本结论一致。

## 7. 边界声明

- **未起 live**；**未改产品/契约/public**。
- 生成器按任务要求执行两次（幂等，最终 sha 未变）；drift 测试临时改 JSON 后已从本目录备份恢复并复核。
- **F701-a 未闭合**；**R14 未跑**。
- 浏览器全量 = `BLOCKED(resource_rss_high)`（一次；不重试、不降墙）。
