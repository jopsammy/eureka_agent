# PORTING-macOS.md —— 把 Eureka Agent 1.0.0-o 适配到 macOS

> 读者：接手适配的朋友，以及你们自己的 Agent。初写 2026-12-23；平台契约（`cherry-studio-v1.9/scripts/platforms/`）落地后按最新工作区复核更新（§1 / §4 等）。
> 本文自洽，不需要看别的移植文档。所有 `path:line` 证据以本仓当前工作区代码为准，动手前请再核一遍。（2026-12-25 补丁在 `before-pack.js` 加了 `mirrorMinFilesFor`：`>306` 的 before-pack 行号较 2026-12-23 版约 +14~16，以函数名为准。）
> ⚠️ 工具链提示：开发机上的 `python` / `node` 可能指向已安装的 Eureka Agent runtime，不是开发用解释器。
> 命令里请显式用 `python3`、`pnpm`（未装先 `npm i -g pnpm@10.27.0`）、`cargo`，不要依赖裸 `python` / `node`。
> 另需 Xcode Command Line Tools（`xcode-select --install`）：提供 `clang`、系统 `git`、`python3`，Rust/cargo 构建也依赖它。

## 0. 一句话 + 30 分钟起手路径

**你要做的是：把 1.0.0-o 从 Windows-only 适配到 macOS（darwin）。**
平台契约与查表骨架**已经就绪**（见 §4）；macOS 这一侧还差：把 `cherry-studio-v1.9/scripts/platforms/darwin.js` 填实（profile + `stage(api)` + 置 `supported:true`）、macOS 运行时资产、签名/公证链、以及 §4(d) 列出的 dev 侧 / 进程生命周期 / 路径契约。

30 分钟起手路径（`clone → pnpm install → 先 build 各模块 → 再 build cherry`）：

```bash
xcode-select --install   # 若未装；装完再继续
git clone <repo-url> eureka_agent && cd eureka_agent
cd cherry-studio-v1.9 && pnpm install && cd ..   # 若 pnpm 未装：npm i -g pnpm@10.27.0（Node 24 也可 corepack enable；Node ≥25 无内置 corepack）
cd modules/模块8_IDE协同面        && pnpm install && pnpm build && cd ../..
cd modules/模块9_IDE监视宿主      && pnpm install && pnpm build && cd ../..
cd modules/模块12_集群树可视化    && pnpm install && pnpm build && cd ../..
cd modules/模块13_Homura-s-gun锚点契约/ui && pnpm install && pnpm build && cd ../../../..
cd modules/模块16_TUI终端面       && cargo build --release && cd ../..
cd cherry-studio-v1.9 && pnpm build
```

- 预期结果：前 7 步能走通；`pnpm build` 之后若去出包（`pnpm pack:mac:arm64`，或 `pnpm build:mac:arm64`），会在 `before-pack` 的 `stageRuntimeBundle` 被 fail-loud 拦住——这是设计如此（`scripts/platforms/darwin.js` 仍是 `supported:false`，不产半包），照 §4(b) 处理。
- **Node 口径**：`cherry-studio-v1.9/.node-version` = `24.11.1`（已知可行版本：cherry CI 用它、`package.json:10` engines 声明 `>=24.11.1`、Windows 打包机随包 node 也是 v24.11.1）；`>=24.11.1` 是声明下限，更高版本属未验证区（不是已知不可行）。⚠️ Node ≥25 已移除内置 corepack，别再依赖 `corepack enable`；用 `npm i -g pnpm@10.27.0`（`cherry-studio-v1.9/package.json:530` 锁定 `pnpm@10.27.0`）。electron 版本 `41.2.1`（`cherry-studio-v1.9/package.json:319`）。
- **Python 口径**：三种 Python 别混——① 系统 `python3`（Xcode CLT 自带，通常 3.9.x）只用于跑本仓脚本（`start_dev.py` 等），本仓未钉 Python 版本，任意 3.x 可用；② 随包 Python 运行时（3.13，由你的 `stage(api)` 从 python-build-standalone 解到 `resources/runtime/python/`，运行期 `python/bin/python3`）——它必须是 3.13，因为随包 `yaml` / `pydantic_core` 轮子是 cp313；③ 本机 CPython 3.13（仅构建 模块14 native 扩展时需要，可选；纯 Python fallback 是默认路径）。

## 1. 当前状态（2026-12 断面）

| 项 | 状态 | 证据 |
|---|---|---|
| 1.0.0-o 安装包 | 仅 Windows | `README.md:18`「暂时仅支持 Windows」；`README.md:221` 安装包 `Eureka-Agent-1.0.0-o-x64-setup.exe` |
| macOS 出包证据 | **没有**（待做） | `release/` 下只有 `1.0.0-b`~`1.0.0-o` 与 `packaging` / `verification`；`release/1.0.0-o/` 仅 `PACK_REPORT.md`、`pack.log`、`preflight.log` |
| macOS 运行时/安装/首启 | **当前不可判定**（从未在这条链上跑过） | 见 §1.1 未验证清单 |
| Windows 打包链 | 有 | `cherry-studio-v1.9/package.json:25` `pack:win:x64`；`cherry-studio-v1.9/electron-builder.yml:177` `win:` / `:184` `target: nsis` |
| macOS 打包目标配置 + 出包脚本 | 有配置、有脚本（**会 fail-loud**） | `cherry-studio-v1.9/electron-builder.yml:204` `mac:` / `:213-215` dmg+zip / `:206` `notarize: false`；`cherry-studio-v1.9/package.json:29-30` 新增 `pack:mac:x64` / `pack:mac:arm64`——`darwin.js` 仍 `supported:false`，现在跑会在 `before-pack` fail-loud（不产半包） |
| 平台 profile 契约 | 已就绪（macOS 这一格仍未适配） | **契约正本** `cherry-studio-v1.9/scripts/platforms/README.md`；`index.js:5-10` 映射（`darwin` 与 `mac` 都指向 `./darwin`，`:7-8`）+ `:12-19` `get()`；`shared.js:14-27` 跨平台共享必检 13 条 + `:87` `validateProfile` + `:191` `mergeRequired`；`selftest.js` 自检；`__baseline_windows_required.json` 基线 |
| platforms/darwin.js | 在（未适配占位） | `scripts/platforms/darwin.js:12` `id: 'darwin'` / `:13` `supported: false` / `:14-24` `missing`（9 项）/ `:26-39` `runtime` 草案 / `:41-47` `required` 草案（5 条）/ `:48` `stage: null` |
| before-pack 运行时暂存 / 校验 | 已平台化（profile 驱动；Windows 行为零变更） | `cherry-studio-v1.9/scripts/before-pack.js:1297-1304` profile 解析；`:1330` `writeRuntimeManifest(platformName)`；`:1469` `assertRuntimeBundle(platformName)`（`:1473` `shared.required + profile.required` 合并去重）；`:1629-1667` `stageRuntimeBundle` 分派（查表 → `supported` 判定 → 有 `stage` 调 `stage(api)`，否则走内置 Windows 流程） |
| 预检脚本 | 已平台化 | `cherry-studio-v1.9/scripts/packaging-preflight.js:21-24` `EUREKA_PREFLIGHT_PLATFORM` 开关（缺省按当前平台）；`:1598-1637` profile 契约断言。主线程报：windows 侧 `PASS=328 WARN=3 FAIL=2`（2 条 FAIL 是既有 `dist/win-unpacked`、`dist/builder-debug.yml` 未归档）；`EUREKA_PREFLIGHT_PLATFORM=darwin` 为「待适配」口径 `PASS=61 WARN=1 FAIL=0`（以你本地复跑为准） |
| 主进程侧运行时路径解析 | 已有少量平台分支 | `cherry-studio-v1.9/src/main/services/runtime/runtimePaths.ts:151` / `:153` / `:155` / `:163`（非 Windows 期望 `bin/python3`、`bin/node`、`bin/git`、`llama-server`） |
| watcher 后端与引擎路径形态 | 已按平台接缝（还剩 posix 大小写偏差） | `modules/模块9_IDE监视宿主/src/host/engine/backendPin.ts:22-26` 平台表 / `:38-41` `resolveWatcherBackend()`；`watcherPlatform.ts:36-58` 路径接缝；见 §4(c) |

**口径**：macOS 现在是「待做」不是「已坏」。平台契约（profile / `stage(api)` / preflight / 打包脚本）是**给你用的脚手架**，不是移植的成品；看到 Windows 素材形状（`.exe`/`.pyd`/MinGit/vc_redist）是**适配入口**，不是 bug 报告。

### 1.1 当前不可判定（本仓无证据，别当作用结论引用）

