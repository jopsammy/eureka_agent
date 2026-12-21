eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T08:45:46.705Z
实例标识: dev-default（mode=dev，offset=0）
主进程 uptime: 00:15:54
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-07T08:45:46.705Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T08:45:46.449Z（reportAge=256ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 1018 次，最长 228ms，p50=66ms p99=176ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T08:30:18.087Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:45:46.448Z
链位 2 核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-07T08:45:46.448Z
链位 3 桥 BRG: IDLE，末次应答 4ms，asOf 2026-10-07T08:45:46.448Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:45:46.448Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:45:46.448Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:45:46.448Z
核 KRL: ACTIVE，末次应答 9ms，asOf 2026-10-07T08:45:46.448Z
桥 BRG: IDLE，末次应答 4ms，asOf 2026-10-07T08:45:46.448Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:45:46.448Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-07T08:45:46.448Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T08:45:46.449Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-10-07T08:45:45.954Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T08:45:05.359Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: IDLE，末次活动 2026-10-07T08:43:42.136Z
M8: ACTIVE，末次活动 2026-10-07T08:45:46.108Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: eurekasubaddtest（source_unavailable）
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_eea767877ffeyP53hQA80QUnes 行=session_1791362702921_q2tnm01k6 统计模块目录py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eea9fb339ffe7XLVsa9z25TnQz 行=session_1791362096484_8iwl2w7wc 统计 modules 顶层 .py 数量 (@explore subagent)/delegation/idle
  - 核=ses_eea936f71ffeNCPKKLXIc7ALay 行=session_1791362096460_40qkv1jbk 统计 modules 顶层 py 数量 (@explore subagent)/delegation/idle
  - 核=ses_eea8de483ffe012KYFD1fc1evY 行=session_1791362096438_7786dqcmw 统计modules目录py文件 (@explore subagent)/delegation/idle

watcher 自激对照（watcherAudit，1.7.0 E50-d）
------------------------------------------
监听根对照: 期望 2 个 / 实际 0 个，missing=2 extra=0（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）
  缺失（期望有实际无）: eurekasubaddtest | eureka_agent
