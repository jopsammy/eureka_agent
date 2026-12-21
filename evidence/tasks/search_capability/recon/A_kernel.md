# A 核（prokaryon）工具面与搜索能力缺陷侦察

> 侦察对象：`D:\eureka_agent\modules\模块i_EurekaProkaryon`（Python 新核）
> 侦察时间：2026-11-29 00:50–01:05（本地）
> **⚠️ 移动标靶声明（已证实）**：侦察期间该模块正在被并发编辑。快照时刻稳定文件：`builtin_tools.py`（mtime 2026-11-26 17:05）、`tool_intent.py`（11-26 12:33）、`public/schema/prokaryon/*`、`contracts/*`、`event/ddl.sql`、测试文件（多数 11-27）。**不稳定文件**：`session/execution.py`（mtime 2026-11-29 00:57:36，2520 行，侦察中从 1036 行读起已翻倍增长）、`session/prompt_assembly.py`（新建 00:56:41）、`session/skills.py`（新建 00:56:23）、`session/config.py`（00:56:13）。因此**「全核无 system prompt」的初始前提在侦察期间已被推翻**（见 §3）。本报告 `execution.py` 行号以 00:57:36 快照为准，会随编辑漂移；稳定文件给精确行号。
> 整个模块在 git 中为未跟踪（`git status` → `?? modules/模块i_EurekaProkaryon/`），无基线 diff 可依。
> 三值标注：**【已证实】**=文件/命令直读可复算；**【推断】**=由已证实事实外推；**【当前不可判定】**=读不到或依赖运行期。

---

## 0. 结论摘要（≤10 条，每条带证据）

1. **工具面只有 6 个工具，全部无搜索/抓取/编辑能力**——`session/builtin_tools.py:60` `ALLOWED_TOOL_NAMES = ("f701_echo","task","bash","read","write","governance_submit")`；`TOOL_SPECS` 同 6 项（`builtin_tools.py:62-246`）。全模块 grep `webfetch|websearch|grep|glob|list_dir` 仅命中 `prompt_assembly.py` 内部 `import glob as _glob`（用于 instructions 发现，非对外工具）与 `guards.py:27` `os.listdir`（内部），**无任何对外搜索/抓取工具**。【已证实】
2. **代码搜索只能靠 `bash` 变通，且 `bash` stdout 无截断**——`_run_bash` 将子进程完整 stdout 一次读入 `chunks`（`builtin_tools.py:602-631`），无字节/行上限；默认超时 300s（`builtin_tools.py:251`）。对 `rg`/`Select-String` 大输出存在上下文灌爆风险。【已证实】
3. **system prompt 侦察期间刚被补上（前提已变）**——`execution.py:29` `from prompt_assembly import build_system_text`，`_run_turn_model` 内 `system_text = build_system_text(sess, self.config)` 并前置注入 `messages`（快照 `execution.py:1432-1434`）。`prompt_assembly.build_system_text`（`prompt_assembly.py:127-151`）依次拼：agent 人设 + `instructions_globs`（缺省 `.eureka/rules/*.md`）+ 档位 `active.md` + `<available_skills>`。【已证实】
4. **system 注入现为「全量灌规则」风险**——缺省 `.eureka/rules/*.md` 实测 10 个文件、合计 **135.9KB**（命令实测），每个请求原样拼入 system。对模型上下文是重大负担，且与「搜索能力弱」叠加放大漂移。【已证实（体积）/ 推断（影响）】
5. **`<available_skills>` 是死索引**——`skills.discover_skills` 只读元数据、`format_available_skills` 产出索引（`skills.py` 全文），但 `ALLOWED_TOOL_NAMES` 中**没有 `skill` 工具**（`builtin_tools.py:60`）→ 模型看到技能名却无法加载任何技能。【已证实】
6. **契约与实现严重漂移**——`contracts/architecture_contract@1.json:96-101` 声明 `tool_whitelist.allowed=["f701_echo"]`、`denied=["shell","文件读写","网络",...]`、`tool_loop_bound="最多 1 个 tool 轮"`；实现却是 6 工具 + `bash` 全开 shell + 无轮次上限（`execution.py:157` `DEFAULT_MAX_TOOL_ROUNDS=None`，`_run_turn_model` `while True`）。【已证实】
7. **`tool.call.arguments` 落 event 的是 JSON 字符串，公共 schema 要求 object**——实现 `_append_tool_call` 写 `"arguments": tool_call["arguments"]`（`execution.py:1841-1863`），而 `model_runner._normalize_tool_calls` 产出的是字符串（`model_runner.py:170-189`）；`public/schema/prokaryon/event_envelope.schema.json:570-587` 要求 `arguments` 为 `"type":"object"`。核侧写 event 不做 per-type jsonschema 校验（`event/store.py` 仅 `_validate_envelope` 校验信封 + `TYPE_RE`），故不会被拦下 → **静默契约漂移**。【已证实（代码/schema 直读）】
8. **模型从未被明确告知 `bash` 是完整开放 shell 可用于搜索**——`bash` 的 tool description 原文仅为「Run an arbitrary shell command… no command allow-list or approval gate」（`builtin_tools.py:104-118`），无 cwd、无编码、无输出规模、无搜索建议、无「优先用 rg/Select-String」提示；`eureka_system.md` 亦未提搜索策略（见 §3）。【已证实】
9. **`read` 有 4MB 上限、`write` 有 2MB 上限与路径矩阵，但没有 grep/glob 类只读批处理入口**——`MAX_READ_BYTES=4MB`（`builtin_tools.py:294`）、`MAX_WRITE_BYTES=2MB`（293）、`_read_allowed` 按 agent 分权（440-446）。逐文件 `read` 无法在合理轮次内完成「找某符号定义」类任务。【已证实】
10. **无输出截断/分页的统一约定**：`read` 超 4MB 直接 `file_too_large` 拒绝（`builtin_tools.py:475-476`），`bash` 全量返回，二者之间缺「按行/字节截断 + 续读游标」机制。【已证实】

