# F44-B · 运行时三层根 / Runtime Resolver / Runtime Doctor · REPORT

> 工作包：**F44-B**（f44 Runtime Bundle）
> 日期：2026-12-02
> 负责人：F44-B 工作包负责人（本次直接执行，未再下拉子代理）

## 〇、召回块 · 逐节点（逐字保留）

每次委派/每个节点/每个检查点显式召回：
- skill 名：`G0-zero-mask-meta-discipline-ritual`
- 别名：`Zero / lelouch`
- 要求：每个节点显式召回；继续向下传递本召回块；未含本召回块的委派无效、不得派发。

本包各节点召回：N0 读锚 → N1 设计档 → N2 纯函数 → N3 测试 → N4 红先证 → N5 类型/收口，均显式召回。

## 一、task_id

`task_id: 缺失 / 当前不可判定`（本次 F44-B 为单闭包直接执行，未拉起下层 subagent，故无 `ses_...` 返回值可抄录；不伪造。）

## 二、四锚读取确认（重入闸门）

`四锚已读: spec.md / topology.md / tasks.md / checklist.md`（`D:\eureka_agent\.trae\specs\f44-runtime-bundle\`，2026-12-02）+ 同目录 `note.md`。
另读：变更档 `20261202_模块0_f44-runtime-bundle.md`、F702 `spec.md §十三-4` / `checklist.md §12.1` / `1-01c/freeze_result.md`、`electron-builder.yml`、`before-pack.js`、`BridgeProcessManager.ts`、`OpenCodeKernelManager.ts`、`start_dev.py`、`.nodejs`、`resources`。

## 三、交付物

| # | 路径 | 说明 |
|---|---|---|
| 1 | `.trae/specs/f44-runtime-bundle/ledger/runtime_architecture.md` | 设计档：三层根 / 目录布局 / 解析规则 / PATH 注入 / Doctor 契约 / manifest 字段 / 与 F702·.nodejs·f29 W6 关系 / 设计建议 |
| 2 | `.trae/specs/f44-runtime-bundle/ledger/runtime-manifest.example.json` | manifest 结构示例（`TODO_` 标注，不填假版本） |
| 3 | `cherry-studio-v1.9/src/main/services/runtime/runtimePaths.ts` | 纯函数（无 Electron）：`resolveAppRoot` / `resolveProjectRoot` / `resolveRuntimeRoot` / `resolveRuntimeMode` / `resolveToolPaths` / `buildRuntimeEnv` |
| 4 | `cherry-studio-v1.9/src/main/services/runtime/__tests__/runtimePaths.test.ts` | 主进程单测 18 例 |
| 5 | `test_reports/f44/b/**` | 证据（green / red / typecheck / runner） |

## 四、设计要点（承 design 档）

- **三层根**：`appRoot`(只读) / `projectRoot`(可写) / `runtimeRoot`(`resources/runtime`)；**`projectRoot` 绝不回退 `appRoot`**（缺省 fail-loud）。
- **解析**：dev = `<appRoot>/resources/runtime`；packaged = `<resourcesPath>/runtime`；`EUREKA_APP_ROOT/PROJECT_ROOT/RUNTIME_ROOT` 覆盖。
- **模式**：`bundled`(默认) / `system` / `hybrid`（非法值回落 bundled）；逐运行时 `EUREKA_PYTHON/NODE/GIT/LLAMA_SERVER` 覆盖优先级最高。
- **PATH 注入**：`buildRuntimeEnv` 只返回新对象，仅前置 bundled/env 绝对目录，**不改全局 PATH / 不改入参 env**；`PYTHONPATH=<runtimeRoot>/modules`；`PYTHONNOUSERSITE=1`（bundled/hybrid）。
- **平台**：`win32/darwin/linux` 键，`win32` 用 `python/python.exe`、`git/cmd/git.exe`，posix 用 `python/bin/python3`、`git/bin/git`；无 `.exe` 硬编码。
- **llama**：`backends` 顺序固定 CUDA→Vulkan→CPU；主路径确定性取 CPU，GPU 是否可用由 F44-A 探测覆盖（本包不伪造 GPU 成功）。
- **Doctor 契约**：每运行时 `source/version/path/health/detail/overridable/repair`；机判锚 RD-1..RD-6（见设计档 §五.3）。
- **manifest 字段**：`schemaVersion/generatedAt/platforms/components[{name,version,license,platform,backend,relativePath,sha256,sizeBytes,source}]`。
- **复用关系**：Python 承 F702 1-01c（embeddable 3.13.5 + `pip --target`，`_pth` 不含 `import site`；`_pth` 的仓内 `modules` 路径须改为相对 `runtime/modules`）；Node 承 `.nodejs` 24.11.1；projectRoot 承 f29 W6 `EUREKA_PROJECT_ROOT`（但产品态禁 appRoot 回退）。

## 五、测试证据（通道 A · 两跑制）

| 项 | 结果 | 证据 |
|---|---|---|
| GREEN（原实现） | `1 file / 18 tests passed`，rc=0 | `test_reports/f44/b/green_runtimePaths.txt` |
| **RED-first（变异体）** | `2 failed / 16 passed`，rc=1；`red_first_established=True` | `test_reports/f44/b/red_runtimePaths.txt` |
| GREEN（还原后复跑） | `1 file / 18 tests passed`，rc=0 | `test_reports/f44/b/green_runtimePaths_after_restore.txt` |
| GREEN（最终、注释整理后） | `1 file / 18 tests passed`，rc=0 | `test_reports/f44/b/green_runtimePaths_final.txt` |

**变异体（反事实）**：
- M1：`resolveProjectRoot` 缺省回退 `appRoot` → 触发 `RD-1 ... toThrow` 失败（证明 J1 红线可红）。
- M2：`system` 模式返回 bundled 路径 → 触发 `RD-2 expected {name:'python'} to match object {source:'system',path:'python'}` 失败（证明 system 覆盖可红）。

执行器：`test_reports/f44/b/_runner.py` / `_redfirst.py`（经 Python `subprocess` 调 `node.exe`，`creationflags=0x08000000` 无窗，180s 时间墙）。

## 六、类型检查

- 运行：`tsgo --noEmit -p tsconfig.node.json --composite false`（native `tsgo.exe`，非 node.exe）。
- 结果：**1 error，均与本包无关**——`src/main/services/idepanel/traceAggregator.ts(308,11): TS2322`（既有文件，未在本包写面；F44-B 未触碰）。
- `services/runtime` / `runtimePaths` **0 error**。证据：`test_reports/f44/b/typecheck_node.txt`。

## 七、诚实边界 / 残余

| # | 项 | 状态 |
|---|---|---|
| R1 | manifest 真实版本 / sha256 | 未填（打包批 F44-E，defer）；本包仅结构示例 |
| R2 | CUDA/Vulkan/CPU 三后端二进制与真机探测 | F44-A / F44-E |
| R3 | `.nodejs/node-v24.11.1-win-x64/` 解压目录**不完整**（仅 CHANGELOG/corepack/install_tools/LICENSE，**无 node.exe**），完整源 = `node-v24.11.1-win-x64.zip`(36,343,385B) | 事实登记；打包批须从 zip 重建，勿假设已解压完整 |
| R4 | `start_dev.py:96` 硬编码本机 `NODE=...node.exe` | dev-only，F44-B 不改；产品态走 resolver |
| R5 | `runtime/templates/eureka` 随包、首启写入 `EUREKA_PROJECT_ROOT` | F44-O |
| R6 | `traceAggregator.ts(308) TS2322` | 既有、非本包写面；未修（边界：只做 B） |
| R7 | 桥/核接线到 resolver | 设计建议已给（§7.4），**未改代码**（A/打包批接线） |

**FC4 三值**：B 自身判据（纯函数单测 + 设计档 + 红先证 + manifest 示例）= **已达成**；FC4 全局闭合 = **未闭合**（待 F44-D 独立验证汇入 FC6）。不宣称 f44 闭合。

## 八、回退

删除 `ledger/runtime_architecture.md`、`runtime-manifest.example.json`、`src/main/services/runtime/**` 即回到「无运行时解析」；纯函数与设计档零产品副作用，不改 `start_dev.py` / 现有桥·核行为。