- 首次在 macOS 成功出包：当前不可判定（无产物、无日志；`darwin.js` 仍 `stage: null`）。
- dmg / zip 在干净 Mac 上安装与首启：当前不可判定（未验证）。
- `GET /healthz` 在 macOS 打包态返回 200：当前不可判定（未验证；健康判据本身见 `STARTUP.md:23`、`STARTUP.md:176`）。
- 签名 / 公证链：当前不可判定（`electron-builder.yml:206` `notarize: false`；`scripts/notarize.js:9-11` 缺环境变量会静默 return）。
- 真实 provider 调用 / 会话冒烟在 macOS 上：当前不可判定（未验证）。
- `@parcel/watcher` 在 macOS 上接受 `'fs-events'` 的实际行为、APFS 大小写敏感卷上的路径误判面：当前不可判定（只在 Windows 上有过运行证据；单测为桩）。

## 2. 仓库地图（最小必要）

| 路径 | 是什么 | 与移植的关系 |
|---|---|---|
| `cherry-studio-v1.9/` | Electron + React 表现层 + electron-builder 打包（Cherry 1.9.13 定向改造） | 打包主战场。版本 `package.json:3`；包名 `EurekaAgent`（`package.json:2`）；electron `41.2.1`（`package.json:319`）、electron-builder `26.8.1`（`package.json:320`）；hook 入口 `electron-builder.yml:239-242`（beforePack / afterPack / afterSign / artifactBuildCompleted） |
| `cherry-studio-v1.9/scripts/platforms/` | 平台 profile 契约（**先读 `README.md`**）：`index.js` / `shared.js` / `windows.js`（参考实现）/ `darwin.js`（你的独占写面，文件名就是 `darwin.js`）/ `linux.js` / `selftest.js` / `__baseline_windows_required.json` | 运行时暂存与校验的平台入口；见 §4 |
| `modules/` | 20 个模块（模块0–17、模块5p、模块i_EurekaProkaryon） | 其中若干要先 build：模块8 `@eureka/ide-panel`、模块9 `@eureka/watcher-host`（vite alias 指向 `dist/`，`electron.vite.config.ts:61` / `:64` / `:150-151`）；模块12 `@eureka/cluster-tree`（alias 指向 `src/index.ts`，`electron.vite.config.ts:157`）；模块13 UI `@eureka/hsg-ui` 的 `ui/dist/index.js`（跨平台必检 `platforms/shared.js:23`）；模块16 是 Rust TUI（`modules/模块16_TUI终端面/Cargo.toml:2` name = `eureka-tui`）；模块14 `cui/native` 是 PyO3 扩展（`Cargo.toml:2-9`，Windows profile 条目 `platforms/windows.js:54`；镜像最小文件按 `python.nativeSuffix` 推导） |
| `public/` | 三层契约（`schema` / `interface_stub` / `config_template`），**受保护只读** | 不要写；见 §7 |
| `.eureka/` | 产品侧规则（`rules-0`~`rules-8`）、`skills/`、`agents/`（Geass / Homura / GN-004 + `lelouch-a.md` / `schneizel-b.md`） | 打包时生成 `runtime/templates/eureka`，断言 `before-pack.js:1556-1576` |
| `tests/_harness/` | 测试唯一入口适配器 `test_entry_adapter.py`（时间墙 / 资源门 / 证据契约） | 入口层带 `IS_WINDOWS` / `CREATE_NO_WINDOW`（`test_entry_adapter.py:55-57`，无窗旗标已按 `os.name == "nt"` 门控 `:56`），README 写明「Python 3 / Windows」（`tests/_harness/README.md:3`） |
| `mdlt/` | MDLT 机器活测（路由页 `mdlt/SKILL.md`、规则 `mdlt/rules-MDLT.md`、`references/`、`scripts/`） | 可选；出包后做端到端活测时用 |
| `tools/governance-tool/` | 治理工具源（`governance_submit.ts` / `governance_query.ts`） | 随包到 `resources/opencode-tool`，`electron-builder.yml:135-138` |
| 根 `start_dev.py` / `kill_eureka_dev.py` | dev 起停脚本（**不随包**；随包只带 `bridge_guardian.py`，`before-pack.js:479`） | 与打包态无关，但你在 macOS 上本地起 dev 会用到；两者**均未 POSIX 化**（见 §4(d)） |

## 3. 起手命令序列

```bash
# 0) 前置：Xcode CLT、Node 24.11.1（已知可行版本，见上）、pnpm 10.27.0、Rust/cargo、任意 Python 3（系统 python3）
#    三种 Python 别混（详见 §0 的 Python 口径）：系统 python3（跑本仓脚本，任意 3.x）／随包 Python 运行时（3.13，由 stage() 放入
#    resources/runtime/python，因为随包 yaml/pydantic 轮子是 cp313）／本机 CPython 3.13（仅构建 模块14 native 扩展，可选）。
xcode-select -p && node --version && pnpm --version && cargo --version && python3 --version

# 1) clone + 安装表现层依赖
git clone <repo-url> eureka_agent && cd eureka_agent
cd cherry-studio-v1.9 && pnpm install && cd ..   # 若 pnpm 未装：npm i -g pnpm@10.27.0（Node 24 也可 corepack enable；Node ≥25 无内置 corepack）

# 2) 先 build 各模块（dist 不入库：.gitignore:63；缺 dist → cherry 构建失败）
(cd modules/模块8_IDE协同面 && pnpm install && pnpm build)
(cd modules/模块9_IDE监视宿主 && pnpm install && pnpm build)
(cd modules/模块12_集群树可视化 && pnpm install && pnpm build)
(cd modules/模块13_Homura-s-gun锚点契约/ui && pnpm install && pnpm build)
(cd modules/模块16_TUI终端面 && cargo build --release)

# 3) 再 build cherry（generate:openapi + typecheck + electron-vite build；package.json:19）
cd cherry-studio-v1.9 && pnpm build

# 4) dev 冒烟（可选；默认起 Prokaryon 核，端口 23336，健康 GET /healthz 200）
#    注意：start_dev.py 目前仍是 Windows 语义（见 §4(d)），macOS 上未必起得来
cd .. && python3 start_dev.py
curl -s -m 3 http://127.0.0.1:23336/healthz

# 4b) 改 platforms/darwin.js 后必跑（平台契约自检 + 平台口径预检）
node cherry-studio-v1.9/scripts/platforms/selftest.js
EUREKA_PREFLIGHT_PLATFORM=darwin node cherry-studio-v1.9/scripts/packaging-preflight.js

# 5) 出包（macOS 适配完成后才可能成功；现在必被 fail-loud 拦住）
cd cherry-studio-v1.9 && pnpm pack:mac:arm64
```

**本仓打包输入有 3 类不在 GitHub 上**（细节见 §6）：

1. 需要本机 build 的模块产物：模块 8 / 9 / 12 / 13 的 `dist/`、模块 16 的 `target/release/eureka-tui`、模块 14 的 native 扩展（都不入库：`.gitignore:58` / `.gitignore:63`）。
2. 只在 Windows 开发者机器上的依赖仓：`cherry-studio-v1.9/resources/vendor/`（MinGit zip、`vc_redist.x64.exe`、Windows 轮子的 `python-deps`）、`.nodejs/node-v24.11.1-win-x64.zip`（均不入库：`.gitignore:29` / `.gitignore:47`）。
3. 运行时资产：Python 运行时、Node 运行时、llama.cpp 二进制、模型 `qwen2.5-0.5b-instruct-q3_k_m.gguf`（本机 `resources/runtime/` 有 Windows 版，但不入库：`.gitignore:46`）。

### 3.1 仓库与工具链前提（先看这个，否则第一步就可能卡）

- **本仓是 SHA-256 对象格式的 git 仓库**（`git rev-parse --show-object-format` → `sha256`；提交号是 **64 位**，不是 40 位）。
  - **git 需 ≥ 2.29**；太老的 git 连 clone/fetch 都会报 `mismatched algorithms: client sha1; server sha256`。
  - `git clone` 会自动按仓库格式初始化，无需特殊参数。
  - **凡是「按提交 SHA 去 fetch」的工具/脚本会失败**（报 `couldn't find remote ref <64位 sha>`）：最典型是 `actions/checkout@v4`——本仓 CI 已改用 `actions/checkout@v7`（`≥ v6.0.3` 才支持 SHA-256，upstream 见 actions/checkout#1843 / PR #2439）。自己写 CI/脚本（例如给 macOS 打包跑 GitHub Actions matrix）时，请按 **ref（分支/标签）** fetch，不要按 SHA fetch 当 ref。
- **Windows 侧（若矩阵里带 windows job）**：仓库含超 260 字符的中文截图文件名（`cherry-studio-v1.9/**/__screenshots__/**.png`），Windows 需先 `git config --global core.longpaths true` 再 checkout，否则报 `Filename too long`。本仓 CI 的 windows job 已在最前面加了这一步（`.github/workflows/ci.yml`）。
- 已核实的 CI 现状（2026-12-25）：根 `.github/workflows/ci.yml` 三 OS `sanity`（语法门 + 仓面卫生门）与 `pack` 探测 **全绿**（run `51648747306` / `51649067047`）。

## 4. 平台契约（已就绪）+ 你还需要实现的

