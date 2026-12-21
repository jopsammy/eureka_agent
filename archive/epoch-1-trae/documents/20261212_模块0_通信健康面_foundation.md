---
timestamp: "2026-12-12 11:08:38"
issue_id: "模块0-20261212-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/comm_health.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_comm_health.py"
  - "d:/eureka_agent/.trae/documents/20261212_模块0_通信鲁棒性_四点修复设计与拓扑.md"
affected_modules: ["模块0_核适配层"]
---

# 通信健康面（P1）foundation——独立旁路采样与「慢≠死」四态机

> 上位：`.trae/documents/20261212_模块0_通信鲁棒性_四点修复设计与拓扑.md` §二 P1。
> 本档为 **Wave A / P1（design + foundation）** 子任务；只落 `comm_health.py` 注册表/采样协议/四态机/阈值 + `test_comm_health.py` 红先证 + 本档。**不接真实端点**，不写 `public/`，不改其它模块内部实现，不宣称全局闭合。

## 第一章：问题分析

### 问题现象（四次事故的同一根）

四次事故取证（`truth_eureka.db` + `kernel_guardian_events` + `kernel_stderr` + cherry app log）指向**同一系统性缺陷**：核没崩，但各平面间通信在「活但慢 / 不可观测」时被当作「死」：

- 核 `_send_json` 无写超时 + `ThreadingHTTPServer` 无线程上限 → 大响应 + 慢客户端 → 写阻塞 → 线程堆积 → 全 HTTP 变慢（P2 根）。
- 各通道「超时即判死」而非 `unknown`：F34 起搏、cherry 看护、守护全部经**核 HTTP** 观测 → 核变慢时观测通道与故障通道重合（观测自身也瞎）。
- 守护只覆盖进程 + 浅 `/api/health`；桥有界健壮、核无界脆弱（不对称）。
- F34 起搏/续接与看护 fail-close 互相打架，且起搏本身依赖核 HTTP。

### 影响范围

- 模块0（U0 核适配层）：桥 / F34 / 守护对核通道健康的判断。
- 下游消费方：P3（slow=unknown 止血）、P4（恢复与观测解耦）——两者都需要一份**不依赖被观测通道本身**的健康信号。

### 根因

1. **观测通道 = 故障通道**：用被观测通道自己来证其健康（核 HTTP 慢 → 观测也慢/超时 → 误判死）。
2. **三态压扁为二态**：「可通但慢」「采样不到」被并入「死」，缺乏独立死亡证据的判别。
3. **健康信号无单点**：各平面各自拍脑袋判死/判活，阈值散落。

## 第二章：修复方案

### P1 定位：把「通信健康」立为一等公民

新增 `modules/模块0_核适配层/comm_health.py`：

- **注册表**：每通道一条 `ChannelRecord`（线程安全 `RLock`）。
- **采样上报 API**：各侧（消费者侧或独立探针侧）**旁路 push** 采样，注册表只做缓存聚合。
- **四态状态机**：`healthy / slow / unknown / dead`，判据见下。
- **阈值单点**：全部阈值 + `threshold_version` 集中在本模块一处，env 可覆盖。
- **`/healthz` 增量读面**：`healthz_block()` 返回 `{threshold_version, asOfMs, channels:{...}}`，桥/守护**只读缓存**（绝不触发同步探测）——add-only，未知键对既有消费者无损。

### 健康信号 schema（每通道）

`{channel_id, peer, rtt_ms, success_rate, write_block_ms, last_ok_ms, state, reason, sampled_at_ms, threshold_version}`（另附 `window_ms` / `sample_count` 透明字段；`success_rate` = `RATE_WINDOW_MS` 窗口内成功比例 [0,1] 或 `None`）。

### 四态语义（关键：慢/不可观测 ≠ 死）

| state | 判据（优先级从上到下） |
|---|---|
| `dead` | **仅当独立死亡证据**：①`report_death()`（进程退出等外部证据）显式登记；或 ②连续连接拒绝 `refusal_streak >= DEAD_REFUSAL_THRESHOLD` **且** `peer_alive == False`（对端进程确认不存在）。**沉默/超时一律不产生 dead。** |
| `unknown` | 无采样（`last_report_ms is None`）或采样过期（`now - last > UNKNOWN_AFTER_MS`）；或最近采样不可测（`rtt is None`，采样超时）；或窗口内 `success_rate == 0` 但**无**死亡证据（可达性失败但无法确认死）。 |
| `slow` | 最近可达，但 `rtt > SLOW_RTT_MS`，或 `write_block_ms > SLOW_WRITE_BLOCK_MS`，或 `0 < success_rate < HEALTHY_SUCCESS_RATE`。 |
| `healthy` | 最近可达，`rtt <= SLOW_RTT_MS`、写阻塞未超阈、`success_rate >= HEALTHY_SUCCESS_RATE`。 |

