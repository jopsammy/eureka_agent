# 2026-12-18 最新代码二次确认（独立复核报告）

- 复核角色：独立复核叶（general，只读；写面仅 `D:\eureka_agent\test_reports\packaging_prep_20261218\latest_code_reconfirm\**`）
- 复核时间：2026-12-18 16:37–16:40（本机）
- 约束遵守：未改任何项目源码/配置/文档；未运行 electron-builder / makensis / 安装 / 重建；未杀进程；node 均经 Python subprocess 调用（`C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe`）。
- 证据脚本/产物（均在本目录）：
  - `scan_changes.py` / `scan_changes.json` / `scan_changes.txt`
  - `drift_audit.js` / `run_drift.py` / `drift_result.json`
  - `yaml_inspect.js` / `yaml_inspect.json`
  - `freshness_audit.py` / `freshness_result.json` / `freshness_stdout.json`
  - `preflight_rerun.txt`
  - `REPORT.md`

## 结论摘要（先答三问）

1. **如现在按 `pack:win:x64` 真打包，是否会使用最新代码：是（代码/配置层面已接通最新；真打包未执行）。**
   - 当前 `out/` 无任何 build input 晚于 out（0 个）；关键修复标记全部命中；当前 `resources/runtime` 对源 0 drift；TUI exe 晚于全部源码且三处 hash 一致；`pack:win:x64` 脚本链还会重跑 openapi + `electron-vite build` + beforePack staging + TUI copy + selection-hook rebuild。
2. **上次准备后是否真有内容改动：无（16:25 之后仅 mtime 触碰，无内容真变）。**
   - 16:03 之后指定 scope 内仅 3 个文件 mtime >=16:03：`electron-builder.yml`（16:18:11）、`scripts/packaging-preflight.js`（16:18:23）——属 16:25 前 prep 自身卫生修复（内容真变、已生效）；`modules/模块i_EurekaProkaryon/contracts/provider_contract.json`（16:31:02）——**SHA256 与 16:03 staged 完全相同，仅 mtime 触碰**。
   - 16:25 之后指定 scope 内只有上述 `provider_contract.json` 一条 mtime 变动；无任何内容真变。
3. **仍依赖真打包步骤自动刷新：** `generate:openapi` + `electron-vite build`（重写 `out/`）、`pnpm rebuild selection-hook`（当前原生件仍是 2026-09-11 旧构建时间）、electron-builder beforePack 的 `stageRuntimeBundle`（modules/mirror/public/templates/manifest/assert）+ TUI 覆盖复制 + manifest 重写、NSIS 编译与 artifact 改名。
4. **残余风险：见 §7（dev 栈仍在线、selection-hook 未重编、module9 dist 早于 src mtime、module13 ui/data 静态种子可能被运行中 dev 改写、无签名、未真打包/安装）。**

---

## 1. 16:03 staging / 16:25 prep 之后改动扫描（mtime + hash）

### 1.1 范围与计数

扫描命令：`python -X utf8 ...\latest_code_reconfirm\scan_changes.py`

| 范围 | 扫描文件数 | >16:03 mtime | >16:25 mtime |
|---|---:|---:|---:|
| `cherry-studio-v1.9`：`src` 3693 + `packages` 247 + `scripts` 33 + `build` 30 + `resources/vendor` 154 + 根 `electron-builder.yml`/`package.json` 2 | 4,159 | 2（见下） | 0 |
| `modules/**`（排除 `data/`、`__pycache__`、`target` 中间物；含 dist / ui/dist / contracts） | 2,293 | 1（见下） | 1 |
| `.eureka/{rules,skills,agents}` | 125 | 0 | 0 |
| `public/**` | 92 | 0 | 0 |

### 1.2 实测 mtime 变动清单（16:03 之后）

