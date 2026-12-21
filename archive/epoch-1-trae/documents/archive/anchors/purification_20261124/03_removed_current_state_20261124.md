# 03 · 被替换的现状 / 现行约束原文（压缩前逐字，2026-11-24 锚点净化）
> **来源**：`D:\eureka_agent\current-note.md`（2026-11-24 净化前快照 sha256:`c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17`；143,228 B / 312 行 / CRLF）；本档承载「已压缩为基线段 / 现行约束段」的原文，供逐字复核；**不得据本档接续**，现行源 = `current-note.md`
> **抽离日期**：2026-11-24
> **保真声明**：以下为**原文搬运，未改写**（逐行逐字；换行统一 CRLF）
> **关联**：中枢登记 = `ANCHORSHISTORY.md` §四-11 ~ §四-20；物理归档 = `.trae/documents/archive/anchors/purification_20261124/`；现行源 = `current-note.md` 首屏

## frontmatter 现状键（4）与现行保留键（1）

| 原行 | 首 60 字符 | 字符数 |
|---|---|---|
| L5 | status_20261124_closure: "F34 + F701 + F701-a 已按人类 2026-11-2 | 229 |
| L6 | status_20261124_r18: "R18 root 显著优于旧核：new fix 811.4/976.0 vs | 241 |
| L16 | status_20261119_f702: "2026-11-19 F702-kernel-potential-rele | 432 |
| L31 | status_20261124_f41_closed: "2026-11-24 F41 已闭合（人类签收）：12/12  | 248 |
| L32 | status_20261124_disk_reclaim: "2026-11-24 磁盘止血与写面治理已闭合（程序级，非 | 891 |

status_20261124_closure: "F34 + F701 + F701-a 已按人类 2026-11-24 指令 program-level 闭合；F34 四锚 append；F701 FIXED gen18；F701-a FIXED gen9；anchor_validate PASS/block=0/warn=2；accepted residual 未伪填（F701-a ledger 52/25 原值保留）；不宣称技术全绿/全局闭合。"

status_20261124_r18: "R18 root 显著优于旧核：new fix 811.4/976.0 vs old 993.5/1144.8，p50 −182.1 CI[−286.6,−98.2]；修复 execution.py async join；B_bridge 629.1→481.0；child formal n21 FAIL(p95 2049.1, p50 209.8)；报告 test_reports/r18；key 泄露已脱敏、建议轮换；非全局闭合。"

status_20261119_f702: "2026-11-19 F702-kernel-potential-release 已立并 Homura 固定（v1.4；`.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json`，6 md sha 一致，anchor_validate=PASS/block=0/warn=6 legacy header）。36 点 / 6 波次 / 8 个[P]组 / MIS=12 / 令牌 25 / 覆盖 29/29；人类 [V]：V1=A（interrupt 接 TX4 14 字段）、V3=完整开放 shell + public/ OS 级只读（无审批门/无沙箱）、V4=B（task 默认异步+同步兼容开关）；V2(G07)/V5(G19) 待裁。执行门 = F701-a 闭合 + R15 收口，**未过不执行产品改动**；F702 三值=未闭合。"

status_20261124_f41_closed: "2026-11-24 F41 已闭合（人类签收）：12/12 工作包闭合；治理锚点 F41-MDLT-STATE-20261123-03（Homura ses_65mualtfevn7xqxhtch4izxq，target=.anchors/S5_现状对齐_2026-11-23-mdlt-closed.json）；装置 runbook v1.4.1/286 行 + 13 recipes + lib 31 例；接续项 8 项另立支线。"

