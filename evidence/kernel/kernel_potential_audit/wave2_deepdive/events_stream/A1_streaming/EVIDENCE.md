# A1 流式语义定位 · 证据卷（EVIDENCE）

> 叶 A1（流式语义定位）/ 属「深度定位中层 A（事件与流式面）」
> 日期：2026-11-18 ｜ 只读产品代码，未修改 `modules/**` / `public/**` / `cherry-studio-v1.9/**`
> 零真实 provider（probe1 只连本机 127.0.0.1 假 SSE server；probe4 只读 wave1 证据）

---

## 一、过程（做了什么、按什么顺序）

| # | 动作 | 产出 |
|---|---|---|
| 1 | 召回 lelouch（G0 元纪律）+ `popper-sword-coding`；按叶角色读 `references/leaf.md` | 观测层先于判定层 |
| 2 | 读产品代码定位：`session/model_runner.py`、`session/execution.py`、`readmodel/projector.py`、`session/router.py`、`aep/shard_worker.py`、旧核 `packages/opencode/src/session/{processor,session}.ts` + `packages/schema/src/v1/session.ts` | file:line 清单（见 §四） |
| 3 | 读契约：`contracts/architecture_contract@1.json`、`contracts/truth_hot_contract@0.json`、`compat/proposed_schemas/prokaryon/event_envelope.schema.json`、`compat/schemas/prokaryon_event_envelope.schema.json`、`public/schema/terminal/terminal_event.schema.json` | 契约判定（见 §五） |
| 4 | 写并跑 **probe1**（本机假 SSE server，实测 `ModelRunner(stream=True)` 的 chunks/ttft/latency + 构造链） | `logs/probe1.json` / `probe1.stdout.log` |
| 5 | 写并跑 **probe2**（真 `ExecutionService` + `FakeEventPort` + 阻塞 300ms runner，实测生产 turn 的 append 事件序列与时刻） | `logs/probe2.json` |
| 6 | 写并跑 **probe3**（真 `ReadModelProjector` + 临时 sqlite，实测 `part.text.delta` 累积/覆盖语义） | `logs/probe3.json` |
| 7 | 写并跑 **probe4**（只读 truth.db 169 条 assistant 分位表 + wave1 B3 两核 raw + 旧核持久事件面） | `logs/probe4.json` |
| 8 | 全部判据先红后绿 + 器械自检（见 §二、§三） | 两次跑日志 + self-check 字段 |

**时间墙（代码级，全部在脚本内）**：`a1_common.Wall` = 整轮 deadline + stall window + `finally` 清理；实测 4 个 probe 每个 < 15s，`*_wall.json` 全部 `{"status":"OK"}`。**未 spawn 任何子进程**（`cleanup.json` = `{"spawned":false}`）；按要求直接用普通 python 跑本地假 server，未走 F40。

---

## 二、器械自检（观测动作确实发生）

| probe | 自检项 | 证据 |
|---|---|---|
| probe1 | 假 server **确实收到 2 个请求**（1 stream + 1 plain）、**确实吐出 5 个 SSE chunk** | `probe1.json.server_state = {"requests":2,"stream_requests":1,"plain_requests":1,"sse_chunks_written":5,"error":null}` |
| probe1 | 请求体确实 `stream=true` 且带 `stream_options.include_usage` | `probe1.json.server_state.last_payload` |
| probe2 | 真 append 账本确实落了 6 条事件、runner 确实被调用 1 次 | `probe2.json.counts` + `checks.runner_was_called_once=true` |
| probe3 | `rm_part` 确实只有 1 行、3 条 delta 全部 `applied` | `probe3.json.self_check = {"rm_part_rows":1,"apply_statuses":["applied","applied","applied","applied","applied"]}` |
| probe4 | 确实读到 169 条 `message.assistant` / 160 条 `part.text` / 旧核 1662 条 `message.part.updated.1` | `probe4.json` 三块 n |

> 未出现「锚点命中 0 却报结论」：probe1 的 server_state 与 probe3 的 rm_part_rows 都是直接计数。

---

## 三、观测证据（关键 stdout 摘要 + 红先证两跑）

