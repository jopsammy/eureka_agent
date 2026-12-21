# R13.5a 插桩设计（最小侵入 / 可整体移除 / 无产品代码改动）

> 结论先行：**R13.5a 不需要新增产品插桩。** P13 实机已启用既有的 env-gated 主进程阶段日志（`EUREKA_F02_INSTRUMENT=on`），并提供 bridge `kernel_timing` 子区间。R13.5a 的「插桩」= **有界解析这些既有观测面 + 一个可整体移除的只读解析器**（`analysis/*.py`，不进入产品路径）。

## 1. 观测面与来源（都在既有证据里）

| 需要的时刻 | 来源 | 是否可整体移除 |
|---|---|---|
| `t_decide` | probe CONFIRM JS：`performance.timeOrigin + performance.now()`（renderer epoch） | 探针既有 |
| `t_kernel` | prokaryon truth DB `session.terminal.appended_at_ms`（旧核 = assistant `time.completed`） | 探针既有 |
| `t_frame_emit` | main `F20 terminal frame emitted { childSessionId, atMs }`（`EurekaAgentService.ts:5541`） | 产品既有日志（默认常开，单行） |
| `t_ipc_send → main 收到` | `F02R9 A stage { stage:'enter', t }`（`EurekaAgentService.ts:5569`） | **env-gated**，不设 `EUREKA_F02_INSTRUMENT=on` 即完全静默 |
| `t_resolve` | `F02R9 stage:'resolved'`（:5579） | 同上 |
| `t_preflight` | `F02R9 stage:'preflight'`（:5627，`shouldShortCircuitTaskStopDeduped` 后） | 同上 |
| `t_stop_start` | `F02R9 stage:'stop_start'`（:5635/:5656） | 同上 |
| `t_stop_end` | `F02R9 stage:'stop_end'`（:5696，`childSessionCoordinator.stop` 返回后） | 同上 |
| `t_frame_build/emit` | `F02R9 stage:'emitted'`（:5754）− `stop_end` | 同上 |
| `t_interrupt_request` / `t_idle_confirmed` | bridge `/healthz.kernel_timing.last`（`u0_kernel_adapter.py:1391-1419`） | 产品既有 add-only 指标 |
| bridge recv / governance / busy-truth | `task_bash/p13/arms/bridge_logs/bridge.log` access lines | 桥既有日志 |
| bridge queue / SSE flush | `/healthz.bridgeCounters`（accepted/queueDepth/sseWriteBatches/…） | 产品既有 add-only |
| frame/turn/child id | `childSessionId`（F02R9/F20/frame）+ `nonce`（probe turn id）+ `child_kernel` | 既有 |

## 2. 新增的「插桩」（仅分析侧，可整体移除）

`test_reports/f34/r13_5a/analysis/`：

| 文件 | 作用 | 侵入性 |
|---|---|---|
| `reanalyze_p13.py` | P13 B-new 逐样本段分解 + pairing 审计 | 只读；删除即无痕 |
| `parse_main_stages.py` / `stage_ledger_all.py` | 解析 F02R9 六阶段，B-old/B-new 同语义账本 | 只读 |
| `preflight_sublegs.py` | 用 bridge access log 拆 `resolved→preflight` 子腿 | 只读 |
| `final_ledger.py` | 合并 bridge 中断子区间，逐样本重建 `A_main` | 只读 |
| `redfirst.py` | 确定性 RED/GREEN 注入 | 只读（不改产品） |
| `r13_5a_entry.py` | F40 唯一入口包装（一次跑全部分析 + red-first） | 只读 |

**无产品代码改动**：`git` 层面 `cherry-studio-v1.9/`、`modules/`、`public/`、`r12_equiv3/**` 均未改；仅 `test_reports/f34/r13_5a/**` 与 `.trae/documents/` 文档。

## 3. 为什么这是「最小侵入」

- F02R9 阶段日志：产品既有、**env 门控、默认 OFF**；不设环境变量则零输出。R13.5a 只是读取 P13 已开启时留下的日志。
- `kernel_timing`：产品既有 add-only 指标（uint），R13.5a 只读 `/healthz`。
- 解析器全在 `test_reports/` 证据域，不 import 产品模块、不写产品路径；整个目录可删。

## 4. 观测自检（器械自检纪律）

| 自检项 | 结果 |
|---|---|
| 阶段链完整（6/6） | B-old 21/21；B-new 21/21 |
| 逐样本重建 `A_main` | max abs err ≤1.0ms（两臂） |
| 帧配对（`emitted` vs `F20 atMs`） | B-new 21/21 精确相等（≤1ms） |
| bridge 中断子区间配对 | B-new 21/21（session 一致、req/idle ∈ [stop_start, stop_end]） |
| 未观测即报红 | 已排除：所有判据先证明观测发生（见 `redfirst/redfirst.json`） |

## 5. 未覆盖 / 缺口

- `clock_skew_ms` **已直测**（renderer epoch − python epoch；b_new p50 −0.7ms / max abs 19.3ms；b_old p50 0.6ms / max abs 9.0ms）；它会给 `ipc_decide_to_enter` 带来最多 ~19ms 偏差（最坏样本），不影响 p50 结论。
- `post_idle_confirm` 内部机制（in-process mirror 更新 vs SSE 传播）未开内部插桩；位置已定，机制 = `UNDECIDABLE`。
- 未做 fresh live 臂（见 `decision.md` 残余）。
