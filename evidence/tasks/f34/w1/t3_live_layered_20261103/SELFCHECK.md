# 器械自检（SELFCHECK）· f34 T3 live 逐层样本

> 依据 `AGENTS.md §4.13` 器械自检纪律：先证明「观测动作确实发生」，再报红/绿。
> 执行：`red_first_live_layered.py` 在产出任何判定前先跑本表；任一项 false ⇒ 非零退出、不产出结论。
> 产物：`red_first_live_layered.json.selfcheck`（14 项全 true）。

| # | 检查 | 实测 |
|---|---|---|
| 1 | `artifact_loadable` | **true**（28,005 B） |
| 2 | `target_is_depth2` | **true**（B 为 depth 2） |
| 3 | `subtree_has_target_plus_two_children` | **true**（3 会话） |
| 4 | `all_subtree_sessions_exist_in_kernel_db` | **true**（root/A/B/C1/C2 均在 `session` 表） |
| 5 | `all_subtree_sessions_have_messages` | **true**（B/C1/C2 message 行 > 0） |
| 6 | `all_subtree_sessions_show_kernel_terminal` | **true**（三会话 assistant `MessageAbortedError`） |
| 7 | `guard_ledger_terminated_covers_all_subtree` | **true**（events.jsonl 3 条 terminated） |
| 8 | `guard_pid_file_matches_heartbeat` | **true**（`8536`） |
| 9 | `heartbeat_kernel_source_present` | **true**（`http://127.0.0.1:4096`，`kernelSource=lease`） |
| 10 | `stream_observation_nonzero` | **true**（`frames=1996`，`activity_events=932`） |
| 11 | `guard_confirmed_three_terminations` | **true**（`terminate_confirmed=3`） |
| 12 | `deepest_first_order` | **true**（C1 depth3 → C2 depth3 → B depth2） |
| 13 | `parent_notifications_all_delivered` | **true**（3/3 delivered=true） |
| 14 | `guard_pid_not_alive_now` | **true**（精确 pid 停止后不再存活） |

## 观测动作证据原文（节选）

```json
{
  "target": "ses_e6173f612ffeuDNjyrW82l3Va0",
  "subtree": [
    "ses_e6173f612ffeuDNjyrW82l3Va0",
    "ses_e6173ea2fffehQpl0WTV6jO4SG",
    "ses_e6173ec16ffe17DUAqvJIWsw5e"
  ],
  "kernel_terminal_ids": [
    "ses_e6173ea2fffehQpl0WTV6jO4SG",
    "ses_e6173ec16ffe17DUAqvJIWsw5e",
    "ses_e6173f612ffeuDNjyrW82l3Va0"
  ],
  "guard_ledger_terminated_order": [
    "ses_e6173ea2fffehQpl0WTV6jO4SG",
    "ses_e6173ec16ffe17DUAqvJIWsw5e",
    "ses_e6173f612ffeuDNjyrW82l3Va0"
  ],
  "guard_pid": "8536",
  "stream": {"connected": true, "frames": 1996, "framesSinceConnect": 1996},
  "stats": {"activity_events": 932, "terminate_attempts": 3, "terminate_confirmed": 3, "ticks": 12}
}
```

## 反器械假绿 / 假红

- **假绿防护**：T3-1 不是用「总数 ≥2」冒充逐层——判据按 `(会话, 证据面)` 逐层去重；
  红先证里专门有「去掉 kernel_terminal 后层证据=1 必须失败」与「只终止 target 必须失败」。
- **假红防护**：layer1 的通过不是靠 DOM/投影猜测，而是核 DB `MessageAbortedError` +
  guard 账本 terminated 两个独立面同时命中；projection=0 已在报告中显式标注为结构性缺面。
- **残留**：`Get-CimInstance` 检索 `time.sleep(300)` 无命中；guard pid 8536 已停。

## 资源

| 项 | 值 |
|---|---|
| 起前 avail | 10,925 MB（> 8,500 门槛） |
| 尾 avail | 10,637 MB |
| 样本墙钟 | 51.0 s（远 < 5 min） |
| 回归 | pytest 60.8 s / vitest 6.5 s + 10.4 s / typecheck 4.4 s |
| 共享核 4096 / 桥 8770 | 未重启（owner 30864 / 25880 不变） |
| Cherry 23333 | 未触碰（owner 3620） |
| 自起进程 | 仅 guard（精确 pid 停止）；无残留 long sleep |
