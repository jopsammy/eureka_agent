# 1-01a · 构建流水线与产物骨架 —— 现状审计 + 骨架方案 + sha256 机制

> **子点**：1-01a（PKG 打包分发 8 子点之一，门前可做项）
> **归属**：F702 面-A 门与预置面 · 叶（1-01 门前子点 = a/c/e + 骨架）
> **写面**：只读审计 + 证据文档，**未改 `cherry-studio-v1.9/` 任何源文件**
> **三值**：见 §六（当前 = `未闭合`）

---

## 一、审计对象与证据来源（只读）

| 对象 | 路径 | 指纹（sha256） |
|---|---|---|
| 包声明 / scripts / version | `cherry-studio-v1.9/package.json` | `d8baf09d…8189c4` |
| 打包配置 | `cherry-studio-v1.9/electron-builder.yml` | `338d181e…8ec0a19` |
| 构建配置 | `cherry-studio-v1.9/electron.vite.config.ts` | `09028312…ca054f` |
| 签名钩子 | `cherry-studio-v1.9/scripts/win-sign.js` | `bef3daea…750a1e4` |
| 打包前钩子 | `cherry-studio-v1.9/scripts/before-pack.js` | `8c3316c8…82ea8a8` |
| 打包后钩子 | `cherry-studio-v1.9/scripts/after-pack.js` | `f0aa503b…57f007b` |
| 产物改名钩子 | `cherry-studio-v1.9/scripts/artifact-build-completed.js` | `ce77e087…54954832` |
| NSIS include | `cherry-studio-v1.9/build/nsis-installer.nsh` | `0984c5e6…33a0929` |

> 完整指纹见 `evidence/config-fingerprint.txt`（可 `Get-FileHash` 复算）。

---

## 二、构建流水线现状审计表（关键项）

### 2.1 构建命令链（`package.json.scripts`）

| 环节 | 命令 | 说明 |
|---|---|---|
| 纯前端构建 | `build` = `npm run generate:openapi && npm run typecheck && electron-vite build` | 产出 `out/{main,preload,renderer,proxy}` |
| 目录打包（不装） | `build:unpack` = `dotenv npm run build && electron-builder --dir` | 得未签名 app 目录 |
| Windows 安装产物 | `build:win:x64` = `dotenv npm run build && electron-builder --win --x64` | NSIS + portable |
| 双架构 | `build:win` = `... --win --x64 --arm64` | 两架构 |
| 发行版本号推进 | `release` = `node scripts/version.js` | `pnpm version` + git commit + tag |
| typecheck 分片 | `typecheck:node` / `typecheck:web`（`tsgo --noEmit`）+ ai-core typecheck | 构建前置门 |

> ⚠️ 观测事实：`generate:openapi` 依赖 `tsx` 执行 `scripts/generate-openapi-spec.ts`；`build:win*` 经 `dotenv` CLI 注入 `.env`。**当前 `.env` MISSING**（见 `evidence/env-snapshot.txt`）→ 如实记为前置缺口，非本叶修复项（属 build config 写面，可门前后续补；本叶不改）。

### 2.2 `electron-builder.yml` 关键项

| 项 | 值 | 影响 |
|---|---|---|
| `appId` | `com.eurekaagent.app` | 应用标识（升级/卸载身份锚） |
| `productName` | `Eureka Agent`（带空格） | 产物名会含空格，被 `artifact-build-completed.js` 替换为 `-` |
| `win.target` | `nsis` + `portable` | 两类产物 |
| `win.artifactName` | `${productName}-${version}-${arch}-setup.${ext}` | 版本注入产物名 |
| `nsis.artifactName` | `${productName}-${version}-${arch}-setup.${ext}` | 同上 |
| `portable.artifactName` | `${productName}-${version}-${arch}-portable.${ext}` | 同上 |
| `win.executableName` | `Eureka Agent`（带空格） | exe 名 |
| `win.signtoolOptions.sign` | `scripts/win-sign.js` | 签名钩子（见 1-01e） |
| `win.verifyUpdateCodeSignature` | `false` | 更新签名校验关闭（发行安全项，1-01e 关注） |
| `nsis.oneClick` | `false`（`allowToChangeInstallationDirectory: true`） | 可选安装目录 |
| `nsis.include` | `build/nsis-installer.nsh` | VC++ redist / 架构兼容检查 |
| `asarUnpack` | proxy / resources / `.metal` / sharp / claude-agent-sdk / ripgrep / @parcel/watcher / node-pty | 原生件显式解包 |
| `extraResources` | `../modules/模块9_IDE监视宿主/dist/host → watcher-host`；`../.opencode/tool → opencode-tool`（filter 两治理工具） | **跨仓相对路径**，打包前须存在 |
| 钩子 | `beforePack`/`afterPack`/`afterSign`/`artifactBuildCompleted` | 见下 |

