# 上下文自动压缩与上下文溢出显示修复组 — 组级契约（CONTRACT）

- 冻结时间：2026-12-18
- 角色：中层语义层（group lead，子代理承载）；主线程委派。
- 人类意图原文：「立刻修复。90%的limit的时候强制压缩。如果在设置页里context没有填，则无压缩，不生效」+「在由于上下文爆带来的中断时，gui和tui都应该有正确的显示，而不是简单的显示一个"回合中断"」。
- 本契约是本组三个叶（K 内核 / G GUI / T TUI）共同消费的唯一口径；任何叶不得单方面改变信号字段、取值或显示语义；若发现无法在不改 `public/**` 的前提下满足，停止并回报闸门包给主线程。

## 0. 组级边界（硬约束）

1. 不重启 / 不终止任何进程（共享核 23336、Cherry dev 等均在运行）。
2. 不改 `public/**`、不改 `.eureka/rules/**`、不改根 `AGENTS.md` / `current-note.md`、不改 `modules/模块i_EurekaProkaryon/contracts/provider_contract.json`。
3. 不大面积扫盘；不 git commit。
4. 变更留痕（rules-6）：各叶先在 `.trae/documents/` 建/更新自己的变更档，再改代码；完成后填写最终结果与测试记录。变更档路径：
   - K：`.trae/documents/20261218_模块i_自动压缩与上下文溢出信号.md`
   - G：`.trae/documents/20261218_模块0_上下文溢出GUI提示.md`
   - T：`.trae/documents/20261218_模块16_TUI终止原因显示.md`
5. Cherry 写面受 `.trae/specs/s5-finalization/cherry-write-surface.md` 约束（逐文件列名，先查名单再改；未列名回报主线程）。已核对：
   - `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` 在册（I/K/T/AV/AY/BA/BG-1 等行）；G 叶**仅**改终态错误/对账/超时兜底渠道相关区段（约 :1974-1991、:2973-3037、:3175-3215），不得触碰停止作用域 / f34 / f39 / f29 的其它区段。
   - 测试仅可追加到已列名的 `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts` 与/或 `EurekaAgentService.terminalFrame.test.ts`（均在册）；不得新建未列名测试文件。
   - **`cherry-studio-v1.9/src/main/services/agents/services/kernelCredentialErrors.ts` 未在 cherry-write-surface 列名 → G 叶不得修改**；由 G 叶在 `EurekaAgentService.ts` 终态处置区段做等价映射，并把「建议把 `model_context_overflow` 文案归并进 kernelCredentialErrors.ts / 将该文件列入写面」作为闸门包回报主线程。宿主 `kernelCredentialErrors.test.ts` 也不得改（未列名）。
6. 不改 `vitest.config.ts`（A 组 token）、不改 `preload` / `packages/shared/IpcChannel.*`。
7. Red-first：每个叶的新增/修改判据必须先证明能红（反事实断言 / 改前代码跑 fail 或本文件内的 counterfactual 门），再证明变绿；汇报关键输出（red→green）。

## A. 内核自动压缩（主语义；K 叶实现）

### A1. limit.context 来源与生效门

- 唯一来源：当前会话 provider 契约 `providers.<provider>.models.<ref>` 的 `limit.context`。`<ref>` 为 `_effective_model(sess)` 解析出的 model ref（含 agent lock 覆盖）；非法/缺失/null/非正整数（含 bool、<=0、字符串）→ **不自动压缩、不生效**；**不得使用任何默认兜底值**。
- 内核须通过 `ProviderRunnerPool` 暴露按 `(provider, model_ref)` 读取上下文的只读方法（解析规则与 `resolve()` 的 model_ref 归一一致：裸 ref 与 `provider/model`、`provider:model` 均可）；`provider_runner_pool.py` 解析 `_ProviderSpec` 时保留每模型合法 `limit.context`（缺失→None）；不得改契约文件/不硬编码模型窗口表。
- 仅当 `limit` 为合法正整数时自动压缩才可能生效；legacy 单 runner（无 provider 契约池）→ 无 limit → 不压缩。
- 已知配置偏差（只提示、本组不修）：契约中 `deepseek.models["deepseek-flash"].limit.context = 1380000`，而实测 provider 窗口约 `1,048,576`；按 90% 阈值 `1,242,000` 可能永不触发。需人类后续在设置页把 context 改为实测值（本组不得改 `provider_contract.json`）。

