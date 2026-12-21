# f42 7B-2 · 桥会话列表/catalogue 补丁草案（BRIDGE_PATCH_PROPOSAL）

> 角色：f42 支线 **7B-2 叶**（只读 + 文档产出）。
> 写面：仅 `test_reports/f42/wiring/**`；**未改任何代码**，未启停进程，未打印密钥。
> 目标文件：`modules/模块0_核适配层/u0_http_bridge.py`（**owner = U0 / F702**）。
> 本文件是**可评审补丁草案**，不是已落地实现；落地须 U0/F702 ack 后由 owner 执行。
> 快照口径：工作区当前文件（本仓无可用 git revision），行号 = 本次只读时的行号，落地后请按锚点重定位。

---

## 零、结论先行

| # | 项 | 结论 | 建议 |
|---|---|---|---|
| P1 | `GET /api/session` 代理核 `GET /session` | **成立，应做**。桥当前无此路由（实测 404），核 `http_api.py:690-707` 有且返回 `{sessions,next_cursor}`，TUI `client.rs:406-441` 已能解析 `{"data":{"sessions":[...]}}` | 追加到 `_BP2_NATIVE_ROUTES` 尾部；`_ROUTES` 42/17 冻结不动 |
| P2 | `GET /api/catalogue/{models,providers,agents}` | **部分不成立**。桥/核 HTTP 面均无源；唯一真实源是 prokaryon 私有文件 `contracts/provider_contract.json` | **v1 不建议落**（跨模块私有文件耦合 + 脱敏面）；如人类坚持，走核侧端点或 `public/` 契约，不由桥直接读盘 |
| P3 | `GET /api/session/{sid}/message?cursor=` | **基本已满足，但存在静默丢弃缺陷**。核用 `after_seq` 而非 `cursor`；桥 native 路径已透传 `after_seq/limit`；只有 `cursor=` **单独出现时**会落入 legacy 全量数组并**静默忽略游标** | 加 `cursor` 别名或显式 400；TUI 已用 `after_seq`（`client.rs:541-543`），不依赖 `cursor` |

**一句话**：只做 P1 + P3 的小修；P2 退回人类/核侧决策。P1 最小 diff ≈ 3 行路由 + ~55 行 handler + ~30 行 helper。

---

## 一、只读证据（file:line）

| 证据 | 位置 | 说明 |
|---|---|---|
| 桥路由冻结表 | `u0_http_bridge.py:5986-6099` | `_ROUTES` 42 条；前 17 条逐字冻结（`test_u0_blackbox.py:142-149`） |
| 桥 add-only 表 | `u0_http_bridge.py:6110-6127` | `_BP2_NATIVE_ROUTES` 当前 **11** 条；尾行 6126 `/api/hsg/pending`，6127 `]` |
| 桥当前无 list | `u0_http_bridge.py:5987` | `_ROUTES` 只有 `POST /api/session`；无 `GET /api/session` |
| 旧注释与现状冲突 | `u0_http_bridge.py:6109` | 注释写「list 直连核（U0 消费者使用）」，但 TUI 只认 bridge base（`client.rs:209-211`）→ 404 |
| 分发器 | `u0_http_bridge.py:6327-6358` | `_ROUTES + _BP2_NATIVE_ROUTES` 顺序匹配；方法过滤；命中后 `touch_unit("U0")` |
| 成功信封 | `u0_http_bridge.py:6301-6308` | `_send_success(result)` → `{"data": result}` |
| 错误映射 | `u0_http_bridge.py:4216-4250` | `KernelTimeoutError→504`、`KernelShapeError→502`、`KernelConnectionError→503`（404 特判→404） |
| 核状态解析 | `u0_http_bridge.py:3671-3679` | `_kernel_status_from_exc()` 从异常 message 解析上游 HTTP 码 |
| 同类 handler A | `u0_http_bridge.py:7186-7239` | `/state`：`_run_async` + `_bp2_map_upstream_error` + 形状校验 + `_send_success` |
| 同类 handler B | `u0_http_bridge.py:7241-7275` | `/active`：`_coalesced_read` + 形状校验 + 派生对象 |
| 同类 handler C | `u0_http_bridge.py:7277-7311` | `/children`：上游 404/503/504 区分；截断不伪装不存在 |
| 同类 handler D | `u0_http_bridge.py:7313-7363` | native message：`after_seq/limit` 透传 + 契约校验 |
| 核列表实现 | `模块i_EurekaProkaryon/session/http_api.py:690-707` | `GET /session` → `list_sessions(cursor,limit,state[,start])` |
| 核列表形状 | `session/execution.py:2256-2283`、`session/router.py:1307-1332` | `{sessions, next_cursor}`；`limit 1..200`；`cursor = "<created_at_ms>:<session_id>"` |
| 核行字段 | `session/execution.py:384-401`、`session/router.py:181-195` | `session_id,state,version,seq,created_at_ms,updated_at_ms,agent,executor_shard_id,terminal_reason,title,parentID,metadata,run_start_seq` |
| 核消息实现 | `session/http_api.py:684-689`、`session_execution.py:2325-2339` | `after_seq` + `limit`；`next_cursor = str(seq)` |
| 上游 404 语义 | `session/http_api.py:722` | 未知路径 → `ExecutionError("EUREKA_SESSION_NOT_FOUND")` → HTTP 404 |
| 鉴权惯例 | `u0_http_bridge.py:6584-6600,6720-6735,7927-7942` | **仅写面**校验 `X-Eureka-Mode-Token`；GET 读面默认不校验 |
| 桥绑定 | `u0_http_bridge.py:3202,3933` | 默认 `127.0.0.1`；无新外部监听面 |
| TUI 解析 | `模块16_TUI终端面/src/bridge/client.rs:406-441` | 接受 `{"data":[...]}`/`{"data":{"sessions":[...]}}`/裸 `{"sessions":[...]}`；读 `id|sessionID|session_id`、`title`、`parentID` |
| TUI 消息分页 | `client.rs:535-543` | 真实发 `?after_seq=<cursor>&limit=100`，不发 `cursor` |
| 桥 message 分派 | `u0_http_bridge.py:7139-7142` | 仅 `after_seq`/`limit` 进 native；`cursor` 单独出现会走 legacy |
| 路由计数测试 | `test_u0_blackbox.py:142-149`；`test_u0_gb2_endpoints.py:371`；`test_f37_w1_snapshot.py:62-63,532-551` | `_ROUTES==42` 冻结；BP2 计数测试 **已陈旧（断言 8，实际 11）**；f37 只做成员断言 |

