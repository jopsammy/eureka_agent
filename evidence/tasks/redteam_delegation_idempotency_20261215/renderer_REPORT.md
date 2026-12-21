# 委派条状态幂等红队验证报告 — 渲染层（2026-12-15）

- 角色：渲染层红队验证叶（只读生产代码；仅新增 4 个红队测试文件 + 本报告）
- 对象：剧本 `.trae/documents/20261215_模块8_委派条状态幂等红队剧本.md` 渲染面 R-A/R-B/R-E/R-F + 总纲不变量 I-P1~10
- 参照：现状变更档 `.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`、独立验证报告 `test_reports/delegation_bar_20261215/verify_report.md`
- 写面：`.trae/specs/s5-finalization/cherry-write-surface.md` BB 行（逐文件列名）
- 纪律：未改生产代码/既有测试；GAP 失败用例保留在红队测试文件中；未启停实例、未触碰真实 DB / `public/**` / `vitest.config.ts` / preload / IpcChannel* / current-note

## 一、统计总览

| 项 | 数值 |
|---|---|
| 原剧本渲染面条目 | **51**（R-A15 + R-B16 + R-E12 + R-F8） |
| 原剧本覆盖数 | **51 / 51**（100%） |
| 剧本外新增发散测试 | **18 条**（标 `【新增】`；含 17 条 GAP 红 + 1 条 PASS） |
| 测试用例总数 | **91** |
| 用例判定 | **PASS 73 / GAP 18（失败红灯保留）/ BLOCKED 0** |
| 剧本 ID 判定 | **PASS 35 / GAP 16 / BLOCKED 0** |

### 各文件测试数与结果

| 文件 | 测试数 | PASS | GAP(FAIL) | BLOCKED |
|---|---:|---:|---:|---:|
| `R/services/subagent/__tests__/stateIdempotency.redteam.test.ts` | 29 | 25 | 4 | 0 |
| `R/services/messageStreaming/callbacks/__tests__/SubagentIdempotency.redteam.test.ts` | 26 | 18 | 8 | 0 |
| `R/hooks/agents/__tests__/delegationRunningIdempotency.redteam.test.ts` | 15 | 14 | 1 | 0 |
| `R/pages/agents/__tests__/AgentChat.delegationIdempotency.redteam.test.tsx` | 21 | 16 | 5 | 0 |
| **合计** | **91** | **73** | **18** | **0** |

`R/` = `cherry-studio-v1.9/src/renderer/src/`。

### 运行命令

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project renderer --reporter=basic `
  src/renderer/src/services/subagent/__tests__/stateIdempotency.redteam.test.ts `
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentIdempotency.redteam.test.ts `
  src/renderer/src/hooks/agents/__tests__/delegationRunningIdempotency.redteam.test.ts `
  src/renderer/src/pages/agents/__tests__/AgentChat.delegationIdempotency.redteam.test.tsx
