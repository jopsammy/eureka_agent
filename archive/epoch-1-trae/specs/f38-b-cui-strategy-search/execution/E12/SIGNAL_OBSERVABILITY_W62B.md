# SIGNAL_OBSERVABILITY_W62B — 六类代理信号可观测性审计

> **任务**：ℱ₁ 落地的唯一前置——审计「六类代理信号（手记 §115）在产品里到底能不能观测到、在哪、缺什么」。
> **性质**：只读代码审计 + 只读既有落盘数据。**未起实例/端口，未连/未重启核·桥·Cherry，未改产品码**。
> **run**：`20261130T193118Z`｜**中层**：W62-B｜**叶**：L1/L2/L3/L4（id 见 §7）。
> **证据**：`test_reports/f38/f38b_w62b_signal/20261130T193118Z/{L1,L2,L3,L4}_signals.{md,json}` + `GROUP_CONTRACT_W62B.md`。
> **三值口径**：已确认 / 未闭合 / 当前不可判定。**本审计只给出「可得性清单」，不宣称任何信号已接通、不宣称闭合。**
> **核验**：叶的 `file:line` 声明已由中层抽样独立复核（§6），20+ 处全部与源码一致。

---

## 0 · 一句话总账

六类信号**没有一类「完全不可得」**，也**没有一类「开箱即可直接训练」**：每一类都至少存在一条**实时或落盘**读取通道，但都缺结构化字段或关键上下文（触发者身份 / verify 明细 / 异常栈 / 重试计数 / 一等终止事件 / 结构化 agent 字段）。
→ **ℱ₁ 可以开工**（信号来源真实存在、可离线重建一部分），但**必须先补 §2 的最小埋点**，否则训练标签只能从自由文本/单布尔/缺失字段里弱推断。

---

## 1 · 六类信号 × 可得性矩阵（表）

| # | 信号 | 可得性 | 读取主源 | 延迟 | 可回放 | 主要缺口 |
|---|---|---|---|---|---|---|
| 1 | 回滚执行（人类/agent） | **现在就能读**（行为）＋**未闭合**（触发者不可分） | `journal.log` `kind="rollback"` + `op.started/finished`；`status().root_pointer.rollback`；restore_receipt；fs `<data_dir>/journal.log\|checkpoints.jsonl\|ROOT` | 实时（`sync=True`） | **是**（定长帧 `seq/prev_hash/hash` 链，`scan_frames/Journal.recover`） | 无 `actor/initiator`；只含 path+hash，无法关联原始错误 |
| 2 | 校验失败 / hash 不符 / 测试挂 | **部分可得**：`verify()` 返回值可读；生产只落 `verified:bool`；持久完整性可读；**测试挂运行期未找到** | `runtime.verify()` `{ok,hash_mismatch,missing,missing_content,checked,code}`；producer `--report` `verified`；`checkpoints.jsonl`(CUI-E-306)/journal(CUI-E-301/302/303)/timeline(CUI-E-203)；模块3 `submission_events.jsonl` `execution_failed` | verify 实时；producer 批/run-scoped；持久完整性仅事后；模块3 实时追加 | **部分**（链+`action.failed` 可重放；`hash_mismatch` 路径清单不落盘 → 不可回放「哪条路径不符」） | verify 明细被丢只剩布尔；`tool.failed` 未归一为独立事件；测试挂无运行期桥 |
| 3 | 工具报错 / 异常栈 | **message+拒绝理由可得**；**异常栈不可得/当前不可判定**；**桥结构化工具错误字段不可得** | SSE `session.next.tool.failed` `data.error`(string)/`tool`/`input`/`callID`/`partID`；核 sqlite `part.state.status="error"` 的 `state.error`；bridge.log 仅 access INFO | 实时 SSE；DB 准实时（事后批读） | **部分**（tool.failed 语义+message 可从核 DB 重建；桥不存 SSE 原始帧；**栈不可回放**） | 无统一 error schema；全链路无 `stack`；bridge.log 无工具错误通道；治理侧不消费 tool.failed |
| 4 | 重试风暴 | **部分可得**：guardian 重启 / root-repacing 可得（结构化计数）；**`send_prompt` 瞬态 503 + SSE 重连仅日志无计数（需埋点）**；桥 `bridgeCounters` 是容量非重试；通用连续失败计数不可得 | `test_reports/kernel_standalone_guard.json` `retry.{fastUsed,slowUsed,total,max,quiesced,nextDelayS}`；`kernel_guardian_events.log`；`f34/f34e/events.jsonl` `attempt`；`GET /healthz` `bridgeCounters`(容量) | guard ~5s 心跳；jsonl 即时；healthz 实时(内存) | **部分**：guard record 否(单快照)；events jsonl **是**；healthz 否(内存) | `send_prompt`/SSE 重试无计数器；无通用 `consecutive_failure` |
| 5 | 用户打断（GUI/集群UI/TUI，使会话终止） | **部分可达**（能从核 DB `part/message/event` 推断，**无一等「会话被打断」事件**） | 核 DB `part.state.metadata.interrupted==true` + `cancelReason.source`(human/engine/interrupted/arbiter)；`message.error.name=="MessageAbortedError"`；`event` 表 `message.*`；SSE 同帧；治理子 U1 `events.jsonl` `execution_failed`+模块3 | 实时 SSE / DB 即时（批·事后可读） | **部分**（event/part/message 按 `session_id` 可重放；**纯文本轮或空闲会话打断无痕不可回放**） | 核无 `session.aborted` 一等事件；plain 会话不落 U1/模块3；空闲 abort 无痕；terminated 表均内存态 |
| 6 | 非 Geass 触碰 `public` 被拒 | **部分可得**（U1 有 `decision=deny` 结构化行，但 `agent/action/resource` 仅在 `rationale` **自由文本**；核 `permission` 表**无 decision 列、日志无 agent 字段**） | 模块1 `data/events.jsonl` `permission_裁决`/`decision=deny`/`source=规则引擎`；`opencode.log` `action.pattern=**/public/** action.action=deny`；核 `permission` 表(无判决)；核 `event.tool.failed` error.message | U1 实时；核日志实时 | **部分**：U1 events **是**(append-only)；核日志 部分(779MB 无轮转)；permission 表 是但无判决 | U1 schema 冻结 8 字段不能加→须旁路结构化 sink；核侧 agent 身份缺失；跨层关联 ID 未验证 |

