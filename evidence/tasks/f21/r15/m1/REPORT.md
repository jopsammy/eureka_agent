# F21 R15 Lane M1 · 报告：残留卡顿根因定位（波普尔之剑式）

> 任务：R14B 后人类实测仍报三类操作卡顿（聊天框打字 / 切换会话 / IDE 点文件·树）；要求让现象可见 → 对抗性假说证伪 → 因果消融。**只读调查**：零产品代码改动、零 dev 重启、零他人进程处置；全部观测为页内瞬时插桩（已拆除）与运行期产品 API 消融（已精确还原）。
> 环境：dev 5173 / CDP 9333 / 桥 8770 / 核 4096（共享，F20 支线并存）；探针全程 ≤5min/单跑、无窗、无子进程 spawn。
> 器械自检与红先证：见 §1；关键数字均有原始 JSON 证据（§6）。

---

## 0. 根因一句话

**人类所感的"三类操作都卡" = 两条链叠加：**

1. **主犯（切会话 / 点文件的 100ms~600ms 级卡顿）= 渲染层同步大任务**——点击事件任务内同步完成大子树 React 重渲（`DIV#root.onclick` 单任务 181–300ms），叠加 XHR 回执重渲（88–111ms）、rAF 回调（83–163ms）、scheduler flush（147–183ms）；点 markdown 文件再加"首开全量解析/渲染"（单任务 246–297ms）。R14B 只治了**重复**解析/全量订阅，未覆盖**首开新文件**与**切会话整列表挂载**。
2. **帮凶（周期性负载）= 主进程 §5.5 门控全量扫描洪泛自持环**——IDE 根监视触发 `gateEvaluator` 每 10s/root 全量扫描 agents.db 1315 个子会话 → 逐子会话 `getGovernanceChildStatus`（§5.5 warn + 桥 fetch）→ 桥饱和（workerBusy 21/24）→ 3.5s 竞速超时 → **fail-closed 不入终态备忘 → 下一轮全量重查**（自持）；**消融实证：unwatch 全部 roots → 25s 洪峰归零（0.1–1.1KB/s）；rewatch → ~10s 内洪峰复现（988KB/s）**。洪峰期 IPC ping 0.7→6–33ms、渲染层周期性 >50ms 帧（1→3–11/秒）与偶发 270–778ms React flush；日日志量 882MB（96.8% 即此 warn）。

> 结论口径（效度声明）：本报告断言 = **机械观测的呈现域代理**（longtask/LoAF/rAF/Event Timing/mutation/IPC ping/日志速率）。按手册陷阱⑯，负载代理与"人类所见"的最终等价须人类终验；本批为**通道 B 机械活测**取证，供修复定向与人类复核。

---

## 1. 观测层与器械自检（含红先证）

**方法**：PerformanceObserver longtask + LoAF（long-animation-frame，含 scripts 归因）+ Event Timing（durationThreshold=16ms）+ rAF 逐帧记录 + `document.body` MutationObserver 逐秒桶 + IPC ping（`window.api.getAppInfo()` 往返）+ 主进程日志字节增速（python 侧逐秒）+ 桥 `/healthz` counters。

**前台态自检**：16:18:34 实测 fps=166.9、focus=true（健康；本机刷新率 ~165Hz，jank 预算 ~6ms）。**16:33 后窗口被遮挡/最小化（rAF 2.7fps，手册陷阱⑰）**——该时段仅采信 log/ping 指标，rAF/lt 标注无效（burststat 的 rAF 数据即因此剔除）。

**红先证（判据能红 + 非恒真，两跑制）**：

| 注入 | 结果 | 判定 |
|---|---|---|
| 静默窗 0.8s（负对照） | lt=[]，rafMax=19.4ms | 判据非恒真（GREEN 侧成立） |
| `setTimeout` 任务注入忙等 150ms | lt=[150]，rafMax=140.3ms | **判据能红**（RED 侧成立） |
| `requestAnimationFrame` 任务注入忙等 150ms | lt=[151]，rafMax=141.3ms | 判据能红（第二注入路径） |

**器械边界登记（craft 候选）**：**首版用 `Runtime.evaluate` 直接忙等 120ms 注入，longtask/LoAF 均未记录**（与手册陷阱⑭"LoAF scripts 对 CDP evaluate 注入的同步忙等为空"一致）——CDP evaluate 任务对长任务观测不可见 ⇒ 红先证注入必须走 **setTimeout/rAF 任务**。另：JS `dispatchEvent`（非可信）不产生 Event Timing 条目；CDP Input 注入（可信）产生（本批点击用 CDP Input）。

