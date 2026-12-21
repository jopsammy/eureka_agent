# H2 / B5-G20 completion settle — 叶闭合摘要（refine）

verdict: 待独立复核（不自宣全局闭合）

## 最终 isTurnComplete 逻辑（仅该方法体）
1. session-id 守卫（不变）。
2. 合成早投影判别：`syntheticProjection = (session.idle && legacy===true) || (session.status && canonical===true)`。
3. `!syntheticProjection && mirrorTerminalEventOf(event) !== null` ⇒ true（durable 终止立即 settle）。
4. step.ended（finish≠tool-calls） / step.failed（不变）。
5. session.status：`canonical===true` ⇒ false（不据此 settle）；否则 `status==='idle'||'terminal'` ⇒ true，`state==='terminal'` ⇒ true。
仅改 cherry-studio-v1.9/.../EurekaAgentService.ts 的 `isTurnComplete`。

## 红先证（refine，两跑制）
- RED（上一版代码跑新断言）：2 失败 — `expected true to be false`（native legacy idle / canonical native status 仍被旧代码判 settle）。
  见 red_refine.log。
- GREEN：13/13（durable compat idle / data.terminal / session.terminal ⇒ true；legacy idle / canonical status ⇒ false；非 canonical status / step.ended/failed 回归全绿）。见 green_refine.log。

## 回归
- r15MirrorTerminal + d10SettledReconcile + b5g20Settle + r15NativeTerminal：4 files / 30 tests 全绿。见 regression_refine.log。
- terminalFrame.test.ts KB-2b 为既有失败（baseline 同失败，见 terminalFrame_baseline.log），与本改动无关，不在本 refine 回归集内。

## 残差 / 风险
- 若 durable compat idle（无 legacy）仍先于文本到达，则本判据不覆盖——须 live 再判（lead 复盘已证 durable compat 在文本之后）。
- 未提交 git；未起 dev；未碰共享核/桥。
