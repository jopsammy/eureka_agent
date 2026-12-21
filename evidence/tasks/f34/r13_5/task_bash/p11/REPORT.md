# R13.5 叶 P11 · REPORT：把 prokaryon task child 暴露给 bridge/cherry

> 任务：使 F34 single-tier 从 `UNDECIDABLE` 转为可测（P10 三条根因：child 不在 cherry
> `agents.db` / 不在 bridge `/session/status` / 不在 router `_meta`）。
> 边界：只写 `modules/模块i_EurekaProkaryon/session/**`（execution/router/http_api/builtin_tools
> + 测试）+ `.trae/documents/` + `test_reports/f34/r13_5/task_bash/p11/**`；未碰 `public/**`、
> cherry 源、U0 其他文件、`.eureka/**`、`.opencode/**`、根 `AGENTS.md`；未重启 4096/8770/23333。
> 变更档：`.trae/documents/20261113_模块i_P11child暴露.md`

## 1. 根因 file:line

| # | 根因 | 精确位置 | 为什么 child 缺失 |
|---|---|---|---|
| R1 | 出生事实无 title/parentID、无 opencode `info` | `session/execution.py:236-247`（`session.created` data）+ `:188-206`（`create_session` 只读 agent/model/metadata） | 桥 `u0_task_subagent_synthesizer._consume_birth`（`:222-234`）要求 `data.info.{id,parentID,title}` 且 title 带 `\(@\S+ subagent\)` 签名；三者皆无 ⇒ 合成 0 帧 ⇒ cherry 无 start 帧 ⇒ `agents.db` 无行 |
| R2 | router 元表只登记"经 router 创建"的会话 | `session/router.py:101`（`self._meta`）+ `:204-232`（唯一写入点）；`list_sessions` `:358-359`；`/session/status` `session/http_api.py:127-151` | `task` 工具在 **shard 进程内**调 `ExecutionService.create_session`（`builtin_tools.py:329-337`），router 不知情 ⇒ `/session/status` 只有父会话（P10 观测 n=1） |
| R3 | 跨聚合事件流用单一 seq 游标 | `session/http_api.py:580-616`（一个 `cursor` 跨会话）+ `session/router.py:384-401`（按 per-session `after_seq` 取） | child 自身 seq 从 0 起；父游标一旦 ≥0，child 事件永远取不到 ⇒ 即使登记修好，桥仍看不到出生帧（**静默丢帧**）；桥 idle 侧亦有 `session.terminal→session.idle` 既有映射（`http_api.py:45-55`） |

## 2. 改动

| 文件 | 关键 diff 摘要 |
|---|---|
| `session/execution.py` | `SessionState` +`title`/`parent_id`（`frame`/`creation_frame`/`list_row` 纯新增字段）；`create_session` 接受并持久化 `title`/`parentID`（`metadata.parent_session_id` 回退 + `SESSION_RE` 校验）；`session.created.data` +`title`/`parentID`/`info{id,agent,title,parentID,model}`；新增 `_append_status_locked()`，`_admit_locked` 在 **真实 idle→busy 跃迁**（先落账再改态，写失败不改态）追加 `session.status(busy)`；`adopt_session` 从账本还原 `title`/`parentID` |
| `session/router.py` | `SessionMeta` +`title`/`parent_id`（三帧 + `_sync` 吸收）；新增 `discover_shard_sessions()`（拉存活 shard `GET /session` 有界 200 行、0.5s 节流、异常不反噬、按"报告该会话的 shard"绑定槽位）；`exists`/`_meta_of`/`list_sessions`/`fetch_events(None)` 接入；新增 `fetch_events_multi(cursors, limit)`（**每会话独立游标**、只推进确实投递的行） |
| `session/http_api.py` | `/api/event`·`/event` 跨聚合改用 `fetch_events_multi`；单会话路径 / `server.connected` / 心跳原样 |
| `session/builtin_tools.py` | child title = `<description> (@general subagent)`；`create_session` 传 `title` + `parentID` |
| `session/test_task_bash.py` | +3 用例（委派锚 / busy 生命周期 / adopt 重放） |
| `session/test_a1_model.py`、`session/test_execution.py` | 连带适配：事件清单**等号**断言登记新增 `session.status(busy)`；`test_execution` 的等待目标改为"delta 出现"（等待对象不变） |

变更全部为**加法字段 / 新增方法**；U0 侧零改动（prokaryon 投影成 opencode 形状，不改桥判据）。

## 3. 红先证 + 绿测试

**RED（改前，真实 gateway + 真进程 shard + router）** — `red3/p11_red/stdout.log`：

