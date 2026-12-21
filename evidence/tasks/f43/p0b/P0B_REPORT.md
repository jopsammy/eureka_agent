# f43 P0b 报告 · Step 1 chatbox 首屏真信号与观测旁路

> 执行：f43 P0b 中层组 lead（主线程内联实现；未造假 agent id）。
> 依据：`EXECUTION_GUIDE.md §4.2/§9/§10`；P0 = `test_reports/f43/p0/P0_REPORT.md`；前序 S0–S5（`test_reports/f43/speed/*`）。
> 变更档：`.trae/documents/20261203_模块0_f43P0bchatbox首屏真信号.md`。
> 三值：**未闭合**（判据与观测已落地；Step 1 目标 ≤20s 未达，剩余瓶颈在 P0b 写面之外）。

## 一、chatbox_ready 判据：原 vs 新（file:line）

| | 原（P0 / S3） | 新（P0b） |
|---|---|---|
| 判据 | `#home-page`/`#agent-page` 壳 + 2 rAF +（首页）3s grace；**未校验输入 enabled / longtask** | **strict（chatbox）**：2 rAF + 聊天壳 + **输入 enabled** + 最近 500ms 静默窗内 **无 ≥50ms longtask** + 输入稳定 ≥500ms |
| 位置 | `App.tsx:23-105`（旧 `<first-screen-gate>` + probe） | `App.tsx` `<first-screen-gate>`（`evaluateFirstScreenInteractive`）+ probe；判定发布 `window.__EUREKA_FIRST_SCREEN__` |
| 观测 | renderer→IPC `App_LogToMain`→main→stdout→start_dev tee（`LoggerService.ts:182-184`；`start_dev.py:3023-3035`） | 新增 **CDP 旁路** `_watch_first_screen_via_cdp`（`start_dev.py`），直读 renderer 全局；与 stdout 先到先得（`EUREKA_FIRST_SCREEN_CDP=0` 关） |
| full 默认 | — | `strict=false` 保留旧壳语义；`EUREKA_LAZY_RUNTIME` 仅 chatbox/显式=1 生效 → **full 行为不变** |

## 二、82–107s 去哪了（CDP 直采时间线，`_profile/profile_20261203T023315.json`）

单次 chatbox（dev-default, offset 0）CDP 直连 renderer，绕开主进程日志管线：

| 相对时刻 | 事件 |
|---|---|
| +9.3s | vite renderer dev server 就绪；electron 启动（main 全量构建 5678 模块 ~5.95s 在前） |
| +12.2s | main `EurekaAgentService kernel mirror registration started` |
| +16.9s | renderer `readyState=interactive`，**尚无 #home-page/textarea**（模块图仍求值） |
| **+73.1s** | App 求值完成（probe elapsed=2.0s 起点）；`#home-page` 出现，`textarea` 存在但**未被判定为 enabled**（`input-not-enabled`） |
| +81.0s | 路由切到 `#/agents`（dev-default 持久 `madokaEnabled=ON` → `MadokaRuntime` 首启落位 + 静默 engage） |
| +90.1s | agent 页 textarea 出现，`input-settling` |
| **+90.8s** | **ready=true `first-screen-interactive`**（elapsed≈19.5s 自 App 求值） |
| +90.0s | 同一 run 的 `module-top` 日志落 stdout（≈CDP 同刻） |

**结论**：本窗口 90s 是**真实渲染层耗时**（dev 按需转译整条首屏 eager 图 ~62s + 到输入 enabled ~18s），**不是日志管线延迟**（此刻日志与 CDP 同刻落）。S4/S5 观察到的「日志 +124s」是另一时段的**主进程事件循环阻塞**叠加，非本窗主因。kernel/bridge 未起（payload `kernel={} bridge={}`）。

## 三、chatbox-only 是否真不触发 Eureka / CUI

- **不启 kernel/bridge/HSG/CUI**：`_startup_chatbox` 只拉 `electron-vite dev`；CUI producer 只在 full 路径 spawn（`start_dev.py:5716`），chatbox 路径不含；P0/n=9 payload 均 `kernel={} bridge={}`。
- **但 main 仍无条件** `bootstrapBuiltinAgents()` + `apiServerService.start()`（`src/main/index.ts:322/344`）→ DB 迁移/agent 引导/API server；且 dev-default 持久 `madokaEnabled=ON` 使 renderer 首启落 `/agents` 并静默 engage。二者均在 **P1/main 写面**，P0b 未改。

