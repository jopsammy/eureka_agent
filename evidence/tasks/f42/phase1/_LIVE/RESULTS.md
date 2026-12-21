# f42 Phase1 · 通道 B（真实活测）结果 · _LIVE

> 角色：通道 B 与装置 组级 lead（中层）。日期：2026-11-26。
> 装置：`dev-11`（offset 11，vite 5184 / cdp 9344 / api 23344 / 桥 8770 / prokaryon 核 23336 / HSG 8779）——**保留运行**。
> 被测：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（`eureka-tui 0.1.0`）。
> 纪律：真实 provider `deepseek-flash`（固定）；密钥未打印/未落盘；四值严格区分；**不作 FC 闭合声明**（闭合归上层 / 人类）。

---

## 一、逐案四值

| 案 | 判据 | 四值 | 判据摘要 | 关键证据 |
|---|---|---|---|---|
| **B1** 流式 | P1.1/FC1 | **PASS**（限"消费流式"） | TUI 连**真实桥** `8770`；外部真实 provider 回合（session `ses_44gagykvg7vg7j4qwab5szjl`）产生 `session.next.text.delta`/`part.text`=`OK42`；TUI `event_adapter` 消费后 transcript `lines=14`、屏上出现 `OK42` | `evidence/b1_bridge_stream.json`, `b1_tui_stream.{json,txt}` |
| **B2** 输入面 | P1.3/FC2 | **PASS**（命令 / CJK）；**输入延迟缺陷见 D2** | 真实按键键入 `/help`+Enter → 帮助模态（含 `/quit` `/retarget`）；键入 CJK `你好`+Enter → 回显进 transcript | `evidence/b2_help_30s.{json,txt}`, `b2_cjk_input.{json,txt}` |
| **B3** 裁决三分 | P1.4/FC3 | **BLOCKED**（root 可裁）/ **PASS**（模式判定） | `root` 真实控制台屏显 `档位:root（可裁决）`；`--surface-parent` → `档位:spawned（无裁决，等 root）`；非控制台 stdin → `spawned`；**但二进制没有任何裁决按键/入口，root 真实裁决提交 = `E_PHASE1_GATED`（未接线）** | `evidence/c_root_help.txt`, `b3_spawned_argv.{json,txt}`, `d2_negctl_inherit_console.txt` |
| **B4** 后端口 | P1.5/FC4 | **BLOCKED** | 二进制恒用 `SurfaceContext::default()`（`parent_id=None`→root）→`maybe_start` 直接返回，**永不 bind 回传监听**；双向/`decision.*` 拒绝仅存在于单测 | `p1_5/VERDICT.md` + 代码引用（见 §缺陷 D3） |
| **B5** retarget | P1.6/FC5 | **PASS**（限"切桥 + 旧任务不终止"） | 真实桥会话 `ses_kc734fueudzbzwzsbik7523x` 在跑；TUI 键入 `/retarget http://127.0.0.1:9` → 模态"已切换桥目标（旧桥任务保留）"；**旧桥会话事后仍可检索**（`/api/session/{sid}/message` 200） | `evidence/b5_retarget.{json,txt}` |
| **B6** 只读树 | P1.7/FC6 | **BLOCKED** | `set_cluster` 仅定义 + 单测调用，**无生产调用点**；真实运行期状态栏恒 `cluster:0`（无数据路径） | 运行期 `cluster:0`（`c_root_help.txt`/`b1_tui_stream.txt`）+ 代码引用（D4） |
| 延迟量化探针 | — | **UNDECIDABLE** | 专用探针的 composer 检测正则失配（未稳定命中回显），观测动作不成立 → 不作红/绿；改以两个 `/help` 差分作定性证据（D2） | `evidence/b2_input_latency.{json,txt}` |

> 四值说明：`PASS` 只在"该案被测路径 + 判据成立"范围内有效；B1 的"TUI 自发 prompt"、B3 的"root 真实裁决提交"均**未接线**，不因 B1/B3 的 PASS 而视为 FC 闭合。

---

## 二、关键观测（脱敏）

- **B1 真实流式**（桥级）：`prompt` 200；帧序 `session.created → message.user → session.status(busy) → part.text("OK42") → session.next.text.started/delta/ended → session.status/idle`。模型 `deepseek-flash` / provider `deepseek`。
- **B1 TUI 级**：初始屏 `档位:root（可裁决）… lines=0 cluster:0`；外部回合后 `…13 lines=14 cluster:0`，屏含 `OK42`（CJK 用户文本亦回显）。
- **B3 模式判定**：root=ConPTY 真实控制台 → `档位:root（可裁决）`；`--surface-parent` → `档位:spawned（无裁决，等 root）`；互斥成立。
- **B5**：`/retarget` 后模态出现；旧桥会话未被 retarget 终止（仅断开本端 SSE，不向旧桥发关闭）。

---

## 三、缺陷 / RED（交 Phase-1 lead 归位；本 lead 只给证据与最小复现）

### D1（基础设施，归 start_dev / 桥守护）— 全局桥 guard 侧车跨支线串味