```

- 结果：**4 files / 91 tests / 73 passed / 18 failed（全部为预期 GAP 红灯）**，`EXIT_CODE = 1`（GAP 保留所致）。
- 精确计数经 `--reporter=json --outputFile` 分文件采集（临时 json 已清理）。
- 单次运行在数分钟内完成；无 fake timers 悬挂（已避开在 fake timers 下等待宏任务）。

---

## 二、剧本表（渲染面 R-A / R-B / R-E / R-F）

> 判定口径：`PASS` = 剧本预期守住（列出断言/不变量）；`GAP` = 至少一条对应用例红，保留红灯；部分 ID 的「原剧本基准用例」通过但新增边界暴露 GAP，备注注明。`file:line` 均为生产代码位置。

### A. 状态机 / terminalFacts / 帧回调（R-A）

| ID | 判定 | 证据（断言/不变量） | 备注 |
|---|---|---|---|
| R-A01 | **GAP** | 基准：同 runId `new-run` x5 只 notify 1 次、无重复 supersede（I-P2）。新增红：同 runId 在该 run 已写终态 fact 后重放 `new-run`，旧 fact 被再次 supersede（RG-01） | 基准 PASS，边界 GAP |
| R-A02 | **GAP** | 基准：同 endedAt / 更晚 endedAt 返回原值、notify 1 次、历史不增。新增红：乱序更早 endedAt 覆盖已存更晚 endedAt（RG-02） | 基准 PASS，乱序 GAP |
| R-A03 | PASS | 相等/毫秒/+1ms 边界；时钟回拨仍同 run；`noteRunStartEvidence == endedAt` 不 supersede、`+1ms` supersede；不可解析 fail-closed | — |
| R-A04 | PASS | runId 两侧齐→只按 runId；仅一侧缺→回退时间门；空白 runId 视缺；`terminalFactOf` 与第三参口径一致 | 读面第三参另见 R-B12/R-A04 hook 用例 |
| R-A05 | **GAP** | 基准：同状态重复 finish x5 快照深等、单次结算、cancelled/failed 不互覆、correction 合法重置。新增红：终态保护只守 status，不守 `decision`/`anchorPath`（RG-05） | 基准 PASS，展示字段 GAP |
| R-A06 | PASS | resumed 后旧无 runId/错 runId finish 忽略；grace 精确 3000ms 拦截 / 3001ms 放行；匹配 runId 正常结算 | — |
| R-A07 | **GAP** | 基准：同 (child,runId) x5 跨 callback 实例幂等、新 runId 可重开（I-P2）。新增红：重载/去重表失效后重放同 runId resumed 复活已终止 run + 作废其终态 fact（RG-06）；无 runId resumed + 未来 endedAt fact 未失活（RG-07） | 基准 PASS，新增 2 GAP |
| R-A08 | PASS | grace 旁表精确边界、刷新窗口、未知 child false；无 runId 未来 endedAt 按 fail-closed 仍压制（口径钉定） | 边界行为与 RG-07 呼应 |
| R-A09 | PASS | `isReplaySubagentStart` 全矩阵（restored/同 task/空 task/既有终态块/新 task/无既有块/task null） | — |
| R-A10 | **GAP** | 基准：restored running 无 fact 重开 WRITING+running；旧 fact 活跃 fail-closed 不复活。新增红：无既有块 + 旧 fact 活跃时新建块仍以 WRITING 落 store，与 registry 终态分叉（RG-08） | 基准 PASS，新建块路径 GAP |
| R-A11 | PASS | terminal 帧重复/冲突幂等（禁降级/无额外通知/深等快照）；runId 不匹配/grace 无 runId 拒写；匹配正常结算；非法载荷 fail-closed；x20 帧风暴仅写 1 次 | — |
| R-A12 | PASS | 渲染表逐 token 符合冻结语义（中间态→blocked 非运行；词表外/空/null→null）；主进程镜像逐 token 同表（源解析双边比对） | 双镜像无漂移 |
| R-A13 | PASS | registry 重复 ingest 同态零通知；冲突终态不可逆；apply 非法边 `SubagentStateError` fail-loud 不污染；unknown 唯一可逆 + canonical terminal 合法路径 | — |
| R-A14 | **GAP** | 基准：重复初始化收敛同快照、run-start 后旧 fact 失活、脏 state/时间跳过、1000 桶有界水合。新增红：单个损坏 JSON 桶抛错使 hydrate 整体中止，其它合法桶全丢（RG-03） | 基准 PASS，损坏隔离 GAP |
| R-A15 | **GAP** | 内存 fact/历史/runStart/runId/grace/run-start storage 清理且通知一次。新增红：`clearTerminalFacts` 不清 `eureka:cluster-terminal-facts:*` 桶，模块重载后旧 fact 复活（RG-04） | 清理隔离不完整 |

### B. UI 人类感知层（R-B）

| ID | 判定 | 证据（断言/不变量） | 备注 |
|---|---|---|---|
| R-B01 | PASS | 块内容不变、registry blocked↔running x5 仅权威驱动；重渲染新引用不回灌；最终与最后权威一致 | I-P2/I-P3 |
| R-B02 | **GAP** | hook 集合去重为 1；新增 UI 红：同 child 两运行块 ⇒ bar `data-delegated-running-count=2`、条目重复 2 条（RG-14） | hook PASS，bar GAP（同源影响输入栏） |
| R-B03 | PASS | N=1/2/5/10：条目数 = `data-delegated-running-count` = badge 文案 = 实际 running 数，唯一不重 | — |
| R-B04 | PASS | hook 感知集合 == 独立真值 oracle（running / fact 终态 / 缺席 requested）；反事实 mismatch 必抛 | I-P4/I-P5 |
| R-B05 | PASS | 同会话重复挂载计数不丢不增；切会话无旧条目残留；切回恢复原会话真值 | — |
| R-B06 | PASS | summary/list 反复 5 次 + hidden/restore；计数锚点恒等于真值；折叠态条目 DOM 保留且 hidden 隐藏 | — |
| R-B07 | **GAP** | 基准 0→N→0→N 归零清 storage 复位 summary、新批 summary。新增红：同批次刷新/新挂载时 sessionStorage 记忆（hidden/list）被首渲染空 registry 复位清掉（RG-15）；旧批残留 hidden 碰巧 summary PASS | 归零 PASS，重载记忆 GAP |
| R-B08 | PASS | 偏好按会话隔离（session-a list / session-b hidden / 切回恢复）；running 集合不串会话 | — |
| R-B09 | PASS | 根/条目各导航 1 次；toggle/hide/restore stopPropagation 零导航；返回根后根点击进首条 | — |
| R-B10 | PASS | 根 bar 仅直接子 + 未归属；孙辈/旁系排除；空白 parent 归一后直接子；计数一致 | 代际守卫 |
| R-B11 | PASS | 子视图 bar 不渲染；返回根后恢复直接子集合，无孙辈/残留 | — |
| R-B12 | **GAP** | blocked/终态/resumed 基准态下两 hook 基本一致，但**新 run 已有 superseded 旧 fact 时 registry 到达终态后两 hook 自动 reopen 回 running**（RG-13，真实运行态不可终态） | 高优 GAP |
| R-B13 | PASS | stop-all 所用 `useRunningChildSessions` 集合 == 委派区集合 == 真值（排除终态 fact、不漏运行子） | 未挂载真实 Inputbar；重复块双 interrupt 见残余 |
| R-B14 | **GAP** | hidden 根保留 count/level/restore；新增红：hidden 态 `data-delegated-running-item` 条目锚点为空（真值 2，机判条目集合 0）（RG-16） | 人可恢复但机判口径漂移 |
| R-B15 | PASS | 根直接 2 + 孙辈 3：根 hook=2；委派区全家族=5；集合/顺序精确 | 与 R-B10 UI 一致 |
| R-B16 | PASS | 缺 child/无 subagent/超长 500 名字/重复 ref：不崩、计数 3、条目 3、无导航泄漏 | — |

### E. 跨层 / 场景 / 恢复幂等（R-E 渲染面）

| ID | 判定 | 证据（断言/不变量） | 备注 |
|---|---|---|---|
| R-E01 | PASS | live start→running→finish(completed/cancelled/failed)→重复帧：块终态/registry 终态正确，重复快照深等 | — |
| R-E02 | PASS | 旧终态块+旧 fact→resumed 新 runId→乱序旧帧忽略→新终态清干净 | — |
| R-E03 | PASS | 同 runId resumed 重复 3 次：首帧强制 supersede，后续不写块，运行态持续可见 | — |
| R-E04 | PASS（渲染等价） | 新模块实例无内存 → hydrate（R-A14）+ restored 无 fact 重开（R-A10）覆盖渲染面等价 | main latch 不在渲染层范围 |
| R-E05 | PASS | 旧 fact + 持久化 run-start 残留 + 当前运行块 ⇒ 可见；重复渲染快照稳定；旧 fact 失活保留历史 | — |
| R-E06 | PASS | blocked 四词表不显示 running（blocked 基态非终态）；executing/human_approved/dispatching 重新可见 | — |
| R-E07 | PASS | executing→kernel interrupted(cancelled) 终态；过时 gov executing 不复活（终态不可逆） | — |
| R-E08 | PASS | 直接 2 + 孙辈 3：根 hook=2，委派区全家族=5，无串扰 | — |
| R-E09 | **GAP** | 基准：resumed x20 + 多 child 交错收敛单次效果。新增红：重复 live-start x20（同 child 同 task、已活跃）每次刷新 runStart 并重复 notify 20 次（RG-09） | 基准 PASS，live-start 非幂等 |
| R-E10 | **GAP** | 基准：null/空对象/无法配对 finish/超长名不崩、既有真值保持。新增红：畸形 status（NaN）finish 把既有 WRITING 块改写 UNKNOWN（RG-10） | 基准 PASS，畸形 payload GAP |
| R-E11 | **GAP** | 新增红：同 run 的 finish 先于 resumed 到达时，两种顺序终态分叉（finish→resume 末态 WRITING/running；resume→finish 末态 DONE/succeeded）（RG-11） | 逆序永久卡 running |
| R-E12 | PASS | 真值 0→1→1→2→0 与 hide/restore/list 组合操作：可见集合始终等于真值，归零清 storage、新批 summary | — |

### F. 对抗性 / 韧性（R-F 渲染面）

| ID | 判定 | 证据（断言/不变量） | 备注 |
|---|---|---|---|
| R-F01 | PASS | oracle 判据反事实 mismatch 必抛；真实 hook 感知 == oracle；truth 终态不显示 running、缺席不冒充 | 非恒真 |
| R-F02 | **GAP** | 基准：跨 child/空 runId/超长 runId 不污染 victim。新增红：缺 childSessionId 的 resumed 仅凭同 ref 命中既有终态块并重开它、作废 fact（RG-12） | 跨 child 污染边界 |
| R-F03 | PASS | 无法配对的伪造 finish 不误杀/不崩；旧 runId 重放忽略 | kernel 腿兼容见残余 |
| R-F04 | PASS | sessionStorage 非法 level 回退 summary；get/set/remove 抛错不崩；localStorage 脏 fact 被跳过（R-A14） | — |
| R-F05 | PASS | 100 直接子 running：count=100、条目=100、唯一、含首尾；计算/渲染有界完成 | — |
| R-F06 | PASS | hook 挂载/卸载 20 次 registry 订阅活跃 0、退订后 terminalFacts 不再通知；UI 挂载/卸载 20 次 interval 0、NAVIGATE 监听 0 | — |
| R-F07 | PASS | callback/hook/UI 三面双跑深等快照；反事实改一字段必抛（判据非恒真） | — |
| R-F08 | **GAP** | 新增红×2：权威 running 无法压过陈旧 active fact（不清 fact、bar 永久隐藏，RG-17）；registry 终态 cancelled × 活跃块 × 权威 running 无法重开（RG-18） | 优先级「权威>缓存」未落地 |

---

## 三、GAP 汇总（核心产出；失败用例保留在测试文件）

> 严重度：**高** = 人类感知可长期错误/终态不收敛；**中** = 边界/乱序/畸形可致分叉或重复；**低** = 测试隔离/可观测性/记忆偏好瑕疵。

| ID | 严重度 | 位置（file:line） | 最小复现 / 失败输出证据 | 影响 | 建议修法 |
|---|---|---|---|---|---|
| **RG-01** | 中高 | `src/renderer/src/services/subagent/terminalFacts.ts:269-277` | 同 run：`noteRunIdEvidence(c,'rs','new-run')` → `rememberTerminalFact(c,{runId:'rs',...})` → 再次 `noteRunIdEvidence(c,'rs','new-run')`；失败输出 `supersededAt` 从 null 变为时间戳、`terminalFactOf` 从 fact 变 undefined（`stateIdempotency.redteam.test.ts` R-A01 新增） | 同 run 重发/重连证据把当前 run 终态 fact 作废，读面复活运行中，历史保留语义被破坏 | `source==='new-run'` 仅在 run 身份**确实变化**（`currentRunIdOf !== runId` 或存在更强新 run 证据 run_start_seq/时间严格晚于当前 fact.endedAt 且非同 run）时 supersede；同 runId 已有未被 supersede 的终态 fact 时按 replay/幂等早退 |
| **RG-02** | 中 | `terminalFacts.ts:352-362` | 同 run 先 `endedAt=10:05` 后乱序 `endedAt=10:00`；实测 `terminalFactOf().endedAt==='10:00'`（R-A02 新增） | 乱序旧终态回退已确认的结束时刻，与「单调不可逆」及契约 #5 方向冲突 | 同一 run 既有 fact 时，新 fact 仅在 `endedMs > existingEndedMs`（或明确修正语义）才替换；否则返回 existing 并只留历史候选；同时统一现有 F2-MONOTONIC 注释方向 |
| **RG-03** | 中低 | `terminalFacts.ts:141-171`（`:145` JSON.parse 与 `:169` 单点 catch） | localStorage 放 `root-1-corrupt='{not-json'` 与 `root-2-valid={healthy:...}`；重载 hydrate 后 `terminalFactOf('healthy')===undefined`（R-A14 新增） | 一个损坏持久化桶导致其后所有合法桶（含 sessionStorage）全部丢失，重启后已终止块可能被 stale 块复活 | 对每个 storage key 的 `JSON.parse` 单独 try/catch（跳过坏桶继续后续）；校验桶形状为对象；保留 fail-safe 而非整体中止 |
| **RG-04** | 低 | `terminalFacts.ts:468-485`（`:475-482` 仅删 `RUN_START_STORAGE_PREFIX`） | 预置 `eureka:cluster-terminal-facts:root-ra15` → `clearTerminalFacts()` → 断言后 storage 仍存在；`vi.resetModules()` 动态导入后旧 fact 复活（R-A15 新增） | 测试/模块级清理不完整；重载后已清理 fact 复活，跨用例污染 | `clearTerminalFacts` 同时清理所有 `FACT_STORAGE_PREFIX` 桶（并保留 notify 语义），或明确拆分为 clearMemory / clearPersisted 两原语 |
| **RG-05** | 中 | `src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts:518-549` | 先 finish `{status:'completed',decision:'新 run 正常完成',anchorPath:'/a'}`，再乱序 finish `{status:'cancelled',decision:'旧 run 被取消',anchorPath:'/old'}`；实测 block status=DONE 但 `decision==='旧 run 被取消'`、`anchorPath==='/old'`（SubagentIdempotency R-A05 新增） | 终态保护只守 status，重复/冲突帧改写终态展示文案，人类看到 DONE 配取消原因等矛盾感知 | `priorTerminal && !correctionAllowed` 时早退（除必要 reconciliation 外零写）；至少不把 decision/anchorPath 写入 changes；如需修正走显式 correction/证据通道 |
| **RG-06** | 高 | `subagentCallbacks.ts:995-1042`（`:1004-1042` 无「同 runId 已终态」拒绝；`:1035` 强制 new-run）+ `terminalFacts.ts:269-277` | 终态块 CANCELLED + fact `runId:'rs-replay'` + `currentRunId='rs-replay'` → `__resetHandledResumedRunsForTests()`（模拟 reload/去重表失效/512 FIFO 淘汰）→ 投递 `resumed:true,runId:'rs-replay'`；实测 block 变 WRITING、registry running、fact `supersededBy='new-run'`（R-A07 新增） | 页面重载/去重表淘汰/重复 resumed 帧复活已终止 run，bar 重新出现且无终态帧时永久卡 running；与 RG-01 同源放大 | resumed handler 消费 `noteRunIdEvidence` 时区分「首次新 run」与「同 run 重放」：同 runId 若已有当前 run 终态 fact（`runId===rs` 且未 superseded）或当前 run 已终态且无更新 run_start_seq/更强证据，应忽略并按幂等 replay 处理；去重不能只靠内存 bounded FIFO |
| **RG-07** | 中 | `subagentCallbacks.ts:1035-1036` + `terminalFacts.ts:230-243`（`:236` `ms > endedMs` 严格） | 终态块 DONE + fact `endedAt:'2099-01-01...'` → 投递无 runId resumed；实测 block WRITING 但 `terminalFactOf` 仍返回 fact（R-A07 新增） | 时钟偏差/未来 endedAt 下无 runId resumed 块被重开但读面仍被旧 fact 压制，orphan 半态（写 WRITING/读 hidden），直到人工干预 | 无 runId resumed 也应有强新 run 标记（如 resumedRunMarks 时间纳入有效性门，或 noteRunStartEvidence 接受 source=resumed-frame 的单调 supersede 语义并记录原因），同时保持旧 fact 历史保留；或明确 fail-closed 不重开块避免半态 |
| **RG-08** | 中 | `subagentCallbacks.ts:1152-1185`、`:1217-1236`、`:1277`、`:1302-1312` | 无既有块 + 活跃旧 fact（failed, endedAt 2099）→ 投递 restored `status:'running'`；实测 `handleBlockTransition` 建块 status=WRITING，而 registry 按 fact 落 failed（R-A10 新增） | 新建 restored 块与 registry 终态分叉；若读面延迟 reconcile，卡片/区块可短暂甚至持续显示运行中（人类感知与真值不一致）；违反 I-P3/I-P8 | 建块前求 `restored ? terminalFactOf(child) : undefined`；若 active fact 存在，`restoredOverrides.status` 应按 fact 终态（或 UNKNOWN fail-closed）而非 running 戳，并与 registry ingest 同源 |
| **RG-09** | 中低 | `subagentCallbacks.ts:1084-1091` + `terminalFacts.ts:217-245` | 既有 WRITING 块 + 同 child 同 task 重复 live-start x20（Date.now 每帧 +10ms）；实测 `subscribeTerminalFacts` 收到 20 次通知，runStart 被反复前推（R-E09 新增） | 帧风暴/重启重发放大通知与持久化写入，run 起点漂移（可能影响 terminal fact 有效性门收敛），无界通知放大 | 重复 live-start 在既有块已活跃且非 replay 时早退（不重复 noteRunStartEvidence/不进写面）；或 `noteRunStartEvidence` 对同 run（已存在且 fact 不活跃、无新 run 语义）幂等不 notify |
| **RG-10** | 中低 | `subagentCallbacks.ts:527-543`、`:1364-1403` | 既有 WRITING 块 + `subagent-finish {status:NaN}`；实测 block 变 UNKNOWN、registry isRunning=false（R-E10 新增） | 畸形/非法 status finish 帧污染既有正确运行态（把正确 WRITING 洗成第三态），人类感知从运行中变未判定 | handleSubagentFinish 入口做 payload 类型/词表校验：status 非 string/词表外直接拒绝（fail-closed 零写入），不以 UNKNOWN 兜底覆盖已活跃块；与 terminal 帧 `isSubagentTerminalRawValue` 同款纪律 |
| **RG-11** | 高 | `subagentCallbacks.ts:995-1042`（resumed 无条件重开）、`:473-485`（finish 在 activeRunId=null 时接受任意 runId） | 同 runId `rs-race`：顺序 A resumed→finish 得 DONE/succeeded；顺序 B finish→resumed 得 WRITING/running；快照不等（R-E11 新增） | 到达顺序影响终态；若终态帧先于 resumed（SSE/重连/队列逆序）到达，resumed 重开抹掉终态，之后无帧则永久 running，违反 I-P3/顺序无关收敛 | 以 run 维度收敛：finish/terminal 携带 runId 时登记该 run 已终态（即使当前 currentRunId 为空也记录 run-started/terminal 证据）；resumed 若发现该 runId 已有终态证据则不再重开（或按 run_start_seq 单调仲裁）；至少 resumed 重开前检查 latest fact/settled evidence for that runId |
| **RG-12** | 中 | `subagentCallbacks.ts:983-996`（`:983` findBlockIdByKey ref 回退；`:996` resumedChildId 取 existingBlock.childSessionId） | 既有终态 victim 块（ref `shared-ref`, DONE + fact）→ 投递 resumed 帧 `{childSessionId:undefined, ref:'shared-ref', runId:'rs-forged', resumed:true}`；实测 victim 块 WRITING、decision 重激活、fact supersededBy new-run（R-F02 新增） | 缺 childSessionId 的帧仅凭 ref 即可重开无关 child 并作废其终态 fact（跨 child 污染/伪造面） | resumed 路径不得走 ref 回退配对：resumed 必须要求非空 childSessionId（或主进程明确透传的 kernelId 匹配）；缺 child 的 resumed 帧应 fail-closed 拒绝/仅日志，不做 reopen；ref 回退仅保留给旧 live start/finish 兼容 |
| **RG-13** | **高** | `src/renderer/src/hooks/agents/useSubagentRunning.ts:232-246`；`useRunningDelegatedSessions.ts:134-148`（`:142` 仅以 active 判定 continue，否则 reopen） | child 先有旧 fact endedAt 10:00，块 createdAt 10:05（新 run）⇒ hook 把旧 fact supersede；随后 registry `ingestMadokaStatus('interrupted')`→cancelled；version 触发写面再次运行，rawFact 仍存在（superseded）且非 active ⇒ 调 `noteRunStartEvidence` + `reopenMadokaStatus('running')`；实测 `result.current.has(child)` 仍为 true（R-B12 红） | **任何曾有过终态 fact 的 child，在新 run 到达终态后会被两 hook 永久 reopen 为 running**：bar/左栏/输入栏停止集合无法清除（人类实际感知终态后仍显示运行中）；直接破坏 I-P3/症状1/症状2 | 写面 reopen 分支必须受「本次证据确属新 run 且当前 registry 终态不是本 run 的终态」约束：仅在 `runStart > fact.endedAt` 且 registry 当前终态对应更旧 run 时 reopen；一旦 `noteRunStartEvidence` 已把旧 fact supersede 并完成当轮 reopen，后续不应再重复 reopen；建议在 terminalFacts 提供 run 已消费标记/对 registry 终态 asOf 与 run 起点比较（run 起点已用于该 run 的 reopen 后即失效），并在 hooks 单测补「新 run 终态后不再 reopen」红先证 |
| **RG-14** | 中 | `src/renderer/src/pages/agents/AgentChat.tsx:557-562`（`runningDelegated` 直接 filter 未按 childSessionId 去重）；条目 `:1489-1501`；旁证 `AgentSessionInputbar.tsx:517-519`（stop-all 映射未去重） | 同 child 两个 WRITING 块（不同 id/ref）→ bar `data-delegated-running-count='2'`、`data-delegated-running-item` 两条同 child（R-B02 新增 UI 红） | bar 计数/条目与唯一运行集合（hook Set 大小=1）分叉；同 child 重复块导致重复计数、重复点击条目、以及输入栏 stop-all 对同 child 重复 interrupt（代码检视） | AgentChat 构建 `runningDelegated` 时按 `childSessionId`（无 child 按 id）去重保序；Inputbar `runningChildren` 用 `new Set(...)` 去重；或用 useMemo 的唯一 running sessions 列表作为 bar/stop-all 单一投影 |
| **RG-15** | 中低 | `AgentChat.tsx:564-575`（`:570-575` 首渲染 `runningDelegated.length===0` 即复位偏好） | 预置 `sessionStorage['eureka.delegated-running-bar.level:session-a']='hidden'`（同批次仍运行）→ 新挂载渲染 running 块；实测首渲染 hook registry 为空 ⇒ runningDelegated=0 ⇒ effect 清 storage 并置 summary（R-B07 新增红） | 同批次刷新/重挂载丢失用户隐藏/展开偏好；且无法区分「新批次归零」与「首帧尚未 seed」；与 UX「会话内/批次内记忆」不符 | 批次归零复位需以「曾观测到非空后再次归零」为门（如 `hadRunningRef`），首渲染空 registry 不得清偏好；或先基于 blocks.isActiveBlockStatus/registry+blocks 派发初值再判归零；补「刷新同批次恢复 hidden/list」红先证 |
| **RG-16** | 低 | `AgentChat.tsx:1397-1414`（hidden 根仅恢复把手，无 list/item 锚点） | 2 个 running 块点击 hide → hidden 根有 count=2 但 `querySelectorAll('[data-delegated-running-item]')` 为 []（R-B14 新增） | 折叠态保留条目 DOM，但 hidden 态机判条目集合为空；依赖 item 锚点的 MDLT/探针在隐藏态无法校验「哪些 child」与真值一致（只能看 count） | 若 R-B14 要求条目真值机判：hidden 根保留隐藏的 `data-delegated-running-list`/item DOM（`display:none`/`hidden`）或增加等价 `data-delegated-running-ids` 摘要属性；若按 W3 设计接受仅 count 可观测，应在剧本/口径文档显式降级该探针期望 |
| **RG-17** | 中高 | `AgentChat.tsx:757-766`（`reopenEligible` 仅由 block 状态候选 + 时间窗决定）、`:912-944`（非 reopenEligible 的 running 分支不 supersede fact） | 块 WRITING（新鲜）、fact cancelled `endedAt=2099...` active、`getGovernanceChildStatus` 返回 `{ok:true,status:'running'}`；实测 12 轮微任务后 bar 仍 null、`terminalFactOf(child)` 仍 active（R-F08 UI 新增） | 权威 running 无法压过陈旧 active fact：真值为运行中但 UI 永久隐藏（反向撒谎）；与优先级「权威 > registry > block/fact 缓存」冲突；违反 I-P8 | 权威 running 命中时，无论块当前是否终态候选，只要「block 活跃或 fact 失效/被新 run 覆盖」应记录新 run 证据（noteRunStartEvidence/supersede）并重开 registry/恢复块；将 fact 失活而非块终态作为 reopen 条件之一；用 runStart > fact.endedAt 构造新 run 证据清除陈旧 active fact |
| **RG-18** | 中高 | `AgentChat.tsx:762-766`、`:920-925`（block 活跃但 registry 终态时 `capturedReopenEligible=false`，`ingestMadokaStatus('running')` 对终态 no-op） | 预置 registry cancelled + 块 WRITING 新鲜 + 权威返回 running；实测 registry 仍 cancelled、不 running、bar 隐藏（R-F08 UI 新增） | block/registry 冲突且权威 running 时无法重开 registry 终态：UI 永久显示非运行而权威真值为运行中；与 R-F08 优先级/收敛要求冲突 | `reopenEligible` 同时考虑 registry 终态（`subagentStateRegistry.project(child).isTerminal` 且非 unknown）与权威 running；对该情形走既有合法重开原语 `subagentStateRegistry.remove` + `ingestMadokaStatus('running')`（或 `reopenMadokaStatus`）并同步块 WRITING |

---

## 四、原有已验证项与未改动说明

- 独立验证报告 `verify_report.md` 已收口的 GAP-1/2/3/4/5/6/9 及 R-1/R-5 等项保持不动；本轮红队只在新增 4 个测试文件中攻击残余/新边界，未触碰生产实现与既有测试。
- 已确认守住的核心不变量：
  - 重复 resumed/finish/terminal 帧在表内/常规路径幂等、无重复通知/重复建块；
  - runId 门/时间门/grace 边界（3000/3001ms）与 fail-closed 不可解析时间；
  - 词表双镜像（渲染 ↔ 主进程源解析逐 token 一致）、blocked 中间态非运行；
  - 代际守卫（根 bar 仅直接子/未归属、孙辈排除、空白 parent 归一）、子视图返回恢复；
  - UI 三态切换/隐藏恢复/点击 stopPropagation/多会话隔离/怪异数据容错/100 子规模/20 次挂载卸载无泄漏；
  - 真值 oracle 对抗判据非恒真、三面深等快照判据非恒真。

---

## 五、残余未覆盖与限制

1. **R-B13 真实 Inputbar 组件未挂载**：仅验证输入栏所消费的运行集合（`useRunningChildSessions`）与委派区/真值一致；Inputbar `AgentSessionInputbar.tsx:517-519` 对同 child 重复块的 stop-all 映射可能重复 interrupt 属代码检视发现，未以组件级点击复现（受单文件 mock 面限制，留给 R-B02/RG-14 修法一并补组件红先证）。
2. **R-E04 主进程 latch 语义**：渲染层仅以 R-A14 hydrate + R-A10 restored 等价覆盖；`EurekaAgentService` restore/busy latch 属主进程红队报告范围。
3. **R-F05 规模上限**：仅到 100 child（jsdom 渲染计数/条目一致）；未对 >1000 或无界内存做压测（按资源护栏 ≤5min）。
4. **持久化 fact 容量**：R-A14 测 1000 桶可水合，未断言 fact map 上限策略（当前无上限，属残余设计取舍）。
5. **伪造帧安全边界**：`findBlockIdForFinish` 的 kernelId 腿按设计兼容 bridge 键空间；本轮只断言无法配对/旧 run 重放忽略，未把「合法 kernel 键跨 cherry 不一致」定为 GAP（属设计耦合，建议主进程侧确保双键一致性）。
6. **未跑全量套件/typecheck/lint**；按时间墙只跑 4 个红队文件；未启停 eureka 实例/CDP 活测/真实 DB。结论限于渲染层单测与源码证据。
7. **RG-16 口径**：hidden 隐藏条目锚点与 W3 已落地设计/既有测试（`AgentChat.delegatedBarUX.test.tsx` 断言 hidden 无 item）一致；若剧本口径允许仅 count 机判，可降级改写剧本而非改产品。
8. **GAP 红灯保留**：18 条失败用例按红队纪律留在 4 个测试文件中，供后续加固波转 GREEN；本轮未修改生产代码。

---

## 六、加固结果（2026-12-15 渲染层幂等缺口加固执行叶）

> 加固后状态：**RG-01..RG-18 全部 18 条已修（仍开 0）；红队 4 文件 91 tests = 91 PASS / 0 FAIL（EXIT_CODE=0）**。
> 修改范围：`R/` = `cherry-studio-v1.9/src/renderer/src/`；仅改 BA 行白名单生产文件 + 既有 BA UX 测试最小兼容 + 1 条矛盾红队新增测试 RECLASSIFIED；未改主进程/桥/`public/**`/`vitest.config.ts`/preload/IpcChannel*/current-note，未启停实例/真实 DB。

