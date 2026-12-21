eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-03T12:40:53.028Z
主进程 uptime: 00:05:35
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-03T12:40:53.028Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-03T12:40:52.514Z（reportAge=514ms）
页面可见性: hidden，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 104 次，最长 692ms，p50=96ms p99=628ms（长任务时长分位口径）
hydration 时刻: 2026-10-03T12:36:40.945Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:40:52.514Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-03T12:40:52.514Z
链位 3 桥 BRG: ACTIVE，末次应答 26ms，asOf 2026-10-03T12:40:52.514Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:40:52.514Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T12:40:52.514Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:40:52.514Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-03T12:40:52.514Z
桥 BRG: ACTIVE，末次应答 26ms，asOf 2026-10-03T12:40:52.514Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:40:52.514Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T12:40:52.514Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-03T12:35:58.543Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-03T12:35:57.890Z
U1: IDLE，末次活动 2026-10-03T12:28:32.339Z
U2: IDLE，末次活动 2026-10-03T12:34:22.448Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-03T12:40:52.514Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_efe3901d6ffdt2CmTt0pKD3euV 行=session_1791031181012_imyj9jkr5 统计模块目录py文件数/delegation/succeeded
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1791031094957_7yfiz3o40 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1791031094930_r28er8wad 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1791031094900_z497fg50d 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_efe3a51b4ffen3FnE2C7oNMena#2 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031118941 送模型=1791031119075 差=134ms step=1 首工具=null end=1791031166742(stop)
  - ses_efe3a51b4ffen3FnE2C7oNMena#3 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031176069 送模型=1791031176224 差=155ms step=2 首工具=1791031180606 end=1791031186317(stop)
  - ses_efe3901d6ffdt2CmTt0pKD3euV#4 ses=ses_efe3901d6ffdt2CmTt0pKD3euV admitted=1791031181110 送模型=1791031181249 差=139ms step=2 首工具=1791031182574 end=1791031183289(stop)
  - ses_efe3a51b4ffen3FnE2C7oNMena#5 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031194917 送模型=1791031195047 差=130ms step=1 首工具=null end=1791031198732(stop)
  - ses_efe3a51b4ffen3FnE2C7oNMena#6 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031207412 送模型=1791031207540 差=128ms step=1 首工具=null end=1791031210963(stop)
  - ses_efe3a51b4ffen3FnE2C7oNMena#7 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031219568 送模型=1791031219652 差=84ms step=1 首工具=null end=1791031223190(stop)
  - ses_efe3a51b4ffen3FnE2C7oNMena#8 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031232145 送模型=1791031232268 差=123ms step=1 首工具=null end=1791031235435(stop)
  - ses_efe3a51b4ffen3FnE2C7oNMena#9 ses=ses_efe3a51b4ffen3FnE2C7oNMena admitted=1791031244079 送模型=1791031244226 差=147ms step=1 首工具=null end=1791031247010(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/709（截断 645），根 37 个，深度不可判（孤儿/环）0 个
  -  session_1791031011109_84qyntmch 核=ses_efe3a51b4ffen3FnE2C7oNMena origin=user status=idle name=未命名
  - # session_1791031181012_imyj9jkr5 核=ses_efe3901d6ffdt2CmTt0pKD3euV origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1791031095060_nxyvr9s9j 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791031095049_ntblgy7h2 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791031095038_yn1x4p4j3 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1791031095026_smt2kroni 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1791031095015_o8nbgobyz 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791031095002_n0psfw1t1 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791031094989_easeq1wp4 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1791031094978_68hjucmxd 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1791031094968_z126wa10w 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  - # session_1791031094957_7yfiz3o40 核=ses_f042e87aeffedUCh2bIk3BjpBY origin=delegation status=idle name=统计 modules 目录 .py 文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 24 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] idle→busy @1791031207540（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] busy→idle @1791031211164（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] idle→busy @1791031219652（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] busy→idle @1791031223376（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] idle→busy @1791031232268（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] busy→idle @1791031235487（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] idle→busy @1791031244226（session.status）
  - ses_efe3a51b4ffen3FnE2C7oNMena [kernel] busy→idle @1791031247200（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=611 p50=675 p99=675 max=675 B
  - message.updated: n=62 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=31 min=611 p50=693 p99=830 max=830 B
  - session.status: n=53 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=20 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 908
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=219ms p95=219ms max=219ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 9
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790792788006_m1bx7fju2 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_efe3a51b4ffen3FnE2C7oNMena 但结构父=session_1791031011109_84qyntmch（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_efe3a51b4ffen3FnE2C7oNMena 但结构父=session_1791031011109_84qyntmch（非父冒充父身份——§5.5 越权信号）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 333，首行 seq 64，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 158 / 聚合 632（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 516ms
核 KRL: FAILED，就绪耗时 516ms
桥 BRG: IDLE，就绪耗时 516ms
渲 RND: ACTIVE，就绪耗时 516ms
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
