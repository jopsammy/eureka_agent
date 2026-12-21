eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-05T11:46:17.040Z
主进程 uptime: 00:04:56
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=c2cc7dd54f39167c3548b25382db208f

链与链线
--------
链线形态: continuous（PULSE AGE=500ms，T_path_ok=1500ms，判定时刻 2026-10-05T11:46:17.040Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-05T11:46:16.327Z（reportAge=713ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 500ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 67 次，最长 408ms，p50=85ms p99=408ms（长任务时长分位口径）
hydration 时刻: 2026-10-05T11:43:35.590Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=1 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T11:46:16.342Z
链位 2 核 KRL: ACTIVE，末次应答 12ms，asOf 2026-10-05T11:46:16.342Z
链位 3 桥 BRG: ACTIVE，末次应答 46ms，asOf 2026-10-05T11:46:16.342Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T11:46:16.342Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T11:46:16.342Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-05T11:46:16.342Z
核 KRL: ACTIVE，末次应答 12ms，asOf 2026-10-05T11:46:16.342Z
桥 BRG: ACTIVE，末次应答 46ms，asOf 2026-10-05T11:46:16.342Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-05T11:46:16.342Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-05T11:46:16.342Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 4ms，asOf 2026-10-05T11:43:32.811Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-05T11:43:32.233Z
U1: IDLE，末次活动 2026-10-05T11:41:10.183Z
U2: IDLE，末次活动 2026-10-05T11:41:47.824Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-05T11:46:16.327Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 4 条，采样口径=recent_main_fallback
  - 核=ses_ef78a96c6ffeR8OClSsncZHTDF 行=session_1791200544714_f2g11w72c GN-004/governance/idle
  - 核=ses_ef5974859ffeebIGRJu9QIDERH 行=session_1791200544595_b69mjlxd0 GN-004/governance/idle
  - 核=ses_ef5465176ffeAyAwQe0BzqAUax 行=session_1791200544429_ikff6nx6r nested eureka subagent test (@eureka subagent)/delegation/idle
  - 核=ses_ef5316ea8ffe1dYMiOgXClPGcC 行=session_1791200544393_dtfvm71le 三层嵌套链第3层任务 (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef41d5ad0ffeUzN4N6YQ8wLBU0#1 ses=ses_ef41d5ad0ffeUzN4N6YQ8wLBU0 admitted=1791200768244 送模型=1791200768302 差=58ms step=1 首工具=null end=1791200771205(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 13 个，深度不可判（孤儿/环）0 个
  -  session_1791200752425_7us6y4f4i 核=ses_ef41d5ad0ffeUzN4N6YQ8wLBU0 origin=user status=idle name=未命名
  -  session_1791200743353_v7dwq5mph 核= origin=user status=idle name=未命名
  -  session_1791200734282_mv3kqxhfr 核= origin=user status=idle name=未命名
  -  session_1791200729229_kg9hxqf0q 核= origin=user status=idle name=未命名
  -  session_1791200641895_xxwe5qp36 核= origin=user status=idle name=未命名
  -  session_1791200632761_wxvfpc4ym 核= origin=user status=idle name=未命名
  -  session_1791200623697_cack0sgx8 核= origin=user status=idle name=未命名
  - # session_1791200544714_f2g11w72c 核=ses_ef78a96c6ffeR8OClSsncZHTDF origin=governance status=idle name=GN-004
  -  session_1791200544707_ifbnwmq5r 核=ses_ef7db1be5ffeK9XAekeBC9D9XC origin=user status=idle name=F16支线启动与subagent调度策略
  -  session_1791200544698_95rwqsef8 核=ses_ef79c282affexdal4a2X7Ji8NV origin=user status=idle name=进展树数据保鲜 Skill 说明
  -  session_1791200544692_hbrlyts8s 核=ses_ef5b39850ffeeWU7mUPVS1yU4c origin=user status=idle name=New session - 2026-10-05T04:22:21.871Z
  -  session_1791200544685_qj5x5xx7s 核=ses_ef5b277b3ffeo941jLrw3fbQzG origin=user status=idle name=New session - 2026-10-05T04:23:35.756Z
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 2 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef41d5ad0ffeUzN4N6YQ8wLBU0 [kernel] null→busy @1791200768302（session.status）
  - ses_ef41d5ad0ffeUzN4N6YQ8wLBU0 [kernel] busy→idle @1791200771225（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=599 p50=599 p99=599 max=599 B
  - message.updated: n=6 min=365 p50=571 p99=642 max=642 B
  - session.next.text.started: n=2 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=4 min=599 p50=663 p99=672 max=672 B
  - session.status: n=5 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 310
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 36
  - [orphan] parent_not_in_nodes: parentId=session_1791200543993_vgxm7migl 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544231_wws83msgd 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200543993_vgxm7migl 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544231_wws83msgd 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544231_wws83msgd 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544260_95xi6pb6o 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544127_813f7gsfz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200543984_s9ci2wqzx 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544127_813f7gsfz 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791200544231_wws83msgd 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 145 条，seq 游标 195，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 57 / 聚合 236（使 seq 洞可解释）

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