### A2. 触发条件与时机

- 新增会话级最近用量记录：`last_prompt_tokens`（最后一次 provider 上报的 `usage.prompt_tokens`，合法正整数）。每次 assistant 响应（`_append_assistant` 或流式等价路径）用 `response.usage.prompt_tokens` 更新（缺省/非法不覆盖旧值，不伪造）；`adopt_session` 从 durable 最新 `message.assistant.data.usage.prompt_tokens` 重建（可得时）。
- 触发不等式（整数运算）：`limit_context > 0 && last_prompt_tokens != null && last_prompt_tokens * 10 >= limit_context * 9`（即 ≥90%）。
- 检查点：`_run_turn_model_inner` 的 `while True:` 中，**每次 `_model_chat(...)` 调用前**（`_merge_pending_attachments` 之后）执行自动压缩检查；覆盖 tool result 之后的下一轮模型调用。最近一次 usage 是上一次请求的大小，作为触发下界（不估算、不伪造 token 数）。

### A3. 自动压缩执行语义

- 复用既有 compaction 协议与语义：
  - 同一摘要提示词 `_COMPACTION_SUMMARY_PROMPT` / 同一 `_resolve_runner(sess)` + options/session_id 传递 / 同一 `_compaction_deadline_s()` deadline（Timer + cancel_event，超时有界）；
  - 同一事件类型 `session.compaction.started` / `session.compaction.prepared` / `session.compaction` / `session.compaction.failed`；同一 `sess.compaction = {summary, upto_seq, provider, model_id}` 应用；同一 `_model_messages(sess)` 按 `upto_seq` 截断 + 摘要前置；同一 `_has_new_content_since_compaction(sess)`；
  - 不新增压缩事件类型/字段/第二套摘要模型调用；手动 HTTP `start_compaction` 路径保持原样（carrier run、`auto:false`）。