**汇总**：现在就能读（含行为与主源）：1、部分 2/4/5/6；需加埋点：2(明细)、3(stack)、4(主路径重试)、5(一等事件/plain)、6(结构化 agent)；完全不可得：**无**（异常栈生产链路属「不可得/当前不可判定」，但 message 层可得）。

---

## 2 · 缺失埋点的最小清单（文件级 + 字段级 + 估算工作量）

> 目标 = 让 §2 之后每类信号都具备「结构化 + 可离线回放 + 含触发者」的最小标签。按**依赖顺序**排列；S≈0.5 人日、M≈1–2 人日、L≈>2 人日。

| # | 信号 | 文件级 | 字段级 | 估算 | 备注 / 依赖 |
|---|---|---|---|---|---|
| A | 1 回滚 | `cui/core/rollback.py`(`_audit`)、`cui/core/runtime.py`(`_append_op`/`rollback`) | journal `kind="rollback"` 与 `op.started/finished` 帧增 `actor`(human/agent) + `initiator`(session_id/agent_id/CLI)；`RollbackResult.actor` | **S** | 向后兼容新增字段，无契约破坏 |
| B | 2 校验 | `cui/producer.py`（发布回读处） | `PublishResult`/checkpoint record/`--report` 增 `verify{hash_mismatch[],missing[],missing_content[],checked}`（当前仅 `verified:bool`） | **S** | 直接复用 `runtime.verify()` 已有结构 |
| C | 2 工具错误归一 | `cui/producer.py`（`normalize_event`） | 识别 `tool.failed`/`status=error` → 独立 `kind="tool_error"`（含 `tool/call_id/error_code/status`），而非仅 `degraded` 字符串 | **M** | 现落 `degraded "tool_error:%s"` |
| D | 3 工具错误 schema | `u0_kernel_adapter.py`(error 分支)、`u0_http_bridge.py`(`_DurableToolMapper`)、`sse_mapper.py`(`_normalize_error`) | 统一 error schema `{code,message,tool,call_id}`（消除两路径形状不一；`data.error` 为自由字符串） | **M** | 跨模块统一 → 需 **s0601** 评估 |
| E | 3 异常栈 | 核 `processor.ts:195-208` + U0 采集 | `stack`/`traceback` 字段（需核先透 defect cause，U0 才能采） | **M–L** | 跨核契约；当前核只给 message，`stack=` 多 `undefined` |
| F | 4 重试计数 | `u0_kernel_adapter.py::send_prompt` | 模块级计数器 + 事件（`retry_attempt`/`transient_marker`/`session_id`），桥 `/healthz` add-only 暴露（如 `u0TransientRetries`） | **0.5–1 d** | 现仅 `logger.debug` |
| G | 4 SSE 重连 | `u0_kernel_adapter.py::subscribe_events` | 把局部 `retries` 提升为模块级（`sseReconnects`/`sseGaveUp`），接 healthz | **0.5 d** | 现函数局部变量 |
| H | 4 通用失败 | 统一观测面（新增/旁路） | `consecutive_failure` 计数（跨路径）；现仅终态观察器局部 `fail_streak` 不外露 | **0.5–1 d** | 可选优先 |
| I | 5 终止一等事件 | 核 `processor.ts`（或 abort handler） | publish `session.aborted{sessionID,runId,source,cancelReason,eventId,seq}` | **~1h + schema** | 是最小但杠杆最高的一项 |
| J | 5 plain 会话落账 | `u0_http_bridge.py::_handle_interrupt_session` | plain 会话打断轻量落盘（不走 submission 语义）：`{session_id,source=human,requestedAt,affectedSessionIds}` → events.jsonl | **0.5 d** | 现仅治理子经 `settle_submission_human_aborted` 落账 |
| K | 5 空闲 abort | 核 `run-state.ts:122`(no-op 分支) | 补轻量事件（避免「打断无痕」） | **0.5 d** | — |
| L | 6 权限拒绝 sink | 模块3（U3 侧已知 agent）新增旁路 `permission_denied.jsonl` | `{ts,agent,action,resource,decision,source_key,request_id}` | **1–2 d** | **绕开 U1 冻结 8 字段**（无须 s0601 公共契约变更）；核侧 agent 身份补 **0.5–1 d** |
| M | 2/3 测试挂运行期桥 | 新增「测试结果 → 运行台账」通道 | 接 pytest 非零/超时到运行期可读账（现仅 `test_reports/**` 离线） | **M–L** | 现状无运行期落点 |

