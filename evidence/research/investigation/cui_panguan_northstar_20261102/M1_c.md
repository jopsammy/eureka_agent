# M1-c · 止损语义 → 治理信号（EC-6 L2 / 三维谓词 / partial / 回滚 L3）

> 归属：M1-c
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]
> 性质：设计研究，不构成闭合
> 上级：M1（语义与损失模型 lead）→ GL-CUI-NS。本叶不调用 question；人类裁决点 / 越级闭合 → 返回闸门包。
> task_id：由拉起方从 `task` 工具结果逐字捕获并登记（本文件不自填、不猜测）。
> 写面：仅本文件。未改源码 / 锚点 / `public/**` / rules。

---

## 〇、一句话结论

> **三维谓词给出的是「证据强度」而非「磁盘完整性」：`complete` 只承诺「逻辑写集完整 + 效应已核对」，`partial` 是合法但**必须**外化的结果，`undecidable` 是不允许冒充成功的第三值；治理路由的硬分界 = 「能否在无人类裁决下继续」——`partial` 走 EC-6 L2（`notify` 非阻塞）、`undecidable` / 任何实际回滚 / 安全点缺失走 EC-7 L3（`ask_user` 或闸门包，阻塞）。**

关键数字（均带等级）：`partial` 的主来源是 bash / 外部写——真写占比 **4.4–6.4%**（中值 5.4%）[实证 M0-B18]，事件流对写效果的覆盖上界 **88.5–91.8%**（自包含内容仅 ≈25%）[实证 M0-B19]，故 `q_effect` 必为常驻 partial 源；工具写 intent 保真 **99.97%（3,747/3,748）**[实证 M0-B11]，`q_write` 悬挂是低频例外而非常态 [实证 REPORT §6.2：settle 缺失 41 条 / 其中写类 4 条]。治理侧硬约束：U1 事件仅 **8 字段 / 5 事件类型**[源码 `u1_governance_ledger.py:43-55`]、U6 `ask_user` 默认阻塞 **300s**（超时返回 `deferred`）[源码 `u6_human_signal_gateway.py:93,810-960`]、U6 `signal_id` 去重集合上界 **1024 且仅进程内**[源码 `:80,203-222`]。

---

## 一、证据 / 推导

### 1.1 直接引用的事实（不自造）

| # | 事实 | 值 | 等级 / 来源 |
|---|---|---|---|
| E1 | 三 watermark 语义：`q_event` 事件已摄取+fsync；`q_write` 无 open intent；`q_effect` effect-unknown 已外部核对 | — | [源码] `REPORT.md §6.1` |
| E2 | 三值映射：`complete`↔已闭合 / `partial`↔未闭合 / `undecidable`↔当前不可判定 | — | [源码] `REPORT.md §6.1` |
| E3 | `complete` 不表示「物理无撕裂」；撕裂由 `hash(disk)==after` 核对 | 明确写入 | [源码] `REPORT.md §6.2` |
| E4 | `partial` 必须作为结构化风险信号进治理（EC-6 L2），不得静默；回滚是 L3，只能人类/闸门触发 | 明确写入 | [源码] `REPORT.md §6.6` |
| E5 | checkpoint 结果字段：`cpID/parent/root/jseqLo/Hi/qEvent/qWrite/qEffect/confidence/uncertain/openIntents/deduped/publishedAt` | 13 字段 | [源码] `M4_a.md §2.1` |
| E6 | rollback 请求 `actor ∈ {human, governance}`，否则 `E_ROLLBACK_REQUIRES_HUMAN`；服务不得在 checkpoint 内自动 rollback | — | [源码] `M4_a.md §2.2:220,253` |
| E7 | `Conflict = {path, expected: OID\|ABSENT, observed: OID\|ABSENT, reason: modified-by-other\|half-write\|unknown-effect}` | 4 字段 | [源码] `M4_a.md §2.2:239` |
| E8 | `AuditRecord` 已有 `auditSeq/ts/actor/actorID/op/callID/opID/session/cpID/direction/paths/pathCount/beforeRoot/afterRoot/jseqRange/conflicts/result/errorCode/confidence/leaseEpoch/attachEpoch/partition/reason/durationMs/serviceVersion/prevAuditHash/auditHash` | 28 字段 | [源码] `M4_a.md §7.1` |
| E9 | U6 `notify(level, content, session_id)`：`session_id` 非空且 level∈{L2,L3} → 投 `notification`（**非阻塞**）；`session_id=None` 或 L1 → 仅落账 | 两态 | [源码] `u6:729-787` |
| E10 | U6 `ask_user(Ec7Question)` 真阻塞：`question_card` + `_PENDING_ASK` + `Event.wait`（默认 300s），超时 `UserDecision("deferred", "SUBMISSION_PENDING_TIMEOUT")` | — | [源码] `u6:810-960` |
| E11 | `Ec7Question` 必填 `session_id` + `submission_id`（`governance_submission` 分形）；选项 2–4，每项 `label/impact/risk` | — | [源码] `u6:96-118,344-388` / [源码] `stage_seam_contract.schema.json:98-137` |
| E12 | `UiSignal` 七字段 `signal_id/signal_type/level/session_id/parent_session_id/payload/created_at`；四类 `question_card/awaiting_human/notification/governance_status`；`payload` 按类型分形 | 契约 2.0.0 | [源码] `u6:121-141,392-441` |
| E13 | `signal_id` 由入口 uuid4 生成（**调用方传值也被接受**，仅在缺失时生成）；去重集合 `OrderedDict` 上界 1024、**进程内**，跨重启丢失 | — | [源码] `u6:203-222,639-673` |
| E14 | U1 事件 8 字段固定（`event_type/checkpoint_ref/decision/rationale/source/closure_status/id/timestamp`），`event_type` 五枚举，`closure_status` 三值；`set(record) != set(required)` 即拒 | — | [源码] `u1:43-55,362-374` |
| E15 | U2 以 `checkpoint_ref` 为键投影三值 `closure_status`；空 `checkpoint_ref` 的事件被忽略 | — | [源码] `u2_state_projection.py:223-260` / `u2_checkpoint_detection.py` |
| E16 | f28 幂等键单点派生 `cap.<capability>:<sessionID>:<target...>[:<requestID>]`，`revert` 目标必填、`requestID` 仅创作型携带 | — | [源码] `模块3_控制面闸门/capability_keys.py` |
| E17 | f28 revert 现状：`revert.ts` 全树 capture→restore→再 capture 做 diff；无守卫、不返回冲突 | — | [源码] `M4_a.md §2.2:259` / `M4_architecture §15.3` |
| E18 | checkpoint 默认 `deadlineMs=250`；超时 `onDeadline=publish_partial` → 成功 + `confidence=partial` + `warnings=[deadline]`；`onDeadline=error` → `E_DEADLINE_EXCEEDED` 不发布 | — | [源码] `M4_a.md §2.1:163-165,193` |
| E19 | rollback `deadlineMs` 默认 30000，超时返回 `partial` + `warnings=[deadline]`，已写路径不回滚 | — | [源码] `M4_a.md §2.2:222` |
| E20 | checkpoint 事件：`cp.published` / `cp.partial`（仅 partial，含 `uncertain`/`openIntents`）/ `cp.failed`；rollback：`rb.started/completed/conflict/aborted`；verify：`verify.completed/mismatch` | — | [源码] `M4_a.md §2.1,§2.2` / `M4_architecture §3` |
| E21 | watcher 静默窗 150ms（内容哈希 200ms + 两次一致）；watcher 无溢出告警，丢事件形态是静默的 | — | [实证] M0-B17 / [源码] `REPORT §6.3-6.4` |
| E22 | 灾难形态弱证据：已发生回滚集中在同文件、两天内 | — | [实证] M0-B24 |

