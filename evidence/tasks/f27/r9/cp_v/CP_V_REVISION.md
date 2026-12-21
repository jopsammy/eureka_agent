# R9 CP-V 修订记录（r2）：GN-004 P1/P2/O 逐条处置

> **性质**：修订留痕（revision log），**不是**设计闸材料本体、**不是**闭合声明。
> **修订叶**：R9 CP-V 修订叶（general）　**日期**：2026-10-27
> **依据**：GN-004 CP-V 审查 `ses_e85bc837cffe1aEDq2iXapNiC3` = **CAUTION-PASS，无 P0**，但 **P1-1~P1-4 必须在 P-1 派发前定稿**。
> **写面**：只写 `test_reports/f27/r9/cp_v/**`（4 文件）。未改产品代码 / `public/` / 锚点 / 冻结目录；未启停 dev/核/桥；未 build。
> **结论**：P1-1~P1-4、O-1~O-5 **全部定稿**；**剩 0 个硬分叉**，只余 **CP-V 总闸**（GN-004 复审 → 人类 [V]）。**本叶不宣称 CP-V 闭合、不代签 [V]。**

---

## 一、处置总表

| # | 意见 | 处置 | 落点（文件 / 章节 / 样例） | 状态 |
|---|---|---|---|---|
| **P1-1** | 样例帧与已落地生产者对齐 | 帧名 `subagent-intent` / `subagent-intent-cancelled`；`source:'main-subagent-start'`；`restored:'unknown'`；`reason:'register-failed'\|'register-null'`；补齐 `parentSessionId`/`ref`（可空串但键在）/`intentKey`/`childKernelSessionId`/`parentKernelSessionId`/`task`/`subagent`/`atMs`；写明「样例帧即 P-3 guard 合法载荷；非法必须双拒绝」 | `CP_V_SAMPLES.json` 全 12 帧（10 intent + 2 cancel）+ `frame_conventions`；`CP_V_DESIGN.md` §5.1 / §5.8；`CP_V_ERRATA.md` §三-1 | **定稿** |
| **P1-2** | ghost/real 同现判据局部化 | 全局禁令改为**按 intentKey**：同一 intentKey 禁同现，不同 intentKey 并发允许；S8 `t=510ms` 标注「不同 intentKey 并发，合法」；补 `SAME_INTENT_COEXIST_WINDOW_MS=120` 窗口化断言 | `CP_V_DESIGN.md` §5.4 / §5.7 / §4.1 常量表；`CP_V_SAMPLES.json` S8 `coexistence` + red R4；`invariants.ghost_coexistence_rule`；`red_protocol.coexistence` | **定稿** |
| **P1-3** | S6 nodeId/instanceId/archive 口径对齐 P-2 | `nodeId = childSessionId`；`instanceId = reuse:<usageOriginInputId>:<childSessionId>` **不得当 nodeId**；`originInputId` 恒为创建 origin；`usageCount`/`visibleInTurns`/`instanceId` 由 **`planUsageInstances`** 产出；archive 交集改**按 childSessionId（node id）集合比较**（node∩=1 合法复用 / group∩=0 不撞组 / node∩inst=0），补反例 | `CP_V_DESIGN.md` §6.1 / §6.2 / §6.3 / §6.4；`CP_V_SAMPLES.json` S6 `vm.nodes` / `childIds` / `counts` / `archive` / `archiveCounterexample` / red R1,R2,R5,R6 | **定稿** |
| **P1-4** | HD4 已获人类批准 | 写明 intent 帧按 **HD4 = §4.12 显式临时豁免 + 人类特批**（只限 main↔renderer raw chunk；四项对价；追补 `subagent-start` 偏差）；**删除「待裁 / 走 s0601」**；新增契约测试清单 CT-1~CT-10 | `CP_V_DESIGN.md` §1.2 / §1.4 / §5.8 / §11；`CP_V_ERRATA.md` §三-1；`CP_V_SAMPLES.json` S11 | **定稿** |
| **O-1** | 删 `RootPhase` 第 4 值 | `RootPhase = 'preparing' \| 'working' \| 'idle'`；注明「规划 §2.1 仍写 4 值 ⇒ 规划待同步，以本设计为准」 | `CP_V_DESIGN.md` §3.2；`invariants.root_phase_domain` + `root_phase_planned_upstream` | **定稿** |
| **O-2** | 保留同帧删除 + real 淡入 120ms | 保留；补「淡入从 0 起不得造成 120ms 视觉空洞」判据（首帧 ≥0.6 或 0ms 起可见；reduced-motion 0ms） | `CP_V_DESIGN.md` §5.4；常量 `REAL_FADE_IN_FIRST_FRAME_MIN_OPACITY=0.6` | **定稿** |
| **O-3** | 拒绝 `stats.preparing` | **拒绝**；`pendingIntents` 只作 overlay（不进 VM / `vm.stats` / `Object.keys(vm)` 断言面）；HUD 仅 add-only DOM 字段 | `CP_V_DESIGN.md` §7.2 / §7.3；`invariants.pending_outside_vm` + forbidden 项 | **定稿** |
| **O-4** | 固定 ghost opacity 0.35 | 固定 **0.35**（SUP-R9-03），不再作为可裁项 | `CP_V_DESIGN.md` §3.1 / §4.1 / §9；`CP_V_ERRATA.md` SUP-R9-03；`constants.GHOST_OPACITY=0.35` | **定稿** |
| **O-5** | 固定变体 A、不使用外环弧 | 固定 **A**（呼吸 +30% + 文案 + elapsed）；**无弧**——GN-004 判定「外环弧仅 running/settling 渲染，preparing 复用 = 状态几何扩张」；变体 B 作废 | `CP_V_DESIGN.md` §3.1 / §9 / §11；`CP_V_ERRATA.md` A1 / SUP-R9-01 / SUP-R9-02（作废）/ §四-2 / X-1 | **定稿** |

