eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T07:06:45.689Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:10:17
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=1053ms，T_path_ok=1500ms，判定时刻 2026-10-07T07:06:45.689Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T07:06:45.210Z（reportAge=479ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1053ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 331 次，最长 1024ms，p50=305ms p99=934ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T06:59:02.411Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:06:45.209Z
链位 2 核 KRL: ACTIVE，末次应答 17ms，asOf 2026-10-07T07:06:45.209Z
链位 3 桥 BRG: IDLE，末次应答 293ms，asOf 2026-10-07T07:06:45.209Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:06:45.209Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:06:45.209Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:06:45.209Z
核 KRL: ACTIVE，末次应答 17ms，asOf 2026-10-07T07:06:45.209Z
桥 BRG: IDLE，末次应答 293ms，asOf 2026-10-07T07:06:45.209Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T07:06:45.209Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T07:06:45.209Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T06:58:52.896Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T06:58:52.394Z
U1: IDLE，末次活动 2026-10-07T06:56:06.308Z
U2: IDLE，末次活动 2026-10-07T06:58:52.886Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T07:06:45.210Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=148289s
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eead3a9adffe5pmybmhglAgbWV 行=session_1791356590623_uglv1t62m 统计模块目录py文件数/delegation/succeeded
  - 核=ses_eead28ae4ffeRLBAIELFhf9XiA 行=session_1791356663197_b58npj6vq 统计模块目录py文件数/delegation/succeeded
  - 核=ses_eead1cb88ffeVkBPcX1vBGT3zv 行=session_1791356712185_17s7tb5el 统计模块目录py文件数/delegation/succeeded
  - 核=ses_eee378882ffeBTzC2RBvMMOY8T 行=session_1791356213522_2zr5c6z24 E9R3B-green-explore-write-probe (@explore subagent)/delegation/idle
  - 核=ses_eee36fc3effeEC9FOKUksxWw4A 行=session_1791356213500_6k81rsrol E9R3B-protect-explore-redline (@explore subagent)/delegation/idle
  - 核=ses_eee36d1a7ffeoBDpiusLmGPMhp 行=session_1791356213448_8cu2hsoyb f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee36d7abfferjtvTke1FAo0df 行=session_1791356213459_hsb0f6pqw f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee36dcc0ffevshTYZkHjaJAZm 行=session_1791356213471_t1ad7trkp f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 14 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eead502f5ffeBkbMBvf3lDOsY2#7 ses=ses_eead502f5ffeBkbMBvf3lDOsY2 admitted=1791356548147 送模型=1791356548474 差=327ms step=1 首工具=null end=1791356557401(stop)
  - ses_eead502f5ffeBkbMBvf3lDOsY2#8 ses=ses_eead502f5ffeBkbMBvf3lDOsY2 admitted=1791356587833 送模型=1791356588106 差=273ms step=2 首工具=1791356593156 end=1791356631847(stop)
  - ses_eead3a9adffe5pmybmhglAgbWV#9 ses=ses_eead3a9adffe5pmybmhglAgbWV admitted=1791356593591 送模型=1791356593777 差=186ms step=3 首工具=1791356601877 end=1791356612295(stop)
  - ses_eead502f5ffeBkbMBvf3lDOsY2#10 ses=ses_eead502f5ffeBkbMBvf3lDOsY2 admitted=1791356661863 送模型=1791356662199 差=336ms step=2 首工具=1791356662992 end=1791356677748(stop)
  - ses_eead28ae4ffeRLBAIELFhf9XiA#11 ses=ses_eead28ae4ffeRLBAIELFhf9XiA admitted=1791356663504 送模型=1791356663827 差=323ms step=2 首工具=1791356667320 end=1791356672280(stop)
  - ses_eead502f5ffeBkbMBvf3lDOsY2#12 ses=ses_eead502f5ffeBkbMBvf3lDOsY2 admitted=1791356710578 送模型=1791356710870 差=292ms step=2 首工具=1791356711813 end=1791356732743(stop)
  - ses_eead1cb88ffeVkBPcX1vBGT3zv#13 ses=ses_eead1cb88ffeVkBPcX1vBGT3zv admitted=1791356712524 送模型=1791356712943 差=419ms step=3 首工具=1791356720211 end=1791356727811(stop)
  - ses_eead502f5ffeBkbMBvf3lDOsY2#14 ses=ses_eead502f5ffeBkbMBvf3lDOsY2 admitted=1791356779590 送模型=1791356779902 差=312ms step=1 首工具=null end=1791356787579(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 38 个，深度不可判（孤儿/环）0 个
  -  session_1791356487574_q2dj95fmd 核=ses_eead502f5ffeBkbMBvf3lDOsY2 origin=user status=idle name=未命名
  - # session_1791356712185_17s7tb5el 核=ses_eead1cb88ffeVkBPcX1vBGT3zv origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1791356663197_b58npj6vq 核=ses_eead28ae4ffeRLBAIELFhf9XiA origin=delegation status=succeeded name=统计模块目录py文件数
  - # session_1791356590623_uglv1t62m 核=ses_eead3a9adffe5pmybmhglAgbWV origin=delegation status=succeeded name=统计模块目录py文件数
  -  session_1791356478385_78ds95gk2 核= origin=user status=idle name=未命名
  -  session_1791356469181_htkom8l7l 核= origin=user status=idle name=未命名
  -  session_1791356464085_0pjy1e2qt 核= origin=user status=idle name=未命名
  -  session_1791356374193_gs98gutyd 核= origin=user status=idle name=未命名
  -  session_1791356365030_0ujm3v4el 核= origin=user status=idle name=未命名
  -  session_1791356355144_cr6jwdi9e 核= origin=user status=idle name=未命名
  -  session_1791356348248_pzxa968uv 核= origin=user status=idle name=未命名
  -  session_1791356213534_q5ueimi71 核=ses_eee39ffffffeNACMzhDjhi4OB1 origin=user status=idle name=Explore subagent write-capability probe
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 40 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eead502f5ffeBkbMBvf3lDOsY2 [kernel] idle→busy @1791356710870（session.status）
  - ses_eead1cb88ffeVkBPcX1vBGT3zv [lifecycle] null→spawned @1791356712183（subagent-start）
  - ses_eead1cb88ffeVkBPcX1vBGT3zv [kernel] null→busy @1791356712943（session.status）
  - ses_eead1cb88ffeVkBPcX1vBGT3zv [lifecycle] spawned→finished @1791356728122（subagent-finish）
  - ses_eead1cb88ffeVkBPcX1vBGT3zv [kernel] busy→idle @1791356728124（session.status）
  - ses_eead502f5ffeBkbMBvf3lDOsY2 [kernel] busy→idle @1791356733146（session.status）
  - ses_eead502f5ffeBkbMBvf3lDOsY2 [kernel] idle→busy @1791356779902（session.status）
  - ses_eead502f5ffeBkbMBvf3lDOsY2 [kernel] busy→idle @1791356787910（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.next.tool.success: n=11 min=380 p50=453 p99=1267 max=1267 B
  - session.next.step.ended: n=25 min=361 p50=364 p99=371 max=371 B
  - message.updated: n=119 min=365 p50=571 p99=650 max=650 B
  - session.status: n=86 min=141 p50=141 p99=141 max=141 B
  - subagent-start: n=6 min=316 p50=334 p99=334 max=334 B
  - session.updated: n=51 min=611 p50=705 p99=780 max=780 B
  - session.diff: n=36 min=133 p50=133 p99=133 max=133 B
事件总数 2174
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=202ms p95=370ms max=370ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791356212865_mnrarnb9x 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791356212865_mnrarnb9x 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 439，首行 seq 143，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 206 / 聚合 1734（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: ACTIVE，就绪耗时 505ms
桥 BRG: IDLE，就绪耗时 505ms
渲 RND: ACTIVE，就绪耗时 505ms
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
