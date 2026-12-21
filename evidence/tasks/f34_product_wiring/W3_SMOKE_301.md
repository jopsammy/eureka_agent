# W3-G5 · f34_hang_guard_live 真实隔离 e2e smoke（offset 301）

- 角色：f34-product-wiring / G5 叶
- 性质：**开发核验**（非正式证据；正式证据由 G6 经适配器复跑）
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载
- 结论：装置可用（preflight/grant/guard_restart 真跑通）；**e2e FAIL**，根因 = f34 守卫对 prokaryon SSE **stream 永不 ready** → 守卫自判 blind/undecidable，未触发仲裁。**不假绿**。

## 1. 起栈（隔离 offset 301）

环境：`EUREKA_SPECTRUM_OFFSET=301` / `EUREKA_ISOLATION=full` / `EUREKA_F34_WINDOW_MS=8000` / `EUREKA_F34_TICK_MS=1000`。

```
python start_dev.py --require-f34-guard --no-cui --json
```

- 结果：`status=ready`，elapsed 50.9s；provider present（Cherry-deepseek）。
- 端口：vite 5474 / cdp 9634 / api 23634(+23635) / **kernel 23637 pid=10620** / **bridge 9071 pid=33684** / hsg 9080 pid=27604。
- `start_dev --status --json`：healthy。
- 领用前六口实测全 FREE；共享 23336/8770/8779、dev-230、dev-231 未触碰。

### 起栈发现 1（G2）：`--require-f34-guard` 未 fail-loud
- start_dev 日志：`f34_e 看护已拉起 pid=21232 reason=spawned_detached_not_ready`；但 `inst/dev-301/f34/` 无 pidfile/heartbeat。
- guard 子进程 stdout：`f34_shared.lock held by another eureka guard`（启动期锁竞争）→ 立即退出。
- `_wire_hang_guard` 把 `launched=true` 当 ok，未把 `ready=false` 作为 `--require-f34-guard` 的失败 → **require 语义未兑现**。

### 起栈发现 2：守卫需 `--watch` 才有 kill→重启
- G2 `ensure_hang_guard` 用 `launch_detached`（无 `--watch`）。为覆盖 guard_restart 臂，本 smoke 用 `probe/launch_guard_watch.py` 以 `--watch` 拉起守卫（short grace：`--grace-ms 1000 --confirm-ms 2000`），supervisor pid 8376，guard pid 37196，heartbeat fresh、kernelBaseUrl=23637。

## 2. probe 与四值

```
python test_reports/f34_product_wiring/probe/f34_hang_guard_live_probe.py --live --offset 301 \
  --arms preflight,e2e,grant,guard_restart --case-id w3_smoke_20261202_214509 \
  --evidence-dir test_reports/f34_product_wiring/runs/w3_smoke_20261202_214509 \
  --window-ms 8000 --case-wall 115
```

| 臂 | 四值 | 说明 |
|---|---|---|
| preflight | **PASS** | 身份/端口/核健康/agent API/eureka/provider=deepseek-flash/guard/输入口/资源 全 true |
| e2e | **FAIL** | 命令已跑（bash_parts=2），但守卫 blind 未仲裁：interrupted=false / arbitrated=false / cancel_arbiter=false / kill_method=unknown |
| grant | **PASS** | approve：grant timeout=600 单次消费、二次 miss、自填指纹绕过被拦；deny/无 grant→clamp 300、awaiting terminate=0 |
| guard_restart | **PASS** | kill guard 37196 → watch 重启 new pid 21464、heartbeat 恢复、核/桥 owner 不变 |
| **overall** | **FAIL** | `arm_failed:e2e`；exit 1；elapsed 47.96s |

model 绑定：`{"providerID":"Cherry-deepseek","id":"deepseek-flash"}`。

### e2e 关键断言实测

- 形态：root(eureka `ses_duwkb…`) + child(general, parentID=root `ses_rcmor…`)；静默 bash 注入 child（`time.sleep(600)`，needle `hgl1796219136173`）。
- `parts_total=3, bash_parts=2`（命令真实发起：`tool_call name=bash`）。
- `bash_part_interrupted=false`；`terminal_arbitrated=false`；`cancel_reason_arbiter=false`；`rm_terminal_reason=null`。
- `parent_delta=0 / root_delta=0`（终止后无裸 user prompt）。
- `heartbeat_fresh=true`。
- `process_tree_cleared=false`、`kill_method=unknown`（无 typed error 证据）。
- `inject_elapsed_ms=42559`（未在窗口内终止）。

