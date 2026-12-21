# blackbox 诊断导出增强报告（目标机诊断 + 错误摘要）

- 日期：2026-12-20
- 范围：`cherry-studio-v1.9/src/main/services/blackbox/`
- 变更档：`.trae/documents/20261220_模块10_黑盒诊断导出增强.md`
- 结论：**已完成**（新增导出文件与 README 段、生产接线、测试全绿；未修改 `packages/blackbox` 契约）

## 1. 变更文件

| 文件 | 变更 |
|---|---|
| `cherry-studio-v1.9/src/main/services/blackbox/targetDiagnostics.ts`（新增） | 目标机诊断与 app 错误摘要纯/DI helper：清单对账、目录/端口/服务采集、日志错误指纹聚合、脱敏、absent 构造 |
| `cherry-studio-v1.9/src/main/services/blackbox/export.ts` | `DiagnosticsExportDeps` 增加可选 `targetDiagnostics` / `appErrorDigest`；导出写 `target-diagnostics.json`、`app-error-digest.json`；2s fail-open 保护；README 追加两段；JSON 格式化器与 README 摘要格式化器 |
| `cherry-studio-v1.9/src/main/services/blackbox/index.ts` | 生产导出接线注入真实只读 collector（app/userData/EUREKA env/runtimeRoot/node:fs 尾读、端口 TCP 探测、runtime_ports.json、sidecar、instanceInfo、logs 尾窗） |
| `cherry-studio-v1.9/src/main/services/blackbox/__tests__/targetDiagnostics.test.ts`（新增） | 11 个用例（内存 fs fixture，零真实 IO）：清单缺失/漂移/额外目录、aux/auxiliary、CUI report、端口、早期 ENOENT、topN、脱敏、absent、导出接线/fail-open |
| `cherry-studio-v1.9/src/main/services/blackbox/__tests__/export.test.ts` | 导出文件全集断言按先例机械追加 `app-error-digest.json` / `target-diagnostics.json` |
| `cherry-studio-v1.9/src/main/services/blackbox/__tests__/export.test.ts` 等既有套件 | 未改其他旧断言/旧导出文件行为 |

## 2. 新增导出文件与字段

### `target-diagnostics.json`（schemaVersion `1.0.0`）

- 顶层：`schemaVersion`、`capturedAtMs`、`absent?`/`reason?`/`error?`、`app`、`modules`、`services`、`dataDirs`、`ports`、`overall`、`warnings`。
- `app`：`version`、`isPackaged`、`platform`、`arch`、`instanceTag`、`mode`、`spectrumOffset`、`instanceSource`（`instanceInfo` / `env` / `absent`）。
- `modules`：`absent`/`reason`、`runtimeRootTail`、`runtimeRootSource`、`modulesDirTail`、`modulesDirExists`、`manifestReadable`、`manifestReason`、`manifestSchemaVersion`、`manifestModules`、`actualModuleDirs`、`missingModules`、`extraDirs`、`manifestFileCount`、`manifestFileCountComplete`、`actualFileCount`、`fileCountDiff`、`fileCountsMatch`、`countsMatch`、`fileCountDrift[]`（`{name, manifestFiles, actualFiles, diff}`）。
- `services`：
  - `hsg`：`port`（env `EUREKA_HSG_PORT` 优先，其次 8779 + `EUREKA_SPECTRUM_OFFSET`，与 `EurekaAuxServices.resolveHsgPort` 同式）、`portSource`、`listening`、`probeMethod`、`reason`。
  - `cui`：`dir{exists,fileCount,nonEmpty}`、`report{exists,fileName,readable,status,updatedAt,mtimeMs,reason}`（候选 `f1_status.json` / `cui_producer_report.json`，仅 basename）。
- `dataDirs`：`hsg` / `cui` / `aux`（旧）/ `auxiliary` / `bridge` / `kernel` 的 `{exists,fileCount,nonEmpty,isDirectory?}`，显式并列旧 `aux` 与 `auxiliary`。
- `ports`：`api` / `kernel` / `bridge` 各自 `{expected,expectedSource,actual,actualSource,port,listening,probeMethod,reason}` + `runtimePortsReadable`/`runtimePortsReason`/`bridgeSidecarPresent`；来源 env / runtime_ports.json / bridge sidecar；探测为安全 TCP connect（400ms，失败 null+reason）。
- `overall`：`{status: ok|degraded|absent, warningCount}`；`warnings` 汇总模块缺失/漂移、manifest 不可读、端口未监听、legacy aux 等。
- 缺源：未注入/超时/异常/返回 null → `{schemaVersion, capturedAtMs, absent:true, reason, error?}`，不阻断导出；所有采集项单项失败只记 reason 不抛。

### `app-error-digest.json`（schemaVersion `1.0.0`）

