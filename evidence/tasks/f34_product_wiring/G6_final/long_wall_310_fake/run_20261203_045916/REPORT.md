# F34 长墙 B（guard_window 900s）· G6-L7 独立验证报告（受控 SSH/SSE 假 provider）

- 断面：2026-12-03 05:34 (+08:00)
- 角色：G6-L7 中层独立验证（≠实现者）；只读 + 跑装置；**未改产品 / probe / manifest / 锚点 / current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（已显式加载；中层拓扑复核；单串行闭合、不外派）
- 授权：`--human-approved --approval-ref "user-2026-12-03-f34-15min-special"`
- 隔离：full **offset 310**（vite 5483 / cdp 9643 / api 23643(+1 23644) / kernel 23646 / bridge 9080 / hsg 9089；开跑前实测全 FREE）；共享 23336/8770 未触碰
- 受控 provider：**12599**（开跑前 FREE；SSE 能力版 fake_tool_provider）
- 证据目录：`test_reports/f34_product_wiring/G6_final/long_wall_310_fake/run_20261203_045916/`

---

## 0. 结论速览（四值）

| 判据 | 四值 | 一句话 |
|---|---|---|
| **B. guard_window（900s）** | **UNDECIDABLE**（探针语义：`guard_window_no_termination_observed`；**非 PASS**） | bash 真实执行 `sleep(1200)` 且 grant 被消费，但 f34 守卫**全程未仲裁**：其 kernel SSE 流反复重连（`readyAtMs` 每 ~15s 重置）→ `require_stream` 前沿门永不满足 → `no eligible candidate` |
| P0 preflight | **PASS**（9/9 checks） | 见 §2 |
| 受控 provider 接线（wiring） | **WIRING_OK** | SSE stream=true seq0 → tool_calls(bash) 被核解析并真实起 bash |
| 独臂全绿（非 e2e） | scope=`arms_only` | recipe 未整体评估（未请求 e2e 臂） |

> **适配器 wrapper 状态 = FAIL 属 rc 映射产物，不构成产品 FAIL**：探针 rc=3（UNDECIDABLE），适配器把非零 rc 记为 adapter_status=FAIL；产品四值以探针 `result.json` 为准。
> **controlled-provider 边界**：本结论只验证守卫/核/进程树/授权链，不验证真实模型行为。

---

## 1. 受控 provider 请求/响应（SSE）——全绿

### 1.1 接线 gate（wiring，短命令 `sleep(8)`）→ WIRING_OK
`fake_provider_gate.log`：
- `req seq=0 stream=true tools=[...,bash,...] first=true` → `resp seq=0 finish_reason=tool_calls stream=true tool=bash`
- `req seq=1 stream=true first=false` → `resp seq=1 finish_reason=stop`（bash 结束后的收尾回合）
- `wire_gate.json`：`bash_parts=1`（1.0s 内观测到真实 bash part）；preflight `verdict=PASS`
- 核 env（psutil）：`F701_MODEL_STREAM=1`、`EUREKA_PROVIDER_CONTRACT=<fixture>`、`EUREKA_MODEL_REF=fake/deepseek-flash`、`EUREKA_PROVIDER_ABSENT=null`、`DEEPSEEK_API_KEY=<set>`
- guard heartbeat：`windowMs=900000`、`tickMs=1000`、`kernelBaseUrl=http://127.0.0.1:23646`

### 1.2 长臂（`sleep(1200)`，同一 SSE provider 重启后 seq 归零）
`fake_provider_long.log`：
- `req seq=0 stream=true tools=[...,bash,...] first=true @05:06:08` → `resp seq=0 finish_reason=tool_calls tool=bash`
- `req seq=1 stream=true first=false @05:26:08` → `resp seq=1 finish_reason=stop`（= bash 被 300s/1200s 墙击杀后收尾）