> **打包面关键缺口（1-01c 强相关，此处只登记）**：`extraResources` **未包含** `modules/模块0_核适配层`（Python 桥）与 Python 运行时；`BridgeProcessManager.ts`（门后 1-01b 范围）当前按 `<projectRoot>/modules/模块0_核适配层` + `python` 解释器 spawn → **安装包里根本没有桥与 python**。现状注释（electron-builder.yml:91-95）已自述「桥模块树与 Python 运行时随包布局尚未定档」。→ 这正是 1-01c 冻结/内嵌要填的洞。

### 2.3 `electron.vite.config.ts` 关键项

| 项 | 值 | 影响 |
|---|---|---|
| `main.external` | `electron` + `pkg.dependencies`（全部运行时依赖外置） | 主进程 bundle 不内联依赖，运行时从 `node_modules` 取（asar 内） |
| `main.output.manualChunks` | `undefined` + `inlineDynamicImports: true` | 强制单文件主进程 bundle（可复现性利好） |
| `main.sourcemap` | `false`（生产） | 产物不含 map |
| `renderer.rollupOptions.input` | index / miniWindow / selectionToolbar / selectionAction / traceWindow（5 入口） | 多窗口产物 |
| 实例隔离 | `resolveInstanceBuildPlane` → `out-offset-<N>/{...}`、`node_modules/.vite-offset-<N>`（仅 offset≠0 时键出现） | **基线（offset=0）产物目录 = `out/`（与历史逐字节等价）** |
| alias 跨模块 | `@ide-panel`→模块8 dist；`@watcher-host`→模块9 dist；`@eureka/blackbox`→模块10 dist；`@eureka/cluster-tree`→模块12 src；`@eureka/hsg-ui`→模块13 dist | 打包前这些 dist 产物必须已构建（否则 build 失败） |
| renderer vite override | `rolldown-vite@7.3.0` | electron-builder 不改，仅构建期 |

### 2.4 版本注入点

| 注入面 | 机制 | 证据 |
|---|---|---|
| 应用运行时版本 | `app.getVersion()`（Electron 读打包 `package.json.version`，当前 `1.9.13`） | `src/main/index.ts:173`、`ipc.ts:156`、`VersionService.ts:94` 等 24 处 |
| 产物文件名版本 | `electron-builder.yml` 的 `${version}`（同 `package.json.version`） | yml:110/118/128/133/145 |
| 版本推进 | `scripts/version.js`：`pnpm version` + git commit + tag（不改自定义文件） | version.js:21-30 |

> 结论：版本唯一源 = `package.json.version`；无独立 `__APP_VERSION__`/env 注入点。构建产物名与运行时版本一致由 electron-builder 从同一字段派生。**未发现双版本源漂移点。**

### 2.5 产物命名规则（实测推导）

1. electron-builder 生成：`Eureka Agent-<version>-<arch>-setup.exe`（NSIS）、`Eureka Agent-<version>-<arch>-portable.exe`（portable）；
2. `artifactBuildCompleted` 钩子把**含空格文件名**的 ` ` 替换为 `-`：`Eureka-Agent-1.9.13-x64-setup.exe`（artifact-build-completed.js:6-13）；
3. 反例坑：`artifact-build-completed` 的 `if (!buildResult.file.includes(' ')) return` 对无空格名不改名 → 产物名两态（含/不含空格），**sha256 记录须按实际落盘名**，不可硬编码期望名。