---

## 二、P1：`GET /api/session`（建议实施）

### 2.1 精确插入点

**(a) 路由**：`u0_http_bridge.py` 当前 6126 行 `/api/hsg/pending` 之后、6127 行 `]` 之前插入 3 行：

```python
        # f42 P1（2026-11-27，owner=U0/F702）：会话列表只读代理——核 GET /session 透传。
        # add-only；`_ROUTES` 42/17 冻结表不动（test_u0_blackbox 红线）。
        (re.compile(r"^/api/session$"), "GET", "_handle_session_list"),
```

插入后相邻行（行号 +3）：

```
6127:        # f42 P1（2026-11-27，owner=U0/F702）：会话列表只读代理——核 GET /session 透传。
6128:        # add-only；`_ROUTES` 42/17 冻结表不动（test_u0_blackbox 红线）。
6129:        (re.compile(r"^/api/session$"), "GET", "_handle_session_list"),
6130:    ]
```

> 不落在 `_ROUTES`：`test_u0_blackbox.py:147-149` 逐字冻结前 17 条并要求总数 42；新路由进 `_ROUTES` 必红。

**(b) handler**：当前 `_handle_native_active_sessions` 结束于 7275 行 `})`，`_handle_session_children` 起于 7277 行。在两者之间（7276 空行处）插入。该位置与 `/session/active`、`/children` 同簇，便于阅读；**不影响路由匹配**（匹配只看表）。

### 2.2 处理函数伪代码（与现有 handler 风格对齐）

