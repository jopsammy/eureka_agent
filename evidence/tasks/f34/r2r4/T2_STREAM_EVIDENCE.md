# R2-4 · T2 stream 证据现状（证据域文档，非实测）

> 叶：W1-β / G2 / R2-4「f34 final（部分）」；组 lead = G2 主会话。
> 日期：2026-10-24。写面：`test_reports/f34/r2r4/**`。
> **性质声明**：本文档只登记**存量证据的静态可复算现状**。本轮**未跑 MDLT / CDP / 真机**，
> **未启动 dev**，**未重启共享核 4096 / 桥 8770**，**未改内核**。
> ⇒ **T2 真机（stream 端到端）证据 = 当前不可判定**，不得用下列历史产物冒充本轮实测通过。

## 1. 为什么 T2 需要真机第二证据源

`f34_hang_guard.py` 的活动判据以核 SSE / 桥 SSE 的**增量事件**为唯一活动信号
（`ACTIVITY_EVENT_TYPES = {message.part.delta, session.next.tool.progress}`，见
`f34_hang_guard.py` §活动白名单）。通道 A（fake 核 HTTP/SSE）只能证明「给定事件流，
看护器的判定正确」；**真实 stream 帧（核 → 桥 → 主进程 → 渲染层）是否按时到达、
是否被计为活动、终止后前端是否收到终态投影**属于 L5 场景，必须在真机窗口取证。

## 2. 存量证据清单（哈希 / 大小 / 时间）

全部为 2026-10-21 ~ 2026-10-22 的**历史**产物，早于 R2-1/R2-4 代码改动。

| 证据 | 路径 | 大小 | MD5 | mtime |
|---|---|---|---|---|
| T2 live（stream 活动信号） | `test_reports/f34/f34e/b6_live/t2_live/events.jsonl` | 8361 | `440b8e5099a8a5a265f1bebc78fb92a7` | 2026-10-22 01:23:09 |
| T2 direct（核直连对照） | `test_reports/f34/f34e/b6_live/t2_direct/events.jsonl` | 13208 | `5067ac4663d167c81cb9bb6138bbb6e5` | 2026-10-22 02:20:42 |
| T3 nested（嵌套终止） | `test_reports/f34/f34e/b6_live/t3_nested/events.jsonl` | 9926 | `5671974b8ad18f6153f34e9566749138` | 2026-10-22 02:32:39 |
| E2 live（主进程动作桥） | `test_reports/f34/f34e/b6_live/e2_live/events.jsonl` | 15189 | `537902038dada305a8f5f1453965bcb4` | 2026-10-22 02:07:59 |
| root auto repacing | `test_reports/f34/f34e/b6_live/root_auto/summary.json` | 3247 | `1f38484209783f563f070fae1e5dde56` | 2026-10-22 02:49:01 |
| live verify（guard 侧核对） | `test_reports/f34/f34e/live/verify.json` | 6284 | `4eb1e815e17e07040e25e3e206e85816` | 2026-10-21 21:20:18 |

## 3. 静态可机判结果（本轮复算）

来源：`test_reports/f34/r2r4/STATIC_CHECK.json`（本轮生成）+ `logs/static_check.log`（RC=0）。

| 断言 | 观测 | 判定 |
|---|---|---|
| T2 live `stats.activity_events > 0` | 2 | ✅ 历史 run 确有 SSE 活动被计入 |
| T2 live `stats.undecidable > 0` | 15 | ✅ 当时**已如实记不可判定**（不是静默通过） |
| T2 live 无 `status=terminated` | 0 | ✅ 该轮静止未达终止，符合 T2 目的（只验活动识别） |
| T3 nested `main_action_ok >= 1` | 2 | ✅ 历史主进程动作链确有成功回执 |
| T3 nested `terminated >= 1` | 1 | ✅ 历史终止事件存在 |
| T3 nested `result.record` 存在 | false | ✅ **符合预期**：R2-1/R2-4 之前主进程未回 record |
| root auto `repacing_result.delivered` | true（state=accepted, bridge `http://127.0.0.1:8770`） | ✅ 历史 root 起搏经真实桥投递成功 |
| root auto 事件含 `syntheticContinuation` | false | ✅ **符合预期**：该标记是本轮（R2-4）新增 |

> 结论边界：以上只证明「**历史 run 的产物可复算、字段语义自洽**」，**不能**证明
> R2-4 改动后的代码在真实 stream 路径上生效。

## 4. 复算命令（未来 infra train 复用）

```powershell
# 静态复算（无窗；只读历史证据）
python D:\eureka_agent\test_reports\f34\r2r4\verify_r2r4_static.py
# 产物：test_reports/f34/r2r4/STATIC_CHECK.json（allStaticChecksOk=true, liveExecutedInThisLeaf=false）
```

真机复跑（**本轮不执行**，留给 infra train，须走 §4.15 协同 + offset 领用 + ≤5min 单轮）：

```powershell
# 1) 短窗口启动 f34e guard（真机，offset 实例；不得占用共享核/桥的专属窗口）
#    见 modules/模块0_核适配层/f34_eureka_guard.py --window-ms / --tick-ms
# 2) 注入一条真实提示词驱动子会话（CDP 9333+offset，§4.13 发送会话消息手法）
# 3) 机判判据（逐环）：
#    a. heartbeat.stats.activity_events > 0              # stream 帧被计入活动
#    b. heartbeat.stream.* 反映 SSE 主源可用（mode=stream、kernelSource 非 None）
#    c. 终止后 events.jsonl 出现 arbitration(status=terminated, result.confirmed=true)
#    d. 主进程 /terminate 响应含 record ⇒ 终止事件 result.terminal.frameId == record.frameId
#    e. 渲染层（CDP）收到终态投影：节点进入 terminated 桶，父线程 user message 增量 = 0
```

## 5. 当前不可判定清单（T2）

1. **真实 stream 帧计数**：本轮未连真核 SSE，`activity_events` 真机值不可判定。
2. **桥 SSE 备份链路**：本轮未连桥 8770，主/备切换行为不可判定。
3. **前端（渲染层）stream → DOM 投影**：本轮未跑 CDP，不可判定。
4. **历史产物与当前代码的一致性**：历史 run 早于 R2-4（无 `terminal` / `syntheticContinuation`
   字段），不得据此判本轮绿。

> 以上任一项在 infra train 真机窗口复跑前，T2 只能记 **当前不可判定**（三值状态，不得写「已闭合」）。
