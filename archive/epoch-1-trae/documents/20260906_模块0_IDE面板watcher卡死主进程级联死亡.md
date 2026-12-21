---
timestamp: "2026-09-06 00:55:00"
issue_id: "模块0-20260906-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/treeList.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/gateState.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelBridge.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/fileViewGuard.ts"
affected_modules: ["模块0", "模块8"]
---

# F7：IDE 面板 watcher 卡死主进程 → 核/桥接级联死亡（T16 活体观察窗口发现）

## 第一章：问题分析

### 问题现象（人类活体原话，2026-09-06 00:2x-00:4x）

「IDE 右侧看到了，点开也能展开，但非常卡。整个 cherry 和 ide 都显得非常卡。几乎无法操作。
点一下就一直完全卡死，经历漫长等待。」——T16 活体观察窗口①F6 观察中爆发，活测中断。

### 故障链重建（全部有运行时证据，按时间序）

| 时刻 | 证据 | 事件 |
|------|------|------|
| 00:19:16 | app.log `ide-panel root watcher started root=d:/eureka_agent` | 人类打开 IDE 面板 → chokidar 开始监视**整个工程根** |
| 00:19:42→48 | app.log `GET /session_... durationMs=5463`（常态 2-6ms） | 主进程事件循环被扫描阻塞 5.4s |
| 00:19:48 | app.log `Uncaught Exception: Invalid package d:\eureka_agent\vscode\extensions\css-language-features\server\test\pathCompletionFixtures\src\data\foo.asar` | 扫描触到 vscode 测试 fixture 的 `.asar` 路径，Electron asar 化 fs 抛未捕获异常 |
| 00:20:34→51 | app.log `GET /session_... durationMs=17307` | 主进程阻塞 17.3s——「点一下卡死，漫长等待」的直接对应 |
| ~00:20:51 后 | app.log 此后停更；当前 5173/23334 均无监听 | Cherry 主进程死亡（uncaught 致死 vs 人类关窗，部分不可判定） |
| 00:22:30 | bridge.log `[WARN] SSE 桥接核读取异常 ReadError` → `断流（kernel_error），1.00 秒后第 1/3 次重连` | 核（4096，主进程子进程）随主进程死亡 → 桥接 SSE 断流 |
| 00:22:30 后 | bridge.log 停更；当前 4096/8770 均无监听、进程 15968/20784 均不存在 | 桥接 3 次重连无果后死亡（08-28「桥接死亡」事故复发，本次有部分日志） |

### 根因分析（file:line 证据链）