**最小可开工集（建议）**：A + B + C + F + I + J + L ≈ **5–7 人日**，即可把六类信号提升到「结构化 + 可回放 + 含触发者/身份」的训练可用下限。其余 D/E/G/H/K/M 属增强。

---

## 3 · 现有「可离线回放」的信号集合（能立刻用于训练的）

> 判据：信号**已落盘**且**可按 seq/session_id 离线重建**。可直接作为「信号是否在窗口内出现」的标签来源；**特征工程不在本审计范围**。

| 信号 | 可回放源 | 粒度 | 立即可用性 | 限制 |
|---|---|---|---|---|
| 1 回滚执行 | `journal.log` `kind="rollback"`（`scan_frames`/`Journal.recover`） | 帧级（含 applied/conflict/skipped/coverage/path+hash） | **是** | 不含触发者（→需 A） |
| 2 持久完整性 / 校验失败 | journal 链 `CUI-E-301/302/303`、checkpoint digest `CUI-E-306`、timeline `CUI-E-203` | 事件级（异常码） | **是** | 仅「坏/不坏」；`hash_mismatch` 路径清单不落盘（→需 B） |
| 2 上交执行失败 | 模块3 `submission_events.jsonl`（`execution_failed`/`action.failed`） | 事件级 | **是** | 无 hash/verify 粒度；`human_rejected` ≠ 本信号 |
| 3 工具报错 | 核 sqlite `part.state.status="error"` 的 `state.error`（字符串） | part 级 | **部分** | 只有 message，无 stack；需从核 DB 重建 |
| 4 重试（部分） | `f34/f34e/events.jsonl`（`root_repacing_attempt.attempt`）；`kernel_guardian_events.log` | 事件级 | **是（仅这两族）** | `send_prompt`/SSE 重试不可（→需 F/G） |
| 5 用户打断 | 核 DB `part`(`interrupted`+`cancelReason.source`)/`message`(`MessageAbortedError`)/`event` | part/message/event 级 | **部分** | 纯文本轮/空闲打断无痕；无一等事件（→需 I/J/K） |
| 6 非 Geass 触碰 public 被拒 | 模块1 `events.jsonl` `deny` 行（append-only） | 事件级 | **部分** | agent/action/resource 在 `rationale` 自由文本（→需 L） |

---

## 4 · 风险：哪些信号与真灾相关性弱 / 易被伪造 / 有隐私问题

1. **与真灾相关性弱 / 代理偏差（手记 §115、E2/E3 已承认，不在本代保证内）**：
   - 「工具报错」大部分是模型自纠正的**正常路径**（核把可恢复失败视为模型自纠，非 ERROR），作灾代理信噪比低。
   - 「回滚执行」在本工程是 **L3 不可逆动作、人类/闸门触发**，频率低且语义重，稀缺但偏置强（人工而非灾驱动）。
   - 「非 Geass 触碰 public 被拒」在本工程是**治理设计使然**（频繁、由规则边界产生），其分布随规则变化而漂移，**不是灾的稳定代理**。实测 `events.jsonl`：deny 174 / 含 `public` 60 / 含 `Geass` 2——高频且被治理结构主导。
   → 结论：本代只可声称「预测**信号到达率**」，不可声称「防灾 / 九成」。

