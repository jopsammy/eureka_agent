# R15 W1-E5R · A-2 / A-3 专用桥复测（新桥代码 8771）

> 叶：`R15 W1-E5R`（R15 中层派发）。dev-63 / offset 63（vite 5236 / cdp 9396 / api 23396）。
> **专用桥**：`modules/模块0_核适配层/u0_bridge_standalone.py` 起 **8771**（U-2 A 新代码），
> 只读 attach 共享核 **23336**；共享桥 8770 / 共享核 23336 / Cherry 23333 / dev-58 5231
> **全程未启停**。模型 `deepseek:deepseek-flash`（bridge `/healthz.kernel_backend.default_model`）。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40；case≤120s / whole≤120s /
> step≤30s / stall≤30s / avail floor 6144）。
>
> **本文件是叶自述，不宣称 R15 闭合、不替代 GN-004 / 中层验收。**

---

## 0. 结论先行（三值）

| 判据 | 结论 | 一句话 |
|---|---|---|
| **A-2** | **FAIL** | 专用桥计数器**达标**（`terminalNativeFrames` 28013 / `terminalCanonicalEmitted` 123 > 0）；`terminalProjectionUnavailable=0`；但**结算不达标**：8/8 valid **无一**由 canonical/terminal 清 busy 触发结算；6/8 走 `fresh-confirm`（靠后台 reseed，ageMs 2–51），2/8 走 `fallback-fresh`（ageMs **1247 / 1252 ≥1200**，占 25%，未构成主路径但已出现，逐例登记）。`branch=fast` 只在**结算之后**的非 fresh 探针出现（c01 t=…734142，帧发射后 ~6.8s），不构成结算证据。 |
| **A-3** | **UNDECIDABLE（n=8 < 21）** | n=8：p50 **1017.5ms** / p95 **1479.6ms** / max **1614.0ms**；**8/8 ≥100ms（最小 393ms）**。按已测样本目标（p95≤100ms）**不可能达标**；但 n<21 不满足统计口径，故判 `UNDECIDABLE(n_lt_21)`，并如实给出全部样本与逐例归因。 |
| **A-1** | **不测**（按委派） | 共享核未重启，仍 409；保持 `BLOCKED(shared_core_restart)` 登记，本叶未执行。 |

`post_idle := t_frame_emit − first_confirm_poll_end`（R14-B 预注册口径，沿用）。
**campaign 因共享核 `lease-expired busy` + 探针绑定退化停手**（`incidents.md` I-2/I-4）：

- 20 attempted / **8 valid**；12 invalid = 2×resource `BLOCKED`(c03,c04)、
  2×TIMEOUT(sample_wall, c10,c19)、4×TIMEOUT(case_deadline/bind, c16–c18,c20)、
  4×UNDECIDABLE(c02 route_mismatch + c11/c14/c15 child_cherry_map_missing)。
- 15 个探针会话在共享核留下 **lease 过期但仍 busy**（abort → `409 EUREKA_FENCING_STALE`，
  两轮清理均 409），无法清理且禁止重启共享核 → 停手（incidents I-2）。
- handoff 时共享核 busy=**18**（本叶可归因 15 + 既有 3；其余 2 为其它会话）。

---

## 1. 前置门 / 器械自检 / 采集器

| 项 | 结果 |
|---|---|
| 归属 / 端口三源 | `runtime_ports_dev-63.json`：vite 5236 / cdp 9396 / api 23396 / **bridge 8771** / kernel 23336；实际 owner 5236=`26960`、9396/23396=`37348`、8771=`32612`（本叶），23336=`9712`（共享，沿用） |
| 专用桥 | `/healthz` 200；`kernel_backend={backend:prokaryon, base_url:http://127.0.0.1:23336, source:explicit, default_model:deepseek:deepseek-flash}`；sidecar=`test_reports/instances/dev-63/logs/bridge_instance.json`（独立路径，不写共享） |
| 就绪门 8/8 | `gate/readiness.json`：cdp_http 200、store_ready、route `#/agents`、textarea>0、madoka=`eureka`（真实 UI 点击 chatbox→eureka）、model_pinned、bridge agent API 200、kernel list 200 |
| 资源 | 起栈前 avail **10041MB**；valid 样本期间最低见 `cases/*/f40`（min 采样见 `resources.json`，两次 <6144 → F40 `BLOCKED`，已排除）；清理后 10298–11231MB |
| 器械自检（8 valid 全通过） | 注入：nonce 在核 truth DB 可检索（`needle_found=2`）；DOM：`dom_hits=1`；进程：实例三口 owner ⊂ 自起 PID 集；观测：`stages_n≥532`、`raw_bytes≈0.73–0.87MB` |
| 采集器（E8 修复） | c01 `trace/c01/sse.jsonl` 落 `session.status(idle)` 与 `session.idle`；`case.json → terminal_clear=[{source:"idle_terminal",seq:4,busy:false}]` → terminal-bearing 帧**不再被丢** |
| 红先证 | `redfirst.json ok=true`（A-2/A-3 判据可红；反事实断言 + 正向断言齐备） |

