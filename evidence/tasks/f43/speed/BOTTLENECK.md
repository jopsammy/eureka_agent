# f43 S0 启动瓶颈分析（只读分析 + 可执行优化方案）

> 作者：f43 S0 瓶颈分析叶（只读分析；**未改任何产品代码/契约**）
> 日期：2026-12-02
> 证据源：
> - W2 单次 phase 计时：`test_reports/f43/_runs/e2e_20261202g/01_test_f43_real_e2e.py/phase_elapsed.json`（total 31286ms）
> - W2 单次 E2E 判据：同目录 `stdout.log`（E0–E11 全 PASS；phase 顺序含 `renderer_interactive`）
> - 代码：`start_dev.py`、`cherry-studio-v1.9/src/{main,renderer,electron.vite.config.ts}`、`modules/模块0_核适配层/u0_bridge_standalone.py`
> - 历史提速留痕：`.trae/documents/20260920_模块0_dev构建层提速.md`、`..._dev启动F11深度优化.md`、`..._dev启动实测复核60s.md`

---

## 0. 先修正一处口径（否则 ROI 会算错）

W2 的「累计 ms」是**各 phase 的 `ok` 时间戳**，不是该 phase 的耗时。逐相对照 `phase_elapsed.json`：

| 段 | 累计(ok) | phase 自身耗时 | 差值归属 |
|---|---:|---:|---|
| config_seed | 31 | 0 | — |
| disk_gate | 3020 | **1** | **31→3019 的约 3.0s = baselines 自清理前台 join + 端口预检** |
| kernel | 3423 | 403 | — |
| bridge | 4441 | 1017 | — |
| dev_spawn | 4507 | 66 | — |
| vite | 10980 | 6473 | — |
| api | 15138 | 4158 | — |
| ports_ready | 15232 | ~5 | runtime_ports/hsg 各几十 ms |
| renderer_interactive | 31285 | **16053** | 最大头 |
| run(terminal) | 31286 | 1 | — |

**结论**：`disk_gate` 标签对应的 3.0s **不是磁盘统计**（`shutil.disk_usage`<10ms），而是 `config_seed.ok` 到 `disk_gate.started` 之间的 **baselines 自清理（前台 join，硬上限 2s）+ 端口预检**；`bridge≈4.4s / kernel≈3.4s` 也是累计位，实际自身耗时约 **1.0s / 0.4s**。下文按「自身耗时」排序 ROI。

**关键路径结构（决定 ROI）**：
```
t≈0 ── pre-dev ──▶ dev server 就绪 t≈11.0s ──▶ 渲染层模块图求值 t≈31.3s
       (disk/reclaim + kernel + bridge + main build)   (module-top)
```
API 约 t≈15.1s 就绪，早于 module-top；因此**总时长 ≈ dev_server_up(11.0s) + renderer_load(20.3s)**。
⇒ 减少「dev server 之前的任何耗时」与「renderer 模块加载耗时」都 **1:1 降总时长**；单独优化 api 只有在 renderer 被压到足够短后才成为新约束（当前更多是 CPU 争用）。

---

## 1. `renderer_interactive`（约 16.0s，最大头）

### 判据与轮询（file:line）
- 定义：`start_dev.py:2758` `module_top = threading.Event()`；由 `tee()` 监听 dev 进程 stdout，命中含 `module-top` 的行即 `set()`（`start_dev.py:2770-2771`）。
- 等待：`start_dev.py:5351-5368`，`module_top.wait(timeout=180)`（`start_dev.py:5353`）。**不是轮询**（阻塞 Event），无轮询间隔；180s 仅超时兜底。
- 发射点：`cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts:75-76`，在**模块求值期**打 `__bbLog('module-top')`。该模块经 `AgentNavbar.tsx:17` 静态导入，再经 `AgentPage.tsx:18-19` 静态导入 `AgentRouter`；`Router.tsx:14` 又静态 import `AgentPage`。

