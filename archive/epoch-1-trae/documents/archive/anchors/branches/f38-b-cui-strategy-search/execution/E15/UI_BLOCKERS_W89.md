# E15 · UI_BLOCKERS_W89 — W88b 三条 UI 阻塞诊断 / 修复 / 重跑

> **角色**：中层 W89（`模块0` + `模块14` 写面；共享核/桥只读、不重启）。
> **逐节点召回**：`G0-zero-mask-meta-discipline-ritual`（lelouch）＋ `M4-ringofamphoreus`（翁法罗斯之环）＋ `cross-branch-coordination`（TSL/石心十人）。
> **判定口径**：四值 `PASS / FAIL / BLOCKED / UNDECIDABLE`；**不宣称闭合**。
> **证据根**：`test_reports/f38/f38b_w89_ui/20261202T045240Z/`
> **实例**：offset 230 · `EUREKA_ISOLATION=full` · private kernel 23566 / bridge 9000 / HSG 9009 · vite 5403 / cdp 9563 / api 23563(+23564)。共享 23336 / 8770 / 8779 全程 DOWN 且**未触碰**；共享 `madoka_state` 未改（rev 221）。
> **时间**：2026-12-02 12:52–13:22（+08:00）。

---

## §1 三条诊断（file:line / 配置项）

### 1.1 `model_network_error`（http_status=null，~2027ms）= 环境（死系统代理）

**根因链（已实证分解）**：

| 事实 | 证据 / 位置 |
|---|---|
| 私有核 model_runner 用 `urllib.request.urlopen` 调 provider | `modules/模块i_EurekaProkaryon/session/model_runner.py:554`、`:423`（endpoint）、`:468-476`（请求） |
| 网络类失败映射为 `model_network_error`、`http_status=None` | `model_runner.py:587`（URLError）、`:594`（OSError）；与本轮 W88b `http_status=null latency_ms≈2027` 逐值吻合 |
| provider 契约完整且模型合法 | `modules/模块i_EurekaProkaryon/contracts/provider_contract.json`：`Cherry-deepseek` base_url=`https://api.deepseek.com/v1`，models `deepseek-v4-flash→deepseek-flash`；`shard_worker.py:40` 默认 ref `Cherry-deepseek/deepseek-v4-flash` |
| **真正的故障**：本机 Windows 注册表系统代理 `http://127.0.0.1:7890`（Clash/V2Ray 类）已配置但**未运行** | `proxy_probe.out.txt`：`getproxies()` = `{http/https/ftp: 127.0.0.1:7890}`，`getproxies_environment()` = `{}`（即来自注册表）；`urllib` HTTPS POST → `URLError [WinError 10061]` **2082ms**；改用空 `ProxyHandler` → **401 117ms** |
| 直连侧全通，证明网络与密钥本身可用 | `net_probe2.out.txt`：`http.client` 401/146ms、raW IP 401/177ms、`curl.exe` 401/162ms；`provider_live_probe.out.txt`：真实 key 调 `deepseek-flash` → **200**（738ms），模型 ID 合法 |
| env 级修复可行 | `NO_PROXY=* / no_proxy=*` → urllib 401（可达）；空 `HTTPS_PROXY` 无效（仍回注册表） |

**归因**：**环境配置**（死系统代理），非产品缺陷、非 provider 配置缺失。
**关键推论**：W88b 的写目标 `sandbox/w88b/probe.txt` 即便网络恢复也会被**内核 eureka 写白名单**拒绝（见 §1.3 附注），本轮改用合法路径。

### 1.2 undo `503 madoka_inactive`（UI 显示开关“=1”）= 环境（同一死系统代理导致的 UI↔桥漂移）＋ W88b 锚点误读

| 事实 | 证据 / 位置 |
|---|---|
| `data-madoka-switch` 是**存在性锚点**（选择器计数），**不是**启闭状态 | `raw_cdp.py`（W88b）`q('[data-madoka-switch]').length`；`MadokaSwitch.tsx:59-61`：状态在 `data-madoka-state`（chatbox\|eureka） |
| undo 判据读模块3 单一状态源 | `u0_madoka_gate.py:45-47` → `madoka_state.is_enabled()`；`madoka_state.py:266-267` |
| UI 真实点击后：渲染层 `settings.madokaEnabled=true`、`data-madoka-state=eureka` | `ui_probe2.json`：before=chatbox → after=eureka（8.9s，`#/agents`） |
| **但桥仍 chatbox rev1**（漂移实证） | 点击前后 `GET :9000/api/madoka/state` = `enabled=false, revision=1`；`madoka_state.json`（isolated）仍 chatbox |
| 漂移原因：主进程同步 UE→桥的 fetch 失败 | `useMadokaMode.ts:94-105`（`syncMadokaEnabled`→`window.api.eurekaSetMadokaEnabled`）；`app.2026-12-02.log` 13:09:07：`Error ... 'eureka:set-madoka-enabled': ... fetch failed`；同日志有 `net::ERR_PROXY_CONNECTION_FAILED` |
| undo 在 chatbox 返回 503 是**正确**行为 | `u0_http_bridge.py:7650-7663`（`_madoka_gate.is_madoka_enabled()` false → 503 `madoka_inactive`，capability=`ursl-undo`） |

