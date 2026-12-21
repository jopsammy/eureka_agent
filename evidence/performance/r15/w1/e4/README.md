# R15 W1-E4 · 停止链负向用例与并发复用取证

> 叶：W1-E4（R15 中层派发）。上游：E1/E2/E3 已闭合。
> 变更档：`.trae/documents/20261118_模块0_停止链负向用例.md`（issue_id `模块0-20261118-06`）。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（全部 case 走 F40）。
> 四锚已读（原文，2026-11-18 12:20）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`。

## 0. 结论（先行）

**契约/单测层：判据 1、2 为 PASS；判据 3 为 `当前不可判定`（查无强制点，交 W2-S7）。**
本叶不越级宣称 R15 闭合；live / MDLT 归 E5。

| # | 判据 | 三值 | 一句话证据 |
|---|---|---|---|
| 1 | 旧 run 不封新 run（停止链端到端） | **PASS（契约/单测层）** | run1 terminal 清 busy → run2 `session.status(busy)` 重新加入 → `probeKernelBusyForStop=true`，协调器两拍 busy 不结算（`unknown`）；反向无 run2 busy ⇒ fresh 确认 `false` 并结算（N1/N2） |
| 2 | `unknown ≠ stopped` | **PASS（契约/单测层）** | `pollBusy` 持续 `'unknown'` ⇒ 终态 `unknown` 且可重试；`interrupt='error'` ⇒ `unknown` 且可重试；E3 fresh 复核：mirror idle+fresh busy 不结算、fresh 不可达 ⇒ `unknown`（N3/N4/N5a/N5b） |
| 3 | 并发复用拒绝 | **当前不可判定** | 代码中**无**同 `childSessionId` 并发 use 的 typed 拒绝/阻断点；现状 = 幂等复用 + 天然 fork（§4 取证），不写通过用例，交 W2-S7 |

## 1. 假设 → 证据（file:line） → 判定

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | run1 终止后 mirror 清 busy 是一次性；停止确认可能把「刚清过」当 idle | 清 busy：`EurekaAgentService.ts:4175-4221`（terminal ⇒ `recordKernelBusyMirrorDelta(false)`）；新 run 重新加入：`:4223-4231`（`session.status busy/retry` ⇒ add）；停止确认 fresh 复核：`:4353-4355` → `:4276-4303`（mirror idle 必须 fresh）/`:4304-4326`（fresh 回退）/`:4327-4342`（不可达 unknown） | 成立（N1/N2 锁住） |
| H2 | Coordinator 的 unknown 语义可重试，且上层不改写 | `ChildSessionCoordinator.ts:88-89`（unknown 属终态）；`:216-219`（unknown 允许重试：删 state 重走）；`:233-252`（`'unknown'` 继续轮询至上限 → unknown；catch → unknown）；`:229-232`（interrupt error ⇒ unknown）。上层：`EurekaAgentService.ts:6196-6207` 仅在 **terminalContext + final=failed** 时改写 cancelled，**无 unknown→failed/cancelled/succeeded 分支**；`:6253` 原样返回 `...final` | 成立（N3/N4 锁住） |
| H3 | 并发复用可能无任何强制点 | `ChildSessionCoordinator.ts:182`（已订阅 ⇒ `{ok:true}` 幂等复用）；`SessionService.ts:1165-1204`、`:1271-1291`（同 `agent_session_id` 去重返回既有 cherryId）；`EurekaAgentService.ts:3352`（child relay 已存在 ⇒ 静默 return）、`:3611`（bridge 已建 ⇒ return）；`u0_kernel_adapter.py:1808-1895`（每次 `POST /session` 新建，不复用 id） | 成立 → 判据 3 `当前不可判定` |

## 2. 改动清单

- **新增（仅测试）**：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.r15Negative.test.ts`（6 例：N1/N2/N3/N4/N5a/N5b）。
- **未新增产品钩子**：复用既有 `__getKernelBusyMirrorSnapshotForTest` / `probeKernelBusyForStop` / `globalEventStream`。生产语义零改动。
- **未写 Python 新用例**：判据 1 的桥/适配 run 作用域已由 E1 覆盖（13/13）；本判据的未覆盖面在 mirror/停止确认，属主进程。重跑 E1 路径仅作回归（§5），不重写。

