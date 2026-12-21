eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T20:08:53.024Z
实例标识: P4DSB（mode=dev，offset=0）
主进程 uptime: 00:20:50
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=1002ms，T_path_ok=1500ms，判定时刻 2026-10-07T20:08:53.024Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T20:08:52.009Z（reportAge=1015ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1002ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 243 次，最长 181ms，p50=61ms p99=180ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T19:57:51.793Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T20:08:52.918Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T20:08:52.918Z
链位 3 桥 BRG: IDLE，末次应答 31ms，asOf 2026-10-07T20:08:52.918Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T20:08:52.918Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T20:08:52.918Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T20:08:52.918Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T20:08:52.918Z
桥 BRG: IDLE，末次应答 31ms，asOf 2026-10-07T20:08:52.918Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T20:08:52.918Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T20:08:52.918Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-07T20:08:52.406Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-10-07T20:08:51.837Z
U1: IDLE，末次活动 2026-10-07T19:47:54.589Z
U2: IDLE，末次活动 2026-10-07T20:08:28.209Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T20:08:52.009Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: permission_裁决 allow
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ee9ba196affeBhy5q2RjqPleoF 行=session_1791403067713_wicuxm1n4 统计 modules 顶层 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee9b45887ffe5MY5KsaipSbzAm 行=session_1791403067696_la86u74ho 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee961384fffeR15LbtY9e6b1Z0 行=session_1791403067679_j4f4skhew Count py files in modules (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee813c495ffex8oIzWeDfc2g3H#1 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402729170 送模型=1791402729244 差=74ms step=null 首工具=null end=进行中
  - ses_ee813c495ffex8oIzWeDfc2g3H#2 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402741735 送模型=1791402741771 差=36ms step=1 首工具=null end=1791402765593(stop)
  - ses_ee813c495ffex8oIzWeDfc2g3H#3 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402789660 送模型=1791402789737 差=77ms step=1 首工具=null end=1791402882584(stop)
  - ses_ee813c495ffex8oIzWeDfc2g3H#4 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402917210 送模型=1791402917356 差=146ms step=1 首工具=null end=1791402998723(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791403166058 送模型=1791403166157 差=99ms step=1 首工具=null end=1791403196637(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#6 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791403221166 送模型=1791403221449 差=283ms step=1 首工具=null end=1791403308756(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#7 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791403545746 送模型=1791403545780 差=34ms step=1 首工具=null end=1791403552642(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#8 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791403581943 送模型=1791403582244 差=301ms step=1 首工具=null end=1791403707270(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 18 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  - # session_1791403067713_wicuxm1n4 核=ses_ee9ba196affeBhy5q2RjqPleoF origin=delegation status=idle name=统计 modules 顶层 py 文件数 (@explore subagent)
  -  session_1791403067704_62azqfrkj 核=ses_ee9baa456ffeWHoM5RgIbNoZLs origin=user status=idle name=New session - 2026-10-07T12:10:06.633Z
  - # session_1791403067696_la86u74ho 核=ses_ee9b45887ffe5MY5KsaipSbzAm origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791403067687_n9yhy6x6k 核=ses_ee9b4e0caffeqG6tM932RLWIhz origin=user status=idle name=New session - 2026-10-07T12:16:24.373Z
  - # session_1791403067679_j4f4skhew 核=ses_ee961384fffeR15LbtY9e6b1Z0 origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791403067670_9ghwrll5k 核=ses_ee961cf2fffefWr1lzNypKThzh origin=user status=idle name=New session - 2026-10-07T13:47:08.368Z
  - # session_1791403067660_5mronfwgk 核=ses_ee956e4bbffepJOStMHr4WkQKx origin=delegation status=idle name=统计modules下.py文件数 (@explore subagent)
  -  session_1791403067649_4uqsefdtg 核=ses_ee957a89affevocR9ha2uepb6I origin=user status=idle name=New session - 2026-10-07T13:58:13.605Z
  - # session_1791403067640_9lqey8rb7 核=ses_ee9444539ffe15ehxcOob5Ajon origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791403067632_qrlp9d23e 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=New session - 2026-10-07T14:18:28.902Z
  - # session_1791403067623_ira5z7a3i 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1791403166157（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791403196649（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791403221449（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791403308979（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791403545780（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791403552653（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791403582244（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791403707730（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=4 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=611 p50=611 p99=611 max=611 B
  - message.updated: n=43 min=365 p50=391 p99=646 max=646 B
  - session.next.text.started: n=15 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=22 min=611 p50=686 p99=687 max=687 B
  - session.status: n=38 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=14 min=133 p50=133 p99=133 max=133 B
事件总数 13833
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791403067102_6xqncr01j 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791403067121_i6ji7ih21 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791403067111_h4uw031x1 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 439，首行 seq 161，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 214 / 聚合 13520（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 509ms
核 KRL: FAILED，就绪耗时 509ms
桥 BRG: IDLE，就绪耗时 509ms
渲 RND: ACTIVE，就绪耗时 509ms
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
