# F701 E0-ARM-HARNESS（arms/）

目标：**解阻 E0** —— 让 `metrics/probe_m*.py`（既有探针，**只读引用，不改一行**）在
**基线臂（opencode 1.19.0）** 与 **处理臂（Prokaryon 模块）** 上用**同一套探针**端到端跑通，
产出可判读的 result JSON 与可清理的实例。

> 本目录是 **观测装配层**，不是产品代码，不改 `opencode/**`、`public/**`、`.eureka/**`、
> `.trae/**`、`modules/**`、`metrics/**`。唯一写面 = `modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/arms/**`。

---

## 1. 拓扑

### 基线臂（`start_baseline`）

```
[run_case.py 进程]
  ├─ fake provider       子进程（无窗；OpenAI 兼容 SSE；无密钥；stdout/stderr → 文件）
  ├─ opencode serve      子进程（隔离 XDG；--pure；无窗；日志 → 文件）
  ├─ mirror 线程          5ms 轮询 opencode DB `event` → sidecar `<run-dir>/arm.db`
  └─ baseline_adapter    本进程内 ThreadingHTTPServer（canonical 前端；127.0.0.1:0）
```

canonical → opencode 翻译表：

| canonical（探针用） | opencode 1.19.0 实际 |
|---|---|
| `POST /session` | `POST /session {}`（200 → `{id}`） |
| `POST /session/{sid}/prompt` | `POST /session/{ocid}/prompt_async`（204） |
| `POST /session/{sid}/interrupt` | `POST /session/{ocid}/abort`（200 `true`） |
| `GET /session/{sid}/state` | `GET /session/status`（`busy`/`retry` → busy；无键 → idle） |
| `GET /session` | 适配器内映射表 + `/session/status` |
| `GET /session/{sid}/message` | `GET /session/{ocid}/message` |
| `GET /healthz` | DB 行数 + 在途计数 + 进程树 RSS 派生 |

`/healthz` 关键字段（基线 = **唯一 executor**，与 `spec §5.1 M4` 一致）：

```json
{
  "ok": true, "pid": <adapter pid>,
  "counters": {"events_appended_total": <sidecar count(*)>, "queue_depth": <inflight prompts>,
               "queue_depth_max": <high-water>, "rejected_total": <4xx/5xx>, "terminal_total": <sidecar session.terminal>},
  "pool": {"n_current": 1, "min_shards": 1, "max_shards": 1, "target_sessions_per_shard": 1,
           "shards": [{"shard_id": "opencode-executor", "pid": <opencode serve pid>,
                       "port": <opencode port>, "sessions_active": <busy>, "rss_bytes": <tree rss>}]},
  "instance": {"offset": <传入>, "http_port": <adapter port>, "pid": <adapter pid>,
               "ports": {"http": <adapter port>}}
}
```

**计数面语义（D-T2 修复后）**：`events_appended_total` / `terminal_total` **一律**来自
sidecar 镜像库（与探针 `--db` **同一文件、同一表**），且由 `mirror.counter_snapshot()` 以
**单条 SQL、单次调用快照**同时取出（消除跨源/跨语句边界差）。基线臂 sidecar 没有
`session.terminal` 行 → `terminal_total` 如实为 **0**。

**`queue_depth` 语义**：= 适配器**在途 prompt 请求数**（已受理、尚未完成；进入 +1 / 完成 -1，
`queue_depth_max` 为本次进程内高水位）。它是**外部可观测的**「已受理未完成」量，不是核内队列埋点。

### 处理臂（`start_treatment`）

```
[run_case.py 进程]
  ├─ WriteGateway        本进程内线程（SQLite = <run-dir>/treatment.db）
  ├─ ExecutionApp/router 本进程内 ThreadingHTTPServer（模块 canonical 面）
  └─ N × shard_worker    模块自管子进程（cwd=modules/模块i_EurekaProkaryon）
```

装配方式参考 `modules/模块i_EurekaProkaryon/session/smoke_e2e.py`（只读引用，不改模块）。

---

## 2. 文件

| 文件 | 作用 |
|---|---|
| `mirror.py` | 5ms 轮询 opencode `event` 表 → sidecar 兼容 `event` 表（单调 / 可续 / 幂等） |
| `baseline_adapter.py` | canonical API → opencode 翻译（含 `/healthz` 派生与自身动作审计） |
| `arm_env.py` | `start_baseline` / `start_treatment` / `stop`（无窗、按 PID 精确清理） |
| `run_case.py` | 用例运行器：起臂 → 调探针 `main(argv)` → `--json-out` → `finally` 清理 |
| `test_arm_harness.py` | pytest 自测（3 案；整轮 ≤180s 代码级墙） |
| `fake_openai_server.py` | 本地确定性 fake provider（既有；本包补了 title 短响应与流式 `Connection: close`） |
| `discover_api.py` / `discovery.json` | opencode 端点与 DB 形状实测留档（既有） |

