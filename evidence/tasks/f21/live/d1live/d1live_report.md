# F21 D1 修复 · 活体复验报告（d1live）—— 新 spawn 浅隔离实例上验证终端帧 session_id 双层回退

> 执行：F21 收口批 D1 修复活体复验 subagent · 2026-10-06 23:57 – 2026-10-07 00:21 · 方法 = popper-sword-coding（六步骨架 + 三硬约束 + I7 器械自检 + I8 红先证两跑 + 三值判定 + 零残留）
> 被测：`cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts:172`（现版 = `asString(data.sessionID) || asString(event.sessionID)`，D1 修复）+ 模块8 终端分组呈现
> 载体：新 spawn 浅隔离实例 **dev-100**（pid 28840；vite 5273 / cdp 9433 / api 23433 / kernel 4196；桥共享 8770）——其 main 经 `electron-vite dev` 从**当前源码**重建（`out-offset-100/main/index.js`，构建于 23:59:37），含 D1 修复
> 边界纪律：baseline 只观测 + UI 触发 spawn（任务授权）；未重启/清场/杀 baseline、未杀并行分支进程、未触 offset=0、未动 23333、未 reload/导航 baseline 页面；spawn 预算 1/2 次（未需重试）；零产品码改动；零 public/** 触碰

---

## 〇、结论一句话

**D1 修复在真实运行路径上生效：终端帧 session_id 双层回退后，新实例终端分组 `data-session-id` 全部非空且与会话核侧 id（`ses_*`）逐位对上，跨会话隔离成立（3 个不同且非空分组，不再全挤在 `""`），agent 标签非空且非「未命名」（值形态 = 会话名 / 核标题名，见 §六 nuance），I8 红先证 3+1 条全 raised，零残留与 baseline 未受扰均成立 ⇒ 判「已闭合」。**

---

## 一、三值判定总表

| # | 判据（案） | 三值 | 关键证据 |
|---|---|---|---|
| I7 | 器械自检（新实例）：面板 present + 锚点命中 >0 + timeOrigin 全程不变 + 构建内修复特征 | **已闭合（成立）** | k1b：`panel_present=true`、`ide-panel-terminal-tabs` hits=1、term present=true；timeOrigin `1791302384665.3` 自 00:00:37 至 00:20:45 逐脚本复核不变；`out-offset-100/main/index.js` `has_fixed_form=true`/`has_old_form=false`（sha256 `3448d47a…`，mtime 23:59:37） |
| I7b | 器械自检（baseline 前置）：五口 LISTEN + owner + 页面只读读数 | **已闭合（成立）** | preflight：5173→21176 / 9333→22620 / 4096→17564 / 8770→22276 / 23334→22620；核 `/api/health` ok；页面 `#/agents`、spawn 钮命中=1 |
| GREEN-A | S1 会话 tab 所在分组 `data-session-id` 非空且 == 核侧该会话 id | **已闭合（绿）** | 组 session=`ses_eee0a5ac4ffeIxSyaqV1Vual24` == agents.db `agent_session_id`（cherry `session_1791302667214_snikpmpxj`）；该核会话消息含 marker（needle_hits=2；tools bash completed） |
| GREEN-A2 | S2 同型 | **已闭合（绿）** | 组 session=`ses_eee089a8cffeSwjeYusa5Pi1XM` == `session_1791302781837_qensfaiqx` 映射；needle_hits=2 |
| GREEN-B | **跨会话隔离**：不同且非空 session_id 分组 ≥2 | **已闭合（绿）** | 终态快照：`groupsCount=3`、`tabsCount=5`、distinct non-empty = **3**（S1/S2/S3 三核 id 全非空互异）；S1/S2 各含 2 tab（两次独立 bash 调用同组不混） |
| GREEN-C | xterm 开始帧 agent 标签非空、非「未命名」（= 会话名或 agent 名） | **已闭合（绿·附值形态登记）** | raw 帧直捕：S3 agent=`F21D1L-C-000843`（= 本地会话名）；S1 agent=`执行 python 打印 F21D1L-A 字符串命令`（核标题/镜像行名）；S2 agent=`New session - 2026-10-06T16:06:28.467Z`（核默认标题/镜像行名）。均非空、均非「未命名」；值形态差异归因见 §六 |
| GREEN-D | stdout 正文在 xterm buffer 可见 | **已闭合（绿）** | 三会话 xterm 均含各自 marker 正文 + `[exit 0]`（diag6 行级原文） |
| I8 | 红先证（反事实两跑制） | **齐（4/4 raised）** | 见 §七（D1 案 3 条 + spawn 勾选案 1 条，全部 AssertionError 且 ok=true） |
| P1 | 修复前形态对照（静态手段评估 + 替换证据） | **登记（手段失效→替换成立）** | 见 §八：baseline `out/main/index.js` 已被重建（含修复），静态对照手段失效；替换 = 进程同一性 + rverifyB 活体前态记录 + 单测 RED |
| R1 | 受控关闭 + 零残留 | **已闭合（绿）** | 仅杀自拉起树 pid 28840；四口 1.3s 全空；residue：ports empty / procs `[]` / out-offset-100 与 .vite-offset-100 移除 / runtime_ports_dev-100.json 移除 / 实例根移除 / spawn pid 已死 |
| R2 | baseline 连坐（五口 owner 恒定） | **已闭合（绿）** | 8 采样点（preflight×2 + k1×3 + k4×3）全 alive、owner 集合恒定、anomalies=[]；baseline 页面外部 reload 已单列登记（§九 E1，非我方） |

---

## 二、I7 器械自检（逐项与来源）

| 类 | 断言 | 实测 | 来源 |
|---|---|---|---|
| 进程类（baseline） | 五口 LISTEN + owner（IPv4/IPv6 全 owner 去重） | 5173:21176 · 9333:22620 · 4096:17564 · 8770:22276 · 23334:22620（全程恒定） | `d1l_preflight.json`、`d1l_k1.py` 内 3 采样、`d1l_k4.json` 3 采样 |
| 进程类（新实例） | 四口（vite/cdp/api/kernel）随 N 偏移并全 LISTEN | 5273 / 9433 / 23433 / 4196（kill 前四口 up→down 直证） | `d1l_spawn.json`（预览谱 + toast）、`d1l_k4.json` shutdown |
| reload 类（新实例） | 观测全程 `performance.timeOrigin` 不变 | 恒 `1791302384665.3`（k1b 00:00:37 → final 00:20:45，k2/k3/k3b/k3c 逐脚本复核 `reload=false`） | `d1l_k1b.json`、`d1l_k3.json i7`、`d1l_final_snapshot.json` |
| DOM 类 | 目标锚点 `querySelector` 命中 >0 | `ide-panel` present=true、`ide-panel-terminal-tabs` hits=1、`ide-panel-terminal` present=true、tab/tab-select 命中（多次） | `d1l_k1b.json i7`、`d1l_k3.json i7` |
| 注入类 | 注入内容在核侧可检索 | S1/S2/S3 marker 各 needle_hits=2（user+assistant；msg_count=3；bash completed） | `d1l_k3.json kernel_check`、`d1l_k3b.json` |
| 遮挡类 | 面板顶层命中归属面板（防 z-index 假绿） | `panel_top_inside=true` | `d1l_k1b.json i7.panel_top_inside` |
| 构建特征 | 新实例 bundle 含 D1 修复形态 | `asString(data$1.sessionID) || asString(event.sessionID)` 命中；旧单读形态缺席 | `d1l_k1b.json new_bundle` |
| trust | 注入事件真实（isTrusted） | S1 键入批 `trust_n=14`（keydown/input）；baseline spawn 点击 trust=2 | `d1l_k2.json`、`d1l_spawn.json trust_events` |

> 器械自检结论：全部成立 ⇒ 本批结论不得判「不可判定」的理由项不存在。

---

## 三、spawn 记录（UI 路径 ×1）

| 项 | 值 | 证据 |
|---|---|---|
| 入口 | baseline `#/agents` 页「多开」钮（`data-eureka=spawn-instance-button`，elementFromPoint 命中 SVG 子元素） | `d1l_spawn.json pre_click_gate` |
| 弹层 | `spawn-carry-seed` 命中；勾选框 **默认勾选（checked=true，未触碰）**；预览 `dev-100：vite 5273 / cdp 9433 / api 23433 / kernel 4196；桥共享 8770` | `d1l_spawn.json popover`、`d1l_popover.png` |
| confirm→toast | `已拉起 dev-100（pid 28840），日志 d:\eureka_agent\test_reports\start_dev_dev-100.log` | `d1l_toast.json` |
| 端口就绪 | vite+cdp UP（confirm+15.4s）；实例日志里程碑「渲染层可交互」见 | `d1l_spawn.json ports_up/milestone` |
| 延后连接 | 先等日志里程碑 + 20s settle 再连 CDP（规避 r4seed E3 冷启动干扰） | `d1l_k1.py` 流程 |
| seed 效果 | 新实例 store `providers=61`（含带 key provider）；apiServer actualPort=23433 | `d1l_spawn.json new_store` |
| fresh-DB 引导 | 新实例无 eureka agent → 点产品「Eureka Agent」快启钮（EurekaQuickStartButton）→ 创建 `agent_1791302596434_t1v9tc8sm`（model `deepseek:deepseek-v4-flash`）→ 面板打开 | `d1l_k1b.json`、`d1l_spawn.json`（k1 首次探测时锚点未就绪的登记） |
| 预算 | spawn 1 次（≤2 授权内）；无需重试 | — |

---

## 四、D1 正向判据细节（GREEN 原文）

1. **会话/核映射（闭环）**：新实例 `userData/Data/agents.db`（`instances/dev-100/`）：

   | 案 | cherry id | core id（= 分组 data-session-id） | 名称 |
   |---|---|---|---|
   | S1 | `session_1791302667214_snikpmpxj` | `ses_eee0a5ac4ffeIxSyaqV1Vual24` | F21D1L-A-000425 |
   | S2 | `session_1791302781837_qensfaiqx` | `ses_eee089a8cffeSwjeYusa5Pi1XM` | F21D1L-B-000621 |
   | S3 | `session_1791302924023_aikxe1vzj` | `ses_eee067076ffePUmwaT7zV4ls9b` | F21D1L-C-000843 |

2. **分组归属（DOM 二次探针按 tab key → 组）**：
   - S1 tab key `ses_eee0a5ac4ffeIxSyaqV1Vual24::call_00_yP1lwBD3u3sp9kKZcBWz0877` → 组 session = `ses_eee0a5ac4ffeIxSyaqV1Vual24`（非空，且 == 上表 core 值）
   - S2 tab key `…::call_00_EvvhY8Xd363UNvCN1fpZ3851` → 组 session = `ses_eee089a8cffeSwjeYusa5Pi1XM`
   - S3 tab key `…::call_00_gEVrBgK628XSZJsfVkFq8137` → 组 session = `ses_eee067076ffePUmwaT7zV4ls9b`

3. **raw 帧直捕（ground truth，tap `window.api.idePanel.onTerminalEvent`）**：S3 三帧原文（start/chunk/exit）——
   `{"session_id": "ses_eee067076ffePUmwaT7zV4ls9b", "agent": "F21D1L-C-000843", "command": "python -c \"print('F21D1L-C-'+'A'*30)\"", "invocation_id": "call_00_gEVr…", "stream": "stdout", "ts": "…"}`（chunk 帧含 `F21D1L-C-AAAA…`，exit 帧 `exit_code: 0`）。

4. **跨会话隔离（控制变量 = 新实例内 3 会话）**：终态快照（`d1l_final_snapshot.json`，00:20:45，timeOrigin 未变）：
   `tabsCount=5`（S1×2+N S2×2+S3×1）、`groupsCount=3`、`distinct_nonempty = ["ses_eee067076ffePUmwaT7zV4ls9b","ses_eee089a8cffeSwjeYusa5Pi1XM","ses_eee0a5ac4ffeIxSyaqV1Vual24"]`（3 个）。
   ≥2 个不同且非空 session_id 分组 ✔（不再全挤 `""`）；同一会话两次独立 bash 调用 → 同组两 tab（不跨组、不混组）。观察窗内未捕获其它会话（并行分支）bash 帧（其当时无 bash 活动，`d1l_k3b.json frames_other_head=[]`），故按任务授权以「新实例内建第 2/第 3 个会话」补足控制变量。

5. **stdout 可见**：diag6 三终端行级原文（置顶读取）：
   - S1b：`F21D1L-A 字符串命令` / `F21D1L-A2-AAA…` / `AAA` / `[exit 0]`
   - S2b：`…16:06:28.467Z)` / `F21D1L-B2-AAA…` / `AAA` / `[exit 0]`
   - S3：`'+'A'*30)" (F21D1L-C-000843)` / `F21D1L-C-AAA…` / `AAA` / `[exit 0]`

---

## 五、（保留）核/桥路径事实

- 新实例 prompt 经 `resolveBridgeBaseUrl()` = env `EUREKA_BRIDGE_BASE_URL` = **共享桥 8770**（start_dev.py:288 注入；regular 模式桥钉 base）投递；事件经同一桥回流到新实例 GES（tap 源头）→ traceAggregator → 面板帧。
- 新实例自建核（kernel 4196，快启 ensureReady 时拉起）与 baseline 核（4096）**共用全局 DB**（XDG 共享为正设）；以上三会话在 4096/4196 两视图的 `/session` 列表与消息一致（共享 DB 正设），帧流经共享桥（绑定 4096）成立——本批与 D1 判据无冲突，登记为拓扑事实。

---

## 六、agent 标签值形态分析（nuance 登记，不影响 D1 判定）

- 实测三值：S3 = 本地会话名；S1 = 核自动标题（"执行 python 打印 F21D1L-A 字符串命令"）；S2 = 核默认标题（"New session - 2026-10-06T16:06:28.467Z"）。
- 归因（代码级）：`idePanelWiring.ts:37-52` `resolveAgent(sessionId)` 取 `listGateSessions()` 中 `agent_session_id === sessionId` 的**首行** `name` 并永久缓存；本实例的 **kernel-mirror**（D1 裁决 C 落地件，`EurekaAgentService.ts:3690 registerKernelMirrorSession`，镜像行 name = `info.title` = 核标题）与本地行存在**双写竞态窗口**（镜像行先登记、本地行 `agent_session_id` 后回填、竞态仲裁后仅剩本地行——终态 DB 各 id 仅 1 行，`d1l_diag5/dbcheck` 留证）——缓存若在窗口内填充即拾取镜像行核标题名。
- 判定：**修复目标达成**（旧码 session_id 恒空 → 标签恒失真/未命名；修复后标签必为「该会话」相关名称，非空、非未命名）；值=核标题形态属镜像机制既存口径，**登记为 nuance 与 craft 候选**（候选改进：resolveAgent 命中多行时优先 `source='user'` 行；或镜像行登记后触发缓存失效），不影响本批 D1 判据。

---

## 七、I8 红先证（反事实两跑制，4/4 raised）

对同一实测状态断言反事实，全部出 `AssertionError`（`d1l_k3.json i8`、`d1l_spawn.json i8`）：

```
RED-1 断言『所有分组 session_id 均为空』  → AssertionError：反事实否决：分组 session 实际含非空值
        ['ses_eee089a8cffeSwjeYusa5Pi1XM', 'ses_eee0a5ac4ffeIxSyaqV1Vual24']
RED-2 断言『分组数==1』                  → AssertionError：反事实否决：分组实际 2 组（>1）
RED-3 断言『S1 组 session_id 为空』       → AssertionError：反事实否决：S1 组 session 实际='ses_eee0a5ac4ffeIxSyaqV1Vual24'
RED-S1（spawn 侧）断言『勾选框应未勾选』   → AssertionError（实际 checked=True）
```

判据非恒真性成立：同一观测对象上 RED（期望失败）与 GREEN（通过）同时成立。另有 raw 帧层同构反证：S3 帧 `session_id` 为非空真值（若为空则该组必落 `""` 单组）。

---

## 八、修复前形态对照（静态手段评估 → 替换证据）

- **原计划静态手段（任务文给出）**：grep baseline `out/main/index.js` 证明「旧码 = 无回退」。
- **实测结果：手段失效（如实登记）**：baseline `out/main/index.js` 在本批观测窗内**被并行分支触发 watch 重建**（mtime 23:46:49 → 23:56:55），当前已含修复形态 `asString(data$1.sessionID) || asString(event.sessionID)`，旧单读形态缺席（`d1l_preflight.json baseline_bundle`）。该 bundle 不可再作「修复前静态标本」。
- **替换证据（三条）**：
  1. **进程同一性**：baseline electron PID 22620 启动于 22:18:21（`Get-Process` 读数），D1 修复源码 mtime = 23:01:36；PID 全程未变 ⇒ **运行中的 baseline 进程 = 修复前代码**（活体前态标本，未受 on-disk 重建影响）。
  2. **活体前态记录（同一运行进程）**：rverifyB 批（2026-10-06 22:22–22:50）实测——所有终端帧 `session_id=''`、分组 `data-session-id=""`、**9 tab 混组**（含并行分支 `sleep(240)`）、agent 标签 `(未命名)`（该报告 §五 D1 + 帧 `frames/r1b_g4g5_maximized_full.png`）。修复前形态下本批核心断言（全空/单组）**必红**有据。
  3. **单测级 RED（修复前代码）**：`test_reports/f21/d1fix/red_real_envelope.txt` 4 failed / 18 passed，含 `expected '' to be 'ses_main'`（即本批断言同族）。

---

## 九、环境扰动与异常登记

| # | 类型 | 内容 | 处置 |
|---|---|---|---|
| E1 | 环境（外部） | baseline 页面在 00:05:29 被外部 reload（timeOrigin 1791301847105.7 → 1791302880896.9）；直接证据：`start_dev_latest.log` vite `page reload src/services/messageStreaming/callbacks/subagentCallbacks.t…`（00:04:59/00:05:05/00:05:29），源文件 mtime 00:05:29 = 并行分支编辑。我方最后一次 baseline 交互（23:59:28）当场复核 timeOrigin 未变 | 登记（r4seed E2 同族）；我方仅 spawn 授权点击，未 reload/导航 |
| E2 | 环境 | 回合耗时波动：S1 15.1s / S2 10.2s / S3 128.3s / S1b 27.6s / S2b 187s（并行分支负载） | 登记；不影响判据（有界 300s 预算内） |
| E3 | 机制 nuance | agent 标签命中核标题/镜像行名（§六） | 登记 + craft 候选；不影响 D1 判定 |
| E4 | 器械 | xterm 可视 buffer≈5 行，开始帧换行前段滚出视野（GREEN-C 首跑按「本地名/ main」期望判红 = 器械期望值窄化，非产品红） | 已用 raw 帧直捕替代判定（`d1l_k3c.json`）；补登器械教训「标签断言须以 raw 帧为准」 |
| E5 | 器械 | k1 首探时新实例页面尚未完成渲染（`ide-panel-toggle` 命中 0）→ 脚本 abort；实例本身健康 | 以 k1b 续接（不重 spawn）：轮询 toggle ≤90s + Escape 清浮层 + 快启钮建 eureka agent |

---

## 十、受控关闭 + 零残留 + baseline 连坐（原文数字）

- 关闭：`taskkill /PID 28840 /T /F` → 四口（5273/9433/23433/4196）**1.3s 全空**（`d1l_k4.json shutdown`；未触发定向补杀）。
- 残留终扫：
  `residue.ports = {5273: null, 9433: null, 23433: null, 4196: null}`、`ports_empty=true`、`procs_with_devN=[]`、`out-offset-100`/`.vite-offset-100` 均已移除、`runtime_ports_dev-100.json` 已移除、`instances/dev-100` 已移除、`spawn_pid_alive_after_kill=false`。
  `start_dev_dev-100.log`（日志汇聚件）按 r4seed 惯例保留为证据源（非产品残留）。
- baseline 连坐：8 采样点五口全 alive、owner 集合恒定（21176/22620/17564/22276/22620）、`owner_anomalies=[]`、`baseline_survived=true`（k1×3 + k4×3 + preflight×2）。
- 边界声明：未重启/清场/杀 baseline、未杀并行分支进程、未动 23333、未触 offset=0、未改产品码/配置（spawn 勾选除外）、未碰 `public/**`；全部写入仅在 `test_reports/f21/live/d1live/`。

---

## 十一、复算命令（PowerShell，工作目录 `D:\eureka_agent`）

```powershell
# 0) 前置（baseline 五口/页面只读 + 修复锚定）
python test_reports\f21\live\d1live\d1l_preflight.py

# 1) spawn dev-100（UI 路径，勾选默认保持；预算 1 次已用）
python test_reports\f21\live\d1live\d1l_k1.py

# 2) eureka agent 引导 + 面板 + 构建特征（k1 abort 后的续接步）
python test_reports\f21\live\d1live\d1l_k1b.py

# 3) S1 会话 + 注入 + 轮询
python test_reports\f21\live\d1live\d1l_k2.py

# 4) S2 + 全断言（GREEN/RED 两跑）
python test_reports\f21\live\d1live\d1l_k3.py

# 5) S3 + raw 帧直捕；S1/S2 复注取标签精确值
python test_reports\f21\live\d1live\d1l_k3b.py
python test_reports\f21\live\d1live\d1l_k3c.py

# 6) 终态快照 + 受控关闭 + 零残留 + 连坐
python test_reports\f21\live\d1live\d1l_final_snapshot.py
python test_reports\f21\live\d1live\d1l_k4.py

# 7) 外部 reload 直接证据
Select-String -Path "d:\eureka_agent\test_reports\start_dev_latest.log" -Pattern "page reload" | Select-Object -Last 6
```

---

## 十二、证据文件索引（本目录）

`d1l_preflight.json` · `d1l_spawn.json`（spawn/I7/abort 续接点） · `d1l_toast.json` · `d1l_popover.png` · `d1l_k1b.json`（快启/面板/bundle） · `d1l_k2.json`（S1） · `d1l_k3.json`（S2 + 全断言 + RED） · `d1l_k3b.json`（S3 + raw 帧） · `d1l_k3c.json`（S1/S2 复注+标签精确值） · `d1l_final_snapshot.json`（3 组 5 tab） · `d1l_k4.json`（关闭/残留/连坐） · `d1l_diag*.json`（器械诊断链） · `d1l_panel.png` · 脚本：`d1l_lib.py` / `d1l_preflight.py` / `d1l_k1.py` / `d1l_k1b.py` / `d1l_k2.py` / `d1l_k3.py` / `d1l_k3b.py` / `d1l_k3c.py` / `d1l_k4.py` / `d1l_diag*.py` / `d1l_final_snapshot.py`。

外部证据引用：`test_reports/f21/live/rverifyB/rverifyB_report.md` §五 D1（前态活体记录）· `test_reports/f21/d1fix/`（单测 RED/GREEN/反事实/回归）· `.trae/documents/20261006_模块0_终端帧sessionID双层回退修复.md`（变更档）。

---

## 十三、待裁决 / 交接项

1. **agent 标签值形态 nuance（§六/E3）**：resolveAgent 在镜像行双写竞态窗口可能拾取核标题名（非空、非未命名，修复目标满足）。是否随 F21 收口做小增强（优先 `source='user'` 行 / 镜像登记后缓存失效）——请主线程裁量；本批不判产品红。
2. **修复前静态对照手段变更（§八）**：baseline bundle 被并行分支 watch 重建（23:46→23:56），后续复验请改用「进程同一性 + rverifyB 前态记录 + 单测 RED」组合，勿再依赖 out/main/index.js 静态标本。
3. **baseline 外部 reload（E1）**：00:05:29 由并行分支编辑 `subagentCallbacks.ts` 触发，建议并入主线程对并行分支窗口的统一登记；我方无 reload/导航行为。
4. **craft 候选（rules-8 §五通道）**：①「标签/归属类断言须以 raw IPC 帧为准（xterm 可视 buffer 会滚出换行前段）」；②「kernel-mirror 双写竞态窗口可致 resolveAgent 拾取核标题名」——建议经 spec §11.3 通道追加至族实例手册（本报告已留全证据）。