status_20261124_disk_reclaim: "2026-11-24 磁盘止血与写面治理已闭合（程序级，非项目全局闭合）：工程 ≈139GB→≈70.0GB（test_reports 112.3→57.32GB、cherry 17.46→2.85GB、.eureka-self-iteration 1.91→0.92GB）；八条写面缺陷+两项残留全修（F1–F8 与 R1/R2），并落代码级天花板（dev/子进程日志 200MB×5、桥 events 8MiB×5 / stderr 5MiB×3 / archive 10 档、核日志 8MB×3、渲染层 maxFiles 20/30 计数型、IDE 快照 活跃 1GiB / 历史 128MiB / 全局 5GB、cold.db 2GiB 切库 + gzip 归档 20GiB、整房副本摘真相源后删箱 + 启动前置自清理）；正式通道 A 经 test_entry_adapter 五案全 PASS（207 例 22/66/98/9/12，wall 6.2/4.2/9.9/7.9/3.2s，无 overrun、orphans=[]）；A4 曾三次 BLOCKED(resource_avail_low / resource_rss_high) 属系统 avail<6144 与 vitest forks RSS，非测试失败，窗口回升后通过、未改阈值。事故：P1-B 误删 10 个被锚点引用日志，已在 6 档追加 18 条删除登记并改三形式引用匹配；f24 checklist 另补 1 处。未闭合：r15/r16/f17_r4 ≈8GB 判据证据未动、dev70/77 stdout ≈6.4GB 仅可压缩、baselines .json 清单无配额、cold 归档 20GiB 仅告警、整房箱创建者未定位、正式取证未覆盖 kernel_guardian 侧。留痕=20261121_模块0_磁盘空间止血与写面治理.md（+20261120_模块0_磁盘空间回收方案.md / 20261123 三份分域档）。"

## 现状块（3）

| 原行 | 首 60 字符 | 字符数 |
|---|---|---|
| L36 | > **2026-11-24 磁盘止血与写面治理（已闭合·程序级）**：① **体量** 工程 ≈139GB → **≈ | 1688 |
| L38 | > **2026-11-24 锚点闭合：F34 + F701 + F701-a（program-level；接受残余）* | 945 |
| L40 | > **2026-11-24 R18 主线（root 显著优于旧核；child p95 尾部 FAIL；非全局闭合）** | 1191 |

> **2026-11-24 磁盘止血与写面治理（已闭合·程序级）**：① **体量** 工程 ≈139GB → **≈70.0GB**（test_reports 112.3→**57.32GB**、cherry 17.46→**2.85GB**、.eureka-self-iteration 1.91→0.92GB；`D:` 可用 16.1→147.8GB，其中仅 ≈69GB 可归因本仓）。② **止血** P1-A 构建面 14.61GB / P1-B 证据域 17.70GiB / P3-A 8.14GiB / P3-B 2.18GiB / 整房副本 11.57GiB（10 箱，提取真相源 38.96MiB，10/10 `agents.db` quick_check=ok）/ dev-70 轮转段 4.335GiB（自指豁免）。③ **缺陷修复** F1 dev 日志轮转（含子进程 fd 自管）、F2 桥 events 轮转、F3 stderr 运行期多代轮转、F4 archive 配额、F5 磁盘水位门（WARN 8192 / REFUSE 2048）、F6 核日志框架、F7 **冷面端到端接线**（真机 dev-70：`outbox` 4,922 全 `published`、`cold.db` 4.46MB）、F8 渲染层计数型保留轴（20/30）；R1 子进程运行期轮转、R2 r95 断言漂移。④ **代码级天花板** 见 frontmatter；整房副本回收工具 `modules/模块0_核适配层/u0_reclaim_userdata_archives.py` + `start_dev` 启动前置自清理（fail-open，`EUREKA_RECLAIM_ON_START=0` 可关）；IDE 快照配额在 `sessionBaseline.ts`；cold 切库在 `cold/rotate.py` + `cold/archive.py`。⑤ **正式通道 A** 五案全 PASS（`test_entry_adapter`，207 例 22/66/98/9/12；证据 `test_reports/f40_test_adapter/runs/20261124T0236*`、`…02244*`）；A4 前三次 `BLOCKED(resource)` 属系统 avail/vitest forks RSS，非测试失败。⑥ **事故与更正** P1-B 误删 10 个被锚点引用日志（根因=引用匹配只认反斜杠），已在 6 档追加 18 条删除登记（append-only）并把匹配改为「反斜杠/正斜杠/纯文件名」三形式；f24 `checklist.md` 另补 1 处；`20261121` 档门禁自指误报一次已显式豁免。⑦ **未闭合** r15/r16/f17_r4 ≈8GB 判据证据、dev70/77 stdout ≈6.4GB（被引用）、baselines `.json` 清单无配额、cold 归档 20GiB 仅告警、整房箱创建者未定位、正式取证未覆盖 kernel_guardian。⑧ **不宣称** 项目全局闭合。task_id：P1-A `ses_df984ac41ffeLCPexftqd4zCAF`、P1-B `ses_df9848062ffexFryAsSxQg6u4P`、P3-A `ses_df94b5f39ffeo5Fq7KsaMeEpVC`、整房 `ses_df8b1692bffea77wBuSXezaKA7`、baselines `ses_df8b13a0bffeK4uLZ6cCmiZ2R9`、cold 切库 `ses_df8b11781ffememibCq4BVkUID`、自清理接线 `ses_df8950c1affe7wvcznF961tf5m`、取证 `ses_df4992cb7ffe1OGOmdoD7YAWyb` + `ses_df48f5fcbffehr554HCsxOwx0n`。

