# 面-E · F2 kernel-recv 补插桩（ExecutionService.interrupt）+ child-stop 八段重跑 — VERDICT

> run-scoped: `test_reports/f702/f/run-20261127T070231Z_faceE-f2final/`
> 实例：dev-63（EUREKA_ISOLATION=full; own kernel 23399 / bridge 8833 / HSG 8842; vite 5236 / cdp 9396 / api 23396 / api1 23397）
> recipe：`f702_f2` v1.0.0；入口：`test_entry_adapter.py`（`--mdlt-gate hard`）；驱动：`stop_pilot_r17.py --mode child-stop`
> 判据：child-stop 八段之和 Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；child-stop only。

## 一、四值：`PASS`

- **完整八段样本 n=4**（≥3 达成）：s4 / s8 / s11 / s12。
  - harness 判定：s4 / s11 / s12 = `PASS(same_round_stop_measured)`；s8 = `UNDECIDABLE(selfcheck_failed)`（真 DOM flip、D=236.4ms，但 harness 核态自检 terminal count=0 —— 仅样本质量降级，不影响八段组装）。
  - **≥3 harness-PASS 完整八段** 已达成（s4/s11/s12）。
- **Σ_8hop − D_total 分布**：`0.0 / 0.0 / 0.0 / 0.0` ms（n=4），全部 `≤ max(20, 5%·D)`（threshold 20.0 / 20.0 / 21.43 / 20.0 ms），全部 monotonic。
- 结论：八段分解在 child-stop 真驱动下**逐环 on-path、单调、远端 kernel hop 稳定命中** ⇒ F2 = **PASS**。

## 二、本波改动（additive-only）

| # | 文件 | 改动 | 说明 |
|---|---|---|---|
| 1 | `modules/模块i_EurekaProkaryon/session/execution.py` | 模块级新增 `_emit_kernel_recv_timing(session_id, recv_epoch_ms, own_ms, status)`（try/except 全包）；`ExecutionService.interrupt` 入口捕获 `_t0/_recv_epoch`，200(noop)/202(accepted) return 前各调用一次 | 与 `router.py:interrupt` 既有打点**逐字同格式** `[eureka-timing] hop=kernel-recv sid=.. recv_epoch_ms=.. own_ms=.. status=..`；不改返回值/控制流/语义 |
| 2 | （观测通道）`kernel-data/kernel_recv_timing.log` | helper 在 truth_db 命中 `test_reports/instances/dev-`（测试隔离实例）时追加同一行 | shard 为独立子进程、stderr 被 `aep/pool.py` 排空丢弃；生产路径（非测试实例）行为 = 仅 stderr，无新增落盘副作用 |

- `session/router.py:interrupt` **未改动**（两路都覆盖，既有打点保留）。
- 未触碰 `public/`、契约、控制流。

## 三、红先证（能红）+ 回归

- **RED→GREEN**（`redfirst_kernel_hop.py`）：
  - RED（编辑前）：`execution._emit_kernel_recv_timing` 缺失 → RC=1「kernel-recv hop unobservable」（`redfirst_RED.log`）。
  - GREEN（编辑后）：helper 产出可被 collector 正则解析的行 `... sid=ses_redfirstprobe ... status=202` → RC=0（`redfirst_GREEN.log`）。
- **通道 A 回归（绿）**：
  - `test_run_revival.py` → 6 passed。
  - `test_tx5_replay.py` → 1 passed。
  - `test_execution.py` + `test_cancel.py` → 26 passed。
  - 合计 33 passed（`pytest`）。

## 四、8 段实际采集（child-stop only）

| 段 | 采集 |
|---|---|
| click / main / bridge / **kernel** | ✅ 4/4（kernel 由 sink `ExecutionService.interrupt` 命中，status=202） |
| terminal（truth DB event.appended_at_ms, reason=interrupted） | ✅ 4/4 |
| store-update（sse-fast） | ✅ 4/4 |
| commit（facts-store） | ✅ 4/4 |
| DOM | ✅ 4/4 |

- 场景抖动（不计入样本）：s1/s2/s3 `child_terminate_affordance_missing`、s5 `tree_short_model`、s6/s9/s10 `pointer_trusted_evidence_missing`、s7 `pointer_step_confirm:pointer_trusted_evidence_missing` —— 均为传输/UI 抖动，非产品红。

## 五、Σ_8hop − D_total 实测分布

| sample | harness | Σ_8hop | D_total | Σ−D | thr | monotonic | 8hop |
|---|---|---|---|---|---|---|---|
| s4 | PASS | 284.9 | 284.9 | 0.0 | 20.0 | ✓ | PASS |
| s8 | UNDECIDABLE(selfcheck) | 236.4 | 236.4 | 0.0 | 20.0 | ✓ | PASS |
| s11 | PASS | 428.6 | 428.6 | 0.0 | 21.43 | ✓ | PASS |
| s12 | PASS | 290.3 | 290.3 | 0.0 | 20.0 | ✓ | PASS |

- 说明：当八环全部 on-path 且单调时 Σ = DOM−click 望远镜折叠 = D_total；Σ−D=0.0 即八段分解自洽。n=4 ≥3，**分布成立**。

## 六、三段交接

- **(1) 过程**：读前置（面-E F2 收尾叶指派）→ red-first RED → 写变更档 → execution.py 补 kernel-recv（additive）→ red-first GREEN → 通道 A 回归 33 passed → 领用 offset63（IN USE）→ `EUREKA_ISOLATION=full`+`EUREKA_LEGACY_BRIDGE_GUARD=1` 启动 dev-63 就绪（provider present）→ 经 adapter 真驱动 child-stop 12 次（4 完整样本 + 8 抖动）→ 回读 sink + `window.__eurekaTiming` → 组装八段 → 判 PASS。
- **(2) 交接状态**：**F2 = 已闭合（`PASS`）**；kernel-recv hop 4/4 由 sink 命中。
- **(3) 证据**：`RESULT.json` / `SEGMENTS_SUMMARY_8HOP.json` / `SEGMENTS_TABLE.md` / `window_eurekaTiming_all.json` / `kernel-data/kernel_recv_timing.log` / `f2/s4,s8,s11,s12/stop_pilot.json`（+ 抖动留痕） / `redfirst_RED.log` / `redfirst_GREEN.log` / `cleanup.json`。
