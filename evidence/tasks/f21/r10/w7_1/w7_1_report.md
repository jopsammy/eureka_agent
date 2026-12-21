# F21 R10 W7-1 报告 —— 环境重建 + W3~W6 live 抽查 + 桥生活检查

> 批次：W7 收口批 W7-1（subagent 执行）；日期：2026-10-08 18:2x~18:56。
> 背景：人类 2026-10-08 批准「环境重启 + 推进」；17:14 系统重启后我方环境全清；F20 已自起（**全程免碰**）。
> 纪律：F20 一切勿动；不碰 f17/f20_live（只读）/cross_branch/snapshot_rollup/public/rules/AGENTS.md/current-note.md；
> 看护闸 pid 6344 勿动；资源护栏（≤256 并发 / RSS<1GB / avail≥6GB）；subprocess 带 `creationflags=0x08000000`；
> node 经 python subprocess；PowerShell 5.1；零 emoji。
> 证据落点：`test_reports/f21/r10/w7_1/`（本报告 + 帧 8 张 + 快照 6 份 + 自检/红绿记录 + 脚本）。

## 一、状态勘察（18:23~18:24）与 F20 占用面

| 观测对象 | 实况 | 归属/处置 |
|---|---|---|
| 5173 / 9333 / 23334 | LISTEN（node 19996 / electron 14540） | **F20 自起 dev-default 栈**（日志 `test_reports/f20_live/env/start_dev_f20_base.log`，start_dev --no-kill pid 13760，18:19:34 起）；勿动 |
| 8770 桥 | LISTEN python 19800（sidecar：instanceTag=dev-default / kernelBaseUrl=4096） | F20 start_dev 树持有 → **我方 attach 共享（勿夺勿杀）** |
| 4096 核 | **FREE**（F20 的 ensureReady 尝试于 18:20:48 启动、已退出未起核） | 我方 bootstrap（见二） |
| 9772 / 8772 / 5175 / 9334 / 23335 | F17 B3P0ON 轮次（b3_seq pid 5384；私有桥 8772） | 他方 live，只读记录 |
| 看护闸 | pid 6344 在岗（ps_burst_guard.py） | 勿动 |
| opencode 会话进程 | 4 个（含 F20/F17/本会话宿主） | 勿动 |

## 二、环境重建

### 2.1 共享核 4096（我方 bootstrap，证据 `env_rebuild_evidence.json` + `k1_start_kernel_4096.py`）

- 18:24:44 手动起核：`opencode.exe serve --port 4096`（隐藏窗 CREATE_NO_WINDOW + DETACHED；env 剥离代理族 + `NO_PROXY=*` + `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`；cwd=工程根）→ pid **21192**；18:24:58 `/api/health` = 200 `{"healthy":true}`。
- **所有权更替（如实登记）**：18:28:57 F20 栈「Kernel config changed, restarting serve」→ 18:28:58 其 KernelManager 清出 pid 21192（`Killed process occupying kernel port`）→ 起 pid 8892；18:55:31~32 再经一次同类重启 → 现 owner pid 15064（均 parent=electron 14540，F20 管理）。**共享核在全程连续服务**：W7 全部回合/检查跨三代核全通过（本批未再重启核）。
- 归因：F20 dev-default（offset 0）实例的 KernelManager 按「config 变更→重启核」为既成行为；我方手动 bootstrap = 一次性有效（后续由 F20 栈常态管理，符合 STARTUP「核由 GUI/人类管理」口径）。

### 2.2 桥 8770（附之共享，未执行独立看护过渡）

- 8770 被 F20 占用 → 按令「附之，勿夺勿杀」；**W10-5 独立看护过渡（方案 b）未执行**：过渡需精确杀 F20 桥（禁），按附则「baseline 常规优先、独立看护留登记」处置——`bridge_standalone_guard.json` 不存在，launcher 交付物留档待协同窗口。
- **W10-5 新码 live 生效证据（bridgeCounters 首次实采）**：healthz `kernelChannel=up`；`bridgeCounters={accepted:13743, rejected:0, queueDepth:0, queueDepthMax:1, workerBusy:10, workerCapacity:24, listenBacklog:128}`（backlog 128 = 单点新缺省生效；计数器可观测）。

### 2.3 baseline 栈（偏差登记：未二起）