2. **易被伪造 / 可被 agent 自身诱导**：
   - 「重试风暴」可由 agent 主动重试、或瞬态环境诱导；且 `send_prompt`/SSE 重试当前**仅 DEBUG 文本**，生产日志级别可能不落盘 → 既可被制造也可被漏采。
   - 「工具报错」可被 agent 构造（喂非法输入）；「public 被拒」可被主动 bait（试探治理边界而后 `governance_submit`）。
   - 「校验失败/hash」可被测试/篡改文件诱导，未必反映真实损坏。
   → 训练时须对「自诱导信号」降权或区分触发源（这也是给信号加 `actor/initiator/source` 的第二个理由）。

3. **隐私 / 取证风险**：
   - 回放源（核 `part`/`event`、`opencode.log`）含**完整聊天与工具输入/输出**，可能含密钥、绝对路径、用户内容；用于训练必须先**脱敏/裁剪**。
   - `opencode.log` 实测 **779MB 单文件、无 `.1` 轮转**，扫描成本高、易随清理失证；作唯一 deny 证据不稳。
   - `cancelReason` 载荷含 `owner{projectId,agent,treeRootId}`、`sessionId` 等标识，跨会话回放涉及归属信息。
   - 主进程/桥/适配器的 `terminated`/`terminalRecord` 表均为**内存态**（重启即丢），**不得当可回放证据源**；durable 证据只有核 DB。

---

## 5 · 独立核验记录（中层抽样复核，防臆造）

对叶 `file:line` 抽样 10 组、覆盖 4 叶，逐行读取源码核对，**全部一致**：
- L1：`cui/core/runtime.py:2025-2073`（`verify`，`:2067` `ok` fail-closed，`:2062` `missing_content`）✓；`cui/producer.py:1069-1077`（`verified=bool(report.ok)`，明细被丢）✓；`cui/core/rollback.py:386-424`（`_audit`→journal，无 `actor`）✓
- L2：`sse_mapper.py:156-161`（`_map_tool_failed`）✓；`u0_kernel_adapter.py:633`（`SEND_PROMPT_TRANSIENT_RETRY_DELAYS=(0.2,0.5,1.0)`）✓
- L3：`rejection_classifier.py:143-150`（`a3:resource_boundary` fallback）✓；`u1_governance_ledger.py:43-52`（8 固定字段，无 agent/action/resource）✓；`u0_kernel_adapter.py:1643-1653`（重试仅 `logger.debug`、无计数）✓
- L4：`processor.ts:597-619`（`cancelReason`+`interrupted`+`message.completed`）✓；`handlers/session.ts:280-305`（`abort`→`promptSvc.cancel`）✓

> 核验方法：读取各文件对应行窗口逐字比对。未逐条复核的声明标注「叶报告，未逐行复核」；涉及 sqlite/日志的**计数类**声明（如 deny 174、interrupted 6153）为叶只读抽样实测，本审计未复算。

---

## 6 · 未闭合 / 边界（不宣称闭合）

- 本审计**只给可得性清单**；「补埋点后训练是否有效」取决于 §4 的代理偏差，不在本次审计结论内。
- 全部 `file:line` 取自本机当前工作树快照，后续代码变更需重核。
- 「测试挂运行期落点」当前**未找到**（仅 `test_reports/**` 离线产物）——三值：**当前不可判定**。
- 异常栈生产链路三值：**当前不可判定 / 不可得**（message 可得，stack 不可得）。
- 未执行任何实例/端口/核/桥/Cherry 操作；未改产品码。

---

## 7 · 叶台账（task_id 逐字）

| 叶 | 范围 | task_id |
|---|---|---|
| L1 | 信号1 回滚 + 信号2 校验/hash/测试挂（module14） | `ses_dd20ed9f0ffeVBDfz34R1n0h5r` |
| L2 | 信号3 工具报错/异常栈（module0 核/桥） | `ses_dd20ec0ceffekBhEbPlSQrfahq` |
| L3 | 信号4 重试风暴 + 信号6 非 Geass public 被拒 | `ses_dd20ea523ffe40ukI24ckZDBy2` |
| L4 | 信号5 用户打断/会话终止 | `ses_dd20e8889ffezZ9Ih1icG25iGX` |

中层 W62-B（本文件作者）：组级契约 `GROUP_CONTRACT_W62B.md`，证据目录 `test_reports/f38/f38b_w62b_signal/20261130T193118Z/`。
