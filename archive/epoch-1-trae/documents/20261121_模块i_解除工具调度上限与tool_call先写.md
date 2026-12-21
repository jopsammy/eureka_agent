---
timestamp: "2026-11-21 21:20:00"
issue_id: "模块i-20261121-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/config.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/arms/fake_openai_server.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_a1_model.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_governance_entry.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_governance_file_tools.py"
affected_modules: ["模块i"]
---

# 解除工具调度上限 + tool.call 先写 + 终态兜底 + 租约心跳

> 人类裁决（2026-11-21）：非设计分叉，自主修复；新核解除一切工具调度上限，工具调度是最重要能力，必须流畅。

## 第一章：问题分析

**问题现象**：会话 `ses_fdaf7ho7jotrqdma2kokgdpi` 事件为 `created→user→busy→assistant(tool_calls=3×task)→part.text`，**无 tool.call / tool.result / session.terminal**，`/state=idle`，DOM 长期 running。

**影响范围**：所有包含 `task`（或其它长耗时工具）多调用的回合；工具调用事实迟到/缺席，会话可能停在不终态。

**根因分析**：
1. `_run_turn_model` 旧实现先 `dispatch_tool(...)` 再 `_append_tool(...)`；`task` 的 `_run_task` 同步轮询 child 到终态（最长 `EUREKA_TASK_TIMEOUT_S=600s`），阻塞期间**一条 tool.call 都不落**。
2. 长阻塞/长模型调用期间无租约续租；lease 过期后 append/terminal 被 fence 拒绝，会话落 idle 且无 terminal。
3. `_run_turn` 仅对异常写 terminal；取消/append 失败的 `return` 路径无终态。
4. 硬上限 `MAX_TOOL_ROUNDS=3 / MAX_MODEL_CALLS=4 / TASK_MAX_DEPTH=2` 会拒绝工具。

## 第二章：修复方案

- **先写 tool.call 再执行**：一轮内先为所有 `response.tool_calls` append `tool.call`（真实记录模型请求），再 dispatch，后 append `tool.result`（失败也 `ok=false`，不丢调用）。
- **解除上限**：移除轮次/模型调用硬上限（`DEFAULT_* = None`，config 默认 None）；`TASK_MAX_DEPTH` 默认不限（env 正整数才作可选上限）。保留取消/异常/fence/资源兜底，不静默假绿。
- **turn 级租约心跳**：每 ttl/3（≤10s）续租，覆盖长模型/长工具阻塞。
- **终态兜底**：`_run_turn` finally 保证除“已 terminal / 新 turn 接管 / halt 无错误=租约冻结交 reclaim”外，必写真实终态。

**替代方案**：仅把 task 轮询改短/并行——治标不治本（tool.call 仍迟到、租约仍可能过期），否决。

**风险评估**：无固定上限后理论上可长循环；由取消/异常/fence/模型自身停止兜底（人类明确要求）。终态兜底对接 E12 租约回收语义（冻结→idle+lease_expired，不误判终态）。

## 第三章：实现步骤

- [x] `execution.py`：拆 `_append_tool_call`/`_append_tool_result`；重排工具循环（先 call 后执行后 result）。
- [x] `execution.py`：删轮次/模型调用上限拒绝；加 `_start_lease_heartbeat`、`_ensure_turn_terminal`、`_probe`。
- [x] `config.py`：`max_tool_rounds/max_model_calls` 默认 None，env 可选。
- [x] `builtin_tools.py`：`DEFAULT_TASK_MAX_DEPTH=None`，深度默认不限。
- [x] `arms/fake_openai_server.py`：`multi_task` / `multi_round(max_rounds)`。
- [x] `test_a1_model.py`：新增 tool.call 先于 dispatch、dispatch 异常、无上限（6 轮）、env 不拒绝、3×task、终态兜底；同期把陈旧断言（session.status 事件、tool 顺序）重同步。
- [x] `test_governance_*`：read-only agent 写 public 的错误码断言接受 `tool_not_allowed|path_not_allowed`（仍断言被拦截）。

## 第四章：预期效果与验证

