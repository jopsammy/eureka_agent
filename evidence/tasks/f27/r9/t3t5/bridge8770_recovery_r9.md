# 共享桥 8770 受控恢复记录（W1-β R9 · 2026-10-28）

- 事故：共享桥 **27100** 挂死（端口 8770 仍 LISTEN，`/healthz` 超时/拒连；CPU ≈99.9%、133–136 线程、136–243 CLOSE_WAIT）。
- 处置：严格单次顺序 —— 停 dev-14 → 记录停后桥状态 → 单 PID 终止 27100 → guard 自动 respawn → 重启 dev-14 → 60s 观察。
- 结论：**已恢复**；新桥 **32028** 健康；dev-14 已保留运行；60s 内**未复现**风暴。L2-LIVE 可接（带监控条件）。
- 未动：核 4096（8256）、guard 35144、baseline（5173/9333 FREE）、生产版 23333（4776）。未按名/树杀。

---

## 一、事故态（恢复前）

| 项 | 实测 |
|---|---|
| 桥 27100 | CPU ≈99.9%，133–136 线程，RSS ≈89MB；`/healthz` timeout/refused |
| 8770 服务端 socket | **248**：**243 CLOSE_WAIT** + 5 ESTABLISHED（另一时点 234：231 CLOSE_WAIT + 3 EST） |
| 客户端归因 | **dev-14 electron 24060：232 FIN_WAIT2 + 4 ESTABLISHED**；guard 35144：6；launcher 5332：5 |
| 生产版 23333（4776） | 对 8770 **0 连接**（非诱因） |
| guard 35144 | 自动 `respawn gen4 pid=28164`（19:35:58）**失败**；随后 `detect_occupied_no_health`（consec 20→37）/ `lock_confirm_occupied` —— 旧桥仍占 8770，guard 不走“杀自有占口桥”分支，**无法自愈** |
| sidecar | 共享/实例 `bridge_instance.json` 均缺失（消费者失明） |
| 核 4096（8256） | 健康，未受影响 |

**判读**：桥端在 dev-14 启动后出现**连接处理泄漏/忙死**：客户端已 FIN（FIN_WAIT2），服务端长期停在 CLOSE_WAIT（handler 未关闭），线程/CPU 被拖满；guard 的 `skipped_occupied` 保守分支又阻止了自愈。不是 23333 生产版导致。

---

## 二、恢复步骤（单次，按序）

| # | 时刻 | 动作 | 结果 |
|---|---|---|---|
| 1 | 20:00:39 | `python dev14_up.py --stop`（launcher **5332** 子树，create_time 校验） | 5187/9347/23347 **CLOSED**；5332/8468/24060 全退；核 4096 保留 |
| 2 | 20:00:56 | 记录停后桥状态 | 桥 27100 仍 **99.9% CPU / 133 线程 / 136 CLOSE_WAIT**；healthz timeout；dev-14 客户端侧连接随进程退出 |
| 3 | 20:01:20 | **仅** `kill(27100)`（单 PID，不 `/T`、不按名） | 27100 **dead**；guard 35144 保留 |
| 4 | 20:01:20–20:01:27 | 等 guard 自动 respawn（≤30s） | **新桥 32028**；`/healthz` 200（uptime ~753ms）；~7s 恢复 |
| 5 | 20:01:52 | 新桥初验 | 32028：CPU 0%、9–11 线程、仅 TIME_WAIT（6–10）、共享 sidecar 已写；healthz 1–44ms |
| 6 | 20:02:15 | `python dev14_up.py --start --freeze-ack --run-out .../dev14_up_run_r9_recovery.json` | **READY**（20:02:48）：launcher **15772**；vite **32568**；CDP/API **23596**；attach 核 8256 / 桥 32028 |
| 7 | 20:02:48–20:04:40 | 60s 观察（13 样本） | **无风暴**；见 §三 |

> 未执行第二次 kill/重启；未动 4096/guard/baseline/23333。

---

