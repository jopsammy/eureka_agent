# L-EVENT · durable 事件流的写保真 / barrier 语义 / 崩溃恢复

> 叶：L-EVENT（组 lead 组级契约下）。写面：本文件 + `raw/event/*`。DB 全程 `mode=ro` + `PRAGMA query_only=1`，无写/ATTACH/VACUUM，未启停任何 dev/核/桥，未 kill 进程。
> 证据基线：2026-11-02 上午（`opencode.db` mtime 11:31:19；本叶自身运行即写入该库，故所有"实时"读数带自观测噪声，见 §1.3）。

---

## §1 环境与器械自检

### 1.1 库定位（只读）

| 文件 | 大小 | mtime | 角色判定 |
|---|---|---|---|
| `%USERPROFILE%\.local\share\opencode\opencode.db` | 16,514,498,560 B (16.5 GB) | 2026-11-02 11:31:19 | **当前活跃核库**（`session.time_updated` 最新 = 1793590362818 ≈ 2026-11-02 11:32） |
| `…\opencode-dev.db` | 673,296,384 B | 2026-11-01 18:29:13 | 含 **v2 durable tool 事件**的历史库（仅 109 条 `tool.called`） |
| `…\opencode-local.db` | 552,960 B | 2026-08-24 | 可忽略（0 条 event） |

> **口径更正（相对任务书假设）**：任务书按 v2（`session.next.tool.called`）设计样本。实测**当前运行核走 v1**：`opencode.db` 1,733,026 条 durable 事件里 **`session.next.*` = 0 条**，工具调用只存在于 `part` 表（`data.type='tool'`）与 `message.part.updated.1` 事件快照中。v2 事件只在 `opencode-dev.db`，全库仅 109 条 `tool.called`（≥300 目标在该库不可达）。故本报告**双轨取证**：v2 做全量普查（109 条，非抽样），v1 做 ≥300 抽样（实际 18,336 条）——这正是"真实写行为"所在的通道。

### 1.2 表结构与量级（未做全表扫描：走 `(aggregate_id,type,seq)` 覆盖索引 + 逐聚合 GROUP BY）

```sql
event(id TEXT PK, aggregate_id TEXT NOT NULL, seq INTEGER NOT NULL, type TEXT NOT NULL, data TEXT NOT NULL)
event_sequence(aggregate_id TEXT PK, seq INTEGER NOT NULL, owner_id TEXT)   -- owner_id 全 NULL
CREATE UNIQUE INDEX event_aggregate_seq_idx        ON event(aggregate_id, seq);
CREATE INDEX        event_aggregate_type_seq_idx   ON event(aggregate_id, type, seq);
part(id PK, message_id, session_id, time_created, time_updated, data TEXT)  -- 可变行（last-write-wins）
```

| 量级 | opencode.db | opencode-dev.db |
|---|---|---|
| event 行（索引推导，非估算） | **1,733,026** | 162,636 |
| aggregate（≈session） | 1,564 | 3,697 |
| part 行（max rowid） | 450,083 | 44,192 |
| message 行 | 106,070 | 15,092 |
| session 行 | 1,564 | 3,697 |
| event type 分布 | `message.part.updated.1` 1,205,287 / `message.updated.1` 415,625 / `session.updated.1` 109,983 / `session.created.1` 1,564 / `message.removed.1` 338 | 同上 + `session.next.*`（called 109 / success 80 / failed 22 / input.started 109 / input.ended 109 / step.started 106 / step.ended 96 / step.failed 3） |

### 1.3 器械自检（观测动作确实发生）

| 项 | 证据 | 结果 |
|---|---|---|
| 查询命中数 > 0 | v2 called 109、v1 工具 part 134,308、spread 样本 bash 7,928 | ✅ |
| 样本 session 可反查消息 | `ses_e65afcfcdffeKqoy7D5aorfM1K` → message 1 行、tool part 47 条、durable event 520 条、`part.message_id` 可回查 message | ✅ |
| 只读性 | 连接串 `mode=ro` + `PRAGMA query_only=1`；脚本无写语句；未 ATTACH/VACUUM | ✅ |
| 单次脚本 ≤5min、有 deadline | 最长单脚本 54.8s（25 session 事件遍历）；所有脚本带 `DEADLINE` 或按 LIMIT 收敛 | ✅ |
| **读偏斜自检（重要）** | 首轮"逐聚合两语句"扫描出现 1 例异常：`ses_e65afb614…` counter=153 / count=174 / max=173。改用 **`BEGIN … ROLLBACK` 单快照**复测 → count=317、max=316、counter=316（一致） | 异常 = **观测器械伪影**（该聚合为在飞写入会话），非产品缺陷；本报告所有 seq 结论均以单快照为准 |

