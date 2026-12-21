# R15 W1-E5 · A-1..A-4 机测（MDLT）结果

> 叶：`R15 W1-E5`（R15 中层派发）。dev-62 / offset 62（vite 5235 / cdp 9395 / api 23395）。
> 共享面只读 attach：bridge 8770（campaign 期间 gen pid 21836；11:37 由 dev-58 guardian 外部重起为 28480）、prokaryon kernel 23336（pid 9712，全程未变）。
> 模型：`deepseek:deepseek-flash`（bridge `kernel_backend.default_model` 实测）。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40；case≤120s / whole≤120s / step≤30s / stall≤30s / avail floor 6144）。
> **本文件是叶自述，不宣称 R15 闭合、不替代 GN-004 / 中层验收。**

---

## 0. 结论先行（三值）

| 判据 | 结论 | 一句话 | 关键证据 |
|---|---|---|---|
| **A-1** | **FAIL** | 同 child 的 run2 **无法开始**：核直接拒绝 `POST /session/<sid>/prompt_async` → `HTTP 409 EUREKA_SESSION_TERMINAL`（“终态后不可再 prompt”）。mirror / stop chain 未被 run2 触达。 | `cases/a1/a1.json`（prompt_status=502 bridge 透传核 409；`truth.needle_found=0`；run2 nonce 未落核） |
| **A-2** | **FAIL** | 21/21 valid 中 **0 个 `session.terminal` 帧、0 条 mirror 终止清 busy 记录**；结算拍 `branch` 全部是 `fresh-confirm`(14) / `fallback-fresh`(7)，**没有 `fast`**。慢账不由 mirror 过期主导，而是 **mirror stale busy 短路 fresh**（12/19 尾样本）+ **1200ms 过期后 fresh**（7/19）。 | `analysis/attribution.json`；`trace/*/sse.jsonl`；`cases/*/case.json` |
| **A-3** | **FAIL** | `post_idle` n=**21 valid**，p50 **1024.0ms**、p95 **1509.0ms**、max **1587.0ms**；目标 p95 ≤100ms 未达。19/21 ≥100ms（逐例归因见 §2）。 | `aggregate.json`；`analysis/attribution.json` |
| **A-4** | **PASS（契约层）/ live 未覆盖** | live 27 次尝试、21 次结算；confirm poll 三值只有 `true/false`，**`unknown` 一次都未出现**，`unknown→stopped` 假停止 0 例。按委派口径：契约层负向用例（E4）+ live「未触发」，**不得写成全量 PASS**。 | `aggregate.json → A4`；`cases/*/case.json → parsed.poll_results`；E4 `test_reports/r15/w1/e4/**` |

> `post_idle := t_frame_emit − first_confirm_poll_end`（R14-B 预注册口径；本批沿用）。

---

## 1. 环境 / 可比性 / 器械自检

| 项 | 值 |
|---|---|
| 实例 | dev-62；5235（vite, owner 28296）/ 9395 + 23395（electron, owner 34636）；`runtime_ports_dev-62.json` 三源一致 |
| 共享面 | bridge 8770（只读；**未由本叶启停**）；kernel 23336 owner 9712（全程未变）；4096 / 23333 未监听/未触 |
| 前置门 | 8/8 PASS：cdp_http 200、store ready、route `#/agents`、textarea>0、madoka `eureka`（真实 UI 点击）、model pinned `deepseek:deepseek-flash`、bridge agent API 200、kernel session list 200（`gate/readiness.json`） |
| 资源 | 起栈前 avail 8751MB；21 个 valid 案例期间 avail 约 6.1–9.0GB（floor 6144）；c10 因 avail_min 6104.3 被 F40 `BLOCKED(resource_avail_low)`（不计入 n） |
| 器械自检（有效样本） | 注入：21/21 有效案 nonce 在核 truth DB `message.user` 可检索（`needle_found>0`）；DOM：21/21 `dom_hits>0`；进程：28/28 案实例三口 owner ∈ 自起 PID 集（psutil inet 双栈按 pid 去重）；观测：28/28 案 `stages_n>0 && raw_bytes>0` |
| 两证据源 | ① 主进程 F02R9B / F20-MIRROR-DIAG；② 旁路直询核 `/session/status`（`trace/*/kernel_status.jsonl`）+ 独立 `/api/event` SSE（`trace/*/sse.jsonl`）+ truth DB 只读 |
| 样本账 | 21 valid / 27 attempted（排除：c08、c15、c22 TIMEOUT；c23 UNDECIDABLE；c10 BLOCKED；c27 STALL）；A-1 另起 c90（不计入 A-3） |
| 红先证（新增判据） | `redfirst.json`：5 RED（反事实断言得 AssertionError）+ 4 GREEN；`ok=true`（A-1/A-2/A-3/A-4 判据都能红） |