```python
_SESSION_LIST_LIMIT_MAX = 200          # 与核 list_sessions 上限一致（execution.py:2260）

def _session_list_problem(body: Any) -> Optional[str]:
    """消费方最小不变量；只校验不修正。形状漂移 -> 502，不得投影成空表。"""
    if not isinstance(body, dict):
        return "上游 /session 响应非 object"
    sessions = body.get("sessions")
    if not isinstance(sessions, list):
        return "sessions 非数组（prokaryon 方言应为 {sessions,next_cursor}）"
    for i, row in enumerate(sessions):
        if not isinstance(row, dict):
            return f"sessions[{i}] 非 object"
        sid = row.get("session_id") or row.get("id")
        if not isinstance(sid, str) or not sid:
            return f"sessions[{i}] 缺 session_id"
        for key in ("title", "parentID"):
            value = row.get(key)
            if value is not None and not isinstance(value, str):
                return f"sessions[{i}].{key} 非 string/null"
        for key in ("created_at_ms", "updated_at_ms"):
            value = row.get(key)
            if not isinstance(value, int) or isinstance(value, bool):
                return f"sessions[{i}].{key} 非整数"
    next_cursor = body.get("next_cursor")
    if next_cursor is not None and not isinstance(next_cursor, str):
        return "next_cursor 非 string/null"
    return None


def _session_list_row(row: dict) -> dict:
    """最小映射：只出 TUI 需要的字段；**丢弃 metadata / executor_shard_id 等**。"""
    sid = row.get("session_id") or row.get("id")
    return {
        "id": sid,                    # TUI 首选键
        "session_id": sid,            # 核原生名，保留以免二次映射
        "title": row.get("title"),    # 缺失 = None，不伪造空串
        "parentID": row.get("parentID"),
        "created_at": int(row["created_at_ms"]),   # epoch-ms（与核同值）
        "updated_at": int(row["updated_at_ms"]),   # epoch-ms
        "state": row.get("state"),
        "agent": row.get("agent"),
        # 明确不输出：metadata / executor_shard_id / version / seq / terminal_reason / run_start_seq
    }


def _handle_session_list(self, params: dict) -> None:
    """GET /api/session -> 核 GET /session 只读代理（f42 P1，add-only）。

    - 透传 cursor/limit/state/start；缺省 limit=200；
    - 空列表 = 200 + data.sessions=[]（核确认空）；不得用空表冒充核故障；
    - 核不可达 503 / 超时 504 / 形状漂移 502 / 核未实现该路由（404）-> 501；
    - 只读；不新增鉴权面（与既有 GET 读面一致；桥默认 127.0.0.1）。
    """
    query = params.get("_query") or {}
    try:
        limit = _bp2_int_query(query, "limit", _SESSION_LIST_LIMIT_MAX)
        start = _bp2_opt_int_query(query, "start", None)   # 若 owner 已有该 helper；否则内联解析
    except ValueError as exc:
        self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
        return
    if limit < 1 or limit > _SESSION_LIST_LIMIT_MAX:
        self._send_json(400, _bp2_error(
            "EUREKA_BAD_REQUEST", f"limit 必须在 1..{_SESSION_LIST_LIMIT_MAX}"))
        return
    cursor = query.get("cursor") or None
    state = query.get("state") or None

    async def _run() -> dict:
        params_upstream: dict = {"limit": int(limit)}
        if cursor:
            params_upstream["cursor"] = cursor
        if state:
            params_upstream["state"] = state
        if start is not None:
            params_upstream["start"] = int(start)
        return await _kernel_cfg._request_json("GET", "/session", params=params_upstream)

    try:
        body = _run_async(_run())
    except Exception as exc:  # noqa: BLE001 —— 桥接边界统一映射
        # 列表端点的 404 只可能是「核未实现该路由」，不是「无会话」（无会话=200 []）。
        if _kernel_status_from_exc(exc) == 404:
            self._send_json(501, _bp2_error(
                "BRIDGE_UPSTREAM_UNSUPPORTED",
                "核未实现 GET /session（上游 404）；不以空列表冒充"))
            return
        status_code, payload = _bp2_map_upstream_error(exc)
        self._send_json(status_code, payload)
        return
    problem = _session_list_problem(body)
    if problem:
        self._send_json(502, _bp2_error("BRIDGE_PROTOCOL_MISMATCH", problem))
        return
    self._send_success({
        "sessions": [_session_list_row(row) for row in body["sessions"]],
        "next_cursor": body.get("next_cursor"),
        "source": "kernel:/session",
    })
```

> `_bp2_opt_int_query` 目前**不存在**（只有 `_bp2_int_query`）。owner 可：①新增一个 8 行 helper；②或在本 handler 内联 `start` 解析并在非法时 400。不要复用 `_bp2_int_query(default=None)`（会把 `None` 送进 `int()`）。

### 2.3 数据映射（核 → 桥）

| 桥字段 | 来源（核） | 类型 | 说明 |
|---|---|---|---|
| `id` / `session_id` | `session_id` | string | 同值双键，兼容 TUI 与核原生消费者 |
| `title` | `title` | string/null | 直通；不把 null 改写成 `""` |
| `parentID` | `parentID` | string/null | 直通；TUI 用它建树 |
| `created_at` | `created_at_ms` | int (epoch-ms) | 同值改名；不转 ISO（精度/时区不丢） |
| `updated_at` | `updated_at_ms` | int (epoch-ms) | 同上 |
| `state` | `state` | string | `idle/busy/terminal`，TUI 可选展示 |
| `agent` | `agent` | string | 只读展示 |
| **不输出** | `metadata` | — | 可能含目录/锚点等内部信息；最小面原则丢弃 |
| **不输出** | `executor_shard_id/version/seq/terminal_reason/run_start_seq` | — | 当前无消费者 |

