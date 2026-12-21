# OOM 后自动 reload 二次崩溃面修复实施报告

- 叶角色：OOM 后自动 reload 二次崩溃面修复叶
- 时间：2026-12-18
- 变更档：`.trae/documents/20261218_模块0_GetHistory自激与OOM重载修复.md`
- 证据基线：`test_reports/incident_20261217_oom/verify_report.md` §3.2.4 / §6.3、`raw/source_excerpts.txt`
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero / lelouch，叶节点已加载执行）
- 约束遵守：未重启/终止任何进程；未写 current-note；未调 Homura；未改 public/**；未改实验仓；未 git commit；未改 renderer 文件；未构建 out。

## 一、改动清单

| 文件 | 类型 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/rendererCrashRecovery.ts` | 新增（纯决策/策略模块） | 零 electron / IO 依赖；导出 `decideRendererCrashRecovery`、输入/输出类型与默认常量 |
| `cherry-studio-v1.9/src/main/services/WindowService.ts` | 修改（render-process-gone 区段 + 必要 import/字段） | 接入纯函数决策；OOM 记录 + `dialog.showErrorBox` 提示 + 保留窗口/不 reload/不 exit；非 OOM 保持 reload/exit + 频率上限 |
| `cherry-studio-v1.9/src/main/services/__tests__/rendererCrashRecovery.test.ts` | 新增测试 | 17 用例：OOM 抑制、非 OOM 既有语义、连续崩溃窗口、缺省 reason 兼容、频率上限、纯函数确定性、WindowService 静态接缝 |

## 二、关键行

- `WindowService.ts:25` — `import { decideRendererCrashRecovery } from './rendererCrashRecovery'`
- `WindowService.ts:56-57` — `lastRendererProcessCrashTime` + 新增 `recentRendererReloadTimes: number[]`
- `WindowService.ts:166-208` — `setupMainWindowMonitor` `render-process-gone` handler：
  - `:168-177` 调 `decideRendererCrashRecovery` 并写回 `nextLastCrashMs` / `nextReloadTimestampsMs`
  - `:179-194` `action === 'notify_oom'`：`logger.error`（含完整 details JSON + ISO 时间 + reason/exitCode）+ try/catch `dialog.showErrorBox` + `return`（**不调用 `reload()`/`loadURL()`，不 `app.exit`**）
  - `:196-200` `action === 'reload'`：日志 + `mainWindow.webContents.reload()`
  - `:201-206` `action === 'exit'`：日志 + `app.exit(1)`
- `rendererCrashRecovery.ts` — 常量 `RAPID_CRASH_WINDOW_MS=60000`、`DEFAULT_MAX_RELOADS_PER_WINDOW=3`、`DEFAULT_RELOAD_WINDOW_MS=600000`；`decideRendererCrashRecovery` 全逻辑（reason 归一化 trim/lowercase；时间戳窗口裁剪不修改入参）。

## 三、决策语义（决策表）

输入：`{ reason, exitCode, nowMs, lastCrashMs, recentReloadTimestampsMs?, maxReloadsPerWindow?, reloadWindowMs? }`
输出：`{ action, decisionReason, shouldReload, shouldExit, shouldNotify, nextLastCrashMs, nextReloadTimestampsMs }`

| 条件（按序求值） | action | decisionReason | shouldReload / Exit / Notify | 状态更新 |
|---|---|---|---|---|
| `reason.trim().toLowerCase() === 'oom'` | `notify_oom` | `oom-auto-reload-suppressed` | `false / false / true` | `nextLastCrashMs=nowMs`；reload 时间戳按窗口裁剪、**不新增** |
| 非 OOM 且 `nowMs - lastCrashMs <= 60000`（含边界 60s） | `exit` | `rapid-crash-exit` | `false / true / false` | `nextLastCrashMs=nowMs`；不新增 reload 记录 |
| 非 OOM、>60s，但窗口内 reload 次数 `>= maxReloadsPerWindow` | `exit` | `reload-rate-limit` | `false / true / false` | `nextLastCrashMs=nowMs`；不新增 reload 记录 |
| 非 OOM、>60s、窗口内未超上限（含缺省/未知 reason） | `reload` | `auto-reload` | `true / false / false` | `nextLastCrashMs=nowMs`；`nextReloadTimestampsMs=[...窗口内历史, nowMs]` |

补充口径：
- 滚动窗口裁剪：保留 `ts > nowMs - reloadWindowMs && ts <= nowMs` 的有限数字时间戳。
- `maxReloadsPerWindow` 非法（<1/非有限/缺省）回落默认 3；`reloadWindowMs` 非法回落默认 600000ms。
- 缺省/未知 reason 按非 OOM 兼容处理（与旧行为一致：>60s reload / ≤60s exit）。
- OOM 判定只看 `reason`（大小写/空白归一化），`exitCode` 仅用于日志与提示文案。
- WindowService 侧仅主窗口挂点（`setupMainWindowMonitor`）覆盖；窗口保留失败态，未销毁/未重建。

## 四、红先证 → 绿证据

### RED（改前基线：`rendererCrashRecovery.ts` 暂为旧 WindowService 语义等价实现——任意 reason 仅看 60s 窗口，OOM 也 reload）

- 命令：`D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project main src/main/services/__tests__/rendererCrashRecovery.test.ts`（cwd `cherry-studio-v1.9`）
- 原始数字：`Tests` 共 17：**9 passed / 8 failed**；`EXIT_CODE = 1`
- 失败面（反事实证明判据能红）：
  - OOM 组 4 例全红：旧语义返回 `reload`/`exit` 而非 `notify_oom`；OOM 被 reload 的反事实复现成功；timestamps 未裁剪。
  - 频率上限组 3 例红：超限仍 `reload`（期望 `exit` / `reload-rate-limit`）；窗口外旧记录未裁剪。
  - WindowService 静态接缝 1 例红：尚无 `decideRendererCrashRecovery` 接入，且仍存在旧 `currentTime - lastCrashTime > 60 * 1000` 分支。
  - 非 OOM 既有语义 7 例通过（证明旧语义与新语义在非 OOM 基线一致，变因隔离于 OOM/频控）。

### GREEN（修复实现后）

- 命令同上。
- 原始数字：`Test Files 1 passed (1)`；`Tests 17 passed (17)`；`Duration 791ms (transform 56ms, setup 41ms, collect 27ms, tests 6ms, environment 0ms, prepare 145ms)`；`EXIT_CODE = 0`

### 既有受直接影响测试回归

- 命令：`... exec vitest run --project main src/main/__tests__/transitiveElectronMockGuard.test.ts src/main/services/__tests__/EurekaExitConfirmService.test.ts`
- 原始数字：`Test Files 2 passed (2)`；`Tests 9 passed (9)`（EurekaExitConfirmService 7 + transitiveElectronMockGuard 2）；`Duration 1.93s`；`EXIT_CODE = 0`

## 五、残余（未闭合项）

1. 未做真实 Electron 事件注入（`render-process-gone reason=oom`）的通道 B 活测；`dialog.showErrorBox` 为原生同步框，真实低内存环境行为未在本次叶范围验证（需后续活测/独立复核）。
2. WindowService 侧频率上限使用默认配置（3 次 / 10 分钟），未暴露 env/配置项；纯函数已支持 `maxReloadsPerWindow` / `reloadWindowMs` 参数覆盖。
3. 重复 OOM 每次都会再次 `notify_oom` 弹框（无 OOM 提示节流）；窗口保留失败态，用户需释放内存后手动重启 Eureka（手动 reload 入口未新增）。
4. 仅覆盖 `setupMainWindowMonitor` 的主窗口；`miniWindow` 无 `render-process-gone` 处理器（既有状态，未扩大写面）。
5. 静态接缝测试依赖 WindowService 源码文本匹配（无运行期副作用，但重构文案时需同步更新）；未运行全量 main 套件 / typecheck / 构建 out（任务范围未要求且本轮不构建 out）。
6. `exitCode`/`reason` 的日志与错误框文案为英中双语硬编码，未接入 i18n key。
7. 23:52 main `0x80000003 @ electron.exe+0x2221a12` 精确 CHECK 仍因缺 PDB 不可判定（沿用复核报告口径，非本叶闭合项）。
