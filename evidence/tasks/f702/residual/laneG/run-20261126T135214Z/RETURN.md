# R-4-b 两处遗留收尾 · laneG 叶 RETURN

> run: `test_reports/f702/residual/laneG/run-20261126T135214Z/` · 2026-11-26
> 对象 = **R-4-b 的两处遗留**：① `/healthz` 桥侧就绪闸门接线；② 真核冷路径重测。
> 持 `T-bridge`（`u0_http_bridge.py` `/healthz` 区段）+ `T-adapter`（只读；**本叶未改 adapter**）。
> 召回块：已加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch），每个节点显式召回；
> 本叶未再向下委派（bridge 单文件闭合 + 复用 laneC 真核 harness，无独立子闭合；异常含"自建指标/自建代码"故做了独立预演证伪——见 §2 pre-existing 复现）。

## 0) 改动范围（bridge-only + 1 测试白名单）
- **仅改** `modules/模块0_核适配层/u0_http_bridge.py`：
  - `_HEALTHZ_PREWARM_MAX_MS=5000` + `_BRIDGE_PREWARM_KICKED` 标志 + `_mark_prewarm_kicked()`（约 `:3730` 区段）；
  - `_handle_healthz` 返回前接入 adapter 就绪契约（约 `:7712` 区段）；
  - `run_bridge` 起预热线程前 `_mark_prewarm_kicked()`（`:9752`）。
- **另改** `test_u0_blackbox.py`：`add_only` 白名单登记新 add-only 键 `"prewarm"`（该测试自述为 add-only 注册面，登记即合规）。
- **未改**（按任务禁令）：`u0_kernel_adapter.py`（sha 前后同为 `0A8B6BB5…DD3`，post_check `adapter_unexpected_change=false`）、R-4 `stop_on_type`、R15 `replay_session_events`、A1、EAS、execution、`public/**`。
- diff：`meta/bridge_change.diff`（3 hunks）。sha256：bridge `A42C0A89…E54FC` → `677517D6…CB05`。

## 1) 桥侧接线 diff + 有界语义
- **接线**：`/healthz` 返回前读 `_kernel_cfg.prewarm_state()`；当 `status=="warming"`（或 `idle` 且桥已踢预热线程＝启动微窗口）时调 `wait_prewarm_ready(min(prewarm_wait_ms(), 5000))`，随后把 `prewarm_healthz_block()` 以 **add-only** `payload["prewarm"]` 附上。
- **有界**：等待上限 = `EUREKA_PREWARM_WAIT_MS`（缺省 1800ms），再经 `_HEALTHZ_PREWARM_MAX_MS=5000` 夹逼（防 env 误配无界）；**超时/失败仍 200**，标 `prewarm_incomplete=true`（可观测）；观测面异常（try/except）绝不使 healthz 变 5xx。
- **非阻塞源**：只在 `warming`（或启动 idle 微窗口）等待；steady/已 complete/disabled 即时读回。单测直建桥（`create_bridge_server`，不踢预热）`_BRIDGE_PREWARM_KICKED=False` ⇒ 不等待。
- **语义证据（真实桥 HTTP，`healthz_semantics.json`，all_ok=true）**：
  | 场景 | 延迟 | prewarm 状态 |
  |---|---|---|
  | idle（未启动） | 2.61ms | idle / incomplete=true |
  | warming + `WAIT_MS=400` | 417.0ms（有界≈400） | warming / incomplete=true |
  | complete steady | 1.69ms | complete / incomplete=false |
  | complete repeat | 1.69ms | complete |
  | disabled | 1.25ms | disabled / complete |
  | `WAIT_MS=0`（回退）warming | 1.20ms | warming / incomplete=true |
  | 误配夹逼 `WAIT_MS=999999` | — | `eff_wait=min(999999,5000)=5000` |
- **回退开关**：`EUREKA_PREWARM_WAIT_MS=0`（不等待）/ `EUREKA_PREWARM_DISABLE=1`（adapter 侧停多 profile 预热）。

## 2) healthz / 回归
| 套件 | 结果 |
|---|---|
| `test_u0_blackbox.py`（N1 healthz 契约 + add-only 白名单） | **17 passed** |
| `test_healthz_counters.py`（prokaryon 侧 healthz 计数基线） | **2 passed** |
| bridge 合批（blackbox + b7_guard_healthz + backlog + overload + u0_http_bridge） | **132 passed + 34 subtests, 1 failed** |

- **唯一失败 = pre-existing（非本改动）**：`test_u0_http_bridge.py::TestHumanWaitKeepsSseAlive::test_live_client_survives_many_silent_check_cycles`（`_Handler` 缺 `server` 属性，SSE `_stream_events` 路径，`u0_http_bridge.py:8629`）。
  **red-before-green 反证**：把本叶的两处 healthz 编辑**移除**后重建 before，单跑该用例**同样 FAIL**（同 `AttributeError: '_Handler' object has no attribute 'server'`，行号因本叶插入位移 8629→8590）；证明与本改动无关。证据：`p1_healthz/pytest_bridge_suite_final.txt`、`p1_healthz/_prove_preexisting.py`。
- healthz 形态不回归：新增键仅为已登记 add-only `prewarm`；必需 N1 键 14 项齐（见 `three_value_compare.json.first_healthz.run1.body_keys`）。