### 6.1 RG 加固结果表

| RG | 状态 | 修复 file:line | 转绿测试 | 备注 |
|---|---|---|---|---|
| RG-01 | 已修 | `terminalFacts.ts:49,293-301`（`newRunEvidenceIds`；同 runId new-run 重复幂等早退） | `stateIdempotency.redteam.test.ts` R-A01 新增 | 首次 new-run 仍按既有 GAP-3 强制 supersede；同 run 已终态后重放不再二次 supersede |
| RG-02 | 已修 | `terminalFacts.ts:423-431`（同 run 已存未 superseded fact 一律返回 existing） | `stateIdempotency` R-A02 新增 | 同时保持 F2-MONOTONIC 既有方向（更晚不覆盖）与乱序更早不覆盖 |
| RG-03 | 已修 | `terminalFacts.ts:139-193`（逐 storage key / 逐桶 try/catch + 对象形状校验） | `stateIdempotency` R-A14 新增 | 坏桶跳过，其它合法桶继续；不整体中止 |
| RG-04 | 已修 | `terminalFacts.ts:535-555`（clear 同时删 `RUN_START_STORAGE_PREFIX` 与 `FACT_STORAGE_PREFIX` 桶）+ 新旁表 clear | `stateIdempotency` R-A15 新增 | 内存+旁表+两类持久化桶同步清 |
| RG-05 | 已修 | `subagentCallbacks.ts:549-572`（`preserveTerminal`：保留 status/锚点/decision 既有值，同值字段级 persist 仍幂等） | `SubagentIdempotency.redteam.test.ts` R-A05 新增 | 不弱化既有 `SubagentBlockPersistIdempotency`（N=3 同值 update 仍 3 次） |
| RG-06 | 已修 | `subagentCallbacks.ts:1019-1065`（resumed 缺 child fail-closed；`sameRunTerminalReplay` 同 run 已终态/terminal runId 标记按 replay 忽略）+ `terminalFacts.ts:328-352` | `SubagentIdempotency` R-A07 新增（同 run 重放） | 保留既有 restored 占位块 GAP-3/ADV-1 与未来 endedAt 正向语义（见 6.3 备注） |
| RG-07 | 已修 | `terminalFacts.ts:314-325`（`supersedeTerminalFactForNewRun`）+ `subagentCallbacks.ts:1102-1110` | `SubagentIdempotency` R-A07 新增（无 runId 未来 fact） | 仅 resumed 无 runId 路径调用；`noteRunStartEvidence` 时间门语义保持不变（R-A08 仍 PASS） |
| RG-08 | 已修 | `subagentCallbacks.ts:1236-1270`（`activeRestoredFact` 决定新建块终态 status/decision，与 registry ingest 同源） | `SubagentIdempotency` R-A10 新增 | 旧 fact 活跃时新建块落 FAILED/CANCELLED（非 WRITING），fail-closed |
| RG-09 | 已修 | `subagentCallbacks.ts:1157-1175`（既有活跃块且 registry 非终态的重复 live-start 幂等早退） | `SubagentIdempotency` R-E09 新增 | 不重复 noteRunStart/notify/写块 |
| RG-10 | 已修 | `subagentCallbacks.ts:1455-1466`（finish status 非 string/NaN/对象 fail-closed 零写入） | `SubagentIdempotency` R-E10 新增 | 词表外字符串仍按既有 UNKNOWN 语义 |
| RG-11 | 已修 | `subagentCallbacks.ts:515-527,549-566`（finish 携 runId 登记 terminal runId；新 run finish 记录新 run 证据并允许展示字段更新）+ `subagentCallbacks.ts:1031-1057`（resumed 同 run 终态 replay 忽略） | `SubagentIdempotency` R-E11 新增 | finish→resumed 与 resumed→finish 收敛同一 DONE/succeeded 快照 |
| RG-12 | 已修 | `subagentCallbacks.ts:1019-1027`（resumed 缺 childSessionId 直接 warn+return，不走 ref 回退） | `SubagentIdempotency` R-F02 新增 | 缺 child 的伪造 resumed 零副作用 |
| RG-13 | 已修 | `useSubagentRunning.ts:239-246`；`useRunningDelegatedSessions.ts:143-148`（旧 fact 已 superseded 跳过自动 reopen） | `delegationRunningIdempotency.redteam.test.ts` R-B12 | 新 run 终态后不再被旧 fact 自动 reopen 回 running |
| RG-14 | 已修 | `AgentChat.tsx:557-572`（`runningDelegated` 按 `childSessionId ?? id` 去重保序） | `AgentChat.delegationIdempotency.redteam.test.tsx` R-B02 新增 | 左栏/输入栏同源集合已一致；Inputbar 重复块双 interrupt 残余见 6.3 |
| RG-15 | 已修 | `AgentChat.tsx:579-598`（`hadRunningDelegatedRef` + `lastDelegatedBarSessionRef`：仅真批次 0→N→0 复位，首次空 registry/切会话不清） | `AgentChat.delegationIdempotency` R-B07 新增（同批刷新保留 hidden） | 原「旧批残留 hidden 应 summary」新增红队测试与 RG-15 要求直接矛盾，已 **RECLASSIFIED**（见 6.3） |
| RG-16 | 已修 | `AgentChat.tsx:1461-1490`（hidden 根内保留 `DelegatedRunningList hidden` + 逐条 `data-delegated-running-item` 锚点，视觉不占高） | `AgentChat.delegationIdempotency` R-B14 新增 | 既有 `AgentChat.delegatedBarUX.test.tsx` hidden 断言按授权做最小兼容更新（hidden list 存在且不可见、items=3） |
| RG-17 | 已修 | `AgentChat.tsx:943-953`（权威 running 对未 superseded 陈旧 fact 记一次新 run 证据 `noteRunStartEvidence(max(now, ended+1))`，仅未 superseded 有界） | `AgentChat.delegationIdempotency` R-F08 新增（fact 场景） | 沿用 `POSITIVE_NEW_RUN_EVIDENCE_FRESH_MS`/新 run 证据门，不重复无界 supersede |
| RG-18 | 已修 | `AgentChat.tsx:955-970`（权威 running 时若 registry 终态则走 `reopenMadokaStatus` 合法重开原语） | `AgentChat.delegationIdempotency` R-F08 新增（registry 场景） | 不绕过状态机合法边；cancelled/unknown 终态可重开、非终态仍 ingest |