- **现象**：首次 `start_dev` 报 `stall / bridge_healthz_timeout`；日志 `独立桥守护已拉起：口=8770 guardPid=13052 reason=already_running` 后 30s `/healthz` 不就绪。
- **根因**：默认 standalone 桥守护读**全局** guard 侧车 `test_reports/bridge_standalone_guard.json`，该文件残留他路 `dev-64/8772`（guard pid 13052）。新 offset 因此误 attach 到错误 guard，却等本实例 `8770`。
- **最小复现**：全局 guard 指向非 8770 时直接 `python start_dev.py --json` → `bridge_healthz_timeout`；设 `EUREKA_BRIDGE_STANDALONE_GUARD_PATH=<本实例路径>` → `status=ready`。
- **证据**：`evidence/00_preflight.json`（8770 原 FREE）、`01_start_dev_stdout.txt`、`test_reports/instances/dev-11/detached_child.out.log`（`bridge_healthz_timeout`）、`02_stop_partial.json`、`03_start_dev_retry_guardoverride.txt`（ready）。
- **建议**：`start_dev` 默认把 guard 侧车落 `test_reports/instances/<tag>/` 而非全局；或在 guard `bridgePort != 本实例桥口` 时判 `guard_foreign` 并新起，不得 `already_running` 直等。

### D2（产品，建议归 P1.1 + P1.3）— 真实桥在流时按键吞吐显著下降

- **现象**：桥**不可达**时 `/help` 1.5s 内完成；桥**真实在流**时，9s 窗口只键入到 `/hel`（6 键只落 4），需 ~30s 窗口才渲染 `/help` 模态；`/retarget`（29 键）耗时 35s。
- **假设根因**（未证伪）：`BridgeClient::poll_events` 在空闲时以 `timeout_read=500ms` 阻塞读（`src/bridge/client.rs:248-253`），且 `run_loop` 每轮 `tick()` 后才 `event::poll` 且**每轮只处理一个按键**（`src/ui/layout.rs:149-170`）→ 真实 SSE 连接下每键延迟放大。
- **最小复现**：`conpty_drive.py` 分别对 `--bridge http://127.0.0.1:1`（快）与 `--bridge http://127.0.0.1:8770`（慢）发 `/help`+Enter，比较 9s 窗口是否出现模态。
- **证据**：`c_root_help.json`（快，PASS）vs `b2_ascii_help_longwait.json`（9s 仅 `/hel`）+ `b2_help_30s.json`（30s PASS）+ `b5_retarget.json`（29 键 35s）。
- **说明**：是否构成"产品红"由 P1.1/P1.3 owner 判定；本 lead 只报"可观测的响应性退化 + 假设"。

### D3（产品，归 P1.5）— 二进制永不启动后端口

- **证据（代码）**：`src/app.rs:23` 恒 `SurfaceContext::default()`；`src/app.rs:37` `maybe_start`；`src/surface/server.rs:185` `if ctx.is_root() { return Ok(()) }`；`src/surface/protocol.rs:225` `is_root = parent_id.is_none()`。故即便 `SurfaceMode=Spawned`，`surface.parent_id` 仍为 `None`（模式与后端口上下文**未接线**）。
- **结论**：B4 真实双向 + `decision.*` 拒绝**无法在二进制上活测**（仅单测）。归 P1.5 接线。

### D4（产品，归 P1.7）— 集群树无生产数据路径

- **证据（代码）**：`src/app.rs:99` `set_cluster` 仅定义；全仓仅 `src/app.rs:220`（单测）调用。真实运行期状态栏恒 `cluster:0`。
- **结论**：B6 活测 `BLOCKED`（无数据注入路径）。

### D5（产品，归 P1.4）— root 裁决提交未接线

- **证据（代码）**：`src/decision/reply.rs:14` root 返回 `E_PHASE1_GATED`；`src/ui/layout.rs:175-211` `handle_key` **无任何裁决键**；后端口亦无 decision 类。
- **结论**：B3 的"root 触发权限请求→可裁"活测 `BLOCKED`；当前 PASS 仅覆盖"模式判定/标签"。

### D6（产品，归 P1.1/P1.3）— TUI 无 prompt 发送路径

- **证据（代码）**：`src/app.rs:59-69` `submit_current_line` 普通文本只 `transcript.push_text`；无桥 `POST /api/session/:id/prompt`。
- **含义**：B1 的流式证据是"TUI 消费真实 SSE"，**不是**"TUI 自发 prompt"。归 P1.1/P1.3 接线后补活测。

---

## 四、诚实边界（未做 / 未验证 / 猜测）

- **未做**：B4/B6 真实双向/真实子会话树（因 D3/D4 未接线）；B3 root 真实裁决提交（D5）；TUI 自发 prompt（D6）；IME 组合输入、粘贴事件（crossterm 未启用 bracketed paste）；resize/方向键/鼠标。
- **未验证**：D2 的量化延迟（专用探针 UNDECIDABLE）；SSE 断线续读；`TX4` 14 字段在真实帧中的呈现（本轮真实帧为 `session.next.text.delta` 等，未出现 TX4 terminal 帧）。
- **猜测**：D2 根因（阻塞读 + 每轮一键）为强相关假设，非证明；`opencode TUI` 版本 pin 的强对应未复验。
- **未触碰**：`public/**`、`.eureka/**`、`cherry-studio-v1.9/**`、F702 面、其他 `modules/**`、`current-note.md`、git；未重启/替换共享核/桥（本轮 23336/8770 均**新建**）；外部 `8772`/Cherry `23333` 未触碰。

---

## 五、停点 / 下一轮建议

- 装置**保留运行**（`dev-11`），精确停止命令见 `DEVICE_STATE.md §四`。
- 建议下一轮（Phase-1 lead 接线后）按 `RECIPE_INPUT.md` 重跑 B1（自发 prompt）、B3（root 提交）、B4（后端口）、B6（树），并把 D2 的输入延迟纳入 FC2 判据（阈值建议：单键回显 p95 ≤ 300ms 或每 `/help` ≤ 3s）。
- 建议 D1 在 `start_dev` 侧修（本实例 guard 侧车隔离），否则任何多开都会复现。

