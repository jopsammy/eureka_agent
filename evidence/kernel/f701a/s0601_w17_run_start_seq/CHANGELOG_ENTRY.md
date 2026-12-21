## 2026-11-17 —— F701-a V2 read model 增加可选 `run_start_seq`（1.0.0 → 1.1.0 MINOR；s0601；**人类 W17 I-1=1C 批准**）

> 授权链：人类 W17 裁决 **I-1=1C `run_start_seq`**；I-0 描述校正并入本包。执行 = **Geass**（唯一 public 写者）。材料包 = `test_reports/f701a/s0601_w17_run_start_seq/`。
> 性质：**optional additive**；旧 1.0.0 载荷（含缺失字段）仍合法；`additionalProperties:false` 不变。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `schema/terminal/terminal_view.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `$id` 1.1.0；`description` 校正为“1.0.0 已落盘（2026-11-16）”；`properties` 新增 optional `run_start_seq`（`integer\|null`，`minimum 0`） | 1C：为 V2 confirmed fact 提供与 `terminal_view.seq` 同域全序的 run 起点，消除跨时钟/重叠 run 归属缺陷 | 读模型消费者（INT 模块12/cherry hook）；缺失字段零破坏；`run_start_seq=null` 必须落 unknown，不得当 0 |
| `schema/terminal/session_state_view.schema.json` | 1.0.0 → **1.1.0（MINOR）** | `$id` 1.1.0；`description` 校正；`properties` 新增 optional `run_start_seq`；`definitions.terminal_view.$ref` → `urn:eureka:terminal:terminal-view:1.1.0` | 同上；`/state` 顶层向消费侧提供当前 run 起点 | 生产端（桥/核适配）需填充；旧 1.0.0 载荷仍合法；缺失 = null/unknown |

**语义**：`run_start_seq` = 当前 run 开始时该 session 的事件 seq（与 `terminal_view.seq` 同一全序域）；`null` = 无 prompt 历史/当前 run 起点不可判定，**不得当 0**。消费侧：`F.seq < R.run_start_seq` → stale；`>=` 且无更新 run 正证据 → active；`R=null` → unknown。

**契约测试**：`validate_run_start_seq.py` 红先证（patch 前 valid-with-field 被拒）→ 绿（0/5/null 合法；-1/“5”/1.5 拒；缺失仍合法；`$ref` 1.1.0 可解析）；JSON parse + Draft-07 meta；旧 1.0.0 样例通过。

**回滚**：按 `pre_snapshot.json` 恢复两份 schema 与两份 CHANGELOG；撤销本条；不删历史条目。
