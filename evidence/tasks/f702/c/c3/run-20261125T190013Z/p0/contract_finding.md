# C3 契约判定（硬路径 · 只出提案，不写 public）

## 判定：run_start_seq **不在** `public/schema/prokaryon/event_envelope.schema.json` 1.1.0，但**已在**公共读模型契约 1.1.0 → **无需 additive，不写 public**

### 证据
- `public/schema/prokaryon/event_envelope.schema.json` 1.1.0：信封 11 字段（event_id/aggregate_id/seq/type/data/durable/causation_id/correlation_id/fencing_token/schema_version/appended_at_ms）+ 各 type 的 data 定义；**无 `run_start_seq`**。这是 durable 事件信封——语义上 `run_start_seq` 是**读模型派生事实**，不是 durable 事件字段，故本就不应在此。
- `public/schema/terminal/session_state_view.schema.json:40`：**已含 optional `run_start_seq`**（1.1.0）。
- `public/schema/terminal/terminal_view.schema.json:134`：**已含 optional `run_start_seq`**（1.1.0）。
- `public/schema/CHANGELOG.md:31-43`：`run_start_seq` 于 **2026-11-17 经 s0601 MINOR**（1.0.0→1.1.0），**人类 W17 I-1=1C 批准**，Geass 落盘。语义：`run_start_seq` = 当前 run 起点 seq；`null` = 不可判定，**不得当 0**。

### 结论
任务书「检查 `event_envelope.schema.json` 1.1.0；若不在 → 停手出 additive 提案」的**前提已被 F701-a 取代**：`run_start_seq` 的公共契约承载者是 **terminal_view / session_state_view 1.1.0**（已落盘），而非 event_envelope。
因此：
1. **不需要对 event_envelope 提 additive**——会给读模型派生字段造假第二个真相源（违反 AGENTS §4.12 Schema 落位原则）。
2. 即使要在 durable 终态事件 `data` 里携带 `run_start_seq`，`session_terminal_data` 已 `additionalProperties: true`，**无需 schema 变更**即可向后兼容携带（但仍不建议：run_start_seq 由 frame/read model 提供即可）。
3. **本叶未写 `public/**`**（证据：public 三文件 sha/mtime 与本叶开工前一致）。

### （若人类仍坚持在 event_envelope 加固化 run_start_seq 的）提案 FORM —— 仅备查，不推荐
```json
// 假设（不推荐）在 event_envelope.schema.json 的 session_terminal_data.properties 增加：
"run_start_seq": {
  "anyOf": [{ "type": "integer", "minimum": 0 }, { "type": "null" }],
  "description": "当前 run 起点 seq（与 terminal_seq 同域）；null=不可判定，不得当 0。应由 event_run_terminal.run_start_seq 供给。"
}
```
- 语义：run 起点 seq；消费者：桥 A3/C3（runId=rs<seq>）、面-D D6/D8。
- 向后兼容：optional + session_terminal_data.additionalProperties:true，旧载荷零破坏。
- s0601 要点：MINOR（新增 optional 字段）；影响面=event data 消费方（桥/适配层）；需 Geass 单写 public；CHANGELOG 记版本。**但本叶判定此提案无必要，不建议提交。**