> **契约正本 = `cherry-studio-v1.9/scripts/platforms/README.md`**（随手打开、随改随读）：profile 字段、`runtime` 子字段、`stage(api)` 键集合与调用顺序、6 步 checklist、`supported:false → true` 判据都在那一页。本节只做「在这个仓里要看的行」的导览。

### (a) 已经备好的（不要重写；`scripts/platforms/` 契约面不要动）

| 东西 | 位置 | 说明 |
|---|---|---|
| 契约正本 | `cherry-studio-v1.9/scripts/platforms/README.md` | 字段含义 / `stage(api)` / 6 步流程 / `supported` 判据；适配中只改 `platforms/<os>.js`，被公共逻辑挡住按「契约问题」回报主线程 |
| 查表 | `scripts/platforms/index.js:5-10`（`map`：`:7-8` 把 `darwin` 与 `mac` 都指向 `./darwin`）、`:12-19`（`get()`） | 返回 `platforms/<os>.js` 的 `module.exports` |
| 跨平台共享必检 | `scripts/platforms/shared.js:14-27`（13 条：`bridge_guardian.py`、模块0 / 模块i / provider_contract、模块17 两项、模块3 投影、模块13 ui dist、模块14 cold_start_v2、`public/schema`、模型、`manifest.json`）、`:36` `collectMirrorMissing`、`:87` `validateProfile`、`:191` `mergeRequired` | 与你的 `profile.required` 合并去重（`shared` 优先） |
| Windows 参考 profile | `scripts/platforms/windows.js:14-67` | `supported:true`（`:16`）、`stage:null`（`:66`，走内置流程）；完整必检 = shared 13 + windows 21（`:42-65`）= 34 条，`selftest.js` 钉死等价性 |
| **你的写面** `scripts/platforms/darwin.js` | `:11-49` | `id: 'darwin'`（`:12`）、`supported: false`（`:13`）、`missing` 9 项（`:14-24`）、`runtime` 草案（`:26-39`）、`required` 草案 5 条（`:41-47`）、`stage:null`（`:48`） |
| 自检 | `scripts/platforms/selftest.js` | 断言 Windows 清单等价性（比 `git show HEAD:...` 或 `__baseline_windows_required.json`，`:48` / `:53`）、三 profile 字段齐全、合并无重复、报错文案仍在、`stage` api 键集合固定 |
| Windows 基线 | `scripts/platforms/__baseline_windows_required.json` | git HEAD 取不到时的兜底基线 |
| `before-pack.js` 参数化 | `before-pack.js:7-8` require platforms/shared；`:1297-1304` `resolvePlatformProfile`；`:1306-1311` `manifestPlatformOf`；`:1330-1467` `writeRuntimeManifest(platformName)`（模型字节 `:1452-1458`、llama backends 取自 profile `:1355-1362`、vc_redist 仅 profile 声明时 `:1426-1433`、tui `:1435-1445`）；`:1469-1586` `assertRuntimeBundle(platformName)`（required 合并 `:1470-1476`、镜像树 `:1479-1485`、报错分类 `:1487-1506`、模型字节 `:1521-1525`、git `:1526-1537`、vc_redist `:1538-1554`、模板 `:1556-1576`） | Windows 行为经 selftest + manifest 口径钉住，公共逻辑不用你动 |
| 入口分派 | `before-pack.js:1629-1667` `stageRuntimeBundle` | `EUREKA_SKIP_RUNTIME_STAGE=1` 逃生门（`:1630-1635`，跳过 ≠ 通过）；`supported:false` → fail-loud 列出 `missing`（`:1637-1643`）；`typeof stage === 'function'` → `adapter.stage(createStageApi(platformName))`（`:1644-1647`）；否则走内置 Windows 流程（`:1648-1666`） |
| `stage(api)` 契约 | `before-pack.js:1588-1627`（键表 `:1601-1612`、`createStageApi` `:1614-1627`） | 固定 10 键：`platformName` / `profile` / `RUNTIME_ROOT` / `REPO_ROOT` / `ensureDir` / `copyTree` / `rmrf` / `writeRuntimeManifest` / `assertRuntimeBundle` / `log` |
| 预检平台开关 | `scripts/packaging-preflight.js:21-24`（`EUREKA_PREFLIGHT_PLATFORM=windows\|linux\|darwin`，缺省按当前平台）；`:1598-1637` profile 契约断言；非 windows 走跨平台通用块（`:1464-1640`，结尾 `:1639` 打摘要） | windows 全量块不动（含 node-pty win32 断言 `:1203`、tui exe `:1205-1206`、MinGit `:1211-1215`——只在 `PLATFORM==='windows'` 跑） |
| 出包脚本 | `cherry-studio-v1.9/package.json:29-30` `pack:mac:x64` / `pack:mac:arm64` | **现在跑会 fail-loud**（`darwin.js` `supported:false`）；不要写成「能出包」 |
| 其余已落地的平台接缝 | watcher：`backendPin.ts` / `watcherPlatform.ts`（§4(c)）；运行时 Windows 常量门控（§4(d)） | 不是你的入口，但要在目标机验行为 |

### (b) 你还要做的具体动作（macOS 侧）

1. **读契约正本** `cherry-studio-v1.9/scripts/platforms/README.md`（字段 / `stage(api)` / 6 步 / `supported` 判据；随改随读）。
2. **填 `scripts/platforms/darwin.js`**（你的独占写面）：
   - `runtime`（`:26-39`）六项按目标机实测改写（`python.sitePackages` `:30`、`python.nativeSuffix` `:31` 明确标了「待目标机实测」——`nativeSuffix` 同时决定模块14 镜像最小文件：不构建 native 扩展就置 `""`；`llama.backends` `:36` 目前是 `['cpu','cuda','vulkan']` 草案——**darwin 没有 cuda/vulkan 的概念**，按实际产物改并同步 `required`）；
   - `required`（`:41-47`）写 macOS 专属必检条目；**不要重复** `shared.js` 已有条目（重复会被去重且 selftest 会报「合并后数量不符」）；
   - `missing`（`:14-24`，9 项，含签名/公证链与安装器链）逐项填平或说明为何不需要后清空；
   - `supported`（`:13`）置 `true`；`stage`（`:48`）写成函数。
3. **实现 `stage(api)`**：按 README §四 的顺序——**先 staged 全部素材 → `writeRuntimeManifest()` → `assertRuntimeBundle()`**（`before-pack.js:1588-1627`）。可 `require('../before-pack')` 复用 `runtimeModuleFilter` / `runtimeAssetFilter` / `RUNTIME_MODULES` / `MIRROR_MODULE_NAMES`（导出见 `before-pack.js:1674-1680`）。
   - 仍按 Windows 写的几处（内置 Windows 流程专用；你的 `stage(api)` 里不要照抄）：
     - 模块镜像树最小文件清单**已按 profile 推导**（`before-pack.js` 的 `mirrorMinFilesFor(profile)`：模块14 用 `runtime.python.nativeSuffix`、模块16 用 `runtime.tui.bin`；Windows 与原 `MIRROR_MIN_FILES` 逐条一致，`selftest.js` 钉死）——**你只要把 `darwin.js` 的这两个字段填对**；不构建模块14 native 扩展（纯 Python fallback）就把 `nativeSuffix` 置 `""`（该条目会被跳过）；
     - `stageVendorPythonDeps`（`before-pack.js:519` 起）把依赖叠到 `pyDir/Lib/site-packages`（Windows 布局），这是内置 Windows 流程用的函数；macOS 要按 `profile.runtime.python.sitePackages` 落；
     - `stagePythonRuntime`（`:470` 起）、`stageRuntimeNode`（`:1029` 起，zip 名写死 `:1032` `node-v24.11.1-win-x64.zip`）、`stageRuntimeGit`、`stageRuntimeVcRedist` 都是 Windows 素材形状（`python.exe` / `.zip` / MinGit / vc_redist）；
     - `collectMirrorEntries`（`:701`）/ `inspectAddedMirrorForbidden`（`:768`）/ `analyzeModuleMirror`（`:858`）写死 `eureka-tui.exe` 判定——**不要复用**；`require('../before-pack')` 可复用 `runtimeModuleFilter` / `runtimeAssetFilter` / `RUNTIME_MODULES` / `MIRROR_MODULE_NAMES` 这些跨平台 helper，模块镜像树自己复制。
