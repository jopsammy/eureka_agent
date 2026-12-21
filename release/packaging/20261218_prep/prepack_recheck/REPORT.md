# 打包就绪审计 / 暂存刷新报告（prepack recheck）

- 时间：2026-12-18 21:24 ~ 21:25（本地时间）
- 角色：打包就绪审计/暂存刷新叶（general）
- 授权写面：`cherry-studio-v1.9/resources/runtime/**`、`cherry-studio-v1.9/resources/eureka-tui/**`、`test_reports/packaging_prep_20261218/prepack_recheck/**`
- 边界遵守：**未停止 dev**、**未运行 electron-builder / makensis / electron-vite build**、**未产出安装包**；未改源码 / package.json / 构建配置 / 其它资源；未调用 question。
- 强制召回：本节点已显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；未向下委派（无子节点）。

---

## 一、执行方法（沿用 16:03 staging 安全方法）

- 复核 `scripts/before-pack.js` 入口与参数：
  - 顶部 `require('electron-builder')` **仅**取 `Arch.arm64` 枚举值（第 1 行），不调用 electron-builder 打包。
  - `exports.default(context)`（第 1659 行起）执行：`stageRuntimeBundle('windows')` → 复制 eureka-tui → `writeRuntimeManifest` → `assertNodePtyNative` → `download-rtk-binaries.js`（缓存命中 `[rtk] cached rtk.exe v0.30.1 already present, skip download`）→ `downloadPackages()`（`win32/x64 == 当前平台` → `Skipping install`）→ `excludePackages(...)`（仅改写 `context.packager.config.files[0].filter`）。
  - 不触发 `electron-builder` 打包、不触发 `makensis`、不触发 `electron-vite build`、不产出安装包。
- 沿用 fake context：`{ arch:'x64', packager:{ platform:{ name:'windows' }, config:{ files:[{ filter:[] }] } } }`。
- 以 Python `subprocess` 调 `node.exe`（本机工具链约束）运行 `prepack_recheck/run_before_pack.js`，超时 280s；实际 **7.33s**（`elapsedMs=6330`），rc=0，timed_out=false，stderr 0 字节，filters=116。
- 文件锁关注：staging 时 dev 正在运行（24 个相关进程；`eureka-tui.exe` 未运行；内核 server 从源码 `modules/模块i_EurekaProkaryon/session/server.py` 运行，不读 `resources/runtime`）；`resources/runtime/**` 原地重建成功、无锁错误；dev 日志心跳持续（`start_dev_latest.log` mtime 21:24:05 → 21:25:19，tail 时间戳推进到 21:25:19），dev 进程 PID 稳定（仅 1 个临时 helper PID 变化：10740→14116）。
- 说明：`resources/runtime/modules/` 同时承载 runtime 加载模块与只读镜像树（`stageRuntimeModuleMirror` 后 runtime/modules 即镜像树），因此本报告中 `staged` 与 `mirror` 对模块 i 的 session 文件解析为同一路径，哈希双检同源一致。

---

## 二、刷新前后关键 mtime / hash / 计数

### 2.1 staged 源文件 ↔ 源码 sha256（刷新前不一致 → 刷新后一致）

| 文件（`resources/runtime/modules/模块i_EurekaProkaryon/session/`） | 刷新前 staged | 刷新后 staged = 源 | 源码 mtime / size |
|---|---|---|---|
| `execution.py` | 2026-12-17 02:24:40 / 452,428 B / `98D456F5C65CDE26D63BB6767EA0AE6747ED967768C700850F675E1109E788A3` | 2026-12-18 21:08:16 / 477,280 B / `C89D1ED929FF39BE186321DB7F8B7863C214CEE22EF5BC79A090223FAAAEDB37` | 同左 |
| `model_runner.py` | 2026-12-16 16:33:47 / 80,577 B / `C710DDE7391CC78CB1B47A41BD3A59196E5744C78069147A5AC5CC951F50EA7F` | 2026-12-18 20:37:01 / 82,789 B / `1C96D50813419A068F813729E515BABBF86DD5CCB879A3BFDB9DFE0F3CB23BBF` | 同左 |
| `provider_runner_pool.py` | 2026-12-16 16:10:48 / 32,889 B / `CD4375998699CE6D605141532F7C14B2060293E079DDD4EBCB150CECA40367FB` | 2026-12-18 20:36:53 / 35,143 B / `5F0A5331E1DC66359AE5A4C2DA6CCEE38FEB46FA946CB19F2B9DEC111894B6A1` | 同左 |