> **字段命名是 owner 决策点（Q1）**：任务书写 `created_at/updated_at`；若 owner 偏好核原生 `created_at_ms/updated_at_ms`，只改 `_session_list_row` 两个键即可，路由与 handler 不变。

### 2.4 空列表与分页

- **空列表**：核返回 `{"sessions": [], "next_cursor": null}` → 桥 `200 {"data":{"sessions":[],"next_cursor":null,"source":"kernel:/session"}}`。
  - 这是**核确认空**，不是伪造。
  - 任务书写的「空列表 200 `[]`」若指 `data == []`，**不建议**：会丢掉 `next_cursor` 与 `source`，且与桥统一 `{"data": ...}` 信封不一致。建议口径 = `data.sessions == []`。
- **分页**：核 `limit ≤ 200`，游标为 `"<created_at_ms>:<session_id>"`。
  - **V1（推荐最小）**：单页透传，缺省 `limit=200`，返回 `next_cursor`。TUI 当前**不分页**（`client.rs:209-211` 只取一页），因此只能看到最新 ≤200 条；>200 时由 TUI 后续补分页（属 7B-1 / TUI 侧，不在本补丁）。
  - **V1b（若 TUI 明确不做分页）**：本 handler 有界自动翻页（`limit=200`，最多 5 页 / 1000 条，参照 `u0_gb2_endpoints.fetch_children:888-915`），返回 `truncated=true`。代价：单次请求最多 5 次核读；**须配微合流/低频轮询**，否则放大核负载。
  - **不做**：无界翻页 / 一次拉全库。

### 2.5 错误语义

| 场景 | 建议状态 / code | 依据 / 备注 |
|---|---|---|
| 正常（含空表） | `200`，`data.sessions=[]` | 核确认空 |
| 参数非法（limit/state/cursor/start） | `400 EUREKA_BAD_REQUEST` | 与既有 `_bp2_int_query` 一致；也可让核 400 原样映射 |
| 核不可达（连接失败/重锚失败） | `503 BRIDGE_UPSTREAM_UNAVAILABLE` | **既有惯例**（`_bp2_map_upstream_error:4244-4247`）。任务书写的 502 **与现有映射不一致**，见 §八 |
| 核超时 | `504 BRIDGE_UPSTREAM_TIMEOUT` | `:4240-4241` |
| 核 5xx | `503 EUREKA_NOT_READY/BRIDGE_UPSTREAM_UNAVAILABLE` | `:4244-4247` |
| 响应形状漂移 | `502 BRIDGE_PROTOCOL_MISMATCH` | `:4242-4243`，绝不投影成空 |
| 核未实现 `GET /session`（404） | `501 BRIDGE_UPSTREAM_UNSUPPORTED` | **列表 404 不能当「无会话」**；需在通用映射前特判 |
| 核 404（其他含义） | 同 501 | 列表端点无「单会话不存在」语义 |

### 2.6 只读 / 鉴权

- 桥默认绑定 `127.0.0.1`（`u0_http_bridge.py:3202`），**不新增监听地址/端口**。
- 现有 GET 读面（`/session/state`、`/children`、`/message`、`/active`）**均不校验** `X-Eureka-Mode-Token`；令牌仅用于写面（mode/madoka/u6 signal）。
- 因此 P1 **沿用 GET 读面惯例：不加令牌**。理由：TUI 当前无令牌管线（`client.rs` 无 token 读取），加门会直接打断消费方，且不改变本地信任边界。
- 若人类认为「会话标题」属敏感面，需：①桥 handler 校验 `X-Eureka-Mode-Token`；②TUI 增加令牌读取/注入；③写清威胁模型。**这是新增面，不在本补丁默认范围**（Q1 附带确认）。

### 2.7 行数估计与风险

- 路由：**3 行**。
- helper（`_session_list_problem` + `_session_list_row`）：**约 30-40 行**。
- handler：**约 45-60 行**（含 docstring）。
- 合计 **约 80-105 行**（若 owner 已有 opt-int helper，可减 8-10 行）。
- 风险：中低。主要风险是**分页语义**（TUI 不分页导致只看到前 200）与**字段命名**（owner 决策），不是实现难度。