### 6.2 验证命令与结果

**红队 4 文件（目标 0 failed）**：
```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project renderer --reporter=basic `
  src/renderer/src/services/subagent/__tests__/stateIdempotency.redteam.test.ts `
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentIdempotency.redteam.test.ts `
  src/renderer/src/hooks/agents/__tests__/delegationRunningIdempotency.redteam.test.ts `
  src/renderer/src/pages/agents/__tests__/AgentChat.delegationIdempotency.redteam.test.tsx
```
- 结果：**4 files / 91 tests / 91 passed / 0 failed**，`EXIT_CODE = 0`。

**既有相关回归（BA 行）：**
- 批次 A（5 文件：`AgentChat.test.tsx` / `AgentChat.f20b3authority.test.tsx` / `AgentChat.f20b40fva.test.tsx` / `AgentChat.delegatedBarUX.test.tsx` / `AgentChat.delegationGeneration.test.tsx`）：**64 passed / 0 failed**，`EXIT_CODE=0`。
- 批次 B（13 文件：`useSubagentRunning.r7.test.tsx` / `SubagentResumedRun.test.ts` / `SubagentCallbacks.f20b4framestamp.test.ts` / `SubagentRestoredReplay.test.ts` / `subagentState.test.ts` / `terminalFacts.r8e4.test.ts` / `terminalFacts.resumeRun.test.ts` / `terminalFacts.batch.r15.test.ts` / `subagentTerminal.test.ts` / `subagentTerminal.f2batch.r15.test.ts` / `subagentTerminal.flushSync.test.ts` / `subagentTerminal.blockFirst.r17.test.ts` / `subagentTerminal.deferBlock.r17.test.ts`）：**207 passed / 0 failed**，`EXIT_CODE=0`。
- 批次 C（16 文件：`useDelegatedSubagentBlocks.verify/equiv` / `GovernanceVisualLanguage` / `Sb6PresentationBatch` / `clusterTerminalFactsStore.r10` / `canonicalTerminal.d6` / `subagentStateWiring` / `R1FinishEvidence.r1` / `Fva1B1ReconcileUnknown` / `R0RedF1Finish` / `R18J2OrphanFinishBuffer` / `F20B6SubagentRePutGuards` / `SubagentBatchParallel` / `SubagentOwnershipKeys` / `SubagentBlockPersistIdempotency` / `SubagentReloadRestoreDedup.f19r4b`）：**109 passed / 0 failed**，`EXIT_CODE=0`。
- 回归合计：**34 文件 / 380 tests / 380 passed / 0 failed**（不计红队 4 文件 91 tests）。

