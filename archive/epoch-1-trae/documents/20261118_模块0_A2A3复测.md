---
timestamp: "2026-11-18 23:10:00"
issue_id: "模块0-20261118-12"
status: "已完成"
related_files:
  - "d:/eureka_agent/test_reports/r15/_harness/e5r/run_e5r.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5r/launch_dev63_e5r.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5r/probe_r15_e5r.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5r/f02deep_common_r11.py"
  - "d:/eureka_agent/test_reports/r15/_harness/e5r/trace_sidecar.py"
  - "d:/eureka_agent/test_reports/r15/w1/e5r/README.md"
affected_modules: ["模块0"]
---

# R15 W1-E5R：A-2 / A-3 专用桥复测（非产品变更）

> 叶：`R15 W1-E5R`（R15 中层派发）。**不改产品代码、不写 public/**、不重启共享桥 8770 / 共享核
> 23336 / 23333**。本档为测试装置（harness 复制 + 参数化）与证据的变更留痕，按 rules-6 先写后改。
>
> 复用：`test_reports/r15/_harness/e5/**`（E5 探针）复制到 `_harness/e5r/**`，仅改实例/桥常量与
> 证据落点；E5/E8 证据目录不改。E8 已修采集器 `trace_sidecar.py`（terminal-bearing 白名单）。

---

## 第一章：问题分析

### 1.1 问题现象（E5 实测，dev-62 + 共享桥 8770 旧代码）

- **A-2 FAIL**：21/21 valid 中 `session.terminal` 帧 **0**、mirror 终止清 busy **0**；结算拍
  `branch` 全为 `fresh-confirm`(14) / `fallback-fresh`(7)，无 `fast`；7/19 尾走 1200ms 过期。
- **A-3 FAIL**：`post_idle` n=21，p50 1024.0ms / p95 1509.0ms / max 1587.0ms（目标 p95≤100ms）。

### 1.2 根因（E5 已归因）

核 compat `/event` 不投 `session.terminal` → 桥 terminal 投影无输入 → mirror 无终止清 busy →
停止确认只能等 mirror 1200ms 过期后 fresh 复核。

### 1.3 本轮前提（新信息）

- **U-2 A 已落码**（`20261118_模块0_原生terminal送达.md`，issue 模块0-20261118-11）：桥新增原生
  `/api/event` durable store-tail 通道，把核 `session.terminal` 合成为 canonical `session.status`
  （`status=idle` + `terminal{}`）与 legacy edge（`session.idle` + `source_type=session.terminal`），
  `/healthz.bridgeCounters` 暴露 `terminalNativeFrames` / `terminalCanonicalEmitted`。
- **E8 已修采集器**：`trace_sidecar.py` 会落盘 terminal-bearing `session.idle`。
- 共享桥 8770 仍跑旧代码 ⇒ 必须在**专用桥 8771**（新代码）上复测。

### 1.4 影响范围

- 仅新增测试装置与证据；产品代码零改动；共享面零启停。

---

## 第二章：方案

### 2.1 拓扑

- 专用桥 8771：`python -m 模块0_核适配层.u0_bridge_standalone`，`--port 8771`，
  `--guard-path test_reports/bridge_standalone_guard_8771.json`，
  `--sidecar test_reports/instances/dev-63/logs/bridge_instance.json`，
  `--env EUREKA_KERNEL_BACKEND=prokaryon --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`
  （只读 attach 共享核 23336）。
- dev-63：offset 63（vite 5236 / cdp 9396 / api 23396）；注入
  `EUREKA_BRIDGE_PORT=8771` + `EUREKA_BRIDGE_SIDECAR_PATH=<dev-63 sidecar>`；`start_dev.py`
  的 `base_no_offset('bridge')` 尊重该 env ⇒ `EUREKA_BRIDGE_BASE_URL=http://127.0.0.1:8771`。
- 共享 8770 / 23336 / 23333 / 4096 / dev-58 全程只读。

### 2.2 判据（不降标准）

- **A-2**：专用桥 `/healthz.bridgeCounters` 的 `terminalNativeFrames` / `terminalCanonicalEmitted`
  增量 >0；停止链结算出现 `branch=fast`（或 `fast-fresh` 仅登记不替代）且同刻有 canonical
  送达 / mirror 终止清 busy 记录；`fallback, ageMs≥1200` 不得为主路径。
- **A-3**：`post_idle = t_frame_emit − first_confirm_poll_end`，n≥21 valid，p95≤100ms；
  ≥100ms 样本逐例归因。

### 2.3 风险与缓解

- 共享桥 sidecar 被覆写：专用桥使用独立 `--sidecar` 与独立 `--guard-path`，杜绝写共享路径。
- dev 实例误连 8770：前置门机判 `runtime_ports_dev-63.bridge==8771` + 专用桥计数增量。
- 资源：spawn 前 avail≥6144MB；单案≤120s / 整轮≤300s；finally 按记录 PID 清理。

---

## 第三章：实现步骤

- [x] 1. 只读审计 `u0_bridge_standalone.py` / `start_dev.py` / `portSpectrum.ts` / E5 harness。
- [ ] 2. 复制 E5 harness 到 `_harness/e5r`，参数化 offset 63 / 桥 8771 / 证据到 `r15/w1/e5r`。
- [ ] 3. 起专用桥 8771 → `/healthz` 200 + 核 attach 23336；起 dev-63；就绪门。
- [ ] 4. 校准 1 案（器械自检 + A-2 计数）→ 批量 n≥21（分批 ≤5min）。
- [ ] 5. 聚合 p50/p95、逐尾归因；写 `aggregate.json`。
- [ ] 6. 清理专用桥 / dev-63 PID 树、端口核验、共享 owner 对账、offset 63 释放。

---

## 第四章：预期效果与验证

- 验证：`/healthz.bridgeCounters` 增量、`cases/<id>/case.json` 的 `branch/age_ms/terminal_clear`、
  `aggregate.json` 分布、`f40/<case>/**` 九件证据。
- 回滚：删除 `_harness/e5r` 与 `r15/w1/e5r` 证据；共享面不受影响。

## 最终结果

### 实际修改（全部在测试装置面，产品零改动）

- 新增 `test_reports/r15/_harness/e5r/**`（E5 探针复制 + 参数化 offset 63 / 桥 8771 / 证据 `r15/w1/e5r`）。
- 新增 `test_reports/r15/w1/e5r/**`（证据：README / aggregate / cases / trace / f40 / instrument / cleanup）。
- 台账：`test_reports/instances/OFFSET_REGISTRY.md`（063 领用 + 释放）、`runtime_ports_dev-63.json`。
- **未改** `public/**`、未改产品代码、未改 E5/E8 证据、未启停共享 8770/23336/23333。

### 执行结果

| 判据 | 三值 | 关键数字 |
|---|---|---|
| A-2 | **FAIL** | 专用桥 `terminalNativeFrames=28013` / `terminalCanonicalEmitted=123`（达标）；结算 8/8 无 terminal 驱动；`fallback ageMs≥1200` = 2/8（c05 1247 / c08 1252） |
| A-3 | **UNDECIDABLE(n<21)** | n=8；p50 1017.5 / p95 1479.6 / max 1614；8/8 ≥100ms（min 393ms） |
| A-1 | 不测 | `BLOCKED(shared_core_restart)` 保持 |

### 测试结果 / 证据

- 器械自检 8/8 PASS（注入 needle=2 / DOM=1 / 进程 owner ⊆ 自起 / 观测 stages≥532）。
- E8 采集器修复生效（c01 `terminal_clear source=idle_terminal seq=4`）。
- 逐例归因：核 busy 清除 47–130ms（核不慢）；canonical 送达延迟（c01 实测 ≈7.8s）；
  mirror busy 短路 fresh；结算依赖后台 reseed（≈1.5s）或 mirror 1200ms 过期。

### 经验教训 / 未闭合

1. 探针 TIMEOUT 会在共享核留下 **lease 过期但仍 busy** 的会话（共 15 个；abort=409
   `EUREKA_FENCING_STALE`，两轮清理均失败），**不可自清、禁止重启共享核** →
   campaign 停手（incidents I-2）；handoff 时共享核 busy=18。
2. 批 c16–c18 wall=316.7s **>300s**（未授权，纪律违规，incidents I-4）；该批全 invalid。
3. canonical 送达慢的根因证据指向核 SSE 重连回放（96% native 帧为历史回放）；
   修复路径与裁决见 `test_reports/r15/w1/e5r/README.md` §5（U-1..U-5）。

### 回滚

删除 `test_reports/r15/_harness/e5r/` 与 `test_reports/r15/w1/e5r/`；实例/桥已精确停止，
共享面 owner 前后一致（`cleanup_final.json`）。