| mtime | 文件 | size | SHA256 | 判定 |
|---|---|---:|---|---|
| 2026-12-18 16:18:11 | `cherry-studio-v1.9/electron-builder.yml` | 11,523 | `71158BA934C73BAAD8EEE7BC62FE0438BDEEBEECA9BDC68A589B5733B90D57FC` | **内容真变**（prep 卫生修复：删 Tesseract 3 条排除 + 加 3 条临时排除；16:25 前已完成并生效） |
| 2026-12-18 16:18:23 | `cherry-studio-v1.9/scripts/packaging-preflight.js` | 58,794 | `50F575B0B6712F0332A365ECF649D81A302AC501F9A5E48118C34C0A94001C49` | **内容真变**（prep 卫生修复 +25 断言；prep 工具，不进包，`files` 排除 `scripts`） |
| 2026-12-18 16:31:02 | `modules/模块i_EurekaProkaryon/contracts/provider_contract.json` | 3,977 | `BD43C731B3B6527D968D844A8061F198409E9BB08AF5A24FDF45966468F97A94` | **仅 mtime 触碰**：与 staged 副本 SHA256 **完全一致**（staged mtime 02:28:10，同 hash），无内容变化 |

### 1.3 已知 16:31 触碰文件专项

- 源：`D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`
  - size=3,977；mtime=2026-12-18 16:31:02；SHA256=`BD43C731B3B6527D968D844A8061F198409E9BB08AF5A24FDF45966468F97A94`
- staged：`D:\eureka_agent\cherry-studio-v1.9\resources\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`
  - size=3,977；mtime=2026-12-18 02:28:10；SHA256 同上；**hash_equal=true**
- 结论：16:31 仅触发 mtime 更新，内容未变，staged/runtime 仍一致；即使真打包重跑 staging，hash 也相同。

### 1.4 其它观察（不进入交付包）

- 指定 scope 外，`.opencode/skills/X6-eureka-packaging-intent/SKILL.md`（16:24:17）、`current-note.md`（16:25:26）、`.eureka/documents/20261218_宣传物料_教学短片AI素材抽卡.md`（16:33:29）、`.eureka/sessions.index.db-wal`（16:27:23）有 mtime 更新；均不进 app.asar / runtime（X6 被 templates 排除；`.eureka/documents` 不在 `stageRuntimeTemplates` 的 rules/skills/agents 来源内；根文档不在 cherry 根）。属文档/运行态噪声。
- `.eureka/rules|skills|agents`、`public/**`、`resources/vendor` 无 16:03 后变动。
- 白名单静态 data 复核（源 vs staged hash 相等，且 mtime 均早于 16:03）：
  - `modules/模块3_控制面闸门/data/capability_semantics.projection.json`（3,446 B，2026-11-06）
  - `modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json`（625 B，2026-12-01）
  - `modules/模块13_Homura-s-gun锚点契约/ui/data/**` 8 文件/317,017 B，全部 `staged_equal=true`（最新源文件 2026-12-18 14:22:44，早于 16:03 staging）。
- `resources/runtime` 全树最大 mtime 为 `manifest.json` 16:03:26，**16:03:30 之后 mtime 文件数 = 0**（4,202 文件）。

---

## 2. Staging / Manifest 全量 drift 复核

命令：`python -X utf8 ...\latest_code_reconfirm\run_drift.py`（经 Python subprocess 调 node，rc=0，elapsed≈7.8s，stderr=0）。
`drift_audit.js` 直接 `require` 打包现用的 `scripts/before-pack.js`，用其导出的 `runtimeModuleFilter` / `runtimeAssetFilter` / 常量枚举期望源文件，逐文件 SHA256 对比 staged。

| 组 | 期望（源） | staged 实际 | missing | different | extra |
|---|---:|---:|---:|---:|---:|
| `runtime/modules`（20 模块镜像） | 784 files / 30,290,138 B | 784 / 30,290,138 | **0** | **0** | **0** |
| `runtime/public` | 92 / 1,071,311 B | 92 / 1,071,311 | **0** | **0** | **0** |
| `runtime/templates/eureka` | 125 / 1,610,075 B | 125 / 1,610,075 | **0** | **0** | **0** |
| `runtime` 总计 | — | **4,202 files / 1,810,403,960 B** | — | — | — |

- `templates` `has_x6=false`（`X6-eureka-packaging-intent` 未混入）。
- 与 16:03 证据一致：4202 files / 1,810,403,960 bytes。

### 2.1 Manifest 校验

