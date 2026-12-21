---
timestamp: "2026-09-23 02:15:00"
issue_id: "模块0-20260923-01"
status: "已完成（双层修复闭合：D-1 inline + D-2 runner 改 pnpm；全量 1271/0/8 与绿基线精确吻合）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/__tests__/f13_probe_mock.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/__tests__/f13_probe_setup.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/__tests__/f13_probe_transitive.test.ts"
affected_modules: ["模块0"]
---

# vitest main 项目两层 mock 拦截失效（传递导入 electron 绕过 + 相对路径 specifier 解析 null）致全量基线大面积红

> f13 B0/T0-⑤ 基线复跑发现（f13 ledger/20 #1）。波普尔之剑 coding 域六步执行（2026-09-23 02:20~02:40），双层根因均以探针法实证。

## 第〇章：第二层根因补记（03:05 终局改判——人类记忆命中，历史档案复核改判）

> **改判**：人类指出「vitest 这个问题之前发生过」→ 档案复核命中 [20260828_模块0_GN004权限探针红线实证与停止链路立项.md](file:///d:/eureka_agent/.trae/documents/20260828_模块0_GN004权限探针红线实证与停止链路立项.md) §第七章：**2026-08-28 同症状事故已登记**（40 文件收集炸 + 相对/别名 mock 不拦截 + electron CJS 命名导出错），真根因实锤 = **bare `node vitest.mjs` 调用本身破坏 rolldown 下 vi.mock 拦截**；项目明文纪律（[20260826_模块0_机械化测试过饱和策略与L5目标.md](file:///d:/eureka_agent/.trae/documents/20260826_模块0_机械化测试过饱和策略与L5目标.md) §逃逸分析）：「vitest 必须经 pnpm 启动，绕行用 python subprocess → pnpm.cmd」。

- **D-2 触发器 = f13 自建 runner 违反该纪律**（`test_reports/f13_run_suite.py` 初版用 bare node vitest.mjs；中途试的 npm-cli.js 同径也是 node 直启 bin，均非 pnpm）。f13 spec §6.3 陷阱1 的表述「经 Python subprocess 调 node」不完整致误导（已在本档登记，spec 收口时修正）。
- **判决性实验（03:04）**：同一 MigrationService.test.ts，bare node 下 2/2 红 ↔ `python subprocess → pnpm.cmd` 下 **2/2 绿**。
- **全量验证（03:06，pnpm 正道）**：cherry main = **1279 total / 1271 passed / 0 failed / 8 skipped / 0 收集失败**，与 09-22 绿基线 1269+守卫 2 **精确吻合**。
- **D-1 inline 必要性 A/B（03:07）**：pnpm 下临时注释 inline → 守卫红（`@electron-toolkit/utils` 传递导入炸命名导出）→ 恢复后绿。**inline 仍必要**（D-1 是真实传递导入缺陷，与 08-28 bare-node 症状不同层；守卫红锚承重实证）。
- **处置**：runner 已改为 `python subprocess → pnpm.cmd`（`f13_run_suite.py` 终态）；**无需 pnpm patch / 无需升级依赖，H5 请示解除**。
- 下列 §第〇章原推演（registry key 形态分歧等）保留为 bare-node 病态下的机理性观察——它在 pnpm 正道下不构成缺陷，不作为修复依据。

**问题现象**：修掉第一层（electron inline）后暴露——`vi.mock` 相对路径 specifier 全部静默失效（返回真模块，无报错）。最小探针#5：`vi.mock('./f13_probe_dep', ()=>({probeValue: vi.fn(()=>'mocked')}))` + import → **received 'real'**。

**探针证据矩阵**（均在 main project / 极简 config 复现，确定性非概率）：

| 探针 | 内容 | 结果 |
|------|------|------|
| #6 同文件双 mock | bare('node:os') vs 相对('./f13_probe_dep') | bare ✓ 命中；相对 ✗ 返回真模块——同进程同注册表，仅相对失效 |
| #7 绝对形态注册 | `vi.mock('/src/main/__tests__/f13_probe_dep.ts', ...)` | ✓ 命中——注册 key 与查询 id 形态分歧实锤 |
| transform 产物 dump（vitest 完整插件链） | `vi.mock("./f13_probe_dep")` specifier **保留原始形态**；import 侧改写为 `__vite_ssr_dynamic_import__("/src/main/__tests__/f13_probe_dep.ts")` | 注册/查询两侧 id 形态不同 |
| resolveId 运行时观测 | `pluginContainer.resolveId('./f13_probe_dep', '/src/...test.ts', {ssr:false})` → **null**；`resolveId('./f13_probe_dep', 'd:/.../test.ts')` → 正常返回 fs 路径 | 分岔点 = importer 形态 |

**根因链（file:line）**：
1. worker 侧 `vi.mock` → `queueMock(rawId, importer)`（@vitest/mocker `chunk-mocker.js:1357,1530`）→ RPC `resolveMockId`（`node.js:1198-1203`）；
2. `resolveMockId` 仅当 `!moduleGraph.getModuleById(importer) && !importer.startsWith(root)` 时把 URL 形态 importer 修正为 fs 路径（`node.js:1199-1200`）——**moduleGraph 命中时 importer 保持 '/src/...' URL 形态**；
3. rolldown-vite 7.3.0 的 resolver 对「URL 形态 importer + 相对 specifier」返回 **null**（传统 vite 不返回 null——vitest 3.2.4 的归一化假设由此成立）；
4. `resolveModule` 的 `const id = resolved?.id || rawId`（`node.js:1206`）让 null 静默退化为 rawId → 注册 key = './f13_probe_dep' ≠ 查询 id '/src/.../f13_probe_dep.ts' → **registry miss → 真模块静默加载 = fail-open**（静默错误反模式，无任何报错）。

**为何历史全绿（08-27~09-22 多轮 1262/1263/1269 passed）**：翻转条件 = 注册时 `moduleGraph.getModuleById(importerURL)` 是否命中（命中→不修正→null→红；不命中→修正→解析正常→绿），该状态与 module runner 缓存/时序相关——2026-09-23 01:31 上一会话被安全层中断的 vitest 尝试在 `node_modules/.vite` 留下 `deps_temp_a8ae35a2` 半成品并轮换缓存态，其后运行全部落入红分岔。**暖/冷缓存对 moduleGraph 时序的影响为推定（触发器层面），两层缺陷本身（resolver null + 静默退化）为实证。**

**修复（第二层）**：vitest.config.ts 注入兜底插件 `f13-relative-mock-importer-fix`——窄条件（相对 id + '/src/' 类 URL 形态 importer）下转 fs importer 递归 `this.resolve` 重解，返回正确 id。仅测试面生效，不触碰依赖锁定。

## 第一章：问题分析（第一层：electron 传递导入）

### 问题现象（可复现，2026-09-23 01:45~02:10）

1. `vitest run --project main`（经 python subprocess → node，与 npm test 同径）全量：~40 文件**收集期失败** + ≥128 用例失败，默认 reporter 在打印失败块时中途死（[26/169] 处，两轮同点位）；JSON reporter 可完整跑完。
2. 失败形态三类，同根因：
   - `SyntaxError: Named export 'BrowserWindow' not found. ... 'electron' is a CommonJS module`（源码 `WindowService.ts` / 依赖 `@electron-toolkit/utils/dist/index.mjs` 的 electron 命名导入，真 electron 的 module.exports 是二进制路径字符串，静态链接必炸）——40+ 文件收集失败主因；
   - `TypeError: app.getAppPath is not a function`（setup 的 electron mock 未覆盖传递链，真/半真 electron 进入运行期）；
   - `TypeError: this.store.get is not a function` 等 mock 形状错位（57×，electron-store 类同链路下游）。
3. 单文件确定性复现：`src/main/apiServer/__tests__/configTiming.test.ts`、`src/main/services/agents/database/__tests__/MigrationService.test.ts` 均稳定红。

### 诊断证据链（探针法，均在 main project 内）

| 探针 | 内容 | 结果 |
|------|------|------|
| #1 `f13_probe_mock.test.ts` | 测试文件内 `vi.mock('electron')` + 直连导入 | ✅ 2/2 过——**测试文件直连导入可被 mock 拦截** |
| #2 `f13_probe_setup.test.ts` | 不 mock，直连导入 electron，验证 setup（main.setup.ts）注入的 mock | ✅ 2/2 过——**setup 的 mock 对测试文件直连导入生效** |
| #4 `f13_probe_transitive.test.ts` | 不 mock，`import { WindowService }`（源码模块内部 `import 'electron'`） | ❌ 收集期同错——**源码模块的传递导入不被拦截** |
| 排除项 | dev 实例在跑（A/B：停 dev 后同红）；node.exe 直调（npm 同径同红）；环境变量（最小 env 同红）；node_modules 漂移（.pnpm 最新 09-11，electron v41.2.1/electron-store v8.2.0/vitest 3.2.4/vite 7.3.0 均未变）；`.vite` 缓存脏态（整删后同红）；`--no-cache`（同红） | 全部排除 |

### 根因分析

- rolldown-vite（pnpm override 固定）下，vitest mocker 只对**测试文件自身的导入**做 vi.mock 改写拦截；**SSR 转换后的源码模块**对外部化依赖（node_modules 顶层包：electron、@electron-toolkit/utils 等）发出的是**原生 import**，不经模块 runner 的 mock 注册表 → 真 electron（CJS、导出二进制路径串）被静态链接 → 命名导出炸。
- 与仓内既有登记同类：`main.setup.ts` 头注与 `vitest.config.ts` 的 `@logger` alias 直钉替身（2026-08-26），即 rolldown-vite 对「vi.mock 拦截失效」的已知 workaround。本例为该类失效的**传递导入面**，此前未显式处理。
- **为何此前全绿、现在爆红（触发器，诚实登记为推定）**：最后两次全绿记录 = 09-20 20:30（1263 过 0 败）与 09-22 深夜（105 文件 1269 过 0 败）。2026-09-23 01:31 `node_modules/.vite/` 出现 `deps_temp_a8ae35a2` 半成品（上一会话 vitest 尝试被安全层中断所致）→ 缓存态轮换后，传递导入改走冷路径（原生 import）暴露本缺陷。冷路径本身在当前 rolldown-vite/vitest 组合下**一直不可用**，此前绿依赖暖缓存态（与 @logger 事故同源：该类拦截失效自 08-26 起就存在局部证据）。触发器细节（暖缓存究竟缓存了什么使传递导入被拦）**当前不可判定**，不影响修复方案成立——修复不依赖该判定。

### 影响范围

- cherry main project 全部依赖「源码模块内 import electron / @electron-toolkit/utils」的测试（约 40+ 文件收集失败 + 128 用例失败）。
- 不影响：renderer-browser（browser 模式，无此链）、scripts/aiCore/shared（不触 electron）、modules pytest、契约 pytest（均与本次 899/114 基线一致）。

## 第二章：修复方案

### 方案描述

`vitest.config.ts` main project 的 test 块内加：

```ts
server: { deps: { inline: ['electron', '@electron-toolkit/utils'] } }
```

将被外部化的 electron / @electron-toolkit/utils 纳入 transform 管线 → 源码模块对其导入回归模块 runner → setup / 测试文件的 vi.mock 拦截恢复生效。

### 替代方案及否决理由

- **alias 直钉替身**（@logger 同法）：electron → 固定 mock 文件。否决——19 个测试文件自带定制 `vi.mock('electron', factory)`（rtk/file/bundledBinaries/AgentService/SessionService/适配器族/AppUpdater/BackupManager/idepanel 族等），alias 会剥夺逐文件定制 mock 语义，破坏面更大。
- **逐文件加 mock**：~40 文件散改，噪声大且不治本（新增文件必再踩）。
- **升级 vitest/rolldown-vite**：动依赖面（lockfile 09-11 锁定），非本支线权限内（越界，走 H5 才可）。

### 风险评估

- inline electron 后，未注册任何 electron mock 的测试文件将拿到「被 transform 的真 electron（路径串）」——但 setup 对每个测试文件都注册 electron mock，vi.unmock('electron') 仓内零使用（grep 证实），风险可忽略。
- 运行性能：electron 包极小（路径串），inline 开销可忽略。

## 第三章：实现步骤

- [x] 1. `vitest.config.ts` main project test 块加 `server.deps.inline: ['electron', '@electron-toolkit/utils']`（02:14）
- [x] 2. 红侧证据已落盘（`test_reports/f13_diag_configTiming.txt` 01:53 / `f13_diag_migration*.txt` 01:48~49）；探针#4 红→绿闭环（红=`f13_diag_probe4.txt` 02:10 / 绿=`f13_diag_probe4_fix.txt` 02:14）
- [x] 3. 单文件复验：configTiming 修复后仍有第二层相对 mock 失败（见 §第〇章），归入 D-2
- [x] 4. 全量 main（JSON reporter）：修复前 920 收集/784 过/128 败/8 skip + ~40 文件收集失败 → 修复后 1151 收集/925 过/**218 败**/8 skip（收集失败 40→8 文件；残余失败全部归因 D-2 第二层缺陷，非本层）
- [x] 5. 探针处置：#1/#2/#5~#10 已删；#4 改名保留为永久守卫 `src/main/__tests__/transitiveElectronMockGuard.test.ts`（02:59 绿 2/2）

## 第四章：预期效果

### 验证方式

- 守卫单跑 2/2 绿（`test_reports/f13_guard_verify.txt`）；全量收集失败 40→8；
- 剩余 8 收集失败 + 218 用例失败已全部归因 D-2（相对 mock 失效，探针#6/#7/#10 实证），修复路径被 H5 阻断；
- B0 基线可落盘（main 数字链含 D-2 已知红归因）。

### 回滚方案

删去 inline 一行即可（单行配置，无残留状态；`.vite` 缓存可再生）。

## 第五章：最终结果（2026-09-23 02:59 回填）

### 第一层（传递导入 electron）——已闭合

- 修复 = `vitest.config.ts` main test 块 `server.deps.inline: ['electron', '@electron-toolkit/utils']`（单行）；
- 红绿并排：红 `f13_diag_probe4.txt`（收集期 SyntaxError）→ 绿 `f13_diag_probe4_fix.txt` + 守卫 `f13_guard_verify.txt` 2/2；
- 效果：全量收集失败文件 40→8；electron 链型失败（getAppPath/store.get/Named export）随 D-2 的 mock 失效修复后才会最终归零（两缺陷叠加面）；
- 守卫入库：`transitiveElectronMockGuard.test.ts`（永久回归资产）。

### 第二层（相对路径 specifier 静默失效）——H5 阻塞，未闭合

- 根因实证：registry 注册 key=fs 形态 vs import 查询 id=root 相对形态（探针#10 dump + 探针#7 绝对形态命中）；
- config 层修复尝试 A/B/C/D（URL importer 重解插件 / cacheDir 盘符统一 / 盘符规范化插件 / inline 扩展）**全部无效且已逐项回退**，`vitest.config.ts` 终态相对 09-15 基线仅多 inline 一行；
- 真正修复须 `pnpm patch @vitest/mocker`（补 resolveMockId/normalizeResolveIdToUrl 的形态归一）或升级 vitest/rolldown-vite——均动依赖层 = **H5 越界，交人类裁决**；
- 诊断探针（10 个测试 + 6 个 dump 脚本 + 1 个极简 config）已全部删除，工程文件零残留；现场证据保留于 `test_reports/f13_diag_*`。

### 遗留与影响面

- cherry main 全量 218 用例红 + 8 文件收集失败 = D-2（确定性、可归因、非产品代码缺陷）；影响 B0 基线口径（红基线+归因落盘）与后续批次的 main 套件对账判读（以失败集恒等判漂移）；
- 不影响：modules pytest（899）/ 契约 pytest（114）/ renderer-browser / scripts / aiCore / shared（后四者待 B0 复跑确认）。
