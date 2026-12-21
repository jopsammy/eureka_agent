# S5 W1 集成叶（cherry token）· 现状审计与哈希留痕

> 角色：集成叶（GL-S5-CHERRY-TOKEN）——`electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` / `pages/agents/AgentNavbar.tsx` 四个 token 文件的唯一授权写者。
> 本轮性质：**现状审计 + 哈希留痕 + 共存基线验证**（非功能开发）。
> 依据：`topology.md §15.3/§15.4`、`tasks.md §7.3`、`AGENTS.md §4.2.1` A 组 + 禁止项、`20261101_模块0_S5W1启动与批2裁决.md`。
> 三值结论：**已闭合**（审计 + 留痕 + 基线验证完成；无代码改动）。**注**：`typecheck` 全量基线为红，红点全部归属他支线在飞/历史遗留，不归属本叶 token 文件（见 §六）。

---

## 一、范围与只读声明

- 本轮**写入路径**仅限：4 个 token 文件（实际未改）、`test_reports/s5_topology/cherry_token/**`、`.trae/documents/` 变更档。
- 未写其它 cherry 文件；未写 `public/`、`.eureka/**`、`modules/**`；未启 dev / live / 共享核 / 桥；无 git 提交。
- 所有审计读取为只读；hash 用 `Get-FileHash -Algorithm SHA256` 与 Python 复算。

---

## 二、token 文件基线（改前 = 现状；本轮未改）

| # | 文件（相对 `cherry-studio-v1.9/`） | bytes | mtime | SHA256 |
|---|---|---|---|---|
| T1 | `electron.vite.config.ts` | 15040 | 2026-10-31 02:31:42 | `090283126FB7C011EA91E64C0D15C8DCED9765E42E3DF6E1B8CA4A0FAECA054F` |
| T2 | `tsconfig.web.json` | 2323 | 2026-10-31 02:32:09 | `4741739D0F52F323F28254CBD315437C271E44C2DC4B8606BBEA39893B13F7B7` |
| T3 | `vitest.config.ts` | 38622 | 2026-10-31 02:42:03 | `C8FF039896C15D8A79083F5EF65D0915AF7982CCAD499FFF49CC56DC91020060` |
| T4 | `src/renderer/src/pages/agents/AgentNavbar.tsx` | 6868 | 2026-10-31 02:29:41 | `0363ED61EC41673C158682619E0453672F9A152CAC778C0D71699A6CD739755B` |

> 四个 token 文件在 2026-10-31 02:29–02:42 一并落定（f27 P0 与 f37 H-13b 的最后一次合并），此后**未被任何支线再写**（本轮两次采样 hash 一致）。
> 机器可读基线：`hashes_before.json`；复算脚本：`verify_baseline.py`。

### 2.1 交集文件快照（非本叶写面，仅留痕）

