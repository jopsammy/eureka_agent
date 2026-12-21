# R15 W1-E14 · A-2 / A-3 全独立栈复测（新核 E9+E12 / 新桥 E6+E10 / n=21）

> 叶：`R15 W1-E14`（R15 中层派发；R-D=B，A-2/A-3 补跑；人类跑前授权 ref `R15-RD-n21`；**不授权单轮 >5min**）。
> 栈：**全独立**——隔离测试核 23334（新码）/ 专用桥 8772（新码）/ dev-64（offset 64：vite 5237 / cdp 9397 / api 23397）。
> 共享面 **8770 / 23336 / 23333 / 4096 全程只读 attach，未启动/未停止/未重启**。
> 模型 `deepseek:deepseek-flash`（bridge `/healthz.kernel_backend.default_model`）。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40；case 120s / whole 120s / step 30s / stall 30s / avail floor 6144）。
> **本文件是叶自述，不宣称 R15 闭合、不替代 GN-004 / 中层验收。**

---

## 0. 结论先行（三值）

| 判据 | 结论 | 一句话 |
|---|---|---|
| **A-2** | **FAIL** | canonical/terminal **确实在生产**（逐案 `terminalCanonicalEmitted` +1..3，累计 42；`terminalProjectionUnavailable=0`；`terminalHistoricalSuppressed=0`），镜像也 **21/21 收到终止清 busy**；但结算分支 **0/21 是 `branch=fast`**（20× `bounded-fresh` + 1× `fallback-fresh`），且 21/21 的终止清 busy 都发生在 **帧发射之后**（+210ms … +8085ms）。结算由 **bounded fresh 复核（每案 `readCoalesceFreshRequests=1`）**驱动，不是 canonical/terminal 驱动的 fast 分支；也**不是** fallback/reseed 主路径（`fallback,ageMs>=1200` 仅 1/21 = c28 age 5365，已逐例登记）。 |
| **A-3** | **FAIL（n=21）** | n=21 / p50 **65.0ms** / p95 **196.0ms** / max **234.0ms**；≥100ms **4 例**（100/109/196/234），全部逐例归因到具体段。p95>100ms ⇒ FAIL。**不得**用 p50 冒充。 |
| **A-1** | **不测** | 共享核未重启（未授权），保持 `BLOCKED(shared_core_restart)`；本回测不作 A-1 证据。 |

---

## 1. 前置门 / 归属三源 / 器械自检

| 项 | 结果 |
|---|---|
| 实例归属三源 | `OFFSET_REGISTRY.md`（offset 64 领用行）+ `test_reports/runtime_ports_dev-64.json`（vite 5237 / cdp 9397 / api 23397 / bridge 8772 / kernel 23334）+ 实际 owner（5237=`35144`、9397/23397=`36292`）一致 → `gate/ownership.json` `ok=true` |
| 端口 | 实例三口 + 专用桥 8772 + 隔离核 23334 均由本叶自起；共享 8770(`28480`)/23336(`9712`)/23333(`19856`)/4096(空) 前后一致 |
| 专用桥 | `/healthz` 200；`kernel_backend={backend:prokaryon, base_url:http://127.0.0.1:23334, source:explicit, default_model:deepseek:deepseek-flash}`；`terminalPump*` / `terminalCanonicalEmitted` 可读（`preflight.json → bridge_counters_readable.ok=true`） |
| 隔离核 | `/healthz` 200 + `/session/status` 200；data/DB 全隔离：`kernel-data/truth_eureka.db`、`kernel-data/settings.json`、`kernel-data/logs/**`、`kernel-data/kernel_config.json`（`gate/kernel_launch.json`） |
| 就绪门 8/8 | CDP 200、store_ready、route `#/agents`、textarea>0、madoka=`eureka`（真实 UI 点击 chatbox→eureka）、model_pinned、agent API 200、kernel `/session/status` 200（`gate/readiness.json`） |
| 资源 | 起栈前 avail **10636MB**；campaign 期间最低 **5829MB**（低于 6144 的窗口内 F40/run 门 `BLOCKED(resource_avail_low)`，未注入）；清理后 **10613MB** |
| 器械自检（valid 21/21） | 注入：nonce 在隔离核 truth DB 可检索（`needle_found=2`）；DOM：锚点命中 >0；进程：实例三口 owner ⊂ 自起 PID；观测：`stages_n>0`、`raw_bytes>0` |
| 红先证 | `redfirst.json ok=true`：A-3（p95 分布红 / n<21 红）、A-2（全 fallback-1200 红 / fallback 主流红）反事实断言 + 正向断言齐备 |

