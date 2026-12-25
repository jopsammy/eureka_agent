# 平台 profile 契约（`scripts/platforms/`）

> **这是契约正本**。面向 macOS / Linux 适配者与其 Agent：读完这一页，你只需要改**自己平台的那一个文件**
> （`scripts/platforms/<os>.js`），不需要改 `scripts/before-pack.js` 的公共逻辑，也不会打地鼠。

## 一、这套东西是什么

打包分支的运行时暂存（`resources/runtime/**` staging）与校验（`assertRuntimeBundle`）
已经从「Windows 硬编码」变成 **platform profile 驱动**：

| 文件 | 角色 | 谁写 |
|---|---|---|
| `scripts/platforms/index.js` | 平台名 → profile 的查表（`get(platformName)`） | 稳定，不动 |
| `scripts/platforms/shared.js` | **跨平台共享**必检清单（`shared.required`，13 条）+ 共用 helper（`mergeRequired` / `collectMirrorMissing` / `validateProfile`） | 稳定，不动 |
| `scripts/platforms/windows.js` | Windows profile（已适配，`supported:true`，`stage:null` → 走 before-pack 内置流程，**参考实现**） | 不动 |
| `scripts/platforms/linux.js` | Linux profile（未适配，`supported:false`） | **Linux 适配者的独占写面** |
| `scripts/platforms/darwin.js` | macOS profile（`darwin` / `mac` 共用；未适配，`supported:false`） | **macOS 适配者的独占写面** |
| `scripts/platforms/selftest.js` | profile 自检（Windows 清单等价性 + 字段齐全 + 无重复 + 报错文案仍在） | 不动，跑它 |

`before-pack.js` 只做三件事：查表 → `supported` 判定（false 就 fail-loud 列出 `missing`）→
有 `stage` 就调用 `stage(api)`，没有就走内置流程。

> **Windows 走 before-pack 内置流程**（`windows.js` 的 `stage: null`），它是「一个可用的 stage 长什么样」的参考。
> 你写 `stage(api)` 时，可以照 `before-pack.js` 里 `stagePythonRuntime / stageRuntimeRootDeps /
> stageRuntimeModules / stageRuntimeModuleMirror / stageRuntimePublic / stageRuntimeTemplates /
> stageRuntimeNode / stageRuntimeGit / writeRuntimeManifest / assertRuntimeBundle` 的调用顺序写。

## 二、profile 字段（`module.exports = { ... }`）

`shared.js` 的 `validateProfile(profile)` 是机器判据（`selftest.js` 与 `packaging-preflight.js` 都用它）。
空数组返回 = 契约齐备。

| 字段 | 类型 | 含义 |
|---|---|---|
| `id` | string | 平台名（与 `before-pack` 传入的 `platformName` 同名：`windows` / `linux` / `darwin`）。`darwin.js` 同时服务 `mac` 别名，`id` 仍是 `darwin`。 |
| `supported` | boolean | `true` = 该平台可 staging / 可打包；`false` = `stageRuntimeBundle` 直接 fail-loud 并把 `missing` 全量打印出来。 |
| `missing` | string[] | 未闭合缺口（人话）。`supported:false` 时**必须非空**；置 `supported:true` 时**必须清空**。 |
| `manifestPlatform` | string | 写进 `resources/runtime/manifest.json` 的 `platform` 字段（如 `win32-x64` / `linux-x64` / `darwin-x64`）。 |
| `runtime` | object | 该平台的组件布局（见 §三）。 |
| `required` | `[label, rel][]` | **平台专属**必检条目（`label` 人话、`rel` 为 `RUNTIME_ROOT` 相对路径，`/` 分隔）。合并规则 = `shared.required` + `profile.required`，按 `rel` 去重、`shared` 优先。 |
| `stage` | `(api) => void` \| `null` | `null` = 走 `before-pack.js` 内置流程（**仅 Windows 允许**）；非 Windows 必须实现函数。 |

### 字段含义要点

- `required` 的 `rel` **是 `resources/runtime` 下的相对路径**（不是仓库根、不是 `cherry-studio-v1.9` 根）。
- `label` 前缀决定 `assertRuntimeBundle` 的报错分类（历史口径，保留）：
  - `mirror/…` → 模块镜像树不完整
  - `git …` → bundled git / GNU bash 不完整
  - `python …` → 随包 Python 三方依赖缺失
  - `runtime root …` → 根级运行依赖缺失
  - `modules/模块i provider_contract` → provider 契约种子来源缺失
  - 其余 → 通用「runtime bundle 不完整」
