# A2 / G03 终态 + /state 出口 — 判定（实现者视角 · 待独立复核 · 不自称闭合）

> 叶：F702 面-B 事件链支线 A2 / 车道首写者。run-scoped 证据：`test_reports/f702/a/a2/run-20261125T164110Z/`。
> 装置：进程内（真实 EventStore 富化 + 真实 adapter compat->V2 投影）。**live 桥 HTTP 腿 = BLOCKED(kernel_window)**。判定 owner ≠ 实现者；本条不构成 A2 闭合。

## 0. 前置步 0（已完成）
- 修 `session/test_r15_run_contract.py:129` 版本硬钉（E1-S10 已升 0.3.0，旧断言钉 0.2.0 → 1 failed/4 passed）。
- 改法：读最新 `changelog[0]` 版本，要求 `truth.version == 最新` 且 `>= 0.3.0`，保留 run 级 0.2.0 历史条目（append-only 不回退）；**未回退契约版本、未删测试**。
- 两跑原文：`p0/prestep0_red.txt`（`1 failed, 4 passed in 0.47s`）/ `p0/prestep0_green.txt`（`5 passed in 0.22s`）；相位取证 `test_reports/r15/w1/e7b/{red,green}/`。

## 1. P0 取证结论（现状 vs 14 字段 / 写路）
- **14 字段定义来源**：`u0_kernel_adapter._TERMINAL_PAYLOAD_MARKERS`（14 项）。判定「齐」= 该 14 标记在 terminal payload（/state 顶层 + terminal view + event data 复合）中可解析且非空。
- **module-i frame 非 14 字段载体**：`execution.SessionState.frame()`(15 键) / `router.SessionMeta.frame()`(17 键) 仅命中 3 个标记（`terminal_event_id`/`terminal_reason`/`fencing_token`）。**14 字段由 adapter `compat->V2` 投影产出**（`_tx_state_from_compat` + `_tx_terminal_view_from_event`，读 durable `session.terminal` 事件，store `_enrich_terminal_v2` 富化）。
- **写路条数（静态）**：`sess.state=_TERMINAL` 单点（`execution.py:1189`）；`request_terminal` 触发 2 处 = `execution.py:1180`（主路：interrupt/completed/failed）+ `router.py:1411`（死分片恢复，failed）；二者均经**同一** `EventStore.terminal` durable 写（`gateway.py:367`/`event/port.py:174`/`terminal_txn.py:591` 为同一 writer 的调用点）。**无第二条自造终态形状**。
- **503 条件**：`http_api` 的 `EUREKA_NOT_READY→503`（setup/pool/健康）；`/state` 出口 adapter 侧 `TX_UNAVAILABLE→503`（`_bp2_map_upstream_error`）。终态是已落账事实，不应因未就绪被拒。
- `run_start_seq`：execution frame / router frame / bridge BP-4 出口三处均在（additive）。

## 2. 五条判据（机制级 / live 分离）

| # | 判据 | 机制级 | live | 证据 |
|---|---|---|---|---|
| c1 | /state 200 + p95≤5ms | **PASS**（representable 200 无校验错；进程内 p95=1.726ms，n=21） | BLOCKED(kernel_window) | p1/green/green.json |
| c2 | TX4 14/14 字段 | **PASS**（14/14，state_validate_errors=[]） | BLOCKED(kernel_window) | p1/green/green.json m14 |
| c3 | 503=0 | **PASS**（终态查询 n=21 TX_UNAVAILABLE=0） | BLOCKED(kernel_window) | p1/green/green.json fails=0 |
| c4 | exactly-once | **PASS**（二次 terminal→EUREKA_SESSION_TERMINAL；count=1） | BLOCKED(kernel_window)（durable 级已证） | p1/green/green.json |
| c5 | 两终态写路归一 | **PASS(static)**（单 durable writer；单 `sess.state=_TERMINAL`） | — | p0/forensics.json write_paths |

- **红先证两跑**：RED = 薄 terminal 事件（pre-R15 6 字段）→ 投影抛 `TX_UNAVAILABLE`、14 标记仅 1/14（缺陷可复现，非恒真）；GREEN = 富化事件 → 14/14。见 `p1/red/red_first.json`。
- **prereg 门**：prereg mtime `16:41:30.778Z` < P1 red `16:44:24.888Z` / green `16:44:35.884Z` → 成立。

## 3. A1 回归
- `p2_a1_regression/green.json`：m1 新连接/s=0.0、m2 WinError10048=0、m3 terminal 投递=21/21、m4 ledger_but_not_live=0 → **PASS**（wall 31.2s）。A1 落地的 http_api 有界重试/共享游标/唤醒开关未被本叶改动（本叶未改产品 .py）。

## 4. 残余 / 回退 / 待裁
- **c5 口径提请独立复核**：`router._recover`（死分片恢复写 reason=failed）是否计入 V1=A「第二条写路」——同 durable 写、exactly-once，但触发点独立。建议按「单 durable writer + 2 触发」口径裁定。
- **旧读路 compat 回退**：本叶**未触发**任何回退；`_tx_state_from_compat` compat 分支为常态在途（非回退动作）。若未来需切旧读路（face-topology §九 A2 回退项），须人类确认。
- **live 腿**：缺隔离核实例窗口（独立 offset + 独立 userData + OFFSET_REGISTRY 登记）→ `BLOCKED(kernel_window)`；不得以机制级冒充 live PASS。

## 5. 未触碰 / public
- 未触 `public/**`（s0601 需求 = 无）。
- 产品 .py 未改（仅修测试文件 `test_r15_run_contract.py`）。未触碰文件 mtime（UTC）见 `p4/verdict.json`；均早于本叶 run 起点（16:41:10Z）或属 A1 前序落点（16:18/16:19）。