### 根因
1. **是真实渲染层加载耗时，不是检测粒度**：Event 由 stdout 行触发，无轮询惩罚。16s = 「dev server 就绪后，electron 加载首屏同步模块图 + Vite dev 按需转译 + 求值到 blackboxHost」的真实时间。
2. **探测信号绑在错误的页面上**：应用默认路由是 `/`（`Router.tsx:54` HomePage），但 `module-top` 埋在 **Agents 页**的 `AgentNavbar→blackboxHost`。为使它出现，首屏不得不把 **AgentPage 整条重链**（`AgentPage` 静态导入 `AgentChat`、`AgentNavbar`、`AgentSidePanel`…）一起转译求值——即使人类停在 HomePage。这是「首屏被迫加载非首屏页」的典型浪费。
3. **dev 按需转译无持久缓存**：历史实测已确认 rolldown-vite 7.3.0 无 dev transform 持久缓存（`20260920_模块0_dev启动F11深度优化.md` §第二章「替代方案（否决）」）；warmup 方案已 A/B 否决（`electron.vite.config.ts:236`，预热与 Electron 争 CPU 且窗口请求排队，反致 +10s）。
4. **首屏 eager 面过大**：`Router.tsx:1` `import '@renderer/databases'`、`App.tsx:1` 同样 eager；`App.tsx:17` `U6AwaitingGlobalMount`、`Router.tsx:10` `MadokaRuntime`、`init.ts:4-9` 的 Backup/Nutstore/StoreSync/WebTrace 均 eager 求值。
5. 后启动数据（`listSessions … total:2615, hydrated:20`、models/providers）**多数发生在 module-top 之后或主进程并发侧**，不是这 16s 的主体（见 §2）。

### 可优化动作
| # | 动作 | file:line | 保守节省 | 乐观节省 | 风险 |
|---|---|---|---:|---:|---|
| R1 | **AgentPage 改 `React.lazy`**，把它移出首屏 eager 图 | `Router.tsx:14`（现同步） | 4s | 8-10s | 中：需同步改就绪判据（见 R2） |
| R2 | **把 `renderer_interactive` 探测改为「真实首屏可交互」信号**（HomePage 首帧/首个 paint 后打点），而非 Agents 页模块求值 | `blackboxHost.ts:76` / `start_dev.py:2770` | 配套 R1；单独做≈0 | 配套 R1 | 中-高：改判据必须红先证，禁止把「更早出现」当提速（见 §7） |
| R3 | 首屏 **defer 非关键 eager**：`@renderer/databases`、`MadokaRuntime`、`U6AwaitingGlobalMount`、`init.ts` 的 AutoSync/Nutstore/WebTrace 延后/空闲回调 | `App.tsx:1,17,56`；`Router.tsx:1,10`；`init.ts:4-9,73-77` | 1-2s | 3-4s | 低-中：需保证各自失败不影响首屏 |
| R4 | **preview 快速通道**（`electron-vite preview`，已构建产物；纯活测不改码场景） | `package.json:13` | 整链路 ~10-15s（换场景） | 同左 | 中：无 HMR，需数据隔离口径 |

> 说明：R1 单独做若**不改 R2**，`module-top` 会等 AgentPage 被懒加载后触发，指标反而变慢/不确定——所以 R1 必须与 R2 成对，且 R2 必须是**诚实的首屏可交互**信号。

---

## 2. Cherry 渲染层启动路径（首屏/路由/hydration/初始数据/models）

- 入口：`index.html:42-43` 先 `init.ts` 后 `entryPoint.tsx`；`init.ts:73-77` 同步启动 Keyv/AutoSync/StoreSync/WebTrace/ConfigSeed（AutoSync 内部 8s 定时，见 `init.ts:19-28`）。
- 首帧门：`App.tsx:56` `PersistGate loading={null}`——redux-persist rehydrate 完成前不渲染 Router；`PersistGate` 下才是 `TopViewContainer→Router`。
- 路由：`Router.tsx:49-70`；非首屏 10 页已 `lazyWithReload`（F11-A 已做），但 **HomePage / AgentPage 仍 eager**（`Router.tsx:14-15`）。
- 初始数据：主进程 `SessionService.listSessions` 首次调用触发 **workspace 目录 backfill**：`SessionService.ts:394-429`（每批 500、最多 40 批）→ `workspaceSessionDirectory.ts:431-468`（`COUNT(*)` + 分页）；目录命中后只 hydration 本页 20 条并 `attachSessionTools`（`SessionService.ts:501-509`，日志 `total:2615, hydrated:20`）。`attachSessionTools` 逐会话 `listMcpTools`（`SessionService.ts:364-388`）。
- 后启动：`useAgents.ts:50` 已加 `dedupingInterval: 60_000`（F11-B 已收敛 Agents listed 4→1）。

**可延后/并行/跳过**：
- **可延后（不进首屏阻塞）**：workspace 目录 backfill 可改为「首屏先回本地分页，backfill 后台跑」——`SessionService.ts:448` 的 `await backfillWorkspaceDirectoryOnce()` 是首屏 listSessions 的同步前缀，`total:2615` 的多批 upsert 可丢到后台。
- **可并行**：count(*) 与分页可合并为一次查询/缓存 total；`attachSessionTools` 可对列表页懒执行（点开再装）。
- **可跳过**：首屏若不需要完整目录，可先只读本地 DB 一页；models/providers 注册已是主进程既有并发路径，不需要阻塞首屏。
- **不可跳**：`PersistGate` 必须先完成 rehydrate（否则 REHYDRATE 覆盖 dispatch，`init.ts:43-46` 有明确纪律）。