---

## §2 写事件保真

### 2.1 v1（当前运行核）：工具参数 100% 落在 durable 事件里，但落点状态是 `running`

`packages/opencode/src/session/processor.ts:245-254` 先以 `state:{status:"pending", input:{}, raw:""}` 建 part；`:340-360` 在 `tool-call`（**执行之前**）把 `running + 完整 input` 写入 part（`session.updatePart` → durable `message.part.updated.1`）；`:392-428` 执行结束再写 `completed/error`。

| 指标 | 样本 | 结果 |
|---|---|---|
| 工具 part 的完整 input 是否出现在 durable 事件流 | 25 session / 3,748 part；12 session / 2,721 part | **3,747/3,748 = 99.97%**；唯一例外 `prt_198ffd4c…`（write，`pending→error`，`error:"Tool execution aborted"`、`input:{}`、`metadata.interrupted:true`）→ **无副作用，故"已结算且有副作用的 part"保真率 = 100%** |
| 最早带 input 的快照状态 | 2,721 part | `running` = **2,721/2,721**（`pending` 快照 input 恒 `{}`） |
| `edit` input 含 `oldString`+`newString` | spread 3,071 + recent 475 | **3,546/3,546 = 100%** |
| `write` input 含 `content` | spread 1,044 + recent 127 | **1,171/1,171 = 100%** |
| `apply_patch` input 含 `patchText` | — | **opencode.db 全库 0 条 apply_patch**（v1 工具集不含该工具；仅 v2 有 3 条 called、0 条 success） |

工具分布（`opencode.db` 全库精确计数，134,308 条 tool part）：

```
bash 61,118 (45.5%) · read 30,561 (22.8%) · edit 21,784 (16.2%) · write 8,378 (6.2%)
grep 6,946 · glob 1,914 · task 1,542 · todowrite 875 · skill 627 · question 242
webfetch 192 · governance_query 61 · websearch 27 · governance_submit 27 · invalid 12
status: completed 133,052 · error 1,210 · running 41 · pending 5
```

### 2.2 v2（历史库，全量普查 109 条）

| 指标 | 结果 |
|---|---|
| 各工具 input 保真 | `edit` 18/18 有 `oldString`+`newString`；`write` 6/6 有 `content`；`apply_patch` 3/3 有 `patchText` → **27/27 = 100%** |
| `tool.success.outputPaths` | **字段存在 80/80，但非空 = 0/80**（恒为 `[]`）→ **不能用于确认写** |
| `tool.success` 其它确认面 | `structured` / `content`（工具输出文本）80/80 存在，但无稳定文件列表语义 |

### 2.3 durable 文件变更通道：`patch` part 已停写

v1 processor 在 `step-finish` 会写 `type:"patch"` 的 part（`files:[...]` + `hash`，`processor.ts:466-479`）——这是唯一"每步真实改动文件清单"的持久证据。

- `opencode.db`：patch part 共 **1,097** 条，平均 3.13 文件/步，**最后一条 2026-10-26 22:14**（此后 0 条）。
- 成因（证据）：`D:\eureka_agent\.opencode\opencode.json` 当前为 `{"snapshot": false}`，`snapshot/index.ts:169` 以 `(yield* config.get()).snapshot !== false` 为闸门。
- ⇒ **当前运行期不存在任何"改了哪些文件"的 durable 记录**，只有"工具想写什么"。

---

## §3 bash 写倾向样本

两条样本通道（同一套正则，`spread` 为跨时间等距 220 session，具代表性；`recent` 为最近 400 session，被本轮调查/bench 的产物写入严重偏置）：