无效案（32）及原因：`ui_anchor_zero_no_render_defect_claim` 9、`sample_wall_55s` 6、`route_mismatch` 4、`child_cherry_map_missing` 3、`sample_wall_53.9s` 1、空 reason（样本无 status）9；F40 侧 `BLOCKED` 6（均为 `resource_avail_low`）、`STALL` 3（c12/c15/c40，适配器 30s 无 heartbeat）、其余 PASS。**无效案不计入判据，也未写成产品红/绿。**

---

## 2. A-2：canonical/terminal 计数 与 结算分支

### 2.1 专用桥计数器（`/healthz.bridgeCounters`，cleanup 前快照 `bridge_health_final.json`）

```text
terminalNativeFrames            176
terminalCanonicalEmitted         73     (逐案 +1..3；valid 样本内合计 42)
terminalLegacyEdgeEmitted        73
terminalProjectionUnavailable     0     (无 fail-closed 投影)
terminalDuplicateSuppressed      30
terminalHistoricalSuppressed      0     (无历史回放)
terminalPumpConnects           1868
terminalPumpReconnects         5753
terminalPumpBackfills          5753     (cursor 走 last-event-id，不回放)
terminalPumpGaveUp                0
terminalPumpCursorModes  {full:1, last-event-id:1867}
terminalCursorSkipped            82
terminalPumpCursorFallback        0
terminalNativeUnavailable      3678     (原生泵建连失败/重连频繁 → 残余)
readCoalesceFreshRequests        21     (每 valid 案 = 1)
```

代码锚点：计数定义/快照 `modules/模块0_核适配层/u0_http_bridge.py:7597-7612`；native pump 计数 `:4402-4407`。

### 2.2 结算分支（21 valid）

| branch | 数量 | 说明 |
|---|---:|---|
| `fast` | **0** | 结算时从未出现 |
| `bounded-fresh` | 20 | `used=1, polls=2, result=false`（bounded fresh 复核） |
| `fallback-fresh` | 1 | c28 `ageMs=5365`（≥1200，逐例登记） |

- `terminal_clear`：**21/21 valid 均有**（`source=idle_terminal`），但 **21/21 都发生在 `t_frame_emit` 之后**（+210ms / +1613ms / +8085ms / +1035ms …）。
- `branch=fast` 只在**无效样本**出现（c17 age=514、c34 age=52，均 DOM 锚点 0 不计入判据），valid 内 0 次。
- 因此：canonical/桥/镜像链路的“能产出 + 能清 busy”成立；**但结算并不等待它**——结算由 bounded fresh 复核产生；`branch=fast` 始终不可用。
- **A-2 = FAIL**（判据字面：canonical/terminal 驱动的 `branch=fast` 必须出现）。同时记录：本批**不是**由 `fallback, ageMs>=1200` 主导（1/21 少数）。

---

## 3. A-3：`post_idle` 分布与逐例归因

`post_idle := t_frame_emit − first_confirm_poll_end`（R14-B 预注册口径，沿用）。

n=**21**；min **0.0** / p50 **65.0** / p95 **196.0** / max **234.0**（ms）。全部值（升序）：
`0, 58, 58, 59, 60, 60, 62, 63, 64, 64, 65, 65, 69, 70, 71, 75, 77, 100, 109, 196, 234`

### 3.1 全部 ≥100ms 样本与归因段（4 例）

归因窗口严格限定在 `[first_confirm_poll_end, t_frame_emit]`；绝对锚：`kernel_clear_abs = t_decide + kernel_clear_ms`（旁路直连核 `/session/status` tracer）。

