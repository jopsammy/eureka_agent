# F21 R14 Lane C / 案4「自动跟随下拉」执行报告

> 2026-10-11 · general subagent（Lane C）· 变更档 `.trae/documents/20261011_模块8_R14C_自动跟随下拉.md`
> 证据：本目录（B 判读 `r14_fc_B_VERDICT.md`；A 终跑 `A_browser_final_20261011.txt`；live 原始档 `r14_fc_follow_probe_20261011_143308.json`）

**实现**：新 hook `useStickToBottom`（`renderer/src/hooks/`，RO+rAF 合并锚底；wheel 上滚/触摸向早/滚动条拖拽/未标记下降四路释放；程序性滚动 WeakMap 标记排除；恢复三条件=发送/remount/子会话流开启边沿，口径「直接到底」）。接线 `AgentSessionMessages.tsx` 仅滚动跟随区（替换 :681-699 长度锚底、扩展 :649-661/:737-740、:473-478 重置标程序性、prepend 补位标程序性；NarrowLayout 补可选 ref 透传；**:770-784 Lane E 槽未动**）。零 `public/`。

**A 通道（红先证两跑，renderer-browser）**：hook 单测 7 例（G1-G7：增长锚底/wheel 释放/程序性不误释放/兜底释放/滚动条带/恢复①/remount②）+ 接线集成 2 例（R2 SEND_MESSAGE、R3 子会话流边沿，含释放红对照）+ historyPaging 回归 5 例 = **14/14 全绿**（终跑 3 文件；rc=0）。红先证：每条判据均含反事实断言（期望 AssertionError）两跑。

**B 通道（live MDLT，基线实例，锁内 139.7s）**：器械自检 5 项全成立（recorder/1397 样本/无 reload/trusted wheel/核 needle n1=2）。判读（逐样本重算，`r14_fc_B_VERDICT.md`）：① 轮1 增长期跟随 dtb≤45.5px（100% ≤80）；② wheel-up 后 st 冻结 7.9s，内容再增 +190px 仍不追底（dtb→429.5）=**释放绿**；③ 再发送后 **62ms 直接回底**（dtb=0）；④ 轮2 持续增长窗因内核响应滞后未出现（n2 hits=0，非产品红）。

**边界处理**：l5 未闭合项②（:473-478 重置跳变）=最小处理（重置标程序性+刷内容活跃，防误释放），「丢已加载页/视口跳变」不并批（登记）；l5 未闭合项③ `loadingMap` 无生产者（磁盘实证）⇒ ③以「流开启边沿」同语义落地；l5 时序陷阱修复——挂载恢复不抢先写（首写 >50ms 的 F7 重试窗），防程序性复位被打成「近顶加载」假触发。

**残余/登记**：① 触摸未实测（实现为「手势致视口向更早即释放」，与 wheel 同构；字面口径待触屏验证）；② `MessageAnchorLine`/`ChatNavigation` 等跳转未标程序性（窗外交互后 160ms 抑制兜底）；③ 挂载窗 200ms 对极慢 F7 重试（>200ms）仍有理论竞态；④ 他路在飞期间基线 9333 被外部重挂载（run2/run3 取证留痕，建议主控重申锁纪律）；⑤ 发现 `AgentSessionMessages.f19e5` R2C 失败**与 R14C 无关**（hook 空转复现，疑 R13D/E 系在飞交互）；⑥ 为保真修复两处测试设施（historyPaging/集成档：`selectNewTopicLoading` mock 导出面补全、`setTimeoutTimer` mock 跨渲染稳定化——原 mock 每渲染新建函数致位置恢复 effect 重跑抹滚动）。

**改动清单**：`hooks/useStickToBottom.ts`（新）；`pages/agents/components/AgentSessionMessages.tsx`；`pages/home/Messages/NarrowLayout.tsx`（可选 ref）；`hooks/__tests__/useStickToBottom.f21r14c.test.tsx`（新）；`pages/agents/components/__tests__/AgentSessionMessages.f21r14cStick.test.tsx`（新）；`vitest.config.ts`（browser include +2 登记）；`pages/agents/components/__tests__/AgentSessionMessages.historyPaging.test.tsx`（mock 保真修复）。
