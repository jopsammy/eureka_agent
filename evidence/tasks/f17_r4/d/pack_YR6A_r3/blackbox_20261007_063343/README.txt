eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T22:33:43.634Z
主进程 uptime: 00:04:37
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=716ms，T_path_ok=1500ms，判定时刻 2026-10-06T22:33:43.634Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T22:33:43.478Z（reportAge=156ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 716ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 72 次，最长 527ms，p50=118ms p99=527ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T22:31:23.110Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=3 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T22:33:43.477Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T22:33:43.477Z
链位 3 桥 BRG: FAILED，末次应答 57ms，asOf 2026-10-06T22:33:43.477Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T22:33:43.477Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T22:33:43.477Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T22:33:43.477Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T22:33:43.477Z
桥 BRG: FAILED，末次应答 57ms，asOf 2026-10-06T22:33:43.477Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T22:33:43.477Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T22:33:43.477Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-06T22:31:18.549Z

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
M8: IDLE，末次活动 2026-10-06T22:33:43.478Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eeca6507fffeBLC7V4fs2YrcVN 行=session_1791326007214_njua6h7c8 统计modules顶层py文件数/delegation/succeeded
  - 核=ses_eee63b102ffewEtEmZEKaL9ZVk 行=session_1791325880731_8rgrzslft f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee63b7f1ffePB6MJP4krfFNfZ 行=session_1791325880738_78kzm561i f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee63be92ffevvekHw0uUvH6W2 行=session_1791325880745_nqfba2scf f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee5d3233ffep7aubuc9bVB58n 行=session_1791325880698_3m6wxt0ox f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee5d3850ffejcy6ht8BtkbMl1 行=session_1791325880705_wudjdeybd f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eee5d4036ffeZIdqQ4RkkLbtmp 行=session_1791325880713_tp53e2uz0 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee5adebfffe46CDRLh7aJ0utZ 行=session_1791325880665_synz6v8iy f20w1-fg-c (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf#1 ses=ses_eeca6d30dffe4WNWWsFUKq5Lwf admitted=1791325976360 送模型=1791325976369 差=9ms step=null 首工具=null end=进行中
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf#2 ses=ses_eeca6d30dffe4WNWWsFUKq5Lwf admitted=1791325991223 送模型=1791325991231 差=8ms step=null 首工具=null end=进行中
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf#3 ses=ses_eeca6d30dffe4WNWWsFUKq5Lwf admitted=1791326005395 送模型=1791326005432 差=37ms step=2 首工具=1791326006775 end=1791326014484(stop)
  - ses_eeca6507fffeBLC7V4fs2YrcVN#4 ses=ses_eeca6507fffeBLC7V4fs2YrcVN admitted=1791326007225 送模型=1791326007235 差=10ms step=2 首工具=1791326008286 end=1791326009814(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/758（截断 694），根 31 个，深度不可判（孤儿/环）0 个
  -  session_1791325892579_4waozvb14 核=ses_eeca6d30dffe4WNWWsFUKq5Lwf origin=user status=idle name=未命名
  - # session_1791326007214_njua6h7c8 核=ses_eeca6507fffeBLC7V4fs2YrcVN origin=delegation status=succeeded name=统计modules顶层py文件数
  -  session_1791325887243_fr859toch 核= origin=user status=idle name=未命名
  -  session_1791325880752_sgp3mfjgt 核=ses_eee66004affe3hEjR8toc0fvJ5 origin=user status=idle name=写入 health_check 状态锚点文件
  - # session_1791325880745_nqfba2scf 核=ses_eee63be92ffevvekHw0uUvH6W2 origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791325880738_78kzm561i 核=ses_eee63b7f1ffePB6MJP4krfFNfZ origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791325880731_8rgrzslft 核=ses_eee63b102ffewEtEmZEKaL9ZVk origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791325880721_h108k6etp 核=ses_eee63d4dfffeVSE1rOrlWcsELQ origin=user status=idle name=三步顺序执行 task 子任务并报告结果
  - # session_1791325880713_tp53e2uz0 核=ses_eee5d4036ffeZIdqQ4RkkLbtmp origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791325880705_wudjdeybd 核=ses_eee5d3850ffejcy6ht8BtkbMl1 origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791325880698_3m6wxt0ox 核=ses_eee5d3233ffep7aubuc9bVB58n origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791325880691_w1wo9jg92 核=ses_eee5d52ddffe3d51jC5R7zsVLZ origin=user status=idle name=顺序执行三步 task 调用（f20w6）
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf [kernel] idle→busy @1791325991231（session.status）
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf [kernel] busy→idle @1791325991234（session.status）
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf [kernel] idle→busy @1791326005432（session.status）
  - ses_eeca6507fffeBLC7V4fs2YrcVN [lifecycle] null→spawned @1791326007211（subagent-start）
  - ses_eeca6507fffeBLC7V4fs2YrcVN [kernel] null→busy @1791326007235（session.status）
  - ses_eeca6507fffeBLC7V4fs2YrcVN [lifecycle] spawned→finished @1791326010100（subagent-finish）
  - ses_eeca6507fffeBLC7V4fs2YrcVN [kernel] busy→idle @1791326010114（session.status）
  - ses_eeca6d30dffe4WNWWsFUKq5Lwf [kernel] busy→idle @1791326014762（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=614 p50=624 p99=624 max=624 B
  - message.updated: n=22 min=365 p50=571 p99=649 max=649 B
  - session.next.text.started: n=6 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=11 min=614 p50=681 p99=780 max=780 B
  - session.status: n=20 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=6 min=133 p50=133 p99=133 max=133 B
事件总数 255
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=1 p50=436ms p95=436ms max=436ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 174 条，seq 游标 243，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 84 / 聚合 112（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 515ms
核 KRL: FAILED，就绪耗时 515ms
桥 BRG: FAILED，就绪耗时 515ms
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
