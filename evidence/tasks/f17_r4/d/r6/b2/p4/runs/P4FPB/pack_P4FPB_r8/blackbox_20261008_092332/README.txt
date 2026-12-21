eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T01:23:32.436Z
实例标识: P4FPB（mode=dev，offset=0）
主进程 uptime: 00:20:42
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=789ms，T_path_ok=1500ms，判定时刻 2026-10-08T01:23:32.436Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T01:23:31.966Z（reportAge=470ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 789ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 1634 次，最长 293ms，p50=85ms p99=284ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T01:05:05.484Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:23:31.964Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-08T01:23:31.964Z
链位 3 桥 BRG: IDLE，末次应答 186ms，asOf 2026-10-08T01:23:31.964Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:23:31.964Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T01:23:31.964Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:23:31.964Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-08T01:23:31.964Z
桥 BRG: IDLE，末次应答 186ms，asOf 2026-10-08T01:23:31.964Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:23:31.964Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T01:23:31.964Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-08T01:05:01.562Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T01:05:01.083Z
U1: IDLE，末次活动 2026-10-08T01:02:44.083Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T01:23:31.966Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791421503015_eeiivpx7g 统计 modules 下 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr 行=session_1791421502989_s371bn3nz 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbcad5ffeDK7upFDFe4ZAe8 行=session_1791421502974_4ukg6nt0j f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbc922ffeKDdpjZOnH90MqS 行=session_1791421502982_26jwtpv32 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbbf4bffeDYnq9kczQ7Gi2o 行=session_1791421502995_32v4x24l0 GN-004/governance/idle
  - 核=ses_ee8caabd2ffewKZsR2je7wwZv0 行=session_1791421502953_dhkgls2j0 执行任务U (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 7 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT#1 ses=ses_ee6f2d3f6ffeRDKu4pDouFSOwT admitted=1791421884079 送模型=1791421884094 差=15ms step=1 首工具=null end=1791421899691(stop)
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT#2 ses=ses_ee6f2d3f6ffeRDKu4pDouFSOwT admitted=1791421920677 送模型=1791421920769 差=92ms step=1 首工具=null end=进行中
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT#3 ses=ses_ee6f2d3f6ffeRDKu4pDouFSOwT admitted=1791422012398 送模型=1791422012521 差=123ms step=1 首工具=null end=1791422054812(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#4 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791422075426 送模型=1791422075573 差=147ms step=1 首工具=null end=1791422137392(stop)
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT#5 ses=ses_ee6f2d3f6ffeRDKu4pDouFSOwT admitted=1791422137810 送模型=1791422137917 差=107ms step=1 首工具=null end=进行中
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT#6 ses=ses_ee6f2d3f6ffeRDKu4pDouFSOwT admitted=1791422258822 送模型=1791422258942 差=120ms step=1 首工具=null end=进行中
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT#7 ses=ses_ee6f2d3f6ffeRDKu4pDouFSOwT admitted=1791422578203 送模型=1791422578238 差=35ms step=1 首工具=null end=1791422597466(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 22 个，深度不可判（孤儿/环）0 个
  -  session_1791421642043_1vibpvodh 核=ses_ee6f2d3f6ffeRDKu4pDouFSOwT origin=user status=idle name=未命名
  -  session_1791421632974_4c3avbmtu 核= origin=user status=idle name=未命名
  -  session_1791421623914_4yctxyvhf 核= origin=user status=idle name=未命名
  -  session_1791421618846_hiqkolv7g 核= origin=user status=idle name=未命名
  -  session_1791421531269_65ro7lev9 核= origin=user status=idle name=未命名
  -  session_1791421522226_9g986ta1g 核= origin=user status=idle name=未命名
  -  session_1791421513167_d78e8xy7h 核= origin=user status=idle name=未命名
  -  session_1791421507746_8gp0cdefo 核= origin=user status=idle name=未命名
  -  session_1791421503035_1oux9ehm4 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=New session - 2026-10-07T14:44:35.951Z
  -  session_1791421503028_1yci6thfl 核=ses_ee9247c2fffeo37cdccu5Coslq origin=user status=idle name=执行 echo F21FIXF-225359 并返回原始输出
  -  session_1791421503021_kpqexqlh5 核=ses_ee9232ef6ffen75qkeNrvXs4bC origin=user status=idle name=执行 echo 命令并返回原始输出
  - # session_1791421503015_eeiivpx7g 核=ses_ee91e462cffebnP9Dn2L3cFUMm origin=delegation status=idle name=统计 modules 下 py 文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 8 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT [kernel] null→busy @1791421884094（session.status）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT [kernel] busy→idle @1791421899699（session.status）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT [kernel] idle→busy @1791421920769（session.status）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT [kernel] busy→idle @1791422054813（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1791422075573（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791422137603（session.status）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT [kernel] idle→busy @1791422137917（session.status）
  - ses_ee6f2d3f6ffeRDKu4pDouFSOwT [kernel] busy→idle @1791422597473（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=8 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=33 min=365 p50=391 p99=646 max=646 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=18 min=687 p50=697 p99=699 max=699 B
  - session.status: n=26 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=11 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=7 min=243 p50=243 p99=243 max=243 B
  - session.next.reasoning.started: n=7 min=235 p50=235 p99=235 max=235 B
事件总数 12512
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 359，首行 seq 34，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 152 / 聚合 12279（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 516ms
核 KRL: FAILED，就绪耗时 516ms
桥 BRG: IDLE，就绪耗时 516ms
渲 RND: ACTIVE，就绪耗时 516ms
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
