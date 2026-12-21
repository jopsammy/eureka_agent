# FC9 证据（B1 · 取消无副作用）

## 结论

- 通道 A 单测：**GREEN**（7 passed）。
- 三值：**未闭合**（通道 B 真实注入取消后的进程/端口/窗口快照 diff 未做；B2/A2 尚未接线）。

## 判据映射

- FC9：选「取消」或关闭确认框 → 不隐藏、不退出、进程无变化。
- 单测断言：`applyEurekaExitChoice('cancel', { hide, quit })` 后 `hide` / `quit` 均未被调用；`confirmEurekaExit` 收到 `cancelId` 时返回 `cancel`。
- 设计约束：确认前不执行任何 kill/hide；B1 的 WindowService eureka 分支先 `event.preventDefault()` 再弹确认。

## 红先证（两跑制）

- RED：反事实断言「取消后应隐藏（hide spy 被调用 1 次）」→ 实得 0 次，`AssertionError`，rc=1（`RED.log`）。
- GREEN：正向断言「取消不触发 hide/quit」→ 通过，rc=0（`GREEN.log`）。
- 最终测试文件仅保留 GREEN 断言。

## 边界

- FC9 的进程/端口/窗口级证据属通道 B，须在 B2(hide)/A2(tray) 接线后以真实注入取证；本单测只证明确认层 cancel 分支无副作用。