---

## 六、第二轮 L1–L4（2026-11-26，P1.5/P1.8/P1.9 + D5 调查）

> 装置不变：`dev-11`（桥 8770 / 核 23336 / GUI 5184 / CDP 9344），期间核 23336 owner 由 guardian 重生为 pid `34040`（健康 200）。
> 被测 TUI 已重建：`target/release/eureka-tui.exe` 03:12（晚于 src 03:10–03:11）。**不作 FC 闭合声明**。

### 6.1 逐案四值

| 案 | 判据 | 四值 | 判据摘要 | 证据 |
|---|---|---|---|---|
| **L1** 后端口真实跨进程 | P1.5/FC4 | **PASS** | spawned TUI 绑定 loopback（本轮 `127.0.0.1:1577`，上一轮 `2438`）`--surface-parent gui:f42l1 --surface-id=surface-f42l1`；独立父端注 `surface.observe`→`surface.state{attached:true,cluster:0,mode/surface_mode:"spawned"}`；`surface.navigate` 被接受且无回帧；`surface.decision.allow`→`unknown surface message class`；`decision.permission`→`forbidden decision class`；payload `{permission:...}`→`forbidden reserved payload key`；屏显 `SPAWNED · 无裁决通道（裁决请到 root 面）` | `evidence/L1_backport.{json,txt}`、`L1_surface_reject.log`、`L1_surface_listen.txt`、`L1_spawned_screen.{json,txt}` |
| **L2** 深链端到端 | P1.8/FC7 | **段1 FAIL / 段2·3·4 PASS**（整体 BLOCKED，OS `start` 不可达） | 段1：HKCU handler = `"...electron.exe" "%1"`，**缺 app 路径**；段3：`window.api.protocol.onReceiveData` 可用、探针安装成功；段2·4（经真实 second-instance 路径）：pid 退出码 0、无新 CDP target、renderer 收到 3 帧 `protocol-data`（url+params 正确）、DOM 由 `hasMainRs=false` → **true**（IDE 面板打开并跳 `main.rs`） | `evidence/L2b_second_instance.{json,png}`（权威 2·3·4）、`L2_deeplink.json`（段1/段3；其段4受 L2b 残留污染，不作新证据） |
| **L3** GUI 一键拉起 | P1.9/FC8 | **BLOCKED** | 当前 dev 构建 `out-offset-11/{preload,main}/index.js`（02:31:38）**早于** cherry P1.9 源码（03:20/03:21），零 `eureka-tui/eurekaTui` 命中；运行期 `window.api.eurekaTui` **undefined** → `previewSpawn()` 抛 `TypeError`。需 cherry 重建 + GUI 重启（超出只读写面）。**契约层旁证**：launcher 将发 `['--surface-parent','gui:<tag>','--bridge',url]`，L1 已证该参数形状产出 `spawned`+可连后端口 | `evidence/L3_spawn.json`、`L3_stdout.txt`；构建 mtime/零命中原样记录 |
| **L4** D5 裁决可达性 | FC3 root | **FAIL（证明不可达）** | 三选一 = **② 无真实生产路径**：prokaryon `http_api.py:535-542` 对 permission/question 接口 **fail-closed 501**；全模块无 `permission.asked/question.asked/ask_user/approval` 生产；桥 `u0_http_bridge.py:5892-5901/5954-5960` 有 reply 出口但 `u0_kernel_adapter.py:1486-1489,1553-1554` 在 prokaryon strict 下 **网络前** `_raise_capability_missing`；TUI 侧接线完整（`event_adapter.rs:60-64/115-148`、`layout.rs:249-268`、`reply.rs:12-38`、`app.rs:190-219`）但上游无源 | `L4_FINDINGS.md` + `evidence/L4_{kernel_no_decision_producer,bridge_decision_surface,tui_d5_wiring}.md` |

### 6.2 关键观测 / 器械自检

- **L1 双向字节**：父端 send `417` bytes；recv `1` 帧 `surface.state`；子端 reject 文件 3 行逐字（unknown / forbidden decision / reserved payload）。
- **L2 器械自检**：`Page` 目标 `#/agents`、`document.title=Eureka Agent`；探针注入前后 `pre.hasMainRs=false` → `final.hasMainRs=true`、`monaco` 出现（`L2_deeplink` 后读数：monaco=1、`revealLine` 类=1）；second-instance 子进程 `exit_code=0`、`spawned_new_cdp_target=false`（无多余窗口）。
- **L4**：8770 `/healthz` 显示 `kernel_backend.backend=prokaryon, strict=true → 23336`，与代码结论一致。

### 6.3 新增缺陷 / RED（归位建议）