> 注意：上述 `listSessions` 主要发生在 **module-top 之后/主进程并发**，对 16s 的 `renderer_interactive` 贡献有限；但对「人类体感完事」的 +30~+60s 后启动窗口有直接价值。

---

## 3. `vite`（约 6.5s）

`start_dev.py:5171` **直接**调 `node electron-vite.js dev`，**绕开 npm**，因此 `package.json:16` 的 `npm run generate:openapi && dotenv electron-vite dev` 里：
- **generate:openapi 不在 start_dev 路径上**（已在 `package.json:14` 有 mtime 缓存 `generate-openapi-spec.ts:220-241`；仅 `npm run dev` 才跑）。
- 6.5s ≈ **主进程 SSR 全量构建 ~4.5s**（`electron.vite.config.ts:72-91`；`sourcemap:false` 已在 `:86` 关掉，省过 2.9s；5600+ 模块 → 26MB 单文件）+ **renderer dev server 启动 ~2s**。
- `optimizeDeps` 的 renderer 预构建**不在这 6.5s**：发生在首屏首次请求时（即 §1 的 16s 内），`electron.vite.config.ts:204-235` 已 `include` 重型包。再扩大 include 会把成本从 16s 挪到 vite 段，通常不降总时长，甚至因与 electron 争 CPU 劣化（warmup 前车之鉴）。

**可缓存/预热/跳过**：
- 主进程构建：electron-vite 无持久化构建缓存；**唯一实质提速 = 「预构建 main + 自起 electron + 仅 Vite dev renderer」的 fast-dev 启动器**（见 §6），保守 3.5-4.5s，风险中-高（需保证 main 产物与源码一致，防 stale）。
- openapi：保持 start_dev 直连路径即 0 成本；若改回 npm 路径，mtime cache 已兜底。
- 依赖预构建缓存：`node_modules/.vite`（offset 实例为 `.vite-offset-N`）是持久缓存，**不应清**；预热方案已否决。

---

## 4. `api`（约 4.2s）

- `start_dev.py:5195-5197` `wait_api_ready` 等 API 实际口；轮询 0.5s（`start_dev.py:1319`），并每轮做 `_child_tree_pids`（psutil，`start_dev.py:3432`）+ `_listen_owner_pid`（`psutil.net_connections`，枚举全系统套接字，`start_dev.py:3449`）——**热路径开销偏高**，但主体不是它。
- 真正耗时在主进程：`src/main/index.ts:272` 先 `createMainWindow()`，`301` `await registerIpc()`，随后 `319-345` `runAsyncFunction`：`bootstrapBuiltinAgents()`（DB init + `MigrationService.runMigrations` + `DataMigrationService.runDataMigrations`，`DatabaseManager.ts:167-172`）→ `listAgents(limit:1)` → `apiServerService.start()`。DB 数据迁移 `data_0004_sessions_accessible_paths_backfill` 在**新 userData 首启**会重（历史日志 dev-230/233 见 +50s 后执行）；常规启动无 pending 迁移则快。
- `DatabaseManager` 初始化是串行单例（避免 SQLITE_BUSY），不能简单并发。

**可并行动作**：
- 把 `apiServerService.start()` 提前到 `createMainWindow()` 后、`registerIpc()` 之前（API 不依赖 IPC 注册）；`bootstrapBuiltinAgents` 与 API 启动可并行（API 首页请求容忍 agent 未就绪时短暂 empty）。保守 1-2s，但这 4.2s 当前**不在总时长关键路径**（15.1s < 31.3s），主要收益是减少与 renderer 的 CPU 争用。
- `registerIpc` 中非关键 handler（blackbox runtime、ide-panel wiring、scheduler restore）后移：`index.ts:347-364`。
- `wait_api_ready` 轮询降到 0.25s，并把 `_listen_owner_pid` 改为按端口缓存/仅在候选命中时查（`start_dev.py:1300-1315`）。

---

## 5. `kernel`（0.4s）/ `bridge`（1.0s）——复用已健康时仍耗时

