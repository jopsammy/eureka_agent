# A3 P0 取证（durable 文本 -> 桥，静态可判）
## 1. durable 到桥的现有通路
- Prokaryon `compat /event`（`opencode_compat=True`）经 `_opencode_event_payload` 产 `{id,type,properties}`；桥 `_stream_events` 读 `handle.aiter()` -> `_normalize_event` + adapter `_map_v1_event`（`u0_kernel_adapter.py:2417-2421`）。
- adapter `_map_v1_event` 对未登记类型**默认透传**（`u0_kernel_adapter.py:3152`）：`part.text*`/`message.assistant` 无专属分支 -> 原样到桥。
- 原生 `GET /api/event`（`aiter_raw`）供 `_NativeTerminalPump`，仅 terminal 面投递。

## 2. part.text 当前处理
- `DELTA_EVENT_TYPES` = ['session.next.reasoning.delta', 'session.next.text.delta']（`:2857-2862` 两型）。
- `part.text`（单条形）/ `part.text.*`（生命周期形）在桥无映射：以原名直发 -> Cherry `TYPE_MAPPERS`（只认 `session.next.text.*`）不识别 -> UI 文本不可达（G20 缺陷）。

## 3. adapter 帧是否到桥
- 旧核 V1 `message.part.updated`/`.delta` 经 `aiter` 已产 `session.next.text.*`（既有可达）；新核 durable `part.text*` 不经 `_map_v1_event` -> A3 前**未映射**到 `session.next.text.*`。

## 4. 幂等现状
- compat 主 loop 无 `(message_id,part_id,seq)` 去重；原生泵 `_ingest` 仅 per-session cursor(seq) 过滤（terminal 面）。契约幂等键见 x-lifecycle-invariants。

## 5. 生产 emit 形态（execution.py）
- message.assistant@[1124] / part.text@[1161] / part.text.delta(legacy)@[974]；生命周期 started/ended 生产未落地（E2 未接）。
