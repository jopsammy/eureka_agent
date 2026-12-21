# 多开修复组 · 独立验证报告（SI 深隔离 / 黑盒深隔离按钮与启动修复）

- 角色：多开修复组独立验证叶（role=leaf），工作目录 `D:\eureka_agent`
- 验证时间：2026-12-15 16:08–16:17（本机）
- 原则：**不采信实施方自述**——A 读源码、B 独立重跑、C 独立构建、D 真实 SI spawn 实测
- 证据根：`D:\eureka_agent\test_reports\spawn_fix_20261215_si\verify\`
- 变更档（只读参照）：`.trae/documents/20261215_模块0_黑盒深隔离按钮与启动修复.md`

---

## 结论速览

| 项 | 结论 | 一句话 |
|---|---|---|
| A 独立代码复核 | **PASS（无缺陷）** | 五处改动逐条与自报一致；44 guard 键全覆盖；未发现功能缺陷，列 5 条非阻塞风险 |
| B 独立重跑测试 | **PASS** | 9 个测试文件全绿（合计 129 用例）；实施叶 RED 证据真实、非恒真 |
| C 重建 out/（offset 0） | **PASS** | rc=0 / 21.5s；新 chunk `AgentPage-BI3yUTPW.js`；门控与 launcher 语义实读命中 |
| D 真实 SI spawn（深隔离） | **BLOCKED（资源门）· 功能就绪已达成** | 隔离/端口/数据面/共享锚点全部验证通过，state 到达 `phase=ports_ready/status=degraded`、父 detach rc=0；仅因运行中 `avail` 跌至 5848MB(<6144) 按规则停手标 BLOCKED |
| 总体建议 | 可进入「重启 Cherry 活测」 | 功能面已验证；正式 D=PASS 需 ≥3.5GB 余量重跑或由人类接受本 BLOCKED+功能证据 |

---

## A. 独立代码复核（只读源码）

### A.1 `SelfIterationTrigger.tsx`（renderer）

- **门控位置正确**：hooks（`useState`×3 + `useLatch` + `useEffect`）全部在 `SelfIterationTrigger.tsx:79-98`；门控 `if (!(dev || prod) || !panelOpen) return null` 位于 hooks 之后（`:101`），紧随其后是 `if (!anchor) return null`（`:103`）。无条件钩子违规。
- **seam 语义正确**：`dev = import.meta.env.DEV`、`prod = import.meta.env.PROD`（`:76-77`）。故 `dev=false prod=true`（prebuilt 生产）→ `dev||prod=true` → 渲染；`dev=false prod=false`（测试环境）→ 零渲染；`panelOpen=false` → 零渲染。与 `SpawnInstanceButton` 同语义。
- **未改文案/交互**：hover=「不要点这个按钮」、弹层「都说了不要点」+「饶他一命」「我就要按下去」、latch disabled、spawn/awaitReady/toast 链路原样。
- **挂载不传 prop**：`AgentNavbar`/`blackboxHost` 挂载处不显式传 `dev/prod`，走默认 `import.meta.env.*`；Blackbox 面板本体（模块10）无 PROD 隐藏（模块10 无 dev 门控，符合自报）。
- 测试文件 `SelfIterationTrigger.f21e5.test.tsx`：新增 `dev=false prod=true` 可见+点火链路用例（`:374-410`）与反事实用例（`:412-441`，dev=prod=false / dev=false(prod 缺省) / prod=true 但 panelOpen=false 均零渲染）；既有 `dev=false` 隐藏用例保留（`:347-370`）。

### A.2 `EurekaInstanceLauncher.ts`（main）

- **消毒表 76 键**（`EurekaInstanceLauncher.ts:384-465`）：程序化核对 = **76** 项（见 `verify/guard_keys_check.json`）。
- **与 `guardian_config.instance_guard_env` 全量对齐**：`guardian_config.py:509-602` 实测返回 **44** 个键；76 键表**完整覆盖全部 44**（`guard_keys_missing_from_state_table: []`）；并含 `EUREKA_ISOLATION`/`EUREKA_PROKARYON_PORT`/`EUREKA_HSG_PORT`/`EUREKA_TRUTH_DB`/`EUREKA_LOCAL_MODEL_SIDECAR`/`EUREKA_PROVIDER_KEYS_PATH`。
- **三键不入共用表**：`EUREKA_TARGET`/`EUREKA_RENDERER`/`EUREKA_MADOKA_ENABLED` **不在** 76 键表内（`target_renderer_madoka_in_state_table: []`）。
- **`buildSelfIterationSpawnEnv`**（`:474-489`）：先删 76 键 → 显式 `delete EUREKA_TARGET/RENDERER/MADOKA_ENABLED` → `EUREKA_ISOLATION='full'` → 注入 `PROJECT_ROOT` + `SELF_ITERATION_SUFFIX`。与自报一致。
- **`buildRegularSpawnEnv`**（`:320-330`）：删 76 键（含 `EUREKA_ISOLATION` 与全部 guard 键）→ 注入 offset + root；**不删**三键（保留父 chatbox/prebuilt/madoka 标记，上一轮多开非回归）。
- **调用点**（`:898-906`）：SI 用 `buildSelfIterationSpawnEnv(selfIterationSuffixOf(offset), root(), process.env)`；regular 用 `buildRegularSpawnEnv(offset, root(), process.env)`；args SI=`--self-iteration --no-kill`。`selfIterationSuffixOf(20000)=0`（`:492-494`）。
- **被删 `EUREKA_CUI_DATA_DIR` 是否无害**：无害。`start_dev.py:_resolve_cui_data_dir`（`:2412-2424`）按 `guardian_config.cui_data_dir(env, tag, offset, isolation)` 重新派生并按 isolation 落地，不依赖父 env 值。
- **`agent_config`/无三键泄漏进 regular 的风险**：regular 仅继承父 GUI main（生产中 = `--target chatbox --renderer prebuilt`）的 target/renderer/madoka，语义正确。

### A.3 `start_dev.py`

- **早期 env 设置先于一切 `_rp` 使用**：`main()` 在 `parse_args()` 后立即 `if getattr(args,'self_iteration',False): os.environ['EUREKA_SELF_ITERATION']='1'`（`:5559-5560`），位于 `cmd_status/cmd_stop/cmd_detach/run_foreground` 分支之前（`:5579-5590`）。⇒ `--status/--stop/--detach` 携 `--self-iteration` 时 `_rp.instance_tag()`/`_rp.offset()` 寻址正确。`_rp._offset()`（`test_reports/lib/runtime_ports.py:55-86`）= `20000 + suffix*100`，tag=`self-iteration-<offset>`。
- **`_startup_and_wait`**（`:5761+`）：先 `resolve_self_iteration(args.self_iteration)`（`:5770`）→ `resolve_isolation()`（`:5775`）→ `if self_iteration and isolation != 'full': WARN + isolation='full'`（`:5780-5782`）→ 之后 `offset=_rp.offset()`/`tag=_rp.instance_tag()`、`full_ports`/`instance_guard_env`/`EUREKA_PROKARYON_PORT`/`EUREKA_HSG_PORT` 注入（`:5783-5796`）。顺序正确、强制 full 生效。
- **未破坏非 SI 路径**：`resolve_isolation` 默认/`_startup_chatbox`/target-renderer 强制未改（`resolve_target` 默认 `full`、`resolve_renderer` 默认 `dev`，`:5450-5478`）；`ast.parse` 全文件通过（327,518 chars）。
- 契约测试 `EurekaInstanceLauncher.siSpawn.test.ts` 全文核对：SI/regular env 两用例 + start_dev 两结构用例（切 `def main()` / `def _startup_and_wait(` 块做顺序断言）。

### A.4 缺陷/风险（非阻塞，实测无法全覆盖的运行期假设）

1. **[风险-R1]** `siSpawn.test.ts` 的 start_dev 断言是**源码文本结构断言**（sliceBlock + regex），非执行语义；顺序/正则可过但实际运行期仍靠 D 覆盖。→ 已由 D 的真实 spawn 部分佐证。
2. **[风险-R2]** SI 的 `awaitReady` **走旧判据**（`runtime_ports` 的 vite+api 均 LISTENING），不是新 `chatbox_ready` 分支：因 SI `target=full` → start_dev 写 `phase=ports_ready`（`:6624`），awaitReady 的 state 分支只对 `chatbox_ready` 提前返回（`EurekaInstanceLauncher.ts:1033`），故落到 runtime_ports 分支。**这不是缺陷**：D 实测 `runtime_ports_self-iteration-20000.json` 含 vite 25173 + api 43333 且二者 LISTENING ⇒ 旧判据成立。新 state 分支对 SI 实际只承担 `failed` 快路径。
3. **[风险-R3]** `cmd_detach` 父进程 `_wait_child_ready` 默认 `kill_on_timeout=True`、`DETACH_PARENT_DEADLINE_S=120s`；若 SI dev 冷启动 >120s 会被父杀。D 实测父 rc=0、耗时 71s（<120s），未触发；但慢机/冷缓存下需关注。
4. **[风险-R4]** SI 三个泄漏键被删后 `state.target/renderer` 落 None（start_dev 未把 full/dev 回写 state）；这是**正向证据**（若 `EUREKA_TARGET=chatbox` 泄漏，phase 必为 `chatbox_ready` 且不起核/桥/api）。副产品：依赖 state.target 判定 chatbox 的下游对 SI 读到 None——现有 awaitReady 不依赖该字段，无碍。
5. **[风险-R5]** `buildRegularSpawnEnv` 依赖父 env 提供 target/renderer/madoka。若未来从"full/SI 父进程"派生 regular 子实例，则因三键不正被设置/继承，需确保 regular 只从 chatbox GUI main 派生（当前生产路径成立）。

**A 结论：未发现功能缺陷；五处改动与自报完全一致。**

---

## B. 独立重跑测试（经唯一入口适配器）

- 入口：`python test_reports/_harness/test_entry_adapter.py`；runner = 自建 `verify/run_vitest.py`（Python subprocess 调 `node.exe` + `vitest.mjs`，`--pool=forks --no-file-parallelism`，无 PowerShell 直调 node）。
- main 批：`--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref verify-si-fix-20261215`，汇总 `adapter_main_summary.json`（PASS 6/6，总 24.6s）。
- renderer 批：同上 + `--rss-limit-mb 2048`（renderer-browser 重载运行器例外，§4.16），汇总 `adapter_renderer_summary.json`（PASS 3/3，总 16.6s）。

| 测试文件 | project | rc | 通过 | 证据 |
|---|---|---|---|---|
| `SelfIterationTrigger.f21e5.test.tsx` | renderer-browser | 0 | 13/13 | `verify/renderer_selfiteration_out.txt` |
| `SpawnInstanceButton.f21e4.test.tsx` | renderer-browser | 0 | 13/13 | `verify/renderer_spawn_f21e4_out.txt` |
| `SpawnInstanceButton.f21r4b.test.tsx` | renderer-browser | 0 | 3/3 | `verify/renderer_spawn_f21r4b_out.txt` |
| `EurekaInstanceLauncher.siSpawn.test.ts` | main | 0 | 4/4 | `verify/main_siSpawn_out.txt` |
| `EurekaInstanceLauncher.f21e5.test.ts` | main | 0 | 16/16 | `verify/main_f21e5_out.txt` |
| `EurekaInstanceLauncher.prebuilt.test.ts` | main | 0 | 14/14 | `verify/main_prebuilt_out.txt` |
| `EurekaInstanceLauncher.r8.test.ts` | main | 0 | 24/24 | `verify/main_r8_out.txt` |
| `EurekaInstanceLauncher.f21e4.test.ts` | main | 0 | 25/25 | `verify/main_f21e4_out.txt` |
| `EurekaInstanceLauncher.f21r4b.test.ts` | main | 0 | 17/17 | `verify/main_f21r4b_out.txt` |

**合计 129 用例全绿，零失败。**

### B.1 实施叶 RED 证据独立复核（只读，非恒真）

- `verify/../renderer/red/red_ui.txt`：rc=1，`Tests 1 failed | 12 passed (13)`；失败点 = `prod 门控` 用例 `AssertionError: prod ...: expected null not to be null` @ `SelfIterationTrigger.f21e5.test.tsx:386:38`（旧实现 `prod=true` 仍零渲染）。→ 与旧行为吻合、可区分，**非恒真**。
- `verify/../main/red/si_red_out.txt`：rc=1，`Tests 4 failed (4)`：(a) `EUREKA_TARGET leaked ... expected 'chatbox' to be undefined`；(b) `EUREKA_ISOLATION leaked ... expected 'shared' to be undefined`；(c) `expected 'def main()...' to match /args\.self_iteration/`；(d) `self_iteration must be resolved before isolation: expected 1962 to be less than 431`（旧实现顺序反转）。→ 四条均精确命中旧缺陷，**非恒真**。

**B 结论：全部 PASS；RED 红先证真实。**

---

## C. 重建 out/（offset 0，生产构建）

- 命令：`python verify/build_out.py`（`node.exe .../electron-vite/bin/electron-vite.js build`，cwd=cherry，`EUREKA_SPECTRUM_OFFSET=0`，`creationflags=0x08000000`，脚本内 300s 超时）。
- 结果：**rc=0，耗时 21.5s，未超时**（`verify/build_out.log`）。
- out 产物（构建前后对比 `out_before.json` / `out_after.json`）：

| 产物 | before | after |
|---|---|---|
| `out/main/index.js` | mtime 15:25:02，27,155,514 B | **mtime 16:09:44，27,160,593 B** |
| `out/renderer/assets/AgentPage-*.js` | `AgentPage-Cajk5SeD.js` | **`AgentPage-BI3yUTPW.js`（16:09:56，247,935 B）** |

（旧 chunk 已被 Vite 清理，仅剩新 chunk；构建期间未观察到外部进程同时重建 out/。）

### C.1 grep 实读证据

- **renderer 新 chunk 门控**（`verify/build_gate_snippet.txt`）：
  - 组件签名：`…panelPos, dev = false, prod = true }`（`import.meta.env.DEV/PROD` 静态替换为 false/true）
  - 门控：`]; if (!(dev || prod) || !panelOpen) return null; if (!anchor) return null;`
  - ⇒ 生产构建 `dev=false prod=true` → 按钮可见；门控语义与源码一致。
- **out/main/index.js launcher 语义**（`verify/build_launcher_snippet.txt`，实读片段）：
  - `INSTANCE_STATE_ENV_KEYS count: 76`；含 `EUREKA_ISOLATION`、`EUREKA_PROVIDER_KEYS_PATH`、`EUREKA_PROKARYON_PORT`；**不含** `EUREKA_TARGET/EUREKA_RENDERER/EUREKA_MADOKA_ENABLED`。
  - `function buildSelfIterationSpawnEnv(suffix, projectRoot, baseEnv){ … for(key of INSTANCE_STATE_ENV_KEYS) delete env[key]; delete env.EUREKA_TARGET; delete env.EUREKA_RENDERER; delete env.EUREKA_MADOKA_ENABLED; env.EUREKA_ISOLATION = "full"; env.EUREKA_PROJECT_ROOT = projectRoot; env.EUREKA_SELF_ITERATION_SUFFIX = String(suffix); return env; }`
  - `function buildRegularSpawnEnv(offset, projectRoot, baseEnv){ … for(key of INSTANCE_STATE_ENV_KEYS) delete env[key]; env.EUREKA_SPECTRUM_OFFSET = String(offset); env.EUREKA_PROJECT_ROOT = projectRoot; return env; }`（保留三键，仅清全族）

**C 结论：PASS。构建产物实际编码了「prod 可见门控」与「SI 深隔离 / regular 非回归」语义。**

---

## D. 真实 SI spawn 验证（深隔离全栈）

> 直跑说明：DUT 为完整 dev 栈（electron ×N + vite + 私有 prokaryon 核 + 私有桥 + HSG），其 RSS/avail 远超适配器默认 1024/2048MB 门限，按任务允许的「直跑脚本」模式执行——探针内含代码级 watchdog（`READY_DEADLINE=210s`）+ `finally` 强制清理（`start_dev --stop`）。证据：`verify/real_si_spawn/`。

### D.1 预检（`preflight.json`）

- `avail` = **9063MB ≥ 6144**（通过资源门）。
- 共享锚点（保护）：**核 23336 PID 42128**（`server.py --port 23336`）；**桥 8770 PID 34016**（`u0_http_bridge`）。
- dev-default state：tag=`dev-default` / pid=`33876` / startedAt=`2026-12-15T15:24:55+08:00` / status=`ready` / target=chatbox / renderer=prebuilt。
- 候选槽位 **offset=20000**：vite 25173 / cdp 29333 / api 43333(43334) / kernel 43336 / bridge 28770 / hsg 28779 **全部未占用**、`.instance.lock` 不存在 ⇒ 采用 20000（suffix=0）。

### D.2 构造 env（精确模拟 prebuilt-chatbox 父调 `buildSelfIterationSpawnEnv`）

- 从 `os.environ` 复制 + 注入父泄漏键 `EUREKA_TARGET=chatbox / EUREKA_RENDERER=prebuilt / EUREKA_MADOKA_ENABLED=0` → 删 76 键（TS 源实读，非手写）→ 删三键 → 设 `EUREKA_ISOLATION=full` / `EUREKA_PROJECT_ROOT=D:\eureka_agent` / `EUREKA_SELF_ITERATION_SUFFIX=0`。
- **env 差异清单**（`real_spawn_summary.json.env_diff`）：仅新增/改动 `EUREKA_ISOLATION / EUREKA_PROJECT_ROOT / EUREKA_SELF_ITERATION_SUFFIX` 三键；**无** `EUREKA_SPECTRUM_OFFSET / EUREKA_INSTANCE_TAG / EUREKA_TARGET / EUREKA_RENDERER / EUREKA_MADOKA_ENABLED / XDG_*` 残留（`forbidden_env_present: []`）。

### D.3 时间线（`real_spawn_summary.json.timeline`）

| t（spawn 起） | state.phase | status | avail |
|---|---|---|---|
| 1.0s | `kernel` | starting | 9024MB |
| 43.1s | `dev` | starting | 8508.9MB |
| 55.1s | `hsg` | starting | **5848.8MB（<6144 → 停手）** |
| 证据时刻 ~71s | **`ports_ready`** | **degraded** | — |

- 父 detach：**rc=0，耗时 71.03s，within_120s=true**（`parent`）⇒ `--no-kill` 父 `cmd_detach` 在预算内成功返回，未杀 child。
- spawn→ports_ready ≈ **~71s < AWAIT_READY_TIMEOUT_MS=180s**。
- 资源门：avail 最低 **5848.8MB < 6144** ⇒ 按 §4.16 立即停手、标 **BLOCKED**，不伪造 PASS。根因 = 并发人类负载（5×`opencode.exe` ≈4.8GB + dev-default GUI + 各应用）叠加 SI 全栈 ≈3.0GB，基线 `avail` 仅 8983MB，距所需 ~9244MB 差 ~260MB。

### D.4 就绪核验（证据时刻 state，`state_final`）

- `status=degraded`、`phase=ports_ready`、`isolation=full`、`tag=self-iteration-20000`、`offset=20000`、`error=None`。
- `warnings` 仅两条降级原因：`f34_e guard absent (degraded, no root pacing)`、`HSG … 未在 15.0s 内就绪（port=28779）`。均非功能失败（HSG/CUI 子守护降级）。
- `instanceGuardPaths` 共 **44** 项，全部落在 `test_reports/instances/self-iteration-20000/`（示例 `…\kernel\kernel_instance.json` 等）。
- `provider.status=present / credential_present=true`（非 absent）。

### D.5 私有端口与进程（`ports_evidence` / `state.ports`）

| 服务 | 端口 | LISTENING | PID | 备注 |
|---|---|---|---|---|
| vite | 25173 | ✅ | 31788 | |
| cdp | 29333 | ✅ | 37740 | Electron |
| api | 43333 | ✅ | 37740 | |
| api+1 | 43334 | ❌ | — | 非必需（旧判据用 ports.api） |
| kernel | 43336 | ✅ | **43864** | `state.kernel{owned:true, reused:false, status:ready}`，≠共享 42128 |
| bridge | 28770 | ✅ | **35960** | `state.bridge{owned:true, mode:"dedicated"}`，≠共享 34016 |
| hsg | 28779 | ❌ | — | 对应降级原因（未阻断 ports_ready） |

- `runtime_ports_self-iteration-20000.json` = `{"instanceTag":"self-iteration-20000","pid":37740,"mode":"self-iteration","spectrumOffset":20000,"source":"si","ports":{"vite":25173,"cdp":29333,"api":43333,"kernel":43336,"bridge":28770}}` ⇒ **vite+api 字段存在且对应口 LISTENING**（旧 awaitReady 判据成立）。
- **awaitReady 最终分支**：state `phase=ports_ready`(非 `chatbox_ready`) ⇒ 走 **旧判据（runtime_ports 的 vite+api LISTENING）**，返回 `ready`。

### D.6 私有数据面（`data_faces`）

| 面 | 路径 | 结果 |
|---|---|---|
| truth DB | `instances/self-iteration-20000/kernel-data/truth_eureka.db` | **存在** |
| bridge sidecar | `instances/self-iteration-20000/bridge/bridge_instance.json` | 存在 |
| XDG 根 | `.eureka-self-iteration/self-iteration-20000/` | 存在；`userData / opencode-data / opencode-cache / opencode-config / opencode-state` 均存在 |
| anchors | `.eureka-self-iteration/self-iteration-20000/.anchors` | 存在/新写入 |
| runtime_ports | `test_reports/runtime_ports_self-iteration-20000.json` | 存在（内容见 D.5） |

- **Electron 子进程 `--user-data-dir` 命中 4 条**（样例）：`electron.exe --type=renderer … --user-data-dir=D:\eureka_agent\.eureka-self-iteration\self-iteration-20000\userData`（另 crashpad-handler / utility(network) / gpu-process 各一条）。

### D.7 隔离实测（反事实，`counterfactual`）

- 共享核 23336 / 共享桥 8770 PID **spawn 前后完全不变**（42128 / 34016，未复用/重启/杀）。
- SI 私有 kernel(43864) / bridge(35960) PID 与共享**互斥**（`private_pids_distinct_from_shared=true`）。
- dev-default state 语义字段 **spawn 前后一致**（tag/pid/startedAt 均不变，`dev_default_unchanged=true`；人类 GUI 未受影响）。

### D.8 清理（`cleanup` + `post_cleanup_check.json`）

- `start_dev.py --self-iteration --stop --json`：**rc=0**。
- 清理后核验：SI 全端口（vite/cdp/api/api1/kernel/bridge/hsg）**均不再 LISTENING**；SI 自有进程残留 **0**；共享锚点 23336=[42128] / 8770=[34016] 不变；dev-default state 不变（ready）；`avail` 回升至 **8745MB**。
- 全程**未**按进程名全局杀、**未**触碰共享核/桥/dev-default GUI。

### D 判定

- **BLOCKED（资源门）**：运行中 `avail` 跌破 6144MB，按 §4.16 立即停手——**不得伪造 PASS**。
- **功能面独立复核结论：全部通过（除需持续观察的 `ready` 终态计时外均已达标）**——
  `isolation_full / state_tag_correct / guard_paths_under_instance / si_kernel_listening / si_bridge_listening / si_ports_listening / private_pids_distinct_from_shared / shared_anchors_unchanged / dev_default_unchanged / truth_db_exists / xdg_userdata_exists` 均为 true；`state` 到达 `ports_ready/degraded`、父 rc=0、`runtime_ports` vite+api 成立。
- 仅 `ready`(由我轮询在 stop 前捕获) 为 false——因 avail 早停中断轮询，非功能失败；证据时刻 state 已是 `ports_ready/degraded`。

---

## 总体建议

1. **可交付主线程 / 人类重启 Cherry 活测**：A/B/C 全 PASS；D 功能面（深隔离、私有端口/数据面/守护落点、共享锚点与 dev-default 零干扰、清理无残留）**已独立实测通过**，仅因并发人类负载导致的系统级内存门触发 BLOCKED。
2. **若要取得 D 的正式 PASS**：需在 `avail` 有 **≥ 9244MB**（建议 ≥9.5GB）余量时重跑一次 `verify/real_si_spawn/real_spawn.py`（约需再腾出 ~0.5–0.8GB；差距实测 ~260MB）。或由人类以「BLOCKED(资源)+功能就绪证据」接受本条。
3. **交付前人类活测聚焦**：重启 Cherry（加载新 `out/`）→ 打开 Blackbox 面板观察暗红藏钮在 **prebuilt 生产构建下可见** → 点击确认「我就要按下去」→ 观察新窗口以 **深隔离全栈**拉起（独立核/桥/XDG/anchors，不与 dev-default 抢 23336/8770）。

## 残余 / 未闭合

- **R-1（资源）**：D 未取得「完整 ready 计时全程在 avail≥6144 下观测」的正式 PASS，标 BLOCKED。建议按上条重跑或人类裁决接受。
- **R-2（运行期假设）**：SI `awaitReady` 走旧判据（runtime_ports），新 `start_dev_state` 分支对 SI 仅承担 `failed` 快路径——本次实测成立，记录备查（非缺陷）。
- **R-3（慢机）**：`cmd_detach` 120s 父预算下，SI dev 冷启动若 >120s 会被父杀；本次 71s 通过，慢机/冷缓存需关注。
- **R-4（测试覆盖）**：`siSpawn.test.ts` 的 start_dev 项为源码文本结构断言（非执行），运行期由本 D 部分佐证；建议后续补一条真实 `--stop` 寻址的集成断言。
- 本次无任何源码改动、未写 current-note、未提交 git。

---
*证据目录：`D:\eureka_agent\test_reports\spawn_fix_20261215_si\verify\`*
*关键文件：`INDEPENDENT_VERIFICATION_REPORT_SI.md`（本文件）、`adapter_main_summary.json`、`adapter_renderer_summary.json`、`build_out.log`、`out_before.json`、`out_after.json`、`build_gate_snippet.txt`、`build_launcher_snippet.txt`、`guard_keys_check.json`、`real_si_spawn/preflight.json`、`real_si_spawn/real_spawn_summary.json`、`real_si_spawn/post_cleanup_check.json`*
