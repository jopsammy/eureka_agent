# engage 首条提示探针幽灵会话修复 · 独立复核报告（叶 V-B）

- 复核角色：独立复核叶 V-B（只读 + 独立测试 + 对抗验证；不采信实现者自述；未改产品代码/未重启活栈）
- 复核时间：2026-12-15 22:35–22:50 (+08:00)
- 复核对象：`cherry-studio-v1.9/src/main/services/eurekaEngageProbe.ts` 及接线（index / EurekaRuntimeManager / SessionService）
- 结论：**FAIL（不通过，需返修；不建议现在进入主线程重建 out/活测）**
  - 真实 `interrupt → DELETE /api/session/:id` 链路确实存在且经真实临时 Prokaryon HTTP 集成验证可用；
  - 正常路径（create → prompt → interrupt → DELETE → 本地 mirror 清理）有效，16 新测试 + 121 回归测试 + 相关文件 typecheck 均绿；
  - 但存在**确定的超时误判 Bug（超时被当取消，handshake/create 不重试）**、**create 超时/取消无 id 泄漏**、**marker 设置时序导致的镜像登记竞态**、**single-flight 跨调用者 AbortSignal 串扰**；因此不能判定“修干净且无回归”。

---

## 一、必须独立验证点 —— 逐项结论

| # | 验证点 | 结论 | 摘要 |
|---|---|---|---|
| 1 | 真实路由存在性 / 集成正确性 | **PASS（路由）/ FAIL（边界泄漏）** | 静态链路 + 临时真实 Prokaryon HTTP 集成均验证 `POST /abort`（或 `/interrupt`）→ `DELETE /session/:id` 可用，busy 409 → interrupt → DELETE 200 → GET 404 → 幂等 200；但 create 超时/取消拿不到 id 时会泄漏 kernel 会话（详见 §三-F1/F2）。 |
| 2 | 真实 create+prompt 链路保留 | **PASS（正常路径）/ FAIL（超时重试与并发取消）** | 真实 POST create + prompt 未被跳过/伪造；single-flight 确实只创建 1 个会话；但 `fetchWithTimeout` 把超时误判为 `AbortError`，导致 handshake 超时与 create 超时不重试；并发调用加入者自身 AbortSignal 被忽略，首调用者取消会殃及加入者。 |
| 3 | 幽灵本地可见性 | **FAIL / GAP（正常清理通过，竞态未闭合）** | 标记后的入口拦截 + insert 前拦截有效；`cleanupProbeKernelMirrorSession` 的 mirror 过滤与拒绝非 mirror 行正确；但 marker 在 create 响应解析后才设置，`session.created` 事件先到时仍可登记（并短暂可见）；若登记 insert 与 cleanup 交叠，cleanup 见过空行后 insert 提交会留下可见行。 |
| 4 | 独立重跑测试 | **PASS（现有测试/回归/typecheck）** | 独立经 `test_entry_adapter.py` 重跑：新测试 2 files/16 passed；回归 7 files/121 passed；合计 9 files/137 passed；tsconfig.node 任务的 6 个文件 0 error（全量仍有 18 条既有无关 error）。现有测试未覆盖本次发现的三类对抗缺口。 |
| 5 | 并发 / 保护面 / 活栈 | **PASS** | 声明 6 个文件 sha256 与现文件逐字一致；`EurekaAgentService.ts` 仍为 `62628866DB00...`、mtime 21:26:56；`public/`、`.eureka/rules/`、`.trae/rules/`、`.eureka/.anchors/` 无 21:40 后改动；活栈 PID 36932/44772/40792/28984 仍在；`out/` 仍为 20:29 旧构建（含旧探针、无新符号）。 |
| 6 | 残余 | **GAP / RISK** | 旧幽灵仍未清理（已登记）；create 无响应窗口泄漏；清理失败仍 accepted=true，重启后 marker 丢失可能被冷启动 diff 重新登记；最坏激活等待约 32–42s（健康路径额外 4 个 HTTP 调用），可能拖慢 engage 体感。 |

---

## 二、逐项证据

### 2.1 真实路由存在性 / 集成正确性

#### 静态链路（全部命中）

- 桥路由：`modules/模块0_核适配层/u0_http_bridge.py:7791`
  - `^/api/session/(?P<sid>[^/]+)$` + `DELETE` → `_handle_session_delete`
- 桥删除实现：`u0_http_bridge.py:9561-9575`
  - `_forward_capability("session.delete", sid, invalidate_session_id=sid, not_found_ok=True, empty_success_payload={"already_absent": True, ...})`
- 能力路由：`modules/模块0_核适配层/u0_session_capability_bridge.py:91-96`
  - `"session.delete": {"method": "DELETE", "path": "/session/{session_id}"}`
- 桥中断路由：`u0_http_bridge.py:7707` 附近注册 `POST /api/session/:sid/interrupt` → `_handle_interrupt_session`（`:9605-9643`）
- 适配器中断实际打到核的 `/abort`：`modules/模块0_核适配层/u0_kernel_adapter.py:2144`
  - `_request_json("POST", f"/session/{session_id}/abort", json_payload=payload)`
- 核路由（`modules/模块i_EurekaProkaryon/session/http_api.py`）：
  - `_RE_ABORT`（`:131`）→ `:1629-1635` 调 `app.service.interrupt(...)`（别名，实际支持）
  - `_RE_INTERRUPT`（`:129`）→ `:1611-1616` 调 `app.service.interrupt(...)`
  - `DELETE` 匹配 `_RE_SESSION_GET` → `:1671-1677` 调 `purge_session`
  - `_RE_PROMPT_ASYNC`（`:70`）→ `:1602-1609` 调 `prompt` 并返回 204
- 核实现：
  - `router.py:1592-1761` / `execution.py:6111-6186` 有真实 `purge_session`（busy 409 `EUREKA_PURGE_BUSY`、幂等 `already_absent`、硬删事件）
  - `execution.py:6797-6879` 有真实 `interrupt`（设置 terminal、返回 202/200）

#### 独立真实临时核 HTTP 集成（非 mock）

证据：`test_reports/engage_probe_20261215/verify_run_route_chain/v-b-route-chain/stdout.log`
脚本：`test_reports/engage_probe_20261215/verify/verify_route_chain.py`

实测（临时随机端口 ExecutionApp，fake runner 慢回合；未触碰活库）：

- `POST /session`（body `{agent:"eureka", model:{provider:"deepseek", model_id:"deepseek-flash"}}`）→ `201`，响应含 `id`（投影自 session_id）
- `POST /session/:sid/prompt_async`（body `{"parts":[{"type":"text","text":"eureka runtime first-prompt handshake"}]}`）→ `204`
- busy 时 `DELETE /session/:sid` → `409 EUREKA_PURGE_BUSY`
- `POST /session/:sid/abort`（桥 `interrupt` 实际落点）→ `200`；`DELETE` → `200 purged包含sid`；`GET` → `404`；二次 `DELETE` → `200 already_absent=true`
- 另一会话用 `POST /session/:sid/interrupt` 同样 `202` → `DELETE 200` → `GET 404` → 幂等 `200 already_absent`
- `ROUTE_CHAIN_VERDICT=PASS`

说明：桥层 `_handle_session_delete` 经 `_forward_capability` 有 madoka gate 前置（`u0_http_bridge.py:9068`）；本任务 `probeFirstPrompt` 在 `handshake`（`GET /api/madoka/state` 返回 `data.enabled=true`）通过后才执行，与清理前提一致。若运行中用户切回 chatbox，则 DELETE 会 503，属额外边界（见残余）。

#### 清理顺序 / 幂等 / 异常路径

- `eurekaEngageProbe.ts:319-374`：interrupt（best-effort）→ DELETE 重试（遇 409 再 interrupt；404 视为已删；5xx/429 重试；其他 4xx 停止）；再 `cleanupLocalMirror`（`:377-388`）；kernel/local 失败均显式 `logger.warn`（`:390-405`）。
- 对抗实测 `DELETE_409_RETRY`：首次 DELETE 409 → 二次 interrupt → 二次 DELETE 200 → accepted=true、localCleanup 调用 1 次、无 warn（见 §三证据）。
- 但 `fetchWithTimeout` 超时误判影响边界：见 F1/F2。

### 2.2 真实 create+prompt 链路保留