- **活动 turn 内的载体适配（必须按此实现并写入 K 变更档）**：现有 `start_compaction` 在 busy 时 409；carrier run 的隐藏 opener + `_terminate_locked("completed")` 收尾会结束当前活动 turn，**不能**在活动 turn 内直接复用 carrier run。自动压缩由当前 turn worker 同步驱动，在当前 run 内通过 `_durable_append_locked` 写 `session.compaction.started/prepared/committed`（失败时 `session.compaction.failed`），不打开/不关闭 carrier run、不调用 `_terminate_locked`。这是既有压缩协议的执行载体变体（同一事件/应用/截断语义），不是第二条压缩写路。
- `auto` 标记：自动路径的 `session.compaction.prepared` 与 `session.compaction`（committed）事件必须带 `"auto": true`（`started` 可一并带 `auto:true` 便于观测）；手动文径 `prepared`/`committed` 维持 `"auto": false`（既有测试断言不变）。`initiator` 自动路径可用 `"agent"`。
- `upto_seq` 边界：自动压缩不得吞掉当前回合的用户指令——取当前回合 user 消息 seq - 1（若无法定位则退让为不触发/不吞当前 turn 的安全边界），保证提交后 `_model_messages(sess)` 仍保留当前回合 user 消息及其后的 tool 交互；提交后重建本轮 `messages = _model_messages(sess)`，若有 system_text 则重新前置 system 消息，`tools` 保持不变，再进入 `_model_chat`。
- 单飞与状态：自动压缩期间设置 `sess.compaction_state="compacting"`、operation_id、phase、started/updated_at_ms、compaction_initiator；成功写 committed 后设置 `sess.compaction`、`compaction_state="succeeded"`、`compaction_phase=None`、summary 等并清 inflight；失败/超时/空摘要写 failed（若可写）、设置 `compaction_state="failed"`、记录 `compaction_error`，**不得调用会结束 turn 的 helper**。若已有 `compaction_state=="compacting"`（他路在压缩）→ 本轮跳过自动压缩、不并发写。
- 陈旧 usage 失效（2026-12-18 独立复核补）：自动压缩**成功提交后必须清零/失效 `sess.last_prompt_tokens`（置 `None`）**；**手动 compaction 成功提交（`_run_compaction_worker` committed 成功分支）也必须同样清零 `sess.last_prompt_tokens = None`**（手动压缩已应用后，下一回合不得基于压缩前旧 usage 触发自动压缩）。在 provider 再次上报合法 `usage.prompt_tokens` 之前，任何后续调用/下一回合都不得基于压缩前旧值重复触发自动压缩（防止 provider 后续未上报 usage 时，旧值 950 使每回合反复压缩）。新上报的合法 usage 正常写回后可再次触发。
- durable 重建口径（2026-12-18 第二轮独立复核补）：`_latest_prompt_tokens_from_events`（adopt / rewind / 只读重建共用）**只采信最新已提交 `session.compaction` 边界（其 `upto_seq` 之后）的 assistant `message.assistant.data.usage.prompt_tokens`**；`seq <= upto_seq` 的压缩前旧 usage 必须忽略（或反向扫描遇到最新 committed compaction 即停）；不得让压缩前旧 usage 在 adopt/重载/rewind 后复活并再次触发自动压缩。
- 防死循环（有界）：
  - 同一 turn 自动压缩尝试上限 `MAX_AUTO_COMPACTION_PER_TURN = 2`（达到上限后不再自动压缩，直接继续模型调用）；
  - 压缩成功后若 `_has_new_content_since_compaction(sess)` 为假 → 不再触发；
  - 压缩失败/超时/空摘要 → 本次计为一次尝试，**不得挂死回合**：吞掉压缩异常（probe/日志留痕），继续后续模型调用（若 provider 因超限失败则按 B 输出上下文溢出错误；若成功则正常完成）；不得无限重试；
  - 失败/超时/空摘要不得写 committed、不得截断上下文。
- 手动 `start_compaction` 的 busy 409 语义不变；自动路径不调用 `start_compaction` HTTP。

## B. 上下文爆信号与正确显示（跨模块组级契约）

### B1. 内核信号字段（K 叶实现；三个消费方共用）

上下文溢出为 `reason="failed"` 终态（不放宽既有「非 failed 不得带 error_code」契约）：

- `error_code = "model_context_overflow"`（命中 `^(TX_[A-Z_]+|model_[a-z0-9_]+)$`，additive；不改 public 契约/schema）。
- `error_details`（object；字段为 additive，消费方按可选读取）：
  - `category`: `"context_overflow"`（上下文超限时**必填**；非超限不带或不为该值）
  - `message`: string，≤1000 字符（上游响应正文摘录或内核生成的可读原因；**不得丢**；绝不回显密钥/请求头）
  - `http_status`: int | 缺省（HTTP 路径带 400/413 等；reasoning-only 路径可带响应 http_status，如 200）
  - `prompt_tokens`: int | 缺省 (触发时可得的上报/响应 `usage.prompt_tokens`；不得伪造)
  - `limit_context`: int | 缺省（触发的合法 `limit.context`；不得伪造）
  - `trigger`: 可选字符串：`"http_error"` | `"reasoning_only_at_context_limit"`
- 非上下文超限的 HTTP 400 仍 `error_code="model_http_400"`，但 `error_details.message` 必须保留上游响应正文（≤1000 字符）；不得再丢弃 `ModelCallError.message`/上游正文。
- 上游正文安全截断：读取上限（如 8KB 字节）后解码，写入 `error_details.message` 上限 1000 字符（超长加省略或直接切片均可，长度必须 ≤1000）。

