eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T12:03:06.185Z
主进程 uptime: 00:07:19
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=840ms，T_path_ok=1500ms，判定时刻 2026-10-06T12:03:06.185Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T12:03:05.224Z（reportAge=961ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 840ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 302 次，最长 546ms，p50=151ms p99=529ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T11:58:04.321Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T12:03:05.223Z
链位 2 核 KRL: ACTIVE，末次应答 93ms，asOf 2026-10-06T12:03:05.223Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T12:03:05.223Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T12:03:05.223Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T12:03:05.223Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T12:03:05.223Z
核 KRL: ACTIVE，末次应答 93ms，asOf 2026-10-06T12:03:05.223Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-06T12:03:05.223Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T12:03:05.223Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T12:03:05.223Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T11:57:59.141Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U1: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U2: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U3: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U6: UNKNOWN，末次活动 null，原因: tcp_timeout（超时未应答）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T12:03:05.224Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eefa9b45bffe5kQD9GBPdh5XDM 行=session_1791287770654_6h3kj5vzk 统计 modules 顶层 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_eefaabf87ffex26iFBOS8bU1Mq 行=session_1791287770664_gv00uz9ne 统计 modules 顶层 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_eefabaaf6ffeIhgNyxYS6Kw5QB 行=session_1791287770672_pa256tqqb 统计 modules 顶层 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_eef9fedacffeSJxLWwmdb6d2jM 行=session_1791287770629_9mjuwully 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eef9ff33dffe99hNLzXrbc6aYA 行=session_1791287770618_j96agm1q7 E8NEST relay task T (@eureka subagent)/delegation/idle
  - 核=ses_eef9df1d2ffe2jenlg4KLDVbYx 行=session_1791287770583_tpwku7sue f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef9df887ffe4SCLrz4g2xGPkZ 行=session_1791287770592_iwh1ihyo4 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef9dff8dffeFW37ZIj2cfV1wj 行=session_1791287770600_x7024zzno f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeeef1058ffelKCLYkkQnQgMqb#2 ses=ses_eeeef1058ffelKCLYkkQnQgMqb admitted=1791287803514 送模型=1791287803492 差=-22ms step=1 首工具=null end=1791287846986(stop)
  - ses_eeeef1058ffelKCLYkkQnQgMqb#3 ses=ses_eeeef1058ffelKCLYkkQnQgMqb admitted=1791287847546 送模型=null 差=— step=null 首工具=null end=进行中
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b#4 ses=ses_eeeeaa5d2ffereEWlmRsE8Jn5b admitted=1791287977687 送模型=1791287977926 差=239ms step=1 首工具=null end=1791287992740(stop)
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b#5 ses=ses_eeeeaa5d2ffereEWlmRsE8Jn5b admitted=1791288017731 送模型=1791288017961 差=230ms step=1 首工具=null end=1791288024947(stop)
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b#6 ses=ses_eeeeaa5d2ffereEWlmRsE8Jn5b admitted=1791288044290 送模型=1791288044498 差=208ms step=1 首工具=null end=1791288051233(stop)
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b#7 ses=ses_eeeeaa5d2ffereEWlmRsE8Jn5b admitted=1791288070455 送模型=1791288070715 差=260ms step=1 首工具=null end=1791288078533(stop)
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b#8 ses=ses_eeeeaa5d2ffereEWlmRsE8Jn5b admitted=1791288150126 送模型=1791288150136 差=10ms step=1 首工具=null end=1791288151583(stop)
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b#9 ses=ses_eeeeaa5d2ffereEWlmRsE8Jn5b admitted=1791288167301 送模型=1791288167554 差=253ms step=1 首工具=null end=1791288175907(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 22 个，深度不可判（孤儿/环）0 个
  -  session_1791287892498_2vheuuglu 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=未命名
  - # session_1791287770700_waki6kr5f 核=ses_eefbe411bffe4eZP1oq53QgW56 origin=delegation status=idle name=统计modules顶层py文件 (@explore subagent)
  - # session_1791287770691_li58hthm7 核=ses_eefbd706bffeQZvPbI86eOmtik origin=delegation status=idle name=统计modules顶层py文件 (@explore subagent)
  - # session_1791287770682_u9z50zqqu 核=ses_eefbbcc21ffeArrlD6jO8onkO0 origin=delegation status=idle name=统计modules顶层py文件 (@explore subagent)
  - # session_1791287770672_pa256tqqb 核=ses_eefabaaf6ffeIhgNyxYS6Kw5QB origin=delegation status=idle name=统计 modules 顶层 py 文件数 (@explore subagent)
  - # session_1791287770664_gv00uz9ne 核=ses_eefaabf87ffex26iFBOS8bU1Mq origin=delegation status=idle name=统计 modules 顶层 py 文件数 (@explore subagent)
  - # session_1791287770654_6h3kj5vzk 核=ses_eefa9b45bffe5kQD9GBPdh5XDM origin=delegation status=idle name=统计 modules 顶层 py 文件数 (@explore subagent)
  -  session_1791287770645_neb89sz0v 核=ses_eefac7995ffePP3ktDwBxx3Nzo origin=user status=idle name=分布式系统一致性模型与共识算法
  -  session_1791287770637_mtg6cqrj3 核=ses_eefa6bebaffeG1VMjJrymN47Zl origin=user status=idle name=三步顺序输出1-14000数字序列任务
  - ## session_1791287770629_9mjuwully 核=ses_eef9fedacffeSJxLWwmdb6d2jM origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791287770618_j96agm1q7 核=ses_eef9ff33dffe99hNLzXrbc6aYA origin=delegation status=idle name=E8NEST relay task T (@eureka subagent)
  -  session_1791287770609_ja0g33umh 核=ses_eefa0083bffeIWpkfmJNzXPxHP origin=user status=idle name=委派 eureka 子代理执行嵌套任务 T
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 17 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] idle→busy @1791288044498（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] busy→idle @1791288051556（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] idle→busy @1791288070715（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] busy→idle @1791288078761（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] idle→busy @1791288150136（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] busy→idle @1791288151597（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] idle→busy @1791288167554（session.status）
  - ses_eeeeaa5d2ffereEWlmRsE8Jn5b [kernel] busy→idle @1791288176094（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.next.reasoning.ended: n=4 min=299 p50=757 p99=130936 max=130936 B
  - session.next.step.ended: n=9 min=362 p50=363 p99=370 max=370 B
  - message.updated: n=46 min=365 p50=571 p99=648 max=648 B
  - session.status: n=38 min=141 p50=141 p99=141 max=141 B
  - session.next.tool.success: n=1 min=813 p50=813 p99=813 max=813 B
  - subagent-start: n=1 min=313 p50=313 p99=313 max=313 B
  - session.updated: n=22 min=614 p50=689 p99=754 max=754 B
事件总数 1313
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=20ms p95=20ms max=20ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 114 条，seq 游标 167，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 83 / 聚合 1152（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: ACTIVE，就绪耗时 508ms
桥 BRG: IDLE，就绪耗时 508ms
渲 RND: ACTIVE，就绪耗时 508ms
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