| 样本 | bash 条数 | "看起来写" 严口径 | 占比 | 宽口径 |
|---|---|---|---|---|
| spread（220 session / 18,336 tool part） | 7,928 | 613 | **7.73%** | 763 (9.6%) |
| recent（400 session / 2,186 tool part） | 1,325 | 264 | 19.9% | — |

类别计数（spread 宽口径 763 条，一条可命中多类）：`redirect_write` 281 · `ps_write`(Out-File/Set-Content/Add-Content/Export-Csv) 254 · `tee` 95 · `mkdir` 82 · `rm` 79 · `cp` 59 · `pkg`(npm/pip/…) 6 · `mv` 4 · `git_mut` 3 · `touch` 2。

**人工抽检 40 条（`raw/event/bash_write_like_40.txt`，固定 seed=7）**：确认真写 **23**（57.5%）、明确误报 **7**（17.5%：`|md)` 误配 mkdir、行首 `rd =` 误配 rm、`j>i`/`x['dur'] > 0`/`=> {1}` 误配重定向、`node -e` 内 JS 比较）、命令被截断不可判定 **10**（25%）。

⇒ **精修后 bash 真实写比例 ≈ 7.73% × [0.575, 0.825] = 4.4%–6.4%（中值 ~5.4%）**；按全库 61,118 条 bash 投影 ≈ **2,690–3,912 条真实写命令**。

代表命令（截断 120 字符，均来自 `bash_write_like_40.txt`）：

```
| Out-File -Encoding utf8 "...\logs\live_fresh_$_.log"        ← 日志写
... 2>&1 | Tee-Object -FilePath "e9_nest2_live_closure_....log" ← 日志写
New-Item -ItemType Directory -Force -Path "...\f21\r14\l5"      ← 建目录
Remove-Item -Recurse -Force "...\__pycache__"                   ← 删文件
$lines[0..260] | Set-Content -LiteralPath $p                    ← 截断覆盖已有文件（危险）
Copy-Item "...\run_tsgo.py" "...\b6_3d_a\run_tsgo.py" -Force    ← 复制覆盖
cmd /c "... pytest ... > test_reports/f37/w3/pytest_w4r3.log 2>&1" ← 重定向写
docker run ... npm install jsdom                                ← 包安装写 node_modules
```

**结论**：bash 的**命令文本**是 durable 的（100%），但**没有 outputPaths、没有变更文件清单、没有写后哈希**——"它写了什么/写没写成"在事件流里**不可知**；且 25% 的复合命令被截断，连静态解析都不完全。

---

## §4 时序与 seq 语义

### 4.1 seq 是"每聚合连续 0..counter"的提交序号（强结论）

| 检查 | 范围 | 结果 |
|---|---|---|
| `COUNT(*) == MAX(seq)+1` 且 `MIN(seq)==0` | **opencode.db 全部 1,564 聚合**；opencode-dev.db 全部 3,697 聚合 | **0 例外**（prod 首轮 1 例已证为读偏斜，单快照复测一致） |
| `event_sequence.seq == MAX(event.seq)` | 同上 | 全部一致 |
| `rowid`（插入序）与 `seq` 同向单调 | 6 个最大聚合 / 173,292 行 | **0 违例** |

⇒ **事件本身**满足：`seq ≤ W` ⇒ 该聚合事件已全部持久化、连续、可重放。`event` 追加写与 `event_sequence` 计数在同一事务（否则不可能全库零缺口 + 零计数滞后）。

### 4.2 v2：called < settle、step 顺序、时间戳

28 个含 v2 事件的会话，109 called / 80 success / 22 failed：

| 判据 | 结果 |
|---|---|
| `called.seq < success/failed.seq` | **102/102 成立，0 违例** |
| `step.ended` 一定在最后一条 `tool.success/failed` 之后（同 assistantMessageID） | **0 违例** |
| 事件 `timestamp` 与 `seq` 单调一致（同会话） | **0 违例** |
| called 有、settle 无 | **7/109 = 6.4%**（`call_00_6Jzx…` 等，`Tool execution interrupted` 类） |

### 4.3 v1：工具执行是**并发**的，seq 是事件序而非执行序

`ses_e65d2b565…` 实测快照序列（节选）：

