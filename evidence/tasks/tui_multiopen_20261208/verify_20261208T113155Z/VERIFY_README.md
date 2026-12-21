# 独立验证叶 · TUI 按钮多开语义 — VERIFY 记录

verdict: PASS（代码级 / 通道 A + 对抗探针）；通道 B（真实 GUI live）= UNDECIDABLE（未跑，归未闭合）

## 独立复跑（通道 A）
- main: EurekaTuiLauncher.multi.test.ts + EurekaTuiLauncher.w41.test.ts → 12 passed / 1 skipped / 0 failed, RC=0（verify_main.txt）
- renderer-browser: SemGuiBrandLaunch.f702.test.tsx → 7 passed / 0 failed, RC=0（verify_renderer_counts.txt / verify_renderer.txt）

## 对抗性独立探针（自建 fake，非复用实现者写法；7/7 PASS, RC=0；verify_adversarial.txt）
① kill(unknown pid) → {killed:[]}，两会话存活、均可 input — PASS
② 同 pid 连续 kill 两次幂等：首次 [pid]，二次 []，不误杀他会话 — PASS
③ kill 过程中 close() 同步 emit closed（重入）→ pty 只 kill 1 次、closed 只 1 次、Map 无污染、他会话可 input — PASS
④ 会话1 窗口销毁后其 sender input 被忽略，会话2 正常 — PASS
⑤ PTY exit 后 input 被忽略、窗口仍可被 kill 关闭（exit 帧已送达=器械自检） — PASS
⑥ 三次 spawn = 三窗口三 PTY、零 focus、输出/输入按会话隔离不串流 — PASS
⑦ 按 pid 杀后重新 spawn = 全新会话（不复用/不复活） — PASS
注：探针源文件 `src/main/services/__tests__/__verifier_tmp__/verify_multiopen_adversarial.test.ts` 已按授权删除（DELETE_OK）。

## 静态核对（file:line）
- 单例 `current` 残留：0 命中（全文 grep `\bcurrent\b` 无结果）。
- `focus()` 复用分支：0 命中（产品文件无 `.focus(`）。
- 按名/裸杀：0 命中（无 process.kill/taskkill/killall/processName）。
- 多开：`sessions: Map` L251；`spawn()` L402-480 每次 `createWindowFn()`(L424) + `spawnPty()`(L429) + `sessions.set`(L474)，无复用分支。
- 路由：`findSessionBySender` L632-637；`onRendererInput` L640-649 与 `onRendererResize` L652-667 均 `event.sender` 匹配后写对应 pty。
- kill：L591-629 `filter(pid===undefined||s.pid===pid)`(L592)，先删 Map(L596-598) 再杀(L604-611) 再 close/destroy(L615-626)；ownPids 表 L249/L475/L548/L582/L613。
- teardown：L565-583 幂等守卫 `sessions.get(id)===session`(L566) + `ptyAlive`(L574)。
- before-quit：L711-719 一次性绑定，`kill()` 清全部自有。

## 授权边界（AE 行）
- 本任务实际修改（mtime 19:23-19:26）：EurekaTuiLauncher.ts / eurekaTuiLaunch.ts / __tests__/EurekaTuiLauncher.multi.test.ts / SemGuiBrandLaunch.f702.test.tsx + 变更档 → 全部命中 AE 允许集。
- AE 禁改面未被动：preload/index.ts (18:28:20，早于本任务)、LaunchTuiButton.tsx (12-01)、EurekaWindowRegistry.ts (12-04)、main/ipc.ts (18:28:11)、tuiTerminal/** (12-04/12-01) — 均未在 19:2x 改动。
- 同期他支线改动（textCallbacks / EurekaAgentService / AiSdkToChunkAdapter / MessageAgentTools / i18n）grep TUI-hits=0，与本任务 TUI 语义无涉。

## preload 兼容
- preload 未由本任务修改；`eureka-tui:{preview,spawn,kill,input,resize,data,exit}` 与主进程 EUREKA_TUI_CHANNELS 同值；spawn() 返回 {pid,bridgeUrl,surfaceOrigin,args} 与 EurekaTuiSpawnResult 一致；input(string)/resize({cols,rows})/kill({pid}) 签名匹配 → 兼容。

## typecheck:node
- RC=2，仅 2 条既有无关错误：blackbox/__tests__/export.test.ts(137,7)（mtime 12-04）、idepanel/idePanelIpc.ts(792,55)（mtime 12-05）→ 非本任务、既有。4 个 AE 改动文件零报错。（verify_typecheck_node.txt）

## 红先证复核
- 成立：red_main 的多开判别断言（:195 :209 :231）在旧单例语义下确实失败（sender 路由无写入 / closeCount 0 / 关窗后他会话 input 空）；red_renderer 的 `getByRole('button',{name:'新建 TUI'})` 因旧文案「拉起 TUI」失败 → 非恒真。
- 小瑕（非阻断）：multi.test #1 的 `expect(ptys.length).toBe(2)` 是预建数组长度、非判别性；但 r2.pid==222 与 focusCount==0 为有效判别断言，整体 RED 成立。
- 注意：red_main.txt 为末 50 行截断，首个失败块 [1/4] 未完整可见；可见 3 块已足以证明非恒真。

## 残余（三值）
- 未闭合：通道 B / MDLT live 未跑（adapter mdlt_gate=off，仅通道 A；summary 记 BLOCKED no_live_stack）——「真实 GUI 每点一次多开」未做端到端 live。
- 未闭合：当前无 dev Electron 实例实测，真实 BrowserWindow/webContents.id 唯一性与 close 同步/异步语义仅由假窗口覆盖。
- 风险（非缺陷）：cascadeNewWindow 取 sessions 首个窗口作偏移基准（非「上一个窗口」），级联偏移不严格叠放，不影响多开正确性。
- 风险（设计取舍）：kill(pid) 在 pty 已 exit 后不把 pid 计入 killed（窗口仍关闭），符合「只按自有 pid」边界。
- UNDECIDABLE：真实运行期「多窗口数据串流 / 关窗误杀」只在假窗口+单测层面观测；真实 GUI live 未发生。
