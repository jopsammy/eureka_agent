eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-03T08:35:53.392Z
主进程 uptime: 00:03:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-03T08:35:53.392Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-03T08:35:53.324Z（reportAge=68ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 49 次，最长 992ms，p50=83ms p99=992ms（长任务时长分位口径）
hydration 时刻: 2026-10-03T08:33:39.057Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:35:53.324Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-03T08:35:53.324Z
链位 3 桥 BRG: IDLE，末次应答 38ms，asOf 2026-10-03T08:35:53.324Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:35:53.324Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T08:35:53.324Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:35:53.324Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-10-03T08:35:53.324Z
桥 BRG: IDLE，末次应答 38ms，asOf 2026-10-03T08:35:53.324Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:35:53.324Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T08:35:53.324Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-03T08:32:57.487Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-03T08:32:56.847Z
U1: IDLE，末次活动 2026-10-03T08:26:36.539Z
U2: IDLE，末次活动 2026-10-03T08:31:23.138Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-03T08:35:53.324Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1791016517616_3dpx4dnp7 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1791016517588_qs7wwh7tq 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1791016517564_2na0v645l 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f02a1d76affeawSHEfc7oTg4aU 行=session_1791016517525_vsmsvvtjj 统计模块目录py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eff18c00bffeX8EpJUTOM9VL2J#1 ses=ses_eff18c00bffeX8EpJUTOM9VL2J admitted=1791016521497 送模型=1791016521578 差=81ms step=1 首工具=null end=1791016528918(stop)
  - ses_eff18c00bffeX8EpJUTOM9VL2J#2 ses=ses_eff18c00bffeX8EpJUTOM9VL2J admitted=1791016537675 送模型=1791016537831 差=156ms step=1 首工具=null end=1791016541427(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/702（截断 638），根 38 个，深度不可判（孤儿/环）0 个
  -  session_1791016432225_scbqkxvqn 核=ses_eff18c00bffeX8EpJUTOM9VL2J origin=user status=idle name=未命名
  - # session_1791016517697_7jkw0knxz 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791016517689_ewthsws9p 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791016517680_jdiq3vkrm 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1791016517673_lteu7whdm 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1791016517660_fhm3ybhwa 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791016517652_mr3kgz7ko 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791016517643_2l8mx6t9c 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1791016517634_slz56fhb2 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1791016517625_tixkcp323 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  - # session_1791016517616_3dpx4dnp7 核=ses_f042e87aeffedUCh2bIk3BjpBY origin=delegation status=idle name=统计 modules 目录 .py 文件数 (@explore subagent)
  -  session_1791016517608_ewaqn4vi4 核=ses_f04339a2cffeBfkWu6UiEvtJaV origin=user status=idle name=分布式一致性模型与共识算法权衡
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eff18c00bffeX8EpJUTOM9VL2J [kernel] null→busy @1791016521578（session.status）
  - ses_eff18c00bffeX8EpJUTOM9VL2J [kernel] busy→idle @1791016528940（session.status）
  - ses_eff18c00bffeX8EpJUTOM9VL2J [kernel] idle→busy @1791016537831（session.status）
  - ses_eff18c00bffeX8EpJUTOM9VL2J [kernel] busy→idle @1791016541549（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=12 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=7 min=614 p50=686 p99=687 max=687 B
  - session.status: n=10 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 246
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 6
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 82 条，seq 游标 140，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 68 / 聚合 152（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 503ms
核 KRL: FAILED，就绪耗时 503ms
桥 BRG: IDLE，就绪耗时 503ms
渲 RND: ACTIVE，就绪耗时 503ms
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