```
seq 7  step-start
seq 10 tool(bash,A) pending      ← pending 无 input
seq 11 tool(bash,A) running      ← 首次带完整 input（执行前）
seq 13 tool(bash,B) pending      ← 另一个工具调用并行开始
seq 16 tool(bash,A) running (snapshot 刷新)
seq 18 tool(bash,A) completed
seq 22 tool(bash,B) completed
...
seq 1196 step-finish
```

状态路径分布（12 session / 2,721 part）：`pending→running→completed` 2,699 · `pending→running→error` 17 · `pending→running`（未结算）5。

⇒ **同一 step 内多个工具并发**，seq 交错。因此"最后一个 tool.success 之后才有 step.ended"成立（settle 之后才收步），但**不能**把 seq 当作"执行完成序"。

### 4.4 悬挂（崩溃/中断证据）

| 口径 | 数量 | 占比 |
|---|---|---|
| 全库 tool part 中 `running`+`pending` 且 age>1h | **41**（task 23 / bash 13 / **edit 3** / **write 1** / read 1） | 41/134,308 = 0.031% |
| 其中 **写类**（edit+write） | **4** | 4/30,162 = 0.013% |
| v2 called 无 settle | 7/109 | 6.4% |

这 4 条写类悬挂是**真正的 barrier 反例**：intent（含完整 content/oldString）已 durable，但 settle 永久缺失——**磁盘可能已被写，也可能没有**。示例：`call_00_WzUUP56I6srlzAHlqnZK5476`（task running 1.6h）、`ses_ecc97146…` 两条 task 已 477.3h。

### 4.5 `(sessionID, seq)` 能否作 watermark？

**分层回答**：

| 断言 | 成立？ | 判据 / 反例 |
|---|---|---|
| "seq ≤ W 的事件已全部持久化且可重放" | ✅ **成立** | 全库 1,564 聚合零缺口、零计数滞后；rowid 与 seq 同向 |
| "seq ≤ W 的**写**都已完成并进入快照" | ❌ **不成立** | intent 快照（`running`）在**执行之前**写入；W 之后副作用仍可能发生。反例：§4.4 的 4 条写类悬挂（intent seq 已 ≤ 当前 counter，副作用状态未知） |
| "seq 可作**跨会话**全局序" | ❌ **不成立** | 无全局 seq；`event_sequence` 是 per-aggregate；跨聚合只能借 `rowid`（插入序）或时间戳（时钟可回拨） |

**写安全 watermark 的正确定义**：

```
W*_write(S) = max{ q | 对所有 callID，若 intent.seq ≤ q 则 settle 已存在 }
            = (最近的 open-intent 的最小 intent.seq) - 1
            = counter(S)                                       若不存在 open intent
```

---

## §5 barrier 算法（伪代码）

### 5.1 基础量

```
read_events(S, q)      : consistent snapshot, SELECT ... WHERE aggregate_id=S AND seq<=q ORDER BY seq
intent(callID)        := 某 part 的「首次带非空 input 的快照」（v1: status=running；v2: tool.called）
settle(callID)        := 该 part 的 completed/error 快照（v1）；tool.success/tool.failed（v2）
effect_known(callID)  := tool ∈ {write, edit, patch/apply_patch}        # 参数即效果描述
effect_unknown(callID):= tool ∈ {bash, task, skill, ...}                # 参数 ≠ 效果
```

### 5.2 checkpoint(sessionID, q) —— 单会话

```python
def checkpoint(S, q):
    assert q <= counter(S)                       # 1. 不得越过已提交边界
    intents, settles = scan(read_events(S, q))   # 2. 单快照读，避免 §1.3 的读偏斜
    open_ = [i for i in intents if i.callID not in settles]

    if open_:                                    # 3a. 有未结算 intent → 降级，不宣称"写已入快照"
        q_safe = min(i.seq for i in open_) - 1
        return Barrier(
            event_watermark = q,                 # 事件层：可信（可重放到 q）
            write_watermark = q_safe,            # 写层：只能保护到 q_safe
            pending = open_,
            effects_unknown = [i for i in open_ if effect_unknown(i.tool)],
        )
    return Barrier(event_watermark=q, write_watermark=q, pending=[])
```

**写类 watermark 的三分法**：