### probe1 —— 新核确实消费了 provider 增量流（本机假 SSE）

```
[RED] counterfactual_chunks_eq_1: expected=AssertionError observed=AssertionError red_ok=True
      :: counterfactual: chunks==1, actual=5
[RED] counterfactual_ttft_eq_latency: expected=AssertionError observed=AssertionError red_ok=True
      :: counterfactual ttft==latency, actual ttft=101 latency=404
SUMMARY probe1: stream chunks=5 ttft=101ms latency=404ms text='Hello world!'
      | plain chunks=0 ttft=0ms latency=253ms
      | ctor_default=False from_env=True contract=True
        shard_worker={'from_env_stream': True, 'from_contract_stream': True,
                      'from_contract_provider': 'Cherry-deepseek',
                      'from_contract_model': 'deepseek-flash'}
```

- 红跑：反事实 `chunks==1` **确实 AssertionError**；绿跑：正向 `chunks==5 / ttft<latency / text 拼接正确` 全过。
- 消融对照（手法 7）：同一个 server、`stream=False` → `chunks=0, ttft=0, latency≈253ms`（整包读完才有结果）。
- 器械真实：server 侧 `sse_chunks_written=5` 与客户端 `chunks=5` 一致（不是客户端自说自话）。

### probe2 —— 生产 turn 的事件序列（真 ExecutionService + 阻塞 300ms runner）

```
[RED] counterfactual_delta_present: expected=AssertionError observed=AssertionError red_ok=True
      :: counterfactual: part.text.delta>=1, actual=0
[RED] counterfactual_text_within_50ms: expected=AssertionError observed=AssertionError red_ok=True
      :: counterfactual: part.text within 50ms of prompt, actual=303ms
[RED] counterfactual_many_part_text: expected=AssertionError observed=AssertionError red_ok=True
      :: counterfactual: >1 part.text, actual=1
SUMMARY probe2: types=['session.created','message.user','session.status',
                       'message.assistant','part.text','session.terminal']
      part.text=1 delta=0 part_at-user_at=303ms asst_at-user_at=302ms chunks=9
```

- 模型侧元数据 `chunks=9 / ttft_ms=111 / stream=true` **被原样写进 `message.assistant`**（`probe2.json.message_assistant_data`），但账本里 `part.text` 只有 1 条、时刻 = 模型**完全返回之后**（303ms ≈ 阻塞 300ms）。
- 红跑证明三条判据都有区分力（不是恒真）。

### probe3 —— 读模型投影**已支持**增量累积

```
[RED] counterfactual_accumulated_hello: red_ok=True :: actual='Hello world'
[RED] counterfactual_deltas_eq_1:     red_ok=True :: actual=3
SUMMARY probe3: part_id=msg_...:text accumulated=Hello world deltas=3 streaming=True
      after_full={'text': 'Hello world'}
```

- 3 条 `part.text.delta` → 同一 `rm_part`（part_id = `<message_id>:text`）累积为 `Hello world`、`deltas=3`、`streaming=true`；随后一条同 part_id 的全量 `part.text` **覆盖**为非流式终值。
- ⇒ 投影侧不是瓶颈；缺的是执行面**没发** delta。

### probe4 —— 定量（只读 wave1）

```
[RED] counterfactual_all_assistants_have_part_text: red_ok=True :: actual=9 条无 part.text
[RED] counterfactual_all_assistant_multi_part_text: red_ok=True :: actual share_exactly_one=1.0
[RED] counterfactual_old_first_token_eq_terminal:   red_ok=True :: actual old gap p50=927.4ms

SUMMARY probe4-new: n=169
  intent=False n=75 chunks_p50=1 chunks_gt_1=0 advance p50=0ms
  intent=True  n=94 chunks p50/p95/max=76/335.8/395
               ttft p50/p95/max=1873.5/3353.4/4498
               latency p50/p95/max=2657/4494.5/5469
               advance p50/p95/max=424.5/1906.6/2248
SUMMARY probe4-parts: assistants=169 with_text=160 without=9
  distribution={1:160} chunks>1=94 multi_part=0
SUMMARY probe4-B3-old: valid=21/21 frames p50=25 first_token p50=1362.4
  terminal p50=2239.7 gap p50/p95/max=927.4/1271.3/1410 gap_zero=0
SUMMARY probe4-B3-new: valid=21/53 frames p50=6 first_token p50=767.2
  terminal p50=767.3 gap p50/p95/max=0/0.5/12 gap_zero=20/21
SUMMARY probe4-old-persisted: part_updated_frames=1662 by_type={'text':301,...}
  delta_rows=0 frames_per_part={1:632,2:115,5:160}
  text_part_span p50/p95/max=13/89.8/146
```

