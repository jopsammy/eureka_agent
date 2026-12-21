---
timestamp: "2026-10-23 23:55:00"
issue_id: "模块0-20261023-R1-03"
status: "已完成（叶交付；未宣称组/W1-β 闭合）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.r1AbsentUnknown.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f19e2.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f20b3.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.f20b3nest.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.r15bc.test.ts"
affected_modules: ["模块0"]
---

# R1-3 主进程缺席 → unknown（W1-β / G1 状态真相组 · 叶交付报告）

> 本报告只覆盖本叶（R1-3）。**不宣称 G1 / W1-β 闭合**；组级收口由 G1 lead 执行。

## 0. 结论

**本叶可判闭合（叶级）**。核心翻转：`settleTaskChildFromKernelTruth` 在「治理真无记录 +
核 busy 表不含 + 父侧权威守卫返回 null（无独立收口证据）」时，由 fall-through
`succeeded` 改为 `{ ok: true, status: 'unknown' }`（fail-closed，有证据的结论）。
合法完成路径（协调器终态 / busy 真观测 / 父 task part completed / 出生宽限窗）全部保留。

未闭合/残留 → §8。

## 1. 组级契约映射

| 组级契约 | 本叶落点 | 证据 |
|---|---|---|
| `busy` 只能来自真实 `session.status=busy` 观测 | `:4153-4156`（busy 表命中 ⇒ running）、`:4157-4172`（busy 不含不再默认成功） | A3-03（busy 含 ⇒ running，父端点零调用）；A3-01（busy 不含 ⇒ unknown） |
| `completed/succeeded` 仅在先有 running/busy 证据，或父侧 task part `completed` / 协调器终态 / 持久块 DONE 等独立证据时成立 | `:4134-4148`（协调器 succeeded/failed 采信）、`:4086-4088`（父 part completed ⇒ succeeded） | A3-02（completed ⇒ succeeded）；R-A-4 保持绿 |
| 无独立证据 ⇒ `unknown`（fail-closed），不得默认 succeeded | `:4157-4172`（守卫 null ⇒ unknown） | A3-01a/01b/05（RED→GREEN） |
| 无证据不可用「超窗 / 缺席 / 不在 busy」洗成 succeeded | `:4159-4172`；`settleFromParentTaskPart` null 语义 = 无证据（`:4030-4043`） | A3-01b（超 GRACE + 无父 part ⇒ unknown） |
| 不改 schema；不新增 `cause`；不新增第二状态源；不伪造证据 | 仅返回既有 `GovernanceChildStatusResult.status='unknown'`（类型已允许 `status?: string`） | `packages/shared/agents/types.ts:154-163` 未改；无新状态源 |

## 2. 改前 / 改后（`file:line`）

