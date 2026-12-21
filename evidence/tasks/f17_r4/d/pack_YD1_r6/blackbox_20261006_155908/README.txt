eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T07:59:08.135Z
主进程 uptime: 00:07:30
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=58e400e8b82bd83071d6cf1cd746a55f

链与链线
--------
链线形态: continuous（PULSE AGE=561ms，T_path_ok=1500ms，判定时刻 2026-10-06T07:59:08.135Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T07:59:07.794Z（reportAge=341ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 561ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 281 次，最长 333ms，p50=80ms p99=321ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T07:53:59.374Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:59:07.793Z
链位 2 核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-06T07:59:07.793Z
链位 3 桥 BRG: ACTIVE，末次应答 261ms，asOf 2026-10-06T07:59:07.793Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:59:07.793Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T07:59:07.793Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:59:07.793Z
核 KRL: ACTIVE，末次应答 10ms，asOf 2026-10-06T07:59:07.793Z
桥 BRG: ACTIVE，末次应答 261ms，asOf 2026-10-06T07:59:07.793Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T07:59:07.793Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T07:59:07.793Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T07:53:54.592Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-06T07:53:54.148Z
U1: IDLE，末次活动 2026-10-06T07:53:38.129Z
U2: IDLE，末次活动 2026-10-06T07:53:54.561Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T07:59:07.794Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 1 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 共 1 条（列前 8 条）
  - gn004-eukaryon-r49b-review-20261005-01 awaiting_human age=65032s