---

## 1. 工具面清单（表）

来源：`session/builtin_tools.py:62-246`（`TOOL_SPECS`）；白名单 `:60`。

| name | parameters（必填加粗） | description 逐字要点 | 执行函数 |
|---|---|---|---|
| `f701_echo` | **text**:string | "Echo back the provided text unchanged." | 内联 `dispatch_tool` `:1005-1009` |
| `task` | **prompt**:string；description:string；subagent_type:enum(general/GN-004/Geass/Homura) | "Delegate a subtask to a child agent session and wait for its final answer…"（描述写"wait"，但实现默认异步：返回 `arm="async"/status="running"`，`builtin_tools.py:866-874`） | `_run_task` `:785-905` |
| `bash` | **command**:string | "Run an arbitrary shell command string and return its stdout and exit code. There is no command allow-list or approval gate; public/ contract writes must go via Geass (s0601)…" | `_run_bash` `:570-631` |
| `read` | **path**:string | "Read a UTF-8 text file… Geass may only read public/**; Homura may only read .anchors/** and .eureka/.anchors/**; other agents are repo-wide read-only." | `_run_read` `:455-482` |
| `write` | **path**:string, **content**:string | "Atomically write a UTF-8 text file (temp + rename, max 2MB)… Geass may only write public/**; Homura .anchors/**; GN-004 and other agents may not write." | `_run_write` `:485-541` |
| `governance_submit` | **submission_type**,**submission_id**,**initiator**,**target**,**what**,**why**,**excluded_alternatives**（+可选 contract/anchor/advisory/skip_human_review/wait） | 治理上交（contract/anchor/GN-004/advisory），session_id 由上下文强制注入 | `_run_governance_submit` `:908-990` |

`dispatch_tool`（`:993-1036`）分派结构：非字符串/非白名单 → `{"ok":False,"error_code":"tool_not_allowed","name":name}`（`:999-1000`）；参数解析失败 → `tool_bad_arguments`（`:1001-1003`，`_parse_arguments :325-341`）；逐名 if 分支 + 每支 `try/except` 兜底为 `*_internal_error`（`:1010-1035`）；末尾再兜底 `tool_not_allowed`（`:1036`）。**工具面永不抛**。

缺失工具（全模块 grep 已证实）：**无** `grep`、`glob`、`list`/`ls`、`webfetch`、`websearch`、`edit`、`skill`、`todo`、`question`。

---

## 2. 工具提供策略与消息装配

