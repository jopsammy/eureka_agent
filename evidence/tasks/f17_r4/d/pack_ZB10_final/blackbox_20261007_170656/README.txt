eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-07T09:06:56.036Z
实例标识: f17（mode=dev，offset=0）
主进程 uptime: 00:04:34
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=b7918e483f5b198280a0c150fc74cf3d

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-07T09:06:56.036Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-07T09:06:55.293Z（reportAge=743ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 50 次，最长 1080ms，p50=215ms p99=1080ms（长任务时长分位口径）
hydration 时刻: 2026-10-07T09:04:43.717Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=2 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T09:06:55.803Z
链位 2 核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-07T09:06:55.803Z
链位 3 桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-07T09:06:55.803Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T09:06:55.803Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T09:06:55.803Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-07T09:06:55.803Z
核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-07T09:06:55.803Z
桥 BRG: IDLE，末次应答 2ms，asOf 2026-10-07T09:06:55.803Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-07T09:06:55.803Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-07T09:06:55.803Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-07T09:04:37.101Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-07T09:04:36.619Z
U1: IDLE，末次活动 2026-10-07T08:12:57.953Z
U2: IDLE，末次活动 2026-10-07T08:58:41.657Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-07T09:06:55.293Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 10 条，采样口径=recent_main_fallback
  - 核=ses_eecf6b74dffeP4hyeRy9a5CeCp 行=session_1791363881080_m1wulocqs Count py files in modules (@explore subagent)/delegation/idle
  - 核=ses_eecf7586fffek4amHrtEvc5eiV 行=session_1791363881090_2n1rpsr5p Count py files in modules (@explore subagent)/delegation/idle
  - 核=ses_eecf81435ffen4F2u7yNeUG9EU 行=session_1791363881100_bww0ks3e6 Count py files in modules (@explore subagent)/delegation/idle
  - 核=ses_eeccefef5ffe8K1QpZMLA0jlti 行=session_1791363881027_bvq5170pg 统计顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eeccfd376ffeYhsCBPlAU0htPC 行=session_1791363881037_8fu7xldgo 统计顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eecd0cbd4ffenXs59DwvHbk9z0 行=session_1791363881047_rkk6rxchw 统计顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eeca534cfffew3KmL5HxLbJKQV 行=session_1791363880954_v1m2ynalg 统计modules顶层py文件数 (@explore subagent)/delegation/idle
  - 核=ses_eeca5e43bffeMu7BAAMbuOWsjO 行=session_1791363880964_rw2o6lls3 统计modules顶层py文件数 (@explore subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 2 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eea62f3c2ffeqKKp4qsPpsNMEl#1 ses=ses_eea62f3c2ffeqKKp4qsPpsNMEl admitted=1791363979941 送模型=1791363979966 差=25ms step=null 首工具=null end=进行中
  - ses_eea62f3c2ffeqKKp4qsPpsNMEl#2 ses=ses_eea62f3c2ffeqKKp4qsPpsNMEl admitted=1791363995214 送模型=1791363995559 差=345ms step=1 首工具=null end=1791363999040(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 23 个，深度不可判（孤儿/环）0 个
  -  session_1791363893587_tvdlnz5bw 核=ses_eea62f3c2ffeqKKp4qsPpsNMEl origin=user status=idle name=未命名
  - # session_1791363881100_bww0ks3e6 核=ses_eecf81435ffen4F2u7yNeUG9EU origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791363881090_2n1rpsr5p 核=ses_eecf7586fffek4amHrtEvc5eiV origin=delegation status=idle name=Count py files in modules (@explore subagent)
  - # session_1791363881080_m1wulocqs 核=ses_eecf6b74dffeP4hyeRy9a5CeCp origin=delegation status=idle name=Count py files in modules (@explore subagent)
  -  session_1791363881068_om4wkeeoa 核=ses_eecf89786ffeMgiGL0UjYa74pD origin=user status=idle name=New session - 2026-10-06T21:03:35.033Z
  -  session_1791363881058_lljmkk8x1 核=ses_eecedc66fffeCEEzTRbEZw0um7 origin=user status=idle name=New session - 2026-10-06T21:15:23.920Z
  - # session_1791363881047_rkk6rxchw 核=ses_eecd0cbd4ffenXs59DwvHbk9z0 origin=delegation status=idle name=统计顶层py文件数 (@explore subagent)
  - # session_1791363881037_8fu7xldgo 核=ses_eeccfd376ffeYhsCBPlAU0htPC origin=delegation status=idle name=统计顶层py文件数 (@explore subagent)
  - # session_1791363881027_bvq5170pg 核=ses_eeccefef5ffe8K1QpZMLA0jlti origin=delegation status=idle name=统计顶层py文件数 (@explore subagent)
  -  session_1791363881018_d5lo5k7ok 核=ses_eecd16a40ffeadqdQoV8SXgbjG origin=user status=idle name=New session - 2026-10-06T21:46:22.527Z
  - # session_1791363881008_6jaaq5iwx 核=ses_eecc91844ffeFjEe7neTUrzkhL origin=delegation status=idle name=统计modules顶层py文件 (@explore subagent)
  - # session_1791363880995_ihtio37sj 核=ses_eecc888faffeKMk3ZSW8SMK0OO origin=delegation status=idle name=统计modules顶层py文件 (@explore subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 4 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eea62f3c2ffeqKKp4qsPpsNMEl [kernel] null→busy @1791363979966（session.status）
  - ses_eea62f3c2ffeqKKp4qsPpsNMEl [kernel] busy→idle @1791363979967（session.status）
  - ses_eea62f3c2ffeqKKp4qsPpsNMEl [kernel] idle→busy @1791363995559（session.status）
  - ses_eea62f3c2ffeqKKp4qsPpsNMEl [kernel] busy→idle @1791363999057（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=2 min=80 p50=80 p99=80 max=80 B
  - integration.updated: n=2 min=83 p50=83 p99=83 max=83 B
  - catalog.updated: n=3 min=79 p50=79 p99=79 max=79 B
  - session.created: n=1 min=612 p50=612 p99=612 max=612 B
  - message.updated: n=7 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=3 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=4 min=612 p50=669 p99=678 max=678 B
  - session.status: n=8 min=141 p50=141 p99=141 max=141 B
事件总数 281
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1790739802504_oy505msi7 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 142 条，seq 游标 193，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 58 / 聚合 198（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: FAILED，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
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
