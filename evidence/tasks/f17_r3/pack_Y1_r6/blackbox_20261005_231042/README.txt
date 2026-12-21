eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T15:10:42.175Z
主进程 uptime: 00:08:40
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=816ms，T_path_ok=1500ms，判定时刻 2026-10-05T15:10:42.175Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T15:10:41.195Z（reportAge=980ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 816ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 338 次，最长 683ms，p50=183ms p99=628ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T15:04:20.503Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:10:41.194Z
链位 2 核 KRL: ACTIVE，末次应答 287ms，asOf 2026-10-05T15:10:41.194Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T15:10:41.194Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:10:41.194Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:10:41.194Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:10:41.194Z
核 KRL: ACTIVE，末次应答 287ms，asOf 2026-10-05T15:10:41.194Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-05T15:10:41.194Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T15:10:41.194Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T15:10:41.194Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-05T15:04:16.995Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T15:04:16.528Z
U1: IDLE，末次活动 2026-10-05T13:55:16.742Z
U2: IDLE，末次活动 2026-10-05T15:01:52.231Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: IDLE，末次活动 2026-10-05T13:55:16.514Z
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T15:10:41.195Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=4526s
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_f0f95e53dffe2LUF6XisNItKVt 行=session_1790739880777_s3h7s0hdf Web search OpenAI release/delegation/idle
  - 核=ses_f0f26c108ffedKSGF8X6zF3J0I 行=session_1790747164473_eoiluyio9 Count py files in modules/delegation/idle
  - 核=ses_f0f26bfbdffe0UxSkcH8ZIaXsc 行=session_1790747164791_f5dacjw3q Count py files in test_reports/delegation/idle
  - 核=ses_ef365c622ffepCc1ZwfKDCagGH 行=session_1791212802292_unx9eunq1 统计modules顶层py文件/delegation/succeeded
  - 核=ses_ef364ca67ffe0bFSiQUKcjtnvk 行=session_1791212864917_otwv4trtu 统计modules顶层py文件/delegation/succeeded
  - 核=ses_ef363b441ffeja1offcs2ZjV5G 行=session_1791212934913_gduol01ap 统计modules顶层py文件/delegation/succeeded
  - 核=ses_efd0ded00ffezpyJPy2R3LUsaw 行=session_1791212544786_wyqc65uf8 Geass/governance/idle
  - 核=ses_efd0d9d85ffeyyxFigvobzRoRP 行=session_1791212544767_mmdfz2wfy Homura/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0f968ad3ffe8fQQt199wieJjn#2 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791212766088 送模型=1791212766369 差=281ms step=1 首工具=null end=1791212774120(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#3 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791212794374 送模型=1791212794650 差=276ms step=2 首工具=1791212802230 end=1791212822213(stop)
  - ses_ef365c622ffepCc1ZwfKDCagGH#4 ses=ses_ef365c622ffepCc1ZwfKDCagGH admitted=1791212802587 送模型=1791212802929 差=342ms step=3 首工具=1791212805199 end=1791212809958(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#5 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791212858843 送模型=1791212859153 差=310ms step=2 首工具=1791212864869 end=1791212893108(stop)
  - ses_ef364ca67ffe0bFSiQUKcjtnvk#6 ses=ses_ef364ca67ffe0bFSiQUKcjtnvk admitted=1791212865152 送模型=1791212865596 差=444ms step=3 首工具=1791212876271 end=1791212886741(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#7 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791212930367 送模型=1791212930630 差=263ms step=2 首工具=1791212934847 end=1791212975368(stop)
  - ses_ef363b441ffeja1offcs2ZjV5G#8 ses=ses_ef363b441ffeja1offcs2ZjV5G admitted=1791212935152 送模型=1791212935524 差=372ms step=3 首工具=1791212946401 end=1791212967366(stop)
  - ses_f0f968ad3ffe8fQQt199wieJjn#9 ses=ses_f0f968ad3ffe8fQQt199wieJjn admitted=1791213023538 送模型=1791213023729 差=191ms step=1 首工具=null end=1791213030911(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 49 个，深度不可判（孤儿/环）0 个
  -  session_1790739802504_oy505msi7 核=ses_f0f968ad3ffe8fQQt199wieJjn origin=user status=idle name=未命名
  - # session_1791212934913_gduol01ap 核=ses_ef363b441ffeja1offcs2ZjV5G origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791212864917_otwv4trtu 核=ses_ef364ca67ffe0bFSiQUKcjtnvk origin=delegation status=succeeded name=统计modules顶层py文件
  - # session_1791212802292_unx9eunq1 核=ses_ef365c622ffepCc1ZwfKDCagGH origin=delegation status=succeeded name=统计modules顶层py文件
  -  session_1791212545216_z58upcna4 核=ses_efd224fe2ffeXOndYFyBpAWMpv origin=user status=idle name=New session - 2026-10-03T17:44:05.406Z
  -  session_1791212545205_mu3jezzf0 核=ses_efd224fd5ffe1pXBnmzbMy52e7 origin=user status=idle name=New session - 2026-10-03T17:44:05.420Z
  -  session_1791212545194_3u83997u2 核=ses_efd224fcdffeBur60TjII0Gu4b origin=user status=idle name=New session - 2026-10-03T17:44:05.436Z
  -  session_1791212545182_4t3tarvrm 核=ses_efd224fbbffeUaQZ7ul036kBH0 origin=user status=idle name=New session - 2026-10-03T17:44:05.447Z
  -  session_1791212545171_096xh392s 核=ses_efd224faaffeWh9HC96dTL2o05 origin=user status=idle name=New session - 2026-10-03T17:44:05.463Z
  -  session_1791212545161_ksmw72ujx 核=ses_efd224fa4ffewkbE60BkpHF7gg origin=user status=idle name=New session - 2026-10-03T17:44:05.468Z
  -  session_1791212545151_978crlf8o 核=ses_efd224f80ffeT5kkI1t1Nm3ToN origin=user status=idle name=New session - 2026-10-03T17:44:05.505Z
  -  session_1791212545141_7j9xhregh 核=ses_efd224f79ffe2qJoQQvDc52RFe origin=user status=idle name=New session - 2026-10-03T17:44:05.512Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 25 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef363b441ffeja1offcs2ZjV5G [lifecycle] null→spawned @1791212934911（subagent-start）
  - ses_ef363b441ffeja1offcs2ZjV5G [kernel] null→busy @1791212935524（session.status）
  - ses_ef363b441ffeja1offcs2ZjV5G [lifecycle] spawned→finished @1791212967722（subagent-finish）
  - ses_ef363b441ffeja1offcs2ZjV5G [kernel] busy→idle @1791212967736（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791212975694（session.status）
  - ses_ef363b441ffeja1offcs2ZjV5G [coordinator] running→succeeded @1791212979718（coordinator.diff）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] idle→busy @1791213023729（session.status）
  - ses_f0f968ad3ffe8fQQt199wieJjn [kernel] busy→idle @1791213031209（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - message.updated: n=90 min=365 p50=573 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=39 min=685 p50=685 p99=836 max=836 B
  - session.status: n=63 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=27 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=18 min=243 p50=243 p99=243 max=243 B
  - session.next.reasoning.started: n=17 min=235 p50=235 p99=235 max=235 B
事件总数 1712
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=60ms p95=64ms max=64ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791212544539_uuzof9yr9 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791212544539_uuzof9yr9 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791212544539_uuzof9yr9 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 358，首行 seq 68，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 156 / 聚合 1368（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 507ms
核 KRL: ACTIVE，就绪耗时 507ms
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
