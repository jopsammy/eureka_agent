eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T18:09:44.153Z
主进程 uptime: 00:07:42
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=946ms，T_path_ok=1500ms，判定时刻 2026-10-06T18:09:44.153Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T18:09:43.834Z（reportAge=319ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 946ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 266 次，最长 590ms，p50=179ms p99=535ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T18:04:24.087Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:09:43.833Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-06T18:09:43.833Z
链位 3 桥 BRG: FAILED，末次应答 210ms，asOf 2026-10-06T18:09:43.833Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:09:43.833Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:09:43.833Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:09:43.833Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-06T18:09:43.833Z
桥 BRG: FAILED，末次应答 210ms，asOf 2026-10-06T18:09:43.833Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:09:43.833Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:09:43.833Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-06T18:04:14.736Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U1: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U2: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U3: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U6: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T18:09:43.834Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791309860628_ve1mbh6ym f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef02aa88ffeRgcX4QtOElWr0k 行=session_1791309860640_butyj4bod f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef02afb8ffe14XE81d3j90QqZ 行=session_1791309860651_32hepz96j f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791309860557_o9cj8rr7g f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791309860570_0hui95gtc f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791309860584_apyidd07s f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791309860484_770vxe831 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791309860497_yiyfwv0jw f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au#1 ses=ses_eed9a4b9cffe5s9iOV37QrC3Au admitted=1791310020805 送模型=1791310020819 差=14ms step=null 首工具=null end=进行中
  - ses_eed9a4b9cffe5s9iOV37QrC3Au#2 ses=ses_eed9a4b9cffe5s9iOV37QrC3Au admitted=1791310035765 送模型=1791310035808 差=43ms step=1 首工具=null end=1791310038353(stop)
  - ses_eed9a4b9cffe5s9iOV37QrC3Au#3 ses=ses_eed9a4b9cffe5s9iOV37QrC3Au admitted=1791310055606 送模型=1791310055839 差=233ms step=1 首工具=null end=1791310068725(stop)
  - ses_eed9a4b9cffe5s9iOV37QrC3Au#4 ses=ses_eed9a4b9cffe5s9iOV37QrC3Au admitted=1791310090302 送模型=1791310090627 差=325ms step=1 首工具=null end=1791310100954(stop)
  - ses_eed9a4b9cffe5s9iOV37QrC3Au#5 ses=ses_eed9a4b9cffe5s9iOV37QrC3Au admitted=1791310122093 送模型=1791310122466 差=373ms step=1 首工具=null end=1791310133398(stop)
  - ses_eed9a4b9cffe5s9iOV37QrC3Au#6 ses=ses_eed9a4b9cffe5s9iOV37QrC3Au admitted=1791310155875 送模型=1791310156051 差=176ms step=1 首工具=null end=1791310170314(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791310004744_50wiaq7wk 核=ses_eed9a4b9cffe5s9iOV37QrC3Au origin=user status=idle name=未命名
  -  session_1791309995662_5y2pcbp60 核= origin=user status=idle name=未命名
  -  session_1791309986583_o7ycs90iq 核= origin=user status=idle name=未命名
  -  session_1791309981178_v2c2duf9d 核= origin=user status=idle name=未命名
  -  session_1791309893962_b7cnropky 核= origin=user status=idle name=未命名
  -  session_1791309884875_wol6f5nzl 核= origin=user status=idle name=未命名
  -  session_1791309875758_mnzkmk817 核= origin=user status=idle name=未命名
  -  session_1791309869231_mk5syowbf 核= origin=user status=idle name=未命名
  -  session_1791309860662_skeulyjc9 核=ses_eef03f741ffe6FfdyB7GgVG6cG origin=user status=idle name=嵌套 eureka 子代理返回 NEEDLE-E8NEST-L2
  - # session_1791309860651_32hepz96j 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791309860640_butyj4bod 核=ses_eef02aa88ffeRgcX4QtOElWr0k origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791309860628_ve1mbh6ym 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 12 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] idle→busy @1791310055839（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] busy→idle @1791310068992（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] idle→busy @1791310090627（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] busy→idle @1791310101362（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] idle→busy @1791310122466（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] busy→idle @1791310133709（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] idle→busy @1791310156051（session.status）
  - ses_eed9a4b9cffe5s9iOV37QrC3Au [kernel] busy→idle @1791310170706（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=31 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=11 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=16 min=614 p50=682 p99=683 max=683 B
  - session.status: n=28 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=10 min=133 p50=133 p99=133 max=133 B
事件总数 949
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 468，首行 seq 13，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 282 / 聚合 586（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 513ms
核 KRL: FAILED，就绪耗时 513ms
桥 BRG: FAILED，就绪耗时 513ms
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