4. `node --check cherry-studio-v1.9/scripts/platforms/darwin.js`
5. `node cherry-studio-v1.9/scripts/platforms/selftest.js`（退出码 0 = 全绿）
6. `EUREKA_PREFLIGHT_PLATFORM=darwin node cherry-studio-v1.9/scripts/packaging-preflight.js`：当前是「待适配」口径（`WARN` 1 + 各 missing 记 PASS；主线程报 `PASS=61 WARN=1 FAIL=0`）。置 `supported:true` 后应转走 `:1624-1633` 分支（要求 `stage` 是函数 + api 键齐全）。
7. 真机跑 `cd cherry-studio-v1.9 && pnpm pack:mac:arm64`（现在会在 `before-pack.js:1637-1643` fail-loud 列出 `missing`；`supported:true` 后走你的 `stage(api)`）。
8. **`supported:true` 的判据**（README §六，三条全满足才拨开关）：`missing` 清空 / `stage(api)` 实现且 `assertRuntimeBundle` 在目标机真过（不是跳过）/ `selftest` 全绿且 preflight 无 FAIL。**真机跑通之前保持 `supported:false`**——不要用「按理说能行」把开关拨到 true。
9. `assertNodePtyNative` 已有 Unix 分支（`before-pack.js:141-153`，检查 `prebuilds/darwin-<arch>/node.abi*.node`，或回退 `build/Release/pty.node`）——**不用重写**，但 macOS 当前缺 darwin prebuild（见 §5）。
10. 提醒：`EUREKA_SKIP_RUNTIME_STAGE=1`（`before-pack.js:1630-1635`）只是调试逃生门，**跳过 ≠ 通过**（脚本自己的告警也是这么写的）；不要把带这个变量的包当验收产物。

### (c) watcher：已按平台选 backend + 路径接缝已落地——你要验的是你平台的行为

现状（已落地；不再是「backend 钉死 windows 需要改」）：

- backend 表：`modules/模块9_IDE监视宿主/src/host/engine/backendPin.ts:22-26` `WATCHER_BACKEND_BY_PLATFORM = { win32: 'windows', darwin: 'fs-events', linux: 'inotify' }`；解析函数 `:38-41` `resolveWatcherBackend(platform = process.platform)`（未知平台回落 `'inotify'`，**不回落 `'default'`**）；旧导出名 `WATCHER_BACKEND` 保留（`:44`）。
- 引擎消费：`parcelEngineAdapter.ts:212` / `:221` 传 `resolveWatcherBackend()`；`:117` / `:120` 自检返回的 backend 字面量仍是 `'parcel-windows'`（与 `engineAdapter.ts:17` 的 `'parcel-windows' | 'fs-watch-recursive'` 联合、`shared/protocol.ts:91` 的 `z.enum` 同口径；公共契约镜像在 `public/schema/ide_panel/host_protocol.schema.json:106`——若要新增枚举值，走 `governance_submit(contract)`，不要直改 `public/**`）。
- 路径接缝：`src/host/engine/watcherPlatform.ts:36-39` `toEngineRootPath`（win32 = `toExtendedPathPrefixed`；posix = `normalizePath`）；`:46-49` `stripEngineRootPath`；`:56-58` `joinEnginePath`（win32 反斜杠 / posix 正斜杠）。`parcelEngineAdapter.ts:208` / `:219` 入引擎、`:241` 出引擎、`:203` ignorePaths 条目都走它。
- 平台包名公式 `@parcel/watcher-${process.platform}-${process.arch}`（`parcelEngineAdapter.ts:50-52`）本身通用，不用改；macOS 侧要保证 `@parcel/watcher-darwin-<arch>` 真的被装上（见 §5）。
- 测试：`backendPin.test.ts`、`watcherPlatform.test.ts`、`parcelEngineAdapter.test.ts`（三文件；主线程报 35 passed。本文件不代跑，动手前请在你机器上复跑）。

**已知未闭合（仍在）**：posix 下 `normalizePath` 仍 `toLowerCase()`（`modules/模块9_IDE监视宿主/src/shared/pathNorm.ts:28`）——APFS 默认大小写不敏感时不易炸，但**区分大小写的 APFS 卷**上会误判且 `\\?\` 前缀对 macOS 无意义。偏差登记在 `watcherPlatform.ts:14-18` 文件头，单测 `watcherPlatform.test.ts:25-28` 钉的就是这个现状。

**你要验 / 要做的**：

1. 在 macOS 上实测 `@parcel/watcher` 接受 `'fs-events'` 且自检闭环通过（订阅在拒绝窗内生效 + 事件回环，自检实现 `engineSelfCheck.ts`）。
2. 验 root 入引擎形态（正斜杠、无 `\\?\` 前缀）、ignorePaths 条目与 root 同形（`joinEnginePath`）、事件出引擎形态（`stripEngineRootPath`）——单测已按平台参数化（`parcelEngineAdapter.test.ts:81` 起为平台维用例），真机行为仍要观测。
3. 裁定 posix 大小写敏感偏差（若改 `pathNorm.ts:18-29`，注意 `isUnderRoot` `:32-36`、`relativeToRoot` `:42-48` 及跨模块断言会被牵动）。
4. 若改了引擎/协议面：同步模块9 测试并重新 `pnpm build`（`dist/host` 进 extraResources `electron-builder.yml:129-130`，`dist/index.js` 被 alias 引用 `electron.vite.config.ts:64`）。

### (d) 其余仍属 Windows 语义的地方：已收口什么 / 还归你什么

**已按平台门控（已落地，不改；但你平台上要实测它确实不炸）**：

- `modules/模块i_EurekaProkaryon/session/builtin_tools.py:1109` `_CREATE_NO_WINDOW`、`:2354` `_CREATE_SUSPENDED` 按 `os.name == "nt"` 门控（非 nt 为 0；POSIX 上 `creationflags` 非 0 会 `ValueError`）。
- `modules/模块0_核适配层/f34_eureka_guard_standalone.py:60-69` 与 `f34_hang_guard_standalone.py:40-49` 的 `DETACHED_FLAGS` 同门控（非 nt 为 0）；`kernel_guardian.py:255-261`、`u0_bridge_standalone.py:155-162` 也已是同形。
- `modules/模块i_EurekaProkaryon/session/search_engine.py:38-67`：Trae/VS Code rg 候选路径改为仅 `os.name == "nt"` 生成（`:46` 非 nt 返回空元组）；`:199` `creationflags` 门控；`detect_rg`（`:79-97`）顺序 = `EUREKA_RG_PATH` > `shutil.which('rg')` > 候选。**macOS 上要保证 `rg` 在 PATH 或设 `EUREKA_RG_PATH`**。
- `modules/模块14_崔判官系统/cui/api.py:59-75`：posix 分支补 `XDG_DATA_HOME`（`:71-74`；缺省 `~/.local/share`）。
- `builtin_tools.py:217-221`：bash 工具描述按平台生成（`Windows` / `macOS` / `POSIX`，默认 shell `cmd` 或 `sh`）——描述是平台自适应的；真正要验证的是**执行器**在 macOS 下 `sh` 可用。

**仍归你（尚未改，不要当成已做）**：

- **`start_dev.py`（dev 起核 / 端口 / 进程，未 POSIX 化）**：监听端口 owner 走 `netstat -ano`（`start_dev.py:1029-1046`，`netstat` 在 `:1036`）；结束进程走 `taskkill /PID … /T /F`（`:1065`、`:2352-2353`、`:3647-3648`、`:3694-3695`、`:5160-5161`、`:5275-5276`）；`startupinfo` / `CREATE_NO_WINDOW`（`_NO_WINDOW` 常量 `:886`，`startupinfo` 调用如 `:2373`、`:2497`、`:6415`）——只有少数点位写了 `os.kill(pid, signal.SIGTERM)` 的 else 分支（`:3696-3697`、`:5162-5163`），其余没有 POSIX 路径。macOS 需按 PID 精确 `SIGTERM` → 等待 → `SIGKILL`（仍不要按进程名全局杀）。
- **`kill_eureka_dev.py`（无 POSIX 分支）**：杀法写成逐 PID `taskkill /PID <pid> /F`（头注释 `kill_eureka_dev.py:16`，调用点 `:458`）。
- **AEP 进程树**：`modules/模块i_EurekaProkaryon/aep/job_object.py:11`、`:35` `_ENABLED = os.name == "nt"`，非 Windows 全程 no-op（`:144` / `:167` / `:198` / `:241`）——核被强杀时 AEP shard 子进程**没有** Windows Job Object 那套「父死子灭」保护，macOS 需要等价物（进程组 / 父进程看护）。
- **`LOCALAPPDATA` 其它读点与 macOS 数据目录**：`search_engine.py` 之外的 `LOCALAPPDATA` 读点**尚未全扫**——自己 grep 全仓 `LOCALAPPDATA` 再补。`search_manifest.py:357-371` 的 `_resolve_base()` 已带非 win 分支（`EUREKA_INDEX_DIR` > `EUREKA_USER_DATA_DIR` > nt: `LOCALAPPDATA` > `XDG_CACHE_HOME` > `~/.cache`）——**macOS 目前落 `~/.cache/eureka/...`（能写，但不是 Apple 习惯）；是否改 `~/Library/Caches` 未定**，属于你要裁的事。
- **主进程缓存/工程根路径**：
  - `cherry-studio-v1.9/src/main/services/runtime/packagedPaths.ts:98-115`：`normalizeCacheDirPath()` 的 win / 非 win 分支都在（非 win 走 `:112-113` 的 `startsWith(pathImpl.sep)`），但注释与测试都是 Windows 语义，需补 macOS 单测（拒绝根目录 `/`、相对路径、`__DEFAULT__`）。
  - `packagedPaths.ts:160-175`：打包态默认工程根 = `<documentsPath>/EurekaProjects`，`documentsPath` 空则 `<homedir>/Documents/EurekaProjects`（`:172-174`；macOS 说明 `:166`）。
  - `packagedBootstrap.ts:184-203`：启动时取 `app.getPath('documents')`（`:189`）再算工程根，`:203` 直接 `mkdir -p`。macOS 上 `~/Documents` 受 TCC 保护（`electron-builder.yml:211` 有 `NSDocumentsFolderUsageDescription`）：首次写入会弹授权框，用户拒绝就会失败——建议给默认工程根一个不触发 TCC 的候选（如 `~/EurekaProjects`）或至少把失败显式化。
- **TUI 打开外链**：`modules/模块16_TUI终端面/src/ui/deep_link.rs:94`、`:108-113`（非 Windows 只走 `xdg-open`，`:111`）、`:151-159`（非 Windows 的 `spawn_open`）、`:119`（`EUREKA_REVEAL_OPEN=0` 抑制开关）——**macOS 没有 `xdg-open`**，需要加 `#[cfg(target_os = "macos")]` 分支用 `open <url>`。
- **签名 / 公证链（当前不可判定，需 owner 配合）**：
  - `electron-builder.yml:204-215`：`:205` `entitlementsInherit: build/entitlements.mac.plist`、`:206` `notarize: false`；`:241` `afterSign: scripts/notarize.js`；`build/entitlements.mac.plist:5-12`（allow-jit / allow-unsigned-executable-memory / allow-dyld-environment-variables / disable-library-validation）。
  - `scripts/notarize.js:5-10`（非 darwin 直接 return）、`:9-11`（缺 `APPLE_ID` / `APPLE_APP_SPECIFIC_PASSWORD` / `APPLE_TEAM_ID` 时**静默 return**——看起来像成功其实是未公证）、`:18` 硬编码 `appBundleId: 'com.kangfenmao.CherryStudio'`，与应用 appId `com.eurekaagent.app`（`electron-builder.yml:1`）不一致。
  - **Apple Developer 账号、Developer ID Application 证书、App Store Connect 专用密码只有项目所有者能提供**；拿不到时只能出**未签名/未公证**包（本地验证可用，分发他人会被 Gatekeeper 拦），且必须显式记录「未签名未公证」。
