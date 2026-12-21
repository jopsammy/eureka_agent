# 打包就绪审计 / 暂存刷新报告（FINAL · 含第二次刷新）

- 时间：2026-12-18 21:38（本地时间）；续接自 21:24 第一次刷新（task_id=`ses_d76aecdc9ffeZwdxMqlsMmt1yo`）
- 角色：暂存刷新叶（general）；本节点显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch），未向下委派。
- 写面：仅 `cherry-studio-v1.9/resources/runtime/**`、`cherry-studio-v1.9/resources/eureka-tui/**`、`test_reports/packaging_prep_20261218/prepack_recheck/**`；未改源码/package.json/构建配置/其它资源；禁止 question（未调用）。
- 边界：**未停止 dev**、**未运行 electron-builder / makensis / electron-vite build / 完整打包**、**未产出安装包**。
- 证据保留：第一轮证据（`REPORT.md` 及 `prepack_recheck/` 根下各文件）**原样保留未覆盖**；本轮全部新证据落 `test_reports/packaging_prep_20261218/prepack_recheck/run2/`。

---

## 一、执行方法（同第一轮安全方法）

- 复核 `scripts/before-pack.js`：`require('electron-builder')` 仅取 `Arch.arm64` 枚值；`exports.default(context)` 只执行 staging（`stageRuntimeBundle` → eureka-tui 复制 → `writeRuntimeManifest` → `assertNodePtyNative` → rtk 缓存命中 → `Skipping install`（win32/x64 == 当前平台）→ 改写 fake context filters）。不触发 electron-builder、makensis、electron-vite build 或安装包产出。
- fake context：`{ arch:'x64', packager:{ platform:{ name:'windows' }, config:{ files:[{ filter:[] }] } } }`。
- Python `subprocess` 调 `node.exe` 运行 `run2/run_before_pack_r2.js`（timeout 280s）：rc=0，timed_out=false，耗时 **6.42s**（`elapsedMs=5345`），stderr 0 字节，filters=116。
- dev 状态：staging 期间 24 个相关进程在跑（`start_dev.py` PID 28996 / `electron-vite preview --skipBuild` PID 10964 / electron 主进程 PID 24836 / 内核 server PID 27020 等；`eureka-tui.exe` 未运行）；staging 成功无文件锁错误；dev 日志继续增长（`start_dev_latest.log` mtime 21:38:26 → 21:38:48，size 19,910,416 → 19,912,631）；除 1 个 electron utility 子进程 PID 更替（13152→19240）外主进程 PID 稳定。dev 未被 kill。
- 说明：`resources/runtime/modules/` 被 `stageRuntimeModuleMirror` 重建为镜像树，模块 i session 的 staged 与 mirror 为同一路径（双检同源）。

---

## 二、本轮两处改动的核验结果

### 2.1 `provider_contract.json`（deepseek-flash.limit.context = 1000000）

| 项 | 刷新前 staged（第一轮产物） | 本轮刷新后 staged / 源 |
|---|---|---|
| sha256 | `BD43C731B3B6527D968D844A8061F198409E9BB08AF5A24FDF45966468F97A94` | **`DEE9A6307EF940379308CF6B52613A83A97CE20B758347138D5EB8AC39740155`**（与源一致，符合预期） |
| mtime / size | 2026-12-18 16:31:02 / 3,977 B | **2026-12-18 21:34:07 / 3,977 B**（源同左） |
| `providers.deepseek.models["deepseek-flash"].limit.context` | 1,380,000 | **1,000,000**（源/ staged 均 1,000,000） |

- 与上一轮 staged JSON 做递归路径 diff：**仅 1 条差异** —— `providers.deepseek.models.deepseek-flash.limit.context: 1380000 → 1000000`；其余值未变。
- 路径：`modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 源；staged 为 `resources/runtime/modules/模块i_EurekaProkaryon/contracts/provider_contract.json`（同一 runtime/modules 树）。

### 2.2 GUI 陈旧超时兜底修复（`EurekaAgentService.ts` + `out/main/index.js`）

| 项 | 实测值 |
|---|---|
| 源码 `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | mtime **2026-12-18 21:34:48** / 677,511 B / sha256 `DAFC04DC47492531F04DB1C6E8D4C8F08754A9CF23D68BB22CF10107D9299F97`；含 `terminalErrorCodeOfState` ✅、`terminalReasonOfState` ✅ |
| `out/main/index.js` | mtime **2026-12-18 21:35:33** / size **27,258,618 B** / sha256 **`F021840166622483707019D8326BD93688F87E5C89890B6F74480A46EE6943AC`**（与预期一致） |
| 时序 | 源码 mtime 21:34:48 **早于** out mtime 21:35:33 ✅ |
| 标记 | 含 `model_context_overflow` ✅（`last_prompt_tokens` / `MAX_AUTO_COMPACTION_PER_TURN` 仍属 Python 内核 `execution.py` 标记，不在 JS bundle） |

