eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T13:35:25.789Z
主进程 uptime: 00:11:28
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=482ms，T_path_ok=1500ms，判定时刻 2026-10-05T13:35:25.789Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T13:35:24.947Z（reportAge=842ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 482ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 479 次，最长 1972ms，p50=311ms p99=1151ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T13:26:18.884Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=10 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:35:25.694Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T13:35:25.694Z
链位 3 桥 BRG: ACTIVE，末次应答 31ms，asOf 2026-10-05T13:35:25.694Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:35:25.694Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T13:35:25.694Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:35:25.694Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-05T13:35:25.694Z
桥 BRG: ACTIVE，末次应答 31ms，asOf 2026-10-05T13:35:25.694Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T13:35:25.694Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T13:35:25.694Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-05T13:24:39.962Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T13:24:39.378Z
U1: IDLE，末次活动 2026-10-05T13:17:14.105Z
U2: IDLE，末次活动 2026-10-05T13:24:16.530Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T13:35:24.947Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_ef3c20a42ffefJamjpUeGi2ovp 行=session_1791206751265_ugnihq47z 回答PONG-R1/delegation/succeeded
  - 核=ses_ef3bf2d4bffegwtnkuPEJ51gbe 行=session_1791206937409_xeda9qp6c 统计py文件数/delegation/succeeded
  - 核=ses_ef3bc3573ffeEJsjRWRlWbBNQy 行=session_1791207153342_8reibzxc4 回答PONG-R5/delegation/succeeded
  - 核=ses_ef3b9703effe5ZY54OKblgaVK4 行=session_1791207319099_1fs654ygm 回答PONG-R6/delegation/succeeded
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791206661854_bhy7fn973 nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791206661790_mmgr4lpak 三层嵌套链第3层任务 (@general subagent)/delegation/idle
  - 核=ses_ef5318095ffeMpphUG1txQW40x 行=session_1791206661778_23fqf6u0a 第2层 general 嵌套委派 (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 17 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef3c21f61ffef29qGbhcqoB1cJ#10 ses=ses_ef3c21f61ffef29qGbhcqoB1cJ admitted=1791207129481 送模型=1791207130903 差=1422ms step=1 首工具=null end=进行中
  - ses_ef3c21f61ffef29qGbhcqoB1cJ#11 ses=ses_ef3c21f61ffef29qGbhcqoB1cJ admitted=1791207139758 送模型=1791207158414 差=18656ms step=null 首工具=1791207153297 end=1791207158168(tool-calls)
  - ses_ef3bc3573ffeEJsjRWRlWbBNQy#12 ses=ses_ef3bc3573ffeEJsjRWRlWbBNQy admitted=1791207153714 送模型=1791207154151 差=437ms step=1 首工具=null end=1791207157470(stop)
  - ses_ef3c21f61ffef29qGbhcqoB1cJ#13 ses=ses_ef3c21f61ffef29qGbhcqoB1cJ admitted=1791207159105 送模型=1791207159154 差=49ms step=1 首工具=null end=1791207200197(stop)
  - ses_ef3c21f61ffef29qGbhcqoB1cJ#14 ses=ses_ef3c21f61ffef29qGbhcqoB1cJ admitted=1791207201009 送模型=null 差=— step=null 首工具=null end=进行中
  - ses_ef3c21f61ffef29qGbhcqoB1cJ#15 ses=ses_ef3c21f61ffef29qGbhcqoB1cJ admitted=1791207294616 送模型=1791207294810 差=194ms step=1 首工具=null end=1791207304610(stop)
  - ses_ef3c21f61ffef29qGbhcqoB1cJ#16 ses=ses_ef3c21f61ffef29qGbhcqoB1cJ admitted=1791207311775 送模型=1791207312023 差=248ms step=2 首工具=1791207319056 end=1791207325171(stop)
  - ses_ef3b9703effe5ZY54OKblgaVK4#17 ses=ses_ef3b9703effe5ZY54OKblgaVK4 admitted=1791207319497 送模型=1791207319744 差=247ms step=1 首工具=null end=1791207321248(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/762（截断 698），根 10 个，深度不可判（孤儿/环）0 个
  -  session_1791206728859_cy5a50vwz 核=ses_ef3c21f61ffef29qGbhcqoB1cJ origin=user status=idle name=未命名
  - # session_1791207319099_1fs654ygm 核=ses_ef3b9703effe5ZY54OKblgaVK4 origin=delegation status=succeeded name=回答PONG-R6
  - # session_1791207153342_8reibzxc4 核=ses_ef3bc3573ffeEJsjRWRlWbBNQy origin=delegation status=succeeded name=回答PONG-R5
  - # session_1791206937409_xeda9qp6c 核=ses_ef3bf2d4bffegwtnkuPEJ51gbe origin=delegation status=succeeded name=统计py文件数
  -  session_1791206789178_xcgu8c48y 核=ses_ef3c02dd6ffeuvE7HDzLW0QXK7 origin=user status=idle name=未命名
  - # session_1791206751265_ugnihq47z 核=ses_ef3c20a42ffefJamjpUeGi2ovp origin=delegation status=succeeded name=回答PONG-R1
  - # session_1791206662041_apemhqs2a 核=ses_ef56c03adffeVmmEnlIPWC6QzE origin=delegation status=idle name=F19批次1 E3词表统一重拉 (@general subagent)
  - # session_1791206662028_9ga0afjnz 核=ses_ef56c52a0ffenYqpWEmPfRbf6a origin=delegation status=idle name=F17 Task3 E3复算重试 (@general subagent)
  - # session_1791206662015_ql0nkrx6n 核=ses_ef56889f0ffeMzkj9gjnMUQ9Y5 origin=delegation status=idle name=T0 B2 r8 描述符再生 (@general subagent)
  - # session_1791206662001_2zuotzgit 核=ses_ef5638b4affewx6F93whR6nuGy origin=delegation status=idle name=F18-A3主 三源一致渲染面 (@general subagent)
  - # session_1791206661988_z5kw38ok6 核=ses_ef552bc45ffe2NRhREs6T7N799 origin=delegation status=idle name=嵌套subagent测试第1层 (@general subagent)
  - # session_1791206661975_solu409j5 核=ses_ef5593f7cffewjsqndLbjnpcgf origin=delegation status=idle name=F21 E1 实施：markdown 渲染+开关 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 37 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef3c21f61ffef29qGbhcqoB1cJ [kernel] idle→busy @1791207294810（session.status）
  - ses_ef3c21f61ffef29qGbhcqoB1cJ [kernel] busy→idle @1791207304912（session.status）
  - ses_ef3c21f61ffef29qGbhcqoB1cJ [kernel] idle→busy @1791207312023（session.status）
  - ses_ef3b9703effe5ZY54OKblgaVK4 [lifecycle] null→spawned @1791207319096（subagent-start）
  - ses_ef3b9703effe5ZY54OKblgaVK4 [kernel] null→busy @1791207319744（session.status）
  - ses_ef3b9703effe5ZY54OKblgaVK4 [lifecycle] spawned→finished @1791207321735（subagent-finish）
  - ses_ef3b9703effe5ZY54OKblgaVK4 [kernel] busy→idle @1791207321737（session.status）
  - ses_ef3c21f61ffef29qGbhcqoB1cJ [kernel] busy→idle @1791207325173（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=6 min=587 p50=598 p99=713 max=713 B
  - message.updated: n=109 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=29 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=55 min=598 p50=666 p99=872 max=872 B
  - session.status: n=82 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=34 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=20 min=243 p50=243 p99=243 max=243 B
事件总数 2359
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=4 p50=98ms p95=315ms max=315ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 27
  - [orphan] parent_not_in_nodes: parentId=session_1791206660933_akxk1cq01 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660886_srwlfil0c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660828_8jidw7ndt 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660886_srwlfil0c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660886_srwlfil0c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660828_8jidw7ndt 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660886_srwlfil0c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660933_akxk1cq01 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660886_srwlfil0c 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791206660803_vhjnxchna 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 416，首行 seq 124，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 198 / 聚合 1951（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 513ms
核 KRL: ACTIVE，就绪耗时 513ms
桥 BRG: IDLE，就绪耗时 513ms
渲 RND: ACTIVE，就绪耗时 513ms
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