---

## 2. `post_idle` 分布与尾样本归因

**分布（n=21）**：min **0.0** / p50 **1024.0** / p95 **1509.0** / max **1587.0**（ms）。
全部值（升序）：`0, 15, 142, 196, 202, 617, 728, 814, 927, 974, 1024, 1095, 1214, 1223, 1230, 1349, 1409, 1474, 1477, 1509, 1587`。
≥100ms：**19/21**（下表逐例）；<100ms 仅 c04(15ms)、c09(0ms)，且二者也是 **fresh-confirm（mirror 恰好 idle）**，**不是**终止事件驱动。

**机制三数（21 valid）**：
- 核 busy 集清除（旁路直询）：p50 **94.1ms** / p95 **236.6ms** / max **352.3ms** → **核不慢**。
- 核 `session.status(idle)` 事件到达：p50 **3768.5ms** / p95 **6604.2ms** / max **7311.0ms**（20/21 有；仅 **4/21** 在 frame emit 前到达）→ **idle 事件极迟**。
- `session.terminal` 帧：**0/21**（compat terminal-bearing `session.idle` 也是 0）→ 桥的 terminal 投影**无输入**，mirror 无终止事件可消费。

| case | post_idle | branch | ageMs | 核清 busy | polls | 末拍 | term 帧 | idle 事件延迟 | 归因段 |
|---|---:|---|---:|---:|---:|---|---:|---:|---|
| c01 | 974 | fresh-confirm | 52 | 94.1 | 17 | false | 0 | 无 | mirror stale busy（无终止事件） |
| c02 | 1587 | fallback-fresh | 1269 | 72.9 | 26 | false | 0 | 1626 | mirror 1200ms 过期→fresh |
| c03 | 927 | fresh-confirm | 62 | 23.6 | 16 | false | 0 | 1557 | mirror stale busy |
| c05 | 1230 | fresh-confirm | 18 | 88.8 | 21 | false | 0 | 4244 | mirror stale busy |
| c06 | 617 | fresh-confirm | 617 | 39.9 | 9 | false | 0 | 517 | mirror stale busy |
| c07 | 1509 | fallback-fresh | 1241 | 68.4 | 25 | false | 0 | 4550 | mirror 1200ms 过期→fresh |
| c11 | 1024 | fresh-confirm | 53 | 59.1 | 18 | false | 0 | 4090 | mirror stale busy |
| c12 | 1214 | fallback-fresh | 1231 | 129.2 | 21 | false | 0 | 3447 | mirror 1200ms 过期→fresh |
| c13 | 196 | fresh-confirm | 229 | 123.3 | 5 | false | 0 | 121 | mirror stale busy |
| c14 | 202 | fresh-confirm | 240 | 132.3 | 5 | false | 0 | 314 | mirror stale busy |
| c16 | 814 | fresh-confirm | 40 | 101.7 | 14 | false | 0 | 4986 | mirror stale busy |
| c17 | 142 | fresh-confirm | 164 | 107.7 | 4 | false | 0 | 350 | mirror stale busy |
| c18 | 1409 | fallback-fresh | 1381 | 85.7 | 15 | false | 0 | 1199 | mirror 1200ms 过期→fresh |
| c19 | 728 | fresh-confirm | 1 | 352.3 | 13 | false | 0 | 6567 | mirror stale busy（核清 352ms 亦偏高） |
| c20 | 1223 | fresh-confirm | 54 | 129.5 | 21 | false | 0 | 4738 | mirror stale busy |
| c21 | 1349 | fallback-fresh | 1229 | 92.1 | 23 | false | 0 | 7311 | mirror 1200ms 过期→fresh |
| c24 | 1095 | fresh-confirm | 54 | 58.9 | 19 | false | 0 | 4236 | mirror stale busy |
| c25 | 1477 | fallback-fresh | 1231 | 94.8 | 25 | false | 0 | 5625 | mirror 1200ms 过期→fresh |
| c26 | 1474 | fallback-fresh | 1245 | 236.6 | 25 | false | 0 | 5315 | mirror 1200ms 过期→fresh |

