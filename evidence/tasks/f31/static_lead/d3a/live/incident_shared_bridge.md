# 共享桥 8770 故障观测（D3-A S2 运行期 · 2026-10-20）

> **性质**：**外部共享面故障观测**；本组**未重启/未终止**共享桥，未改任何共享配置。
> **影响**：D3-A V8 端到端回合 `fetch failed` → 该项判「当前不可判定」，不计为 S2 seed 缺陷。

## 一、时间线与观测

| 时刻（本地） | 观测 | 证据 |
|---|---|---|
| 16:55:58 | 启动前置检查：8770 OPEN（attach 共享桥） | `launcher.json` / PREFLIGHT |
| 16:56–17:06 | eureka 回合前正常；17:02 chatbox 回合成功（不经桥） | 实例 UI / 日志 |
| 17:07:47 | eureka 回合失败：`fetch failed`（`Eureka invocation failed`） | 实例 `app.2026-10-20.log` |
| ~17:13:11 | 桥日志持续记录 `GET /healthz: ConnectionAbortedError [WinError 10053]` 与 `e35-errsem-invalid` 会话请求 | `modules/模块0_核适配层/data/logs/bridge.log`（673,463,282 B，mtime 近实时） |
| ~17:22 | 单发 `/healthz`：TimeoutError 8s → ConnectionRefusedError → TimeoutError 8s | 本组只读探测（无写入） |
| 17:23 | 收尾：共享 8770 TCP LISTEN（owner 1312，`python -m 模块0_核适配层.u0_http_bridge`，父 8452 standalone launcher）；**未由本组重启** | `run1/cleanup.json` |
| 17:26 | `/healthz` 恢复 200（`kernelChannel=up`，uptime 16h → **未重启**，属瞬时过载/排队） | 只读探测 |
| 17:26–17:29 | 第二跑 V8 **PASS**（eureka 会话 model 绑定 + assistant「OK」） | `run2_inject_v8.json` |

## 二、边界与归属

- 桥进程 **PID 1312**（父 **8452** `u0_bridge_standalone`）为**共享面**，非本组拉起（本组 launcher PID 24236 树已按 `/T` 清理）。
- 本组**只读探测**，未发送重启/终止指令；未改 `bridge_instance.json`（观测时 sidecar 缺失）。
- 桥日志显示大量 `healthz` 连接中止与 `e35-errsem-invalid` 请求——疑为他支线压测/错误语义探针造成的负载面（**未定位到具体支线**，仅登记观测）。
- 共享核 4096 同期 LISTEN（owner 10012；前次记录 owner 21676）——**外部重启观测**，非本组动作。

## 二之二、后续观测（2026-10-21 01:20–01:26，收口批复验批）

| 时刻 | 观测 | 证据 |
|---|---|---|
| 01:17 | 新实例 `dev-12-d3a2` 启动；8770 预检 closed（共享桥已不可用），4096 仍 OPEN | `launcher` 预检输出 |
| 01:20 | eureka 回合被**共享核 lease 不可解析**拦截（`OpenCodeKernelManager.ts:618` 文案）；`kernel_instance.json` 不存在 | 实例 UI + 文件探测 |
| 01:23 | 4096 / 8770 `/health` 均 ConnectionRefused；netstat 4096 行为陈旧 LISTENING（owner 2816 为临时 python，非核） | 只读探测 |
| 01:26 | 收尾：本实例 PID 树 19672 `/T` 清理；5185/9345/23345 closed；**共享面未由本组重启** | `cleanup.json`（该次 verdict=FAIL 因 4096/8770 已不可用） |
| 01:49–01:50 | lease 恢复后第三跑（`dev-12-d3a3`）会话级自愈 PASS；收尾 PID 树 23160 `/T`，三口 closed；**4096 OPEN / 8770 closed** | `test_reports/f31/d3a/fix/live_selfheal_cleanup.json`（verdict=FAIL 仅因 8770 closed） |

**判定**：共享核 lease 缺失 + 桥 8770 不可用属**外部共享面事件**（本组只读；未 kill 10012/1312、未启动 guardian）。D3-A live 复验因此**当前不可判定**；待共享面恢复后单跑。

## 三、处置

1. **不单方重启**（`AGENTS.md §4.15` 共享面纪律）→ 已按「观测 + 登记」处理。
2. V8 待桥恢复后由本支线单跑 `inject_v8.py`（≤5min，单次）。
3. 若桥持续不可用，交接主线按跨支线协同（`cross-branch-coordination`）处理。
