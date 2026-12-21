# client/（主进程侧接口形状占位——有意留空）

**状态（2026-09-11，G-4/G-5 后）**：本目录**仍为有意占位**，不含任何实现；这是设计裁决，不是未完成项。

- 主进程侧运行实体（I2 宿主外观 + 双形态 + 对账/镜像）按 v3 §一 与增强C §C2.8 **物理落在 cherry** `src/main/services/idepanel/watcher/client/`（八件：`watcherHost`(I2 接口 + `createWatcherHostFromEnv` 工厂) / `watcherHostClient` / `hostLifecycle` / `watchdog` / `frameReconciler` / `stateMirror` / `inProcessHost` / `utilityProcessHost`）。
- 模块9 侧无需对外导出 client 接口：cherry 经 `@watcher-host` 别名消费本模块 `dist/index.js` 的 **shared/ 纯逻辑投影**（协议编解码/常量/防抖/指纹/探针），host ↔ client 仅经 MessagePort（host_protocol 契约消息）。
- 若未来出现「必须由模块9 侧携带的主进程接口形状」，再在此落盘；在此之前**不得**为填充而填充（依赖方向纪律：本目录不得 import `../host/`）。
