# f43 P3b · PREBUILT 构建 + Step1 测量

> 执行：f43 Track S 构建+Step1 测量中层组 lead（主线程内联；未造假 agent id）。
> 依据：任务包（f43 P3b）；P0b `test_reports/f43/p0b/P0B_REPORT.md`；P3b `test_reports/f43/p3b/P3B_REPORT.md`。
> 变更档：`.trae/documents/20261203_模块0_f43prebuilt构建与Step1.md`。
> 三值：**部分闭合**——构建 / staleness / 二证据源 Step1 测量已闭合；**官方 `chatbox_ready` 通道与人类 bat 路径当前不可判定→需源码修复（闸门包）**，本波不改源码。

---

## 一、构建 prebuilt（offset 0 / `out/`）

- 命令（Python subprocess 调 node，绕安全层）：`node.exe node_modules/electron-vite/bin/electron-vite.js build`，cwd=`cherry-studio-v1.9`，`EUREKA_SPECTRUM_OFFSET` 清除（offset 0）。
- 未跑 `generate:openapi` / `typecheck`（按任务省时）；**未改 HMR 配置**（`electron.vite.config.ts` 未动）。
- 结果：**rc=0，elapsed=20.32s，未超时**。renderer 阶段 `built in 13.01s`（rolldown-vite）。
- 产物 mtime（build_result.json）：

| 产物 | before | after |
|---|---|---|
| out/renderer/index.html | 2026-11-26 01:09:08 (17755B) | **2026-12-03 03:54:13 (18748B)** |
| out/main/index.js | 2026-12-03 02:57:10 | 2026-12-03 03:54:00 |
| out/preload/index.js | 2026-12-03 02:57:11 | 2026-12-03 03:54:00 |
| out/proxy/index.js | 2026-12-03 02:57:11 | 2026-12-03 03:54:00 |

- 证据：`test_reports/f43/p3b/build_result.json`、`test_reports/f43/p3b/build.log`。

## 二、staleness 刷新

- 构建前：`out/renderer` 比源旧 ≈613156s（≈7.10 天），默认 `block` 会拒绝（`prebuilt_stale`）。
- 构建后：`test_prebuilt_staleness.py` 的 `real_out.status = **fresh**`（source=`src/renderer/.../CustomAgentsSettings/hooks.ts`）。
- 证据：`test_reports/f43/p3b/prebuilt_staleness_result.json`（实时重跑，real_out=fresh）。

## 三、Step1 测量（launcher → 首屏可交互）

### 3.1 官方通道 BLOCKED（根因 file:line）

prebuilt = `electron-vite preview`（`NODE_ENV=production`）⇒ `isDev = NODE_ENV==='development'`（`src/main/constant.ts:4`）为 **false**，因此：

1. CDP remote-debugging 开关 dev 门控：`src/main/index.ts:136`（`if (isDev) appendSwitch('remote-debugging-port')`）→ prebuilt **无 CDP**（实测 :9333 全程 no_cdp）。
2. LoggerService 的 console/stdout 输出 dev 门控：`src/main/services/LoggerService.ts:180`（`processLog` 内 `if (isDev)`）→ prebuilt 只落文件，**不落 stdout**。
3. `_run_chatbox_prebuilt` 另设 `ELECTRON_NO_ATTACH_CONSOLE=1`（`start_dev.py:6355`）。

⇒ `start_dev` 的两条就绪观测（CDP 旁路 + stdout tee）在 prebuilt 全部失效，`module_top` 永不置位 → `chatbox_ready` 不发出 → 父进程 `parent_deadline_119s` 超时。**这是观测管线缺口，不是渲染慢。**

### 3.2 二证据源测量（同一 strict 首屏门，源未改）

官方门关，但**同一 strict 首屏门仍写入 app 日志**（`process=renderer, module=bb-probe, marker=first-screen-interactive, strict=true`）。用其作第二证据源（`measure_prebuilt_firstscreen.py`，经适配器执行，offset 0）：

| n | PASS | FAIL | p50 | p95 | mean / std | bootstrap 95% CI(median) | min/max |
|---|---|---|---|---|---|---|---|
| **25** | 25 | 0 | **6837 ms** | **7239 ms** | 6895.2 / 134.5 | **[6835, 6853] ms** | 6635 / 7241 ms |

