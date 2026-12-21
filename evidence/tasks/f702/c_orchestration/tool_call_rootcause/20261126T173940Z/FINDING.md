# F702 工具调用可行性 · 根因分析（中层 / 面-C orchestration）

> 时间：2026-11-26T17:39Z 断面 · 作者：中层 group lead（分析攻坚负责人）
> 证据目录：`test_reports/f702/c_orchestration/tool_call_rootcause/20261126T173940Z/`
> 目的：二分裁决 **(A) 上一任 MDLT/驱动手法有问题** vs **(B) F702 某支线把 eureka 工具调用链修坏**。

## 〇、裁决（四值）

**裁决 = `A 手法问题`（具体：驱动本身可用，病灶在「观测 oracle/判定手法」——上一任把 `/message` parts 当工具调用的判定源，而工具调用从不出现在 parts 里）。**

**一句话根因**：deepseek-flash 在「直打 23336 裸会话」下**确实发起了 bash tool_call 并被真执行**（stdout 命中 marker），但 prokaryon 的 `/message` 读取投影**按设计从不携带 tool 事件**（`tool.call`/`tool.result` 只存在于事件账本 `/api/event` 或 truth DB）。上一任的探针只扫 `message.parts[].type` 找 "tool"、且 `marker_in_any_tool_result` 也从 parts 派生 → 结构上恒为假阴性，于是把「真调了工具」误判成「模型不调工具」。

> 人类担保成立：模型能力没问题、工具实质可调用。**B（F702 修坏工具链）不成立**——同一现码、同一 23336，fresh 驱动 PASS（见 §二）。

---

## 一、决定性证据：三次运行的**同一份** truth DB 事件账本

DB：`modules/模块i_EurekaProkaryon/data/truth_eureka.db`（核 `--db` 实参指向此库；只读 `mode=ro` 查询）。
三条会话（上一任 v1、上一任 v2、本人 fresh）事件拓扑**完全一致**，均含 `tool.call` + `tool.result`：

| 运行 | session_id | 事件序列 | tool.call | tool.result.stdout |
|---|---|---|---|---|
| 上一任 v1（其 verdict=UNDECIDABLE/FAIL） | `ses_jgezi7n62o7ljesxx3rg7mwr` | created→user→status→**assistant(tool_calls)**→**tool.call**→**tool.result**→assistant→part.text→terminal | `bash {"command":"echo B2_PROMPT_LIVE_OK"}` | `B2_PROMPT_LIVE_OK\r\n` |
| 上一任 v2（其 verdict=FAIL） | `ses_6dt3vbvncx3uvooqopi3x4ql` | 同上 | `bash {"command":"echo B2_FS_OK_02"}` | `B2_FS_OK_02\r\n` |
| 本人 fresh（正确 oracle，PASS） | `ses_cab4eee2msjvnkv72xp3z7la` | 同上 | `bash {"command":"echo F702_ROOTCAUSE_OK_1795686086"}` | `F702_ROOTCAUSE_OK_1795686086\r\n` |

**即：上一任自己那两次「FAIL」的运行，事件账本里模型都已经发起了 bash tool_call、bash 已执行、stdout 已命中 marker。** 原始全文 → `event_ledger_dumps.json`（三会话逐事件 dump）。

关键事件原文（fresh，`event_ledger_dumps.json` 节选）：
```jsonc
// seq3 message.assistant  (上一任误读为「assistant(parts:[]) 空 = 没调工具」)
{"type":"message.assistant","data":{"text":"","tool_calls":[{"name":"bash",
  "arguments":"{\"command\": \"echo F702_ROOTCAUSE_OK_1795686086\"}",
  "tool_call_id":"call_00_AZJbjEV0mDjcdhi15a8J1960"}]}}
// seq4 tool.call
{"type":"tool.call","data":{"name":"bash","arguments":"{\"command\": \"echo F702_ROOTCAUSE_OK_1795686086\"}"}}
// seq5 tool.result  —— 真执行、stdout 命中
{"type":"tool.result","data":{"ok":true,"name":"bash",
  "content":{"exit_code":0,"stdout":"F702_ROOTCAUSE_OK_1795686086\r\n"}}}
```

## 二、为什么这是 A 而不是 B（工具链完好）

