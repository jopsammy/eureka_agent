# 面-E · F2 八段计时 — VERDICT（wave-2）

> run-scoped: `test_reports/f702/f/run-20261127T041849Z/f2/`
> 判据：child-stop 八段（click→main→bridge-recv→kernel-recv→terminal→store-update→commit→DOM）之和 Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；child-stop only。
> **四值：`BLOCKED`**（前置 unlock_gate「八段可观测」不满足：5/8 段需产品插桩，未进入被测路径；不写 PASS/FAIL）。

## 一、缺段结论（非侵入已穷尽）

| 段 | 现状 | 能否非侵入补 |
|---|---|---|
| click (t_stop) | 有（R18 真指针） | — |
| DOM (t_ui) | 有（MutationObserver） | — |
| terminal | 有（核 truth DB session.terminal） | — |
| **main (click→main-recv)** | **缺** | 否（Electron 主进程跨进程） |
| **bridge-recv** | **缺** | 否（Python 桥跨进程） |
| **kernel-recv** | **缺** | 否（核跨进程） |
| **store-update** | **缺** | renderer 可 CDP 钩 store 部分观测，但**无与其它段共同时基** |
| **commit** | **缺** | 同上；且无产品 seq mark（`commit_seq=null`, `runId=null`） |

**核心阻断**：仅 renderer 内（store/commit）可用 CDP 非侵入近似；main/bridge-recv/kernel-recv 三段在三个不同进程，必须由产品代码在每一跳落时间戳。且四进程时钟独立（renderer `performance.timeOrigin+now` / Python `time.time()` / 核），D_total≈189ms ⇒ 5%≈9.5ms、门=20ms，低于跨进程时钟偏斜量级——**混时钟 Σ 不成立**。故非侵入无法给出合法八段 Σ。

**R18 现成 3 段 DECOMP（A_kernel/B_bridge/C_render）是构造恒等（D_total≡A+B+C），以之替 8 段 Σ 属伪造通过，禁用**（wave-1 已判）。

## 二、插桩清单（该插哪 + 最小改法；跨面，需面-B 或授权越面）

见 `instrument_audit.json.instrumentation_plan_minimal`，摘要：

1. **main**：`sessionStreamIpc.ts` cluster-terminate IPC handler 入口 `recv_epoch_ms=Date.now()`。
2. **bridge-recv**：`u0_http_bridge.py` `interrupt_session` 路由入口 `recv_epoch_ms=time.time()*1000`。
3. **kernel-recv**：`router.py:607 interrupt()` 入口 `recv_epoch_ms`。
4. **store-update**：`useClusterTreeActions.ts:420 applyTerminalRecordToRenderer` 处 `store_apply_ms=performance.now()`。
5. **commit**：`模块12/ClusterTreeNode.tsx` 终态 commit effect `commit_ms=performance.now()`。
6. **共同时基（强制）**：renderer page clock→epoch via `timeOrigin`；Python `time.time()*1000`；跑一次往返标定估偏斜。**无此则 20ms 门被时钟偏斜支配，无效**。

> 全部为 **additive-only 观测**，不改控制流语义；但触及产品文件 = 跨面，本测量叶**不擅改**，标 `BLOCKED(需面-B/授权越面)`。

## 三、四值归并
- 前置（八段可观测）不满足 → 未进被测路径 → **`BLOCKED`**（非 UNDECIDABLE、非 FAIL、非 PASS）。
- 不伪造 Σ；不把 3 段恒等当 8 段。

## 四、三段交接
- **(1) 过程**：读 wave-1 instrument_audit + R18 stop_pilot schema（commit_seq/runId=null）→ 逐段定位产品代码插入点（read-only grep）→ 判 non-invasive 穷尽→BLOCKED + 清单。
- **(2) 交接状态**：F2 = BLOCKED（器械缺口，需跨面插桩）；未采样。
- **(3) 结果**：`instrument_audit.json` 在案（含 6 项插入计划）。