### B2. 上游 HTTP 400/413 上下文超限识别（K 叶实现）

1. `model_runner.py` 两处 HTTPError（非流式 `_chat_plain` 与流式 `_chat_stream`）：
   - 读取响应正文（安全上限内），生成 `detail_message = body[≤1000]`；
   - 仅当 HTTP 状态为 400 或 413 且正文（大小写不敏感/正则）命中上下文超限特征时：`ModelCallError(code="model_context_overflow", message=..., http_status=..., latency_ms=..., ttft_ms=..., error_details={"category":"context_overflow","message":detail_message,"trigger":"http_error"})`；
   - 否则保持 `code=f"model_http_{status}"`，并带 `error_details={"message": detail_message}`（至少 400 路径；其他 HTTP 错误同样保留 message 更佳）；
   - 特征至少覆盖（实际 provider 文案按需补齐）：`context length`、`context_length_exceeded`、`context window`、`context size`、`maximum context`、`max context`、`too many tokens`、`token limit`、`prompt is too long`、`input is too long`、`reduce the length`、`reduce your prompt`、`exceeds the maximum context`、`超出上下文`、`上下文过长`、`超过.*上下文`、`上下文.*上限` 等；避免仅凭孤立 `token` 误判。
2. `execution.py` 捕获 `ModelCallError` 转 `_fail_model` 时：
   - 若 `code == "model_context_overflow"` 或 `error_details.category == "context_overflow"`：补齐 `limit_context`（当前有效 provider/model 合法 limit）与 `prompt_tokens`（优先响应/已记录的 last_prompt_tokens，可得时），保证 `category`/`message` ≤1000 保留；`_fail_model` 会合并 http_status/latency/ttft 与 error_details；终态 `reason=failed` + `error_code=model_context_overflow`；
   - 非超限错误保留既有行为，仅补充 message 保留。
3. 不需要改 `public/schema`：`terminal_event.schema.json` 1.1.0 的 `error_code.pattern` 已允许 `model_*`；`event/store.py` 的 `TERMINAL_ERROR_CODE_RE` 已允许 `model_[a-z0-9_]+`；`event_envelope` 的 `error_details` 为 object|null；`_fail_model` 路径不经过 interrupt override 的目录校验。K 叶须在变更档明确记录该契约不变量与验证测试。

### B3. reasoning-only 守卫的上下文满判定（K 叶实现）

- 位置：`_run_turn_model_inner` 中 `_is_reasoning_only_response(response)` 分支（~:4720）。
- 判定与上下文相关（满足任一，基于可得真实值，不猜测）：
  - `limit_context` 合法正整数，且 `response.usage.prompt_tokens`（合法正整数；缺失时可用该会话 `last_prompt_tokens`）满足 `prompt_tokens * 10 >= limit_context * 9`；或
  - `limit_context` 合法正整数，且 `response.usage.total_tokens` 合法整数 `>= limit_context`（**无论 prompt_tokens 是否存在/是否低于 90%**，同时成立也命中；独立复核反事实：prompt_tokens=500、total_tokens=1200、limit=1000 → 必须判上下文满）。
- 命中：走 `_fail_model(sess, "model_context_overflow", error_details={category:"context_overflow", message:"模型仅返回推理内容且上下文已达上限，无法产出最终答复", prompt_tokens:<int|omit>, limit_context:<int>, http_status:<response.http_status|omit>, trigger:"reasoning_only_at_context_limit"})`；**不再** `_terminate_locked("interrupted")` / 不 `enqueue_resume`（避免死循环续跑）。
- 不命中：保持既有 `interrupted(resumable=True)` + `enqueue_resume` 语义（既有测试不变）。
- 该路径终态为 failed + model_context_overflow，满足既有 `failed ⇒ error_code 非空/正则` 与 public schema；不得改 public。

### B4. GUI 消费口径（G 叶实现；Cherry 主进程）