- 路径：`cherry-studio-v1.9/resources/runtime/manifest.json`
- size=12,171；mtime=`2026-12-18 16:03:26`；SHA256=`890BD1F2F85BA016E9FD74BC47A1868C9FE26A11C2D7AC9BED6691EC62F4FF73`
- `generatedAt=2026-12-18T08:03:26.869Z`（本地 16:03:26）
- `schemaVersion=1.0.0`、`platform=win32-x64`、`llamaCppRelease=b12921`、backends cpu/cuda/vulkan staged=true
- 组件 tree-sha256（与当前 staged 逐目录重算，`treeDigest` 同 before-pack 算法）全部 `sha256_equal=true / size_equal=true / fileCount_equal=true`：
  - python `1FAED029...2BB9FE`（533 files / 34,694,883 B）
  - node `A307131D...48CBD`（2174 / 103,255,168）
  - git `0E6D8699...6F787`（333 / 130,678,807）
  - llama `3BB2F18E...319C7`（158 / 1,051,113,815）
  - templates `3F4C6985...E619E`（125 / 1,610,075）
  - modules `E9397F5C...41184`（784 / 30,290,138）
  - public `52AB836B...EE820`（92 / 1,071,311）
- models `590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0` 与 manifest 一致；vc_redist `CC0FF0EB...6B713B` 一致。
- `modulesMirror`：`moduleCount=20`、`totalFiles=784`、`totalBytes=30,290,138`，20 个模块名集合与 `MIRROR_MODULE_NAMES` 完全一致，逐模块 files/size 差异 **[]**。
- `components.tui.sha256=009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B`，与 `resources/eureka-tui/eureka-tui.exe` 及 runtime mirror exe **一致**。
- 结论：staged runtime 自 16:03 manifest 生成后未被内容改写（结合全树 mtime 扫描 0 条 >16:03:30）。

---

## 3. Cherry 构建产物新鲜度与关键标记

命令：`python -X utf8 ...\latest_code_reconfirm\freshness_audit.py`

### 3.1 源 vs out

- build input 计数：`src` 3,693 文件 + `packages` 247 文件 + 根构建配置（electron.vite.config.ts / tsconfig*.json / package.json / pnpm-workspace.yaml / pnpm-lock.yaml 等）
- 最新输入：`src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts` @ **2026-12-18 03:56:10**；非测试最新 `src/renderer/src/tuiTerminal/xtermUnicodeProvider.ts` @ **03:52:24**
- 最新源 mtime 早于 `out/main/index.js`（03:59:14）
- **晚于 `out/main/index.js` 的 build input 数 = 0**；晚于 out 最早文件（`out/main/index.js` @ 03:59:14）的 build input 数 = **0**
- out 统计：3,064 files；最早文件 `out/main/index.js` 03:59:14；最新文件 `out/renderer/index.html` 03:59:22
  - `out/main/index.js` 27,255,656 B @ 03:59:14，SHA256=`F0807E88212C3AD37FF3B117266A48E1C6335A0E67B4FCF889F9FE585B93F757`
  - `out/preload/index.js` 79,432 B @ 03:59:14，SHA256=`492999E219A26BF6CE02E9FAAFDDC68C19FE8CA74C5473EC762F706A3152BF66`
  - `out/renderer/index.html` 20,387 B @ 03:59:22，SHA256=`EBB4E20C5606FB19DFCF136CB284C165D1ED5E460C049C7CA28896C1873C7BC3`
- 说明：`electron-builder.yml`（16:18）与 `scripts/packaging-preflight.js`（16:18）晚于 out，但二者不是 electron-vite 构建输入（前者打包期读取、后者 preflight 工具，且 `scripts` 不进包）；不含在 build input 列表内。
- 结论：**无任何 src/packages/构建配置源晚于 out；out 为 03:59 最新构建且 hash 前缀与输入审计 `F0807E88212C3AD3…` 一致。**

### 3.2 关键修复标记（out）