| 类 | intent 依据 | settle 依据 | 快照语义 |
|---|---|---|---|
| `write` | `filePath` + `content`（自包含全量） | completed 快照 | 可在任意时点**幂等重放**（整文件覆盖）；写前哈希校验优于时间戳 |
| `edit` | `filePath` + `oldString` + `newString`（**delta**） | completed 快照 | 必须"基线 + seq 序应用"；重放须先测 `oldString` 是否存在（已应用→跳过） |
| `apply_patch` (v2) | `patchText`（结构化 hunk） | success 快照 | 同 edit，但 hunk 可定位、可部分应用，幂等性需按 hunk 判 |
| `bash` / 其它 | `command`（**只是意图，不含效果**） | completed 快照（仅 stdout） | **不可重放**；只能"settle 后重扫磁盘"兜底 |

**bash watermark（关键分歧点）**：bash 的 `settle` 只说明进程退出，不说明写了什么。故对 bash 类：

```
write_watermark_bash(S) = 最后一个 bash settle 的 seq           # 仅表示"进程已结束"
effect_watermark_bash   = 需要外部证据（watcher / 快照 diff / 哈希）才能推进
```

⇒ **barrier 必须两段式**：`event_watermark`（可以按 seq 推进）+ `effect_watermark`（只在"该 seq 之前所有 effect_unknown 调用都已用外部证据核对"时推进）。

### 5.3 pending intent 的阻塞 / 降级

```python
def handle_pending(b, policy):
    if not b.pending: return b
    if policy == "strict":                       # 默认：写快照
        return DEGRADED(write_watermark=b.write_watermark, reason="open intent")
    if policy == "age_based":                    # 运行期：允许"老到不可能还活着"的降级
        for p in b.pending:
            if now - p.started_at < STALE_MS:    # 仍在飞
                return DEGRADED(...)
            else:                                # 视为崩溃遗留
                b.effects_unknown.append(p)      # 必须进 §5.5 的核对队列
        return b
    if policy == "force":                        # 危险：仅人类显式授权
        b.write_watermark = b.event_watermark
        b.needs_reconcile = b.pending
        return b
```

**判据**：`pending` 中 `effect_unknown(tool)` 的条目一律进核对队列；`effect_known` 的条目可直接重放（write）或按 delta 幂等应用（edit）。

### 5.4 崩溃后从 durable 事件重建 journal

```python
def recover(S, last_event_watermark, baseline):
    # baseline = 上次快照（文件内容），必须与 last_event_watermark 对应
    j = Journal()
    for e in read_events(S, last_event_watermark):
        for call in intents_of(e):
            if call.tool == "write":
                j.add(Write(call.filePath, call.input["content"], cause=call.callID))
            elif call.tool == "edit":
                j.add(Edit(call.filePath, call.input["oldString"], call.input["newString"],
                           replaceAll=call.input.get("replaceAll", False), cause=call.callID))
            elif call.tool == "apply_patch":
                j.add(Patch(call.input["patchText"], cause=call.callID))
            else:
                j.add(Unknown(call.tool, call.input, cause=call.callID))   # bash 等

    # 幂等应用（关键：崩溃点之前的 write/edit 可能已落盘）
    for op in j.ordered():
        if op.kind == "write":
            if hash(file(op.path)) != hash(op.content):     # 未落盘或被改
                write_atomic(op.path, op.content)
        elif op.kind in ("edit", "patch"):
            if op.old in read(op.path) and op.new not in read(op.path):
                apply(op)                                   # 未应用 → 应用
            # 已应用（new 在、old 不在）→ skip；old/new 都不在 → 冲突，上报
        else:
            reconcile_with_disk(op)                         # bash：只能比对磁盘
    return j
```

**重放边界与幂等要点**：

1. **边界** = `last_event_watermark`（= 上次成功快照的 `event_watermark`），**不是** `write_watermark`——重放要"宁可多做一次幂等操作，不可漏"。
2. `write` / `edit` / `patch` 三类的重放**可判定**（内容/锚串对比），不会重复写坏。
3. `bash` **不可重放**（命令可能非幂等：`rm`、`npm install`、`>>`追加）；只能"重扫磁盘比对基线"，且**必须假定它已经执行过**。
4. 崩溃点若有 open intent（§4.4：4 条写类悬挂），**必须**把该 intent 当作"可能已生效"→ 进 §5.4 的幂等应用（write 覆盖 / edit 按锚串判定），**不得**直接跳过。

