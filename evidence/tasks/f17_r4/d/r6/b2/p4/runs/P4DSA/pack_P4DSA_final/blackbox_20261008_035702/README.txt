eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T19:57:02.638Z
实例标识: P4DSA（mode=dev，offset=0）
主进程 uptime: 00:11:20
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=1000ms，T_path_ok=1500ms，判定时刻 2026-10-07T19:57:02.638Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T19:57:01.632Z（reportAge=1006ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1000ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 250 次，最长 1250ms，p50=119ms p99=1016ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T19:50:21.087Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:57:02.337Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T19:57:02.337Z
链位 3 桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-07T19:57:02.337Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:57:02.337Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T19:57:02.337Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:57:02.337Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T19:57:02.337Z
桥 BRG: IDLE，末次应答 30ms，asOf 2026-10-07T19:57:02.337Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T19:57:02.337Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T19:57:02.337Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 3ms，asOf 2026-10-07T19:50:14.413Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T19:50:13.932Z
U1: IDLE，末次活动 2026-10-07T19:45:35.212Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T19:57:01.632Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ee9ba196affeBhy5q2RjqPleoF 行=session_1791402617165_fipi77wav 统计 modules 顶层 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee9b45887ffe5MY5KsaipSbzAm 行=session_1791402617145_p4n0e1ehp 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee961384fffeR15LbtY9e6b1Z0 行=session_1791402617126_pdk5htdc2 Count py files in modules (@explore subagent)/delegation/idle
  - 核=ses_ee956e4bbffepJOStMHr4WkQKx 行=session_1791402617107_kqrlcrs7o 统计modules下.py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee813c495ffex8oIzWeDfc2g3H#1 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402729174 送模型=1791402729244 差=70ms step=null 首工具=null end=进行中
  - ses_ee813c495ffex8oIzWeDfc2g3H#2 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402741736 送模型=1791402741771 差=35ms step=1 首工具=null end=1791402765593(stop)
  - ses_ee813c495ffex8oIzWeDfc2g3H#3 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402789690 送模型=1791402789862 差=172ms step=1 首工具=null end=1791402884169(stop)
  - ses_ee813c495ffex8oIzWeDfc2g3H#4 ses=ses_ee813c495ffex8oIzWeDfc2g3H admitted=1791402917215 送模型=1791402917334 差=119ms step=1 首工具=null end=1791402999851(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 19 个，深度不可判（孤儿/环）0 个
  -  session_1791402631712_8zg69sajz 核=ses_ee813c495ffex8oIzWeDfc2g3H origin=user status=idle name=未命名
  -  session_1791402617172_7xwpwcj4r 核=ses_ee9c5aae2ffeVzMaHH2qgo5rt2 origin=user status=idle name=New session - 2026-10-07T11:58:04.061Z
  - # session_1791402617165_fipi77wav 核=ses_ee9ba196affeBhy5q2RjqPleoF origin=delegation status=idle name=统计 modules 顶层 py 文件数 (@explore subagent)
  -  session_1791402617154_kp7verswu 核=ses_ee9baa456ffeWHoM5RgIbNoZLs origin=user status=idle name=New session - 2026-10-07T12:10:06.633Z
  - # session_1791402617145_p4n0e1ehp 核=ses_ee9b45887ffe5MY5KsaipSbzAm origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791402617136_mxod87kyh 核=ses_ee9b4e0caffeqG6tM932RLWIhz origin=user status=idle name=New session - 2026-10-07T12:16:24.373Z
  - # session_1791402617126_pdk5htdc2 核=ses_ee961384fffeR15LbtY9e6b1Z0 origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791402617116_mhl8tlgvs 核=ses_ee961cf2fffefWr1lzNypKThzh origin=user status=idle name=New session - 2026-10-07T13:47:08.368Z
  - # session_1791402617107_kqrlcrs7o 核=ses_ee956e4bbffepJOStMHr4WkQKx origin=delegation status=idle name=统计modules下.py文件数 (@explore subagent)
  -  session_1791402617095_tcwtveuo4 核=ses_ee957a89affevocR9ha2uepb6I origin=user status=idle name=New session - 2026-10-07T13:58:13.605Z
  - # session_1791402617086_xh70vb1ne 核=ses_ee9444539ffe15ehxcOob5Ajon origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791402617077_crpxbkcct 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=New session - 2026-10-07T14:18:28.902Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 8 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] null→busy @1791402729244（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] busy→idle @1791402729246（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] idle→busy @1791402741771（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] busy→idle @1791402765605（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] idle→busy @1791402789862（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] busy→idle @1791402884323（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] idle→busy @1791402917334（session.status）
  - ses_ee813c495ffex8oIzWeDfc2g3H [kernel] busy→idle @1791403000014（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=4 min=80 p50=80 p99=80 max=80 B
  - integration.updated: n=4 min=83 p50=83 p99=83 max=83 B
  - catalog.updated: n=7 min=79 p50=79 p99=79 max=79 B
  - session.created: n=1 min=611 p50=611 p99=611 max=611 B
  - message.updated: n=19 min=365 p50=391 p99=645 max=645 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=10 min=611 p50=679 p99=682 max=682 B
  - session.status: n=18 min=141 p50=141 p99=141 max=141 B
事件总数 8478
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791402616480_vc71se4tx 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791402616503_x7dqbew3m 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 197 条，seq 游标 350，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 170 / 聚合 8251（使 seq 洞可解释）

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