- `out/main/index.js`：`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`×1、`preserveAvailableContentState`×3、`decideRendererCrashRecovery`×2、`oom-auto-reload-suppressed`×1、`preserveDirectoryDisplayName`×4、`resolveReorderWorkspaceKey`×2、`kernelMirrorCherryId`×2、`findLiveRootSessionByKernelId`×2、`listKnownRootSessionIds`×2
- `out/renderer/**/*.js`（2,762 个 js 文件聚合）：`SessionHistoryFetchGate`×2（`useAgentClient-D7JBMF2g.js`）、`createEurekaUnicodeWidthProvider`×2、`allowProposedApi`×4（`tuiTerminal-CogJeKV5.js`×1 + `xterm-DQhvRLRE.js`×3）、`eureka-unicode-width-0.2.3`×1、`EUREKA_UNICODE_VERSION`×2、`convertEol`×8、`transportObserved`×20、`finalReplyReconcile`×4、`nextAllowedAt`×6、`bypassCooldownOnce`×4、`workspace_key`×2
- `out/renderer/assets/tuiTerminal-CogJeKV5.js`：29,802 B @ 03:59:22，SHA256=`57EE44A6E89D8A394E5FAE60713CA8DB9AA46005F53A3BA9CF707DA8CA166144`；`allowProposedApi`×1、`createEurekaUnicodeWidthProvider`×2

---

## 4. TUI 新鲜度与三处 hash

