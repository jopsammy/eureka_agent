eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-03T12:52:15.549Z
主进程 uptime: 00:10:32
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-03T12:52:15.549Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-03T12:52:15.436Z（reportAge=113ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 199 次，最长 478ms，p50=72ms p99=411ms（长任务时长分位口径）
hydration 时刻: 2026-10-03T12:43:07.374Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:52:15.435Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-03T12:52:15.435Z
链位 3 桥 BRG: ACTIVE，末次应答 33ms，asOf 2026-10-03T12:52:15.435Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:52:15.435Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T12:52:15.435Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:52:15.435Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-03T12:52:15.435Z
桥 BRG: ACTIVE，末次应答 33ms，asOf 2026-10-03T12:52:15.435Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T12:52:15.435Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T12:52:15.435Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-03T12:42:24.701Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-03T12:42:24.063Z
U1: IDLE，末次活动 2026-10-03T12:39:40.831Z
U2: IDLE，末次活动 2026-10-03T12:40:47.512Z
U3: IDLE，末次活动 2026-10-03T12:39:40.700Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-03T12:52:15.436Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 5 条，采样口径=recent_main_fallback
  - 核=ses_efe2f0ba0ffeCxn8rY3KE0Hcxe 行=session_1791031833830_vd4twy7nc 统计 .py 文件数/delegation/succeeded
  - 核=ses_efe2e08f7ffeo4YLwyrvRubQXn 行=session_1791031900128_fuaxsu9rn 统计 .py 文件数/delegation/succeeded
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1791031481888_3hfz0o444 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1791031481846_w16bc60i5 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1791031481812_klrko2dli 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_efe346a50ffelzy1kpNUFYP3lV#2 ses=ses_efe346a50ffelzy1kpNUFYP3lV admitted=1791031502962 送模型=1791031503105 差=143ms step=1 首工具=null end=1791031549591(stop)
  - ses_efe346a50ffelzy1kpNUFYP3lV#3 ses=ses_efe346a50ffelzy1kpNUFYP3lV admitted=1791031808858 送模型=1791031809006 差=148ms step=2 首工具=1791031833049 end=1791031864975(stop)
  - ses_efe2f0ba0ffeCxn8rY3KE0Hcxe#4 ses=ses_efe2f0ba0ffeCxn8rY3KE0Hcxe admitted=1791031833937 送模型=1791031834054 差=117ms step=3 首工具=1791031836089 end=1791031861748(stop)
  - ses_efe346a50ffelzy1kpNUFYP3lV#5 ses=ses_efe346a50ffelzy1kpNUFYP3lV admitted=1791031874296 送模型=1791031874468 差=172ms step=1 首工具=null end=1791031877177(stop)
  - ses_efe346a50ffelzy1kpNUFYP3lV#6 ses=ses_efe346a50ffelzy1kpNUFYP3lV admitted=1791031886198 送模型=1791031886339 差=141ms step=1 首工具=null end=1791031888640(stop)
  - ses_efe346a50ffelzy1kpNUFYP3lV#7 ses=ses_efe346a50ffelzy1kpNUFYP3lV admitted=1791031898031 送模型=1791031898219 差=188ms step=2 首工具=1791031899715 end=1791031922335(stop)
  - ses_efe2e08f7ffeo4YLwyrvRubQXn#8 ses=ses_efe2e08f7ffeo4YLwyrvRubQXn admitted=1791031900206 送模型=1791031900377 差=171ms step=3 首工具=1791031903176 end=1791031919122(stop)
  - ses_efe346a50ffelzy1kpNUFYP3lV#9 ses=ses_efe346a50ffelzy1kpNUFYP3lV admitted=1791031930913 送模型=1791031931019 差=106ms step=1 首工具=null end=1791031933740(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/712（截断 648），根 37 个，深度不可判（孤儿/环）0 个
  -  session_1791031398053_j4kupv5pd 核=ses_efe346a50ffelzy1kpNUFYP3lV origin=user status=idle name=未命名
  - # session_1791031900128_fuaxsu9rn 核=ses_efe2e08f7ffeo4YLwyrvRubQXn origin=delegation status=succeeded name=统计 .py 文件数
  - # session_1791031833830_vd4twy7nc 核=ses_efe2f0ba0ffeCxn8rY3KE0Hcxe origin=delegation status=succeeded name=统计 .py 文件数
  - # session_1791031481974_l83ykbq4k 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791031481966_8ipo0qt0z 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791031481958_v8dkbdsvn 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1791031481950_gmbh81hx9 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1791031481939_ozkr4370d 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791031481929_dxqpg9v1n 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791031481919_ud8ypdj6i 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1791031481907_hxesdubra 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1791031481897_ai09dg2vi 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 30 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_efe2e08f7ffeo4YLwyrvRubQXn [lifecycle] null→spawned @1791031900126（subagent-start）
  - ses_efe2e08f7ffeo4YLwyrvRubQXn [kernel] null→busy @1791031900377（session.status）
  - ses_efe2e08f7ffeo4YLwyrvRubQXn [lifecycle] spawned→finished @1791031919417（subagent-finish）
  - ses_efe2e08f7ffeo4YLwyrvRubQXn [kernel] busy→idle @1791031919419（session.status）
  - ses_efe346a50ffelzy1kpNUFYP3lV [kernel] busy→idle @1791031922680（session.status）
  - ses_efe2e08f7ffeo4YLwyrvRubQXn [coordinator] running→succeeded @1791031923556（coordinator.diff）
  - ses_efe346a50ffelzy1kpNUFYP3lV [kernel] idle→busy @1791031931019（session.status）
  - ses_efe346a50ffelzy1kpNUFYP3lV [kernel] busy→idle @1791031933984（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=78 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=36 min=613 p50=679 p99=828 max=828 B
  - session.status: n=63 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=24 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
事件总数 1563
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=574ms p95=574ms max=574ms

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
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_efe346a50ffelzy1kpNUFYP3lV 但结构父=session_1791031398053_j4kupv5pd（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_efe346a50ffelzy1kpNUFYP3lV 但结构父=session_1791031398053_j4kupv5pd（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_efe346a50ffelzy1kpNUFYP3lV 但结构父=session_1791031398053_j4kupv5pd（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_efe346a50ffelzy1kpNUFYP3lV 但结构父=session_1791031398053_j4kupv5pd（非父冒充父身份——§5.5 越权信号）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 399，首行 seq 112，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 183 / 聚合 1218（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 510ms
核 KRL: FAILED，就绪耗时 510ms
桥 BRG: IDLE，就绪耗时 510ms
渲 RND: ACTIVE，就绪耗时 510ms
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
