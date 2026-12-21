# f27 WP-D（B1/IS1）证据：终止 + 上级留言（动作 hook + 薄 IPC + preload）

> **锚位**：S5 支线 f27 工作包 D → 证据落点（topology §八 WP-D 行 / spec §六 输出契约 4 / checklist §二 WP-D 行）。
> **契约**：C3（2026-10-17 主线程冻结，逐字为准）。终止载荷 `{sessionId, scope}` **+ actorSessionId（偏差登记，见下）**；留言载荷 `{parentSessionId, text, actorSessionId}`。
> **变更档**：[.trae/documents/20261017_模块0_f27WP-D终止与上级留言.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_f27WP-D终止与上级留言.md)
> **判据**：F3（终止：node/subtree 域、终态不可逆）/ F4（留言二态：空留言照常终止 / 有留言父会话收到）。

## 一、产物清单（本 WP 写面）

| 层 | 文件 | 状态 |
|---|---|---|
| hook | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | 新建（C3 冻结签名） |
| 主进程动作段 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（f27 WP-D 段，紧随 `stopGovernanceChild`） | 既有文件段追加（`terminateClusterNode` / `sendClusterParentMessage` / `assertClusterMessageAuthorized`） |
| 渠道段 | `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` | 既有文件段追加（2 channel：`agent-session-stream:cluster-terminate` / `…:cluster-send-parent-message`） |
| preload 段 | `cherry-studio-v1.9/src/preload/index.ts`（`agentSessionStream` 内） | 既有文件段追加（`clusterTerminateNode` / `clusterSendParentMessage`） |
| 测试①（动作段） | `…/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts` | 新建（16 用例） |
| 测试②（渠道段） | `…/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts` | 新建（5 用例） |
| 测试③（hook） | `…/pages/agents/hooks/__tests__/useClusterTreeActions.test.tsx` | 新建（9 用例，renderer-browser） |
| 测试④（preload 透传，追加） | `…/services/__tests__/preloadActorForward.test.ts`（f27 追加 describe） | 既有文件段追加（2 用例：通道字面 + 载荷钉死） |
| 测试登记 | `cherry-studio-v1.9/vitest.config.ts` | renderer-browser include 追加入口 |
| 改前快照 | `snapshots/pre/`（4 既有文件原文 + `MANIFEST.md` SHA256） | 新建 |

## 二、红先证（两跑制）+ 证据

**Run1 RED（实现前，测试先行）**：
- `run1_red_main.log`：**22 failed / 0 passed**（exit=1；失败因 `terminateClusterNode is not a function` / 新 channel `handler is not a function`——真实行为红，非类型刺激）。
- `run1_red_browser.log`：**collect 级红**（`Failed to resolve import "../useClusterTreeActions"`——模块不存在）。

**Run2 GREEN（实现后）**：
- `run2_green_main.log`：**2 files / 22 passed**（exit=0）。
- `run2_green_browser.log`：**1 file / 9 passed**（exit=0，真实 Chromium）。
- `run5_green_preload.log`：**1 file / 6 passed**（含 f27 新增 2）。

**Run3 RED 反事实子集（实现后单独跑，证明判据非恒真）**：
- `run3_red_counterfactual_main.log`：**4 passed | 18 skipped**（`--testNamePattern RED`）。
- `run3_red_counterfactual_browser.log`：**1 passed | 8 skipped**。

反事实断言形态 = 故意断言错的期望（如「投到被终止节点自身核 id」「空留言也投递」「缺 actor 未随行」），期望 `AssertionError` 并 `toThrow` 捕获——正反两跑都成立方判「判据有区分力」。

## 三、器械自检（观测动作发生性断言，§4.13）

| 案 | 自检断言 | 证据 |
|---|---|---|
| 终止 node 域 | 协调器 `stop` 确证被调用且目标 = `kern_d2`（观测动作发生） | `run2_green_main`「F3-α」 |
| 终止 subtree 域 | 停止动作 ≥2 次且含自身 `kern_d1` + 后代 `kern_d2`（级联真发生） | `run2_green_main`「F3-β」 |
| 越权（终止/留言） | 拒绝发生在动作前：`stop`/`fetch` **零调用**（非「动作后报错」） | 「越权 α/δ」 |
| 留言投递 | `fetch` 恰一次且 URL = `/api/session/kern_d1/prompt`（POST 真发生） | 「F4-α」 |
| 空留言 | 观测为「无投递动作」成立：`fetch` 零调用 | 「F4-γ」 |
| 渠道注册 | 两 channel handler `typeof === 'function'`（命中数 > 0） | `run2_green_main`「渠道注册（自检）」 |
| preload 透传 | `invoke` 被调且通道字面命中 | `run5_green_preload` |
| hook IPC | mock 命中计数恰一次 + 参数逐字段 | `run2_green_browser` |

