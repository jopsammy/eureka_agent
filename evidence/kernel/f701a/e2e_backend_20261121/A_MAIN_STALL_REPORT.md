# F701-a 后端收口：解除工具上限 + kernel_frame_stall 不误判断流

> 纪律：G0（lelouch）→ popper-sword / popper-sword-coding；先布探针后判定；红归因锚三件套；不把诊断当 KPI。

## 1. 上限清除（launch 源 + 运行期双证）

**旧 guardian（已停）** cmdline 含：
`--env EUREKA_LEASE_TTL_MS=180000 --env EUREKA_TASK_MAX_DEPTH=3 --env EUREKA_MAX_TOOL_ROUNDS=12 --env EUREKA_MAX_MODEL_CALLS=16`

**新 guardian（pid 26876）** cmdline：
`... kernel_guardian --backend prokaryon --port 23349 --truth-db ... --provider-contract ... --model-ref Cherry-deepseek/deepseek-v4-flash --env EUREKA_LEASE_TTL_MS=180000`
→ 三个上限键 **均不存在**（`contains ...: False`）。

**核 server（pid 412，guardian 重生后）进程 env 实测**：
`EUREKA_TASK_MAX_DEPTH=None` / `EUREKA_MAX_TOOL_ROUNDS=None` / `EUREKA_MAX_MODEL_CALLS=None`；`DEEPSEEK_API_KEY present=True`、`EUREKA_MODEL_RUNNER=active`。
→ 代码默认 None（无上限）生效，且 provider 正常。

**改的 launch 源（非只改进程命令行）**：
1. `test_reports/r17/_harness/kernel_launcher_r17.py`：`WINDOW_ENV/WINDOW_CFG` 删除三个上限键（仅留 `EUREKA_LEASE_TTL_MS=180000`）。
2. `modules/模块0_核适配层/kernel_guardian.py`：`sanitize_kernel_env` **强制剔除**这三个键（即便调用方经 `--env`/父 env 传入也不下发——防任何启动链重新注入）。
3. `test_reports/r17/_harness/window_readback_r17.py`：回读 `KEYS` 收敛为 `EUREKA_LEASE_TTL_MS`（与 launcher 一致）。
4. 重启命令留痕：`test_reports/f701a/e2e_backend_20261121/kernel_relaunch_cmd.txt`（guardian 旧 28520 → 新 26876）。

## 2. A_main / kernel_frame_stall 根因与修复

**根因**：桥 SSE 泵的帧活性看门（`_stream_events`）以「活跃回合 >30s 无**领域事件帧**」判 `kernel_frame_stall` 并断流重连。但长 `task`/子会话执行期间，**父会话天然无领域帧**；核其实每 `sse_heartbeat_ms`(15s) 发 `: hb` SSE 注释心跳，可**旧解析器把注释行丢弃**（`_iter_sse_raw` 只取 `data:`），桥因此看不到任何"流活着"的证据 → 合法等待被误判停流 → 断流重连 → 渲染层 tail 延迟（A_main 1.3–15.4s 离群）。**不是调大阈值能修**。

**修复（可观测心跳，不误判，不伪造 terminal）**：
- `u0_kernel_adapter._iter_sse_raw/_iter_sse_events` 新增 `on_line` 回调，**任意行（含 `: hb` 注释/event/id 行）**都上报；`EventStreamHandle.last_stream_activity_monotonic` 记录流活性。
- `u0_http_bridge` 新增 `_sse_stream_alive(handle, now, stall_s)`；在判 `kernel_frame_stall` 前先看「核 SSE 流自身近期是否有行」：**流活着 → 刷新该回合活性、不判停流、不重连**；仅当流自身也静默 >30s（真死）才重连。绝不写事件/terminal。

## 3. 改动文件 + sha256

| 文件 | sha256 | 改动 |
|---|---|---|
| `u0_kernel_adapter.py` | `dcaac1c2…74cf` | `_iter_sse_raw/_iter_sse_events` +`on_line`；`EventStreamHandle.last_stream_activity_monotonic` + `_touch_stream_activity` |
| `u0_http_bridge.py` | `55c17afd…2478` | `_sse_stream_alive`；停流判定前先验核 SSE 流活性（心跳则 defer） |
| `kernel_guardian.py` | `143d5a73…1a93` | `sanitize_kernel_env` 强制剔除三上限键 |
| `test_f37_bridge_liveness.py` | `f46ec6c0…e126b` | +`_sse_stream_alive` / `on_line` 心跳可观测 / `EventStreamHandle` 活性 3 例 |
| `kernel_launcher_r17.py` | `5bb2d9de…5760` | WINDOW_ENV/CFG 去三上限键 |
| `window_readback_r17.py` | `b07ae29c…a74d` | KEYS 仅 TTL |