### 旁路采样接入协议

- `register_sampler(channel_id, sampler)`：登记采样器（`sampler() -> SampleResult`，须自带超时、非阻塞）。
- `collect_once(now_ms=None)`：由**消费方自己的节奏线程**驱动（**严禁 healthz 调用**）；逐个调 sampler，异常/返回 None/超时 → 记 `report_unobservable`（→ unknown），**绝不据此判死**。
- 直推 API：`report(...)` / `report_rtt(...)` / `report_unobservable(...)` / `report_death(...)` / `report_peer_alive(...)`。
- 首版为 canonical 五通道（`cherry_to_bridge / bridge_to_kernel / f34_to_kernel / sse / guardian_to_kernel`）登记 **sampler 桩**（`install_stub_samplers()`，`make_sampler_stub()` 抛 `NotImplementedError` 带 TODO），供 P3/P4 替换真实采样。

### 替代方案与否决

- 否决「各平面各自判死再上报布尔」：仍会把慢/不可观测压扁为死，无四态。
- 否决「healthz 里同步探测各通道」：正是事故根因（观测=故障通道）。
- 否决「健康信号直接写 public contract」：本波 foundation 不做，契约化另开 Geass/s0601（见未闭合项）。

### 风险评估

- 纯新增文件，不改既有代码 → 回归风险≈0；线程安全用 `RLock`。
- 采样器桩抛异常被 `collect_once` 捕获为 unknown，不会冒泡打断调用方。
- 阈值缺省可 env 覆盖，误判可调。

## 第三章：实现步骤

- [ ] 1. 新建 `comm_health.py`：阈值常量（含标定注释）+ `SampleResult` / `SampleRecord` / `ChannelRecord` + `Registry`（register/report/report_death/report_peer_alive/collect_once/snapshot/healthz_block/reset）+ canonical 通道 + sampler 桩。
- [ ] 2. 新建 `test_comm_health.py`：红先证 slow/unknown ≠ dead、独立死亡证据 → dead、窗口/写阻塞/健康/契约形状。
- [ ] 3. 红先证：以「事故缺陷模式（slow/unknown→dead）」为反事实实现跑 RED。
- [ ] 4. 修正 `_compute_state` 为正确四态 → 跑 GREEN。
- [ ] 5. 回归：新增文件不改既有；跑代表性子集确认环境完好并记数字。

## 第四章：预期效果

### 验证方式（红先证）

- **RED**：注入「模拟慢通道（rtt>阈）/ 不可观测通道（超时不报 / 无采样 / 零成功）」→ 反事实实现判 `dead` → 断言 `state ∈ {slow, unknown} 且 != dead` 失败（红三件套：断言输出 + 状态快照 + 归因）。
- **GREEN**：正确四态 → slow→`slow`、unobservable→`unknown`、仅独立死亡证据→`dead`。
- 窗口常量带标定注释（依据 R18 性能基线，见 `comm_health.py` 阈值段）。

### 回滚方案

- 纯新增文件：删除 `comm_health.py` + `test_comm_health.py` 即完全回滚（无既有代码引用）。

## 结果（2026-12-12 回填）

### 交付物（均已完成）

| 交付物 | 路径 | 状态 |
|---|---|---|
| 注册表 + 采样协议 + 四态机 + 阈值单点 | `modules/模块0_核适配层/comm_health.py` | ✅ |
| 红先证测试（19 用例） | `modules/模块0_核适配层/test_comm_health.py` | ✅ |
| 本变更档（rules-6） | `.trae/documents/20261212_模块0_通信健康面_foundation.md` | ✅ |

### 红先证（popper-sword-coding 变因对照 #7 + 可控时钟 #4）

- **反事实实现（缺陷模式：slow/unknown → dead）= 四次事故的系统性缺陷**。
  - RED 断言输出原文：`AssertionError: assert 'dead' == 'slow'` /
    `assert 'dead' == 'unknown'`（test_comm_health.py，11 处）。
  - 状态快照（系统侧可观测证据）：pre-fix 慢通道 `snapshot()` 返回
    `{'state': 'dead', 'reason': 'sr_below', ...}`；不可观测通道
    `{'state': 'dead', 'reason': 'unobservable', ...}`——正是「慢/不可观测被当作死」。
  - 归因论证：红的触发路径为 `comm_health.py::_compute_state` 把
    `stale / unobservable / rtt>阈 / sr<阈` 分支统统 `return dead`；
    断言 `state ∈ {slow,unknown} 且 != dead` 因此失败——三件套共同排除测试自身缺陷。
  - **RED 数字：11 failed, 8 passed（1.58s）**。