### 1.3 受控 fixture（仅 test，未改产品契约）
`provider_contract_fake.json` 含 providers `fake` / `deepseek` / `Cherry-deepseek`（均 base_url→`127.0.0.1:12599/v1`，映射 `deepseek-flash`）。
> **偏离说明（诚实标注）**：任务字面 fixture 仅 `fake`。实测本实例 model_ref 解析为 `{providerID: Cherry-deepseek, id: deepseek-flash}`（preflight `source=config.provider`），若 fixture 仅 `fake` 将 `provider_contract_provider_missing`。故在**证据目录内**补 `deepseek`/`Cherry-deepseek` 键使接线成立；纯 test 装置，不改产品契约。

---

## 2. P0 preflight（PASS 9/9）
`preflight.json`（probe_run）：target_identity / port_reconcile / kernel_health / agent_api / eureka_state / provider_model / guard_health / input_surface / resource 全 true；free_mb≈6676≥6144；provider_model=deepseek-flash（deepseek_flash=true）。

---

## 3. DUT 执行 / grant 消费（真实发生）

- 命令：`python -c "import time; time.sleep(1200)"`
- 真实进程树（`pids_observed`）：`cmd.exe` pid **24268**（root，`/c python -c import time; time.sleep(1200)`）、`python.exe` pid **26544**（child）
- Grant：`grant_id=23c6c054-...`，`issued_at_ms=1796245568610`，**`consumed_at_ms=1796245568675`（+65ms，consumed_by=consumer）** ⇒ grant 被消费、bash 按 1200s 授权运行
- bash 实际时长：issue→bash 墙击杀 `Δ=1796246768694−1796245568610=1,200,084ms`（≈1200.08s）
- 收割：`kill_method=job_object`、`tree_kill=true`、`orphan_count=0`，`pids[24268,26544,31580]`；终止后 `all_gone=true`、`orphans=[]`
  > **归属澄清**：此 job_object 清树来自 **bash 时间墙（builtin_tools）在 1200s 触发**，**不是** f34 守卫仲裁。

---

## 4. 守卫仲裁：未发生（本次 UNDECIDABLE 的根因）

- `guard_window.json`：`verdict=UNDECIDABLE`、`reason=guard_window_no_termination_observed`、`deadline_reached=true`、`waited_s=1401.0`
- 断言实测值（**均未达成**）：
  - `silence_ms=null`（期望 ≈900000）
  - `terminal`：kernel `terminal_reason=completed`（**非 interrupted**）
  - `cancelReason`：`guard_arbitration.found=false`，`cancel_reason=null`（**非 source=arbiter**）
  - `checks`：`silence_near_window=false` / `terminate_confirmed=false` / `cancel_source_arbiter=false`（`pids_gone/orphans_zero/kill_method_job_object` 为 true，但来自 bash 墙而非守卫）
- 守卫侧证据（`instances/dev-310/f34/`）：
  - `events.jsonl` 仅 1 条 `started`，**零 arbitration 事件**
  - `heartbeat.json`：`sessions=4`、`eurekaRootIds` 含本长臂 root（守卫**看得见**会话），但 `decision={kind:none, reason:"no eligible candidate"}`；`stats.events_emitted=1`、`ticks≈1600`
  - `stream`：`connected=true` 但 `framesSinceConnect=0`、`lastError="timed out"`、`readyAtMs≈connectedAtMs≈当前时刻`（每 tick 都在重连）

### 4.1 根因（源码+实测）
1. 核 SSE 心跳 `sse_heartbeat_ms` 默认 **15000ms**（`modules/模块i_EurekaProkaryon/session/config.py:95`）。
2. 守卫 SSE 读超时 `sse_read_timeout_s` **硬编码 15.0s**（`modules/模块0_核适配层/f34_hang_guard.py:292`，standalone 亦 15.0）。
3. 实测核 `/api/event` 首个心跳注释 `:` 在 **15.27s** 才到（`sse_heartbeat≈15s`）⇒ 守卫 15.0s 读超时**先于心跳触发** → 重连。
4. `EventStreamReader.on_connect` 每次连接都 `ready_at_ms = now`（`f34_hang_guard.py:996`）；`_candidate` 的 `require_stream` 前沿门要求 `at_ms − max(seeded_at_ms, readyAtMs) ≥ window_ms(=900s)`（`f34_hang_guard.py:1842-1853`）。
5. 因流每 ~15-20s 重连、`readyAtMs` 随之重置，该不等式**永不成立** → 每 tick 返回 `"stream frontier warm-up"` → `candidates=[]` → `decision.kind=none / no eligible candidate` → 守卫从不 `terminate`。

