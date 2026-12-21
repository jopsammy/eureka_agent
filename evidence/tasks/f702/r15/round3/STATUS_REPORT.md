# R15 round3 · STATUS（F4 实现 + 红先证 + 回归；live 窗 BLOCKED）

> 中层自报；不自闭合。时间：2026-11-25 断面。V=0 ⇒ 回退 `_snapshot_pre/round3/*.pre`。

## 一、逐项三值

| 项 | 三值 | 证据 |
|---|---|---|
| F4 实现 | **已闭合**（unit 级） | `EurekaAgentService.ts` +24/−2（stop 区段：pre-`coordinator.stop` 有界 fresh + seed 首拍；幂等 consume-once；unknown 不注入） |
| F4 红先证 | **已闭合 PASS** | RED `redfirst/RED_run1/`（`expected 3 < 2`：fresh 在 interrupt 后）；GREEN `GREEN_run1/`（11/11） |
| 回归（N1 + R15 stop 套） | **已闭合 PASS** | `regression/REG_run1/`：7 files/59 tests；N1 self-check=`{polls:2,busyFetches:1}` 原样保留 |
| 消融 P2（T3 根因隔离，live） | **BLOCKED** | 本轮预算用于 F4（可复核增量）；4 臂 live campaign 未起栈；设计已冻结 `round2/ablation/A/design.md` |
| A-1 两回合（隔离栈 live） | **BLOCKED** | 未起栈；计划已就绪 `round2/a1/oB_plan.md` |
| A-2/A-3 复测（live） | **BLOCKED** | 需 live 窗；F1+F4 已就绪但未 live 复测 |
| R16 | **BLOCKED** | 依赖 A-2/A-3 + 消融 + 多实例窗 |

## 二、F4 语义（面-A leader 裁决落地）
- 触发：user stop 语义点（`stopGovernanceChild` 内、`coordinator.stop` 之前）→ `readKernelBusyFreshBounded(kernelSessionId)`（E11 有界：`?fresh=1`、bypass 120/500、500ms 超时、单在途）。
- seed：`stopPollBusy` 首拍一次性消费——`false`⇒首拍直接结算（入口已闲，绕开饿死拍）；`true`⇒首拍 busy（少一次多余 poll）；`unknown`⇒不注入回落原拍循环（绝不伪 idle）。
- 幂等：`f4SeedConsumed`。N1 不触碰（N1 走默认 `probeKernelBusyForStop` + 测试默认 pollBusy，不经生产 seed 路径；回归已证）。

## 三、live 窗 BLOCKED 的原因（诚实）
- 本轮优先把 **可复核、可红先证、可回归** 的 F4 落地（+24/−2，59 回归绿，N1 保真）。
- 4 臂消融 + A-1 + A-2/A-3 + R16 属**多实例多轮 live campaign**（各栈 boot + ~20 会话风暴 + 多轮 ≤300s + 独立 DB/桥/核），单回合无法安全完成并复核；未起栈以避免 orphan/半栈（零半改纪律）。
- 资源现足（avail≈19GB）；无共享面依赖；下一窗可直接按已冻结 `design.md` / `oB_plan.md` 执行。

## 四、A-3 复测现状（回传 C 所需）
- 本轮**未 live 复测 A-3**（无窗口使用）⇒ 无新 p50/p95/max。
- 最新有效实测 = **E14 n=21（F1/F4 前）**：`post_idle` p50 **65.0** / p95 **196.0** / max **234**；分解见 `round2/ablation/e14_decomp.json`（starvation 81.3% / fresh-RTT 18.7%）。post-F4 的 A-3 p50/p95 需 live 窗重测。
