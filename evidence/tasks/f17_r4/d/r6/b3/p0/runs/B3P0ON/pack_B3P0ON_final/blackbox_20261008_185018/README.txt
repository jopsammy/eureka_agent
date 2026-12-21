eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T10:50:18.111Z
实例标识: B3P0ON（mode=dev，offset=0）
主进程 uptime: 00:14:13
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=508ms，T_path_ok=1500ms，判定时刻 2026-10-08T10:50:18.111Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T10:50:17.309Z（reportAge=802ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 508ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 182 次，最长 327ms，p50=117ms p99=184ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T10:41:18.433Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=4 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:50:17.814Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-08T10:50:17.814Z
链位 3 桥 BRG: IDLE，末次应答 31ms，asOf 2026-10-08T10:50:17.814Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:50:17.814Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T10:50:17.814Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:50:17.814Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-08T10:50:17.814Z
桥 BRG: IDLE，末次应答 31ms，asOf 2026-10-08T10:50:17.814Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:50:17.814Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T10:50:17.814Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 91ms，asOf 2026-10-08T10:40:05.317Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T10:40:04.990Z
U1: IDLE，末次活动 2026-10-08T10:33:20.131Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T10:50:17.309Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee893a92cffeDSRGH7602fQtFw 行=session_1791456035156_yqke6cpud Child bash probe (@general subagent)/delegation/idle
  - 核=ses_ee893a548ffeOjpo3HNIAbmKR8 行=session_1791456035120_et1exh4h4 Child bash probe (@general subagent)/delegation/idle
  - 核=ses_ee893a28cffeJtl9YrrZtlw4Pm 行=session_1791456035103_kr5urp19u Child bash test (@general subagent)/delegation/idle
  - 核=ses_ee893b374ffekVCx3czZra35sv 行=session_1791456035054_3f8fowiaz W2-PAR-B delegation (@general subagent)/delegation/idle
  - 核=ses_ee893b132ffeWOjfPepa1oMTKY 行=session_1791456035087_ivgp06bov W2-PAR-C delegation (@general subagent)/delegation/idle
  - 核=ses_ee893b5cbffeQnikFYEvHG0iju 行=session_1791456035136_pqf1vted7 W2-PAR-A delegation (@general subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 3 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee4e42308ffeNrHROjx9LEW5yz#1 ses=ses_ee4e42308ffeNrHROjx9LEW5yz admitted=1791456182582 送模型=1791456182597 差=15ms step=null 首工具=null end=进行中
  - ses_ee4e42308ffeNrHROjx9LEW5yz#2 ses=ses_ee4e42308ffeNrHROjx9LEW5yz admitted=1791456541747 送模型=1791456541767 差=20ms step=null 首工具=null end=进行中
  - ses_ee4e42308ffeNrHROjx9LEW5yz#3 ses=ses_ee4e42308ffeNrHROjx9LEW5yz admitted=1791456560249 送模型=1791456560292 差=43ms step=1 首工具=null end=1791456585901(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/759（截断 695），根 45 个，深度不可判（孤儿/环）0 个
  -  session_1791456090311_yyuebuddd 核=ses_ee4e42308ffeNrHROjx9LEW5yz origin=user status=idle name=未命名
  -  session_1791456540906_g9w4gd3i5 核=ses_ee4df8e96ffeXOvJaMaADCtME1 origin=user status=idle name=运行 Python 打印命令
  -  session_1791456173405_ueb7z84wl 核=ses_ee4e45e55ffeMrEaeOq6rNQsuj origin=user status=idle name=New session - 2026-10-08T10:42:38.122Z
  -  session_1791456173270_uvgk3r57k 核=ses_ee4e45818ffem7dDsCM4rClei9 origin=user status=idle name=New session - 2026-10-08T10:42:39.719Z
  - ## session_1791456035156_yqke6cpud 核=ses_ee893a92cffeDSRGH7602fQtFw origin=delegation status=idle name=Child bash probe (@general subagent)
  - # session_1791456035136_pqf1vted7 核=ses_ee893b5cbffeQnikFYEvHG0iju origin=delegation status=idle name=W2-PAR-A delegation (@general subagent)
  - ## session_1791456035120_et1exh4h4 核=ses_ee893a548ffeOjpo3HNIAbmKR8 origin=delegation status=idle name=Child bash probe (@general subagent)
  - ## session_1791456035103_kr5urp19u 核=ses_ee893a28cffeJtl9YrrZtlw4Pm origin=delegation status=idle name=Child bash test (@general subagent)
  - # session_1791456035087_ivgp06bov 核=ses_ee893b132ffeWOjfPepa1oMTKY origin=delegation status=idle name=W2-PAR-C delegation (@general subagent)
  - # session_1791456035054_3f8fowiaz 核=ses_ee893b374ffekVCx3czZra35sv origin=delegation status=idle name=W2-PAR-B delegation (@general subagent)
  -  session_1791456035023_i2rojqspp 核=ses_ee894adf0ffeopNwONL4Rm3O1s origin=user status=idle name=机械测试指令执行
  -  session_1791456034983_mbmduks6t 核=ses_ee88845ceffeKfw27sSG5pDAQz origin=user status=idle name=运行 Python 打印指定字符串
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 6 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee4e42308ffeNrHROjx9LEW5yz [kernel] null→busy @1791456182597（session.status）
  - ses_ee4e42308ffeNrHROjx9LEW5yz [kernel] busy→idle @1791456182599（session.status）
  - ses_ee4e42308ffeNrHROjx9LEW5yz [kernel] idle→busy @1791456541767（session.status）
  - ses_ee4e42308ffeNrHROjx9LEW5yz [kernel] busy→idle @1791456541768（session.status）
  - ses_ee4e42308ffeNrHROjx9LEW5yz [kernel] idle→busy @1791456560292（session.status）
  - ses_ee4e42308ffeNrHROjx9LEW5yz [kernel] busy→idle @1791456585915（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=3 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=615 p50=615 p99=615 max=615 B
  - message.updated: n=8 min=365 p50=391 p99=645 max=645 B
  - session.next.text.started: n=4 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=5 min=615 p50=615 p99=684 max=684 B
  - session.status: n=11 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=2 min=133 p50=133 p99=133 max=133 B
事件总数 3983
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791456033209_rb5s9b5as 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791456033209_rb5s9b5as 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 162 条，seq 游标 214，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 60 / 聚合 3894（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 836ms
核 KRL: ACTIVE，就绪耗时 836ms
桥 BRG: IDLE，就绪耗时 836ms
渲 RND: ACTIVE，就绪耗时 836ms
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