> **2026-11-24 锚点闭合：F34 + F701 + F701-a（program-level；接受残余）**：① 人类明确指令闭合三线；F34 四锚 append 闭合段（`已闭合（program-level, human directive 2026-11-24）`），accepted residual = O2/O3、G5/G8、D_DOM 触发/commit→paint、片墙过程违规、T1/T8 未重跑、B-old/A2 复用旧栈等；变更档 `.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`。② F701 固定锚点 gen17→18（FIXED `f2a67af3…`；note §十八 / tasks §三十三），status=`已闭合（program-level）`；accepted residual = P1 容量/就绪、D-T2、s0601 文本、renderer 挂载、M3/M4、baseline/W1 N=100、spec/topology/checklist 机械头仍 gen17/未闭合、child p95 尾部。③ F701-a gen8→9（FIXED `21d64ef0…`；note §十七 / tasks §十五），status=`已闭合（program-level）`；accepted residual = W1/TX/BP/IS/R14 尾、ledger 52/blocking25/STILL_NOT_ELIGIBLE 原值保留、child p95 尾部、P6 暂缓。④ `anchor_validate` PASS/block=0/warn=2（F701-a 两份 legacy AH-MISSING）；Homura 证据 `test_reports/homura_closure_20261124/**`。⑤ **不把 accepted residual 写成技术全绿**；产品/端到端/全局未闭合。⑥ 现状基线以 R18 为准：root 新核 811.4/976.0 vs 旧核同新桥 993.5/1144.8（n=21，显著）；child R18 p50 209.8。

> **2026-11-24 R18 主线（root 显著优于旧核；child p95 尾部 FAIL；非全局闭合）**：① R18 产品修复：`modules/模块i_EurekaProkaryon/session/execution.py` 的 `interrupt()` 在 terminal durable 后改为后台守护 join，202 不再同步等待 worker；`EUREKA_INTERRUPT_JOIN_SYNC=1` 回滚；`test_cancel`/`test_terminal_route`/`test_run_revival` 20/20 绿；变更档 `.trae/documents/20261124_模块0_R18停止时延内核join异步化.md`。② **root fix-arm**：F40 hard、真实指针、10n、V16 frozen predicate、n=21 PASS；**811.4 / 976.0ms**（p50/p95） vs 旧核 **993.5 / 1144.8**；p50 −182.1，5000 bootstrap 95% CI [−286.6,−98.2] 上界<0；p95 −168.8。③ 分段：A_kernel 495.0→268.7，B_bridge 629.1→481.0（−148.1），C_render 141.3→73.5；B_bridge 残差仍高于旧核 300.3。④ **child fix-arm**：正式 n=21，p50 **209.8**（R17 P5 207.3），p95 **2049.1**，3 尾 392.3/2049.1/2814.1；verdict **FAIL(p95>300)**；尾因跨进程分裂、低 avail 带/段位，非确定性产品逻辑，未改阈值。⑤ 报告：`test_reports/r18/R18_REPORT.{html,md}`、DATA/CSV、4 图；TBD=0/禁用词 0/不可比 0；root 811.4 与 child FAIL 同报。⑥ 安全：R18 早前误打印 `opencode.json` 泄露 DeepSeek key；已脱敏 20 处、残留 0（清单 `.trae/documents/20261124_模块0_R18密钥脱敏清单.json`），**建议轮换该 key**。⑦ 最终报告：`test_reports/r18/R18_FINAL_REPORT.html/.md`（R1–R18 总结归档版；Fig1 保留并按要求标注，Fig2 root 旧/新并标注旧核同新桥/新策略；Fig3/4 不入总报告）。⑧ 未闭合：child p95 尾部、B_bridge 残差、Delta 队头/停止确证量化；不宣称 F701-a/全局闭合。

## 现行约束块（3）

