# WP1a 运行面修复报告：首启 apiKey 分叉 + provider seed 未落 store

- 日期：2026-12-02
- 角色：实现叶（P0 运行面修复）
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）；未派下级（task_id = 未派）
- 约束遵守：未写 current-note；未起停 dev/核/桥；未打印/落盘任何 API key 明文；仅改授权 Y 组文件

## 1. 改动文件清单

| 文件 | 改动要点 |
|---|---|
| `cherry-studio-v1.9/src/main/apiServer/config.ts` | 新增 `_fallbackFromDefaults`；谱内首启播种在「fallback 来自生成缺省（无磁盘缓存）」时采纳 store 已持久化 key；有缓存时缓存仍权威 |
| `cherry-studio-v1.9/src/renderer/src/services/ConfigSeedService.ts` | 新增 `reconcileApiServerConfig`（主进程权威→store 对账）、`isSeedReflectedInLlm`（seed 应用回读） |
| `cherry-studio-v1.9/src/renderer/src/init.ts` | rehydrate 后执行 apiServer 对账；seed 应用后回读+幂等再应用+立即 `persistor.flush()`；日志仅计数/布尔 |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useAgentClient.ts` | 优先使用模块级主进程权威 key；未命中时经既有 `apiServer.getStatus` 拉取并重建 client |
| `src/main/apiServer/__tests__/configKeyReconcile.test.ts`（新） | 主进程权威 key 收敛用例 |
| `src/renderer/src/store/__tests__/apiServerKey.reconcile.test.ts`（新） | renderer 对账用例（6） |
| `src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts`（改） | 追加 seed 回读/幂等恢复用例（4） |

未新增 IPC/preload 通道（复用既有 `ApiServer_GetStatus`，其已返回含 apiKey 的 config）。

## 2. 关键 diff（摘要）

- `main/apiServer/config.ts`（谱内首启播种）：
```ts
const persistedKey = serverSettings?.apiKey?.trim() ? serverSettings.apiKey : ''
const seededApiKey =
  this._fallbackFromDefaults && persistedKey
    ? persistedKey
    : (this._config?.apiKey ?? (persistedKey || this.generateApiKey()))
```
- `renderer/services/ConfigSeedService.ts`（对账，节选）：
```ts
const keyDiff = current.apiKey !== authority.apiKey
const enabledDiff = current.enabled !== !!authority.enabled
const portDiff = typeof authority.port === 'number' && current.port !== authority.port
if (keyDiff) { store.dispatch(setApiServerApiKey(authority.apiKey)); applied.push('apiKey') }
if (enabledDiff) { store.dispatch(setApiServerEnabled(!!authority.enabled)); applied.push('enabled') }
// E34：稳态只差 port（运行时顺延）不写穿；仅首启分叉（key/enabled 同差）才收敛 port
if (portDiff && (keyDiff || enabledDiff)) { store.dispatch(setApiServerPort(authority.port)); applied.push('port') }
```
- `renderer/init.ts`（seed 加固，节选）：
```ts
await waitForPersistBootstrapped()
if (!(await applySeedToStore(store, seed))) return
await new Promise((r) => setTimeout(r, 0))
if (!isSeedReflectedInLlm(store.getState().llm, seed)) await applySeedToStore(store, seed)
try { await persistor.flush() } catch {}
```

## 3. 设计要点

- **单一真相源 = 主进程 apiServer config**（服务端鉴权 `auth.ts` 读它）。renderer 仅对账回写，不回灌主进程。
- `useAgentClient` 在权威 key 解析前以 store 现值兜底（保持返回类型 `AgentApiClient` 不破调用方）；解析后 `useMemo` 重建 client。`init.ts` 对账成功即写模块级权威缓存，供后续挂载的 hook 直取。
- seed：应用 → 回读 → 幂等再应用 → `flush`；仅记 `provider_count/default_model_present/credential_present`，不打印 key。

## 4. RED → GREEN 证据（均落在本目录）

拉起方式：`python test_reports/ui_trial_20261202/wp1a/run_vitest.py <label> <project> <files...>`（python → pnpm.cmd → vitest，单次硬上限 300s）。

| 阶段 | 命令（project / 文件） | 结果 |
|---|---|---|
| RED main | `main` / `src/main/apiServer/__tests__/configKeyReconcile.test.ts` | exit=1：`expected 'cs-sk-REDACTED' to be 'cs-sk-REDACTED'`（1 failed / 1 passed）→ `vitest_RED_main.txt` |
| GREEN main | 同上 | exit=0：2 passed → `vitest_GREEN_main.txt` |
| RED renderer | `renderer` / `apiServerKey.reconcile.test.ts` + `ConfigSeedService.f21r4b.test.ts` | exit=1：`reconcileApiServerConfig is not a function`（模块缺席）→ `vitest_RED_renderer.txt` |
| GREEN renderer | 同上 | exit=0：2 files / 16 tests passed → `vitest_GREEN_renderer.txt` |

RED 手法：主进程用例临时回退 `seededApiKey` 单行至原实现；renderer 用例临时截去新增导出（恢复自 `impl_backup/`，已校验 `config.ts` / `ConfigSeedService.ts` 与 GREEN 版本哈希一致）。

## 5. 类型检查

- `pnpm run typecheck:web` / `typecheck:node` 均 exit=2，但**改动文件零新增错误**；剩余错误均为既有无关文件（`src/main/services/idepanel/traceAggregator.ts:308`、`SemGuiEurekaMigrationDialog.f702.test.tsx`、`SemGuiSidebar.f702.test.tsx`、`SemGuiInputbarTools.f702.test.tsx`）。见 `typecheck_web.txt` / `typecheck_node.txt`。

## 6. 残余 / 风险

1. **主进程改动需重启 dev 才生效**（config.ts 属主进程，热更不覆盖）。
2. **端口 E34 边界（推断）**：`getStatus` 返回的是运行时实际口。若首启发生端口顺延且 key/enabled 同时分叉，对账可能把顺延后的实际口写入 store（而非期望口）。正常首启（未顺延）端口=谱期望口，无此问题。
3. **useAgentClient 早窗口（推断）**：权威 key 解析完成前，极早挂载的 hook 可能以 store 旧 key 发起首轮请求（解析后 client 重建）；engage 为人类点击，通常晚于对账完成。
4. **seed 丢失去向**：已通过回读+flush 大幅缩小「reload 早于持久化」窗口；若进程在 flush 前崩溃且 seed 已被主进程删除，仍无法恢复（一次性读语义未改，避免额外落盘 key）。
5. **安全边界**：未新增 IPC；复用的 `ApiServer_GetStatus` 本就把 config（含 apiKey）返回给同机 renderer，apiKey 原本即在 renderer store/persist 中，未扩大暴露面。未新增 key 明文日志/文件。

## 7. 已证 vs 推断

- 已证：单测 RED/GREEN（上述 4 条命令与输出）；类型检查无新增错误；改动文件哈希与备份一致。
- 推断：§6.2 端口顺延边界、§6.3 早窗口、§6.4 reload 窗口——由代码路径与既有诊断推断，未在真实 dev 运行时复验（本叶禁起停 dev）。
