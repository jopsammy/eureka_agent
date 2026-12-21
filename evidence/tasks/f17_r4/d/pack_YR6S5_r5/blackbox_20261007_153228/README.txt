eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:32:28.666Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:11:46
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=564ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:32:28.666Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:32:27.715Z（reportAge=951ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 564ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 387 次，最长 1262ms，p50=273ms p99=1003ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T07:23:10.805Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:32:27.714Z
链位 2 核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-07T07:32:27.714Z
链位 3 桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-07T07:32:27.714Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:32:27.714Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:32:27.714Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:32:27.714Z
核 KRL: ACTIVE，末次应答 13ms，asOf 2026-10-07T07:32:27.714Z
桥 BRG: UNKNOWN，末次应答 —，asOf 2026-10-07T07:32:27.714Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:32:27.714Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:32:27.714Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T07:23:02.078Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T07:23:01.527Z
U1: IDLE，末次活动 2026-10-07T06:56:06.308Z
U2: IDLE，末次活动 2026-10-07T07:23:01.901Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T07:32:27.715Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=149832s
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eeabc5115ffeGfkPIHhKq0Fpi9 行=session_1791358120354_7avbfe7yb 统计顶层 .py 文件数/delegation/succeeded
  - 核=ses_eeaba992affeQX9OlAHJqV7HLL 行=session_1791358329671_qoifi701n 统计顶层 .py 文件数 (@explore subagent)/delegation/succeeded
  - 核=ses_eeab90b46ffeUEgtkC7NbeVzPG 行=session_1791358334314_inb8g8pbf 统计顶层 .py 文件数/delegation/running
  - 核=ses_eee190066ffepP7prpUm8DwppL 行=session_1791357668898_ivkqcyilw b6-nat-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0dc51effeVeS2AUKqhiucar 行=session_1791357668833_e7qe0z93d b6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee0dccb3ffeqqs4tnQwXNqykS 行=session_1791357668846_5s6karyf7 b6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee0dd2d8ffeC2q87roWK2TYaz 行=session_1791357668860_lgfz1ryig b6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee0d05feffem2duePTaQzKsWR 行=session_1791357668795_gr5k7wq1g b6-nat-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 10 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeac0784cffexrv2sP3WWhtqOn#3 ses=ses_eeac0784cffexrv2sP3WWhtqOn admitted=1791357862658 送模型=1791357862878 差=220ms step=3 首工具=1791357912692 end=1791357923712(stop)
  - ses_eeac04d16ffebjR5PWmJOOAAlb#4 ses=ses_eeac04d16ffebjR5PWmJOOAAlb admitted=1791357924957 送模型=1791357925240 差=283ms step=3 首工具=1791357935408 end=1791357941161(stop)
  - ses_eeac01832ffe24qwH9rzkK3WaB#5 ses=ses_eeac01832ffe24qwH9rzkK3WaB admitted=1791357942323 送模型=1791357942868 差=545ms step=5 首工具=1791357959870 end=1791357978305(stop)
  - ses_eeabee9bdffe5fLc7JZWQnPLvr#6 ses=ses_eeabee9bdffe5fLc7JZWQnPLvr admitted=1791357979435 送模型=1791357979894 差=459ms step=1 首工具=null end=1791358013827(stop)
  - ses_eeabee9bdffe5fLc7JZWQnPLvr#7 ses=ses_eeabee9bdffe5fLc7JZWQnPLvr admitted=1791358081886 送模型=1791358082239 差=353ms step=1 首工具=null end=1791358092376(stop)
  - ses_eeabee9bdffe5fLc7JZWQnPLvr#8 ses=ses_eeabee9bdffe5fLc7JZWQnPLvr admitted=1791358117742 送模型=1791358118091 差=349ms step=2 首工具=1791358140613 end=1791358334555(stop)
  - ses_eeabc5115ffeGfkPIHhKq0Fpi9#9 ses=ses_eeabc5115ffeGfkPIHhKq0Fpi9 admitted=1791358141002 送模型=1791358141364 差=362ms step=2 首工具=1791358148466 end=1791358323944(stop)
  - ses_eeabc3743ffeugo8AWJsyaWDHY#10 ses=ses_eeabc3743ffeugo8AWJsyaWDHY admitted=1791358333473 送模型=1791358335995 差=2522ms step=1 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/776（截断 712），根 45 个，深度不可判（孤儿/环）0 个
  -  session_1791357934125_kb3vffxaf 核=ses_eeabee9bdffe5fLc7JZWQnPLvr origin=user status=idle name=未命名
  - # session_1791358334314_inb8g8pbf 核=ses_eeab90b46ffeUEgtkC7NbeVzPG origin=delegation status=running name=统计顶层 .py 文件数
  - # session_1791358329671_qoifi701n 核=ses_eeaba992affeQX9OlAHJqV7HLL origin=delegation status=succeeded name=统计顶层 .py 文件数 (@explore subagent)
  -  session_1791358201584_3po8x6abc 核=ses_eeabc3743ffeugo8AWJsyaWDHY origin=user status=idle name=写入 S2:步1 状态锚点 JSON
  -  session_1791358201575_em5y4koas 核=ses_eeabbe51cffe7F07ZtG3uZdR2k origin=user status=idle name=状态锚点写入 .anchors/S2_步2.json
  -  session_1791358201564_z8nnvxsyy 核=ses_eeabbe37affeHsVl7najXIIHlL origin=user status=idle name=S2:步3 状态锚点写入 .anchors
  -  session_1791358201554_euz6uablk 核=ses_eeabba5adffe0Jq1HOuXhOLL0g origin=user status=idle name=写入 S2:步4 状态锚点 JSON
  -  session_1791358201539_80ce7i1of 核=ses_eeabb75d9ffeeFEZIUIzHtaWSZ origin=user status=idle name=写入 S2:步5 状态锚点文件
  - # session_1791358120354_7avbfe7yb 核=ses_eeabc5115ffeGfkPIHhKq0Fpi9 origin=delegation status=succeeded name=统计顶层 .py 文件数
  -  session_1791357942081_rfguapimc 核=ses_eeac01832ffe24qwH9rzkK3WaB origin=user status=idle name=New session - 2026-10-07T07:24:32.077Z
  -  session_1791357924986_8o0rmdmqt 核= origin=user status=idle name=未命名
  -  session_1791357924747_fj6mylr68 核=ses_eeac04d16ffebjR5PWmJOOAAlb origin=user status=idle name=New session - 2026-10-07T07:24:18.537Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 22 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeabee9bdffe5fLc7JZWQnPLvr [kernel] idle→busy @1791358118091（session.status）
  - ses_eeabc5115ffeGfkPIHhKq0Fpi9 [lifecycle] null→spawned @1791358140692（subagent-start）
  - ses_eeabc5115ffeGfkPIHhKq0Fpi9 [kernel] null→busy @1791358141364（session.status）
  - ses_eeabc5115ffeGfkPIHhKq0Fpi9 [lifecycle] spawned→finished @1791358324384（subagent-finish）
  - ses_eeabc5115ffeGfkPIHhKq0Fpi9 [kernel] busy→idle @1791358324404（session.status）
  - ses_eeabee9bdffe5fLc7JZWQnPLvr [kernel] busy→idle @1791358335255（session.status）
  - ses_eeabc3743ffeugo8AWJsyaWDHY [kernel] null→busy @1791358335995（session.status）
  - ses_eeabc5115ffeGfkPIHhKq0Fpi9 [coordinator] running→succeeded @1791358345489（coordinator.diff）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=8 min=543 p50=546 p99=619 max=619 B
  - session.updated: n=57 min=613 p50=689 p99=778 max=778 B
  - message.updated: n=113 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=21 min=225 p50=225 p99=225 max=225 B
  - session.status: n=75 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=33 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=24 min=243 p50=243 p99=243 max=243 B
事件总数 3696
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=79ms p95=79ms max=79ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 442，首行 seq 157，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 203 / 聚合 3250（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 509ms
核 KRL: ACTIVE，就绪耗时 509ms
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
