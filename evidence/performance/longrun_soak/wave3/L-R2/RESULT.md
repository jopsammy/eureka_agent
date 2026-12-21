# L-R2 · RESULT — Wave3 前端全量长跑（渲染层 / EurekaAgentService soak）

- 断面：2026-12-05；叶：**L-R2（前端全量长跑）**；角色：**叶**（不宣称全局闭合）。
- 授权：`approval_ref=human-20261205-longrun-soak`。
- 隔离：`EUREKA_ISOLATION=full` + `EUREKA_SPECTRUM_OFFSET=342`，tag=`dev-342`；自有 kernel 23678 / bridge 9112 / HSG 9121 / stub provider 26993；**共享栈 23336/8770/8779 与外部 dev 栈（3004/23732）零触碰**。
- 端口：vite 5515 / cdp 9675 / api 23675（+1 23676）/ kernel 23678 / bridge 9112 / hsg 9121（spawn 前 127.0.0.1 bind 全 FREE）。
- **源码加载**：dev 栈从源码起，`modules/模块0_核适配层/u0_http_bridge.py` 含 D-LR-1 修复（`_CONTENT_EVENT_TYPES` @2969、`held_terminal` @9764+、`session.next.*` 内容先于终态冲刷），本叶**独立验证**其生效（不采用 L-DLR 自述）。

## 一、判定总表

| 假设 | 判据 | 结论 |
|---|---|---|
| **H5** EurekaAgentService 每回合定时器/监听器/AbortController 清理 | 静态清理路径 + 运行期 handles/threads | **PASS** |
| **H12** 渲染层消息列表/DOM/集群树/黑盒/Monaco/xterm 内存与 listener 泄漏 | 暖机后斜率≈0、不随回合线性 | **PASS**（Monaco 物化子项 UNDECIDABLE） |
| **H15** 定时器/重试/mirror/backfill/stop-retry/turn-convergence 累积 + **assistant 直播回显** | 直播回显 vs 内核 DB、conv 错误、句柄斜率 | **PASS**（直播回显 116/116；治理卡子项 UNDECIDABLE） |
| **H28** 长时 reload / 断线重连 / 会话恢复 / 消息回填 | reload 恢复 + 回填 + timeOrigin | **PASS**（2/2） |

> 三值口径：H5/H12/H28 = 叶内已闭合；H15 直播回显 = 已闭合（D-LR-1 生效），H15 治理卡子项 = 当前不可判定（stub 无策略触发条件），**不宣称全局闭合**。

## 二、H15 直播回显（重点，独立三源对账）

负载：**累计 116 个真实 CDP/UI 回合**（smoke1 2 + h15_cap25 25 + turns2_45 45 + turns3_38 38 + multisess 6）；其中单会话 `ses_yikdlh27qe5dggv657bwkvih` 连续 **108 回合**（DB assistant 108 / user 108）。

| 运行 | 回合 posted | 直播回显 acked | ack_live_ratio | 内核 DB assistant（run-unique nonce） | conv |
|---|---|---|---|---|---|
| smoke1 | 2/2 | 2 | 1.0 | 2/2 | 0 |
| h15_cap25 | 25/25 | 25 | 1.0 | 25/25 | 0 |
| turns2_45 | 45/45 | 45 | 1.0 | 45/45 | 0 |
| turns3_38 | 38/38 | 38 | 1.0 | 38/38 | 0 |
| multisess（2 会话×3） | 6/6 | 6 | 1.0 | 3/3 + 3/3 | 0 |
| **合计** | **116/116** | **116** | **1.0** | **116/116** | **0** |

**主进程日志（权威第二源，`userData/logs/app.2026-12-05.log`，11338 行）**：

```
stream_finished   = 116   （= 回合数，一一对应）
session.next.text.started = 116
session.next.text.delta   = 116
session.next.text.ended   = 116
DROPPED(settled)          = 0
TurnConvergenceError      = 0
session.next.step.ended   = 621（含工具/子代理 step）
```

**桥 SSE 计数（`bridge:9112/healthz`）**：`sseWriteDrops=0 / sseDeltaDrops=0 / sseWriteFailures=0`。

⇒ **每个回合的 assistant 文本都先于终态被渲染主进程收到并回显**；旧缺陷（终态先到、`DROPPED(settled)` 静默丢帧）在新鲜源码栈 **0 复现**。**D-LR-1 修复确认生效**（三源独立一致：DOM run-unique token / 主进程日志 text 流 / 内核 `rm_message` DB）。

### 2.1 子代理 / 集群树（H15 委派子项）

- stub 触发 OpenAI `tool_call: task`（`TOOLCALL:task`）→ 内核真实拉起 child 会话：
  - child `ses_xxycwznv5rwbinkyrorcs4ze`，parent `ses_h2qbjl435vi3l2qvhwct37fq`，agent `eureka`，title `soak subagent probe (@general subagent)`，state `terminal`。
