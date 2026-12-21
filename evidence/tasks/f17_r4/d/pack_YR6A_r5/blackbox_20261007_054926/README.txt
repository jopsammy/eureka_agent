eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T21:49:26.237Z
主进程 uptime: 00:06:44
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-06T21:49:26.237Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T21:49:25.420Z（reportAge=817ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 264 次，最长 396ms，p50=122ms p99=396ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T21:44:57.423Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:49:25.936Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-06T21:49:25.936Z
链位 3 桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T21:49:25.936Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:49:25.936Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:49:25.936Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:49:25.936Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-06T21:49:25.936Z
桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T21:49:25.936Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:49:25.936Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:49:25.936Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-10-06T21:44:52.392Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U1: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U2: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U3: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U6: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T21:49:25.420Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 11 条，采样口径=recent_main_fallback
  - 核=ses_eecd0cbd4ffenXs59DwvHbk9z0 行=session_1791323223189_uiey2d9xh 统计顶层py文件数/delegation/succeeded
  - 核=ses_eeccfd376ffeYhsCBPlAU0htPC 行=session_1791323287349_ihnkvkqp2 统计顶层py文件数/delegation/succeeded
  - 核=ses_eeccefef5ffe8K1QpZMLA0jlti 行=session_1791323341833_itgccz8w7 统计顶层py文件数/delegation/succeeded
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791323095128_tzlhfimxk f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 行=session_1791323095135_rnngffcwe f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70188ffeaNskoooS4arU5G 行=session_1791323095093_ylf2gfw8a f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70639ffe1RnEZOTnGNpgGh 行=session_1791323095102_ph2n97mdh f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeeb707b3ffe21ABgUtQCOuHOQ 行=session_1791323095110_e3gnhxlf7 f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 8 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eecd16a40ffeadqdQoV8SXgbjG#1 ses=ses_eecd16a40ffeadqdQoV8SXgbjG admitted=1791323185771 送模型=1791323185782 差=11ms step=null 首工具=null end=进行中
  - ses_eecd16a40ffeadqdQoV8SXgbjG#2 ses=ses_eecd16a40ffeadqdQoV8SXgbjG admitted=1791323200340 送模型=1791323200374 差=34ms step=1 首工具=null end=1791323202530(stop)
  - ses_eecd16a40ffeadqdQoV8SXgbjG#3 ses=ses_eecd16a40ffeadqdQoV8SXgbjG admitted=1791323221070 送模型=1791323221399 差=329ms step=2 首工具=1791323225869 end=1791323252589(stop)
  - ses_eecd0cbd4ffenXs59DwvHbk9z0#4 ses=ses_eecd0cbd4ffenXs59DwvHbk9z0 admitted=1791323226275 送模型=1791323226513 差=238ms step=3 首工具=1791323228856 end=1791323239202(stop)
  - ses_eecd16a40ffeadqdQoV8SXgbjG#5 ses=ses_eecd16a40ffeadqdQoV8SXgbjG admitted=1791323284292 送模型=1791323284632 差=340ms step=2 首工具=1791323296654 end=1791323310026(stop)
  - ses_eeccfd376ffeYhsCBPlAU0htPC#6 ses=ses_eeccfd376ffeYhsCBPlAU0htPC admitted=1791323296984 送模型=1791323297268 差=284ms step=2 首工具=1791323300010 end=1791323305126(stop)
  - ses_eecd16a40ffeadqdQoV8SXgbjG#7 ses=ses_eecd16a40ffeadqdQoV8SXgbjG admitted=1791323338712 送模型=1791323338946 差=234ms step=2 首工具=1791323344258 end=1791323354675(stop)
  - ses_eeccefef5ffe8K1QpZMLA0jlti#8 ses=ses_eeccefef5ffe8K1QpZMLA0jlti admitted=1791323344634 送模型=1791323344818 差=184ms step=2 首工具=1791323346877 end=1791323351555(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791323101063_bnfn9poq3 核=ses_eecd16a40ffeadqdQoV8SXgbjG origin=user status=idle name=未命名
  - # session_1791323341833_itgccz8w7 核=ses_eeccefef5ffe8K1QpZMLA0jlti origin=delegation status=succeeded name=统计顶层py文件数
  - # session_1791323287349_ihnkvkqp2 核=ses_eeccfd376ffeYhsCBPlAU0htPC origin=delegation status=succeeded name=统计顶层py文件数
  - # session_1791323223189_uiey2d9xh 核=ses_eecd0cbd4ffenXs59DwvHbk9z0 origin=delegation status=succeeded name=统计顶层py文件数
  - # session_1791323095135_rnngffcwe 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791323095128_tzlhfimxk 核=ses_eeede193effe1p81Qb2tkoCUgL origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791323095117_wcmkvr1rs 核=ses_eeede40e3ffeATTzLBFSypj09n origin=user status=idle name=三步顺序子代理任务执行与结果报告
  - # session_1791323095110_e3gnhxlf7 核=ses_eeeb707b3ffe21ABgUtQCOuHOQ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791323095102_ph2n97mdh 核=ses_eeeb70639ffe1RnEZOTnGNpgGh origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791323095093_ylf2gfw8a 核=ses_eeeb70188ffeaNskoooS4arU5G origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791323095085_h0t0sn0zq 核=ses_eeeb71b46ffeTzlyNPyc2hc4Hu origin=user status=idle name=F20W6 三步顺序子代理执行验证
  -  session_1791323095077_g1dp4ndcv 核=ses_eee66004affe3hEjR8toc0fvJ5 origin=user status=idle name=写入 health_check 状态锚点文件
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 24 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eecd16a40ffeadqdQoV8SXgbjG [kernel] busy→idle @1791323310334（session.status）
  - ses_eeccfd376ffeYhsCBPlAU0htPC [coordinator] running→succeeded @1791323328511（coordinator.diff）
  - ses_eecd16a40ffeadqdQoV8SXgbjG [kernel] idle→busy @1791323338946（session.status）
  - ses_eeccefef5ffe8K1QpZMLA0jlti [lifecycle] null→spawned @1791323344346（subagent-start）
  - ses_eeccefef5ffe8K1QpZMLA0jlti [kernel] null→busy @1791323344818（session.status）
  - ses_eeccefef5ffe8K1QpZMLA0jlti [lifecycle] spawned→finished @1791323351825（subagent-finish）
  - ses_eeccefef5ffe8K1QpZMLA0jlti [kernel] busy→idle @1791323351838（session.status）
  - ses_eecd16a40ffeadqdQoV8SXgbjG [kernel] busy→idle @1791323354955（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=5 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=225 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=10 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=5 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=5 min=83 p50=83 p99=83 max=83 B
  - session.created: n=4 min=612 p50=615 p99=615 max=615 B
  - message.updated: n=71 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=15 min=225 p50=225 p99=225 max=225 B
事件总数 1234
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=88ms p95=130ms max=130ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 623，首行 seq 204，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 349 / 聚合 709（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 505ms
核 KRL: FAILED，就绪耗时 505ms
桥 BRG: FAILED，就绪耗时 505ms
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