---

## 四、逐条回答（带 file:line）

### Q1 新核到底有没有消费 provider 的增量流？——**有，且在 runner 内完成累积**

- `_chat_stream` 真读 SSE：`session/model_runner.py:592-791`；逐行解析 `data:`、取 `delta.content`。
- 三量关系（probe1 实测）：`chunks=5`、`ttft_ms=101`（首 chunk）、`latency_ms=404`（`[DONE]`）；`text=content_parts 的 join`。
- `stream_options={"include_usage": True}` 在 `model_runner.py:416-417` 发出（probe1 server 收到）。
- 生产构造链**确实被执行**（probe1 实跑）：
  - 直接构造默认非流式：`model_runner.py:278`（`stream: bool = False`）；
  - `from_env` → `DEFAULT_STREAM=True`：`model_runner.py:49` / `:291-301`；
  - `from_provider_contract` 同一默认：`model_runner.py:303-365`（:363）；
  - 生产入口 `aep/shard_worker.py:61-82` → 契约分支 `:75-79`、env 分支 `:80`。
  - probe1 实跑 `build_runner({})` 与 `build_runner({EUREKA_PROVIDER_CONTRACT:...})` 均得 `stream=True`。
- 红先证：`chunks==1` 必 AssertionError（实际 5）。

### Q2 累积在哪一行？

`session/model_runner.py` `_chat_stream`：

| 行 | 代码 | 作用 |
|---|---|---|
| `:609` | `content_parts: list[str] = []` | 累积容器 |
| `:718-721` | `piece = delta.get("content")` / `if isinstance(piece, str) and piece: content_parts.append(piece)` | 逐块 append |
| `:725-728` | `chunks += 1` / `first_chunk_ms = _elapsed_ms()` | 计数与首块时刻 |
| `:782` | `text="".join(content_parts)` | 合并为整串（`ModelResponse` 只带终值） |

无任何对外 delta 回调/生成器——`ModelResponse`（`:110-133`）是 frozen dataclass，字段只有 `text/tool_calls/usage/latency_ms/http_status/model/ttft_ms/stream/chunks`。

### Q3 事件投影时机：**整轮模型调用完全返回后才 append，生产路径零 delta**

- `_run_turn` 分派：`session/execution.py:672-675` —— `runner is None` 才走 `_run_turn_legacy`。
- `_run_turn_model`：`:735-809`；`response = self.runner.chat(...)`（`:763`）是**阻塞到整包返回**；返回后才 `_append_assistant`（`:775-776`）。
- `_append_assistant`（`:855-916`）：先 append `message.assistant`（`:862-884`），再**一次** append `part.text`（`:895-915`，`:897-901` 全量 `text=response.text`）。
- `_run_turn_legacy`（`:704-732`）在 `:718-731` 发 `part.text.delta`（`data={"message_id","step","text"}`）。
- 全模块 grep：`part.text.delta` 的生产写入点**只有** `execution.py:720`（在 legacy 内）；其余命中全是测试 / 投影 / 路由重放（见 §五）。
- probe2 实测：`types == [session.created, message.user, session.status, message.assistant, part.text, session.terminal]`、`delta=0`、`part.text` 时刻 = 模型返回后 303ms。
- ⇒ 生产路径**不可达**；只有 runner=None（生命周期/AEP 回归测试）才发 delta，且该开关是 `EUREKA_MODEL_RUNNER in ("legacy","off","0","none","disabled")`（`aep/shard_worker.py:37,71-73`），默认 `active`。

