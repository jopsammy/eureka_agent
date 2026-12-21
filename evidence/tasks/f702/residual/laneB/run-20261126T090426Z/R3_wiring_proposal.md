# R-3 · live `/session?start=` 接线提案（交 write-face 叶 / 下一波，本叶禁写）

> 本叶只持 `readmodel/**` 写面；live `GET /session` 在 `session/http_api.py` / `execution.py` / `router.py`
> （他叶写面）。本叶已把 `start=` 语义钉死在读模型层（`ReadModelQuery.list_sessions(start=...)`），
> 端到端生效需接线叶在 list 路径透传 `start`。以下为最小改动建议（**未应用**）。

## 现状（证据）

- `session/http_api.py:690` `GET /session` → `app.service.list_sessions(cursor, limit, state_filter)`
  （未解析/透传 `start` 查询参数）。
- `session/execution.py:2102` / `session/router.py:1307` `list_sessions(cursor, limit, state_filter)`
  按 `created_at_ms DESC` 分页；**无 `start` 参数**。
- EAS `EurekaAgentService.ts:9942-9988` 旧路由降级已发 `?limit=200&start=<time_updated>`；核侧忽略。

## 方案 A（推荐，最小且与 readmodel 单真相源一致）

给 list 路径加可选 `start` 并透传；两处实现二选一：

1. **execution/router 直接实现**（live 路径，`self._meta`/`_sessions`）：
   `list_sessions(cursor, limit, state_filter, start_ms=None)`：
   ```python
   if start_ms is not None:
       rows = [r for r in rows if int(r["updated_at_ms"]) >= int(start_ms)]
   ```
   放在 `state_filter` 之后、`cursor` 之前（AND 叠加）；`limit` 仍 `1..200`；不改排序。
   `http_api`：`start_ms = self._int_query(query, "start", None)`，传入 `app.service.list_sessions(..., start_ms)`。
2. **router 走 readmodel**（与 `readmodel_state` / `_readmodel_messages` 同范式）：
   新增 `readmodel_list_sessions(cursor, limit, state, start)` → `query.list_sessions(cursor=..., limit=..., state=..., start=...)`；
   fail-open 回落到方案 1 的 live 路径。

> 建议 1 先行（live 路径自洽、不受 readmodel catch_up 影响）；readmodel 路径作为派生只读加速（可选）。

## 验收（复用本叶契约测试口径）

1. 构造 >200 会话；首屏无 `start` → 200 行（created DESC）+ `next_cursor`；
2. `?start=<time_updated>` → 仅 `updated_at_ms >= start` 子集，无重叠/无空洞，排序不变；
3. 边界含/不含（`start` = 某 updated；`+1` 排除该行）；
4. `limit=201` 仍 400（上限 200 不变）；`start` 非 int → 400/`EUREKA_BAD_REQUEST`；
5. 不带 `start` 行为与历史逐字节一致（EAS D2 `m2/m3` 用例已覆盖增量参数面）。

## 归属

- R-3 读模型层：**本叶已交付**（`readmodel/query.py` + `test_list_sessions_start_lower_bound_no_overlap_no_gap`）。
- R-3 live 端到端：write-face 叶（`http_api.py`/`execution.py`/`router.py`）；本叶不写。