- `eurekaEngageProbe.ts:410-526` 真实执行 `POST {base}/api/session` → 解析 `data.id` → `POST /api/session/:sid/prompt`（body `prompt.text = "eureka runtime first-prompt handshake"`）；只有 `sent.ok` 才 `accepted=true`（`:469,504`），未硬编码成功。
- 现有测试 `eurekaEngageProbe.test.ts:232-256` 断言真实 create/prompt 调用与正文；独立重跑通过。
- 接线保持返回 shape：`index.ts:696-704` 仍调用 `createGovernanceRuntimeProvider({ handshake, firstPrompt })`，accepted 时 `ensureEurekaAux('engage')`；`EurekaRuntimeManager.ts:516-578` 仍是 `{ok,detail}` / `{accepted,detail}`，`governance` 的双 flag 硬门未变。
- single-flight 正常生效：`eurekaEngageProbe.ts:529-544`；现有测试 `eurekaEngageProbe.test.ts:317-333` + 独立对抗测试 `SINGLE_FLIGHT_IGNORES_JOINER_ABORTED_SIGNAL` 中 `createCalls=1, promptCalls=1`。
- 失败时不会伪造 accepted：现有 `prompt 持续拒绝` 测试与独立 `DELETE_409_RETRY` 等均显示只有 prompt 2xx 才 accepted；清理失败仍 `accepted=true` 是刻意策略（但见 GAP-4）。
- **但超时/取消语义存在确定缺陷**：见 F1/F3/F4。

### 2.3 幽灵本地可见性

- 入口守卫：`SessionService.ts:1804-1810` 对 `isEurekaProbeSessionId(kernelSessionId)` 直接 `return null`（不查 DB，不建行）。
- insert 前二次守卫：`SessionService.ts:2003-2009` 在异步父锚/agent/workspace 准备后再次检查 marker。
- 清理方法：`SessionService.ts:2179-2207`
  - 未标记 id 直接 `{deleted:false}`（不查 DB）；
  - 选中 `agent_session_id` 行后，`isMirrorConfiguration` 仅接受 `configuration.mirror === true`（`:129-139,2193-2199`）；
  - 调 `deleteSessionWithDetails(row.agent_id, row.id)` 删本地行（不重复调核删除；`deleteSessionWithDetails` 只做本地事务 + 目录墓碑）。
- 现有 `SessionService.probeGuard.test.ts` 4 用例独立重跑通过；测试覆盖入口跳过、mirror 行清理、未标记拒绝、非 mirror 拒绝。
- **但 marker 时序与清理竞态未闭合**：`markProbeSession` 在 `eurekaEngageProbe.ts:454-455`（create 响应 JSON 解析后）才执行；`session.created` 事件可在此之前到达 `EurekaAgentService` 镜像登记路径（`EurekaAgentService.ts:11714` / 冷启动/补洞路径 `:11799`,`:12002`）。此时入口守卫未命中；若二次守卫（insert 前）也在 marker 前通过，随后 `await database.insert` 与 `cleanupProbeKernelMirrorSession` 交叠，cleanup 可能查不到行，insert 之后提交 → 本地可见行残留。对抗测试 `LATE_MIRROR_INSERT_RACE` 复现（`localCleanupSawRow=false`、settle 后 `localRowStillVisibleAfterSettle=true`、marker 最终为 true）。
- 即使登记先于 marker 且立即完成，在 prompt 完成/超时前的整个窗口内该镜像行仍可能被列表展示（随后 cleanup 删除），不是“从展示面绝对不出现”。

### 2.4 独立重跑测试

全部经唯一入口 `test_reports/_harness/test_entry_adapter.py`（Python subprocess 调 `node.exe`；为满足 1024MB RSS 门使用 `--maxWorkers=1`，typecheck 加 `GOMEMLIMIT=700MiB`）。

| 运行 | 证据目录 | 结果 |
|---|---|---|
| 新测试（2 files） | `test_reports/engage_probe_20261215/verify_run_newtests_w1/v-b-new-tests/` | PASS，16 passed；child RSS max 584.4MB；avail min 7213.2MB |
| 相邻回归（7 files） | `test_reports/engage_probe_20261215/verify_run_regression/v-b-regression/` | PASS，121 passed；child RSS max 517.0MB；avail min 7281.7MB |
| 合计 | 同上两案 | 9 files / 137 passed（与声明一致） |
| typecheck | `test_reports/engage_probe_20261215/verify_run_typecheck_2/v-b-typecheck/` | `TYPECHECK_RC=2`，`TOTAL_ERROR_LINES=18`，**`TASK_FILE_ERRORS=0`**；child RSS max 974.8MB；18 条为既有无关文件错误 |
| 真实路由集成 | `test_reports/engage_probe_20261215/verify_run_route_chain/v-b-route-chain/` | PASS（真实核 HTTP 链路，见 2.1） |
| 对抗探针 | `test_reports/engage_probe_20261215/verify_run_adversarial_3/v-b-adversarial/` | PASS（脚本执行成功；输出发现见 §三） |

重跑脚本位于 `test_reports/engage_probe_20261215/verify/`（`run_vitest_verify.py` / `run_typecheck_verify.py` / `verify_route_chain.py` / `verify_probe_adversarial.ts` + `run_adversarial.py`），非产品代码、未进入 `cherry-studio-v1.9/src`。

注：首次多 worker 运行被适配器资源门 `BLOCKED(resource_rss_high)`（child 1.2–1.37GB > 1024MB），非产品失败；已按单 worker/内存上限复跑并记录。既有测试全绿不代表覆盖了 F1–F4 的边界。

### 2.5 并发 / 保护面 / 活栈

声明文件 sha256（当前实测，全部逐字匹配声明）：

