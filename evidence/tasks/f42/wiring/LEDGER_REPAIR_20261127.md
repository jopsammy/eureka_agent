# f42 · 7G-1 · 账本定点修复 + 8770 受控重启 留痕

> 叶：f42 支线 7G-1（数据修复 + 受控重启）。人类已明确授权「允许修复后重启」。
> 本叶**只改一行数据 + 写报告**，不改产品代码（鲁棒性改造归 7G-2）。
> 结局：**PASS**（四值）。修复 17:58:24，桥恢复 18:00:10，三端点 200，TUI `/sessions` 13 行无错误。

---

## 一、结论（四值）

| 项 | 结果 |
|---|---|
| 账本修复 | **PASS** |
| 加载自检 | **PASS**（`SubmissionStore` 构造即 `_load()`，无异常；该 submission 终态 `execution_succeeded` v6） |
| 8770 重启 | **PASS**（guard pid 15120 / bridge pid 36344 / kernel 23336，`/healthz` 200） |
| 三端点 | **PASS**（`/api/session` 200 ×13、`/api/session/active` 200、`/api/capability/semantics` 200） |
| TUI `/sessions` | **PASS**（header `会话列表[桥+本地索引]`，13 行，无 `桥拉取失败`/解析错误；按 PID 关闭） |

**总判定：PASS**。无二次改数据，无产品代码改动。

---

## 二、备份（同目录）

| 版本 | 路径 | size (B) | sha256 |
|---|---|---|---|
| 修复前全量 | `modules/模块3_控制面闸门/data/submission_events.jsonl.bak_20261127_pre_repair` | 2647488 | `2d39becb9e9818c9f479e46eb0e39c8d313418e3211904eb96e4206ae2b57453` |
| 修复后 | `modules/模块3_控制面闸门/data/submission_events.jsonl.bak_20261127_post_repair` | 2647212 | `3fee7dbf93c65c047e7a490244b0e5dc46ea7ea70a3f2b4f17648f42b8412a97` |
| 现行真账本 | `modules/模块3_控制面闸门/data/submission_events.jsonl` | 2647212 | `3fee7dbf93c65c047e7a490244b0e5dc46ea7ea70a3f2b4f17648f42b8412a97` |

> 注：11-26 17:49 的 `submission_events.jsonl.bak_20261126_quarantine_pre` **不用于回滚**（会丢今天事件）；本次以 17:58:24 的 pre_repair 为回滚点。

---

## 三、定点修复

- 删除前总行数 **4334** → 删除后 **4333**（trailing newline 保留，LF 行尾；无 CRLF）。
- 仅删除 **第 4279 行**；未改其它行、未重排、未写任何「修复标记」。
- 删除后逐行校验：删除点之前/之后各行与 pre_repair 完全一致；被删行内容不再出现在文件中。

### 删除行原文（逐字）

```json
{"event_id": "2f222913-5a90-45b7-90fd-cd29e95737a3", "submission_id": "gn004-prokaryon-lease-heartbeat-20261127-01", "sequence": 6, "occurred_at": "2026-11-27T00:45:54.231455+08:00", "source": "madoka", "expected_version": 5, "event_type": "recovery_required", "payload": {}}
```

### 删除依据（同一 submission `gn004-prokaryon-lease-heartbeat-20261127-01`）

| 原行号 | sequence | event_type | expected_version |
|---|---|---|---|
| 4279（删） | 6 | `recovery_required` | 5 |
| 4303（留） | 6 | `execution_succeeded` | 5 |

两行同为 seq=6、同 expected_version=5、同 submission；保留的 `execution_succeeded` 才是正确终态，被删的 `recovery_required` 是重启失败关闭时误插、随后被取代的悬挂行。删除后该 submission 事件链 = `1 accepted → 2 question_asked → 3 human_approved → 4 dispatch_started → 5 execution_started → 6 execution_succeeded`，连续无断。

---

## 四、加载自检

