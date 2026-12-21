# F20 活测波次报告 —— 批 3 通道 B（L-1~L-5）+ 批 4 B 组（P1'/P2' + CP-F20-3）

> 执行体：F20 活测波次执行者（本报告档）；波次 = dev 重启装载批 3 主进程代码 + OKM 提示词修订后的真实系统行为验证。
> 纪律：全判据机判（等值/计数/结构）；「当前不可判定」为合法结论；I7 器械自检 + I8 红先证两跑全案强制；探针零产品代码改动。
> 证据根：`test_reports/f20_live/wave/**`；复算命令均自 `D:\eureka_agent\test_reports\f20_live\wave\` 起跑（`python -X utf8 <脚本>`）。

---

## 〇、环境重启与快检

| 项 | 结果 | 证据 |
|---|---|---|
| 重启方式 | `python start_dev.py`（首跑经 bash 前台——**超时被 shell 终止连带杀 dev 树**〔事故 A-1〕；复跑改 `Start-Process` 分离启动成功） | `test_reports/start_dev_latest.log`（14:41:07 轮：清场杀旧 dev 21044 → +13.9s 端口全链路 → **+26.6s 里程碑：渲染层可交互**；14:48:54 二轮 dev 起后 +23.6s 里程碑复现） |
| ① CDP 9333 | 可达（prewarm 后 connect_over_cdp 0.8-2.9s） | `wave/envcheck.json` + 各探针 `prewarm` 字段 |
| ② 桥 8770 健康 | checkpoint health_check 200（「锚点已写入：health_check」） | `wave/envcheck.json` |
| ③ 核 4096 健康 | `/api/health` {healthy:true}；**核未重启，PID=27184 不变**（start_dev 检出已健康核沿用）⇒ `l3_probe.py KERNEL_PID_EXPECT=27184` 无需更新 | 同上；`Get-NetTCPConnection` owner 对账（IPv4 单栈单 owner） |
| ④ `/config` 三族提示词抽验 | Homura（403 字）/Geass（540 字）/GN-004（3720 字）三族 prompt **零命中**「不执行 bash / 不拉起其他代理 / 不访问网络」⇒ dev ensureReady 已同步批 2-B/OKM 新硬编码提示词 | 同上 `config_prompt_audit` |

**环境事故登记（A 组，全部如实）**：

- **A-1 dev 树被 shell 超时连带击杀**（14:46）：bash 工具 330s 超时终止 start_dev.py 前台进程树；桥/核因 detached 存活。处置 = `Start-Process` 分离启动（B-6 纪律的正确形态）。
- **A-2 桥 SSE 楔死 + 多桥漂移**（15:05 显形）：旧桥（PID 28036，10-05 21:17 起）占 8770 但 kernel-SSE 订阅楔死（`SSE 核订阅建立失败: KernelTimeoutError` 环 + cherry 侧 GlobalEventStream 连环 fail）——**根因旁证**：`e35-errsem-invalid` 慢性重试风暴（见 O-2）10 万级 53x 中止拖垮桥内 httpx 池。守护曾重拉 2 只新桥（32612/18420）但被挤到 **8773**（sidecar 错配）。处置 = 精准杀 4 只桥 PID（28036/25476/32612/18420）→ 守护 gen3 干净拉起 **PID 4496 占 8770**，SSE 首帧 ~1s 恢复，dev GES 15:12:48 connected。证据：`bridge_guardian_events.log`（15:12:46-47 respawn_ok + sidecar_ok）+ `wave/wdiag3.py` 双探（核 SSE 直连正常 / 桥 SSE 死→活对照）。
- **A-3 渲染层「active 会话重置效应」**（16:03 起反复）：列表 SWR 效应把活动会话打回旧会话 → 会话视图卸载 → **在途请求 abort → 回合起跑 11ms 即被 cancel**（核日志 `cancel + error=Aborted`，16:34:10 实锤一轮）。探针侧对策 = 「会话保持器」（`window.store.subscribe` 自动复位 dispatch；子视图阶段前关闭）——器械手法，登记于 O-4。
- **A-4 eureka 回合模型解析翻转**（17:05-17:12 之间，终结核 blocker）：核内 eureka（及 title 小模型）从 Cherry-deepseek/deepseek-flash 翻转至 **kimi-code-plan-cn/k3-256k（周配额耗尽 → stream error → 空回复）**。核配置文件 16:32 被并行支线（Madoka 编译产物）重写后 model 字段全空；但翻转时点晚于改写（09:04:20Z 仍 deepseek，09:12:48Z 已 kimi），核**不热加载**该文件（17:22 恢复写后 `/config` 仍 None、实测回合仍 kimi）。恢复须核重启——**本执行体自身会话运行于核 27184 上，无法自行重启核**（自杀操作）。恢复写已落（最小增量 `model: Cherry-deepseek/deepseek-flash`，备份 `opencode.json.bak_f20wave_172211`）待后续核重启生效。此为 P2'/G4 收口的直接阻断点。

---

## 一、任务 A：L-1~L-5 逐案结论表

| 案 | I7 自检 | I8 红先证（RED/GREEN） | **三值结论** | 证据摘引 | 复算命令 |
|---|---|---|---|---|---|
| **L-1 级联**（2bg+1fg，主 busy 中真实点击暂停） | 进程类 PASS（4 端口 owner 对账）/ 注入类 needle 核侧命中 / DOM 暂停钮=1 委派块=1 / 日志窗 212 行新行 | RFA（main busy）/ RFB（暂停钮在场）/ L1-cascade-log-childset 三组 red=PASS green=PASS | **红（部分）**：c1 核侧子树全 idle=✓（still_busy=[]）；c3 级联日志含完整 child id 集合=✓（`F20-E1 cascade stop` 1 行，tree⊇3 子 id，source=registry+kernel，busyTruth=ok，outcomes 3×`failed/human_aborted`）；**c2 cherry DB 子会话行=✗（2/3）** | `w1_l1_cascade.json` harvest；cascade tree=`[eefed3a12, eefed1af7, eefed308c]`＝全部 3 子；缺失行 = **fg 内联子会话 eefed1af7**（task part status=error〔中止〕；bg 两行 source=delegation 在场） | `python -X utf8 w1_l1_cascade.py` |
| **L-2 fail-close**（preload `interruptGovernanceChild('session_f20_fake_<rand>')`） | 进程类 PASS / DOM textarea 在场 / 日志窗新行 | L2-ok-false / L2-zero-post / L3-refused-log-reason 三组全 red=PASS green=PASS（其中 refused 行 reason 判据经五要素修正留痕：winston 字段平铺顶层，证据不变同窗复算） | **绿**：IPC `{ok:false}` + 桥零 POST（fake id 零行）+ 主进程 `F20-E2① stopGovernanceChild refused (fail-close)` 1 行含 `reason=no-mapping`；P2 泄漏 0 | `w2_l2_failclose.json`（fake=`session_f20_fake_quij0d`） | `python -X utf8 w2_l2_failclose.py` |
| **L-3 human_aborted 落账**（桥上交 advisory+bind GN-004+skip 免裁决 → 真治理子会话运行中 interrupt） | 进程类 PASS / 注入类种子 needle 命中 / 日志窗新行 | L3-ok-true / L3-human-aborted-ledger 两组 red=PASS green=PASS | **绿**：IPC `{ok:true}` + 协调器终态 `failed/human_aborted`（lifecycle before=running→after=failed(human_aborted)）+ **ledger 首腿结算** `execution_failed「人类中止（用户点击停止）」`（accepted→question_asked→human_approved〔actor=madoka 免裁决〕→dispatch_started→execution_started→execution_failed）+ 核 idle | `w4_l3_govstop.json`（child=`ses_eefd07ea8ffe…`，guard 过〔actor=祖先〕，桥治理端点首腿直接结算——与 L-4 无记录回收腿形成对照） | `python -X utf8 w4_l3_govstop.py` |
| **L-4 统一停止通道**（task 子会话无治理提交，手动 interrupt） | 同上（进程/注入/日志窗） | L4-ok-true / L4-failed-human-aborted 两组 red=PASS green=PASS | **绿**：IPC `{ok:true}` + 终态 `failed/human_aborted`（**非 unknown**——RED 基线=修前 unknown，反事实断言 `state==unknown` 如期 AssertionError）+ 核 idle + 桥日志双 POST 形态（治理端点 1〔`{ok:false} 无上交记录`〕+ 会话流端点 1〔**C 项核真相腿回收**〕）| `w3_l4_taskstop.json` l4 段（child=`ses_eefd2aa3effe…`，P2 coordinatorState=idle→stopping，P1 completed state=failed ok=true） | `python -X utf8 w3_l4_taskstop.py` |
| **L-5 abort 持久化**（主会话流式中真实点击暂停 → +5s 查） | 进程类 PASS / 注入类 needle 命中 / DOM 暂停钮在场 / 日志窗新行 | L5-mapping-persisted / L5-persist-log 两组 red=PASS green=PASS | **绿**：中止后 **5s 内** agents.db `agent_session_id` == 核 sid（R1 实测 null 的反面）+ 主进程 `F20 R1-F1 cancelled-turn mapping persisted` 落盘 1 行 | `w5_l5_abortpersist.json`（kernel_sid=`ses_eefc8b12dffe…`，mapping_at_5s 等值） | `python -X utf8 w5_l5_abortpersist.py` |
| **L-3b succeeded 竞态**（B 项扩面） | — | — | **主判据绿 + succeeded 变体当前不可判定**：(a) `ok:true 不误报` 三立（w4 已终态查询 running→failed 竞态形态 + w4c **终态短路**形态：已终态 failed 的 stop 查询 → ok:true + 状态不变 + **零桥 POST**）；(b) **succeeded 自然完成变体构造阻断**——GN-004 子会话模型 kimi-k3 周配额耗尽（核日志 `AI_APICallError: weekly usage limit`，空回复），`execution_succeeded` 不可达；且结构性发现：advisory+bind_agent=GN-004 落**文件写效验证**分支（baseline 空 ⇒ 恒 `execution_failed「目标文件不存在：」`），结论回传分支仅匹配 `submission_type=='GN-004'` | `w3_l4_taskstop.json` l3b 段 / `w4_l3_govstop.json` l3b 段 / `w4b_l3b_redo.json`（两跑）/ `w4c_terminal_shortcircuit.json` | `python -X utf8 w3_l4_taskstop.py` / `w4c_terminal_shortcircuit.py` |

**L-1 c2 红的机制归因**（产品发现，非器械问题）：task 子会话的 cherry 登记点 = **task 完成时**（bg 者经 delegation 路径在 spawn-return 登记 ⇒ 有行；fg 内联者在完成时登记 ⇒ 中止即无行）。E1 级联的 kernel 腿已补偿**停机面**（该子会话被停、cascade tree 含它），但**登记面**残留「出生-登记分叉」形态（D1 族残余，fg 路径）。修复归属建议：fg 子会话出生登记（D1 镜像补齐或 delegation 路径前移）。

---

## 二、任务 B：P1'/P2' 四步闸门逐格 + CP-F20-3

> 承载案：`w6_p1p2.py`（多子会话并发 + 真实点击暂停 + F16-E3-1 呈现面仪器：element-timing marker×2 + `blink.user_timing` 时钟桥 + `Display::DrawAndSwap` 送显帧轴 + rAF 驱动 + dev 窗口可见门 + focus emulation）。
> ⚠️ **证据覆盖事故（O-7）**：16:52 绿态详档 JSON 被后续重跑同档名覆盖（防覆盖教训适用于绿态）。下表 P1'/G2/G3 引 = 执行器控制台记录（时间线在案）+ `w6_salvage_1652.json`（持久层抢救：主进程日志 212 行窗口含 cascade 1 行 + F20 R1-F1 1 行；核侧 3 子会话全 idle；DB 3 行 delegation 在场）。

| 闸门 | 判据（spec §5.1/§八） | 结果 | 证据摘引 |
|---|---|---|---|
| I7 前置 | DOM 锚点>0 ∧ 送显帧>0 ∧ paint 条目>0 ∧ 时钟桥一致(<20ms) | **PASS（P1' 面）**：委派块/暂停钮在场（就绪态）；送显帧 **666**；paint 条目 **2**（marker A/B）；时钟桥 offsets=[89080593.225, 89080593.239] **互差 0.014ms** | 控制台记录 + salvage |
| **G1 = P1'** | 2s 感知窗内「停止中/正在委派/运行中」滞留收敛为 0 且经送显帧证明已上屏 | **绿**：收敛 **t=0.585s**（2s 窗内；连续两拍 stall=0）；marker A/B 上屏判定 `ok`（element-timing paint → 帧轴首帧 ≥ t_paint）；终态后 stall 计数 0；I8 P1-convergence-2s 与 P1-onscreen-frame 两组 red=PASS green=PASS | 同上 |
| **G2** | 核端全子会话 idle | **绿**：3 子会话 + 主会话全 idle（16:52 判定 + salvage 复核 17:25 仍全 idle） | salvage `kernel_now.all_idle=true` |
| **G3** | 事务/协调器全 human_aborted | **绿**：cascade outcomes 3×`{state:failed, reason:human_aborted}`（16:52 判定；cascade 行 salvage 在场） | salvage `cascade_lines`=1 |
| **G4 = P2'** | 主视图（委派区）与子视图同终态 + 双面上屏 + M(C)/H(C) 同窗对账 | **当前不可判定**（两次构造失败）：① 16:52 跑停点过早——委派 DOM 未物化（deleg=0/0）⇒ 子视图无入口（就绪谓词已修正恢复 deleg_ok 必要）；② 复跑被 **A-4 阻断**（eureka 模型翻转 kimi 配额死 ⇒ 主回合空回复 ⇒ 多子会话场景不可构造，两跑实证 0/3 子会话） | `w6_p1p2.json`（末跑阻断态）+ A-4 |
| **CP-F20-3 跃迁** | G1∧G2∧G3∧G4 四要件 | **当前不可判定**（G4 缺；G1-G3 全绿已立） | — |

---

## 三、观察项登记（呈主线程/人类）

| # | 观察 | 性质 | 证据 |
|---|---|---|---|
| O-1 | 桥守护 respawn 端口漂移：8770 被楔死旧桥占用时，重拉新桥 fallback 至 8773 且 sidecar 错配（守护只认 8770 的健康 → `detect_occupied_no_health` 循环） | 环境/守护行为（建议：respawn 前先清占口死桥） | `bridge_guardian_events.log` 15:05-15:12 |
| O-2 | `e35-errsem-invalid` 慢性重试风暴：桥日志 **100,395 条** interrupt POST（2026-09-30 起，~118/min 活跃期），核侧每条产 500+ERROR；驱动源未定位（F19 E35 fixture 残留，非本波产物）；疑为桥资源楔死诱因之一 | 慢性环境病（呈 F19/主线程） | `bridge.log` 统计（wave 探针复算） |
| O-3 | fg task 子会话中止无 DB 行（L-1 c2 红根因；登记点=完成时） | 产品缺口候选（D1 族残余） | `w1_l1_cascade.json` |
| O-4 | 渲染层 active 会话重置效应（SWR 列表效应打回旧会话 → 在途回合 abort 于起跑 11ms） | 产品行为缺陷候选（渲染层/F19 域）；本波以 keeper 器械手法绕过 | 核日志 09:34:10 cancel 行；w6 系列 |
| O-5 | eureka 模型解析翻转（kimi 周配额死）+ 核配置 16:32 被并行支线编译掉 model 字段 + 核不热加载 | 环境阻断（本波 P2' 直接受阻）；恢复写已备份落盘待核重启 | 核日志 09:12:48+；`opencode.json.bak_f20wave_172211` |
| O-6 | 子会话治理 checkpoint 上报打到 **8771**（自迭代谱端口）——runtime_ports.json 谱系污染嫌疑 | 待查（F21/E59 谱系） | w6 17:02 轮子会话消息 |
| O-7 | **绿态证据覆盖事故**：16:52 w6 详档被同档名重跑覆盖（防覆盖教训应及于绿态；已抢救持久层部分 + 控制台记录在案） | 流程缺陷（本执行者），登记不掩 | `w6_salvage_1652.json` |
| O-8 | kimi-k3 周配额耗尽阻断 GN-004 自然完成构造（L-3b succeeded 变体） | 环境资源 | 核日志 stream error |
| O-9 | 模型行为断崖：计数任务 12,000 内顺从 / 40,000 级「讨价还价」拒做（三选一反问） | 探针设计约束 | w6 17:01/17:02 轮 |
| O-10 | 会话创建 UI 多形态失效（浮层拦截/按钮视口外/点击静默无效）——apiServer HTTP 直建 + redux dispatch 兜底可行且等价 | 器械手法沉淀 | w6 系列 steps |

## 四、阻断如实申报

1. **P2'/G4 与 CP-F20-3 收口被 A-4 阻断**（eureka 模型解析 → kimi 周配额耗尽；恢复需核重启；本执行体自身运行于核上不可执行）。G1-G3 已全绿立证。**建议**：核重启（装载已备份的 model 恢复）后单跑 `w6_p1p2.py` 补 G4（脚本已修正：deleg_ok 就绪必要 + 竞态窗加大 + keeper 机制）。
2. 16:52 绿态详档不可全量复算（O-7）；控制台记录 + 持久层抢救档在案，P1' 判定链（收敛时点/帧数/paint/时钟桥）数字完整可查。

## 五、产物清单

- 探针与原始观测：`test_reports/f20_live/wave/`（wlib.py 共享库 + w0~w6 脚本 + wdiag* 诊断 + 各案 JSON 证据 + w6_salvage_1652.json + wrecon/wcleanup）
- 环境证据：`envcheck.json`（四项快检）；`start_dev_latest.log`；`bridge_guardian_events.log`
- 本报告：`evidence/wave_live_report.md`