- 集群树渲染：`data-cluster-node-count=2`、body「集群树 · 当前会话 **1 个委派节点 · 1 运行**」、面板「Delegated · 委派：soak subagent probe」。⇒ 委派链路 + 集群树委派节点 **PASS**。
- **治理卡/三族**（Geass/Homura/GN-004）：stub 无可触发的策略条件，本轮未产生治理卡请求（面板「治理 0」）⇒ **UNDECIDABLE（未触发，非红）**；HSG 9121 实际在线（guard pid 8436 / ward 10680）。

## 三、H12 渲染层增长（暖机后斜率≈0）

**闲置 8 分钟**（idle_1 240s + idle_2 240s，各 50 采样，5s/次；丢弃前 2 个暖机样本做线性回归，单位 /分钟）：

| 指标 | idle_1 | idle_2 | 判读 |
|---|---|---|---|
| DOM nodes | **0.0**（988→988） | **0.0**（988→988） | 平台化，不增长 |
| 消息类 DOM（msgLike） | **0.0**（107→107） | **0.0**（107→107） | 虚拟化饱和 |
| document / window listeners | **0 / 0** | **0 / 0** | 无监听器泄漏 |
| renderer RSS | −29.1 MB/min（676.8→594.1，GC 回落） | −0.06（594.6→593.8） | 不增长 |
| electron main RSS | −21.3 | −0.62 | 不增长 |
| gpu / kernel RSS | ~−0.02 / +0.01 | ~−0.15 / −0.004 | 平稳 |

**长对话段（暖机后）**：turns2_45 nodes 942→988、msgLike 95→107、renderer RSS 624→664MB（45 回合/4.5min，斜率 +5.7MB/min）；turns3_38 nodes 942→988、renderer 672→679MB（+0.18MB/min）——**均在虚拟化上限（~988 节点 / ~107 msgLike）内饱和，不随回合线性增长**；document/window listener 全程 **0**。

**展开取证（DOM/内存）**：
- 集群树面板：`[data-cluster-panel]/[data-cluster-tree-panel]` 3 元素、`data-cluster-node-count=1/2`。
- 黑盒：`[data-blackbox=chain]` = 1。
- IDE 面板：展开后 **xterm=1**、`ideTree`（role=treeitem/.monaco-list-row）=69、nodes 837→2268。
- **Monaco=0**：CDP 点击/双击文件树未物化 `.monaco-editor`（editor 未挂载成功）⇒ Monaco 物化子项 **UNDECIDABLE**（非红；非泄漏）。

**结论 H12 = PASS**（无 DOM/listener/RSS 单调泄漏；虚拟化正常封顶）。**注意**：reload 期间 renderer RSS 瞬态 594→1088→1185→**1373MB**（单进程 >1GB），reload 完成后回落 ~594MB（见 §六 资源残差）。

## 四、H5 EurekaAgentService 每回合清理

- **静态**（`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`）：
  - `clearWatchdog`（:2118）；`settleResolve`（:2125）/`settleReject`（:2132）均先 `clearWatchdog`；watchdog 为**单例 setTimeout**（:2142，每事件重置）。
  - `subscribeTurn` 全局订阅（:2209）；settle 清理尾部（:2278-2282）`clearWatchdog()` + `removeEventListener('abort', onAbort)` + `sessionRelay.markTurnInactive` + `unsubscribeGlobal()`；abort 注册 `{ once: true }`（:2271）。
- **运行期**（116 回合 + 8min idle）：electron main threads **93→93**、handles **1199→1206**（45 回合 +7，idle 期 1199→1199，min1197/max1200）；renderer threads **31→31**、handles **381→380**；utility/gpu/kernel handles 平稳。无「每回合累积」证据。
- ⇒ **H5 = PASS**（静态路径完整 + 运行期平坦）。

## 五、H28 reload / 重连 / 回填

| idx | ready | complete | recovered | timeOrigin 变化 | madoka | ack 回填 |
|---|---|---|---|---|---|---|
| 0 | complete | 3.9s | 8.7s | ✅ | eureka | 6→5（虚拟化） |
| 1 | complete | 3.4s | 8.0s | ✅ | eureka | 5→5 |

⇒ **H28 = PASS**（2/2 recovered；reload 后 timeOrigin 变更=器械自检成立；eureka 模式保持；历史经 DB 回填）。

## 六、资源与残差（不假绿）