**产品（唯一生产改动文件）**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`

| # | 改前 | 改后 | 性质 |
|---|---|---|---|
| 1 | `:4152` `return { ok: true, status: 'succeeded', decision: '核态对账：task 类子会话回合已收口（kernel idle）' }` | `:4166-4172` 守卫 null ⇒ `{ ok: true, status: 'unknown', decision: '核态对账：task 类子会话无独立收口证据（unknown，fail-closed）' }` | 缺陷点翻转（本叶核心） |
| 2 | `:4101-4109` ③ 分支注释「超窗维持旧口径 succeeded…」 | `:4102-4109` ③ 分支注释改为「超窗 ⇒ unknown（R1-3 反转）」+ **旧口径原文引文保留** | 注释纠正（留引文） |
| 3 | `:4030-4035` `settleFromParentTaskPart` 注释「任何异常 ⇒ null（fall-through 调用方旧口径 succeeded…）」 | `:4030-4043` 明确 null = **无证据信号**、调用方结算 unknown + **旧口径原文引文保留** | 注释纠正（留引文） |

**未改动**：`settleFromParentTaskPart` 返回 `null` 的语义（`:4044-4095` 全部路径与返回值保持原样）；
`getGovernanceChildStatus` 六态 fail-closed（`:3644-3686`）；`queryGovernanceChildStatusChain`
（`:3595-3642`）；`resolveRestoreFrameStatus`（`:6270-6293`，仍只消费 running/succeeded/failed）。

**hook**：`src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts` **未改动**（理由见 §4）。

## 3. RED → GREEN 证据（先红先证，两跑制）

新增测试：`src/main/services/agents/services/__tests__/EurekaAgentService.r1AbsentUnknown.test.ts`
（main project glob 自动包含；**未改** `vitest.config.ts`）。

| 用例 | 判据 | RED（修前） | GREEN（修后） |
|---|---|---|---|
| R1-C1-A3-01a | 治理 `ok:false` + `ses_*` + busy 不含 + agents.db 行缺失 ⇒ `{ok:true,status:'unknown'}` | ✅ 红（实际 `succeeded`，`AssertionError`，log `:165`） | ✅ 绿 |
| R1-C1-A3-01b | 父锚在场 + 超 GRACE(200s) + 父侧无 part ⇒ `{ok:true,status:'unknown'}` | ✅ 红（实际 `succeeded`，`:179`） | ✅ 绿 |
| R1-C1-A3-05 | 无独立证据 ⇒ `not succeeded` 且 `not failed` | ✅ 红（`expected 'succeeded' not to be 'succeeded'`，`:187`） | ✅ 绿 |
| R1-C1-A3-02 | 父 task part `completed` ⇒ `succeeded`（合法路径反事实锚） | ✅ 绿（修前即正确，防回归） | ✅ 绿 |
| R1-C1-A3-03 | busy 表含 ⇒ `running`，父消息端点零调用 | ✅ 绿 | ✅ 绿 |
| R1-C1-A3-04 | 出生 10s < GRACE + 无父 part ⇒ `running`（不回归） | ✅ 绿 | ✅ 绿 |
| R1-C1-A3-N1 | `it.fails` 恒真防护：completed 却断言 unknown ⇒ 期望 `AssertionError`（区分力） | ✅ 通过（按设计） | ✅ 通过 |

- RED log：`test_reports/f27/r1/wp-c/red_r1AbsentUnknown.log` — exit=1，`3 failed | 4 passed (7)`，墙钟 **4.4s**。
- GREEN log：`test_reports/f27/r1/wp-c/green_r1AbsentUnknown.log` — exit=0，`7 passed (7)`，墙钟 **4.4s**。

## 4. hook 未改动（必要性与契约核对）

- 读面 `projectSubagentState(...).isRunning` 只认同 `spawning/running/settling`；`unknown` 为终态
  （`subagentState.ts:119`），**不会**被当作 running。
- 写面：`ingestMadokaStatus(childId,'unknown')` 经 `mapMadokaStatus` 返回 `null` ⇒ **no-op**
  （`subagentState.ts:316-333`、`:586-590`）——**不会**把 unknown 洗成 running/succeeded；
  既有「unknown 记录放行反查 + 权威 running 重开（`reopenMadokaStatus`）+ 15s 冷却
  （`DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS=15000`）」逐字保留（`useRunningDelegatedSessions.ts:20,69-86`）。
- 消费面核对（只读追踪，不改）：`AgentChat.tsx:471-485,552-582`（`ok:true` 但状态词表外 ⇒ 不结算、
  不记运行证据）；`gateState.ts:618-642`（`{ok:true,status:'unknown'}` **已是** fail-closed 无证据口径）；
  `isGovernanceChildBusy`（`:4346-4354`）对 unknown 仍判「非 busy」（= 非成功，停止确认语义不变）。
- 结论：hook **无需改动**（新增改动会引入非必要风险与第二写面）。

## 5. 既有测试复跑（逐文件，exit/计数/墙钟/日志）

命令统一：`python test_reports/f27/r1/wp-c/run_vitest.py <project> <log> <file...>`
（Python `subprocess` → `node.exe` + `node_modules/vitest/vitest.mjs`，cwd=cherry realpath，无窗旗标，deadline 240s）。

| # | project | 文件 | exit | 计数 | 墙钟 | 日志 |
|---|---|---|---|---|---|---|
| 1 | main | `EurekaAgentService.r1AbsentUnknown.test.ts`（新增） | 0 | `7 passed` | 4.4s | `green_r1AbsentUnknown.log` |
| 2 | main | `EurekaAgentService.c13ShortCircuit.test.ts` | 0 | `13 passed` | 10.8s | `green_main_c13ShortCircuit.log` |
| 3 | main | `EurekaAgentService.f20b3.test.ts` | 0 | `16 passed` | 5.0s | `green_main_f20b3.log` |
| 4 | main | `EurekaAgentService.f20b3nest.test.ts` | 0 | `7 passed` | 4.2s | `green_main_f20b3nest.log` |
| 5 | main | `EurekaAgentService.e1e2.test.ts` | 0 | `8 passed` | 7.0s | `green_main_e1e2.log` |
| 6 | main | `EurekaAgentService.f19e2.test.ts` | 0 | `9 passed` | 4.5s | `green_main_f19e2.log` |
| 7 | main | `r15bc`（反向锁承载文件） | 0 | `15 passed` | 4.4s | `green_main_r15bc.log` |
| 8 | renderer-browser | `hooks/agents/__tests__/Fva4B5UnknownRowIngest.test.tsx` | 0 | `2 passed` | 4.8s | `green_hook_Fva4B5UnknownRowIngest.log` |
| 9 | renderer-browser | `hooks/agents/__tests__/useDelegatedSessions.test.tsx` | 0 | `11 passed` | 5.2s | `green_hook_useDelegatedSessions.log` |
| 10 | main | 额外回归批 1：`f20b4m` + `actorGate` + `d4runningstate` + `r18j2` | 0 | `45 passed` | 5.0s | `green_main_extra_batch.log` |
| 11 | main | 额外回归批 2：`f19r4` + `f27ClusterActions` + `subagentRestoredReplay` + `kernelMirrorR17` | 0 | `40 passed` | 5.0s | `green_main_extra_batch2.log` |

合计：**173 passed / 0 failed**（含新增 7 条）。单批均 ≤ 11s，远低于 5min 上限。

## 6. 反向锁旧期望处理（逐字保留引文 → 改 unknown；未删测试、未放宽断言）

> 口径：先把「旧口径：超窗/缺席 ⇒ succeeded；R1-3 反转为 unknown（fail-closed）」原文引文写入注释，
> 再把期望改为 `unknown`；**断言强度不降**（新增 `not.toBe('succeeded')` 或保留决策串断言）。

| 文件:行（改后） | 旧期望原文（引文已入注释） | 处理 |
|---|---|---|
| `EurekaAgentService.f19e2.test.ts:111-126` | `expect(r).toMatchObject({ ok: true, status: 'succeeded', decision: expect.stringContaining('kernel idle') })` | 改 `status:'unknown'` + `decision` 含 `'unknown'` + `not.toBe('succeeded')`；`governanceHits=1 / busyHits=1` 计数断言**不变** |
| `EurekaAgentService.f20b3.test.ts:213-222`（R-A-7） | 同上（`succeeded` + `kernel idle`） | 改 `unknown` + `not.toBe('succeeded')` |
| `EurekaAgentService.f20b3.test.ts:224-235`（R-A-8 第二例） | `expect(r2).toMatchObject({ ok: true, status: 'succeeded' })` | 改 `unknown`；第一例（宽限窗 running）**不变** |
| `EurekaAgentService.f20b3nest.test.ts:385-407`（A4 aged） | `expect(aged).toMatchObject({ ok: true, status: 'succeeded', decision: expect.stringContaining('kernel idle') })` | 改 `unknown` + `not.toBe('succeeded')`；新鲜宽限窗 `running` + `msgHits=1` TTL 断言**不变** |
| `EurekaAgentService.r15bc.test.ts:375-379`（TTL 到期） | `expect(r2).toMatchObject({ ok: true, status: 'succeeded' })` | 改 `unknown`；`gov=2 / busy=1` **不变**（被证对象 = 负缓存 TTL） |
| `EurekaAgentService.r15bc.test.ts:406-415`（单飞） | `expect(a/b).toMatchObject({ ok: true, status: 'succeeded' })` | 改 `unknown`；`gov=1 / busy=1` **不变** |
| `EurekaAgentService.r15bc.test.ts:434-443`（busy 单飞） | 同上 | 改 `unknown`；`busy=1` **不变** |

**合法路径反事实锚（保持不变，全部绿）**：f20b3 `R-A-4`（父 part completed ⇒ succeeded）、
`R-A-5`（busy ⇒ running）、`R-A-6`（宽限窗 ⇒ running）；f20b4m `R-M1-B`（completed ⇒ 帧 status
succeeded）。

**口径差异登记（重要，供 G1 lead 核）**：派单 §5 第一项写作
`EurekaAgentService.e1e2.test.ts:111`，但其描述的用例原文（「task 类（治理真无记录）+ 核 busy
不含 ⇒ ok:true succeeded + kernel idle decision」）实际位于 **`EurekaAgentService.f19e2.test.ts:111`**。
`e1e2.test.ts` 全文件**不存在**此类 succeeded 反向锁（C 组走协调器 failed 路径，未受影响）。
已按**内容匹配**处理 `f19e2:111`，`e1e2.test.ts` **零改动**（复跑 8 passed）。另发现并处理了派单未列出
的两处同类反向锁：`r15bc` 3 处（其被证对象为负缓存/单飞，状态值随本叶反转，计数断言未动）。

## 7. typecheck

Python subprocess → `node.exe` + `node_modules/@typescript/native-preview/bin/tsgo.js`
（`--noEmit -p <tsconfig> --composite false`，cwd=cherry，单腿 deadline 290s）。

| 腿 | exit | 墙钟 | 日志 |
|---|---|---|---|
| `typecheck:node`（`tsconfig.node.json`） | 0 | 3.7s | `typecheck_node.log` |
| `typecheck:web`（`tsconfig.web.json`） | 0 | 18.0s | `typecheck_web.log` |

两腿均 **0 错误**。

## 8. `asOf` 说明

**不涉及**。本叶未触碰任何 registry 时间戳写入面：产品改动只改变 `GovernanceChildStatusResult.status`
字符串；`subagentState` 的 `asOf` 单调性由既有 `driveTo/apply` 单点保证（未改）；hook 未改。

## 9. 残留 / 当前不可判定 / 回退点

**残留（交 G1 lead / 后续集成）**：

1. **hook 端 unknown 落态策略**：hook 对权威 `unknown` 为 no-op（见 §4）。若集成层（R1-4）要求
   「权威 unknown ⇒ 行显式落 unknown」，需另经 s0601/契约路径评估 `mapMadokaStatus('unknown')`
   或改用 `ingestBlockStatus(childId,'unknown')`（**本叶写面与派单均未授权**，故不做）。
2. **负缓存不缓存 `ok:true unknown`**：`isNoEvidenceGateFailure` 仅收 `ok:false`（`:3553-3557`），
   故缺席行每次反查仍打桥/核；hook 15s 冷却与 gate 侧节流为既有界。**未改**（改则触及门控语义）。
3. **`resolveRestoreFrameStatus` 仍不发 status**（`settleFromParentTaskPart` null ⇒ 帧无 status
   = UNKNOWN 缺省）：与本叶一致，属 R1-4/渲染层口径，本叶不动。
4. 派单 §3.6「`asOf` 单调」：不涉及（§8）。

**当前不可判定**：无。

**回退点（文件级快照，工作区 main 无 commit）**：
- `test_reports/f27/r1/snapshots/pre/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
- `test_reports/f27/r1/snapshots/pre/cherry-studio-v1.9/src/main/services/agents/services/__tests__/`（含
  `EurekaAgentService.e1e2.test.ts` / `f19e2` / `f20b3` / `f20b3nest` / `r15bc` 改前副本）