- **平台资产与真机验证**（§5 / §6）：python（darwin arm64/x64）/node/git/llama（先 cpu，可选 metal）/tui/python-deps 的 macOS 版本、`@parcel/watcher-darwin-<arch>` 与 node-pty 的 darwin prebuild 实机核对、以及**真 macOS 上的出包 / 安装 / 首启**（当前不可判定，从未跑过）。
- Linux 专属项（`xdg-open` / `.desktop` / 系统 `~/.config` 等）见 `PORTING-Linux.md`；macOS 不涉及。

## 5. macOS 平台专属待办清单（P0 / P1 / P2）

| 级别 | 待办 | 改动点（path） | 说明 |
|---|---|---|---|
| P0 | Python 运行时换 macOS 版 | `before-pack.js:456-473`（`stagePythonRuntime` 只认 `python.exe`：`:458` / `:462-467`）、`platforms/windows.js:43`（`python/python.exe` 必检） | 来源 python-build-standalone（darwin arm64/x64）；落 `resources/runtime/python/`，运行时期望 `python/bin/python3`（`runtimePaths.ts:151`）；`darwin.js:29` 的 `python.bin` 已是 `python/bin/python3` |
| P0 | python 三方依赖换 macOS wheel | `before-pack.js:504-522`（`stageVendorPythonDeps`：缺目录 `:506-510`、缺条目 `:515-521`、落点写死 `Lib/site-packages` `:522`）、`platforms/windows.js:45-53` | 需含 yaml、`_yaml`、pydantic_core、typing_inspection、annotated_types、typing_extensions（macOS 扩展名 `.cpython-313-darwin.so`）；本机 `resources/vendor/python-deps` 只有 win_amd64（不入库 `.gitignore:47`）；落点按 `darwin.js:30` 的 `sitePackages`（待实测） |
| P0 | Node 运行时换 macOS 版 | `before-pack.js:1029` 起（`:1032` 写死 `node-v24.11.1-win-x64.zip`） | 来源 Node 24 LTS 任意小版本（满足 `>=24.11.1`；24.11.1 只是 Windows 侧钉死版本）darwin-arm64（或 x64）tarball；落 `resources/runtime/node/`，运行时期望 `node/bin/node`（`runtimePaths.ts:153`） |
| P0 | bundled Git 策略 | `before-pack.js:1116-1174`（缺 MinGit 抛 `:1131-1138`）、`platforms/windows.js:60-64`（MinGit 必检）、`before-pack.js:1526-1537`（`git.required === false` 时跳过断言，`:1529`） | MinGit 是 Windows 专用；`darwin.js:35` 已设 `git.required: false`（候选走系统 git，Xcode CLT）。要定「只走系统 git」还是另配随包，并验证运行期取用（`runtimePaths.ts:155`） |
| P0 | llama-server macOS 版（先 cpu，可选 metal） | `platforms/windows.js:36` / `:55-57`、`before-pack.js:1355-1362`（manifest 的 `backends` 取自 profile `llama.backends`） | 目标 `llama/<backend>/llama-server`（无 `.exe`，`runtimePaths.ts:163`）；**darwin 没有 cuda/vulkan**——`darwin.js:36` 的 `['cpu','cuda','vulkan']` 是草案，按实际产物改并同步 `required`（`:41-47`）；`vc_redist` 断言仅 profile 声明 `installer.vcRedist` 才跑（`before-pack.js:1540-1554`），`darwin.js:38` 已是 `{}`（不会触发） |
| P0 | 模型文件 | `before-pack.js:1521-1525`（期望 432,041,824 bytes；`shared.js:26` 的 `model` 条目也会必检） | `qwen2.5-0.5b-instruct-q3_k_m.gguf` 放 `resources/runtime/models/` |
| P0 | `platforms/darwin.js` 的 `stage()` 与 profile | `scripts/platforms/darwin.js:11-49`、`before-pack.js:1629-1667` | 见 §4(a)/(b)；文件名是 `darwin.js`（`index.js:7-8` 把 `darwin` 与 `mac` 都映射到它） |
| P0 | 签名 / 公证链 | `electron-builder.yml:204-215`（`:205` entitlements、`:206` `notarize: false`）、`scripts/notarize.js:5-10` / `:9-11` / `:18`、`electron-builder.yml:241`（afterSign）、`build/entitlements.mac.plist:5-12` | `notarize.js:18` 硬编码 `appBundleId: 'com.kangfenmao.CherryStudio'`，与应用 appId `com.eurekaagent.app`（`electron-builder.yml:1`）不一致；缺 `APPLE_*` 时 `:9-11` 静默 return；**需要 owner 配合**：Apple Developer 账号、Developer ID Application 证书、App Store Connect 专用密码只有项目所有者能提供，拿不到时只能出**未签名/未公证**包（本地验证可用，分发他人会被 Gatekeeper 拦） |
| P0 | node-pty 无 darwin prebuild | `before-pack.js:141-153`、`electron-builder.yml:116`（`npmRebuild: false`） | 实测 `cherry-studio-v1.9/node_modules/@homebridge/node-pty-prebuilt-multiarch/prebuilds/` 本机只有 `linux-arm/arm64/ia32/x64`；darwin 需生成 `prebuilds/darwin-<arch>/node.abi*.node`（经 `pnpm install` / 包自带 `prebuild-install` 流程），或退到 `build/Release/pty.node`；否则打包被 `:144-152` 拦 |
| P0 | `@parcel/watcher` darwin 平台包 | `before-pack.js:66-87`（ripgrep / rtk targets `:66-67`；平台包过滤 `:69-87`）、`electron-builder.yml:104`（asarUnpack） | 需装到 `@parcel/watcher-darwin-arm64`（或 `-x64`）；`asarUnpack` 已覆盖 `node_modules/@parcel/watcher*/**`；注意 `getTargetPackageFilters` 按 `platform/arch` 过滤，别把目标平台包剔掉 |
| P0 | 模块 14 native 扩展 | `platforms/windows.js:54`（Windows 专属条目）；镜像最小文件已按 profile 推导（`before-pack.js:311` `mirrorMinFilesFor`） | 在 macOS 上用 maturin 重 build（`modules/模块14_崔判官系统/cui/native/README.md` 有流程）；无扩展时纯 Python fallback 可用（同 README）——此时把 `darwin.js` 的 `runtime.python.nativeSuffix` 置 `""`（镜像清单的模块14条目被跳过）；构建则按实测填扩展名（草案 `.cpython-313-darwin.so`） |
| P0 | eureka-tui 二进制 | `before-pack.js:1798-1827`（缺则抛 `:1813-1818`）、manifest tui 组件 `:1435-1445` | `cargo build --release`（需 Xcode CLT；目标 `aarch64-apple-darwin` 或宿主默认）产出 `target/release/eureka-tui`；`:1802` 已按 platform 取 `.exe` / 无后缀 |
| P0 | 模块 13 UI dist | `platforms/shared.js:23` | `modules/模块13_Homura-s-gun锚点契约/ui` 需 `pnpm build` 产出 `dist/index.js` |
| P0 | 模块 8 / 9 / 12 产物 | `electron.vite.config.ts:61` / `:64` / `:150-151`（指向模块8 / 9 的 `dist/`）；`:157`（模块12 指向 `src/index.ts`，不是 dist） | `dist` 不入库（`.gitignore:63`），模块8 / 9 必须先 build；镜像树最小文件见 `before-pack.js:285-306`（其中模块14/16 两条已按 profile 推导：`nativeSuffix` / `tui.bin`） |
| P0 | TUI `open` 分支 | `modules/模块16_TUI终端面/src/ui/deep_link.rs:94`、`:108-113`、`:151-159` | macOS 用 `open <url>`，不能用 `xdg-open`（`:111` 当前非 Windows 一律 `xdg-open`） |
| P1 | 出包脚本（已在，仍会 fail-loud） | `cherry-studio-v1.9/package.json:29-30`（`pack:mac:x64` / `pack:mac:arm64`） | 不要写成「能出包」：`darwin.js` `supported:false` ⇒ 现在跑在 `before-pack.js:1637-1643` fail-loud；真机跑通（§4(b) 步骤 8）后才算 |
| P1 | 单架构先出 | `cherry-studio-v1.9/package.json:31`（`build:mac`：`--mac --arm64 --x64` 双架构）vs `:32`（`build:mac:arm64`）/ `:33`（`build:mac:x64`） | 先用单架构（`pack:mac:arm64` 或 `pack:mac:x64`）跑通；universal / 双架构后续再说 |
| P1 | dmg + zip 目标 | `electron-builder.yml:213-217` | 已配置 dmg + zip、`dmg.writeUpdateInfo: false`；需确认 dmg 布局 / 安装步骤 |
| P1 | 数据目录 | `packagedPaths.ts:21-28`（缓存目录配置常量；配置文件是 NSIS 产物，macOS 无）、`packagedBootstrap.ts:141-182`（缓存目录解析） | macOS 上 Electron 默认 userData 在 `~/Library/Application Support/<appName>`（包名 `EurekaAgent`，`package.json:2`）；打包态运行数据统一落 `<EUREKA_USER_DATA_DIR>/eureka`（`packagedBootstrap.ts:205-209`、`packagedPaths.ts:218-224`）——实测实际路径并写进文档 |
| P1 | `Documents` 与 TCC | `packagedPaths.ts:160-175`、`packagedBootstrap.ts:184-203`、`electron-builder.yml:211` | 见 §4(d) |
| P1 | 进程树清理 | `job_object.py:35`、`kill_eureka_dev.py:458`、`start_dev.py:1065` 等 | 见 §4(d) |
| P1 | `portSpectrum` 的 darwin 分支 | `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:322-328` | 旧核探测 bin 名 `opencode-darwin-arm64`（`:327`）写死 arm64，x64 Mac 会错；需要按 `process.arch` |
| P2 | dev 起脚本的 `python` 命令名 | `cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts:138`（dev 默认 `python`） | macOS 上常是 `python3`（或 Xcode CLT 的 python3）；设 `EUREKA_PYTHON` 覆盖（`:141`）或建 venv |
| P2 | 预检脚本（已平台化，仍要按平台口径看） | `packaging-preflight.js:21-24`、`:1203`（node-pty win32）、`:1205-1206`（tui exe）、`:1211-1215`（MinGit）、`:1464-1640`（非 windows 通用块） | Windows 专属断言只在 `PLATFORM==='windows'` 跑；macOS 跑 `EUREKA_PREFLIGHT_PLATFORM=darwin` 目前是「待适配」口径——出包前以你平台口径的 preflight 为准 |
| P2 | 测试入口适配器 | `tests/_harness/test_entry_adapter.py:55-57`、`tests/_harness/README.md:3` | 跑通道 A/B 前核对 macOS 下无窗旗标（`:56` 已是 `os.name=="nt"` 门控→0）、`which` 解析等 |
| P2 | 模块 9 watcher（已接缝） | `backendPin.ts:22-44`、`watcherPlatform.ts:36-58`、`pathNorm.ts:18-29` | 见 §4(c)：还剩 posix 大小写敏感偏差与真机 backend 实测 |
| P2 | 登录项/菜单文案 | `cherry-studio-v1.9/src/main/services/AppService.ts:27`（`setLoginItemSettings` 用于 win/mac） | macOS 走系统登录项 API；核对菜单/关于页仍写 Cherry 的文案（`BackupManager.ts:152` 等） |