---

## 2. A-2：canonical/terminal 计数 ✅ 与结算 ❌

### 2.1 专用桥计数器证据（`/healthz.bridgeCounters`，全程累计）

`bridge_health_final.json`（bridge pid 32612）：

```text
terminalNativeFrames           28013
terminalCanonicalEmitted         123
terminalLegacyEdgeEmitted        123
terminalHistoricalSuppressed   26911   (历史回放抑制)
terminalDuplicateSuppressed      979
terminalProjectionUnavailable      0
terminalNativeUnavailable          1   (启动早期一次；之后未再不可用)
```

代码锚点：计数定义 `u0_http_bridge.py:7018-7019`，增量 `:7146-7157`，`snapshot` 出口
`:7212-7213`；canonical 合成 `:4146-4182`（`type=session.status`, `status=idle`,
`source_type=session.terminal`, `terminal{}`），发射 `:4350-4363`；原生通道
`:6855-6876`（`/api/event` durable store-tail，单连接、不独立重连）。
Δ > 0 **达标**，且 `terminalProjectionUnavailable=0`（无 fail-closed 投影）。

### 2.2 结算路径（8 valid）

| case | post_idle | branch | ageMs | terminal_clear | 1200ms 过期 |
|---|---:|---|---:|---|---|
| c01 | 994 | fresh-confirm | 42 | ✅（**延迟 +6.8s**，见 §3.3） | — |
| c05 | 1230 | **fallback-fresh** | **1247** | ❌ | **是** |
| c06 | 992 | fresh-confirm | 31 | ❌ | — |
| c07 | 393 | fresh-confirm | 34 | ❌ | — |
| c08 | 1614 | **fallback-fresh** | **1252** | ❌ | **是** |
| c09 | 661 | fresh-confirm | 2 | ❌ | — |
| c12 | 1041 | fresh-confirm | 32 | ❌ | — |
| c13 | 1161 | fresh-confirm | 51 | ❌ | — |

- **`branch=fast` 不在结算拍**：c01 的 `mirror_probe fast(result=false, ageMs=86)` 在
  `t=…734142`，而帧发射 `t=…727136` → 是**结算后**的普通非 fresh 探针（`getSessionRunningState` 路径），
  不构成结算证据。
- `fallback, ageMs≥1200` 占 **2/8 = 25%** → 按委派口径「不得为主路径（出现须逐例登记）」，
  本批**出现且已逐例登记**（c05/c08）。
- 6/8 `fresh-confirm` 的 ageMs 仅 2–51ms → 结算发生在**一次后台 reseed 之后**：
  c01 原始日志显示 `F20-MIRROR-DIAG seed{t:…727088, n:4}`（不含目标 sid）→ 下一次
  confirm poll 立即 `fresh-confirm(false)`。reseed 由后台 UI 运行态轮询驱动，节奏 ≈1.5s
  （c01 全程 75 次 seed，间隔 1.42–1.53s 为主）。

**结论**：U-2 A 让桥"能产出 canonical"，但**没有让停止链在 canonical 到达时结算**——
结算取决于后台 reseed 或 mirror 1200ms 过期。A-2 = **FAIL**。

---

## 3. A-3：`post_idle` 分布与逐例归因

### 3.1 分布（n=8）

min **393** / p50 **1017.5** / p95 **1479.6** / max **1614.0**（ms）。
全部值（升序）：`393, 661, 992, 994, 1041, 1161, 1230, 1614`。
≥100ms：**8/8**。

### 3.2 逐例归因段（全部 ≥100ms）

共同事实：**核 busy 清除 46.8–130.2ms**（旁路直询 `trace/*/kernel_status.jsonl`）→ **核不慢**；
每案 `readCoalesceFreshRequests` 增量仅 **1**（其余被 500ms 桥缓存 + 120ms 主进程 TTL 合并）→
**fresh 腿几乎未真正行使**（`fast-fresh` 在 mirror busy 时直接返回，`EurekaAgentService.ts:4534`）。

