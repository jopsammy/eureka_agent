eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T10:42:50.724Z
实例标识: B3P0ON（mode=dev，offset=0）
主进程 uptime: 00:06:45
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-10-08T10:42:50.724Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T10:42:50.271Z（reportAge=453ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 21 次，最长 1212ms，p50=109ms p99=1212ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T10:41:18.433Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:42:50.270Z
链位 2 核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-08T10:42:50.270Z
链位 3 桥 BRG: IDLE，末次应答 5ms，asOf 2026-10-08T10:42:50.270Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:42:50.270Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T10:42:50.270Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:42:50.270Z
核 KRL: ACTIVE，末次应答 3ms，asOf 2026-10-08T10:42:50.270Z
桥 BRG: IDLE，末次应答 5ms，asOf 2026-10-08T10:42:50.270Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T10:42:50.270Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T10:42:50.270Z，启用条件: watcher_host_enabled===true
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
M8: IDLE，末次活动 2026-10-08T10:42:50.271Z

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

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 43 个，深度不可判（孤儿/环）0 个
  -  session_1791456090311_yyuebuddd 核= origin=user status=idle name=未命名
  - ## session_1791456035156_yqke6cpud 核=ses_ee893a92cffeDSRGH7602fQtFw origin=delegation status=idle name=Child bash probe (@general subagent)
  - # session_1791456035136_pqf1vted7 核=ses_ee893b5cbffeQnikFYEvHG0iju origin=delegation status=idle name=W2-PAR-A delegation (@general subagent)
  - ## session_1791456035120_et1exh4h4 核=ses_ee893a548ffeOjpo3HNIAbmKR8 origin=delegation status=idle name=Child bash probe (@general subagent)
  - ## session_1791456035103_kr5urp19u 核=ses_ee893a28cffeJtl9YrrZtlw4Pm origin=delegation status=idle name=Child bash test (@general subagent)
  - # session_1791456035087_ivgp06bov 核=ses_ee893b132ffeWOjfPepa1oMTKY origin=delegation status=idle name=W2-PAR-C delegation (@general subagent)
  - # session_1791456035054_3f8fowiaz 核=ses_ee893b374ffekVCx3czZra35sv origin=delegation status=idle name=W2-PAR-B delegation (@general subagent)
  -  session_1791456035023_i2rojqspp 核=ses_ee894adf0ffeopNwONL4Rm3O1s origin=user status=idle name=机械测试指令执行
  -  session_1791456034983_mbmduks6t 核=ses_ee88845ceffeKfw27sSG5pDAQz origin=user status=idle name=运行 Python 打印指定字符串
  -  session_1791456034934_mezic9uy3 核=ses_ee887477affelHf0tBkz71gsA2 origin=user status=idle name=执行 Python 打印 F21W3R10 命令
  -  session_1791456034911_w7f3htd5w 核=ses_ee8872cd1ffeG5Sk119LMioQpR origin=user status=idle name=运行单条 python 打印命令
  - # session_1791456034859_idk1prtxz 核=ses_ee8864774ffeupnVH01kD7oHTc origin=delegation status=idle name=运行一条 bash 命令 (@general subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
事件总数 1
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 0（须与检出器状态并读——absent ≠ 无异常）

事件尾（EVENT FLOW）
------------------
本包事件 120 条，seq 游标 119，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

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
