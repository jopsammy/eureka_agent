eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T11:02:06.389Z
实例标识: B3P0ONB（mode=dev，offset=0）
主进程 uptime: 00:03:43
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-08T11:02:06.389Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T11:02:05.974Z（reportAge=415ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 5 次，最长 147ms，p50=113ms p99=147ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T11:01:18.864Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:02:05.973Z
链位 2 核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-08T11:02:05.973Z
链位 3 桥 BRG: IDLE，末次应答 33ms，asOf 2026-10-08T11:02:05.973Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:02:05.973Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T11:02:05.973Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:02:05.973Z
核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-08T11:02:05.973Z
桥 BRG: IDLE，末次应答 33ms，asOf 2026-10-08T11:02:05.973Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T11:02:05.973Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T11:02:05.973Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-08T11:00:29.397Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T11:00:28.452Z
U1: IDLE，末次活动 2026-10-08T10:58:11.970Z
U2: IDLE，末次活动 2026-10-08T11:00:29.327Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T11:02:05.974Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee875c81fffeuIXsPnUqE9fevd 行=session_1791457231935_6xr038j88 执行一条 bash 命令 (@general subagent)/delegation/idle
  - 核=ses_ee588788dffe0l4SdOjpvmjv4z 行=session_1791457231679_x4krvefqu 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee588805cffezK03uQhpmwrY9P 行=session_1791457231657_zje0ektg8 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee5886c9bffe316Ll08XV0Vy3j 行=session_1791457231669_nxos87l3i GN-004/governance/idle
  - 核=ses_ee5887f80ffeaxH0cp9zT6Bla8 行=session_1791457231710_83li945ug f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee5875086ffeqtU5MRtgGCV734 行=session_1791457231615_ip1ay3p5v 执行任务U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee4d5a425ffecT3zhCxE5z2Xxc#1 ses=ses_ee4d5a425ffecT3zhCxE5z2Xxc admitted=1791457130408 送模型=1791457130436 差=28ms step=2 首工具=1791457131870 end=1791457149426(stop)
  - ses_ee4d580dbffeWRD3K3L76OrXW4#2 ses=ses_ee4d580dbffeWRD3K3L76OrXW4 admitted=1791457132372 送模型=1791457132381 差=9ms step=1 首工具=1791457155686 end=1791457235939(tool-calls)
  - ses_ee4d57f24ffe8swcjdGPiR5sAg#3 ses=ses_ee4d57f24ffe8swcjdGPiR5sAg admitted=1791457132837 送模型=1791457132837 差=0ms step=1 首工具=1791457156447 end=进行中
  - ses_ee4d5756fffed1IJjVr0AiPcLt#4 ses=ses_ee4d5756fffed1IJjVr0AiPcLt admitted=1791457156687 送模型=1791457156872 差=185ms step=1 首工具=1791457160247 end=进行中
  - ses_ee4d56c60ffeUONE1SbMdDUNDx#5 ses=ses_ee4d56c60ffeUONE1SbMdDUNDx admitted=1791457160256 送模型=1791457160256 差=0ms step=5 首工具=1791457167296 end=1791457181711(tool-calls)
  - ses_ee4d5a425ffecT3zhCxE5z2Xxc#6 ses=ses_ee4d5a425ffecT3zhCxE5z2Xxc admitted=1791457237060 送模型=1791457237200 差=140ms step=1 首工具=null end=1791457245490(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 36 个，深度不可判（孤儿/环）0 个
  -  session_1791457245952_3i8fh6uvp 核= origin=user status=idle name=未命名
  -  session_1791457231974_ppur0tq6m 核=ses_ee87af433ffefMDR08jfEfh2Uj origin=user status=idle name=严格两步命令执行流程
  -  session_1791457231964_59svkp58l 核=ses_ee87ac352ffeBxzGJX4XEfS3eT origin=user status=idle name=写入 S2:步2 状态锚点文件
  -  session_1791457231954_umt54mwyn 核=ses_ee879bff1ffeDKS0XcZKedSQhD origin=user status=idle name=执行 python 打印命令
  -  session_1791457231945_4oss6d9wr 核=ses_ee87ad81effeOg00J0BfDjNyLk origin=user status=idle name=写入 S2:步1 状态锚点
  - # session_1791457231935_6xr038j88 核=ses_ee875c81fffeuIXsPnUqE9fevd origin=delegation status=idle name=执行一条 bash 命令 (@general subagent)
  -  session_1791457231923_0cqam0mf2 核=ses_ee875e285ffeM2QlecyWLBkKPA origin=user status=idle name=两步执行 bash 与子代理命令
  -  session_1791457231912_pob04vt67 核=ses_ee87264f6ffe4eky9RvlayXfkY origin=user status=idle name=运行 Python 命令打印指定字符串
  -  session_1791457231903_s3rs38u9y 核=ses_ee84243bdffeJIjH69aImv16xv origin=user status=idle name=New session - 2026-10-07T19:01:12.898Z
  -  session_1791457231893_8w6i4jv95 核=ses_ee83d380cffeCXL7y400NS3pd6 origin=user status=idle name=New session - 2026-10-07T19:06:43.571Z
  -  session_1791457231884_6xn698ti0 核=ses_ee81da36cffekPya48ARzLfRBp origin=user status=idle name=New session - 2026-10-07T19:41:13.235Z
  -  session_1791457231874_isqr0sjud 核=ses_ee825da0affeXiLw1fNQuavu39 origin=user status=idle name=New session - 2026-10-07T19:32:14.965Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 18 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee4d57f24ffe8swcjdGPiR5sAg [lifecycle] spawned→finished @1791457235628（subagent-finish）
  - ses_ee4d57f24ffe8swcjdGPiR5sAg [kernel] busy→idle @1791457235655（session.status）
  - ses_ee4d5756fffed1IJjVr0AiPcLt [lifecycle] spawned→finished @1791457235767（subagent-finish）
  - ses_ee4d5756fffed1IJjVr0AiPcLt [kernel] busy→idle @1791457235790（session.status）
  - ses_ee4d580dbffeWRD3K3L76OrXW4 [lifecycle] spawned→finished @1791457236890（subagent-finish）
  - ses_ee4d580dbffeWRD3K3L76OrXW4 [kernel] busy→idle @1791457236928（session.status）
  - ses_ee4d5a425ffecT3zhCxE5z2Xxc [kernel] idle→busy @1791457237200（session.status）
  - ses_ee4d5a425ffecT3zhCxE5z2Xxc [kernel] busy→idle @1791457245597（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.updated: n=26 min=637 p50=710 p99=759 max=759 B
  - message.updated: n=52 min=365 p50=571 p99=673 max=673 B
  - session.next.text.started: n=10 min=225 p50=225 p99=225 max=225 B
  - session.status: n=50 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=14 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=11 min=243 p50=243 p99=243 max=243 B
  - session.next.reasoning.started: n=11 min=235 p50=235 p99=235 max=235 B
事件总数 3327
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=490ms p95=826ms max=826ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 327，首行 seq 81，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 92 / 聚合 3072（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 511ms
核 KRL: ACTIVE，就绪耗时 511ms
桥 BRG: IDLE，就绪耗时 511ms
渲 RND: ACTIVE，就绪耗时 511ms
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