- **策略**：`tool_intent.should_provide_tools`（`tool_intent.py:118-128`）V5=A 后默认给工具，仅空/纯空白文本不给（`is_obviously_no_tool :109-115`）；`EUREKA_TOOL_POLICY=legacy` 回退旧词表硬门（`:102-106`、`:126-127`）。`has_tool_intent`（`:83-91`）仅作观测，写入 `message.assistant.tool_intent`（`execution.py` `_append_assistant` 快照 `:1767+`）。工具名从 `TOOL_SPECS` 动态提取（`tool_intent.py:44-56`）→ 新增工具无需改词表。【已证实】
- **传入点**：`_run_turn_model` 内 `tools = TOOL_SPECS if should_provide_tools(user_text) else None`（快照 `execution.py:1438`），交给 `_model_chat(sess,...,messages,tools)`（`:1445`）；`_model_chat`（`:1516`）→ `runner.chat(messages, tools=tools, cancel=...)`。`model_runner.chat` 仅在 `tools` 真值时发 `payload["tools"]` + `tool_choice="auto"`（`model_runner.py:424-426`）。【已证实】
- **messages 构造**：`_model_messages`（快照 `execution.py:1692-1735`）按 seq 回放 `user` / `assistant`（含 `tool_calls`）/`tool` 结果；**只回放有结果的 tool_call**（跳过孤儿，防 provider 400）。K-1b 新增 `node.tool_results` 内存字段（`execution.py:574-581` 与 `_append_tool_result` `:1874+` 内追加），不落 `/message` 投影。【已证实】
- **system 消息**：`_run_turn_model` 在 `_model_messages` 后前置一条 `{"role":"system","content":system_text}`（快照 `:1432-1434`），仅本地请求对象，不写 durable（注释明示）。【已证实】
- **tool 轮循环**：`while True`（快照 `:1445` 起），每轮：查取消 → 续租 → `_model_chat` → `_append_assistant` → 追加 assistant model message → 若 `response.tool_calls` 为空则 break；否则先把**全部** `tool.call` 落账（`:1459-1471`），再逐个执行 `dispatch_tool`（`:1496-1504`），写 `tool.result` 并 append `role="tool"` 消息（`:1505-1515`）。**无轮次上限**（`DEFAULT_MAX_TOOL_ROUNDS=None` `:157`；`model_calls`/`tool_rounds` 仅计数）。【已证实】
- **tool_cache**：同一 turn 内按 `tool_call_id` 缓存结果，重复 id 不重复执行（快照 `:1444`、`:1489-1492`）。【已证实】

---

## 3. 系统提示词/环境认知（结论 + 证据）

**结论（已更新，前提反转）**：侦察开始时确无 system 注入；**在 2026-11-29 00:56–00:57 期间新增了 system 装配并接入**。当前状态 = **有 system，且是全量规则灌注**。

证据：
- `execution.py:29` `from prompt_assembly import build_system_text`（新 import）。【已证实】
- `_run_turn_model` 快照 `:1429-1434`：
  ```
  messages = self._model_messages(sess)
  # K-1/K-2/K-5/K-6：system 文本仅注本地模型请求对象，不落 durable 事件…
  system_text = build_system_text(sess, self.config)
  if system_text:
      messages = [{"role": "system", "content": system_text}] + messages
  ```
  【已证实】
- `prompt_assembly.py:127-151` 装配顺序：① agent 人设 `_agent_prompt`（eureka → `session/prompts/eureka_system.md`，实测存在 758B；治理三族读各自正本）；② `_instructions_text`：缺省 `_DEFAULT_INSTRUCTIONS_GLOB=".eureka/rules/*.md"`（`:31`），每命中文件拼 `Instructions from: <path>\n<content>`（`:112`）；③ `_segment_text`：档位 `active.md`（缺省 `modules/模块0_核适配层/data/prompt_segments/active.md`，`:33`）；④ `<available_skills>`（`skills.format_available_skills`）。空 → `None` 不注入。【已证实】
- **无 AGENTS.md 注入**：装配逻辑只 glob `.eureka/rules/*.md`（镜像玩法），不读根 `AGENTS.md`，不读 `README`，不读仓库结构树。`eureka_system.md`（758B）仅身份/治理纪律，**无工具清单、无搜索策略、无仓库结构**。【已证实】
- **`.eureka/rules/*.md` 体量实测**：`count=10 totalKB=135.9`（命令实测）。即每次请求 system 约 +136KB 规则正文（尚未计 skills 索引与 active.md）。【已证实】

---

## 4. 工具执行与体积/编码/超时

