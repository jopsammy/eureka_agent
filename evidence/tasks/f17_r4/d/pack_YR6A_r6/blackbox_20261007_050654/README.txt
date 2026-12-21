eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T21:06:54.883Z
主进程 uptime: 00:08:05
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=1234ms，T_path_ok=1500ms，判定时刻 2026-10-06T21:06:54.883Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T21:06:53.917Z（reportAge=966ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1234ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 305 次，最长 362ms，p50=114ms p99=343ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T21:01:05.707Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:06:54.424Z
链位 2 核 KRL: ACTIVE，末次应答 21ms，asOf 2026-10-06T21:06:54.424Z
链位 3 桥 BRG: FAILED，末次应答 2ms，asOf 2026-10-06T21:06:54.424Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:06:54.424Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:06:54.424Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:06:54.424Z
核 KRL: ACTIVE，末次应答 21ms，asOf 2026-10-06T21:06:54.424Z
桥 BRG: FAILED，末次应答 2ms，asOf 2026-10-06T21:06:54.424Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:06:54.424Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:06:54.424Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T21:00:59.354Z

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
M8: IDLE，末次活动 2026-10-06T21:06:53.917Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eecf81435ffen4F2u7yNeUG9EU 行=session_1791320648697_4d1w8v2ne Count py files in modules/delegation/succeeded
  - 核=ses_eecf7586fffek4amHrtEvc5eiV 行=session_1791320697074_epd5n8nic Count py files in modules/delegation/succeeded
  - 核=ses_eecf6b74dffeP4hyeRy9a5CeCp 行=session_1791320738380_hudmq29oc Count py files in modules/delegation/succeeded
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791320463439_j51suendz f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791320463447_nidbf579i f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791320463457_2dxu3wkfq f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791320463410_pmozdempy f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 行=session_1791320463417_2d5ofy94l f20w6-bg-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eecf89786ffeMgiGL0UjYa74pD#2 ses=ses_eecf89786ffeMgiGL0UjYa74pD admitted=1791320632468 送模型=1791320632477 差=9ms step=null 首工具=null end=进行中
  - ses_eecf89786ffeMgiGL0UjYa74pD#3 ses=ses_eecf89786ffeMgiGL0UjYa74pD admitted=1791320646777 送模型=1791320646818 差=41ms step=2 首工具=1791320648412 end=1791320668674(stop)
  - ses_eecf81435ffen4F2u7yNeUG9EU#4 ses=ses_eecf81435ffen4F2u7yNeUG9EU admitted=1791320648710 送模型=1791320648721 差=11ms step=3 首工具=1791320649611 end=1791320655214(stop)
  - ses_eecf89786ffeMgiGL0UjYa74pD#5 ses=ses_eecf89786ffeMgiGL0UjYa74pD admitted=1791320694946 送模型=1791320695270 差=324ms step=2 首工具=1791320700343 end=1791320714375(stop)
  - ses_eecf7586fffek4amHrtEvc5eiV#6 ses=ses_eecf7586fffek4amHrtEvc5eiV admitted=1791320700664 送模型=1791320700924 差=260ms step=3 首工具=1791320704349 end=1791320711535(stop)
  - ses_eecf89786ffeMgiGL0UjYa74pD#7 ses=ses_eecf89786ffeMgiGL0UjYa74pD admitted=1791320736255 送模型=1791320736395 差=140ms step=2 首工具=1791320740459 end=1791320760394(stop)
  - ses_eecf6b74dffeP4hyeRy9a5CeCp#8 ses=ses_eecf6b74dffeP4hyeRy9a5CeCp admitted=1791320740785 送模型=1791320741031 差=246ms step=3 首工具=1791320746274 end=1791320757604(stop)
  - ses_eecf89786ffeMgiGL0UjYa74pD#9 ses=ses_eecf89786ffeMgiGL0UjYa74pD admitted=1791320783482 送模型=1791320783850 差=368ms step=1 首工具=null end=1791320798051(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/766（截断 702），根 30 个，深度不可判（孤儿/环）0 个
  -  session_1791320602328_lgmw0xvmx 核=ses_eecf89786ffeMgiGL0UjYa74pD origin=user status=idle name=未命名
  - # session_1791320738380_hudmq29oc 核=ses_eecf6b74dffeP4hyeRy9a5CeCp origin=delegation status=succeeded name=Count py files in modules
  - # session_1791320697074_epd5n8nic 核=ses_eecf7586fffek4amHrtEvc5eiV origin=delegation status=succeeded name=Count py files in modules
  - # session_1791320648697_4d1w8v2ne 核=ses_eecf81435ffen4F2u7yNeUG9EU origin=delegation status=succeeded name=Count py files in modules
  -  session_1791320593272_5a28rs7ia 核= origin=user status=idle name=未命名
  -  session_1791320584196_r82lwzsgs 核= origin=user status=idle name=未命名
  -  session_1791320579156_v2lamf093 核= origin=user status=idle name=未命名
  -  session_1791320492036_j3m4l2eql 核= origin=user status=idle name=未命名
  -  session_1791320482969_vjxqwbqlf 核= origin=user status=idle name=未命名
  -  session_1791320473914_y18yqh42i 核= origin=user status=idle name=未命名
  -  session_1791320468316_ghd9xde4w 核= origin=user status=idle name=未命名
  - # session_1791320463457_2dxu3wkfq 核=ses_eeee6452dffeuczdxqxF7vAORz origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 25 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eecf6b74dffeP4hyeRy9a5CeCp [lifecycle] null→spawned @1791320740506（subagent-start）
  - ses_eecf6b74dffeP4hyeRy9a5CeCp [kernel] null→busy @1791320741031（session.status）
  - ses_eecf6b74dffeP4hyeRy9a5CeCp [lifecycle] spawned→finished @1791320757884（subagent-finish）
  - ses_eecf6b74dffeP4hyeRy9a5CeCp [kernel] busy→idle @1791320757896（session.status）
  - ses_eecf89786ffeMgiGL0UjYa74pD [kernel] busy→idle @1791320760596（session.status）
  - ses_eecf6b74dffeP4hyeRy9a5CeCp [coordinator] running→succeeded @1791320773598（coordinator.diff）
  - ses_eecf89786ffeMgiGL0UjYa74pD [kernel] idle→busy @1791320783850（session.status）
  - ses_eecf89786ffeMgiGL0UjYa74pD [kernel] busy→idle @1791320798254（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=225 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=10 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=5 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=5 min=83 p50=83 p99=83 max=83 B
  - session.created: n=4 min=613 p50=617 p99=618 max=618 B
  - message.updated: n=80 min=365 p50=573 p99=651 max=651 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
事件总数 1382
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=93ms p95=283ms max=283ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791320463052_385ymiwpw 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 649，首行 seq 230，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 363 / 聚合 827（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 504ms
核 KRL: FAILED，就绪耗时 504ms
桥 BRG: FAILED，就绪耗时 504ms
渲 RND: ACTIVE，就绪耗时 504ms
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