**归因**：**环境**（死系统代理使 Electron 主进程无法同步 madoka 到桥 → 漂移 → 503）；W88b 把“锚点计数=1”当成“开关=开”，属锚点误读（真状态为 chatbox）。
**反证**：以 UI 通道令牌直接 `POST :9000/api/madoka/state {enabled:true}`（`u0_http_bridge.py:7406-7454`，`X-Eureka-Mode-Token`）→ 桥 rev2 eureka；同一 undo 立即 **200**（非 503）。说明门控逻辑正确，故障在同步传输。

### 1.3 检查点面板不可达 = UI 会话/消息可见性（非 404 / 权限 / feature flag）

| 事实 | 证据 / 位置 |
|---|---|
| “检查点面板”= 每条消息 menubar 的“撤销到检查点…”菜单 + 弹窗；无独立检查点面板 | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx:574-577`（菜单项）、`:978-987`（`data-eureka-undo-dialog="checkpoint"`）；module8 / module12 grep 无 checkpoint 组件 |
| 可达性前置：本实例 `runtime.bridgeBaseURL` 非空（否则父菜单 disabled） | `MessageMenubar.tsx:331-332`、`:554`；本轮 `ui_probe2.json` `bridgeBaseURL=http://127.0.0.1:9000` |
| 面板活在**消息** menubar 内 → 无消息则永不渲染 | `MessageMenubar` 由消息列表逐条渲染；`ui_wait.json` 中失败回合后仍出现 `.menubar`（因有用户消息） |
| W88b 失败根因：会话经桥 API 直建，未进入 Cherry UI 的消息面 → 首页无会话/消息 → menubar 不存在 | W88b `cdp_page.json` 首页 excerpt 无会话；本轮用真实 UI「添加会话」后出现「未命名」会话与消息 |
| 本轮实证可达 | `ui_open_undo_menu.json`：打开 menubar 下拉 → 「撤销」子菜单 → `data-eureka-undo-scope="checkpoint"` **可见** → 点击 → `data-eureka-undo-dialog="checkpoint"` **present & visible**（标题“撤销到检查点 / 检查点序号 (seq) / 检查点根 (root)”）；截图 `gui_checkpoint_dialog.png` |

**归因**：**UI 会话/消息可见性**（W88b 无 UI 内消息），非端点缺失/权限/开关。
**附注（重要）**：内核 eureka 写白名单仅 `sandbox/undo_turn_e2e/`（`modules/模块i_EurekaProkaryon/session/builtin_tools.py:500-503`，`:885-888` 拒绝其它前缀）。W88b 用的 `sandbox/w88b/...` 与初次重跑用的 `sandbox/w89/...` 都会得 `path_not_allowed`；合法写目标须落 `sandbox/undo_turn_e2e/`。

---

## §2 修复 / 补丁

### 2.1 已就地（私有栈启动 env 注入，无产品代码改动）

在私有栈 boot 环境注入（`boot2.py`，随 `start_dev.py` 子进程继承；核 worker 经 `build_prokaryon_kernel_env(dict(os.environ))` 继承）：

```
NO_PROXY=*          # 绕过失效的注册表代理（Python urllib）
no_proxy=*
EUREKA_MADOKA_STATE_PATH=<evidence>/madoka_state.json   # 每实例 madoka 状态，隔离共享
EUREKA_MADOKA_AUDIT_PATH=<evidence>/madoka_state_events.jsonl
```

效果：**内核/桥 Python 侧 model 调用恢复正常**（真实回合 `session.terminal cause=run_completed`）；共享 madoka 状态零改动。

### 2.2 跨支线补丁方案（**本支线未实施**；Electron 主进程仍走死代理）

**现象**：`app.2026-12-02.log` 有 `net::ERR_PROXY_CONNECTION_FAILED`；`GlobalEventStream` 每秒 `global event stream connect failed: fetch failed`（`GlobalEventStream.ts:235` 对 `${bridgeBaseUrl}/api/event` 的 `fetch`）；`eureka:set-madoka-enabled` 亦 `fetch failed`。Windows 上 Chromium/Electron 的 `fetch` 走**系统代理**，不读 `NO_PROXY`，因此即便 env 已修，UI 主进程仍无法连本机桥 9000。

**最小补丁（二选一，归属 Cherry/模块8 或启动器 owner）**：

1. **Cherry 主进程（推荐、最小）**：在 `cherry-studio-v1.9/src/main/index.ts` 最早处、`app` ready 前：
   ```ts
   if (process.env.EUREKA_DISABLE_SYSTEM_PROXY === '1') {
     app.commandLine.appendSwitch('no-proxy-server')
   }
   ```
   由 `start_dev`/boot 设 `EUREKA_DISABLE_SYSTEM_PROXY=1`（仅私有栈）。
2. **启动器透传**：`start_dev.py` dev spawn `[NODE, electron_vite, 'dev']`（约 `:4635-4640`）在 env 门控下追加 `['--', '--no-proxy-server']`，由 electron-vite 透传给 Electron。

