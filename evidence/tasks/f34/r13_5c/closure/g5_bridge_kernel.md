# G5 — 桥 / 核 `/api/session/status`（R13.5c closure）

> 证据：`r13_5b/out/*/timeline.json`（`busy_pre` / `child_cherry`）、`r13_5/task_bash/p13/arms/bridge_logs/bridge.log`、
> `p10_child_check.py:234`、`u0_capacity_params.py:149`。纯离线，无新 live。

## 1. 现状

| 子项 | 观测 | 判定 |
|---|---|---|
| 核 `GET {kernel}/session/status` | R13.5b 21/21 `busy_pre` 命中 child（confirm 前采样） | **存在**（时点敏感） |
| 核端点（P10 smoke n=1） | `router_status_n=1`、`child_in_router_status=false`（probe TIMEOUT 之后采样） | **矛盾** |
| 桥 `GET {bridge}/api/session/status` | **零观测**；桥日志只记 `GET /api/session/status 200`，无响应体 | **UNDECIDABLE(零观测)** |
| 桥读合并 | `BRIDGE_READ_COALESCE_TTL_MS=500`（`u0_capacity_params.py:149`） | 采样须间隔 >500 ms |
| G5 作为 A_main 不可测成因 | A_main 21/21 可观测、`child_cherry` 非空 | **FAIL（不成立）** |

## 2. 结论

- **G5 桥端点 = `UNDECIDABLE(零观测)`**；核端点 = `UNDECIDABLE(矛盾观测)`（时点/注册面敏感）。
- G5 不能解释 F34 A_main 不可测（已可观测 21/21）。
- **F40 执行 PASS ≠ 器械自检 PASS**；本项不得写成产品红/绿。

## 3. 最小可执行补观测（下一轮；墙内）

1. 独立实例（非共享核/桥；offset 51），`kernel_backend=prokaryon`；记录 `healthz.kernel_timing.backend` 与 `/healthz` role。
2. 经 cherry task 拉起长任务 child（≥60 s），拿 `child_kernel` / `child_cherry`。
3. 三个时点：① child busy ② 终态后 +0 s ③ +2 s；每点连续 3 次、间隔 **600 ms**（> 500 ms TTL）：
   - 桥 `GET {bridge}/api/session/status` → `bridge_ids` / `bridge_n`
   - 核 `GET {kernel}/session/status` → `kernel_ids` / `kernel_n`
   - 桥 `/healthz.bridgeCounters.readCoalesceCacheHits`
4. 判据：三时点各 `child ∈ bridge_ids` **且** `child ∈ kernel_ids` ⇒ 成立；任一端任一已定义时点缺失且另一端在场 ⇒ `FAIL(分叉)`；不可采 ⇒ `BLOCKED`。
5. 红先证：伪造 sid 查询必须被断言为「在集合内」并抛 `AssertionError`（RED）；真实 child 在集合内（GREEN）。
6. 器械自检：两次端点 HTTP 200、`len(kernel_ids) >= 2`、`bridgeCounters` 可读。

## 4. 本轮判定

**`UNDECIDABLE(零观测)`**（桥端点）；核端点矛盾观测保留。**未跑 live**；§3 为最小可执行探针。
