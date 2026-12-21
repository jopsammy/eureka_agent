# R2-7 · M13 终止记录 U0 透传（abort optional body）— 执行报告

> 归属：W1-β / M13 · 叶 `r2-7`（U0 终止透传）。**本叶不宣称 W1-β 闭合**。
> 写面：`cherry-studio-v1.9/.../EurekaAgentService.ts`（仅中断段）、`modules/模块0_核适配层/{u0_http_bridge.py,u0_kernel_adapter.py,f34_eureka_guard.py}`、对应测试、本证据域。
> 禁项遵守：未改 `public/**` / `opencode/**` / 内核 `groups|handlers`；未重启核/桥/dev；未跑 MDLT；未连 4096。
> 变更档：`.trae/documents/20261024_模块0_M13终止透传.md`

## 一、结论摘要

| # | 项 | 结果 |
|---|---|---|
| 1 | 主进程 `interruptKernelSessionById(sessionId, terminal?)` | 有 terminal ⇒ POST body `{"terminal":{...}}`；无 ⇒ 原 `{method:'POST'}` 无 body（legacy） |
| 2 | 桥 `_handle_interrupt_session` | 读可选 body：有/缺/空 ⇒ terminal=None；`terminal` 非 JSON 对象 ⇒ 400 fail-fast；非 JSON body ⇒ 400 |
| 3 | 适配器 `interrupt_session(session_id, terminal=None)` | 有 ⇒ `json_payload={"terminal":...}` → `/session/:sid/abort`；无 ⇒ 原无 body |
| 4 | `f34_eureka_guard.py` | **N/A（零改动）**：无 interrupt/abort 直连路径（取证 §五）；其主进程 terminate 腿经 (1) 自动获益 |
| 5 | 通道 A | Python 140+14sub / 32 main tests / typecheck:node+web 0 —— 全绿（§四） |
| 6 | 真机（4096 abort body） | **未做**（本叶不连核）；M2 真机**不得**据本报告声称通过 |
| 7 | 生效条件 | **需重启桥 + dev 主进程**（Python/主进程 bundle 均不热加载）；核无改动**不需重启** |

## 二、改动清单（file:line，改后行号）