```json
"created_data": {"agent":"eureka","created_at_ms":...,"model_id":"m","model_provider":"p",
                 "session_id":"ses_mqo7..."}            // 无 title / parentID / info
"child_status_events": []                                // 无 busy 生命周期帧
"router_status": {"http":200,"n":1,"ids":["ses_2g3o..."],"has_child":false}
"router_child_state": {"http":404,"state":null,"title":null,"parentID":null}
"sse": {"http_status":200,"n_child_frames":0,"has_child_created":false}
"synth": {"n_frames":0, "input_event_types":["session.created",...]}
"verdict": "RED_CONFIRMED"
```

**反事实断言（两跑制）** — `cf_pre/p11_cf_pre/stdout.log`：同一断言集改为"期望已修好"⇒
`AssertionError: counterfactual 期望修复态，实际未满足: ['C1a_title_signature', ..., 'C5c_busy_lifecycle_event']`
（exit 0 = 红如期而至）⇒ 判据**非恒真**。

**GREEN（改后）** — `green/p11_green/stdout.log`：9/9 checks true

```json
"created_data": {"title":"P11 child task (@general subagent)","parentID":"ses_qwrw...",
                 "info":{"id":"ses_zf77...","parentID":"ses_qwrw...","title":"P11 child task (@general subagent)"}}
"child_status_events": [{"seq":2,"data":{"sessionID":"ses_zf77...","status":"busy"}}]
"router_status": {"http":200,"n":2,"has_child":true}
"router_child_state": {"http":200,"state":"terminal","title":"P11 child task (@general subagent)","parentID":"ses_qwrw..."}
"sse": {"n_frames":8,"n_child_frames":7,"has_child_created":true}
"synth": {"n_frames":2,"frames":[{"type":"subagent-start","ref":"task_ses_zf77...",
          "childSessionId":"ses_zf77...","parentSessionId":"ses_qwrw...","task":"P11 child task (@general subagent)"},
          {"type":"subagent-finish","status":"completed"}]}
"verdict": "GREEN"
```

**器械自检**：RED 与 GREEN 各自观测动作确实发生——`/session/status` HTTP 200 且条目数>0
（RED n=1 / GREEN n=2）、`/session/{child}` 404→200、SSE HTTP 200 且帧数 1→8、合成器输入事件
命中 6→7 条。`PY_COMPILE_OK`（4 文件语法编译）。

## 4. live smoke（MDLT，真实 provider）

`live5/p11_live5/stdout.log`（适配器 `result.json`：status=PASS，wall 13.587s / limit 120s，orphans=[]）

前置门：`avail_mb=8623.6`（≥6144）、23336/8771 空闲、共享 4096/8770 在听；
器械自检 `M1_bridge_reads_this_kernel=true`（`kernel_backend={backend:prokaryon,
base_url:http://127.0.0.1:23336}`）；provider 契约 + key 只读注入（未打印）。

| 环 | 值 | 判定 |
|---|---|---|
| 1. child 在桥 `/api/session/status` | `["ses_5l4l...","ses_r67i..."]`（has_child=true） | PASS |
| 2. kernel `/session/{child}` | `state=busy→terminal(completed)`，`title="Ping loopback and reply OK token (@general subagent)"`，`parentID` 指向父 | PASS |
| 3. synthesizer 帧 | `["subagent-start","subagent-finish"]`，`finish_status=["completed"]`（9 条真实事件回放） | PASS |
| 4. truth 面 | child `session.created` parentID 正确 + child 文本含 nonce | PASS |
| 5. cherry `agents.db` | **UNDECIDABLE**：无 live dev-51（5224/9384/23384 全 closed） | UNDECIDABLE（非产品红） |

总判定：**PASS_PARTIAL**（1–4 PASS，5 UNDECIDABLE-环境前置）。收尾：精确 `taskkill /PID <pid> /T /F`
（仅本装置 2 个 PID），`ports_after={23336:false, 8771:false}`，未触共享 4096/8770。

## 5. 回归（全部经 F40 唯一入口）

| 套件 | 数字 | 报告 |
|---|---|---|
| `session/test_task_bash.py` | **21 passed**（P8 18 + P11 3） | `pytest_taskbash2.txt` |
| session 全量 | **147 passed**（基线 144；+3 新用例） | `pytest_session_full2.txt` |
| `readmodel/` | **18 passed**（未知事件只推水位） | `pytest_readmodel.txt` |
| `test_u0_task_subagent_synthesizer.py` | **23 passed** | `pytest_u0_synth.txt` |
| `test_u0_http_bridge.py` | **79 passed** | `pytest_u0_bridge2.txt` |
| `test_u0_subagent_state.py` | **27 passed** | `pytest_u0_state.txt` |

连带改旧测试的论证（popper-sword-coding Guardrail ⑥）：旧断言把"没有 busy 生命周期帧"钉成契约；
新增 busy 帧是本任务契约要求（§3.3）产生的**必然连带**，适配时保持**等号**强度（只把新事实
登记在其真实发生位置），未改成 `in`/子集断言 ⇒ 非放宽。

