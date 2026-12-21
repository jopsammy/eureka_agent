---
timestamp: "2026-10-07 03:40:00"
issue_id: "模块0-20261007-R8-6"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/watcher/client/hostLifecycle.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/hostLifecycle.test.ts"
  - "d:/eureka_agent/start_dev.py"
affected_modules: ["模块0", "cherry-studio-v1.9"]
---

# F21 R8-6：offset 实例 watcher 宿主入口路径漂移修复

> 发端：F21 R8 人类活测第 4 项反馈「IDE 明显不能添加其他 root」的**根因链上游缺陷**
> （R8-4 已证下游：`IdePanel.handleAddRoot` 以 watchRoots 为硬闸门；根因 = 本档修复对象）。
> 执行纪律：popper-sword-coding（先红后绿 / 器械自检 / 三值判定 / 消融）；**未重启 dev / 未清场 / 未 spawn**
> （活体验证归统一演示批）；与 R8-1/R8-2 已改文件（`EurekaInstanceLauncher.ts` / `start_dev.py`）先读再改、
> 保留其改动（核口钉 base、in-flight 守卫、awaitReady——本档零交叠覆盖）。

## 第一章：问题分析

### 问题现象（已定谳证据）

| 证据 | 内容 |
|---|---|
| `test_reports/start_dev_dev-100.log` 01:21:19 / 01:22:14 / 01:22:20 | `Error: [watcherHost] fork 入口缺失（tried: d:\eureka_agent\cherry-studio-v1.9\out-offset-100\modules\模块9_IDE监视宿主\dist\host\watcherHost.js \| …watcherHost.cjs）`——人类三次添加 root 的 `ide-panel:watch-roots` 全败（栈达 `WatcherHostClient.start`） |
| 同日志 tried 路径 | `join(appPath,'..','modules',…)` 且 appPath=`…\cherry-studio-v1.9\out-offset-100\main` ⇒ 解析落至 `out-offset-100\modules\…`（**不存在**） |
| 模块9 真身 | `d:\eureka_agent\modules\模块9_IDE监视宿主\dist\host\watcherHost.{js,cjs}` 均存在（磁盘实证） |
| 基线不回归锚 | `start_dev_latest.log` 有 `[host-hb]` 心跳（offset=0 形态正常） |
| 文件系统实证（本档复算） | `cherry-studio-v1.9\modules` **不存在** ⇒ 仅 `..` 或 `../..` 上溯均到不了工程根（appPath=out-*/main 时需上溯 **3** 级） |

### 影响范围

全部 offset>0 实例（regular dev-100…2000 / self-iteration 20000+）的 watcher 宿主 fork——受影响面 =
watch-roots 全链（添加 root / 树 live 更新）+ 下游 `handleAddRoot` 硬闸门。基线 offset=0 不受影响。
宏观影响 = 人类无法在 offset 实例试用 IDE 添加 root 功能（R8 第 4 项反馈的直接上游）。

### 根因分析（代码级 file:line）

1. **`hostLifecycle.ts:86-106` `resolveHostEntryPath` dev 形态路径假设失效**：dev 候选仅
   `join(appPath,'..','modules','模块9_IDE监视宿主','dist','host','watcherHost.{js,cjs}')`——
   假设 `app.getAppPath()` = cherry 仓根。K5 构建面隔离（`out-offset-N/{main,…}`）后，offset 实例
   经 `ELECTRON_ENTRY=out-offset-N/main/index.js` 拉起 ⇒ Electron 以入口目录为 appPath
   （`appPath=out-offset-N/main`，同日志 tried 路径反推） ⇒ `..` 解析到 `out-offset-N/modules/…`。
2. **既有 override 通道未接线**：`EUREKA_WATCHER_HOST_ENTRY` env override 机制已存在
   （`hostLifecycle.ts:88/:111` 候选第 1 位），但全仓无任何生产注入方（grep 实证：仅源码注释 +
   构建产物命中）——「有闸门无接线」。
3. **`EUREKA_PROJECT_ROOT` 已注入但未被 hostLifecycle 消费**：`start_dev.py:268` 与
   `EurekaInstanceLauncher.ts:315/:413` 均已注入该键；hostLifecycle 未接（本档补接）。

## 第二章：修复方案

### 方案描述（双保险 + 最小外科）

