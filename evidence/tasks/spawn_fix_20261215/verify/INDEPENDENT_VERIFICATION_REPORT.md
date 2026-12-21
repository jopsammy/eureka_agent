# 多开修复组 独立验证报告（verify leaf，2026-12-15）

工作目录：D:\eureka_agent  
验证叶边界：只读源码；只写 `test_reports/spawn_fix_20261215/verify/**` 与构建产物 `cherry-studio-v1.9/out/**`；未改源码 / current-note / git。  
结论日期：2026-12-15（UTC 07:15–07:31）

---

## 总体结论

| 项 | 结论 | 说明 |
|---|---|---|
| A 独立代码复核 | **PASS（无阻断缺陷，有 4 条残余风险）** | 改动与契约一致、state 路径/时间单位/门控位置均正确 |
| B 独立重跑测试 | **PASS** | 7 个套件全部 rc=0，共 112 passed / 0 failed |
| C 重建 out/ | **PASS** | rc=0，23.77s；构建后 chunk / main marker 实读命中 |
| D 真实 spawn（prebuilt 多开） | **PASS**（附环境事件说明） | run3 干净 PASS；run2 实测同步构建 33.4s + chatbox_ready 43.7s；run2 期间旧人类 GUI pid 1892 被**外部重启**终止，非探针所为（cleanup.terminated=[]） |

**可交付主线程 / 人类重启 Cherry 活测**：建议放行（预构建面已验证可多开、就绪判定正确、userData 已隔离）。残余见文末。

---

## A. 独立代码复核（只读源码）

### A1 渲染门控 `SpawnInstanceButton.tsx`
- `SpawnInstanceButton.tsx:53` 签名 `({ dev = import.meta.env.DEV, prod = import.meta.env.PROD }: { dev?: boolean; prod?: boolean })`；`:161` `if (!(dev || prod)) return null` 位于全部 hooks（53–60）与事件处理器之后 → **无条件 hooks 违规**。
- `:227` tooltip 已改「多开新实例」。
- dev=false prod=true 可见（测试 + 构建产物 `prod = true`）；dev=false（测试 env PROD=false，prod 缺省 false）仍隐藏 → 判别格 `dev={false}`/`dev=false prod=false` 保留。
- 生产挂载点 `AgentNavbar.tsx:110` 为 `<SpawnInstanceButton />`（不传 props）；其他按钮（LaunchTuiButton / SelfIterationTrigger / InstanceBadge）未改，不误伤。
- 类型兼容：prop seam 可选布尔，既有无 prop 调用方无编译影响。

### A2 `config.ts` userData 条件
- `config.ts:11` `explicitDevUserData = (process.env.EUREKA_DEV_USER_DATA ?? '').trim()`；`:12` 条件 `isDev || isSelfIteration() || explicitDevUserData !== ''`。
- 基线 `dev-default`（offset=0）：`start_dev.py:3554-3578` 仅 `self_iteration` 或 `offset != 0` 才设 `EUREKA_DEV_USER_DATA`；offset=0 不注入 ⇒ 基线无该 env ⇒ **不 setPath、不迁移基线 userData**。
- dev（NODE_ENV=development）/ self-iteration 行为与改前一致（`ensureSelfIterationEnv()` 仍先调用，只对未设置 env 赋值；非 SI 空操作）。
- 实测佐证：run3 子 Electron 进程 cmdline `--user-data-dir=D:\eureka_agent\test_reports\instances\dev-100\userData`（16 条命中），userData 新写入 15 个文件，未撞父单例锁。