### Q4 契约依据：这是**契约/设计选择**，不是「契约允许但代码忘了发」

| 契约/文件 | 对 `part.text.delta` 的口径 | 位置 |
|---|---|---|
| `contracts/architecture_contract@1.json` | `event_types_final.durable_min_set` = 7 类（`session.created/message.user/message.assistant/part.text/tool.call/tool.result/session.terminal`）**不含** delta；`forbidden_in_ledger` 明写「逐 token 流式片段（part.text.delta 仅保留给 runner=None 的生命周期测试合成路径，不属生产事件集）」；`turn_flow` 写「追加 message.assistant（最终态一条+ part.text（最终态一条；不逐 token churn」 | `:43-57`、`:77-83` |
| `compat/proposed_schemas/prokaryon/event_envelope.schema.json`（**PROPOSAL ONLY**，未获 V2 批准） | `type.enum` 含 `part.text.delta`，但 description 标注「仅 runner=None 的合成生命周期路径（非生产事件集）」；`part_text_data` 描述「非流式文本片段（不逐 token churn）」；`part_text_delta_data` 标题「(legacy / synthetic)」 | `:41-51`、`:409-430`、`:431-449` |
| `compat/schemas/prokaryon_event_envelope.schema.json`（**PROPOSAL ONLY**） | `type` 只做正则 `^[a-z0-9]+(\.[a-z0-9_]+)+(\.v[0-9]+)?$`，**不枚举**；仅约束 `session.terminal.reason`。既不禁止也不承认 delta | `:33-36`、`:78-103` |
| `public/schema/**`（权威契约区） | **没有 prokaryon / event envelope 契约**；`public/schema/terminal/terminal_event.schema.json` 只定义 `session.terminal`（`type.const="session.terminal"`） | 全目录 glob；`terminal_event.schema.json:59-61` |
| `event/store.py` | 只做语法校验 `TYPE_RE`（`:78`），不枚举类型 | `:78`、`:198` |

**结论（明确）**：
1. 在**公共契约层**（`public/schema/`）没有 `part.text.delta`——谈不上「契约允许」。
2. 在**模块架构契约层**（`architecture_contract@1.json`）它是**被显式排除于生产事件集**的——所以现状是**契约/设计选择**（「事件粒度不变」是有意约束，且被 `session/test_a1_model.py:262` / `:629-633` 用等号断言钉死）。
3. 但**runner 层把 provider 的逐块流吞进内部再吐终值**（`_chat_stream`）——这一层是**实现简化**，与契约无关。
4. 因此要对齐必须**两层同时动**：runner 要暴露增量（纯代码）+ 事件层要允许发 delta（**契约变更**，见 Q6）。

### Q5 旧核增量来自哪一层（只读）

旧核是「LLM SDK 流事件 → session 层逐 delta 广播」：

| file:line | 事件类型 | 作用 |
|---|---|---|
| `opencode/packages/opencode/src/session/processor.ts:495-506` | `message.part.updated`（经 `session.updatePart`） | `text-start`：建空 text part 并广播 |
| `opencode/packages/opencode/src/session/processor.ts:508-518` | `message.part.delta`（经 `session.updatePartDelta`，`field:"text"`, `delta:value.text`） | **逐 token 文本增量来源** |
| `opencode/packages/opencode/src/session/processor.ts:521-534` | `message.part.updated` | `text-end`：收口（可能带 plugin 改写） |
| `opencode/packages/opencode/src/session/session.ts:884-891` | `MessageV2.Event.PartDelta` → `events.publish` | 总线发布 delta |
| `opencode/packages/opencode/src/session/session.ts:644` | `SessionV1.Event.PartUpdated` → `events.publish` | 总线发布 part 更新 |
| `opencode/packages/schema/src/v1/session.ts:612-620` | `message.part.updated`（schema：sessionID/part/time） | 契约定义 |
| `opencode/packages/schema/src/v1/session.ts:632-641` | `message.part.delta`（schema：sessionID/messageID/partID/field/delta） | 契约定义 |
| `opencode/packages/opencode/src/cli/cmd/run/stream.transport.ts:218` | 消费 `message.part.delta` / `message.part.updated` | 下游消费示例 |