- 路径一律用 `/` 分隔（`before-pack` 负责转成平台 `path.sep`）；**不要写盘符、绝对路径、反斜杠**。

## 三、`runtime` 子字段

```js
runtime: {
  python: { dir, bin, sitePackages, nativeSuffix, pth },
  node:   { dir, bin },
  git:    { dir, bin, required, extras },
  llama:  { backends, bin },
  tui:    { bin },
  installer: { vcRedist?: { path, minBytes } }   // 非 Windows 可留 {}
}
```

| 子字段 | 含义 | Windows（参考值） | linux / darwin 约定（见 `src/main/services/runtime/runtimePaths.ts`） |
|---|---|---|---|
| `python.dir` | 组件目录（`RUNTIME_ROOT` 相对） | `python` | `python` |
| `python.bin` | 解释器相对 `RUNTIME_ROOT` 的路径 | `python/python.exe`（embeddable 无 `bin/` 子目录；见 `runtimePaths.ts` bundledToolPath） | `python/bin/python3` |
| `python.sitePackages` | 三方依赖落点（给人/给 stage 用） | `python/Lib/site-packages` | `python/lib/python3.13/site-packages`（**待目标机实测**） |
| `python.nativeSuffix` | native 扩展后缀（写 `required` 时对齐） | `.cp313-win_amd64.pyd` | `.cpython-313-x86_64-linux-gnu.so` / `.cpython-313-darwin.so`（**待目标机实测**） |
| `python.pth` | `._pth` 文件路径（CPython embeddable 隔离模式用） | `python/python313._pth` | `null`（无 `._pth`） |
| `node.dir` / `node.bin` | 同上 | `node` / `node/node.exe` | `node` / `node/bin/node` |
| `git.dir` / `git.bin` | 同上 | `git` / `git/cmd/git.exe` | `git` / `git/bin/git` |
| `git.required` | **是否要求随包 git**（false ⇒ `assertRuntimeBundle` 跳过 bundled git 断言） | `true` | `false`（若走系统 git） |
| `git.extras` | 随包 git 的附加必检路径（如 bash/tmp） | `git/usr/bin/sh.exe` 等 4 项 | `[]` |
| `llama.backends` | llama 后端枚举（manifest 的 `components.llama.backends` / `backends` 由它生成） | `['cpu','cuda','vulkan']` | `['cpu','cuda','vulkan']`（按实际产物改） |
| `llama.bin` | llama-server 文件名（拼在 `llama/<backend>/` 下） | `llama-server.exe` | `llama-server` |
| `tui.bin` | `resources/eureka-tui/<tui.bin>` 下的文件名（`before-pack` 的 `default` 也会用它） | `eureka-tui.exe` | `eureka-tui` |
| `installer.vcRedist` | 离线 VC++ 安装器（`path` + `minBytes`）；**省略 = 不写 manifest 的 `vc_redist` 组件、不跑该断言** | `{path:'bin/vc_redist.x64.exe', minBytes:1048576}` | 省略（`installer: {}`） |

`writeRuntimeManifest(platformName)` 会据此生成：`manifest.platform`（= `manifestPlatform`）、
`components.python/node/git`（路径与 `mainBinary` 都取自 profile）、`components.llama.backends`
（枚举取自 `llama.backends`）、`components.vc_redist`（仅当 `installer.vcRedist` 存在）、
`components.tui`（仅当 `resources/eureka-tui/<tui.bin>` 存在）。

### 模块镜像树最小文件清单（由 profile 推导，不用改 `before-pack.js`）

`assertRuntimeBundle()` 的「模块镜像树最小文件」（`MIRROR_MIN_FILES`，各模块镜像目录下必备的关键文件）里，
两条随平台变化的文件名由 profile 推导（`before-pack.js` 的 `mirrorMinFilesFor(profile)`）：

| 模块 | 清单条目 | 推导来源 |
|---|---|---|
| 模块16 TUI | `target/release/<tui.bin>` | `runtime.tui.bin`（Windows `eureka-tui.exe`；Linux / macOS `eureka-tui`） |
| 模块14 native | `cui/native/_cui_native<nativeSuffix>` | `runtime.python.nativeSuffix`（Windows `.cp313-win_amd64.pyd`；Linux / macOS 按实测 `.so`） |