### 5.5 多会话（多聚合）的全局 barrier

```python
def global_barrier(sessions, policy):
    # 方案 A（推荐，保守）：全部会话都无 open intent 才推进
    per = {S: checkpoint(S, counter(S)) for S in sessions}
    if any(b.pending for b in per.values()):
        return DEGRADED(per)                     # 全局 write_watermark 不前进
    return Barrier(global_commit = stable_global_order(per))

def stable_global_order(per):
    # 无全局 seq：用 SQLite rowid（插入序、与 seq 同向，实测 173,292 行 0 违例）
    return min(max_rowid(S) for S in sessions)   # 最小上界；或 min(open intent rowid) - 1
```

- **不能用"取所有 session 的 max(counter)"**：那会把某会话未结算的写当成已完成。
- **`rowid` 可用但有坑**：`session` 删除会级联删 event（`ON DELETE CASCADE`），SQLite 的 rowid 在**表尾被删**后会被复用；因此 `rowid` 只能作"运行期内、无删除"的全局序，持久化时须同时记录 `(rowid, aggregate_id, seq, id)` 并校验。
- **更稳的替代**：在事件提交的同一事务里维护一张 `global_commit(seq INTEGER PRIMARY KEY AUTOINCREMENT, aggregate_id, agg_seq)`——当前 schema **没有**该表（`event` 无全局序号列），这是本节最大的 schema 缺口。
- 时钟序（v2 的 `timestamp`）只能做辅助：同会话单调（实测 0 违例），跨会话无保证（无同步时钟、可回拨）。

---

## §6 覆盖率：只信 durable 事件流能覆盖多少真实写？

以 `opencode.db` 全库精确计数为分母（不考虑期间库增长）：

| 量 | 值 | 说明 |
|---|---|---|
| 工具调用总数 | 134,308 | |
| 写类工具调用（`edit`+`write`） | **30,162 (22.5%)** | 意图 100% 可见；`edit` 21,784 / `write` 8,378 |
| 其中**自包含全量内容**（`write`） | 8,378 | 可独立重放出写后内容 |
| 其中**delta**（`edit`） | 21,784 | 需要基线 + seq 序应用 |
| bash 真实写（投影） | **2,690–3,912（中值 ~3,300）** | 由 7,928 条抽样 × 4.4%–6.4% 推得；**效果不可知** |
| `apply_patch` | 0（当前核） | v2 才有，且 0 条 success |

**写效果覆盖率上下界**：

```
上界 = 30,162 / (30,162 + W_bash)  = 88.5% … 91.8%（中值 90.1%）
        （假设 bash 写类全部真写、且无用户手动修改）
下界 = 不可判定（用户手动编辑 / 外部进程 / 后台脚本 / 其他 agent 进程完全无记录）
自包含（无需基线即可重建） = 8,378 / (30,162 + ~3,300) ≈ 25.0%
带基线的 delta 重建      = 30,162 / (30,162 + ~3,300) ≈ 90.1%（与上界同）
```

**必须靠 watcher / 周期校验兜底的写**（按不可知程度排序）：

1. **所有 bash 写**（≈ 8.2%–11.5% 的写操作）：命令文本可见，但目标文件、是否成功、写后内容全不可知；`rm -rf`/`>>`/`npm install`/`docker`/`py_compile __pycache__`/playwright 截图等副作用完全落在事件流之外。
2. **用户手动编辑 / 其他进程写**：DB 里 0 记录（0% 覆盖）。
3. **`edit` 的基线缺失段**：delta 只能"从某个已知基线之后"重放；基线之前的文件状态必须由快照/watcher 提供。
4. **`patch` part 通道当前关停**（`snapshot:false`）：唯一"每步改动文件清单"的 durable 证据自 2026-10-26 起缺失——若开启，可把 bash 写从"不可知"抬升为"步级可知"，但**仍无内容**（只有 hash + 路径）。

---

## §7 红先证（判据不得恒真）