1. **现码 + 现核 + fresh 驱动 PASS**：核 23336（pid 29608，`execution.py` mtime 17:09 / `builtin_tools.py` 17:05，均早于现核启动）上，`agent=eureka` + `deepseek-flash`，一次 bash 端到端跑通（tool_call→tool.call→tool.result→stdout 命中 → 第二轮 assistant 复述）。
2. **模型侧证据**：`message.assistant.tool_calls[0]={name:"bash", arguments:{"command":"echo ..."}}`——这是模型**实际产出的 tool_call**，不是文本。
3. **执行侧证据**：`tool.result.content.stdout` 命中 marker——`dispatch_tool("bash",...)` 真跑了子进程。
4. 上一任两次运行（v1/v2）**在其自己的账本里**也是同样的 tool.call+tool.result——说明「模型不调工具」从一开始就是**观测错误**，不是环境/代码退化。
5. 因此**无需**去 diff F702 各支线（face-B 等）对工具链的改动：没有任何证据表明工具链被修坏；工具链在现码上功能完整。

## 三、上一任手法错在哪（MDLT 复核，精确到 code:line）

1. **观测源选错（主因）**：探针 `walk_parts()`（`probe_b2_bash_v2.py:45-61`）只遍历 `message.parts[].type` 找 "tool"，`marker_in_any_tool_result` 也从 parts 派生。但 prokaryon 的读取投影**结构上不携带 tool 事件**：
   - `execution.py:367-372` `_project_history_nodes`：历史节点只投影 `message.user`/`message.assistant`/`part.text`，注释写明 **“tool 事件不入节点（与实时 /message 一致）”**。
   - `execution.py:242-256` `MessageNode` **没有 `tool_calls` 字段**，`to_dict()` 只输出 `parts`。
   - ⇒ `GET /session/{id}/message` 的 parts **永远**只有 text（工具轮=空 assistant + 文本 assistant）。用 parts 判工具调用 = 恒假阴性。
2. **误读「空 assistant」**：`assistant(parts:[])`（seq3）正是**工具轮**（text 空、tool_calls 在事件 data 里），其后的 `assistant(text:marker)`（seq6）是拿到 tool.result 后的**终答**。「空 assistant + 文本 assistant」两条 assistant 恰恰是**工具轮已完成的签名**，上一任读成了「只回文本」。
3. **verdict 逻辑与真相相反**：v2 探针把「marker 在文本、无 parts 级 tool.result」判 `FAIL`（`probe_b2_bash_v2.py:107-108`）；实际这是 PASS（工具真执行 + 模型复述 stdout）。
4. **非病灶（澄清，避免误导重做）**：
   - 直打 `POST 23336 /session` + `/prompt` **不是错**——裸会话即可触发真 tool_call。任务书里「漏 agent 系统提示/工具配置、该走桥 8770」的猜想**被证伪**：核内 `_model_messages`（`execution.py:1608-1619`）本就**不注入任何 system prompt**，仅转发 user 消息 + tools；工具提供由 `execution.py:1343 tools=TOOL_SPECS if should_provide_tools(user_text)`（V5=A 默认给）承担，与 agent 名/桥无关。
   - 上一任 body 里写 `provider:"deepseek"`（契约实际 provider 是 `Cherry-deepseek`）**无害但误导**：核用固定 runner（`aep/shard_worker.py:40 DEFAULT_MODEL_REF="Cherry-deepseek/deepseek-v4-flash"`，`base_url=api.deepseek.com/v1`，provider-model `deepseek-flash`），会话 `model` 字段仅作元数据。真实调用模型恒为 `deepseek-flash`（符合 AGENTS §4.13 锁定）。

## 四、正确驱动 + 正确 oracle（给新中层重做用的口径）

**驱动（与上一任相同即可，无需桥/系统提示）**
1. `POST /session` body `{"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-v4-flash"},"title":"..."}`（model 仅元数据；用契约真名以免误导）。
2. `POST /session/{sid}/prompt` body `{"text":"请调用 bash 工具执行这条命令：echo <UNIQUE_MARKER>"}`。
3. 轮询 `GET /session/{sid}/state` 到 `terminal`。