### A3 `EurekaInstanceLauncher.ts` awaitReady 新判据
- 新增 `START_DEV_STATE_FRESH_TOLERANCE_MS=2000`（:469）、`parseStartDevState`（:472-485，损坏/非对象/null → null）、`isStartDevStateFresh`（:491-499，NaN→false；startedAt=null→true）。
- 路径对齐：`stateFileFor(tag)`（:673-675）= `root/test_reports/instances/<tag>/start_dev_state.json`；与 `start_dev.py:233-234` `state_path(tag)=instance_dir(tag)/start_dev_state.json` **一致**。
- 时间单位一致：`spawnInstance` 用 `this.now()`（生产 `Date.now()`，epoch ms）记录 `entry.startedAt`（:824/:895）；`readStartDevState` 用 `fs.statSync(...).mtimeMs`（epoch ms）；`isStartDevStateFresh` 比较同单位。真实数据（run2/run3）`fresh_gate=true`。
- 判定顺序（:956-999）：exit 快路径 → 新鲜 state（failed 快失败；`phase=chatbox_ready` 且 `status∈{ready,degraded}` → ready, `readyPorts=null`）→ 回落既有 runtime_ports + 端口 LISTENING → timeout。
- 陈旧/损坏/缺席 state：新鲜度闸门不通过或 parse=null ⇒ 回落旧判据（dev 旧路径零回归）。
- `readyPorts=null` 兼容：`eurekaSpawnLatch.ts:110-116` 仅在 `typeof rp.vite==='number' && typeof rp.api==='number'` 时拼端口文案，null 时省端口直接显示日志路径；无其他消费方（全仓 grep 仅此一处消费）。类型 `{vite:number; api:number}|null` 未破坏调用方。
- `entry=null` 后置调用：`startedAt=null` ⇒ 新鲜度恒真（按设计采信在场 state）；旧判据兜底仍保留。
- 真实 spawn 映射证据：run3 `await_ready_criterion`: `fresh_gate=true`, `state_status=ready`, `state_phase=chatbox_ready`, `new_criterion_ready=true`, `old_criterion_runtime_ports_ready=false`（runtime_ports 仅 `{"ports":{"api":23433}}`，无 vite，旧判据必 timeout）。单测 `EurekaInstanceLauncher.prebuilt.test.ts` 映射同一逻辑并全绿。

### A4 测试 / setup
- `SpawnInstanceButton.f21e4.test.tsx:233-257` 新增 prod 门控 + 消融 + dev 保留三用例；原 `dev-only` 用例（:224-231）保留未放宽。
- `EurekaInstanceLauncher.prebuilt.test.ts` 新套件覆盖：ready/degraded/failed、陈旧 state 反事实、malformed/缺席回落、entry=null、helper truth table、config 四种 env 组合。
- `tests/main.setup.ts:34` 补 `setPath: vi.fn()`，与 config.ts 新调用兼容；未削弱既有断言。

### A5 缺陷/风险（无阻断缺陷；逐条）
1. **心跳使 state mtime 恒新鲜**：`start_dev.py:513-516` `STATE_HEARTBEAT_S=10s` 定时 `state.update()` 刷新 mtime。若同 tag 旧实例仍存活但四口不监听（导致选到同 offset），旧 `chatbox_ready` 状态可能被新鲜度闸门放行而**抢先误判 ready**。属低概率边界（正常旧实例会占口被 selectNextFreeOffset 避开）。建议后续可在 state 中加 spawn 唯一 runId / pid 校验，或等待新进程 state 先变 starting。
2. **构建耗时窗口**：run2 实测同步 prebuilt 构建 **33.4s**（log 行 `prebuilt 自动构建成功：33.4s`），到 `chatbox_ready` 共 **43.7s**，在 `AWAIT_READY_TIMEOUT_MS=180s` 内（约 4× 余量）；但 `PREBUILT_BUILD_TIMEOUT_S` 与 awaitReady 同为 180s，若极慢机器构建接近 180s，awaitReady 会在 state ready 前先 timeout。属残余调参风险，非缺陷。
3. **2s 新鲜度容差对时钟回拨敏感**：若 spawn 后本机时钟向后调整 >2s，同轮 state 可能被判陈旧而回落旧判据 → prebuilt 会 timeout。低概率。
4. **config.ts 对继承环境敏感**：若生产基线进程从带残留 `EUREKA_DEV_USER_DATA` 的终端启动，会重定向基线 userData；start_dev 自身保证基线不注入，属环境假设。另：当前运行基线 GUI 仍用默认 `C:\Users\jopsa\AppData\Roaming\EurekaAgent`（未迁移，符合预期）。
5. 文档级小项：`EurekaInstanceLauncher.ts` 头部旧注释（:10）仍写「打包普通多开撞锁缺口已登记不做」，与本次修复后的现状略不一致（仅注释，不影响行为）。
6. `parent_result.status` 在 prebuilt chatbox 为 `degraded`（`owner_check_unavailable`，已知 prebuilt 无 CDP 跟踪假阴性）；新判据把 `degraded + chatbox_ready` 判 ready 正确，但人类若看 start_dev 状态不要误读为失败。