> 即：**默认配置下**（heartbeat 15s == guard read timeout 15s），f34 守卫无法仲裁任何“真静默”会话——静默越久越无法仲裁（与 http_api.py 内关于 write_timeout 必须 > heartbeat+margin 的既有不变式同源问题的读侧版本）。

---

## 5. 收口 / 清理（精确）
- 停栈：`EUREKA_SPECTRUM_OFFSET=310 EUREKA_ISOLATION=full python start_dev.py --stop --json` → `status=stopped`、`ports_released=true`、guard_stops kernel/bridge/f34 rc0、health_after 全 false
- 停 provider：精确 pid **8028**（cmdline 校验 `fake_tool_provider`）→ killed
- 端口复核：5483 / 9643 / 23643 / 23644 / 23646 / 9080 / 9089 / 12598 / 12599 **全 FREE**
- 共享面：23336 owner=**25248**、8770 owner=**26840**（前后不变，本次未触碰）；8779=None
- 残留进程：bash 墙 pids 24268/26544/31580 已消失；无 `fake_tool_provider` / `sleep(1200)` 残留
- registry：本人写边界仅限本证据目录，**未写 OFFSET_REGISTRY.md**；端口已 FREE，无持久占用

---

## 6. 残余 / 未闭合（不伪填）
1. **B guard_window 产品断言未验证**：terminal=interrupted / silenceMs≈900s / cancelReason=arbiter **均未发生**（守卫未仲裁）。
2. **守卫 SSE 心跳/读超时边界缺陷**（根因，产品侧）：guard read timeout(15s) ≤ 核 heartbeat(15s) ⇒ 静默期流抖动 + `readyAtMs` 重置 ⇒ 前沿门永不过。建议：守卫读超时须 `> heartbeat + margin`（对齐 `config.sse_write_timeout_s` 不变式），或核侧设 `EUREKA_SSE_HEARTBEAT_MS < guard timeout`。
3. **未执行重试**：默认配置下上述为确定性边界竞争，原样复跑只会复现；而改 `EUREKA_SSE_HEARTBEAT_MS`（如 5000ms）虽可能隔离出“仲裁逻辑本身是否在 900s 触发”，但属**非默认配置**，会掩盖默认配置下不可仲裁的缺陷，故本次不采用（留作后续产品修复后的定向复跑）。
4. **handler 归因**：`kill_method=job_object` / `orphans=0` / PID 消失均成立，但归属 **bash 1200s 墙**，不可记作守卫仲裁成果。
5. 本报告为 **controlled-provider 边界**结论：provider 接线、bash 执行、grant 消费、进程树收割全绿；守卫 900s 仲裁未达成。

---

## 7. 证据索引
- `wire_gate.py` / `wire_gate.json`（P0 + 核 env + wiring OK + guard heartbeat）
- `stream_gate.py` / `stream_gate.json`（model_runner × SSE：stream=True seq0→tool_calls，309 `model_stream_incomplete` 阻断已消除）
- `start_provider.py` / `provider_pid_long.json` / `fake_provider_gate.log` / `fake_provider_long.log`
- `provider_contract_fake.json`（受控 fixture，仅 test）
- `probe_run/`：`preflight.json` / `guard_window.json` / `result.json` / `kill_method.json` / `orphans.json` / `phases.jsonl` / `time_wall.json`
- `adapter_run/`：`summary.json` / `adapter.log` + 单案证据（墙/资源/清单校验）
- 实例侧：`test_reports/instances/dev-310/f34/{events.jsonl,heartbeat.json,eureka_guard.log}`、`bash_kills.jsonl`、`f34/time_wall_grants.json`