| case | post_idle | 归因段（首要） | 辅证 |
|---|---:|---|---|
| c01 | 994 | **mirror stale busy → 后台 reseed(~900ms) 才结算** | 首 poll +47ms，17 拍全 `fast-fresh(true)`；kernel clear 109ms；terminal clear 在帧发射后 +6.8s |
| c05 | 1230 | **mirror 1200ms 过期 → fallback-fresh** | ageMs 1247；21 拍；kernel clear 130ms；无 terminal clear |
| c06 | 992 | mirror stale busy → reseed | ageMs 31（reseed 后）；kernel clear 117ms |
| c07 | 393 | mirror stale busy → reseed（较早） | ageMs 34；7 拍；kernel clear 101ms |
| c08 | 1614 | **mirror 1200ms 过期 → fallback-fresh** | ageMs 1252；28 拍；kernel clear 101ms |
| c09 | 661 | mirror stale busy → reseed | ageMs 2；12 拍；kernel clear 94ms |
| c12 | 1041 | mirror stale busy → reseed | ageMs 32；18 拍；kernel clear 127ms |
| c13 | 1161 | mirror stale busy → reseed | ageMs 51；20 拍；kernel clear 47ms |

**段归因（统一）**：
`核 busy 清除（47–130ms）` → **`canonical/terminal 帧送达延迟（毫秒~秒级，见 §3.3）`** →
`mirror 维持 stale busy` → `confirm poll 走 fast-fresh 直接 true（不取 fresh）` →
`等后台 reseed（≈1.5s 节奏）或 mirror 1200ms 过期` → `fresh-confirm/fallback-fresh(false)` →
`F20 terminal frame emitted`（t_frame_emit）。
renderer `B_render`（c01=497.8ms）与主进程 `D_commit`（131ms）不是 `post_idle` 的组成段
（`post_idle` 只到帧发射，不含渲染）。

### 3.3 canonical 送达为什么慢（证据支持的工作假设）

- c01：核 truth DB `session.terminal` `appended_at_ms=…726128`，而 **dev 侧 mirror 收到
  `session.idle/status=idle`（sid=ses_id2wxy…）在 `t=…733910/733925`** → **≈7.8s 延迟**；
  独立 SSE 订阅（`trace/c01/sse.jsonl`）同样在 `…733925` 才见 → 延迟在桥/核→桥之间，
  不是页面渲染。
- 桥日志显示 **核 `/event`+`/api/event` 订阅对高频重建**：45.7 分钟内 **546 次**
  `/api/event` 建连（≈每 5s 一次；例：`instrument/bridge_8771.log` L230/L231 13:11:05、
  L234/L235 13:11:06、L259/L260 13:11:11、L815/L817 13:12:23、L1152/L1153 13:13:12）；
  每次新订阅从 `after_seq=-1` 起**全量回放**：
  `terminalNativeFrames 28013` = `historicalSuppressed 26911 + duplicateSuppressed 979 +
  canonical 123`（**96.1% 是历史回放**）。回放期间 live terminal 被压在后面。
- 代码侧可疑锚（**未做注入验证，受"不重启共享核"边界限制**）：核 SSE `_serve_sse`
  `connection.settimeout(5.0)`（`模块i/.../session/http_api.py:630`）与默认
  `sse_heartbeat_ms=15000`（`session/config.py:48`）不等价；写阻塞/超时走
  `:689-690 note_sse_drop` 断流，客户端重连即重新回放。
- 另：`terminalNativeUnavailable=1` 证明原生通道有一次性建立失败；泵**不独立重连**，
  依赖客户端 SSE 重连（`u0_http_bridge.py:6855-6872`）。

**判读**：A-3 的尾不在核、不在渲染，而在 **canonical/terminal 送达链路 + mirror busy 短路
+ 结算依赖后台 reseed**。这与 E5 的结论同向，但本轮**有 canonical 计数与逐帧时点**作实证。

---

## 4. 证据目录（可复算）