## 三、60s 观察数据（t=0…60s）

| t(s) | 桥 CPU% | 线程 | CLOSE_WAIT | TIME_WAIT | healthz | `/v1/agents` | dev14→8770 |
|---|---|---|---|---|---|---|---|
| 0 | 0.0 | 12 | 0 | 42 | 200 / 28ms | 200 / 44ms | 2 |
| 5 | 0.0 | 21 | 0 | 45 | 200 / 1ms | 200 / 2ms | 11 |
| 10 | 7.8 | 12 | 0 | 47 | 200 / 2ms | 200 / 2ms | 2 |
| 15 | 0.0 | 12 | 0 | 50 | 200 / 2ms | 200 / 24ms | 2 |
| 20 | 0.0 | 12 | 0 | 52 | 200 / 20ms | 200 / 3ms | 2 |
| 25 | 0.0 | 10 | 0 | 54 | 200 / 20ms | 200 / 3ms | 2 |
| 30 | 0.0 | 10 | 0 | 56 | 200 / 1ms | 200 / 3ms | 2 |
| 35 | 0.0 | 10 | 0 | 57 | 200 / 2ms | 200 / 19ms | 2 |
| 40 | 0.0 | 10 | 0 | 58 | 200 / 1ms | 200 / 3ms | 2 |
| 45 | 0.0 | 10 | 0 | 58 | 200 / 2ms | 200 / 2ms | 2 |
| 50 | 0.0 | 10 | 0 | 60 | 200 / 2ms | 200 / 3ms | 2 |
| 55 | 0.0 | 10 | 0 | 62 | 200 / 26ms | 200 / 18ms | 2 |
| 60 | 0.0 | 10 | 0 | 59 | 200 / 19ms | 200 / 3ms | 2 |

- **风暴判据**（脚本内）：healthz 非 200 / CPU≥80% 连续两样本 / 线程≥60 连续两样本 / CLOSE_WAIT≥50 且上升 / 桥 PID 消失。
  **全部未触发**；`storm=false`。
- 峰值：CPU 7.8%、线程 21（t=5 启动抖动）、**CLOSE_WAIT 0**、healthz 28ms、`/v1/agents` 44ms、dev-14 连接峰值 11（此后稳定 2 ESTABLISHED）。
- 与事故态对比：事故态 133–136 线程 / 136–243 CLOSE_WAIT / 99.9% CPU；恢复后为 **10–12 线程 / 0 CLOSE_WAIT / 0–7.8% CPU**。

---

## 四、恢复后 dev-14 状态

| 项 | 值 |
|---|---|
| launcher | **15772** |
| vite 5187 | **32568** node.exe |
| CDP 9347 / API 23347 | **23596** electron.exe |
| 共享核 4096 | **8256**（guard 38732，attach 未重启） |
| 共享桥 8770 | **32028**（guard 35144，attach 未重启） |
| 页面 | **http://127.0.0.1:5187/#/agents**（title `Eureka Agent`，readyState complete，body 含 Eureka） |
| `/v1/agents` | 无凭证 **401** / 错 key **403** / 正确 key **200**（count=3） |
| eureka | `agent_1793060750249_ow4i9gbg6`，`model=deepseek:deepseek-flash` |
| `/v1/models` | 200：`deepseek:deepseek-v4-flash / v4-pro / deepseek-flash` |
| 渲染层 | localStorage key sha16 `c492bec74432606e` = cache；页面内 fetch 200 / count=3 |
| runtime_ports | `{bridge:8770,vite:5187,cdp:9347,api:23347,kernel:4096}`；pid=23596、source=lease |
| r9 源哈希 | **11/11 变更前缀匹配**（`source_hashes`） |
| bundle gate | **observed / hmr=false / stable**；fingerprint **`75bd4eb25ea9a4e2f30d049e9f392a255c0f13786e9de19463f2584303758cae`** |
| timeOrigin | **1793188945039.2 ms** = `2026-10-28T20:02:25.039200+08:00`，navType `navigate` |