| case | post_idle | 归因段 | 证据 |
|---|---:|---|---|
| c03 | 100 | **主进程 fresh 复核** | `readCoalesceFreshRequests=1`、`freshBypasses=1`、canonical Δ=2；kernel clear 62.2ms 在 poll 之前（`kernel_clear_abs=…360728 < first_poll=…360730`，不在窗口）；终止清 busy 在帧后 +210ms |
| c07 | 109 | **核 busy 清除** | `kernel_clear_abs` 落在窗口内：poll 后 **+42ms** 清 busy，再过 **67ms** 帧发射；终止清 busy 在帧后 +1613ms |
| c16 | 196 | **核 busy 清除** | poll 后 **+70ms** 清 busy，再过 **126ms** 帧发射；终止清 busy 在帧后 +8085ms |
| c18 | 234 | **核 busy 清除** | poll 后 **+69ms** 清 busy，再过 **165ms** 帧发射；终止清 busy 在帧后 +1035ms |

> renderer long task **不构成** post_idle 的组成段（`t_frame_emit` 取自主进程 dev stdout；`B_render` 是帧后渲染，另计）。因此本批不把 renderer 作归因，也不把 p50 冒充 p95。

### 3.2 判读

- 与 E5R（shared kernel，n=8，p50 1017.5 / p95 1479.6 / 全样 ≥393ms）相比，**新栈把 post_idle 主分布压到 ~60–77ms**（18/21 <100ms），失败仅来自 **4 个尾部**。
- 尾部两段：① **核 busy 清除落在 poll 之后**（c07/c16/c18，42–70ms 后清，再 67–165ms 才发帧）；② **主进程 fresh 复核**（c03）。canonical/终止送达仍晚于帧（+0.2s…+8.1s），但**已不进入 post_idle 关键路径**（结算不等它）。
- **A-3 = FAIL**（p95 196ms > 100ms）；n=21 满足统计口径，不是 UNDECIDABLE。

---

## 4. 栈证据（PID / 端口 / 时序）

| 面 | PID | 端口 | 备注 |
|---|---|---|---|
| 隔离测试核（新码） | **40832** | 23334 | `server.py --config kernel-data/kernel_config.json`；truth DB/settings/log 全隔离 |
| 专用桥（新码） | **39112** | 8772 | guard pid **37136**；sidecar `test_reports/instances/dev-64/logs/bridge_instance.json` |
| dev-64 launcher | **8600** | — | electron **36292**（9397/23397）；vite **35144**（5237） |
| 共享（只读） | 28480 / 9712 / 19856 | 8770 / 23336 / 23333 | 前后 owner 完全一致；4096 从未监听 |

- 核 timing（bridge `kernel_timing`）：`A_main_kernel` count=22、sum=786.5ms（≈35.7ms/次）、confirmed 22/22、unconfirmed 0、timeout 0。
- mirror 清 busy 时序：以 c01 为例——`first_confirm_poll_end=…205822` → `t_frame_emit=…205885`（63ms，bounded-fresh false）→ `mirror evt idle=…205889` → `idle_terminal=…205890`（**帧后 +5ms**）；c16 该间距 +8085ms（Pump 原生通道残余不稳定）。

---

## 5. 时间墙 / 资源 / 清理 / 台账

- 批（每命令）耗时（s）：起核 4.7；桥 93.6（import 失败）→ 92.9（backend 错误，停止）→ 18.2（重起成功）；起 dev 64.7；就绪门 <180；
  案例批：67.9 / 210.0 / 206.3 / 208.6 / 215.5 / 214.6 / 213.7 / 233.6 / 242.9 / 238.7 / 217.9 / 239.2 / 221.2 / 135.0 / 158.7 / 122.0 / 191.2 / 207.1 / 207.9 / 178.3。
  **无 >300s；无 >5min 单轮。** 单案 F40 wall 0.3–102.7s（≤120s），STALL 3 例（75–77s）为适配器 stall 触发，非产品。
  total：15:08:05（起核）→ 16:28:05（清理完成）≈ **80 分钟**（含外部内存门等待与 3 次无效/重试批）。
