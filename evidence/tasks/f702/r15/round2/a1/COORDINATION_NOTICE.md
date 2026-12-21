# 协同通告锚点 · A-1 共享核启动（R15 round2）

> 按 `cross-branch-coordination` 纪律落「协同锚点」（轻量、异步）。**未取得 ack 前不启动共享面**。
> 发起：F702 面-A · 0-01 执行中层。时间：2026-11-25。涉争面：eureka 共享核（4096/4097/23336）+ 桥（8770/8779）。

## 请求

- **动作**：启动 eureka 共享核 + 桥（当前 **DOWN**，属 START 非 restart），用于 A-1 机测（核发 `session.terminal` ↔ live 送达端到端证据）。
- **影响面**：启动后该核/桥成为他路可 attach 的共享面；他路若在跑将看到新会话面。
- **我方承诺**：记录 owner 前后一致；只按自起 PID 树清理（禁按名）；不写 `public/`；不碰 Cherry 23333；窗口结束即清。
- **需他路/人类**：显式 ack「本窗口无他路依赖 eureka 共享核」+ 避让窗口；或指示改走隔离栈（O-B）。

## 当前证据

- 端口实测：4096/4097/23336/8770/8779 无监听；仅 23333（Cherry PID 10524）。
- 活跃代理进程：opencode.exe ×2（非 eureka serve 核）。
- truth DB：`opencode-dev.db` 无 `session.terminal` 类型 ⇒ 246 基线在 eureka 核 DB（核未起 ⇒ 不存在）。
- 详见 `runtime_verify.md`。

## 状态

- **`BLOCKED(coordination_unconfirmed)`** —— 未启动、未重启、未起实例。待 ack 或人类指示 O-A/O-B/O-C。