- **E1（cherry P1.8 / ProtocolClient，dev）**：`registerProtocolClient` 在 dev 先 `setAsDefaultProtocolClient(scheme, execPath, [argv[1]])`，随后**无条件**再 `setAsDefaultProtocolClient(scheme)` 覆盖 → 注册表落 `electron.exe "%1"`（**缺 app 路径**）；且 OS 唤起不带 `EUREKA_DEV_USER_DATA`，即使有 app 路径也匹配不到 dev-11 的 single-instance userData。→ dev 下 `eurekaagent://` 经 OS **不可达**运行实例。最小复现：dev 启动后 `reg query HKCU\Software\Classes\eurekaagent\shell\open\command`（现测即缺 app 路径）。
- **E2（cherry P1.9 / 构建产物）**：`out-offset-11` 构建陈旧（02:31:38）不含 P1.9 源码（03:20+）；`window.api.eurekaTui` 缺席。→ L3 必须 cherry 重建 + GUI 重启后才能活测；本支线不写 cherry，判 `BLOCKED`。
- **E3（D5 / 环境事实）**：prokaryon 无 permission/question 生产路径 → **Phase 1 内 FC3 root 裁决不可达**（L4 结论②）。非模块16缺陷；TUI 侧已就绪，待上游（核/桥）补生产路径。
- **E4（测试侧，非产品）**：L2b `protocol-data` 被 3 个监听器各推一次同帧——源于多次探针安装累积（先前 `__f42Proto` 旧闭包按名字引用新数组）；非产品缺陷，记录以免误读为重复投递。

### 6.4 诚实边界（第二轮）

- **未执行**：OS `start "eurekaagent://..."` 实触发（registry 畸形，执行必弹错窗，按无窗纪律跳过；以注册表证据判段1 FAIL）；L3 GUI 按钮/IPC 实拉起（构建缺席）。**未做**：L3 的 spawned 无裁决 **按键级**负向（无法向 detached 真控制台注入按键）→ 该子项 `UNDECIDABLE`（结构性证据：`app.rs:61-63` spawned 清 pending、无裁决键）。
- **副作用**：L2b 在人类 dev GUI 上打开了 IDE 面板并跳转到 `main.rs`（页面状态残留，未回退；无关闭 API）。
- **未触碰**：未重启桥 8770 / 核 23336；未写 `public/**`/`.eureka/**`/cherry 源码/其他 modules/`current-note.md`；未 git；无密钥打印。

---

## 七、第三轮 R1–R4（2026-11-26：重建 + 重启 + L3 复跑 + P1.7 真树）

### 7.1 R1 构建（只构建，不改源码）

- **口径**：`start_dev` dev 走 `node <cherry>/node_modules/electron-vite/bin/electron-vite.js dev`；`out-offset-11` 由 `electron.vite.config.ts` 按 `EUREKA_SPECTRUM_OFFSET>0` 生成（`out-offset-<N>/{main,preload,renderer,proxy}`）。
- **命令**：Python `subprocess` 调 `node.exe electron-vite.js build`，env `EUREKA_SPECTRUM_OFFSET=11`，`windowsHide`，deadline 300s，1 次即成功。
- **结果**：`rc=0`，**15.6s**；`out-offset-11/{preload,main}/index.js` mtime **03:41:10**（新）。
- **新符号命中**：
  - `preload/index.js:1124 eurekaTui:`、`:1128 preview:"eureka-tui:preview"`、`:1129 spawn:"eureka-tui:spawn"`、`:1130 kill:"eureka-tui:kill"`、`:1133 previewSpawn`、`:1134 spawn`、`:1135 kill`。
  - `main/index.js:528347 preview:"eureka-tui:preview"`、`:528348 spawn:"eureka-tui:spawn"`、`:528349 kill:"eureka-tui:kill"`。
  - renderer chunk `index-D5MmiBoD.js` 命中 `eurekaTui|eureka-tui:spawn|无裁决通道`（4 处）。
- 证据：`evidence/R1_build.log`、`R1_build_stdout.txt`。

### 7.2 R2 重启（见 `DEVICE_STATE.md §七` 事件说明）

| 项 | 重启前 | 重启后 |
|---|---|---|
| start_dev child | 21476 | **22712** |
| vite 5184 | 41360 | **39756** |
| cdp/api 9344/23344 | 25652 | **39360** |
| bridge 8770 | 37804（guard 42932） | **35372**（guard **36388**） |
| kernel 23336 | 34040 | **34040**（state 快照；live owner 观测 35224，guardian 重生） |
| HSG 8779 | 37500 | **22124** |

- **事件**：`--stop` 连带杀掉了 standalone 桥（guard 在 dev child 树内），8770 一度 FREE；随即用同口径 start 恢复。核未重启。三源复验：`status=ready`、8770/23336/5184/9344 均 200。

### 7.3 R3 L3（P1.9/FC8）= **FAIL（产品缺陷 E5）**

- **前提已满足**：`window.api.eurekaTui` 存在，`getInfo/previewSpawn/spawn/kill` 齐；`previewSpawn` 返回 `binaryExists=true`、`bridgeUrl=http://127.0.0.1:8770`、`surfaceParent=gui:dev-11`、`args=["--surface-parent","gui:dev-11","--bridge","http://127.0.0.1:8770"]`。
- **失败现象**：`spawn()` 返回 pid（两次独立：40940、37356），cmdline **正确**（`--surface-parent gui:dev-11 --bridge ...` 空格形态），但子进程在 **~0.1s 内退出**（`psutil` 立即 `running`，随即 `NoSuchProcess`）；无 LISTEN、无后端口、无法读 `surface.state`。存活 ≥5s 判据 **不成立**。
- **根因（复现）**：launcher 用 `detached:true + stdio:'ignore' + windowsHide:false`；libuv 在 Windows 下 `detached` = `DETACHED_PROCESS`（无控制台）。以相同参数直接 `DETACHED_PROCESS` 启动复现：`rc=1`，`eureka-tui error: enable_raw_mode: 句柄无效 (os error 6)`。即：GUI 一键拉起的 TUI **拿不到控制台**，raw mode 失败退出。
- **证据**：`evidence/R3_spawn_diag.json`（running→NoSuchProcess、cmdline 逐字）、`L3_spawn.json`、`R3_detached_rawmode.txt`（rc=1 + error 6）、`R3_L3_stdout.txt`。
- **归属**：cherry P1.9 `EurekaTuiLauncher.spawn`（`src/main/services/EurekaTuiLauncher.ts:211-218`）。修复方向（只给建议）：改用能让子进程获得**新控制台**的启动方式（如经 `cmd /c start` 或避免 `DETACHED_PROCESS`；Windows 下 `detached:false` 对无控制台父进程可能由 OS 分配新控制台，需实测）。
- **负向（spawned 无裁决）**：子进程即死，**该子项 `UNDECIDABLE`**（结构性证据 `app.rs:61-63` spawned 清 pending、无裁决键）。