## 四、改动文件（P0b 写面内）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/App.tsx` | `<first-screen-gate>` 增 strict（输入 enabled + longtask + settle）；probe 采 PerformanceObserver longtask、可见 enabled 输入、发布全局；壳在时等到 60s 硬上限（不 15s 误杀） |
| `cherry-studio-v1.9/src/renderer/src/init.ts` | `StoreSync`/`WebTrace` 延后到首屏 ready/idle（仅 chatbox 或 `EUREKA_LAZY_RUNTIME=1`；`=0` 回退） |
| `start_dev.py` | chatbox 等待期新增 CDP 旁路观测（`_watch_first_screen_via_cdp`），命中置 module_top；`source=cdp/stdout` 落 evidence |
| `test_reports/f43/speed/probe_gate_redgreen.mjs` / `test_probe_gate_redgreen.py` | 判据红先证更新（strict/legacy 场景 + CDP 接线断言） |

未改 main/ipc/coordinator/electron.vite.config/HomePage。

## 五、Step 1 复测（§4.13 适配器，n=9）

`test_reports/f43/p0b/_runs/measure_{b,c,d,e,g}/`；DUT RSS 门 3600–4000MB（approval_ref `f43-P0b-step1-DUT-dev-stack-20261203`），case ≤120s / 轮 ≤300s。

| n | PASS | FAIL | PASS p50 / p95 | bootstrap CI(median) | mean / std |
|---|---|---|---|---|---|
| 9 | 7 | 2（均 115s 超时，单列） | **95,218 / 105,666 ms** | **[84,246, 98,252]** | 93,629 / 7,251 |

- PASS 样本：83.3 / 84.2 / 93.2 / 95.2 / 95.6 / 98.3 / 105.7 s。**≤20s 未达**（差 4–5×）。
- 失败 2 例为 case 115s 超时（环境尾），非产品红/绿；不再加数凑统计。

## 六、红先证 / 回归

- **红先证（真实代码提取，非镜像）**：`test_probe_gate_redgreen.py` → **PASS**：strict GREEN（可用输入）；RED 空白壳 / dead input(disabled) / longtask 120ms / 输入未稳定 / 假探针无 paint / 壳缺席超时；legacy（full）GREEN 首页/agent 壳 + RED 未挂 navbar/空白/长任务；9 条接线断言（含 `__EUREKA_FIRST_SCREEN__` / `longtask` / start_dev CDP）。
- **语法/编译**：App.tsx / init.ts esbuild transform OK；`start_dev.py` `py_compile` OK。
- **HMR**：`electron.vite.config.ts` 与 HMR 机制零改动；本轮资源窗口未跑 live HMR（不宣称实测通过）。
- **full 最小烟测**：strict 仅 chatbox/`EUREKA_FIRST_SCREEN_STRICT=1` 生效，full 走 legacy；init defer 仅 chatbox/显式=1；⇒ 默认 full 路径行为不变（未改 main/路由判定）。

## 七、剩余瓶颈（P0b 写面外 → 闸门包）

1. **Vite dev renderer 按需转译首屏 eager 图 ~62–73s（最大）**：无持久 transform 缓存；首屏图含 HomePage→Chat/Navbar/Tabs + Antd/styled-components/motion + store + i18n + Dexie 等。杠杆 = `electron.vite.config.ts`（预构建/preview/fast-dev）或 HomePage/provider 结构重排——均超 P0b 改面。建议：授权 prebuilt-main + 独立 fast-dev/preview 通道（保留 HMR 的 dev 通道并行）。
2. **main 启动期无条件** `bootstrapBuiltinAgents()`/`apiServerService.start()`/kernel-mirror/GES（`src/main/index.ts`；`EurekaAgentService.ts`）——P1/main 写面。建议：chatbox 目标下把 eureka 服务/回填延后到 chatbox_ready 之后。
3. **fixed**：vite main 构建 ~6s + electron 启动/渲染前空窗 ~7s。

## 八、事件报告（需协同知悉）

- 02:20 前后出现一个 `dev-306`（offset 306, cdp 9639, `instances/dev-306/f34/**`）栈；清理阶段按 PID 树终止了该 electron-vite 树。因本机此前无 electron 进程、且与本轮时间相近推断为自有，但 `dev-306/f34` 证据提示可能属他支线短期实例。**按 §4.15 属潜在跨线清场，如实上报，请主线程/协调面核对**；此后所有清理均按本实例 PID/端口。

## 九、证据索引

- 判据/观测：`App.tsx` `<first-screen-gate>` + `installFirstScreenProbe`；`start_dev.py` `_watch_first_screen_via_cdp`
- CDP 时间线：`test_reports/f43/p0b/_profile/profile_20261203T023315.json`
- Step1 n=9：`test_reports/f43/p0b/_runs/measure_b|c|d|e|g/**`、`test_reports/f43/p0b/STEP1_STATS.json`
- 红先证：`test_reports/f43/speed/probe_gate_redgreen.json`
- 改前快照：`test_reports/f43/p0b/_backup/{App.tsx,init.ts,start_dev.py}.pre_p0b`