| 原行 | 首 60 字符 | 字符数 |
|---|---|---|
| L82 | > **2026-11-19 F702 已固定（v1.4；规划基线）**：① **四锚+FOLLOWUP 已 Homur | 461 |
| L88 | > **2026-11-15 F701-a N 口径裁决落账**：**N 不设产品硬上限**；本阶段实验/验收基线最高  | 547 |
| L225 | > **2026-11-07 追加（f26 疯狂档提示词与 G0 角色纪律）**：已落——狂奔档 = 指挥档关闭人类干涉 | 1029 |

> **2026-11-19 F702 已固定（v1.4；规划基线）**：① **四锚+FOLLOWUP 已 Homura 固定** `.eureka/.anchors/specs/F702-kernel-potential-release/`（sha 6/6 一致，anchor_validate PASS/block=0）；② **36 点 / 6 波次 / 8 个 [P] 组 / MIS=12 / 令牌 25 / 覆盖 29/29**；③ **人类 [V]**：V1=A（`interrupt()` 接 TX4 14 字段，消 503 双写路）、V3=完整开放 shell + `public/` OS 级只读（无审批门/无沙箱）、V4=B（`task` 默认异步 + 同步兼容开关）；V2(G07)/V5(G19) 待裁；④ **执行门 = F701-a 闭合 + R15 收口，未过不执行产品改动**；F702 三值=未闭合；⑤ 接续入口：固定区四锚 + `FOLLOWUP.md`；报告 v1.3 为证据源。

> **2026-11-15 F701-a N 口径裁决落账**：**N 不设产品硬上限**；本阶段实验/验收基线最高 **160**，N 档 `10/20/50/100/160`（每档 21），**N=200 不做**。**160 是产品级阈值设计语义（baseline/压测阈值），不是产品上限**：N≤160 强制 GPU/WebGL 收益极有限；N>160 更需折叠收纳而非硬件硬堆；160 用于防无界过度工程，超过 160 的真实问题留未来迭代。追溯：`MAX_SUBTREE_NODES=64` 非 Cherry 原生，是我们 F19 R4b 的 BFS 采集防御界（`useChildSessions.ts:30`；2026-10-06 变更档；2026-10-21 GN-004 已指出真实路径到不了 160）；已降为可配置采集安全界（默认 256 + 时间预算 + 显式截断 + 可续采），N=160 可达，N=200 不测。FPS 采用 60fps 目标 `p95 frame_time ≤16.7ms`、30fps 底线 `p99 ≤33.3ms` + long task/jank；不锁 60，不惩罚 >60。F701-a 仍未闭合；public 零写入；R14 未跑。

> **2026-11-07 追加（f26 疯狂档提示词与 G0 角色纪律）**：已落——狂奔档 = 指挥档关闭人类干涉版（禁止 question/对齐、未闭合不得终止/暂停；治理权委托边界按人类 Q1：资源自主处置不骚扰人类 / 契约变更自主决定视作预授权 / `public/` 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关人类裁决）；指挥/疯狂档均强制显式调用 `G0-zero-mask-meta-discipline-ritual`。G0 skill 四位置：①「点名锚定」保留在 SKILL.md（点名 lelouch/Zero/skill 名或别名 → 主线程 + 进度最大化 + 反元污染 + 防叶漂移）；②「主线程派遣义务」已按人类指令移入 `references/main-thread.md` §七（SKILL.md 本体仅留指针；主线程最大义务 = 委派 subagent；常规唯一例外 = 脚本脚手架只读查询/审计；current-note/G2·task_id 台账·人类信号出口属角色义务；纯胶水/瞬时单步与异常条款见 ref）；references 同步限定「单动作/单文件小改→自做」仅为只读/审计/纯胶水。Q2 裁定不改 `rules-7-b`。GN-004 两轮独立审查均**警示放行**（HARD=0）；机器面 GREEN `20 passed + 7 skipped` / `7 passed + 3 skipped`，红先证 `7/7` + `3/3` AssertionError。终态：四位置 SKILL.md `84A02468…1B9C`、references `2C16E0E0…5DFF`；证据 `test_reports/f26/prompt_segments_20261107/{segments_r5,sink_r4,segments_red_r4,sink_red_r4}`。变更档 = `.trae/documents/20261107_模块0_f26疯狂档提示词与G0锚定.md`（status=已完成，未升已关闭）。**live 未闭合**：真实 dev prompt 注入 / 疯狂档行为级（无 question、不暂停）待协同窗口。详见 `.trae/specs/f26-mode-switch-system/note.md §二十六`。