## 6. 出包要点：缺什么、从哪来、放哪

> 下面「不入库 / 只有 Windows 版」的资产目前都不在 GitHub 上，需 owner 提供或你自己准备。缺失会被 `assertRuntimeBundle`（`before-pack.js:1469-1586`；必检 = `shared.js:14-27` 的 13 条 + profile `required`，合并见 `before-pack.js:1473`）fail-loud 拦住。`platforms/darwin.js` 仍是 `supported:false` 时，会先在 `before-pack.js:1637-1643` 被拦。

| 资产 | 现状 | 来源（macOS） | 落点 | 校验 / 证据 |
|---|---|---|---|---|
| Python 运行时 | 仓内 `assets/build-assets/python-embed/` 与 `python-3.13.5-embed-amd64.zip` 是 Windows embeddable（含 `.pyd`/`.dll`） | python-build-standalone（darwin arm64/x64） | `cherry-studio-v1.9/resources/runtime/python/`（期望 `bin/python3`） | `before-pack.js:456-473`、`platforms/windows.js:43`、`runtimePaths.ts:151` |
| Python 三方依赖 | 不入库（`.gitignore:47`）；本机 `resources/vendor/python-deps/site-packages` 只有 win_amd64 轮子 | macOS 平台 wheel（CPython 3.13，`macosx_*_arm64` / `x86_64`） | `resources/vendor/python-deps/site-packages` → 叠入 `runtime/python/.../site-packages`（`before-pack.js:504-522`；macOS 落点按 `darwin.js:30`） | `before-pack.js:504-522`、`platforms/windows.js:45-53` |
| Node 运行时 | `.nodejs/node-v24.11.1-win-x64.zip` 不入库（`.gitignore:29`） | Node 24 LTS 任意小版本（满足 `>=24.11.1`）darwin-arm64（或 x64）tarball | `resources/runtime/node/`（期望 `bin/node`） | `before-pack.js:1029`、`platforms/windows.js:44`、`runtimePaths.ts:153` |
| Git | MinGit 仅 Windows（`resources/vendor/MinGit-2.56.1.2-64-bit.zip` 不入库） | 系统 git（Xcode CLT），或自备随包 git | `runtime/git/` 或显式系统 git（`darwin.js:35` `required:false`；`EUREKA_ALLOW_SYSTEM_GIT=1`） | `before-pack.js:1526-1537`、`platforms/windows.js:60-64`、`runtimePaths.ts:155` |
| llama.cpp | 本机只有 Windows `llama/{cpu,cuda,vulkan}/llama-server.exe`（不入库） | llama.cpp releases 的 macOS 构建（先 cpu；metal 可选） | `resources/runtime/llama/<backend>/llama-server` | `platforms/windows.js:36` / `:55-57`、`before-pack.js:1355-1362`、`runtimePaths.ts:163` |
| 模型 | 本机有但 `.gitignore:46` 不入库 | HuggingFace `Qwen/Qwen2.5-0.5B-Instruct-GGUF` 的 `qwen2.5-0.5b-instruct-q3_k_m.gguf` | `resources/runtime/models/` | 字节数必须 = 432,041,824（`before-pack.js:1521-1525`；`shared.js:26`） |
| `vc_redist.x64.exe` | 不入库（`.gitignore:47`） | Windows 专用，macOS 不需要 | 无 | 断言 `before-pack.js:1538-1554` 仅当 profile 声明 `installer.vcRedist` 才跑（`darwin.js:38` 是 `{}`，不触发）；manifest `before-pack.js:1426-1433` 同 |
| eureka-tui | 不入库（`.gitignore:58`），需本机 build | `cd modules/模块16_TUI终端面 && cargo build --release` | `modules/模块16_TUI终端面/target/release/eureka-tui` → 脚本复制到 `resources/eureka-tui/eureka-tui` | `before-pack.js:1798-1827` |
| 模块 8/9/12/13 dist | 不入库（`.gitignore:63`） | 各模块 `pnpm build` | 各模块 `dist/`（模块 13 在 `ui/dist/`） | `electron.vite.config.ts:61` / `:64` / `:150-151` / `:157`；`platforms/shared.js:23`；`before-pack.js:295-300` |
| 模块 14 native | 本机文件是 `.cp313-win_amd64.pyd` | macOS 上用 maturin 重 build（`modules/模块14_崔判官系统/cui/native/README.md`） | `modules/模块14_崔判官系统/cui/native/`（扩展名 `.so`） | `platforms/windows.js:54`（Windows 专属）；镜像最小文件按 `darwin.js` 的 `python.nativeSuffix` 推导（`before-pack.js:311`）；不构建则 `nativeSuffix: ""` |
| watcher host | 本机有 `dist/host`（不入库） | 模块 9 `pnpm build` | `../modules/模块9_IDE监视宿主/dist/host` → 包内 `resources/watcher-host/` | `electron-builder.yml:129-130` |
| 治理工具 | `tools/governance-tool/`（filter 只带两文件） | 仓内源码 | 包内 `resources/opencode-tool/`（仅 `governance_submit.ts` / `governance_query.ts`） | `electron-builder.yml:135-138` |
| `.eureka` 模板 | 由 `before-pack` 从 `.eureka/` staging（排除开发侧打包 skill） | 仓内 `.eureka/` | `resources/runtime/templates/eureka/` | `before-pack.js:1556-1576`（rules `:1556-1559` + Geass/Homura/GN-004 `prompt.md` + `lelouch-a.md` / `schneizel-b.md` `:1562-1576`） |
| 签名/公证凭据 | 无 | Apple Developer 账号（**只有 owner 能提供**）：`APPLE_ID`、`APPLE_APP_SPECIFIC_PASSWORD`、`APPLE_TEAM_ID` + Developer ID Application 证书 | 环境变量 / 钥匙串；不进仓、不进日志 | `scripts/notarize.js:9-11`、`:18`；`electron-builder.yml:205-206` |