| # | 判据 | RED（反事实，必须 AssertionError） | GREEN（正向） | 实测 |
|---|---|---|---|---|
| 1 | 「最早带 input 的快照状态 == running」 | 断言 `all(v != 'running')` → 失败（2,721 条全为 running） | `all(v == 'running')` 通过 | ✅ RED-ok / GREEN-ok |
| 2 | 「seq 连续 0..max、无缺口」 | 断言 `count != max+1` → 失败 | `count == max+1 and min == 0` 通过（`ses_eaae0f02…` n=54,169） | ✅ RED-ok / GREEN-ok |
| 3 | 「bash 分类器能区分写/非写」 | 断言 `cls('Get-ChildItem | Select-Object Name')` → 失败（未被误判） | `cls('python x.py > out.txt')` 通过；`not cls('Get-ChildItem…')` 通过 | ✅ RED-ok / GREEN-ok×2 |
| 4 | 「读偏斜可被单快照消除」 | 两语句扫描出现 counter=153 vs count=174（不一致） | `BEGIN…ROLLBACK` 单快照 count=317 / max=316 / counter=316（一致） | ✅ 已实测到偏斜与消除 |

复算入口：`raw/event/summary.json` + 本文件各节计数；脚本本体在临时目录（`%TEMP%\opencode\ev_*.py`），如需入库可再落 `raw/event/scripts/`。

---

## §8 不可判定

1. **用户手动编辑 / 外部进程 / 非 opencode 写入的量**：DB 无任何记录 ⇒ 覆盖率下界**不可判定**（只能给上界）。
2. **bash 真实写比例**：抽样估计（220 session、7,928 条、人工抽检 40 条），10/40 因命令截断无法判定 ⇒ 4.4%–6.4% 是区间估计，非全量真值。
3. **bash 是否写成功 / 写了哪个文件**：v1 无 `outputPaths`、无变更清单 ⇒ 不可判定。
4. **v2 `outputPaths` 恒空的语义**（设计为占位 vs 投影缺陷）：本叶只证"80/80 为空"，成因不可判定。
5. **41 条悬挂中 4 条写类是否真的落盘**：intent 完整、settle 缺失 ⇒ 只能"按可能已写"处理；实际磁盘状态需另取证据（本叶无写面权限，未验证）。
6. **`patch` part 停写的确切成因**：现配置 `snapshot:false` 与停写时间吻合，但"配置何时被改、是否另有失败路径"未取证 ⇒ 因果链未闭合。
7. **≥300 条 v2 `tool.called` 目标**：全库仅 109 条 ⇒ 该口径下"不可达"，本报告以 v1 的 18,336 条替代。

---

## §9 数据结论

1. **保真率**：v1 工具参数在 durable 事件中 **100%（3,747/3,748，唯一例外是未执行即中止的 write，无副作用）**；`edit` 的 `oldString+newString` **100%**（3,546/3,546）、`write` 的 `content` **100%**（1,171/1,171）；v2 同样 **27/27 = 100%**，但 `outputPaths` **0/80 非空**、不可用。
2. **bash 写比例**：`spread` 抽样 7,928 条中 7.73% "看起来写"，人工精修后 **4.4%–6.4% 真写**（中值 ~5.4%），全库投影 **2,690–3,912 条**；这些写的**效果在事件流中 0% 可知**。
3. **seq / watermark**：per-aggregate `seq` **连续 0..counter、计数与事件同事务、rowid 与 seq 同向（全库 0 违例）** ⇒ `(sessionID, seq)` 是**合格的事件 watermark**，**但**不是写安全 watermark（intent 在执行前落盘；41 条悬挂 / 其中 4 条写类为目标反例）。写安全 watermark 必须定义为"最后一个无未结算 intent 的 seq"。
4. **覆盖率**：只信 durable 事件流，写**效果**覆盖上界 **88.5%–91.8%（中值 90.1%）**、自包含内容覆盖 **≈25.0%**、下界不可判定；**bash 写、用户手动编辑、外部进程必须由 watcher / 周期校验兜底**。
5. **最大风险**：崩溃点处 4 条写类 intent 无 settle（intent 完整、效果未知），以及**`snapshot:false` 使 `patch` part 通道自 2026-10-26 停写**——当前没有任何"改过哪些文件"的 durable 证据，barrier 的 effect 边界只能靠外部 watcher 或重新开启 snapshot 来闭合。