**归因小结**：`mirror_stale_busy_no_terminal_event` = 12；`mirror_max_age_1200_expiry_then_fresh` = 7；`within_target` = 2。
主因链：**核不发 `session.terminal` → 桥 compat 投影无输入 → mirror 无终止清 busy → `probeKernelBusyNearRealTime(fresh)` 在 mirror 说 busy 时直接返回 true（不取 fresh 核快照）→ 只能等 reseed / 1200ms 过期**。
E3 fresh 通道确实被行使：21/21 valid 每个 case 的 bridge 计数 `readCoalesceFreshRequests +1`（`cases/*/case.json → bridge_delta`），但它只在 mirror **idle** 时才真正 bypass。

---

## 3. A-1（两回合同 child）逐帧

- run1（`cases/c90` / `cases/a1/a1_run1_frames.log`）：child `session_1794973096699_a77w0g896` 正常 busy → UI 终止 → `session.terminal{interrupted}` 落核（该 case 仅作 A-1 前置，**不计入 A-3** 样本）。
- run2：`POST :8770/api/session/<sid>/prompt` → bridge 502 透传核 **409** `EUREKA_SESSION_TERMINAL` “终态后不可再 prompt”（`cases/a1/a1.json → run2.prompt_body`）。
- 因此：**run2 从未产生 run/busy**（`kernel_busy=false`；run2 nonce 在 truth DB `needle_found=0`）；mirror 侧在 prompt 后 27.6s 出现一条 busy 是**终止后重放/重复事件**（`prompt_status!=200` + 无 run2 nonce ⇒ 不可能是 run2），已在 `a1.json` 保留原文。
- 结论 **FAIL**，归因 **核（模块i / prokaryon）session 级 tombstone**，不是 bridge/mirror 的 run 作用域实现；A-1 的“旧 run 不封新 run”在 live 端到端**不可达**。
- 说明：`run2_busy_mirror=true` 是上述重放，不构成 run2 busy；`run2_stop_frame` 已改为 false（首次 A-1 尝试因扫描起点 bug 误捕 run1 帧，已修并重跑；两次均 409，见 `incidents.md`）。

---

## 4. 证据目录（可复算）

| 内容 | 路径 |
|---|---|
| 结论 / 本文件 | `test_reports/r15/w1/e5/README.md` |
| 聚合（样本→文件→指标→命令） | `test_reports/r15/w1/e5/aggregate.json` |
| 归因（逐例段 + 帧计数 + idle 延迟） | `test_reports/r15/w1/e5/analysis/attribution.json` |
| 前置门 / 启动 / 就绪 | `preflight.json`、`gate/preflight.json`、`gate/launch.json`、`gate/readiness.json` |
| 每案 | `cases/<id>/case.json`（解析结果）、`timeline.json`（probe 原始）、`frames.jsonl`（diag/frame-emit/poll）、`truth.json`（truth DB 只读）、`instrument.json` |
| 逐帧旁路 trace | `trace/<id>/kernel_status.jsonl`（直询核 busy 集）、`sse.jsonl`（独立 /api/event 订阅）、`sidecar.out.log` |
| F40 九件 | `f40/<id>/01_probe_r15_e5.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}` + `summary.json` |
| 失败/异常 | `blocked.json`、`gate/resource_pending_c10.json`、`incidents.md` |
| 清理 | `cleanup.json`（verdict=PASS；三口 FREE；shared owner 前后同；residue none） |
| 红先证 | `redfirst.json` |
| 运行器 / 探针（可复用） | `test_reports/r15/_harness/e5/{run_e5.py,probe_r15_e5.py,f02deep_common_r11.py,trace_sidecar.py,launch_dev62_e5.py,analyze_e5.py,redfirst_e5.py}` |

