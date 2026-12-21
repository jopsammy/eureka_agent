# A6 / G15 · R-13 收尾叶 · 全栈 live note（三段交接）

> run = `test_reports/f702/a/a6full/run-20261126T121058Z/`
> 叶：R-13（A6 `event: error` 帧全栈 live 收尾）。写面 = 仅本证据目录 + `test_reports/instances/OFFSET_REGISTRY.md`（登记）。**未改产品代码 / 未改 public/ / 未改 modules/**。

## (1) 工程过程

1. 前置：`SubmissionStore()` 只读 import+构造 **可载入**（`ledger_preflight.json`：`load_ok=true`、`count=900`、`exists=true`）——owner 的重复 `sequence=6` 修复已生效，未 `BLOCKED(shared_ledger_corrupt)`。
2. 起**真全栈**：隔离 prokaryon 核（`EUREKA_AEP_MODE=fixed`、min=max=target=**3**，3 个真实 `aep.shard_worker` 子进程）+ **外部真实 `WriteGateway` 进程**（`EUREKA_GATEWAY_WRITE_URL` 指向，核不自起 inline gateway）+ 真实 U0 桥（`u0_bridge_standalone`，`/healthz` 指向本核）+ 客户端**真 HTTP SSE**（非 fake）。
3. 故障 A（断连/可归因）：单会话 exec SSE（`/api/event?session_id=B`）建立 200 后 kill **外部网关进程**（shard/kernel/桥均存活）→ 读面 `/internal/event/query` 失败 → 流内显式 `event: error`，`EUREKA_NOT_READY`。
4. 故障 B（真分片下线）：定位会话 C 所在 `shard-2` → kill 该 shard worker（其余 2 分片存活）→ `POST /session/C/prompt` → **409 `EUREKA_SHARD_DOWN`**。
5. 控制（正常流）：会话 A 单流 + 真模型 turn → 6 帧（含 `session.terminal`），**0 error 帧**。
6. 经 `test_reports/_harness/test_entry_adapter.py` 正式执行：`adapter PASS`、`wall_actual=26.8s`、`orphans=0`、P0–P3 全 PASS/DONE。

## (2) 交接状态

- **四项断言全 `PASS`**（见 `verdict.md`）；总计 `VERDICT = PASS`（叶视，待独立复核）。
- 清理：`kernel`/`bridge` 端口 FREE（23516 / 8816）；kernel `/PID /T /F`、gateway `/PID /T /F`、bridge `--stop rc=0` 均已收；`ports_snapshot.json` 证据在案。
- 未触碰共享核/桥（23336/8770/8779/4096）、人类 Cherry 23333、他路实例。

## (3) 最终结果

- 交付：`MANIFEST.json` / `ledger_preflight.json` / `frames_disconnect.json`（含 error 帧原文 + all_frames）/ `frames_control.json` / `raw_body_disconnect.bin` / `schema_validation.json` / `cleanup.json` / `ports_snapshot.json` / `resources.json` / `verdict.json` / `verdict.md` / `f40/**`。
- 关键证据：error 帧 `code=EUREKA_NOT_READY`、`retryable=true`、`session_id` 已回填、`details={"path":"/internal/event/query"}`；schema 1.0.0 校验 `valid=true`；200 body 内 `HTTP/1.1` 计数=0（无第二状态行）；控制流 0 error 帧。

## 残余 / 诚实边界（未闭合项）

1. **断连帧的时延属性**：kill 上游网关后，exec 读面复用的 keep-alive 连接会被「已死对端」阻塞到 socket 读超时；本装置以 `EUREKA_WRITE_TIMEOUT_S=2`、`EUREKA_SSE_READ_ERROR_BUDGET=1`（既有 env 旋钮）作为受控条件把观测时延压到 ~4.6s。这是**读超时时延**属性，不改变「EOF 前必发显式 error 帧」的 A6 语义（帧仍由产品代码 `_serve_sse` 外层 except 发出）。默认 10s×池内 2 次重试 + 读错误预算 20 下，帧仍会到达但时延显著更大——属可配置时延，不是缺帧。
2. **真分片下线 → SHARD_DOWN 的暴露面**：核 exec 的**事件读面**走 gateway/DB（`/internal/event/query`），不经 shard；故「单分片下线」不会破坏事件流读路，`EUREKA_SHARD_DOWN` 在**执行/控制面**（`POST prompt` 409）暴露，而非 SSE 事件读帧。这是 prokaryon 架构事实（gateway 单写、读面与分片解耦），非缺陷；断言 A2 以「断连帧=NOT_READY ≠ SHARD_DOWN」+「真分片下线（同全栈）=SHARD_DOWN」两条并置证明码判定正确。
3. **独立复核**：本 verdict 为叶视自评，按纪律 `判定 owner ≠ 实现者` → **待独立复核（GN-004 观察）**后方可转全局闭合主张。