- 若你 clone 后没有 `tools/governance-tool/`，说明这次迁移没进你拿到的提交：向 owner 提 issue 要它，**不要**退回旧路径。
- `runtime/` 目录完全由 `before-pack` 生成（`.gitignore:46`），不要手改后被覆盖；要改就改 `stage(api)` 或对应 profile。

## 7. 禁区

- **`public/**` 受保护**：非 Geass 写被工具层拒绝（`path_not_allowed`），契约变更走 `governance_submit(contract)` → Geass；被拒后不要重试、不要换 bash 绕过、不要回退为直写。
- **`.eureka/rules/**` 与根 `AGENTS.md`** 是受保护行为面：动手前先请示人类；`.eureka/**` 其他子路径有写白名单，别越界写（见根 `AGENTS.md` §4.1.1）。
- **`.eureka/.anchors/` 正式区只归 Homura 写**：状态锚点/冻结锚点要经「草稿 → 提呈 → Homura 固定」，不要直接写。
- **写面 = `scripts/platforms/darwin.js`**：`scripts/platforms/` 的契约面（`shared.js` / `windows.js` / `index.js` / `selftest.js` / `README.md`）不要动（写面 = `scripts/platforms/darwin.js`）；`before-pack.js` 的公共逻辑同样不要改。若仍被 `before-pack.js` 里残留的 Windows 硬编码挡住，按此清单定性处理并在 PR 说明（口径已收窄为「契约公共面不动」）：`stageRuntimeNode`（`~:1029`，node zip 名 `:1032`）、`stagePythonRuntime`（`~:470`，只认 `python.exe`）、`stageVendorPythonDeps`（`~:519`，落 `Lib/site-packages`）、`collectMirrorEntries`（`~:701`）/ `inspectAddedMirrorForbidden`（`~:768`）/ `analyzeModuleMirror`（`~:858`）（写死 `eureka-tui.exe` 判定，**`stage(api)` 不要复用它们**）。模块镜像最小文件清单已按 profile 推导（`mirrorMinFilesFor` `:311`），无需改 `before-pack.js`。
- **不要把 Windows 假设复制到 macOS 分支**：盘符 `X:\` 与 UNC（`packagedPaths.ts:108-111`）、`\\?\` 前缀与反斜杠（`pathNorm.ts:79`）、小写化（`pathNorm.ts:28`）、`cmd` 默认 shell（`builtin_tools.py:221`）、`taskkill`（`kill_eureka_dev.py:458`、`start_dev.py:1065`）、`curl.exe`（`portSpectrum.ts:282`）、`xdg-open`（`deep_link.rs:111`）。
- **不要伪造签名/公证，也不要把 Apple 凭据写进仓或日志**：`notarize.js:9-11` 缺变量会静默跳过（看起来像成功其实是未公证），别把「脚本没报错」当公证完成。
- **跳校验 ≠ 通过**：`EUREKA_SKIP_RUNTIME_STAGE=1`（`before-pack.js:1630-1635`）只用于调试；不许拿它打出的包去验收。也不要把 `supported:true` 当「按理说能行」的开关（判据见 §4(b) 步骤 8）。
- **不要直接 push `main`**：开分支 `port/darwin`，提 PR。按本仓变更纪律，改代码前先写变更档（`.eureka/documents/YYYYMMDD_模块N_变更简述.md`），改完在档里写实际修改与验证结果。
- **不要把构建产物提交进仓**：`dist/`、`target/`、`resources/runtime/`、`resources/vendor/`、`.nodejs/` 都被 `.gitignore` 忽略（`:29` / `:46-49` / `:58` / `:63`）；要发布就出安装包。
- **公开仓边界**：公开仓只有 `.eureka/rules/` 这一套产品侧规则（`.eureka/rules/rules-0.md` 等）；`.opencode/` 是开发机本地脚手架，不入公开仓（`.gitignore:75`），任何文档和代码都不要引用它。
- **不要用「按进程名杀」做清场**（`kill_eureka_dev.py:16`、`start_dev.py` 头部已改为按端口 owner 精确清理）：只按自己的 PID / 端口 owner。

## 8. 验收（完成标准）

一个 macOS 移植只有下面全勾上才算闭合（当前全部未勾，属「待做」）：

- [ ] 平台 profile 契约：`node cherry-studio-v1.9/scripts/platforms/selftest.js` 退出码 0；`EUREKA_PREFLIGHT_PLATFORM=darwin node cherry-studio-v1.9/scripts/packaging-preflight.js` 无 FAIL；`scripts/platforms/darwin.js` `supported:true` 且 `missing` 已清空（判据见 §4(b) 步骤 8）
- [ ] `cd cherry-studio-v1.9 && pnpm build` 成功（openapi + typecheck + electron-vite build 全过，`package.json:19`）
- [ ] `pnpm pack:mac:arm64`（或 `x64`）成功出包（dmg + zip；`electron-builder.yml:213-215`），产物在 `cherry-studio-v1.9/dist/`
- [ ] 安装成功：挂载 dmg 拖入 `/Applications`（zip 解压也可）
- [ ] 首启不阻断：进程起来、不报 `packaged_runtime_missing`（`electron-builder.yml:148-149` 提到此阻断码）、首启初始化不崩（未签名/未公证时需确认本地放行路径）
- [ ] `GET /healthz` 返回 200：核端口 23336（或 `EUREKA_KERNEL_PORT`），见 `STARTUP.md:23`、`STARTUP.md:176`
- [ ] 冒烟：打开应用 → 开一个会话（或打开工作台）能正常交互
- [ ] 冒烟（推荐）：现代终端窗口（eureka-tui）能打开（`before-pack.js:1798-1827`、`electron-builder.yml:142-143`）
- [ ] （要对外分发时）签名 + 公证完成，且 bundle id 是 `com.eurekaagent.app`（`electron-builder.yml:1`；对照 `scripts/notarize.js:18`）；否则显式记录「未签名未公证」
- [ ] 证据留档：出包日志、`GET /healthz` 输出、首启截图或日志、冒烟步骤记录，落 `release/<version>/` 或 `evidence/` 并写清版本号

## 9. 【给 Agent】可直接当任务 prompt 用的清单

```text
目标：把 Eureka Agent 1.0.0-o 从 Windows-only 适配到 macOS（darwin），并完成 §8 验收。
工作分支：port/darwin（禁直推 main）。先写变更档 .eureka/documents/YYYYMMDD_模块N_变更简述.md 再改代码。