### 1.1 P2 与附加项

| # | 项 | 处置 |
|---|---|---|
| — | `pendingIntents` 定义 | **只含已过 reveal delay 的 ghost**；`count` 与 DOM `[data-r9-ghost]` 逐一相等；hidden 未揭示不计（S1/S7/S10 `pendingIntentsPeak=0`） |
| — | S5 history 节点 | history 视图**不建 ghost**；真实历史节点存在时 **DOM 可见**；**不得以 ghost 冒充**（S5 `historyScene`） |
| — | DOM 锚点期望 | 新增 `data-r9-pending-intents`（19 处 attr 期望，取值 0/1/2）与 `data-r9-ghost-visibility`（5 处 `visible` 期望）；`hidden` 不渲染 DOM |
| — | ERRATA A1 修正 | 根 preparing **无弧**，只复用既有呼吸参数 + 文案 + elapsed；**不把「外环弧」列为复用** |

---

## 二、JSON 自检（可复算）

命令（本机须经 Python 直调，PowerShell 直呼 node/python 交互受限）：

```powershell
python -c "import json; json.load(open(r'D:\eureka_agent\test_reports\f27\r9\cp_v\CP_V_SAMPLES.json',encoding='utf-8')); print('rc=0')"
```

实跑结果（自检脚本输出原文摘要）：

| # | 检查 | 结果 |
|---|---|---|
| A | `json.load` | **rc=0**；`samples=11`；`schema=f27.r9.cp_v.samples/1.1.0` |
| B | 合法帧旧 token 残留扫描（`"subagent.intent"` / `kernel-session-created` / `register_failed` / `"subagent.intent.cancelled"`） | **[]（零残留）**；三者仅出现在 S11 `illegal[]` 反例突变与 `invariants` 说明中（设计内） |
| C | `delegating` | 仅出现在 `invariants.root_phase_planned_upstream` 的「规划待同步」说明里；`root_phase_domain` = `[preparing, working, idle]`（**3 值**） |
| D | intent 帧字段/固定值/intentKey 公式 | 10 帧全部满足（required keys 齐、`source='main-subagent-start'`、`restored='unknown'`、`intentKey === parent:child`） |
| E | cancel 帧 | 2 帧全部满足（required keys 齐、`reason ∈ {register-failed, register-null}`） |
| F | S6 口径 | `nodeId=session_child_1` / `sessionId=session_child_1` / `instanceId=reuse:msg_root_t2:session_child_1`；`childIds=['session_child_1']`；`node∩=1`、`group∩=0`、`node∩inst=0` |
| G | S8 同现局部化 | `scope=per-intentKey`、`window=120ms` |
| H | `pendingIntents` 期望 | 19 处（取值域 `{0,1,2}`） |
| I | `ghost-visibility` 期望 | 5 处，全部 `visible`（无 `hidden` 值——hidden 不渲染 DOM） |
| J | red 条目总数 | **41**（每案 ≥2，含 S11 契约红与 S2 无空洞红） |
| K | S7 快速路径兜底 | `pendingIntentsPeak=0` / `ghostMounts=0`（intent 300 + reveal 150 = 450 > start 420） |
| L | 样例清单 | S1…S11（**11 ≥ 10**） |
| M | O-2 无空洞判据 | S2 `timing.realFadeIn`（`durationMs=120` / `firstFrameMinOpacity=0.6` / `reducedMotionMs=0`）+ red R4 |