## 3) 真核冷/steady 三值对比 + 分解
> 隔离 prokaryon 核（23525）+ 专用桥（8825/8826）；真模型 `deepseek-flash`；offset 65 已登记（IN USE→RELEASED）。
> 探针：`p2_realkernel/r4b_live.py`（run1）、`r4b_attrib.py`（归因）；汇总 `three_value_compare.json`。

| 读数 | 改前真核 (laneC) | fake 剖面 (laneF) | **改后真核 (laneG)** |
|---|---|---|---|
| 冷首调 `/state`（≈首 `_tx_find_terminal_event`） | **1915.792 ms** | 4.725 ms* | **641.2 ms**（run1）/ **637.2 ms**（attrib） |
| steady p50 / p95 | 29.722 / 32.897 ms | —（replay p50 3.31/p95 3.99） | **13.011 / 14.485 ms** |

\*fake 剖面 = adapter-only 假核、无桥、无真核（仅证明「客户端构造可离路径」的结构结论，**不是 e2e**）。

- **降幅**：真核冷 1915.8 → 641.2 ms（−1274.6ms，**−66.5%**）；steady 不回归（13.0ms ≤ laneC 29.7ms）。
- **分解（`r4b_attrib.py`，核保持热、只重起桥隔离变量）**：
  | 变量 | 冷首调 |
  |---|---|
  | 桥#1 新起（客户端冷）+ 核冷 | 637.2ms |
  | 桥#2 新起（客户端冷）+ **核已热** | **35.1ms** |
  | 桥侧残差（35.1 − steady 29.3） | **5.78ms** |
  | 核侧首次 replay 冷 | **602.1ms** |
  - **结论**：桥侧客户端构造已由预热完全移出请求路径（残差 ≈6ms）；**残余 ≈602ms = 核侧首次 `/api/event` replay 冷**（SSE 首订阅/首次回放），非 adapter/桥可及范围（execution/router 禁改）。

## 4) 清理证据（只按自身 PID 树）
- run1 `cleanup.json`：`bridge --stop rc=0`（guard+bridge killed, pidfile removed）+ `kernel taskkill /PID /T /F 16820`；`ports_free={kernel:true,bridge:true}`；`avail_after=6378MB`。
- attrib `cleanup.json`：`stop b1/b2 rc=0` + `kernel taskkill /PID /T /F 30636`；`ports_free={kernel:true,b1:true,b2:true}`；`avail_after=12357MB`。
- 未按名清场、未重启共享核/桥、未触他支线 / 人类 Cherry；23525/8825/8826 现均 FREE。

## 5) 未触碰证据（`meta/post_check.json`，对比 `preflight/preflight.json` 基线）
- `public/**`：93 文件 sha 全等，`public_diffs=[]`（`public_unchanged=true`）。
- `execution.py` / `router.py` / `http_api.py` / `EAS(EurekaAgentService.ts)`：sha 全等，`untouched_diffs=[]`。
- `u0_kernel_adapter.py`：前后同为 `0A8B6BB5…DD3`（`adapter_unexpected_change=false`）。
- watch 变更仅 bridge + `test_u0_blackbox.py`（预期）。
- `BLOCK-1`：preflight `SubmissionStore()` 载入 `load_ok=true`（账本已修复），未绕改账本。

## 6) 未触碰面 + 残余（诚实标注）
- **残余（非本叶范围）**：真核冷仍未到 steady，根因已归因为**核侧首次 replay 冷（≈602ms）**——属 prokaryon 内核首次 `/api/event` 回放冷启，落在 execution/router/A1 等禁改面。**可压缩建议（未做）**：桥启动时对核做一次一次性「暖 replay」（throwaway `/api/event` 订阅）把核冷也前移；需人类裁决（触及核 replay 路径，属新行为）。
- **首 /healthz 延迟偏大（诚实披露）**：真实桥首 /healthz ~3.5–3.6s。分解 = 预存在的「桥在 `serve_forever` 前做治理/b7 启动≈1.8s 期间请求在 listen backlog 排队」+ 本闸门「有界等待预热≈1.6–1.8s」。二者叠加。**本闸门自身贡献有界 ≤1800ms 且仅首调**；steady /healthz 即时（1.7ms）。首 200 常伴随 `prewarm_incomplete=true`（因预热总耗时 ~2.2s > 1800ms），编排方据该字段继续轮询至 complete（本 harness 即如此）。
- **不越级宣称闭合**：桥侧接线 = 已交付（有界语义 + 观测面 + 回归）；真核冷 = **641ms（−66.5%），残余 602ms 归核侧、超本叶写面**。建议交独立复核与人类裁决是否接受「核侧首 replay 冷」为 accepted residual 或另立 launch-time kernel warm 任务。

## 证据索引（run-scoped）
- `meta/bridge_change.diff`、`meta/post_check.json`、`meta/run_dir.txt`
- `preflight/preflight.json`（BLOCK-1 / sha before / untouched baseline / resource gate）
- `p1_healthz/healthz_semantics.json`、`pytest_u0_blackbox`（final suite 内）、`pytest_healthz_counters.txt`、`pytest_bridge_suite_final.txt`、`_prove_preexisting.py`
- `p2_realkernel/r4b-live*`：`r4b-laneG/summary.json|cleanup.json|manifest.json`、`r4b-attrib/summary.json|cleanup.json`、`three_value_compare.json`