### 1.2 本叶推导（带等级）

| # | 推导 | 等级 |
|---|---|---|
| D1 | **`coverage` 与三谓词必须正交**：`Q_claim`（请求 boundary seq）与 `Q_eff`（实际发布 `jseqHi`）不是同一量。若把「strict 超时导致 `Q_eff < Q_claim`」当作 `q_event` 失败，则真值表失去确定性（同一组合会既得 partial 又得 undecidable）。故：三谓词一律相对 **`Q_eff`** 求值；`Q_eff < Q_claim` 单列为覆盖维度（`coverageShortfall=true`），只降 UI/治理提示与回滚面，不改三值判定。 | [设计] |
| D2 | 由 D1 得真值表**恰好** 8 组合 → {`complete`×1, `partial`×3, `undecidable`×4} | [设计]（红先证 RF-1 已机判） |
| D3 | `q_effect` 是 partial 的**结构性常驻来源**：bash 真写 4.4–6.4%、事件覆盖缺口 8.2–11.5%，故「partial 罕见」是错判；治理必须默认 partial 常态可见。 | [推断]（由 E1–E4 + M0-B18/B19） |
| D4 | `q_write` 是**低频例外**：intent 保真 99.97%、写类 settle 缺失 4/3748，故 partial 中「open intent」型与「bash effect」型应按不同模板与不同回滚面处理，不能合并成一句「partial」。 | [推断] |
| D5 | L3 的**本质判据**不是「危险」而是「**继续与否需要不可由证据自动判定的取舍**」：无证据链（undecidable）、不可逆写入（rollback）、无安全点（无回退面）、越权写面（破坏性工具）。 | [设计] |
| D6 | 「不得静默」不能只靠 UI：U6 `notification` 可降级（一次投递失败即 warn 落账）[源码 `u6:592-636`]，故静默兜底必须落在 **U1 全量落账 + status 可查**，UI 只承担可见性。 | [设计]（依据 E9/E14） |
| D7 | 信号风暴与「不得静默」的张力用**双通道**解决：UI 侧窗口聚合（降噪），U1 侧逐条落账（不静默）。 | [设计] |
| D8 | 远端回滚粒度由保留策略决定，不由 API 决定：N=90 / 60s 补点 + 近密远疏 ⇒ 远端最老可回滚点 ≈ 2.67 天；API 收到超窗 `target` 必须 `E_CP_NOT_FOUND`，不得「就近凑一个」。 | [设计]（承 M1_b §3.2–3.3） |

---

## 二、三维谓词语义学 + 真值表

### 2.1 精确定义（相对 `Q_eff` 求值）