**样例计数明细**：10 个原样例 + 新增 **S11 intent-contract-payload**（合法 4 项通过 + 非法 12 项拒绝）。

---

## 三、诚实边界（本叶未做 / 未核）

| # | 事实 | 影响 | 处置 |
|---|---|---|---|
| 1 | **`planUsageInstances` 落地核验**：本叶按任务书口径**钉死函数名**为 P-2 输出；但 2026-10-27 快照内 `cherry-studio-v1.9/src` 下**未检索到**含 `usage` 的文件（`os.walk` 全扫 0 命中，`glob` 0 命中） | 本设计对 P-2 的接口约束**已固定**，但「P-2 已实现」无法由本叶独立复核 | 登记为 **P-1 消费前的接口核验项**（非硬分叉、非设计缺口）：P-1 首次消费前须确认 `planUsageInstances` 签名输出 `{sessionId, instanceId, usageCount, visibleInTurns, workTimeMs, originInputId, usageOriginInputId}` |
| 2 | 未跑 live / 未跑 P-1 实现 | 本档为设计闸材料，非通道 B 证据 | 归 V2b/V3 |
| 3 | 未跑 P-1 侧契约测试 | S11 是**设计期可执行投影**，不是已运行结果 | 归 P-1 实现批（CT-1~CT-10 必须留红先证） |
| 4 | 规划 §2.1 仍写 `RootPhase` 4 值 | 规划文件本叶无权改 | 已在设计登记「规划待同步，以本设计为准」 |

> 以上 4 项**均不构成设计分叉**，不阻塞 P-1 派发；第 1 项为**落地核验**事项。

---

## 四、仍待人类 [V] 的项

**硬分叉 = 0 个。** 仅剩 **CP-V 总闸**一项：

| # | 待裁 | 内容 | 状态 |
|---|---|---|---|
| V-1 | **CP-V 总闸** | 本档 + `CP_V_SAMPLES.json` + `CP_V_ERRATA.md` 作为 T0 末设计闸材料：GN-004 复审（九态/六桶不变量、诚实语义、判据可机判）→ 人类 [V] 批准 | **未执行**（本叶不代签） |

已**不再是**独立裁项（本轮已定稿）：O-1 删 `delegating` / O-2 同帧删除+淡入 / O-3 拒绝 `stats.preparing` / O-4 opacity 0.35 / O-5 变体 A 无弧 / O-8 HD4 契约路径（已获人类批准）。

> **CP-V 状态 = 未闭合**。本叶不宣称 CP-V 通过、不宣称 R9-1/R9-2/R9-3 闭合。

---

## 五、三段交接

- **(1) 工程过程**：读 GN-004 审查意见（P1-1~P1-4 / P2 / O-1~O-5）→ 读 `cherry-studio-v1.9/src/renderer/src/types/subagentIntent.ts`（P-3 落地类型，86 行）与 `test_reports/f27/r9/p3/REPORT.md` → 读现有 `CP_V_DESIGN.md` / `CP_V_SAMPLES.json` / `CP_V_ERRATA.md` → 逐条改样例帧（10 intent + 2 cancel）→ 局部化同现判据 → 重写 S6 口径与 archive 判据 → 收紧 `pendingIntents` → 新增 S11 契约样例 → 改 DESIGN（§1.4 / §3.1 / §3.2 / §4.1 / §5.1~§5.8 / §6.1~§6.4 / §7.2~§7.3 / §8.1 / §9 / §10 / §11 / §12）→ 改 ERRATA（A1/A2/A3、§三-1、SUP-R9-01/02/03/06/07、§四-2、§七、§八）→ 跑 JSON 自检（rc=0 / 11 样例 / 12 帧 / 零旧 token 残留）。
- **(2) 交接状态**：**修订完成（r2），CP-V 仍为未闭合**；硬分叉 0，剩 CP-V 总闸（GN-004 复审 → 人类 [V]）；`planUsageInstances` 落地核验为 P-1 消费前项。
- **(3) 最终结果**：产出/更新 4 文件（`CP_V_DESIGN.md` / `CP_V_SAMPLES.json` / `CP_V_ERRATA.md` / 本档）；JSON 自检 rc=0、样例 11、合法帧零旧 token 残留、red 40 条；**未宣称任何 R9 任务闭合**。
