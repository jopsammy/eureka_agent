eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T01:06:27.304Z
实例标识: P4FPA（mode=dev，offset=0）
主进程 uptime: 00:05:56
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-08T01:06:27.304Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T01:06:26.464Z（reportAge=840ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 10 次，最长 401ms，p50=60ms p99=401ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T01:05:05.647Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:06:26.966Z
链位 2 核 KRL: FAILED，末次应答 2ms，asOf 2026-10-08T01:06:26.966Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-08T01:06:26.966Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:06:26.966Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T01:06:26.966Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:06:26.966Z
核 KRL: FAILED，末次应答 2ms，asOf 2026-10-08T01:06:26.966Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-08T01:06:26.966Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T01:06:26.966Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T01:06:26.966Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 0ms，asOf 2026-10-08T01:05:01.060Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T01:05:00.370Z
U1: IDLE，末次活动 2026-10-08T01:00:25.473Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T01:06:26.464Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791421503004_ga2dafgvk 统计 modules 下 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr 行=session_1791421502977_28t9yad7e 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbcad5ffeDK7upFDFe4ZAe8 行=session_1791421502964_8rfopuktu f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbc922ffeKDdpjZOnH90MqS 行=session_1791421502970_ffe82wdzu f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbbf4bffeDYnq9kczQ7Gi2o 行=session_1791421502984_zdttg2wvi GN-004/governance/idle
  - 核=ses_ee8caabd2ffewKZsR2je7wwZv0 行=session_1791421502942_epja4cwex 执行任务U (@eureka subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 20 个，深度不可判（孤儿/环）0 个
  -  session_1791421503024_rxoxa7c7t 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=New session - 2026-10-07T14:44:35.951Z
  -  session_1791421503018_c249wkwuu 核=ses_ee9247c2fffeo37cdccu5Coslq origin=user status=idle name=执行 echo F21FIXF-225359 并返回原始输出
  -  session_1791421503011_56r2ub19n 核=ses_ee9232ef6ffen75qkeNrvXs4bC origin=user status=idle name=执行 echo 命令并返回原始输出
  - # session_1791421503004_ga2dafgvk 核=ses_ee91e462cffebnP9Dn2L3cFUMm origin=delegation status=idle name=统计 modules 下 py 文件数 (@explore subagent)
  -  session_1791421502998_ll9budhxd 核=ses_ee91ed72fffezKGpeDjjOjJX8K origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  -  session_1791421502991_15ppy3v4x 核=ses_ee90a4dacffeQdFxdlgqTi3Ilf origin=user status=idle name=执行 echo 命令并原样返回输出
  - # session_1791421502984_zdttg2wvi 核=ses_ee8dbbf4bffeDYnq9kczQ7Gi2o origin=governance status=idle name=GN-004
  - ## session_1791421502977_28t9yad7e 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791421502970_ffe82wdzu 核=ses_ee8dbc922ffeKDdpjZOnH90MqS origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791421502964_8rfopuktu 核=ses_ee8dbcad5ffeDK7upFDFe4ZAe8 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791421502957_lhmf3cexi 核=ses_ee8dbdf40ffeUW0DseTwhsrM7F origin=user status=idle name=顺序执行两个 eureka 子代理任务
  - # session_1791421502950_f5azsc5pm 核=ses_ee8cab28affeY41PN2EYMIg4iV origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
事件总数 1
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 120 条，seq 游标 119，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: FAILED，就绪耗时 512ms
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