### 7.4 R4 P1.7（FC6）= **PASS（真实子会话树）**

- **造真实子会话**：父经桥 `POST /api/session {"agent":"eureka"}` → `ses_xecmyhzs2ug7tecmpulcpqpq`；子经核 `POST :23336/session {"parentID":<父>,"title":"f42-tree-child","agent":"eureka","model":{"id":"deepseek-flash","providerID":"deepseek"}}` → `ses_sykyqosz7uhewq7xvruv2lyf`；核 SSE → 桥 `session.created` 帧 `parentID=父`、`title=f42-tree-child`（已捕获）。
- **实时顺序关键**：桥 `/api/event` 的 durable 回放**不重放历史 `session.created`**，故必须**先起 TUI 再创建会话**（live 事件才入索引）。
- **树证据（数值）**：spawned TUI（`--surface-parent gui:r4`，后端口 `127.0.0.1:12148`）`surface.observe` → `surface.state.payload.cluster = 2`（父+子）；屏含 `f42-tree-child`；`/help` 无 tree/cluster/edit/write/delete 控制命令；`cluster_tree.rs` 内置 "无 control/write token" 自测。
- **只读**：树仅有渲染路径（`event_adapter` 索引 + `ClusterTree::build` + 只读面板），无写/控制入口。
- **证据**：`evidence/R4_tree.{json,txt}`、`R4_surface_listen.txt`、`R4_stdout.txt`。

### 7.5 L2 段1（E1）复核 = **仍 FAIL**

- 重建+重启后 HKCU handler 仍为 `"...electron.exe" "%1"`（**缺 app 路径**）；E1 未修。段2/3/4 在重启后复跑 L2b 仍 PASS（`pre.hasMainRs=false → final true`，`child_exit=0`，无新 target）→ `evidence/R2_L2b_stdout.txt`。

### 7.6 诚实边界（第三轮）

- **副作用**：为重建写了 `out-offset-11/**` 构建产物（非源码）；`--stop` 连带杀死并重启了本实例桥（非他人共享桥；核未重启），已在 `DEVICE_STATE §七` 记录。
- **L3** 只证明"GUI 拉起即死"；未证明修好后 spawned 的按键级负向（无控制台注入路径）。
- **未做**：L2 段1 未修（E1 仍在）；未改任何产品源码；未按名清场；未 git；无密钥。

---

## 八、第四轮 S1–S6（2026-11-26：装置恢复 + E1 复验 + OS 深链 + 起源矩阵 + P1.9 + P1.7）

### 8.1 S1 装置恢复（全线下线后）
- 预检：7 端口全 FREE、无残留进程、avail 15759MB。
- `start_dev.py --json`（offset 11 + 本实例 guard 路径）→ ready，44.7s：dev child `22624`；vite `9624`；cdp/api `12276`；桥 `22052`（guard `2444`）；核 `25020`；HSG `13924`。三源：`status=ready` + 8770/23336/5184/9344 全 200。
- 证据：`evidence/S1_preflight.json`、`S1_start.json`。

### 8.2 S2 E1 注册表复验 = **PASS**
- 实测 handler：`"...\electron.exe" "d:\eureka_agent\cherry-studio-v1.9\out-offset-11\main\index.js" "%1"` → **含 app 路径**（`has_app_path=true`，`legacy_malformed_no_app_path=false`）。E1 已生效。
- 证据：`evidence/S2_registry.json`、`S2_stdout.txt`。

### 8.3 S3 OS 深链端到端 = **FAIL（OS 路径）/ 段2·3·4 补充 PASS**
- 目标文件（新）：`modules/模块16_TUI终端面/src/ui/deep_link.rs`。
- **真实 OS**：`cmd /c start "" "eurekaagent://reveal?path=<enc>&line=1&lineEnd=1&source=chat_ref"` → dev-11 renderer 探针 **0 帧**、DOM 锚点未出现；8–10s 内**无新 electron main** 出现，且 `cmd start` 在 10s 内**未返回**（`TimeoutExpired`）。→ OS 路径未达运行实例。
- **补充（同 handler 命令 + 匹配实例 env/userData）**：`electron "<app>" "<url>" --user-data-dir=<dev-11 userData>` + `EUREKA_DEV_USER_DATA` → dev-11 renderer 收到 `protocol-data`（1 帧，url/params 正确），DOM `deep_link.rs` 出现（`pre false → final true`）。证明 main→renderer→`idePanelStore.requestJump` 链路可用。
- **结论**：E1（app 路径）已修；但 OS handler **不携带实例 userData/env**，OS 唤起不落到运行中的 dev-11；且 `cmd start` 观察挂起（无新 main）。最小复现 = 上述 `cmd start` 命令（dev-11 探针 0 帧 + 8s 无新 main + cmd 未返回）。
- **归属**：cherry P1.8 协议唤起（OS handler 需能定位/加入正在运行的实例，例如把实例 userData/offset 编入 handler 或提供单实例转发机制）；`cmd start` 挂起另需 owner 复核。
- 证据：`evidence/S3_os_deeplink.{json,png}`、`S3_os_clean.json`、`S3_os_diag2.json`、`S3_stdout.txt`、`S3_clean_stdout.txt`。