### kernel
- `start_dev.py:4846` `ensure_prokaryon_kernel`；复用分支 `:2576-2594`：`port_listening` → `prokaryon_health_ok`（GET /healthz，`start_dev.py:2237`）→ `owner_fn(port)` = **`port_owner` 走 `netstat -ano` 子进程**（`start_dev.py:1021-1037`）→ 身份校验。之后 `ensure_kernel_guardian`（`:1750-1806`）再 probe guard record/pid。
- 403ms 主要是 **netstat 子进程 + 两次探测**，不是等超时。`port_owner` 是冷路径但被复用分支调用一次。
- 优化：复用分支改用 `_listen_owner_pid`（psutil，`start_dev.py:3449`）替代 netstat，省 ~0.2-0.3s；guard probe 与健康探测可合并为一次。低风险。

### bridge
- `start_dev.py:4939` `ensure_bridge_standalone` → `u0_bridge_standalone.launch_detached(wait_ready_s=6.0)`；已有活 guard 时 `:520-526` 直接 `already_running`（不等 6s）。随后 `:2744-2750` 再以 0.5s 轮询等 `/healthz`；后面 `probe_shared_bridge`（`:2670-2693`，`port_listening(2s)` + `bridge_health_info(5s)`）与 `bridge_health_ok`（`:5204`）又各探一次。
- 1.0s = **多次冗余健康探测 + 0.5s 轮询粒度**；冷起时可达数秒（直到 30s 上限）。
- 优化：让 `ensure_bridge_standalone` 返回的 health 载荷直接传给后续 attach/`bridge_health_ok`，**短路重复探测**；轮询粒度 0.5s→0.2s。低风险，省 ~0.3-0.5s。

---

## 6. `disk_gate`（标签 3.0s，实际是 reclaim + 端口预检）

- `start_dev.py:4798` `reclaim_userdata_baselines_on_start_async(...)`：后台线程执行，但**前台 join 上限 `BASELINES_FOREGROUND_CAP_S=2.0`**（`start_dev.py:954`）。这一行在 `disk_gate` 之前，故计入「config_seed→disk_gate」的 3s。
- `start_dev.py:4802` `preflight_ports_gate`：free 端口只做 `port_listening`（socket）；仅占用时才 `port_owner`（netstat）。正常空闲时 <100ms。
- `start_dev.py:4820-4834` 真正的 disk gate：`shutil.disk_usage`（`start_dev.py:822`），<10ms。
- 优化：
  1. **前台 join 上限 2.0s → 0（完全后台）** 或 0.2s。reclaim 本身 fail-open、`--protect-active`、`--deadline 20`，完全可后台；省保守 2s。**风险低**（需确认 spawn 前磁盘水位门仍独立生效，它确实独立：`evaluate_disk_gate` 不依赖 reclaim）。
  2. 端口预检对 free 端口不查 owner（已如此）；occupied 才查。无需更多。
- 注意：本 W2 run `disk_gate` 自身仅 1ms，说明这 3s 是**条件性**的（仅当存在待回收 baselines 时出现）；但默认 `EUREKA_RECLAIM_ON_START=1`，冷/多实例场景会稳定触发。

---

## 7. ROI 排序（按「对总时长的 1:1 影响 × 风险」）

| 排名 | 项 | 动作 | 保守/乐观节省 | 是否改产物/契约 | 风险 | 验证 |
|---|---|---|---:|---|---|---|
| 1 | renderer | R1 lazy AgentPage + R2 诚实首屏信号 + R3 defer eager | 5s / 10s | 否（仅启动路径/探测） | 中-高 | 同口径 phase 计时 + 首屏可交互人工/自动化红先证 |
| 2 | disk/reclaim | 前台 join 2.0s→0 | 2s / 2s | 否 | 低 | 冷/热各 ≥5 次，确认 spawn 前 disk gate 仍拒绝 |
| 3 | vite/main | fast-dev（prebuilt main + Vite dev renderer） | 3.5s / 4.5s | 否（新启动器，不动产物格式） | 中-高 | 源码变更时强制重建；stale 检测 |
| 4 | bridge/kernel | 探测去重 + psutil 替代 netstat | 0.5s / 0.8s | 否 | 低 | 复用/冷起两种工况计时 |
| 5 | api | API 启动前移 + 非关键 IPC 后移 | 0（关键路径）/ 1-2s（争用） | 否 | 中 | 与 renderer 同时计时，观察 module-top 是否提前 |
| 6 | preview 通道 | `electron-vite preview` 场景分流 | 换场景 ~10-15s | 是（启动形态） | 中 | 数据隔离 + 无 HMR 明示 |

**最优先做且不改变产物/契约**：第 2 名（reclaim 全后台）、第 4 名（探测去重）——低风险、纯启动路径，不触碰渲染/契约。
**收益最大但需成对实施**：第 1 名（R1+R2+R3 必须一起做，否则指标失真）。

---

