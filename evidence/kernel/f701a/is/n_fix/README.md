# F701-a-IS · N 修正（采集界语义化）证据索引（2026-11-15）

> **裁决来源**：人类 N 口径裁决（2026-11-15）——`MAX_SUBTREE_NODES=64` **不得**继续作为产品语义硬上限；
> 本阶段基线最高 160；N=200 `out_of_scope`；FPS 改帧时间口径（不锁 60/不惩罚 >60）。
> **性质**：静态/单元验证（renderer-browser，F40 唯一入口）。**未做 live**（P0 未排除）。

## 1. 代码改动（只有授权文件）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts` | ① `DEFAULT_SUBTREE_COLLECT_LIMIT=256`（**≥160**，集中读取点 `resolveSubtreeCollectLimit()`，可被 `globalThis.__eureka_subtree_collect_limit` 覆盖）；② `MAX_SUBTREE_NODES` 标 `@deprecated` 且**不再**作为截断依据（值 = 默认界）；③ BFS 增加 `timeBudgetMs` + `truncatedReason('limit'|'time_budget')` + `nextParents` + `visitedIds`（续采不重复）；④ hook 返回面新增 `truncatedReason` / `nextParents`（显式"还有更多"） |
| `.../services/subagent/__tests__/R3TruncationOrphan.r3.test.ts` | 删除「`MAX_SUBTREE_NODES===64`」产品语义断言；65 行用例改**显式 limit=64**（契约保留，非放宽）；新增「默认界 ≥160 / 可配置 / 160 真实采集 / 时间预算 / 续采不重复不丢」；混合 fixture 改「分页 + 续采补齐」；hook 用例用 `globalThis` 覆盖界 |

> **未改动**：其他 cherry 文件（0）、`CodeToolsService.run()`（0）、模块12 产品文件（0）、`public/`（0）。

## 2. 红先证（断言原文；全部实际跑过）

| # | 反事实 | 断言（必须 throw） | 结果 |
|---|---|---|---|
| ① | 旧「产品上限=64」 | `expect(() => expect(MAX_SUBTREE_NODES).toBe(64)).toThrow()` + `expect(() => expect(childSessions).toHaveLength(64)).toThrow()`（160 采集） | **PASS**（红成立） |
| ② | 超限静默丢弃 | `expect(() => expect(r.truncated).toBe(false)).toThrow()`；同时 GREEN：`truncatedReason==='limit'`、`nextParents` 非空、`seen` 守恒 | **PASS** |
| ③ | 续采重复 | 不传 `visited` 续采 ⇒ `expect(() => expect(new Set(ids).size).toBe(ids.length)).toThrow()`；GREEN：传 `visitedIds` 合并 160 唯一 | **PASS** |
| 附 | 守恒等式 | 人为 `seen+1` ⇒ throw | **PASS**（既有） |

## 3. 执行证据（F40）

| 项 | 值 |
|---|---|
| case | `is_nfix`（`--project renderer-browser`） |
| run_id | `20261115T150756Z_21836` |
| 结果 | **PASS**；`24/24` tests；`wall_actual=3.53s`（runner）/ `4.183s`（adapter） |
| 证据 | `runs/20261115_nfix_r1/`（`summary.json` + `vitest.json` + 九件套 `f40/is_nfix/`） |

## 4. N=160 可达性 / N=200 未测

- **N=160**：默认界真实采集 **160**（`childSessions.length===160`、`omitted=0`、`truncated=false`），受控 fixture（真实 BFS 查询，非合成返回值）。
- **N=200**：**未测**（`out_of_scope`；`v4_freeze.json r2.out_of_scope=[200]`）；测试文件内以注释标注，不伪造。
- 页面上限（≥160）由 `resolveSubtreeCollectLimit()` 保证；>256 时 `truncated=true` + `nextParents`（显式，不静默丢）。

## 5. 类型检查（诚实口径）

`tsc --noEmit -p tsconfig.web.json`（cherry，经 Python→node）：**rc=2，62 个既有 `TS6307` 项目 file-list 配置错误**（跨 `modules/模块12` 与 `src/main` 的既存问题）；**本次改动文件 0 error**。不据此宣称全仓 typecheck 绿。

## 6. 未证明 / 残余

- **未 live**（P0 冻结根因未排除）；无 N/SLO 实测。
- `nextParents`/`truncatedReason` 已透出 hook，但**UI「加载更多」未接**（无授权文件；属后续波次）。
- 时间预算默认 2000ms（覆盖 160 顺序查询；200ms 为候选下限示例），**未做 live 标定** → `未证明`。
- N>160 `out_of_scope`（人类裁决）；N=200 无数据。


## 7. 复核 A–D 修（2026-11-15 第二轮）

| 项 | 处置 | 证据 |
|---|---|---|
| A V4 r2 残片 | 4_freeze.json：decision_scope 去 200 加 out-of-scope-200；slo[] 删 200 行、FPS→帧时间（旧值 deprecated_diagnostic_only）；rozen_at 换 r2 + 
1_frozen_at。备份 4_freeze_r2_pre_cleanup.json | 4/v4_record.md §9 |
| B 单次 await 超时 | withQueryTimeout（Promise.race + timer 清理）；超时 queryTimeouts+1 / 	ime_budget / 父入 
extParents；不计入三桶（守恒）；行循环每 64 行查预算 | 代码 + Node 探针 |
| C resume 去重上限 | 
esumeParents Set 去重 + 上限 ≤limit + 稳定序 | 代码 + Node 探针 |
| D 行号口径 | 注释/锚点改符号（DEFAULT_SUBTREE_COLLECT_LIMIT / deprecated MAX_SUBTREE_NODES）；注明行号漂移以符号为准 | subs/* |

**证据**：Node 探针 
uns/debug_node2（PASS，B/C 2/2）；浏览器 
un_id=20261115T152746Z_24580 **BLOCKED(resource_rss_high)**（未重试/未降墙）；上轮浏览器基线 20261115T150756Z_21836 PASS 24/24（B/C 前，仅对照）。
**红先证**：① queryTimeouts===0 必 throw（悬挂不被预算打断）；② calls>3 / 含 zzz 必 throw（去重/上限）。


## 8. 复审第二轮（A 阻断 / C bug / D 残片）

- **A**：make_v4_freeze.py 改为 **r2 生成器**（帧时间 SLO / 无 200 / 固定 r2 时间）；新增 --check；**幂等**：连续两次生成 sha256 不变（029345275d8105d…）；--check = CHECK_PASS r2 (no drift)。4_record §2 更新为 [10,20,50,100,160] + out_of_scope=[200]。
- **C**：
esumeCap = max(1, limit+1)；新用例（root→{a,b,c} + 各一子，limit=2）多轮续采 **a1/b1/c1 全在**；旧 cap=limit 切片续采 ⇒ 丢 b1（RED 成立）。
- **D**：freeze human_decision_20261115.source 改符号口径。
- **B（可选）**：hook 透出 queryTimeouts。

**证据**：Node 
un_id=20261115T153547Z_29284 PASS（3/3，2.03s）；浏览器 20261115T153552Z_14040 BLOCKED(resource_rss_high)（未重试/未降墙）。
