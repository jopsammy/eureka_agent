# R2a 后端独立复核

> 复核人：叶（独立复核，只读）。被审对象：W1b / W1c / W2b / F1 / F2 后端批次。
> 复核口径：结论分 已证实（代码/实测复算） / 推断（读码逻辑推演，未跑端到端） / 当前不可判定。
> 复算环境：Python 3.13.5（Anaconda）。工作目录 `D:\eureka_agent`。

---

## 0. 裁决

**FIXED（有条件）**——可合并，但存在 **1 项 E2E 阻断缺陷**（W2b 附件透传在核侧被静默丢弃）与 **1 项既有契约漂移**（C1，非本轮引入）。

- 需修复项：**5**（1 阻断 / 2 高 / 2 低）。
- 最严重 3 条：
  1. **【阻断·W2b】** 桥 `_send_prompt_with_attachments` 发往核 `/prompt_async`，但核 `_opencode_prompt_payload` 只取 `parts/agent`，**丢弃 `attachments`** → 附件在真实桥路径上被静默吞掉。`u0_http_bridge.py:6387` ↔ `http_api.py:112/682-685`。
  2. **【高·C1 既有】** `tool.call` 事件 `data.arguments` 实为 **JSON 字符串**，而 schema 声明为 `object` → 事件对 schema 不合法（A 报告已证，本轮未恶化）。`execution.py:2145` ↔ `public/schema/prokaryon/event_envelope.schema.json`（`tool_call_data.arguments`）。
  3. **【中·E2/E4】** 文件上传整块读入内存（≤100MiB/请求），并发由桥 worker 容量（24）约束，理论峰值 ~2.4GB；客户端断开不取消在途上游请求（仅靠 180s 超时兜底）。`u0_http_bridge.py:7880` / `6355`。
- 需 s0601 的 delta：`message_user_data` 增加 `attachments` 声明（因 `additionalProperties:true`，当前**不阻断**，但应显式化）；`tool_call_data.arguments` 类型口径修正（object↔string）。

---

## 1. 复算证据（命令 + 输出）

```
$ python -m pytest modules/模块i_EurekaProkaryon/session/test_search_tools.py \
    test_web_tools.py test_attachments.py test_task_bash.py test_tool_intent.py test_execution.py -q
184 passed in 16.11s

$ python -m pytest modules/模块0_核适配层/test_search_tool_frames.py \
    test_bridge_files.py test_f37_w1_d2_prokaryon_tool.py -q
45 passed in 1.84s
```

逐文件收集数（`--collect-only`）：
`search_tools=49 / web_tools=40 / attachments=13 / task_bash=27 / tool_intent=35 / execution=20`（合计 184）；
`search_tool_frames=21 / bridge_files=9 / f37_w1_d2=15`（合计 45）。

与各 RESULT.md 自述比对：
- w1b 自述 `test_web_tools 35 passed`（当时），现 40 —— **测试数增长，非失败**；其余 `search 49 / attachments 13 / task_bash 27 / tool_intent 35 / execution 20` 与自述一致。
- f2 自述 `search_tool_frames 21`、`bridge_files 9` —— 一致。
- **无“自述通过 / 实跑失败”的不符**。✅

**附件被丢弃的实证**（静态+运行）：
```
$ python -c "import sys;sys.path.insert(0,r'modules/模块i_EurekaProkaryon/session');import http_api;\
print(http_api._opencode_prompt_payload({'parts':[{'type':'text','text':'hi'}],'agent':'eureka',\
'attachments':[{'file_id':'file-api-x','filename':'a.pdf','purpose':'user_data','bytes':1,'mime_type':None}]}))"
out: {'text': 'hi', 'agent': 'eureka'}      # attachments 消失
```

**glob DP 复算**（子进程 `_glob_match` vs 父进程 `_glob_to_regex`，16 用例逐一对照，结果完全一致）：
`**/*.py`×`a/b/c.py`=T、`**/*.py`×`c.py`=T、`*.py`×`a/b.py`=F、`a/**/b`×`a/b`=T、`a/**/b`×`a/x/y/b`=T、
`?`×`a`=T/×`ab`=F、`[!abc]*`×`ax`=F/×`bx`=F、`*`×`a/b`=F、`a/*/c`×`a/b/x/c`=F、`**`×`a/b/c`=T。

