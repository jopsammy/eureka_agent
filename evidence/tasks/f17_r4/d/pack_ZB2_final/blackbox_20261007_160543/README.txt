eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T08:05:43.408Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:25
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=535ms，T_path_ok=1500ms，判定时刻 2026-10-07T08:05:43.408Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T08:05:42.213Z（reportAge=1195ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 535ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 82 次，最长 610ms，p50=156ms p99=610ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T08:03:38.481Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:05:43.103Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-07T08:05:43.103Z
链位 3 桥 BRG: ACTIVE，末次应答 299ms，asOf 2026-10-07T08:05:43.103Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:05:43.103Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:05:43.103Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:05:43.103Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-07T08:05:43.103Z
桥 BRG: ACTIVE，末次应答 299ms，asOf 2026-10-07T08:05:43.103Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:05:43.103Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:05:43.103Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-07T08:03:33.765Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T08:03:33.264Z
U1: IDLE，末次活动 2026-10-07T07:59:34.284Z
U2: IDLE，末次活动 2026-10-07T08:00:01.365Z
U3: IDLE，末次活动 2026-10-07T07:51:59.316Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T08:05:42.213Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 标记'人类直接介入/外部变更'：锚点状态 已闭合 与事件流投影 当前不可判定 不一致且无治理决策支撑
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 13 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_eecc7d73affeCEa7e7tsYBHcSD 行=session_1791360215759_1lesmc6yi 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_eecc888faffeKMk3ZSW8SMK0OO 行=session_1791360215766_95z3vrehv 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_eecc91844ffeFjEe7neTUrzkhL 行=session_1791360215774_aeo79205q 统计modules顶层py文件 (@explore subagent)/delegation/succeeded
  - 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 行=session_1791360215914_ksm8ulom3 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle
  - 核=ses_eed3df3eaffeIrWslQ2jcfZzds 行=session_1791360215921_8gp6cm5hm 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791360305665 送模型=1791360305732 差=67ms step=null 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791360325139 送模型=1791360325384 差=245ms step=1 首工具=null end=1791360335829(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 24 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  -  session_1791360215941_ef22519hy 核=ses_eed9a4b9cffe5s9iOV37QrC3Au origin=user status=idle name=New session - 2026-10-06T18:06:57.635Z
  -  session_1791360215934_fy3qgycs1 核=ses_eed932538ffe6Evl7GDxq1qfYW origin=user status=idle name=New session - 2026-10-06T18:14:46.215Z
  -  session_1791360215928_8jbp3pqiw 核=ses_eed82e8eeffeM0NbPOkQCgUTID origin=user status=idle name=New session - 2026-10-06T18:32:30.225Z
  - # session_1791360215921_8gp6cm5hm 核=ses_eed3df3eaffeIrWslQ2jcfZzds origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  - # session_1791360215914_ksm8ulom3 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  -  session_1791360215906_ei30bafdv 核=ses_eed3ed7a5ffem5gtdD397m2B0k origin=user status=idle name=New session - 2026-10-06T19:46:51.098Z
  - # session_1791360215900_rthi3o5k6 核=ses_eed2bbb1bffepSjH1HeylG9ynK origin=delegation status=idle name=统计py文件数 (@explore subagent)
  - # session_1791360215892_l47xt7an3 核=ses_eed2539d2ffeUlb9wiA117OZiD origin=delegation status=idle name=统计py文件数 (@explore subagent)
  -  session_1791360215882_t34rimlao 核=ses_eed2c722cffeeyszQv38ZRTY2z origin=user status=idle name=New session - 2026-10-06T20:06:56.723Z
  - # session_1791360215874_uihhacp9f 核=ses_eed1baa53ffe2hm87oz2sP2Fps origin=delegation status=idle name=统计modules顶层py文件数 (@explore subagent)
  - # session_1791360215866_jlqbtzr20 核=ses_eed1ab556ffehkbtoPmhLC1bF8 origin=delegation status=idle name=统计modules顶层py文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 7 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1791360305732（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791360305768（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791360325384（session.status）
  - ses_eecc7d73affeCEa7e7tsYBHcSD [coordinator] idle→succeeded @1791360326037（coordinator.diff）
  - ses_eecc888faffeKMk3ZSW8SMK0OO [coordinator] idle→succeeded @1791360326037（coordinator.diff）
  - ses_eecc91844ffeFjEe7neTUrzkhL [coordinator] idle→succeeded @1791360326037（coordinator.diff）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791360335976（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=7 min=365 p50=391 p99=645 max=645 B
  - session.next.text.started: n=3 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=4 min=685 p50=685 p99=685 max=685 B
  - session.status: n=8 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 251
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791360215439_3uatel68o 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791360215439_3uatel68o 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 139 条，seq 游标 190，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 58 / 聚合 171（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: FAILED，就绪耗时 517ms
桥 BRG: IDLE，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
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