| 文件 | sha256（前 12 / 完整） | mtime |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/eurekaEngageProbe.ts` | `301E84F3AF99` / `301E84F3AF99C02B8AAEC13AB624C354F2701266038417A6C579F4306AFF7986` | 21:52:37 |
| `cherry-studio-v1.9/src/main/index.ts` | `5D0C50B53839` / `5D0C50B538395AEF3215E8ED3BC8815B7393762D00F581D229B8BE7E8CDFE037` | 21:49:54 |
| `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts` | `4DF47095AB6A` / `4DF47095AB6AC00AE6CC6151D820D71EA7D4D8D126D66A1EF952BB916393F7D5` | 21:48:13 |
| `cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts` | `F130E6815C4B` / `F130E6815C4B455DA737A3BD075C6A1C5851F0675314F8DA29A9EF2F1F2C48E2` | 21:51:41 |
| `.../__tests__/eurekaEngageProbe.test.ts` | `12A4E06A59A3` / `12A4E06A59A3ECA4FEBE1D91FBBD974F764203F13572C00EB0611D63B1E13C34` | 21:52:37 |
| `.../__tests__/SessionService.probeGuard.test.ts` | `4EAD721C49F7` / `4EAD721C49F76FBE2336389BF46D4C342F0D9EE64516CA39802D43439B8EC0F2` | 21:50:36 |

- `EurekaAgentService.ts`：`62628866DB00CD1585A3B55FBA0F4F4DCD2B1592147ED39B239720A49DB9CDFE`（mtime 21:26:56）→ 未被误改。
- `cherry-studio-v1.9/src/main` 下 21:46:00–21:53:30 仅上述 6 个文件有 mtime（另有并发窗口 21:26 的 anya 改动不在本批）。
- 保护面：`public/`、`.eureka/rules/`、`.trae/rules/`、`.eureka/.anchors/` 无 21:40 后修改（扫描输出为空）。
- 活栈：PID 36932/44772/40792/28984 仍存活（与 20:55–20:56 启动时间一致），复核未杀/未重启。
- `out/`：`out/main/index.js` mtime 20:29:00（早于修复），仍含旧 `probeFirstPrompt`（无 cleanup），无 `createEurekaEngageProbe`/`cleanupProbeKernelMirrorSession` 新符号 → 未重建，符合声明。

### 2.6 残余

见 §四。

---

## 三、FAIL / GAP 发现（falsifiable，附证据）

### F1（FAIL · 高）超时被误判为 `AbortError`，handshake / create 超时不重试

- 位置：`eurekaEngageProbe.ts:190-232`，关键 `:220-225`：

```ts
} catch (error) {
  if (outerSignal?.aborted || isAbortError(error)) throw abortError()
  if (timedOut) { ... throw timeoutError }
```

- 超时 timer 调用 `controller.abort()`（`:211-216`），真实 fetch 会以 `AbortError` 拒绝；catch 先命中 `isAbortError(error)`，于是超时被抛成 `abortError()`。
- 后果：
  - `runHandshake` catch（`:280-282`）见 `isAbortError` 立即返回 `{ok:false, detail:'madoka state probe aborted'}` → **不重试**（声明“最多 4 次 / 总预算 10s / 单次 3s”对超时不成立；只对网络错误/非 2xx 重试）。
  - `runFirstPrompt` 的 create catch（`:480-486`）见 `isAbortError` 立即返回 `accepted:false` → **不重试**，且 `createdId` 为空无法清理。声明“3 次 / 30s”对 create 超时不成立。
- 对抗证据（`verify_run_adversarial_3/v-b-adversarial/stdout.log`）：
  - `HANDSHAKE_TIMEOUT_NO_RETRY`：`ok=false, detail="madoka state probe aborted", calls=1`（预期可重试 4 次）
  - `CREATE_TIMEOUT_THEN_SUCCESS_NO_RETRY`：`accepted=false, detail="first prompt probe aborted", createCalls=1, promptCalls=0`（第二次本可成功）
  - `CREATE_TIMEOUT_RETRY_LEAK`：`createCalls=1`（未到 3 次）、`leakedServerSessions=["ses_leaked_1"]`
- 现有测试只模拟即时网络错误/503（`eurekaEngageProbe.test.ts:186-225`），未覆盖 timeout；因此 137 passed 不否定该缺陷。

### F2（FAIL / 边界泄漏）create 超时/取消且响应未返回时无法清理，且单次即可泄漏（修复 F1 后若不改泄漏策略，可能 ×3）

- `eurekaEngageProbe.ts:480-486`：create 请求超时/取消且响应未返回 → 无 `sessionId`，直接返回；桥 `POST /api/session` 不转发客户端 id（adapter `create_session` 也不在 payload 传 id），无法按 id interrupt/DELETE。
- 对抗证据：`CREATE_TIMEOUT_RETRY_LEAK` 与 `CREATE_ABORT_LEAK` 均显示服务端已创建 `ses_leaked_1` / `ses_aborted_1`，`deleteCalls=0`；且该会话未被标记（无法被 `SessionService` 入口拦截），若 `session.created` 事件到达可被冷/热镜像登记。
- 变更档 §5.3-3 已登记“create 超时窗口泄漏”为残余；但 F1 使 create 超时直接失败不重试，且该泄漏仍违反本任务验证点 1 的“失败/超时/create 成功但无响应等边界是否会有会话泄漏”——存在泄漏。

### F3（FAIL / GAP · 中）marker 设置晚于 create 响应，镜像登记存在竞态与短暂可见窗口

- `markProbeSession(sessionId)` 位于 `eurekaEngageProbe.ts:454-455`（解析 create 响应后）；`SessionService.registerKernelMirrorSession` 的入口守卫（`:1804-1810`）与 insert 前二次守卫（`:2003-2009`）在 marker 尚未设置时均可放行。
- `EurekaAgentService` 镜像登记由 `session.created` 事件驱动（`EurekaAgentService.ts:11714` 等），事件可早于 create HTTP 响应；`registerKernelMirrorSession` 在二次守卫与 `await database.insert(...)`（`:2012`）之间存在异步窗口，cleanup 若在 insert 提交前运行会查不到行并返回 `deleted:false`，之后 insert 提交留下可见行；且 cleanup 只尝试一次。
- 对抗证据：`LATE_MIRROR_INSERT_RACE`：`accepted=true, localCleanupCalls=1, localCleanupSawRow=false, localRowStillVisibleAfterSettle=true, markerPresent=true`。
- 另外，即便 insert 立即完成，prompt 完成/超时前的镜像行仍可短暂出现在列表（cleanup 在 prompt 返回后才执行），与“不会被 SessionService 注册/展示为普通用户会话”的绝对口径有差距。

### F4（FAIL / GAP · 中）single-flight 跨调用者 AbortSignal 串扰

- `eurekaEngageProbe.ts:529-544`：存在 in-flight 时直接返回同一个 promise，不检查新调用者的 `signal`，也不把多个 signal 合并。
- 对抗证据：
  - `SINGLE_FLIGHT_IGNORES_JOINER_ABORTED_SIGNAL`：B 调用前 `signal.aborted=true`，但仍返回 `bAccepted=true`（B 的取消未被尊重）。
  - `SINGLE_FLIGHT_FIRST_ABORT_INFLICTS_JOINER`：A 的 signal abort 后，B 自己 signal 未 abort 仍收到 `bAccepted=false, detail="first prompt probe aborted"`（A 的取消殃及新调用者，可能导致重启 engage 误降级）。
- 现有 single-flight 测试（`eurekaEngageProbe.test.ts:317-333`）只测同一完成路径，不覆盖跨 signal。

### GAP-4（GAP · 中）清理失败仍 accepted=true + 重启 marker 丢失可能重新登记幽灵

- `cleanupProbeSession` 失败仅 warn 并回写 detail（`:390-405`），`runFirstPrompt` 仍 `return {accepted:true}`（`:504`）；若 kernel DELETE 失败但中断成功，kernel 会话留存（terminal/idle）。
- marker 为进程内 `Set`（`:16-27`），重启丢失；`EurekaAgentService` 冷启动/差集/补洞路径会把核内缺失的会话按 kernel mirror 登记（`:11799`,`:12002` 及 reconcile 逻辑）→ 遗留探针会话可能在下一次启动重新成为可见幽灵。变更档只提“清理失败显式 warn”，未登记该重启再登记风险。

### GAP-5（RISK · 中低）激活时延 / UI 等待放大

- 默认预算：handshake 最多 4 次/总 10s/单次 3s；firstPrompt 最多 3 次/总 30s/create 8s/prompt 10s；每次清理最多约 3s（interrupt 2s + delete retry 窗口）；最坏失败路径约 32–42s（handshake 10s + firstPrompt/cleanup 30s+），健康路径额外 interrupt+DELETE 等 4 个 HTTP 请求。
- 旧实现最坏约 3s + 8s（且无 cleanup）；新实现失败时更慢；如果 UI 在 await engage readiness，可能明显拖慢/显得卡住（manager 有 warming/cancel，但单飞 signal 问题见 F4）。建议评估是否在 UI 给出阶段进度或缩短失败窗。

### 其他观察（LOW）

- `fetchWithTimeout` 的 timer 只 `controller.abort()`，不直接 reject 内部 race promise（`:201-219`）；若 fetch 实现不响应 abort，超时不会返回（真实 undici/fetch 响应 abort，暂未构成产品问题，但测试替身可能挂起）。
- `created.json()` / `res.json()` 在 headers 返回后解析 body 不受 `fetchWithTimeout` 计时器约束（`:444` / `:272`）；极端慢 body 可超出预算挂住。
- `DELETE` / `interrupt` 期间若 madoka gate 被切回 chatbox，桥 `_forward_capability`（`u0_http_bridge.py:9068`）会 503，清理失败只 warn（与 GAP-4 同源）。
- 旧幽灵 `ses_tjkpbfexdxif6l7fqmqvkkez` / `session_1797339389167_cx6gl45wc`：新逻辑因无 marker 不会自动误删（`cleanupProbeKernelMirrorSession` 对未标记 id 直接返回 false）；变更档已登记为“需主线程重启后按 id/证据单独清理”。主线程清理时必须注意：先确认 `configuration.mirror===true` 再删本地行，并先 interrupt 再 DELETE；不能复用 `cleanupProbeKernelMirrorSession`（未标记 id 会被拒绝）。

---

## 四、残余 / 交接建议

1. **必须先修（阻断重建/活测）**：
   - 修 `fetchWithTimeout` 分类顺序：先判 `outerSignal?.aborted`，再判 `timedOut` 抛 `TimeoutError`，最后才是 `isAbortError`；补 handshake/create 超时重试测试（红先证）。
   - 解决 create 超时/取消无 id 的会话泄漏：给探针会话加**核侧可持久识别的标记**（如创建时 title/metadata/扩展 create 入参，并由 SessionService 入口守卫跳过）或让桥/适配器支持客户端携带 `session_id` 并把 id 回传，保证 create 超时/取消也能清理；若短期无法闭环，至少在文档/UI 显式登记为已知泄漏并避免 create 超时自动重试放大泄漏（两者取其一）。
   - 修 marker 竞态：确保 `session.created` 到达前即可识别探针会话（建议与上条同一持久标记）；若坚持内存 marker，至少在 register 插入后再次检查 marker 并回删，cleanupLocalMirror 做有界二次确认/重试，并补“事件先到 + insert 与 cleanup 交叠”测试。
   - 修 single-flight 取消语义：新调用者 signal 已 abort 时立即返回 false；共享 in-flight 时处理新 signal 的独立取消（至少不能把首调用者的 abort 无差别传染给新调用者；可按 per-caller race 实现）。
2. **建议修/登记**：
   - GAP-4：清理失败 accepted=true 是否可接受（建议保留 ready 但增加有界后台清理/重启识别标记，避免重启后冷启动 diff 再登记），并补清理失败/重启再登记测试。
   - GAP-5：评估失败预算与 UX（建议 UI 显示阶段进度；或将首次 handshake 失败总预算压低；明确 firstPrompt 最坏等待）。
   - 旧幽灵清理：主线程按 id 单独清理（先备份 agents.db；确认 mirror 行；kernel interrupt → DELETE；本地仅删 mirror 行），清理后验证 kernel `GET /session/:id` 404 + 本地行不存在。
3. **可以保留的正常结论**：
   - `interrupt → DELETE /api/session/:id` 真实路由存在且实际可用（非 mock）；
   - 正常成功路径不残留 busy/幽灵，409 重试与本地 mirror 过滤正确；
   - 现有测试 + 回归 + 相关 typecheck 独立重跑通过；未越界改保护面/未重启活栈/未重建 out。

## 五、是否可进入主线程重建 out / 活测

**否（先返修）**：当前不建议直接重建 `cherry-studio-v1.9/out/` 并进活测。至少修复 **F1（超时误判）**、**F2（create 超时泄漏/重试放大）** 与 **F3（marker 竞态）**，并补对应红先证测试后，再进入主线程统一重建 out/冷启动活测；F4/清理失败重启风险建议同批修或由人类明确接受为残余。若主线程仅想验证“正常路径不再产生幽灵”，可在接受上述 FAIL 风险的前提下做受控活测，但不能宣称本修复已闭合。

---

# 第二轮复核（返修轮 · 2026-12-15 23:xx）

- 复核对象：`.trae/documents/20261215_模块0_engage探针幽灵会话修复.md` 第六章 + `test_reports/engage_probe_20261215/rework_*` + 当前源码（实读确认，不采信自述）
- 当前文件 sha256（实读，均与第六章声明一致）：
  - `eurekaEngageProbe.ts` = `C80A74BD86F6B5C62AFF18764561B451C977FB12AA7ABBD4C668DA15DA847AF1`（23:15:49）
  - `index.ts` = `844017155452B6CEA6BCF65F7B92297A9630A951ACD23F57837182ACF159BC3C`（23:01:28）
  - `EurekaRuntimeManager.ts` = `4DF47095AB6AC00AE6CC6151D820D71EA7D4D8D126D66A1EF952BB916393F7D5`（本轮未改，21:48:13）
  - `SessionService.ts` = `05E2FDC6E56666662B1F0904A54E5488EAE149A1BB61650881B4812CB2B1E339`（23:01:07）
  - `EurekaAgentService.ts` = `62628866DB00CD1585A3B55FBA0F4F4DCD2B1592147ED39B239720A49DB9CDFE`（仍为 21:26:56，未触碰）
  - `eurekaEngageProbe.test.ts` = `7F4D36E867B6556A014B9778B01F0C1BE06216FF268A37A23F221D19FF79DAFA`
  - `SessionService.probeGuard.test.ts` = `05C86E4E1B9560EFA94576ABE99A7A3A26CD97A160B30896160E4A98DB4D9894`
- **第二轮结论：FAIL（不通过，需再返修；不建议现在进入主线程重建 out/冷启动活测）**
  - F1（超时误判）、F3（prefix/Set 守卫）、F4（single-flight 逐调用者取消）、GAP-4/5 大部分已修复，且独立验证成立；
  - **F2 新方案的核心边界仍 FAIL**：确定性 `session_id` 只在 create 成功且会话被 prompt 后才可正常 interrupt→DELETE；**create 成功但响应超时/取消、尚未发 prompt 时，内核会话为 idle + active lease，`interrupt` 为 noop、`DELETE` 永久 409 `EUREKA_PURGE_BUSY`，等待 lease TTL（默认 30s）后仍 409，不会自愈**。prefix 只隐藏本地 mirror，kernel 会话/lease 永久残留，重试还会留下多个；且现有测试的 fake 把 idle interrupt 伪造成 terminal，掩盖了该缺陷。

## 六、第二轮逐项复核

### 6.1 F1（超时 vs 外部 abort）— **PASS**

- 代码实读：`eurekaEngageProbe.ts:211-247` `fetchWithTimeout` 以 `raceGuard` 在 timer 到期直接 reject `timeoutError`；catch 先判 `outerSignal?.aborted` 再判 `timedOut` 再透传其他错误，不再把自身超时误判为 `AbortError`（即使 fetch 替身不响应 abort 也会按时返回，timer 在 finally 清理）。
- 独立重跑（`verify_run_r2_adversarial_3/v-b-r2-adversarial/stdout.log`）：
  - `F1_HANDSHAKE_TIMEOUT_RETRY_IGNORING_ABORT_STUB`：`ok=true, calls=2, elapsedMs=49, bounded=true`（替身永不 settle 且不响应 abort，仍按 25ms 超时并重试成功，不挂）。
  - `F1_EXTERNAL_ABORT_NO_RETRY`：`ok=false, detail=madoka state probe aborted, calls=1`（外部 abort 立即返回、不重试）。
- 本轮测试 24 passed；旧的 `HANDSHAKE_TIMEOUT_NO_RETRY` 在重跑旧脚本中已转为 `ok=true calls=2`（`verify_run_r2_old_adversarial`）。F1 关闭。

### 6.2 F2（确定性 id + 内核直连 create）— **FAIL（路由/并发正确，但 idle 清理边界不可解）**

#### 路由/签名/并发（独立真实临时核验证 PASS）

证据：`verify_run_r2_route_2/v-b-r2-route/stdout.log`（脚本 `verify/verify_route_chain_r2.py`，真实临时 Prokaryon HTTP，非 mock）：

- `PROBE_REGEX_MATCHES_SAMPLE=True`（`^ses_probe[a-z0-9]{15,27}$` 匹配 `ses_probe` + 18hex）且 `KERNEL_REGEX_MATCHES_SAMPLE=True`（内核 `SESSION_RE = ^ses_[a-z0-9]{20,32}$` 匹配）。
- `CREATE_WITH_CLIENT_ID 201 session_id ses_probe0123456789abcdef id ses_probe0123456789abcdef state idle`；`GET_CREATED 200`。
- `BRIDGE_SHAPE_PROMPT 204`（`POST /session/:sid/prompt_async`，桥无 model/variant 时的真实 send_prompt 形状）；`ABORT_AFTER_PROMPT 200 state_at_accept busy`；`DELETE_AFTER_PROMPT_ABORT 200 purged_contains=True`。
- `CONCURRENT_SAME_ID [(200, ...), (201, ...)]`（同 id 同 agent/model 幂等复用，无重复行）；`SAME_ID_DIFFERENT_MODEL 409 code=EUREKA_SESSION_CONFLICT`；`CONCURRENT_ID_SESSION_ROWS 1 state idle`。
- 静态确认：桥 `POST /api/session` 只读 `id` 且 `u0_kernel_adapter.create_session` 不把 `session_id` 放进新建 payload（`ADAPTER_CREATE_FORWARDS_ID_IN_PAYLOAD=False`）→ 直连内核是当前携带客户端 id 的唯一现成路径（但这是并行于 U0/桥 create 的路径，见备注）。

#### 真实内核 idle lease 行为（独立复现 FAIL）

证据：`verify_run_idle_lease/v-b-idle-lease/stdout.log`（脚本 `verify/verify_idle_lease_purge.py`；临时真实 ExecutionApp，lease_ttl_ms=150ms 以加速验证，未触碰活库）：

```text
CREATE 201 id_match True state idle
LEASE_INITIAL active expires_at_ms 1797349191804
ABORT_IDLE 200 noop None state_at_accept idle
DELETE_IMMEDIATE 409 code EUREKA_PURGE_BUSY
LEASE_AFTER_TTL active expires_at_ms 1797349191804 now_ms 1797349192160 expired True
STATE_AFTER_TTL 200 idle None
DELETE_AFTER_TTL 409 code EUREKA_PURGE_BUSY
DELETE_AFTER_EXTRA_WAIT 409 code EUREKA_PURGE_BUSY
PROMPT 202
ABORT_BUSY 200 state_at_accept busy
DELETE_BUSY_AFTER_ABORT 200 purged True
```

结论与代码根因：

- `execution.py:6709-6739` `_rewind_busy_locked` 对非 terminal 会话检查 `controller.lease()`，**只要 lease 对象 `state in ("active","draining")` 就判 busy**，不比较 `expires_at_ms`；`event/lease.py:221-226,356-366` `get_lease` 原样返回行状态，过期后仍是 `active`；`execution.py:6916-7010` 的 `reclaim_expired_leases` 只扫描 `state == busy`（`_reclaim_eligible:6983-6984`），不会回收 idle 会话。`execution.py:6822-6835` 对 idle 的 interrupt 返回 `noop`，不释放 lease。
- 因此 **create 成功但 prompt 未发出就超时/取消** 的确定性 id 无法通过现有 `interrupt → DELETE` 清理：DELETE 永久 409（**不是“等 30s lease TTL 可 purge”**；实测 TTL 过期后仍 409，额外等待仍 409）。会话为 idle、不进入 `busy` 列表可算“非 question/busy”，但 kernel row/lease 永久存在；`_session_is_active_locked:2190-2201` 同样把 active lease 视为活跃，LRU 也难淘汰，多次超时会累积。prefix 守卫只是让本地列表隐藏，不解决 kernel 残留。
- 对抗真实语义 fake（`verify_run_r2_adversarial_3`）：
  - `F2_CREATE_TIMEOUT_IDLE_LEASE_LEAK`：`accepted=true`，`createdIds` 两个（第 1 次超时 id + 第 2 次成功 id），`remainingSessions=[["ses_probe...", {"state":"idle","leaseActive":true}]]`；第 1 次 cleanup 的若干 interrupt/DELETE 均未删掉；最终 detail 只显示第 2 次 `prompt HTTP 200`，未在 detail 体现第 1 次 cleanup 失败（仅日志 warn）。
  - `F2_CREATE_ABORT_IDLE_LEASE_LEAK`：`accepted=false`，`remainingSessions` 留 1 个 idle active-lease 会话。
  - `F2_NORMAL_DETERMINISTIC_PATH`：正常 create→bridge prompt→interrupt→DELETE 无残留（此路径 OK）。
- **测试 fake 掩盖**：`eurekaEngageProbe.test.ts:93-99` 的 fake `interrupt` 对任何存在会话都 `sess.state='terminal'`，包括 idle；真实内核 idle interrupt 是 noop（见上）。因此 24 个用例全绿不能证明 create 超时/idle 清理成立。
- 旧桥回退残余：`resolveKernelBaseUrl` 为空时走旧桥 create（无客户端 id），create 超时/取消不重试并登记 `unreclaimable probe create`（`verify_run_r2_old_adversarial`：`CREATE_TIMEOUT_RETRY_LEAK accepted=false detail="first prompt error: timeout after 30ms (unreclaimable probe create)" createCalls=1, deleteCalls=0, leakedServerSessions=["ses_leaked_1"]`）；该项已显式登记，但仍属泄漏残余。
- 备注（治理/契约）：`index.tsresolveEngageKernelBase` 直连核 `POST /session`（probe `:599-607`）绕过 U0 适配器和桥 `_handle_create_session`（包括 `_hsg_signal.note_session_created`）；核本地回环无额外鉴权，且在 madoka handshake 后才执行，但这是第二条 create 契约路径，建议登记/守卫。其并发同 id 行为已实测幂等 200/冲突 409、SESSion_RE 兼容，无鉴权绕过阻断。

### 6.3 F3（prefix/Set 守卫与镜像清理）— **PASS（附低风险备注）**

- 代码实读：`createEurekaProbeSessionId` 生成 `ses_probe` + 18 位 hex（`eurekaEngageProbe.ts:26-29`），`PROBE_SESSION_RE=/^ses_probe[a-z0-9]{15,27}$/` 匹配且内核 `SESSION_RE` 兼容（两侧独立 regex 校验 True）；`isEurekaProbeSessionId` 返回 Set ∪ 前缀（`:45-47`），reset 后仍识别（持久重启守卫）；`runFirstPrompt` 在 create 请求前 `markProbeSession(plannedProbeId)`（`:591-595`），事件早到也守卫；`SessionService` 入口（`:1805`）、insert 前（`:2004`）、insert 提交后回删返回 null（`:2032-2047`）三层；`cleanupProbeKernelMirrorSession`（`:2197-2224`）只接受 `isEurekaProbeSessionId` 且 `isMirrorConfiguration`（`mirror===true`），拒绝非 mirror；本地清理双调用 + 60ms 二次确认（`eurekaEngageProbe.ts:530-538`）。
- 独立验证：`F3_PREFIX_AND_FALLBACK_LATE_MIRROR`：`prefixOk=true, persistentOk=true`；fallback 迟到插入 `cleanupCalls=2, cleanupSawLate=true, localStillVisible=false`；现有 `SessionService.probeGuard.test.ts` 7 passed。
- 备注（不阻断）：① 内核 `new_session_id()` 用 32 字符字母表随机 24 位，普通自动 id 前 5 位撞 `probe` 概率约 32^-5≈3e-8/会话（百万级约 3%，理论非零），且/user/其他 agent 显式使用前缀 id 会被持久守卫隐藏；如需零误伤建议用核侧 metadata/title 标记替代纯前缀或额外登记白名单。② post-insert 回删失败只 warn 且仍 return null（`SessionService.ts:2035-2046`），极端写失败可留行，属既有残余。③ 旧幽灵 `ses_tjk...` 不匹配前缀，不会被误删，仍按第六章登记单独清理。

### 6.4 F4（single-flight 逐调用者取消）— **PASS**

- 代码实读：`createSharedRunner`（`eurekaEngageProbe.ts:267-368`）按调用者 waiter/AbortSignal 独立；已 abort 调用立即 `abortedResult` 不启动；有活跃 joiner 时首调用 abort 只摘除自己；最后 waiter abort 时 abort 内部 controller 并等 `execute` 收束；旧探测取消收束前新调用等待再开新探测。
- 独立验证（`verify_run_r2_adversarial_3/v-b-r2-adversarial/stdout.log`）：
  - `F4_JOINER_ABORTED_BEFORE_CALL`：`aAccepted=true, bAccepted=false`。
  - `F4_FIRST_ABORT_NOT_INFECT_JOINER`：`aAccepted=false, bAccepted=true, sessions=[]`（prompt 延迟 30ms，abort 发生在共享 in-flight 期间）。
  - `F4_MULTI_JOINER_ONE_ABORT`：`r1=true, r2=false, r3=true, sessions=[]`。
  - `F4_LAST_WAITER_ABORT_WAITS_CLEANUP`：`accepted=false, cleanupCalled=true, cleanedBeforeResolve=true, sessions=[], deletes=1`（等清理收束后才返回）。
  - `F4_NEW_CALL_WHILE_OLD_CANCELLED_CLEANING`：`aAccepted=false, bAccepted=true, createCount=2, sessions=[]`，调用序列为旧 probe 清理完后才发第二次 `POST /session`。
- 注：旧脚本 `verify_run_r2_old_adversarial` 的 `SINGLE_FLIGHT_FIRST_ABORT_INFLICTS_JOINER` 因旧 fake 直接把 `acA.signal` 挂进 fetch promise（假设 caller signal 穿透）仍显示 b=false，这是旧 fake 的语义错误（新代码不把 caller signal 传给共享底层 fetch）；r2 修正后的 fake 结果如上 b=true。F4 关闭。

### 6.5 GAP-4/5（清理失败语义 + 预算）— **PASS（附预算口径备注）**

- 清理失败仍 `accepted=true`（`runFirstPrompt:731`），`detail` 追加 `(cleanup failed: ...)`，`cleanup_failed:true` 出现在 kernel/local/cleanup 异常日志（`eurekaEngageProbe.ts:454-456,541-556`），caller shape 未变；prefix 持久守卫使已登记探针即使清理失败也不被冷启动/差集重新登记（但 kernel 残留问题见 F2 FAIL）。旧幽灵未自动清理已在第六章 6.4-3 登记。
- 预算：默认改为 handshake 4 次/6s/2s；firstPrompt 3 次/10s/create3.5s/prompt5s；共约 16s+（测试 24 用例中 GAP-5 仿真通过）。**备注**：`GAP-5` 仿真时钟只累加 `sleep`，未计入 `cleanupProbeSession` 内 interrupt/DELETE 耗时及 60ms 二次确认延迟（loop 剩余预算不扣除 cleanup 时间）；实际最坏 firstPrompt 约 11–13s（含 cleanup）+ handshake 6s ≈17–19s，并非严格 ≤16s，UI 体感仍可能偏长，建议登记并评估。

### 6.6 测试 / 回归 / 边界 / 保护面 — **PASS（附 fake 保真度 GAP）**

独立经 `test_entry_adapter.py`（`--maxWorkers=1`；typecheck 加 `GOMEMLIMIT=700MiB`）：

- `verify_run_r2_tests/v-b-r2-tests/`：9 files / **152 passed**（eurekaEngageProbe 24、SessionService.probeGuard 7、RuntimeEngageProviders 8、EurekaRuntimeManager 25、SessionService.e19 5、SessionService 51、kernelMirror 12/16/4）；child RSS max 531.6MB，avail min 8685.3MB。
- `verify_run_r2_typecheck_2/v-b-r2-typecheck/`：`TYPECHECK_RC=2`，`TOTAL_ERROR_LINES=18`（均为既有无关文件），**`TASK_FILE_ERRORS=0`**；child RSS max 977.1MB。
- `verify_run_r2_route_2/v-b-r2-route/`：真实临时核路由/并发/格式 PASS（见 6.2）。
- `verify_run_r2_adversarial_3/v-b-r2-adversarial/`：F1/F2/F3/F4 对抗输出 PASS（脚本执行通过；F2 泄漏观察为当前行为证据）；`verify_run_r2_old_adversarial/v-b-r2-old-adversarial/`：旧脚本 fallback 路径/旧假语义留证。
- 未弱化原 F1–F4 反例（原脚本保留且重跑；r2 新增真实内核语义 fake 暴露 F2 新方案漏洞）；但现有 `eurekaEngageProbe.test.ts` fake 的 idle interrupt 语义偏离真实内核，导致其 24 用例无法捕获 F2 PASS 假象（见 6.2/GAP）。
- 保护面/活栈：当前 sha 见开头均与第六章一致，`EurekaAgentService.ts` 未被触碰；`public/`、`.eureka/rules/`、`.trae/rules/`、`.eureka/.anchors/` 23:20 后扫描 0 修改；活栈 PID 36932/44772/40792/28984 仍存活；`out/` 仍 20:29:00、无 `createEurekaEngageProbe`/`PROBE_SESSION_PREFIX` 新符号（未重建）；未改 bridge/kernel。

## 七、第二轮残余 / 返修建议

1. **阻断项（必须先修）：F2 idle 会话永久 409 / 残留**
   - 复现证据：`verify_run_idle_lease/v-b-idle-lease/stdout.log`；真实内核 create→idle→interrupt(noop)→DELETE 409，TTL 过期后仍 409。根因在 `execution._rewind_busy_locked` 将 active lease 一律视为 busy、`get_lease` 不标过期、`reclaim_expired_leases` 不处理 idle；C herry 侧 2s cleanup 循环必然失败。
   - 可行修复方向（需人类/架构裁决，非本复核实施）：① create 超时/取消后若存在 deterministic id，先补发一次合法 prompt 使其进入 busy，再 interrupt→DELETE（把 idle 转为 terminal 释放 lease）；或 ② 修内核 `purge` 对“idle 且 lease 已过期/无 worker”放行（需改 kernel，本任务禁止）；或 ③ 改用带持久 metadata/title 的 create，在了解 kernel 行为前避免在无 prompt 时遗留。仅靠 prefix 隐藏不是闭合。
   - 另：超时重试成功后最终 `detail` 丢掉前次 cleanup failure（仅 logger warn），建议把累计 cleanup_failed 合入最终 detail 或不让 accepted 掩盖残留。
2. **残余（需登记/后续）**：
   - 旧桥回退 create 无 id 仍 `unreclaimable`（若 kernel base 暂不可用会发生）。
   - 内核直连 create 绕过 U0/桥 create/HSG `note_session_created`，属并行契约路径；建议登记并评估是否复用 U0 封装。
   - 纯前缀守卫的理论误伤概率（32^-5）与显式 `ses_probe...` 用户/他 agent id 被隐藏；post-insert 回删失败仅 warn；旧幽灵 `ses_tjk...`/本地行仍需主线程按 id 单独清理。
   - budget 实际最坏含 cleanup 约 17–19s，GAP-5 仿真未计 cleanup 时间。
3. **已可确认关闭**：F1、F3（含持久 prefix/三层守卫/严格 mirror 清理）、F4（全部 joiner/最后取消/新调用等待）、GAP-4/5 主体、路由与并发同 id 幂等/409、测试 152 + typecheck 任务文件 0 error、保护面/活栈/未重建 out。

## 八、第二轮是否可进入主线程重建 out / 活测

**否（仍先返修 F2）**：当前不建议重建 `cherry-studio-v1.9/out/` 并做冷启动活测。只有在修掉 **create 成功但未 prompt 就超时/取消的 idle 会话永久 409/残留**（并补真实语义 fake/真实临时核回归用例）后才具备进入主线程重建与活测的条件；F2 修复前仅能确认“正常 prompt 成功路径无幽灵”，不能确认“超时/取消边界无 kernel 残留”。

---

# 第三轮复核（最终复核 · 2026-12-16 00:xx）

- 复核对象：D 内核修复 `modules/模块i_EurekaProkaryon/session/execution.py` + `test_purge.py`；engage 叶当前文件（按上轮 sha 核对）。
- 当前 sha 实读（均与回报/变更档一致）：
  - `execution.py` `D7878EBE6DCE81EE68B6EC03E78E94A192189DDF164CB05618DB9D29665A3CCE`（00:20:02，D 后值）
  - `test_purge.py` `7A3AE403D9D5A3226870D275986186958EC5E6A223D7C899F6C0B748E76DCF65`（00:20:20，D 后值）
  - `http_api.py` `D60F5AB76DD3BC84B848D3A4C98CBFDC80C23D2D9156DF58D0DE0F335E5B6E26`（23:01:19，未改）
  - `router.py` `3B692382091C735CF9BB3933D852FC20B8C10EE496F8C9077776A8F0C5F684B0`（23:04:49，未改）
  - engage 五文件仍与上轮一致：`eurekaEngageProbe.ts C80A74BD86F6`、`index.ts 844017155452`、`SessionService.ts 05E2FDC6E566`、`EurekaRuntimeManager.ts 4DF47095AB6A`、`EurekaAgentService.ts 62628866DB00`（mtime 21:26:56，未被 anya 覆盖）。
- **第三轮结论：FAIL（条件不通过；阻断项仅 1 个）**
  - **F2 idle DELETE 409 修复本身 PASS**：真实临时核验证 custom/auto id idle 立即删、TTL 过期后删、interrupt(noop) 后删均 200 → GET 404 → events 空 → lease 无 → 列表无；busy/pending question 仍 409；`test_purge.py` 10 passed，既有断言未削弱。
  - **engage 当前状态**：结合 D 修复，create 成功但未 prompt 即取消/超时的清理链在真实临时核上已闭合（`interrupt/abort` noop 后 DELETE 200，无事件/lease/列表残留，可重建同 id）；engage 9 files 152 passed / typecheck task 0 error；旧桥 fallback/前缀理论风险/旧幽灵仍为登记残余；预算 ~17–19s 仍宜由主线程/人类确认可接受。
  - **阻断项（D 新增 purging 并发闭合不完整）**：`resume_interrupted_session` 缺少 `purging` 守卫。独立实测在 purge 临界区内（`purging=True`）可成功续跑可续中断会话，重新写入 `message.user/session.status`、重新取得 active lease 并启动 worker；DELETE 完成后 `_sessions` 已移除但 **事件/lease/worker 残留**（具体输出见 §6.2b）。因此不能在“无删除逃逸窗口”未闭合时判定整体 PASS / 进入统一重建活测。

## 9.1 F2 真实 idle 删除（D 修复）— **PASS**

独立真实临时内核（脚本 `verify/verify_engage_create_cancel_r3.py`，`verify_run_r3_create_cancel_2/v-b-r3-create-cancel/stdout.log`；以及 `verify_run_r3_idle_lease/v-b-r3-idle-lease/stdout.log`）：

```text
client_id_create_cancel_cleanup CREATE 201 sid ses_probe0123456789abcdef
client_id_create_cancel_cleanup ABORT_IDLE 200 noop None
client_id_create_cancel_cleanup DELETE 200 purged True
client_id_create_cancel_cleanup FINAL get 404 events 0 lease None in_list False
client_id_create_cancel_cleanup RECREATE_SAME_ID 201
auto_id_create_cancel_cleanup CREATE 201 sid ses_yaseeqkck3xcdvliatu6sgcv
auto_id_create_cancel_cleanup ABORT_IDLE 200 noop None
auto_id_create_cancel_cleanup DELETE 200 purged True
auto_id_create_cancel_cleanup FINAL get 404 events 0 lease None in_list False
auto_id_create_cancel_cleanup RECREATE_SAME_ID 201
busy_guard PROMPT 202
busy_guard DELETE_WHILE_BUSY 409 code EUREKA_PURGE_BUSY
busy_guard DELETE_AFTER_ABORT 200 purged True
```

- 修复前独立复现 `DELETE_IMMEDIATE 409`（`verify_run_idle_lease`，第二轮）已转绿：`verify_run_r3_idle_lease` 输出 `DELETE_IMMEDIATE 200`、`STATE_AFTER_TTL 404`、`DELETE_AFTER_TTL 200`、`LEASE_AFTER_TTL None`、`DELETE_BUSY_AFTER_ABORT 200 purged True`。
- 代码实读：`execution.py:6124-6218` `purge_session` 预检在 `sess.lock` 内置 `purging=True`、任一 busy 全量回滚；`execution.py:6747-6783` `_purge_busy_locked` 仅认 busy/purging/compaction/worker/pending/expected_next_seq/active_message_id/question_waiting_depth/terminal_pending，不再认 controller active/draining lease；成功路径 `port.purge_session` 删除事件+`aep_lease`（`event/purge.py:60-84` 证实 PRAGMA 对应表）并 pop `_sessions`。
- 原有 `test_purge.py` 的 3 个既有用例（cascade/幂等/busy 409/partial retry）保留未改；新增 7 个用例（custom/auto id idle、TTL 过期、interrupt noop、pending question 409、busy 保护、并发 delete+prompt 安全）；独立复跑 `verify_run_r3_test_purge/v-b-r3-test-purge`：**10 passed in 1.35s**。
- 残余注意：`purging` 只加在 prompt/rewind/bind/start_compaction/cancel_compaction/interrupt（`execution.py:3366,3463,6066,6353,6690,6898`）；`resume_interrupted_session` 未加（见 9.2b），且 `fork_session` 等其余写路径未逐一验收；`_session_is_active_locked`（LRU 淘汰）尚未把 purging 视为活跃（未改，低风险）。

## 9.2b 阻断发现：purge 与 `resume_interrupted_session` 竞态（FAIL）

证据：`verify_run_purge_resume/v-b-purge-resume/stdout.log`（脚本 `verify/verify_purge_resume_race.py`，真实临时 `ExecutionService` + FakeEventPort；用 `_terminate_locked(..., resumable=True)` 种子出产品可产生的「interrupted 可续」terminal 会话，然后在 `port.purge_session` 已删除旧事件/lease 但尚未返回 `_sessions.pop` 的窗口内调用 `resume_interrupted_session`（即 `drain_resume_queue` 的同一入口））：

```text
SEED_STATE terminal resumable True events ['session.created', 'session.terminal']
RESUME_DURING_PURGE {"session_id":"ses_probe0123456789abcdef","resumed":true,...}
SESS_PURGING_DURING_CALL True state busy events ['message.user', 'session.status']
DELETE_RESULT (200, {'ok': True, ..., 'purged': ['ses_probe0123456789abcdef'], 'removed_events': 2})
MEM_SESSION_EXISTS False
EVENTS_FINAL ['message.user', 'session.status']
LEASE_FINAL LeaseView(... state='active' ...)
SESSION_STATE_FINAL busy worker_alive True
```

- 根因：`execution.py:7633-7638` `resume_interrupted_session` 在 `with sess.lock` 内仅调 `_resumable_state_locked(sess)`（`:7570-7581` 不检查 `purging`），无 `purging` 守卫；它随后 `_reopen_run_locked` / `_ensure_lease_locked` / `_admit_locked` 会重新创建 lease、追加 `message.user/session.status` 并启动 worker。此时 purge 线程已删除旧事件/lease，随后 pop `_sessions`，留下孤儿事件 + active lease + 仍运行 worker（且 `purging` 被最终清除）。
- 影响：用户/自动续跑队列删除「中断可续」会话的窗口内可发生复活/孤儿泄漏；这正是 D 申报“无删除逃逸窗口”的反例。建议修复：在 `resume_interrupted_session` 的 `sess.lock` 内（`_resumable_state_locked` 之前）检查 `purging` 并返回 skipped/409；`enqueue_resume`/`drain_resume_queue` 对 purging 会话避免入队或清队列；补红先证用例（慢 purge 删除后但未 pop 时并发 resume → 不得产生新事件/lease/worker）；同时评审 `fork_session` 等其余写入口是否需要 `purging` 守卫。修复后本项可快速复核转 PASS。

## 9.3 回归 / 测试完整性 / 保护面 — **PASS**

独立经 `test_entry_adapter.py` 重跑：

- D 批次 1：`verify_run_r3_kernel_batch1` — 6 files（test_purge / router_purge / rewind / router_rewind / tx5_replay / tx6_fencing）**30 passed**（12.64s）。
- D 批次 2（独立拆分等价）：`verify_run_r3_kernel_batch2a` — test_execution + phase0_reclaim_lock_decoupling **27 passed**（4.97s）；`verify_run_r3_kernel_batch2b` — r15_e12_lease_reclaim + f701a_lease_hardening **14 passed**（56.32s）；`verify_run_r3_kernel_batch2c` — f701a_lease_heartbeat + renew_retry **12 passed, 1 skipped**（39.21s）；合计与 D 的 53 passed/1 skipped 一致。
- D 批次 3：`verify_run_r3_kernel_batch3_2` — compat_opencode / compat/test_compat / router_lease_healthz / execution_agent_bind / question_runtime / r15_run_contract **85 passed**（9.43s）。
- engage 9 files：`verify_run_r3_engage_tests/v-b-r3-engage-tests` — **9 files / 152 passed**（RSS 未告警）。
- typecheck：`verify_run_r3_typecheck_2/v-b-r3-typecheck` — `TYPECHECK_RC=2`，`TOTAL_ERROR_LINES=18`（既有无关文件），**`TASK_FILE_ERRORS=0`**；RSS 954.2MB。
- A 叶 SSE tail 回归：`verify_run_r3_sse_tail/v-b-r3-sse-tail` — test_f702_kernel_f2_sse_entry / test_sse_error_frame_contract / test_r15_e9_sse_longconn **全部 PASS**；`http_api.py`/`router.py` sha 与开工一致未改。
- 既有测试弱化审查：`test_purge.py` 原 3 用例原断言未改；新 7 用例覆盖更严；未见弱化。
- 保护面/活栈/out：`public/`、`.eureka/rules/`、`.trae/rules/`、`.eureka/.anchors/` 23:20 后扫描 0 修改；活栈 PID 36932/44772/40792/28984 仍存活；`out/` 仍 20:29:00、无新 engage 符号（未重建）；未改 bridge/内核契约面。

## 9.4 残余登记与第三轮是否可进入构建/活测

残余：
1. **阻断**：`resume_interrupted_session` 缺 `purging` 守卫（9.2b 可复现复活/事件/lease/worker 残留）；建议同批检查 `fork_session`、LRU 对 purging 的视活跃性等剩余写入口。
2. 旧幽灵 `ses_tjkpbfexdxif6l7fqmqvkkez` / `session_1797339389167_cx6gl45wc` 仍未清：主线程重启/部署后按第六章 6.4-3 单独清理（kernel `POST /api/session/<id>/interrupt` → `DELETE /api/session/<id>`，核 `GET` 应 404；本地先备份 `agents.db`，仅删 `id` + `agent_session_id` + `json_extract(configuration,'$.mirror')=1` 行；严禁无条件删 mirror 行）。清理前先用只读查询确认行存在。
3. engage 残余仍成立：kernel base 不可用时旧桥 fallback create `unreclaimable`（已登记）；内核直连 create 绕过 U0/桥 create 与 HSG `note_session_created`（并行契约路径）；纯前缀守卫理论误伤概率（32^-5）与显式 `ses_probe...` 用户/他 agent id 被隐藏；清理失败 accepted=true 会掩盖前次 retry cleanup failure detail（仅日志 warn）；预算实际最坏约 17–19s（含 cleanup，需主线程/人类确认可接受）。
4. 旧进程活栈仍是旧内核代码：需要主线程按既定流程重启/部署后 D 新语义才在活栈生效；本复核未重启/未重建 out/未动任何产品代码。

**是否可进入主线程统一重建 out + 活栈重启 + 冷启动活测：否（待 9.2b 阻断项修复）**。F2 idle 删除与 engage 侧链路本身的验证已 PASS；唯一阻断是 D 的 `purging` 并发闭合在 `resume_interrupted_session` 存在可复现逃逸。补上 purging 守卫（建议同时覆盖 `resume_interrupted_session` + 回归用例）后，独立复跑本报告第三轮脚本与 9 files/152 tests 即可转 PASS，再进入主线程统一重建 out、活栈重启与冷启动活测。

---

# 第四轮复核（有限复核 · 2026-12-16 00:xx）

- 复核对象：D `purging` 返修（`execution.py` + `test_purge.py` 最新值）。
- 实读 sha256：
  - `execution.py` `BB5ACF2959EEFA6794B901E42F8E1F42F16EED87CAE0718524B88D271FF03791`（mtime 00:41:03）
  - `test_purge.py` `B4CDFF5984881C4CC338F712DC56689788C0DE59B15BA29295A80084975A8EFC`（mtime 00:41:22；与 D 自报 `b4cdff598488...` 一致；任务提示里的 `B4CD523D8A22` 与实读不符，应以本实读为准）
  - `http_api.py` `D60F5AB76DD3...`、`router.py` `3B692382091C...` 未改（mtime 23:01:19 / 23:04:49）
  - engage 五文件未变：`eurekaEngageProbe.ts C80A74BD86F6`、`index.ts 844017155452`、`SessionService.ts 05E2FDC6E566`、`EurekaRuntimeManager.ts 4DF47095AB6A`、`EurekaAgentService.ts 62628866DB00`。
- **第四轮结论：PASS（有限复核通过；第三轮唯一阻断项已闭合；可进入主线程统一重建 out / 活栈重启 / 冷启动活测，附残余注意事项）**

## 10.1 阻断项复核：purge × resume / fork / enqueue / reconcile — **PASS**

独立重跑 `verify/verify_purge_resume_race.py`（`verify_run_r4_purge_resume/v-b-r4-purge-resume/stdout.log`；真实临时 `ExecutionService` + FakeEventPort，`slow_purge` 在原始 purge 删除事件/lease 之后、`_sessions.pop` 之前暂停，并调用 `resume_interrupted_session` / `enqueue_resume`）：

```text
SEED_STATE terminal resumable True events ['session.created', 'session.terminal']
RESUME_DURING_PURGE {"session_id": "ses_probe0123456789abcdef", "resumed": false, "skipped": "purging"}
SESS_PURGING_DURING_CALL True state terminal events []
DELETE_RESULT (200, {'ok': True, ... 'purged': ['ses_probe0123456789abcdef'], 'removed_events': 2, ...})
MEM_SESSION_EXISTS False
EVENTS_FINAL []
LEASE_FINAL None
SESSION_STATE_FINAL terminal worker_alive False
```

- `resume_interrupted_session` 在 purging 中返回 `resumed=false, skipped=purging`；`enqueue_resume` 返回 false（`test_purge.py` 新用例断言）；无新事件/无 lease/无 worker 复活；DELETE 正常 200 完成后内存/事件/lease 全清。
- 守卫覆盖（实读 `execution.py`）：
  - `_session_purging`（`:1999-2006`）先取 `self._lock` 再释放、再取 `sess.lock`（两者为 `RLock`）；未发现反向嵌套死锁；只读非驻留会话返回 False（不会误伤冷会话/孤儿路径）。
  - `_resumable_state_locked`（`:7614-7630`）首条判据 `purging → (False,"purging")`；`enqueue_resume`（`:7632-7640`）先查 `_session_purging` false；`drain_resume_queue` 仅对 `busy/worker_alive` 重排（`:7821`），`purging` 不入 requeue。
  - `_reconcile_orphan_one`（`:7477-7544`）入口 / 分类后 / `request_terminal` 前三处 purging 检查（已取 takeover lease 时先 `_release_lease_quietly`）。
  - `_fork_create_and_copy`（`:2914-3042`）入口与父状态检查块两处 `purging` 409；`note_handoff/rollback`（`:8245-8270`）锁内 409；`emit_question_event/emit_suspend_status`（`:3774-3809`）锁内返回 None/no-op；`_durable_append_locked`（`:2508-2518`）与 `_admit_locked`（`:3683-3688`）写前 fail-closed 409。
  - prompt/bind_agent/rewind/start_compaction/cancel_compaction/interrupt 上轮守卫保留；正常非 purging 路径无新拒绝（既有断言未改，12+27 用例通过）。
- 独立复跑 `test_purge.py`：`verify_run_r4_test_purge/v-b-r4-test-purge` → **12 passed in 1.34s**（原 10 用例语义不回归 + 2 个新返修用例；既有 3 个原用例断言未削弱；D 文档 RED 2 failed/10 deselected 也保留在 `p1_idle_purge_fix/red_r4_purge_resume_pytest.txt`）。
- 独立复跑 resume/reconcile 27：`verify_run_r4_resume_reconcile/v-b-r4-resume-reconcile` → **27 passed in 6.56s**（`test_mod17_resume_p3` / `test_kernel_exec_resume` / `test_mod17_orphan_reconcile` / `test_mod17_edge_scenarios`）。
- 残余说明：非驻留（不在 `_sessions`）冷会话的 purge 无 `SessionState.purging` 标记，若并发 orphan reconcile 仍无 marker 可查（低风险启动期理论边界，本次未阻断）；`fork_session` 等非驻留路径同理按事件读取。建议后续若扩大范围再评估。

## 10.2 engage 最新状态与 F2 真实 idle 删除（D 改动后复测）— **PASS**

- 独立真实临时内核重跑（D 返修后）：`verify_run_r4_idle_lease/v-b-r4-idle-lease/stdout.log` → `CREATE 201`、`ABORT_IDLE 200`、`DELETE_IMMEDIATE 200`、`STATE_AFTER_TTL 404`、`DELETE_AFTER_TTL 200`、`LEASE_AFTER_TTL None`、`DELETE_BUSY_AFTER_ABORT 200 purged True`。
- `verify_run_r4_create_cancel/v-b-r4-create-cancel/stdout.log`（custom/auto id create-cancel 清理）→ 全部 `DELETE 200 purged True`、`FINAL get 404 events 0 lease None in_list False`、`RECREATE_SAME_ID 201`，`busy_guard DELETE_WHILE_BUSY 409 EUREKA_PURGE_BUSY`、abort 后 200，最终 `ENGAGE_CREATE_CANCEL_CLEANUP_VERDICT=PASS`。
- engage 9 files 独立复跑：`verify_run_r4_engage_tests/v-b-r4-engage-tests` → **9 files / 152 passed**；typecheck：`verify_run_r4_typecheck/v-b-r4-typecheck` → `TYPECHECK_RC=2` / `TOTAL_ERROR_LINES=18`（既有无关）/ **`TASK_FILE_ERRORS=0`**。
- engage 五文件 sha 均未变；`SessionService` 三层守卫与 prefix 持久守卫原样；旧幽灵仍未清（见 10.4）；桥 fallback create `unreclaimable`、直连内核 create 绕过 U0/桥 HSG、prefix 理论碰撞、清理失败 accepted=true 丢前次 detail、预算最坏 ~17–19s 等仍为登记残余/活测注意项。

## 10.3 回归 / A 叶 SSE / 保护面 — **PASS**

- A 叶 SSE 关键测试独立复跑：`verify_run_r4_sse_tail/v-b-r4-sse-tail` → `test_f702_kernel_f2_sse_entry.py` / `test_sse_error_frame_contract.py` / `test_r15_e9_sse_longconn.py` **51 passed in 3.42s**；`http_api.py` / `router.py` sha 未变。
- D 第四轮回归日志（D 提供，已核 sha/脚本）：`p1_idle_purge_fix/green_r4_reg_batch1.txt` 32 passed；`green_r4_reg_batch2.txt` 53 passed / 1 skipped；`green_r4_reg_batch3.txt` 85 passed；与返修前批次一致（test_purge 增量 2 用例）。
- 保护面/活栈/out：`public/`、`.eureka/rules/`、`.trae/rules/`、`.eureka/.anchors/` 00:30 后扫描 0 修改；活栈 PID 36932/44772/40792/28984 仍存活；`out/` 仍 20:29:00 未重建；`EurekaAgentService.ts` 未被触碰；未改 bridge/kernel 契约面（`http_api.py`/`router.py` sha 与 mtime 保持）。

## 10.4 残余与活测注意项 / 最终判定

残余（不阻断本次进入构建/活测，但需主线程知悉）：
1. **旧幽灵未清**：`ses_tjkpbfexdxif6l7fqmqvkkez` / 本地 `session_1797339389167_cx6gl45wc` 仍需主线程在活栈重启/部署后按第六章 6.4-3 清理：先备份 `%APPDATA%/EurekaAgent/Data/agents.db`，kernel 侧按**当前实际桥 base**（以 `modules/模块0_核适配层/data/logs/bridge_instance.json` / `test_reports/runtime_ports*.json` 为准，勿盲抄旧示例端口）执行 `POST /api/session/<id>/interrupt` → `DELETE /api/session/<id>` → 核 `GET` 应 404；本地仅删 `id='session_1797339389167_cx6gl45wc'` 且 `agent_session_id='ses_tjk...'` 且 `json_extract(configuration,'$.mirror')=1` 的行，严禁无条件删 mirror 行。
2. 活栈内核仍是旧进程代码：须按 STARTUP/既定流程重启共享核/桥并部署后 D 新语义才生效；共享面重启先按 §4.15 协调，禁止按进程名清场；重建 `cherry-studio-v1.9/out/` 后冷启动活测，重点验证 engage 点击、无探针幽灵、旧幽灵清理结果、内核 idle delete 与 SSE tail 不回归。
3. engage 残余：kernel base 不可用回退桥 create 无 id 仍 `unreclaimable`；直连内核 create 绕过 U0/桥 create 与 HSG `note_session_created`；prefix 理论误伤（32^-5）与显式 `ses_probe...` 用户/他 agent id 被隐藏；清理失败 `accepted=true` 时前次 retry cleanup failure 只落日志不进入最终 detail；预算最坏含 cleanup 约 17–19s，需主线程/人类确认体感可接受。
4. D 侧残余：`_session_is_active_locked`（LRU）仍将 idle active lease 视为活跃（本次未改，避免放宽保护面）；`reclaim_expired_leases` 仍只处理 busy+过期 lease；删除进行中 409 沿用 `EUREKA_PURGE_BUSY` / `EUREKA_SESSION_CONFLICT`；非驻留冷会话无 purging 标记的理论并发边界未变。

**最终判定：PASS（有限复核通过）**。第三轮唯一阻断（purge × `resume_interrupted_session` 复活）已由 D 返修关闭，独立脚本与 12+27 测试复跑转绿；F2 idle 删除、engage 152 测试/typecheck、A 叶 SSE 51 测试与保护面检查均通过。**可进入主线程统一重建 `out/` + 活栈重启 + 冷启动活测**，并按 10.4 处理旧幽灵清理与残余登记。