| 内容 | 路径 |
|---|---|
| 结论 / 本文件 | `test_reports/r15/w1/e5r/README.md` |
| 聚合（样本→文件→指标→复算命令） | `aggregate.json`（`--aggregate` 复算） |
| 前置门 / 启动 / 就绪 | `preflight.json`、`gate/preflight.json`、`gate/launch.json`（`_harness/e5r/launch_dev63.json`）、`gate/readiness.json` |
| 每案 | `cases/<id>/case.json` / `timeline.json` / `truth.json` / `frames.jsonl` / `instrument.json` |
| 逐帧旁路 | `trace/<id>/kernel_status.jsonl`、`sse.jsonl`、`sidecar.out.log` |
| F40 九件 | `f40/<case>/01_probe_r15_e5r.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}` |
| 专用桥 | `bridge_health_final.json`；`instrument/bridge_8771.log`、`bridge_events_8771.log` |
| 器械诊断 | `instrument/README.md`（NEW_CHAT RED/GREEN、bind 失败、reload） |
| 内核泄漏对账 | `instrument/leak_cleanup.json`（11 会话 abort → 全部 409） |
| 清理 | `cleanup.json`（step1）、`cleanup_final.json`（两段清理合并，verdict=PASS） |
| 事件 | `incidents.md` |
| 运行器 / 探针 | `test_reports/r15/_harness/e5r/{run_e5r.py,probe_r15_e5r.py,f02deep_common_r11.py,trace_sidecar.py,redfirst_e5r.py,launch_dev63_e5r.py,cleanup_leaked_sessions.py}` |

**复算命令**：

```powershell
python test_reports/r15/_harness/e5r/run_e5r.py --aggregate
python test_reports/r15/_harness/e5r/analyze_e5r.py
```

---

## 5. 未闭合 / 需中层裁决（选择题）

| # | 事项 | 选项 |
|---|---|---|
| U-1 | **共享核 lease-expired busy 泄漏**（本叶 11 个 + 既有 3 个；abort=409 `EUREKA_FENCING_STALE`）：不重启共享核就无法清；每个 TIMEOUT 样本都会再加一个 | **A** 走内核侧修复叶（lease 回收/僵尸 busy 清扫），本叶不重试；**B** 由人类授权一次**受控共享核重启**（影响全部支线，需广播）；**C** 保持现状仅登记 |
| U-2 | **A-3 统计口径**：本叶 n=8（12 invalid），全样本 ≥393ms；按判据 `p95≤100ms` 已不可能达标 | **A** 认可 `UNDECIDABLE(n<21)` + 方向性 FAIL，待 U-1/U-4 后重跑；**B** 指定在资源/内核恢复窗口内补跑至 n≥21 再判；**C** 人类重定判据（不建议） |
| U-3 | **A-2 口径**：计数器 >0 达标，但"结算不依赖 1200ms 过期 + `branch=fast`"未达；`fallback,ageMs≥1200` 占 25% | **A** 维持 FAIL（现状）；**B** 把 E3「mirror busy ⇒ 不取 fresh」改造为「结算确认必须取一次 fresh」（候选根修，需人类批）；**C** 等 canonical 送达修复后再判 |
| U-4 | **canonical 送达延迟根因**：证据指向**核 SSE 重连churn + 每次 `after_seq=-1` 回放**（96% native 帧是回放）；代码侧 `settimeout(5s)` vs `heartbeat 15s` 可疑 | **A** 另立内核侧叶做「重连保留 cursor / heartbeat<TIMEOUT」验证与修复；**B** 桥侧原生泵改为**独立重连 + 持久 cursor**（桥内修复）；**C** 两者都做 |
| U-5 | **时间墙自报**：批 c16–c18 wall=316.7s > 300s（未授权） | **A** 接受为纪律违规并记录（本叶已登记 incidents I-4）；**B** 要求重跑该批（不建议：该批全 invalid） |

---

## 6. 时间墙 / 资源 / 清理 / 台账

- 每批（一次命令）：启动 36s；校准 c01 78s；后续 134 / 150 / 236 / 282 / 299 / **317（>300 违规，见 I-4）** / 213 / 113s。
  单案 wall ≤120s（F40）。**317s 批 3 案全 invalid，未用于任何结论**。
- 探针/适配器 RSS：adapter ≤27.5MB、child ≤61.3MB（`f40/*/resources.json`）；<1GB。
- avail：起栈前 10041MB；campaign 最低 6105.5MB（两案 F40 `BLOCKED`，已排除）；清理后 10298MB。
- 清理：两段——`run_e5r --stop`（精确 PID 树）+ `u0_bridge_standalone --stop`（guard 36104 / bridge 32612）；
  5236/9396/23396/8771 全 FREE；shared 8770(28480)/23336(9712)/23333(19856) 前后一致；
  4096 从未监听；dev-58 5231/9391/23391 未触；residue 空；`cleanup_final.json` verdict=PASS。
- offset 台账：`test_reports/instances/OFFSET_REGISTRY.md`（063 领用 + 释放两行）。
- 变更档：`.trae/documents/20261118_模块0_A2A3复测.md`（issue `模块0-20261118-12`）。