### 2.6 现有签名 / AV 配置位

- 签名：`win.signtoolOptions.sign = scripts/win-sign.js`，由 `WIN_SIGN` env 开关控制；证书来自 env（`CHERRY_CERT_PATH`/`CHERRY_CERT_KEY`/`CHERRY_CERT_CSP`）→ 详见 `1-01e/signing-skeleton.md`。
- AV 免误报（1-01f，门后/他面）：本叶仅登记「无现有 AV 白名单/`requestedExecutionLevel` 提权配置，NSIS 走默认」。未做 AV 扫描（不属本叶闭合范围）。
- `verifyUpdateCodeSignature: false`：更新链不做签名校验（发行安全留白，1-01e 前置清单登记）。

---

## 三、产物骨架方案（门前可做部分，非产品码）

> 目标：给门后 1-01b/d 与 4-02 发行层一个**可复算、可重建**的产物骨架，不在此阶段真正产出安装包。

### 3.1 建议随包布局（骨架，待门后与 1-01b/c 对齐落地）

```
<install>/resources/
  app.asar / app.asar.unpacked/           # electron-builder 默认
  watcher-host/                            # 已在 extraResources（模块9 dist/host）
  opencode-tool/{governance_submit.ts,governance_query.ts}  # 已在 extraResources
  bridge-host/                             # 〔待门后补〕Python 桥冻结产物（1-01c）
    eureka-bridge(.exe) 或 bridge/模块树+内嵌 python
  binaries/win32-x64/rtk.exe               # 已在 resources/binaries（终端 rtk）
  opencode-core/                           # 〔门后 1-01b〕核二进制内嵌（不在本叶）
```

### 3.2 骨架不变量（供 1-01b / 4-02 承接）

| # | 不变量 | 校验方式（门后可机判） |
|---|---|---|
| A-1 | 版本单源：产物名 `${version}` == 运行时 `app.getVersion()` == `package.json.version` | 比对 3 处字符串 |
| A-2 | 跨仓 extraResources 源在打包前存在（模块9 dist/host、.opencode/tool×2） | `Test-Path` 断言（当前全部 EXISTS） |
| A-3 | renderer 5 入口产物齐（index/miniWindow/selectionToolbar/selectionAction/traceWindow） | 检查 `out/renderer/*.html` 计数=5 |
| A-4 | 跨模块 alias 依赖 dist 在 build 前已构建（模块8/9/10/12/13） | 断言对应 dist 路径存在 |
| A-5 | 基线构建（offset=0）落 `out/`，不污染 `out-offset-*` | 目录清单断言 |
| A-6 | 产物 sha256 全量记录且可复算（见 §四） | `record_artifacts.py` 两次一致 |

---

## 四、sha256 记录机制（设计 + 可执行骨架）

### 4.1 机制定义

- **记录单位**：一次构建（build run）产出目录树（`out/` 或 `dist/` 或安装产物目录）下**所有文件**，按**相对路径排序**逐一 sha256。
- **落盘格式**：标准 `sha256sum` 兼容两列文本（`<hex>  <relpath>`，`dirname` 相对传入根），**外加** `manifest.json`（构建元：version / git commit（若有）/ node·pnpm·python 版本 / 文件数 / 总字节 / 采集时间 / 根目录绝对路径 → 便于对账定位，但**不写密钥**）。
- **防伪**：`manifest.json` 内含 `config_fingerprint`（§二配置 8 文件 sha256）——配置一变即指纹变，防止「换了配置还宣称同包」。
- **不可写死清单**：按实际落盘名记录（应对 §2.5 含空格两态）。

### 4.2 可执行骨架