### 6.3 RECLASSIFIED / 既有测试最小兼容 / 残余

- **RECLASSIFIED（1 条，红队测试）**：`AgentChat.delegationIdempotency.redteam.test.tsx` 原「旧批残留 sessionStorage=hidden ⇒ 新批首帧应 summary」与加固要求 RG-15「首次空 registry/刷新不得清掉 hidden/list」在同一输入（预置 storage=hidden + 新块首帧）上直接矛盾；实现采纳 RG-15 明确口径（无法在无批次标识时区分旧批残留与同批刷新，按会话内记忆保留；真批次归零 0→N→0 复位由同 describe 基准用例覆盖）。该新增测试已改名 `【加固 RECLASSIFIED】` 并断言 hidden 保留；未放宽任何原剧本基准判据。
- **既有 BA UX 测试最小兼容（授权范围内）**：`AgentChat.delegatedBarUX.test.tsx` hidden 断言由「list=null/items=0」改为「hidden list 存在且 `hidden` 不可见 + items=3」（RG-16 要求）；其余既有断言零改动、无弱化。
- **残余 / 风险**：
  1. **Inputbar stop-all 重复块**：`AgentSessionInputbar.tsx:517-519` 仍按 blocks 映射未去重（同 child 多块会重复 interrupt）；该文件不在 BA 写面，未越界修改；bar 显示已按 RG-14 去重，建议后续授权后补 `new Set(...)` 及组件级红先证。
  2. **同 runId resumed 区分启发式**：RG-06 重放拦截以「同 run 终态 fact/terminal marker + 非 restored 占位块 + endedAt 非未来」为条件；保留既有 GAP-3/ADV-1（restored 占位块）与 R-E03（未来 endedAt）正向语义。succeeded 旧块（无 terminal fact）在「整页 reload + 同 runId resumed 重放」下仍缺终态 fact 证据（内存 marker 重载清空），属残余边界；后续可考虑 persisted runId/settled marker 或主进程更强新 run 证据（run_start_seq/epoch）。
  3. **`newRunEvidenceIds` 为 per-child 映射**：与现有 `currentRunId`/`facts` 同阶（按实际 child 数增长），无额外历史数组；`terminalRunIds` 有界 FIFO 512。
  4. 未跑全量 renderer/main/bridge 套件、typecheck、真实实例/CDP/DB 活测；结论限于渲染层单测与源码证据。
  5. 主进程/bridge 侧 GAP（M01..M08/B01..B04）不在本叶范围，未触碰。