- 顶层：`schemaVersion`、`capturedAtMs`、`absent?`/`reason?`/`error?`、`scannedFiles[]`、`readBytes`、`totalErrorLines`、`noiseFiltered`、`items[]`、`truncatedGroups`、`warnings`。
- 扫描 `<userData>/logs` 最近 3 个 `app.*.log`；每文件最多末尾 4MB（小文件完整），截断时丢弃可能半行首行；复用 `isRunning check` debug 去噪规则。
- 错误行匹配：`[error]`、`"level":"error|fatal|critical"`、`ERROR`、`ENOENT`、`Uncaught`/`Unhandled`、`spawn ... fail/error/ENOENT` 等；不限于末 200 行（测试用 260 行 padding 验证早期 ENOENT 仍进入）。
- 指纹：规范化时间戳、`ses_*` / `session_*` id、路径末段（`sanitizeSummary`）；分类 `ENOENT`/`spawn`/`i18n`/`kernel`/`bridge`/`other`；聚合 `count`、`firstSeen`/`lastSeen`（ISO + ms）、`level`、`category`、`sample`（≤300 字，先路径脱敏再密钥形态脱敏），按 count / 最近排序取 top ≤30，记录 `truncatedGroups`。
- 缺 logs：`logs_dir_unavailable` / `logs_dir_absent` / `logs_dir_not_directory` / `logs_dir_unreadable` / `no_app_log_files` → 显式 `absent:true + reason`。

### `README.txt` 追加内容（不改既有段）

- 追加「目标机诊断（target-diagnostics.json）」段：app 概要、模块缺失/额外/文件数漂移、HSG/CUI、`dataDirs`（含 `aux(旧)` 与 `auxiliary`）、端口 expected/actual/listening、overall/warnings。
- 追加「错误摘要（app-error-digest.json）」段：扫描文件/字节/总错误行/噪声计数、分类计数、top 指纹（含 `count× [category] ... sample`，尤其 ENOENT/spawn）。
- 既有段与文件保持不变；导出文件全集由 10 件增至 12 件。

## 3. 测试与证据

### 改前先红（已启用）

- 测试先于实现编写（`targetDiagnostics.test.ts` + `export.test.ts` 文件全集断言先改）。
- 红跑命令（`cherry-studio-v1.9`）：
  `pnpm exec vitest run --project main src/main/services/blackbox/__tests__/targetDiagnostics.test.ts src/main/services/blackbox/__tests__/export.test.ts`
- 结果：**rc=1**；`targetDiagnostics.test.ts` 因模块 `../targetDiagnostics` 尚不存在失败；`export.test.ts` 断言导出文件全集缺 `app-error-digest.json`/`target-diagnostics.json` 失败（已保存 `red.txt`）。

### 实现后转绿（最终）

- 全 blackbox 套件命令：
  `pnpm exec vitest run --project main src/main/services/blackbox/__tests__`
- 结果：**rc=0**；**18 test files passed / 145 tests passed**（见 `green_blackbox_all_final.txt`）。
- 目标必跑件（早前单独复跑）：`targetDiagnostics.test.ts` 11 + `export.test.ts` 11 + `export.r9.test.ts` 5 + `export.e31.test.ts` 4 + `export.e57.test.ts` 15 = **46 passed / rc=0**（见 `green_required.txt`）。

### 类型检查（附注）

- `pnpm run typecheck:node`：**rc=2**，仓库存在多处在本次变更前已存在的类型错误（如 `src/main/apiServer/routes/agents/handlers/sessions.ts`、既有 blackbox 测试 `export.test.ts(137) schemaVersion '1.9.0' vs '1.10.0'` 等）。
- 过滤 `services/blackbox` 后：本次新增/修改文件零新增错误，仅剩上述既有 `export.test.ts(137)` 存量错误（未顺手修改以保持范围最小；见 `typecheck_node2.txt`）。

### 脱敏验证

- fixture 使用 `C:\secret\user\...` 路径与 `sk-secret...` 假密钥；测试断言：
  - `target-diagnostics.json` 序列化文本不含 `secret` 与 `C:`（只输出模块名/相对名/末段）；
  - `app-error-digest` 序列化文本不含 `C:\secret`、`sk-secret`，item sample ≤300 字且不含 `secret\user`；
  - `scannedFiles[].name` 仅 basename；topN 指纹不含 `ses_abc` 与 `C:\secret`。

## 4. 残余与说明

- 未修改 `packages/blackbox` 契约/snapshot schema（按任务优先不改；新文件为本地导出侧 add-only 产物）。
- 未启真实 Electron/打包/安装，未触碰真实用户数据或密钥；生产 collector 以 DI 接线的真实 node:fs/net 实现未在本次约束下做实机 E2E，真实行为留待目标机实跑验证。
- 端口 expected 仅来自 env（`EUREKA_API_PORT` / `EUREKA_KERNEL_PORT|BASE_URL` / `EUREKA_BRIDGE_PORT|BASE_URL`），actual 来自 `runtime_ports.json` 与 bridge sidecar；env 缺席时 expected=null（诚实，不伪造谱默认口）。
- `targetDiagnostics` 的 `modules` 遍历设 6000 条目上限；日志每文件尾窗 4MB×3，导出侧 2s 总保护，避免阻塞主流程。
- 旧 `aux` 与 `auxiliary` 同时保留导出：`legacy_aux_dir_present` / `auxiliary_dir_absent` 进入 warnings，便于确认修复迁移状态。
