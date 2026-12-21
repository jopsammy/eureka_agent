# W62B-L2 信号3「工具报错 / 异常栈」只读审计

> 叶：W62B-L2（只读审计）。组级口径 W62-B：四维（可得性 / 读取方式 / 延迟 / 可回放）+ 每条 file:line。三值标注，不宣称闭合。
> 硬约束：只读代码；不起实例/端口；不碰核/桥/Cherry（不重启、不连接）；不改产品码。

## 一、结论总览（信号3）

| 子项 | 可得性（三值） | 说明 |
|---|---|---|
| 工具报错事件 + 错误 message | **已可得** | 实时 SSE `session.next.tool.failed` + 落盘核 DB `part.state.error`（字符串） |
| 拒绝理由 feedback（CorrectedError.feedback） | **已可得** | 核把 feedback 映射为 ToolFailure.message → 落入 `state.error` → 事件 `data.error` |
| 异常栈（stack / traceback） | **不可得 / 当前不可判定（生产链路）** | 生产 U0 无 traceback 采集；核 DB 只落 message 字符串；核 log 有 `stack=` 字段但实测多为 `undefined` |
| 桥结构化错误字段（工具级） | **不可得** | bridge.log 仅 HTTP access INFO 日志，无 tool.failed / 无 error 字段；桥仅对自身 HTTP 端点有结构化 `{error:{code,...}}` |

## 二、四维对照

### ① 可得性
- **工具报错**：现在就能读。实时侧为 SSE 事件；离线侧为核 sqlite `part` 表 `state.status="error"` 的 `state.error` 字符串。
- **拒绝理由**：现在就能读。`CorrectedError.feedback` 在核侧转为 `ToolFailure.message`，最终作为 `state.error` 字符串透出（非独立字段）。
- **异常栈**：生产链路**不可得**。全仓 `modules/模块0_核适配层/` 生产代码 grep `traceback|format_exc|exc_info` 仅命中测试文件；核 `state.error` 只存 message；核 log 的 `stack=` 字段实测多为 `undefined`。
- 依据：sse_mapper.py:98-105（归一化只留 name/message）、u0_kernel_adapter.py:2996（error=state.error）、opencode processor.ts:195-208（error: errorMessage(error) 字符串）、tui util/error.ts:125（errorMessage 只返 message）。

### ② 读取方式（事件名 / 字段 / 文件 / API）
- **实时事件**：SSE `session.next.tool.failed`；载荷 `data.error`（字符串，或 durable 路径下的 error_code/detail）、`data.tool`、`data.input`、`data.callID`、`data.partID`、`data.messageID`。
  - adapter 路径：u0_kernel_adapter.py:2991-2997 → `_mk_mapped_event`（u0_kernel_adapter.py:2788-2790）。
  - durable 路径：u0_http_bridge.py:3442-3460（`tool.result` ok!=true → `session.next.tool.failed`，带 `error` + `result`）。
  - Cherry 文本流：sse_mapper.py:156-161 映射为 TextStreamPart `tool-error` `{toolCallId, error:{name,message}}`。
- **落盘（核 sqlite，只读）**：`%USERPROFILE%\.local\share\opencode\opencode-dev.db` → `part` 表（列 `id,message_id,session_id,time_created,time_updated,data`），`data` JSON 内 `type=tool / state.status=error / state.error=<message>`。
- **桥自身日志**：`modules/模块0_核适配层/data/logs/bridge.log`（+ 轮转 .1~.5）——仅 HTTP access INFO 行，无工具错误结构化字段。
- **桥 HTTP 端点错误**（非工具错误）：结构化 `{"error":{"code","message"/"detail"}}`（u0_http_bridge.py:1016-1054）。
- **核日志**：`%USERPROFILE%\.local\share\opencode\log\opencode.log`（logfmt）——含 `level=ERROR ... error=... stack=...`、`message=failed ref=err_xxx error="..."`；工具级可恢复失败一般不入 ERROR（属模型自纠正常路）。

### ③ 延迟
- 实时：SSE 事件即时推送（毫秒级）。
- 落盘：核会话写入时即写 DB `part`（准实时），读取为事后查询（batch）。
- bridge.log / opencode.log：实时 append。

### ④ 可回放性（离线重放）
- **部分可回放（是）**：`tool.failed` 事件语义与 error message 可从核 DB `part` 表离线重建与检索（字符串级）。
- **不可逐帧重放**：桥不记录 SSE 原始帧（bridge.log 实测 0 条 `session.next`），无法从 U0 侧回放事件流；只能靠核 DB 重建。
- **异常栈不可回放（否）**：无 stack/traceback 落盘。