1. **avail 边界**：spawn 前 **9751MB**；稳态约 **5800–6300MB**；turn 段采样出现 **5643/5687/5723/5774MB**（低于 §4.16 硬门 6144MB）的瞬态下探；idle 期回升 6200–6300MB。**未发生崩溃/假死**，但属**贴近硬门的资源观察**（本机并行 opencode 宿主约 6×1GB 为背景负载）。
2. **reload 期 renderer RSS 瞬态 >1GB**（594→1373MB，单进程），reload 后回落 ~594MB；非泄漏，**记为 reload 峰值观察**（慢机/大历史下需关注，未改码）。
3. **Monaco 未物化** → Monaco 子项 `UNDECIDABLE`（xterm/cluster/blackbox 已取证）。
4. **治理卡/三族未触发** → `UNDECIDABLE`（需要策略触发条件；stub 仅驱动文本 + task 委派）。
5. 单会话连续 108 回合（>100 达标）；总 116 回合。
6. **HSG 启动警告**：bringup 时 `dev-342` 报「HSG 守护未在 15s 内就绪」，稍后实际在线（9121 ward 10680）——为启动竞态观察，非 soak 失败。

**本轮未发现新的前端代码缺陷 ⇒ 无代码修改、无 RED/GREEN、无 `.orig`**；D-LR-1 的既有变更档与 RED→GREEN 见 `wave3/L-DLR/`。

## 七、器械自检（实例确由本叶拉起）

- `bringup_meta.json`：`start_dev_rc=0`、`cdp_json` Chrome/146.0.7680.188（Electron 41.2.1）、`own_listeners` {5515:23468, 9675/23675:29688, 23678:19488, 9112:30464, 26993:14044}（后 9121:10680）。
- 页面 target `Eureka Agent @ http://127.0.0.1:5515/`；`timeOrigin` 存在；madoka 切 eureka（`data-madoka-switch state=eureka`）；textarea/发送/添加会话/集群树/IDE 面板锚点命中。
- 采样行数：idle_1 50 / idle_2 50 / turns2 54 / turns3 46 / h15 33 / multisess 10 等，合计 >200 行 `samples.jsonl`。
- reload 自检：`timeOrigin` 前后变化（1796427893541 → 1796429192977 → 1796429201760）。
- H15 自检：116 回合 → 主进程 116 条 text 流；DOM run-unique token 逐回合命中。
- **未触碰共享栈/外部栈**：`shared_before == shared_after`（23336:37500 / 8770:27576 / 8779:39180）；external_before/after 均空（未触碰 3004/23732）。

## 八、清理（`cleanup.json`）

- `start_dev --stop --json`（full 隔离 offset 342）rc0、`ports_released=true`，killed start_dev child 33976 / dev 23468；`guard_stops` kernel/bridge rc0。
- stub provider 14044 + 其树精确终止（stub_after=null）。
- 自有 7 端口 5515/9675/23675/23676/23678/9112/9121 + stub 26993 **全部 FREE**；`orphans=[]`；`all_own_ports_free=true`。
- **shared_zero_touch=PASS**；**external_untouched=PASS**。
- offset 342 已 append RELEASED 至 `test_reports/instances/OFFSET_REGISTRY.md`。

## 九、复算命令（≤300s/段，代码级 deadline + watchdog）

```powershell
python test_reports\longrun_soak\wave3\L-R2\bringup.py
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase turns --run-id h15 --turns 25 --add-session --capture --deadline 270
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase turns --run-id t2 --turns 45 --turn-start 101 --deadline 270 --no-capture
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase turns --run-id t3 --turns 38 --turn-start 201 --deadline 240 --no-capture
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase idle  --run-id idle1 --idle 240 --deadline 265
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase idle  --run-id idle2 --idle 240 --deadline 265
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase reload --run-id reload --reloads 2 --deadline 180
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase multisess --run-id multi --sessions 2 --turns-each 3 --deadline 180
python test_reports\longrun_soak\wave3\L-R2\soak.py --phase panels --run-id panels --deadline 120
python test_reports\longrun_soak\wave3\L-R2\probe_surfaces.py   # cluster/blackbox/IDE 展开
python test_reports\longrun_soak\wave3\L-R2\probe_subagent.py   # 委派探针（stub tool_call:task）
python test_reports\longrun_soak\wave3\L-R2\evidence_summary.py # 主进程日志 + 桥 + DB 对账
python test_reports\longrun_soak\wave3\L-R2\analyze.py          # 斜率/合计
python test_reports\longrun_soak\wave3\L-R2\cleanup.py          # 精确清理
```

## 十、产物

`bringup.py / soak.py / drive.py / cdp.py / stub_provider.py / sse_capture.py / cleanup.py / analyze.py / evidence_summary.py / probe_*.py`；
`run_*/{samples.jsonl,turns.jsonl,result.json,checkpoint_*.json,captures/}`；`analysis.json`；`evidence_summary.json`；`surfaces.json`；`subagent_probe.json`；`cleanup.json`；`bringup_meta.json`。

> 性质声明：本文件为**叶内结果**，非 MDLT 正式证据，不宣称全局闭合；最终验收归中层 / 主线程 / 人类。
