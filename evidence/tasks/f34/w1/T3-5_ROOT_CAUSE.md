# f34 W1 · T3-5 根因调查（只读）

> 调查者：GL-S5-W1-INFRA / f34「T3-5 根因调查」叶
> 日期：2026-11-02（证据取自 2026-11-02 23:12 那轮 live 的持久化事实面）
> 性质：**只读调查**。未改产品代码、未启停任何进程、未连核 4096 / 桥 8770、未杀会话。
> 判据正本：`test_reports/f34/w1/LIVE_PREREQ.md §6`；设计正本：`.trae/specs/f34-subagent-hang-guard/ledger/v3/eng_terminate.md`、`ledger/v3/f27_iface.md`、`ledger/B0_design.md`。

---

## 1. 结论

**主因 = (c) 预期语义 / 判据-驱动不匹配。次因 = (a) 投影缺口（归属 f27/cherry 协调器/模块12，不是 f34 guard）。排除 (b)。**

| 归因 | 判定 | 依据 |
|---|---|---|
| **(a) f34 缺陷** | **次因（非主因）**：不是「abort/级联缺失」，而是「后代终态**投影**缺失」；且该投影缺口属 f27 WP-D / f14 协调器 / 模块12 集群树，不在 f34 guard（本轮 guard 未启动）。 | 核侧 C1/C2 已被 abort（见 §2 D/E/F）；f34 guard 的终止路径本身用 `scope="subtree"`，会经 `stopSessionCascade` 为每个后代发终态帧（`f34_eureka_guard.py:1116-1126`；`EurekaAgentService.ts:5688-5717`） |
| **(b) 核能力缺口** | **排除**。核 `abort` **本来就会**沿 `metadata.parentSessionId` 递归取消后代跑路；实际已发生。 | `session.ts:946-992`、`run-state.ts:97-121`；DB/log 双证（C1/C2 `MessageAbortedError` + `cancel` 日志） |
| **(c) 预期语义 / 判据过严** | **主因**。本轮 T3 由「UI 单节点终止（scope=node）」驱动，而产品对该 scope 的契约是「**仅终止该节点**」；T3-5 却要求「后代全部进入终态（`terminal_events` 全覆盖）」。此外 T3-1/T3-2 明确依赖 guard 产生的 `arbitration` 事件，而本轮 guard 未起。**驱动方式与判据不自洽**。 | UI 默认/文案：`NodeActionPanel.tsx:57-58`、`TerminationModal.tsx:64-74`；探针固定 `scope="node"`：`v4_probe.py:1650`；T3-5 判据：`LIVE_PREREQ.md:256` |

> **一句话**：T3-5「红」不是「孙会话没被终止」，而是「孙会话的**执行**确实被核级联终止了，但**没有后代终态投影**（scope=node）+ 判据要求的是 subtree/guard 语义」。T3-5 作为本轮驱动的判据无效（假红）；作为「UI node 终止后 DOM 必须显示后代终态」的产品要求，则与现行 UI 语义冲突，需人类裁决是否改语义。

---

## 2. 证据链（逐条可复算）

### A. 目标父会话 B 确实被人终止，且 terminal 五字段齐全

- `test_reports/f34/w1_live/T3/v4_f34_t3_20261102_231222.json` `criteria[2]`（h2_e）：`state=cancelled / frameId=trm_81a452ce-6ff9-409f-9593-aa08d8e70767 / actor=human / scope=node`。
- 同一 JSON `terminal_events` 仅 3 条，均为 `actor=human / scope=node`，**无 C1/C2**：
  - `session_1793632083015_444na8swa`（T2）
  - `session_1793632179524_z9nril7h3`（T2）
  - `session_1793632337330_k0fbhp6m5`（T3 目标 B）
- `machine_judge.json:16-35` 记录同一 `trm_81a452ce…`。

### B. 核侧 C1/C2 的 assistant message 已被 abort（终态证据）

只读 sqlite（`file:...?mode=ro`，未写、未改）：

