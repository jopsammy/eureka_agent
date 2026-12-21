# Eureka Agent 1.0.0-i 最终包独立复核报告

- 复核角色：独立复核叶（`general`，独立上下文；仅写 `test_reports/release_1_0_0_i/final_verify/**`）
- 复核时间：2026-12-21
- 复核范围：最终安装包、dist/asar 入包、About 改动、搜索默认 free、定向测试独立复跑、旧版归档、打包尝试/回退/out 复用、文档与证据一致性
- 未执行：安装器运行、真实 app 启动、真机 UI/多开/共享核桥实机验证、全仓 typecheck/lint

## 三值结论

**`PASS`（限定于本报告的静态/入包/源码/定向测试/证据复核范围；无阻断）**

- 未发现 `FAIL` 阻断项。
- 2 项更窄命题只能记 `UNDECIDABLE`（均非阻断，不影响最终包与验收项）：① attempt 2 是否可严格称为“内存失败”；② 缺少 h 之前的完整源码 `package.json` 快照以做字节级对比。详见 Findings。
- 放行建议：可按本复核范围放行；安装器实跑/首次启动等实机验收仍需另行执行。

## 一、逐项结论

| 项 | 验收内容 | 结论 | 独立实测摘要 |
|---|---|---|---|
| 1 | 最终 setup 存在、size/mtime/sha256、MZ、VersionInfo、requireAdministrator、dist 顶层与残留 | **PASS** | 存在；846,085,679 B；2026-12-21 14:55:51；sha256 `804aee467be532401269a6e2af96bb57b683438979eef1c7b93f8f528923c062`；`MZ`；FileVersion/ProductVersion=`1.0.0-i`；ProductName/CompanyName=`Eureka Agent`；raw manifest 命中 `level="requireAdministrator"`；dist 顶层仅 3 项；残留命中 0 |
| 2 | 源码版本、asar 内版本、`out/main/index.js` 与 asar 同条目一致 | **PASS** | 源 `package.json`=`1.0.0-i`；独立解析 asar（header base=1689848）内 `package.json`=`1.0.0-i`；asar 内 `out/main/index.js` 与磁盘 `out/main/index.js` 逐字节一致（27,354,113 B / sha256 `638b6bfd43bb5e583f4192582fb44f22720b5d02d820bb67f6f382c1be2f1508`）；另核 `out/` 全部 3064 项与磁盘一致（3063 项 asar 内 + 1 项 unpacked） |
| 3 | About 文案/新 key/小字渲染/三语译文/asar raw 扫描 | **PASS** | zh-cn 两段逐字精确匹配；zh-tw/en-us 精确匹配；`AboutSettings.tsx` 在版本 Tag 后渲染 `BetaNotice`（12px / margin-top 8px / line-height 1.5 / white-space normal / overflow-wrap break-word），旧版本 Tag 与调试面板保留；asar raw 命中 `data-eureka-about-beta-notice`=1，三语 description/betaNotice 各=2（`out/main/index.js` + `out/renderer/assets/i18n-DIFYvfrc.js`） |
| 4 | 搜索默认 free（UI/内核/随包镜像/无 deepseek 种子） | **PASS** | UI `DEFAULT_SEARCH_FILES_INPUT.searchProvider='free'`、缺失/非法/legacy 均回落 free；内核 `FREE_SEARCH_PROVIDER="free"`、`DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`，隔离空配置 + 全 key 动态探针返回 `('free', None)`；源/staged/win-unpacked 三处 `builtin_tools.py` sha256 均 `a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f`；模板/种子无 `search_and_files.json`、无默认 deepseek 证据 |
| 5 | 独立复跑 About vitest、搜索 vitest、pytest | **PASS** | About vitest rc=0，1 文件 / 4 passed；搜索 UI vitest rc=0，1 文件 / 31 passed；内核 pytest rc=0，86 passed |
| 6 | 旧版归档 | **PASS** | h setup 存在且 sha256=`d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2`（2311 files / 3,227,302,801 B）；g/f 归档 setup sha 分别为 `e23e6e57…530ad`、`7295fb53…11f46`，均完好 |
| 7 | 打包异常/回退、环境变量、包体差、无配置/源码/版本改动、out 复用证据 | **PASS**（附非阻断口径说明） | attempt1/3 日志确认 `7za.exe a -mx=9` exit 8 + `Can't allocate required memory!`；attempt4 明确 `memory allocation of 4951147 bytes failed`（0xC0000409）；attempt2 为 renderer 阶段 `0xC0000005` 原生崩溃（日志无内存分配文案 → “attempt2 内存失败”记 UNDECIDABLE）；attempt5 rc=0，日志含 `building target=nsis` 与最终 rename；包体较 h +39,541,270 B（+4.9026%，报告四舍五入 +4.903%）；`electron-builder.yml` 无 compression/7z 配置；`ELECTRON_BUILDER_COMPRESSION_LEVEL=5` 由 meta + electron-builder 26.8.1 源码 + 体积差三重支持 |
| 8 | 文档元数据/步骤/结果与实测一致 | **PASS** | 3 份 `.trae/documents/` 文档均存在，frontmatter 含 timestamp/issue_id/status/related_files/affected_modules，status=`已完成`，均有第一至四章与结果；关键数字（4/31/86 passed、1.0.0-i、setup sha、attempt5 结果）与实测一致 |

