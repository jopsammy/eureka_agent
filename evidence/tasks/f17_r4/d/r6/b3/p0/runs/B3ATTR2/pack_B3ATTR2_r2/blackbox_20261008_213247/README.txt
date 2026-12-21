eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T13:32:47.570Z
实例标识: B3ATTR2（mode=dev，offset=0）
主进程 uptime: 00:10:43
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=1269ms，T_path_ok=1500ms，判定时刻 2026-10-08T13:32:47.570Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T13:32:46.874Z（reportAge=696ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1269ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 779 次，最长 656ms，p50=233ms p99=454ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T13:24:19.748Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:32:47.382Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-08T13:32:47.382Z
链位 3 桥 BRG: IDLE，末次应答 57ms，asOf 2026-10-08T13:32:47.382Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:32:47.382Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T13:32:47.382Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:32:47.382Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-08T13:32:47.382Z
桥 BRG: IDLE，末次应答 57ms，asOf 2026-10-08T13:32:47.382Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T13:32:47.382Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T13:32:47.382Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T13:23:52.260Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T13:23:51.611Z
U1: IDLE，末次活动 2026-10-08T13:21:54.615Z
U2: IDLE，末次活动 2026-10-08T13:23:23.426Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T13:32:46.874Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_ee5721e77ffeyFJdJL5CkHBzGO 行=session_1791465841433_1iexn562k 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee572282fffejbjBop4n904XsC 行=session_1791465841355_im71p5w0k f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee572184affegXpFpCqYcBm8tD 行=session_1791465841375_qy5ic79af GN-004/governance/idle
  - 核=ses_ee57226b1ffecnHXOfJednoVID 行=session_1791465841454_rutpzfmt7 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee570f135ffeWBpq8Jt4DB4N2a 行=session_1791465841307_3eo2o8z7z 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee570f949ffeHeTGZyfh1aC3aZ 行=session_1791465841226_ibzgtpxb8 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee570e4a1ffetbUuiG00RjwBf4 行=session_1791465841246_wqzysx7jv GN-004/governance/idle
  - 核=ses_ee570f4b5ffeCWRycYo84yV1sd 行=session_1791465841328_ymo0zafhm f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee454f2bdffelrzT3ydiT03qfc#1 ses=ses_ee454f2bdffelrzT3ydiT03qfc admitted=1791465774830 送模型=1791465774784 差=-46ms step=null 首工具=null end=进行中
  - ses_ee4557ac3ffe3drv48rxX6Ntlx#2 ses=ses_ee4557ac3ffe3drv48rxX6Ntlx admitted=1791465776482 送模型=1791465776581 差=99ms step=2 首工具=1791465790603 end=1791465803076(stop)
  - ses_ee44ede3fffe18Mv4QSaAYufBK#3 ses=ses_ee44ede3fffe18Mv4QSaAYufBK admitted=1791466007863 送模型=1791466008022 差=159ms step=1 首工具=null end=1791466131638(stop)
  - ses_ee44ede3fffe18Mv4QSaAYufBK#4 ses=ses_ee44ede3fffe18Mv4QSaAYufBK admitted=1791466237243 送模型=1791466237396 差=153ms step=1 首工具=null end=1791466317005(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 33 个，深度不可判（孤儿/环）0 个
  -  session_1791466345813_obamvivoy 核=ses_ee448eb0affeHK6Ap1dg9vtYUf origin=user status=idle name=New session - 2026-10-08T13:32:25.718Z
  -  session_1791465870381_gkqqhbh19 核=ses_ee44ede3fffe18Mv4QSaAYufBK origin=user status=idle name=未命名
  -  session_1791465841501_tdehwh2bp 核=ses_ee573401cffe6U0Hfy5RmFF2BR origin=governance status=idle name=GN-004
  -  session_1791465841476_84rdrcgq3 核=ses_ee57358dfffeRaeCu34qJhcvfe origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791465841454_rutpzfmt7 核=ses_ee57226b1ffecnHXOfJednoVID origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791465841433_1iexn562k 核=ses_ee5721e77ffeyFJdJL5CkHBzGO origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791465841355_im71p5w0k 核=ses_ee572282fffejbjBop4n904XsC origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791465841375_qy5ic79af 核=ses_ee572184affegXpFpCqYcBm8tD origin=governance status=idle name=GN-004
  -  session_1791465841396_c563p9z48 核=ses_ee57246aaffe7yuKAwmTP4PKb7 origin=user status=idle name=分两步调度 eureka 子代理执行 sleep 600
  - # session_1791465841328_ymo0zafhm 核=ses_ee570f4b5ffeCWRycYo84yV1sd origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791465841307_3eo2o8z7z 核=ses_ee570f135ffeWBpq8Jt4DB4N2a origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791465841226_ibzgtpxb8 核=ses_ee570f949ffeHeTGZyfh1aC3aZ origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 8 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee454f2bdffelrzT3ydiT03qfc [kernel] null→busy @1791465774784（session.status）
  - ses_ee454f2bdffelrzT3ydiT03qfc [kernel] busy→idle @1791465774786（session.status）
  - ses_ee4557ac3ffe3drv48rxX6Ntlx [kernel] null→busy @1791465776581（session.status）
  - ses_ee4557ac3ffe3drv48rxX6Ntlx [kernel] busy→idle @1791465803316（session.status）
  - ses_ee44ede3fffe18Mv4QSaAYufBK [kernel] null→busy @1791466008022（session.status）
  - ses_ee44ede3fffe18Mv4QSaAYufBK [kernel] busy→idle @1791466131786（session.status）
  - ses_ee44ede3fffe18Mv4QSaAYufBK [kernel] idle→busy @1791466237396（session.status）
  - ses_ee44ede3fffe18Mv4QSaAYufBK [kernel] busy→idle @1791466317205（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.next.text.ended: n=4 min=1159 p50=7803 p99=10414 max=10414 B
  - session.next.step.ended: n=5 min=364 p50=366 p99=370 max=370 B
  - message.updated: n=25 min=365 p50=571 p99=648 max=648 B
  - session.status: n=20 min=141 p50=141 p99=141 max=141 B
  - session.updated: n=12 min=613 p50=689 p99=757 max=757 B
  - session.diff: n=8 min=133 p50=133 p99=133 max=133 B
  - session.next.text.started: n=6 min=225 p50=225 p99=225 max=225 B
事件总数 4641
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791465840012_i0x7i5hkn 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791465840012_i0x7i5hkn 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 166 条，seq 游标 195，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 45 / 聚合 4548（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: ACTIVE，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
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