### 8.4 S4 起源矩阵（真机，6 行；全部 ConPTY 实跑）
| 行 | 启动方式 | 屏标 | `surface.state.payload` | 期望 | 结果 |
|---|---|---|---|---|---|
| 1 | 无令牌（真实控制台） | `ROOT` | 无后端口（root 上下文） | ROOT | **PASS** |
| 2 | `--surface-origin human:gui` | `ROOT (GUI)` | 无后端口（root 上下文） | ROOT(GUI) | **PASS** |
| 3 | `--surface-parent x`（空格） | `SPAWNED` | `surface_mode=spawned, origin=machine` | SPAWNED | **PASS** |
| 4 | `--surface-parent x` + `human:gui` | `SPAWNED` | `spawned/machine` | SPAWNED（父胜） | **PASS** |
| 5 | 管道 stdin（非控制台） | `SPAWNED` | 无后端口 | SPAWNED | **PASS** |
| 6 | `--surface-origin machine:tool` | `SPAWNED` | 无后端口 | SPAWNED | **PASS** |
| 3b（自测） | `--surface-parent=x`（等号形） | `SPAWNED` | `spawned/machine` | （历史坑）现亦 SPAWNED | **坑已修** |
- 说明：`root`/`root_gui` 属 root 上下文（`parent_id=None`）→ 后端口按设计不 bind，故行 1/2/5/6 无 `surface.state`，以屏标为判据；行 3/4/6 的 origin 只在有后端口时可见。
- 证据：`evidence/S4_origin_matrix.json`、`S4_row*.txt`、`S4_row5_piped_stdin.{json,txt}`、`S4_stdout.txt`。

### 8.5 S5 P1.9 GUI 一键拉起 = **PASS**
- `window.api.eurekaTui.getInfo()` available；`previewSpawn()` → `surfaceOrigin="human:gui"`、`args=["--surface-origin","human:gui","--bridge","http://127.0.0.1:8770"]`。
- `spawn()` → pid `7184`；**存活 ≥5s（10/10 采样 alive）**；cmdline = `eureka-tui.exe --surface-origin human:gui --bridge http://127.0.0.1:8770`（含 origin+bridge，**不含** `--surface-parent`）。
- 后端口：无 LISTEN（`root_gui` 为 root 上下文，按设计不 bind）→ `surface_mode=root_gui` 不可经后端口读，记 **N/A(by design)**；模式由 S4 行 2 的屏标 `ROOT (GUI)` + cmdline 佐证。
- 清理：`kill({pid:7184})` → `killed:[7184]`，`alive_after_kill=false`（按子进程 pid 精确）。
- 负向（spawned 无裁决）：本行是 root_gui，不适用；按键级不可注入 → `UNDECIDABLE`（结构性：spawned 才清 pending/无裁决键）。
- UI 文案：源码 `LaunchTuiButton.tsx:38 ORIGIN_NOTE='人类起源 · 可裁决（GUI 拉起）'`；构建 chunk `index-*.js` 命中 2 处。
- 证据：`evidence/S5_spawn_gui.json`、`S5_stdout.txt`。

### 8.6 S6 P1.7 复验 = **PASS**
- 先起 TUI（spawned 后端口 `127.0.0.1:11658`）→ 桥建父 `ses_utrvc6qwkrczimbe3qtsdcmm` + 核建子 `ses_spkvxv3sujewkcu7hwilpxno`（title `f42-tree-child`，parentID=父）。
- `surface.observe` → `payload.cluster=2`；屏含 `f42-tree-child`；`/help` 无 tree/cluster/edit/write/delete。
- 证据：`evidence/R4_tree.json`（本轮覆写）、`S6_stdout.txt`。

### 8.7 缺陷 / 诚实边界（第四轮）
- **S3 仍失败（非 E1）**：E1（app 路径）已修；剩余 = OS handler 不携带实例 userData/env → 不加入运行中的 dev-11；另 `cmd start` 观察挂起（无新 main）。归属 cherry P1.8。
- 本轮未 `--stop`（避免连带桥）；装置保留运行。未改产品源码；未写 `public/**`/`.eureka/**`/cherry 源码/其他 modules/`current-note.md`；未 git；未按名清场；无密钥。
- 副作用：S3 尝试期 `cmd start` 曾挂起；已按精确 PID 终止其 cmd（无新 electron 残留）；无 stray eureka-tui。

---

## 九、第五轮 R1b–R3（2026-11-26：只重启 dev → 注册表带 user-data-dir → OS 深链定稿）