- **正确四态 → 绿**：slow→`slow`、unobservable→`unknown`、独立死亡证据→`dead`。
  - **GREEN 数字：19 passed（0.48s）**。
- 窗口常量标定注释见 `comm_health.py` 阈值段（依据 R18 性能基线：root p95 976ms /
  child p95 2049ms；SLOW_RTT_MS=3000 留 ~1.5× 余量；UNKNOWN_AFTER_MS=5×采样间期）。

### 回归无损

- **本单只新增 2 个文件（`comm_health.py` / `test_comm_health.py`），未修改任何既有文件**
  （结构性零回归；`git` 无提交基线，以写面集合核对：comm_health.py + 本档 + 测试 = 仅此三处）。
- 代表性子集（环境完好证明）：
  - `test_kernel_lease_ttl.py`：**6 passed（0.71s）**（纯逻辑，旁路 TTL）。
  - `test_u0_bridge_capacity_params.py`：**8 passed（5.33s）**（容量参数单点）。
- `py_compile comm_health.py test_comm_health.py`：OK。
- 模块级读面冒烟：`install_stub_samplers + collect_once + healthz_block()` →
  5 canonical 通道、全 `unknown`（绝 none dead）、schema 字段齐备。

### P3/P4 接入点清单（本 foundation 不接真实端点，留 TODO）

| # | 通道 / 消费方 | 落点（file:line 建议） | 动作 |
|---|---|---|---|
| 1 | 桥 `/healthz` 读面 | `u0_http_bridge.py::_handle_healthz`（≈L9890，`payload["prewarm"]` 附近） | `payload["comm"] = comm_health.healthz_block()`（add-only；导入 comm_health） |
| 2 | 桥→核 采样 | `u0_http_bridge.py` 核请求包装 / `u0_kernel_adapter.py` | 每次核往返 `report_rtt("bridge_to_kernel", rtt, write_block)`；连接拒绝 `report(refusal=True)`；进程缺席 `report_peer_alive(False)` |
| 3 | F34→核 采样 | `f34_hang_guard.py` / `f34_eureka_guard.py` 核探针 | `report_rtt("f34_to_kernel", ...)` |
| 4 | 守护→核 采样 | `kernel_guardian.py` 深健康探针 | `report_rtt("guardian_to_kernel", ...)` |
| 5 | cherry↔桥 采样 | cherry 侧桥 fetch（S5 受控写面授权后） | `report_rtt("cherry_to_bridge", ...)` |
| 6 | SSE 采样 | 桥订阅事件流处 | 首帧/心跳 `report_rtt("sse", ...)` |
| 7 | 采样节奏线程 | 消费方自有线程（**非 healthz**） | ~1s 单发 `collect_once()`（§4.16 短周期单发） |
| 8 | P3 消费 | cherry `TURN_WATCHDOG` / `kernel_guardian` | 读 `comm_health.snapshot()` 判 `slow/unknown`（慢=未知不杀活簇） |
| 9 | P4 消费 | `f34_*` 恢复路径 | 恢复/续接走 lease/DB 旁路；comm 健康仅作观测信号 |

### 未闭合项 / 分叉（不宣称全局闭合）

1. **健康信号 schema 契约化未做**：本 foundation 仅进程内 API + `/healthz.comm` add-only 块；
   若需成公共契约（`public/schema/`），须另开 **Geass / s0601**（design doc §四已声明）。
2. **真实采样接入未做**：桥/守护/F34/cherry/SSE 的真实 sampler 均未接（boundary 限写
   `comm_health.py`）；#1–#7 为 TODO 接点，由 P3/P4 波次落地。
3. **阈值缺省待真实运行标定**：当前依据 R18 基线取合理缺省，env `EUREKA_COMM_HEALTH_*`
   可覆盖；接入真实采样后复核（尤其 `SLOW_WRITE_BLOCK_MS` / `UNKNOWN_AFTER_MS`）。
4. **peer 探活证据源未定**（`peer_alive` 来源）：用 psutil / pid 检查 / 进程退出事件，
   P3/P4 接入时确定；本模块只提供 `report_peer_alive()` 接口，不内置探活。
5. **无 design fork 需人类裁决**：schema/阈值/旁路采样均可依据 design doc 可靠自决；
   「healthz 是否同步探测」已按旁路纪律否决（同步探测=事故根因）。