---

## B. 独立重跑测试（全部经 adapter，独立输出目录）

Runner：`D:/eureka_agent/test_reports/spawn_fix_20261215/verify/run_vitest.py`（Python subprocess → node.exe + vitest.mjs，forks singleFork，无文件并行）。  
入口：`python test_reports/_harness/test_entry_adapter.py --script .../run_vitest.py --script-arg <test> --script-arg <project> --script-arg <out> --case-id <id> --evidence-dir <verify/...> --case-timeout-s 120 --whole-timeout-s 120`

| 套件 | project | rc | Tests | 证据 |
|---|---|---|---|---|
| `SpawnInstanceButton.f21e4.test.tsx` | renderer-browser | 0 | 13 passed | `verify/renderer_f21e4_out.txt`, `verify/renderer_f21e4/` |
| `SpawnInstanceButton.f21r4b.test.tsx` | renderer-browser | 0 | 3 passed | `verify/renderer_f21r4b_out.txt`, `verify/renderer_f21r4b/` |
| `EurekaInstanceLauncher.prebuilt.test.ts` | main | 0 | 14 passed | `verify/main_prebuilt_out.txt`, `verify/main_prebuilt/` |
| `EurekaInstanceLauncher.r8.test.ts` | main | 0 | 24 passed | `verify/main_r8_out.txt`, `verify/main_r8/` |
| `EurekaInstanceLauncher.f21e4.test.ts` | main | 0 | 25 passed | `verify/main_f21e4_out.txt`, `verify/main_f21e4/` |
| `EurekaInstanceLauncher.f21e5.test.ts` | main | 0 | 16 passed | `verify/main_f21e5_out.txt`, `verify/main_f21e5/` |
| `EurekaInstanceLauncher.f21r4b.test.ts` | main | 0 | 17 passed | `verify/main_f21r4b_out.txt`, `verify/main_f21r4b/` |

合计 **112 passed / 0 failed**；各耗时 3.76–5.48s，均无 TIMED_OUT。

RED 证据独立复核（只读实施叶输出，未重跑 RED）：
- `test_reports/spawn_fix_20261215/main/red_prebuilt_out.txt`：5 failed / 7 passed，断言文本为 `expected 'timeout' to be 'ready'` ×2、`expected 'timeout' to be 'failed'`、`expected 'timeout' to be 'ready'`（entry=null）、`expected "spy" to be called with arguments: [ 'userData', … ]` → 与改前行为（旧 awaitReady 仅认 vite/api；config 无显式 env 分支）吻合，断言非恒真，可信。
- `test_reports/spawn_fix_20261215/renderer/red/f21e4_red.txt`：1 failed / 12 passed，`prod=true 应渲染多开按钮: expected null not to be null` → 与改前 `if (!dev) return null` 吻合，可信。

---

## C. 重建 out/（offset 0）

- 环境：Python subprocess 调 `C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe` + `node_modules\electron-vite\bin\electron-vite.js build`，cwd `cherry-studio-v1.9`，env 删除 `EUREKA_SPECTRUM_OFFSET`，`creationflags=0x08000000`，脚本内 `timeout=300s`。
- 首次经 adapter 尝试：**BLOCKED**（`decision=BLOCKED reason=resource_rss_high`，child_rss_mb_max=1016.09MB，adapter 默认 RSS 上限 1024MB；electron-vite 构建 peak 约 1–1.7GB；证据 `verify/build/verify_build_out/{phases.jsonl,resources.json,time_wall.json}`）。按任务允许「不通过 adapter 亦可」，随后直接执行 `verify/build_out.py`（脚本内 300s 硬超时）。
- 独立构建结果：**rc=0 / timed_out=false / elapsed=23.77s**；证据 `verify/build/build_out.log`、`verify/build/build_summary.json`、`verify/build/after_out_manifest.json`（before manifest 被首轮 adapter 清理 out 后覆盖，旧 chunk 名/mtime 已在早期只读快照记录：旧 `AgentPage-BOViMZuT.js`、旧 out/main 2026-12-14 22:35:53）。
- 构建后（15:17）：`out/main/index.js` mtime 1797319035.72（size 27,155,604）；renderer assets 3049 个，新增 `AgentPage-<新hash>.js` 等 87 个新 chunk（见 build_summary added/removed）。
- **注意环境变化**：15:24:55 另一外部方重启 dev-default 时又触发一次 prebuilt 构建（`prebuilt_build_dev-default_20261215T152456.log`），当前 out/ 为 **15:25:02（main）/15:25:10（renderer）** 的新构建（`AgentPage-Cajk5SeD.js`，out/main/index.js size 27,155,514）。该构建同样来自当前源码，复检仍含修复；证据以下为当前 out/ 实读。
- grep 证据（`verify/grep_evidence.txt`、`verify/gate_snippet.txt`）：
  - `out/renderer/assets/AgentPage-Cajk5SeD.js`：`var SpawnInstanceButton = ({ dev = false, prod = true }) => {`；`if (!(dev || prod)) return null;`；tooltip 文本「多开新实例」；`pattern 'prod\s*=\s*true': ['prod = true']`。
  - `out/main/index.js`：命中 `start_dev_state 报告启动失败`、`start_dev_state.json`、`stateFileFor`（`test_reports/instances/<tag>/start_dev_state.json`）、`isStartDevStateFresh`、`explicitDevUserData = (process.env.EUREKA_DEV_USER_DATA ?? "").trim()`、`if (isDev || isSelfIteration() || explicitDevUserData !== "")`、`app.setPath("userData", resolveDataRoot("user_data", ...))`。