**RC-1（主因）：watcher 监视范围 = 整个多仓工程根，扫描在 Electron 主进程内执行。**
[idePanelIpc.ts](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts#L132-L136)
`chokidar.watch(root, …)` 的 root = 会话 `accessible_paths` = `d:\eureka_agent`；ignore 仅按目录名
滤 `node_modules/.git/dist/build/out/coverage/.next`（[treeList.ts L17](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/treeList.ts#L17)）。
实测（`sandbox/t16_lag_probe.py`）：滤后仍剩 **34,936 文件 / 7,269 目录**——含 vscode/ 全仓、
opencode/ 全仓、cherry-studio/ 旧复制、cherry-studio-v1.9/、`.nodejs/` 整个 Node 发行版、
skill_tune_env/ 等。chokidar 初扫 + 每目录 watch 句柄注册在 Electron 主进程事件循环上执行
→ 全部 IPC/API 请求排队（durationMs 5463/17307 实证）→ 整个 Cherry 卡死。

**RC-2（致命放大器）：`.asar` 后缀路径触发 Electron asar 化 fs 的未捕获异常。**
vscode 仓测试 fixture 存在 `foo.asar` 路径；Electron 主进程的 fs 被 asar 补丁接管，对任何
`.asar` 路径的 stat 按 asar 包解析、解析失败同步抛 `Invalid package`——chokidar 扫描路径上
未捕获（app.log Uncaught Exception 实证）。主进程稳定性被直接击穿。

**RC-3（次级，死锁放大器）：门控求值对全部历史治理子会话逐个串行 HTTP 反查，无缓存无短路。**
[gateState.ts createSessionRegistryGateSource L285-309](file:///d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/gateState.ts#L285-L309)：
对每个 `parent_session_id != null` 的行（当前 **52 条**，含全部历史终态子会话）逐个
`await queryChildStatus`（桥接 HTTP，超时 5s）。桥接死亡场景下本机单次拒绝连接实测
**~2.05s**（curl/urllib 双测一致），一次门控求值 = 52 × 2.05s ≈ **106s 串行等待**——
桥/核死亡后的「一直卡死」由本项承载。（桥接存活时单次 ~ms 级，00:19:16 两条 200 实证。）

**已排除（测量证伪，勿重复踩）**：

- E18 基线捕获（sessionBaseline）：等价物实测 2000 文件 read+MD5 仅 0.9s（本机 SSD），
  非本轮主因；但「新会话首条消息内联 await 全树扫描」的设计仍登记为观察项。
- H1 stat 扫描等价物实测 0.9s——**重的是 7269 个 watch 句柄注册与事件持续处理，不是 stat 本身**。
- 门控 10s 轮询（GATE_POLL_INTERVAL_MS）：`startPolling` 生产环境无调用点（仅测试），已排除。
- bridge.log 等根内文件 churn：观测窗内 5s 零写入，非稳态主因。
- 渲染层 trace/terminal 帧：有 200ms 批合并 + 上限截断（idePanelStore TRACE_MAX/TERMINAL_MAX），非主因。

### 为什么会发生（设计层归因——不是纯编码失误）

三个根因同源：**T12/T13 设计期的三个隐含规模前提，在真实工作区上全部失效**。设计本身在其
前提域内是自洽的；前提是错的，因为本工程的工作区不是普通项目。

| 隐含前提 | 前提在普通项目下 | 本工程现实 | 失效后果 |
|----------|------------------|-----------|---------|
| P1「监视会话工作区全树是廉价的」（E14：roots = accessible_paths 全量 watch） | 工作区=单仓几千文件，chokidar 扫描秒级、句柄数千可承受 | accessible_paths = `d:\eureka_agent` 是**多仓超根**：内嵌 vscode/opencode/cherry×2 四个完整仓 + `.nodejs` 整个 Node 发行版 + 工具目录，滤后 34,936 文件/7,269 目录 | 扫描与 7k+ watch 句柄注册全在 Electron 主进程事件循环上 → 全部 IPC 排队 5-17s（RC-1） |
| P2「工作区里不会出现平台陷阱文件」 | 普通项目没有 `.asar` 后缀路径 | 参考仓 vscode/ 的测试 fixture 里恰好有 `foo.asar`；Electron 主进程 fs 被 asar 补丁接管，任何 `.asar` 路径的 stat 都被当 asar 包解析、失败即同步抛 | Uncaught Exception 直击主进程（RC-2） |
| P3「向权威逐条反查是廉价的」（E17 门控 freshness-first） | 治理子会话是个位数且桥接常活 | 子会话**单调只增不减**（52 条且每次探针都新增），桥接是单线程 Python 且会死；本机拒绝连接实测 2.05s/次 | 桥死场景一次门控求值 = 52×2.05s ≈ 106s 串行空等（RC-3） |

**结构性放大器（T13 架构选择的副作用，非失误）**：watcher 跑在 Electron **主进程**——即
承载全部 UI IPC 的那个进程。这是 T13 的简化决策（fs + IPC 同进程，少一层转发），其副作用是
「面板文件监视」与「整个 App 响应性」之间没有隔离边界：文件系统一饱和，全 App 冻结。

**为什么测试没拦住（流程层归因）**：T13/T14 全部机械化测试（main 155/renderer/browser/模块8）
都在**临时小目录**（几十文件）上构造——P1/P2/P3 在测试尺度下全部成立，测试必然全绿。
设计书 E1.4 翻车点清单只枚举了「标准噪音」（node_modules/构建产物），没有「工作区本身是
多仓超根」这一项。这类缺陷按设计只能由活体终审暴露——spec §四「机械化测试仅为前置闸门，
设计缺陷由整体人类活测终审」正是为此设闸；本轮活测在预期闸门内把它暴露出来，流程起作用了。

### 修复步骤如何解除问题（机制对应关系）

| 步骤 | 解除的机制 | 不能解除的 |
|------|-----------|-----------|
| S1 watcher error 兜底 | 斩断 RC-2 的**致死路径**：asar 类同步抛被 watcher 'error' 事件/try-catch 吸收，主进程不再被击穿 → 级联死亡链（主死→核死→桥死）从源头拆除 | 卡顿本身 |
| S2 ignore `**/*.asar` | 消除 RC-2 的**触发面**：asar 化 fs 永远看不到这些路径（与 S1 双保险） | 卡顿本身 |
| 方案 A 缩小监视范围 | 消除 RC-1 的**质量**：35k→约 5k 文件，扫描从数十秒降到亚秒级，watch 句柄 7k→1k；同时把 P2 的触发源（vscode/）整体移出监视面。**功能零损失**：被移出的全是参考资产（AGENTS §4.2：vscode/ 零改动、opencode/ 基线零改动），agent 的实际工作面（cherry-studio-v1.9/src、modules/、.trae/、public/、sandbox/、.anchors/）全部保留监视 | 「主进程承载 watcher」的隔离缺失仍在（只是剂量降到无害） |
| 方案 B watcher 移出主进程 | 消除 RC-1 的**耦合**而非质量：哪怕 35k 扫描也在 utilityProcess 里跑，主进程免疫；同时天然获得 RC-2 的进程隔离 | 工程量；T13 接线要重构（帧转发/生命周期/错误边界） |
| 次级项（终态预过滤 + 短 TTL 缓存 + 并发+短超时） | 消除 RC-3 的 **O(N) 串行网络**：52 次串行 → Promise.all 并发 + 每次 1s 短超时——桥死时总成本从 106s 降到 ~2s（并发拒绝），桥活时 ms 级不变；几秒 TTL 缓存折叠同窗重复求值 | 子会话只增不减的账本形态本身（登记观察项） |

一句话：**A 治「量」、B 治「耦合」、S1/S2 治「致死」、次级项治「串行空等」。**
A+S1+S2 后卡死与死亡链全部解除；B 是把「剂量的无害」升级为「结构的无害」，属可延后的架构项。

- T16 活体观察窗口**整体阻断**：四进程当前三死（5173/23334/4096/8770 均无监听），活测无法继续。
- F6 观察项①已获得部分答案：IDE 面板入口**可见、可点开展开**（α 可发现性/β 运行时未渲染两假设倾向证伪），但「卡死」使 γ 预期落差判定中断。
- 不修则重启后面板一开即复发（watcher 随 panel 打开/watchRoots 必然重启扫描）。

## 第二章：修复方案（~~待人类裁决~~ → 已裁决，见下）

### 人类裁决记录（2026-09-06 00:5x，冻结前提）

**裁决：方案 A / B / C / 仅 S1+S2 均不批准。watcher 是核心设计。**

- watcher 的四职责（E2 磁盘真相感知 / E6 双源完备 / E7 冲突检测数据源 / ④-5④-6
  机械化基础）与全量监视语义**不可删、不可有损收窄**——「缩小监视范围」类方案
  方向本身被否决。
- 处置：**独立立项、分裂支线**——「F7 支线：watcher 第一性原理极致优化」，
  走 s0101（需求闭合结构化）→ s0102（多方案对抗生成）→ s0103（融合收束）流程，
  由 parallel-sub-agent 并行生成倾向性明显不同的方案。
- 立项文档：[20260906_模块0_F7支线立项_watcher第一性原理优化.md](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线立项_watcher第一性原理优化.md)。
- 本文档（F7 故障分析）转为支线的**输入契约**：故障链证据、RC-1/RC-2/RC-3 根因、
  设计层归因（P1/P2/P3 前提失效）全部冻结，支线方案必须逐条回应。

### 原方案存档（被否，保留为决策史）

**止血（不含语义取舍，任何方案都应包含）**：

- S1：watcher 事件/error 回调兜底——`.asar` 类异常不得 uncaught 击穿上主进程
  （`watcher.on('error')` + 扫描路径异常吞噬）。
- S2：ignore 清单追加 `**/*.asar`（asan 化 fs 触发面归零）与 `.nodejs` 等环境目录。

**方向取舍（须裁决）**：

- 方案 A（最小止血）：ignore 扩展为「目录名 + 工程根特定顶层目录」双层——
  参考资产仓（`vscode/`、`opencode/`、`cherry-studio/` 旧复制）与工具目录
  （`.nodejs/`、`skill_tune_env/`、`.opencode/`、`.pytest_cache/`、`.dbg/`）整体不监视。
  监视面收敛到 agent 实际工作面（cherry-studio-v1.9/src、modules/、.trae/、public/、
  sandbox/、.anchors/ 等），预计监视规模从 35k 降到 5k 量级。
  代价：参考仓改动不再出现在面板树/fs-event/基线中（agent 对 vscode/ 本就零改动，
  opencode/ 仅 S1 定向修复过一次）。
- 方案 B（根治）：watcher 移出主进程（utilityProcess / fork 子进程承载 chokidar，
  帧经 IPC 转发）。主进程免疫扫描阻塞，工程量明显更大，涉及 T13 既有架构改动。
- 方案 C：A 止血 + B 登记为后续架构项（T18 后立项）。

**次级项（随本批或登记）**：门控求值 52 子会话串行反查 → 终态子会话预过滤 +
快照级缓存（几秒级 TTL），桥接死亡时快速 fail-closed 而非 106s 串行空等。

### 风险评估

- 方案 A 改变树/基线/fs-event 的可见范围——E1.2/E14/E18 的「工作区」语义收窄，
  属设计语义取舍 → 必须人类裁决，不得自行拍板。
- S1/S2 为纯防护，无语义取舍。

## 第三章：实现步骤

（待裁决后填写）

## 第四章：预期效果

- **验证方式**：修复后重启 dev → 开面板 → 主进程 durationMs 无秒级尖刺（app.log 对账）
  + 全量回归无损（main/renderer/browser/模块8 四套件）+ 人类活体复测四观察项。
- **红归因锚三件套（本轮红证据已齐）**：
  - 缺陷栈：app.log 00:19:48 `Uncaught Exception: Invalid package …foo.asar`（stack 在案）；
  - 日志行：`root watcher started 00:19:16` → `durationMs 5463/17307` → bridge.log 00:22:30
    SSE kernel_error → 三进程死亡现状；
  - 状态快照：监视范围 34,936 文件/7,269 目录实测（t16_lag_probe.py）；门控 52 子会话
    × 2.05s ≈ 106s 实测（t16_lag_probe2.py）；基线清单 ~429KB×10（2000 文件截断帽在案）。
- **回滚方案**：改动限 idepanel 服务文件，git 单文件回退即可。

## GN-004 审查记录

- **F7 支线 V0 审查（2026-09-06，四方案+融合定稿）**：**CAUTION-PASS 零阻断**——硬性红线全过（融合真实/裁决忠实/越界已申报且属实/红锚因果链成立/测试矩阵无过饱和/推演实证分离诚实/断言面零放宽设计/风险承袭完整/流程合规）；关键独立实证：chokidar v4 ignore 死参数 + 逐目录句柄 + crawl 期 stat 先于过滤三条在 node_modules 源码级复核属实；帧契约零变更与 E17 谓词不动逐字核实。观察项 5 条：A-1（β 三处现状退化未显式告知人类本批不修→已补入定稿 §十-2b 随 V0 呈现）/C-1（chokidar 依赖处置未声明→已补入 §十-2c）/I-1（台账 agent id 缺失扫描前置不可判定）/I-2（α/γ timestamp 与 issue_id 唯一性瑕疵）/I-3（台账状态不同步→已修正）。复审纪律：B0（V1 打包裁决）/B6（V2 G0 量化）两节点完整独立复审。
