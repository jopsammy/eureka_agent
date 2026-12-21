# L-R 前端/渲染层长跑 soak — RESULT（Wave 2b）

- 断面：2026-12-05；叶：L-R（Wave 2b 前端/渲染层长跑）；角色：叶（不宣称全局闭合）
- 授权：`approval_ref=human-20261205-longrun-soak`（>5min 单轮 soak）
- 隔离实例：`EUREKA_ISOLATION=full` + `EUREKA_SPECTRUM_OFFSET=340`，tag=`dev-340`
- 端口（自有，全 bind 实测空闲后领用）：vite 5513 / cdp 9673 / api 23673(+1 23674) / kernel 23676 / bridge 9110 / hsg 9119；stub provider 26991
- 共享栈（只读）：kernel 23336(37500) / bridge 8770(27576) / HSG 8779(39180)——全程 owner 不变；外部 dev 栈（electron 23732 / start_dev 3004）未触碰（前后均存活）
- 判据：H5 / H12 / H15 / H28（H19 长对话为负载手段）

## 一、结论（逐项）

| 假设 | 判定 | 一句话 |
|---|---|---|
| **H12** 渲染层 DOM/消息列表/listener 内存增长 | **PASS** | 暖机后 idle 段 DOM 节点 882→882、msgLike 65→65、document/window listener 0→0、renderer RSS −85MB、heap −24.7MB（GC 回落）、electron main handles −5、threads 平；无泄漏/无单调增长 |
| **H28** reload/断线重连/会话恢复/消息回填 | **PASS** | 2 跑 3 次 reload 全 recovered：页面 complete ~3.7–4.3s，assistant 回填 +N（13→14），内核 assistant 完整 |
| **H5** EurekaAgentService 每回合定时器/监听器/AbortController 清理 | **PASS（静态+运行期佐证）** | `subscribeTurn` 每条路径 settle 时 `clearWatchdog`+`removeEventListener(abort)`+`unsubscribeGlobal`+`markTurnInactive`；运行期 main handles/threads 平。无每回合累积证据 |
| **H15** 定时器/重试/mirror/backfill/stop retry/turn convergence 累积 | **UNDECIDABLE（缺陷候选）** | 观测到「live assistant 多回合不回显（ack_live_ratio 0.077~0.174）/ 一次 `TurnConvergenceError`」；根因指向**上游 B7 relay lag≈104.5s**（非渲染层 DOM 泄漏）；非干净产品红，需真实延迟栈复核 |

> 三值口径：H12/H28/H5 = 已闭合（叶内）；H15 = 当前不可判定（缺陷候选，已给证据与假设，未改码）。**不宣称全局闭合**。

## 二、器械自检（实例确由本叶拉起，观测确发生）

- 实例归属：`start_dev.py` detached 拉起，`start_dev_state.status=ready`；kernel 23676 owned pid 25868（`owned=true,reused=false`）、bridge 9110 pid 25996、HSG 9119 guardianPid 23464、stub 26991 pid 28952——均本实例自有端口/进程（清理时按记录 PID 精确终止）。
- CDP 可连：`/json/version` = Chrome/146.0.7680.188（Electron 41.2.1）；页面 target `Eureka Agent` @ `http://127.0.0.1:5513/`。
- 渲染层可交互：DOM 锚点命中（`textarea`、`i.icon-ic_send`、`[data-madoka-switch]`、`添加会话`、`集群树`、`星轨`）；`data-madoka-state=chatbox→eureka`（经真实 OS 鼠标点击 `[role=switch]` 翻转，路由 `#/agents`）。
- 观测行数：run_full_20261205 = 73 samples；run_full2_20261205 = 44 samples（> 预期）。
- 端到端真实链路：UI 输入 → `i.icon-ic_send` 点击 → EurekaAgentService → bridge 9110 → kernel 23676 → stub provider 26991 → 内核 DB 持久化 assistant（`GET /session/{id}/message` 实证 assistant `SOAK-ACK`）。stub 收到真实请求（requests 计数增长）。
- 共享/外部零触碰：cleanup.json `shared_zero_touch=PASS`（before==after：23336/3750→…见 cleanup），外部 electron 23732 前后存活。

## 三、关键数字

### 3.1 idle 稳态斜率（run_full2_20261205，n=19，5s 采样）