---

## 3. CLI

```powershell
# 单案（推荐）
python run_case.py --arm {baseline|fixed|adaptive} --metric {M1|M2|M3|M4} ^
  --run-dir <dir> [--samples 40] [--w-ms 200] [--n-sweep 1,10,50,100] ^
  [--steady-ms 5000] [--offset 49|50] [--allow-kill] [--coordination-anchor <path>] ^
  [--manifest <json>] [--baseline-json <json>] [--n-shards 2]

# 自测
python -m pytest test_arm_harness.py -q
```

退出码 = 探针退出码（`0` = PASS；`1` = FAIL；`2` = BLOCKED/TIMEOUT/STALL；`4` = UNDECIDABLE）。
`OVERRUN_REQUEST` → `3`（超 110s，**不降 N**；JSON 见落点）。

代码级墙：整案 110s（`threading.Timer`；超时先清理再落 `OVERRUN_REQUEST.json`，`exit(3)`；
118s 兜底 `exit(97)`）；单步 30s / stall 30s 下传探针（`--step-timeout-s` / `--stall-s`）。

---

## 4. 证据落点（`<run-dir>`）

| 文件 | 内容 |
|---|---|
| `M1|M2|M3|M4.<arm>.json` | 探针 result（`status` / `judgement` / `value` / `selfcheck` / `wall`） |
| `arm_state.json` | 起臂状态（`base_url` / `db` / `pids` / `ports` / `offset`） |
| `cleanup.json` | 清理结果（`kills` / `alive_after` / `ports_released` / `elapsed_s`） |
| `harness_shims.json` | 本包施加的**单点 shim** 及理由（见 §6） |
| `threshold_manifest.harness.json` | **plumbing-only** 阈值（非 prereg 派生；见 §5） |
| `baseline_reference.harness.json` | **plumbing-only** 参考尺度（非实测基线） |
| `arm.db` | 基线臂 sidecar 兼容 `event` 表（探针 `--db`） |
| `treatment.db` | 处理臂真相库（探针 `--db`） |
| `baseline_root/**` | 隔离 XDG 根、opencode/fake 日志、源 DB |
| `OVERRUN_REQUEST.json` | 仅超墙时出现（目标/实测/上限/理由/清理计划） |

---

## 5. 已知偏置（必须随结论一起读）

1. **mirror `appended_at_ms` = 观察时刻，不是核侧原始时刻** ⇒ M1 静止判定偏置
   **≤ 轮询间隔 5ms**（实测单周期 `max_cycle` ≈ 7–9ms，含 SQLite 读/提交开销）。
   这是**观测时钟**，不是伪造：sidecar 只承载外部可观测证据。
2. **mirror `aggregate_id` 重映射**：opencode 自生成 session id，探针用 canonical id 查询 →
   mirror 在写入时把 `aggregate_id` 重映射为 canonical（映射未建立时短暂挂起该行 ≤2s，避免
   写成 opencode id）。**mirror `seq`**：优先复制 opencode 原始 `seq`；若与适配器自身 `arm.*`
   审计行冲突，回退到该 aggregate 的下一个空 seq（保持**连续**，M4 的 `seq_is_gapless` 仍成立）。
3. **基线 `counters.terminal_total` = 0**：opencode 无 durable 终态事实，**如实 0，不伪造**。
   `GET /state` 在 executor 不可达时返回 `terminal(reason=executor_down)`，这是**派生活性
   状态**，不是 durable 终态；账本中只有适配器审计行 `arm.executor_down`（`type` 以 `arm.` 前缀）。
4. **适配器自审行**：`arm.interrupt`（含 `interrupt_id`，供 M1 器械自检检索）与
   `arm.executor_down` 由适配器写入 sidecar，**不冒充核侧语义**，也不生成 `session.terminal`。
5. **fake provider ⇒ `E0-SEM` 不适用**：全部模型输出为确定性假数据，语义等价判定
   （E0-SEM）只能记 `BLOCKED` / `UNDECIDABLE`，不得据本臂结果判语义。