委派子会话: 共 8 条，采样口径=recent_main_fallback
  - 核=ses_eefc95cd8ffe1JR2DW6p8T1Ddp 行=session_1791273382353_ykf8sw5tr 统计 modules 顶层 .py 文件数/delegation/succeeded
  - 核=ses_eefc8493dffecIxzsFTEaEuoPs 行=session_1791273451635_v78if57h3 统计 modules 顶层 .py 文件数/delegation/succeeded
  - 核=ses_eefc7ae71ffeL8EyYttB9QLybU 行=session_1791273488878_hyzedfud8 统计 modules 顶层 .py 文件数/delegation/succeeded
  - 核=ses_eefcbea80ffercCEk25rOwyFCW 行=session_1791273214688_x99q3kt8n GN-004/governance/idle
  - 核=ses_ef49fe638ffeLZUBDw3PJjs40b 行=session_1791273121407_7j04j8jx6 f20r1-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_ef359cc47ffeT1fqprUVMi4kOT 行=session_1791273121329_dcatmdn2s 统计模块目录py文件数 (@explore subagent)/delegation/idle
  - 核=ses_ef35ac6aeffeFFbf6tDZo6r394 行=session_1791273121336_i6taq0l01 统计模块目录py文件数 (@explore subagent)/delegation/idle
  - 核=ses_ef35bac3fffeVDqSW7b9kMUBiM 行=session_1791273121344_b8knqnvge 统计模块目录py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 15 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eefca21a2ffeH6d7gHeDwM4VY5#8 ses=ses_eefca21a2ffeH6d7gHeDwM4VY5 admitted=1791273376911 送模型=1791273377237 差=326ms step=2 首工具=1791273382282 end=1791273435799(stop)
  - ses_eefc95cd8ffe1JR2DW6p8T1Ddp#9 ses=ses_eefc95cd8ffe1JR2DW6p8T1Ddp admitted=1791273382800 送模型=1791273383156 差=356ms step=3 首工具=1791273388668 end=1791273431656(stop)
  - ses_eefc8b12dffeixjGhwJyLic06x#10 ses=ses_eefc8b12dffeixjGhwJyLic06x admitted=1791273436755 送模型=1791273436980 差=225ms step=1 首工具=null end=进行中
  - ses_eefca21a2ffeH6d7gHeDwM4VY5#11 ses=ses_eefca21a2ffeH6d7gHeDwM4VY5 admitted=1791273447491 送模型=1791273447808 差=317ms step=2 首工具=1791273451563 end=1791273464173(stop)
  - ses_eefc8493dffecIxzsFTEaEuoPs#12 ses=ses_eefc8493dffecIxzsFTEaEuoPs admitted=1791273451873 送模型=1791273452182 差=309ms step=3 首工具=1791273456726 end=1791273460144(stop)
  - ses_eefca21a2ffeH6d7gHeDwM4VY5#13 ses=ses_eefca21a2ffeH6d7gHeDwM4VY5 admitted=1791273487362 送模型=1791273487648 差=286ms step=2 首工具=1791273488515 end=1791273514254(stop)
  - ses_eefc7ae71ffeL8EyYttB9QLybU#14 ses=ses_eefc7ae71ffeL8EyYttB9QLybU admitted=1791273489214 送模型=1791273489637 差=423ms step=3 首工具=1791273492226 end=1791273510242(stop)
  - ses_eefca21a2ffeH6d7gHeDwM4VY5#15 ses=ses_eefca21a2ffeH6d7gHeDwM4VY5 admitted=1791273534671 送模型=1791273535012 差=341ms step=1 首工具=null end=1791273540284(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 37 个，深度不可判（孤儿/环）0 个
  -  session_1791273243745_umyjprhb4 核=ses_eefca21a2ffeH6d7gHeDwM4VY5 origin=user status=idle name=未命名
  - # session_1791273488878_hyzedfud8 核=ses_eefc7ae71ffeL8EyYttB9QLybU origin=delegation status=succeeded name=统计 modules 顶层 .py 文件数
  - # session_1791273451635_v78if57h3 核=ses_eefc8493dffecIxzsFTEaEuoPs origin=delegation status=succeeded name=统计 modules 顶层 .py 文件数
  -  session_1791273436654_t1wvpgbz5 核=ses_eefc8b12dffeixjGhwJyLic06x origin=user status=idle name=New session - 2026-10-06T07:57:02.546Z
  - # session_1791273382353_ykf8sw5tr 核=ses_eefc95cd8ffe1JR2DW6p8T1Ddp origin=delegation status=succeeded name=统计 modules 顶层 .py 文件数
  - # session_1791273214688_x99q3kt8n 核=ses_eefcbea80ffercCEk25rOwyFCW origin=governance status=idle name=GN-004
  -  session_1791273206490_cugo56em4 核=ses_eefcbfd70ffe0m23hMQ2SmyUlp origin=user status=idle name=New session - 2026-10-06T07:53:26.415Z
  - # session_1791273124761_bnjdyinjo 核=ses_eefcd3cdfffeTSr1EjGdiJaRyW origin=governance status=idle name=GN-004
  - # session_1791273121407_7j04j8jx6 核=ses_ef49fe638ffeLZUBDw3PJjs40b origin=delegation status=idle name=f20r1-fg-c (@eureka subagent)
  -  session_1791273121399_ysw6gduao 核=ses_ef4a0130affeuqrG2Xl5Yh6SvE origin=user status=idle name=F20R1 三步顺序执行与编号输出校验
  -  session_1791273121392_z7i7idih9 核=ses_ef49a744affee3zrwN4BzG76Ee origin=user status=idle name=New session - 2026-10-05T09:29:26.709Z
  -  session_1791273121385_kgicfh58d 核=ses_ef384b739ffeJo1EQJpDHDa6Hy origin=user status=idle name=分布式一致性模型与共识算法讨论
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 38 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eefc7ae71ffeL8EyYttB9QLybU [lifecycle] null→spawned @1791273488877（subagent-start）
  - ses_eefc7ae71ffeL8EyYttB9QLybU [kernel] null→busy @1791273489637（session.status）
  - ses_eefc7ae71ffeL8EyYttB9QLybU [lifecycle] spawned→finished @1791273510558（subagent-finish）
  - ses_eefc7ae71ffeL8EyYttB9QLybU [kernel] busy→idle @1791273510579（session.status）
  - ses_eefca21a2ffeH6d7gHeDwM4VY5 [kernel] busy→idle @1791273514577（session.status）
  - ses_eefc7ae71ffeL8EyYttB9QLybU [coordinator] running→succeeded @1791273525314（coordinator.diff）
  - ses_eefca21a2ffeH6d7gHeDwM4VY5 [kernel] idle→busy @1791273535012（session.status）
  - ses_eefca21a2ffeH6d7gHeDwM4VY5 [kernel] busy→idle @1791273540520（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=9 min=591 p50=613 p99=627 max=627 B
  - message.updated: n=120 min=360 p50=571 p99=1668 max=1669 B
  - session.next.text.started: n=27 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=60 min=612 p50=688 p99=786 max=786 B
  - session.status: n=96 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=36 min=133 p50=133 p99=133 max=133 B
  - session.next.step.started: n=22 min=243 p50=243 p99=243 max=243 B
事件总数 2386
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=3 p50=70ms p95=362ms max=362ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 6
  - [orphan] parent_not_in_nodes: parentId=session_1791273118382_wq2iq7ml5 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791273120910_zn4q7s8to 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791273120879_u50f08emx 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 456，首行 seq 182，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 216 / 聚合 1926（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 510ms
核 KRL: ACTIVE，就绪耗时 510ms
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
