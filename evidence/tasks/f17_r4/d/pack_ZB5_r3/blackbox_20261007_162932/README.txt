eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T08:29:32.372Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:06:18
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-07T08:29:32.372Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T08:29:32.301Z（reportAge=71ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 84 次，最长 1592ms，p50=207ms p99=1592ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T08:27:10.184Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:29:32.300Z
链位 2 核 KRL: ACTIVE，末次应答 15ms，asOf 2026-10-07T08:29:32.300Z
链位 3 桥 BRG: ACTIVE，末次应答 4ms，asOf 2026-10-07T08:29:32.300Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:29:32.300Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:29:32.300Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:29:32.300Z
核 KRL: ACTIVE，末次应答 15ms，asOf 2026-10-07T08:29:32.300Z
桥 BRG: ACTIVE，末次应答 4ms，asOf 2026-10-07T08:29:32.300Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:29:32.300Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:29:32.300Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-07T08:25:29.524Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T08:25:29.023Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T08:19:27.519Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T08:29:32.301Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 标记'人类直接介入/外部变更'：锚点状态 已闭合 与事件流投影 当前不可判定 不一致且无治理决策支撑
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_eea856c91ffeIPxWP4Ocqy4oXw 行=session_1791361717201_8a7rmm27c 统计模块目录py文件数/delegation/succeeded
  - 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 行=session_1791361532150_8zjb4cs1y 计数 modules 顶层 py 文件 (@explore subagent)/delegation/idle
  - 核=ses_eed2539d2ffeUlb9wiA117OZiD 行=session_1791361532126_dew92g9qg 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed2bbb1bffepSjH1HeylG9ynK 行=session_1791361532134_tg8vxquhq 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed19b6c1ffetpcHr3H6YN96ex 行=session_1791361532095_s9ml513z0 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1ab556ffehkbtoPmhLC1bF8 行=session_1791361532103_mktnilunw 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1baa53ffe2hm87oz2sP2Fps 行=session_1791361532112_zuqbpw8q5 统计modules顶层py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eea860301ffe6zDQknyUbzUxpw#1 ses=ses_eea860301ffe6zDQknyUbzUxpw admitted=1791361681915 送模型=1791361681938 差=23ms step=null 首工具=null end=进行中
  - ses_eea860301ffe6zDQknyUbzUxpw#2 ses=ses_eea860301ffe6zDQknyUbzUxpw admitted=1791361699454 送模型=1791361699481 差=27ms step=null 首工具=null end=进行中
  - ses_eea860301ffe6zDQknyUbzUxpw#3 ses=ses_eea860301ffe6zDQknyUbzUxpw admitted=1791361713394 送模型=1791361713615 差=221ms step=2 首工具=1791361716525 end=1791361766152(stop)
  - ses_eea856c91ffeIPxWP4Ocqy4oXw#4 ses=ses_eea856c91ffeIPxWP4Ocqy4oXw admitted=1791361717214 送模型=1791361717298 差=84ms step=3 首工具=1791361718980 end=1791361765416(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/762（截断 698），根 26 个，深度不可判（孤儿/环）0 个
  -  session_1791361663325_vm1pxyzr3 核=ses_eea860301ffe6zDQknyUbzUxpw origin=user status=idle name=未命名
  - # session_1791361717201_8a7rmm27c 核=ses_eea856c91ffeIPxWP4Ocqy4oXw origin=delegation status=succeeded name=统计模块目录py文件数
  -  session_1791361654158_zmtcfwigu 核= origin=user status=idle name=未命名
  -  session_1791361644972_0chmco0mh 核= origin=user status=idle name=未命名
  -  session_1791361638604_fksh9k9rs 核= origin=user status=idle name=未命名
  -  session_1791361546224_k6vjgg12s 核= origin=user status=idle name=未命名
  -  session_1791361539977_dm0psrm3o 核= origin=user status=idle name=未命名
  - # session_1791361532150_8zjb4cs1y 核=ses_eed3c9cfcffe7cBtYTr8zFRDz5 origin=delegation status=idle name=计数 modules 顶层 py 文件 (@explore subagent)
  -  session_1791361532142_ss26aj1d4 核=ses_eed3ed7a5ffem5gtdD397m2B0k origin=user status=idle name=New session - 2026-10-06T19:46:51.098Z
  - # session_1791361532134_tg8vxquhq 核=ses_eed2bbb1bffepSjH1HeylG9ynK origin=delegation status=idle name=统计py文件数 (@explore subagent)
  - # session_1791361532126_dew92g9qg 核=ses_eed2539d2ffeUlb9wiA117OZiD origin=delegation status=idle name=统计py文件数 (@explore subagent)
  -  session_1791361532119_ca42uu4b2 核=ses_eed2c722cffeeyszQv38ZRTY2z origin=user status=idle name=New session - 2026-10-06T20:06:56.723Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 11 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eea860301ffe6zDQknyUbzUxpw [kernel] busy→idle @1791361699483（session.status）
  - ses_eea860301ffe6zDQknyUbzUxpw [kernel] idle→busy @1791361713615（session.status）
  - ses_eea856c91ffeIPxWP4Ocqy4oXw [lifecycle] null→spawned @1791361717197（subagent-start）
  - ses_eea856c91ffeIPxWP4Ocqy4oXw [kernel] null→busy @1791361717298（session.status）
  - ses_eea856c91ffeIPxWP4Ocqy4oXw [lifecycle] spawned→finished @1791361765529（subagent-finish）
  - ses_eea856c91ffeIPxWP4Ocqy4oXw [kernel] busy→idle @1791361765531（session.status）
  - ses_eea860301ffe6zDQknyUbzUxpw [kernel] busy→idle @1791361766178（session.status）
  - ses_eea856c91ffeIPxWP4Ocqy4oXw [coordinator] running→succeeded @1791361772372（coordinator.diff）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=612 p50=621 p99=621 max=621 B
  - message.updated: n=26 min=365 p50=573 p99=652 max=652 B
  - session.next.text.started: n=6 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=12 min=612 p50=711 p99=781 max=781 B
  - session.status: n=22 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=7 min=133 p50=133 p99=133 max=133 B
事件总数 1818
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=672ms p95=672ms max=672ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 192 条，seq 游标 265，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 90 / 聚合 1660（使 seq 洞可解释）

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