**重定向防跳 file:// 复算**（本地 302 → `file:///…/secret.txt`）：
```
STATUS 302 FINAL http://127.0.0.1:4020/  BODY b''  → no-leak
```
（Python `HTTPRedirectHandler.http_error_302` 显式拒绝非 http/https/ftp scheme。）

**路由计数**：`_ROUTES` 内 `re.compile(` = **42**（未变）；`_BP2_NATIVE_ROUTES` = **15**（原 12 + W2b 3 条 files）。

---

## 2. A 密钥与泄露

- **A1（已证实·通过）**：被审三文件无任何 `logger.*` 打印 key/Authorization（grep `logger.*(key|Authorization|token|api)` 命中 0 条业务日志）。密钥仅出现在：`builtin_tools.py:2478`（exa 放入 URL query，官方 MCP 形态）、`:2486/2508/2620`（`Authorization: Bearer` 请求头）、`u0_http_bridge.py:6351`（`Authorization` 请求头）。均不写事件、不写返回体、不落盘。
- **A2（推断·低残留）**：错误 detail 不携带上游响应体——`_mcp_search` 失败仅返回 `search_http_{status}`（`builtin_tools.py:2495-2496`），`_run_webfetch` 失败仅 `fetch_http_{status}`（`:2647-2648`），未拼接 body。唯一残留：`_run_websearch` 兜底 `except Exception as exc: f"{type(exc).__name__}: {exc}"`（`:2576-2577`）——若某底层异常 message 含完整 URL（exa key 在 query），理论上可把 key 带进工具错误内容；正常 URLError/HTTPError 的 str 不含 URL，概率极低。**建议**（非阻断）：兜底分支对外只回异常类型，不回 `str(exc)`。

## 3. B 网络与 SSRF

- **B1（已证实）**：`webfetch` direct 初始 URL 强制 http/https（`builtin_tools.py:2605-2607`）；重定向经 `_LimitedRedirectHandler(max_redirections=5)`（`:2252-2253`），CPython `http_error_302` 显式拒绝非 `http/https/ftp` → `file://`/`gopher://` 被阻断（实测 302→file 未跳转）。**残留**：`ftp://` 重定向被放行（CPython 白名单含 ftp），可被用作内网 ftp 探测；风险低。
- **B2（已证实·风险评估）**：**未**限制 `127.0.0.1`/`::1`/`169.254.*`/私网，重定向到内网 http/https 会被跟随 → 存在 SSRF。**结论不夸大**：agent 本身已有完整 `bash`（本地任意命令），本地 SSRF 不构成新增能力边界突破；真实增量风险仅限**云元数据端点**（`169.254.169.254`）在多租户托管场景下可能泄露实例凭据。**本地桌面 agent 场景：非阻断**；托管场景建议加私网/链路本地黑名单。
- **B3（推断）**：exa MCP `web_search_exa`{query,type,numResults,livecrawl}、parallel MCP `web_search`{objective,search_queries,session_id}、deepseek `/v1/tools/search`{query,count,need_content} 形态与官方/参考一致（离线核对，未连真实 provider）。错误处理稳健：非 2xx→typed error；非 JSON→`search_bad_response`；MCP 双形态（整体 JSON / SSE `data:` 帧）均处理（`:2418-2450`），无 panic。

## 4. C 契约漂移

- **C1（已证实·既有，未恶化）**：`tool.call` 落账 `data["arguments"] = tool_call["arguments"]`（`execution.py:2145`），来源 `model_runner.py:204-228` 为**累积字符串**；schema `tool_call_data.arguments` 为 `{"type":"object"}` → 事件对 schema **不合法**。附件改动未触及此路径（附件走 `message.user`，非 `tool.call`）。**delta（s0601，二选一）**：① schema 改为 `anyOf[object,string]`；② 落账前 `json.loads` 为 object。属既有技术债，非本轮回归。
- **C2（已证实·不阻断）**：`message.user` 新键 `attachments` 已写入事件（`execution.py:1223`），但 `public/schema/prokaryon/event_envelope.schema.json` **未声明**。因 `message_user_data.additionalProperties: true`，事件**仍通过 schema 校验**。**需 s0601 MINOR delta**（JSON Pointer）：
  - `/definitions/message_user_data/properties/attachments` = `{"type":"array","maxItems":20,"items":{"type":"object","required":["file_id","filename","purpose","bytes"],"additionalProperties":true,"properties":{"file_id":{"type":"string","pattern":"^file-api-[A-Za-z0-9_-]+$"},"filename":{"type":"string","maxLength":512},"purpose":{"enum":["text_recognition","rich_layout_recognition","user_data"]},"bytes":{"type":"integer","minimum":0},"mime_type":{"type":["string","null"]}}}}`