- dev-default 被 F20 占用 → **不可二起**。负检查实证（`snapshots/baseline_negcheck.json`）：`start_dev.py --no-kill`（offset 0）0.7s 即报「端口 [5173, 9333, 23334] 已被占用且指定 --no-kill，退出」rc=1，零动作（同时日志确认「共享模式 attach 桥 8770 复用/核 4096 共享复用不清场」）。
- 处置：按「F20 勿动 + 共享模型」附之；dev-default 槽位现由 F20 栈承载（同源同码，可供人类复验）。保留 = 核 4096 + 桥 8770 + F20 dev-default 栈（见五）。

### 2.4 我方隔离实例 dev-280（offset 280）

- spawn（`spawn_dev280.py` + `snapshots/spawn_dev280.json`）：`EUREKA_SPECTRUM_OFFSET=280` + `start_dev.py --no-kill`（隐藏窗+DETACHED），18:27:49 起。
- 端口谱实测（`runtime_ports_dev-280.json`）：vite **5453** / cdp **9613** / api **23613** / kernel 4096（共享）/ bridge 8770（attach）。280 族领用时全空闲（无顺延）。
- **就绪口径两段**：① 端口全链路就绪 +30.2s（vite/API Server 23613/8770 均 LISTENING；日志「核 4096 已经就绪」）；② 渲染层可交互（CDP 9613 页面可 evaluate；onboarding「跳过引导」受控点击后 textarea 在位，`dev280_ready.json`）。

## 三、W3~W6 逐案 live 抽查（dev-280）

> 触发范式：真实 dev 注入提示词/真实回合驱动（API 同端点同载荷 + 原生注入两式，见各案）；每案器械自检 + 帧收录；
> 新增/修改判据的红先证一律引用既有记录（不重复），并逐案加内联反事实（判据区分力）。

### 案 a：终端聚合（W3 判据）——**绿（G1~G6 6/6 + I8 2/2）**

