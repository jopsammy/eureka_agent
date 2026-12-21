# F21 R14 Lane E 报告：案2 工作态演出 + 案6 子会话运行标识（实现批）

> 体：general subagent · 2026-10-11 · 变更档 = `.trae/documents/20261011_模块8_R14E_工作态演出与运行标识.md`（s0401 判定 ALLOWED：工程交接锚点格式合规 + 其余免检通行区）
> 证据目录 = `test_reports/f21/r14/fe/`（全部脚本 + 红/绿/回归/live 原始输出留档）

## 实现摘要

**案2**：新增 `AgentWorkingIndicator`（呼吸三点 + 文案轮播 2.2s/条 + `data-agent-working` + `role=status aria-live=polite` + reduced-motion 固定第 1 条）；挂 `AgentSessionMessages.tsx` 槽（:770-784 区域内、ScrollContainer 首子位＝column-reverse 视觉底部待回复位）；条件全部派生自唯一状态机（`isTopicRunning` / `isActiveMessageStatus`；`displayMessages[0]` 为最新——倒序分页，防取错端）。**文案常量位置**：`pages/agents/components/AgentWorkingIndicator.tsx` `WORKING_PHRASES`（单一数组，注释「2026-10-11 已呈人类审定中——如需替换改此一处」；草案 8 条原样）。
**案6**：共享 `RunningPulse`（呼吸点 + 外环 animation-pulse + `data-subagent-running` + 降级静态点/「运行中」）四处接线：①左栏条目（新 hook `useRunningDelegatedSessions`，状态机投影 fail-closed + 订阅；无 childSessionId 回退块状态）②DelegationGroup 组头（running>0）③SubagentBlock writing 补机判锚（既有脉冲复核足够）④下钻头部（ReadOnlyBadge 旁 +「运行中」）。

## 红先证两跑（A 通道）

- 修前红：`red_prefix_core.txt`（4 件全红：缺模块 collect + 锚断言失败）、`red_prefix_agentchat.txt`（新例 1 failed × 基线 30 passed）。
- 修后绿：`green_final.txt` **5 件 48/48**，含 9 处内嵌反事实红锚（故意错断言捕获 AssertionError，日志留档）；`typecheck_web_r14e.txt` tsgo web exit=0。
- 回归：`regression_asmsg2.txt` 7 件 5 绿；`regression_rest.txt` 20 件 18 绿；4 处红均为既有/他 lane（f19e5 R2C ← R13D turnCoalesce 已用临时纯函数复算实证 `ATTR_OUT`；f21r14cStick ← Lane C 在飞；DrilldownE2E ×2 ← R13D 档；f18a5「8 比 16」← R11 档同签名 flaky），未处置、已登记。

## live（B 通道；dev 9333，源侧实证 vite 已供新码；观察器即拆、零进程操作）

- 案2（`live_work_indicator.json` + `live_kernel_parts.json`）：Enter 后 **锚现形 ~0.1s 级**（观察回调 328ms/loading 翻转 224ms）→ **空白全程在场**（本轮含发送前管线延迟：Enter→内核收到 +18.7s、回复文本 +21.5s）→ **首可见即撤（+23.8s）**、loading 落 +24.0s；锚命中>0/三点/role 器械自检全绿；基线无锚反事实红锚已捕获。
- 案6：委派组头 `total=10 running=0` 且全 DOM 锚=0；左栏会话页签 `items=10 / anchors=0`（静默零误报）；操作后页签/会话还原。

## 残余

- 案6①/④ 运行中实时窗口双态 live 未捕获（无在跑子会话，设计同判）——A 通道双态 + 静默零误报承载。
- 探针消息 1 条写入 `session_1791693966219_q40d5utdk`（L4 批豁免先例）。

## 改动清单

新：`AgentWorkingIndicator.tsx`、`components/RunningPulse.tsx`、`hooks/usePrefersReducedMotion.ts`、`hooks/agents/useRunningDelegatedSessions.ts`；改：`AgentSessionMessages.tsx`、`Sessions.tsx`、`DelegationGroup.tsx`、`SubagentBlock.tsx`、`AgentChat.tsx`、`vitest.config.ts`（4 测试登记）；测试：4 新套件 + AgentChat 追加 1 例。零 `public/`、零重启 dev、零重建 dist。