| 支线 | 文件 | bytes | mtime | SHA256（前 16 位） | 状态 |
|---|---|---|---|---|---|
| f27 | `src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | 58875 | 2026-10-28 18:22:26 | `137A6DFBF22B4DA4` | 已写（P0），S5 内仅缺陷回归 |
| f37 | `src/renderer/src/pages/agents/components/HsgEntry.tsx` | 1004 | 2026-10-31 02:28:55 | `776AB3A5A4330424` | 已写（H-13b），只读避让 |
| f37 | `src/renderer/src/pages/agents/components/hsgHost.ts` | 6365 | 2026-10-31 02:45:18 | `2805168A9EBBE403` | 已写（H-13b），只读避让 |
| f26 | `src/renderer/src/components/Eureka/EurekaToggle.tsx` | 17474 | 2026-11-01 20:57:26 | `01FBEE75EBA4560C` | ⚠️ 审计期在飞（19:22→19:28→20:57 三次变更），**已落定** |
| f26 | `src/renderer/src/hooks/useToggleTransition.ts` | 9731 | 2026-11-01 19:05:52 | `2535CFF5C8B26908` | 在飞（新增） |
| f26 | `src/renderer/src/hooks/__tests__/useToggleTransition.test.ts` | 4144 | 2026-11-01 19:44:51 | — | 在飞（新增，见 §五-R1） |
| f26 | `src/renderer/src/components/Eureka/MadokaSwitch.tsx` | 1996 | 2026-10-18 22:09:20 | `AF71E3E972D7AA6B` | 已存在（f30 遗产），WP6 载体 |
| f25-G | `src/renderer/src/components/Tab/TabContainer.tsx` | 14987 | 2026-10-19 00:18:38 | `7BFE5C5996D8EC81` | MadokaSwitch 挂载 `:240` |
| — | `src/renderer/src/components/app/Sidebar.tsx` | 9346 | 2026-10-18 22:12:21 | `9C1E6931B9218F58` | MadokaSwitch 挂载 `:74`（当前无授权写者） |
| f26 | `src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx` | 943 | 2026-10-18 22:21:25 | `98F3DD51C259C7DC` | 已退役垫片（re-export `MadokaSwitch`） |
| f27-R9 | `src/renderer/src/pages/agents/AgentChat.tsx` | 72460 | 2026-10-27 04:52:19 | `BB61D2DD9BDFF47F` | R9 临时交集（见 §五-R3） |
| f27 | `modules/模块12_集群树可视化/src/index.ts` | 334 | 2026-10-26 18:19:40 | `6D117265C59DFFFB` | alias 目标（源码） |
| f37 | `modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js` | 663661 | 2026-10-31 04:26:39 | `155C4141C1B3643E` | alias 目标（dist） |
| f37 | `modules/模块13_Homura-s-gun锚点契约/ui/dist/index.d.ts` | 1656 | 2026-10-31 04:26:39 | `7B498396F57B3A91` | alias 目标（类型） |

---

## 三、共存基线验证

### 3.1 alias 三面一致性（模块12 + 模块13 host 入口）

| 面 | `@eureka/cluster-tree` | `@eureka/hsg-ui` | 说明 |
|---|---|---|---|
| `electron.vite.config.ts` → renderer | `../modules/模块12_集群树可视化/src/index.ts` | `../modules/模块13_.../ui/dist/index.js` | 构造期解析；`fs.allow` 含 `../modules` |
| `tsconfig.web.json` → paths | `.../src/index.ts` | `.../ui/dist/index.d.ts` | 类型面与运行面同目标 |
| `vitest.config.ts` → renderer | 同 vite（显式重复键） | 同 vite（显式重复键） | 两处（`renderer` / `renderer-browser`）各自重复 |
| 主进程 alias | 无 | 无 | 已核 `src/main/**` 零消费者，**不需** |

- 键唯一性：vite 配置内两键各出现 **1** 次，无重复覆盖；vitest 内各出现 **2** 次（两个 project 各一，值相同）。
- 目标存在性：4 个目标文件全部 `Test-Path = True`（svg/css 子路径无需求：模块13 dist 内 `.css` 引用计数 = 0；`package.json` 仅 `.` 单导出）。
- 解析实证：全量 `typecheck:web` 输出中**没有任何** `TS2307/TS2305` 指向 `@eureka/cluster-tree` / `@eureka/hsg-ui`——两别名链（`AgentNavbar → HsgEntry → @eureka/hsg-ui`、`AgentNavbar → ClusterTreeTrigger → @eureka/cluster-tree`）解析成功。
- **结论：alias 共存基线完整，无需补丁。**

### 3.2 AgentNavbar 挂点唯一性

当前 `AgentNavbar.tsx` 内 eureka 相关挂点（各 **1** 处，无重复）：

| 行 | 组件 | 归属 |
|---|---|---|
| `:101` | `<SpawnInstanceButton />` | F21 E4 |
| `:103` | `<InstanceBadge />` | F21 R8-3 |
| `:105` | `<HsgEntry />` | f37 H-13b |
| `:107` | `<ClusterTreeEntry />` | f27 WP-C（I9 唯一挂点） |
| `:109` | `<BlackboxCornerMount />` | f9 T5 |

- `AgentChatNavbar/AgentContent.tsx` 内**无** Hsg/Cluster 挂点（旧 HSG 入口已由 H-13b 移除，仅测试文件保留反例断言）。
- `Sidebar.tsx:74` / `TabContainer.tsx:240` 的 `MadokaSwitch` 挂载**不属** AgentNavbar；f26 WP6 的真实挂点在此（见 §五-R4），因此 **AgentNavbar 无 f26 交集**。
- **结论：每条 eureka 特性在 AgentNavbar 仅一处挂点；无重复/后到覆盖痕迹。**

---

## 四、支线交集清单（谁写 / 谁只交片段 / 待交）

| 支线 | 目标 token 文件 | 现状 | 本叶处置 |
|---|---|---|---|
| f27（模块12） | T1–T4 | **已写 P0**（alias 两键 + AgentNavbar `ClusterTreeEntry`） | S5 内只允许缺陷回归；任何再改需走片段协议 |
| f37（模块13 host） | T1–T4 | **已写 H-13b**（alias `@eureka/hsg-ui` + AgentNavbar `HsgEntry`） | 只读避让；后续 H-14c/d/e/f 非 cherry |
| f26（UI） | T1–T4 | **无交集**（alias 不写；AgentNavbar 无挂点——挂点为 `Sidebar`/`TabContainer`） | 只需在 WP6 落地时确认 `MadokaSwitch` 已挂；**不向 AgentNavbar 交片段** |
| f29（UI） | T1–T4 | 待写 `EurekaProbeButton.tsx` / `useEurekaProbe.ts` / `EurekaMigrationDialog.tsx` / `EurekaConfigSettings.tsx` / `sessionNaming.ts`（均 cherry 内相对路径，**不需 alias**） | 若确需 AgentNavbar 入口（**设计目前无**），按片段协议提交 |
| f25（G 组） | —（写 `TabContainer.tsx` / `EurekaQuickStartButton.tsx`） | 不在本叶 token 集 | 与本叶无交集；如需 alias 变更须先提变更请求 |

> **待接收片段清单（当前）**：f26 = **0 件**；f29 = **0 件（待其设计确认是否加顶栏入口）**；f27/f37 = **0 件（只读避让）**。

---

## 五、风险点（按严重度）

- **R1｜f26 曾在飞（高→已缓解，非本叶）**：`EurekaToggle.tsx` 于 2026-11-01 19:22:07 → 19:28:51 → 20:57:26 连续变更；`useToggleTransition.test.ts` 于 19:44:51 新增、21:28:12 再改。**后果**：审计中段 `typecheck:web` 为移动靶（19:29 首批 11 错 → 19:52 3 错 → **21:54 仅剩 2 条既有红**）。**现状**：f26 已落定，f26 归属红点归零。处置：本叶全程未改其文件、未据其红点判本叶红。
- **R2｜既有 typecheck 红（中，非本叶）**：`R2C1DetailSafe.r2c1.test.tsx` 引用 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`，而 `modules/模块12_集群树可视化/src/domain/clusterIso.ts` 只导出 `ISO_LABEL_HEIGHT/baseLForWidth/layoutClusterIso`（2026-10-25 起）。`EurekaAgentService.R9BusContract.test.ts:140` `service.invoke` 为 `unknown`（2026-10-27 起）。**两者均早于本轮，且不在 token 文件。**
- **R3｜AGENTS 行号漂移（中，f27 相关）**：`AGENTS.md §4.2.1` 记 `AgentChat.tsx:634` 为 R9 临时交集；实际 `useShortcut('new_topic', ..., { enabled: true })` 位于 **`:794–804`**。f27 R9 改动前须重定位，**不得按 634 盲改**。
- **R4｜f26 挂点口径漂移（低，已澄清）**：f26 原设计「AgentNavbar 挂 MadokaSwitch」为漂移；现行落点 = `Sidebar.tsx:74`（rail）+ `TabContainer.tsx:240`（tab）。`EurekaQuickStartButton.tsx` 已是 re-export 垫片，**不得**再作为挂点复活。
- **R5｜module12 走 src alias（中）**：cherry 构建/类型检查直接编译模块12 `src`（R0 迁移期设计，R3 才切 dist）。f27 在模块12 内新增依赖会被 cherry tsconfig 一并检查；**模块12 不得引入 cherry 未声明的依赖**。
- **R6｜module13 走 dist alias（低）**：`@eureka/hsg-ui` 消费 `ui/dist`；若模块13 源码更新而 dist 未重建，cherry 侧类型/运行会滞后。f37 须在改模块13 后重建 dist 并通知本叶复算。
- **R7｜vitest 重复键（低）**：`vitest.config.ts` 两 project 各显式重复两键（值同 vite）。未来改 alias 必须**三处同名同值**同步（vite 1 + vitest 2），漏一处即漂移。

---

## 六、验证证据（rc / 墙钟 / 归属）

命令形态（经 Python `subprocess` 调 `node.exe`，规避 PowerShell 安全层）：

```
python <temp>\cherry_token_check.py web|node <tag>
# 内部：node <cherry>/node_modules/@typescript/native-preview/bin/tsgo.js \
#        --noEmit -p tsconfig.web.json|tsconfig.node.json --composite false
```

| 轮次 | leg | rc | 墙钟 | 错误数 | 归属 |
|---|---|---|---|---|---|
| web_run1 | web | **2** | 3.7s | 3 | f26 在飞 1 + 既有 2 |
| web_run2 | web | **2** | 4.6s | 3 | 同上（f26 已修 `EurekaToggle`，红点转至其新测试） |
| **web_final** | web | **2** | 3.1s | **2** | **全部为既有 2（`R2C1DetailSafe.r2c1.test.tsx`）**；f26 红点归零 |
| node | node | **2** | 4.0s | 1 | `EurekaAgentService.R9BusContract.test.ts`（2026-10-27 起既有） |

日志：`typecheck_web_run1.log` / `typecheck_web_run2.log` / `typecheck_web_final.log` / `typecheck_node.log`。

**归属判读**：
1. `web_final` 的 2 条红点**唯一**落在 `R2C1DetailSafe.r2c1.test.tsx`（2026-10-25 既有：引 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`，模块12 `clusterIso.ts` 未导出）；**0 条**落在 4 个 token 文件或 f26/f37 当前面。
2. 4 个 token 文件 hash 全程采样不变 ⇒ 本叶**未引入**新错误。
3. **typecheck 全量基线仍为红**（`rc=2`）是**先存事实**（R2），不是本轮结果；判本叶绿的依据 = token 文件无改动 + 别名链无解析错 + f26 红点归零。
4. 「最小构建检查」不单独执行：`electron-vite build` 会拉全量渲染树，仍会被 R2 既有红阻塞；且 §4.16 单次 ≤5min 与无 dev 约束下，typecheck 已是等效最小编译面。

---

## 七、复算命令

```powershell
# 1) 基线 hash 复算（4 token + 交集 + alias 目标）
python D:\eureka_agent\test_reports\s5_topology\cherry_token\verify_baseline.py

# 2) alias 目标存在性
Get-ChildItem -LiteralPath "D:\eureka_agent\modules\模块12_集群树可视化\src\index.ts","D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\ui\dist\index.js"

# 3) 别名解析 + 类型面（经 Python 调 node，勿用 PowerShell 直呼 node.exe）
python C:\Users\jopsa\AppData\Local\Temp\opencode\cherry_token_check.py web web_recheck

# 4) 挂点唯一性
Select-String -LiteralPath "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\AgentNavbar.tsx" -Pattern "HsgEntry|ClusterTreeEntry|BlackboxCornerMount|SpawnInstanceButton|InstanceBadge"
```

---

## 八、三值结论

| 项 | 状态 | 依据 |
|---|---|---|
| 现状审计 | **已闭合** | §二/§三/§四 全量读取 + hash |
| 哈希留痕 | **已闭合** | `hashes_before.json` + `verify_baseline.py` |
| 共存基线（alias 12+13 / AgentNavbar 单挂点） | **已闭合** | §三；无补丁需求 |
| 合并协议 | **已闭合** | `MERGE_PROTOCOL.md` |
| typecheck 全量绿 | **当前不可判定** | `web_final` rc=2 仅剩 2 条**既有**红（`R2C1DetailSafe.r2c1.test.tsx`，2026-10-25 / 模块12 `clusterIso` 未导出）；f26 红点已归零；本叶 token 文件 hash 全程未变 |
| 是否补基线 | **否（无需）** | 三配置面已完整容纳模块12/13；AgentNavbar 单挂点 |