- **把 `runtime.python.nativeSuffix` 置 `""`** ⇒ 该平台不要求模块14 native 扩展（纯 Python fallback 默认路径），该条目被跳过。
- 其余条目跨平台通用，沿用 `before-pack.js` 的 `MIRROR_MIN_FILES`；Windows 推导结果与原常量逐条一致（`selftest.js` 钉死）。
- `manifest.json` 的 `modulesMirror[].keyFiles` 同样使用推导结果。

## 四、`stage(api)` 契约

```js
stage: (api) => { /* 把你的平台运行时暂存到 api.RUNTIME_ROOT 下 */ }
```

`before-pack.js` 的 `stageRuntimeBundle(platformName)` 在 `supported:true` 且 `typeof stage === 'function'` 时，
以 `adapter.stage(createStageApi(platformName))` 调用你的函数（同步调用；返回值忽略）。
`api` 对象的键集合**固定**（`before-pack.__stageApiKeys` 导出，`selftest.js` 断言键齐全）：

| 键 | 类型 | 说明 |
|---|---|---|
| `platformName` | string | 当前平台名（`'linux'` / `'darwin'` …） |
| `profile` | object | 你的 profile 本体（= `platforms/<os>.js` 的 `module.exports`） |
| `RUNTIME_ROOT` | string | `cherry-studio-v1.9/resources/runtime`（**唯一写目标**） |
| `REPO_ROOT` | string | 仓库根（`eureka_agent/`；`modules/` `public/` `.eureka/` 在这里） |
| `ensureDir(dir)` | void | `mkdir -p` |
| `copyTree(src, dest, filter?)` | void | 递归复制（`src` 不存在即 throw）；`filter(src)` 返回 false 跳过 |
| `rmrf(p)` | void | 递归删除（不存在即 no-op） |
| `writeRuntimeManifest(platformName?)` | object | 生成 `resources/runtime/manifest.json`（profile 驱动）；缺省用当前平台 |
| `assertRuntimeBundle(platformName?)` | void | fail-loud 断言（`shared.required` + `profile.required` + 专门断言）；缺省用当前平台 |
| `log(...args)` | void | `console.log` 包装（统一日志出口） |

典型 `stage` 骨架（照 Windows 内置流程的顺序）：

```js
stage: (api) => {
  const { RUNTIME_ROOT, REPO_ROOT, ensureDir, copyTree, rmrf, writeRuntimeManifest, assertRuntimeBundle, log } = api
  ensureDir(RUNTIME_ROOT)
  // 1. python / vendor python-deps / node / git / llama / tui …
  // 2. modules 树（可用 require('../before-pack').runtimeModuleFilter 复用过滤规则）
  // 3. public / templates（.eureka/{rules,skills,agents}）
  // 4. 顺序固定：先 staged 全部素材 → writeRuntimeManifest() → assertRuntimeBundle()
  writeRuntimeManifest()
  assertRuntimeBundle()
  log('runtime stage（linux）：完成')
}
```

> **顺序纪律**：必须「先 staged 全部素材 → `writeRuntimeManifest()` → `assertRuntimeBundle()`」。
> 先断言会在干净 checkout 上因为「manifest.json 尚未生成」而误报。

## 五、适配一个新平台：6 步 checklist

1. **填 `runtime`**：照 §三 把你平台的 `python / node / git / llama / tui / installer` 六项填全
   （字段名不要改；值按目标机实测）。其中 `python.nativeSuffix` 与 `tui.bin` 同时决定镜像树最小文件清单（见 §三「模块镜像树最小文件清单」）；不构建模块14 native 扩展就把 `nativeSuffix` 置 `""`。
2. **填 `required`**：列出你平台的**专属**必检条目（`[label, rel]`，`rel` 相对 `resources/runtime`）。
   **不要重复** `shared.js` 里已有的跨平台条目（重复会被去重，但 selftest 会报「合并后数量不符」）。
3. **写 `stage(api)`**：按 §四 的签名与顺序，把该平台运行时暂存到 `api.RUNTIME_ROOT` 下；
   能做多少做多少，做不了的**写进 `missing` 并保持 `supported:false`**（不许假绿）。
