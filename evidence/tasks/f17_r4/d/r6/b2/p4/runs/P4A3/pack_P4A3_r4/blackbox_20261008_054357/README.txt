eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T21:43:57.319Z
实例标识: P4A3（mode=dev，offset=0）
主进程 uptime: 00:07:26
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=1444ms，T_path_ok=1500ms，判定时刻 2026-10-07T21:43:57.319Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T21:43:57.051Z（reportAge=268ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1444ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 751 次，最长 212ms，p50=65ms p99=82ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T21:38:50.057Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T21:43:57.050Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T21:43:57.050Z
链位 3 桥 BRG: IDLE，末次应答 60ms，asOf 2026-10-07T21:43:57.050Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T21:43:57.050Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T21:43:57.050Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T21:43:57.050Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-07T21:43:57.050Z
桥 BRG: IDLE，末次应答 60ms，asOf 2026-10-07T21:43:57.050Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T21:43:57.050Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T21:43:57.050Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-07T21:38:44.789Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T21:38:44.309Z
U1: IDLE，末次活动 2026-10-07T21:36:24.393Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T21:43:57.051Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ee961384fffeR15LbtY9e6b1Z0 行=session_1791409128228_f06rkmpcy Count py files in modules (@explore subagent)/delegation/idle
  - 核=ses_ee956e4bbffepJOStMHr4WkQKx 行=session_1791409128218_dexbcq71l 统计modules下.py文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee9444539ffe15ehxcOob5Ajon 行=session_1791409128205_xp82akruc 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee92cacbaffeyCeA7K3uxX6fbv 行=session_1791409128193_n9lzg7rvk 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD#1 ses=ses_ee7b0ab2effe9QHhMEJTRqTZwD admitted=1791409218102 送模型=1791409218111 差=9ms step=null 首工具=null end=进行中
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD#2 ses=ses_ee7b0ab2effe9QHhMEJTRqTZwD admitted=1791409231256 送模型=1791409231280 差=24ms step=1 首工具=null end=1791409252945(stop)
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD#3 ses=ses_ee7b0ab2effe9QHhMEJTRqTZwD admitted=1791409275530 送模型=1791409275635 差=105ms step=1 首工具=null end=1791409325871(stop)
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD#4 ses=ses_ee7b0ab2effe9QHhMEJTRqTZwD admitted=1791409360808 送模型=1791409360934 差=126ms step=1 首工具=null end=1791409410789(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 18 个，深度不可判（孤儿/环）0 个
  -  session_1791409133572_1oo3avkq1 核=ses_ee7b0ab2effe9QHhMEJTRqTZwD origin=user status=idle name=未命名
  -  session_1791409128233_ka6zy8k7k 核=ses_ee9b4e0caffeqG6tM932RLWIhz origin=user status=idle name=New session - 2026-10-07T12:16:24.373Z
  - # session_1791409128228_f06rkmpcy 核=ses_ee961384fffeR15LbtY9e6b1Z0 origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791409128223_n07jsti9m 核=ses_ee961cf2fffefWr1lzNypKThzh origin=user status=idle name=New session - 2026-10-07T13:47:08.368Z
  - # session_1791409128218_dexbcq71l 核=ses_ee956e4bbffepJOStMHr4WkQKx origin=delegation status=idle name=统计modules下.py文件数 (@explore subagent)
  -  session_1791409128212_kiibm6xu6 核=ses_ee957a89affevocR9ha2uepb6I origin=user status=idle name=New session - 2026-10-07T13:58:13.605Z
  - # session_1791409128205_xp82akruc 核=ses_ee9444539ffe15ehxcOob5Ajon origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791409128199_14x59ngix 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=New session - 2026-10-07T14:18:28.902Z
  - # session_1791409128193_n9lzg7rvk 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791409128187_dbxnrsp6d 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=New session - 2026-10-07T14:44:35.951Z
  -  session_1791409128182_0nyo5qv2o 核=ses_ee9247c2fffeo37cdccu5Coslq origin=user status=idle name=执行 echo F21FIXF-225359 并返回原始输出
  -  session_1791409128175_u2kek39tl 核=ses_ee9232ef6ffen75qkeNrvXs4bC origin=user status=idle name=执行 echo 命令并返回原始输出
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 8 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] null→busy @1791409218111（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] busy→idle @1791409218112（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] idle→busy @1791409231280（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] busy→idle @1791409252955（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] idle→busy @1791409275635（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] busy→idle @1791409326018（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] idle→busy @1791409360934（session.status）
  - ses_ee7b0ab2effe9QHhMEJTRqTZwD [kernel] busy→idle @1791409410908（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=4 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=613 p50=613 p99=613 max=613 B
  - message.updated: n=19 min=365 p50=391 p99=645 max=645 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=10 min=613 p50=682 p99=684 max=684 B
  - session.status: n=18 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=6 min=133 p50=133 p99=133 max=133 B
事件总数 7465
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 195 条，seq 游标 348，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 170 / 聚合 7240（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 507ms
核 KRL: FAILED，就绪耗时 507ms
桥 BRG: IDLE，就绪耗时 507ms
渲 RND: ACTIVE，就绪耗时 507ms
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