### 9.1 R1b 只重启 dev（桥/核保留）
| 项 | 前 | 后 |
|---|---|---|
| dev child | 22624 | **15876** |
| vite 5184 | 9624 | **26584** |
| cdp/api 9344/23344 | 12276 | **8784** |
| 桥 8770 | 22052 | **22052**（未重启，attach 复用） |
| 核 23336 | 25976 | **25976**（未重启，reuse） |
| HSG 8779 | 13924 | **27472**（旧随 dev 树退出，新起） |
| electron main 计数 | 1 | **1** |
- 方法：`taskkill /PID 12276 /T /F`（electron 树）→ `taskkill /PID 22624 /F`（start_dev child，**不带 /T**）→ `start_dev.py --json`。三源：`status=ready` + 8770/23336/5184/9344 全 200。证据：`evidence/R1b_start.json`；方法记入 `DEVICE_STATE §八`。

### 9.2 R2 注册表复验（E1b）= **PASS**
- 实测 handler：`"...\electron.exe" "d:\...\out-offset-11\main\index.js" "--user-data-dir=d:\eureka_agent\test_reports\instances\dev-11\userData" "%1"`
- 判定：`has_app_path=true`、`has_user_data_dir=true`、`points_dev11_instance=true`。证据：`evidence/R2_registry.json`。

### 9.3 R3 OS 深链（P1.8/FC7 段1，最终）= **PASS（OS ShellExecute）**
- 新锚点 `modules/模块16_TUI终端面/src/ui/command.rs`（fresh `pre anchor=false`）。
- **真实 OS 关联（ShellExecute）**：`os.startfile("eurekaagent://reveal?...command.rs...")` → dev-11 renderer 收到 `protocol-data`（n=1，url/params 正确），DOM `command.rs` 出现（anchor true、`.monaco-editor`=1）；**无滞留新 electron main**，`electron main 计数=1`。→ 段1+2+3+4 全 PASS。
- **显式 handler 命令 sanity**：`electron "<app>" "--user-data-dir=<dev-11>" "<url>"` → dev-11 同样收到（n=1、anchor true、exit 0）。
- **`cmd /c start` 变体**：plain 与 `%%` 转义均 **0 帧且 cmd 挂起**（`cmd_alive_at_end=true`）→ 属**调用/`cmd start` 侧**问题，不是产品失败；本环境改用 ShellExecute（`os.startfile` / `Start-Process`）作为 OS 触发即可。
- 证据：`evidence/R3_os_shellexecute.json`（B=os.startfile PASS）、`R3_os_deeplink.json`（cmd start FAIL）、`R3_cmd_escape.json`（plain/escaped 皆 FAIL）、`R3_stdout.txt`、`R3_shellexecute_stdout.txt`、`R3_cmd_escape_stdout.txt`。

### 9.4 f42_p18 定稿
- **段1 可填实（PASS）**，前提 = 注册表含 `--user-data-dir=<运行实例 userData>` 且触发走 **ShellExecute**（不是 `cmd /c start`）。
- 可执行步骤：①确认 handler 含 app 路径 + `--user-data-dir=<dev-11 userData>`；②新锚点文件；③renderer 装 `protocol-data` 探针；④`os.startfile(url)`（或 PowerShell `Start-Process <url>`）触发；⑤判 `n>0` + DOM 含该文件名 + `electron main 计数=1`；⑥`cmd /c start` 不作为判据（本环境挂起）。
- 诚实边界：`cmd /c start` 失败原因未完全归因（可能是 `start` 对该协议/DDE 的处理），但 **ShellExecute 是标准 OS 关联路径且 PASS**。

### 9.5 诚实边界（第五轮）
- 未改注册表（只读）；未改产品源码；未写 `public/**`/`.eureka/**`/cherry 源码/其他 modules/`current-note.md`；未 git；未按名清场；无密钥；无 stray（electron main=1、cmd 0、tui 0）。
- `cmd /c start` 挂起期间产生的 cmd 均按精确 PID 终止；未见新 electron 残留。

---

## 十、第六轮 P1.8/FC7 最终端到端（2026-11-26：TUI Ctrl-O → rundll32 → OS → GUI）

### 10.1 做法
- root TUI 经 ConPTY（无 `--surface-origin`/`--surface-parent`，标 `ROOT`），env `EUREKA_REVEAL_PATH=...\src\ui\scroll.rs`（新锚点），**不设** `EUREKA_REVEAL_OPEN=0`，`--bridge http://127.0.0.1:8770`；在 TUI 内发 **Ctrl-O**(0x0F)。
- TUI 侧 `open_via_os` = `rundll32 url.dll,FileProtocolHandler "<url>"`（fire-and-forget，`CREATE_NO_WINDOW`）→ OS ShellExecute → 运行中 dev-11（handler 带 `--user-data-dir`）→ `protocol-data` → `idePanelStore.requestJump`。
- **DOM 判据修正**：文件树列出全部文件，`document.body.innerText` 含 `scroll.rs` 会假阳性；改用**非树元素** `[title*="scroll.rs"]`（编辑器标签头，`title=.../scroll.rs`）计数，并用 fixture 先跳 `modal.rs` 使 `scrollTab=0`。

### 10.2 逐环（PASS）
| 环 | 判据 | 实测 |
|---|---|---|
| 1 frame | `protocol-data` +1 且 url 含 `scroll.rs` | n=1；url `...path=D:%5C...%5Cscroll.rs...` |
| 2 editor | 非树 `scrollTab` pre=0 → post=1（editor 切到 scroll.rs） | `pre {scrollTab:0,modalTab:1}` → `post {scrollTab:1,modalTab:0}` |
| 3 no lingering | 无滞留 `rundll32`/`cmd`；electron main=1 | helpers=[]；main=1 |
| 4 TUI | trigger 后仍存活；Ctrl-C 正常退出 | alive=true；exit=0 |
- **四值：PASS**。证据：`evidence/P18_final.json`、`P18_final_open.txt`、`P18_final_stdout.txt`。