6. **harness 阈值是 plumbing-only**：`threshold_manifest.harness.json` 只证明「探针能跑、
   能判、能产出」，**不是** prereg 派生的正式 `threshold_manifest`；正式判定必须用独立
   threshold_manifest（`prereg.threshold_source_plan`）。
7. **title 通路**：opencode 先跑 title（small model）。实测「中断 title 流」会让下一会话的
   title 流卡死；本包把 `small_model` 指向极短响应（`fake-title`，2 chunk/5ms，可 env 覆盖），
   使 M1 中断落在主 turn 上。这是夹具设计，不是产品行为。
8. **repo 内 run-dir**：基线 opencode 以 `OPENCODE_DISABLE_PROJECT_CONFIG=true` 启动，避免
   继承 `D:\eureka_agent\.opencode\**`（实测会使 title 流在 abort 后卡死）。因此基线臂**不加载**
   仓库的 plugins/agents/MCP/AGENTS.md。

---

## 6. 单点 shim（`harness_shims.json`）

| shim | 何时 | 为什么 | 影响 |
|---|---|---|---|
| `probe_lib.process_table`（仅 M3） | M3 | 本机 297 进程时 psutil 进程表 **≈5.5s/样本**，40 样本必假 TIMEOUT（30s 步墙）；ctypes 版 **≈0.03s**（同为 WorkingSetSize） | 只换 **OS 进程表读取实现**；判据/公式不变 |
| `probe_m4.resolve_target`（仅 M4 基线） | M4 baseline | 基线臂端口 owner 是 canonical 适配器进程，真实 executor 是被它前置的 **opencode serve PID** | 只替换**注入对象解析**；kill / fail-closed / recovery 观测全部原样 |

**M4 注入前断言（harness 侧，2026-11-10 补）**：run_case 在调探针前读取 `/healthz`，断言
`pool.shards[0].pid == opencode_pid` 且 `opencode_pid ∉ owners(4096/8770/23333)`；不成立 →
落 `m4_preflight.json` 并 `exit(2)`（BLOCKED），**不注入**。成立且给了 `--coordination-anchor`
时，run_case 以**实际实例事实**（offset / 端口 / PID / 共享端口 owner / 断言结果 / 时间戳）写该
锚点文件；该文件仍在注入前落盘，供探针与事后复核。

---

## 7. 清理纪律

- 一切子进程 `creationflags=0x08000000`（无窗）；stdout/stderr 一律**文件重定向**，不 `PIPE` 长读。
- `stop(state)` 只按**记录的 PID** 精确终止（先 terminate，超时 kill）：
  `psutil.Process(pid).terminate()/kill()`，兜底 `taskkill /PID`（仅该 PID）。
- **不按进程名/端口模糊杀**；不触碰共享核 4096 / 桥 8770 / Cherry 23333。
- 端口只用随机口或 offset 49/50 段（api 23382/23383）；`stop` 后断言端口释放
  （`cleanup.json.ports_released`），`alive_after` 必须全 false。
- 起臂失败 / 超墙 / 异常同样走清场（`finally` + `OVERRUN_REQUEST` 前清理）。

---

## 8. 实测要点（本包自检）

- 基线 M1（`--samples 2`）：`status=PASS`，`judgement=met`，p50 **≈500ms**（title 完成后 abort
  主 turn + 200ms 静默窗；两次实测 522 / 503.5ms）。
- 处理臂 M3（fixed, 2 shards, `--n-sweep 1`）：`status=PASS`，`mem ≈ 2.6–2.8 MB/session`（本机）。
- mirror：1 会话 1 prompt 后 sidecar `event` 行数 = **7 行**（`seq` 0..6 连续，从 0 开始）；
  `poll_ms=5`，实测单周期 `max_cycle ≈ 1.7ms`（无负载时）— 偏置上界 = 轮询间隔 5ms。
- M2@N=100（fake 2 chunk/5ms）：探针 **24.5s** / run_case 全程 **≈28s**（远低于 110s，未降 N）。
  计数面已改为 sidecar 单条 SQL 快照（见 §5 与 `mirror.counter_snapshot()`），但探针自身在
  **窗口首尾各独立读一次 DB**（`db_rows_start` 在前、`db_rows_end` 在后），稀疏尾流下边界
  1 行即 >1%：实测 `db_growth` 67–73 vs `counter_growth` 66–70（1.5%–4.3%）→ 仍
  `UNDECIDABLE`。**不以改阈值的方式强行转绿**；精确原因与明细见 run_0 证据。