> 说明：bundle 指纹与事故前 r9 那次（`d0bd480c…`）不同——Vite 依赖缓存/`?v=` 在 dev 重启后会变化；**r9 源码哈希未变**，gate 在窗口内 stable / 无 HMR。以本次 `75bd4eb2…` 作为 L2-LIVE 的基线。

---

## 五、根因线索与残余风险

1. **CLOSE_WAIT 来源**：服务端 8770 的 CLOSE_WAIT 全部属于桥 27100；客户端侧归因为 dev-14 electron 24060（232 FIN_WAIT2 + 4 ESTABLISHED）。dev-14 停止后（客户端进程已死），桥端仍保留 **136 CLOSE_WAIT** —— 说明桥的 handler 在 peer FIN 后未关闭 socket（**服务端泄漏/忙死**），而非单纯客户端未收。
2. **连接风暴**：事故前 dev-14 electron 对 8770 有 222 条连接（221 FIN_WAIT2）。恢复后同一 r9 代码只稳定在 **2 ESTABLISHED**（t=5 短暂 11），**60s 未复现**。因此“r9 renderer 启动风暴”是**候选诱因但未证实**；也可能是一次性启动突发 + 旧桥未回收的叠加。
3. **guard 行为**：`skipped_occupied` / `lock_confirm_occupied` 在“旧桥仍占口但 HTTP 死”时不会杀**自有**占口桥，导致无法自愈。这是 guard 的**保守策略缺陷**（防误杀他实例的桥），本次靠人工单 PID 终止恢复。
4. **生产版 23333** 对 8770 0 连接，排除其作为诱因；未触碰。
5. **残余风险**：若 L2-LIVE 期间再次出现连接风暴/CLOSE_WAIT 堆积，按同一判据立即停 dev-14 并返回闸门包；不要循环杀桥。桥端 handler 泄漏 + guard `skipped_occupied` 建议另立缺陷（U0 桥/guard）。

---

## 六、证据

- `bridge8770_incident_r9.json`（事故态：CPU/线程/CLOSE_WAIT/客户端归因/guard 事件）
- `dev14_up_stop_pre_bridge_recovery.json`（事故前旧 stop 记录；本次停 dev-14 的 stop 记录在 `dev14_up_stop.json`）
- `bridge8770_post_stop_r9.json`（停 dev-14 后、杀桥前：桥仍 99.9% / 136 CLOSE_WAIT）
- `bridge8770_respawn_r9.json`（kill 27100 → 32028 恢复样本）
- `bridge8770_recovery_r9.json`（新桥初验：32028 / CPU 0 / TIME_WAIT only / sidecar）
- `bridge8770_observation_r9.json`（60s 13 样本；storm=false）
- `dev14_up_run_r9_recovery.json`（恢复后 dev-14 run；含 source_hashes/bundle/time_origin/recovery/observation/handoff）
- `dev14_up_run_r9.json`（事故那次 r9 run，保留）
- `prelive_gate_after_recovery_r9.json`（bundle/timeOrigin；observed/hmr=false）
- `test_reports/bridge_stderr.log` / `test_reports/bridge_guardian_events.log`

---

## 七、交 L2-LIVE

**可以交给 L2-LIVE**（dev-14 保留运行；未跑 live 用例、未发 prompt）。条件：

1. 桥 32028 / 核 8256 健康；dev-14 三口 owner ∈ launcher 15772 树。
2. 60s 观察无复现；但事故曾发生一次，L2-LIVE 首轮请**同时监控** 8770 healthz / CLOSE_WAIT / CPU；一旦复发，立即停 dev-14（`--stop`）并返回闸门包，不要循环杀桥。
3. 若 L2-LIVE 前产品文件再变或页面 reload，需重跑 `prelive_gate`（bundle 指纹会变）。
4. 共享核/桥未手动重启（guard 自动 respawn 除外）；baseline 未启动；生产版 23333 未触碰。