- 资源：起栈前 avail 10636MB；最低 5829MB（`BLOCKED(resource_avail_low)`，未注入）；F40 RSS 实测 adapter ≤28.4MB / child ≤143.6MB（`f40/*/resources.json`，远低于 1024MB）；清理后 10613MB。
- 清理：精确 PID 树 `taskkill /T /F`（dev）+ `u0_bridge_standalone --stop`（guard 37136 / bridge 39112）+ `kernel_launcher --stop`（kernel 40832）；5237/9397/23397/8772/23334 全 FREE；共享 8770/23336/23333/4096 owner 不变；residue 空；`cleanup_final.json verdict=PASS`。
- offset 台账：`test_reports/instances/OFFSET_REGISTRY.md`（64 领用 + 释放两行）。
- 变更档：`.trae/documents/20261118_模块0_A2A3_n21.md`（issue `模块0-20261118-15`）。

---

## 6. 证据目录（可复算）

| 内容 | 路径 |
|---|---|
| 结论 / 本文 | `test_reports/r15/w1/e14/README.md` |
| 聚合（样本→文件→指标→复算命令） | `aggregate.json`（`python test_reports/r15/_harness/e14/run_e14.py --aggregate`） |
| 前置/归属/就绪 | `preflight.json`、`gate/ownership.json`、`gate/readiness.json`、`gate/kernel_launch.json`、`gate/launch_dev64.json` |
| 每案 | `cases/<id>/case.json` / `instrument.json` / `truth.json` / `frames.jsonl` / `timeline.json` |
| 逐帧旁路 | `trace/<id>/kernel_status.jsonl`、`sse.jsonl`、`sidecar.out.log` |
| F40 九件 | `f40/<case>/01_probe_r15_e14.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}` |
| 专用桥 | `bridge_health_final.json`；`bridge_guard_stdout.log`、`bridge_stderr_8772.log`、`bridge_events_8772.log` |
| 隔离核 | `kernel-data/kernel_config.json`、`kernel-data/logs/kernel_e14.log`、`kernel-data/truth_eureka.db` |
| 清理 | `cleanup.json`、`cleanup_final.json`、`cleanup_kernel.json` |
| 事件 | `incidents.md` |
| 运行器/探针 | `test_reports/r15/_harness/e14/{run_e14.py,probe_r15_e14.py,f02deep_common_r11.py,trace_sidecar.py,redfirst_e14.py,launch_dev64_e14.py,kernel_launcher_e14.py,diag_worker.py}` |

**复算命令**：
```powershell
python test_reports/r15/_harness/e14/run_e14.py --aggregate
python test_reports/r15/_harness/e14/run_e14.py --redfirst
```

---

## 7. 未闭合 / 需中层裁决（选择题）

| # | 事项 | 选项 |
|---|---|---|
| U-1 | **A-2 口径**：canonical 计数/镜像清 busy 均达，但 `branch=fast` 0/21；结算改为 `bounded-fresh`（每案 1 次 fresh 复核），终止清 busy 总在帧后 | **A** 维持字面 FAIL（现状）；**B** 由中层/人类确认「bounded-fresh 复核 + 终止清 busy 事后到达」是否算满足 A-2 意图（若算，改判据再复算，无需重跑）；**C** 另立叶改结算，使 fast 在结算时可用（需产品改动，本叶不做） |
| U-2 | **A-3 尾部**：4/21 ≥100ms；3 例归因「核 busy 清除」落在 poll 后 42–70ms 再 67–165ms 发帧 | **A** 维持 FAIL；**B** 另立核侧叶查「confirm poll 后清 busy 的 67–165ms 延迟」；**C** 重定 p95 口径（不建议） |
| U-3 | **原生泵不稳定**：`terminalNativeUnavailable=3678` / `reconnects=5753` / `sseWriteDrops=522`；cursor 已防回放（`historicalSuppressed=0`、`gaveUp=0`）但重连 churn 仍在 | **A** 仅登记（本叶不改产品）；**B** 另立桥侧叶查 native pump 重连根因；**C** 暂不处理 |
| U-4 | **无效案比例**：53 attempted / 21 valid；主因 `ui_anchor_zero` 9 + `sample_wall` 7 + `route_mismatch` 4 + `child_cherry_map_missing` 3 + 资源 BLOCKED 6 + STALL 3 | **A** 接受（判据只用 valid）；**B** 另立探针侧叶降低 anchor/timeout 无效（不改产品） |

> 另：本次为补跑 A-2/A-3，**A-1 仍未测**（共享核未重启）。