---

## D. 真实 spawn 验证（prebuilt 多开链路，offset 100）

探针：`verify/real_spawn/real_spawn_probe.py`（复刻 `buildRegularSpawnEnv` 消毒 26 键 + 注入 `EUREKA_SPECTRUM_OFFSET=100/EUREKA_PROJECT_ROOT/EUREKA_TARGET=chatbox/EUREKA_RENDERER=prebuilt`，`start_dev.py --no-kill`，`creationflags=0x08000000`，脚本内 deadline 240s）。  
预检：avail 8.0–13.4GB ≥6144MB；offset 100 四口 5273/9433/23433/4196 空闲；动态保护快照记录所有预存 GUI/kernel/bridge 进程。

### D1 run2（含同步构建实测；证据 `probe_report_run2.json`、`probe_summary_run2_stdout.txt`、`prebuilt_build_dev-100_20261215T152342.log`）
- 时间线：1.09s phase=kernel → 2.10s phase=chatbox → 36.12s phase=chatbox_wait_first_screen → **43.72s ready/chatbox_ready**（state startedAt 15:23:41，updatedAt 15:24:24）。
- 子实例同步 prebuilt 构建：15:23:42 开始（`status=missing: main/index.js, renderer/index.html`）→ 15:24:16 `prebuilt 自动构建成功：33.4s（exit=0）；out 重新判定=fresh`；out-offset-100 生成；构建日志 298,140 字节（`prebuilt_build_dev-100_20261215T152342.log`，内部 `built in 14.80s` 等）。
- 就绪证据：`start_dev_state.json` `status=ready, phase=chatbox_ready, renderer=prebuilt, target=chatbox, isolation=shared, warnings=[]`；`runtime_ports_dev-100.json = {"ports":{"api":23433}}`（仅 api，无 vite ⇒ 旧判据必 timeout）；`parent_result` status=degraded/reason=owner_check_unavailable（已知 prebuilt 无 CDP 跟踪假阴性）。
- 进程与 userData 证据：样本 15:24:24 捕获 Electron 5 进程（main 3252 / crashpad 39136 / gpu 40440 / network 39764 / renderer 21168），其中 4 条子进程 cmdline 含 `--user-data-dir=D:\eureka_agent\test_reports\instances\dev-100\userData`；userData 新建/更新文件 15 个（如 `Local Storage\leveldb\000035.log`、`logs\app.2026-12-15.log`、`Cache\...`、`IndexedDB\...`，mtime 15:29 前）。
- 环境事件：**15:24:27 左右旧人类 GUI 栈（pid 1892、bridge 28484、kernel guardian 3804、kernel 22388 等）与探针子实例被外部重启流程终止**；`dev-default/start_dev_state.json` 显示新 dev-default `startedAt=15:24:55`、pid 33876、parent 4556；探针 cleanup `terminated=[]`（未终止任何进程），保护清单未包含于目标树 ⇒ **pid 1892 非本探针所杀**。该 run 因此未把 pid1892 存活纳入 PASS 判定（旧脚本 verdict 记为 FAIL: pid1892_not_alive），其余功能证据均成立。

