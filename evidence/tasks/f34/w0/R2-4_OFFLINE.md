# W0-INFRA · f34 R2-4 离线执行包

> 批次：S5 W0 解门（2026-11-01）· 组级 lead = W0-INFRA。
> 写面：`test_reports/f34/w0/**`（新增）。**未启 dev、未跑 live、未启停共享核/桥、未改产品代码、未改锚点。**
> 性质：**离线可执行项**（静态复算 + 通道 A 复跑 + 代码状态核对）；**真机 / 内核运行期 / root-auto = 当前不可判定**。

---

## 一、本批做了什么（离线可执行项）

| # | 项 | 命令/方式 | 结果 | 证据 |
|---|---|---|---|---|
| 1 | 存量证据静态复算 | `python test_reports/f34/w0/verify_r2r4_static_w0.py`（由 r2r4 原脚本复制，输出改落 w0） | **RC=0，`allStaticChecksOk=true`，`liveExecutedInThisLeaf=false`** | `test_reports/f34/w0/STATIC_CHECK.json` + `static_check_stdout.log` |
| 2 | guard 通道 A（逻辑 + fake 集成） | `python -m pytest test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py -q` | **37 passed / 10.55s** | `test_reports/f34/w0/pytest_guard_a.log` |
| 3 | eureka guard 通道 A（fake 核/桥/主进程） | `python -m pytest test_f34_eureka_guard.py -q` | **23 passed / 37.23s** | `test_reports/f34/w0/pytest_eureka_guard.log` |
| 4 | 主进程 action server（vitest main） | `vitest run --project main ... F34EMainActionServer.test.ts` | **1 file / 18 tests passed，RC=0** | `test_reports/f34/w0/main_action_vitest.log` |
| 5 | R2-4 代码落点核对（只读 grep/file:line） | `Select-String` on `f34_eureka_guard.py` / `f34_hang_guard.py` | 见 §二 | 本文件 §二 |

> 复算说明：第 1 项只验证「**历史产物可复算、字段语义自洽**」，不能证明 R2-4 改动后的代码在真实 stream 路径生效（`T2_STREAM_EVIDENCE.md §3`）。

---

## 二、代码状态核对（只读；证明「离线实现仍在位」）

| 能力 | 落点（文件:行） | 观察 |
|---|---|---|
| `TerminalRecord` → 投影子集 | `modules/模块0_核适配层/f34_eureka_guard.py:718 _terminal_projection` | 在 |
| cancelReason 携带 terminal | 同文件 `:732 _construct_cancel_reason`；调用点 `:792 / :1138` | 在 |
| 父 prompt fallback 退役（有 record 时跳过） | `:1041 _emit_parent_fallback_skipped`；`:1090` 调用；`FALLBACK_RETIRED_CONDITION="M2/M3_landed"`（`:96`） | 在 |
| root continuation 标记 | `:898 _root_repacing_event`；`:913 syntheticContinuation=true` | 在 |
| `CANCEL_SOURCES` 含 `human` | `modules/模块0_核适配层/f34_hang_guard.py:94` = `{arbiter, engine, interrupted, human}` | 在 |
| 内核 M2（CancelReason.terminal + source=human） | `opencode/packages/schema/src/cancel-reason.ts`（Terminal / TerminalActor / TerminalState / TerminalCause；Source 含 `human`） | **源码在**（运行期部署态未在本批验证） |
| 内核 M3（task-result continuation 标记） | `opencode/packages/opencode/src/tool/task.ts:277-293`（`synthetic: true` + `metadata.taskResult/frameId`） | **源码在**（运行期部署态未在本批验证） |

> **口径纪律**：源码在 ≠ 运行期生效。f34 R2-4 的 T2/T3 真机判定仍须 W1 同窗 live；本批**不得**据源码存在判绿。

---

## 三、root-auto：**仍为 fake，不得当真实证据**

- 历史真机证据 `test_reports/f34/f34e/b6_live/root_auto/summary.json`：
  - `syntheticContinuationMarked=false`（本轮新增标记之前的历史 run）；
  - 交付时登记为 **fake E-d**（fake provider / fake 核路径）。
- **结论**：root auto-repacing 的真实路径 = **当前不可判定**。不得用 fake 证据替代；也不得据此宣称 H4=A 真机成立。

---

## 四、f34 R2-4 三值登记

