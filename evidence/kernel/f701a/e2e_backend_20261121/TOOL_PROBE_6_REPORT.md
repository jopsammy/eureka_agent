# F701-a 工具调度修复 · 6/8 并行 task 不再丢调用（根因：shard stderr PIPE 未排空）

> 纪律：G0（lelouch）→ popper-sword / popper-sword-coding；先布探针后判定；红归因锚三件套。
> 范围：prokaryon 核（模块 i：aep/ 与 session/）+ 单测；**未改** UI / public / current-note / 其他支线。

## 1. 根因（红归因锚三件套）

**现象**（4 实例 `ses_32uxggc5…`/`ses_kfgxziv4…`/`ses_p4tourc…`/`ses_fbabuvh…`，truth DB 逐事件核对）：
`created(0) → user(1) → status busy(2) → message.assistant(tool_calls_n=6)(3) → part.text(4) → tool.call(5)`，
**此后无任何事件**：仅 1 个 `tool.call`、无 `tool.result`、无子会话、无 `session.terminal`。

```yaml
red_attribution_anchor:
  defect_stack:
    - "aep/pool.py:441-451 spawn_shard: shard_worker 以 stderr=subprocess.PIPE 启动，正常期**无人读取**（仅 _await_ready 失败时 read()）；PIPE 缓冲(64KB)填满后，shard 下一次 stderr 写入即永久阻塞。"
    - "session/execution.py:_probe 上一版无条件 print(..., file=sys.stderr)：每个 tool.call/terminal 追加都写 stderr，加速填满 PIPE。"
  log_line:
    - "kernel_stderr.log：router→shard 大量 `EUREKA_SHARD_DOWN` / socket `TimeoutError`（shard 冻结在 stderr 写，5s 读超时）。"
    - "turn 恰停在 tool.call(5) 之后：worker 在 `_probe('tool.call.appended')` 的 stderr 写阻塞 → 冻结，无法再 append 第 2 个 tool.call / tool.result / terminal。"
  state_snapshot:
    - "DB：tool.call 计数=1，terminal 计数=0，子会话=0；与『线程冻结』一致（非 append 逻辑拒绝：拒绝会写 terminal failed）。"
  attribution_argument:
    - "缺陷来自『shard stderr 管道无消费者』(pool.py) 与『每调用写 stderr 的探针』(execution.py) 的叠加；6 并行比 3 并行产生更多 stderr 写入 → 更易在早期填满 PIPE 而冻结，与『3 正常 / 6 只落 1 个』的分布吻合。"
```

**反事实/验证**：修复后同一 6/8 并行场景，全部 tool.call 立即落账并完成 tool.result + terminal（见 §3）。PIPE 未排空是新核的既有潜伏缺陷，`_probe` 使其可达。

## 2. 改动文件 + sha256（本轮）

| 文件 | sha256 | 改动 |
|---|---|---|
| `aep/pool.py` | `26d4737e…f22401` | **spawn_shard 后启动常驻 stderr 排水线程** `_start_stderr_drain`（读取直到 EOF），根治 PIPE 填满阻塞；不改 stdout 就绪协议 |
| `session/execution.py` | `a57e0c36…04a1b4` | ① `_probe` 默认关闭，仅 `EUREKA_EXEC_PROBE=1` 输出（避免高频 stderr 写入）；② `_reclaim_locked` 接管原子化：**acquire + 落 idle 事实成功之前不 halt/cancel 在飞回合**（失败不改状态、留给下次重试），避免一次失败 reclaim 让回合冻结丢调用 |
| `arms/fake_openai_server.py` | `e0bc964c…a65ec9` | `multi_task(task_calls=N)` 可配（6/8 复测）+ bind 重试（规避瞬时 WinError 10048 抖动） |
| `session/test_a1_model.py` | `440bf6dd…975225` | 新增 `test_six/​eight_parallel_task_calls`、`test_tool_call_append_failure_fails_closed`（注入第 2 次 append 失败→terminal failed，不静默） |

> 上一轮已落（本轮延续）：先 append 全部 tool.call 再执行、解除 3/4/2 上限、turn 租约心跳、终态兜底（`execution.py` `_append_tool_call/_append_tool_result`、`config.py` None 默认、`builtin_tools.py` 深度不限）。

## 3. 复测事件序列（真实核/桥 + 真实模型，代码重启后 pid 32208）

- **6 并行 task**（`ses_r6dyokefruspj2uvtgdvk7ch`）：
  `assistant → tool.call×6(seq4-9) → tool.result×6(seq10-15, 全 ok) → assistant → part.text → terminal completed`；
  子会话 6 个；`record_before_execute=true`。
- **8 并行 task**（`ses_szssjdotk3ddzjl4e4fg4vff`）：
  `tool.call×8 → tool.result×8(全 ok) → terminal completed`；子会话 8 个。
- **3 并行回归**（`ses_r65jgey6swt2bz6c5uonrkil`）：tool.call×3 → result×3(ok) → terminal completed。
- 证据文件：`test_reports/f701a/e2e_backend_20261121/tool_sched_6_8_live.json`。

## 4. 单测
- `pytest session aep` → **268 passed**（含 `test_six_parallel_task_calls_all_recorded_and_terminal`、`test_eight_parallel_task_calls_all_recorded`、`test_tool_call_append_failure_fails_closed`、`test_three_parallel_task_calls_all_recorded_and_terminal`、`test_multi_round_no_default_tool_round_limit`）。
- 无新增固定上限（`MAX_TOOL_ROUNDS/MAX_MODEL_CALLS=None`、`TASK_MAX_DEPTH=None`）。

## 5. 重启 / 端口 / PID
- kernel 23349：原 **3248** → 精确 `Stop-Process -Id 3248` → guardian 重生 **32208**（ready, 7 shards）；后续 guardian churn（当前以 `/api/health.pid` 为准）。
- bridge 8788：**35800**（本轮未改 bridge 代码，未重启）。
- 未触碰 Cherry 23333 / 共享 23336·8770·8779 / vite / electron。

## 6. 剩余风险
1. shard stderr 现已常驻排空（只读丢弃，未落盘）——如需保留 shard 诊断，可改为落文件（本轮未做，避免与日志策略冲突）。
2. 终态兜底对「halt 且无错误」的租约冻结仍交 reclaim（E12 兼容）；但 reclaim 已原子化，失败不再中止在飞回合。
3. `test_a1_model.py` 既有注释为上一轮恢复后的历史 mojibake（仅注释）。
