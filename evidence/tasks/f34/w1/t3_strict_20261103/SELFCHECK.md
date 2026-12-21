# 器械自检（SELFCHECK）· f34 T3 严格口径

> 依据：`AGENTS.md §4.13` 器械自检纪律（观测动作发生性断言）——任一项不成立 ⇒
> 只能判「当前不可判定」，不得报产品红/绿。
> 执行：`red_first_strict.py` 在产出红绿结论**之前**先跑本节 8 项；失败即非零退出、不产出结论。
> 产物：`red_first_strict.json.selfcheck`。

## 1. 自检结果（8/8）

| # | 检查 | 期望 | 实测 |
|---|---|---|---|
| 1 | `artifact_loadable` | true | **true**（74,019 B） |
| 2 | `target_is_depth2` | true | **true**（depth=2） |
| 3 | `subtree_has_3_sessions` | true | **true**（target + 2 后代） |
| 4 | `target_in_terminated_events` | true | **true**（`ses_e61ea0e5…`） |
| 5 | `terminated_events_match_guard_ledger` | true | **true**（artifact 去重后 == `events.jsonl` 去重后） |
| 6 | `kernel_db_rows_for_every_subtree_session` | true | **true**（3 会话各 3 条 message） |
| 7 | `guard_heartbeat_pid_matches_launcher` | true | **true**（pid `46056` == `guard_launcher_pid.txt`） |
| 8 | `guard_heartbeat_kernel_source_present` | true | **true**（`http://127.0.0.1:4096`） |

证据原文：

```json
{
  "terminated_event_session_ids": ["ses_e61ea0e5cffe6DWsy16C5j1NW1", "ses_e61e9b8c6ffetU21kUmDO7tWVP"],
  "guard_ledger_terminated_session_ids": ["ses_e61e9b8c6ffetU21kUmDO7tWVP", "ses_e61ea0e5cffe6DWsy16C5j1NW1"],
  "kernel_db_message_rows": {
    "ses_e61ea0e5cffe6DWsy16C5j1NW1": 3,
    "ses_e61ea0636ffeiVrF1Kr1jVDdyt": 3,
    "ses_e61ea067affeNXtWUZKMeexoJs": 3
  },
  "guard_pid": "46056",
  "heartbeat_kernel_base_url": "http://127.0.0.1:4096"
}
```

## 2. 观测动作确实发生（按观测类型）

| 类型 | 本次覆盖 | 证据 |
|---|---|---|
| **记录类**（artifact 可加载 / 目标可定位） | ✔ | 自检 1–4 |
| **跨文件一致性**（artifact ↔ guard 账本） | ✔ | 自检 5（去重后集合相等） |
| **DB 类**（核真值可检索） | ✔ | 自检 6（三会话 message 行数均 > 0）+ `db_evidence_probe.py` |
| **进程类**（PID / 心跳） | ✔ | 自检 7–8（histogram pid 与 launcher pid 文件一致；心跳携带 kernelBaseUrl） |
| 注入类 / reload 类 / DOM 类 | N/A | 本波**不跑 live**，不注入、不 reload、不抓 DOM |

> 诚实边界：本轮是**既有 live 产物的离线复算**，不是新 live 观测。
> 因此自检只证明「复算输入确实存在且形态匹配」，不宣称「新回合行为已发生」。

## 3. 反器械假红

- **锚点命中数为 0 时不得报渲染缺陷**：本波 T3-1 的「layer1 evidence=0」不是锚点未命中，
  自检 2/3/6 已证明目标子树 3 会话与核 DB 行均存在；layer1 的 0 是**核真值确实没有终止证据**
  （两后代 `succeeded`，无 `cancelReason.terminal`、无 `MessageAbortedError`）。
- 若自检 5 失败（artifact 与 guard 账本不一致），本轮结论会作废——首次运行已因
  「同一会话多个 revision 事件导致列表长度不等」触发（后改为集合比较，属器械修正，
  非放宽判据）。

## 4. 资源

| 项 | 结果 |
|---|---|
| 起 dev / 连 CDP | 否 |
| 触碰共享核 4096 / 桥 8770 | **否**（只读 sqlite 文件；未发 HTTP） |
| 人类 Cherry 23333 | 未触碰 |
| 单次命令墙钟 | 复算 < 1s；pytest 55.2s；vitest 3.0s / 6.8s；typecheck 2.1s（均 < 5min） |
| 无窗旗标 | 是（vitest/typecheck 经 `subprocess` `creationflags=0x08000000`） |
| 自起进程清理 | 无自起长驻进程（pytest/vitest 均前台短跑）；guard pid `46056` 为历史产物，已不存在 |
| git 写 | 否 |
