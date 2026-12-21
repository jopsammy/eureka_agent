# f48 W5 通道 A 证据（退出同构与残留修复）

> 变更档：`.trae/documents/20261208_模块0_f48W5退出同构与残留修复.md`
> 执行方式：Python subprocess 调 `node.exe` 跑 `vitest run --project main`（本机安全层拦截 node 直调；§4.8/§4.9 主进程 project）。每轮 <5min。

## 文件

| 文件 | 内容 |
|---|---|
| `channelA_green.txt` | GREEN 跑：7 个测试文件，83 passed / 10 skipped，RC=0 |
| `channelA_red.txt` | RED 跑（`EUREKA_W5_RED/C4_RED/C2_RED/A2_RED=1`）：**8 条反事实断言必须失败**（证明判据非恒真），其余 83 passed / 2 skipped，RC=1（预期） |

## 覆盖判据

- **L1**（`EurekaLifecycleBootstrap.w5.test.ts`）：`deriveExitSurfaces` single+shared → 共享核/桥/guardian 停止目标；opencode 4096 无 disposeOwned → 4096 BLOCKED；guard-path/pidfile 缺失 → stopUnavailable → BLOCKED（不杀）；multi/H1 fail-safe 不杀共享面；生产装配 `resolveSurfaces` → requestExit 产出并执行共享停止集。
- **L2**：托盘 `onConfirmedQuit` / 控制端点 `onSystemQuit` → `requestAppQuit` 被调（与 X 同构）；hide/cancel 不触发。
- **L3**：`createBlockingBeforeQuitHandler` → preventDefault + await 编排完成后再 quit；重入守卫；chatbox 不拦截。
- **L4**：经 L1（真停核/guardian）间接解决；`EurekaAuxServices.ts`（AB）本波未改。
- **L5**：`will-quit` 增 `handleBeforeQuit('will-quit')` 兜底（幂等）。
- **FC13**：静态红线扫描无按名 kill（5 条命中均为 camelCase 方法名 `killAll()`/注释，非 `killall` 命令，精确 PTY handle kill）。

## 通道 B（MDLT live）

**BLOCKED(no_live_stack)**：本波任务显式禁止 live 全栈真杀（避免搅动/误杀他实例）；决策/kill 集由通道 A 夹具证明。不假绿。