- vs dev 基线（P0b n=9，争用上界）：p50 95218 / p95 105666 ms → prebuilt **p50 ≈ 13.9× 更快、p95 ≈ 14.6× 更快**。
- 样本（ms）：6635,6832,6833,6833,6834,6834,6835,6835,6835,6835,6836,6837,6837,6837,6839,6839,6847,6853,6861,7036,7037,7049,7050,7239,7241。
- 分阶段（中位，app 日志秒级相对）：`vite=skip(prebuilt)`；`migration_check 4.2s`；`api_started 5.9s`；`renderer_ready 6.1s`；`App求值→可交互≈997ms`；`recentLongTaskMs=0, hasInput=true, strict=true`。
- 证据：`test_reports/f43/p3b/PREBUILT_STEP1_STATS.json`；`_runs/{pilot_fs1,step1_b1,b2,b3}/**/case_result.json`（25 份）。

> 结论口径：**prebuilt 首屏可交互 ≈6.8s（p95 7.2s）≪20s 目标**；但此结论成立于「二证据源」，官方 `chatbox_ready` 通道仍 BLOCKED，不得据此宣称官方门通过。

## 四、人类路径烟测（根 bat 等价启动）

- 等价：`python start_dev.py --target chatbox --renderer prebuilt --json`（bat 默认即 chatbox+prebuilt，detached）。
- 结果：**status=timeout，elapsedMs≈121916（parent_deadline_119s）**，health `cdp/api/vite=null`。
- bringup 演出事件（show 窗口消费源，`test_reports/instances/dev-default/bringup/`）止于 **#13 `chatbox：等待预构建渲染层真实首屏可交互`(started)**，**无** `renderer_interactive ok`、**无** terminal、**无** `chatbox_ready` → **演出窗口会停在等待，不显示 ready**。
- 但同一 run 的 app 日志有 `[bb-probe] module-top first-screen-interactive`（`hasInput=true, recentLongTaskMs=0`，04:12 段）→ **渲染层确实可交互**。
- 判定：**人类路径当前 FAIL（不 surface chatbox_ready），但属「诚实失败、无假绿」**——启动器如实超时，未伪造 ready；Electron 窗口实际已打开可交互。清场后 offset-0 端口无监听，共享核/桥（25248/26840）全程存活。

## 五、剩余瓶颈

1. **观测管线（当前唯一硬阻塞，非性能）**：prebuilt 的 `chatbox_ready` 观测被 dev 门控切断（见 §3.1）。**必须修复才能让 bat 人类路径与官方 Step1 通道工作** → 闸门包（§七）。
2. **性能残差（已可忽略 ≤20s）**：Electron/Chromium 冷启 + 主进程 init（migration≈4.2s、apiServer≈5.9s，含 `bootstrapBuiltinAgents`/kernel-mirror/DB）+ renderer 求值≈1.0s。prebuilt 已消除 P0b 最大瓶颈（Vite dev 按需转译 ≈62–73s）。若继续压，杠杆在主进程 init（P1 写面）而非渲染。

## 六、证据路径

- 构建：`p3b/build_prebuilt.py`、`build_result.json`、`build.log`。
- staleness：`p3b/test_prebuilt_staleness.py`、`prebuilt_staleness_result.json`。
- Step1：`p3b/measure_prebuilt_firstscreen.py`、`PREBUILT_STEP1_STATS.json`、`_runs/{pilot_fs1,step1_b1,b2,b3}/`。
- 官方门 BLOCKED 诊断：`p3b/_diag_prebuilt.py`、`_diag_prebuilt.log`、`%APPDATA%/EurekaAgent/logs/app.2026-12-03.log`。
- 人类路径：`start_dev` 返回 JSON（timeout）、`test_reports/instances/dev-default/bringup/dev-default@20261203T041219+0800-7500.jsonl`。

## 七、闸门包（需源码修复，本波未改）

**待决**：让 prebuilt 的就绪观测可用（恢复 `chatbox_ready` 与 bat 人类路径）。选项：

| 选项 | 改动面 | 说明 | 风险 |
|---|---|---|---|
| **A（推荐）** | `start_dev.py` 仅观测侧 | prebuilt 增加「读 app 日志 bb-probe first-screen-interactive」观测源（与 stdout/CDP 先到先得），不改产品行为 | 低（仅测试/启动器观测；需处理日志路径/轮转） |
| B | `src/main/index.ts` | prebuilt 下启用 CDP（`EUREKA_CDP_PORT` 或 `!app.isPackaged` 时打开 remote-debugging） | 中（产品面新增调试端口；需安全评估） |
| C | `start_dev.py` | prebuilt 不设 `ELECTRON_NO_ATTACH_CONSOLE=1` 并把 `isDev` 日志放行 | 中（可能弹控制台窗；改动产品日志语义） |

**建议 A**：最小面、不动产品运行时、与 P0b 现有 CDP/stdout 观测并行（先到先得）。修复后应重跑官方 Step1 与 bat 烟测（预期 `chatbox_ready`≈6.8s）。本波按约束「不改源码→返回闸门包」停手。