## 二、独立实测数据

### 2.1 最终安装包与 dist

- setup：`D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-i-x64-setup.exe`
  - size = **846,085,679 B**；mtime = **2026-12-21 14:55:51**；sha256 = **`804aee467be532401269a6e2af96bb57b683438979eef1c7b93f8f528923c062`**
  - PE 头 = `MZ`
  - VersionInfo：`FileVersion=1.0.0-i`、`ProductVersion=1.0.0-i`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`（与 h 基线一致）
  - raw manifest（偏移约 59330）：`<requestedExecutionLevel level="requireAdministrator" uiAccess="false"/>`；ASCII `requireAdministrator` 命中 1，`level="requireAdministrator"` 命中 1，UTF-16LE 命中 0
- dist 顶层仅：`Eureka-Agent-1.0.0-i-x64-setup.exe`、`builder-debug.yml`（18,013 B）、`win-unpacked/`
- dist：**2311 files / 3,266,845,804 B**；路径扫描（含 asar 6365 条目路径）对 `1.0.0-[a-h]`、`.7z`、`.nsis.7z`、`__uninstaller`、`__pycache__`、`.pyc`、`.pyo`、`test_context` 命中均为 **0**
- `resources/app.asar`：size **224,215,855 B**，sha256 **`8db2a3c5c694efb1f86b028b46099a5df7bb8ab928d806f4d67aa449130c66b9`**；entries **6365**；顶层 keys：`node_modules`(3246)、`out`(3064)、`resources`(54)、`package.json`(1)

### 2.2 源码 / 入包一致性

- `cherry-studio-v1.9/package.json`：version **`1.0.0-i`**；size 22,932 B；mtime `2026-12-21 14:27:33`；sha256 `2fad83c3504416a71297c2de43ef212bb053cc4a3ea14a0d7863760afc4a6c29`
- 版本还原复核：将当前唯一一处 `"version": "1.0.0-i"` 还原为 `"version": "1.0.0-h"` 后 sha256 = `c1c41429b3fdb304f1f8b3322113a1d24db673aac7ae83d24e4a02cc06b7fde7`，与版本变更档 before 值一致；`1.0.0-h` 字面在源 package.json 中 0 次
- asar 内 `package.json`：version **`1.0.0-i`**；与 h 归档 asar 内 `package.json` 深度对比仅 `version` 键不同（`1.0.0-h → 1.0.0-i`），其余键完全相同
- `out/main/index.js`：磁盘与 asar 内条目均为 **27,354,113 B / sha256 `638b6bfd43bb5e583f4192582fb44f22720b5d02d820bb67f6f382c1be2f1508`**，逐字节一致
- 扩展核对：asar `out/` 3064 项与磁盘 `out/` 3064 项完全对应；3063 项在 asar 内逐字节相等，另 1 项 `out/proxy/index.js` 为 unpacked，磁盘与 `app.asar.unpacked/out/proxy/index.js` 相等（2,521,358 B / sha256 `1eae9afbb89f93fe0702faff77ce42882ecd2589067cd7e92b41a98cd7c632b2`）
- `resources/runtime/manifest.json`：win-unpacked 与 staged 完全相同（sha256 `e38c2bbd24dcd3cfb320b4b6ab0e68ec78433f3dafa138b2c5987838e6ed4065`）；`generatedAt=2026-12-21T06:52:01.225Z`；`bridge_guardian`/`templates`/`modules`/`public` 版本均为 `1.0.0-i`

### 2.3 About 改动

- 源 locale 精确核对（JSON 解析，非字符串搜索）：
  - `zh-cn.json`：`description` = `愿你的事业在这个智能膨胀的时代永远坦途`；`betaNotice` = `该版本为内测版本，没有任何升级功能；后续升级时建议彻底删除后再安装其他版本，避免残留与冲突`（均逐字相等）
  - `zh-tw.json` / `en-us.json`：对应译文均逐字等于预期（见 `audit_evidence.json → about_source.locales`）
- `AboutSettings.tsx`（3,170 B / sha256 `ebcc41cd465e3d37d484e2e896fa74daf01e192ff5ca546beec93bde73da2470`）：
  - L41 渲染 `t('settings.about.description')`；L42-44 保留 `<Tag color="cyan">v{version}</Tag>`；L45 渲染 `<BetaNotice data-eureka-about-beta-notice="true">{t('settings.about.betaNotice')}</BetaNotice>`；L50-58 保留调试面板
  - `BetaNotice` 样式：`margin-top: 8px; max-width: 100%; font-size: 12px; line-height: 1.5; color: var(--color-text-3); white-space: normal; overflow-wrap: break-word;`
- asar raw 字节扫描（UTF-8）：
  - `data-eureka-about-beta-notice` = **1**（`out/renderer/assets/SettingsPage-CZjic3Jt.js`）
  - zh-cn description = **2**、zh-cn betaNotice = **2**；zh-tw 两段各 **2**；en-us 两段各 **2**（均位于 `out/main/index.js`、`out/renderer/assets/i18n-DIFYvfrc.js`）
- About 定向测试 4 用例全部通过（含三语精确文案、DOM 渲染、顺序/样式断言、旧版本 Tag 与调试按钮）

### 2.4 搜索默认 free

- UI（`EurekaConfigSettings.tsx`）：
  - `DEFAULT_SEARCH_FILES_INPUT.searchProvider: 'free'`（L191-200）
  - `normalizeSearchProvider` 仅 `deepseek` 保留，其余归 `free`（L206-207）
  - `parseSearchFilesConfig(null/undefined)` 返回默认（L265-267）；`readSearchProvider` 缺失回退默认、legacy `auto|exa|parallel` 归 `free`、未知回落 `free`（L315-329）
  - 读文件缺失时 `doc === null → parseSearchFilesConfig(doc) → free`，`status='missing'`，不自动写盘（L2634-2640）；仅用户显式选择才持久化 provider（L2684-2691）
- 内核（`modules/模块i_EurekaProkaryon/session/builtin_tools.py`）：
  - L6945 `FREE_SEARCH_PROVIDER = "free"`，L6946 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`
  - `_load_search_and_files_config` 缺失/非法/非对象返回 `{}`（L7180-7196）；`_normalize_search_provider` 仅 deepseek 保留，其余返回 `FREE_SEARCH_PROVIDER`（L7244-7248）；`_resolve_search_provider` 优先级 env > 配置 > `DEFAULT_SEARCH_PROVIDER`，仅显式 deepseek 才要求 key 并返回 deepseek（L7268-7287）
  - 独立动态探针（空目录 + 同时设置 `DEEPSEEK_API_KEY` / `EUREKA_DEEPSEEK_API_KEY` / `EXA_API_KEY` / `PARALLEL_API_KEY`，无 env provider）：`_load_search_and_files_config()=={}`，`_resolve_search_provider()==('free', None)`（`search_probe.json`）