| # | 改动 | 内容 |
|---|---|---|
| 1 | `resolveHostEntryPath` dev 候选扩展（纯函数，注入 `projectRoot?`） | 次序：① `EUREKA_WATCHER_HOST_ENTRY`（既有，env 优先）→ ② `EUREKA_PROJECT_ROOT` 派生（`join(projectRoot,'modules','模块9_IDE监视宿主','dist','host','watcherHost.{js,cjs}')`）→ ③ 既有 appPath `..` 派生（基线形态，逐字节保留）→ ④ appPath 逐级上溯兜底（`../..` 与 `../../..`）——覆盖 appPath=out-*/main 形态（上溯 3 级到工程根；**口径更正 vs 任务原文「上溯二级」**：磁盘实证 `cherry/modules` 不存在，`out-*/main` 达工程根需 3 级，按「覆盖 appPath=out-*/main 形态」之目的取 2..3 级全列，既含指定 `../..` 也实际可达） |
| 2 | `defaultResolveEntry` 注入面 | 传入 `projectRoot: process.env.EUREKA_PROJECT_ROOT`（主进程 env 已有该键——offset 实例实证） |
| 3 | `start_dev.py` `build_instance_env` 注入 `EUREKA_WATCHER_HOST_ENTRY` | 按工程根解析 `modules/模块9_IDE监视宿主/dist/host/watcherHost.{js→cjs}` 存在性；存在即注入（唯一化入口）；两者皆缺不注入（由主进程 fail-visible throw 呈现，不静默假就绪）。shared 与 self-iteration 两形态共用本函数 ⇒ 同时覆盖 |
| 4 | 全候选缺失仍 throw | 行为不变（fail-visible，不假就绪） |

### 替代方案（否决理由）

- **改 `EurekaInstanceLauncher.ts` 注入 `EUREKA_WATCHER_HOST_ENTRY`**：子实例 `start_dev.py` 会自推导
  并覆写，编排层注入属冗余；且写面纪律要求与 R8-1/2 文件零交叠（`EurekaInstanceLauncher.ts` 仅必要时
  才可动 env 注入，本档**不需要**——该键由子进程 start_dev 自产）。
- **hostLifecycle 直接 import `portSpectrum.getProjectRoot()`（祖先搜索）**：引入 idepanel→apiServer 依赖边；
  且任务口径要求 `projectRoot` 注入式纯函数扩展（保持既有测试兼容/可注入），不采。
- **④ 仅字面 `../..`**：磁盘实证不达工程根（`cherry/modules` 不存在）——无法「覆盖 appPath=out-*/main」，
  按目的补第 3 级（登记于此，非静默偏离）。

### 风险评估

- 候选扩充为 add-only：基线形态命中次序不变（env/基线派生均先于新兜底），既有 10 用例零波动；
- 第 3 级上溯在基线 appPath=cherry 时目标为 `cherry/../..`（根之上层）——仅当 ①②③ 全缺失才可达，
  属最后兜底，且仅检查固定子路径 `modules/模块9_IDE监视宿主/...`，跨项目误命中概率极低；
- `start_dev.py` 注入对既有 env 体系零键位冲突（新键，无人消费旧值）；`EUREKA_PROJECT_ROOT` 行为不变。

## 第三章：实现步骤

- [x] 全仓同类扫描（`getAppPath()` / `'..','modules'` / 模块9/10/blackbox/openapi dev 路径解析）——结论见第四章
- [x] 改前基线：hostLifecycle 套件 10 passed；idepanel 全目录 25 文件 / 273 passed
- [x] 变更档先写（本档，先于代码——rules-6）
- [x] RED：`hostLifecycle.test.ts` R8-6 新用例对改前实现跑红（2 failed / 13 passed——offset+projectRoot 未接 / 上溯 3 级未覆盖）
- [x] 反事实红先证（临时文件，故意倒置断言 3 failed 全 AssertionError，跑完即删）
- [x] GREEN：`hostLifecycle.ts` 候选扩展 + `defaultResolveEntry` 注入 + `start_dev.py` env 注入（15 passed）
- [x] 回归：hostLifecycle 套件 + idepanel 全目录（278 passed，零新增红）+ `typecheck:node`（exit 0）
- [x] 证据归档 `test_reports/f21/r8/impl/watcher-path/`
- [x] 终态回填（本档第四章）

## 第四章：预期效果 / 结果

### 验证方式

1. 单测（通道 A）：offset 形态命中 projectRoot 派生 / env 优先 / 全缺失仍 throw / 基线不回归 / 上溯兜底；
2. 回归：idepanel 全目录（改前基线 25 文件 273 passed 对照）；
3. 活体（通道 B，归统一演示批）：dev-N 实例内 `watch-roots` 成功 + 树 live 更新 + 添加 root 全链。

### 全仓同类扫描结论（逐条判定）