## 4. 复测（真实核/桥，重启后新代码）

- **≥30s 合法等待不再误判（决定性）**：单个 `task`，子代理用 `bash` 跑 `ping -n 35`（父会话自 tool.call 至 tool.result 静默 ~38s）：父 turn 总时长 **38.95s**，`terminal_reason=completed`，1 tool.call+1 tool.result，**窗口内 `kernel_frame_stall` 计数 = 0**（修复前此形态必触发 30s 停流重连）。证据 `stall_long_task.json`。
- **3 连续 6-task 轮次（child-stop 代理，间隔 6s settle）**：3/3 `completed`，每轮 **6 tool.call + 6 tool.result** 全落账；`kernel_frame_stall=0`；turn 时长 8.25s / 8.22s / 9.29s（含 6 个真实子代理执行）。证据 `three_rounds_6task.json`。
- **3/6/8 并行**：全部 completed，tool.call/result = 3/3、6/6、8/8（ok/真实 error 均落），证据 `tool_sched_after_caps.json`（其中一轮 6-task 有 2 个 `task_failed` 真实 error，仍如实落 tool.result，回合 completed）。
- **上限回归**：默认无上限（≥8 并行 task 不被拒绝；多轮不受固定上限）。

## 5. 单测
- `test_u0_http_bridge.py` + `test_u0_bridge_standalone.py`：92 passed。
- `test_u0_kernel_guardian.py` + `test_bridge_guardian_config.py` + `test_f37_bridge_liveness.py`（含新心跳例）：99 passed。
- `test_f37_bridge_liveness` 新例：`test_sse_stream_alive_uses_kernel_stream_activity` / `test_iter_sse_raw_surfaces_comment_heartbeat_via_on_line` / `test_event_stream_handle_updates_activity_on_heartbeat`。
- 早前：`test_f37_bridge_liveness + sse_pool + http_bridge + terminal_fallback` 144 passed；`test_u0/test_r15_native_*` 109 passed + 14 subtests；terminal adapter harness RED31/GREEN34 PASS。

## 6. 端口 / PID
- kernel guardian：原 **28520**（含三上限 --env）→ 停 → 新 **26876**（cmdline 无三键）；server 由 guardian 拉起（当前 `/api/health.pid` = **412**，guardian 存在 churn，每次重生仍无上限 env + 有 provider key）。
- bridge 8788：原 **35800** → 停 → 新 **29824**（加载心跳感知代码）。
- 未触碰 Cherry 23333 / 共享 23336·8770·8779 / vite / electron。

## 7. 剩余风险
1. **压测级连发下的瞬时 10048**：我在同一进程内**无间隔连发** 3/6/8 + 多轮时，偶发 `WinError 10048`（本地临时端口耗尽）导致 router→shard `EUREKA_SHARD_DOWN` → 该回合 failed（error_code=None，经终态兜底写出）；加 6s settle 后 3/3 全 completed。属负载/端口耗尽鲁棒性，**非本次上限/停流修复引入**，建议后续在 `HttpKeepAlivePool`/连接复用上加固（另案）。
2. **A_main 度量口径**：本次用「prompt→terminal」的整回合时长做代理，非 P5 的 `cluster-terminal.endedAt` 尾部度量；真 P5 复跑需其 F40 harness（本次未跑满 P5 recipe）。`kernel_frame_stall=0` 与 38.95s 长等待不重连是本次修复的直接证据。
3. guardian churn 持续（本栈既有现象），已证重生后 env 仍无上限且 provider 在位。
4. `test_a1_model.py` 等既有注释为历史 mojibake（仅注释，与本次无关）。

## 8. 复算
```powershell
# 上限清除：看 guardian cmdline / server env
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? { $_.CommandLine -match 'kernel_guardian' } | select CommandLine
# 停流不误判（长等待）
python C:\Users\jopsa\AppData\Local\Temp\opencode\stall_long_task.py
# 3 连续 6-task
python C:\Users\jopsa\AppData\Local\Temp\opencode\three_rounds.py
```