| 谓词 | 精确含义 | 校验时机 | 检测手段 | 失败时置信度 | 失败形态 |
|---|---|---|---|---|---|
| **`q_event`** | 事件流在 `Q_eff` 处**证据链完整**：`ingested_seq ≥ Q_eff`、聚合 seq 连续（无 gap）、journalCRC 通过、已 fsync | checkpoint 发布前 **P2**（journal fsync 后、ROOT 替换前） | seq 连续性 + journal CRC + `applied_seq` | **`undecidable`**（硬） | `journal_crc` / `stream_gap` / `db_unreadable` |
| **`q_write`** | 所有 `seq ≤ Q_eff` 的工具写已结算：`openIntents = ∅`，或 intent 已按 `before/after` 归位（adopt/discard） | checkpoint 发布前 **P3**（registry prepared 前） | 扫 open intent 集（O(#open)，非 O(F)）+ `hash(path)` 比 `before/after` | **`partial`** | `open_intent`（`qWrite = min(openSeq)−1`） |
| **`q_effect`** | 所有 `seq ≤ Q_eff` 的 effect-unknown 调用（bash / 外部写 / 非治理写面）已用外部证据核对 | checkpoint 发布前 **P3.5**（watcher 150ms 静默窗后读盘哈希）；事后由 `verify(scope=paths)` 复核 | watcher 触发（仅触发器）+ 读盘哈希 + 静默窗 | **`partial`** | `unknown_effect` / `watcher_gap_suspected` / `attach_gap` |

**三者的不对称（关键）**：`q_event` 是**证据前提**——它倒了，下面两个谓词连求值资格都没有，故直接 `undecidable`；`q_write`/`q_effect` 是**覆盖度量**——倒了只说明「这个断面不完整」，断面本身仍可回滚，故 `partial`。

**`complete` 的准确承诺（三条边界，必须同时读）**：

1. **逻辑层**：不漏写（intent 在副作用之前 durable，v1 `running` / v2 `tool.called`）[源码 `REPORT §6.2`]；
2. **效应层**：effect-unknown 已核对到「当前盘面哈希可复算」[源码 E1]；
3. **物理层：不承诺**。原地写（`fs.writeWithDirs`）被 kill 可留「干净前缀」——journal 记的是完整 `after`，盘上却可能是前缀 [源码 `REPORT §6.2`]。因此 `complete` **绝不等于「磁盘无撕裂」**；撕裂只能由 `verify` 的 `hash(disk)==after` 给出，出现即 `Mismatch{kind:"disk!=after"}` 或 rollback `Conflict{reason:"half-write"}`。

**结论口径**：`complete` = 「**逻辑写集完整 + 效应已核对**」；`partial` = 「**写集已记录但覆盖不全**」；`undecidable` = 「**证据不足，不得判**」。

### 2.2 真值表（8 组合全覆盖；`E`=`q_event`，`W`=`q_write`，`F`=`q_effect`，1=成立）

| # | E | W | F | confidence | 语义（唯一根因） | agent 下一动作 | 治理层级 |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | **complete** | 证据链完整 + 写集闭合 + 效应已核对 | 正常继续 | L1（无信号） |
| 2 | 1 | 1 | 0 | **partial** | 效应未核对（bash/外部写为主） | 继续编辑；**该路径集禁止 exact 回滚**；下个 cp 前 `verify(paths)` | **L2** |
| 3 | 1 | 0 | 1 | **partial** | 悬挂 intent（settle 缺失） | 继续；该路径标「未结算」；回滚前用 `hash` 归位 | **L2** |
| 4 | 1 | 0 | 0 | **partial** | 悬挂 intent + 效应未核对 | 继续但先 `verify(uncertain ∪ openIntents)`，再 checkpoint | **L2** |
| 5 | 0 | 1 | 1 | **undecidable** | 事件链断裂（CRC/gap/不可读） | **停止写路径**，返回闸门包 / `ask_user` | **L3** |
| 6 | 0 | 1 | 0 | **undecidable** | 同上（覆盖信息无意义） | 同上 | **L3** |
| 7 | 0 | 0 | 1 | **undecidable** | 同上 | 同上 | **L3** |
| 8 | 0 | 0 | 0 | **undecidable** | 同上 | 同上 | **L3** |

**正交维度（不进真值表，但改变路由）**：

| 维度 | 判据 | 影响 |
|---|---|---|
| `coverageShortfall` | `Q_eff < Q_claim`（strict 超时 / `best_effort` 未追平） | 即便三谓词 `complete`，也**不得**按 L1 静默；至少 L2 + `warnings=[deadline]`；回滚目标 >> 实际水位时 `E_CP_NOT_FOUND` |
| `attachGap` | attach 前窗口未由 `/sync/history` 补齐 | 首 cp 强制标 partial（`attach_gap`），不得冒充 complete |
| `partition` | `partition=minority` / `stale-root` | checkpoint 仍可发（AP），但必须随信号带分区标记；rollback 遇 `E_STALE_ROOT` → 升级 L3 |
| 物理撕裂 | `verify` 得 `disk!=after` | **不回改已发布 cp 的 confidence**（历史事实不可改写）；触发 `verify.mismatch` + 下一 cp 该路径 partial，直到核对通过 |

> 机判：真值表 8 行 `(E,W,F)` 组合集合必须等于 `{0,1}³`；分布必须 `{complete:1, partial:3, undecidable:4}`（红先证 RF-1）。

---

## 三、EC-6 L2（notify）vs EC-7 L3（question / 闸门）分界

### 3.1 分界原则

```
L3 ⟺ 任一成立：① 证据链不可判（undecidable）② 将发生不可逆工作区写入（rollback 实际执行）
      ③ 无可回退安全点 ④ 越权/破坏性写面需授权 ⑤ 冲突需人类取舍
L2 ⟺ 有风险但「可继续 + 可在后续证据中收敛 + 不需要人类现在做取舍」
L1 ⟺ 常规进度，仅落账
```

### 3.2 场景表（14 行）

> 载体列严格用现状 U6 签名：`notify(level, content, session_id)` / `publish(UiSignal)` / `ask_user(Ec7Question)` / 「闸门包」（子代理 → 上级，不直接调 question）。字段名不自造。

| # | 场景 | 触发判据（机判） | 层级 | 载体（具体调用） | 阻塞 | 是否可继续 | 幂等键 / 去重 |
|---|---|---|---|---|---|---|---|
| S1 | checkpoint partial（`q_effect` 失败） | `confidence=="partial" ∧ openIntents==[] ∧ uncertain≠[]` | **L2** | `notify("L2", content, session_id)`（→ `notification` UiSignal）；服务侧另发 `cp.partial` | 否 | **是**（禁对 `uncertain` 做 exact 回滚） | `signal_id="cp.partial:"+cpID`；U1 落账 `id` 派生 `partial:<cpID>` |
| S2 | checkpoint partial（`q_write` 失败） | `confidence=="partial" ∧ openIntents≠[]` | **L2** | 同上（模板换「intent 未结算」） | 否 | 是（该路径标未结算） | 同上 |
| S3 | checkpoint undecidable | `confidence=="undecidable"` | **L3** | `ask_user(Ec7Question)`：`source="governance_submission"`、`session_id`+`submission_id` 必填、选项 2–4 | **是** | **否**（裁决后按 `task_id` / `submission` 续接） | `question_id`（入口生成）；`signal_id="cp.undecidable:"+session+":"+seq` |
| S4 | 安全点缺失 | RPO 窗内（≤300s）无 `confidence≠undecidable` 且 root 可达的 cp | **L3** | 同 S3（选项：重试 / 降级为 best-effort 继续 / 停止） | **是** | 否 | 同上（`seq` 取当前 head） |
| S5 | coverage 不足（strict 超时） | `Q_eff < Q_claim` 且 `onDeadline=publish_partial` | **L2** | `notify("L2", content, session_id)`；`warnings=["deadline"]` | 否 | 是（回滚面限于 `Q_eff`） | `signal_id="cp.coverage:"+cpID` |
| S6 | rollback 实际执行（back / forward 有写） | `actor∈{human,governance} ∧ 将写工作区` | **L3** | 人类/治理已授权 → `rollback(...)`；服务侧 `auditSeq` + `rb.started`；若 `actor=service` → `E_ROLLBACK_REQUIRES_HUMAN` | 是（执行前须授权） | 授权后继续 | `callID→opID`；`opID=cap.revert:<sid>:<target>` |
| S7 | 破坏性工具前置（`rm -rf` / 保护路径 / `public/**`） | 风险档 `r ≥ 0.80` 或路径敏感度 `S=1.0`（M1_semantics §6.1） | **L3** | `ask_user`（`source="permission_ask"`，`payload.request_id="per_"…`）或核 permission ask；deny 带 `feedback` 回 `tool.failed` | **是**（等待回执） | deny 后可换策略；ask 超时 = 不批准 | `request_id`（核 `per_` 前缀）；`signal_id` 同源 |
| S8 | f28 用户 revert（人类手势） | UI 手势 → `rollback(back, target=messageID, mode=paths, actor=governance)` | 手势即授权（不新增 L3 闸门） | `rollback` 响应 `conflicts[]` + UI 呈现；必要时 `publish(governance_status)` 呈状态 | 否 | 是 | `cap.revert:<sid>:<messageID>[:requestID]`（单点派生） |
| S9 | 集群分区（checkpoint AP） | `partition=="minority"` | **L2** | `notify("L2", content, session_id)`（内容含 `partition=minority`） | 否 | 是（仅本地 root） | `signal_id="cp.partition:"+cpID+":"+instanceID` |
| S10 | 分区下 rollback | `E_STALE_ROOT` / `partition==minority` | **L3** | 闸门包 / `ask_user`（选项：保留本侧 / 取他侧 / 人工合并） | **是** | 否 | `opID` 未生成（失败前置）；去重用 `cpID+expectedRoot` |
| S11 | verify mismatch（单路径可修） | `kind=="disk!=after"` 且 blob 存在 | **L2** | `notify("L2", …)` + `verify.mismatch` 事件 | 否 | 是（可用 CAS `after` 修复） | `signal_id="verify.mismatch:"+cpID+":"+pathHash` |
| S12 | verify mismatch（blob 缺失 / I1 违约） | `kind∈{"missing-blob","bad-node","journal-crc"}` | **L3** | `ask_user`（选项：从其他实例/EC 恢复 / 接受丢失 / 停止） | **是** | 否 | `signal_id="verify.fatal:"+oid` |
| S13 | GC 被拒（分区少数派） | `E_QUORUM_UNAVAILABLE` / `E_LEASE_HELD` | **L2**（运维面） | `notify("L2", content, session_id)` 或 `publish(governance_status)`；**不阻塞 agent** | 否 | 是（只是不回收空间） | `generation`；`callID` |
| S14 | 信号风暴（≥N/60s 同源 partial） | 同 `(session, signal_type)` 60s 内 >3 条 | **L1**（聚合） | UI 聚合为 1 条 L2 摘要；**U1 逐条落账不静默** | 否 | 是 | UI 汇总键 `storm:<session>:<windowStart>` |

### 3.3 与现状 U6 的对齐要点

1. **L3 的阻塞只能由 `ask_user` 承载**：`notify(level="L3")` 仅产出 `notification`（非阻塞，`u6:760-770`），不能充当闸门；若用 `notify("L3")` 断言「已阻塞」= 假阻塞（见 §十 M1-c-X1）。
2. **`ask_user` 强制 `submission_id`**：崔判官侧的「非 submission 场景 L3」（如运维 verify 修复、集群分歧）不能直接调 `ask_user`，须走闸门包（子代理 → 上级）或 `permission_ask` 分形（见 M1-c-X5）。
3. **超时 ≠ 批准**：`ask_user` 超时返回 `UserDecision("deferred","SUBMISSION_PENDING_TIMEOUT")`（`u6:932-960`），必须按「未获裁决」处理——禁止把它当 allow 继续写。
4. **L2 内容必须自足**：`notification.payload` 只有 `content`（`u6:526-536`），故「路径 + 原因 + 建议」必须全部压进 `content` 字符串（模板见 §4.2），不能指望结构化字段。

---

## 四、`{confidence, uncertain[], conflicts[]}` → agent 可行动反馈

### 4.1 checkpoint 返回 → 下一动作规则表

| 返回形态 | 规则 | 具体动作 | 禁止 |
|---|---|---|---|
| `complete` ∧ `coverageShortfall=false` ∧ `warnings==[]` | 继续 | 正常推进 | — |
| `complete` ∧ `coverageShortfall=true` | 视同 partial 处理 | 按 S5：L2 + 限制回滚面为 `Q_eff` | 把超时当完整断面 |
| `partial` ∧ `uncertain≠[]`（效应） | 可继续，**回滚面收窄** | 1) 把 `uncertain` 记入「禁止 exact 回滚集」2) 下个 boundary 前 `verify(paths=uncertain)` 3) 该路径改走工具写 | 对 `uncertain` 做 `mode=exact/paths` 回滚 |
| `partial` ∧ `openIntents≠[]`（intent） | 可继续，**等结算** | 1) 标「未结算」2) 若 intent 属本会话则等待 settle 3) 超时按 `hash==before/after` 归位 | 把未结算路径计数为「已写」 |
| `partial` 连续 ≥3 次（同会话） | **升级提示** | 一条 L2 汇总（含「bash 写密集，建议拆分/改工具写」），并强制 `verify` | 继续沉默累积 |
| `undecidable` | **停手** | 停止后续写与 checkpoint 声明；发 S3/S4；返回闸门包 | 继续声称完成、继续回滚 |
| `conflicts≠[]`（rollback 返回） | **逐条呈现，禁静默** | 呈现 4 字段；不重试同 `opID`；需改策略须新 `callID` + `expectedRoot=当前 head` | 覆盖他人写、把冲突计成 `reverted` |
| `partition=minority` | 可继续但受限 | 只承认本地 root；rollback 前必须 `expectedRoot` 校验 | 跨分区盲回滚 |

