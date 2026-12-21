# wave-4A 验证叶 · 通道 A 回归取证（2026-12-10）

> 只跑测试与取证，不改业务代码。范围 = R1/R2/R4/R6 改动面。
> 召回：skill `G0-zero-mask-meta-discipline-ritual` + `popper-sword-coding`（本节点显式召回）。

## 一、逐面真实计数

### Kernel（pytest, D:\miniconda3\python.exe, workdir=D:\eureka_agent）

| 套件 | 命令 | passed | failed | skipped | 时长 |
|---|---|---|---|---|---|
| `event/`（全目录，6 文件） | `pytest modules/模块i_EurekaProkaryon/event/ -q` | 86（复跑）/ 85（首跑） | 1（首跑，复跑 0） | 0 | 5.1s |
| session 9 文件 + aep autoscaler | 见下 | 76 + 19=95 | 0 | 1 | 97.3s + 1.5s |

session 9 文件 = `test_execution / test_failed_terminal_error_code / test_activation_handshake / test_model_retry / test_compaction / test_summarize_failure / test_f701a_lease_heartbeat / test_f701a_lease_hardening / test_r15_e12_lease_reclaim`。
`aep/test_autoscaler.py` → 19 passed。

### Bridge（pytest）

| 套件 | passed | failed | 备注 |
|---|---|---|---|
| 5 名文件（activation_handshake_bridge / bridge_log_stderr_denoise / u0_b7_guard_healthz / u0_kernel_backend_r13_5 / u0_bridge_terminal_routes） | 77 | 1 | 失败 = `test_green_no_bridge_aggregation_or_aep` |
| `test_u0_http_bridge.py`（按需） | 74 | 5 | TestHealthzB7Contract ×5（环境代理 502） |

### Cherry main + renderer（vitest v3.2.4）

一条命令全跑（json 取证 `cherry_vitest_all.json`）：`numTotalTests=48, numPassedTests=47, numFailedTests=1`。

| 文件 | passed | failed |
|---|---|---|
| kernelCredentialErrors.test.ts | 10 | 0 |
| activationHandshake.test.ts | 5 | 0 |
| BridgeProcessManager.stderrLevel.test.ts | 3 | 0 |
| gateState.failClosedLogThrottle.test.ts | 2 | 0 |
| EurekaAgentService.wp4TerminalReconcile.test.ts | 14 | 0 |
| EurekaAgentService.terminalFrame.test.ts | 10 | 1（KB-2b） |
| agentPanelI18nKeys.test.ts | 1 | 0 |
| CustomAgentsSettings/i18nKeys.test.ts | 2 | 0 |

## 二、失败归因表

| 用例 | 现象 | 隔离复跑 | 本次引入 | 证据 |
|---|---|---|---|---|
| `event/test_terminal_txn.py::test_16_concurrent_commits_yield_one_terminal` | 16 线程并发 commit 出现 `TX_NOT_FOUND`，1/2 全量跑触发 | 单用例 3/3 passed；`event/` 全量复跑 86/86 | **否**（预置并发抖动） | `terminal_txn.py:471...` 的 commit 并发路径；R1 改动 = `event/store.py:169 _assert_terminal_error_code_contract`（仅校验 reason/error_code，不触 transaction 行查找，亦不产 `TX_NOT_FOUND`） |
| `test_u0_bridge_terminal_routes.py::TestBridgeNativeRoutes::test_green_no_bridge_aggregation_or_aep` | `GET /api/session` 返回 200（kernel:/session 空列表），断言期望 404 | 单用例确定性 FAIL（3.5s） | **否**（测试陈旧） | 桥已加路由 `u0_http_bridge.py:7276 (^/api/session$, GET, _handle_session_list)`，注释 f42 P1 2026-11-27；测试断言注释日期 2026-11-26（`test_u0_bridge_terminal_routes.py:978`），早于路由落地 |
| `test_u0_http_bridge.py::TestHealthzB7Contract` ×5 | `JSONDecodeError: Expecting value char 0`（空 body） | 类隔离确定性 FAIL | **否**（环境：Windows 系统代理） | 探针 `probe_b7_healthz.py`：`trust_env=True → 502/len=0`，`trust_env=False → 200/len=3618`；该测试类 `_healthz()` 用裸 `httpx.get`（`test_u0_http_bridge.py:1813`）未设 `trust_env=False`，其余类均已设 |
| `EurekaAgentService.terminalFrame.test.ts::KB-2 路由正确性 > KB-2b kernel-only 腿` | `report.children` 期望 `['ses_ext_kb2b']` 实得 `[]`（:332） | 单文件确定性 FAIL（含设置 `EUREKA_KERNEL_BASE_URL=...:4096` 仍 FAIL） | **否**（预置；F702 C5 的 `?fresh=1` 与陈旧 mock 不符） | `runSessionCascade` 用 `getKernelBusySessionIdsCoalesced({fresh:true})`（`EurekaAgentService.ts:9669`）→ 路径 `/api/session/status?fresh=1`（`:5905`）；测试 busy mock 正则 `/\/api\/session\/status$/`（`terminalFrame.test.ts:125`）不匹配 `?fresh=1` → busy 抛错被吞 → `busyIds=null` → 非 subtree 下 kernel 腿被跳（`:9741`）→ `children=[]`。`?fresh=1` 属 F702 C5（预置），非本 wave R1/R2/R4/R6 |

## 三、总判定

- **本次改动面（R1/R2/R4/R6）回归无损**：
  - R1 终态单一权威 → `event/`（复跑 86/86）、`test_failed_terminal_error_code.py`、session 批全绿。
  - R2 传播不发明 → `kernelCredentialErrors.test.ts` 10/10、`wp4TerminalReconcile.test.ts` 14/14。
  - R4 观测分级 → `BridgeProcessManager.stderrLevel` 3/3、`gateState.failClosedLogThrottle` 2/2、i18n 1+2、`test_bridge_log_stderr_denoise.py` 全绿。
  - R6 握手 → `activationHandshake.test.ts` 5/5、`test_activation_handshake.py` / `test_activation_handshake_bridge.py` 全绿。
- 4 处失败均为**预置/环境**，与本次 R1/R2/R4/R6 改动逻辑无关（见归因表）。

**总判定：回归无损（改动面）；4 项非本次引入失败单列。**

## 四、未解 / 不可判定项

- `test_16_concurrent_commits_yield_one_terminal`：并发抖动，建议后续加确定性锁/重试或标注 flaky（不影响本 wave 判定）。
- `test_green_no_bridge_aggregation_or_aep`：测试陈旧（断言 404 vs 路由 200），应由对应 owner 更新断言或确认产品语义，未在本 wave 修（仅回归，不改）。
- `TestHealthzB7Contract`：纯环境代理问题，非产品缺陷；修法 = 测试改 `httpx.Client(trust_env=False)`（未在本 wave 修）。
- `KB-2b`：陈旧 mock 与 F702 C5 `?fresh=1` 不符；建议 mock 正则放宽 `?fresh`（未在本 wave 修）。
- 无 task_id 产生（本节点为叶，未向下委派）。
