eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-02T08:44:45.121Z
主进程 uptime: 00:03:41
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=1c616eea79823646fbf3d6a030d83b3e idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=502ms，T_path_ok=1500ms，判定时刻 2026-10-02T08:44:45.121Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-02T08:44:44.715Z（reportAge=406ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 502ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 238 次，最长 333ms，p50=66ms p99=311ms（长任务时长分位口径）
hydration 时刻: 2026-10-02T08:41:45.129Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:44:44.714Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-02T08:44:44.714Z
链位 3 桥 BRG: ACTIVE，末次应答 64ms，asOf 2026-10-02T08:44:44.714Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:44:44.714Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T08:44:44.714Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:44:44.714Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-02T08:44:44.714Z
桥 BRG: ACTIVE，末次应答 64ms，asOf 2026-10-02T08:44:44.714Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T08:44:44.714Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T08:44:44.714Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-02T08:41:41.718Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-02T08:41:41.090Z
U1: IDLE，末次活动 2026-10-02T08:07:43.127Z
U2: IDLE，末次活动 2026-10-02T08:39:42.013Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-02T08:44:44.715Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f0c6edad7ffePEvSzpOl1ARUGU 行=session_1790792838815_ovks4cvqp Homura/governance/idle
  - 核=ses_f0c6efdbaffeHOtUTyBwK0bcbz 行=session_1790792834255_nyso8zezq Homura/governance/idle
  - 核=ses_f0c6f1f89ffe01ws1I0xo6e9cP 行=session_1790792822731_8t7lnexm7 Homura/governance/idle
  - 核=ses_f0c6f40ffffeQ0RqQuuk8evpC8 行=session_1790792818410_7lo87xjx3 Homura/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#1 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930596083 送模型=1790930596116 差=33ms step=1 首工具=null end=1790930598902(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#2 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930606892 送模型=1790930607017 差=125ms step=1 首工具=null end=1790930611245(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#3 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930619118 送模型=1790930619264 差=146ms step=1 首工具=null end=1790930624062(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#4 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930631234 送模型=1790930631421 差=187ms step=1 首工具=null end=1790930636479(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#5 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930643517 送模型=1790930643723 差=206ms step=1 首工具=null end=1790930648114(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#6 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930655622 送模型=1790930655768 差=146ms step=1 首工具=null end=1790930660405(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#7 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930667652 送模型=1790930667831 差=179ms step=1 首工具=null end=1790930672776(stop)
  - ses_f0437dbdcffeBbW1vxS6YNH6ll#8 ses=ses_f0437dbdcffeBbW1vxS6YNH6ll admitted=1790930679890 送模型=1790930679998 差=108ms step=1 首工具=null end=1790930684793(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/665（截断 601），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1790930509200_0317ufygv 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=未命名
  - # session_1790930592866_lcbvrxafn 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1790930592856_0ufet03mv 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1790930592847_v0015eujn 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1790930592835_ezif2ei53 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1790930592826_d3ifw7767 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790930592815_o6wbcvxt2 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790930592806_o30lju2zm 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1790930592796_sbs2m3hq6 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  - # session_1790792838815_ovks4cvqp 核=ses_f0c6edad7ffePEvSzpOl1ARUGU origin=governance status=idle name=Homura
  -  session_1790792836708_ivah5s2qp 核=ses_f0c6eeaabffeFJG5XWYR2gJ4QY origin=user status=idle name=New session - 2026-09-30T18:26:06.804Z
  - # session_1790792834255_nyso8zezq 核=ses_f0c6efdbaffeHOtUTyBwK0bcbz origin=governance status=idle name=Homura
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] idle→busy @1790930643723（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] busy→idle @1790930648366（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] idle→busy @1790930655768（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] busy→idle @1790930660730（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] idle→busy @1790930667831（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] busy→idle @1790930673006（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] idle→busy @1790930679998（session.status）
  - ses_f0437dbdcffeBbW1vxS6YNH6ll [kernel] busy→idle @1790930685059（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.updated: n=25 min=639 p50=706 p99=708 max=708 B
  - message.updated: n=47 min=366 p50=572 p99=641 max=641 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.status: n=40 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=15 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
事件总数 814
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
本包事件 128 条，seq 游标 227，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 132 / 聚合 603（使 seq 洞可解释）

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