## 三、file:line 证据列表（真实，已核对）

| # | 位置 | 证据 |
|---|---|---|
| 1 | `modules/模块0_核适配层/sse_mapper.py:156-161` | `_map_tool_failed` → `tool-error` `{toolCallId, error}` |
| 2 | `modules/模块0_核适配层/sse_mapper.py:98-105` | `_normalize_error` 只产 `{name,message}`，无 stack |
| 3 | `modules/模块0_核适配层/u0_kernel_adapter.py:2991-2997` | part `state.status=="error"` → `session.next.tool.failed`，`base["error"]=state.get("error")` |
| 4 | `modules/模块0_核适配层/u0_kernel_adapter.py:2788-2790` | `_mk_mapped_event` 组装 `{id,type,data}` |
| 5 | `modules/模块0_核适配层/u0_http_bridge.py:3439-3460` | durable `tool.result`（`ok is not True`）→ `session.next.tool.failed`，`error=error_code|detail|"tool_result_not_ok"` |
| 6 | `modules/模块0_核适配层/u0_http_bridge.py:3377-3383` | `_error_detail` 取 `content.detail/content.error` 字符串 |
| 7 | `modules/模块0_核适配层/u0_http_bridge.py:1016-1054` | 桥自身端点结构化错误 `{error:{code,message/detail}}`（非工具错误） |
| 8 | `modules/模块0_核适配层/exceptions.py:1-56` | 5 类异常仅承载语义，无 traceback/日志 |
| 9 | `modules/模块0_核适配层/f34_hang_guard.py:777-778` | `tool.failed` 仅作 "tool-settled"（活动收敛），**丢弃** error 载荷 |
| 10 | `opencode/packages/core/src/tool/edit.ts:114-119` | `CorrectedError` → `ToolFailure({message: error.feedback})` |
| 11 | `opencode/packages/core/src/tool/write.ts:90-92` | 同上（write） |
| 12 | `opencode/packages/llm/src/schema/errors.ts:203-207` | `ToolFailure{message, error?, metadata?}` |
| 13 | `opencode/packages/opencode/src/session/processor.ts:195-208` | `state.error = errorMessage(error)`（字符串，非对象/栈） |
| 14 | `opencode/packages/tui/src/util/error.ts:125` | `errorMessage()` 返回 message/name/data.message 字符串，无 stack |

**实测样本（非源文件，只读抽样）**
- `bridge.log`：36930 行**全部 [INFO]**；`tool.failed`=0、`error`(ci)=0、`session.next`=0。
- `opencode.log`：含 `level=ERROR ... error=Aborted stack=undefined`、`message=failed ref=err_xxx error="..."`（进程级/模型错误；工具级可恢复失败未见 ERROR 行）。
- `opencode-dev.db` `part` 表：`state.status="error"` 共 6247 行可读；含 `deny` 129 行、含 `permission` 125 行、含 `governance_submit` 22 行；样本首行 `state.error="File not found: ..."`（纯字符串）。

## 四、缺失埋点（文件级 + 字段级 + 估算工作量）

| 维度 | 缺失点 | 估算 |
|---|---|---|
| 文件级 | `u0_kernel_adapter.py:_map_tool_part`（error 分支）依赖核 `state.error` 字符串，无二次结构化/栈落盘 | 小（~0.5 天）|
| 文件级 | `u0_http_bridge.py:_DurableToolMapper.map` 仅取 error_code/detail/result，无 stack；桥不记录 tool.failed | 小–中（~1 天）|
| 文件级 | `bridge.log` 日志器：无工具事件/错误分级独立通道，仅 access log | 中（~1–2 天，加专用 log channel + 轮转）|
| 字段级 | `data.error` 为自由字符串，两条路径形状不一致（sse_mapper 归一 `{name,message}`；adapter/bridge 不归一）→ 无统一 error schema | 中（需契约变更 s0601）|
| 字段级 | 全链路无 `stack`/`traceback` 字段（需核侧先透出 defect cause，U0 才能采集） | 中–大（跨核契约）|
| 文件级 | `u0_governance_consumer.py` 完全不消费 `tool.failed`（0 匹配），治理侧对工具错误无观测 | 按需 |

## 五、风险备注（一行）
工具错误"可读但栈不可回放"：message/拒绝理由在实时事件与核 DB 均可获得，但异常栈在生产 U0 链路缺失（核只给 message；核 log `stack=` 实测多 `undefined`），崩溃类根因取证存在盲区。

## 六、回退点 / 未闭合
- 未推进产品化验证（只读审计）；行号均取自本机当前工作树快照，后续代码变更需重核。
- 未执行任何实例/端口/核/桥操作。