- 入口：`modules/模块3_控制面闸门/submission_store.py` → `SubmissionStore(events_path=…)`（构造函数调用 `_load()`）。
- 结果：**无 `SubmissionStoreError`**；`snapshot('gn004-prokaryon-lease-heartbeat-20261127-01')` → `status=execution_succeeded`，`version=6`。
- 通过断言：`final status == execution_succeeded`（否则脚本 exit 2）。

---

## 五、8770 重启（自有机制）

- 方式：`u0_bridge_standalone.launch_detached(port=8770, wait_ready_s=5)`（沿用原 guard 路径 `test_reports/bridge_standalone_guard.json`；起前 `--status` 显示 guard 不存在，无脏状态需重建）。
- guard pid **15120**；bridge pid **36344**（sidecar `桥 instance ready=true`，`boundAt 18:00:10.136`）。
- kernel：`http://127.0.0.1:23336`，`kernelChannel=up`。
- `/healthz`：200（`EurekaU0Bridge/1.0`，`startedAt 18:00:10`）。

### 三端点实测

| 端点 | code | 断言 | 结果 |
|---|---|---|---|
| `GET /api/session` | 200 | `data.sessions` 为数组，count=13 | PASS |
| `GET /api/session/active` | 200 | `data.session_ids=[] source=kernel stale=false` | PASS |
| `GET /api/capability/semantics` | 200 | `schemaVersion 1.0.0 / semanticVersion 1.1.0 / count 12` | PASS |

---

## 六、TUI 复验

- 命令：`eureka-tui.exe --bridge http://127.0.0.1:8770`（release 2550784 B / sha256 `f609979e9a0ef7c8f24d5f5a2f4f84de448d657889c9c049d0e858f1bd0e4118`），ConPTY 注入 `/sessions`。
- 断言：header 出现 `会话列表[桥+本地索引]`；列表含 `1..13` 行；**无** `桥拉取失败`/`会话列表解析失败`/`桥不可用`/`请求超时`/`传输错误`。
- 关闭：按 TUI 自身 PID（36308）`terminate()`，`alive_after_close=False`。
- 结果：**PASS**。

---

## 七、停机 / 恢复时刻

| 事件 | 时刻 |
|---|---|
| 停机起点（8770 DOWN） | **2026-11-27 17:46:53** |
| 账本修复完成 | 2026-11-27 17:58:24 |
| 桥恢复（sidecar ready / healthz 200） | **2026-11-27 18:00:10** |
| 停机时长 | ≈ **13 分 17 秒** |

---

## 八、他路影响

- 8770 为**全机共享桥**：停机段内所有经该桥的 TUI / Cherry 会话面连接中断；本次受控重启只起**单一共享实例**（非另起私有桥），恢复后共享面回到同一 pid 36344。
- 核（kernel 23336）未被触碰，`kernelChannel=up`；治理层数据除删除的这一行外无任何改动。
- 未按进程名/端口模糊清场；只 `launch_detached` 自身机制起 guard，只按自身 PID 关 TUI。
- 无二次改数据；无密钥打印。

---

## 九、脚本与时间墙（纪律）

| 脚本 | 用途 | 时间墙 |
|---|---|---|
| `_repair_ledger_20261127.py` | 备份 + 定点删除 + 加载自检 | `Deadline(60s)` + `run_with_wall(60s,exit124)`；实测 wall 125.7ms |
| `_restart_bridge_20261127.py` | `launch_detached` + healthz/端点 | `Deadline(110s)` + `run_with_wall(120s,exit124)`；实测 wall 14.5s |
| `_tui_verify_20261127.py` | ConPTY 注入 `/sessions` + PID 关闭 | `Deadline(45s)` + `run_with_wall(60s,exit124)`；实测 wall 7.3s |

均 `print(pid)`、`finally` 清理、失败不重试同法。

---

## 十、未闭合 / 备注

- 本叶**未做**通用鲁棒性改造（归 7G-2）：加载器遇「同 seq 重复终态」仍会抛错；本次仅清数据，产品代码零改动。
- 若后续复发同类脏账本，仍应走「备份 → 定点 → 加载自检」同一路径；根治由 7G-2 承担。