## 四、复算命令（Python subprocess 调 node.exe；内建 240s deadline + 无窗旗标）

```powershell
python test_reports/f27/wp-d/run_vitest.py run2_green_main main "src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts" "src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts"
python test_reports/f27/wp-d/run_vitest.py run2_green_browser browser "src/renderer/src/pages/agents/hooks/__tests__/useClusterTreeActions.test.tsx"
python test_reports/f27/wp-d/run_vitest.py run3_red_counterfactual_main main "src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts" "src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts" --testNamePattern "RED"
python test_reports/f27/wp-d/run_vitest.py run4_regression_main main "src/main/services/agents/services"
python test_reports/f27/wp-d/run_typecheck.py web web   # / node node
```

## 五、回归与附加校验

- `run4_regression_main.log`：`src/main/services/agents/services` 全族 = **66 files / 657 passed**（exit=0；含 f27 新增 3 文件 + preload 追加 2 用例）。
- `typecheck_web.log` / `typecheck_node.log`：**exit=0**（node 首跑红 TS2322——测试内 spy 类型标注，已修：`createStopSpy` 类型载体；修复后复跑绿）。
- 范围外 lint（scoped oxlint）：hook 两文件 **0 warnings / 0 errors**；主进程两测试文件余 1 条 `consistent-type-imports`（`type Mod = typeof import(...)`）——**与 harness 模板 `EurekaAgentService.actorGate.test.ts` 逐字同款既有模式**（scoped 复跑 actorGate 同报），非本批新引入。

## 六、偏差与判定登记（回报主线程）

1. **终止载荷 + `actorSessionId`**：冻结文本 `{sessionId, scope}` 之上补 actor——§5.5 闸门入场字段（同批冻结的留言载荷即含该字段；既有 interrupt 通道同款 `{sessionId, actorSessionId}`）。省略将使已登记目标的终止恒 MISSING_ACTOR（F3 不可达）。**待主线程确认或裁定收紧**。
2. **§4.12 IPC 契约判定结论（须主线程处置）**：本组 IPC 载荷为 eureka 独有接口载荷契约，严格按 §4.12 字面其权威定义应落 `public/schema/`（走 s0601）。**本批按 F20 D2-main 先例（2026-10-12「D2(a) 零 s0601 契约核查」+ GN-004 警示放行）就地实现 + 变更档登记**；f27 未写 `public/`、未绕过。**请主线程裁定**：a) 维持就地（与 `agent-session-stream:*` 命名空间既有先例一致）；b) 或立 s0601 将本组载荷 schema 化。
3. **通道常量就地定义**：两 channel 字符串在 `sessionStreamIpc.ts` / `preload/index.ts` 两侧同字面（`packages/shared/IpcChannel.ts` 不在本批写面）——已由 `preloadActorForward.test.ts` f27 组钉死防漂移；如需集中登记 = 追 1 行 enum + 机械替换（同 D2-main 残余口径）。
4. **留言提示词不带 `agent`**：`POST /api/session/:sid/prompt` 仅 `{prompt:{text}}`——parent 可能为子会话（其代理由会话自身承载）；刻意区别于 `sendKernelPrompt` 的主会话 `'eureka'` 硬编码。**真栈行为由 WP-F 通道 B（MDLT：核侧可检索留言）验证**。
5. **`sendParentMessage(id)` 解读**：id = 上级（父）会话 id（载荷键 `parentSessionId` 逐字）；调用方从 C1 VM `parentId` 解析（I6：不投被终止节点自身）。已写入 hook JSDoc 供 WP-B 消费。
6. **根节点终止语义**：根（=演员自身）点击终止按 §5.5 严格祖先被拒（fail-loud，同「d2 控制 d2 ⇒ FORBIDDEN」既有先例）；主会话停止全停走既有输入栏通路。
7. **GREEN 未覆盖项（如期归 WP-F）**：真栈留言落会话（核侧 grep）、终态帧渲染效果、subtree 真实级联的时延——均属通道 B（MDLT）责任，本 WP 只承载通道 A。

## 七、未闭合项

- GN-004 T2/T3 审查未执行（subagent 不得自拉；由主线程调度）——本批状态 = 已完成（待审）。
- 上述 §六-1/2 为**待主线程裁定项**（不阻断 WP-D 通道 A 闭合；§六-2 为 F27 全局项）。