### D2 run3（干净 PASS；证据 `probe_report_run3.json` / `probe_summary_run3_stdout.txt` / `probe_stdout_run3.log` / `netstat_target_ports.txt`）
- 前提：out-offset-100 已 fresh ⇒ 跳过同步构建；预检时当前 GUI 栈已由外部重启为 pid 33876（start_dev）/39148（node preview）/18868（electron main）/34016（bridge）/6592（guardian）/42128（kernel server）等，动态保护清单记录 22 个锚点 pid。
- 时间线：0.56s kernel → 1.57s chatbox → 2.09s chatbox_wait_first_screen → **7.54s ready/chatbox_ready**（parent_result elapsedMs=8195，status=degraded/owner_check_unavailable）。log 行：`prebuilt 检查通过：fresh（out=...out-offset-100）`、`starting electron app...`。
- 就绪数据：`start_dev_state.json` status=ready/phase=chatbox_ready/warnings=[]；`runtime_ports_dev-100.json` = `{"ports":{"api":23433}}`；netstat：`127.0.0.1:23433 LISTENING`（PID 448 electron），无 vite/cdp 监听。
- `awaitReady` 实数据映射（`probe_report_run3.json.await_ready_criterion`）：spawn_startedAt=1797319771463.1ms、state_mtime=1797319781969.1ms、fresh_gate=true、new_criterion_ready=true、old_criterion_runtime_ports_ready=false（vite=null, api=23433 但 api 当时未监听）。
- 进程树 / userData：观测到 Electron 进程树（main + crashpad/gpu/network/renderer 等，含 `--user-data-dir=D:\eureka_agent\test_reports\instances\dev-100\userData`，16 条命中）；userData 15 个新文件（如 `Local Storage\leveldb\000035.log`、`logs\app.2026-12-15.log`、`Cache\Cache_Data\data_0`、`IndexedDB\...`）；证明 config.ts 重定向生效、未撞默认 userData 单例锁。
- 清理（finally）：仅终止本探针 PID 树 10 个进程（electron ×5、node preview、conhost ×2、python ×2），`remaining_pids=[]`；清理后 5273/9433/23433/4196 无 LISTENING（`ports_after` 全空）；动态预存 GUI 锚点 `dynamic_anchors_alive_after_cleanup=true`，`dynamic_anchors_after_observation` 22/22 全 true ⇒ 当前人类 GUI 栈未受影响。
- run1 说明：首次探针在同步构建 8.8s 时因 `avail=6115.6MB < 6144MB` 按资源门主动停手（cleanup 干净，剩余 0；对应构建日志 `prebuilt_build_dev-100_20261215T152220.log` 154B），非产品失败；随后 avail 回升至 11–13GB 重跑。

---

## 建议与残余 / 未闭合

- **建议放行**：主线程可整合并请人类重启 Cherry 加载当前 `out/`（当前 out 已是 15:25 外部重启时的新构建，包含全部修复；人类重启后应看到 prebuilt chatbox 顶栏多开按钮「多开新实例」，点击可预览/spawn）。
- **残余 / 未闭合**：
  1. 人类活测尚未发生（按钮可见性真实点击、二次确认弹层文案、toast「已就绪」实际表现、新实例窗口可见性）——机器侧已验证 API/产物；属人类终验。
  2. `pid 1892` 在 run2 期间被外部重启流程终止（已记录新 dev-default startedAt=15:24:55、parent 4556）；本探针未杀，但该条「全程 pid1892 存活」验收事实上不可满足（旧 pid 已不存在）。当前 GUI 栈锚点在 run3 全程存活。
  3. `parent_result` prebuilt 报 degraded/owner_check_unavailable 为既有跟踪假阴性；awaitReady 新判据按 `chatbox_ready+status∈{ready,degraded}` 正确放行，人类无需按失败理解。
  4. 上述 A5 风险 1（state 心跳 + 陈旧同 tag 实例误判）、风险 2（构建 180s 同窗）、风险 3（时钟回拨）、风险 4（继承 env）均为低概率残余，本轮未改实现（独立验证叶不改源码）。
  5. 独立验证期间当前仓已被外部重启同时修改/重建 `out/`（15:25:02/15:25:10）；C 节 grep 已按当前 out/ 复检命中。