**另可选（环境侧、非本支线）**：启动 127.0.0.1:7890 代理，或将该地址加入系统代理 bypass（含 `<local>`/127.0.0.1）。这属人类环境裁决，本支线不擅改。

---

## §3 重跑四值（真实写回合）

驱动方式：私有栈已起；因 Electron 主进程受死代理阻断（§2.2），写回合走**产品数据路径**直连（bridge → kernel → producer），UI 侧用 CDP 验 madoka 状态与检查点面板可达性。

| # | 项 | 结果 | 证据 |
|---|---|---|---|
| ① | 写成功 | **PASS** | `sandbox/undo_turn_e2e/f38_w89_b/probe.txt` = `W89_BRIDGE2_131701`；`probe2.txt` = `W89_BRIDGE2B_131820`；`tool.call/tool.result` 成功；terminal `cause=run_completed reason=completed error_code=null` |
| ② | 检查点产生且 UI 可见 | **产生 PASS / UI 面板可达 PASS**（“UI 列出检查点”= N/A，面板为手动 seq/root 输入） | 实例 producer `checkpoints.jsonl`：seq1 `turn:...:1`（root `644fbf…`，26B）、seq2 `turn:...:2`；`ui_open_undo_menu.json` 打开 `data-eureka-undo-dialog="checkpoint"` |
| ③ | 回滚可执行且前端一致 | **UNDECIDABLE / PARTIAL** | undo **200**（不再 503）；单回合 → `blocked no_previous_turn`；双回合 → `blocked no_safe_checkpoint`（候选 seq1 `coverage=partial` 且已 covered `probe2.txt`）。**未达成 applied rollback**；前端 receipt 提交未点击（仅验面板可达） |
| ④ | 无错误弹窗/崩溃 | **PASS（内核路径）** | 页面在线、无 dialog 崩溃；内核 terminal 无错。UI 主进程 proxy 错误属环境（§2.2），非崩溃 |
| — | 回合起点 | **PASS** | `turn_start_count=1`，`decision_rule=turn_start`，`pre_exec=true`，`durable_seq=1`，`message_id=msg_rcenfblrvw5c7edahezhgldx` |

> 说明：② 的“UI 可见”按面板可达验；Cherry 的检查点 UI 是**手动输入 seq/root** 的弹窗，不存在“检查点列表”，故“UI 列出检查点”不适用。

---

## §4 残留（诚实三值）

- **BLOCKED（环境）**：Electron 主进程真实 UI 全链路（发消息→桥→核）受**死系统代理**阻断（`ERR_PROXY_CONNECTION_FAILED`）。本支线不重启/不改共享面、不擅改系统代理 ⇒ 真实 UI 写回合未跑通；需 §2.2 跨支线补丁或恢复代理。
- **UNDECIDABLE（产品残余）**：undo applied rollback。端点已可执行（200），但编译器在“单回合/双回合 partial coverage”下给出 `no_previous_turn` / `no_safe_checkpoint`。**未达 applied**，且前端 receipt/blocked 锚点未通过 UI 提交触发。归属 CUI/URSL owner（模块14/模块3）。
- **观察项**：内核 eureka 写白名单仅 `sandbox/undo_turn_e2e/`；W88b 及任何 UI prompt 若指定其它 sandbox 子路径将被 `path_not_allowed` 拒绝（设计如此，非缺陷，但易致“写不成功”误判）。
- **未触碰**：共享核 23336 / 桥 8770 / HSG 8779（DOWN，未重启）；共享 `madoka_state` rev221（未改）；不杀非自身 PID。
- **不宣称**：技术全绿 / 阶段闭合 / 产品可用。

---

## §5 反死锁记录（每步 elapsed，Popen+poll / 有界，无 run/wait/communicate 超时阻塞）

| 步 | 结果 | elapsed(s) | 说明 |
|---|---|---|---|
| boot2 spawn/poll | ready | 0→58.03 | 硬墙 240s，Popen+poll 2s，每轮落 progress |
| provider/proxy 诊断 | done | 各 <3 | `http.client`/`curl`/urllib 对照，均带 timeout |
| ui_probe2（真实点击启用） | eureka | 8.9 | 有界 70s；`#/agents` |
| ui_send（真实 UI 输入+Enter） | sent | <5（回合后续失败） | 有界 |
| ui_wait_file | 100.1（无文件） | 有界 100s；暴露 Electron proxy 失败 |
| turn_bridge（首次，错路径） | denied | 23.22 | eureka 白名单拒绝 `sandbox/w89/` |
| turn_bridge（正确路径） | write+ckpt | 7.65 | terminal completed |
| turn2_undo | write + undo 200 | ~8 | 第二回合 + undo 编译器 |
| ui_open_undo_menu | dialog | <5 | 面板可达 |
| stop2 | stopped | 14.0 | 硬墙 60s；7 口全 FREE |

无无界等待 / 无 kill 超时；所有装置 spawn 无窗、stdout/stderr 落文件。