- 随包镜像：源 / `resources/runtime/...` / `dist/win-unpacked/resources/runtime/...` 三处 sha256 均为 `a0061eb9f1f391db02a19efa6b74e19db297fff0d12535b1a5723cecf49cac2f`，且均含 `DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER`
- 模板/种子：
  - `.eureka/config_template/` 仅 `.gitkeep`
  - 根 `public/config_template/` 仅 7 个 governance schema/preset 文件（无 `search_and_files`/`deepseek` 匹配）
  - `resources/runtime/public/config_template/` 同 7 个 governance 文件；`resources/runtime/templates/eureka/config/` 为空目录
  - `resources/runtime/config_template` 不存在；全 `cherry-studio-v1.9`（含 dist）无 `search_and_files.json`
  - `scripts/before-pack.js` 仅复制 `.eureka/{rules,skills,agents}` 到 templates，并创建空 `specs/config/documents`，不复制 config 种子
- 结论：仅验证“搜索机制不变、默认 free”，生产代码未被本轮修改（`EurekaConfigSettings.tsx` mtime 2026-12-20 01:57、`builtin_tools.py` mtime 2026-12-20 02:04，早于本轮）

### 2.5 定向测试（独立复跑）

| 测试 | 命令 | cwd / env | rc | 实测通过数 | 日志 |
|---|---|---|---|---|---|
| About 定向 vitest | `pnpm.cmd exec vitest run --project renderer src/renderer/src/pages/settings/__tests__/AboutSettings.eureka.test.tsx` | `D:\eureka_agent\cherry-studio-v1.9`；`EUREKA_PROJECT_ROOT=D:\eureka_agent` | 0 | 1 file / **4 passed** | `final_verify/vitest_about.log` |
| 搜索 UI vitest | `pnpm.cmd exec vitest run --project renderer src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts` | 同上 | 0 | 1 file / **31 passed** | `final_verify/vitest_search.log` |
| 搜索内核 pytest | `python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q` | `D:\eureka_agent`；`PYTHONDONTWRITEBYTECODE=1` | 0 | **86 passed**（2.60s） | `final_verify/pytest_search.log` |