- staged `execution.py` 新代码标记核查：`last_prompt_tokens` ✅ / `MAX_AUTO_COMPACTION_PER_TURN` ✅ / `model_context_overflow` ✅（均已存在；刷新前 staged 缺这 3 个标记）。

### 2.2 eureka-tui.exe

| 位置 | 刷新前 | 刷新后 |
|---|---|---|
| 源 `modules/模块16_TUI终端面/target/release/eureka-tui.exe` | 21:11:44 / 2,949,632 B / `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB` | 未变（同左） |
| staged `resources/eureka-tui/eureka-tui.exe` | 04:11:40 / 2,937,344 B / `009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B` | **21:11:44 / 2,949,632 B / `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB`** |
| staged mirror `resources/runtime/modules/模块16_TUI终端面/target/release/eureka-tui.exe` | 04:11:40 / 2,937,344 B / `009D6DBB…` | **21:11:44 / 2,949,632 B / `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB`** |

### 2.3 `resources/runtime/manifest.json` 与计数

| 项 | 刷新前 | 刷新后 |
|---|---|---|
| manifest mtime / size | 2026-12-18 16:03:26 / 12,171 B | **2026-12-18 21:24:17 / 12,174 B** |
| `generatedAt` (UTC) | `2026-12-18T08:03:26.869Z` | **`2026-12-18T13:24:17.247Z`** |
| `components.modules` | sha `E9397F5CC33CEC4B307D7D95BACFE1A07C8190343A792BA3048293F113041184` / size 30,290,138 / fileCount 784 / version `1.9.13` | **sha `A04FB108BE13452C629D67FC5B3F5676CBEA205AC88A2064E2FC3E066881614F` / size 30,332,611 / fileCount 784 / version `1.0.0-a`** |
| `components.tui` | sha `009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B` / size 2,937,344 | **sha `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB` / size 2,949,632** |
| `components.templates` version | `1.9.13` | **`1.0.0-a`**（sha/size 未变：3F4C6985… / 1,610,075 / 125 files） |
| `modulesMirror` | moduleCount 20 / totalFiles 784 / totalBytes 30,290,138 | **moduleCount 20 / totalFiles 784 / totalBytes 30,332,611** |
| `modulesMirror` 中模块16条目 size | 2,937,344 | **2,949,632** |
| runtime 总体积 | 4,202 files / 1,810,403,960 B | **4,202 files / 1,810,446,436 B**（+42,476 B） |

镜像树变化模块（其余 17 模块 files/bytes 不变）：
- `模块13_Homura-s-gun锚点契约`：1,982,050 → 1,982,917 B（93 files 不变）
- `模块16_TUI终端面`：2,937,344 → 2,949,632 B（1 file）
- `模块i_EurekaProkaryon`：3,016,528 → 3,045,846 B（125 files 不变）

---

## 三、刷新后逐项核验（38/38 项 PASS）

证据：`verify_prepack.json` / `verify_prepack.txt` / `node_assertions.json`。