---

## 三、P2：catalogue 端点（**草案，不建议 v1 落**）

### 3.1 事实与阻塞点

- 桥与 prokaryon HTTP 面**均无** `models/agents/providers` 枚举端点：prokaryon 仅 `/settings`、`/telemetry`（`http_api.py:594-602`），未知路径 404（`:722`）。
- 唯一真实源是 prokaryon 私有契约文件：`kernel_guardian.py:101-102` 默认 `modules/模块i_EurekaProkaryon/contracts/provider_contract.json`；形状 `providers.<name>.{base_url, api_key_env, models}`（`model_runner.py:304-318`）。
- 该文件**不是** `public/` 契约；桥直接读盘 = **跨模块私有文件耦合**（违反 `AGENTS.md §3.2 / rules-4` 的模块边界精神），且与 provider 部署路径强耦合。

### 3.2 若人类坚持（仅给 owner 的安全变体，非推荐）

- 数据源：`EUREKA_PROVIDER_CONTRACT`（env，缺省同 `kernel_guardian` 默认路径）；只读、不缓存、失败 → `503 BRIDGE_UPSTREAM_UNAVAILABLE`（不返回半截）。
- 输出**严格 allowlist**：
  - `/api/catalogue/providers` → `[{"id": <provider>, "models": ["<ref-model>", ...]}]`
  - `/api/catalogue/models` → 扁平 `[{"provider": <p>, "id": <ref-model>, "default": <bool>}]`（default 由 `EUREKA_KERNEL_DEFAULT_MODEL` 或配置比对；无法确定则 `false`）
  - `/api/catalogue/agents` → **不提供**；无可靠源（`.opencode/opencode.json` 是开发侧配置，不是运行时真相，跨 dev/product 边界）。
- **绝对禁止出现在响应中**：`api_key`、`api_key_env`、`base_url`、任何 env 值、任何文件原文。
- 若响应需要「默认模型」，只能读 `EUREKA_KERNEL_DEFAULT_MODEL`（已存在于 `u0_kernel_adapter.py:236-250`），不读密钥。
- 行数：3 路由 + 1 handler + 读盘/脱敏 ≈ **75-110 行**。

### 3.3 结论

- **v1 不做**。更干净的三条路：① prokaryon 提供 `/catalogue` 端点（核侧，走公共契约）；② `public/schema/` 定义 catalogue 契约后由核投影；③ TUI 显式静态试用表（`WIRING_GAPS.md` 选项 (b)，需标注 trial）。
- 桥直接读私有契约文件是**最差选项**：边界、路径、脱敏三处都欠债。

---

## 四、P3：message 游标（小修）

### 4.1 现状

- 核：`GET /session/{id}/message?after_seq&limit`（`http_api.py:684-689`）；`next_cursor = str(last_seq)`（`execution.py:2334`）。
- 桥 native：`_handle_native_session_messages`（`:7313-7363`）已正确透传 `after_seq/limit` 并校验严格递增。
- 桥分派：`_handle_fetch_session_messages` **只在 `after_seq` 或 `limit` 出现时**转 native（`:7139-7142`）。
- **缺陷**：`GET /api/session/{sid}/message?cursor=<seq>` 单独出现时，走 legacy 路径，**静默忽略 cursor 并返回全量历史数组**（`fetch_session_messages` / compat 投影）。这既是语义错误，也是无界 payload 风险。
- TUI 实际用 `after_seq`（`client.rs:541-543`），所以 P3 对当前 TUI **非必需**；但对外契约存在静默丢弃缺陷。

### 4.2 建议补丁（二选一）

**方案 A（推荐，兼容）**：把 `cursor` 当 `after_seq` 的别名。

```python
# _handle_fetch_session_messages（:7139）
query = params.get("_query") or {}
if "after_seq" in query or "limit" in query or "cursor" in query:
    self._handle_native_session_messages(params)
    return

# _handle_native_session_messages（:7321-7327 之间）
raw_cursor = query.get("cursor")
if raw_cursor is not None:
    try:
        cursor_seq = int(raw_cursor)
    except (TypeError, ValueError):
        self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", "cursor 必须是整数 seq"))
        return
    if "after_seq" in query and _bp2_int_query(query, "after_seq", -1) != cursor_seq:
        self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", "cursor 与 after_seq 冲突"))
        return
    after_seq = cursor_seq
else:
    after_seq = _bp2_int_query(query, "after_seq", -1)
```

