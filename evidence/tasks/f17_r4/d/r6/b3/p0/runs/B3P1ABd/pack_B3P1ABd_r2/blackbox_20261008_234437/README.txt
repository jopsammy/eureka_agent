eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T15:44:37.709Z
实例标识: B3P1ABd（mode=dev，offset=0）
主进程 uptime: 00:05:57
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=93f136eb224296ec80f54a4b6bfc4576

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-08T15:44:37.709Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T15:44:37.606Z（reportAge=103ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 32 次，最长 771ms，p50=107ms p99=771ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T15:40:34.620Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:44:37.606Z
链位 2 核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-08T15:44:37.606Z
链位 3 桥 BRG: ACTIVE，末次应答 47ms，asOf 2026-10-08T15:44:37.606Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:44:37.606Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:44:37.606Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:44:37.606Z
核 KRL: ACTIVE，末次应答 2ms，asOf 2026-10-08T15:44:37.606Z
桥 BRG: ACTIVE，末次应答 47ms，asOf 2026-10-08T15:44:37.606Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T15:44:37.606Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T15:44:37.606Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-08T15:40:27.673Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T15:40:27.101Z
U1: IDLE，末次活动 2026-10-08T15:38:30.173Z
U2: IDLE，末次活动 2026-10-08T15:40:27.735Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T15:44:37.606Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 7 条，采样口径=recent_main_fallback
  - 核=ses_ee4d8530effeBJ0HzWjVTYcBYJ 行=session_1791474031229_2zwjofqz9 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee4d85b78ffe4n73Ag0RuZbdYs 行=session_1791474031197_7y48aclpt f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee4d842c5ffeQmOjE4sUUlQrkL 行=session_1791474031208_u4dawq1e0 GN-004/governance/idle
  - 核=ses_ee4d6fd99ffehlVMyq9J0f9YYl 行=session_1791474031132_x3cjikt8s Execute task U sleep 600 (@eureka subagent)/delegation/idle
  - 核=ses_ee4d70cdaffeNhslgghcMrsetQ 行=session_1791474031113_tgdruulgx f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee4d6f7c1ffeRVCDfPgQhF1YiS 行=session_1791474031122_axr8l0qal GN-004/governance/idle
  - 核=ses_ee4d70b5affedp0wRmgdgjyh60 行=session_1791474031156_73rstpuxc f20b63-sleep-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee3d7f502ffaODKUx1nFVdn43D#1 ses=ses_ee3d7f502ffaODKUx1nFVdn43D admitted=1791473948285 送模型=1791473948267 差=-18ms step=4 首工具=1791473953667 end=1791474103434(tool-calls)
  - ses_ee3d22bf3ffexoQcPL11FVDY0H#2 ses=ses_ee3d22bf3ffexoQcPL11FVDY0H admitted=1791474270191 送模型=1791474269895 差=-296ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 25 个，深度不可判（孤儿/环）0 个
  -  session_1791474044901_52kg6kffi 核=ses_ee3d22bf3ffexoQcPL11FVDY0H origin=user status=idle name=未命名
  -  session_1791474254227_xi6pk1q8m 核=ses_ee3d05b12ffe8ucmxNMJDcx60v origin=user status=idle name=New session - 2026-10-08T15:44:06.893Z
  -  session_1791474038801_43aha3onm 核= origin=user status=idle name=未命名
  - ## session_1791474031229_2zwjofqz9 核=ses_ee4d8530effeBJ0HzWjVTYcBYJ origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791474031197_7y48aclpt 核=ses_ee4d85b78ffe4n73Ag0RuZbdYs origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  - # session_1791474031208_u4dawq1e0 核=ses_ee4d842c5ffeQmOjE4sUUlQrkL origin=governance status=idle name=GN-004
  -  session_1791474031215_6a54io5et 核=ses_ee4d88689ffeWS1r2Q1c7dUpFU origin=user status=idle name=嵌套子代理执行sleep 600双重任务编排
  -  session_1791474031188_lio6amj4o 核=ses_ee4d7e592ffeLde4mVDB53gvnj origin=user status=idle name=New session - 2026-10-08T10:56:15.469Z
  -  session_1791474031180_32q2f5cta 核=ses_ee4d7e3feffeAbhyrr3SKR0hxj origin=user status=idle name=New session - 2026-10-08T10:56:15.873Z
  -  session_1791474031172_631fyarwr 核=ses_ee4d7e199ffegNnFG2lrxjwTGW origin=user status=idle name=New session - 2026-10-08T10:56:16.486Z
  -  session_1791474031163_h9x9euds3 核=ses_ee4d7e06bffe3FoiZISf7Z4NBh origin=user status=idle name=New session - 2026-10-08T10:56:16.788Z
  - # session_1791474031156_73rstpuxc 核=ses_ee4d70b5affedp0wRmgdgjyh60 origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee3d7f502ffaODKUx1nFVdn43D [kernel] null→busy @1791473948267（session.status）
  - ses_ee3d7f502ffaODKUx1nFVdn43D [coordinator] null→idle @1791474048746（coordinator.diff）
  - ses_ee3d22bf3ffexoQcPL11FVDY0H [kernel] null→busy @1791474269895（session.status）
  - ses_ee3d22bf3ffexoQcPL11FVDY0H [kernel] busy→idle @1791474269958（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - session.next.tool.success: n=6 min=1162 p50=4743 p99=56047 max=56047 B
  - session.next.step.ended: n=5 min=366 p50=374 p99=376 max=376 B
  - message.updated: n=19 min=391 p50=644 p99=654 max=654 B
  - session.status: n=11 min=141 p50=141 p99=141 max=141 B
  - session.updated: n=5 min=696 p50=754 p99=754 max=754 B
  - session.diff: n=5 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=4 min=243 p50=243 p99=243 max=243 B
事件总数 7055
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791474030636_utdezegl0 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791474030636_utdezegl0 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791474030636_utdezegl0 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 151 条，seq 游标 170，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 29 / 聚合 6974（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 515ms
核 KRL: ACTIVE，就绪耗时 515ms
桥 BRG: IDLE，就绪耗时 515ms
渲 RND: ACTIVE，就绪耗时 515ms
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
