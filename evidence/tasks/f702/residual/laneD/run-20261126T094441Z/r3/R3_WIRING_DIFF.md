# R-3-wiring · `GET /session?start=` 端到端收窄（接线）

> 叶 D（面-B 残差收尾）| 2026-11-26T094441Z | 只读模型层语义由 lane B 钉死，本叶接线。

## 改动面（3 个产品文件；均外科式新增，未回退既有改动）

### 1) `session/http_api.py`
- `GET /session` 路由（L690-706）：解析可选 `start`（新 `_opt_int_query`，缺省 `None`）。
  - **不带 `start`** → 仍调历史三参 `app.service.list_sessions(cursor, limit, state_filter)`（**逐字不变**）。
  - **带 `start`** → `start<0` 直接 400；调 `service.list_sessions_start(...)`（缺失则 400）。
- 新增 `_opt_int_query`（L781）：非整数 → `EUREKA_BAD_REQUEST`（`field=start`）。

### 2) `session/router.py`（生产 gateway `app.service` = `RouterService`，见 `server.py:161`）
- 新增 `list_sessions_start(cursor, limit, state_filter, start_ms)`（L1335）：仅当带 `start` 进入。
  - 源开关 `EUREKA_SESSION_LIST_SOURCE`（**默认 `readmodel`**；`core`=旧后端 + 新 `start` 过滤）。
  - `readmodel`：`_readmodel_list_sessions`（L1391）先 `catch_up` 再 `ReadModelQuery.list_sessions(start=)`；
    不可用/异常/形状漂移 → 返回 `None` → **fail-closed 回落内存定向收窄**（仍带 `start`，绝不放宽为全集）。
  - `core`：`_list_sessions_core_start`（L1366）= 既有 `list_sessions` 同体 + `updated_at_ms >= start` 过滤。
- **`list_sessions` 原样未改**（签名 `(cursor, limit, state_filter)` 不变）。
- readmodel 行以收窄结果为准，叠加内存行读面字段（`title/parentID/metadata/run_start_seq/executor_shard_id`）。

### 3) `session/execution.py`（分片执行面）
- 新增 `list_sessions_start(...)`（L2168）= 既有 `list_sessions` 同体 + `updated_at_ms >= start` 过滤。
- **`list_sessions` 原样未改**。

## 需求映射

| 要求 | 落地 | 证据 |
|---|---|---|
| ① 不带 `start` 逐字不变 | `list_sessions` 未改；http 不带 start 走三参；测试断言 HTTP==list_sessions + 签名==3 参 | `pytest_r3_wiring.txt`（19 passed：`test_list_sessions_signature_unchanged_no_start_param` / `test_no_start_first_page_unchanged` / `test_http_route_no_start_matches_list_sessions`）；`test_compat_opencode.py` 29 passed（假 service 3 参兼容） |
| ② `limit ≤ 200` 不变 | 两臂首行 `1..200` 校验，越界 400 | `test_limit_out_of_range_rejected[0/201/1000]`、`test_http_route_bad_query_returns_400[limit=201]` |
| ③ 排序契约不变 | `created_at_ms DESC, session_id ASC`；start 仅加 AND 过滤 | `test_core_arm_start_lower_bound_no_overlap_no_gap`（created DESC 断言）、`r3_start_rowcount.json.sort_created_desc_unchanged=true` |
| ④ 回退开关 | `EUREKA_SESSION_LIST_SOURCE` 默认 `readmodel`，`core`=旧后端（+start） | `test_readmodel_arm_start_narrows_and_enriches`（默认臂）/ `test_core_arm_*`（core 臂） |
| ⑤ 失败 fail-closed 不放宽 | readmodel 不可用/异常 → 内存定向收窄（仍带 start）；绝不返回 <start 行 | `test_readmodel_unavailable_falls_back_closed_to_core_start` / `test_readmodel_exception_falls_back_closed` |
| 判据：>200 + start → 严格更新子集、无重叠/无空洞 | 230 会话 | `test_core_arm_start_pagination_no_overlap_no_gap`、`r3_start_rowcount.json`（两臂 200→80，无 <start、id 150..229 全覆盖） |
| EAS D2 增量请求核侧行数下降 | 机制等价（真 ExecutionApp+RouterService + 真 `rm_*`） | `r3_start_rowcount.json`：core `200→80`（52863→21233B）、readmodel `200→80`（52863→22913B） |

## 语义边界（诚实披露）
- `start` 语义 = `updated_at_ms` **含**下界（与 EAS 已发 `time_updated` 增量参数同义），与 lane B 读模型一致。
- 读模型 `next_cursor` 在「恰好 limit 行」时可能多翻一页（良性，仅在异常高 churn 下触发）；排序与收窄不受影响。
- 不带 `start` 的全量首屏**仍走内存路径**（保留 `title/parentID/metadata` 全字段），未切 readmodel —— 以满足 ①「逐字不变」。
- 真核 live（EAS↔bridge↔核）**未跑**：Electron/dev 在跑（面-D/面-E），BLOCK-1 共享账本重复 sequence；本轮为**机制等价**（判据允许「真核 live 或机制等价」）。