### 4.2 partial 反馈内容模板（`notify(L2)` 的 `content`，必须三段齐全）

```
[partial] cp=<cpID> q_eff=<n>/<q_claim>
不确定路径 <k> 条：<path1>, <path2>, …（最多列 5 条 + "…等 k 条"）
原因：<bash 效应未核对 | watcher 溢出窗口 | intent 未结算 | attach 缺口>
建议：1) 回滚前先 verify 该路径集 2) 回滚面收窄至其余已核对路径 3) 下个检查点前完成核对
```

机判（三条同时成立才算「不静默」）：

```yaml
no_silence:
  a: "存在 cp.partial 事件且 payload.cpID == 该 cpID"            # 服务总线
  b: "U1 存在 checkpoint_ref == cpID 且 decision 含 'partial'"     # 账本全量
  c: "status(session).session.confidence == 'partial'"           # 可查
```

### 4.3 `conflicts[]` 逐字段呈现（禁止静默）

| 字段 | 类型 | 呈现要求 | 机判 |
|---|---|---|---|
| `path` | PATH | 原样展示（项目相对 POSIX） | 非空 |
| `expected` | OID \| `"ABSENT"` | 展示期望态；`ABSENT` 显示「原本不存在」 | 非空 |
| `observed` | OID \| `"ABSENT"` | 展示实测态（短哈希 8 字符可读化） | 非空 |
| `reason` | enum | `modified-by-other` / `half-write` / `unknown-effect` 的中文说明 | ∈ 枚举 |

**路径守恒不变量（机判 C4）**：对任一次 rollback，`|targets| == |reverted| + |skippedAlready| + |conflicts|`。不成立 ⇒ 有路径被吞（既没回滚、也没跳过、也没冲突）⇒ 判「静默丢路径」缺陷。

**禁止项（判据 C5，「不得静默」的反向断言）**：
- 把 `partial` 记为 `complete`（confidence 字段与 `warnings/uncertain/openIntents` 矛盾）；
- 把 `conflicts` 吞成成功（`result=="ok"` 而 `conflicts≠[]`）；
- 把 `undecidable` 当「0 覆盖」继续发布（`confidence=="undecidable"` 却无 L3 信号）；
- 把 `deferred` 当批准（`ask_user` 超时后继续写）。

---

## 五、回滚作为 L3 不可逆动作

### 5.1 触发 / 非触发