```python
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
# message 表
SELECT id, data FROM message WHERE session_id=?
```
输出（`opencode-dev.db`）：

| session | role | error | time.created | time.completed |
|---|---|---|---|---|
| C1 `ses_e632e7905ffeZ4wxH4wEPSMDrY` | assistant | `{"name":"MessageAbortedError","data":{"message":"Aborted"}}` | 1793632339751 | **1793632341799** |
| C2 `ses_e632e759affeVNEFhAyAt9yAkE` | assistant | `{"name":"MessageAbortedError","data":{"message":"Aborted"}}` | 1793632340621 | **1793632341805** |

- 1793632341799 ms = **2026-11-02T15:12:21.799Z**；1793632341805 ms = **15:12:21.805Z**。
- 目标 terminal `confirmedAt = 15:12:21.751Z`（见 A）。⇒ **C1/C2 在目标终止后约 50ms 被 abort**。

### C. 核侧 C1/C2 的 `event` 表末条为 abort 收口

```python
SELECT seq,type,data FROM event WHERE aggregate_id=? ORDER BY seq DESC LIMIT 1
```
C1/C2 末条均为 `message.updated.1`，其 `info.error = {"name":"MessageAbortedError"}`，`time.completed` 同上（1793632341799 / 1793632341805）。

### D. B 的 task 工具 part 携带同一 terminal frame（父侧投影也成立）

```python
SELECT data FROM part WHERE session_id='ses_e632e827effe0Zcjl0dbKsaddz'
```
两条 `tool=task` part（`call_00_1l4IcXX4xDDRj6vLHbt22221` / `call_01_W4fu1Zd4832L8wFGgsZj5082`）`state.status=error`，`metadata.cancelReason`：
```
{"reason":"interrupted","sessionId":"ses_e632e827effe0Zcjl0dbKsaddz","silenceMs":0,
 "owner":{"projectId":"global","agent":"general","treeRootId":"ses_e6335def1ffevarkogfBtiYDBu"},
 "source":"human",
 "terminal":{"frameId":"trm_81a452ce-6ff9-409f-9593-aa08d8e70767","state":"cancelled",
             "cause":"human_terminated","actor":"human","confirmedAt":"2026-11-02T15:12:21.751Z"}}
```
这与 `machine_judge.json:149-185` 的 `kernel_truth` 一致（「B 的 task 工具 part 对 C1/C2 均 interrupted=true 且 cancelReason.terminal.frameId==trm_81a4…」）。

### E. 核日志：递归 cancel 直接命中 C1/C2

`%USERPROFILE%\.local\share\opencode\log\opencode.log`（1,596,242 行；按 id 流式筛选，命中 12 行）：

```
1592277 2026-11-02T15:12:21.790Z INFO  message=cancel session.id=ses_e632e7905ffeZ4wxH4wEPSMDrY
1592278 2026-11-02T15:12:21.795Z INFO  message=cancel session.id=ses_e632e759affeVNEFhAyAt9yAkE
1592279 2026-11-02T15:12:21.797Z ERROR message=process session.id=ses_e632e7905ffeZ4wxH4wEPSMDrY ... error=Aborted
1592280 2026-11-02T15:12:21.803Z ERROR message=process session.id=ses_e632e759affeVNEFhAyAt9yAkE ... error=Aborted
```

（`cancel` 日志来自 `prompt.ts:154`；`process … error=Aborted` 来自 `processor.ts:612`。）

### F. 为什么「parts 停在 3/3」不是「仍在跑」

C1/C2 各 3 个 part：`text → step-start → reasoning`（`SELECT … FROM part WHERE session_id=?`，`time_created` ~15:12:19.7 / 20.5 与 ~15:12:21.4 / 21.1）。**没有 tool part**——它们在「首次模型调用、尚未落 bash 工具」时被 abort，因此不会再有新 part。**「无新 part」在这里恰恰是 abort 的预期形态，不能作为「仍在运行」的证据。**

### G. renderer/DOM 仍为 running（真正的红点）