- 输入：终态 `error_code` 与 `error_details`（native `session.terminal` 读 `data.error_details` / `data.terminal.error_details` / 帧级 `error_details`；`session.idle` 兼容帧读 terminal payload；`/state` 兜底读 `terminal.error_code`，若未来桥/契约提供 `error_details` 则可选富化）。
- `/state` 真实整形与桥边界（2026-12-18 独立复核裁决）：`public/schema/terminal/terminal_view.schema.json` 与 `session_state_view.schema.json` 均为 `additionalProperties: false`，且**未声明 `error_details`**；不改 `public/**` 的约束下，桥侧 `u0_kernel_adapter._tx_terminal_view_from_event` / `_tx_state_from_compat` **不得**向严格视图塞入 `error_details`（否则违反 public schema / `test_u0_terminal_consumer_contract` 的 schema 一致性断言）。因此 `/state` 兜底路径实际只保证携带 `terminal.error_code`（如 `model_context_overflow`）与 `terminal.reason`（strict schema 无顶层 `terminal_error_code`/`terminal_reason`）；G 的文案必须在**无 `error_details`** 时仍给出含原码的可行动文案（固定语义文案已满足），`error_details.message`/`prompt_tokens`/`limit_context` 仅作为事件路径或未来契约扩展的可选富化。G 测试必须使用与真实桥一致的 `/state` 整形（不得 mock 真实桥不会给的 `terminal.error_details`/顶层 `error_details` 作为主判据），并单独覆盖「仅 error_code（无 details）」路径。
- 映射：
  - `error_code === "model_context_overflow"` 或 `error_details.category === "context_overflow"` → 用户可行动文案（含原码，不得只显示「回合被中断」/泛泛「请重试」）：
    `上下文已超出模型上限：请压缩上下文或新建会话，并检查设置页中的 context 配置是否正确（code=model_context_overflow）`
    若 `http_status`/`message` 可得可追加简短原因；`prompt_tokens`/`limit_context` 可得时可附 `当前约 X / 上限 Y tokens`。文案必须包含原码 `model_context_overflow`。
  - 其它 `failed`：保持既有错误码映射（`describeKernelTerminalFailure` / `mapKernelTerminalFailure`）；不得谎称检查 API Key。
  - `interrupted`：保持既有三态/用户 stop 语义；不得把上下文超限改写成泛泛 interrupted。
- 实现落点（因写面约束）：在 `EurekaAgentService.ts` 终态处置（terminal settle reject 路径、reconcile failed 路径、lookupKernelTerminalFailure 超时兜底）先判上下文超限并构造上述文案；`kernelCredentialErrors.ts` 未列名**不改**（见 §0.5，回报主线程闸门包）。
- 渲染层：先查明 main 抛出的 Error message 是否已由现有渲染链显示；若只是透传则无需改渲染层（写明查明结论）；不得新增 IPC/preload。
- 测试（red-first）：在已列名测试文件中追加：终态帧 `model_context_overflow` + `error_details.category` 被 reject 且 message 含可行动文案与原码；普通 failed 不回归；interrupted 不回归；reconcile/`/state` 兜底路径同样映射；counterfactual（修复前 fallback 泛化文案）证明判据非恒真。

### B5. TUI 消费口径（T 叶实现；模块16 Rust）