- 无测试逻辑改动；`EUREKA_*`/搜索 key 在运行前无残留。stderr 仅有既有 jsdom/xterm/store 启动噪声与 Vite 弃用提示，不影响结果。
- 测试运行更新了既有测试缓存（`.pytest_cache/v/cache/nodeids`、`node_modules/.vite/vitest/.../results.json`），非产品源码/配置/dist 产物。

### 2.6 旧版归档

| 归档 | setup size | sha256 | 目录统计 |
|---|---|---|---|
| h（`test_reports/release_1_0_0_i/dist_1.0.0-h_archive/dist`） | 806,544,409 B | `d666eed778d67ed7c773237d07e05fe5a0f6eddf83f5b24be0a9fce4d5d61ec2` | 2311 files / 3,227,302,801 B |
| g（`test_reports/release_1_0_0_h/dist_1.0.0-g_archive/dist`） | 806,536,321 B | `e23e6e57a0d3c1b65352277cf68af36e4ebcf260a4344eb00c2e9d9646c530ad` | 2311 files |
| f（`test_reports/release_1_0_0_g/dist_1.0.0-f_archive/dist`） | 806,528,771 B | `7295fb53ceb70d0b79e4ed05fbe529f41b428b11ee0008aa333f5e32cf011f46` | 2311 files |

### 2.7 构建/打包异常与回退

| attempt | 命令 / env | rc | 耗时 | 独立读取到的关键证据 |
|---|---|---|---|---|
| 1 | `pnpm.cmd pack:win:x64` | 1 | 177.13s | 日志：`7za.exe a -bd -mx=9 ...EurekaAgent-1.0.0-i-x64.nsis.7z`，`Exit code: 8`，`ERROR: Can't allocate required memory!`；半成品归档 2310 files / 2,420,752,942 B |
| 2 | 同上 | 3221225477 (0xC0000005) | 13.70s | 日志末尾为 renderer build transform 输出与 `Command failed with exit code 3221225477`；**无**“memory allocation”文案 |
| 3 | 同上 | 1 | 172.22s | 日志同样为 `-mx=9`、`7za.exe` exit 8、`Can't allocate required memory!`；此前已完成 renderer 构建/staging；半成品归档 2310 files / 2,420,753,053 B |
| 4 | `pnpm.cmd pack:win:x64` + env `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` | 3221226505 (0xC0000409) | 8.98s | 日志在写出 `out/main/index.js`、`out/preload/index.js`、`out/proxy/index.js` 后于 renderer transform 报 `memory allocation of 4951147 bytes failed`；未到达 7za |
| **5** | `pnpm.cmd exec electron-builder --win --x64` + env `ELECTRON_BUILDER_COMPRESSION_LEVEL=5` | **0** | **237.31s** | 日志首行 electron-builder `26.8.1` loaded `electron-builder.yml`；含 `building target=nsis file=dist\Eureka Agent-1.0.0-i-x64-setup.exe`（L239）、178 次 signtool、uninstaller 签名、最终 rename 为 `Eureka-Agent-1.0.0-i-x64-setup.exe`；`7za`/`-mx=`/Error 计数 0；`timed_out=false` |