- **C3（已证实·低）**：`/api/files`（POST/GET/DELETE）在 `public/schema/` **无契约声明**（grep `/api/files`、`files_*` 于 public schema 命中 0）。评估：属 GUI↔桥**内部代理 API**，无外部消费者，**非阻断**；但 GUI 依赖 `files_*` 错误码做 UX，建议至少落一份内部契约/兼容档，避免错误码漂移。

## 5. D 附件链路正确性

- **D1（已证实·一致）**：`http_api._validate_attachments`（`:38-73`）与 `execution._canonical_attachments`（`:174-220`）**形状/上限(20)/purpose 三值/file_id 正则/bytes≥0/filename≤512 完全一致**；差异仅错误载荷：http 层用 `{type,param,code}`，execution 用 `{field}`，均为 `EUREKA_BAD_REQUEST`，语义等价。无双份不一致。
- **D2（已证实）**：有附件指纹 = `payload_fingerprint(text, parts, delivery, [file_id…])`，无附件 = `payload_fingerprint(text, parts, delivery)`（`execution.py:1107/1115-1117`）——**确定不同**。同一 file_id **顺序不同 → 指纹不同**（保留顺序）；附件语义上更接近集合，若期望“顺序无关”，当前口径会误判为异载荷。**当前判定**：可接受（顺序可能承载展示语义），但需产品确认；非缺陷。
- **D3（已证实·核路径正确）**：`_project_history_nodes` 读 `data.attachments`（`execution.py:543-549`）→ 多轮 `_model_messages` 重建 file 段在前、text 在尾（`:1975-1983`）；`MessageNode.to_dict()` **不含** attachments（`:380-387`）→ 不污染 SSE/对外投影。**前提**：附件须经核 `/prompt` 路径写入事件（见 D4 阻断）。
- **D4（已证实·阻断）**：桥浅校验仅 `list && ≤20`（`u0_http_bridge.py:6885-6888`），转发至 `/prompt_async`；核 `_opencode_prompt_payload` 只取 `parts/agent`，**丢弃 attachments 且不校验**（`http_api.py:112-146`，`prompt_async` 处理器 `:682-685`）。后果：① 桥路径附件**不生效**；② 非法附件**不被 400 拒绝**（静默丢弃），与核 `/prompt`（`http_api.py:671-677` 真校验）**行为分叉**。`test_bridge_files.py:311-314` 只断言“payload 含 attachments 且 path=/prompt_async”，**未覆盖核侧消费**，故未暴露此缺陷。**GUI 现状**：`EurekaFilesService` 仅上传/列表/删除，prompt 发送尚未接线 attachments（renderer 无附件入 prompt），故缺陷**当前不可达但为潜伏缺陷**。

## 6. E 文件代理

- **E1（已证实）**：缺/非法 `Content-Length` → 411（`u0_http_bridge.py:7858-7862`），不支持 chunked（显式声明）。GUI `EurekaFilesService.ts:262-266` **手工构造 multipart 并显式带 `Content-Length`**（`buildMultipartBody`，`purpose` 在 `file` 前）→ GUI 路径不会触发 411。✅
- **E2（已证实·低）**：客户端断开不取消在途上游请求（urllib 同步阻塞，`:6355`），仅由 180s 超时兜底；断开后写回可能 BrokenPipe（未捕获，但不会污染数据）。属可接受残留。
- **E3（已证实）**：`_ROUTES` = 42（未变，`test_u0_blackbox` 红线保持）；`_BP2_NATIVE_ROUTES` = 15（12+3 files）。✅
- **E4（已证实·中）**：上传 `body = self.rfile.read(length)` 整块驻留内存，上限 100MiB（`:7880`）；并发受桥 worker 容量（24）约束 → 理论峰值 ~2.4GB。无单请求流式/落盘。**建议**：大文件流式转发或降低单请求上限/加并发上传配额。

