# C1 / G13 · 实现留痕（P2）——busy 定向读

> 写面遵守：只改 `modules/模块0_核适配层/u0_kernel_adapter.py`；`session/router.py` **零改动**（见下 §3 理由）。
> 未触碰 `execution.py` / `http_api.py` / `u0_http_bridge.py` / `test_run_revival.py` / `builtin_tools.py` / `u0_governance_consumer.py` / `public/**`（sha256+mtime 见 `p0/pre_edit_snapshot.json` 与 `p0/post_edit_snapshot.json`）。

## 1. 根因（P0 取证 `p0/f40/p0/forensics.json`）

`fetch_session_busy(session_id)` 每次都 `GET /session/status` → module `http_api._opencode_session_status`
→ `router.list_sessions` 聚合**全部**会话。N=103 时：**query_count=103、响应体 4842B**；abort 确认轮询与
governance consumer 的每会话 busy 轮询都拉全表（O(N)）。定向端点 `/session/{id}/state`（canonical 单会话帧）
已在 `session/http_api.py:618-620`（`_RE_STATE`）存在：**query_count=1、395B、p50 <1ms**。

## 2. 改动（`u0_kernel_adapter.py`）

| 位置（改后行号） | 改动 | 摘要 |
|---|---|---|
| L1986-2007（新增） | `_fetch_session_busy_full_table()` | 抽取**旧全表**逻辑（`GET /session/status`，逐字），供 opencode legacy / 回退开关 / A_main_kernel 确认轮询使用 |
| L2009-2058（重写） | `fetch_session_busy()` | prokaryon(strict) 默认**定向** `GET /session/{id}/state`（`not_found_ok=True`）：`state` 为 str ⇒ `state=="busy"`；404⇒False；非 dict/缺 state 且条目漂移⇒`KernelShapeError`（fail-closed）；否则回退 `_fetch_session_busy_full_table`（opencode legacy 或 `EUREKA_BUSY_DIRECTED=0`）。**语义不变**：busy ⇔ `state=="busy"`（等价旧 `type!="idle"`），terminal/idle 非 busy，absent⇒False |
| L1645 | `interrupt_session()` A_main_kernel 确认轮询 | `fetch_session_busy` → `_fetch_session_busy_full_table`；**保持** `confirm_source="status_poll"` 的全表轮询计时语义（被 `test_u0_kernel_backend_r13_5::test_a_main_kernel_status_poll_timing` 钉定），不破坏 A_main_kernel 契约 |

**回退开关**：`EUREKA_BUSY_DIRECTED=0`（或非 prokaryon 后端）→ 逐字旧全表路径（face-topology 回退 = 全表 busy）。

## 3. 为何 `session/router.py` 零改动

C1 拓扑 brief 的 `/session/{id}/state` 定向端点**已存在**且返回 17 键 canonical 帧（395B），路由器无需新增
方法；改 `router.state()`（其内 `_recover` 死分片恢复）会触碰 A2 canonical 语义（红线「不改状态语义」）。
故定向读在 adapter 侧落地并复用既有 `/state` 出口。**不改** A2 canonical `/state` 权威，不用 readmodel 派生值做终止/lease 裁决。

## 4. 未触碰（证据 `p0/post_edit_snapshot.json`）

`execution.py` / `http_api.py` / `test_run_revival.py` / `builtin_tools.py` / `u0_http_bridge.py` /
`u0_governance_consumer.py` 的 sha256 与 mtime 前后一致；`public/**` 未改。
