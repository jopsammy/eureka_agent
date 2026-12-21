# BP-2 · 红先证计划（每条判据的 RED/GREEN；实现前设计、实现后执行）

> **纪律**：每个新增/修改判据在"判绿"前必须**先能红**：RED = 反事实断言，**期望 `AssertionError`**；GREEN = 正向断言通过。两跑制。
> **现状**：BP-1 已有 `RF-1..RF-8`（参考投影器 + 产品 RED）。本文件给 **BP-2 落地后**必须在产品代码上执行的红先证。
> **红线**：RED 必须**归因到产品代码**（file:line），不能只是"测试写坏"。产品 GREEN 出现前，任何"字段不丢/只收口一次"结论一律 `未证明`。

## 一、既有（BP-1）红先证状态

| id | 断言 | RED 类型 | 状态 |
|---|---|---|---|
| RF-1 | terminal 字段不丢 | 反事实（删 terminal） | 参考投影器已红；**产品未绿** |
| RF-2 | idle 不作 terminal | 反事实（idle→confirmed） | 同上 |
| RF-3 | accepted≠confirmed | 反事实（用 accepted_at） | 同上 |
| RF-4 | C-1 `idle_confirm` | 反事实（idle_confirm→confirmed） | 同上 |
| RF-5 | **产品 terminal 丢失** | **产品 RED**（现存缺陷） | **实际红**（`u0_kernel_adapter.py:2389`） |
| RF-7 | after_seq 严格大于 | 反事实（seq<=after） | 样例级已红 |
| RF-8 | 默认 compat / 无第二写 | 反事实（改 native） | 表级已红 |

## 二、BP-2 新增红先证（实现后执行）

| id | 断言（GREEN） | RED 反事实（必须抛断言） | 归因锚（预期 file:line） |
|---|---|---|---|
| **RF-9** | `/state` 返回 SS-* 全字段（`fencing_token` 可 null + `reason`） | 返回体故意少 `terminal` 或 `terminal_confirmed` | `fetch_session_state` 新增段 |
| **RF-10** | 错误码映射 404/503/502/504 且无 200 假成功 | 把上游超时映射成 200/空对象 | `_handle_session_state` 新增段 |
| **RF-11** | `session.terminal` → compat `session.idle` + `terminal`；native 顶层 | `_map_v1_event` 返回原事件（重现 RF-5） | `_map_v1_event`（现 `:2389`） |
| **RF-12** | 只收口一次（terminal + idle 混发） | 同时发 `session.status(idle)` 与 `session.idle` | `_map_v1_event` terminal/idle 分支 |
| **RF-13** | `confirmed_at` 只取 TX 字段 | 用 `interrupt.confirmedAt` 或 busy-poll 时刻 | `interrupt_session` 消费侧 / `_handle_session_state` |
| **RF-14** | active：terminal 立即消失 | 缓存 `busy_sessions` 残留 terminal | `fetch_active_sessions` / `_handle_session_active` |
| **RF-15** | native SSE：`id:`/`event:` + TX 顶层 `data:` | compat 模式也发帧头（致旧端异常）→ 断言 compat 输出无 `id:` | `_stream_events` 帧构造 |
| **RF-16** | 缓存带 `source=kernel`+`cached_at_ms`，`after_seq` 旁路 | `after_seq` 命中旧 5s 缓存 | `_handle_fetch_session_messages` |

## 三、每条 RED 的归因三件套（模板，执行时填实测值）

```yaml
red_attribution_anchor:
  defect_stack: ["AssertionError 原文", "产品 code file:line（非测试）"]
  log_line: ["桥日志/核日志中对应的那一行；无则写 N/A + 原因"]
  state_snapshot: ["注入前：字段=…", "窗口结束：字段=…（缺/错）"]
  attribution_argument: "触发路径 = <file:line> 的 <隐含前提>；输入为 schema 生成样例（非手写镜像）"
```

## 四、执行与证据

| 项 | 要求 |
|---|---|
| 入口 | 一律 `test_entry_adapter.py`；`--case-id BP2-RF-NN`；`time_wall` 见 README |
| 证据 | 九件套 + `redgreen_result.json`（脚本自写 UTF-8，stdout 只 ASCII） |
| 禁 | 用参考投影器 GREEN 冒充产品 GREEN；改断言凑绿；无归因的红进绿 |

## 五、当前三值

**全部新增断言 = `未证明`（未实现、未执行）。** 本文件是计划，不是证据。