## 7. F grep 子进程

- **F1（已证实·通过）**：runner 以 `[sys.executable,"-c",_SEARCH_RUNNER]` 固定 argv 启动，payload 经 **stdin JSON** 传入（`:1771-1780`）→ **无命令注入面**；pattern 在子进程 `re.compile`，父进程先 `_search_pattern_too_complex` 预筛 + 硬超时 kill（`:1807-1813/1781-1787`）。
- **F2（已证实·低）**：超时 `proc.kill()` 后 `communicate(timeout=5)` 回收（`:1781-1786`）；runner 为单进程、无子进程 → Windows 无孤儿树。残留：若 kill 后 communicate 仍超时被 `pass`，句柄可能未完全回收（极低）。
- **F3（已证实）**：`_search_is_reparse`（`:1368-1388`，含 Windows junction 判定）覆盖 `_search_iter_files`（grep/glob 遍历，`:1431`）与 `_run_list`（`:2047`）。**单文件 grep 不存在**：`_run_grep` 要求 `base.is_dir()`（`:1830`），文件路径直接 `path_not_allowed` → “单文件 grep 覆盖”N/A（非安全缺陷，属功能边界）。
- **F4（已证实·通过）**：`_glob_match` 非回溯 DP 正确处理 `**`/`*`/`?`/字符类（含 `!` 取反），16 用例与父进程 `_glob_to_regex` **逐一致**（见 §1）。注：存在两套 glob 实现（父校验 `_glob_to_regex` / 子匹配 `_glob_match`），当前一致，建议加一条“两实现对拍”测试防未来漂移。

## 8. G 回归

见 §1。真实数字：**184 passed / 45 passed，0 failed**；与 RESULT.md 自述一致（web_tools 35→40 为测试增长）。**未发现“自述通过实跑失败”**。

## 9. 需修复清单

| # | 位置 | 问题 | 复现 | 建议 | 阻断 |
|---|---|---|---|---|---|
| 1 | `u0_http_bridge.py:6387` ↔ `http_api.py:112/682-685` | 桥附件发 `/prompt_async`，核 `_opencode_prompt_payload` 丢弃 attachments（且不校验） | `_opencode_prompt_payload({...'attachments':[...]})` → 无 attachments（§1 实证） | 桥改发核 `/session/{id}/prompt`（该路由真校验+透传），或 `_opencode_prompt_payload` 保留并校验 attachments；补 E2E 测试（桥→真核→事件含 attachments） | **是（W2b）** |
| 2 | `execution.py:2145` ↔ schema `tool_call_data.arguments` | 事件 arguments 为 string，schema 为 object | `payload.get("arguments")` 为 str（model_runner 累积） | s0601：schema 允许 string 或落账前 json.loads；既有债 | 否（既有） |
| 3 | `u0_http_bridge.py:7880/6355` | 100MiB 整块入内存；断开不取消上游 | 上传大文件观察 RSS；中途断客户端 | 流式转发/降上限/加并发配额；上游请求可取消 | 否（中） |
| 4 | `event_envelope.schema.json` | `message.user.attachments` 未声明（additionalProperties:true 故不阻断） | grep `attachments` schema=0 | s0601 MINOR 按 §4-C2 delta 补声明 | 否 |
| 5 | `public/schema/`（缺） | `/api/files` 无契约 | grep `/api/files` schema=0 | 落内部契约/兼容档，锁 `files_*` 错误码 | 否（低） |

## 10. 通过项

- A1 密钥不入日志/事件/返回体（已证实）。
- B1 初始 URL 仅 http/https；重定向阻断 file://（实测）。
- B3 provider 请求体形态一致；错误处理不 panic。
- C2 事件因 `additionalProperties:true` 仍合法（仅需显式化）。
- D1 双份附件校验一致；D3 `to_dict()` 不污染 SSE、多轮回放结构正确（核 `/prompt` 路径）。
- E1 411 语义正确，GUI 手工 multipart 带 Content-Length；E3 路由计数 42/15 正确。
- F1 无命令注入；F2 无孤儿；F3 junction 覆盖遍历+list；F4 glob DP 正确且两实现一致。
- G 回归 184+45 全绿，与自述一致。