1. **session 三文件同源一致**：`execution.py` / `model_runner.py` / `provider_runner_pool.py` 的 source == staged == mirror sha256 全部相等；execution 三项新代码标记齐全。
2. **TUI 新 hash**：staged `resources/eureka-tui/eureka-tui.exe` = staged mirror = release 源 = `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB`（2,949,632 B）。
3. **manifest 新鲜度/计数**：见 §2.3；`analyzeModuleMirror` 结果为 20 模块 / 784 文件 / 30,332,611 B / `violations=[]`，与 manifest `modulesMirror` 及 `components.modules` 完全一致；`analyzeRuntimeStaging` 白名单两项 `existsInSource=true`。
4. **before-pack 自有断言（node 只读探针）**：`analyzeModuleMirror().violations=[]`；`inspectStagedRuntimeModules().forbiddenHits=[]`；实际 staged 模块文件集合与 before-pack 期望条目集合**精确相等**（expected 784 == actual 784，无 extra/missing，逐模块字节数无差异）。
5. **`test_context_*.py` 排除生效**：
   - 源目录 4 个：`modules/模块0_核适配层/test_context_usage_contract.py`、`modules/模块i_EurekaProkaryon/session/test_context_auto_compaction.py`、`modules/模块i_EurekaProkaryon/session/test_context_overflow_signal.py`、`modules/模块i_EurekaProkaryon/session/test_context_usage_model_contract.py`。
   - `resources/runtime/**` 与 `resources/eureka-tui/**` 内 `test_context_*` 命中 **0**；staged 模块内 `test_*.py` / `*_test.py` / `conftest.py` 命中 **0**。
6. **违规扫描（只读）**：staged 模块树及 runtime 内 `__pycache__`=0、`*.pyc/*.pyo`=0、`test_*` 测试文件=0、模块内 `tests/test/__tests__` 目录=0、`out-offset`=0、`test_reports`=0、X6 packaging skill=0、模块内 `node_modules`=0、`.db`=0。
   - `data/` 说明（均按 before-pack 设计、非违规）：`modules/模块3_控制面闸门/data/` 仅白名单文件 `capability_semantics.projection.json`；`modules/模块13_Homura-s-gun锚点契约/ui/data/` 为 `runtimeModuleFilter` 按设计包含的非模块根 data（8 个文件，与源同构，属 `RUNTIME_MODULES` 特殊放行）；`modules/模块14_崔判官系统/cui/f1/snapshots/` 仅白名单文件 `cold_start_v2.json`。
   - runtime 整体 `tests` 目录仅依赖基线 4 个（python site-packages）：`certifi/tests`、`jsonschema/tests`、`jsonschema_specifications/tests`、`referencing/tests`（与 16:03 staging 基线一致）。
7. **`out/main/index.js`**：mtime **2026-12-18 21:11:08**、size 27,258,264 B、sha256 **`D4A9C1DF727D84831F066263CC0B7A883F4437E786CEA0779B81C03573353ED2`**（未变，符合 21:11:08 / d4a9c1df 预期）；包含 `model_context_overflow` ✅（`last_prompt_tokens` / `MAX_AUTO_COMPACTION_PER_TURN` 属 Python 内核 `execution.py` 标记，不在 JS bundle 中）。
8. **`dist/`**：仍为空（entries=[]）；`dist/`、`out/` 内无 `*setup*.exe` / installer 命中（0）。
9. **`package.json`**：`EurekaAgent` version **`1.0.0-a`**。
10. **packaging-preflight**：经 Python subprocess 调 `node scripts/packaging-preflight.js`，rc=0，timed_out=false，耗时 1.28s；结果 **PASS=311 / WARN=0 / FAIL=0**（`preflight_summary.json` / `preflight.log`）。安装器说明页/欢迎页/notice 静态断言均在 PASS 集内（NSIS 欢迎页/说明页 3 段文案/说明页字符校验等）。
11. **openapi:check（只读）**：经 Python subprocess `cmd.exe /d /s /c pnpm openapi:check`（实际 `tsx scripts/generate-openapi-spec.ts --check`），rc=0，耗时 1.22s，输出 `openapi:check passed`；生成文件 `src/main/apiServer/generated/openapi-spec.json` 前后 sha256/mtime_ns/size 完全不变（`4EFD52F47D8FAC9A4389298E63CE5D5342A133F376C3F13A7D6ECCDC3A1322EF` / 90,317 B）→ 未写文件。
12. **dev 进程状态（未 kill）**：pre 24 进程 / post 24 进程；`start_dev.py` PID 28996 存活（start 19:55:57）、`electron-vite preview --skipBuild` PID 10964（start 19:56:11）、electron 主进程 PID 24836（start 19:56:12）等存活；内核 server PID 27020（start 19:56:18，参数跑源码 `modules/模块i_EurekaProkaryon/session/server.py`，端口 23336）；`eureka-tui.exe` 未运行。

