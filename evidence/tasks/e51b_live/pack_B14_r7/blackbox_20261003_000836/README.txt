eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-02T16:08:36.334Z
主进程 uptime: 00:10:23
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=1c616eea79823646fbf3d6a030d83b3e idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=1000ms，T_path_ok=1500ms，判定时刻 2026-10-02T16:08:36.334Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-02T16:08:36.333Z（reportAge=1ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1000ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 110 次，最长 1010ms，p50=89ms p99=1003ms（长任务时长分位口径）
hydration 时刻: 2026-10-02T15:59:34.457Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:08:35.980Z
链位 2 核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-02T16:08:35.980Z
链位 3 桥 BRG: ACTIVE，末次应答 28ms，asOf 2026-10-02T16:08:35.980Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:08:35.980Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T16:08:35.980Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:08:35.980Z
核 KRL: ACTIVE，末次应答 11ms，asOf 2026-10-02T16:08:35.980Z
桥 BRG: ACTIVE，末次应答 28ms，asOf 2026-10-02T16:08:35.980Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-02T16:08:35.980Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-02T16:08:35.980Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-02T15:58:52.967Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-02T15:58:52.335Z
U1: IDLE，末次活动 2026-10-02T15:52:18.027Z
U2: IDLE，末次活动 2026-10-02T15:57:15.386Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-02T16:08:36.333Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f02a1d76affeawSHEfc7oTg4aU 行=session_1790957201743_365esohwb 统计模块目录py文件数/delegation/succeeded
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1790956872560_t44b3w71s 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1790956872534_80shvvknc 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1790956872506_yvsu485kn 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f02a6dbaaffeRLGb6pE236CuUN#1 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790956876233 送模型=1790956876393 差=160ms step=1 首工具=null end=1790956882627(stop)
  - ses_f02a6dbaaffeRLGb6pE236CuUN#2 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790956891666 送模型=1790956891818 差=152ms step=1 首工具=null end=1790956896131(stop)
  - ses_f02a6dbaaffeRLGb6pE236CuUN#3 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790957197844 送模型=1790957198023 差=179ms step=2 首工具=1790957201289 end=1790957207307(stop)
  - ses_f02a1d76affeawSHEfc7oTg4aU#4 ses=ses_f02a1d76affeawSHEfc7oTg4aU admitted=1790957201852 送模型=1790957201981 差=129ms step=2 首工具=1790957202937 end=1790957204017(stop)
  - ses_f02a6dbaaffeRLGb6pE236CuUN#5 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790957215947 送模型=1790957216061 差=114ms step=1 首工具=null end=1790957220234(stop)
  - ses_f02a6dbaaffeRLGb6pE236CuUN#6 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790957232584 送模型=1790957232748 差=164ms step=1 首工具=null end=1790957257255(stop)
  - ses_f02a6dbaaffeRLGb6pE236CuUN#7 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790957269769 送模型=1790957269966 差=197ms step=1 首工具=null end=1790957273275(stop)
  - ses_f02a6dbaaffeRLGb6pE236CuUN#8 ses=ses_f02a6dbaaffeRLGb6pE236CuUN admitted=1790957285638 送模型=1790957285783 差=145ms step=1 首工具=null end=1790957310222(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/678（截断 614），根 33 个，深度不可判（孤儿/环）0 个
  -  session_1790956787668_smdcj392b 核=ses_f02a6dbaaffeRLGb6pE236CuUN origin=user status=idle name=未命名
  - # session_1790957201743_365esohwb 核=ses_f02a1d76affeawSHEfc7oTg4aU origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1790956872646_e9komc5p0 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1790956872635_3hlzibr3n 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1790956872627_08ocmv1wo 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1790956872617_erq02f6w7 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1790956872606_n2guu9xvd 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790956872597_em6bislrg 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1790956872589_3dg1ibd3b 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1790956872581_n656we1dc 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1790956872570_i8xxihv67 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  - # session_1790956872560_t44b3w71s 核=ses_f042e87aeffedUCh2bIk3BjpBY origin=delegation status=idle name=统计 modules 目录 .py 文件数 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 22 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] retry→busy @1790957253582（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] busy→idle @1790957257510（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] idle→busy @1790957269966（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] busy→idle @1790957273536（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] idle→busy @1790957285783（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] busy→retry @1790957304618（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] retry→busy @1790957306627（session.status）
  - ses_f02a6dbaaffeRLGb6pE236CuUN [kernel] busy→idle @1790957310417（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=612 p50=674 p99=674 max=674 B
  - message.updated: n=56 min=365 p50=571 p99=648 max=648 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=28 min=612 p50=688 p99=830 max=830 B
  - session.status: n=48 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=18 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 727
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=247ms p95=247ms max=247ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 8
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_f02a6dbaaffeRLGb6pE236CuUN 但结构父=session_1790956787668_smdcj392b（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_f02a6dbaaffeRLGb6pE236CuUN 但结构父=session_1790956787668_smdcj392b（非父冒充父身份——§5.5 越权信号）

事件尾（EVENT FLOW）
------------------
本包事件 171 条，seq 游标 280，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 147 / 聚合 471（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 502ms
核 KRL: FAILED，就绪耗时 502ms
桥 BRG: IDLE，就绪耗时 502ms
渲 RND: ACTIVE，就绪耗时 502ms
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
