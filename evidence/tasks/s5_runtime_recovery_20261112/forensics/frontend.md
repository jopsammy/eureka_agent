# 前端面取证（dev-51 / 23384 / cdp 9384）

## 1. 渲染层实际报错（app-error.2026-11-12.log）

```
{"message":"Failed to get agent. [{\"origin\":\"string\",\"code\":\"invalid_format\",\"format\":\"datetime\",
 \"pattern\":\"/^(?:(?:\\\\d\\\\d[2468][048]|...)-02-29|\\\\d{4}-(?:(?:0[13578]|1[02])-...))T(?:(?:[01]\\\\d|2[0-3]):[0-5]\\\\d(?::[0-5]\\\\d(?:\\\\.\\\\d+)?)?(?:Z))$/ \",
 \"path\":[\"updated_at\"],\"message\":\"Invalid ISO datetime\"}]",
 "stack":"at async http://127.0.0.1:5224/src/hooks/agents/useAgent.ts:20:24", "timestamp":"2026-11-12 16:56:57"}

{"message":"Failed to list agents. Not a valid Agents array.",
 "stack":"at async http://127.0.0.1:5224/src/hooks/agents/useAgents.ts:27:24", "timestamp":"2026-11-12 16:59:49"}
```
该错误自 16:59:48 起每 20~60s 复现一次（17:07:11 仍复现），即**持续态**，非启动瞬态。

## 2. 前端消费的同源 API（与 useAgents 完全一致的路径/参数）

```
GET http://127.0.0.1:23384/v1/agents?sortBy=sort_order&orderBy=asc
200
{"data":[{"id":"agent_1794451268187_9satl97wt","type":"eureka","name":"eureka", ...,
  "created_at":"2026-11-12T02:41:08.187Z",
  "updated_at":"2026-11-12 08:56:35",        <-- 非 ISO（空格分隔、无 T/Z）
  ...}],"total":1,"limit":1000,"offset":0}
```

- 渲染层 `ListAgentsResponseSchema.safeParse` 失败 → 抛 `Not a valid Agents array.` → agents 数组整体被丢弃。
- agent 清单为空 ⇒ 无活动 agent ⇒ 会话面空白（“没有活动会话”）。**不是会话被清空**。

## 3. 会话数据完好（同一 API）

```
GET /v1/agents/agent_1794451268187_9satl97wt/sessions?limit=3
200 {"total":10, data:[... created_at/updated_at 均为合法 ISO-Z ...]}
```
DB 内 sessions=110 行，其中 eureka 10 条为本次实例，时间戳全部合法 ISO（110/110 created_at 以 Z 结尾）。
唯 7 行 `agent_session_id=''`（出生未登记内核的会话，历史已知形态，非本次显示故障因）。

## 4. agents.db 全库时间戳扫描（ISO 合规性）

| DB | 非法时间戳数 | 位置 |
|---|---|---|
| dev-51 | **1** | `agents.updated_at = '2026-11-12 08:56:35'` |
| dev-49 | 0 | — |
| dev-45 | 0 | — |
| dev-47 | 0 | — |
| %APPDATA%\CherryStudio（人类） | 0 | — |

## 5. 写入者定位（根因链闭环）

`test_reports/f34/r11/harness/_fix_model.py`（mtime 16:56:31）内容：

```python
c.execute("update agents set model=?, updated_at=datetime('now') where id=?",
          ('Cherry-deepseek:deepseek-v4-flash', row[0]))
```
执行时刻 16:56:31 → 落库值 `2026-11-12 08:56:35`（SQLite `datetime('now')` 格式，无 T/Z），与 DB 中唯一非法值逐字吻合。

同类先例已登记：current-note 历史快照载明「dev-25 `agents.db` 里 eureka agent 的 `updated_at` 不是 ISO → `z.iso.datetime()` 拒绝」。

## 6. 其它观察（非本次显示故障根因）

- `kernel mirror list: page cap reached (bounded partial list returned)`：内核镜像列表 100 条分页上限的已知告警。
- `Failed to select store value: Timeout waiting for Redux store to be ready`（16:45:15 / 16:59:43 两次启动窗口），随后未见持续复现。
- `GET /v1/models` 当前返回空列表（providers 由渲染层 Redux 投影）；内核 `/provider` 中 `Cherry-deepseek` 正常含 `deepseek-v4-flash` / `deepseek-v4-pro`，agent 绑定模型在核侧有效。
