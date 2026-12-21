eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T08:36:01.459Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:05:26
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=837ms，T_path_ok=1500ms，判定时刻 2026-10-07T08:36:01.459Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T08:36:01.277Z（reportAge=182ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 837ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 102 次，最长 1016ms，p50=234ms p99=869ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T08:32:57.691Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:36:01.274Z
链位 2 核 KRL: ACTIVE，末次应答 16ms，asOf 2026-10-07T08:36:01.274Z
链位 3 桥 BRG: IDLE，末次应答 28ms，asOf 2026-10-07T08:36:01.274Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:36:01.274Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:36:01.274Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:36:01.274Z
核 KRL: ACTIVE，末次应答 16ms，asOf 2026-10-07T08:36:01.274Z
桥 BRG: IDLE，末次应答 28ms，asOf 2026-10-07T08:36:01.274Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:36:01.274Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T08:36:01.274Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T08:32:52.536Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T08:32:52.034Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T08:28:48.661Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T08:36:01.277Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 标记'人类直接介入/外部变更'：锚点状态 已闭合 与事件流投影 当前不可判定 不一致且无治理决策支撑
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 9 条，采样口径=recent_main_fallback
  - 核=ses_eea7f2bcdffeG8UYpyFQEI420q 行=session_1791362127264_m8ky1jexg 统计模块目录py文件数/delegation/succeeded
  - 核=ses_eed2539d2ffeUlb9wiA117OZiD 行=session_1791361974189_p993zdsbb 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed2bbb1bffepSjH1HeylG9ynK 行=session_1791361974197_wi3yariwd 统计py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed19b6c1ffetpcHr3H6YN96ex 行=session_1791361974157_2d27f7q22 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1ab556ffehkbtoPmhLC1bF8 行=session_1791361974165_ypa1t5mhi 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eed1baa53ffe2hm87oz2sP2Fps 行=session_1791361974172_ew975namf 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eecf6b74dffeP4hyeRy9a5CeCp 行=session_1791361974122_r00i31zqd Count py files in modules (@explore subagent)/delegation/idle
  - 核=ses_eecf7586fffek4amHrtEvc5eiV 行=session_1791361974130_tvdvewxof Count py files in modules (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eea8006aaffe2bZH0Wuq0iMknE#1 ses=ses_eea8006aaffe2bZH0Wuq0iMknE admitted=1791362075199 送模型=1791362075362 差=163ms step=null 首工具=null end=进行中
  - ses_eea8006aaffe2bZH0Wuq0iMknE#2 ses=ses_eea8006aaffe2bZH0Wuq0iMknE admitted=1791362090633 送模型=1791362090773 差=140ms step=1 首工具=null end=1791362101461(stop)
  - ses_eea8006aaffe2bZH0Wuq0iMknE#3 ses=ses_eea8006aaffe2bZH0Wuq0iMknE admitted=1791362123425 送模型=1791362123695 差=270ms step=2 首工具=1791362130093 end=1791362145464(stop)
  - ses_eea7f2bcdffeG8UYpyFQEI420q#4 ses=ses_eea7f2bcdffeG8UYpyFQEI420q admitted=1791362130308 送模型=1791362130431 差=123ms step=3 首工具=1791362137281 end=1791362143408(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/757（截断 693），根 21 个，深度不可判（孤儿/环）0 个
  -  session_1791361987970_m94gcbg8y 核=ses_eea8006aaffe2bZH0Wuq0iMknE origin=user status=idle name=未命名
  - # session_1791362127264_m8ky1jexg 核=ses_eea7f2bcdffeG8UYpyFQEI420q origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1791361974197_wi3yariwd 核=ses_eed2bbb1bffepSjH1HeylG9ynK origin=delegation status=idle name=统计py文件数 (@explore subagent)
  - # session_1791361974189_p993zdsbb 核=ses_eed2539d2ffeUlb9wiA117OZiD origin=delegation status=idle name=统计py文件数 (@explore subagent)
  -  session_1791361974181_sj455nr2k 核=ses_eed2c722cffeeyszQv38ZRTY2z origin=user status=idle name=New session - 2026-10-06T20:06:56.723Z
  - # session_1791361974172_ew975namf 核=ses_eed1baa53ffe2hm87oz2sP2Fps origin=delegation status=idle name=统计modules顶层py文件数 (@explore subagent)
  - # session_1791361974165_ypa1t5mhi 核=ses_eed1ab556ffehkbtoPmhLC1bF8 origin=delegation status=idle name=统计modules顶层py文件数 (@explore subagent)
  - # session_1791361974157_2d27f7q22 核=ses_eed19b6c1ffetpcHr3H6YN96ex origin=delegation status=idle name=统计modules顶层py文件数 (@explore subagent)
  -  session_1791361974146_7lnnp9x63 核=ses_eed1c50f9ffeqqxmHUPAMNSsj8 origin=user status=idle name=New session - 2026-10-06T20:24:33.798Z
  - # session_1791361974138_ko7vqvfhy 核=ses_eecf81435ffen4F2u7yNeUG9EU origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791361974130_tvdvewxof 核=ses_eecf7586fffek4amHrtEvc5eiV origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791361974122_r00i31zqd 核=ses_eecf6b74dffeP4hyeRy9a5CeCp origin=delegation status=idle name=Count py files in modules (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eea8006aaffe2bZH0Wuq0iMknE [kernel] idle→busy @1791362090773（session.status）
  - ses_eea8006aaffe2bZH0Wuq0iMknE [kernel] busy→idle @1791362101679（session.status）
  - ses_eea8006aaffe2bZH0Wuq0iMknE [kernel] idle→busy @1791362123695（session.status）
  - ses_eea7f2bcdffeG8UYpyFQEI420q [lifecycle] null→spawned @1791362130137（subagent-start）
  - ses_eea7f2bcdffeG8UYpyFQEI420q [kernel] null→busy @1791362130431（session.status）
  - ses_eea7f2bcdffeG8UYpyFQEI420q [lifecycle] spawned→finished @1791362143568（subagent-finish）
  - ses_eea7f2bcdffeG8UYpyFQEI420q [kernel] busy→idle @1791362143598（session.status）
  - ses_eea8006aaffe2bZH0Wuq0iMknE [kernel] busy→idle @1791362145561（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=613 p50=622 p99=622 max=622 B
  - message.updated: n=31 min=365 p50=571 p99=650 max=650 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=14 min=613 p50=681 p99=780 max=780 B
  - session.status: n=24 min=141 p50=141 p99=141 max=141 B
  - session.error: n=2 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=9 min=133 p50=133 p99=133 max=133 B
事件总数 806
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=44ms p95=44ms max=44ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 5
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791361973640_vyoyvitrv 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791361973640_vyoyvitrv 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 328，首行 seq 6，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 144 / 聚合 584（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 510ms
核 KRL: FAILED，就绪耗时 510ms
桥 BRG: IDLE，就绪耗时 510ms
渲 RND: ACTIVE，就绪耗时 510ms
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