| 分类 | 情形 | 说明 |
|---|---|---|
| **触发** | 人类显式请求（UI/CLI） | `actor="human"` + `reason` 必填 |
| **触发** | f28 用户手势（revert / unrevert） | 手势即人类授权，落 `actor="governance"` + `reason="f28.revert"`；`messageID` 解析为「≤ message 的最近 cp」 |
| **触发** | 治理闸门包批准（Homura/Geass 提议 + 人类确认） | `actor="governance"`，附 `submission_id`/`question_id` |
| **触发** | 灾难确认（DC1/DC4 检测 + 人类确认） | 附灾难证据链（§5.2 新字段） |
| **非触发** | agent 自主决定回滚 | `actor` 缺省/`service` → `E_ROLLBACK_REQUIRES_HUMAN` [源码 E6] |
| **非触发** | checkpoint 内部「自动回滚」（半写修复） | 服务只做 `verify` + 标 partial；**绝不**自行写工作区 |
| **非触发** | GC 后「自动回滚」 | GC 只删不可达对象；恢复走「读回」不叫 rollback |
| **非触发** | M3 投机失败 | 投机不得改正确性（M0 §七-7） |

### 5.2 审计字段（复用 M4 §5.4 `AuditRecord` + 灾难证据增量）

复用（不改名）：`auditSeq / ts / actor / actorID / op="rollback" / callID / opID / session / cpID(targetCp) / direction / paths / pathCount / beforeRoot / afterRoot / jseqRange / conflicts / result / errorCode / confidence / leaseEpoch / attachEpoch / partition / reason / durationMs / serviceVersion / prevAuditHash / auditHash` [源码 E8]。

**本叶建议新增（add-only，需 M4-a 确认；非 public 契约，故不违 s0601）**：

| 字段 | 类型 | 必填 | 语义 |
|---|---|---|---|
| `disasterClass` | `DC1..DC8` \| null | 灾难触发时必填 | 灾难分类（M1_a 口径） |
| `triggerSignal` | string | 灾难触发时必填 | 检测信号名（如 `watcher.bulk_delete`、`verify.mismatch`） |
| `triggerEvidenceRef` | OID \| path | 灾难触发时必填 | 证据引用（verify 结果 / 路径集快照 oid） |
| `candidateCps` | CPID[] | 是 | 候选安全点集（为何选它） |
| `chosenCp` | CPID | 是 | 实际目标（与 `targetCp` 同值，可冗余便于查询） |
| `coverageShortfall` | bool | 是 | 目标超出可用保留（远端粒度不足） |
| `recoverySource` | enum | 修复性回滚必填 | `cas-after` / `other-instance` / `ec-shard` / `human` |
| `humanDecisionRef` | string | 人类裁决时必填 | `question_id` / `submission_id` |
| `signalId` | string | 是 | 关联 U6 `signal_id`（信号⇄审计互查） |
| `reverseOpRef` | OPID | unrevert 时必填 | 被撤销的 `opID`（因果链） |

**审计纪律（四条，与 M4 §7.2 咬合）**：① 回滚 `started` 先 fsync、`completed` 后 fsync，崩溃留 started 即标 `uncertain`；② **禁止消失式回滚**；③ 不得「先做后补账」（审计失败即 `E_INTERNAL` + `degraded`）；④ `signalId` 必填以保证「治理信号 ⇄ 审计记录」双向可查。

### 5.3 回滚失败 / 冲突 / partial 的升级路径

| 结果 | 判据 | 升级动作 | 层级 |
|---|---|---|---|
| `partial`（deadline 超时） | `warnings` 含 `deadline` | 报告已写/未写路径；**不续跑同一 `opID`**；新 `callID` + `expectedRoot=当前 head` 重试或 `dry_run` 复核 | L2（告知）+ 若用户要续 → L3 |
| `conflicts≠[]` | 路径守恒不成立或 `result=="conflict"` | 逐条呈现 4 字段 → `ask_user`（接受盘面 / 用 CAS 强制修复 / 放弃该路径） | **L3** |
| `E_STALE_ROOT` | `expectedRoot` 不符 | 不盲回滚；`ask_user`（取新 head 后重试 / 保留现状 / 人工合并） | **L3** |
| `E_BLOB_MISSING` | 目标 `before` blob 缺失 | `ask_user`（恢复源选择 / 接受丢失 / 停止） | **L3** |
| `undecidable`（回滚后仍证据不足） | 回滚后新 cp `confidence=="undecidable"` | 停止，L3；不得标记「已恢复」 | **L3** |
| 崩溃（started 无 completed） | recover 检出 | 不自动重试；该批路径入 `uncertain`；L3 呈报 | **L3** |

---

## 六、人类回滚 vs 机器回滚（抗灾止损）

| 维度 | 人类回滚（f28 / 手动） | 机器回滚（抗灾止损） |
|---|---|---|
| **目的** | 试验性代码、追溯责任、误操作纠正 | 大灾难止损，回到可继续工作的断面 |
| **粒度** | 消息 / 单步 / 单文件 / 路径集 | 路径集（G1）/ 断面（G2）；batch 前缀（DC1） |
| **触发** | 人类手势（即授权） | 灾难检测 + **人类确认**（L3 闸门包） |
| **可接受性** | 交互级（单路径 ≤20ms 热，整次 ≤1s）[设计 M1_b] | 分钟级 RTO 可接受，**不接受静默丢写** |
| **RPO 口径** | ≤1 消息边界（≈1–30s）[设计] | 典型 60s / 最坏 ≤300s [设计 M1_b] |
| **幂等键** | `cap.revert:<sid>:<messageID>[:requestID]` [源码 E16] | `callID→opID`；灾难批量用 `disaster:<class>:<sid>:<cpID>` |
| **审计差异** | 必须可追溯（谁、哪条消息、哪些路径） | 必须可追溯 **+ 灾难证据**（`disasterClass/triggerSignal/recoverySource`） |
| **失败升级** | 冲突 → UI 呈现（用户再决策） | 冲突/缺失 → **强制 L3**，不得自动降级 |
| **典型禁止** | 静默覆盖他人写 | 自动静默回滚 / 跨会话全局覆盖 |

### 6.1 「不做任意时刻时间旅行」的设计含义（明确不做 + 代价）

