# 根因定位

## 结论（单一根因）

**分类 = 前端消费面数据契约违反（fixture 写入非 ISO 时间戳）**，不是核故障、不是桥故障、不是 DB 清空、不是 UI 渲染逻辑 bug。

### 因果链

1. F34 R11 harness 在 16:56:31 执行 `test_reports/f34/r11/harness/_fix_model.py`：
   `UPDATE agents SET model=?, updated_at=datetime('now') WHERE id=?`
   → 写入 `agents.updated_at = "2026-11-12 08:56:35"`（SQLite 空格格式，无 `T`/`Z`）。
2. Cherry 主进程 `/v1/agents` 原样返回该行（API 不做时间格式规整）。
3. 渲染层 `AgentApiClient.listAgents()` → `ListAgentsResponseSchema.safeParse()`；
   schema 的 `updated_at` 为 `z.iso.datetime()`（pattern 要求 `...T..:..:..(.sss)?Z`）。
4. 单行字段不合法 ⇒ 整个 agents 数组解析失败 ⇒ `Not a valid Agents array.`
   ⇒ `useAgents` 的 `data` 为 undefined ⇒ agent 清单空。
5. agent 清单空 ⇒ 无 active agent ⇒ 会话面/活动会话不呈现（会话数据本身完好，只是没有 agent 入口装载）。

### 为什么“重启后自然好”不成立

- 该非法值持久化在 agents.db 中，重启不会改写它；且写入脚本仍在（R11 harness），下次执行仍会复现。
- 同类缺陷已有先例登记（dev-25 `agents.db` 的 `updated_at` 非 ISO → `z.iso.datetime()` 拒绝）。

## 修复策略（最小、不重启共享面）

| 步骤 | 动作 | 影响面 |
|---|---|---|
| F1 | 以 SQLite backup API 备份 dev-51 agents.db | 无 |
| F2 | 将唯一非法值规整为 ISO-Z（保留原时刻 `2026-11-12T08:56:35.000Z`） | 1 行、1 字段 |
| F3 | 复核 `/v1/agents` / `/v1/agents/:id` / sessions 响应契约 | 只读 |
| F4 | CDP(9384) reload 本实例渲染层，触发 SWR 重新拉取 | 仅 dev-51 窗口；不重启进程、不碰共享核/桥 |
| F5 | DOM 判据：agent 清单/会话列表非空 | 只读 |
| F6 | 单条轻量发消息 smoke（模型 `deepseek-flash` 纪律） | 1 个会话 |

**不做**：不改 F34 代码、不改 public/、不动内核/桥、不碰人类 Cherry 23333、不重启 dev。

## 残余（须回传，不在本组权限内处置）

- R1 `_fix_model.py` 仍以 `datetime('now')` 写 agents.updated_at —— **再次执行会立即复现**；R11 恢复前必须修该脚本（F34 写面，需 F34 owner 处置）。
- R2 同类隐患：任何直接 UPDATE agents/sessions 的探针都必须写 ISO-Z。
- R3 `GET /v1/models` 返回空（providers 依赖渲染层 Redux 投影）；启动窗口曾出现 `Timeout waiting for Redux store to be ready`，当前未持续复现，登记观察。
- R4 b7 `lagMs≈696s`（无新事件所致）与 `persistentInconsistencies=13`：与本次显示故障无关，登记观察。
- R5 dev-51 有 7 条 `agent_session_id=''` 的历史会话（出生未登记内核），按 D1 口径属登记缺口，不属本次故障。
