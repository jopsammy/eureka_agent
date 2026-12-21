---
timestamp: "2026-11-27 15:05:00"
issue_id: "模块i-20261127-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
affected_modules: ["模块i"]
---

# F2 kernel-recv 观测点补插桩（ExecutionService.interrupt，additive-only）

## 第一章：问题分析

- **问题现象**：F702 面-E F2 child-stop 八段计时重跑（run-20261127T062336Z_faceE-f2corr）中，
  `kernel-recv` hop 在 4 个 DOM-flip 样本里仅 1/4 命中（仅 s3）；其余 s8/s9/s4 只能组装 7/8。
  完整八段样本 n=1 < 3 → F2 = UNDECIDABLE。
- **影响范围**：仅 F2 八段分解的可观测性；D_total（249–364ms）健康，不影响产品行为。
- **根因分析**：既有 `hop=kernel-recv` 打点只挂在 `SessionRouter.interrupt`
  （`session/router.py:637-671`，front 侧转发层）。child-stop 真 abort 经
  `POST /session/{sid}/abort`（`http_api.py:652-665`）最终由 shard 侧
  `ExecutionService.interrupt`（`session/execution.py:2086`）落地；该真落点未插桩，
  导致 kernel hop 时有时无。另：shard 为独立 OS 子进程（`aep/pool.py` spawn），其
  stderr 由 `_start_stderr_drain` 排空丢弃，故仅 print 到 shard stderr 不可被核日志采集。

## 第二章：修复方案

- **方案描述**：在 `ExecutionService.interrupt` 入口记录进入 epoch，在 200/202 两条 return 前
  调用新增模块级 helper `_emit_kernel_recv_timing`，输出**与 router 完全同格式**的
  `[eureka-timing] hop=kernel-recv sid=.. recv_epoch_ms=.. own_ms=.. status=..`。
  helper 除 stderr 外，仅在 truth_db 路径命中 `test_reports/instances/dev-`（测试隔离实例）时
  追加到同目录 `kernel_recv_timing.log`，以绕过 shard stderr 被丢弃的问题；生产路径（truth_db
  不在测试实例下）行为 = 仅 stderr，无新增落盘副作用。全部 try/except 包裹。
- **替代方案**：改 `aep/pool.py` stderr drain 转存（跨共享面、影响面大，否决）；改 router 响应契约
  透传（改动契约，否决）。均超出本叶 additive 范围。
- **风险评估**：纯观测，无控制流/返回值/语义改动；sink 写为短小 append，try/except 全包，
  异常不影响中断。`router.py:interrupt` 既有打点保持不动，两路都覆盖。

## 第三章：实现步骤

- [ ] `execution.py` 模块级新增 `_emit_kernel_recv_timing(session_id, recv_epoch_ms, own_ms, status)`（try/except 全包）。
- [ ] `ExecutionService.interrupt` 入口捕获 `_t0 = time.perf_counter()` / `_recv_epoch = time.time()*1000`。
- [ ] 200(noop) 与 202(accepted) return 前各调一次 helper（不改返回值/控制流）。
- [ ] red-first：编辑前 RED（helper 缺失），编辑后 GREEN（可被 collector 正则解析）。
- [ ] 回归：`test_run_revival` / `test_tx5_replay` 保持绿。

## 第四章：预期效果

- **验证方式**：redfirst_kernel_hop.py RED→GREEN；pytest 回归；child-stop 八段重跑 ≥3 完整样本，
  Σ_8hop − D_total 分布判 `|Σ−D_total| ≤ max(20ms, 5%)`。
- **回滚方案**：仅回退 `execution.py` 的 helper 与两处调用（additive，无损）。

## 第五章：实际结果（2026-11-27 完成）

- **改动落点**：`modules/模块i_EurekaProkaryon/session/execution.py`
  - 模块级 `_emit_kernel_recv_timing`（新增，约 L35-66）：输出 `[eureka-timing] hop=kernel-recv ...`（与 router 同格式），stderr + 测试隔离实例 sink，全部 try/except。
  - `ExecutionService.interrupt`：入口 `_t0/_recv_epoch`；200/202 两条 return 前各调一次 helper（add-only）。
  - `session/router.py:interrupt` 既有打点**未改动**。
- **red-first**：编辑前 RED（helper 缺失 RC=1）→ 编辑后 GREEN（可解析行 RC=0）。
- **回归**：`test_run_revival`(6) + `test_tx5_replay`(1) + `test_execution`/`test_cancel`(26) = **33 passed**。
- **F2 child-stop 重跑（dev-63，offset 63，recipe f702_f2 v1.0.0，adapter hard）**：
  - 完整八段样本 **n=4**：s4/s8/s11/s12；其中 harness PASS = s4/s11/s12（≥3），s8=selfcheck 降级但八段完整。
  - `Σ_8hop−D_total = 0.0/0.0/0.0/0.0ms`（全部 ≤ max(20,5%)，全部 monotonic）；kernel-recv **4/4 由 sink 命中（status=202）**。
  - **F2 = PASS**。
- **资源/清理**：offset63 IN USE→RELEASED；`start_dev --stop` rc=0；own 7 口 5236/9396/23396/23397/23399/8833/8842 全 FREE；共享 5173/5184/9333/9344/23333/23344/8770/8779/23336 前后不变。
- **证据**：`test_reports/f702/f/run-20261127T070231Z_faceE-f2final/`（`f2/RESULT.json` `f2/VERDICT.md` `f2/SEGMENTS_TABLE.md` `f2/SEGMENTS_SUMMARY_8HOP.json` `redfirst_RED.log` `redfirst_GREEN.log` `cleanup.json`）。