**打字驱动有效性（防选错目标）**：聊天输入 = `.ant-input`（`.inputbar-container > .inputbar` 内，`__reactProps$` 存在且 `onChange=function`）——setter+input 真驱动 React，单键同步 **8.9ms**；通用 textarea 选择器会误选 Monaco 的 `ime-text-area`（无 reactProps，假低值 0.1ms，已作废登记，见 `typing_validity.json`）。

---

## 2. 三类操作数字（前台态，≥30s 连续采样）

### (a) 打字 20 键（聊天输入框，setter+input，不按 Enter，结束清空）
- 单键同步成本（20 键全量）：**7.0–10.6ms**（run1）；独立校验 8.9ms；corr 采样（12 组）8.1–14.8ms。
- 打字窗内长任务：**0**；但 8–12ms/键在 165Hz（6ms 预算）下**每键必丢帧**——"打字卡"的底层量级。
- 洪峰期 vs 空闲期单键成本无显著差（8–15ms 两态同）⇒ 打字卡不是被洪峰直接放大，而是**本身处在帧预算边缘 + 偶发 flush 叠加**。

### (b) 切换会话 ×5（CDP 可信点击侧栏会话卡；click→消息内容首变）
| # | 延迟 | 窗内长任务 | max | mutations |
|---|---|---|---|---|
| 1 | 501.6ms | 9 | 351ms | 628 |
| 2 | 224.4ms | 10 | 183ms | 523 |
| 3 | 623.7ms | 17 | 337ms | 1093 |
| 4 | 549.2ms | 8 | 541ms | 894 |
| 5 | 327.8ms | 4 | 303ms | 854 |

**LoAF 归因（每次切换重复出现）**：`DIV#root.onclick`（React 同步任务）181–300ms；`axios XMLHttpRequest.onloadend` 88–111ms；`FrameRequestCallback`（index chunk）83–163ms；`MessagePort.onmessage`（React scheduler flush）147–183ms；`messageThunk.ts setTimeout` 118ms。⇒ **卡在"点击任务内的同步渲染 + 回执重渲"**，非 IPC/IO 等待。

### (c) 点文件/树 ×5（CDP 可信点击 IDE 树）
| 目标 | 延迟 | 长任务 max | mutations |
|---|---|---|---|
| 不要阅读的人类备忘.md（小） | 75.0ms | 63ms | 23 |
| bridge_guardian.py | 133.9ms | 86ms | 172 |
| 资本论_读书笔记.md | 235.4ms | 255ms | 687 |
| AGENTS.md | 262.2ms | 305ms | **2193** |
| current-note.md | 366.2ms | 297ms | 28 |

**LoAF 归因**：`DIV#root.onclick` 48–246ms + `VoidFunction`（编辑器/预览渲染任务）54–297ms（current-note.md 单任务 297ms）。⇒ **markdown 首开全量解析/渲染 ~250–300ms 阻塞**；R14B 的 memo 只防"同内容重复解析"，防不了"首次打开新文件"。

### (d) idle 30s 基线对照
- 长任务 1–8 个/30s，max **353–778ms**——LoAF 归因 `MessagePort.onmessage` + React/scheduler chunk（`client-SAcpObOO.js`=React+scheduler dev chunk）⇒ **偶发大批 React flush**（与 session chunk 帧同窗：`chunk` 帧=4–6 的秒与 637ms flush 同现）。
- rafOver50 1–8/30s；mutation ~5–30/s（安静态）。

---

## 3. 背景负载（H1/H2）与因果消融

### 3.1 洪峰事实（主进程侧）
- **日志量：今日 app 451.8MB + app-error 430MB ≈ 882MB**（16:04→16:39 增长 122MB ≈ 均速 58KB/s）；峰速 **1.0MB/s**；**96.8% 行 = `§5.5 执行侧闸门跳过：target 未登记（无树上下文）`**；130s 窗口 22,813 行、max 2547 行/s。
- 每次爆发 = **1269 + 2543 行**（1269 个不同 `targetSessionId`；≈ agents.db 1315 子会话行；2543≈2×1269 ⇒ 两个 root 的扫描/并发扫描叠加）。
- 伴随行：`F19 E2: task child kernel truth reconcile unavailable`（`The operation was aborted due to timeout`）×374/130s、`kernel busy status unreachable` ×23、`governance child status unreachable` ×19。
- **发起方裁决（H1 子问）**：渲染层 fetch 计数 **0/10s** ⇒ 洪峰**全部由主进程**发起；桥侧 accepted ~12/s（keep-alive 连接层计数）、**workerBusy 21/24（饱和）**、`/healthz` 饱和期亦超时。

