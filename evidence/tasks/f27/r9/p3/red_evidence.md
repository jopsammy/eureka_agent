# P-3 红先证证据（R9 T0 · `subagent-intent` 帧）

**日期**：2026-10-27
**判据**：`EurekaAgentService.R9Intent.test.ts`（11 例）
**红先证手法**：把 `EurekaAgentService.ts` 临时还原为改前快照（`git` 无提交，快照 = 修改前逐字节副本，
MD5 `3B0995BA09A28725DE9851E3AA0E713F69EA4BF5ACD2206F4F22CEC111AB72F4`），用**同一份测试文件**跑；
期望红 = 所有 `intent` / `cancelled` 断言失败，而「治理 spawn 无 intent」「guard fail-closed」应保持绿
（后者与实现无关，用于证明判据不是整体恒假）。

## 红跑结果（改前实现）

- 命令：`python D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json --outputFile=... src/main/services/agents/services/__tests__/EurekaAgentService.R9Intent.test.ts`
- `rc = 1`；墙钟 **4.8s**
- `numTotalTests=11` / `passed=5` / `failed=6`；`numFailedTestSuites=` 4/5（describe 粒度）

失败的 6 例（全部为 intent / cancel 断言）：

| 用例 | 失败断言（原文） |
|---|---|
| a1 turn/task ⇒ intent→start | `expected [ 'subagent-start' ] to deeply equal [ 'subagent-intent', 'subagent-start' ]` |
| b turn/null ⇒ intent→cancelled + P0-4 | `expected [] to deeply equal [ 'subagent-intent', ?(1) ]` |
| c turn/throw ⇒ intent→cancelled | `expected [] to deeply equal [ 'subagent-intent', ?(1) ]` |
| a3 relay/task ⇒ publish intent→start | `expected [ 'subagent-start' ] to deeply equal [ 'subagent-intent', 'subagent-start' ]` |
| b2 relay/null ⇒ intent→cancelled + P0-4 | `expected [] to deeply equal [ 'subagent-intent', ?(1) ]` |
| c2 relay/throw ⇒ intent→cancelled | `expected [] to deeply equal [ 'subagent-intent', ?(1) ]` |

**保持绿的 5 例**（证明判据有区分力、非整体恒假）：

- a2 turn 治理 kind（name=geass）⇒ 仅 `subagent-start`
- a4 relay 治理 kind ⇒ 仅 `subagent-start`
- d1 guard 合法载荷 true（含 ref 空串）
- d2 guard 非法载荷 false（空 child/parent/id、restored!==unknown、type 错、atMs 非有限、source 错、subagent 非对象、null）
- d3 cancel guard（reason 冻结枚举、非空键、atMs 有限、type 精确）

## 绿跑结果（改后实现）

- 同一命令，`rc = 0`；墙钟 **4.1s**；`numTotalTests=11` / `passed=11` / `failed=0`。

> 结论：判据在改前红、改后绿，红侧失败点正是新增帧缺失（不是器械故障）。