脚本：`tools/record_artifacts.py`（纯标准库，无第三方依赖）
- 用法：`python tools/record_artifacts.py <artifacts_dir> <out_dir>`
- 产出：`<out_dir>/sha256sums.txt` + `<out_dir>/manifest.json`
- 只读遍历，不改被测产物。

### 4.3 「重建可复现」验证口径

| 层级 | 定义 | 可复现性判断 |
|---|---|---|
| **可复现单元 = bundle** | `out/{main,preload,renderer,proxy}` 的字节 | 期望**逐字节一致**（sourcemap=false、inlineDynamicImports 定序、版本单源）→ 两次构建 sha256 diff = ∅ |
| **安装产物 = 结构可复现** | NSIS/portable installer/exe | NSIS 打包含时间戳/压缩差异，**不保证字节一致** → 口径 = 「随包 payload 文件集 + 各 payload sha256 一致（忽略 installer 外壳）」 |
| **不可复现噪声** | installer 外壳、embedding timestamp | 显式标注排除，不冒充「全字节可复现」 |

> 红先证（正式执行期）：先构造「改一个字符的树 A vs 原树 B」证明 diff 脚本能红（列出差异），再证明同树两次为绿（diff 空）。本页只给口径，**不宣称已跑**。

---

## 五、真实构建可行性判定（诚实边界）

| 判定项 | 结论 |
|---|---|
| 当前能否真跑 `build:win` | **BLOCKED(needs_build_window)**：①`.env` MISSING；②`node_modules\.bin\electron-builder` 未生成；③ electron 41.2.1 / 多平台 prebuild / rtk 需**网络下载**（`electronDownload.mirror=npmmirror`）；④ 全链 `generate:openapi + typecheck(tsgo) + electron-vite build + electron-builder` 极可能 **>300s / 超网窗**，触 §4.16 时间墙与 §4.13 单案墙 |
| 本叶是否硬跑 | **不跑**（严格遵「真跑构建需网络下载/超 300s → BLOCKED + 最小验证路径，不得硬跑」） |
| 已实际取得的证据 | 仅**静态配置指纹**（§二、`evidence/config-fingerprint.txt`）+ 环境快照（`evidence/env-snapshot.txt`）——这些是**已发生**的只读事实 |
| **最小验证路径（给门后 build window）** | ① `pnpm -C cherry-studio-v1.9 install --frozen-lockfile`（网络，记录耗时）；② `pnpm -C cherry-studio-v1.9 run build`（离线部分）；③ `python tools/record_artifacts.py out evidence/build1`；④ 再跑 ②③ 到 `evidence/build2`；⑤ `diff sha256sums`（bundle 应空）；⑥ `electron-builder --win --x64`（网络+长），记录产物名→`record_artifacts.py dist evidence/installer` |
| **在线检测命令（可先跑，低成本）** | `pnpm -C cherry-studio-v1.9 run build:unpack` 前先 `Test-NetConnection npmmirror.com -Port 443` 判定网窗 |

---

## 六、三值结论

- **1-01a = `未闭合`**
  - 已达成（真实）：构建流水线现状审计表 + 版本注入点 + 产物命名 + 签名/AV 配置位审计（只读事实）+ 配置指纹落盘 + sha256 记录机制设计 + 骨架不变量 + 重建可复现验证口径。
  - 未达成（阻塞）：**真实安装产物（NSIS/portable）未生成**、**重建可复现未实跑**（网络/时长墙）→ `BLOCKED(needs_build_window)`。
  - **不得**把「文档写了方案」写成「已验证」；本子点**不宣称闭合**。

## 七、未闭合项（交回 leader）

1. `.env` 缺失（build 链 `dotenv` 注入面）——补 `.env` 属 build config 写面，门前后续批。
2. `node_modules\.bin` 无 electron-builder/pnpm 软链——需 `pnpm install`（网络）。
3. 真实产物生成 + sha256 双跑一致验证 = 需 build window（网络 + >300s 授权）。
4. 跨模块 dist 前置（模块8/9/10/12/13）须在门后 build window 内先构建，否则 build 失败——属门后编排，非本叶。