旧核的 text-start / text-delta*N / text-end 全部**同一 part**（`structuredClone` 式增量更新），因此前端拿到的是逐字流。

### Q6 要对齐需改哪几个点

**A. 最小改动（不改契约的「事件量」？——不行，见下）**

| # | 文件 + 函数 | 改什么 | 契约影响 |
|---|---|---|---|
| 1 | `session/model_runner.py` `ModelRunner._chat_stream`（`:592-791`） | 增加 `on_delta: Callable[[str],None] \| None` 参数（或让 `chat()` 接受 `delta_sink`），在 `:718-721` append 的同时回调 `piece`；`ModelResponse` 可保持终值字段不变（additive，不改 frozen 语义） | 无（纯代码） |
| 2 | `session/execution.py` `_run_turn_model`（`:735-809`） | 把 delta 回调接到 `port.append(Envelope(type="part.text.delta", ...))`；需先 `message.assistant` 落账（或先建 part 归属）、并按 `message_id` 关联；受 `sess.lock` 与 `expected_seq` 约束（每块一次 append = 每块一次事务/一次 DB 写） | **需要事件层允许**（见 3/4） |
| 3 | `contracts/architecture_contract@1.json` `event_types_final`（`:43-57`） | 把 `part.text.delta` 从 `forbidden_in_ledger` 移入（或新增）生产集；改写 `turn_flow`（`:77-83`）的「不逐 token churn」 | **契约变更**：非 `public/`，故不走 s0601；但属模块架构契约，需变更档 + 人类确认 |
| 4 | `compat/proposed_schemas/prokaryon/event_envelope.schema.json`（`:41-51`、`:431-449`） | 去掉「legacy/synthetic」限定；若 delta 载荷要带 `part_id` 需扩展 `part_text_delta_data`（现状只 required `message_id/step/text`，与投影侧 `part_id` 约定 `<mid>:text` 兜底兼容） | **schema 变更**：当前 PROPOSAL ONLY；要成为权威须落 `public/schema/` → **走 s0601（MINOR：新增生产事件类型 / 可选字段）** |
| 5 | 投影/回放（已支持，无需改，只需回归） | `readmodel/projector.py:545-546/774-823`、`session/router.py:1003-1011` | 无 |
| 6 | 桥（需决策） | `模块0_核适配层/u0_http_bridge.py:2007-2017` 的 `DELTA_EVENT_TYPES` 只认 `session.next.text.delta` / `session.next.reasoning.delta`；新核若发 `part.text.delta` 不会被归类为「可丢弃 delta」→ 走 terminal/control 直通旁路（`:_is_delta_event`）。要么把 `part.text.delta` 映射成 v1 delta 名（`u0_kernel_adapter.py:2476-2499` 已有 v1→v1 的 `_map_part_delta`，可加新核 durable→v1 分支），要么显式加入 DELTA_EVENT_TYPES | 桥侧语义变更（模块0，另一个叶/支线） |
| 7 | 被钉死的测试（必须连带改，按 popper 护栏 ⑥ 论证为「必然连带」而非放宽） | `session/test_a1_model.py:242-244/262`、`:629-633`（等号断言「一条 part.text、无 delta」）；`session/test_execution.py:187-193`（legacy delta 仍须保留） | 无契约，属测试连带 |

**B. 契约变更（若坚持「公共真相源」口径）**
- `public/schema/` 目前没有 prokaryon event envelope。若要把 `part.text.delta` 升为**公共契约**（供桥/前端按契约消费），须走 **s0601**：新增 `public/schema/events/*`（或 terminal 同级目录）的 envelope + delta data schema，标注 **MINOR**（新增事件类型 + 可选字段，向后兼容），并补 `CHANGELOG`。若只作模块内部事件（不经公共契约），则只需模块契约变更档，**不必 s0601**。

> 里程碑建议：先做最小闭包（runner 回调 + execution 发 delta + 模块契约变更档 + 投影/回放回归 + 测试连带），把桥/前端消费作为独立闭包后接（它有自己的契约/写面）。