**`_run_read`（`builtin_tools.py:455-482`）**
- 结果 JSON：`{"ok":True,"name":"read","content":{"path":rel,"text":text}}`；失败 `{"ok":False,"error_code":...,"name":...}`，detail 截断 300 字符（`_error :344-348`）。
- 上限：`MAX_READ_BYTES=4MB`（`:294`），超限 `file_too_large`（`:475-476`）；**无行级截断/分页**。
- 编码：`data.decode("utf-8", errors="replace")`（`:481`，不做 mbcs 回退）。
- 路径：`_resolve_in_root` 强制 `resolve()` 在仓库根内，拒绝 `..`/symlink/出仓绝对路径（`:423-437`）；目录 → `path_not_allowed`（`:467-468`）。

**`_run_write`（`:485-541`）**
- 结果：`{"ok":True,"name":"write","content":{"path":rel,"bytes":len}}`。
- 上限 2MB（`:293`、`:522-523`）；原子写 temp+fsync+`os.replace`（`:524-533`），失败删 temp 保原文件。
- 权限矩阵：`_WRITE_PREFIXES`（`:298-302`）= Geass→`public/`，Homura→`.eureka/.anchors/`,` .anchors/`，`eureka`→`sandbox/undo_turn_e2e/`（注意：**eureka 有沙箱写前缀**，与 TOOL_SPECS description「other agents may not write」措辞不完全一致）。非 Geass 写 `public/` 给专门引导拒绝（`:502-511`）。无写前缀 → `tool_not_allowed`（`:512-513`）。

**`_run_bash`（`:570-631`）**
- 结果：成功 `{"ok":True,"name":"bash","content":{"stdout":stdout,"exit_code":int}}`；非零退出 `{"ok":False,"error_code":"bash_failed",...,"content":{stdout,exit_code}}`（`:628-631`）。
- **无输出截断**：reader 线程 `proc.stdout.read()` 一次读全（`:604-608`），`_decode_console` 全量解码（`:627`）。**无 stdout 字节/行上限**。
- 编码：`_decode_console`（`:545-555`）依次 utf-8 → mbcs → latin-1 → utf-8 replace。
- 超时：`DEFAULT_BASH_TIMEOUT_S=300.0`（`:251`），`EUREKA_BASH_TIMEOUT_S` 覆写（`:252`、`:588`），超时 `bash_timeout` 并 `kill`（`:620-623`、`_kill_process :558-566`）。
- 取消：父会话 `halt` → `bash_cancelled`（未启动前 `:584-586`；运行中 `:616-619`）。
- Windows 无窗：`_CREATE_NO_WINDOW=0x08000000` 且 `os.name=="nt"` 时设 `creationflags`（`:253`、`:595-596`）。
- cwd/env：**未设置 `cwd`（继承核进程工作目录）**，**未 sanitize `env`（继承 `os.environ`，含 `DEEPSEEK_API_KEY`）**；`shell=True`（`:589-598`）。→ 子进程可见密钥环境变量（未打印，但可被命令读出）。【已证实；安全影响为推断】

---

## 5. tool 事件契约

- **写入点**：`_append_tool_call`（快照 `execution.py:1841-1872`）写 `type="tool.call"`，`data={"message_id","tool_call_id","name","arguments"}`，`causation_id=assistant_event_id`，`correlation_id=message_id`；`_append_tool_result`（`:1874+`）写 `type="tool.result"`，`data={"message_id","tool_call_id","name","ok":bool,"content":...,"error_code":...}`，`causation_id=call_event_id`。【已证实】
- **落地 store**：统一经 `EventPort`/`Envelope` → `event/store.py`（`event` 表：`event_id, aggregate_id, seq, type, data(JSON text), durable, causation_id, correlation_id, fencing_token, schema_version, appended_at_ms`，`event/ddl.sql:13-25`）。**无 per-type schema 表**。【已证实】
- **schema 面**：
  - `event/ddl.sql`：仅通用 `event` 表 + 信封，无 tool 专属列/约束。【已证实】
  - `compat/schemas/prokaryon_event_envelope.schema.json:55-56` 列 `tool.call/tool.result`；`compat/proposed_schemas/prokaryon/event_envelope.schema.json:460-484` 有 `tool.call data`/`tool.result data`（提案，未批准）。【已证实】
  - **公共权威** `public/schema/prokaryon/event_envelope.schema.json`：`tool.call` required `["message_id","tool_call_id","name","arguments"]`（`:570`），`arguments` 定义 `"type":"object"`（`:585-587`）；`tool.result` required `["message_id","tool_call_id","name","ok","content","error_code"]`（`:594`），`ok:boolean`（`:609-611`）、`content:{}`（`:612`）、`error_code:string|null`（`:613-623`）。description 仍写「白名单 f701_echo。实现：session/execution.py:615-625」（`:568`，行号已过期）。【已证实】
