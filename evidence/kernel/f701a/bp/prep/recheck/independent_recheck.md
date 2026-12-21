# BP prep · 独立盲复核原始结论（转录）

> **复核叶**：`general`（只读；未写文件）
> **`task_id`（逐字）**：`ses_e219c3044ffe3umMFSuM67CbZk`（两轮续接，同一会话）
> **口径**：不采信被复核方给出的行号/结论；自行检索定位；每条须附"自己的 file:line + 命令/读取证据"；缺证据 → `UNDETERMINED`
> **时间墙**：case ≤120s / step ≤30s / stall 30s；无子进程；只读
> **转录纪律**：以下为复核叶回复内容的**要点转录**（去格式、保留结论与关键片段），非二次解释。

## 第一轮（C1–C22）

| C# | 结论 | 复核叶自报位置 | 关键片段 |
|---|---|---|---|
| C1 | SUPPORTED | `u0_kernel_adapter.py:2365-2374` | `{"sessionID":...,"status":"idle"}` |
| C2 | SUPPORTED | `:2098-2100`；调用点 2128/2140/2154/2179/2224/2286/2329/2369 | `{"id":src.get("id"),"type":etype,"data":data}`；≥8 处 |
| C3 | SUPPORTED | grep `session\.terminal` → 0 | 无命中 |
| C4 | **PARTIAL** | `u0_http_bridge.py:3097`（status）；`:3110-3111`（`/api/madoka/state`） | 存在 madoka/state，非 session-state |
| C5 | SUPPORTED | `U0_kernel_adapter.pyi:152-300` | 13 个 `async def`，无 state/terminal/active |
| C6 | SUPPORTED | `u0_kernel_adapter.py:2021-2044` | 仅聚合 `data:`；注释明写忽略 event/id/retry |
| C7 | SUPPORTED | `u0_http_bridge.py:1920`、`:4800`、`:4825` | 三处均 `"data: "+json+"\n\n"` |
| C8 | SUPPORTED | `:4597` | 只取 `query.session_id`；after_seq/Last-Event-ID=0 |
| C9 | SUPPORTED | `GlobalEventStream.ts:235` | `fetch(url,{signal})` 无 headers |
| C10 | SUPPORTED | `EurekaAgentService.ts:3008-3025` | 仅 `line.startsWith('data:')` |
| C11 | SUPPORTED | `u0_kernel_adapter.py:1691` | `fetch_session_messages(session_id: str)` |
| C12 | SUPPORTED | `u0_http_bridge.py:4077-4091`、`:2972-2973` | `params["sid"]`；`_MESSAGE_CACHE_TTL=5.0` |
| C13 | SUPPORTED | `u0_kernel_adapter.py:1782-1804` | `GET /session/status`；`type!="idle"` |
| C14 | SUPPORTED | `:1253-1256 / 1320-1323 / 1352-1355`（helper `:916-929`） | 网络前 raise `EUREKA_CAPABILITY_MISSING` |
| C15 | SUPPORTED | `u0_http_bridge.py:1969-1974`、`:1982-2009` | 仅 2 个 delta；`_DroppingQueue` |
| C16 | SUPPORTED | `EurekaAgentService.ts:2341-2356` | 四条件全中（含 sessionID 校验） |
| C17 | SUPPORTED | `terminal_event.schema.json`（JSON 解析） | object、`addProps=false`、required=27、无 `appended_at_ms` |
| C18 | SUPPORTED | `session_state_view.schema.json` | required=18；无 title/parentID/active_message_id |
| C19 | SUPPORTED | `terminal_view.schema.json` | required=22 |
| C20 | SUPPORTED | grep `EUREKA_BRIDGE_SEMANTICS` → 0 | 无命中 |
| C21 | SUPPORTED | `u0_kernel_adapter.py:1393`、`:1402-1425` | confirmedAt→abort_response；else 轮询 |
| C22 | SUPPORTED | `f34_hang_guard.py:110-124` | 含 `session.status`/`session.idle` |

**复核叶保留意见**：① C4 措辞（已修）；② 「扁平对象」属结构解释（已改为机械可证表述）；③ C10 仅抽样 `agents/` 目录，未穷举 cherry 全部 SSE 解码入口（已在 `legacy_consumers.md §四` 标 `未穷举`）。

## 第二轮（N1–N2，children）

| N# | 结论 | 复核叶自报位置 | 关键片段 |
|---|---|---|---|
| N1 | SUPPORTED | `EurekaAgentService.ts:7263-7273`；基址 `:8750` | `/session/{id}/children`，非 `/api`；失败上抛 |
| N2 | SUPPORTED | `:7276-7298`、`:7261`、`:8869`、`:7318-7323` | 全表 parentID → BFS；`KERNEL_CHILDREN_MAX_NODES=5000`；导出函数 |

**复核叶纠正（重要）**：`KERNEL_CHILDREN_MAX_NODES=5000` **只用于直连 `/children` 的 BFS**（`:7306`）；`kernelTreeDescendantsViaFullList` 的回退 BFS（`:7288`）**未**使用该常量（仅 `seen` 环保护）。→ 已在 `legacy_consumers.md C-07b` 与 `v3_decision_materials.md F-5` 更正。

## 复核叶自检

- 检索：Grep（`_mk_mapped_event|session\.idle|session\.terminal|EUREKA_BRIDGE_SEMANTICS|async def|_ROUTES|api/session|DELTA_EVENT_TYPES|NON_ACTIVITY_EVENT_TYPES|isTurnComplete|decodeSubagentSseFrame|Last-Event-ID|/api/event|after_seq`）；Read（`u0_kernel_adapter.py` 多段、`u0_http_bridge.py` 多段、`f34_hang_guard.py`、`EurekaAgentService.ts` 多段、`GlobalEventStream.ts`）；Python `json.load` 统计三 schema required 与 `additionalProperties`；Python 定位帧写出所属 def 与 `after_seq`/`Last-Event-ID` 计数。
- 声明：**无结论缺证据**；C4 的不一致本身即证据化差异，非 `UNDETERMINED`。

## 本文件的效力

- 本文件是**复核结论转录**，不是新的判据；三值与残余以 `mapping_inventory.md §十一` / `checklist.md §十四` 为准。
- **不覆盖**：运行期行为、处置选择正确性、兼容是否真不破。