- **压缩级别 5 的证据边界**：attempt5 成功日志本身不打印 7za argv（`-mx=` 0 次、`ELECTRON_BUILDER_COMPRESSION_LEVEL` 0 次）。佐证为：① `pack_attempt5_meta.json` 记录仅子进程 env 覆盖 `ELECTRON_BUILDER_COMPRESSION_LEVEL=5`，父进程原无该 env；② `node_modules\.pnpm\app-builder-lib@26.8.1.../out/targets/archive.js` 中 `compute7zCompressArgs` 读取该 env 并 `args.push(\`-mx=${process.env.ELECTRON_BUILDER_COMPRESSION_LEVEL}\`)`，未设置时才默认 `-mx=9`；③ setup 相对 h 增大 **39,541,270 B（+4.9026%）**，与降低压缩级别方向一致。
- **未改仓库压缩配置/源码/版本**：
  - `electron-builder.yml` 无 `compression`/`7z`/`maximum`/`ELECTRON_BUILDER_COMPRESSION_LEVEL` 配置（命中均 0），mtime `2026-12-19 17:27:48`；`scripts/before-pack.js` mtime `2026-12-19 17:00:09`；`package.json` mtime `2026-12-21 14:27:33`（版本变更时点）
  - 源 `src/`/`scripts/` 在 attempt3 renderer 产物时间（14:42:56）之后无源码变更（唯一 15:04 命中为 pytest 缓存）；attempt5 开始后亦无变更
  - h→i asar 包清单仅 `version` 变化；源 package.json 还原 `version` 后 SHA 与版本变更档 before 值一致
  - 说明：嵌套仓库 `cherry-studio-v1.9` HEAD 仍为上游 `1.9.13`，工作区本身含历代既定 dirty 修改，`git diff` 不能单独证明与 h 全量源码一致；本轮打包未引入配置/源码改动由上述 mtime、日志、包清单与哈希还原共同支持
- **out 复用来源与风险**：
  - `out/renderer`：3055 files / 94,519,494 B；最新 mtime `2026-12-21 14:42:56`；`>=14:45` 写入文件 **0**；attempt3 日志已完成 renderer 构建/staging 后仅在 7za 失败
  - `out/main/index.js`、`out/preload/index.js`、`out/proxy/index.js`：mtime 均为 `14:48:56`（attempt4 在 renderer transform 崩溃前重建）；asar 内 final `out/main` 与磁盘一致
  - 所有改动源文件 mtime 均 ≤ `14:32:30`，早于 attempt3 renderer 构建；asar `out/` 3064/3064 与磁盘一致，About 新文案全命中
  - 残余风险：不是单次全新 `electron-vite build`；无构建清单/源码哈希把每个 renderer chunk 密码学绑定到当前源码；但时间线、无重写、内容命中与测试均支持其与当前源码同源

### 2.8 文档

- `.trae/documents/20261221_模块0_关于我们页定稿文案.md`（5,315 B，mtime 14:30:10）
- `.trae/documents/20261221_模块i_搜索默认免费定稿核对.md`（11,997 B，mtime 14:33:12）
- `.trae/documents/20261221_模块0_版本号1.0.0-i.md`（9,734 B，mtime 14:59:17）
- 三份均：frontmatter 完整（timestamp / issue_id / status / related_files / affected_modules）、status=`已完成`、含第一至四章与验证结果；关键数字与本次独立实测一致（About 4 passed、搜索 31 passed / 86 passed、setup sha、attempt5 结果、`1.0.0-i`）

## 三、FINDINGS（阻断 / 非阻断 / UNDECIDABLE）

