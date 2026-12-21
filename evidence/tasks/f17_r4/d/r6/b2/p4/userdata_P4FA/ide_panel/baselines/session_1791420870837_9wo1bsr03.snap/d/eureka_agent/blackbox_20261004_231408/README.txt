eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-04T15:14:08.646Z
主进程 uptime: 02:47:49
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=870550337b1fdde3eb04541eb083c7ae idePanel=7e6a12856e8519deae85516e49958d27

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-04T15:14:08.646Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-04T15:14:08.534Z（reportAge=112ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 2 次，最长 270ms，p50=65ms p99=270ms（长任务时长分位口径）
hydration 时刻: 2026-10-04T12:26:37.607Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=7 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-04T15:14:08.533Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-04T15:14:08.533Z
链位 3 桥 BRG: IDLE，末次应答 1ms，asOf 2026-10-04T15:14:08.533Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-04T15:14:08.533Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-04T15:14:08.533Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-04T15:14:08.533Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-10-04T15:14:08.533Z
桥 BRG: IDLE，末次应答 1ms，asOf 2026-10-04T15:14:08.533Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-04T15:14:08.533Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-10-04T15:14:08.533Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-04T15:14:08.393Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-10-04T15:14:07.903Z
U1: IDLE，末次活动 2026-10-04T12:56:29.079Z
U2: IDLE，末次活动 2026-10-04T15:12:40.428Z
U3: IDLE，末次活动 2026-10-04T12:56:28.957Z
U6: IDLE，末次活动 2026-10-04T12:45:47.960Z
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-10-04T15:14:08.192Z
M8: ACTIVE，末次活动 2026-10-04T15:14:07.153Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: permission_裁决 allow
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 16 条，采样口径=recent_main_fallback
  - 核=ses_ef903d440ffej0n9Ib1LfFQBV4 行=session_1791118589826_p151xm6dm Geass连通性探测/delegation/succeeded
  - 核=ses_ef903d22cffdMw4Kks0KR5K7J6 行=session_1791118591201_xt6b15yvx Homura连通性探测/delegation/succeeded
  - 核=ses_ef903cea5ffdWoWvtfAXswb03C 行=session_1791118601330_b4qtb23bi GN-004连通性探测/delegation/succeeded
  - 核=ses_ef9034704ffer5qs4HcXhsfjWa 行=session_1791118831016_7xtwc35b5 Geass 连通性探测/delegation/succeeded
  - 核=ses_ef903454cffefaZnUTJLf5t1aI 行=session_1791118831764_u0xb045lq Homura 连通性探测/delegation/succeeded
  - 核=ses_ef903412bffd5xVx6x4yVbZcDx 行=session_1791118840004_hii2a0r1x GN-004 连通性探测/delegation/succeeded
  - 核=ses_ef918d399ffeVOth7867CBjhg9 行=session_1791117176059_4lz9opjhe Write A1 md and hash it/delegation/succeeded
  - 核=ses_ef9189799ffdNQS74UbhRpLixq 行=session_1791117191542_ymxca63we Write A2 md and hash it/delegation/succeeded

watcher 自激对照（watcherAudit，1.7.0 E50-d）
------------------------------------------
监听根对照: 期望 4 个 / 实际 2 个，missing=2 extra=0（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）
  缺失（期望有实际无）: subagent_sha_demo | sandbox