**验证方式**：
- 三并行 task_calls（真实核/模型）：3 tool.call（seq 4,5,6）全在 3 tool.result（seq 7,8,9, ok=true）之前，terminal completed（`ses_3ugvypkwlj724yjnbtp5wrqs`）。
- 普通工具：1 tool.call→1 tool.result(ok)→terminal completed。
- 4+ 轮：`test_multi_round_no_default_tool_round_limit` 6 轮不受限、无 TOOL_ROUND_LIMIT。
- 单测：`pytest session` 227 passed；`test_r15_e12_lease_reclaim` 通过（终态兜底不误伤回收）。
- 活体证据：`test_reports/f701a/e2e_backend_20261121/TOOL_SCHED_REPORT.md` + `tool_sched_live.json`。

**回滚方案**：恢复 `execution.py`/`config.py`/`builtin_tools.py` 三文件字节备份即回到“上限 3/4/2 + 后写 tool.call”旧行为；单测 batch 可判。

---

## 补记（第二轮，2026-11-21 夜）：6/8 并行 task 只落 1 个 tool.call

**现象**：6 并行 task（`tool_calls_n=6`）核仅写 1 个 `tool.call`，无 `tool.result`/子会话/`session.terminal`（4 实例，truth DB 逐事件核对）。

**根因**：`aep/pool.py` 以 `stderr=subprocess.PIPE` 启动 shard worker 且**正常期从不读取该管道**；缓冲(64KB)填满后，shard 在下一次 stderr 写入上**永久阻塞** → 回合线程冻结在 `_probe('tool.call.appended')`，无法继续 append。上一轮新增的高频 `[exec-probe]` stderr 打印使其更易触发（6 并行 > 3 并行）。佐证：kernel_stderr 大量 `EUREKA_SHARD_DOWN`/socket 超时（shard 冻结）；DB 止于 tool.call(5)。

**修复**：
1. `aep/pool.py`：spawn 后启动常驻 stderr 排水线程（`_start_stderr_drain`），永不阻塞。
2. `session/execution.py`：`_probe` 默认关闭（`EUREKA_EXEC_PROBE=1` 才输出）；`_reclaim_locked` 接管原子化——acquire+落 idle 成功前不 halt/cancel 在飞回合，失败不中止。
3. `arms/fake_openai_server.py`：`multi_task(task_calls=N)`；`session/test_a1_model.py`：N=6/N=8 全落账 + 注入 append 失败→terminal failed。

**验证**：6 并行 `tool.call×6(seq4-9)→tool.result×6(ok)→terminal completed`；8 并行 `×8→×8→terminal`；3 并行回归通过；`pytest session aep` 268 passed。证据 `test_reports/f701a/e2e_backend_20261121/TOOL_PROBE_6_REPORT.md` + `tool_sched_6_8_live.json`。

---

## 补记（第三轮，2026-11-22）：启动链彻底去上限 + kernel_frame_stall 不误判

**上限**：`test_reports/r17/_harness/kernel_launcher_r17.py` 的 `WINDOW_ENV/CFG` 与 `kernel_guardian.sanitize_kernel_env` 均剔除 `EUREKA_TASK_MAX_DEPTH / EUREKA_MAX_TOOL_ROUNDS / EUREKA_MAX_MODEL_CALLS`；重启后 guardian cmdline 无三键、server env 三键=None。`window_readback_r17.py` 回读键收敛为 TTL。

**A_main / kernel_frame_stall 根因**：桥 SSE 帧活性看门把「活跃回合 >30s 无领域事件」判停流重连；长 task/子会话期间父会话天然无领域帧，而核 `: hb` 心跳注释被旧 SSE 解析器丢弃 → 合法等待被误判、断流重连 → 渲染 tail 离群。

**修复**：`u0_kernel_adapter._iter_sse_raw/_iter_sse_events` 增 `on_line` 回调、`EventStreamHandle.last_stream_activity_monotonic` 记录流活性；`u0_http_bridge._sse_stream_alive` 在停流判定前先验核 SSE 流活性——流活着（近期有任意行含 `: hb`）则刷新回合活性、不重连；仅流自身静默 >30s 才重连。不写事件/terminal。

**验证**：单 task 子代理 `bash ping -n 35`（父静默 ~38.95s）→ completed 且 `kernel_frame_stall=0`；3×6-task 连发（settle 6s）3/3 completed、6+6 全落账、stall=0；单测 `test_f37_bridge_liveness`（含 3 个心跳新例）+ guardian + http_bridge + standalone 全绿。证据 `test_reports/f701a/e2e_backend_20261121/A_MAIN_STALL_REPORT.md`。