| 指标 | first | last | delta | 斜率 | 判定 |
|---|---|---|---|---|---|
| renderer RSS (MB) | 758.3 | 672.9 | −85.4 | −4977 MB/h | 回落（GC）·非泄漏 |
| electron_main RSS (MB) | 406.1 | 381.6 | −24.6 | −836 MB/h | 回落 |
| renderer heap used (MB) | 305.6 | 282.0 | −23.6 | — | 回落 |
| renderer nodes | 882 | 882 | 0 | 0 | 平 |
| renderer msgLike | 65 | 65 | 0 | 0 | 平 |
| document listeners | 0 | 0 | 0 | 0 | 平 |
| window listeners | 0 | 0 | 0 | 0 | 平 |
| renderer threads | 30 | 30 | 0 | 0 | 平 |
| renderer handles | 387 | 387 | 0 | 0 | 平 |
| electron_main handles | 1213 | 1208 | −5 | — | 回落 |
| kernel / bridge RSS | 42.4 / 65.8 | 42.4 / 65.8 | ~0 | ~0 | 平 |

> 首跑 run_full_20261205（CSS/DOM 探针因驱动端未调用箭头函数返回空，仅进程级有效）同样显示 renderer RSS −94.7MB、main handles flat、threads flat——与二跑一致。二跑修复探针后取得 DOM/heap 有效值（本表）。

### 3.2 长对话逐回合增长（run_full2_20261205，16 抽样回合）

| 指标 | first | last | delta | 每回合 | 说明 |
|---|---|---|---|---|---|
| DOM nodes | 732 | 833 | +101 | ~+6.3 | 用户气泡为主（assistant live 缺失，见 §四） |
| msgLike 节点 | 20 | 50 | +30 | ~+1.9 | 同上 |
| heap used | 322.6MB | 327.8MB | +5.2MB | ~+0.33MB | 在阈值内（thr 9.67MB）非单调泄漏 |
| document/listener | 0 | 0 | 0 | 0 | 无 listener 泄漏 |

### 3.3 负载规模

- run_full_20261205：46 回合（posted 44，miss 2），2 reload 全 recovered（complete 3.7/3.8s，acks 10→14）。
- run_full2_20261205：26 回合（posted 26，miss 0），1 reload recovered（complete 4.3s，ready_ack 10.9s，acks 13→14）。
- 多会话：每次 `添加会话` 新建会话并在其中发 3 回合（2 会话 ×3）；「切换回旧会话」未做（会话项无稳定选择器，见残差）。
- 未达 100+（时间预算/每回合 3s 上限）；实际 46+26=72 回合总，均真实 UI posted。
- Monaco/xterm/集群树未打开（DOM 探针 monaco=0/xterm=0/cluster 面板未展开），属未覆盖面（见残差）。

### 3.4 reload/回填（H28）

| run | idx | complete_at | acks_before→after | ready_ack |
|---|---|---|---|---|
| full | 0 | 3.7s | 10→14 | 9.8s |
| full | 1 | 3.8s | 14→14 | 9.7s |
| full2 | 0 | 4.3s | 13→14 | 10.9s |

回填证据：relaod 后 `document.body` 出现 `SOAK-ACK`（内核 assistant 经 GetHistory/历史拉取回填），缓存/终端正常，无假死。

## 四、缺陷 / 缺陷候选 / 残差

### 4.1 缺陷候选 D-LR-1（H15/H28 相关，未改码）——Eureka 模式 assistant 直播不回显，reload 才回填

- **现象**：Eureka 模式（`#/agents`）下经 UI 发送回合，用户气泡即时出现（posted 44/46、26/26），但 assistant 回复在多数回合**不实时渲染**（ack_live_ratio 0.077 / 0.174）；`内核 DB` 已含完整 assistant（`GET /session/{id}/message` 断言 `SOAK-ACK: turn acknowledged.`），**reload 后回填显示**。
- **证据**：`run_full*/samples.jsonl`（renderer msgLike 仅随用户气泡增长）；kernel message 端点；reload 恢复表；另在零延迟 stub 手工探针观测到 1 次 `TurnConvergenceError: 回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上）`。
- **根因假设（指向渲染层之上）**：隔离实例 bridge `/healthz` 显示 **B7 `lagMs≈104517ms`、`persistentInconsistencies=19`**（bridge 25996 → kernel 23676 relay 滞后约 104s），`terminalCanonicalEmitted=76`。渲染层 `GlobalEventStream` 已订阅（bridge `terminalPumpSubscribers=1`, `sseHandoff=7`），故**非 GES 缺失**，而是上游 B7/relay 滞后使 assistant/terminal 事件晚到或被 turn watchdog（90s）替代；reload 走 GetHistory 绕过 B7 → 正常。
- **是否就地修**：**否**。根因在 L4 桥/B7 relay（Wave1 L-B 域）而非 L7 渲染层；且属奠基性/跨层，按 §4.11 只给方案不擅改。方案（供 L-B/修复支线）：① 复核 full 隔离 B7 worker host/水位与 `EUREKA_B7_*` 配置；② 端到端对账 B7 `lagMs` 与 renderer turn 终态时延相关性；③ 若确认，收窄 turn watchdog 对「上游 lag 已知」窗口的误判（区分 lag vs 丢失）。
- **判级**：当前 **UNDECIDABLE（缺陷候选）**，非干净产品红——需真实延迟 provider 栈复核以排除 stub/隔离 B7 配置因素。

