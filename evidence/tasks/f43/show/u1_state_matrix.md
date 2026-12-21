# f43 · U1 状态机决策矩阵（MOCK）

| 场景 | UI 状态 | close_permitted | 自动关闭 | progress | renderer_ok_seq | run_terminal | 说明 |
|---|---|---|---|---|---|---|---|
| ok | READY_CLOSING | True | YES | 13/13 | 27 | ok | — |
| fail | FAILED_HOLD | False | NO | 7/13 | None | fail | 存在致命失败事件 |
| degraded | DEGRADED_HOLD | True | YES | 13/13 | 26 | ok | — |
| gap | UNDECIDABLE | False | NO | 7/13 | None | — | 事件异常：seq_gap |
| fake_phase | UNDECIDABLE | False | NO | 13/13 | 27 | — | 事件异常：unknown_phase |
| no_renderer | UNDECIDABLE | False | NO | 12/13 | None | ok | 缺 renderer_interactive ok，禁止假关闭 |
| dead_port | READY_CLOSING | True | YES | 13/13 | 27 | ok | — |
| degraded_disguised | DEGRADED_HOLD | True | YES | 13/13 | 27 | ok | — |
| silent_fail | UNDECIDABLE | False | NO | 13/13 | 27 | ok | 存在致命失败事件，却收到 run ok（矛盾） |

关键规则：`ports_ready` 从不是关闭信号；`fail` 常驻；`degraded` 黄色停留；
`run terminal ok` 必须晚于 `renderer_interactive ok`；异常/缺口一律 `UNDECIDABLE`、不补绿。