- `T3/descendants_recheck_run2.json`：两节点 `data-state="running"`、`data-cluster-terminated="false"`、`canAct="true"`、`bucket="running"`。
- `99_closeout/residual_orphans.json`：`state_at_2316="running"`、`parts=3`。
- 集群树状态唯一源 = renderer `subagentStateRegistry`（`ClusterTreeTrigger.tsx:1024-1027` `stateOfChild`），而本轮没有为 C1/C2 产生任何 terminal frame / registry 结算（`terminal_events` 只有 3 条 human node 帧，见 A）。
- **诚实边界**：`session.status`（busy/idle）事件不入 sqlite，无法从 DB 直接证明 renderer 是否消费过 C1/C2 的 idle；但 DOM 在 2.5min 后仍 running，且无 terminal frame，足以证明「终态投影未到达 renderer」。

---

## 3. 链路还原

实际发生的链路（**级联在核内成立**）：

```
UI 终止 B（默认 scope=node）
  └─ EurekaAgentService.terminateClusterNode(B,'node')        # :5618-5751
       └─ stopGovernanceChild(B)                              # :5163-5262
            └─ interruptKernelSessionById(B, terminal)        # :4702-4708 → 桥 /api/session/B/interrupt
                 └─ U0 interrupt_session → POST /session/B/abort {terminal}
                      └─ SessionHttpApi.abort → promptSvc.cancel(B, reason)
                           └─ SessionRunState.cancel(B, reason)   # run-state.ts:97-121
                                └─ cancelBackgroundJobs(recurse = intent?.recurse !== false = true)
                                     # session.ts:946-992 按 metadata.parentSessionId 递归
                                     → 命中 B 的子 job C1/C2
                                     → background.cancel(C1/C2) → Scope.close(job.scope)
                                     → 中断 C1/C2 的 run fiber
                                     → 日志 cancel C1/C2（E）+ message MessageAbortedError（B/C）
```

**缺失环节（一句话）**：**「后代执行终止」之后的「后代终态记录/投影」环节**——`node` scope 只对目标 B 走 `stopGovernanceChild`/终态帧；只有 `scope='subtree'` 才走 `stopSessionCascade` 为每个后代产出终态帧（`EurekaAgentService.ts:5688-5717`），而核内的隐式级联（execution abort）不会被 cherry 协调器/模块12 反向结算成 terminal frame。

补充：f34 guard 自己的终止路径 **用的是 subtree**（`f34_eureka_guard.py:1123-1125`），所以「guard 驱动」时后代终态帧是有的；本轮 guard **未启动**（`SUMMARY.md:44-46,57-58`；`machine_judge.json:44-47,115-121`）。

---

## 4. 修复选项（最小改法）

> 前提结论：核的 abort/级联 **不需要改**（已成立且已被实证）。需要改的是「判据/驱动」或「node 语义/投影」。

### 选项 1（首选，零产品改动）：修正 T3 驱动与 T3-5 判据

- **改动面**：`test_reports/f34/w1/LIVE_PREREQ.md §6`（判据）+ `test_reports/f27/r9/t3t5/probes/v4_probe.py` 的 `f34_t3`（驱动）。二者都属测试/证据面。
- **两种子形态**：
  - **(1a) guard 驱动（与 T3-1/T3-2 自洽）**：T3-1 要求 `kind=="arbitration"`、T3-2 要求 guard 的 `parent_notification_*` 计数——这两条**只有 guard 在跑才可能成立**。起 `f34_eureka_guard.py` 后按其闭集判 `guard/failed/arbitrated`（`LIVE_PREREQ.md:255` 已允许），T3-5 用 guard 的 `scope=subtree` 级联终态帧。
  - **(1b) 保留 UI 人驱 + scope=node**：把 T3-5 拆成两层——目标节点：`terminal_events` 覆盖目标（保留）；后代：改判**核真值执行终止**（assistant message 有 `error`/`completed`，或该会话在确认窗口内 idle），**不要求** renderer `terminal_events` 覆盖。这样与本轮实证一致（核真值已绿）。
