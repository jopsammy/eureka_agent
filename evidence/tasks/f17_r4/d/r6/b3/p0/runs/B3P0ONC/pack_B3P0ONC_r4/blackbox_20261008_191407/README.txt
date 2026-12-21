eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T11:14:07.803Z
实例标识: B3P0ONC（mode=dev，offset=0）
主进程 uptime: 00:10:10
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: broken（PULSE AGE=1684ms，T_path_ok=1500ms，判定时刻 2026-10-08T11:14:07.803Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T11:14:07.465Z（reportAge=338ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1684ms，链线形态（渲染层判定）: broken
事件循环阻塞: longTask 累计 1578 次，最长 221ms，p50=118ms p99=152ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T11:05:59.059Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:14:05.779Z
链位 2 核 KRL: ACTIVE，末次应答 52ms，asOf 2026-10-08T11:14:05.779Z
链位 3 桥 BRG: IDLE，末次应答 1634ms，asOf 2026-10-08T11:14:05.779Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:14:05.779Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T11:14:05.779Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:14:05.779Z
核 KRL: ACTIVE，末次应答 52ms，asOf 2026-10-08T11:14:05.779Z
桥 BRG: IDLE，末次应答 1634ms，asOf 2026-10-08T11:14:05.779Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:14:05.779Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T11:14:05.779Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T11:05:53.776Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T11:05:53.050Z
U1: IDLE，末次活动 2026-10-08T11:03:46.379Z
U2: IDLE，末次活动 2026-10-08T11:04:21.215Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T11:14:07.465Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee875c81fffeuIXsPnUqE9fevd 行=session_1791457556230_z0qvftojl 执行一条 bash 命令 (@general subagent)/delegation/idle
  - 核=ses_ee588788dffe0l4SdOjpvmjv4z 行=session_1791457556049_sjp2ydiqg 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee588805cffezK03uQhpmwrY9P 行=session_1791457556030_4dmz2olly f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee5886c9bffe316Ll08XV0Vy3j 行=session_1791457556038_e7y1jj0yg GN-004/governance/idle
  - 核=ses_ee5887f80ffeaxH0cp9zT6Bla8 行=session_1791457556069_3no27x2iq f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee5875086ffeqtU5MRtgGCV734 行=session_1791457556002_t8ih4auim 执行任务U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc#1 ses=ses_ee4cd9fbeffeuJayA5upIn4Luc admitted=1791457653554 送模型=1791457653578 差=24ms step=1 首工具=null end=1791457667853(stop)
  - ses_ee4cd9fbeffeuJayA5upIn4Luc#2 ses=ses_ee4cd9fbeffeuJayA5upIn4Luc admitted=1791457690743 送模型=1791457690897 差=154ms step=1 首工具=null end=1791457762532(stop)
  - ses_ee4cd9fbeffeuJayA5upIn4Luc#3 ses=ses_ee4cd9fbeffeuJayA5upIn4Luc admitted=1791457805361 送模型=1791457805490 差=129ms step=1 首工具=null end=1791457875147(stop)
  - ses_ee4cd9fbeffeuJayA5upIn4Luc#4 ses=ses_ee4cd9fbeffeuJayA5upIn4Luc admitted=1791457920795 送模型=1791457920941 差=146ms step=1 首工具=null end=1791458013649(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 35 个，深度不可判（孤儿/环）0 个
  -  session_1791457567171_pkuwce6nz 核=ses_ee4cd9fbeffeuJayA5upIn4Luc origin=user status=idle name=未命名
  -  session_1791457556255_712ovss1d 核=ses_ee87ac352ffeBxzGJX4XEfS3eT origin=user status=idle name=写入 S2:步2 状态锚点文件
  -  session_1791457556246_2mbeixq8q 核=ses_ee879bff1ffeDKS0XcZKedSQhD origin=user status=idle name=执行 python 打印命令
  -  session_1791457556238_j1a0xmin2 核=ses_ee87ad81effeOg00J0BfDjNyLk origin=user status=idle name=写入 S2:步1 状态锚点
  - # session_1791457556230_z0qvftojl 核=ses_ee875c81fffeuIXsPnUqE9fevd origin=delegation status=idle name=执行一条 bash 命令 (@general subagent)
  -  session_1791457556223_nprq11tku 核=ses_ee875e285ffeM2QlecyWLBkKPA origin=user status=idle name=两步执行 bash 与子代理命令
  -  session_1791457556216_4ye3066j8 核=ses_ee87264f6ffe4eky9RvlayXfkY origin=user status=idle name=运行 Python 命令打印指定字符串
  -  session_1791457556205_83mjxhanj 核=ses_ee84243bdffeJIjH69aImv16xv origin=user status=idle name=New session - 2026-10-07T19:01:12.898Z
  -  session_1791457556197_dizk3sh5l 核=ses_ee83d380cffeCXL7y400NS3pd6 origin=user status=idle name=New session - 2026-10-07T19:06:43.571Z
  -  session_1791457556189_w52xu2bec 核=ses_ee81da36cffekPya48ARzLfRBp origin=user status=idle name=New session - 2026-10-07T19:41:13.235Z
  -  session_1791457556181_796ifqq07 核=ses_ee825da0affeXiLw1fNQuavu39 origin=user status=idle name=New session - 2026-10-07T19:32:14.965Z
  -  session_1791457556173_uyk5kf35o 核=ses_ee813c495ffex8oIzWeDfc2g3H origin=user status=idle name=New session - 2026-10-07T19:52:00.106Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 8 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] null→busy @1791457653578（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] busy→idle @1791457667875（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] idle→busy @1791457690897（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] busy→idle @1791457762694（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] idle→busy @1791457805490（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] busy→idle @1791457875299（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] idle→busy @1791457920941（session.status）
  - ses_ee4cd9fbeffeuJayA5upIn4Luc [kernel] busy→idle @1791458013877（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=24 min=365 p50=571 p99=644 max=644 B
  - session.next.text.started: n=8 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=13 min=613 p50=690 p99=690 max=690 B
  - session.status: n=20 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=8 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=4 min=243 p50=243 p99=243 max=243 B
事件总数 7775
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 187 条，seq 游标 214，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 45 / 聚合 7684（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: ACTIVE，就绪耗时 517ms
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