- 位置：`src/bridge/event_adapter.rs` 的 `turn_terminal` 分支（当前 `close_turn(view); return;` 静默）。
- 解析（`data` 或 `data.terminal` 兼容）：`reason`（`reason`/`terminal_reason`/`terminal.reason`）、`error_code`（`data.error_code`/`terminal.error_code`）、`error_details`（object，含 `category`/`message`/`prompt_tokens`/`limit_context`）。
- 显示映射（先 `close_turn(view)` 保持 spinner/锁存语义；随后按原因追加清晰信息）：
  - 上下文超限（`error_code == "model_context_overflow"` 或 `error_details.category == "context_overflow"`）：
    至少一行 `view.transcript.push_error(...)`，文案与 GUI 同语义并含原码：
    `上下文已超出模型上限：请压缩上下文或新建会话，并检查设置页 context 配置是否正确（code=model_context_overflow）`
    并设置 `view.error_banner = Some(...)`；单行化（去掉消息内换行）；不得显示泛泛「会话错误」而不含原因。
  - 其它 `reason == "failed"`（或存在 error_code 的 failed）：`push_error` 一行明确原因（含 `error_code`，若有 `error_details.message` 可附截断摘要）；`error_banner` 同步。
  - `reason == "interrupted"`：沿用既有 interrupted 呈现，但**只允许标记当前 turn 的 assistant 消息**（当前 turn = 最后一条用户消息之后的 assistant；不得误标上一回合 assistant）。当前 turn 无 assistant 时不标旧消息，追加 `push_error("回合被中断（interrupted）")` 兜底一行（用户显式 stop 的既有路径不回归）；不得把 interrupted 谎称 completed/failed。
  - `completed` / 无 reason 的普通 idle/terminal：不新增任何噪声行/错误 banner（既有测试 `session_terminal_closes_busy_red_first`、late delta 等不回归）。
- 测试（red-first）：在 `event_adapter.rs` 的 `#[cfg(test)]` 追加：`session.terminal failed model_context_overflow` → transcript 出现中文可行动文案含原码 + error_banner；普通 failed → 有明确行；interrupted → 有 interrupted 标记/行；completed → 零新增错误行；compat `session.idle` + terminal payload 同样覆盖；用 `RED` 环境/反事实断言证明判据非恒真。运行 `cargo test --offline`（在 `modules/模块16_TUI终端面`）。

## C. 叶间接口与写面（不得重叠）

| 叶 | 角色 | 写面（绝对路径前缀/文件） | 交付物 |
|---|---|---|---|
| K（内核） | 叶 | `modules/模块i_EurekaProkaryon/session/execution.py`、`model_runner.py`、`provider_runner_pool.py`、新增/既有 `session/test_*.py`、`.trae/documents/20261218_模块i_自动压缩与上下文溢出信号.md` | A + B1-B3 + red-first pytest；回报改动/测试输出/残差 |
| G（GUI） | 叶 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（仅终态错误/对账/超时兜底区段）、在册测试 `__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts`、`EurekaAgentService.terminalFrame.test.ts`（仅追加）、`.trae/documents/20261218_模块0_上下文溢出GUI提示.md` | B4 + vitest red-first；不得改 kernelCredentialErrors.ts；回报闸门包（如需归并） |
| T（TUI） | 叶 | `modules/模块16_TUI终端面/src/bridge/event_adapter.rs`（必要时 `src/ui/transcript.rs` 仅显示辅助）、`.trae/documents/20261218_模块16_TUI终止原因显示.md` | B5 + cargo test red-first |

- 共享信号字段/取值以 §B1 为准；G/T 不得自造第二套字段；K 不得改变 §B1 字段名/取值。
- 三叶写面互不重叠，契约冻结后可并行。
- 证据补录（2026-12-18 复核批）：K 叶补写 `test_reports/context_overflow_fix_20261218/k_red_run.txt`（先红原始输出及新增反事实 RED/GREEN）；T 叶补写 `test_reports/context_overflow_fix_20261218/t_red_run.txt`（先红原始输出及当前 turn interrupted RED/GREEN）；三份 `.trae/documents/` 变更档结果段同步更新最终文件清单/测试结果/被修项。
- 审计口径（2026-12-18 复核批）：`EurekaAgentService.canonicalAxes.test.ts` mtime 晚于 group 失败日志一事，经核实系 group lead 调试临时插桩后还原所致（G 未改；还原前 Compare-Object 无内容差异）；写入 GROUP_REPORT 留痕，不计入 G 改动。
- 整合验收（group lead）：核对三侧口径一致、跑三侧相关测试、检查无越界写（public/.eureka rules/AGENTS/current-note/provider_contract 未动）、登记残差与闸门包；独立复核由主线程另行外置。