- 源码目录 `modules/模块16_TUI终端面`（排除 target）43 文件；最新 `src/bridge/event_adapter.rs` @ **2026-12-18 04:09:44**；159,575 B 等
- **晚于 exe 的源码数 = 0**
- exe：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`
  - size=2,937,344；mtime=**2026-12-18 04:11:40**（晚于最新源 1m56s）；SHA256=`009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B`
- 三处一致性（全部相同 size + SHA256 + mtime）：
  - `modules/模块16_TUI终端面/target/release/eureka-tui.exe`
  - `cherry-studio-v1.9/resources/eureka-tui/eureka-tui.exe`
  - `cherry-studio-v1.9/resources/runtime/modules/模块16_TUI终端面/target/release/eureka-tui.exe`
- manifest `components.tui.sha256` 同 `009D6DBB...96C75B`。

---

## 5. out 之外的静态资产复核（模块 8/9/10/12/13）

| 模块 | dist 产物状态 | 源码最新 mtime | 消费路径（已核对） | 结论 |
|---|---|---|---|---|
| 模块8 IDE协同面 | `dist/` 42 files / 7,016,018 B；最新 2026-12-14 22:05:36；`dist/index.js` hash `06E6D85D…2F39` | src 114 files，最新 22:02:02（非测试 `src/idePanelStore.ts` 22:02:01） | Cherry vite alias：`@ide-panel`/`@ide-panel/governance` → `../modules/模块8_IDE协同面/dist/*`（config:61/150/151）；main + renderer 同源 | dist 晚于 src；一致（新构建覆盖） |
| 模块9 IDE监视宿主 | `dist/` 28 files / 364,428 B；最新 **2026-09-13 18:32:38**；`dist/host/` 15 files / 87,622 B | src 61 files，全部 mtime **2026-10-15 12:43:03**（含 `src/shared/protocol.ts`；同目录配置/launcher 也都是 10-15 同一时刻） | Cherry vite alias：`@watcher-host` → `dist/index.js`（config:64）；electron-builder `extraResources` from `../modules/模块9_IDE监视宿主/dist/host` → `watcher-host` | **mtime 早于 src**（dist 09-13 vs src 10-15 整批同秒）；整批同秒更像批量触碰/检出而非零散内容改动，但静态无法证明内容等价；**打包链不重建模块9 dist** → 列为残余风险（非 12-18 小修引入） |
| 模块10 黑盒真相感知 | `dist/` 31 files / 587,514 B；最新 2026-12-16 23:13:23；`dist/index.js` hash `2EE8D9B2…68E9` | src 68 files，最新 23:12:52（非测试 `src/ui/BlackboxPanel.tsx` 23:12:31） | Cherry vite alias：`@eureka/blackbox` → `dist/index.js`（config:67/155） | dist 晚于 src；一致 |
| 模块12 集群树可视化 | `dist/` 67 files / 4,682,893 B；最新 2026-12-16 22:23:51；`dist/index.js` hash `1C53EB16…112E` | src 135 files，最新 21:56:15 | Cherry renderer 直接源码 alias：`@eureka/cluster-tree` → `../modules/模块12_集群树可视化/src/index.ts`、`@eureka/session-status` → `src/sessionStatus.ts`（config:157/159）；out 03:59 晚于源码；runtime mirror 使用 dist（晚于 src） | 两条链均一致（Cherry 消费源码绕开 dist；mirror dist 仍最新） |
| 模块13 Homura-s-gun | `ui/dist/` 16 files / 696,573 B；最新 2026-12-14 22:06:39；`ui/dist/index.js` hash `094720C0…DE90` | `ui/react/src` 最新 22:06:34；`ui/src` 最新 **2026-12-17 15:05:51**（`constellation.js` 120,030 B）；`ui/data` 8 files / 317,017 B（最新 12-18 14:22:44） | Cherry alias `@eureka/hsg-ui` → `ui/dist/index.js`（config:161，React overlay）；`ui/constellation.html:457` 直接 `<script src="./src/constellation.js">`（绕开 ui/dist 的新星座页）；`ui/serve.py:79` `SNAPSHOT_TEMPLATE` 指 `ui/data/real_snapshot.json`，`ui/data` 为 static seed（保留） | ui/dist 晚于 ui/react 源；ui/src 直接服务不依赖 ui/dist；ui/data 8 文件与 staged 全等；无陈旧 |

- 结论：模块 8/10/12/13 静态资产与其实际消费路径一致；模块 9 的 dist/src mtime 差异为 10-15 既有状态（非 12-18 小修引入），但值得在真打包前知悉。

---

## 6. 配置 / 目标 / 卫生 / 预检 / 环境

### 6.1 `electron-builder.yml`（当前）

- size=11,523；mtime=`2026-12-18 16:18:11`；SHA256=`71158BA934C73BAAD8EEE7BC62FE0438BDEEBEECA9BDC68A589B5733B90D57FC`
- YAML 解析（node yaml）：`ok=true`；`appId=com.eurekaagent.app`、`productName=Eureka Agent`、`files` 条目 70
- Tesseract 排除：`tesseract_exclude_entries=[]`、`has_tesseract_exclude=false`（9 个核心文件全保留）
- 临时排除均在：`!electron.vite.config.*.mjs`、`!_tmp_*`、`!opt_env.json`（均 true）
- `beforePack=scripts/before-pack.js`、`afterPack=scripts/after-pack.js`、`artifactBuildCompleted=scripts/artifact-build-completed.js`
- `win.target=[{target:nsis}]`；`win.executableName=Eureka Agent`；`win.requestedExecutionLevel=requireAdministrator`；`nsis.perMachine=true`；`npmRebuild=false`
- extraResources 来源齐全（`../modules/模块9_IDE监视宿主/dist/host`、`../.opencode/tool` 2 治理工具、`resources/eureka-tui`、`resources/runtime/{python,modules,public,node,git,llama,models,templates/eureka,bin,manifest.json}`）

### 6.2 NSIS / 清理工具 / 版本 / artifact 名

- `build/nsis-installer.nsh`：19,588 B；mtime=2026-12-16 20:07:46；SHA256=`D82DE660DDAD9651CBFA3EF519B8DAADE5D0229B2C3CFB2ED9B909AF77625524`；含 `File "/oname=EurekaBetaCleanup.exe"` 与 `resources\runtime\bin\vc_redist.x64.exe` 引用
- `build/beta-cleanup/EurekaBetaCleanup.exe`：39,424 B；mtime=2026-12-16 20:20:59；SHA256=`DA877C9B0A6047CB8FCF4CA654334E2378329735391354D8FE32B448ABEC339B`
- `package.json`：version **1.9.13**；`main=./out/main/index.js`；SHA256=`2C01C94F4D4F74D513D33AD2475AFD054472E79472C410D41ED169540A849322`
- `scripts.pack:win:x64` = `npm run generate:openapi && electron-vite build && pnpm rebuild selection-hook && electron-builder --win --x64`
- artifact 名：将 `${productName}-${version}-${arch}-setup.${ext}` 展开 = `Eureka Agent-1.9.13-x64-setup.exe`；`artifact-build-completed.js` 的 `replace(/ /g, '-')` 生效 → 预期 **`Eureka-Agent-1.9.13-x64-setup.exe`**

### 6.3 卫生状态

- `cherry-studio-v1.9/dist/`：`entries=[]`（空）
- Cherry 根 6 stray（`0`、`opt_env.json`、`_tmp_e51_o2_verify.mts`、`electron.vite.config.1796390734711.mjs`、两条扭曲名残留）：均**不在根**；`_tmp_*` / `electron.vite.config.*.mjs` 无残留
- 旧 dist 在 `quarantine/dist_20261126/`：`win-unpacked/` 存在 + `builder-debug.yml`（10,744 B，SHA256 `6879DA86984643C02EFE403FDA6BFF764117E9481EB0D92446D5544E96709AF0`）
- `quarantine/cherry-root-stray/`：6 个文件都在（未删除）

### 6.4 预检重跑（本次独立执行，Python subprocess → node）

- 命令：`python` → `node.exe scripts/packaging-preflight.js`，cwd=`D:\eureka_agent\cherry-studio-v1.9`，timeout=240s
- 实测：`rc=0`、`timed_out=false`、elapsed=2.43s、stdout=28,600 B、stderr=0 B
- **汇总：`PASS=306 WARN=0 FAIL=0`**；输出中 `[PASS]` 行=306，`[FAIL]`=0，`[WARN]`=0
- 原始输出落盘：`preflight_rerun.txt`

### 6.5 环境 / 脚本链 / 端口与原生件

- 相关环境变量（`EUREKA*` / `EUREKA_SPECTRUM_OFFSET` / `EUREKA_SKIP_RUNTIME_STAGE` / `CSC_*` / `WIN_SIGN` / `CHERRY_CERT*` / `APPLE_*` / `SKIP_RUNTIME` / `NODE_OPTIONS`）：**全部未设置**（0 个）；`cherry-studio-v1.9/.env` 不存在
- node 工具可解析且 `.bin` 齐全：`tsx` / `electron-vite` / `electron-builder` / `biome`（含 .CMD）；`pnpm` 在 PATH（`...\node_global\pnpm.CMD`）；`npm` / `node` 在 PATH
- beforePack 链（`scripts/before-pack.js`）：`exports.default` 先 `stageRuntimeBundle(platformName)`（:1665）→ `stageRuntimeBundle` 内顺序 python → modules → mirror → public → templates → node → git → vc_redist → `writeRuntimeManifest` → `assertRuntimeBundle`（:1510-1542）；随后强制从 `modules/模块16_TUI终端面/target/release/eureka-tui.exe` 覆盖复制到 `resources/eureka-tui/eureka-tui.exe`（:1667-1692；源缺失 fail-loud）并再次 `writeRuntimeManifest`（:1693-1695）
- `EUREKA_SKIP_RUNTIME_STAGE === '1'` 会跳过整个 staging/校验（:1511-1515），**当前未设置**；`EUREKA_SPECTRUM_OFFSET` 非 0 会使 electron-vite 输出到 `out-offset-<N>`（`electron.vite.config.ts:30` + `scripts/instanceBuildPlane.ts`），而 electron-builder 仍按 package.json `main=./out/main/index.js` 打包默认 `out/`；**当前未设置（基线 0）**，真打包时须保持未设置/不要注入 offset
- 运行态只读观察：端口 `23333`、`23336`、`8770` 均在监听；进程计数 `electron.exe=14`、`node.exe=3`、`python.exe=16`
- 原生件：`node_modules/selection-hook/build/Release/selection-hook.node` 仍为 2026-09-11 13:55:29 / 270,848 B / SHA256 `DE79B2B0...58B1C`（**尚未 rebuild**）；`node-pty` 5 个 win32 原生件全部存在（`pty.node`、`conpty.node`、`conpty_console_list.node`、`conpty/conpty.dll`、`conpty/OpenConsole.exe`）

---

## 7. 结论分级 / 残余风险

### 7.1 明确回答

- **如现在按 `pack:win:x64` 真打包，是否会使用最新代码：是。**
  - 现状即已对齐：out 最新（0 源晚于 out、关键标记全命中）、runtime staged 对源 0 drift（784/92/125）、manifest 全组件一致、TUI 三处 hash 一致且 exe 晚于源码、配置与预检最新（306 PASS）。
  - 且 `pack:win:x64` 本身会重跑 `generate:openapi` + `electron-vite build` + `pnpm rebuild selection-hook` + `electron-builder`（触发 beforePack 全量 staging + TUI 覆盖复制 + manifest 重写）。
- **上次准备后是否真有内容改动：无。**
  - 16:25 后唯一 mtime 变动 `provider_contract.json`（16:31:02）hash 与 staged 完全相同（仅触碰）。
  - 16:03–16:25 间只有 prep 自身卫生修复改了 `electron-builder.yml` 与 `scripts/packaging-preflight.js`（内容真变、已生效、16:25 前完成；预检 306 PASS 佐证）。
- **仍依赖真打包自动刷新：** `out/` 重建（openapi + electron-vite）、runtime staging + manifest/assert、TUI copy + manifest.tui、`selection-hook` rebuild、electron-builder/NSIS 产物编译与 artifact 改名（`Eureka-Agent-1.9.13-x64-setup.exe`）。
- **残余风险（不宣称真打包/安装闭合）：**
  1. **dev 栈仍在线**（23333/23336/8770 监听；14 electron + 3 node + 16 python）。真打包会写 `out/`、`resources/runtime/**`、`resources/eureka-tui`、`dist/` 并执行 `pnpm rebuild selection-hook`；Windows 文件锁/并发 staging 可能造成失败或半成品，且 `selection-hook.node` 尚未 rebuild（仍 09-11 产物）。建议按上次 prep 口径先停/协调 dev 栈再打包。
  2. **环境变量风险（当前均未触发）**：真打包 shell 必须保证 `EUREKA_SKIP_RUNTIME_STAGE` 未设为 `1`（否则跳过 staging/校验）；`EUREKA_SPECTRUM_OFFSET` 未设或为 0/非数（否则 electron-vite 输出 `out-offset-N` 而 electron-builder 仍打 `out/`，形成陈旧/缺 out）。当前二者及 `.env` 均不存在。
  3. **模块9 dist vs src mtime**：`dist/**` 2026-09-13，`src/**` 全部 2026-10-15 12:43:03（连同配置/launcher 同秒，疑似批量触碰）；Cherry alias 与 extraResources 均直接消费 `dist`，打包链无模块9 rebuild。无法静态证明内容等价（非 12-18 小修引入）。
  4. **模块13 `ui/data` 静态种子**：8 files / 317,017 B 在源树中且会被 staging（当前与 staged 全等；最新 12-18 14:22:44）。运行中 dev 若继续向源 `ui/data` 写入，真打包 staging 会带入新内容；打包前建议确认/停写。
  5. **签名**：无任何签名环境变量 → 出包为未签名（no-op，与既有 prep 口径一致，需人类知悉）。
  6. **pack 脚本不含 typecheck**：`pack:win:x64` 不跑 `typecheck`（与 `build:win:x64` 差异），本次未执行 typecheck；本轮仅确认构建/打包输入新鲜度。
  7. **未执行验证**：未运行 electron-builder / makensis / 安装器 / 真实 asar 解包 / clean-machine；本轮结论为静态只读 + 预检重跑，**不宣称真打包或安装闭合**。

---

## 8. 复核命令记录

```text
python -X utf8 ...\latest_code_reconfirm\scan_changes.py
python -X utf8 ...\latest_code_reconfirm\run_drift.py
python -X utf8 ...\latest_code_reconfirm\freshness_audit.py
# freshness_audit.py 内部经 Python subprocess 调用 node：
#   node yaml_inspect.js    -> yaml_inspect.json (rc=0)
#   node scripts/packaging-preflight.js -> preflight_rerun.txt (rc=0, PASS=306 WARN=0 FAIL=0)
```

未修改本目录之外的任何文件。