### Q7 定量

**(a) 现网首 token 与终态差（两核，wave1 raw B3，21/21 valid）**

| 核 | 首个文本增量 p50/p95/max | terminal p50/p95/max | **gap = terminal − first-token p50/p95/max** | gap≈0 条数 | SSE frames p50 |
|---|---|---|---|---|---|
| 旧核 opencode | 1362.4 / 1863.6 / 1902.8 ms | 2239.7 / 2939.9 / 3037.2 ms | **927.4 / 1271.3 / 1410.0 ms** | 0/21 | 25 |
| 新核 prokaryon | 767.2 / 1175.4 / 1312.4 ms | 767.3 / 1187.4 / 1312.5 ms | **0.0 / 0.5 / 12.0 ms** | **20/21** | 6 |

> 口径提醒：wave1 probe 的 `first_token_ms` 对旧核取 `message.part.delta`（真首增量），对新核取 `part.text`（整轮终值）——**两者语义不同**，不能直接当 TTFT 横向比。

**(b) 若改增量，理论首 token 提前量（truth.db，`latency_ms − ttft_ms`）**

| 分组 | n | chunks p50/p95/max | ttft p50/p95/max (ms) | latency p50/p95/max (ms) | **可提前量 p50/p95/max (ms)** |
|---|---|---|---|---|---|
| 全部 | 169 | 11 / 296.4 / 395 | 899 / 3146 / 4498 | 946 / 4279.8 / 5469 | 68 / 1538.8 / 2248 |
| `tool_intent=False`（短回复） | 75 | **1 / 1 / 1** | 778 / 1053.5 / 1206 | 778 / 1053.5 / 1207 | **0 / 12.3 / 28** |
| `tool_intent=True`（工具轮） | 94 | 76 / 335.8 / 395 | 1873.5 / 3353.4 / 4498 | 2657 / 4494.5 / 5469 | **424.5 / 1906.6 / 2248** |

**反直觉事实（必须写进结论）**：`tool_intent=False` 的 75 条**全部 `chunks=1`**（provider 对该 prompt 只回一个内容块），因此 **B3 短回复即便上了增量投影，首 token 提前量 ≈ 0（p50=0ms / p95=12.3ms / max=28ms）**——"改流式"对短回复几乎无收益；真正的收益面在长回复/工具轮的**中间文本**（p50 ≈ 424.5ms、p95 ≈ 1.9s、max 2.25s）。

**(c) 缺失字段**：truth.db 的 169 条 `message.assistant` 中 `ttft_ms/latency_ms/chunks/tool_intent/stream` **无缺失**（`undecidable_fields` 全 0，`stream_false=0`）；9 条无 `part.text` 的是空文本/纯 tool 调用回合（`assistants_without_part_text=9`），其"首 token"概念本身不适用 → **记 UNDECIDABLE（无文本可投影），不编造数值**。

### Q8 器械假象评估：wave1「B3 首 token 与终态同刻」是**投影缺失为主因、单 chunk 为次因**，且指标口径本身有「假象风险」

必须用数据判定，不能含糊：

| 候选解释 | 判定 | 数据依据 |
|---|---|---|
| (i) 单 chunk 响应（provider 只给一块） | **只解释「短回复」** | `tool_intent=False` 75 条 `chunks=1（p50=p95=max=1）` → 即使有 delta 投影也只有一块，首 token 必然贴近终态。**B3 正是短回复**（`"Reply with the single word: OK"`）。 |
| (ii) delta 投影缺失（有增量但只发一条 part.text） | **是主因（覆盖面更大）** | `chunks>1` 的 94 条 assistant（p50=76 块、max 395 块）在 truth.db 里**每条只有 1 条 `part.text`**（`multi_part=0`、`share_exactly_one=1.0`）。若投影存在，这些回合应有 76~395 条中间帧。 |
| (iii) 两者叠加 | **对 B3 短回复成立**：B3 是 (i)+(ii) 同时作用（chunks=1 且投影缺失） | B3 新核 frames p50=6（非文本状态帧为主），first_token==terminal（20/21 gap=0）。 |