- **风险**：低（不碰产品）。但会**改变验收口径**：若人类的本意是「UI node 终止也必须让后代显示终态」，则选项 1 会放过一个真实的产品呈现缺陷。
- **授权**：**改判据/改探针需人类裁决**（本叶不改，仅登记）。不需要 V2 核授权。

### 选项 2（产品侧修投影，f27/cherry，非 f34）：node 终止后结算被核级联 abort 的后代

- **改动面**：`EurekaAgentService.terminateClusterNode`（`scope='node'` 分支）或 `useClusterTreeActions`；对 `node` 终止后，用核真值/`stopSessionCascade`（best-effort）为**已被核 abort 的后代**补 terminal frame + 协调器结算。
- **最小实现**：node 分支在 `stopGovernanceChild(B)` 之后，复用既有 `stopSessionCascade(B, terminalContext, {frozenDescendants,...})`（**无需新原语**），即让 node 终止在「有运行中后代」时等价 subtree；或仅对「核已 abort」的后代补帧（避免误杀健康后代）。
- **风险**：中。① 把 node 语义实质改成 subtree，与 UI 文案「仅终止该节点」冲突（需同步 `TerminationModal.tsx:70-74` 文案与语义）；② 可能过度终止健康后代（若采用无条件 subtree）；③ 触碰 f27/f26 共管区，需区段令牌。
- **授权**：**需人类/架构裁决 + f27 授权**（属 f27 WP-D 语义，不是 f34）。不需要 V2 核授权。

### 选项 3（反向，仅在人类要「node 真正单会话」时）：E-1 非递归 abort

- **改动面**：核。`CancelOptions.recurse` 机制已存在（`run-state.ts:12-18,97-110`；`task.ts:360-369` 已能转发），但 **HTTP abort 路由没有透传 `recurse`**（`handlers/session.ts:272-296` 只传 reason）。最小改法 = abort payload 增加 `recurse` 并透传到 `promptSvc.cancel` 的 options，同时抑制 `task.ts` 的 onInterrupt 级联（见 `eng_terminate.md:106-140` 候选 A/B）。
- **风险**：高。改变用户「停止」默认语义（默认必须递归）；需处理孤儿 job/结果回流；触发 f34 `ledger/v3` 的 BLK-1/E-1 全套。**且它会令 T3-5 更加不可能通过**（后代根本不会被停），除非同时采纳选项 1b 的判据改造。
- **授权**：**V2 核授权**（AGENTS §4.2 红线：核改动须人类裁决并留痕）。

### 选项 4（不推荐，f34 guard 越界）：guard 监听事件流补投后代 terminal

- **改动面**：`f34_eureka_guard.py`。guard 可从事件流读到 `message.part.updated` 的 `metadata.cancelReason`（`machine_judge.json` 已用此核真值）并对后代补 terminal 事件。
- **风险**：中高。让 hang guard 承担「通用 UI 终止的投影」，双头拥有会话树，违反职责边界。现有 `CANCEL_SOURCES`（`f34_hang_guard.py:94`）只是 cancel source 白名单，**不含级联/投影控制**，无法直接复用。
- **授权**：需人类批准（架构分叉，AGENTS §4.11）。

---

## 5. 判据建议

**结论：T3-5 应改判（当前形态在本轮驱动下不可成立），但这是独立于 f34 产品实现的「判据/驱动」修正，需人类裁决；本叶只登记，不改判据、不改 spec 闭合条件。**