---

## 三、staging 刷新后其余关键项

- **session 三文件**（源本轮未再变，staged 与源 hash 一致，与第一轮相同）：
  - `execution.py`：2026-12-18 21:08:16 / 477,280 B / `C89D1ED929FF39BE186321DB7F8B7863C214CEE22EF5BC79A090223FAAAEDB37`；标记 `last_prompt_tokens` / `MAX_AUTO_COMPACTION_PER_TURN` / `model_context_overflow` 均存在。
  - `model_runner.py`：2026-12-18 20:37:01 / 82,789 B / `1C96D50813419A068F813729E515BABBF86DD5CCB879A3BFDB9DFE0F3CB23BBF`。
  - `provider_runner_pool.py`：2026-12-18 20:36:53 / 35,143 B / `5F0A5331E1DC66359AE5A4C2DA6CCEE38FEB46FA946CB19F2B9DEC111894B6A1`。
- **eureka-tui.exe**：`resources/eureka-tui/eureka-tui.exe`、staged mirror `resources/runtime/modules/模块16_TUI终端面/target/release/eureka-tui.exe`、release 源三者均为 **`571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB`**（2,949,632 B，mtime 21:11:44）。
- **manifest**：
  - 刷新前：mtime 21:24:17 / size 12,174 / `generatedAt=2026-12-18T13:24:17.247Z`，`components.modules.sha256=A04FB108BE13452C629D67FC5B3F5676CBEA205AC88A2064E2FC3E066881614F`。
  - 刷新后：mtime **21:38:35** / size 12,174 / sha256 `05FDE6BC3392015EC3C968E4D615E217EAA13BD15A06AE8FEF0DFB5EB1EFB951` / `generatedAt=2026-12-18T13:38:35.431Z`；`components.modules.sha256=929A21AF02DFFC78CAEB5238218BB4758AD9E48E95135454BFD0E20B18B15261`（size 30,332,611 / fileCount 784 / version `1.0.0-a`）；`modulesMirror` moduleCount 20 / totalFiles 784 / totalBytes 30,332,611；`components.tui` sha `571B2100…` / size 2,949,632；`components.templates` 3F4C6985… / 1,610,075 / 125 / `1.0.0-a`（未变）。
  - runtime 总量：4,202 files / 1,810,446,436 B（与第一轮相同总量；本轮 provider_contract 内容等长替换，总字节不变）。
- **测试文件与违规扫描**：源 4 个 `test_context_*.py` 在 runtime/eureka-tui 命中 **0**；staged 模块内 `test_*.py`/`*_test.py`/`conftest.py`=0、`__pycache__`=0、`*.pyc`=0、模块内 `tests/test` 目录=0、`out-offset`=0、`test_reports`=0、X6 skill=0、模块内 `node_modules`=0、`.db`=0；before-pack `analyzeModuleMirror().violations=[]`、`inspectStagedRuntimeModules().forbiddenHits=[]`；staged 树与 before-pack 期望条目集合精确相等（784 == 784，无 extra/missing，逐模块字节无差）。`data/` 仅既有合规项（模块3 `data/` 仅白名单 projection 文件；模块13 `ui/data/` 8 文件按 runtimeModuleFilter 设计包含；模块14 snapshots 仅白名单 `cold_start_v2.json`）；runtime 整体 `tests` 目录仍仅 python site-packages 依赖基线 4 个。
- **`dist/`**：仍为空（entries=[]）；`dist/`、`out/` 无 `*setup*.exe` 命中。
- **package.json**：`EurekaAgent` version **`1.0.0-a`**。

---

## 四、preflight / openapi / dev / 核验汇总

