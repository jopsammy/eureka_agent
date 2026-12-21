eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T08:13:55.290Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:05:07
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-10-07T08:13:55.290Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T08:13:54.917Z（reportAge=373ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 87 次，最长 619ms，p50=152ms p99=619ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T08:11:05.100Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:13:54.916Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-07T08:13:54.916Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-07T08:13:54.916Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:13:54.916Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:13:54.916Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:13:54.916Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-07T08:13:54.916Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-07T08:13:54.916Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:13:54.916Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:13:54.916Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-07T08:11:00.182Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T08:10:59.678Z
U1: IDLE，末次活动 2026-10-07T08:08:16.662Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T08:13:54.917Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eea936f71ffeNCPKKLXIc7ALay 行=session_1791360799148_k656m78z8 统计 modules 顶层 py 数量/delegation/succeeded
  - 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 行=session_1791360662402_92zznp5ws 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle
  - 核=ses_eed3df3eaffeIrWslQ2jcfZzds 行=session_1791360662410_h2629fmuu 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle
  - 核=ses_eed2539d2ffeUlb9wiA117OZiD 行=session_1791360662376_lbyl4ggkx 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed2bbb1bffepSjH1HeylG9ynK 行=session_1791360662384_41nkcpv26 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed19b6c1ffetpcHr3H6YN96ex 行=session_1791360662343_gr7xyzlb9 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1ab556ffehkbtoPmhLC1bF8 行=session_1791360662351_gw741fc7m 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1baa53ffe2hm87oz2sP2Fps 行=session_1791360662359_se3wvl4hu 统计modules顶层py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eea9414deffeMr0O807D5m6seh#1 ses=ses_eea9414deffeMr0O807D5m6seh admitted=1791360759029 送模型=1791360759047 差=18ms step=null 首工具=null end=进行中
  - ses_eea9414deffeMr0O807D5m6seh#2 ses=ses_eea9414deffeMr0O807D5m6seh admitted=1791360774473 送模型=1791360774508 差=35ms step=1 首工具=null end=1791360777577(stop)
  - ses_eea9414deffeMr0O807D5m6seh#3 ses=ses_eea9414deffeMr0O807D5m6seh admitted=1791360796104 送模型=1791360796272 差=168ms step=2 首工具=1791360800807 end=1791360815167(stop)
  - ses_eea936f71ffeNCPKKLXIc7ALay#4 ses=ses_eea936f71ffeNCPKKLXIc7ALay admitted=1791360800974 送模型=1791360801126 差=152ms step=3 首工具=1791360807925 end=1791360813307(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 25 个，深度不可判（孤儿/环）0 个
  -  session_1791360674558_6oppn9441 核=ses_eea9414deffeMr0O807D5m6seh origin=user status=idle name=未命名
  - # session_1791360799148_k656m78z8 核=ses_eea936f71ffeNCPKKLXIc7ALay origin=delegation status=succeeded name=统计 modules 顶层 py 数量
  -  session_1791360668868_wsaxkpfqy 核= origin=user status=idle name=未命名
  -  session_1791360662431_8wynaw7kc 核=ses_eed9a4b9cffe5s9iOV37QrC3Au origin=user status=idle name=New session - 2026-10-06T18:06:57.635Z
  -  session_1791360662423_t8ffzpmvn 核=ses_eed932538ffe6Evl7GDxq1qfYW origin=user status=idle name=New session - 2026-10-06T18:14:46.215Z
  -  session_1791360662416_ks30845iv 核=ses_eed82e8eeffeM0NbPOkQCgUTID origin=user status=idle name=New session - 2026-10-06T18:32:30.225Z
  - # session_1791360662410_h2629fmuu 核=ses_eed3df3eaffeIrWslQ2jcfZzds origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  - # session_1791360662402_92zznp5ws 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  -  session_1791360662395_7nzbju45s 核=ses_eed3ed7a5ffem5gtdD397m2B0k origin=user status=idle name=New session - 2026-10-06T19:46:51.098Z
  - # session_1791360662384_41nkcpv26 核=ses_eed2bbb1bffepSjH1HeylG9ynK origin=delegation status=idle name=统计py文件数 (@explore subagent)
  - # session_1791360662376_lbyl4ggkx 核=ses_eed2539d2ffeUlb9wiA117OZiD origin=delegation status=idle name=统计py文件数 (@explore subagent)
  -  session_1791360662367_r03y1rmn2 核=ses_eed2c722cffeeyszQv38ZRTY2z origin=user status=idle name=New session - 2026-10-06T20:06:56.723Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 11 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eea9414deffeMr0O807D5m6seh [kernel] busy→idle @1791360777590（session.status）
  - ses_eea9414deffeMr0O807D5m6seh [kernel] idle→busy @1791360796272（session.status）
  - ses_eea936f71ffeNCPKKLXIc7ALay [lifecycle] null→spawned @1791360800841（subagent-start）
  - ses_eea936f71ffeNCPKKLXIc7ALay [kernel] null→busy @1791360801126（session.status）
  - ses_eea936f71ffeNCPKKLXIc7ALay [lifecycle] spawned→finished @1791360813507（subagent-finish）
  - ses_eea936f71ffeNCPKKLXIc7ALay [kernel] busy→idle @1791360813537（session.status）
  - ses_eea9414deffeMr0O807D5m6seh [kernel] busy→idle @1791360815321（session.status）
  - ses_eea936f71ffeNCPKKLXIc7ALay [coordinator] running→succeeded @1791360831201（coordinator.diff）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=123 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=6 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=3 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=3 min=83 p50=83 p99=83 max=83 B
  - session.created: n=2 min=613 p50=622 p99=622 max=622 B
  - message.updated: n=31 min=365 p50=571 p99=650 max=650 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
事件总数 764
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=34ms p95=34ms max=34ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 360，首行 seq 37，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 177 / 聚合 505（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 511ms
核 KRL: FAILED，就绪耗时 511ms
桥 BRG: IDLE，就绪耗时 511ms
渲 RND: ACTIVE，就绪耗时 511ms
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