---

## 四、发现与残余（重要）

1. **真实打包前仍需停 dev**：本次 staging 在 dev 运行中完成且无文件锁报错，但真实 `electron-builder` / NSIS 打包会触碰 `out/`、`resources/**`、`dist/` 与 electron 进程，正式打包前须按流程停止 dev（含 electron / preview / 后台 python 进程），避免文件锁与产物竞争；本次按指令未停 dev。
2. **真实打包仍需 `pnpm rebuild selection-hook`**：本次未执行 native rebuild（不属 staging）；正式打包前必须重建 selection-hook（Electron ABI 匹配）。
3. **真实打包仍需 `electron-vite build`**：当前 `out/main/index.js` 仍为 21:11:08 构建物（已核验含 `model_context_overflow`）；本次未重跑 electron-vite build，`dist/` 仍空、未产出 setup.exe。正式 pack 流程需重新构建（并确保 `rebuild selection-hook` 在正确时点执行）。
4. **运行中 dev 内核进程早于最新源码**：内核 server PID 27020 启动于 19:56:18，早于 20:36~21:08 的 `provider_runner_pool.py` / `model_runner.py` / `execution.py` 更新 → 该 dev 进程尚未加载最新内核代码；如需活测新代码需重启 dev（本次按指令未重启）。staged 目录已是最新，重启后的打包/运行链路使用的是最新源。
5. **staging 是时点快照（21:24:17）**：若源文件在此后再次变更，真实打包会再次运行 `before-pack.js` 自动重新 staging；若要求 staged 目录与最终包严格一致，建议正式打包前再跑一次 preflight + 本报告核验脚本。
6. **实际情况与预期一致**：preflight 311/0/0（预期 311/0/0）；openapi:check 通过且只读；dist 空、无安装包；TUI/session/manifest 均已刷新到 21:11/21:08 最新版本；`test_context_*.py` 与违规文件均未进入 runtime/mirror。

---

## 五、证据文件清单（`test_reports/packaging_prep_20261218/prepack_recheck/`）

| 文件 | 用途 |
|---|---|
| `pre_refresh_snapshot.json` | 刷新前快照（mtime/hash/计数/dev 进程/openapi 前置状态） |
| `run_before_pack.js` | 沿用 staging 方法的 fake-context runner（调用 before-pack.default） |
| `run_staging.py` | Python subprocess node 执行器（timeout 280s，记录 stdout/stderr/rc/耗时） |
| `before_pack_run.json` / `before_pack.stdout.log` / `before_pack.stderr.log` | staging 运行记录（rc=0, 7.33s, stderr 空） |
| `node_runner_result.json` | `analyzeModuleMirror` / `analyzeRuntimeStaging` 运行结果 |
| `node_assert_probe.js` / `node_assertions.json` | before-pack 自有断言（violations/forbiddenHits/逐条 entries） |
| `verify_prepack.py` / `verify_prepack.json` / `verify_prepack.txt` / `verify_prepack_run.log` | 刷新后逐项核验（38/38 PASS） |
| `run_checks.py` / `preflight.log` / `preflight_summary.json` | preflight 311/0/0 证据 |
| `openapi_check.txt` / `checks.json` | openapi:check 只读通过 + spec 前后不变 + dev 状态 |
| `dev_processes_post.json` | 刷新后 dev 进程快照（未 kill，24 进程） |
| `REPORT.md` | 本报告 |

**结论**：打包暂存已刷新到最新且就绪性核验全部通过（38/38 PASS；preflight 311/0/0；openapi:check 通过且只读）。主线程在停 dev、执行 `pnpm rebuild selection-hook` 与 `electron-vite build` 后即可一声指示进入正式打包；本次未触发任何打包/构建/安装包产出。
