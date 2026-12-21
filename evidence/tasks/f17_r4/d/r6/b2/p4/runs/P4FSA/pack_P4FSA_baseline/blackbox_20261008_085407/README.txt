eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T00:54:07.609Z
实例标识: P4FSA（mode=dev，offset=0）
主进程 uptime: 00:06:26
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=515ms，T_path_ok=1500ms，判定时刻 2026-10-08T00:54:07.609Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T00:54:07.352Z（reportAge=257ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 515ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 21 次，最长 205ms，p50=64ms p99=205ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T00:52:14.524Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:54:07.397Z
链位 2 核 KRL: FAILED，末次应答 3ms，asOf 2026-10-08T00:54:07.397Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-08T00:54:07.397Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:54:07.397Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T00:54:07.397Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:54:07.397Z
核 KRL: FAILED，末次应答 3ms，asOf 2026-10-08T00:54:07.397Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-08T00:54:07.397Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:54:07.397Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T00:54:07.397Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 0ms，asOf 2026-10-08T00:52:10.605Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T00:52:09.985Z
U1: IDLE，末次活动 2026-10-08T00:47:35.399Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T00:54:07.352Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee92cacbaffeyCeA7K3uxX6fbv 行=session_1791420732371_oo8npufs0 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791420732352_kxrbp9rea 统计 modules 下 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr 行=session_1791420732332_v66841nlo 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbcad5ffeDK7upFDFe4ZAe8 行=session_1791420732323_cpkcn3tb7 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbc922ffeKDdpjZOnH90MqS 行=session_1791420732327_7t2v3a0r4 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbbf4bffeDYnq9kczQ7Gi2o 行=session_1791420732337_qim5eq1x2 GN-004/governance/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 21 个，深度不可判（孤儿/环）0 个
  -  session_1791420760218_5idgtgpr7 核= origin=user status=idle name=未命名
  -  session_1791420751160_wc4pk5780 核= origin=user status=idle name=未命名
  -  session_1791420742116_ktgg71q1j 核= origin=user status=idle name=未命名
  -  session_1791420737016_05bpkfi0q 核= origin=user status=idle name=未命名
  -  session_1791420732375_4hc3hq8hn 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=New session - 2026-10-07T14:18:28.902Z
  - # session_1791420732371_oo8npufs0 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791420732366_x2fugemjc 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=New session - 2026-10-07T14:44:35.951Z
  -  session_1791420732361_ho65uiiph 核=ses_ee9247c2fffeo37cdccu5Coslq origin=user status=idle name=执行 echo F21FIXF-225359 并返回原始输出
  -  session_1791420732357_qezxsqgpx 核=ses_ee9232ef6ffen75qkeNrvXs4bC origin=user status=idle name=执行 echo 命令并返回原始输出
  - # session_1791420732352_kxrbp9rea 核=ses_ee91e462cffebnP9Dn2L3cFUMm origin=delegation status=idle name=统计 modules 下 py 文件数 (@explore subagent)
  -  session_1791420732347_9q48jkn3w 核=ses_ee91ed72fffezKGpeDjjOjJX8K origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  -  session_1791420732342_5yi56kgfd 核=ses_ee90a4dacffeQdFxdlgqTi3Ilf origin=user status=idle name=执行 echo 命令并原样返回输出
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=1 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=1 min=83 p50=83 p99=83 max=83 B
事件总数 50
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 126 条，seq 游标 168，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 45 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 513ms
核 KRL: FAILED，就绪耗时 513ms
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