| 位置 | 判定 | 处置 |
|---|---|---|
| `hostLifecycle.ts:95-96` | **本缺陷**（offset appPath 漂移 + override 未接线） | 本档修复 |
| `blackbox/index.ts:67-70` `distMd5Pair`（`join(app.getAppPath(),'..')`） | **同类**（offset 下 md5 全 null——静默降级，非崩溃；dev 指纹锚诚实 null 但失去保真） | **不改**（写面限于 idepanel；登记移交 R8 后续） |
| `mcpServers/assistant.ts:654` read_source 根 = appPath | **同类**（offset 下源码读取根漂移到 out-*/main；dev-only MCP 工具降级） | **不改**（同上，登记） |
| `utils/index.ts:7-28` `getResourcePath` | 已有 F21 K5 祖先上溯修复 → offset 可达 cherry/resources | 非缺陷（对照范式） |
| `apiServer/portSpectrum.ts:41-58` `getProjectRoot`（env + 祖先搜索） | 健壮；env 优先 | 非缺陷（对照范式） |
| `ipc.ts:158` `App_Info.appPath` 回显 | 纯回显（如实反映 appPath 本身） | 非缺陷 |
| `ipc.ts`/apiServer/middleware/openapi | 契约/规范为打包内 JSON import，无运行期路径解析 | 非缺陷 |
| `EurekaAgentService.ts:143`、`OpenCodeKernelManager.ts:91/605`、`BridgeProcessManager.ts:32/80` | 经 `EUREKA_PROJECT_ROOT` 直达（或 env 缺失时 cwd 兜底可用） | 非缺陷 |

### 实际修改 / 测试结果 / 经验教训

**实际修改（3 文件）**

| 文件 | 修改 |
|---|---|
| `cherry-studio-v1.9/src/main/services/idepanel/watcher/client/hostLifecycle.ts` | `EntryPathInput` 增 `projectRoot?`；dev 候选改为基座列表（env override 不变 → `EUREKA_PROJECT_ROOT` 派生 → appPath `..` 保留 → appPath `../..`/`../../..` 兜底）；`defaultResolveEntry` 传 `process.env.EUREKA_PROJECT_ROOT`；头注释同步 |
| `cherry-studio-v1.9/src/main/services/idepanel/__tests__/hostLifecycle.test.ts` | 新增 R8-6 describe（5 用例：offset 命中 projectRoot / env 优先 / 上溯 3 级兜底 / 全缺失仍 throw / 基线不回归） |
| `start_dev.py` | `build_instance_env` 注入 `EUREKA_WATCHER_HOST_ENTRY`（.js→.cjs 存在性解析；shared/self-iteration 共用） |

**测试结果（证据 `test_reports/f21/r8/impl/watcher-path/`）**

- RED（改前）：`red_prefix_run.txt` = **2 failed / 13 passed（15）**——新 offset 判据两红，红因 = 候选未含 projectRoot 派生 / 上溯仅 1 级（可归因）；
- 反事实红先证（改后）：`red_counterfactual.txt` = **3 failed（全 AssertionError）**——判据非恒真；
- GREEN：`green_hostlifecycle.txt` = **15 passed**；
- 回归：`baseline_idepanel.txt`（改前 25 文件 / 273 passed）→ `regression_idepanel.txt`（改后 25 文件 / **278 passed**，+5 新用例）——**零新增红**；
- `typecheck:node` = **exit 0**；eslint 仅既有 `simple-import-sort` 3 处（对照未触碰同目录文件同存 → 非本批引入，不顺手 autofix）；
- 器械自检：`env_probe.txt`（baseline=0 与 offset=100 两形态均注入且指向磁盘真实 `.js`，exists=True）；
  `path_arithmetic_probe.txt`（真实 node:path + 磁盘：旧 `appPath/..`→MISSING **复现缺陷路径**；`../..`→MISSING；`../../..`→EXISTS）。

**经验教训**

- 「有闸门无接线」（`EUREKA_WATCHER_HOST_ENTRY` 机制存在但全仓无注入方）与「env 已注入但无消费方」（`EUREKA_PROJECT_ROOT` 已注入、hostLifecycle 未接）是本缺陷的隐形半边——路径解析排查应把「候选机制存在性」与「注入/消费链闭合性」分开核。
- 上溯级数必须用真实 `path.join` + 真实磁盘验证（任务原文「上溯二级」经磁盘实证不足：`cherry/modules` 不存在，`out-*/main` 达工程根需 3 级——按目的补足并登记，非静默偏离）。
- 同类漂移（`blackbox/index.ts:67-70` / `mcpServers/assistant.ts:654`）机制相同但功能域不同且不在本批写面——按扫描登记移交 R8 后续，不顺手扩面。
- 活体（通道 B）归统一演示批：dev-N 实例内 `watch-roots` 成功 + 树 live 更新 + 添加 root 全链（预期复算锚 = 实例日志 `[host-hb]` 心跳 + 无「fork 入口缺失」）。

### 回滚方案

单文件级回滚：`hostLifecycle.ts` 恢复候选列表 / `start_dev.py` 删除注入块；两者互不依赖（双保险叠加），
基线不受影响。无契约/数据面变更。
