# N1 作用域取证（只读）

> 任务①。源：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.r15Negative.test.ts`（436 行）。本件只读判定，不改测试、不改代码。

## 一、逐字引文（N1 关键断言，L164–167）

```
164:     // 停止确认：busy 为 fast-fresh，不需要 fresh 回退
165:     const callsBeforeStop = router.calls
166:     await expect(mod.probeKernelBusyForStop('ses_n1')).resolves.toBe(true)
167:     expect(router.calls).toBe(callsBeforeStop)
```

N1 整体（L143–207）上下文要点：
- L151 seed busy（`probeKernelBusyNearRealTime` → 1 次核快照，L152 `router.calls==1`）。
- L155 run1 terminal → mirror 清 busy（L157）。
- L160 run2 `session.status(busy)` → mirror 重加 busy（L162）。
- **L166 直接调用 `probeKernelBusyForStop('ses_n1')`（无 state / 无 options）**；L167 断言 `router.calls` 未增。
- L169–188 另接 `ChildSessionCoordinator.stop`，其 `pollBusy: (sid) => probeKernelBusyForStop(sid)`（**同样默认签名**），`confirmIntervalMs:1, confirmAttempts:2`，断言 `polls===2`、`final.state==='unknown'`。

## 二、作用域判定

- L166 的 `probeKernelBusyForStop('ses_n1')` = **函数默认入口**（第 2 参缺省 ⇒ 新建 `createStopBusyProbeState()`，`busyPolls` 立即=1；无第 3 参 ⇒ `forceFreshFirstOnBusy=false`）。
- L167 断言该默认入口**不发起 fresh**（`router.calls` 不变）。原因链：`busyPolls=1 < STOP_FRESH_RECHECK_AFTER_BUSY_POLLS(=2)` ∧ 非 forceFirst ⇒ `mayRecheck=false` ⇒ 回显 mirror busy=true、零 HTTP。
- 因此 N1 约束的作用域是：**「以 `probeKernelBusyForStop` 默认签名、在 busy 等待语义的首拍上，不得发起 fresh（零 HTTP，回显 mirror busy）」**；测试自接的 coordinator 也用默认 `pollBusy`，同受此默认语义约束。

**N1 不是**「任何入口的任何 fresh 调用都禁止」——它钉的是**该函数的默认签名首拍语义**（以及测试自身默认 `pollBusy`）。不存在对“进入循环前的强制 fresh”的断言。

## 三、对“进入循环前的强制 fresh”（F4）是否触碰 N1

- **不触碰** ⇔ 强制 fresh 实现为**独立路径**（如 user-stop 请求入口 `stopGovernanceChild` 在 `coordinator.stop` 之前先发一次 fresh，把结果 seed 进循环），且**不修改 `probeKernelBusyForStop` 默认签名的首拍行为**，也不改变测试所用默认 `pollBusy` 的零 fresh 语义。
  - N1 的 L166 仍走默认入口=零 fresh → L167 通过；N1 的 coordinator 仍用默认 pollBusy → `polls=2/unknown` 通过。
- **会触碰** ⇔ 把强制 fresh 塞进 `probeKernelBusyForStop` 默认分支（如把首拍也默认 fresh），或改变 coordinator 通用 `pollBusy` 契约使 N1 的默认调用也 fresh。
- 复用证据：round2 的 **F1 已是 opt-in**（`forceFreshFirstOnBusy` 缺省 false，仅生产 `stopPollBusy` 传 true）；round2 回归 `REG_run1` 的 N1 self-check = `{polls:2, busyFetches:1}` ⇒ N1 默认入口仍零 fresh、未被触碰（`test_reports/f702/r15/round2/regression/REG_run1/`）。
- 附注（terminal 触发子情形）：N1 L155 确有 run1 terminal 事件；若 F4 触发器误用“terminal 事件到达即 fresh”，该 fresh 会发生在 L155（早于 L165 的 `callsBeforeStop`），**不破坏 L167**（L165–167 之间无新增调用）；但为语义清晰，建议 F4 主触发用 **user-stop 请求**（N1 不经过该入口，零交集）。

## 四、结论（一句话）

**N1 约束“默认 `probeKernelBusyForStop` 首拍零 fresh”，不约束“停课入循环前的独立强制 fresh”**；F4 只要做成独立入口（user-stop 触发、结果 seed 循环）即**不触碰 N1**。