**方案 B（最小，拒绝歧义）**：`cursor` 出现且无 `after_seq` → `400 EUREKA_BAD_REQUEST`（明确告知用 `after_seq`）。不改 `next_cursor` 语义。

### 4.3 行数与风险

- 方案 A：**约 12-18 行**；风险低（仅放宽入口 + 参数归一）。
- 方案 B：**约 5-8 行**；风险最低，但对「cursor 派」调用方不友好。
- 不做的后果：`cursor=` 请求会返回**全量历史**（大 payload），且调用方以为分页成功。

---

## 五、测试点（通道 A；`test_u0_*` 风格 + 红先证）

> 正式执行/复跑/取证一律经 `test_reports/_harness/test_entry_adapter.py`（`AGENTS.md §4.13` / `rules-MDLT §二`）；直跑 pytest 不构成正式证据。下面给出测试设计，执行时由 7C/owner 套适配器。

### 5.1 新增文件建议

`modules/模块0_核适配层/test_u0_session_list.py`（unittest 风格，复用 `test_u0_gb2_endpoints.py:48-98` 的 mock 核 / 启动器写法）。

### 5.2 用例清单与红先证

| # | 用例 | 断言 | 红先证（实现前） |
|---|---|---|---|
| T1 | `GET /api/session` 正常 | 200；`data.sessions` 数组；行含 `id/session_id/title/parentID/created_at/updated_at/state/agent` | 当前 404 → RED；实现后 GREEN |
| T2 | 空表不伪造 | mock `{"sessions":[],"next_cursor":null}` → 200；`data.sessions == []`；`source=="kernel:/session"` | 断言 200 在实现前失败；实现后必须**仍为 200**，不得 502 或 404 |
| T3 | 形状漂移 | mock `{"sessions":"x"}` → **502** `BRIDGE_PROTOCOL_MISMATCH`，不得 200 空表 | 若实现漏掉 `_session_list_problem`，此用例得 200/500 → RED；补 guard 后 GREEN（证明 guard 非恒真） |
| T4 | 上游 500 | mock 500 → **503** `BRIDGE_UPSTREAM_UNAVAILABLE` | 实现后断言；若误映射 502 → RED |
| T5 | 上游 404（未实现） | mock 404 → **501** `BRIDGE_UPSTREAM_UNSUPPORTED`（**不是** 404/200 []） | 关键反例：删除 404 特判则得 404 → RED，证明特判有效 |
| T6 | 超时 | monkeypatch `_kernel_cfg._request_json` 抛 `KernelTimeoutError` → **504** | 实现后断言 |
| T7 | limit 边界 | `limit=0` / `limit=201` → 400；`limit=200` 透传 mock 收到的 `params["limit"]==200` | 断言 mock 调用参数 |
| T8 | cursor/state/start 透传 | mock 记录 `self.path`；断言 query 原样到达上游 | 断言 mock `calls[-1]["path"]` |
| T9 | 不泄漏 | 响应 JSON 不含 `metadata`/`api_key`/`api_key_env`/`base_url`/`OPENAI` | 字符串包含断言 |
| T10 | 路由冻结 | `_ROUTES` 仍 42 且前 17 逐字不变；`_BP2_NATIVE_ROUTES` 含 `/api/session$` | 落地后回归；owner 同步 `test_u0_gb2_endpoints.py:371` 的陈旧计数 |
| T11 | 空列表 ≠ 核故障 | mock 抛 `KernelConnectionError` → 503，且响应**不是** `{"sessions":[]}` | 反例断言 |
| T12 | （P3）cursor 不再静默丢弃 | `?cursor=0` → native 路径（mock 收到 `after_seq=0`）或 400；**不得**走 legacy 全量 | 当前实现走 legacy → RED；修后 GREEN |

### 5.3 红先证写法（两跑制）

1. **RED 跑**：先写测试 + 反向断言（例：T3 中先断言「形状漂移必须 502」），在**未实现/未加 guard** 的代码上运行 → 必须 `AssertionError`（不是 404 之外的其他崩溃）。
2. **GREEN 跑**：落地 handler/guard 后同一测试 → 全通过。
3. 证据落点：run-scoped 唯一目录（适配器生成），保存 RED/GREEN 日志与 mock 调用记录；禁止固定文件名跨 run 覆盖。
4. 器械自检：mock 核 `calls` 至少 1 条且 path 命中 `/session`；否则 `UNDECIDABLE`。

### 5.4 需 owner 同步的既有测试