- **arguments 类型漂移**：实现写入的是字符串（`model_runner.py:184-188` 把非字符串 arguments `json.dumps` 成字符串；`_finalize_stream_tool_calls :217-229` 同）。→ 与公共 schema `object` 不符；runtime 不校验（`event/store.py` 仅 `_validate_envelope`），**缺陷静默**。【已证实】
- 字段名确认：是 `arguments`（tool.call）/ `content`+`ok`+`error_code`（tool.result），**不是** 统一 `result`。`arguments` 与 `ok` 均落 event。【已证实】

---

## 6. 契约/清单同步面

| 文件 | 是否声明工具名/能力清单 | 证据 | 与实现一致性 |
|---|---|---|---|
| `contracts/architecture_contract@1.json` | **是**（`tool_whitelist`） | `:96-101`：`"allowed":["f701_echo"]`、`"denied":["shell","文件读写","网络","任意其他工具名"]`、`"tool_loop_bound":"最多 1 个 tool 轮 + 1 次最终调用"` | **严重不一致**：实现 6 工具含 bash(全开 shell)/read/write，且无轮次上限。status=`draft-for-downstream`、`frozen:false`（`:6-7`） |
| `contracts/architecture_contract@1.json` `model_execution_plane` | 部分 | `:79` `default_model:"deepseek-v4-pro"` | 与 `model_runner.py:41` `DEFAULT_MODEL="deepseek-flash"` 不一致 |
| `contracts/execution_contract@0.json` | 否（HTTP/run 语义） | 全文无工具名枚举 | — |
| `contracts/truth_hot_contract@0.json` / `.md` | 否（信封/append/terminal） | 仅通用事件语义 | — |
| `contracts/architecture_contract@0.json` / `.md` | 是（旧基线，与 @1 同源 f701_echo 口径） | `.md:73-76` 明写「工具白名单：仅 f701_echo…不得触及 shell / 文件 / 网络」 | 同上不一致 |
| `compat/schemas/*` + `compat/proposed_schemas/prokaryon/*` | 是（事件类型集，非工具名清单） | `event_envelope.schema.json:55-56, 201, 218, 460, 484` | 属提案/兼容层，未批准 |
| `wire/MANIFEST.json` | 否 | 全文 15+ 接线点均为 HTTP 路由，无工具能力声明 | — |
| `public/schema/prokaryon/event_envelope.schema.json` | 间接（描述文本提"白名单 f701_echo"） | `:568` description | 描述过期；`arguments` 类型与实现冲突（§5） |
| `public/schema/prokaryon/CHANGELOG.md` | 未见工具清单 | 未逐行核（读权限内） | 当前不可判定（未读全文） |

**结论**：需要同步的契约面 = `contracts/architecture_contract@1.json`（tool_whitelist + tool_loop_bound + default_model）+ 其 `.md`；公共权威 `public/schema/prokaryon/event_envelope.schema.json` 的 `tool.call.arguments` 类型与 description 需走 s0601。`wire/MANIFEST.json`、`execution_contract@0.json` 无需改。【已证实（除 CHANGELOG 全文）】

---

## 7. 测试面与可复用范式

**运行方式**：`pytest.ini` → `testpaths = aep cold compat event readmodel reconcile session ui wire`，`norecursedirs=_freeze`（排除只读冻结副本）。`session/conftest.py` 提供**代码级时间墙**：单用例 ≤30s / 整轮 ≤120s（`EUREKA_TEST_CASE_WALL_S`/`EUREKA_TEST_WHOLE_WALL_S` 可覆写），触发 `os._exit(97/98)`（硬纪律，防假绿）。运行须经 `test_reports/_harness/test_entry_adapter.py`（AGENTS §4.13/§4.10）。【已证实】