畸形根标注: 0 条
watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: 6499

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eea8006aaffe2bZH0Wuq0iMknE#1 ses=ses_eea8006aaffe2bZH0Wuq0iMknE admitted=1791362075149 送模型=1791362075175 差=26ms step=null 首工具=null end=进行中
  - ses_eea8006aaffe2bZH0Wuq0iMknE#2 ses=ses_eea8006aaffe2bZH0Wuq0iMknE admitted=1791362090584 送模型=1791362090638 差=54ms step=1 首工具=null end=1791362093928(stop)
  - ses_eea8006aaffe2bZH0Wuq0iMknE#3 ses=ses_eea8006aaffe2bZH0Wuq0iMknE admitted=1791362123608 送模型=1791362123675 差=67ms step=2 首工具=1791362126163 end=1791362134897(stop)
  - ses_eea7f2bcdffeG8UYpyFQEI420q#4 ses=ses_eea7f2bcdffeG8UYpyFQEI420q admitted=1791362127007 送模型=1791362127042 差=35ms step=3 首工具=1791362128915 end=1791362133296(stop)
  - ses_eea7745adffeB9iXor8GhOfqXl#5 ses=ses_eea7745adffeB9iXor8GhOfqXl admitted=1791362652226 送模型=1791362652226 差=0ms step=null 首工具=null end=进行中
  - ses_eea7745adffeB9iXor8GhOfqXl#6 ses=ses_eea7745adffeB9iXor8GhOfqXl admitted=1791362666505 送模型=1791362666592 差=87ms step=1 首工具=null end=1791362670231(stop)
  - ses_eea7745adffeB9iXor8GhOfqXl#7 ses=ses_eea7745adffeB9iXor8GhOfqXl admitted=1791362693637 送模型=1791362693702 差=65ms step=2 首工具=1791362696360 end=1791362705305(stop)
  - ses_eea767877ffeyP53hQA80QUnes#8 ses=ses_eea767877ffeyP53hQA80QUnes admitted=1791362702914 送模型=1791362702914 差=0ms step=3 首工具=1791362702915 end=1791362704094(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/1347（截断 1283），根 27 个，深度不可判（孤儿/环）0 个
  - # session_1791362702921_q2tnm01k6 核=ses_eea767877ffeyP53hQA80QUnes origin=delegation status=idle name=统计模块目录py文件数 (@explore subagent)
  -  session_1791362644595_6xvhhcthq 核=ses_eea7745adffeB9iXor8GhOfqXl origin=user status=idle name=New session - 2026-10-07T08:44:04.562Z
  - # session_1791362126990_ol6z10rdh 核=ses_eea7f2bcdffeG8UYpyFQEI420q origin=delegation status=idle name=统计模块目录py文件数 (@explore subagent)
  - # session_1791362096500_hx8cpwh95 核=ses_eeaaf5154ffeYKqeYjpnIzwgU8 origin=delegation status=idle name=统计modules下py文件数 (@explore subagent)
  - # session_1791362096484_8iwl2w7wc 核=ses_eea9fb339ffe7XLVsa9z25TnQz origin=delegation status=idle name=统计 modules 顶层 .py 数量 (@explore subagent)
  -  session_1791362096472_fywr71zrj 核=ses_eeaa06f29ffeKw0eqvFQwfykrW origin=user status=idle name=New session - 2026-10-07T07:59:06.966Z
  - # session_1791362096460_40qkv1jbk 核=ses_eea936f71ffeNCPKKLXIc7ALay origin=delegation status=idle name=统计 modules 顶层 py 数量 (@explore subagent)
  -  session_1791362096449_l5sasag7r 核=ses_eea9414deffeMr0O807D5m6seh origin=user status=idle name=New session - 2026-10-07T08:12:36.513Z
  - # session_1791362096438_7786dqcmw 核=ses_eea8de483ffe012KYFD1fc1evY origin=delegation status=idle name=统计modules目录py文件 (@explore subagent)
  -  session_1791362096427_x3tumgadq 核=ses_eea8e7ee5ffeVcH7WulPJwAypV origin=user status=idle name=New session - 2026-10-07T08:18:42.586Z
  - # session_1791362096416_izm9lubi8 核=ses_eea856c91ffeIPxWP4Ocqy4oXw origin=delegation status=idle name=统计模块目录py文件数 (@explore subagent)
  -  session_1791362096402_bn7986v0q 核=ses_eea860301ffe6zDQknyUbzUxpw origin=user status=idle name=New session - 2026-10-07T08:27:58.590Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 20 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eea7745adffeB9iXor8GhOfqXl [kernel] idle→busy @1791362666592（session.status）
  - ses_eea7745adffeB9iXor8GhOfqXl [kernel] busy→idle @1791362670232（session.status）
  - ses_eea7745adffeB9iXor8GhOfqXl [kernel] idle→busy @1791362693702（session.status）
  - ses_eea767877ffeyP53hQA80QUnes [lifecycle] null→spawned @1791362702913（subagent-start）
  - ses_eea767877ffeyP53hQA80QUnes [kernel] null→busy @1791362702914（session.status）
  - ses_eea767877ffeyP53hQA80QUnes [lifecycle] spawned→finished @1791362704100（subagent-finish）
  - ses_eea767877ffeyP53hQA80QUnes [kernel] busy→idle @1791362704102（session.status）
  - ses_eea7745adffeB9iXor8GhOfqXl [kernel] busy→idle @1791362705386（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=4 min=611 p50=622 p99=623 max=623 B
  - message.updated: n=62 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=14 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=28 min=611 p50=681 p99=782 max=782 B
  - session.status: n=48 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=18 min=133 p50=133 p99=133 max=133 B
事件总数 1679
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=6553ms p95=6553ms max=6553ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791355061042_araxrwxtr 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791355061042_araxrwxtr 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791355061042_araxrwxtr 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 464，首行 seq 66，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 288 / 聚合 6499（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 511ms
核 KRL: FAILED，就绪耗时 511ms
桥 BRG: IDLE，就绪耗时 511ms
渲 RND: ACTIVE，就绪耗时 511ms
监 WCH: ACTIVE，就绪耗时 428946ms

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