理由：
1. **产品契约冲突**：UI node scope 的明文后果 = 「仅终止该节点」（`TerminationModal.tsx:70-74`，默认 node：`NodeActionPanel.tsx:57-58`）。T3-5 要求「后代全部终态」= subtree 语义。用 node 驱动去判 subtree 结果，属**判据-驱动错配**。
2. **T3 整体是 guard 测试**：T3-1 依赖 `kind=="arbitration"`、T3-2 依赖 guard 的 `parent_notification_*`（`LIVE_PREREQ.md:252-253`）。本轮未起 guard → T3-1/T3-2 必为「缺项」；T3-5 的红是同一驱动缺口的连带结果。
3. **判据文本与探针实现还有二次偏差**：`LIVE_PREREQ.md:256` 的机判表达式是 `terminal_events` 覆盖（差集=∅），而探针 `criteria[6] descendants_also_terminal` 的 `basis="dom_node_state+kernel_descendants"`（`v4_f34_t3_20261102_231222.json:179-183`）判的是 DOM `data-state`。两者在本轮**同因失败**（无后代终态投影），但口径不一致本身应一并修正，避免「判据文本绿、探针判红」或反之。
4. **核真值已绿**：C1/C2 执行已被 abort（§2 B/C/E）。以「仍 running」作为产品红，是**把 renderer 投影状态误当核执行状态**——属于 §4.13 器械/口径问题（观测面选错），不是执行缺陷。

**对 f34 闭合判据的影响**：
- **不应**据此判「f34 产品红」而阻断 C-f34-3；应把 T3-5 记为「**当前不可判定/判据待裁决**」，而不是产品红。
- 若采纳选项 1a（guard 驱动）或 1b（核真值判后代）：T3 其余环（T3-1/T3-2）仍需补跑 guard 才能判。
- 若人类认定「node 终止必须让后代在 UI 进终态」：则转为**产品需求**（选项 2），需另立 f27/cherry 变更档，不能由 f34 自身闭合。
- **不改** f34 的 H1=A/H2=E/H4=A 与闭合条件；本调查只登记「T3-5 归因与判据建议」。

---

## 6. 声明

- **未改产品代码**：未修改 `modules/**`、`opencode/**`、`cherry-studio-v1.9/**` 任何文件；未修改 `public/**`、`.eureka/**`、`AGENTS.md`、f27/f36 锚点、s5-finalization。
- **未触碰共享面**：未连接/重启共享核 4096 或桥 8770；未向 4096 发任何请求（含只读 GET）；未杀任何会话/进程；未启停 dev；未执行 git 写。
- **只读取证面**：sqlite 以 `file:...?mode=ro` 打开；日志以流式 `Select-String`/Python 行过滤读取；未改证据文件。
- **写面**：仅 `test_reports/f34/**` 与 `.trae/specs/f34-subagent-hang-guard/{note,checklist}.md`（append-only）。

---

## 附：可复算命令

```powershell
# 1) 目标/后代会话行 + part/message 计数
python - <<'PY'
import sqlite3, os
p=os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c=sqlite3.connect(f"file:{p}?mode=ro",uri=True)
for sid in ["ses_e632e827effe0Zcjl0dbKsaddz","ses_e632e7905ffeZ4wxH4wEPSMDrY","ses_e632e759affeVNEFhAyAt9yAkE"]:
    print(sid, c.execute("select count(*) from part where session_id=?",(sid,)).fetchone()[0])
c.close()
PY

# 2) C1/C2 终态（assistant message error）
python - <<'PY'
import sqlite3, os, json
p=os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c=sqlite3.connect(f"file:{p}?mode=ro",uri=True)
for sid in ["ses_e632e7905ffeZ4wxH4wEPSMDrY","ses_e632e759affeVNEFhAyAt9yAkE"]:
    d=json.loads(c.execute("select data from event where aggregate_id=? order by seq desc limit 1",(sid,)).fetchone()[0])
    print(sid, d["info"]["error"], d["info"]["time"])
c.close()
PY

# 3) 日志 cancel 证据
$log = Join-Path $env:USERPROFILE ".local\share\opencode\log\opencode.log"
Select-String -Path $log -Pattern "cancel session.id=ses_e632e7905ffeZ4wxH4wEPSMDrY|cancel session.id=ses_e632e759affeVNEFhAyAt9yAkE" | Select-Object -Last 4
```

预期：C1/C2 各 `parts=3`；末条 event 为 `MessageAbortedError`，`completed` 分别 `1793632341799/1793632341805`（=15:12:21.799Z/.805Z）；日志出现两条 `cancel` 与两条 `error=Aborted`。
