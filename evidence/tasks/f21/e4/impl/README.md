# F21 E4 实施证据索引（impl/）

> 任务：F21 支线 E4（多开按钮 · E60 产品内入口，批P2）。变更档 = `.trae/documents/20261005_模块0_E4多开产品内入口.md`。
> 日期：2026-10-05。纪律：popper-sword-coding（红先证两跑 / 器械自检 / mock spawn 不真拉进程）。

## 红先证两跑（红先证全案强制）

| 跑 | 文件 | 结果 | 归因 |
|---|---|---|---|
| RED #1（实现前） | `red_main.txt` | exit=1，`Cannot find module '../EurekaInstanceLauncher'` | 产品服务模块缺席（无 IPC 面） |
| RED #1（实现前） | `red_ui.txt` | exit=1，`Failed to resolve import "../SpawnInstanceButton"` | 按钮组件缺席（无入口） |
| RED #2（反事实判据） | `red_counterfactual.txt` | 6/6 用例 `AssertionError`（R1 offset=0 / R2 避占 / R3 flag 错拼 / R4 env 缺席 / R5 桥偏移 / R6 self-iteration 不抛） | 判据非恒真（区分力证明；临时文件跑毕即删） |
| GREEN（终态） | `green_main.txt` | 22/22 passed（exit=0） | — |
| GREEN（终态） | `green_ui.txt` | 6/6 passed（真实 Chromium；exit=0） | — |

## 回归

`regression.txt`：shared 套件 ✓ · main 邻近切片（e34PortFallback + configTiming）✓ · typecheck:node ✓ ·
typecheck:web **仅剩 1 条外部错**：`idePanelHost.ts:54 'MarkdownPreview' does not exist in type 'IdePanelHostDeps'`
—— **E1 并行支线在写状态**（其模块8 dist 未重建；本批禁触 idePanelHost.ts / 禁重建 dist），非本批文件面，已上报主线程。

## spawn 命令最终形状

```
python start_dev.py --no-kill
  cwd   = <工程根>（getProjectRoot()，env EUREKA_PROJECT_ROOT 优先）
  env   = {...process.env（继承）
          - EUREKA_SELF_ITERATION（删除——防父实例自迭代模式泄漏）
          - EUREKA_INSTANCE_TAG（删除——tag 由编排层按新 offset 重推）
          + EUREKA_SPECTRUM_OFFSET=<N>（N∈{100,200,…,2000}，永非 0）
          + EUREKA_PROJECT_ROOT=<工程根>}
  opts  = { windowsHide: true, detached: true, stdio: 'ignore' } + unref()
          （独立生命周期：关本实例不杀兄弟实例；句柄留存 Map + exit/error 落日志）
```

flag 实读契约：`--no-kill` = `start_dev.py:325`（`action='store_true'`，端口被占 fail-loud 退出不清场）；
`--self-iteration` = `:328`（E5 参数位）。E5 复用接口形状：
`spawnInstance({ mode: 'regular' | 'self-iteration' })`——self-iteration 本期 typed error
`EUREKA_SPAWN_MODE_NOT_IMPLEMENTED`（EurekaInstanceLauncher.ts:279 起，分支位在 assertModeImplemented）。

## offset 选取算法（一句话）

单次 netstat LISTEN 快照（`parseNetstatListeningPorts`，语义对齐 portSpectrum.listeningPorts）上，
取候选 N∈{100,200,…,2000} 中使 vite/cdp/api/kernel = base+N **四口全空闲**的最小 N；
四口谱基址唯一真相源 = `PORT_SPECTRUM.services`；全占 fail-loud（`EUREKA_SPAWN_NO_FREE_OFFSET`）；
**永非 0**（候选从 100 起 + 结果显式校验双保险——0 档清场面含 23333 红线）。

## 改动文件清单（file:line）

新增：
- `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts`（379 行；类 :214；spawnInstance :279；IPC :334）
- `cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts`（375 行，22 用例）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SpawnInstanceButton.tsx`（158 行）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21e4.test.tsx`（172 行，6 用例）

触点（最小追加式）：
- `packages/shared/IpcChannel.ts:441-443`（+3 枚举）
- `src/main/ipc.ts:58`（import）+ `:1085`（registerIpcHandlers）
- `src/preload/index.ts:24-30`（type-only 导入）+ `:960-980`（eurekaInstance 命名空间）
- `src/renderer/src/pages/agents/AgentNavbar.tsx:19`（import）+ `:96-97`（挂载，UpdateAppButton 后）
- `vitest.config.ts:166-167`（renderer-browser include +1，F18 同款先例）

## 零副作用声明

全程未真 spawn 任何进程（测试 DI mock spawnChild；23333/在跑 dev 实例未触碰；
`public/**` 零触碰；模块8 dist 未重建；F18/F19/F20 在写文件未触）。
