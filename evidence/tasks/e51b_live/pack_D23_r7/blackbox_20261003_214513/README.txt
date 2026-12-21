eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-03T13:45:13.662Z
主进程 uptime: 00:09:51
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=1001ms，T_path_ok=1500ms，判定时刻 2026-10-03T13:45:13.662Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-03T13:45:13.650Z（reportAge=12ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 1001ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 100 次，最长 401ms，p50=71ms p99=371ms（长任务时长分位口径）
hydration 时刻: 2026-10-03T13:36:44.763Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T13:45:13.290Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-03T13:45:13.290Z
链位 3 桥 BRG: ACTIVE，末次应答 32ms，asOf 2026-10-03T13:45:13.290Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T13:45:13.290Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T13:45:13.290Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-03T13:45:13.290Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-03T13:45:13.290Z
桥 BRG: ACTIVE，末次应答 32ms，asOf 2026-10-03T13:45:13.290Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-03T13:45:13.290Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-03T13:45:13.290Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-03T13:36:03.338Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-03T13:36:02.691Z
U1: IDLE，末次活动 2026-10-03T13:32:49.600Z
U2: IDLE，末次活动 2026-10-03T13:34:27.226Z
U3: IDLE，末次活动 2026-10-03T13:32:49.534Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-03T13:45:13.650Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: null
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 5 条，采样口径=recent_main_fallback
  - 核=ses_efdfe5a0fffeIC1A3u1ewImHbV 行=session_1791035025026_z5pxdj044 统计 modules 目录 py 文件数/delegation/succeeded
  - 核=ses_efdfd841bffdxuPmTAhNfdsYRW 行=session_1791035079776_a6wlgqu4h 统计 modules 目录 py 文件数/delegation/succeeded
  - 核=ses_f042e87aeffedUCh2bIk3BjpBY 行=session_1791034694757_sfxe6j3t7 统计 modules 目录 .py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f0420435affer1NqC1mVjGI3l0 行=session_1791034694731_d9lptctf9 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_f03fa0cfcffey98c91yRrf6XEa 行=session_1791034694703_hf6pedlsm 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 9 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_efe0363f6ffe72pghs4CbAx0lA#2 ses=ses_efe0363f6ffe72pghs4CbAx0lA admitted=1791034715912 送模型=1791034716057 差=145ms step=1 首工具=null end=1791034740918(stop)
  - ses_efe0363f6ffe72pghs4CbAx0lA#3 ses=ses_efe0363f6ffe72pghs4CbAx0lA admitted=1791035021858 送模型=1791035021927 差=69ms step=2 首工具=1791035024698 end=1791035037898(stop)
  - ses_efdfe5a0fffeIC1A3u1ewImHbV#4 ses=ses_efdfe5a0fffeIC1A3u1ewImHbV admitted=1791035025123 送模型=1791035025268 差=145ms step=3 首工具=1791035029811 end=1791035035423(stop)
  - ses_efe0363f6ffe72pghs4CbAx0lA#5 ses=ses_efe0363f6ffe72pghs4CbAx0lA admitted=1791035046417 送模型=1791035046530 差=113ms step=1 首工具=null end=1791035051870(stop)
  - ses_efe0363f6ffe72pghs4CbAx0lA#6 ses=ses_efe0363f6ffe72pghs4CbAx0lA admitted=1791035062917 送模型=1791035063049 差=132ms step=1 首工具=null end=1791035066881(stop)
  - ses_efe0363f6ffe72pghs4CbAx0lA#7 ses=ses_efe0363f6ffe72pghs4CbAx0lA admitted=1791035077829 送模型=1791035077966 差=137ms step=2 首工具=1791035079379 end=1791035093892(stop)
  - ses_efdfd841bffdxuPmTAhNfdsYRW#8 ses=ses_efdfd841bffdxuPmTAhNfdsYRW admitted=1791035079873 送模型=1791035080002 差=129ms step=4 首工具=1791035081265 end=1791035091975(stop)
  - ses_efe0363f6ffe72pghs4CbAx0lA#9 ses=ses_efe0363f6ffe72pghs4CbAx0lA admitted=1791035105835 送模型=1791035105933 差=98ms step=1 首工具=null end=1791035110014(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/718（截断 654），根 37 个，深度不可判（孤儿/环）0 个
  -  session_1791034611244_c2aioxlpd 核=ses_efe0363f6ffe72pghs4CbAx0lA origin=user status=idle name=未命名
  - # session_1791035079776_a6wlgqu4h 核=ses_efdfd841bffdxuPmTAhNfdsYRW origin=delegation status=succeeded name=统计 modules 目录 py 文件数
  - # session_1791035025026_z5pxdj044 核=ses_efdfe5a0fffeIC1A3u1ewImHbV origin=delegation status=succeeded name=统计 modules 目录 py 文件数
  - # session_1791034694833_uacfnu47z 核=ses_f0abef095ffeerAdWM1E64bAAE origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791034694825_68yybc7e7 核=ses_f0abc3b98ffel7TgsdOyWUNRMv origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791034694817_pru1phf8z 核=ses_f09895892ffed04bsQpUD49dqI origin=user status=idle name=状态锚点写入 f14sb4b_health
  - # session_1791034694808_vvioovhii 核=ses_f0982da7bffeIMoh2FOXW5y2XK origin=delegation status=idle name=Count py files in test_reports (@explore subagent)
  - # session_1791034694800_lbr423p7b 核=ses_f09803f06ffeJM87ZMT3EqLjpt origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791034694792_deppd6mzb 核=ses_f097cdecaffeqS8lPxjXP2NtWw origin=delegation status=idle name=嵌套委派测试 (@eureka subagent)
  - # session_1791034694784_pp6wse3mi 核=ses_f0979a161ffeZw3dPOe6mLW72i origin=delegation status=idle name=嵌套委派测试2 (@eureka subagent)
  -  session_1791034694774_x8vuuv44y 核=ses_f043bc01affeRrI8NcutyTGQT3 origin=user status=idle name=分布式一致性模型与共识算法权衡
  -  session_1791034694765_1dyxfd8up 核=ses_f0437dbdcffeBbW1vxS6YNH6ll origin=user status=idle name=分布式一致性模型与共识权衡
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 26 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_efe0363f6ffe72pghs4CbAx0lA [kernel] idle→busy @1791035077966（session.status）
  - ses_efdfd841bffdxuPmTAhNfdsYRW [lifecycle] null→spawned @1791035079773（subagent-start）
  - ses_efdfd841bffdxuPmTAhNfdsYRW [kernel] null→busy @1791035080002（session.status）
  - ses_efdfd841bffdxuPmTAhNfdsYRW [lifecycle] spawned→finished @1791035092127（subagent-finish）
  - ses_efdfd841bffdxuPmTAhNfdsYRW [kernel] busy→idle @1791035092138（session.status）
  - ses_efe0363f6ffe72pghs4CbAx0lA [kernel] busy→idle @1791035094057（session.status）
  - ses_efe0363f6ffe72pghs4CbAx0lA [kernel] idle→busy @1791035105933（session.status）
  - ses_efe0363f6ffe72pghs4CbAx0lA [kernel] busy→idle @1791035110200（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - session.created: n=3 min=612 p50=681 p99=682 max=682 B
  - message.updated: n=82 min=365 p50=571 p99=651 max=651 B
  - session.next.text.started: n=18 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=37 min=612 p50=688 p99=840 max=840 B
  - session.status: n=63 min=141 p50=141 p99=142 max=142 B
  - session.diff: n=25 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 1358
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=2 p50=226ms p95=226ms max=226ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 10
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_efe0363f6ffe72pghs4CbAx0lA 但结构父=session_1791034611244_c2aioxlpd（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_efe0363f6ffe72pghs4CbAx0lA 但结构父=session_1791034611244_c2aioxlpd（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_efe0363f6ffe72pghs4CbAx0lA 但结构父=session_1791034611244_c2aioxlpd（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_efe0363f6ffe72pghs4CbAx0lA 但结构父=session_1791034611244_c2aioxlpd（非父冒充父身份——§5.5 越权信号）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 418，首行 seq 131，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 189 / 聚合 994（使 seq 洞可解释）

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
