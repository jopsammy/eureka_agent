# F34 长墙 B（guard_window 900s）· G6-L8 独立验证报告（受控 SSE 假 provider）

- 断面：2026-12-03 06:15 (+08:00)
- 角色：**G6-L8 独立验证（≠实现者）**；只读 + 跑装置；**未改产品 / probe / manifest / 锚点 / current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（显式加载；中层拓扑复核：单串行闭合、共享装置窗口、不外派）
- 授权：`--human-approved --approval-ref "user-2026-12-03-f34-15min-special"`
- 隔离：full **offset 311**（vite 5484 / cdp 9644 / api 23644(+1 23645) / kernel 23647 / bridge 9081 / hsg 9090；开跑前实测全 FREE）；共享 23336 / 8770 前后 owner 不变
- 受控 provider：**12599**（开跑前 FREE；SSE 能力版 `fake_tool_provider.py`）
- 证据目录：`test_reports/f34_product_wiring/G6_final/long_wall_311_fake/`

---

## 0. 结论速览（四值）

| 判据 | 四值 | 一句话 |
|---|---|---|
| **B. guard_window（900s）** | **PASS** | bash `sleep(1200)` 真实执行、grant 被消费；f34 守卫在 **silenceMs=900702ms** 仲裁终止；terminal=interrupted、cancelReason.source=arbiter、job_object 清树、orphans=0 |
| P0 preflight | **PASS**（9/9） | `preflight.json` 全 true；provider_model=deepseek-flash |
| adapter（MDLT hard） | **PASS**（rc=0） | `counts.PASS=1, FAIL=0`；manifest_ok=true |
| recipe 整体 | `arms_only` / `NOT_EVALUATED:e2e_not_requested` | 仅跑 preflight+guard_window，未请求 e2e 臂 |

> **controlled-provider 边界**：本结论只验证守卫 / 核 / 进程树 / 授权链，不验证真实模型行为。
> **G1 修复针对性复跑**：310 的根因（守卫 SSE read timeout 15s == 核心跳 15s → 每 ~15s 重连 + readyAtMs 重置 → 前泊门永不满足）在本轮**不再出现**。

---

## 1. G1 修复运行时证据（本复跑的关键）

`wiring_check.json`（起栈后 05:58 读）：
- `effective_sse_read_timeout`: `base_Config_default=45.0` / `f34e_make_args=45.0` / `effective_config=45.0`（start_dev 的 f34e 装配路径实测为 45s，非仅源码常量）
- guard heartbeat：`windowMs=900000` / `tickMs=1000` / `graceMs=30000` / `kernelBaseUrl=http://127.0.0.1:23647`
- guard `stream`：**`lastError=null`、`reconnects=0`**、`readyAtMs = readyFrontierMs = 1796248658869`
- 全程 ~1029s 观测：`readyFrontierMs` **恒为 1796248658869（未重置）**，`reconnects=0`，`lastError=null`（对照 310：`lastError="timed out"`、每 tick 重置）

## 2. 受控 provider SSE 请求 / 响应（`fake_provider.log`）
- `req seq=0 stream=true tools=[...bash...] first=true @05:59:48`
- `resp seq=0 finish_reason=tool_calls stream=true tool=bash`
- 无 seq=1：会话被守卫仲裁终止，核未继续收尾回合（与 310 由 bash 墙击杀后产生 seq1=stop 的形态不同，符合守卫终止语义）

## 3. DUT 执行 / grant 消费
- 真实进程树（`guard_window.json.pids_observed`）：`cmd.exe` **23528** → `python.exe` **35808**，cmdline `python -c import time; time.sleep(1200)`；`observed=true`
- Grant：`grant_id=6d21e4fe-13b8-4148-8d78-9306d58f8b59`，`timeout_s=1200`，`issued_at_ms=1796248788360`，**`consumed_at_ms=1796248788551`（+191ms，consumed_by=consumer）** → `grant_consumed_check.json`