| 项 | 三值 | 依据 |
|---|---|---|
| R2-1 原子终止帧（f27 侧） | 已交付（前批） | `f27 tasks.md` R2-1；本批未重验 |
| R2-2 record/证据契约测试 | 已交付（前批） | `f27 tasks.md` R2-2 |
| R2-3 终止 UI | 已交付（前批） | `f27 tasks.md` R2-3 |
| **R2-4 f34 final（代码/单测）** | **离线段达成：代码在位 + 通道 A 复跑绿** | 本文件 §一/§二 |
| **R2-4 T2 真机（stream 端到端）** | **当前不可判定** | 未连真核/桥/渲染层；历史 run 早于 R2-4（`T2_STREAM_EVIDENCE.md §5`） |
| **R2-4 T3 真机（原子终止帧父投影）** | **当前不可判定** | 内核运行期未验；主进程真实 record 链路未跑（`T3_TERMINAL_PROJECTION.md §4`） |
| **root-auto 真实路径** | **当前不可判定（fake 不可代）** | §三 |
| C-f34-3（双通道全绿） | **未达成** | T2/T3 真机 + root-auto 缺位 |
| CP-f34-2 | **未闭合** | 同上 |

---

## 五、进 W1 同窗 live 的前置清单（逐项可核）

1. **窗口与共享面**：与 f27 R9 / f36 W6 **错峰**；共享核/桥窗口按 `cross-branch-coordination` 通告并取得 ack（本批不执行）。
2. **实例**：offset 实例（EUREKA_SPECTRUM_OFFSET=N；dev 端口谱 vite/cdp/api），**不得以 baseline 作为 MDLT 前置门**（f36 D4 语义）；单轮 ≤5min。
3. **内核**：确认运行中的核构建包含 M2（`CancelReason.terminal` / `source=human`）与 M3（`taskResult`+`frameId`）；否则 T3 投影只能到 `unknown`，不得判绿。
4. **guard 配置**：短窗口参数（`--window-ms` / `--tick-ms`，测试用短窗口而非 15min）；confirm/grace 参数可查证。
5. **T2 机判链**（逐环）：heartbeat `stats.activity_events>0` → stream 主源可用 → 终止后 `arbitration(status=terminated, result.confirmed=true)` → 主进程 `/terminate` 响应 `record` 与事件 `terminal.frameId` 同值 → 渲染层节点进 terminated 桶且**父线程 user message 增量=0**。
6. **T3 机判链**：多级嵌套（≥depth2）真实链存在 → 逐层解链 → 父级只收 `TerminalRecord` terminal 投影（**无 parent fallback / 无 `/prompt` / 父 user delta=0**）；`cancelled` + `cause=human_terminated`（H1=A）。
7. **root-auto 专项**：必须用**真实 provider/真实核**产生 root 自身 continuation，且 `syntheticContinuation=true` / `newTurn=false` / `originSource=synthetic_inherited`；fake E-d 不得计入。
8. **红先证 + 器械自检**：新增/修改判据先证能红（反事实 AssertionError + 正向通过）；每案报结论前提交观测动作发生性证据（注入可检索 / DOM 锚点命中 / PID-owner 一致）。
9. **零父 user message 硬判据**：T2/T3 均须提供父会话 user 增量 diff=0 的实测证据（V10.3 H2=E）。
10. **证据落点**：`test_reports/f34/w1_live/**`（新）；本批 `test_reports/f34/w0/**` 仅为离线基线。

---

## 六、本批明确未做（红线）

- 未启 dev / 未跑 live / 未连 CDP / 未连共享核 4096 / 未连共享桥 8770；
- 未重启/替换共享核或桥；未改产品代码 / `public/` / `.trae` 锚点；
- 未宣称 f34 闭合、未宣称 T2/T3/root-auto 通过。

---

## 七、三段交接

- **(1) 工程过程**：读 f34 spec/tasks/checklist 的 T2/T3/R2-4 口径 → 复跑静态复算（w0 副本）→ 复跑 guard 通道 A（37 + 23）→ 复跑主进程 action server（18）→ 只读核对代码落点与内核 M2/M3 源码 → 登记 root-auto fake 与三值。
- **(2) 交接状态**：**R2-4 离线段完成；真机/内核/root-auto 仍当前不可判定；f34 未闭合。** 下一步 = W1 同窗 live（按 §五前置）。
- **(3) 最终结果**：本批产出 = 本文件 + `STATIC_CHECK.json` + 三份测试日志；**不宣称闭合**。