### 阻断（FAIL）

- **无。**

### 非阻断

1. **attempt 2 的失败性质（UNDECIDABLE 窄命题）**：日志仅能证明 renderer 阶段原生崩溃 `rc=3221225477 (0xC0000005)`，未出现内存分配失败文案；attempt4 才有明确 `memory allocation of 4951147 bytes failed`。因此“attempt2 构建内存失败”这一具体归因不能由日志独立坐实，只能记为“原生崩溃，疑似资源相关”；不影响最终成功包。
2. **构建元数据 start/end 标签不一致（非阻断）**：`pack_attempt*_meta.json` 的 `timestamp` 与其日志 mtime 一致，为命令**结束**时刻（attempt5 = 14:55:51，与 setup mtime 一致）；`build/REPORT.md` L58 与 `pack_meta.json` 把 attempt5 的 `start` 写成 14:55:51、`end` 写成 ≈14:59:48，比实际滞后约 237s。按 preflight（14:51:49）与 elapsed=237.31s 推断实际开始约 14:51:54、结束 14:55:51。仅元数据标注问题，不影响产物、rc 或耗时。
3. **`-mx=5` 无直接日志 argv（非阻断，证据边界）**：成功日志不打印 7za 命令行；结论由 meta env 覆盖 + app-builder-lib 26.8.1 源码消费路径 + 包体 +4.9026% 三重佐证，而非直接 argv 证据。
4. **out 复用残余风险（非阻断）**：`out/renderer` 来自 attempt3，`out/main|preload|proxy` 来自 attempt4 重建；未做单次全新构建。已尽可核验：时间线、无重写、源 mtime、asar/磁盘 3064 项一致、About 文案命中、定向测试通过。
5. **FileDescription 基线事实（非阻断）**：最终包 `FileDescription=A powerful AI assistant for producer.`（等于 `package.json.description`），非字面 `Eureka Agent`；`ProductName`/`CompanyName` 均为 `Eureka Agent`，且与 h 归档一致，属既有基线。
6. **完整 pre-h 源码 package.json 快照缺失（UNDECIDABLE 窄命题）**：无法从当前仓库独立重放 h 时点全部源码字段；可得最强证据为 h→i asar 包清单仅 version 不同、当前源 package.json 还原 version 后哈希匹配变更档 before 值、以及 mtime/打包日志无写入。嵌套 git 基线为上游 1.9.13 且工作区既有 dirty 修改，不能直接作 h 对比基线。

## 四、未验证边界

- 未运行安装器、未安装、未启动真实打包 app，未验证首次启动、升级/卸载、残留清理。
- 未验证真实 UI 外观（仅源码/入包/定向单测）、多开/新窗口/深隔离 self-iteration/HSG-CUI auxiliary cwd/blackbox 导出/共享核桥端口。
- 未执行真实网络请求、live Python/UI probe。
- 未运行全仓 typecheck/lint；未重跑全部 62 项 postpack 检查（仅独立复核本任务验收项与关键入包一致性）。
- 未重新以 `-mx=9` 打包或执行全新一次性 `electron-vite build`。
- 未逐一核对文档中所有叙述性细节，仅核对存在性、元数据/结构、状态与关键实测数字一致性。

## 五、证据索引（均在 `test_reports/release_1_0_0_i/final_verify/`）

- `REPORT.md`（本报告）
- `audit.py` / `audit_run.log` / `audit_evidence.json`（独立只读审计脚本与完整实测 JSON）
- `setup_versioninfo.json`（i 与 h setup VersionInfo 对照）
- `search_probe.py` / `search_probe.json`（内核默认 free 隔离动态探针）
- `test_results.json`、`vitest_about.log`、`vitest_search.log`、`pytest_search.log`（独立复跑结果与原始日志）
- `package_restore_check.json`（package.json 哈希与版本还原复核）
- `asar_out_vs_disk.json`（asar `out/` 与磁盘 `out/` 逐项对照）
- 参考（非本次写入）：`test_reports/release_1_0_0_i/build/REPORT.md`、`pack_attempt{1..5}.log` / `_meta.json`、`out_reuse_check.json`、`attempt3_state.json`、`postpack_evidence.json`、`.trae/documents/20261221_*.md`