## 4. 守卫仲裁 / 终态实测
`instances/dev-311/f34/events.jsonl` terminated 事件：
- `status=terminated`，`windowMs=900000`，**`silenceMs=900702`**
- `lastActivityType=tool.call`，`action=notify_parent`，`mode=subtree`，`depth=1`
- `result.confirmed=true`，`terminationCause=suspected_hang`，`terminatedBy=cherry_main_action`，`terminationPath=main_action`
- `cancelReason.reason=hung`，**`cancelReason.source=arbiter`**

`guard_window.json` checks 全 true：`silence_near_window` / `terminate_confirmed` / `cancel_source_arbiter` / `pids_gone` / `orphans_zero` / `kill_method_job_object`
- `waited_s=902.8`，`pre_arb_elapsed_s=902.8`，`deadline_reached=false`
- `kernel_state.terminal_reason=interrupted`（truth DB `rm_terminal.reason=interrupted`，`interrupt_id=int_ytjh6iyktiishxwyozfco6ms` 非空；`terminal_event_id=evt_836265415cd64d1d828d1c6c`）
- **非 TX_STOP_TIMEOUT**：证据树内 `TX_STOP_TIMEOUT` 命中 0
- 清树：`bash_kills.jsonl` → `kill_method=job_object`、`tree_kill=true`、`orphan_count=0`、`pids=[23528,35808,33504]`；23528/35808 `pid_exists=false`；`alive_pids=[]`、`orphans=[]`

## 5. 收口 / 清理（精确）
- 停栈：`start_dev.py --stop --json` → `status=stopped`、`ports_released=true`、`health_after` 全 false
- 停 provider：精确 pid **25052**（cmdline 校验 `fake_tool_provider`）→ killed=True
- `cleanup.json`：目标端口 5484/9644/23644/23645/23647/9081/9090/12599 **全 FREE**；共享 23336=25248 / 8770=26840 / 8779=null **前后不变**（`shared_unchanged=true`）
- 残留进程：无 `fake_tool_provider` / `time.sleep(1200)` / `f34_hang_guard` / `dev-311`（仅剩本检查自身的 python/powershell）
- registry：`OFFSET_REGISTRY.md` 无 311 持久登记行（本角色写边界仅本证据目录，与前序 G6-L6/L7 同口径）；端口已 FREE，无持久占用

## 6. 残余 / 诚实标注
1. **controlled-provider 边界**：不验证真实模型；模型行为不在本结论范围。
2. **recipe 范围**：仅 `preflight,guard_window`，`e2e` 未请求 → recipe 整体 `NOT_EVALUATED`，B 四值取 guard_window 臂。
3. **fixture 偏离（test-only）**：任务字面仅 `fake` 一键；实测 probe 创建的会话 model_ref 解析为 `Cherry-deepseek/deepseek-flash`（`source=config.provider`），仅 `fake` 会 `provider_contract_provider_missing`。故在**证据目录内** fixture 补 `deepseek` / `Cherry-deepseek` 三键（均指向 12599）；**未改产品契约**。
4. **probe 内 time_wall.whole_s=300 为探针常量**；实际授权墙 = adapter `--case-timeout-s 1500 --whole-timeout-s 2000`（`actual_elapsed=903.1s`，`overrun=false`，`approved_exception` 已记）。
5. 未做重试：首跑即 PASS，无需重试。

## 7. 证据索引
- `phaseA_start.py` / `phaseA.log` / `wiring_snapshot.json` / `start_dev.stdout.txt`
- `phaseB_wiring_check.py` / `wiring_check.json`（sse=45.0、stream 稳定）
- `phaseC_probe_stop.py` / `phaseC.log` / `adapter_argv.json` / `grant_consumed_check.json` / `cleanup.json`
- `provider_contract_fake.json` / `provider_pid.json` / `fake_provider.log` / `provider_stdout.log`
- `probe_run/`：`preflight.json` / `guard_window.json` / `result.json` / `kill_method.json` / `orphans.json` / `time_wall.json` / `phases.jsonl`
- `adapter_run/`：`summary.json` / `adapter.log` / `01_f34_hang_guard_live_probe.py/{cmd.json,manifest_validation.json,phases.jsonl,...}`
- 实例侧：`instances/dev-311/f34/{events.jsonl,heartbeat.json,time_wall_grants.json}`、`bash_kills.jsonl`、`kernel-data/truth_eureka.db`