### 4.2 已确认无问题项

- H5 每回合清理：`EurekaAgentService.subscribeTurn`（:2088-2285）——`settleResolve/settleReject/onAbort` 三路均 `clearWatchdog`；abort 用 `{once:true}` 且 `unsubscribe` 时 `removeEventListener`；`unsubscribeGlobal()` + `sessionRelay.markTurnInactive`；watchdog 为**单例 setTimeout**（非 setInterval），每事件重置、settle 清除。运行期 main handles/threads 平、renderer listener 平佐证无累积。
- H12 渲染层：idle DOM/消息/listener/RSS/heap 均不增长（§3.1）。
- H28 reload/回填：全 recovered（§3.4）。

### 4.3 残差（未闭合，不假绿）

- 长对话未达 100+（实 46+26=72）；未做「切换回旧会话」（无稳定选择器）；Monaco/xterm/模块10 黑盒/模块12 集群树面板未展开（monaco=0/xterm=0/cluster 面板未加载）——这些面的 DOM/RSS 斜率未取证。
- D-LR-1 的上游 B7 lag 未在本叶内闭合（跨域，交 L-B/修复）。
- listener 计数用 CDP `DOMDebugger.getEventListeners(document/window)` 恒 0（React 19 委托挂 root 容器而非 document）——以进程 handles/threads 与 DOM 节点作互补；root 容器 listener 细粒度未计。
- 一次 `TurnConvergenceError` 仅手工零延迟探针复现，未在两次正式 soak 的 3s 超时内捕获（sentinel 触发在 15s，本 soak 每回合 3s 早停）。

## 五、复算命令

```powershell
# 起隔离全栈（本叶已执行；产物 bringup_meta.json）
python d:\eureka_agent\test_reports\longrun_soak\wave2\L-R\bringup.py

# 重跑 soak（DOM 有效版，~4min；approval_ref 内建）
python d:\eureka_agent\test_reports\longrun_soak\wave2\L-R\launch_soak.py rerun --turns 20 --idle 110 --turn-timeout 3.0 --reloads 1 --deadline 240
# 轮询：test_reports/longrun_soak/wave2/L-R/soak.stdout.log 与 run_rerun/result.json

# 分析（产出 analysis.json）
python d:\eureka_agent\test_reports\longrun_soak\wave2\L-R\analyze.py run_full2_20261205

# 精确清理（本实例）
python d:\eureka_agent\test_reports\longrun_soak\wave2\L-R\cleanup.py
```

## 六、清理（cleanup.json 摘要）

- `start_dev --stop --json`（full 隔离）：rc0，`ports_released=true`，killed start_dev child 23952 + dev 29436；`guard_stops` kernel/bridge/f34 均 rc0。
- stub provider 28952(+child 6788) 精确终止。
- 7 端口 5513/9673/23673/23674/23676/9110/9119 + stub 26991 全部 FREE；`orphans=[]`。
- 共享 23336(37500)/8770(27576)/8779(39180) 前后一致（`shared_zero_touch=PASS`）；外部 dev 栈未触碰（electron 23732 前后存活）。
- offset 340 已 append 释放行至 `test_reports/instances/OFFSET_REGISTRY.md`。

## 七、证据文件

- `bringup_meta.json`（实例/端口/PID/CDP/共享前后）
- `run_full_20261205/{samples.jsonl,result.json,analysis.json,checkpoint_*.json}`
- `run_full2_20261205/{samples.jsonl,result.json,analysis.json,checkpoint_*.json}`
- `cleanup.json`、`soak.stdout.log`、`soak.log`
- 驱动/探针：`bringup.py` `soak.py` `launch_soak.py` `analyze.py` `cleanup.py` `cdp.py` `drive.py` `stub_provider.py` `probe_*.py`
- 变更档：本叶**未改产品代码**（D-LR-1 为跨层假设，交 L4/修复支线），故无 `.trae/documents/` RED→GREEN 档。

> 性质声明：本文件为叶内执行结果，非 MDLT 正式证据、不宣称全局闭合；最终验收归中层/主线程/人类。