---

## 七、加固续：独立验证残余 ADV-1 / ADV-2 收口（2026-12-15）

> 依据：`test_reports/redteam_delegation_idempotency_20261215/verify_hardening_REPORT.md` §四（ADV-1/ADV-2 渲染面残余）。
> 结果：**ADV-1、ADV-2 均已修复并补红先证测试**；红队 4 文件 **95 tests / 95 passed / 0 failed**（原 91 + 新增 4 条：state ADV-1 x2、callbacks ADV-2 x1、AgentChat UI ADV-1 x1）；受影响既有回归 **288 tests / 0 failed**。

### 7.1 ADV 收口表

| ID | 状态 | 修复 file:line | 新增/转绿测试 | RED→GREEN 证据 |
|---|---|---|---|---|
| **ADV-1**（未来 endedAt + 权威 running 时间投毒） | **已修** | `terminalFacts.ts:57-61`（`MAX_RUN_START_FUTURE_SKEW_MS=60s`）；`:157-158`（hydrate 跳过无界未来 runStart）；`:261-262`（`noteRunStartEvidence` 拒绝无界未来 runStart，不写内存/不持久化）；`:398-410`（`rotateRunIdentityForNewRun`）；`:421-425`（`rememberTerminalFact` 忽略无界未来 knownRun，不把实时终态标旧 run）；`AgentChat.tsx:135-146`（`recordAuthorityRunningNewRunEvidence`：runStart 取 **now** + 轮换 run 身份 + 复用 `supersedeTerminalFactForNewRun` 强制失活旧 fact）；`:887-889`（reopen 分支调用）、`:957-961`（RG-17 活跃块分支调用） | `stateIdempotency.redteam.test.ts`「ADV-1：无界未来 runStart 证据被拒绝，未来 endedAt fact 不得压制后续实时失败 fact」「ADV-1：持久化残留的无界未来 run-start 在重载水合时被拒绝」；`AgentChat.delegationIdempotency.redteam.test.tsx`「ADV-1：旧 fact endedAt=2099 + 权威 running ⇒ runStart 取 now 不取 future+1；后续实时失败 fact 终态生效」 | **RED（独立验证 §四 原文）**：旧实现 `terminalFactOf(c)` 为 `undefined`（`expected undefined to be 'failed'`），因 `oldEndedMs+1` 把 runStart 推至 2099+ 且新 fact endedAt<knownRun 被标 superseded。**GREEN**：新测试断言 `currentRunStartOf` 为 null（直接投毒被拒）/ `runStart <= now+60s`（UI 路径取 now），随后 `rememberTerminalFact(failed, endedAt=now)` 得 `terminalFactOf(c)?.state==='failed'` 且未 superseded；持久化 2099 run-start 重载水合后为 null。 |
| **ADV-2**（新 live-start 后旧 run finish 重放误结算新 run） | **已修** | `terminalFacts.ts:388-410`（新增 `rotateRunIdentityForNewRun`：旧 currentRunId 注销为已终态 + 旧终态 fact.runId 登记 terminal，清空当前 runId）；`subagentCallbacks.ts:483-491`（`isStaleFinishFrameForChild`：activeRunId 为空时，已登记终态的旧 runId finish 判 stale 忽略；未见过的 runId 放行建立新身份）；`:1170-1173`（真新 live-start 非 replay 且非 duplicate-active 时先 `rotateRunIdentityForNewRun` 再记录 new run 证据） | `SubagentIdempotency.redteam.test.ts`「ADV-2：真新 live-start（新 task）后旧 runId finish 重放 stale 忽略；新 run finish 仍正常结算」 | **RED（独立验证 §四 原文）**：旧实现新 live-start 后旧 finish(`rs-old`) 把块从 WRITING 改 `cancelled`（`expected 'cancelled' to be 'writing'`）。**GREEN**：新测试断言新 live-start 后块 WRITING + registry running，旧 `rs-old` finish 重放后仍 WRITING/running，随后新 `rs-new` finish 正常结算 DONE/succeeded。 |