- `test_u0_gb2_endpoints.py:371` 当前断言 `len(bp2)==8`，**实际已是 11**（陈旧）。P1 落地后应为 **12**；P1+P2 则更高。owner 必须修这个断言，否则该文件红。
- `test_u0_blackbox.py:142-149` 不受影响（只要不进 `_ROUTES`）。
- `test_f37_w1_snapshot.py:532-551`、`test_f37_w1_bridge_composition.py:529-535` 只做成员断言，新增路由不破坏。

---

## 六、指标影响

| 指标 | 影响 | 说明 |
|---|---|---|
| `_ROUTES` 计数 | **不变（42）** | 新路由只进 `_BP2_NATIVE_ROUTES`；前 17 条不动 |
| `_BP2_NATIVE_ROUTES` 计数 | 11 → **12**（P1）；+P2 则 15 | 需同步 `test_u0_gb2_endpoints.py:371` |
| 黑盒 17 条红线 | **不触碰** | 新路由只读，不写 `events.jsonl/.anchors`、不读密钥；`test_u0_blackbox.py` 的红线语义不变 |
| `/healthz` | **无新增字段** | 不新增 counter；`bridgeCounters.accepted` 自然 +1/请求；若用 `_coalesced_read` 会动 `readCoalesce*` 计数（建议用，降低核负载） |
| U0 活跃度 | **每请求 touch 一次** | `_dispatch:6340-6344` 对非 healthz/blackbox handler 调 `touch_unit("U0")`；TUI 轮询会使 U0 更「活跃」（有 5/s 节流，`_touch_rate_allow:3915-3927`）。建议 TUI 轮询 ≤1/s；桥侧用微合流（key 含 limit/cursor/state/start） |
| 核负载 | 单请求 1 次 `/session`（V1）；V1b 最多 5 次 | 见 §2.4 |

---

## 七、TSL 协同要点

| 项 | 内容 |
|---|---|
| 写面 owner | `modules/模块0_核适配层/u0_http_bridge.py` + `test_u0_*.py` = **U0 / F702 支线**（f42 J5 明禁 f42 写 F702 面，见 `AUDIT_NOTE.md:15,81`） |
| f42 角色 | 只出草案（本文件 + `bridge_patch.json`）；**不 ack 自己**、不宣称闭合 |
| 需 ack 方 | ① U0 owner（实现与测试）；② F702 面-B/面-C owner（若该文件处于其写锁窗口）；③ 人类（HD4 授权是否成立） |
| 冲突面 | `_BP2_NATIVE_ROUTES` 追加位置、`test_u0_gb2_endpoints.py:371` 计数、TUI 消费字段假设、healthz/route 计数约定 |
| 协同动作 | 先落协同锚点 → 请示 → 涉争面冻结（f42 只写 `test_reports/f42/wiring/**`）→ 显式逐条 ack → 由 U0 实施 |
| 失败回退 | owner 拒绝/无窗口 → **不得**让 TUI 直连核（f42 J1/J4 禁）→ 呈人类（HD4）；或等 F702 窗口 |
| 回退实现 | 单点回滚：删 3 行路由 + handler + helper；无数据迁移；TUI 自动回落到现有 SSE 索引（`app.rs:560`） |

---

## 八、风险与回退（最坏情况）

| 情况 | 期望行为 | 禁止 |
|---|---|---|
| 核 500/502/503 | 503 `BRIDGE_UPSTREAM_UNAVAILABLE`（附上游状态可观测） | 返回 200 + 空表 |
| 核超时 | 504 `BRIDGE_UPSTREAM_TIMEOUT` | 空表 / 200 |
| 核 404（路由缺失） | 501 `BRIDGE_UPSTREAM_UNSUPPORTED` | 404 冒充「无会话」/ 200 [] |
| 字段缺失/类型漂移 | 502 `BRIDGE_PROTOCOL_MISMATCH`（严格） | 静默补默认值 |
| `title/parentID` 为 null | 原样 null（TUI 自行降级） | 伪造成空串/假父子 |
| 大列表（>200） | 200 + `next_cursor`；V1b 有界翻页 + `truncated` | 无界一次拉全库 |
| 重复 id（翻页期间新会话插入） | 按 `id` 去重（可选，V1b 建议） | 返回重复行 |
| 非法 cursor（`a:b` 非整数前缀） | 核 400 → 桥 400 | 静默忽略 |
| 核重启/账本 adopt | 列表仍可用（核内存/读模型）；失败按 503/504 | 用旧缓存冒充新 |
| 元数据泄漏 | 白名单丢弃 `metadata` | 原样透传 `metadata` |
| TUI 轮询风暴 | 桥侧微合流 + TUI 低频 | 每次全量打核 |