### 3.2 因果消融（决定性）
| 段 | 洪峰 | IPC ping | 备注 |
|---|---|---|---|
| watch 基线（15s） | burst 58.9KB/s @w22.8 | 6–7.3ms（burst 秒） | 安静秒 0.6–0.9ms |
| **unwatchRoots(全部)** | **25s 内 0 洪峰（0.1–1.1KB/s）** | **0.4–1.2ms 稳定** | 仅 w23.8 一记在途余波 |
| rewatch | **~10s 内复现（60→988KB/s）** | 8.2ms | — |

监听清单已精确还原为原样 `["D:/eurekasubaddtest","D:/eureka_agent"]`（含我引入的小写重复项清理）。

### 3.3 机制链（代码锚，只读确认）
`idePanelIpc.ts:335` watchRoots → `gateEvaluator.trackRoot`+`startPolling`（`gateState.ts:44` 10s/root）→ `createSessionRegistryGateSource`（`gateState.ts:397`）**全量扫 agents.db** → 每子会话 `queryChildStatus`（`idePanelWiring.ts:63`）→ `getGovernanceChildStatus`（`EurekaAgentService.ts:3055`）→ §5.5 guard warn（`:3023`）+ 桥 `/api/governance/child/*/status` fetch → 失败进 E2 腿 `settleTaskChildFromKernelTruth`（`:3358`）再发 `/api/session/status`（`:3278`）→ 超时 → **fail-closed 不写终态备忘（`gateState.ts:505-535`）→ 下一轮全量重查**（自持环）；桥饱和放大超时。

### 3.4 洪峰-卡顿耦合（观测对照）
- 洪峰起始秒 ping：0.7 → **6.3 / 7.3 / 8.2 / 11.9 / 32.6ms**；rafOver50：1 → 3–11；峰值秒偶发 270ms 长任务；idle 另见 353–778ms flush。
- 打字单键成本：洪峰期 vs 空闲期无显著差（§2a）⇒ **洪峰是"周期性叠加负载"，不是切会话/点文件大卡顿的主因**；其影响形态 = 周期性微卡（ping 尖峰 + 偶发 flush）。

---

## 4. 假说证伪表（逐条支持/反证）

| 假说 | 判定 | 支持证据 | 反证/边界 |
|---|---|---|---|
| H1 周期性负载（status 轮询风暴→store→大子树重渲） | **成立但非主犯** | 洪峰 882MB/日、桥饱和、ping 尖峰 6–33ms、rafOver50 周期性 3–11 | 渲染层 fetch=0（发起方=主进程）；洪峰期打字无显著劣化；大 jank 与洪峰无时序耦合 |
| H2 主进程同步阻塞（§5.5 日志洪泛→IPC 变慢） | **部分成立（放大器）** | 日志 58KB/s 均速/1MB/s 峰；burst 起始 ping ×10（max 32.6ms） | 绝对量级（≤33ms）不足以解释 224–624ms 点击；消融期 ping 0.4–1.2ms 稳定 |
| H3 渲染层重渲风暴 | **成立（主犯）** | root.onclick 181–300ms、scheduler flush 147–353ms、XHR 回调 88–111ms、rAF 回调 83–163ms 全为 React 工作；AGENTS.md 单击 2193 mutations | 无（LoAF 脚本归因直证） |
| H4 长会话 O(n) | **未独立证伪/证实** | 切换样本 224–624ms 分布大（或与消息数相关） | 5 次切换未记录各会话消息数（残余，§7） |
| H5 IDE 路径残留 | **成立（md 首开）** | md 首开 235–366ms（单任务 246–297ms blocking 206–256ms）；py 134ms；小 md 75ms | R14B 重复解析已治（同内容重渲不再爆）；首开路径未覆盖 |
| 附：watcher host 退化 | **环境事实** | `watchRoots/unwatchRoots` 曾抛 `[watcherHostClient] 子进程不在运行态`；fs trace frames≈0 | 时点/根因未查（另案）；16:35 后恢复可调用 |

---

## 5. 修复建议与风险（供修复批定向）

1. **打破门控自持环（高性价比，低-中险）**：①失败负缓存（KERNEL_UNREACHABLE/timeout → 30–60s TTL 退避）；②扫描候选收窄（仅 root 相关/非终态子会话，而非全表 1315）；③并发扫描单飞（当前 root 间可叠加）。**当前"fail-closed 不缓存 + 全表扫描 + 无单飞"= 放大器三件套。**
2. **§5.5 未登记 target 的 warn 降级**（debug / 每轮 1 行汇总，低险）——日 882MB 日志的 96.8% 即此，写盘本身也是负载。
3. **切会话/开文件：点击任务内同步重渲外移**（`startTransition`/`useDeferredValue`/骨架先行；中险，动渲染时序）；消息列表虚拟化（中-高风险，动结构）。
4. **md 预览首开：解析延后一帧/Worker 或"打开中"态先行**（低-中险）。
5. **打字路径：inputbar 重渲面收窄**（每键 7–10ms 全在受控输入链；可与消息面解耦）。
6. **watcher host 退化归因**（另案；当前 fs 监视整体不可用）。
7. **测试判据教训**：R14B 的 1.6s 打字窗 + 单点文件测量漏掉了洪峰与切换路径；性能验收须 **≥30s 连续 + 三类操作全覆盖 + 后台负载并行观测**。

