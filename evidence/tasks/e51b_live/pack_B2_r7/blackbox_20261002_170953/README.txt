eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-02T09:09:53.529Z
主进程 uptime: 00:03:43
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=1c616eea79823646fbf3d6a030d83b3e idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=689ms，T_path_ok=1500ms，判定时刻 2026-10-02T09:09:53.529Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-02T09:09:53.427Z（reportAge=102ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 689ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 233 次，最长 432ms，p50=72ms p99=402ms（长任务时长分位口径）
hydration 时刻: 2026-10-02T09:06:52.762Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T09:09:53.245Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-02T09:09:53.245Z
链位 3 桥 BRG: ACTIVE，末次应答 144ms，asOf 2026-10-02T09:09:53.245Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T09:09:53.245Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T09:09:53.245Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T09:09:53.245Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-02T09:09:53.245Z
桥 BRG: ACTIVE，末次应答 144ms，asOf 2026-10-02T09:09:53.245Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T09:09:53.245Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T09:09:53.245Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-02T09:06:49.268Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-02T09:06:49.100Z
U1: IDLE，末次活动 2026-10-02T08:53:24.073Z
U2: IDLE，末次活动 2026-10-02T09:05:15.383Z
U3: IDLE，末次活动 2026-10-02T08:53:24.034Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-02T09:09:53.427Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1790932139326_7zb5qpyeo 统计 modules 目录 py 文件数/delegation/succeeded
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1790932101024_0x7cmsjvn 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0c6edad7ffePEvSzpOl1ARUGU 行=session_1790792838815_ovks4cvqp Homura/governance/idle
  - 核=ses_f0c6efdbaffeHOtUTyBwK0bcbz 行=session_1790792834255_nyso8zezq Homura/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f0420d853ffelxcinPyE83fqKU#1 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932104990 送模型=1790932105135 差=145ms step=1 首工具=null end=1790932113787(stop)
  - ses_f0420d853ffelxcinPyE83fqKU#2 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932121875 送模型=1790932121993 差=118ms step=1 首工具=null end=1790932127106(stop)
  - ses_f0420d853ffelxcinPyE83fqKU#3 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932134893 送模型=1790932135035 差=142ms step=2 首工具=1790932138832 end=1790932145050(stop)
  - ses_f0420435affer1NqC1mVjGI3l0#4 ses=ses_f0420435affer1NqC1mVjGI3l0 admitted=1790932139459 送模型=1790932139655 差=196ms step=2 首工具=1790932141987 end=1790932142794(stop)
  - ses_f0420d853ffelxcinPyE83fqKU#5 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932152287 送模型=1790932152421 差=134ms step=1 首工具=null end=1790932157776(stop)
  - ses_f0420d853ffelxcinPyE83fqKU#6 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932165043 送模型=1790932165167 差=124ms step=1 首工具=null end=1790932170018(stop)
  - ses_f0420d853ffelxcinPyE83fqKU#7 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932177311 送模型=1790932177437 差=126ms step=1 首工具=null end=1790932181762(stop)
  - ses_f0420d853ffelxcinPyE83fqKU#8 ses=ses_f0420d853ffelxcinPyE83fqKU admitted=1790932188838 送模型=1790932188959 差=121ms step=1 首工具=null end=1790932193167(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/670（截断 606），根 30 个，深度不可判（孤儿/环）0 个
  -  session_1790932017275_aq6vlyg8f 核=ses_f0420d853ffelxcinPyE83fqKU origin=user status=idle name=未命名
  - # session_1790932139326_7zb5qpyeo 核=ses_f0420435affer1NqC1mVjGI3l0 origin=delegation status=succeeded name=统计 modules 目录 py 文件数
  - # session_1790932101112_47hx88djg 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1790932101102_g7rigvu7e 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1790932101091_jnoehq55m 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1790932101082_6hspishq5 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1790932101073_yoisd31t4 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790932101064_wwmb0fwwd 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790932101054_9a580381k 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1790932101044_9b4yleov4 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1790932101036_49kc2tvt7 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  - # session_1790932101024_0x7cmsjvn 核=ses_f042e87aeffedUCh2bIk3BjpBY origin=delegation status=idle name=统计 modules 目录 .py 文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 18 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] idle→busy @1790932152421（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] busy→idle @1790932158034（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] idle→busy @1790932165167（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] busy→idle @1790932170226（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] idle→busy @1790932177437（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] busy→idle @1790932181927（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] idle→busy @1790932188959（session.status）
  - ses_f0420d853ffelxcinPyE83fqKU [kernel] busy→idle @1790932193422（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=545 p50=681 p99=681 max=681 B
  - session.updated: n=28 min=636 p50=711 p99=838 max=838 B
  - message.updated: n=55 min=366 p50=572 p99=651 max=651 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.status: n=44 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=17 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 851
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=253ms p95=253ms max=253ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 12
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790792528383_3cocv7p31 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790792528403_7si57d55n 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790792528396_q1ikcozm2 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790792528403_7si57d55n 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 156 条，seq 游标 265，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 145 / 聚合 603（使 seq 洞可解释）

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