**"器械假象"层面的真正风险（必须标红）**：wave1 B3 把新核的 `part.text`（整轮终值）当作 `first_token_ms`，与旧核真 `message.part.delta` 首块并列比较——**这是口径混同**。指标本身没有算错（它测的是"可观测到的首条文本帧"），但**把新核 B3 的 767ms 解读为"TTFT 更快"是错的**：那是"整轮完成时间"，其真实 TTFT（provider 首块）在 truth.db 里是 **ttft_ms p50=778ms（短回复）/ 1873.5ms（工具轮）**，与 767ms 同量级纯属巧合（短回复 latency≈ttft）。结论必须写明：**新核 B3 的"首 token"不是 I/O 首字节，而是 E2E 首可见文本；旧核的"首 token"是真增量首块——两者不可横向当同一指标。**

---

## 五、结论（三值状态）

| 问题 | 结论 | 状态 |
|---|---|---|
| Q1 消费增量流 | **是**（`_chat_stream` 真读 SSE；chunks/ttft/latency 三者关系实测成立） | **已闭合** |
| Q2 累积位置 | `content_parts` `:609` / `append(piece)` `:720` / `"".join` `:782` | **已闭合** |
| Q3 投影时机 | 整轮返回后一次 `part.text`；生产零 delta；legacy 路径才发 delta | **已闭合** |
| Q4 契约性质 | **契约/设计选择**（模块架构契约显式排除；公共契约未定义）+ runner 层实现简化 | **已闭合** |
| Q5 旧核增量层 | LLM 流事件 → `processor.ts:508-518` `updatePartDelta` → `message.part.delta` | **已闭合** |
| Q6 修复面 | 7 个改动点（runner / execution / 模块契约 / proposed schema / 投影回归 / 桥 / 测试连带）；公共契约化需 s0601 MINOR | **已闭合（方案级）** |
| Q7 定量 | 见 §四 Q7 表；短回复提前量≈0 | **已闭合** |
| Q8 器械假象 | 投影缺失为主因 + 短回复单 chunk 叠加；wave1 指标口径有「混同风险」需标注 | **已闭合** |

---

## 六、未判定项（UNDECIDABLE，不编造）

1. **前端消费面**（Cherry renderer / `模块8_IDE协同面`）是否已能渲染增量文本：本次只在 `cherry-studio-v1.9/src/main/services/agents/services/*` 看到 `part.text` 与 `text-delta` 相关累积代码（`SessionMessageService.ts:80-97`、`sessionStreamDelivery.ts:41-57`），但**未做端到端注入取证**，且属桥/前端叶的闭合面。→ `UNDECIDABLE`（A1 范围外，建议由桥/渲染叶判定）。
2. **改增量投影后的真实收益**（首 token 提前量能否全额兑现）：`ttft_ms` 是 provider 首块时刻，但要变成"前端可见"还取决于投影→SSE→前端链路的每帧延迟（未实测）。→ 只给「理论上界」，不给实测值。
3. **桥对 `part.text.delta` 的落点决策**（映射成 v1 delta 名 vs 加入 DELTA_EVENT_TYPES vs 直通）：三种方案对背压/丢帧语义影响不同，需桥侧 owner 裁决。→ `UNDECIDABLE`（需跨支线/契约决策）。

---

## 七、产物清单

- `probe1_fake_sse.py` / `probe2_turn_events.py` / `probe3_projector_delta.py` / `probe4_truthdb_quant.py` / `a1_common.py`
- `logs/probe{1..4}.json`（结构化证据）、`logs/probe{1..4}.stdout.log`（第 1 跑原始输出）、`logs/rerun_probe{1..4}.stdout.log`（第 2 跑复现输出，四跑 exit=0，数值与首跑一致，仅真实计时抖动 101→112ms / 404→417ms）、`logs/probe{1..4}_wall.json`（时间墙 OK）、`logs/probe{1..4}.progress`
- `findings_A1.json`（finding 卡数组）
- `cleanup.json`（`{"spawned": false, "reason": "unit-level only"}`）