## 3. e2e FAIL 根因（产品侧，非探针）

f34 守卫心跳 / 事件：
- `stream: {connected:true, readyAtMs:0, frames:0, lastError:"timed out"}`。
- events.jsonl 连续：`undecidable / blind: stream not connected (lastError=timed out)` 与 `blind: stream stale: now-lastFrame=3585ms > 3x1000ms`。
- 判据代码：`f34_hang_guard._stream_blind` 用 `now-lastFrame > stale_factor*tick_ms`（=3×1000=3000ms）；且 `ready=readyAtMs<=0` 触发 `stream connected but no frames`。

实测端点：
- kernel `GET /api/event`：200，但不发 `server.connected` ready 帧（4s 内无首帧）。
- bridge `GET /api/event`：200，立即 `data: {"type":"server.connected"...}`。
- 守卫连的是 `kernelBaseUrl`（23637）→ 拿不到 ready 帧 → `readyAtMs=0` 恒定；且 `tick=1000` 的 stale 阈值 3s **小于** window 8s → 命令静默 3s 后守卫即判 blind，永不到 8s 判定点。

⇒ 这是 DESIGN_RECON WP-B「prokaryon SSE 活动/ready 映射」缺口：守卫应把桥/核 SSE 视为 ready（或映射 prokaryon 事件），并把 stale 阈值与 window 解耦。**同配置重试无法修复**，故不重试（≤1 次预算未滥用）。

## 4. 探针缺陷修复（run 后）

本次 run 的 `orphans` 误把 kernel 常驻基础设施 `aep.shard_worker` / `conhost` 计为命令树残留（假阴性来源）。已在 probe 增加 `_is_kernel_infra` 过滤（排除 shard_worker/conhost），并将 cmdline 写入 pids 记录。该修复在 G6 正式跑时生效；本次证据保留原样（如需可复算）。

## 5. 收口 / 清理

- 先精确停 watch supervisor 8376、guard 21464；再 `start_dev.py --stop --json`：
  - `status=stopped`，`ports_released=true`；killed start_dev child 20200 / dev 28552 / hsg 27604；guard_stops kernel rc0、bridge rc0（f34 rc2 = 已停）。
- 本实例 7 口 **5474/9634/23634/23635/23637/9071/9080 全 FREE**。
- 共享 **23336(pid 25248) / 8770(pid 26840) owner 未变**；8779/23333 FREE。
- 无 `sleep(600)` 残留；无 dev-301 进程残留；free_mb 15624。

## 6. 阻塞项 / 残余

1. **WP-B SSE ready 映射缺失**（e2e 直接阻断）：prokaryon SSE 无 `server.connected` ready 帧，守卫 readyAtMs=0。
2. **tick/window 耦合**：`stale_factor*tick` (3s) < window (8s) → 守卫先 blind 后判定；需解耦或用更大 tick。
3. **G2 `--require-f34-guard` 非 fail-loud**：`spawned_detached_not_ready` 被当 ok；建议 ready=false 时 fail-loud。
4. **WP-C 进程树 typed error 未取证**：kill_method=unknown；需 WP-C additive 字段或独立证据。
5. **G2 ensure 无 `--watch`**：guard_restart 需 launcher `--watch`；本次由 probe helper 提供。

## 7. 证据 / 快照

- 证据目录：`test_reports/f34_product_wiring/runs/w3_smoke_20261202_214509/`
  （preflight / result / approve_deny / guard_restart / pids / orphans / kill_method / heartbeat / guard_events.jsonl / guard_heartbeat_after.json / kernel_instance / bridge_instance / watch_supervisor.* 等）
- 早期失败起栈证据：`runs/w3_smoke_20261202_213933/`（guard 锁竞争）。
- probe 改前快照：`snapshots/20261202_214152/`（probe SHA256SUMS）。
- 前序装置骨架快照：`snapshots/20261202_212736/`。
