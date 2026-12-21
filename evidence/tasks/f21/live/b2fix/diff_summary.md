# B2fix 修复 diff 摘要（F21 K5 构建面隔离，2026-10-05）

> 变更档：`.trae/documents/20261005_模块0_多开实例构建面隔离修复.md`（s302 四章）。
> 根因证据：本目录 `sandbox/`（T1 biome 证伪 / T2 共享 outDir 竞态 / 配置解析红绿 / 构建与 dev 冒烟）。

## 代码改动（3 改 2 新）

### 1. `cherry-studio-v1.9/electron.vite.config.ts`（改，5 触点）

- `:19-32` 新增 import `resolveInstanceBuildPlane` + 模块级派生 `buildPlane`；
  `buildPlane.isolated && !process.env.ELECTRON_ENTRY` 时置 `ELECTRON_ENTRY=<root>/out-offset-<N>/main/index.js`
  （electron-vite 5.0.0 `startElectron` 官方覆盖口，`lib-q6ns0vZr.js:237`）。
- `:51` main 段 proxy 插件调用追加 `...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir,'proxy') } : {})`。
- `:74` main.build 追加 `...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir,'main') } : {})`。
- `:107` preload.build 追加同款 `preload` outDir（main 内 `join(__dirname,'../preload')` 相对引用自洽）。
- `:115` renderer 顶层追加 `...(buildPlane.cacheDir ? { cacheDir: buildPlane.cacheDir } : {})`
  （rolldown-vite 原生旋钮，`node.js:35050` 实证）。
- `:236` renderer.build 追加 `...(buildPlane.outDir ? { outDir: resolve(buildPlane.outDir,'renderer') } : {})`。
- **E1 两条 monaco 深路径 alias（:176-180）与 optimizeDeps include（:222-223）原样保留，零触碰。**
- 默认分支硬约束：全部条件 spread「键缺席」式——offset 缺失/为 0 时配置对象与历史逐字节等价
  （GREEN-1 UNSET 断言四键 null + ELECTRON_ENTRY 未设，见 `sandbox/green_config_resolution.txt`）。

### 2. `cherry-studio-v1.9/scripts/instanceBuildPlane.ts`（新，纯函数）

`resolveInstanceBuildPlane(env, rootDir)` → `{offset, isolated, outDir?, cacheDir?, electronEntry?}`；
offset 缺失/非数/为 0 → `{offset:0, isolated:false}`（路径键全 absent）。E5 自迭代（20000+100i）无特例同机制。

### 3. `cherry-studio-v1.9/scripts/__tests__/instanceBuildPlane.test.ts`（新，6 例）

默认三分支（缺失/'0'/非数）+ E4(100) + E5(20100) + 绝对路径钉（vitest scripts 项目，6/6 通过）。

### 4. `cherry-studio-v1.9/scripts/buildProxyBootstrapPlugin.ts`（改）

`BuildProxyBootstrapPluginOptions` 新增 `outDir?: string`；`outDir: outDir ?? resolve(rootDir, 'out/proxy')`
（缺省与历史逐字节一致）。

### 5. `start_dev.py`（**零改动**）

`EUREKA_SPECTRUM_OFFSET` 经既有 E60 链路注入（`build_instance_env` start_dev.py:247）并透传
dev 子进程（:443-446 `Popen(..., env=env)`）——实证充分，无需补齐。

## 通道 A 红绿数字

| 项 | 结果 | 证据（本目录 sandbox/） |
|---|---|---|
| RED 配置解析（修复前 env=999，5 断言） | **5/5 FAIL**（全 null，共享面） | `red_config_resolution.txt` |
| GREEN-1 配置解析（env=999 5 断言 + UNSET 默认分支 5 断言） | 10/10 PASS | `green_config_resolution.txt` |
| GREEN-2 真构建冒烟（env=999 `electron-vite build`） | exit 0；out-offset-999/{main,preload,renderer,proxy} 真产生（2984 文件）；**默认 out/ mtime 0 触碰**；跑完即清 | `green_build_smoke.json` |
| GREEN-3 dev cacheDir 冒烟（env=999 `--rendererOnly`） | `.vite-offset-999/deps/_metadata.json` +17.1s 真产生；共享 `.vite` 顶层 0 触碰；跑完即清 | `green_dev_cachedir.json` |
| typecheck:node | exit 0 | `green_regression.json` |
| vitest --project scripts | 4 文件 61 例全过（含新增 6 例） | `green_regression.json` |
| T1 biome mtime | **证伪**（mtime_ns/sha256 均不变，零写盘） | `t1_biome_mtime.json` |
| T2 双构建共享 outDir 竞态 | 3 轮读者观测 74/90/98 缺失事件（双方 exit 0，静默互毁机制实证） | `dualbuild/t2_dual_build.json` |

## 一次性产物目录登记

`out-offset-*` / `node_modules/.vite-offset-*` 为 per-instance 一次性构建产物目录；
本棒冒烟产生的 `out-offset-999` / `.vite-offset-999` 已跑完即清。补测期产物清理由 B2 复测棒负责。

## 异常与副作用登记

- 改 `electron.vite.config.ts` 触发在跑基线 vite dev server（5173）自动重载配置——预期内；
  基线 env offset='0' → 默认分支零行为变化。事后四口（5173/9333/4096/8770）复查全 UP。
- 本棒全程未拉起任何 electron 窗口（GREEN-3 用 `--rendererOnly` 结构性规避）；22:40 后零新 electron 进程。
- 已知残余共享写（不处理，登记）：`node_modules/.vite-temp`（config 打包临时目录，
  两实例内容哈希相同 → 同路径同内容，近零风险，rolldown-vite `node.js:35481`）。