## 6. 残余

- **L5 cherry `agents.db` 未在活实例上验证**（本轮无 dev-51）。缺口性质 = **环境前置 UNDECIDABLE**，
  非产品缺陷。最小补测命令（dev-51 起后）：
  ```
  python test_reports/_harness/test_entry_adapter.py --script \
    test_reports/f34/r13_5/task_bash/p11/live_smoke.py --case-timeout-s 120 --whole-timeout-s 120
  ```
  该脚本在 `dev51_ports` 有活实例时自动执行 `L5`（`agents.db` 只读断言 `agent_session_id=child`
  ∧ `parent_session_id=parent`），否则如实报 `L5=null`。
- **F34 single-tier 可测性结论**：P10 的三条阻断（cherry 登记 / bridge status / router `_meta`）
  中，后两条已在本叶闭合（通道 A+B 双证）；第一条的**输入侧**（start/finish 帧）已闭合，
  **落库侧**待一次 dev-51 活测确认。F34 可测的最小验证命令同上（L1+L2+L4 全绿即"目标面恢复"）。
- **性能注意**：`discover_shard_sessions` 0.5s 节流（`EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 可调）；
  空闲 SSE 下最多 2 次 shard GET/s，本地 loopback 无感。
- **既有设计边界（未改）**：跨聚合 SSE 不支持 `Last-Event-ID` 续传（per-session 游标替代），
  重连由客户端按事件 id 去重（桥/合成器本身幂等）。

## 调度台账（由拉起方回填）
- subagent_type: general
- description: R13.5 P11 child暴露
- actual_agent_id: ses_e2ca59d66ffedH6oFVO2D4g12t
  （注：**本值由拉起方（主线程）在本轮 task 工具返回结果
  `<task id="ses_e2ca59d66ffedH6oFVO2D4g12t" state="completed">` 中逐字捕获**，回填时间 2026-11-13，
  为**本节点**唯一有效 task_id。
  - 原写于本行的 `ses_e2ca4ebedffe39qpHf3IdH1JJi` 系子代理**消息自报**，按 rules-7-a
    「subagent 自述身份 = INVALID_SOURCE」不作本节点 task_id 依据；保留备查。
    自报链 = ses_e2ca4ebedffe39qpHf3IdH1JJi ← ses_e2ca413c9ffez2JcXdw2Tg9Hf6
    （previous_id=ses_e2ca359f1ffe3MO8pB5DDh6vBz）← 自述 ses_e2ca2daf6ffeGSozpYOF6waw1N。
  - 若该自报值确为其**自身** task 工具结果捕获（层级下推的叶），则属**该层级**的合法记录；
    但 p11 目录无 GN-004 / 子叶产物支撑「已拉起」，故仍不下沉为本节点依据。）
- source: task 工具返回的 task_id
- purpose: 把 prokaryon task child 暴露给 bridge/cherry，使 F34 single-tier 可测
- 第二落点: .trae/documents/20261113_模块i_P11child暴露.md
- status: 仅记录不续接

### 上层拉起方追加登记（2026-11-13，不计入上表语义）
- 本文件所记录之 P11 叶，其**最上层拉起方**（本次会话）从自身 task 工具返回逐字捕获：
  `<task id="ses_e2ca72fd4ffeEhmXoGTnmGTWlx" state="completed">`
- 即：本次 P11 派发的**根 task_id = ses_e2ca72fd4ffeEhmXoGTnmGTWlx**。
- 上述 `ses_e2ca59d66ffe...` / `ses_e2ca4ebedffe...` / `ses_e2ca68b42ffe...` 等值，
  均未在**本拉起方**的工具结果中出现 ⇒ 对本节点不作依据（层级自述链，保留备查）。
- 续接本 P11 用 `ses_e2ca72fd4ffeEhmXoGTnmGTWlx`；续接其内部下推链须以该层拉起方捕获值为准。

### 实际拉起方（本会话主线程）台账更正（2026-11-13）

- 本会话主线程对本 P11 叶发起的 `task` 工具，其原始返回为：
  `<task id="ses_e2ca7b54bffedFZcIpaGTMjTTc" state="completed">`
- **本 P11 唯有该值** `ses_e2ca7b54bffedFZcIpaGTMjTTc` 为主线程工具结果逐字捕获的权威
  `actual_agent_id`；上文 `ses_e2ca72fd…` / `ses_e2ca59d6…` / `ses_e2ca4ebe…` / `ses_e2ca68b4…`
  均**未**出现在本主线程的工具结果中，按 rules-7-a「自述/层级值不采信」不作本节点 task_id 依据。
- 上方「上层拉起方追加登记」段所述 `ses_e2ca72fd…` 系叶侧对上层 id 的误记，本段为其更正。