| 明确不做 | 依据 | 代价（诚实边界） |
|---|---|---|
| 秒级连续断面（每编辑步 ~1s） | SA 15.88%（P1）vs 目标 ≤1%（P5 0.85%）[实证 M2 / 设计 M1_b]，与裁决 6 矛盾 | 无法闪回到「上一步」级；仅回到网格点 |
| 任意 seq 时间旅行 | 保留 N=90 + 60s 补点 ⇒ 远端粒度 ≈2.67 天 [设计 M1_b §3.3] | 超窗 `target` → `E_CP_NOT_FOUND`；不得就近凑 |
| 恢复 bash 未记录的外部写 | 真写 4.4–6.4%、事件覆盖缺口 8.2–11.5% [实证 B18/B19] | 这些路径**不可回滚**，只标 partial + 建议人工 |
| 跨会话 / 跨实例全局覆盖 | 回滚面 = 本 session 的 cp 记录路径（`preserveUntracked=true`） | 不抹他人；跨实例只能到 barrier |
| 行级 / 子文件撤销 | 记录单位 = 文件（`after` blob） | 文件内局部改动不可逆 |
| 自动静默回滚 | L3 硬约束（E6） | 灾难后需人类一次确认（≈秒级人工成本） |
| 恢复 GC 已删且无副本的历史 | GC 只删不可达 + grace | 删后不可回滚（设计上以保留策略兜底） |
| bootstrap 之前的写 | dev overlay=0 / 产品需 O(F) seed | 首 cp 必 `partial(attach_gap)` [源码 M4 §8]；bootstrap 成本 191.4s Python / 0.75–0.86s git [实证 B6/B8] |

---

## 七、信号字段与路由表

> 约定：`来源` 列指产生方；`路由` 列使用现状通道名（U6 `notify`/`publish`/`ask_user`、U1 `append`、服务总线、`status` API）。字段名严格取 M4_a / U6 / schema 现有拼写。

### 7.1 checkpoint 结果字段（服务响应 + 事件）

| 字段 | 类型 | 必填 | 来源 | 路由 | 层级 / EC | 幂等/去重 | 备注 |
|---|---|---|---|---|---|---|---|
| `cpID` | CPID | 是 | checkpoint | 响应 + `cp.published`/`cp.partial` + U1 `checkpoint_ref` | — | 内容寻址（天然幂等） | `H("cp"‖…‖root‖parents)` |
| `confidence` | `complete\|partial\|undecidable` | 是 | checkpoint | 响应 + status + 决定 L1/L2/L3 | **EC-6/EC-7 分流键** | — | 唯一权威判据（勿用 `E_PARTIAL` 判） |
| `uncertain` | PATH[] | 是（可空） | checkpoint | `cp.partial` + status + L2 `content` | EC-6 L2 | 随 `signal_id` | 效应未知路径 |
| `openIntents` | CALLID[] | 是（可空） | checkpoint | `cp.partial` + status | EC-6 L2 | 随 `signal_id` | 未结算工具调用 |
| `qEvent` / `qWrite` / `qEffect` | u64 ×3 | 是 | checkpoint | 响应 + status | 诊断 | — | 三 watermark（相对 `Q_eff`） |
| `jseqLo` / `jseqHi` | u64 | 是 | checkpoint | 响应 | 诊断 | — | `Q_eff = jseqHi` |
| `root` | OID | 是 | checkpoint | 响应 | — | 内容寻址 | 提交点 |
| `deduped` | bool | 是 | checkpoint | 响应 | — | `callID` 命中 | 重投返回首次结果 |
| `warnings` | string[] | 是（可空） | 响应信封 | 响应 + L2 `content` | 影响层级 | — | `deadline` / `attach_gap` / `journal_tail_truncated` / `partition_minority` |
| `auditSeq` | u64 | 是 | 响应信封 | 响应 + 审计 | — | 首次执行序号 | 重投返回首次序号 |
| `partition` | `healthy\|minority\|stale` | 集群必填 | 响应信封 | 响应 + L2 | 影响层级 | — | 分区视图 |
| `cp.partial`（事件） | event | partial 必发 | 服务总线 | 服务总线 → 治理消费者 | EC-6 L2 | `signal_id="cp.partial:"+cpID` | **不得静默**（缺则判缺陷） |

### 7.2 U6 信号字段（三人机出口）

| 字段 | 类型 | 必填 | 来源 | 路由 | 层级 | 幂等/去重 | 备注 |
|---|---|---|---|---|---|---|---|
| `signal_id` | string | 是（入口生成/可传） | 调用方派生优先 | `publish` | — | **主去重键**（进程内 seen≤1024） | 建议派生式（见 X3） |
| `signal_type` | `question_card\|awaiting_human\|notification\|governance_status` | 是 | 调用方 | `publish` | 决定分形 | — | 四枚举 [源码 E12] |
| `level` | `L1\|L2\|L3` | 是 | 调用方 | `publish`/`notify` | **EC-6/EC-7** | — | `L3` 仅作强提醒，不阻塞（X1） |
| `session_id` | string | 是 | 调用方 | `publish`/`notify`/`ask_user` | 寻址 | — | 空 → fail-closed |
| `parent_session_id` | string\|null | 否 | 调用方 | `publish` | — | — | 子代理场景 |
| `payload.content` | string | notification 必填 | 调用方 | `publish`/`notify` | L2 | — | **partial 三段模板**（§4.2） |
| `payload.status` / `payload.detail` | string | governance_status 必填 | 调用方 | `publish` | L2 | — | `submission_pending_timeout` 等 |
| `question_id` | string | 是（入口生成） | `ask_user` | `question_card` | L3 | 卡与回传同键 | `resolve(question_id)` |
| `question.options[]` | `{label,impact,risk}` ×2–4 | 是 | 调用方 | `ask_user` | L3 | — | schema 强制 [源码 E11] |
| `question.context_summary` | string | 是 | 调用方 | `ask_user` | L3 | — | 必须含状态/理由/未闭合项 |
| `question.submission_id` | string | `governance_submission` 必填 | 调用方 | `ask_user` | L3 | 账本寻址 | `permission_ask` 必须 `None` |
| `payload.request_id` | `per_…` | `permission_ask` 必填 | 核 | `publish(question_card)` | L3 | 核回传键 | 前缀强制 |
| `payload.state` | `enter\|clear` | awaiting_human 必填 | 调用方 | `publish` | L2 | — | 等待态可见性 |

### 7.3 rollback / verify / status 字段

| 字段 | 类型 | 必填 | 来源 | 路由 | 层级 | 幂等/去重 | 备注 |
|---|---|---|---|---|---|---|---|
| `opID` | OPID | 是 | rollback | 响应 + 审计 + `rb.*` | L3 结果 | `callID→opID` | f28 同源 `cap.revert:…` |
| `targetCp` / `range` | CPID / obj | 是 | rollback | 响应 + 审计 | — | — | 实际作用区间 |
| `reverted` / `skippedAlready` / `conflicts` | PATH[] / PATH[] / Conflict[] | 是 | rollback | 响应 + UI | **禁静默** | 路径守恒 C4 | 三分区穷尽 |
| `opRecordOid` | OID | 是（非 dry_run） | rollback | 响应 | 审计可寻址 | 内容寻址 | — |
| `result` | `ok\|partial\|conflict\|aborted\|error` | 是 | rollback/审计 | 审计 + L2 | 升级判据 | — | — |
| `mismatches[]` / `origins` / `missing` | obj[]/oid[]/oid[] | 是 | verify | 响应 + `verify.mismatch` | L2（可修）/L3（致命） | `signal_id=verify.*` | `kind` 五枚举 |
| `session.confidence` / `degradedReasons` / `cluster.partition` | — | 是 | status | 只读查询 | 诊断 + 层级 | — | 「不静默」判据 c 来源 |
| `question_id`（partial 的 L3） | string | S3/S4 必填 | ask_user | `question_card` | L3 | 主键 | 裁决后按 `task_id`/`submission` 续接 |