**与工具相关测试清单**：
- `session/test_task_bash.py`（738 行）：工具登记、`task` 真 `ExecutionService`+`FakeEventPort`+脚本 runner、bash 超时/取消/上下文缺失。`ScriptedRunner` 见 `:60-120`。
- `session/test_a1_model.py`（1228 行）：fake OpenAI 全链路；工具关键用例 `test_tool_loop_whitelisted_echo :327`、`test_chat_with_tools_sends_tools_and_auto_choice :523`、`test_chat_without_tools_omits_tools_keys :511`、`test_default_policy_offers_tools_for_pure_text :585`、`test_tool_intent_prompt_offers_tools_and_runs_tool_call :620`、`test_multi_tool_single_round_ordered_with_causation :717`、`test_multi_round_no_default_tool_round_limit :876`、`test_tool_call_appended_before_dispatch :922`、`test_tool_dispatch_exception_writes_failed_result_and_terminal :951`。
- `session/test_tool_intent.py`（111 行）：策略解析/词表/默认给工具。
- `session/test_governance_file_tools.py`（107 行）：`read/write` 权限矩阵 + 原子写，用 `tmp_path` 注入 `builtin_tools.REPO_ROOT`（`:31-38`），**不触碰真实 public/**。
- `session/test_governance_entry.py`、`session/test_cancel.py`、`session/test_terminal_route.py` 含工具/取消交叉用例。

**mock / 装配资产**：
- `arms/fake_openai_server.py`：确定性本地 fake provider，模式 `ok/tool/http500/slow/multi_tool/multi_round/stream_break/multi_task`（`:9-24`）；`tool` 模式仅当请求携带 tools 且文本含 echo 才回 tool_call（`:11-14`）；固定 usage（`:43`）。
- `session/e2e_harness.py`：`start_gateway / start_exec / stop_exec / http / wait / temp_db / pid_alive`（`:37-172`），真 gateway + 真分片子进程。

**建议复用的测试范式（为新搜索工具写通道 A）**：
1. **纯工具面单测**（最快、零网络）：仿 `test_governance_file_tools.py:31-45`——`monkeypatch.setattr(builtin_tools,"REPO_ROOT",tmp_path)` + `_ctx(agent)` + `dispatch_tool(name,args,context=...)`，断言 `ok/error_code/content` 与**权限矩阵**。
2. **工具→event 闭环**：仿 `test_a1_model.py:717-756`——`FakeOpenAIServer(mode=...)` 首轮返回新工具 `tool_call`，断言事件序列含 `tool.call`(name/arguments)→`tool.result`(ok/content)→最终 assistant，且 `causation_id` 串联。
3. **策略面**：仿 `test_tool_intent.py:85-108` + `test_a1_model.py:585-602`——新工具名应被 `_tool_names()` 自动提取；断言 payload `tools` 含新 spec。
4. **契约级**：新增 `test_event_envelope_tool_call` 用 `jsonschema.validate(tool_call_data, public/schema/.../tool_call_data)` 钉 `arguments` 类型（当前会 RED，正好暴露 §5 漂移）。
5. **真进程 E2E**：仿 `test_a1_model.py:395`（`e2e_harness.start_gateway/start_exec`）。

---

## 8. 搜索缺口结论表（四类）

### 8.1 代码库搜索（grep / glob / list）
- **现状**：无专用工具；仅 `bash` 变通。
- **证据**：`builtin_tools.py:60,62-246`；全模块 grep 无对外 grep/glob/list。
- **最小改动面**：`session/builtin_tools.py`（`ALLOWED_TOOL_NAMES` + `TOOL_SPECS` + `_run_grep/_run_glob/_run_list` + `dispatch_tool` 分支）。`tool_intent` 自动跟随；`execution` 无需改。
- **权限冲突**：必须套用 `_read_allowed(agent, rel)`（`:440-446`）——对 Geass 只搜 `public/**`、Homura 只搜锚点根，否则破坏人是矩阵；二进制/大文件要跳过；输出须截断+续读（见 §4 风险）。
- **形态事实**：当前只支持 Windows 上 `Select-String`/`rg` 变通，无跨平台统一。

### 8.2 文件抓取 / 网页抓取（webfetch）
- **现状**：无。
- **证据**：全模块无 `webfetch`/`urllib` 通用抓取（`builtin_tools.py` 仅 `urllib.request` 打治理桥 `:933-939`，非通用 HTTP 客户端，docstring `:5-6` 明示）。
- **最小改动面**：`builtin_tools.py` 新增 `_run_webfetch` + spec；需定义 URL 白名单/协议限制/大小上限/超时/内容类型。
- **权限冲突**：无路径权限可套；但网络 egress 与 `bash` 现状（已可 `Invoke-WebRequest`）重叠，**需人类决策网络策略**（否则 webfetch 只是 `bash` 的语法糖）。

### 8.3 网页搜索（websearch）
- **现状**：无。
- **证据**：全模块无 `websearch`；`model_runner` 仅 provider chat completions。
- **最小改动面**：`builtin_tools.py` 新增 `_run_websearch` + spec；需外部搜索 provider 配置（密钥/端点）与超时/结果截断。
- **权限冲突**：同上网络策略；另需密钥注入通道（当前密钥只从 env 读，`model_runner.py:17`）。

### 8.4 编辑（edit，非搜索但相邻）
- **现状**：无（只有整文件 `write`，2MB，原子写）。
- **证据**：`builtin_tools.py:60` 无 `edit`；`write` 描述 `:143-146`。
- **最小改动面**：`builtin_tools.py` 新增 `_run_edit`（old/new 替换或行区间）+ spec。
- **权限冲突**：`edit` 必须复用 `_write_prefixes`（`:298-302`）与 `public/` 拒绝引导（`:502-511`）；编辑 public 仍须走 Geass(s0601)。

---

## 9. bash 变通可行性（推断标注）

**`bash` tool description 原文（逐字）**（`builtin_tools.py:104-118`）：
> "Run an arbitrary shell command string and return its stdout and exit code. There is no command allow-list or approval gate; public/ contract writes must go via Geass (s0601) — the write tool rejects non-Geass writes to public/ with guidance."
> parameters: `command`: "Full shell command string to execute (pipes / redirects / chaining allowed)."

评估（**【推断】**，基于 §1/§4 已证实事实）：
- **可用性**：可行。`shell=True` + 完整 stdout 回传（`builtin_tools.py:589-631`），模型只需输出 `rg -n "sym" .` 或 `Get-ChildItem -Recurse`。`eureka_system.md` 未禁止，`bash` 是唯一动作口。
- **主要风险**：
  1. **输出体积**：无截断（`:602-631`），一次 `rg` 全仓可回数百 KB→灌爆上下文 / 超 token；`read` 有 4MB 闸但 `bash` 没有。
  2. **编码**：`_decode_console` utf-8→mbcs→latin-1（`:545-555`）在中文 Windows 上常能把 GBK 正确解出，但 PowerShell 输出混排时可能错码；`read` 只 utf-8+replace（`:481`）→ 中文源码 `read` 可能乱码。
  3. **超时**：默认 300s（`:251`），全仓扫描若超时 `bash_timeout` 且**丢失已产生的部分 stdout**（超时分支直接返回 error，未带 chunks，`:620-623`）→ 大搜索白跑。
  4. **可复现性**：依赖本机 shell/工具存在（PowerShell `Select-String` vs `rg`）、cwd 继承（未显式设 cwd，`:589-598`）、env 未净化；不同实例/机器结果可能不同。
  5. **安全**：env 含 `DEEPSEEK_API_KEY`，`bash` 可读（`:589-598` 未 sanitize）。
- **结论**：`bash` 变通「能跑但不可靠」，**不应作为长期搜索能力**；应补专用只读搜索工具（有截断、有编码、有路径权限、有超时保留部分输出）。

---

## 10. 待主线程裁决的问题

1. **移动标靶**：`execution.py / prompt_assembly.py / skills.py / config.py` 在侦察期间被并发编辑（00:56–00:57）。是否以「01:00 快照」为准冻结基线，再展开修复设计？【需裁决】
2. **system 规则灌注**：`.eureka/rules/*.md` 135.9KB 全量注入是否为首版有意设计，还是临时占位？若有意，是否改为「摘要 + 按需 read」？【需裁决，影响 §3/§8 修复面】
3. **`<available_skills>` 无 `skill` 工具**：是计划下一步补 `skill` 工具，还是先移除索引避免误导？【需裁决】
4. **搜索工具形态**：自研 grep/glob（跨平台、套权限矩阵）vs 显式引导 `bash`+`rg`？两者对「上下文体积/可复现性」权衡不同。【需裁决，属架构分叉 §4.11】
5. **网络能力（webfetch/websearch）**：当前 `bash` 已可联网，是否仍要补齐专用网络工具并定义 egress 策略？【需人类裁决】
6. **契约同步**：`architecture_contract@1.json`（`f701_echo` 白名单/1 轮/default_model）与实现严重漂移，且 `public/schema` `arguments` 类型冲突——是否本批即走 s0601 修正，还是另行立案？【需裁决】