- `test_reports/f27/r1/snapshots/pre/cherry-studio-v1.9/src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts`
- 校验清单：`test_reports/f27/r1/snapshots/pre/MANIFEST.sha256.json`

**快照范围差异（显式登记）**：`snapshots/pre/.../__tests__/` 只含 `c13ShortCircuit / e1e2 / f19e2 /
f20b3 / f20b3nest` 五件；**`r15bc.test.ts` 不在 pre 快照范围**（派单 §5 未列、快照采集时不在清单）。
其回退依据 = 本报告 §6 表中三处逐字旧期望引文（改动仅「期望值 succeeded → unknown + 注释」，
无产品/结构变更）；如需硬回退，按引文替换回 `succeeded` 即可。`r1AbsentUnknown.test.ts` 为新增文件，
回退 = 删除该文件。

**未触碰**：`vitest.config.ts`、`subagentCallbacks.ts`、`subagentState.ts`、`clusterTree.ts`、
`ClusterTreeTrigger.tsx`、`u0_*.py`、`public/**`、`opencode/**`、`.trae/**`、`AGENTS.md`、
`current-note.md`；未启 dev/核/桥；未跑 MDLT/CDP/playwright；未做 git commit。

## 10. 复算命令

```powershell
# RED / GREEN（本叶新用例）
python d:\eureka_agent\test_reports\f27\r1\wp-c\run_vitest.py main red_r1AbsentUnknown src/main/services/agents/services/__tests__/EurekaAgentService.r1AbsentUnknown.test.ts
python d:\eureka_agent\test_reports\f27\r1\wp-c\run_vitest.py main green_r1AbsentUnknown src/main/services/agents/services/__tests__/EurekaAgentService.r1AbsentUnknown.test.ts
# typecheck
python d:\eureka_agent\test_reports\f27\r1\wp-c\run_typecheck.py node
python d:\eureka_agent\test_reports\f27\r1\wp-c\run_typecheck.py web
# 日志摘要（ANSI 剥离 + exit/计数/墙钟）
python d:\eureka_agent\test_reports\f27\r1\wp-c\summarize_logs.py
```
