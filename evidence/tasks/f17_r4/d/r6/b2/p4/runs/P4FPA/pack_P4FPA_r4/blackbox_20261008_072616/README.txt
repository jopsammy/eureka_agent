eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T23:26:16.684Z
实例标识: P4FPA（mode=dev，offset=0）
主进程 uptime: 00:08:55
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=531ms，T_path_ok=1500ms，判定时刻 2026-10-07T23:26:16.684Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T23:26:16.409Z（reportAge=275ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 531ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 73 次，最长 446ms，p50=77ms p99=446ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T23:21:59.176Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:26:16.408Z
链位 2 核 KRL: FAILED，末次应答 30ms，asOf 2026-10-07T23:26:16.408Z
链位 3 桥 BRG: ACTIVE，末次应答 124ms，asOf 2026-10-07T23:26:16.408Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:26:16.408Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T23:26:16.408Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:26:16.408Z
核 KRL: FAILED，末次应答 30ms，asOf 2026-10-07T23:26:16.408Z
桥 BRG: ACTIVE，末次应答 124ms，asOf 2026-10-07T23:26:16.408Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T23:26:16.408Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T23:26:16.408Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 0ms，asOf 2026-10-07T23:21:55.497Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T23:21:55.018Z
U1: IDLE，末次活动 2026-10-07T23:17:15.313Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T23:26:16.409Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ee9444539ffe15ehxcOob5Ajon 行=session_1791415317118_sht6nu3al 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee92cacbaffeyCeA7K3uxX6fbv 行=session_1791415317105_7symkipdg 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791415317079_md4tot91l 统计 modules 下 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 3 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#1 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791415405829 送模型=1791415405865 差=36ms step=1 首工具=null end=1791415555284(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791415555294 送模型=null 差=— step=null 首工具=null end=进行中
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791415569638 送模型=1791415569703 差=65ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 20 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  -  session_1791415547769_g53kubnlk 核=ses_ee7512fb1ffeRGZ2XTuUYE1aNk origin=user status=idle name=分布式系统一致性模型与共识算法
  -  session_1791415317125_25hcxrf7a 核=ses_ee957a89affevocR9ha2uepb6I origin=user status=idle name=New session - 2026-10-07T13:58:13.605Z
  - # session_1791415317118_sht6nu3al 核=ses_ee9444539ffe15ehxcOob5Ajon origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791415317112_mu3nvohls 核=ses_ee9451d59ffen8j1h8NWk9yCiB origin=user status=idle name=New session - 2026-10-07T14:18:28.902Z
  - # session_1791415317105_7symkipdg 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791415317099_aasajqt20 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=New session - 2026-10-07T14:44:35.951Z
  -  session_1791415317092_8m8pgwoct 核=ses_ee9247c2fffeo37cdccu5Coslq origin=user status=idle name=执行 echo F21FIXF-225359 并返回原始输出
  -  session_1791415317085_r5a0ysg57 核=ses_ee9232ef6ffen75qkeNrvXs4bC origin=user status=idle name=执行 echo 命令并返回原始输出
  - # session_1791415317079_md4tot91l 核=ses_ee91e462cffebnP9Dn2L3cFUMm origin=delegation status=idle name=统计 modules 下 py 文件数 (@explore subagent)
  -  session_1791415317069_meb1ahkev 核=ses_ee91ed72fffezKGpeDjjOjJX8K origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  -  session_1791415317062_z4frhog0u 核=ses_ee90a4dacffeQdFxdlgqTi3Ilf origin=user status=idle name=执行 echo 命令并原样返回输出
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 6 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] null→busy @1791415405865（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791415413138（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791415555292（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791415555292（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791415569703（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791415569762（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=4 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=10 min=365 p50=571 p99=646 max=646 B
  - session.next.text.started: n=3 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=5 min=687 p50=687 p99=687 max=687 B
  - session.status: n=11 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=3 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
事件总数 1501
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 157 条，seq 游标 212，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 63 / 聚合 1410（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 506ms
核 KRL: FAILED，就绪耗时 506ms
桥 BRG: IDLE，就绪耗时 506ms
渲 RND: ACTIVE，就绪耗时 506ms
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
