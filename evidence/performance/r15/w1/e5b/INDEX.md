# R15 W1-E5b · terminal 投递缺口取证（只读）· 证据索引

> 叶：`R15 W1-E5b`（R15 中层派发）。角色：只读取证；未启 dev / 未重启桥或核 / 未写共享面 / 未改产品代码。
> 三值总表与数字：`verdict.json`；归因报告：`.trae/documents/20261118_模块0_terminal投递缺口取证.md`。
> 本索引不宣称产品红/绿；`UNDECIDABLE` 合法。

---

## 0. 一句话

**核侧已发布、桥侧未投影**：durable `session.terminal` 在核 opencode-compat `/event` 上被改名为 `session.idle` 且丢掉 envelope 元数据（`appended_at_ms`/`seq`/`durable`），模块0 适配层 TX-MAP 因无法派生 `confirmed_at` 而 fail-closed，最终**静默降级**为普通 `session.status(idle)`；桥的 BP-3 tracker 从未见到 terminal-bearing 输入。

---

## 1. 证据清单（本目录）

| 文件 | 内容 | 复算 |
|---|---|---|
| `verdict.json` | P-1..P-5 三值 + 计数 + file:line | — |
| `e5_cases.json` | E5 28 案 `sid_kernel` / `sid_cherry` / valid / status | `python q1_truth.py` 生成 |
| `db_case_map.json` | 每案 → truth DB `session.terminal`（event_id/seq/durable/appended_at_ms/reason） | `python q2_outbox.py` |
| `sse_case_analysis.json` | 每案独立 SSE 的 type 直方图 + 相对 terminal 的帧时序 | `python q4_sse.py` |
| `q1_truth.py` | event 表/类型计数、事件列、E5 sid 对齐 | 只读 `mode=ro` |
| `q2_outbox.py` | outbox 抽样 + 每案 durable 事件尾序列 | 只读 |
| `q3_outbox_stats.py` | outbox 全量 status 分布 | 只读 |
| `q4_sse.py` | `trace/*/sse.jsonl` 汇总（唯一已落盘 SSE 源） | 只读 |
| `q5_f02r9b.py` | 主进程 `F02R9B` 的 stage/source 直方图（每案） | 只读 |

上游证据（未被本叶修改）：
`test_reports/r15/w1/e5/{README.md,incidents.md,aggregate.json,analysis/attribution.json,cases/*/case.json,trace/*/sse.jsonl}`
`test_reports/r15/_harness/e5/{trace_sidecar.py,run_e5.py,f02deep_common_r11.py}`
桥日志：`test_reports/instances/dev-58/logs/bridge.log`（campaign 代 gen 21836）
主进程日志：`test_reports/r15/_harness/e5/dev62_e5_stdout.log`

---

## 2. 关键数字（可复算）

- truth DB `event` = 1988 行；`session.terminal` = **246** 行（全部 `durable=1`）；E5 相关 23 个 sid 各 1 条（21 valid + c23 + c90）。
- `outbox` = 1988 行，**全部 `pending`、`published_at_ms=NULL`、`attempts=0`**（terminal 246 条同）→ outbox 不是 live 通道，**不能**用作「核未发布」的判据。
- E5 独立 SSE（`trace/*/sse.jsonl`，订阅 bridge `/api/event`）**只落盘 3 类**：`session.status` 17205 / `session.created` 8893 / `server.connected` 257；`session.terminal` = 0。
  - ⚠ 器械事实：`trace_sidecar.py:155-161` 只记录白名单 type（`session.status|server.connected|session.created|session.terminal`）或带 `status∈busy/idle/retry` 的帧 ⇒ **无 `status` 字段的 terminal-bearing `session.idle` 会被丢弃**。故「0 terminal-bearing idle」不能只看 sse.jsonl。
- 主进程 `F02R9B` = 21654 条；`source` 只有 `status=19291` / `null=2363`；**`terminal` = 0、`idle_terminal` = 0**（`MirrorEventSource` 定义见 cherry `EurekaAgentService.ts:4068`）。这是补足上一条盲区的第二证据源。
- 桥日志 `SSE 桥接流断流` = **916** 条（11:02–11:39 每分钟 8–28 次；`kernel_eof`/`kernel_error` 退避重连），`kernel_frame_stall` = 2。桥日志**没有**逐帧 terminal 收/转记录（`terminal` 关键字命中仅 409 `EUREKA_SESSION_TERMINAL` 的治理 push 拒绝）。

---

## 3. 时序证据（核侧已发布）

同一 sid 的 `session.status/idle` 相对 durable terminal `appended_at_ms`：

| case | rel(ms) | 说明 |
|---|---:|---|
| c09 | **+53** | 近实时（随后 +7432ms 为整段重放） |
| c04 | **+76** | 近实时（随后 +7747ms 重放） |
| c13 | **+121** | 近实时（随后 +7032ms 重放） |
| c14 | +314 | 近实时 |
| c17 | +350 | 近实时（随后重放） |
| c23 | +472 | （非 valid，仅交叉） |
| c02/c03/c05/c07/c11/c12/c16/c18/c20/c21/c24/c25/c26 | +1199..+7311 | 与 `session.created+busy+idle` 重放三元组同刻到达 |

结论：核 store-tail SSE 能近实时读到 durable terminal（**排除「核未 live 发布」**）；大延迟 = 订阅断流后从 seq 0 重放（916 次断流为旁证），与本缺口**不同源**。

---

## 4. 未越界声明

- 只读 SQLite（`file:...?mode=ro`）、只读文件、未发任何 HTTP 业务请求（连 `/healthz` 也未需要）。
- 未启 dev、未重启/停止桥或核、未 kill 进程、未向共享核发 prompt 或建 session。
- 写入面仅：`test_reports/r15/w1/e5b/**` 与 `.trae/documents/20261118_模块0_terminal投递缺口取证.md`。
