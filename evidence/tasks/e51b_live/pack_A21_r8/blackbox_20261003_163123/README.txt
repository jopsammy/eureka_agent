eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-03T08:31:23.837Z
主进程 uptime: 00:04:39
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=509ms，T_path_ok=1500ms，判定时刻 2026-10-03T08:31:23.837Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-03T08:31:22.924Z（reportAge=913ms）
页面可见性: hidden，白屏嫌疑: 否
渲染层 PULSE AGE: 509ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 98 次，最长 622ms，p50=88ms p99=622ms（长任务时长分位口径）
hydration 时刻: 2026-10-03T08:28:06.344Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:31:23.434Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-03T08:31:23.434Z
链位 3 桥 BRG: ACTIVE，末次应答 30ms，asOf 2026-10-03T08:31:23.434Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:31:23.434Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T08:31:23.434Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:31:23.434Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-03T08:31:23.434Z
桥 BRG: ACTIVE，末次应答 30ms，asOf 2026-10-03T08:31:23.434Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T08:31:23.434Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T08:31:23.434Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-03T08:27:24.679Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-03T08:27:24.559Z
U1: IDLE，末次活动 2026-10-03T08:26:36.539Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-03T08:31:22.924Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1791016179339_7my5ykn6b 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1791016179316_7egwu1o6d 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1791016179295_tj1gai42n 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f02a1d76affeawSHEfc7oTg4aU 行=session_1791016179263_ix83mfyik 统计模块目录py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eff1de9cdffeezEv5re6cwInto#1 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016182562 送模型=1791016182593 差=31ms step=1 首工具=null end=1791016184218(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#2 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016194153 送模型=1791016194341 差=188ms step=1 首工具=null end=1791016198375(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#3 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016217804 送模型=1791016217969 差=165ms step=1 首工具=null end=1791016220962(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#4 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016229868 送模型=1791016230007 差=139ms step=1 首工具=null end=1791016232875(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#5 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016241797 送模型=1791016241893 差=96ms step=1 首工具=null end=1791016244901(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#6 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016253845 送模型=1791016254033 差=188ms step=1 首工具=null end=1791016258067(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#7 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016266497 送模型=1791016266613 差=116ms step=1 首工具=null end=1791016268912(stop)
  - ses_eff1de9cdffeezEv5re6cwInto#8 ses=ses_eff1de9cdffeezEv5re6cwInto admitted=1791016278628 送模型=1791016278786 差=158ms step=1 首工具=null end=1791016282639(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/700（截断 636），根 37 个，深度不可判（孤儿/环）0 个
  -  session_1791016096174_0m6xw44c4 核=ses_eff1de9cdffeezEv5re6cwInto origin=user status=idle name=未命名
  - # session_1791016179410_87az6b94y 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791016179402_9iptq93n9 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791016179396_dd6l2h8jf 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1791016179390_i1q0ptlzp 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1791016179381_k02ujefw3 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791016179374_1u5nzj5f7 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791016179366_p9wk39r7c 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1791016179359_2w75j53fk 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1791016179349_6kxkbppsv 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  - # session_1791016179339_7my5ykn6b 核=ses_f042e87aeffedUCh2bIk3BjpBY origin=delegation status=idle name=统计 modules 目录 .py 文件数 (@explore subagent)
  -  session_1791016179331_4o84wr3a6 核=ses_f04339a2cffeBfkWu6UiEvtJaV origin=user status=idle name=分布式一致性模型与共识算法权衡
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 16 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] idle→busy @1791016241893（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] busy→idle @1791016245056（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] idle→busy @1791016254033（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] busy→idle @1791016258265（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] idle→busy @1791016266613（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] busy→idle @1791016268922（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] idle→busy @1791016278786（session.status）
  - ses_eff1de9cdffeezEv5re6cwInto [kernel] busy→idle @1791016282908（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=615 p50=615 p99=615 max=615 B
  - message.updated: n=48 min=365 p50=571 p99=641 max=641 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=25 min=615 p50=688 p99=688 max=688 B
  - session.status: n=40 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=16 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 712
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
本包事件 191 条，seq 游标 291，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 134 / 聚合 492（使 seq 洞可解释）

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