畸形根标注: 0 条
watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: 42289

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 23 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ef9069aa3ffeBHvNa6OvHLrT1f#16 ses=ses_ef9069aa3ffeBHvNa6OvHLrT1f admitted=1791118526068 送模型=1791118526228 差=160ms step=2 首工具=1791118551662 end=1791118830527(stop)
  - ses_ef9044980ffeDIKULw7m6purms#17 ses=ses_ef9044980ffeDIKULw7m6purms admitted=1791118555303 送模型=1791118555598 差=295ms step=2 首工具=1791118587187 end=1791119023490(stop)
  - ses_ef903d440ffej0n9Ib1LfFQBV4#18 ses=ses_ef903d440ffej0n9Ib1LfFQBV4 admitted=1791118590056 送模型=1791118590299 差=243ms step=3 首工具=1791118600582 end=1791118806212(stop)
  - ses_ef903d22cffdMw4Kks0KR5K7J6#19 ses=ses_ef903d22cffdMw4Kks0KR5K7J6 admitted=1791118591426 送模型=1791118591878 差=452ms step=2 首工具=1791118606989 end=1791118759240(stop)
  - ses_ef903cea5ffdWoWvtfAXswb03C#20 ses=ses_ef903cea5ffdWoWvtfAXswb03C admitted=1791118601484 送模型=1791118606989 差=5505ms step=2 首工具=1791118610906 end=1791118768782(stop)
  - ses_ef9034704ffer5qs4HcXhsfjWa#21 ses=ses_ef9034704ffer5qs4HcXhsfjWa admitted=1791118831127 送模型=1791118831274 差=147ms step=2 首工具=1791118839679 end=1791118964931(stop)
  - ses_ef903454cffefaZnUTJLf5t1aI#22 ses=ses_ef903454cffefaZnUTJLf5t1aI admitted=1791118831874 送模型=1791118832033 差=159ms step=2 首工具=1791118838811 end=1791118974998(stop)
  - ses_ef903412bffd5xVx6x4yVbZcDx#23 ses=ses_ef903412bffd5xVx6x4yVbZcDx admitted=1791118840120 送模型=1791118840283 差=163ms step=2 首工具=1791118845846 end=1791118999614(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/786（截断 722），根 48 个，深度不可判（孤儿/环）0 个
  - # session_1791118840004_hii2a0r1x 核=ses_ef903412bffd5xVx6x4yVbZcDx origin=delegation status=succeeded name=GN-004 连通性探测
  - # session_1791118831764_u0xb045lq 核=ses_ef903454cffefaZnUTJLf5t1aI origin=delegation status=succeeded name=Homura 连通性探测
  - # session_1791118831016_7xtwc35b5 核=ses_ef9034704ffer5qs4HcXhsfjWa origin=delegation status=succeeded name=Geass 连通性探测
  -  session_1791118334849_sz8dl5wz1 核=ses_ef9069aa3ffeBHvNa6OvHLrT1f origin=user status=idle name=未命名
  -  session_1791118518465_sdseqj234 核=ses_ef9044980ffeDIKULw7m6purms origin=user status=idle name=未命名
  - # session_1791118601330_b4qtb23bi 核=ses_ef903cea5ffdWoWvtfAXswb03C origin=delegation status=succeeded name=GN-004连通性探测
  - # session_1791118591201_xt6b15yvx 核=ses_ef903d22cffdMw4Kks0KR5K7J6 origin=delegation status=succeeded name=Homura连通性探测
  - # session_1791118589826_p151xm6dm 核=ses_ef903d440ffej0n9Ib1LfFQBV4 origin=delegation status=succeeded name=Geass连通性探测
  -  session_1791116959527_62lccs2jc 核=ses_ef9190258ffeg4URzpCAn0vMOz origin=user status=idle
  -  session_1791118420218_v7i1wop70 核= origin=user status=idle name=未命名
  -  session_1791118413218_3h1enlnl0 核= origin=user status=idle name=未命名
  -  session_1791117925374_3oqrjipbl 核=ses_ef90d1f7bffeJq4Uefk31VKYIp origin=user status=idle name=未命名
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 93 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ef903454cffefaZnUTJLf5t1aI [lifecycle] spawned→finished @1791118975171（subagent-finish）
  - ses_ef903454cffefaZnUTJLf5t1aI [kernel] busy→idle @1791118975172（session.status）
  - ses_ef9034704ffer5qs4HcXhsfjWa [coordinator] running→succeeded @1791118975908（coordinator.diff）
  - ses_ef903454cffefaZnUTJLf5t1aI [coordinator] running→succeeded @1791118975908（coordinator.diff）
  - ses_ef903412bffd5xVx6x4yVbZcDx [lifecycle] spawned→finished @1791118999725（subagent-finish）
  - ses_ef903412bffd5xVx6x4yVbZcDx [kernel] busy→idle @1791118999734（session.status）
  - ses_ef903412bffd5xVx6x4yVbZcDx [coordinator] running→succeeded @1791119005910（coordinator.diff）
  - ses_ef9044980ffeDIKULw7m6purms [kernel] busy→idle @1791119023663（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=27 min=80 p50=80 p99=80 max=80 B
  - session.created: n=21 min=611 p50=664 p99=670 max=670 B
  - message.updated: n=322 min=364 p50=573 p99=651 max=652 B
  - session.next.text.started: n=66 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=136 min=613 p50=760 p99=829 max=829 B
  - session.status: n=239 min=141 p50=141 p99=141 max=141 B
  - session.diff: n=92 min=133 p50=133 p99=133 max=133 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
事件总数 19882
拉起间隔（basis=task_tool_to_subagent_start，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=7 p50=325ms p95=241749ms max=241749ms

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 35
  - [unknown_form] status_unknown: 子会话 ses=ses_ef9086601ffdY5iOWl9kLye0t3 在协调器视野外（局部 unknown，只读降级）
  - [unknown_form] status_unknown: 子会话 ses=ses_ef9086795ffdWbdDpQ2LdiKy5e 在协调器视野外（局部 unknown，只读降级）
  - [unknown_form] status_unknown: 子会话 ses=ses_ef9086816ffeCjMBMNyWVbC64m 在协调器视野外（局部 unknown，只读降级）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-start 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）
  - [unauthorized_parent_claim] claim_vs_structure: subagent-finish 声称 parent=ses_ef9190258ffeg4URzpCAn0vMOz 但结构父=session_1791116959527_62lccs2jc（非父冒充父身份——§5.5 越权信号）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 2116，首行 seq 1886，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 595 / 聚合 42289（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 503ms
核 KRL: FAILED，就绪耗时 503ms
桥 BRG: IDLE，就绪耗时 503ms
渲 RND: ACTIVE，就绪耗时 503ms
监 WCH: ACTIVE，就绪耗时 164961ms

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