4. **清空 `missing` 并把 `supported` 置 `true`**：只有 §六 的判据全部满足才允许。
5. **跑自检**：
   - `node scripts/platforms/selftest.js`（profile 契约 + Windows 等价性 + api 键）
   - `node --check scripts/platforms/<os>.js`
   - `EUREKA_PREFLIGHT_PLATFORM=<os> node scripts/packaging-preflight.js`（应 PASS；`supported:false` 时是「待适配」WARN 口径）
6. **真机跑一次打包链**（在目标 OS 上 `npm run pack:<os>:<arch>`；本仓库不代跑）。
   在真机跑通之前，`supported` 保持 `false`——**不要**用「按理说能行」把开关拨到 true。

> 适配过程中 **只改 `scripts/platforms/<os>.js`**（必要时把你的实测结论补进本 README 的 §三表格）。
> 遇到 `before-pack.js` 的公共逻辑挡住你时，**不要就地改公共逻辑**——那是契约问题，回报给主线程。

## 六、`supported: false → true` 的判据

三条**全部**满足才允许置 `true`：

1. **`missing` 清空**：`profile.missing.length === 0`（缺口要么填了，要么写明为什么不需要）。
2. **`stage(api)` 已实现**：`typeof profile.stage === 'function'`，且按 §四 的顺序调用
   `writeRuntimeManifest()` → `assertRuntimeBundle()`；`assertRuntimeBundle()` 在目标机上真实通过（不是跳过）。
3. **`selftest` 通过**：`node scripts/platforms/selftest.js` 全绿（该脚本也跑你的 profile 契约校验），
   且 `EUREKA_PREFLIGHT_PLATFORM=<os> node scripts/packaging-preflight.js` 无 FAIL。

补充（不作为硬闸门但请照做）：**目标机实测**过 `pack:<os>:<arch>` 至少一次并留证据；
`manifestPlatform` 与真实产物一致；`installer` 里该有的（签名/公证/打包格式）在 `missing` 里显式登记过。

## 七、不该放进 profile 的东西

- **密钥 / 令牌 / 证书私钥 / 密码**（任何形似 `token` / `secret` / `password` / `key` 的值）
- **绝对路径 / 盘符 / 机器相关路径**（`C:\...`、`/Users/<someone>/...`、UNC 路径）——一律用 `RUNTIME_ROOT` 相对路径
- 本机环境变量名之外的「机器事实」（如某个人的 node 版本、本机 cargo 缓存路径）
- 临时调试开关（要留调试口请用环境变量，如 `EUREKA_SKIP_RUNTIME_STAGE=1`，不要写进 profile）
- 其它平台的数据（Windows 的 `.exe/.pyd` 不要抄进 `linux.js` / `darwin.js`）

## 八、现在跑 `pack:linux:*` / `pack:mac:*` 会发生什么

`cherry-studio-v1.9/package.json` 已加：

```
pack:linux:x64 / pack:linux:arm64 / pack:mac:x64 / pack:mac:arm64
```

`linux.js` / `darwin.js` 目前 `supported:false` ⇒ 这些脚本会在 `before-pack` 的
`stageRuntimeBundle(platformName)` **fail-loud**（列出 `missing` 缺口清单，**不产半包**）。
**这不是能出包**——要等对应 profile 被适配者填完（§五 / §六）之后才通。
仅调试打包流程时可用 `EUREKA_SKIP_RUNTIME_STAGE=1`（跳过 ≠ 通过）。

## 九、自检脚本 `scripts/platforms/selftest.js`

`node scripts/platforms/selftest.js`（退出码 0 = 全绿）断言：

1. **Windows 清单等价性**：`shared.required` + `windows.js` `required` 合并后与
   `git show HEAD:cherry-studio-v1.9/scripts/before-pack.js` 的 `assertRuntimeBundle` 内联
   `const required = [...]` **逐条等价**（条目数 + 集合；基线同时存 `__baseline_windows_required.json` 兜底）。
2. **三个 profile 字段齐全**：`shared.validateProfile()` 对 windows / linux / darwin 均返回空问题数组。
3. **合并无重复**：`shared.required` 与各 `profile.required` 合并没有重复 `rel`。
4. **报错文案关键串仍在**：`before-pack.js` 仍含
   `主进程将无法种子化 provider contract` / `runtime bundle 不完整（fail-loud，不产半包）` /
   `模块镜像树不完整` 等分类文案，且 `stage` api 键集合固定。
