eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T15:02:06.633Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:05:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=508ms，T_path_ok=1500ms，判定时刻 2026-10-07T15:02:06.633Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T15:02:05.756Z（reportAge=877ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 508ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 117 次，最长 755ms，p50=151ms p99=568ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T14:58:46.234Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T15:02:06.326Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-07T15:02:06.326Z
链位 3 桥 BRG: ACTIVE，末次应答 235ms，asOf 2026-10-07T15:02:06.326Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T15:02:06.326Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T15:02:06.326Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T15:02:06.326Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-07T15:02:06.326Z
桥 BRG: ACTIVE，末次应答 235ms，asOf 2026-10-07T15:02:06.326Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T15:02:06.326Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T15:02:06.326Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-07T14:58:41.544Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T14:58:41.416Z
U1: IDLE，末次活动 2026-10-07T14:35:01.960Z
U2: IDLE，末次活动 2026-10-07T14:55:41.319Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T15:02:05.756Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - ADV-E-COORD-T36-001-B-L2-BLOCK awaiting_human age=27166s
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791385254566_r3hqsh9kx 统计 modules 下 py 文件数/delegation/succeeded
  - 核=ses_eeae7b4bfffeI35lfrIgLm2b0k 行=session_1791385013410_6m97258tp GN-004/governance/idle
  - 核=ses_eeae1acbaffeu5tQRXFcBD0ukB 行=session_1791385013378_z4mwjprsg 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_eeae1b7b9ffeOSfuHOo1hYgXaC 行=session_1791385013371_9imxzca2h f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_eeae1b6b1ffe1cHBPgYZg87fZB 行=session_1791385013386_pahia5t5r f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_eeade9854ffe8ksQmEpFwvkO3x 行=session_1791385013396_jrmx4o3pk GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 7 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee91ed72fffezKGpeDjjOjJX8K#1 ses=ses_ee91ed72fffezKGpeDjjOjJX8K admitted=1791385219205 送模型=1791385219227 差=22ms step=1 首工具=null end=1791385220746(stop)
  - ses_ee91ed72fffezKGpeDjjOjJX8K#2 ses=ses_ee91ed72fffezKGpeDjjOjJX8K admitted=1791385235757 送模型=1791385235844 差=87ms step=1 首工具=null end=1791385238275(stop)
  - ses_ee91ed72fffezKGpeDjjOjJX8K#3 ses=ses_ee91ed72fffezKGpeDjjOjJX8K admitted=1791385252852 送模型=1791385252925 差=73ms step=2 首工具=1791385254560 end=1791385262193(stop)
  - ses_ee91e462cffebnP9Dn2L3cFUMm#4 ses=ses_ee91e462cffebnP9Dn2L3cFUMm admitted=1791385254648 送模型=1791385254730 差=82ms step=3 首工具=1791385258942 end=1791385260937(stop)
  - ses_ee91ed72fffezKGpeDjjOjJX8K#5 ses=ses_ee91ed72fffezKGpeDjjOjJX8K admitted=1791385282331 送模型=1791385282455 差=124ms step=1 首工具=null end=1791385284688(stop)
  - ses_ee91ed72fffezKGpeDjjOjJX8K#6 ses=ses_ee91ed72fffezKGpeDjjOjJX8K admitted=1791385299689 送模型=1791385299774 差=85ms step=1 首工具=null end=1791385302097(stop)
  - ses_ee91ed72fffezKGpeDjjOjJX8K#7 ses=ses_ee91ed72fffezKGpeDjjOjJX8K admitted=1791385317081 送模型=1791385317155 差=74ms step=1 首工具=null end=1791385319801(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791385134649_fxiogaoy9 核=ses_ee91ed72fffezKGpeDjjOjJX8K origin=user status=idle name=未命名
  - # session_1791385254566_r3hqsh9kx 核=ses_ee91e462cffebnP9Dn2L3cFUMm origin=delegation status=succeeded name=统计 modules 下 py 文件数
  - # session_1791385013410_6m97258tp 核=ses_eeae7b4bfffeI35lfrIgLm2b0k origin=governance status=idle name=GN-004
  -  session_1791385013403_ea9u4ujto 核=ses_eeaeaf76affeL64E2Ej8sMytvx origin=user status=idle name=两次子代理执行 sleep 600 秒任务
  - # session_1791385013396_jrmx4o3pk 核=ses_eeade9854ffe8ksQmEpFwvkO3x origin=governance status=idle name=GN-004
  - # session_1791385013386_pahia5t5r 核=ses_eeae1b6b1ffe1cHBPgYZg87fZB origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - ## session_1791385013378_z4mwjprsg 核=ses_eeae1acbaffeu5tQRXFcBD0ukB origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791385013371_9imxzca2h 核=ses_eeae1b7b9ffeOSfuHOo1hYgXaC origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  -  session_1791385013363_bmr31jicc 核=ses_eeae1e060ffec0ghaa8A8ZF0Ma origin=user status=idle name=F20B63-R3-1791355629 两步顺序任务
  - # session_1791385013355_royjlrdq6 核=ses_eead3a9adffe5pmybmhglAgbWV origin=delegation status=idle name=统计模块目录py文件数 (@explore subagent)
  - # session_1791385013348_9urniindj 核=ses_eead28ae4ffeRLBAIELFhf9XiA origin=delegation status=idle name=统计模块目录py文件数 (@explore subagent)
  - # session_1791385013341_f05x7tex9 核=ses_eead1cb88ffeVkBPcX1vBGT3zv origin=delegation status=idle name=统计模块目录py文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee91e462cffebnP9Dn2L3cFUMm [kernel] busy→idle @1791385261020（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] busy→idle @1791385262253（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] idle→busy @1791385282455（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] busy→idle @1791385284757（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] idle→busy @1791385299774（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] busy→idle @1791385302167（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] idle→busy @1791385317155（session.status）
  - ses_ee91ed72fffezKGpeDjjOjJX8K [kernel] busy→idle @1791385319881（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=614 p50=624 p99=624 max=624 B
  - message.updated: n=54 min=365 p50=571 p99=650 max=650 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=26 min=614 p50=695 p99=782 max=782 B
  - session.status: n=41 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=17 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=10 min=243 p50=243 p99=243 max=243 B
事件总数 899
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=3ms p95=3ms max=3ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 138 条，seq 游标 200，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 97 / 聚合 701（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: ACTIVE，就绪耗时 504ms
桥 BRG: IDLE，就绪耗时 504ms
渲 RND: ACTIVE，就绪耗时 504ms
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