### 7.4 幂等键总表

| 键 | 作用域 | 派生 | 失效点 |
|---|---|---|---|
| `callID` | 单请求 | 客户端 ULID/UUIDv7 | payload 不同 → `E_IDEMPOTENCY_KEY_REUSED` |
| `cpID` | checkpoint | 内容寻址 | — |
| `opID` | rollback | `H("op"‖callID)` / `cap.revert:<sid>:<target>` | 不得复用同一 opID 重跑 |
| `signal_id` | U6 信号 | 建议 `"<event>:<cpID>"` / `"<event>:<opID>"` | **进程内 1024 + 不持久化**（X3） |
| `question_id` | 请示 | 入口 uuid4 | resolve 后幂等 False |
| `leaseEpoch` / `attachEpoch` | 集群 | 单调令牌 | 旧 epoch → `E_WRITER_FENCED`/`E_STALE_ATTACH` |
| `generation` | GC | 单调代 | 同代重跑幂等 |

---

## 八、失败模式

| # | 失败模式 | 机判（可复算） | 处置 |
|---|---|---|---|
| F1 | **partial 被吞** | 存在 `confidence=="partial"` 的 cp，但 `cp.partial` 事件数 == 0 或 U1 无 `checkpoint_ref==cpID` 记录 | 判缺陷（§4.2 no_silence a/b/c 任一不成立） |
| F2 | **L2/L3 误分（降级）** | `confidence=="undecidable"` 却只有 L2 信号（无 `question_card`/闸门包） | 判红线：不可判定被当可继续 |
| F3 | **L2/L3 误分（过升级）** | `confidence=="partial"` 且 `uncertain/ openIntents` 均空、`coverageShortfall=false`，却发 L3 阻塞 | 判冗余阻塞（agent 呆滞源；`ask_user` 300s） |
| F4 | **信号风暴** | 60s 内同 `(session, signal_type)` UI 呈现 >3 条 | UI 聚合（S14）；U1 仍逐条（不静默） |
| F5 | **回滚审计缺失** | `op=="rollback"` 无 `AuditRecord`，或 `rb.started` 无对应 `completed/aborted` | 判缺陷；recover 标 `uncertain` + L3 |
| F6 | **f28 幂等键分叉** | 同 `(session,messageID)` 两次 revert 得到不同 `opID`，或桥层自拼 `cap.` 串 | 判缺陷（键必须单点派生，桥只校验） |
| F7 | **`deferred` 当批准** | `ask_user` 超时后继续写工作区 | 判红线（超时=未裁决） |
| F8 | **冲突被计成成功** | `result=="ok"` 但 `conflicts≠[]`；或路径守恒 C4 不成立 | 判「静默丢路径/吞冲突」 |
| F9 | **`complete` 被当「物理无撕裂」** | 声称 complete 却未做 `hash(disk)==after` 核对即宣告「盘面无损」 | 判越权承诺（complete 只管逻辑层） |
| F10 | **超时断面当完整回滚面** | `coverageShortfall=true` 仍按 `Q_claim` 回滚 | 判缺陷；回滚面必须限 `Q_eff` |
| F11 | **永久 partial 陷阱** | `deduped=true` 重投返回首次 partial，事后 verify 已清但调用方仍拿旧 partial | 需新 `callID` 新 cp；`status` 显示最新而非缓存 |

---

## 九、未判定（Top）

| # | 项 | 缺什么 |
|---|---|---|
| U1 | L2 的「partial 常态」是否会淹没人类注意力（真实 partial 频率未测） | 需运行期统计 `cp.partial / cp.published` 比值（本叶无实机数据；仅结构性推断 D3） |
| U2 | `notify("L3")` 非阻塞形态是否应被禁用（或仅保留为强提醒） | 需 U6/f26 归属方裁决（涉契约语义，M1-c-X1） |
| U3 | 非 submission 场景的 L3 载体（运维/集群分歧） | 需 `permission_ask` 分形或新增 `source`（契约变更 → s0601，M1-c-X5） |
| U4 | `signal_id` 跨重启/跨实例去重的落点 | 需 U6 归属方决定（进程内 seen 1024 明显不足，M1-c-X3） |
| U5 | 灾难证据 10 个新审计字段是否被 M4-a 接受 | 需 M4-a 复核（add-only，非 public 契约） |
| U6 | `conflicts[].reason` 是否需要新增 `stale-root` / `policy-refused` 枚举 | 需 M4-a（当前三枚举可能不够覆盖分区冲突） |

---

## 十、与基线冲突（不自改契约；逐条给建议）

