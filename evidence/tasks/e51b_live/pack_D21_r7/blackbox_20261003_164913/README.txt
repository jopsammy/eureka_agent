eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-03T08:49:13.477Z
主进程 uptime: 00:09:48
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=354ms，T_path_ok=1500ms，判定时刻 2026-10-03T08:49:13.477Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-03T08:49:12.749Z（reportAge=728ms）
页面可见性: hidden，白屏嫌疑: 否
渲染层 PULSE AGE: 354ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 106 次，最长 602ms，p50=100ms p99=585ms（长任务时长分位口径）
hydration 时刻: 2026-10-03T08:40:47.988Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:49:13.255Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-03T08:49:13.255Z
链位 3 桥 BRG: ACTIVE，末次应答 16ms，asOf 2026-10-03T08:49:13.255Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:49:13.255Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T08:49:13.255Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:49:13.255Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-03T08:49:13.255Z
桥 BRG: ACTIVE，末次应答 16ms，asOf 2026-10-03T08:49:13.255Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:49:13.255Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T08:49:13.255Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-03T08:40:05.877Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-03T08:40:05.243Z
U1: IDLE，末次活动 2026-10-03T08:37:04.344Z
U2: IDLE，末次活动 2026-10-03T08:38:27.704Z
U3: IDLE，末次活动 2026-10-03T08:36:26.033Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-03T08:49:12.749Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 5 条，采样口径=recent_main_fallback
  - 核=ses_eff0d344effeqb4Jus51Pf6oMe 行=session_1791017274513_6gzsn469f 统计 modules 下 .py 文件数/delegation/succeeded
  - 核=ses_eff0c4e08ffezTvopLM1VuUYW1 行=session_1791017333395_vygtwom19 统计 modules 下 .py 文件数/delegation/succeeded
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1791016941651_9svpnzo4g 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1791016941626_lnnjcngue 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1791016941598_jx1lx0rj0 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eff1247d5ffei85JfujOxfIgWB#2 ses=ses_eff1247d5ffei85JfujOxfIgWB admitted=1791016964593 送模型=1791016964737 差=144ms step=1 首工具=null end=1791016969336(stop)
  - ses_eff1247d5ffei85JfujOxfIgWB#3 ses=ses_eff1247d5ffei85JfujOxfIgWB admitted=1791017271074 送模型=1791017271242 差=168ms step=2 首工具=1791017274020 end=1791017294732(stop)
  - ses_eff0d344effeqb4Jus51Pf6oMe#4 ses=ses_eff0d344effeqb4Jus51Pf6oMe admitted=1791017274623 送模型=1791017274825 差=202ms step=4 首工具=1791017277330 end=1791017291475(stop)
  - ses_eff1247d5ffei85JfujOxfIgWB#5 ses=ses_eff1247d5ffei85JfujOxfIgWB admitted=1791017303761 送模型=1791017303919 差=158ms step=1 首工具=null end=1791017307966(stop)
  - ses_eff1247d5ffei85JfujOxfIgWB#6 ses=ses_eff1247d5ffei85JfujOxfIgWB admitted=1791017316874 送模型=1791017316998 差=124ms step=1 首工具=null end=1791017323201(stop)
  - ses_eff1247d5ffei85JfujOxfIgWB#7 ses=ses_eff1247d5ffei85JfujOxfIgWB admitted=1791017331857 送模型=1791017331961 差=104ms step=2 首工具=1791017332918 end=1791017339228(stop)
  - ses_eff0c4e08ffezTvopLM1VuUYW1#8 ses=ses_eff0c4e08ffezTvopLM1VuUYW1 admitted=1791017333553 送模型=1791017333691 差=138ms step=2 首工具=1791017336966 end=1791017336994(stop)
  - ses_eff1247d5ffei85JfujOxfIgWB#9 ses=ses_eff1247d5ffei85JfujOxfIgWB admitted=1791017348074 送模型=1791017348242 差=168ms step=1 首工具=null end=1791017352056(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/706（截断 642），根 37 个，深度不可判（孤儿/环）0 个
  -  session_1791016858124_bigpsiraz 核=ses_eff1247d5ffei85JfujOxfIgWB origin=user status=idle name=未命名
  - # session_1791017333395_vygtwom19 核=ses_eff0c4e08ffezTvopLM1VuUYW1 origin=delegation status=succeeded name=统计 modules 下 .py 文件数
  - # session_1791017274513_6gzsn469f 核=ses_eff0d344effeqb4Jus51Pf6oMe origin=delegation status=succeeded name=统计 modules 下 .py 文件数
  - # session_1791016941726_w3k840knq 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791016941718_slvvefea6 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791016941709_uciv4u6ly 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1791016941702_uvlgn2m2n 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1791016941695_7k1kq0180 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791016941686_aoe2js99r 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791016941678_hul04n1js 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1791016941668_tg9j42xzd 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1791016941660_k8pvymjey 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 23 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eff1247d5ffei85JfujOxfIgWB [kernel] idle→busy @1791017331961（session.status）
  - ses_eff0c4e08ffezTvopLM1VuUYW1 [lifecycle] null→spawned @1791017333393（subagent-start）
  - ses_eff0c4e08ffezTvopLM1VuUYW1 [kernel] null→busy @1791017333691（session.status）
  - ses_eff0c4e08ffezTvopLM1VuUYW1 [lifecycle] spawned→finished @1791017337001（subagent-finish）
  - ses_eff0c4e08ffezTvopLM1VuUYW1 [kernel] busy→idle @1791017337002（session.status）
  - ses_eff1247d5ffei85JfujOxfIgWB [kernel] busy→idle @1791017339466（session.status）
  - ses_eff1247d5ffei85JfujOxfIgWB [kernel] idle→busy @1791017348242（session.status）
  - ses_eff1247d5ffei85JfujOxfIgWB [kernel] busy→idle @1791017352335（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=615 p50=681 p99=682 max=682 B
  - message.updated: n=78 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=36 min=615 p50=691 p99=839 max=839 B
  - session.status: n=57 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=24 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 1370
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=294ms p95=294ms max=294ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 10
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_eff1247d5ffei85JfujOxfIgWB 但结构父=session_1791016858124_bigpsiraz（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_eff1247d5ffei85JfujOxfIgWB 但结构父=session_1791016858124_bigpsiraz（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_eff1247d5ffei85JfujOxfIgWB 但结构父=session_1791016858124_bigpsiraz（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_eff1247d5ffei85JfujOxfIgWB 但结构父=session_1791016858124_bigpsiraz（非父冒充父身份——§5.5 越权信号）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 387，首行 seq 100，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 183 / 聚合 1030（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: FAILED，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 505ms
渲 RND: ACTIVE，就绪耗时 505ms
监 WCH: UNKNOWN，就绪耗时 —（全程未获就绪判定）

阈值配置快照（probes.schema.json @1.1.0）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否

帧预算口径（1.8.0 E57）
--------------------
v2 四节（tree/stateTimeline/envelopeMetrics/anomalies）计入: getSnapshot（IPC 按需）/ ring 崩溃前落盘 / 导出包
渲染帧（runPanelTier 500ms 周期帧）: 剥离四节不计入——48KB 渲染帧哨兵对 v2 节零增量（契约四节 optional，帧内缺席合法）

能力边界（本导出不覆盖的面，结构性——非缺陷）
--------------------------------------------
内容层（消息文本 / 提示词正文 / 工具入参）: 不覆盖——隐私口径 #9 结构性排除（设计档 §2.4）
仓外工具层 / 非版本控制依赖（如 ~/.config/opencode/tool/*.ts 工具文件与其入参/内容）: 不覆盖——属仓库外依赖 + 隐私口径 #9 内容层排除，非本导出职能（OB-33/E22 面）
测试基建（vitest / CI 运行态）: 不覆盖——非运行态，不属黑盒观测域