- 做法：`w7_a_terminal.py`（复用 w3_lib 探针 JS + api_turn 真实回合）；面板先开 → S3 根+子回合 → S4 他会话回合。
- 数字：根+子回合 SSE 555 帧/190.9KB（核侧 tools：bash+task+webfetch 全 completed）；他会话回合 150 帧；终端 tab 6；分区 self(count=4)/others(count=1)。
- 判据：G1 分区锚在场（self+others）/ G2 根组 kind=self 默认展开+色标(#faad14) / G3 子组 kind=child（真实 task 子会话核 `ses_ee4dcf772ffe…` 在场）/ G4 他会话 kind=other 默认折叠+色标(#1677ff)+tab=0 / G5 active 属本会话链 / G6 other 组头展开→再折叠往返。
- 器械自检：panel_present=true、tabsbox 锚点命中=1、root_tab_finished=true、核 needle（root 2 命中/child 3 命中/other 2 命中）；帧 `w7_a_*.png` ×3。
- 红先证复用：`w3_terminal/live/w3_ab_prefix.json`（PRE scope=null 平铺基线）+ `w3_ab_postfix.json`（I8 两枚）；本跑内联反事实 2 枚（RED_other_not_collapsed / RED_active_other）全 ok。

### 案 b：会话改动 diff（W4 判据）——**绿（G_list/G_view 2/2 + I8 2/2）**

- 做法：`w7_b2_diff_fixture.py`（W4 同构夹具算法 + 真实主进程 sessionDiff + 真实渲染链）；会话 `session_1791456187245_5xkfgelul`。
- 数字：清单出现 9.4s（条目 added+modified 各 1，data-count=2）；点条目 → `ide-panel-diff` 视图=1，内容级 `V1-line → V2-line-a`，editorPath 命中夹具文件；× 关闭 9.6s（清单消失）；**raw sessionDiff IPC = 9ms**（`b_raw_sessiondiff.json`，对照 W4 4ms）。
- 器械自检：diffBtn 锚点命中=1、清单/视图锚点命中>0、manifest files=2、二次点击复测 9.84s（稳定复现）。
- 红先证复用：`w4_diff/red_raw_sessiondiff.json`（10648ms/1 假条目）+ `red/red_main_sessionBaseline.txt` + `red/red_m8_w4.txt` + `probe_itemclick.json` RED 段；内联反事实 2 枚全 ok。
- **偏差登记**：UI 点击→清单 9.4s（W4 批静环境 0.9s）≠ 修复回归（raw IPC 9ms 仍快）⇒ 高负载窗渲染/IPC 排队效应，建议静窗复测（登记不判红）。

### 案 c：工作区搜索（W5 判据）——**绿（1/1）**

- 做法：`w7_c_search.py`（p8 verify_after 全量复用）；构造 activeRoot=空目录 + sandbox 次 root。
- 数字：注入 `probe_note` → 命中 **2** 条：`eureka_probe_note.md` + `w4_probe_note.md`（activeRoot=empty 下仍覆盖全部 roots = 修复语义）；对极切 sandbox 亦命中 2。
- 器械自检：面板/搜索输入锚点命中=1、注入回读 `input.value` 逐字=probe_note、结果锚点在场；帧 `w7_c_search.png`。
- 红先证复用：`w5_search/p8_ui_repro_before.json`（红侧：empty 未命中 + 切 sandbox 命中=判据非恒真）。

### 案 d：委派区（W6 判据）——**绿（verdict_6/verdict_7 全 true）**

- 做法：`s4_live_probe_280.py`（W6 探针适配：CDP 9613 / vite 5453 / DB dev-280）+ 主会话 `session_1791456334772_bfa6nazhq`（W7D-MAIN）+ 嵌套行注入（L1A/L1B/L2A1）。
- 判据：**#6 内联展开** = 展开 L1A 后键序 `[L1A, L2A1, L1B]`（adjacent=true，子委派内联到父条目下）；**#7 子委派内跳转** = nav 路径三连对：`main>L1A` / `main>L1B` / `main>L1A>L2A1`。
- 器械自检：delegated-section 在场、锚点计数=2（折叠态）、expand toggle 在场、DB 三行可检索、reload 后 timeOrigin 变更（1791456426430.4）。帧 `w7_d_*.png` ×2。
- 说明：观察相曾遇 `page.reload()` load 事件 30s 超时（高负载窗，导航已发生）→ 副本加容错（60s + domcontentloaded + 异常续走）后通过；为器械层记录，非产品判据。

## 四、桥生活检查（并发期，`bridge_lifecheck*.json`）

- `/api/event`：串行 12/12 = 200；并行 8/8 = 200（5s 上限复探；首轮 1.2s 上限下 7/8=200、1 例客户端超时——加长上限后全 200 ⇒ 客户端激进，非桥拒连）。
- healthz：`kernelChannel=up`、`rejected=0`、`accepted` 单调增（探针期 +46）、`workerBusy=10/24`、`queueDepthMax=1`、**`listenBacklog=128`**；桥 pid 19800 全程未变（附之使用，零干扰）。
- 建连头延迟 1.1~1.6s（并发下）——与既有 N-D 记录（0.9~2.0s 随并发缓增）一致。

## 五、收尾（关闭前/后快照 `snapshots/ports_{before,after}_shutdown.json`）

- **受控关闭 dev-280**：`taskkill /PID 5160 /T /F`（仅自有唯一树：5160→18920→2780→21480→14852→7348→9752 + electron 子进程 ×8，共 15 项，无 `/IM` 按名匹配）→ 端口 5453/9613/23613 **全释放**、`out-offset-280` 残留扫描 = 0（仅扫描器自match）。
- **保留面（after 快照核对）**：核 4096（owner=15064，F20 管理，health 200）+ 桥 8770（19800，healthz 正常）+ F20 dev-default 栈（5173/9333/23334 owner 未变）+ F17 B3（其轮次生命周期自行收敛：18:55 快照时轮次在跑；18:57 B3P0ONB 因自身测量环境条件——rAF 节流未解除——自行中止退出，端口族已释放；他方状态，只读记录）+ 看护闸 6344 在岗。
- 资源：关闭后 avail ≈ 11.7GB（全程 ≥ 6GB 硬门；本批无告警）。

## 六、异常与新发现（登记）

1. **UI 发送 18:33 瞬态失败（已自愈）**：W7B-DIFF-183241 首次 UI 注入 → 消息入聊天（Tokens 69）但 invoke 报「Eureka kernel request timeout」（30s 桥请求超时）；同刻负载风暴（F20 b63e 批次 + 我方镜像/捕获活动）。后续全部回合（a 案 555 帧根+子回合等）正常 ⇒ 瞬态。**桥→核 POST 转发时延对照**：18:44 实测 7.9s（风暴期）vs 18:56 实测 0.64~0.77s（平时）vs 直连核 12~17ms——**转发长尾是 invoke 超时的根因面**（登记为环境/负载观测，不属本批修复面；与 N-D 同类更长尾形态）。
2. **diff 点击 UI 时延与 raw IPC 分离**：点击→清单 9.4s / raw 9ms（案 b 偏差登记，建议静窗复测）。
3. **「未绑定模型」横幅**：dev-280 首会话出现（i18n key `eureka.model.missing`）；**不阻断发送**（消息成功入轨）——N-E 复证。
4. **共享核所有权链**：21192（W7-1 引导）→8892→15064（F20 KernelManager 两次 config-change 重启，每次清出非本实例核）。含义：对共享核的「手动引导」是一次性有效，后续生命周期归 F20 dev-default 栈/人类（与 STARTUP 口径一致）。
5. **独立桥看护过渡（W10-5 (b)）仍未执行**：8770 被 F20 占用 → 附之；过渡留协同窗口（登记，双条件：F20 协同通告 + 可控窗口）。
6. **F17 B3P0ON/B 终局（他方，只读记录）**：B3P0ON 18:50:28 全部完成（attempts=1 valid=[1]）；B3P0ONB 18:54:46 起、18:57:02 以「ENV-UNOBSERVABLE：rAF 节流未解除（rate=1.0/s）——测量环境不成立，中止本轮（非产品判定）」自行中止并退出。**跨支线观测**：F17 守卫把 18:55:31~32 F20 栈的核同口更替（8892→15064）记入其窗口 VIOLATION——即「共享面（核）自动配置重启也会落入他路测量窗口」，属跨线协同待议面（登记移交，非本批行动项）。

## 七、残余 / 当前不可判定

- 桥独立看护过渡（(b)）未 live；多守护竞速仍未验证（承 W10-5 残余 2）。
- diff UI 时延（9.4s）负载相关偏差：本窗内无法与静环境基线对极 → 建议静窗复测（不判红）。
- 18:33 invoke 超时事件无受控复现（瞬态已愈）；桥转发长尾（7.9s 级）复现条件未锁定（观测级）。
- 「未绑定模型」下真实模型回合可用性：本批所有回合均成功（含 task 子代理）⇒ 模型解析走 default 链生效；UI 横幅语义（提示级）维持。

## 八、证据清单（`test_reports/f21/r10/w7_1/`）

- 报告：本文件。
- 判据 JSON：`w7_a_terminal.json`（+`_a_detail.json`）/ `w7_b_diff.json` / `w7_c_search.json` / `live_observe_prepare.json` + `live_observe_green.json` / `w7_d_frames.json` / `a_turn_probe.json` / `b_send_diag.json` / `b_raw_sessiondiff.json`。
- 桥：`bridge_lifecheck.json` / `bridge_lifecheck_par5s.json` / `bridge_latency.json`。
- 环境：`env_rebuild_evidence.json` / `snapshots/{spawn_dev280,dev280_ready,dev280_shutdown,ports_before_shutdown,ports_after_shutdown,baseline_negcheck}.json` / `logs/kernel_4096_stdout.log`。
- 帧 ×8：`frames/w7_a_{after_root_round,final,other_expanded}.png`、`w7_b_{diff_list,diff_view}.png`、`w7_c_search.png`、`w7_d_{delegation_expanded,nav_into_child}.png`。
- 脚本 ×21：全程可复跑（`scripts/`，含探针、spawn、核启动、关闭、快照）。
- 跨批引用（红先证/资产）：w3_terminal/live/*、w4_diff/{red_raw_sessiondiff.json,red/*,probe_itemclick.json}、w5_search/p8_ui_repro_before.json、w10_5/runbook_transition.md。
- 新增登记：`test_reports/instances/OFFSET_REGISTRY.md`（v29 约定落点首建，W7-1 登记 offset 280 领用/释放 + F20/F17 现存面）。

## 九、三段交接

- (1) 过程：状态勘察（F20 占用面）→ 核 bootstrap → 桥 attach 核验 → baseline 负检查 → dev-280 spawn + 就绪两段 → 案 c（搜索）→ 案 b（diff；含初版脚本两次器械排障与夹具化）→ 案 d（委派 prepare+observe+帧）→ 案 a（终端，真实根+子+他会话回合）→ 桥生活检查 → 关闭 dev-280 + 全景快照。
- (2) 状态：**本批主任务全闭合**（四案全绿 + 桥检查全绿 + 收尾零残留）；残余登记见 §七（不阻断 W7 其余项）。
- (3) 结果：核 4096 / 桥 8770 / F20 dev-default 栈 / F17 B3 / 看护闸在留；我方实例零残留；W3~W6 四案修复在重建环境复验通过（可呈第六次验收材料）。

> s0401：本报告落 `test_reports/`（免检通行区）+ `test_reports/instances/`（证据域惯例）；核心资产零触碰。