## 3. 红先证（两跑制 / 手法 7 消融）

完整实现下 6/6 绿（`f40/green_negative_final/**`）。因三条判据在当前实现已成立，RED 采用**单点消融**证明判据有区分力；每次消融后**立即还原**并哈希校验。

| RED | 消融点 | 失败用例（原始断言） | 证据 |
|---|---|---|---|
| RED-1a | `ChildSessionCoordinator.ts:239` → `if (probe !== true)`（unknown 当已停） | N3：`expected 1 to be 3`（首拍 unknown 即结算，未继续轮询）；N5b 同步失败 | `logs_red_unknown_poll/vitest.stdout.log`；`f40/red_unknown_poll/**` |
| RED-1b | `ChildSessionCoordinator.ts:229-232` 删除 interrupt error 早退 | N4：`expected 1 to be +0`（interrupt error 后仍轮询并结算） | `logs_red_interrupt_error/vitest.stdout.log`；`f40/red_interrupt_error/**` |
| RED-2 | `EurekaAgentService.ts:4177-4178` 插入 `if (terminalEvent) return`（终止不清 busy，pre-E2/F-3 形态） | N1/N2/N5a/N5b：`expected ['ses_*'] to not include 'ses_*'` | `logs_red_terminal_clear/vitest.stdout.log`；`f40/red_terminal_clear/**` |
| RED-3 | `EurekaAgentService.ts:4280` → `const fresh = false`（取消 E3 fresh 复核） | N2/N5a/N5b：`expected 1 to be 2` / `expected 1 to be 2` / `expected 1 to be 3`（首拍直接结算） | `logs_red_fresh_recheck/vitest.stdout.log`；`f40/red_fresh_recheck/**` |

**红归因锚三件套（汇总）**

- 缺陷栈：消融点 file:line 上表；失败断言全部落在**产品行为断言**（poll 次数/终态/继续轮询），非测试基础设施。
- 日志行：`logs_red_*/vitest.stdout.log` 的 `×` 行与 `expected ...` 原文。
- 状态快照：N1 `afterTerminal=[] → afterRun2=['ses_n1']`；N3 `polls=1`（消融）vs `polls=3`（完整）；N5b `finalState=failed`（消融）vs `unknown`（完整）。
- 归因论证：每次消融只改一个语义点，失败集合与消融点一一对应；还原后同断言 6/6 绿。

**消融还原（哈希）**

| 文件 | 初始/最终 SHA256 | 结论 |
|---|---|---|
| `ChildSessionCoordinator.ts` | `008DD31BEF8DC8E9BEA04D66BFA167D9F7401C959B1594096E3B859034BBAAFC` | 与消融前逐字节一致 |
| `EurekaAgentService.ts` | `AE1E12F9E0D595670031DFA5ACE9F43A4DCFDF72FAFF5BC21B13AEE8B57550EB` | 与消融前逐字节一致 |

`grep ABLATION` 于两文件零命中。

## 4. 判据 3 取证（并发复用：无强制点）

| 层 | file:line | 行为 | 是否拒绝 |
|---|---|---|---|
| `ChildSessionCoordinator.start` | `ChildSessionCoordinator.ts:182` | `unsubscribers.has(id)` ⇒ `{ok:true}` | **否**（幂等复用，非拒绝） |
| `ChildSessionCoordinator.stop` | `:196-222` | 进行中确认共享同一 promise；unknown 可重试 | 否（幂等/重试） |
| `SessionService.registerChildSession` | `SessionService.ts:1165-1204`；`:1271-1291` | 同 `agent_session_id` 返回既有 cherryId；唯一冲突竞态同 | **否**（幂等去重） |
| `SessionRelay.registerChildRelay` | `EurekaAgentService.ts:3352` | 已存在 ⇒ 静默 return | **否** |
| `SessionRelay.startChildStreamBridge` | `EurekaAgentService.ts:3611` | `bridgedChildren.has` ⇒ return | **否** |
| 宿主 `spawn_subagent` | `u0_kernel_adapter.py:1808-1895`（尤其 `:1811-1813`） | 每次 `POST /session` 新建子会话 | 不适用（天然 fork，不复用 id） |