| 文件 | 位置 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `:4433-4440` | `AbortTerminalProjection`（5 必填字段：frameId/state/cause/actor/confirmedAt） |
| 同上 | `:4442-4458` | `toAbortTerminal(TerminalStopContext)` —— 只取既有字段；`confirmedAt` 缺省 = 发送时刻；不补 note/tags/reasonCode（不伪造） |
| 同上 | `:4461-4482` | `tryKernelSessionInterruptOnce(..., terminal?)`：有 terminal ⇒ `headers: application/json` + `body: JSON.stringify({terminal})`；无 ⇒ `{method:'POST'}` |
| 同上 | `:4504-4509` / `:4517-4531` | `interruptKernelSessionById` / `WithRetry` 增可选 terminal 并逐发透传（重试同 terminal，不漂移） |
| 同上 | `:4987` | `stopGovernanceChild` 单点计算 `abortTerminal`（同事务一次时刻） |
| 同上 | `:4998,:5001,:5031` | 短路腿两发 + 回退腿（withRetry）接线 terminal |
| 同上 | `:5723-5728` | `stopSessionCascade` kernel-only 腿接线 terminal（独立发送点） |
| `modules/模块0_核适配层/u0_http_bridge.py` | `:1752-1771` | `_handle_interrupt_session` 读可选 body → `terminal`（dict|null）→ `interrupt_session(sid, terminal)`；异形/非 JSON = 400 |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `:907-927` | `interrupt_session(session_id, terminal=None)`：`payload = {"terminal": terminal} if term else None` → `_request_json(..., json_payload=payload)` |
| `modules/模块0_核适配层/test_u0.py` | 新增 2 例 | adapter 有/无 terminal body |
| `modules/模块0_核适配层/test_u0_http_bridge.py` | 新增 4 例 | 桥 有/无/空/畸形 terminal + 非 JSON body |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.m13AbortTerminal.test.ts` | 新文件 3 例 | 主进程 有 terminal / 无 terminal / 级联 kernel 腿 |
| `modules/模块0_核适配层/f34_eureka_guard.py` | —— | **零改动**（SHA256 前后一致：`D25A9FC9…589F5`，见 `SHA256_PRE.txt` / `SHA256_POST.txt`） |

改前快照：`snapshots/pre/`（6 文件）+ `SHA256_PRE.txt`；改后：`SHA256_POST.txt`。

## 三、RED → GREEN（先红后绿，日志原文）

### 3.1 Python（`pytest -k interrupt`）

- **RED**：`red/pytest_red.log` — `5 failed, 6 passed, 129 deselected`。
  - `test_interrupt_session_carries_terminal_body`：`TypeError: interrupt_session() takes 1 positional argument but 2 were given`
  - `test_interrupt_with_terminal_body_forwarded`：`AssertionError: None != {'terminal': {...}}`（桥未读 body）
  - `test_interrupt_malformed_terminal_400_no_kernel_call`：`AssertionError: 200 != 400`
  - `test_interrupt_malformed_json_400`：`AssertionError: 200 != 400`（桥未读 body）
  - `test_interrupt_session_without_terminal_keeps_legacy`：同 TypeError（接口未就位）
  - 其中 `test_interrupt_empty_body_keeps_legacy` / 既有 `test_interrupt_via_bridge` 在 RED 阶段即绿 = legacy 回归锚（非恒真，取决于实现是否漏读 body）。
- **GREEN**：`green/pytest_u0_full.log` — **140 passed, 14 subtests passed**（全量 `test_u0.py` + `test_u0_http_bridge.py`，50.25s）。
- f34 回归：`green/pytest_f34.log` — **52 passed**（`test_f34_eureka_guard.py` + `test_f34_hang_guard_logic.py`）。

### 3.2 主进程（vitest `--project main`）

- **RED**：`red/vitest_main_red.log` — `2 failed | 1 passed (3)`：
  - `M13-R2-7-1`：`expected undefined to be truthy`（无 body）
  - `M13-R2-7-3`：`expected undefined to match object { frameId: 'trm_r2_7', … }`（级联腿无 body）
  - `M13-R2-7-2` 在 RED 阶段即绿（legacy 无 body 回归锚）。
- **GREEN**：`green/vitest_main_final.log` — **4 files / 32 tests passed**
  （新 3 例 + `b6_6StopRetry` + `c13ShortCircuit` + `e1e2` 回归）。

### 3.3 类型（`typecheck:node` / `typecheck:web`，cherry cwd，经 Python subprocess 调 node.exe）

- `green/typecheck_node_final.log` — `rc=0`（1.9s）
- `green/typecheck_web_final.log` — `rc=0`（1.6s）
- **器械自检（非恒真证明）**：
  - `green/typecheck_selfcheck.log`：缺项目 → `rc=2`（TS5058）——执行确实发生。
  - `green/typecheck_selfcheck_b.log`：临时坏文件 → `rc=2`（`TS2322: Type 'string' is not assignable to type 'number'`）。
  - `green/typecheck_probe_red.log`：向 `EurekaAgentService.ts` 注入 `const __r27TypecheckProbe: number = 'not-a-number'` → **rc=2 / TS2322 @7256**；随后移除并复核：`replacementChars=0` / 无 BOM / CRLF 一致 / 二次 typecheck `rc=0`。

### 3.4 机判自检（§4.13）

- vitest fetch 路由**未匹配 URL 一律抛错**（`unexpected fetch in test`）⇒ 观测动作漏发/多发会直接红。
- 发送面断言绑定 `init.body` 的实际解析值（`sessionInterruptBodies`），非「函数被调用」；并断言 `Object.keys(body)===['terminal']`、terminal 恰 5 键（防夹带 source/owner/sessionId）。
- Python mock 核记录 `{method,path,body}`，畸形用例额外断言**核侧零请求**（`captured == []`）。
- RED 侧证据见 §三日志（同一判据先红后绿）。

## 四、测试计数汇总

| 通道 | 命令 | 结果 | 日志 |
|---|---|---|---|
| Python U0 全量 | `python -m pytest test_u0.py test_u0_http_bridge.py -q` | 140 passed + 14 subtests | `green/pytest_u0_full.log` |
| Python f34 | `python -m pytest test_f34_eureka_guard.py test_f34_hang_guard_logic.py -q` | 52 passed | `green/pytest_f34.log` |
| main vitest | `vitest run --project main <4 files>` | 4 files / 32 tests passed | `green/vitest_main_final.log` |
| typecheck node | `node tsgo.js --noEmit -p tsconfig.node.json --composite false` | rc=0 | `green/typecheck_node_final.log` |
| typecheck web | 同上（tsconfig.web.json） | rc=0 | `green/typecheck_web_final.log` |

运行器：`run_node.py`（Python subprocess → `node.exe`，`creationflags=0x08000000` 无窗，单次 ≤590s）。

## 五、f34 适用性（判定 N/A 的取证）

- `green/f34_interrupt_absence.txt`：`f34_eureka_guard.py` 对 `interrupt` **0 匹配**、`abort` **0 匹配**。
- 其终止链：主进程 action `/terminate`（`:474-484`，对应 Cherry `terminateClusterNode`）→ 成功则用回执替代核调用；降级腿 `super().terminate_session`（`:1207`）继承 f34_hang_guard 的核 `POST /session/:id/terminate`（**terminate 端点，不是 abort**）。
- 因此 f34 无 interrupt 直连路径可补；**其主进程腿经主进程改动自动携带 terminal**（`terminateClusterNode` 恒构造 `TerminalStopContext`）。f34 语义零改动（SHA256 前后一致）。
- 与 M13 口径一致：f34 的 `terminate` 端点是否也收 optional terminal 属另项评估（R0 裁决包 §三："TerminatePayload 可另评估"），**本叶不做**。

## 六、残余 / 显式不可判定

| # | 项 | 状态 | 归属 |
|---|---|---|---|
| 1 | 真机：4096 abort optional body 收 terminal（端到端父 LLM 见 note） | **未验证（本叶禁连核）** | 主线程重启桥 + R5 |
| 2 | `note/tags/reasonCode` 未随 abort 携带 | **设计内**（`TerminalStopContext` 无这些字段；指令要求"不新增字段"）；它们经 `terminateClusterNode` 的 `TerminalRecord` 走 UI/父投影 | 若 M13 要求 abort 也带 note，需另立"StopContext 扩字段"决策（架构级，非本叶） |
| 3 | `confirmedAt` 与终态帧/record 的确认时刻可能差一个确认轮询窗 | **已知偏差**（abort 发送时刻 vs 停止确证时刻；同 `frameId` 可关联） | 记录待裁决；本叶不扩字段 |
| 4 | f34 `/terminate` 端点 optional terminal | **未做**（N/A，见 §五） | 后续评估 |
| 5 | 桥对 `source/reason/silenceMs` 不透传 | **设计内**（防伪造；核由 `terminal.actor` 推导 source；`reason/silenceMs` 属 f34/terminate 通道语义） | —— |
| 6 | 全局停止按钮（无 terminal 上下文）仍 legacy | **口径不变**（W1-β 外残余，R2R3 §7.2#6） | 后续立项 |
| 7 | 桥不做 terminal **字段级** schema 校验（只校验"是 JSON 对象"） | **设计内**：字段/跨字段合法性归内核 `CancelReason.Terminal`；非法字段由核回 400 → 桥映射 502（非静默放行） | 若需桥侧 fail-fast，另立口径 |
| 8 | f34 的 `parent_notification_fallback` 退役条件（`M2/M3_landed`）在 M13 部署后可能已满足 | **本叶未动**（f34 语义零改动；属 R2-4 归属） | R2-4 / 主线程裁决 |

## 七、生效与重启建议（回主线程）

- **桥**：必须重启（`u0_http_bridge.py` / `u0_kernel_adapter.py` 为常驻 Python 进程；不改则 request 体不解析、不落 abort body）。
- **dev / cherry 主进程**：必须重启（主进程 bundle 不热加载；`getSnapshot` 类改动同 §4.13 陷阱⑤）。
- **核（4096）**：本次零改动，**不需重启**；M13 已部署版本 `0.0.0-dev-202610240406` 可直接接受 body。
- 重启后建议 R5 用 `curl -X POST :4096/session/{id}/abort -H 'Content-Type: application/json' -d '{"terminal":{...}}'`（或经桥）做一条真机探针；本叶不代做。

## 八、文件索引

```
test_reports/f36/kernel_m13/r2-7/
├─ REPORT.md                     ← 本文件
├─ SHA256_PRE.txt / SHA256_POST.txt
├─ run_node.py                   （vitest/tsgo 无窗运行器）
├─ selfcheck_tsgo.py             （typecheck 器械自检）
├─ snapshots/pre/{cherry,modules}/… （改前原文）
├─ red/pytest_red.log · red/vitest_main_red.log
└─ green/{pytest_u0_full,pytest_f34,vitest_main_final,typecheck_node_final,typecheck_web_final,
          typecheck_selfcheck,typecheck_selfcheck_b,typecheck_probe_red,f34_interrupt_absence}…
```