**判定 oracle（关键修正：读事件账本，不读 /message parts）**
- 首选实时：`GET /api/event`（SSE；`http_api.py:54-55,696,700,908` 映射并原样透传 durable `tool.call`/`tool.result`），按 `aggregate_id==sid` 过滤，收集 `tool.call`+`tool.result`。
- 或事后权威：只读查 truth DB `event` 表 `WHERE aggregate_id=?`，取 `type IN ('tool.call','tool.result')`。
- **PASS 判据（只看调用+执行，不看文本命中）**：存在 `tool.call`（记录模型请求）**且** 存在 `tool.result`，其 `data.content.stdout` 含 marker（真执行）。`task` 工具则以「出现 `message.assistant.tool_calls` 名为 task + `tool.result` 成功 + 子会话 `session.created`（`parentID`）生成」判定。
- **器械自检**：必须能报出 tool.call 的 seq 与 tool.result 的 seq/ stdout；报不出即 `UNDECIDABLE`，不得报绿。
- **禁止**：以 `/message` parts 里是否有 "tool" 作为判据（恒假阴性）；以「assistant 文本里出现 marker」当 PASS（假阳性）。

复算命令（本目录内）：
```
python probe_tool_call_correct_oracle.py   # fresh 驱动 -> correct_oracle_metrics.json (verdict=PASS)
python dump_full_events.py                 # 三会话逐事件账本 -> event_ledger_dumps.json
python confirm_prior_runs.py               # 复核上一任 v1/v2 的 tool.call/tool.result
python query_db.py                          # 上一任 v2 全事件（含 outbox/lease）
```

## 五、决策树（已走通的分支）

```
直打 23336 裸会话 + 强提示 echo marker
   └─> /message parts: 仅 user(text)/assistant([])/assistant(text)   [观测面]
   └─> truth DB 事件账本: assistant(tool_calls) → tool.call → tool.result(stdout 命中) → assistant → terminal
        ├─ 有 tool.call 且 tool.result.stdout 命中  ⇒ 模型真调工具 + 真执行  ⇒ 工具链完好（非 B）
        │     └─ 上一任 verdict 却=FAIL ⇒ 其 oracle 只看 parts ⇒ 假阴性 ⇒ 【A 手法问题】（本裁决）
        └─ 若 tool.call 缺失 / tools 未进 payload ⇒ 才需 diff F702 支线（本环境未出现）
```

## 六、给新中层的重做清单（redo checklist）

- [ ] 用 §四「判定 oracle」读事件账本（SSE `/api/event` 或 truth DB），**不要**用 `/message` parts 判工具调用。
- [ ] bash 用例：PASS 需 `tool.call` + `tool.result.content.stdout` 含唯一 marker；记录两事件 seq。
- [ ] task 用例：PASS 需 `tool_calls` 含 task + `tool.result` ok + 子会话 `session.created`(`parentID`=父 sid)。
- [ ] 记「空 assistant + 文本 assistant」为工具轮签名，不得读成「只回文本」。
- [ ] 模型固定 `deepseek-flash`（会话 model 用 `Cherry-deepseek/deepseek-v4-flash`；真实 runner 默认即此）。
- [ ] 每案 ≤90s、代码级 watchdog、自建隔离会话、只读 DB、不改产品码、不碰共享核/桥。

## 七、残差 / 需裁决事项

- **观测面建议（advisory，非产品红）**：`/message` 读取投影按设计不含 tool 事件（`execution.py:372`），这对「靠 `/message` 复盘的消费者/MDLT 探针」是结构性陷阱。是否需要在 `/message` 增投影（add-only）或文档明示「工具调用只能走事件流」——属产品口径，**留人类/面-B 裁决**；本次不改产品码。
- **无 B 支线归因需求**：工具链在现码完整，无需定位「哪条支线修坏」，因为未被修坏。
- 本次未拉子代理（closure 为单一、紧耦合于已掌握的事件账本证据；外置传输成本 > 自身攻坚净收益，按中层「组过小→收缩为叶」留痕）。结论由两条独立证据源互证：①上一任**自己**的 DB 账本（非本人产出）+ ②本人 fresh 驱动的 DB 账本/事件流。

---

### 附：环境
- 核 prokaryon `http://127.0.0.1:23336`（healthz ok，pid 29608，现码）；桥 `http://127.0.0.1:8770`（未使用，直写核即可）；provider 契约 `Cherry-deepseek → https://api.deepseek.com/v1 → provider-model deepseek-flash`；模型锁定 `deepseek-flash`（AGENTS §4.13）；avail≈8.6GB。
- 未改任何产品代码；证据 run-scoped 于本目录；未触碰共享核/桥状态（仅只读 + 自建隔离会话）。