**结论**：未发现「同一 `childSessionId` 并发 use」的 typed error / 状态不变阻断点。`start` 的 `{ok:true}` 是**幂等复用**（同一订阅/同一运行），不是「拒绝」。判据 3 = `当前不可判定`；**不伪造通过用例**；作为 W2-S7 输入（spec §2.5 / C-3，checklist B-5）。

## 5. 回归数字（全部经 F40）

| 套件 | 结果 | 基线/备注 |
|---|---|---|
| `test_r15_run_scope_terminal.py` | **13/13 OK**（2.08s） | E1 记录 13/13 |
| `test_r15_stop_fresh_read.py` | **4/4 OK**（4.14s） | E3 记录 4/4；自检 `freshRequests=1`、`freshBypasses=1`、`cacheHitsAfterFresh=0` |
| `EurekaAgentService.w2BusyPush.test.ts` | **8/8 passed** | E2 记录 8/8 |
| `EurekaAgentService.r15MirrorTerminal.test.ts` | **10/10 passed** | E2 记录 10/10 |
| `EurekaAgentService.r15StopFresh.test.ts` | **7/7 passed** | E3 记录 7/7 |

日志：`logs_regress_*/vitest.stdout.log`；Python：`f40/regress_run_scope/**/stdout.log`、`f40/regress_stop_fresh/**/stdout.log`；F40 九件：`f40/regress_*/**`。

## 6. 器械自检（机判，最终 GREEN）

| 案 | 观测数字 | 来源 |
|---|---|---|
| N1 | terminal 事件命中 **1**；busy 事件命中 **1**；`afterTerminal=[]`；`afterRun2=['ses_n1']`；`polls=2`；`busyFetches=1`；终态 `unknown` | `logs_green_final/vitest.stdout.log` |
| N2 | `polls=1`；fresh URL 2 条均 `fresh=1`；终态 `failed/human_aborted` | 同上 |
| N3 | unknown 轮询 **3**；重试轮询 **1**；`unknown → failed` | 同上 |
| N4 | interrupt error 后轮询 **0**；重试轮询 **1**；`unknown → failed` | 同上 |
| N5a | `polls=2`；`busyFetches=3`；2 次 fresh URL；终态 `failed` | 同上 |
| N5b | `polls=3`；`busyFetches=4`；终态 `unknown` | 同上 |

所有判据均以「观测动作已发生」为前提（事件注入计数 / poll 次数 / fresh fetch 次数 > 0）；fetch 路由器未匹配 URL 即抛错。

## 7. 类型检查

- `tsgo --noEmit -p tsconfig.node.json --composite false`（Windows，经 Python subprocess，30s 墙内完成）：
  - 本叶新增文件 **0 error**。
  - 仍余 1 条 **既有** 错误：`EurekaAgentService.r15MirrorTerminal.test.ts(398,5): TS2349`（E2 文件，本叶未触碰、不在写面）。不将其改写为产品红/绿。

## 8. 未闭合项 / 交 W2-S7

| # | 事项 | 状态 / 处置 |
|---|---|---|
| R1 | 并发复用拒绝 | **当前不可判定**（无强制点，§4）；W2-S7 输入：需新增判定/typo 拒绝或明确「同 id 复用 = fork 新 session」契约 |
| R2 | `stopGovernanceChild` 全链未直接执行 | 本叶在 `probeKernelBusyForStop` + 协调器最底层验证；上层无 unknown 改写（`:6196-6207`、`:6253`）。端到端 live 归 E5 |
| R3 | 项目级 node typecheck 仍有 1 条既有 TS2349（E2 文件） | 非本叶写面；建议 E2 owner/W4 处理 |
| R4 | live / MDLT（A-1..A-4 真实两回合） | 归 E5；本叶未启 dev、未碰共享核桥 |

## 9. time_wall / 资源 / 清理

- 单命令 ≤30s；**最长 case = `regress_stop_fresh` 4.144s**（case 墙 120s）；整轮 120s 墙全部 `natural_exit`，无 `TIMEOUT/STALL/BLOCKED`。
- 资源峰值：child RSS **736.281MB** < 1024MB；系统 avail 最低 **9626.1MB** > 6144MB；adapter RSS ≤27.6MB。
- F40 `orphans.json` 全部 `orphans=[]`；未启 dev、未触碰共享核 4096 / 桥 8770 / 23333；`public/**` 零写入。