| # | 冲突 | 证据 | 建议 |
|---|---|---|---|
| **M1-c-X1** | U6 `notify(level="L3")` 只产 `notification`（**非阻塞**），但 EC-7 L3 语义为「阻塞等待人类裁决」——同一 `level` 字面量承载两种语义，易造成「假阻塞」 | [源码] `u6:729-770`（notify L3→notification）+ `u6:810-960`（ask_user 才阻塞） | 约定层固定：**L3 阻塞一律走 `ask_user`**；`notify("L3")` 仅作强提醒。若要强制，需 U6 归属方在契约层加约束（不擅自改） |
| **M1-c-X2** | U1 事件 **8 字段固定且 `set()` 全等校验**，无结构化数组字段 ⇒ `uncertain[]` / `openIntents[]` 无法进 U1 | [源码] `u1:43-55,362-374` | U1 只落摘要（`event_type="状态_标注"`、`checkpoint_ref=cpID`、`decision="checkpoint partial"`、`rationale` 内含计数与前 3 条路径）；结构化留在服务总线 `cp.partial` + `status`。**不得**把 JSON 硬塞 `rationale` 当机器可读字段 |
| **M1-c-X3** | U6 `signal_id` 入口 uuid4 生成、去重集合 1024 且**进程内**（跨重启丢失）⇒ 「不得静默」在 UI 侧无法跨重启保证；30s 网格下 1024 条 ≈ 8.5h 即逐出 | [源码] `u6:80,203-222,639-673` | 调用方派生稳定 `signal_id`（`<event>:<cpID>`，字段已允许字符串传入），并加窗口聚合；跨重启保证由 U1 全量落账兜底（D6） |
| **M1-c-X4** | `stage_seam_contract.checkpoint_signal` 只有 `stage_id/step_id/boundary_type(2 枚举)/timestamp`，与崔判官 checkpoint（`session/seq/boundary(11 值)/root/confidence/…`）**不同物**；直接复用会丢 confidence/watermark | [源码] `stage_seam_contract.schema.json:16-40` vs [源码] `M4_a §2.1` | **不复用**该 definition；崔判官 cp 信号另立 `cz_pg_checkpoint.schema.json`（新增公共契约须走 **s0601**）；两者边界在文档显式声明。本叶不改 `public/` |
| **M1-c-X5** | `ask_user` 强制 `submission_id` 非空（`governance_submission` 分形），崔判官的非 submission L3（运维修复 / 集群分歧 / verify 致命）无 `submission_id` 可用 | [源码] `u6:860-867` + `:444-499` | 走 `permission_ask` 分形（`publish(question_card)` + `payload.request_id="per_…"`）或新增 `source`（契约变更 → s0601）；不得伪造 `submission_id` |
| **M1-c-X6** | M4 checkpoint 的 partial 判定（`openIntents/uncertain/warnings`）**未区分** `Q_eff < Q_claim` 与三谓词失败，两者会产生同一 `confidence=partial` | [源码] `M4_a §2.1:193-194` | 采纳本叶 D1：结果增 `qClaim`（请求水位）与 `coverageShortfall`（bool），add-only；否则「超时」与「效应未知」在治理侧不可分，回滚面无法正确收窄 |
| **M1-c-X7** | `E_PARTIAL`（200/206）与 `confidence=partial` **双表达**，若路由用 error code 判层级会误判 | [源码] `M4_a §3` 错误码表 + `§2.0` 响应信封 | 路由判据**只读 body.confidence**（+ `warnings`/`coverageShortfall`）；`E_PARTIAL` 仅作 transport 提示 |

---

## 十一、独立闭合判据（机判）

```yaml
closure_criteria:
  1_truth_table_8:
    check: "§2.2 表体 (E,W,F) 三元组集合"
    pass: "set == {(0,0,0)…(1,1,1)} 且 len == 8"        # 实际 8
  2_truth_table_distribution:
    check: "按 confidence 分组计数"
    pass: "{complete:1, partial:3, undecidable:4}"        # 实际一致（RF-1）
  3_l2_l3_rows:
    check: "§3.2 主表数据行数（S1..S14）"
    pass: "rows >= 7"                                     # 实际 14
  4_signal_fields:
    check: "§7.1+§7.2+§7.3 字段行并集（去重按字段名）"
    pass: "distinct_fields >= 10"                         # 实际 ≥ 30
  5_red_first:
    check: "RED 捕获 AssertionError 数 / GREEN 通过数"
    pass: "red_hits >= 2 且 green_passes == red_hits"     # 实际 3/3
  6_no_closure_claim:
    check: "全文正则 `(本叶|M1-c)\\s*(已)?闭合` 命中数"
    pass: "hits == 0"
  7_u6_field_alignment:
    check: "§3.2 载体列出现的 U6 调用名 ∈ {notify, publish, ask_user, 闸门包}"
    pass: "true"                                          # 无自造载体名
```

---

## 十二、红先证记录（3 条；RED=反事实必须 AssertionError，GREEN=正向通过）

> 器械自检（先于结论）：脚本文件存在 ✔；用例数 3 ✔；RED 命中 3 ✔；GREEN 通过 3 ✔；`elapsed_s=0.000`（≤5min）✔；纯本地纯函数、不下发子进程、无 GUI 依赖、未启停 dev/核/桥、未 kill 进程 ✔。
> 复算：`python C:\Users\jopsa\AppData\Local\Temp\opencode\m1c_redfirst.py`，期望 `red_hits=3, green_passes=3`。
> （控制台中文显示为 OEM 代码页乱码，不影响断言与计数；判定只看 `red_hits/green_passes`。）

### RF-1 · 三谓词真值表非恒真

- **RED**：`assert verdict(True, False, True) == "complete"`（「悬挂 intent 仍算 complete」——错误期望）→ **AssertionError** ✔
- **GREEN**：`verdict(T,F,T)=="partial"`、`verdict(T,T,F)=="partial"`、`verdict(T,T,T)=="complete"`、`verdict(F,T,T)=="undecidable"`；且 8 组合计数 `{complete:1, partial:3, undecidable:4}` ✔
- 判据含义：真值表有区分力；`q_event` 是硬前提，`q_write/q_effect` 只降覆盖。

### RF-2 · partial 不得被吞成 L1 静默

- **RED**：`route_cp("partial")[0] == "L1"`（「partial 静默」——错误期望）→ **AssertionError** ✔
- **GREEN**：`route_cp("partial")==("L2","notification",False)`；`route_cp("undecidable")[0]=="L3"` 且 `blocking is True`；`route_cp("complete", coverage_full=False)[0]=="L3"`（覆盖不足不得静默）✔
- 判据含义：partial → L2 非阻塞（可继续）；undecidable / 覆盖不足 → L3 阻塞。

### RF-3 · 回滚 L3：服务自主必须被拒

- **RED**：`authorize_rollback("service") == "ok"`（「服务可自主回滚」——错误期望）→ **AssertionError** ✔
- **GREEN**：`authorize_rollback("service")=="E_ROLLBACK_REQUIRES_HUMAN"`，`human` / `governance` == `"ok"` ✔
- 判据含义：与 M4_a `actor∈{human,governance}` 硬约束一致，回滚不可能被服务自动化。

---

## 十三、索引

- 组级契约：`test_reports/investigation/cui_panguan_northstar_20261102/M0_contract.md`
- 组级中间稿（§四/§五 骨架与术语来源）：同目录 `M1_semantics.md`
- 人类裁决：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md`（§4.3 灾难分类 / §4.4 回滚是 L3）
- 架构与 API：同目录 `M4_architecture.md`（§3.1/§3.2/§3.3/§4/§5.4/§15.1/§15.3）、`M4_a.md`（§2.1/§2.2/§3/§7.1）
- 语义算法：同目录 `M1_a.md`（DC1–DC8）、`M1_b.md`（RPO/RTO 阈值）
- 单次算法报告 §六：`test_reports/investigation/snapshot_algo_20261102/REPORT.md`
- 治理信号现状：[源码] `modules/模块6_人机信号网关/u6_human_signal_gateway.py`、[源码] `public/schema/stage_seam_contract.schema.json`、[源码] `modules/模块1_治理事件日志/u1_governance_ledger.py`、[源码] `modules/模块2_状态投影引擎/u2_state_projection.py` / `u2_checkpoint_detection.py`
- f28 对齐：[源码] `.trae/specs/f28-capability-fusion/spec.md`、`modules/模块3_控制面闸门/capability_keys.py`
- 红先证脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\m1c_redfirst.py`