先读这些文件（按顺序，读原文）：
- README.md、STARTUP.md、AGENTS.md（规则入口）
- cherry-studio-v1.9/scripts/platforms/README.md（契约正本，随改随读）
- cherry-studio-v1.9/scripts/platforms/{index,shared,windows,darwin,selftest}.js
- cherry-studio-v1.9/scripts/before-pack.js（重点 60-160、285-306、456-540、989-1037、1116-1204、1297-1467、1469-1586、1588-1673、1790-1831）
- cherry-studio-v1.9/scripts/packaging-preflight.js（21-24、1598-1637、1464-1640）
- cherry-studio-v1.9/electron-builder.yml（94-116、120-175、177-236）、build/entitlements.mac.plist
- cherry-studio-v1.9/scripts/notarize.js
- cherry-studio-v1.9/package.json（scripts 段 12-36）
- cherry-studio-v1.9/src/main/services/runtime/{runtimePaths.ts,packagedPaths.ts,packagedBootstrap.ts}
- modules/模块9_IDE监视宿主/src/host/engine/{backendPin.ts,watcherPlatform.ts,parcelEngineAdapter.ts,engineAdapter.ts}、src/shared/pathNorm.ts
- modules/模块i_EurekaProkaryon/session/{builtin_tools.py,search_engine.py,search_manifest.py}、aep/job_object.py
- modules/模块0_核适配层/{f34_eureka_guard_standalone.py,f34_hang_guard_standalone.py}
- modules/模块14_崔判官系统/cui/api.py
- kill_eureka_dev.py、start_dev.py（Windows 假设清单）、modules/模块16_TUI终端面/src/ui/deep_link.rs

硬约束：
- 只改 macOS 分支内的文件；platforms 契约只改 scripts/platforms/darwin.js（契约面 shared/windows/index/selftest/README 不要动；before-pack.js 仅按 §7 清单处理残留 Windows 硬编码）；
  public/** 只读（变更走 governance_submit(contract)）；.eureka/rules/** 与根 AGENTS.md 改动先请示；.eureka/.anchors/ 正式区不直写。
- 不许用 EUREKA_SKIP_RUNTIME_STAGE=1 打验收包；不许为了“先过”删掉 assertRuntimeBundle 的 fail-loud 语义；
  supported:true 须满足 platforms/README.md §六 三条判据（真机跑通之前保持 false）。
- 不许伪造签名/公证结论；缺 Apple 凭据就如实标「未签名未公证」并向 owner 要。
- 不提交 dist/ target/ resources/runtime/ 等忽略产物；不引用开发机本地脚手架路径（那份不入公开仓）。
- 本仓是 SHA-256 对象格式仓库（提交号 64 位）：git 需 ≥ 2.29；CI/脚本按 ref fetch，别按提交 SHA fetch（`actions/checkout@v4` 会失败，需 ≥ v6.0.3；本仓已用 `@v7`）。Windows 上先 `git config --global core.longpaths true` 再 checkout（`__screenshots__` 长文件名）。详见 §3.1。

可算判据（逐条给命令与输出，缺一不可）：
1) 平台 profile 自检：node cherry-studio-v1.9/scripts/platforms/selftest.js → 退出码 0；
   EUREKA_PREFLIGHT_PLATFORM=darwin node cherry-studio-v1.9/scripts/packaging-preflight.js → 无 FAIL
2) 模块产物存在：modules/模块8_IDE协同面/dist/index.js、模块9_IDE监视宿主/dist/host、模块12_集群树可视化/dist、模块13_Homura-s-gun锚点契约/ui/dist/index.js、模块16_TUI终端面/target/release/eureka-tui
3) cherry 构建返回 0：cd cherry-studio-v1.9 && pnpm build
4) 出包返回 0 且生成安装包：pnpm pack:mac:arm64；ls cherry-studio-v1.9/dist/*.dmg cherry-studio-v1.9/dist/*.zip
5) 运行时校验自带日志出现（before-pack.js:1583 的既有日志）：runtime bundle 校验通过，且后续断言不因 .exe 清单失败
6) 首启后：curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:23336/healthz → 200
7) 冒烟：会话可创建并收到回复（或工作台页面可打开），记录步骤与截图/日志路径
8) node-pty 原生件：ls cherry-studio-v1.9/node_modules/@homebridge/node-pty-prebuilt-multiarch/prebuilds/darwin-$(node -p process.arch)/node.abi*.node 有输出（或 build/Release/pty.node 存在）

常见报错 → 排查索引：
- “runtime stage：darwin 尚未适配。缺：…” → before-pack.js:1637-1643；填 scripts/platforms/darwin.js 的 runtime/required、实现 stage(api)、清空 missing 后置 supported:true（照 platforms/README.md）
- “缺少 Python 运行时（…/python/python.exe）” → before-pack.js:462-467；stagePythonRuntime 只认 python.exe（macOS 要自己 stage）
- “缺少 Node zip（…/.nodejs/node-v24.11.1-win-x64.zip）” → before-pack.js:1018-1021
- “缺少 bundled Git（…/git/cmd/git.exe）” → before-pack.js:1531-1537；darwin.js:35 已设 git.required:false 不会触发，要随包再改回 true
- “缺少随包 VC++ 离线安装器” → before-pack.js:1541-1548；仅 profile 声明 installer.vcRedist 才跑（darwin.js:38 已是 {}）
- “缺少随包 Python 三方依赖目录/不完整” → before-pack.js:505-521
- “模型大小不符（期望 432041824）” → before-pack.js:1523-1525；重新取 GGUF 并校验字节
- “node-pty 原生件缺失（darwin/arm64 或 darwin/x64）” → before-pack.js:144-153；见 §5 node-pty 行（本机 prebuilds 只有 linux-*）
- “缺少目标平台 eureka-tui 二进制” → before-pack.js:1813-1818；去模块16 cargo build --release
- 模块9 测试 backendPin / watcherPlatform 断言失败 → backendPin.ts:22-44、watcherPlatform.ts:36-58、pathNorm.ts:18-29；见 §4(c)
- vite alias 报找不到 modules/模块8|9 的 dist → 先 build 对应模块（electron.vite.config.ts:61/64/150-151；模块12 指向 src/index.ts 是 :157）
- 公证没有任何输出、dist 里产物没有公证票 → notarize.js:9-11（缺 APPLE_* 会静默 return）、notarize.js:18（bundle id 错）、electron-builder.yml:206（notarize:false）
- Gatekeeper 提示「无法验证开发者 / 已损坏」→ 未签名/未公证；先记录状态，向 owner 要证书；不要伪造
- TUI 点“reveal”没反应 → deep_link.rs:111 走了 xdg-open；macOS 需要加 `open` 分支
- dev 起不来报 python 不存在 / taskkill 不存在 / netstat 不存在 → BridgeProcessManager.ts:138、start_dev.py:886/1036/1065、kill_eureka_dev.py:458；见 §4(d)

何时停下来问 owner（不要自行裁决）：
- 需要 Apple Developer 账号 / Developer ID 证书 / App Store Connect 专用密码（只有 owner 能提供）；
- 需要修改 public/** 契约、.eureka/rules/**、根 AGENTS.md；
- 需要改 scripts/platforms 的契约面（shared.js / windows.js / index.js / selftest.js）或给 host_protocol.schema.json 加 backend 枚举值；
- 需要决定“先只出 arm64 还是双架构”、“未签名未公证包能不能对外发”、“随包 git 还是只走系统 git”、“llama 先出 cpu 还是带 metal”、“索引缓存是否改 ~/Library/Caches”；
- 发现本清单里的事实与仓库实际代码不一致（例如行号/行为漂移）；
- 任何会改变默认端口、共享核/桥布局或用户数据位置的取舍。
```

---

### 附：本文引用的事实核对表（初写 2026-12-23；平台契约落地后复核）

- `cherry-studio-v1.9/scripts/platforms/` 目录内容：`README.md`、`index.js`、`shared.js`、`windows.js`、`linux.js`、`darwin.js`、`selftest.js`、`__baseline_windows_required.json`。
- `darwin.js`：`id: 'darwin'`（:12）、`supported: false`（:13）、`missing` 9 项（:14-24）、`required` 5 条草案（:41-47）、`stage: null`（:48）；`linux.js`：`supported: false`（:13）、`missing` 8 项（:14-23）、`stage: null`（:47）。
- 模型文件本机字节数 432,041,824；`resources/runtime/manifest.json` 的 `platform` 为 `win32-x64`。
- `node_modules/@homebridge/node-pty-prebuilt-multiarch/prebuilds/` 本机只有 `linux-arm` / `linux-arm64` / `linux-ia32` / `linux-x64` 四个目录，**没有** `darwin-*`（macOS 的出包前必须补）。
- 本机 `resources/vendor/`：`MinGit-2.56.1.2-64-bit.zip`、`vc_redist.x64.exe`、`python-deps/`（均不入库）。
- 预检计数为主线程在 Windows 开发机上的读数（windows `PASS=328 WARN=3 FAIL=2`；`EUREKA_PREFLIGHT_PLATFORM=darwin` `PASS=61 WARN=1 FAIL=0`；linux `PASS=60 WARN=1 FAIL=0`）——本文件不代跑，以你复跑为准。
- watcher 三个测试文件（`backendPin.test.ts` / `watcherPlatform.test.ts` / `parcelEngineAdapter.test.ts`）主线程报 35 passed——本文件不代跑。