**复算命令**（只读）：
```powershell
python test_reports/r15/_harness/e5/run_e5.py --aggregate
python test_reports/r15/_harness/e5/analyze_e5.py
python test_reports/r15/_harness/e5/run_e5.py --redfirst
```

---

## 5. 未闭合项 / 需中层裁决（选择题）

| # | 事项 | 建议 |
|---|---|---|
| U-1 | **A-1 无法在 live 达成**：核 `EUREKA_SESSION_TERMINAL` 拒绝同 session 的 run2。需裁决“复活”的合法路径 | **A** 认可为 R15 外部依赖缺陷（模块i/prokaryon 需支持 run 级复活，另立叶）；**B** 把 A-1 改判为「新 session fork」口径（需人类改冻结语义）；**C** 保持 A-1 FAIL 并交人类裁决 |
| U-2 | **A-2 主因在核事件流**：21/21 无 `session.terminal` 帧；核 idle 事件 p50 3.77s。E2/E3 的 mirror 消费/fresh 在 live 上被“无输入 + mirror busy 短路”吃掉 | **A** 核侧补发 terminal 事件（根修）；**B** E3 扩展为「fresh 请求即使 mirror busy 也取一次 fresh 核快照」（局部修复，需人类批）；**C** 两者都做 |
| U-3 | `post_idle` 目标 ≤100ms 与本轮实测冲突（p50 1.02s / p95 1.51s）。按 checklist 纪律，**先归因再判**，本叶未调判据 | **A** 维持 FAIL（现状）；**B** 待 U-2 修复后重跑 A-3；**C** 人类重定判据（不建议） |
| U-4 | 共享 bridge 于 11:37:07 被 **dev-58 guardian（watch）** 外部重起（21836→28480）；本叶未启停。campaign（11:03–11:29）全在 gen 21836，A-1（11:40）在 gen 28480——**无单案跨代** | 仅登记，不需动作；若要求单代证据，可在下一窗口重跑 A-1（仍会 409） |
| U-5 | A-4 live 未覆盖 `unknown`（21 结算全 false） | 按委派：契约层负向用例（E4）+ live「未触发」；是否补断连注入另立叶 |

---

## 6. 时间墙 / 资源 / 清理

- 每批（一次命令）耗时：启动 36s；校准 70s；3 案批 204s/192s/206s/242s/210s/244s/210s；2 案尾批 156s；A-1 两次约 140s/110s。**全部 ≤300s**；单案 ≤120s（F40 硬墙），无越墙。
- 探针/适配器自身 RSS 峰值：43.4MB（preflight）/ 27.5MB（adapter）；child 峰值 126.8MB；**<1GB**。
- 系统 avail：起栈前 8751MB；campaign 最低 6104.3MB（c10 → F40 `BLOCKED(resource_avail_low)`，已排除、保留证据）；清理后 8718MB。
- 清理：仅按本实例 `related_pids` + 三口 owner 精确 `taskkill /T /F`（12 pid；未按名）；5235/9395/23395 全 FREE；bridge 8770 owner 28480 / kernel 23336 owner 9712 前后不变；4096/23333 未触；residue=none；`cleanup.json` verdict=PASS。
- offset 领用/释放：`test_reports/instances/OFFSET_REGISTRY.md`（062 两行）。
