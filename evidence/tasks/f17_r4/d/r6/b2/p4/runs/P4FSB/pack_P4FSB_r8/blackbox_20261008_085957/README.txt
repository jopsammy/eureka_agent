eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-08T00:59:57.332Z
实例标识: P4FSB（mode=dev，offset=0）
主进程 uptime: 00:09:58
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=32390bad94f7dd7c52d184bdbfe8961b idePanel=eb70a5aa9a04d30758c40739e2835c7e

链与链线
--------
链线形态: continuous（PULSE AGE=502ms，T_path_ok=1500ms，判定时刻 2026-10-08T00:59:57.332Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-08T00:59:57.307Z（reportAge=25ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 502ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 45 次，最长 475ms，p50=106ms p99=475ms（长任务时长分位口径）
hydration 时刻: 2026-10-08T00:56:44.173Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=8 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:59:57.322Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-10-08T00:59:57.322Z
链位 3 桥 BRG: ACTIVE，末次应答 1ms，asOf 2026-10-08T00:59:57.322Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:59:57.322Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T00:59:57.322Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:59:57.322Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-10-08T00:59:57.322Z
桥 BRG: ACTIVE，末次应答 1ms，asOf 2026-10-08T00:59:57.322Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-08T00:59:57.322Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-08T00:59:57.322Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 1ms，asOf 2026-10-08T00:56:40.686Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-10-08T00:56:40.030Z
U1: IDLE，末次活动 2026-10-08T00:49:53.979Z
U2: IDLE，末次活动 2026-10-08T00:56:25.010Z
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-08T00:59:57.307Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 6 条，采样口径=recent_main_fallback
  - 核=ses_ee92cacbaffeyCeA7K3uxX6fbv 行=session_1791421002350_xl638thlf 统计 modules 目录 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee91e462cffebnP9Dn2L3cFUMm 行=session_1791421002331_c5yut7h5t 统计 modules 下 py 文件数 (@explore subagent)/delegation/idle
  - 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr 行=session_1791421002312_9jzvlvb1w 执行任务U (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbcad5ffeDK7upFDFe4ZAe8 行=session_1791421002302_ed35wvk35 f20b63-nest-a (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbc922ffeKDdpjZOnH90MqS 行=session_1791421002307_iqrp764j8 f20b63-sleep-b (@eureka subagent)/delegation/idle
  - 核=ses_ee8dbbf4bffeDYnq9kczQ7Gi2o 行=session_1791421002316_osxvg8dn6 GN-004/governance/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 16 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#9 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421090735 送模型=1791421090737 差=2ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#10 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421104163 送模型=1791421104165 差=2ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#11 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421118378 送模型=1791421118379 差=1ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#12 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421132582 送模型=1791421132583 差=1ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#13 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421146843 送模型=1791421146844 差=1ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#14 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421161186 送模型=1791421161188 差=2ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#15 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421175494 送模型=1791421175496 差=2ms step=null 首工具=null end=进行中
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y#16 ses=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y admitted=1791421189681 送模型=1791421189682 差=1ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 19 个，深度不可判（孤儿/环）0 个
  -  session_1791421007429_jseb93bro 核=ses_ee6fb7d40ffeeIlmRAfiXoXK5Y origin=user status=idle name=未命名
  - # session_1791421002350_xl638thlf 核=ses_ee92cacbaffeyCeA7K3uxX6fbv origin=delegation status=idle name=统计 modules 目录 py 文件数 (@explore subagent)
  -  session_1791421002345_xii8uvd29 核=ses_ee92d3411ffegO3SXkXZjPvPsi origin=user status=idle name=New session - 2026-10-07T14:44:35.951Z
  -  session_1791421002340_bhqgjtg8q 核=ses_ee9247c2fffeo37cdccu5Coslq origin=user status=idle name=执行 echo F21FIXF-225359 并返回原始输出
  -  session_1791421002336_i9g97d7bt 核=ses_ee9232ef6ffen75qkeNrvXs4bC origin=user status=idle name=执行 echo 命令并返回原始输出
  - # session_1791421002331_c5yut7h5t 核=ses_ee91e462cffebnP9Dn2L3cFUMm origin=delegation status=idle name=统计 modules 下 py 文件数 (@explore subagent)
  -  session_1791421002326_rdjxfu47f 核=ses_ee91ed72fffezKGpeDjjOjJX8K origin=user status=idle name=分布式系统一致性模型与共识算法讨论
  -  session_1791421002321_9yb4dooj4 核=ses_ee90a4dacffeQdFxdlgqTi3Ilf origin=user status=idle name=执行 echo 命令并原样返回输出
  - # session_1791421002316_osxvg8dn6 核=ses_ee8dbbf4bffeDYnq9kczQ7Gi2o origin=governance status=idle name=GN-004
  - ## session_1791421002312_9jzvlvb1w 核=ses_ee8dbc688ffeCGn7U8vyPY8zXr origin=delegation status=idle name=执行任务U (@eureka subagent)
  - # session_1791421002307_iqrp764j8 核=ses_ee8dbc922ffeKDdpjZOnH90MqS origin=delegation status=idle name=f20b63-sleep-b (@eureka subagent)
  - # session_1791421002302_ed35wvk35 核=ses_ee8dbcad5ffeDK7upFDFe4ZAe8 origin=delegation status=idle name=f20b63-nest-a (@eureka subagent)
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 32 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] idle→busy @1791421146844（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] busy→idle @1791421146845（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] idle→busy @1791421161188（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] busy→idle @1791421161188（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] idle→busy @1791421175496（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] busy→idle @1791421175496（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] idle→busy @1791421189682（session.status）
  - ses_ee6fb7d40ffeeIlmRAfiXoXK5Y [kernel] busy→idle @1791421189682（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=8 min=80 p50=80 p99=80 max=80 B
  - session.created: n=2 min=614 p50=614 p99=614 max=614 B
  - message.updated: n=16 min=365 p50=365 p99=365 max=365 B
  - session.next.text.started: n=16 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=16 min=614 p50=614 p99=614 max=614 B
  - session.status: n=48 min=141 p50=141 p99=141 max=141 B
  - session.error: n=32 min=263 p50=1151 p99=1151 max=1151 B
事件总数 138
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=evaluated(route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791421002035_5r4bf2461 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 257，首行 seq 47，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 32 / 聚合 16（使 seq 洞可解释）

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
