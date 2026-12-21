# F21 R8-6 证据包 —— offset 实例 watcher 宿主入口路径漂移修复（watcher-path）

- **批**：F21 R8-6（人类反馈第 4 项「IDE 明显不能添加其他 root」的根因链上游缺陷；R8-4 已证下游）
- **变更档**：`.trae/documents/20261007_模块0_R8offset实例watcher路径漂移修复.md`（模块0-20261007-R8-6）
- **纪律**：popper-sword-coding（先红后绿 / 反事实红先证 / 器械自检 / 三值判定）；**未重启 dev / 未清场 / 未 spawn**
  （活体验证归统一演示批）；与 R8-1/R8-2 已改文件零交叠（未动 `EurekaInstanceLauncher.ts`——子实例由自身
  start_dev 自推导，无需编排层注入）
- **时间**：2026-10-07 03:25–03:55

## 根因证据（改前，可复算）

- 人类实例三连失败：`test_reports/start_dev_dev-100.log` 01:21:19 / 01:22:14 / 01:22:20
  `[watcherHost] fork 入口缺失（tried: …out-offset-100\modules\模块9…）`（栈达 `WatcherHostClient.start`）；
- 改前解析代码：`hostLifecycle.ts:95-96`（pre-fix）`join(appPath,'..','modules',…)` 假设 appPath=cherry 仓根；
- offset 实例 appPath=`<cherry>/out-offset-100/main`（K5 构建面隔离 ELECTRON_ENTRY 形态，日志 tried 路径反推）；
- `path_arithmetic_probe.txt`（真实 node:path + 真实磁盘）：`appPath/..`→MISSING（复现漂移路径）、
  `appPath/../..`→MISSING（`cherry/modules` 不存在——任务原文「上溯二级」不足的证据）、
  `appPath/../../..`→EXISTS（真入口）；`projectRoot` 派生→EXISTS。

### 红归因锚（三件套）

| 件 | 内容 |
|---|---|
| defect_stack | `red_prefix_run.txt`：新 offset 判据对**改前**实现抛 `Error: [watcherHost] fork 入口缺失（tried: /repo/cherry-studio-v1.9/out-offset-100/main/../modules/…）`——栈帧指向产品代码 `hostLifecycle.ts:105`（改前 throw 行） |
| log_line | `start_dev_dev-100.log` 01:21:19 / 01:22:14 / 01:22:20（产品运行期，watch-roots handler 报错 ×3） |
| state_snapshot | 注入前：候选仅 appPath `..` 派生（2 候选）；窗口末：解析 throw、`ide-panel:watch-roots` 全败、UI 通用文案「root 不可用」误导（R8-4 README 下游对照） |
| attribution_argument | 红的触发路径为 `hostLifecycle.ts:95-96`（改前）「appPath=cherry 仓根」隐含前提；三件套（测试栈 + 运行日志 + 下游行为）共同排除测试自身缺陷。**归因二次验证**：offset 用例红因 = 候选未含 projectRoot 派生（改后同输入转绿，见下），非注入写坏。 |

## 通道 A 证据清单

| 文件 | 内容 | 数字/判定 |
|---|---|---|
| `baseline_hostlifecycle.txt` | 改前单套件基线 | 1 文件 / **10 passed** |
| `baseline_idepanel.txt` | 改前 idepanel 全目录基线 | 25 文件 / **273 passed** |
| `red_prefix_run.txt` | **RED**：新用例对改前实现跑红（offset+projectRoot 未接 / 上溯 3 级未覆盖） | **2 failed / 13 passed（15）** |
| `red_counterfactual.txt` | **反事实红先证**（临时文件 `hostLifecycle.r8cfTmp.test.ts`，跑完即删）：故意倒置断言必 AssertionError | **3 failed（全 AssertionError）** |
| `green_hostlifecycle.txt` | **GREEN**：改后单套件 | **15 passed**（10 既有 + 5 新增） |
| `regression_idepanel.txt` | 改后 idepanel 全目录回归 | 25 文件 / **278 passed**（273 + 5 新用例）——**零新增红** |
| `typecheck_node.txt` | `pnpm run typecheck:node`（tsgo） | **exit 0** |
| `eslint_files.txt` | 改动两文件 eslint | 3 处 `simple-import-sort`（**均为未触碰的既有 import 行**：test:6/20、hostLifecycle:18） |
| `eslint_sibling_control.txt` | 对照：未触碰同目录文件 eslint | 同类错误 4 处存在（idePanelIpc/watcherHostClient/watcherHostDualForm）⇒ **仓库既有状态，非本批引入** |
| `env_probe.txt` | `build_instance_env` 两形态探针（器械自检） | baseline=0 与 offset=100 **均注入** `EUREKA_WATCHER_HOST_ENTRY=D:\eureka_agent\modules\模块9_IDE监视宿主\dist\host\watcherHost.js`（exists=True） |
| `path_arithmetic_probe.{js,txt}` | 真实 node:path + 磁盘探针 | 旧 `..`→MISSING（=缺陷路径复现）；`../..`→MISSING；`../../..`→EXISTS |
| `scan.txt` | 全仓同类扫描（纯 Python，机器可复算） | 逐条判定见变更档 §四 |
| `hashes.txt` | 改动件 SHA256 | 见文件 |

## 复算命令

```powershell
# 套件（单文件 / 全目录）
python test_reports/f21/r8/impl/watcher-path/run_vitest.py out.txt src/main/services/idepanel/__tests__/hostLifecycle.test.ts
python test_reports/f21/r8/impl/watcher-path/run_vitest.py out.txt src/main/services/idepanel

# env 注入探针（两形态）
python test_reports/f21/r8/impl/watcher-path/probe_env.py test_reports/f21/r8/impl/watcher-path/env_probe.txt

# 路径算术探针（真实 node:path + 磁盘）
python -c "import subprocess; subprocess.run(['node.exe', r'test_reports/f21/r8/impl/watcher-path/path_arithmetic_probe.js'])"

# typecheck
python test_reports/f21/r8/impl/watcher-path/run_typecheck.py out.txt typecheck:node
```

## 修复摘要（供统一演示批）

- `hostLifecycle.ts`：dev 候选 = `EUREKA_WATCHER_HOST_ENTRY`（start_dev 注入）→ `EUREKA_PROJECT_ROOT` 派生 →
  appPath `..`（基线保留）→ appPath 逐级上溯（`../..`、`../../..` 兜底）；`defaultResolveEntry` 接
  `process.env.EUREKA_PROJECT_ROOT`；全缺失仍 throw（不假就绪）。
- `start_dev.py` `build_instance_env`：按工程根解析 `.js`→`.cjs` 存在性注入 `EUREKA_WATCHER_HOST_ENTRY`
  （shared 与 self-iteration 两形态共用；两文件皆缺不注入，交由主进程 fail-visible）。

## 未闭合（登记）

1. **通道 B 活体验证**（统一演示批）：dev-N 实例内 `watch-roots` 成功 + 树 live 更新 + 添加 root 全链；
   预期复算锚：实例日志出现 `[host-hb]` 心跳、无「fork 入口缺失」。
2. **同类漂移登记（本批不改，写面限于 idepanel）**：
   `blackbox/index.ts:67-70`（`join(app.getAppPath(),'..')`——offset 下 distMd5 全 null 静默降级）、
   `mcpServers/assistant.ts:654`（read_source 根 = appPath，offset 下源码读取根漂移）→ 移交 R8 后续。
3. eslint 既有 `simple-import-sort` 告警（仓库级，非本批引入）→ 不顺手 autofix（避免超范围 churn）。