## 8. 「极速启动」目标建议（供人类 V2 裁决参考）

> 定义：
> - **warm** = 复用已健康 kernel/bridge、同 userData、Vite deps 缓存命中、OS 文件缓存热。
> - **cold** = 新 userData（触发 data 迁移）/ 清 Vite deps 缓存 / main 全量重建。
> 口径 = `scripts/measure_startup.py` 同法（`start_dev` 起 → `renderer_interactive ok`，经 `test_entry_adapter.py` 取证），n≥21，p50/p95。

| 档 | 改动范围 | warm p50 | warm p95 | cold p50 | cold p95 |
|---|---|---:|---:|---:|---:|
| 现状（S0 基线） | — | ~31s（单次） | 待 n≥21 | ~31s+ | 待 n≥21 |
| **V2-保守（低风险，不改产物/契约）** | reclaim 全后台 + 探测去重 | ≤27s | ≤32s | ≤31s | ≤38s |
| **V2-目标（推荐）** | 上述 + renderer lazy/defer + R2 诚实信号 | ≤20s | ≤25s | ≤24s | ≤31s |
| **V2-极速（可选，场景分流）** | 上述 + fast-dev（prebuilt main）或 preview 通道 | ≤12s | ≤16s | ≤16s | ≤24s |

> 注：V2-极速的 preview/fast-dev 牺牲 HMR 或引入启动器复杂度，建议作为**纯活测/演示通道**，与 dev 通道并存，不作为默认。

---

## 9. 验证方法（改前/改后同口径 + 红先证回归）

1. **同口径测量**：改前先跑基线 `n≥21` 落 `baseline_before_*.json`；改后再跑 `n≥21` 落 `baseline_after_*.json`；对比 `renderer_interactive ok` 相对时点与总时长 p50/p95。
2. **强制经唯一入口**：所有正式执行/复跑/取证走 `test_reports/_harness/test_entry_adapter.py`（§4.13）；直跑脚本不构成证据。
3. **红先证（对每个新判据）**：
   - RED：反事实断言必须 FAIL（例如把探测信号移回 Agents 页、或去掉 lazy → 总时长应回到基线，证明新判据确实在测首屏）。
   - GREEN：正向断言 PASS。
   - 两跑同时成立才算判据非恒真；记录复算命令。
4. **回归守卫（S6 前置）**：把「warm 总时长 ≤ 目标上限」「renderer_interactive 相对时点 ≤ 目标」写成回归测试；超阈即红。**阈值必须有标定依据**（如 n≥21 的 p95 × 1.2），禁止拍脑袋常量。
5. **不伪造就绪**：禁止通过「提前打 module-top / 删除探测 / 把 ports_ready 当关闭信号」制造假绿；`renderer_interactive` 必须是真实首屏可交互（`run terminal` 晚于它，见 `engine.py:234-271`）。

---

## 10. 已知否决项（避免重复踩坑）

- **Vite `server.warmup`**：已 A/B 否决，与 Electron 争 CPU + 窗口请求排队，渲染段反劣化 ~10s（`electron.vite.config.ts:236`、`20260920_模块0_dev构建层提速.md` §五）。
- **移除 `inlineDynamicImports` / 改 ESM**：CJS 主进程依赖该配置，风险过大（同文档 §第一章「已评估并否决的项」）。
- **渲染层 alias 钉子户改造**：牵动模块8 React 单实例纪律，风险>收益（同上）。
- **CodeInspectorPlugin 关闭**：A/B 无显著差异（`electron.vite.config.ts:142`、F11 文档 §五）。

---

## 11. 结论（≤ 5 句）

1. 最大头是 **renderer_interactive ≈16.0s**，且是**真实的 dev 渲染层模块加载/转译耗时**，不是轮询或探测粒度（Event 驱动，无轮询）。
2. 次大结构性成本是 **vite 段 ~6.5s（主进程全量构建 ~4.5s + renderer server ~2s）**；generate:openapi 在 start_dev 路径上已被绕开。
3. `disk_gate` 的 3.0s 实为 **baselines 前台 join（≤2s）+ 端口预检**，自身仅 ~1ms；**最易拿的 2s**。
4. `bridge/kernel/api` 自身耗时约 **1.0s / 0.4s / 4.2s**，后两者对总时长非关键路径（API 早于 module-top），主要优化空间是探测去重与 CPU 争用。
5. 推荐 V2：先做「reclaim 全后台 + 探测去重」（低风险 ~2.5s），再做「AgentPage lazy + 诚实首屏信号 + eager 延后」（~5-10s），warm p50 目标 ≤20s；fast-dev/preview 作为可选极速通道。