### 10.3 反向对照（E6）PASS
- 第二实例 `EUREKA_REVEAL_OPEN=0` + Ctrl-O → `protocol-data` **0 帧**，标签不变（scrollTab=1 保持）→ 抑制开关有效。证据同上 run 的 `reverse` 段 / `P18_final_suppress.txt`。

### 10.4 过程留痕（方法学）
- 第 1/2/3 次尝试 ring2 失败原因是**锚点方法**：用 `innerText` 命中文件树（全文件可见）→ 假阳性；`.view-lines` innerText 在面板隐藏时为 `""`。最终改用非树 `[title*=file]` + fixture，PASS。失败样本保留：`P18_e2e.json`、`P18_e2e2.json`、`P18_e2e3.json`。

### 10.5 诚实边界
- 端到端为**真机**：ConPTY 真控制台 TUI + rundll32 ShellExecute + 运行中 GUI；非 mock。
- `reveal_selected` 无行范围（line/lineEnd 缺省 → line 1），故断言不含具体行高亮；`.ide-reveal-line` 计数仅作辅助。
- 装置保留运行；未改产品源码/注册表；未写 `public/**`/`.eureka/**`/cherry/其他 modules/`current-note.md`；未 git；无密钥；无 stray（main=1/cmd=0/tui=0/rundll32=0）。

---

## 十一、第七轮 V1–V3（P1.1 工具帧 / P1.3 粘贴·IME / P1.2 长历史·滚动·resize）

### 11.1 V1（P1.1/FC1）工具帧 = **PASS**
- ConPTY root TUI 内真实键入提示词 `Call the bash tool with command: echo f42tool . Then tell me the output.` → agent 真实调用 `bash`。
- 桥侧：`tool.call`（`name=bash, arguments={"command":"echo f42tool"}`）+ `tool.result`（`exit_code=0, stdout="f42tool\r\n"`）；session `ses_unowmyxqh6oyl4r2bwiyjln2`；`GET /api/session/<sid>/message` 200、len 1047、含 tool。
- TUI 屏：出现 `[tool]bash`（`screen_has_tool=true`）；`cluster:1`（会话入树）。
- thinking/reasoning 帧：**0**（deepseek-flash 本次未发 reasoning 帧；无帧可渲染，不判红）。
- 证据：`evidence/V1_tool.{json,txt}`、`V1_stdout.txt`。

### 11.2 V2（P1.3/FC2）粘贴 / IME = **FAIL（paste）/ BLOCKED(platform)（IME 组合态）**
- **多行粘贴**：raw 注入 `第一行\n第二行` → 首行被 Enter 语义**提交**（进入 transcript），次行留 composer；**未作为一条多行输入**。
- **bracketed paste**：注入 `\x1b[200~第一行\n第二行\x1b[201~` → 控制序列未被识别为 Paste，`第二行` **丢失**。
- **代码依据**：`src/ui/layout.rs` run_loop 只处理 `Event::Key`（`_ => {}`），**未 EnableBracketedPaste**、**未处理 `Event::Paste`**；`app.on_paste` 仅有测试调用。→ 粘贴链路未接线。
- **IME**：ConPTY 只能送最终字符流，无法驱动组合/预编辑态 → `BLOCKED(platform)`（CJK 最终字符可用已由 B2 证）。
- 最小复现：ConPTY root TUI 内发 `\x1b[200~第一行\n第二行\x1b[201~` + Enter → 第二行不出现。归属 P1.3。
- 证据：`evidence/V2_paste.{json,_raw_multiline.txt,_bracketed.txt}`、`V2_stdout.txt`。

### 11.3 V3（P1.2/FC1）长历史 / 滚动 / follow / resize = **PASS（1 子项 UNDECIDABLE）**
- 外部真实 prompt 令输出 60 行（`L1..L60` + `你好世界`）；屏上可核实 distinct `L<i>` **33 个**（窗口/虚拟滚动只显部分），CJK 正确。
- 滚动：`PageUp`→`MANUAL`、`Home`→`MANUAL`、`End`→`FOLLOW`（有界、无崩溃）。
- follow：初始 `FOLLOW` 贴底（tail 见 `L52..L60`）；`PageUp` 后 `MANUAL`，`End` 回 `FOLLOW`。
- resize：`set_size(140,40)` 与 `(60,20)` 后屏仍含状态栏、`你好世界` **无 U+FFFD**（无错位/乱码）。
- **UNDECIDABLE 子项**：manual 态下追加新内容（第二 prompt `M1..M20`）在本窗未见 `M` 输出（模型延迟/窗口不足）→ "新内容到达时 manual 不自动跳"未直接观测（`mode_after_new_content_manual` 仍 `MANUAL`，但新内容未确认到达）。
- 证据：`evidence/V3_scroll.{json,txt}`、`V3_scroll_rejudge.json`、`V3_stdout.txt`。

### 11.4 缺陷 / 诚实边界
- **V2 paste 未接线（P1.3）**：见 11.2，最小复现已给。
- `status lines=N` 的数字在 diff 重绘下可能被拆（不可靠）；长历史判据改用**已渲染行 token**（`L<i>` 计数）。
- IME 组合态为平台限制（`BLOCKED`），未伪造。
- 装置保留运行；未改产品源码；未写 `public/**`/`.eureka/**`/cherry/其他 modules/`current-note.md`；未 git；未按名清场；无密钥；无 stray。






