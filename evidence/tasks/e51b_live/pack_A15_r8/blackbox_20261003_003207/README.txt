eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-02T16:32:07.003Z
主进程 uptime: 00:10:10
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=1c616eea79823646fbf3d6a030d83b3e idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=1000ms，T_path_ok=1500ms，判定时刻 2026-10-02T16:32:07.003Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-02T16:32:06.984Z（reportAge=19ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1000ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 119 次，最长 1194ms，p50=80ms p99=1021ms（长任务时长分位口径）
hydration 时刻: 2026-10-02T16:23:19.442Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:32:06.955Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-02T16:32:06.955Z
链位 3 桥 BRG: IDLE，末次应答 13ms，asOf 2026-10-02T16:32:06.955Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:32:06.955Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T16:32:06.955Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:32:06.955Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-02T16:32:06.955Z
桥 BRG: IDLE，末次应答 13ms，asOf 2026-10-02T16:32:06.955Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:32:06.955Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T16:32:06.955Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-02T16:22:37.502Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-02T16:22:36.853Z
U1: IDLE，末次活动 2026-10-02T16:19:59.460Z
U2: IDLE，末次活动 2026-10-02T16:20:55.262Z
U3: IDLE，末次活动 2026-10-02T16:19:59.366Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-02T16:32:06.984Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1790958299660_5l2tm18qv 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1790958299632_yujtj7ged 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1790958299602_jxnk9max3 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f02a1d76affeawSHEfc7oTg4aU 行=session_1790958299558_bw8qyssvl 统计模块目录py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f02911517ffesoL1ZlRIwtTv4J#1 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958303750 送模型=1790958303884 差=134ms step=1 首工具=null end=1790958314371(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#2 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958328676 送模型=1790958328821 差=145ms step=1 首工具=null end=1790958376767(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#3 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958634627 送模型=1790958634739 差=112ms step=1 首工具=null end=1790958639251(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#4 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958647731 送模型=1790958647879 差=148ms step=1 首工具=null end=1790958653238(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#5 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958665005 送模型=1790958665176 差=171ms step=1 首工具=null end=1790958669011(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#6 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958682000 送模型=1790958682139 差=139ms step=1 首工具=null end=1790958686151(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#7 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958698077 送模型=1790958698208 差=131ms step=1 首工具=null end=1790958701386(stop)
  - ses_f02911517ffesoL1ZlRIwtTv4J#8 ses=ses_f02911517ffesoL1ZlRIwtTv4J admitted=1790958712835 送模型=1790958712962 差=127ms step=1 首工具=null end=1790958715425(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/682（截断 618），根 33 个，深度不可判（孤儿/环）0 个
  -  session_1790958211646_bpl6a9v5n 核=ses_f02911517ffesoL1ZlRIwtTv4J origin=user status=idle name=未命名
  - # session_1790958299746_64h8v3hxp 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1790958299737_ym81h14k8 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1790958299729_trvyn4dqy 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1790958299719_x5kcvr94m 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1790958299707_0t4g53iqy 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790958299698_1a7w3nf17 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790958299689_8hwgphz0s 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1790958299680_5oeryha27 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1790958299671_40nvcbmcp 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  - # session_1790958299660_5l2tm18qv 核=ses_f042e87aeffedUCh2bIk3BjpBY origin=delegation status=idle name=统计 modules 目录 .py 文件数 (@explore subagent)
  -  session_1790958299649_onxi5ig3c 核=ses_f04339a2cffeBfkWu6UiEvtJaV origin=user status=idle name=分布式一致性模型与共识算法权衡
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 20 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] idle→busy @1790958665176（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] busy→idle @1790958669201（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] idle→busy @1790958682139（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] busy→idle @1790958686359（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] idle→busy @1790958698208（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] busy→idle @1790958701538（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] idle→busy @1790958712962（session.status）
  - ses_f02911517ffesoL1ZlRIwtTv4J [kernel] busy→idle @1790958715570（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=48 min=365 p50=571 p99=642 max=642 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=25 min=613 p50=689 p99=689 max=689 B
  - session.status: n=44 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=16 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 934
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 6
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 158 条，seq 游标 256，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 134 / 聚合 710（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: FAILED，就绪耗时 508ms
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