**回滚/风险**：本批零产品改动（建议不涉回滚）；消融仅运行期 unwatch/rewatch（已还原）；唯一状态痕迹 = 页面导航视图可能因切换操作停留在某会话主视图（原视图为外部持续变化中的视图，无法精确复原——已登记）。

---

## 6. 证据路径清单（`D:\eureka_agent\test_reports\f21\r15\m1\`）

| 文件 | 内容 |
|---|---|
| `recon.json` | 页面上下文 / rAF 82.8fps / 渲染层 fetch=0/10s / 桥 counters（accepted 18917≈12.6/s、workerBusy） |
| `logwatch_result.json` | 130s 逐秒日志节奏：22,813 行、max 2547/s、爆发 1269+2543 行、1269 唯一 target、消息分布 96.8% §5.5 |
| `rare_timeline.json` | 非洪泛稀有事件时间线（E2 timeout / kernel busy unreachable / MIRROR-DIAG seed） |
| `probe_ops_result.json` | 打字 20 键 7.0–10.6ms；切换#1 11 长任务 max 314ms；树#1 112.7ms；idle 8 长任务 max 414ms |
| `probe_ops_result2.json` | 红先证（timer/rAF 150ms 注入可见）；idle 353ms MessagePort flush 归因；树 start_dev.py 103.7ms |
| `probe_ops_result3.json` | 切会话 ×5（224–624ms）+ 树 ×5（75–366ms）全量数字与 LoAF scripts 归因 |
| `probe_corr_result.json.partial` | 基线逐秒行（burst ping 对照 6.3/11.9 vs quiet p50 0.8） |
| `burststat_result.json` | 90s 逐秒（burst 起始 ping 32.6/7.3/6.0；raf 数据因窗口遮挡作废，已标注） |
| `ablation_result.json` | **消融三段**：watch 基线 → unwatch 0 洪峰 25s → rewatch 复现；监听清单还原记录 |
| `typing_validity.json` | 打字驱动有效性（ant-input onChange=function、8.9ms；ime-text-area 假数作废） |
| `dom_survey.json` / `dom_survey2.json` | 会话卡 / 树锚点 / 输入框 DOM 勘察（选择器钉法） |
| 探针源码 | `m1_recon.py` / `m1_logwatch.py` / `m1_raretimeline.py` / `m1_dbcheck.py` / `m1_probe_ops{,2,3}.py` / `m1_probe_corr.py` / `m1_burststat.py` / `m1_ablation.py` / `m1_typecheck{,2}.py` / `m1_finalcheck.py` / `m1_cleanup.py` |

**关键代码锚（只读确认，file:line）**：`gateState.ts:44/265/397-571`、`idePanelIpc.ts:335/345`、`idePanelWiring.ts:63`、`EurekaAgentService.ts:3023/3055/3278/3358/3397`、`AgentChat.tsx:291`（渲染层卫生反查，次要面）、`delegationAbort.ts:148`。

---

## 7. 未闭合项（显式登记）

1. **消融期窗口被遮挡**（rAF 2.7fps）⇒ 未能做"消融后前台态操作对比"；消融只覆盖 log/ping/lt 指标（有效），打字/切换数字取自洪峰存在时段——**"无洪峰时点击延迟"未直接测得**（间接：洪峰量级 ≤33ms，不构成 224–624ms 主因的推论已由 LoAF 归因支撑）。
2. **H4 长会话 O(n) 未独立证伪**（切换目标会话的消息数未记录）。
3. **watcher host 不在运行态的时点/根因未查**（fs 监视不可用系环境事实）。
4. **外源操作干扰**：期间存在外部鼠标/导航活动（idle 窗录得外源 click 320ms 一条）；个别窗口可能混入外部负载，已尽量标注。
5. **未做 trusted CDP 键盘打字对照**（setter 路径已验证 React 驱动；真实键盘路径量级预期同源）。
6. `probe_corr` 完整三段（含消融）因 watcher host 首跑失败仅存基线 partial；消融由独立短窗脚本补足（两脚本合计覆盖同目标）。
