# host/（子进程侧，utilityProcess 内运行，纯 Node）

- `watcherHost.ts`：薄入口（G-2 真身，55 行 ≤100 自限，静态断言钉死）——parentPort 解析 + 装配委托 + main() 守卫自跑。
- `hostRuntime.ts`：运行时真身（G-2）——协议分发（主→子六型 + ack）、心跳（2s，seq/rss/watchedRoots/lastFrameSeq 对账面）、frame-batch 出口、shutdown 优雅退出（graceMs 兜底）、fault-report 通道、parentPort close 自退、Electron MessageEvent {data,ports} 剥壳（探针红证据修复）。
- `engine/engineAdapter.ts`：I1 接口（含 getWatchedRoots 对账面）；`stubEngine.ts`：G-2 占位引擎（探针档位）；`backendPin.ts`：`backend:'windows'` 钉死单点（增强B N-10）。真引擎三实现 G-3a 落地。
- pipeline/（fileViewGuard / interestRevalidator / frameEmitter）G-3a 搬迁落地。
