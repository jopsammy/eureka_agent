# A4 P0 取证：进入投递队列的逐 token 中间态事件名对差
## 来源
- 新核（Prokaryon）durable `part.text.delta` 经 compat `/event` → adapter `_map_v1_event` 默认透传 → 桥 `_bp3_forward` 原样入队。
- 旧核 V1 `message.part.delta` 经 adapter 映射为 `session.next.text.delta` / `session.next.reasoning.delta` 入队。
- A3 `_DurableTextMapper` 产出 `session.next.text.started/delta/ended` 入队。

## DELTA_EVENT_TYPES 对差
- 当前集合：`['part.text.delta', 'session.next.reasoning.delta', 'session.next.text.delta']`
- 候选逐 token 中间态名：`['part.text.delta', 'session.next.reasoning.delta', 'session.next.text.delta']`
- 缺失（应补入）：`[]`
- 越界（不应进可丢集）：`[]`

## 判定表
| 事件名 | 可丢 | 依据 |
|---|---|---|
| `part.text.delta` | 是 | 新核 durable 逐 token 文本增量（compat 透传），UI 由 A3 映射帧消费；可丢。 |
| `session.next.reasoning.delta` | 是 | 旧核 V1 message.part.delta(reasoning) 映射；可丢。 |
| `session.next.text.delta` | 是 | 旧核 V1 message.part.delta(text) 映射 / A3 单条·生命周期 delta；可丢。 |
| `message.assistant` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `part.text` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `part.text.ended` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `part.text.started` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `permission.v2.asked` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `question.v2.asked` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.created` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.idle` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.reasoning.ended` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.reasoning.started` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.step.ended` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.step.started` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.text.ended` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.text.started` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.tool.called` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.tool.failed` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.next.tool.success` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.status` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `session.terminal` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `tool.call` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
| `tool.result` | 否 | 终态/控制/生命周期：契约或控制面要求永不丢弃。 |