**回退路径**：git revert / 手工删 handler 与路由 3 行；无 schema/DB 变更；消费方无需迁移。

---

## 九、需 U0 owner 确认的 3 个问题

1. **响应形状与字段命名**：是否接受 `{"data":{"sessions":[...],"next_cursor":...,"source":"kernel:/session"}}`？时间字段用 `created_at/updated_at`（epoch-ms）还是核原生 `created_at_ms/updated_at_ms`？是否保留双键 `id` + `session_id`？
2. **分页口径**：V1 单页透传（`limit=200`，TUI 只能看最新 ≤200，后续 TUI 补分页）还是 V1b 有界自动翻页（≤1000 + `truncated`，桥侧多 1-4 次核读）？owner 接受哪种核负载？
3. **错误契约**：是否沿用现有映射（不可达 503 / 超时 504 / 形状 502 / 上游 404→501），还是按 7B-2 任务书字面写成「不可达 502」？后者会破坏 `_bp2_map_upstream_error` 的统一语义。

---

## 十、我认为不成立 / 不建议做的项

| 项 | 结论 | 理由 |
|---|---|---|
| 把 P1 路由加进 `_ROUTES` | **不成立** | 前 17 条逐字冻结 + 总数 42；必红，且违背 add-only 红线 |
| 空列表返回 `data: []` | **不建议** | 丢 `next_cursor/source`，与桥统一信封不一致；应 `data.sessions=[]` |
| 「核不可达 → 502」按字面落 | **不建议** | 现有映射是 503；改成 502 会让同文件错误语义分叉，消费方难判 |
| P2 桥直接读 `provider_contract.json` | **不建议 v1** | 跨模块私有文件耦合、路径脆弱、密钥相邻（`api_key_env`）；应走核端点或 public 契约 |
| `/api/catalogue/agents` 从 `.opencode/opencode.json` 取 | **不成立** | 开发侧配置 ≠ 运行时真相；跨 dev/product 边界 |
| GET 列表加 `X-Eureka-Mode-Token` 门 | **暂不建议** | TUI 无令牌管线；会直接打断消费；除非同时补 TUI 与威胁模型 |
| 用 `/api/session/active` 充当会话列表 | **不成立** | 只有 busy id，无标题/时间/父子（`WIRING_GAPS.md:36`） |
| 将 `cursor` 作为唯一消息分页参数 | **不成立** | 核契约是 `after_seq`；TUI 已用 `after_seq`；`cursor` 只能做别名 |
| 无界自动翻页拉全库 | **不建议** | 核负载/延迟不可控；必须设页上限 + `truncated` |

---

## 十一、附：机器可读补丁描述

见同目录 `bridge_patch.json`（结构化插入锚点、路由对象、handler 契约、测试点、风险、owner 问题）。该 JSON **不可执行**，仅供 owner/审查器解析。

---

## 十二、只读阅读记录（本次）

| 文件 | 读取范围 |
|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | 3671-3690, 3885-3939, 4186-4250, 4288-4362, 5980-6189, 6260-6410, 7126-7425, 7639-7708, 9059-9128 |
| `modules/模块0_核适配层/u0_gb2_endpoints.py` | 800-929 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 1-60, 1320-1379, 1475-1544 |
| `modules/模块0_核适配层/u0_mode_control.py` | 59-303（仅函数签名/令牌语义） |
| `modules/模块0_核适配层/kernel_guardian.py` | 95-114 |
| `modules/模块0_核适配层/test_u0_blackbox.py` | 37-70, 142-149, 258-267 |
| `modules/模块0_核适配层/test_u0_gb2_endpoints.py` | 44-98, 278-371, 579-657 |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | 470-729 |
| `modules/模块i_EurekaProkaryon/session/execution.py` | 380-419, 2256-2339 |
| `modules/模块i_EurekaProkaryon/session/router.py` | 175-195, 1307-1390 |
| `modules/模块i_EurekaProkaryon/session/model_runner.py` | 230-319 |
| `modules/模块16_TUI终端面/src/bridge/client.rs` | 201-230, 390-452, 535-543 |
| `test_reports/f42/wiring/AUDIT_NOTE.md` / `WIRING_GAPS.md` / `CAPABILITY_MATRIX.md` | 全文相关段 |

> 未读：`opencode.json` 内容（仅确认含 `provider/agent` 键）、provider 契约文件内容（仅确认存在，未打印任何 key/env 值）、未启停任何进程、未运行任何测试。