### 7.2 新增测试与验证计数

- 红队 4 文件命令同 §6.2：结果 **4 files / 95 tests / 95 passed / 0 failed**（`EXIT_CODE=0`）；无既有断言被弱化/删除。
- 受影响既有回归：
  - 批次 A（5 文件：`AgentChat.test` / `AgentChat.f20b3authority` / `AgentChat.f20b40fva` / `AgentChat.delegatedBarUX` / `AgentChat.delegationGeneration`）：**64 passed / 0 failed**。
  - 批次 B（16 文件：`useSubagentRunning.r7` / `SubagentResumedRun` / `terminalFacts.resumeRun` / `terminalFacts.r8e4` / `terminalFacts.batch.r15` / `subagentState.test` / `subagentTerminal.test` / `subagentTerminal.f2batch.r15` / `subagentTerminal.flushSync` / `subagentTerminal.blockFirst.r17` / `subagentTerminal.deferBlock.r17` / `SubagentCallbacks.f20b4framestamp` / `SubagentRestoredReplay` / `SubagentBlockPersistIdempotency` / `R0RedF1Finish.r0red` / `Fva1B1ReconcileUnknown`）：**224 passed / 0 failed**。
  - 合计 **21 文件 / 288 tests / 0 failed**。

### 7.3 残余 / 风险（ADV 收口后）

1. **时间偏差容差 60s**：`MAX_RUN_START_FUTURE_SKEW_MS=60_000`；超过 60s 的未来 runStart 被拒绝；60s 内轻微未来值仍按既有时间门接受（保守容忍时钟微偏差）。旧持久化未来 run-start 键不删除但被水合忽略（`clearTerminalFacts` 会清桶），每次 reload 仍被忽略。
2. **ADV-2 无 runId 旧 finish**：新 live-start 后带旧 runId 的 finish 已 stale；无 runId 的极短跨 run 旧 finish 仍按既有规则处理（无 live-start grace，避免破坏既有立即 finish 用例），建议主进程稳定透传 runId（已登记于主进程残余）。
3. **旧 run 仅通过非 finish 路径终态且无 fact/currentRunId**：轮换只能注销已有 currentRunId / fact.runId；若旧 run 从未留下 runId 证据，旧 run finish 仍可能被当新 run finish（信息不足，fail-open 兼容；主进程透传 runId 可根治）。
4. 与 §6.3 其余残余一致：Inputbar 重复块 stop-all 未去重（非 BA 写面）、succeeded factless reload 边界、主进程/bridge 侧残余不在本叶范围；未跑全量/typecheck/活测。