- **packaging-preflight**：Python subprocess 调 `node scripts/packaging-preflight.js`，rc=0，timed_out=false，耗时 1.42s，结果 **PASS=311 / WARN=0 / FAIL=0**（与预期一致）；NSIS 说明页/欢迎页/说明页文案等静态断言在 PASS 集内（`preflight_r2.log` / `preflight_r2_summary.json`）。
- **openapi:check（只读）**：`cmd.exe /d /s /c pnpm openapi:check`（`tsx scripts/generate-openapi-spec.ts --check`），rc=0，耗时 1.16s，输出 `openapi:check passed`；`src/main/apiServer/generated/openapi-spec.json` 前后 sha256 `4EFD52F47D8FAC9A4389298E63CE5D5342A133F376C3F13A7D6ECCDC3A1322EF` / mtime_ns / size 90,317 完全不变（只读，未写文件）。
- **本轮核验项**：`verify_prepack_r2.py` 共 **45/45 项 PASS**（`verify_prepack_r2.json` / `verify_prepack_r2.txt`）。
- **dev 状态（未 kill）**：检查前后均 24 个相关进程；核心 PID 稳定：`start_dev.py` 28996、`electron-vite preview` 10964、electron 主进程 24836、内核 server 27020（source 版 `modules/.../session/server.py`，端口 23336）；`eureka-tui.exe` 未运行；`start_dev_latest.log` 21:38:26 → 21:38:48 持续增长。

---

## 五、残余（真实打包前仍需处理）

1. **停 dev**：真实 `electron-builder`/NSIS 打包前须停止 dev（electron/preview/后台 python），本次按指令未停。
2. **`pnpm rebuild selection-hook`**：仍待正式打包前执行（本轮未跑 rebuild）。
3. **`electron-vite build`**：本轮未重跑构建；当前 `out/main/index.js` 为 21:35:33 新构建（`F0218401…`，已核验），`dist/` 仍空、无 setup.exe；正式打包流程仍需按要求执行构建步骤。
4. **运行中 dev 进程早于最新代码**：dev 的 electron 主进程 PID 24836 启动于 19:56:12、内核 server PID 27020 启动于 19:56:18，早于 20:36~21:08 的 Python 内核更新与 21:11 / 21:34~21:35 的 `out/main/index.js` 重建 → 运行中的 dev 尚未加载最新内核/最新 GUI bundle；如需活测新行为需重启 dev（本轮未重启）。
5. **时点快照**：本次 staging 时点为 manifest `generatedAt=2026-12-18T13:38:35.431Z`（21:38:35 本地）；若源或 `out/` 之后再次变更，正式打包前需重跑 staging/preflight 并复验。

---

## 六、证据文件清单（本轮 `prepack_recheck/run2/`；第一轮根目录证据保留）

| 文件 | 用途 |
|---|---|
| `pre_refresh_snapshot_r2.json` | 第二次刷新前快照（含旧 staged provider_contract JSON 原文、out/main、TS 源码、manifest、dev 状态） |
| `run_before_pack_r2.js` / `run_staging_r2.py` | 同第一轮 fake-context runner 与 Python subprocess 执行器 |
| `before_pack_run_r2.json` / `before_pack_r2.stdout.log` / `before_pack_r2.stderr.log` | 本轮 staging 运行记录（rc=0, 6.42s, stderr 空） |
| `node_runner_result_r2.json` | analyzeModuleMirror / analyzeRuntimeStaging 结果 |
| `node_assert_probe_r2.js` / `node_assertions_r2.json` | before-pack 自有断言（violations=[] / forbiddenHits=[] / entries） |
| `verify_prepack_r2.py` / `verify_prepack_r2.json` / `verify_prepack_r2.txt` / `verify_prepack_r2_run.log` | 45/45 PASS 核验证据 |
| `run_checks_r2.py` / `preflight_r2.log` / `preflight_r2_summary.json` | preflight 311/0/0 证据 |
| `openapi_check_r2.txt` / `checks_r2.json` | openapi:check 只读通过 + spec 前后不变 + dev 状态 |
| `dev_processes_post_r2.json` | 检查后 dev 进程快照（未 kill） |

**结论**：两次新改动均已进入 staging 并复核通过——`provider_contract.json` 的 `deepseek-flash.limit.context=1000000`（staged==源，仅该字段相对上轮变化）、`out/main/index.js` 新 hash/mtime/size 正确且源文件 mtime 21:34:48 早于 out 21:35:33；45/45 核验 PASS，preflight **311/0/0**，openapi:check 通过且只读；staged 暂存就绪。真实打包仍需停 dev + `pnpm rebuild selection-hook` + `electron-vite build` 后执行（本轮全部未触发）。
