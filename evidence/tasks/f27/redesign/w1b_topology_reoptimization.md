# W1-β 波次拓扑重优化（基于 V10.3 冻结样张）

> **性质**：独立策略分析；**未修改生产代码、未修改 `public/`、未修改 `.trae/specs/`、未修改 `current-note.md`**。本文件只落在证据域，供主线程呈人类裁决。
> **日期**：2026-10-23
> **输入基线**：`test_reports/f27/redesign/v10.3-frozen/`（FROZEN / index.html / NOTES / design 补记 / preflight）、`test_reports/f27/redesign/audit/merged_plan.md`、`20261022_模块0_f27集群树视觉交互重构.md` §七~§十二、`current-note.md`、f27/f34/f36 四锚。
> **硬事实**：V10.3 冻结样张 = 关键视觉/交互参考；生产代码未改；W1-β 未闭合。本文件不推翻任何已冻结事实。
> **回写（2026-10-23）**：§1.4 所列旧锚点问题多数已在 GN-004 回修中修复（f34 F4/fallback、current-note、merged_plan 等）；§1.4 保留为**原始分析证据**，不表示当前仍未修。当前实态以 `current-note.md` + f27/f34/f36 活跃锚点为准。

---

## 〇、一句话结论

**推荐拓扑 = 以 V10.3 为唯一视觉/交互基线，把 W1-β 重排为「R0 契约/红基线 → R1 状态真相 → R2∥R3 终止与回合/治理 → R4 视觉集成 → R5 双通道/人类门」；主线程只做调度与人类信号，建立 6 个组级语义层（R0 基线、R1 状态、R2 终止、R3 回合/治理、R4 视觉、R5 证据），R4 先做纯结构拆分再按文件级隔离并行；f34 final 与 f36 W6/W7 并入串行 infra train；任何人类门之前必须先完成锚点重写与双通道全绿。**

> **人类裁决（2026-10-23，最终）**：**H1=A / H2=E / H3=D / H4=A**。  
> H2-E = 人类终止是**一个原子终止帧**：子会话 `cancelled` 与父级可见信号是同一帧的两个投影，不走 `/prompt`、不先记录后投递。  
> H3-D = 不存 `turnKey`；以根用户输入 `originInputId` 为因果原点，回合只是视图投影；root synthetic continuation 继承原点、不新建回合。  
> 本文件 §七 的 H1~H4 选择题表为**裁决前历史分析**；执行以本节裁决为准。

这不是“继续按旧 WP-A~F 修视觉”的方案。旧 f27 锚点中的 F1 图例、F2 点击即跳转、F4 父会话 user 消息、旧 CP2/CP3 闭合口径，**均已被 V10.3 与 `merged_plan` 的事实推翻或降级**；不先改锚点就开工，会把旧判据继续锁进测试。

---

## 一、现状盘点

### 1.1 W1-β 相关支线/工作包真实状态

| 对象 | 状态 | 事实与证据 | 是否可称闭合 | 关键残余/门 |
|---|---|---|---|---|
| **f24-dual-channel-suite** | **条件闭合** | 2026-10-21 W1 终裁：T3 六审警示放行 + SB-A′；CP-f24-0/1/final 已闭合；V-f24-1/2/4 已批准；R-04 入 AGENTS v39 | 否（条件） | B-07b / G2 UI / P5 R3/R5/R9；F24-β 预留 |
| **f27-agent-cluster-tree** | **未闭合；V10.3 重开** | 旧 V4 口径：CP0/CP2/CP3/CP4 有闭合记录；CP1 未闭合；CP-V/CP5/CP6 未闭合。V10.3 冻结后，旧 CP2/CP3 不足以代表 V10.3 | **否** | R0~R5 全部未启动；CP-V GN-004；CP5 人类坐签；CP6 T3 |
| **f30-brand-presentation** | **已闭合** | 2026-10-21 H1 终裁闭合；品牌资产归档 | 是 | 残余 ⑨面外标识 / ⑪ f26 W2 / V1–V3 可选 |
| **f31-architecture-audit** | **审计闭合** | 2026-10-21 人类终裁；M4/P1-C1/D3-A/F4 reload 已验证 | 是（审计口径） | 执行期清理 / D3 agent 行·UI / P1 67 项 / F4 正式替换可选 |
| **f33-cherry-skill-harvest** | **已闭合** | 2026-10-21 H1 批准闭合；G6/D1/D2/D7 残余登记 | 是 | G6 孤儿 24 件 / D1/D2/D7 |
| **f32-guidance-reconciliation** | **已闭合** | 2026-10-18 人类批准；T3 第四次警示放行 | 是 | 仅历史回溯 |
| **f34-subagent-hang-guard** | **未闭合** | CP-f34-0/1 闭合；CP-f34-2 未闭合；CP-f34-3 接口/B6 已闭合；CP-f34-final 未闭合。T1/T8/T2/T3/root auto 机器证据在案 | **否** | root auto 仅 fake provider；T2 stream 连接证据缺口；T3 父 task part 仍 `interrupted/0`（fallback 文本）；人类 final |
| **f36-kernel-independence** | **未闭合** | B2 已实现；W5 真机批有证据；W6 集成/W7 收口未做；未构建、未重启共享核 | **否** | W6/W7；共享核/桥协调窗口 |
| **f35-ux-soundscape** | **仅 B0 设计** | 未进入实现 | 否 | D1–D5 待裁 |
| **F24-β** | **预留未启动** | S5 全部支线闭合后、分发前再冻结 | 否 | 最终基线复跑/再冻结 |
| **W1 主线** | 条件闭合（f24/f31/f30/f33 已裁） | 见 current-note 七字段 | 是（主线口径） | 与 W1-β 不是同一闭合单元 |

### 1.2 f27 工作包/检查点矩阵（旧口径 vs V10.3）

| 项 | 旧口径状态 | V10.3 下是否仍成立 | 说明 |
|---|---|---|---|
| WP-A 数据/布局纯函数 | 已交付 | **部分成立** | 需新增 `originInputId`、governance group、label budget、state grammar 数据 |
| WP-B 树可视组件 | 已交付（等轴测） | **不成立** | V10.3 删除图例/托盘/状态镜/glyph，状态语法、卡片、聚焦、尺度全变 |
| WP-C 入口按钮 + 呼吸态 | 已交付 | **部分成立** | 呼吸 active 保留；图例/阈值 BV 需重定义 |
| WP-D 终止 + 上级留言 | 已交付 | **不成立** | 旧 F4 “父会话 user 消息”与 V10.3 零 user message 冲突；终止 UI 需按 3+1+无理由重做 |
| WP-E 性能路径 | 已交付 | **部分成立** | 旧 F6 只测 build/layout；V10.3 标签求解、跟手、动效、全屏未覆盖 |
| WP-F 双通道证据 | 旧口径机器绿 | **不成立** | F4 旧判据把违规当通过；V10.3 需重跑全链 |
| CP0 契约冻结 | 已闭合 | 是 | 但 C1/C2/C3 需升版到 V10.3 |
| CP1 B1 收口 | 未闭合 | 是（仍未闭合） | 过渡设计遗留；GN-004 T2 未调度 |
| CP2 B2 收口 | 已闭合（2026-10-22） | **降级** | 仅代表旧 V4/等轴测口径；V10.3 需重开 |
| CP3 B3 收口 | 已闭合（2026-10-22） | **降级** | F6 C1-strict 仅覆盖 build/layout + Panel；V10.3 标签/动效未覆盖 |
| CP4 GN-004 T1 | 已闭合 | 是 | 组织审查；不代表 V10.3 实现审查 |
| CP-V 价值判断门 | 未闭合 | **重定义** | V10.3 已无图例；应改为“无图例 + 状态语法 + 标签预算 + 呼吸”四合一 GN-004 + 人类裁决 |
| CP5 人类坐签 | 未闭合 | 是 | 机器门未按 V10.3 重跑前不得坐签 |
| CP6 T3 + 人类终审 | 未闭合 | 是 | 交付前审查 |
| B6 仲裁叠加 | 机器通过 | 部分成立 | 独立追加批；V10.3 节点状态语法需重新映射 |
| F6 C1-strict | 机器通过 | **需重跑** | 只测 build/layout；V10.3 的 label follow/全屏/动效/380 未测 |

### 1.3 f27 内部关键项状态（F1~F6）

| 判据 | 旧证据 | V10.3 下的真实状态 |
|---|---|---|
| F1 整树可视 | 旧 browser + 真机 | **需重写**：V10.3 要求立方体状态语法、无图例、文本计数/筛选；旧 F1 的“图例/几何风造型”已被删除 |
| F2 点进 | 旧点击 → `NAVIGATE_SUBAGENT` | **需拆分**：V10.3 点击 = 聚焦居中 + 开卡；“跳转会话”才是真实 eureka 子会话；禁止把点击直接当导航 |
| F3 终止 | 旧 failed(human_aborted) + 真机 | **H1=A 已裁**：`cancelled` + `cause=human_terminated`；终止预设 3+自定义+无理由；回执 actor/cause/confirmedAt/evidence |
| F4 上级留言 | 旧“父会话 kernel user 消息命中” | **H2=E 已裁**：人类终止 = 原子终止帧；子终态 + 父级 terminal 投影同帧；父会话零 user message、`user_messages_added=0`；旧证据是违规，不是通过 |
| F5 呼吸态 | 旧 active | 基本成立；需与无图例、全屏、标签策略一起重验 |
| F6 跟手 | C1-strict build/layout + Panel | **需扩**：标签实时求解、跟手 ≤2px、全屏 22/24、1100 13/18、380 无溢出、reduced-motion、空闲静止 |

### 1.4 旧锚点与 V10.3 冻结样张的不一致（必须先修锚点）

| 位置 | 旧表述 | V10.3 事实 | 严重度 |
|---|---|---|---|
| f27 `spec.md §四 F1` + `[V]` 段 | “图例/几何风造型（裁决⑱：出多套呈人类选）” | **全部图例/托盘/状态镜/cube glyph 已删除**；只保留纯文字状态计数 + 筛选按钮 | P0（会误导 R4） |
| f27 `spec.md §四 F2` | “点击任一树节点 → 切换到对应 subagent 会话” | 点击 = 聚焦居中 + 开卡；“跳转会话”按钮才打开真实 eureka 子会话 | P0（交互错位） |
| f27 `spec.md §四 F4` | “有留言则上级会话收到该条” | H2=E：留言/说明作为原子终止帧字段随终态投影，不写父 user message、不走 `/prompt` | P0（旧通道作废） |
| f27 `checklist.md §一 F4` / 2026-10-22 行 | “父会话 kernel user 消息命中”= 通过 | 该命中是**违规证据**；新判据 = user diff 0 + delivery=tool_result + parent_interrupted=false | P0（假绿） |
| f27 `checklist.md §一 F3` | “子会话终态 `failed(human_aborted)` 不可逆” | **H1=A 已裁**：新写入 `cancelled` + `cause=human_terminated`；`failed(human_aborted)` 仅历史兼容 | 已消（语义对齐） |
| f27 `topology.md §三 WP-B/C`、`§八 WP-B/WP-C` | 图例/状态托盘/状态镜、图例多套呈选 | V10.3 无图例；状态只由立方体材质/几何/光照/接地影/动效表达 | P0（工作包失效） |
| f27 `tasks.md §一 BV` | “图例/几何风造型 + 呼吸态阈值”双闸门 | 图例已不存在；应改为“无图例 + 状态语法 + 标签预算 + 呼吸” | P0（BV 空转） |
| f27 `note.md §三 3/4` | 图例造型、呼吸阈值待裁 | 图例项应删除/改写；呼吸保留 active | P1 |
| f27 `checklist.md CP2/CP3` | 已闭合 | 仅旧 V4 口径；V10.3 需重开并重跑 | P0（假闭合风险） |
| `v10.3-frozen/design/baseline.md` | 旧 L1/L2/L3 图例/缩略扩补图 | **已从冻结目录剔除**；冻结目录只保留 `design/v10.3-addendum.md`，以 V10.3 NOTES/addendum 为唯一口径 | 已处理 |
| `v10.3-frozen/design/geometry.md` | 旧 G3 体高随状态变化 | **已从冻结目录剔除**；`betaFor()=1` 已写入 addendum，几何体高不随状态/LOD 变 | 已处理 |
| f34 `tasks.md §十一/checklist §五` | “F4 真实留言：父会话 kernel user 消息命中” | 与 V10.3 零 user message 冲突；只能作为历史缺陷证据 | P0（跨支线冲突） |
| f34 `checklist §六` | root auto 已“通过”（fake provider） | fake provider 只是故障注入；真实模型路径未证 | P1（不可冒充） |
| f27 `spec.md §五 输入 6/7` | f29 命名 / 新 IPC | V10.3 新增：真实 session_id 跳转、`originInputId` 来源（H3=D）、governance_type、archive 快照 | P1（输入不全） |

> **结论**：不是“补几张测试”就能开工；V10.3 改变了 F1/F2/F4 的语义和 R4 的工作包边界。**R0 的第一交付物必须是“锚点 + 契约 + 红基线”三者对齐**。

---

## 二、V10.3 冻结样张 → 生产工作分解

### 2.1 从样张能力反推生产能力

V10.3 不是一个“更好看的树”，而是 9 组能力同时成立：

| # | 能力 | 生产落点 | 失败形态 |
|---|---|---|---|
| C1 | 状态真相（出生不完成、finish 证据门、终态可证） | U0 桥 / callbacks / 主进程 / registry | 出生 idle→completed、缺省 finish→DONE |
| C2 | 立方体状态语法（requested/spawning/running/settling/blocked/completed/failed/cancelled/unknown；6 桶） | `clusterIso` / Cube 组件 / CSS token | 桶名与状态名混用、failed 与 completed 同形 |
| C3 | 回合拓扑（当前回合 / 归档 / 回放 / M0/M1/M2） | turn VM / archive VM / 只读快照 | 全生命周期堆树、历史可交互、BFS 静默截断 |
| C4 | 治理聚合（三族 / 深度 / 只读 dock / 主树零治理节点） | governance VM / dock | 治理节点进主树、unknown 归 Homura |
| C5 | 终止语义（3 预设 + 自定义 + 无理由；结构化回执；父线程零 user message） | 主进程动作 / U0 guard / 回执 / UI | prompt 注入、delivery=steer、父 user +1 |
| C6 | 节点卡与跳转（名称/上级/分支/耗时/工具量/最后命令 + 原始任务/汇报两条收纳；真实 session_id） | card / nav | 映射会话、父线程/证据/签名堆料 |
| C7 | 镜头/标签（点击 320ms 聚焦；全屏标签预算；跟手；hover 增量 3 项） | layout / label solver / camera | 每节点常驻标签、190ms 空窗、白框 |
| C8 | 动效/背景/LOD（running 呼吸+弧+粒子；idle 静止；reduced-motion） | SVG/Canvas + CSS | 全树循环、idle 不静止、粒子泄漏 |
| C9 | 信息层（上下栏真实信息、6 桶文本计数、筛选、全屏、380 自适应） | shell / HUD | 零信息文案、固定 380、无全屏 |

### 2.2 新工作包（R0~R5）总表

> 下表是**已裁工作包（H1=A / H2=E / H3=D / H4=A）**，R0 启动时按 `20261023…md §10.5` 的执行台账派发。每个包 = 最小可独立闭合交付单元；写面按现有真实文件给出。旧 WP-A~F 保留为历史，不再作为 V10.3 执行单元。

| WP | 阶段 | 内容 | 写面（文件/模块） | 输入 | 输出 | 依赖 | 验收证据 | 回退点 |
|---|---|---|---|---|---|---|---|---|
| **R0-1 冻结契约** | R0 | 把 V10.3 的字段/锚点/不变量冻结成机判契约；解决“以 NOTES 还是 baseline 为准” | `test_reports/f27/v10_3_contract/**`（新） | V10.3 FROZEN/NOTES/addendum/index.html + `v10.3-frozen-ERRATA.md`（唯一修正口径） | `contract.md` + `fixtures.json` + `dom_anchors.json` | 无 | 契约矩阵覆盖 C1~C9；无“待定” | 删除新目录 |
| **R0-2 红基线** | R0 | 改写旧测试，使 P0-1~P0-13 在当前代码下**必红**；记录 `AssertionError` | `cherry.../src/renderer/src/services/subagent/__tests__/**`、`.../callbacks/__tests__/**`；`modules/模块0_核适配层/test_*.py` 由 f34 owner 写 | R0-1 契约 | RED 日志 + 用例清单 | R0-1 | 每条新/改用例有 RED；无“记录型”用例 | 恢复旧测试文件快照 |
| **R0-3 Schema/裁决包** | R0 | 判定 `originInputId`/atomic termination frame/termination receipt/governance 是否需要 `public/schema` 变更；**H2=E 的 legacy parent-message 端点处置（s0601 删除/废弃）**；H1~H4 已裁（A/E/D/A） | `.trae/documents/` 分析档（只写计划，不写 public） | R0-1 起草（可并行）+ merged_plan §8 | 裁决包 + s0601 前置清单 | R0-1 | 每个新增字段有“真相源/是否 public/迁移路径” | 不裁决则延后 |
| **R1-1 桥出生 latch** | R1 | 出生 idle 不得完成；`_seen_busy` 必须写；finish 需 busy/证据 | `modules/模块0_核适配层/u0_task_subagent_synthesizer.py`、`u0_subagent_state.py`、`test_u0_task_subagent_synthesizer.py` | R0 契约 | 桥侧 no-finish-on-birth | R0 | A1 RED→GREEN；`completed` 前必有 running/busy | 恢复 synthesizer 快照 |
| **R1-2 finish 证据门** | R1 | `undefined/running/词表外` → UNKNOWN；`completed` 仅在先有 running 证据；restored 权威状态必须消费 | `cherry.../renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts`、`subagentState.ts`、对应 `__tests__` | R0 契约 | fail-closed finish 映射 | R0 | A2/A4/A5/A6；无 `'已闭合'→DONE` | 恢复 callbacks/state 快照 |
| **R1-3 主进程缺席→unknown** | R1 | 主进程“不在 busy”不得默认 succeeded；DB-only 行走 unknown/证据；asOf 单调 | `cherry.../main/services/agents/services/EurekaAgentService.ts`（对账段）、`renderer/src/hooks/agents/useRunningDelegatedSessions.ts` | R0 契约 | 主进程 fail-closed | R0 | A3；守卫 null 不再成功 | 恢复主服务快照 |
| **R1-4 状态集成/VM** | R1 | 真 registry + `useDelegatedSessions` + `buildClusterTree` + Panel 集成；0.5s 内不得 completed | `services/subagent/clusterTree.ts`、`ClusterTreeTrigger.tsx`、`ClusterTreeStateIntegration.f27.test.tsx` | R1-1/2/3 | A7 集成证据 | R1-1/2/3 | A7；真实订阅触发 | 回退旧 VM 只读 |
| **R2-1 原子终止帧** | R2 | H2-E：人类终止 = 一个原子事务；子会话 `cancelled` 与父级 terminal 投影同帧；拆除父 user message / delivery=steer；actor/cause/confirmedAt/evidence；幂等 | `modules/模块0_核适配层/f34_eureka_guard.py`、`EurekaAgentService.ts`（动作段，建议抽新模块）、`useClusterTreeActions.ts`、preload | R1 终态模型 + R0 契约 | 无 prompt 注入的终止链 | R1 | A9/B2/B3；prompt calls=0；父 user diff=0 | 回退旧终止链（但不得回退为“通过”） |
| **R2-2 回执/证据** | R2 | `TerminationReceipt` R1~R7；无理由 null；scope/affected；A/B 完成 + C 终止并存 | `public/schema/subagent/*`（若需，s0601）、`clusterTree.ts` 类型、`clusterActionsContract.test.ts` | R2-1 契约 | 回执类型 + 契约测试 | R2-1 / R0-3 | 回执字段齐备；证据 ≥2 | 回执降级为内部类型（不改 public） |
| **R2-3 终止 UI** | R2 | 3 预设 + 自定义 + 无理由；后果预览；无二次确认；回执抽屉；只读禁用 | 新 `TerminationModal.tsx`、`ReceiptDrawer.tsx`、`ClusterTreeNode.tsx`（按 R4-0 拆分后） | R2-2 + R4-0 | V10.3 终止交互 | R2-2 + R4-0 | 预设/自定义/无理由三态；UI 无 user message | 回退行内确认条 |
| **R2-4 f34 final** | R2 | root auto 真实路径（H4=A 窄例外）；T2 stream 连接事件；T3 改走原子终止帧父投影（H2=E，不再 parent prompt）；C-f34-3/final | `f34_eureka_guard.py`、`f34_hang_guard.py`、`test_reports/f34/**` | R2-1/2 + f36 核窗口 | f34 final 证据 | R2-1/2 + F36 | root auto 真实或明确不可判定；T2/T3 证据缺口关闭 | 回退 fake 证据并标不可判定 |
| **R3-1 originInputId + 归档 VM** | R3 | H3-D：不存 `turnKey`；以根用户输入 `originInputId` 为因果原点，后代继承；回合只是视图投影；root synthetic continuation 继承原点；归档存 `originInputId` + 根输入摘要；unassigned 显式 | `SessionService.ts`（返回 created_at）、`useChildSessions.ts`、`clusterTree.ts`、新 `turnArchive.ts`、测试 | R1 稳定状态 + R0 契约 | origin/archive VM | R1 | A10/B5；同原点分组，跨原点 id 交集 0 | 回退全生命周期树 |
| **R3-2 治理聚合 VM** | R3 | `governance_type` 归一；三族；rel/abs 深度；业务/治理分列；主树零治理节点 | `subagentSpec.ts`、`clusterTree.ts`、新 `governanceGroup.ts`、测试 | R1 + R0 契约 | governance group VM | R1 | A11/B6；unknown 不归 Homura | 回退平铺治理节点 |
| **R3-3 截断/孤儿可见** | R3 | BFS 64 显式截断；空 parent 不静默挂根；omitted/unassigned 计数 | `useChildSessions.ts`、`clusterTree.ts`、测试 | R1 | 截断/孤儿可见证据 | R1 | 65+ 行；orphan fail-loud | 回退 64 静默（但标红） |
| **R4-0 组件拆分** | R0/R4 | 纯结构重构：把 `ClusterTreeIso.tsx` / `clusterIso.ts` 拆成独立可写文件；行为零变化 | `ClusterTreeIso.tsx` → `ClusterTreeCanvas.tsx`、`CubeNode.tsx`、`LabelLayer.tsx`、`ClusterTreeCard.tsx`、`ClusterTreeArchive.tsx`、`GovernanceDock.tsx`、`ClusterTreeHud.tsx`；`clusterIso.ts` → geometry/layout/label 三文件 | 现有测试 | 文件级隔离的组件骨架 | R0（可与 R1 并行） | 既有 36/37 browser 测试仍绿；无行为 diff | 恢复单文件快照 |
| **R4-1 立方体状态语法** | R4 | 9 态/6 桶；材质/几何/切口/接地影；无 glyph；`<rect>`=0；`betaFor=1` | `CubeNode.tsx`、`clusterIsoGeometry.ts`、样式 token | R4-0 + V10.3 | 状态语法组件 | R4-0 | A8 + V10.3 锚点；failed≠cancelled≠completed | 回退旧 Cube |
| **R4-2 镜头/布局/全屏/自适应** | R4 | 点击 320ms 聚焦 50%；fit/pan/zoom/相机栈；全屏；380 无溢出 | `ClusterTreeCanvas.tsx`、`clusterIsoLayout.ts`、`ClusterTreePanel/Trigger` | R4-0 + V10.3 | 镜头/布局 | R4-0 | A12/B7；1600/1100/380 | 回退旧 fit |
| **R4-3 标签求解/动效/背景** | R4 | 预算公式、优先级、迟滞、跟手、异常强留；running 呼吸/弧/粒子；idle 静止；reduced | 新 `labelSolver.ts`、`LabelLayer.tsx`、动效样式 | R4-2 接口 + V10.3 | 标签/动效 | R4-2 | V10.3 22/24、13/18、≤2px；R7/R8 | 回退“限量常驻” |
| **R4-4 节点卡/悬浮/跳转** | R4 | 名称/上级/分支/耗时/工具量/最后命令；两条 Markdown 收纳；hover 3 项；真实 session_id | `ClusterTreeCard.tsx`、`ClusterTreeNode.tsx`、nav 接线 | R2-2 + R4-0 | 卡片/跳转 | R2-2 + R4-0 | 卡字段命中；jump 真实 session；无映射 | 回退旧详情卡 |
| **R4-5 归档 M0/M1/M2 + 治理 dock** | R4 | 当前回合钉住卡 / 历史行 / 回合拓扑图；治理 4 字段 + 三族 dock | `ClusterTreeArchive.tsx`、`GovernanceDock.tsx` | R3-1/2 + R4-0 | 归档/治理 UI | R3-1/2 + R4-0 | 缩略图 `[data-node]=0`；治理主树 0 | 回退旧归档/平铺 |
| **R4-6 外壳/HUD/计数/筛选** | R4 | 6 桶文本计数、筛选、全屏、上下栏信息；无图例 | `ClusterTreeHud.tsx`、shell 样式 | R3 + R4-0 | 外壳/HUD | R3 + R4-0 | 无 swatch/glyph；计数守恒 | 回退旧底栏 |
| **R4-7 集成接线** | R4 | Panel/Trigger/Entry 接线；事件订阅；动作透传；renderer-browser 合并批 | `ClusterTreePanel.tsx`、`ClusterTreeTrigger.tsx`、`ClusterTreeIso.tsx`（薄壳） | R4-1~6 | 生产集成 | R4-1~6 | 合并 browser + typecheck + 真机 | 回退 R4-0 前快照 |
| **R5-1 通道 A 回归/审计** | R5 | 全量回归、红先证、过饱和覆盖审计；禁选择性跑 | `test_reports/f27/**` | R1~R4 | 通道 A 证据包 | R4 | 全绿 + 红先证 + 无 known-red 漏 | 证据作废重跑 |
| **R5-2 通道 B MDLT** | R5 | 提示词注入真实 eureka；状态矩阵/终止/归档/治理/视觉；逐环机判 | `test_reports/f27/mdlt/**` | R4 + 真实 dev | 通道 B 证据 | R4 + F36 | 5 场景 + 器械自检 + 红先证 | 判不可判定，不得报绿 |
| **R5-3 对账/证据包** | R5 | cherry↔核↔blackbox 三方对账；K2C=0；证据索引 | `test_reports/f27/**` | R5-1/2 | 证据包 | R5-1/2 | 对账差异逐条归因 | 保留差异为红 |
| **R5-4 人类门包** | R5 | CP-V/CP5/CP6 包；人类只看观感/价值/签收 | `.trae/documents/` + 证据 | R5-3 + GN-004 | 人类裁决包 | R5-3 | 双通道全绿 + GN-004 | 未绿不得送人类 |
| **F36-1 W6 集成** | Infra | 核独立看护集成；端口/lease/attach-only 全链 | `start_dev.py`、`portSpectrum.ts`、`OpenCodeKernelManager.ts`、`模块0` guard/lease | f36 W5 | W6 证据 | 独立 + 协同 | C-f36 | 回退旧端口解析 |
| **F36-2 W7 收口** | Infra | 锚点登记/回归/共享核协调 | f36 四锚 + current-note | F36-1 | W7 收口 | F36-1 | C-f36-4/5 | 不闭合 |

> **注**：R0-2 的红基线不是“跑一次旧测试”，而是**把旧测试中反向锁定缺陷的期望改写为 RED**；F4 的旧“父会话 user 消息命中”必须删除并留旧表述引文。

### 2.3 R0~R4 与 merged_plan 的映射

| merged_plan | 本方案工作包 | 说明 |
|---|---|---|
| R0 冻结点 | R0-1/R0-2/R0-3 | 契约 + 红基线 + schema 裁决 |
| R1 状态真相 | R1-1/R1-2/R1-3/R1-4 | 桥、callbacks、主进程、集成 |
| R2 终止语义 | R2-1/R2-2/R2-3/R2-4 | 动作、回执、UI、f34 final |
| R3 回合/治理 | R3-1/R3-2/R3-3 | turn/archive、governance、截断 |
| R4 视觉/交互 | R4-0~R4-7 | 先拆分，再按文件并行 |
| 贯穿测试 | R5-1/R5-2/R5-3/R5-4 | 双通道 + 人类门 |
| f36 基建 | F36-1/F36-2 | 串行 infra train |

---

## 三、拓扑重优化

### 3.1 依赖图（实线 = 严格依赖；虚线 = 接口/协调依赖）

```mermaid
flowchart TD
  R0["R0 契约冻结 + 红基线"] --> R1["R1 状态真相"]
  R0 --> R40["R4-0 组件纯结构拆分"]
  R0 --> P1["R4-1 立方体语法"]
  R0 --> P2["R4-2 镜头/布局"]
   R0 --> H["H1~H4 已裁 A/E/D/A"]
  H --> R1
  R1 --> R2["R2 终止语义"]
  R1 --> R3["R3 回合/治理"]
  R1 --> R14["R1-4 状态集成"]
  R14 --> R2
  R14 --> R3
  P2 --> P3["R4-3 标签/动效"]
  R2 --> R23["R2-3 终止 UI"]
  R3 --> R45["R4-5 归档/治理 UI"]
  R2 --> R44["R4-4 卡片/跳转"]
  P1 --> I4["R4-7 集成"]
  P3 --> I4
  R23 --> I4
  R44 --> I4
  R45 --> I4
  I4 --> R5["R5 双通道/对账"]
  R5 --> HG["CP-V / CP5 / CP6"]
  F36["F36 W6/W7 infra train"] -.-> R5
  F36 -.-> F34["R2-4 f34 final"]
  R2 --> F34
  F34 --> HG
```

### 3.2 串行 / 并行矩阵

| 关系 | 结论 | 理由 |
|---|---|---|
| R0 → R1/R2/R3/R4 | **必须串行** | 契约、fixture、红基线是全链输入；没有 R0 就没有可复算判据 |
| R1-1 / R1-2 / R1-3 | **可并行（组内）** | 写面分别是 U0 桥 / renderer callbacks / 主进程；共享 R0 事件契约 |
| R1-4 | **R1-1/2/3 后串行** | 需要真实序列集成；否则只是静态夹具 |
| R1 → R2 | **必须串行** | 终止回执建立在“终态必须带证据”之上；否则回执会被假 succeeded 抢先 |
| R1 → R3 | **必须串行** | 回合/治理都读稳定状态；否则统计与归档会被错误状态污染 |
| R2 → R2-3 UI | **串行** | UI 依赖回执/证据契约 |
| R2 ∥ R3 | **可并行（R1 后）** | 终止动作 vs 回合/治理 VM，写面基本不交；共享 `clusterTree.ts` 需按“扩展模块”隔离 |
| R3-1 / R3-2 / R3-3 | **可并行（组内）** | 分别写 `turnArchive.ts` / `governanceGroup.ts` / `useChildSessions`；最后 R3 集成 |
| R4-0 | **R0 后即可做，且必须早做** | 纯结构拆分；先拆文件，后续 R2-3/R4-4/R4-5/R4-6 才能文件级并行 |
| R4-1 / R4-2 | **R0 后可并行（隔离新文件）** | 只依赖 V10.3 视觉契约；不依赖状态真相 |
| R4-3 | **R4-2 接口冻结后** | 标签求解依赖布局/相机坐标 |
| R4-4 / R4-5 / R4-6 | **各自数据 WP 落地后可并行** | 卡片依赖 R2-2；归档/治理依赖 R3；HUD 依赖 R3 统计 |
| R4-7 | **全部 R4 叶 + R2/R3 后串行** | 集成入口只能一个 owner |
| R4 → R5 | **必须串行** | 双通道必须测最终集成物 |
| F36 infra | **串行窗口** | 共享核/桥/端口；必须与所有 MDLT/重启错峰 |
| F34 final | **R2 + F36 后** | 结构化父信号 + 真实核窗口 |

### 3.3 组级语义层 vs 独立叶

> 按 `AGENTS §4.17` / `rules-7 §十一`：≥2 个叶共享下游组级产物或同一装置窗口时，**必须**建组级语义层，由子代理承载；主线程不兼任。

| 组级层 | 由谁承载 | 组内叶 | 组级契约/产物 | 为什么必须是组级 |
|---|---|---|---|---|
| **G0 基线/契约** | 子代理（R0 lead） | R0-1 / R0-2 / R0-3 | 契约矩阵、fixture、RED 基线、H1~H4 裁决映射 | 所有下游共享同一判据；红基线是全波次准入 |
| **G1 状态真相** | 子代理（R1 lead） | R1-1 / R1-2 / R1-3 / R1-4 | 状态来源阶梯、finish 证据门、asOf、A1~A7/B1/B4 | 三个叶共享“终态必须带证据”的组级契约 |
| **G2 终止/守卫** | 子代理（R2 lead） | R2-1 / R2-2 / R2-3 / R2-4 | 终止回执 R1~R7、零 user message、f34 结构化信号 | f27 终止与 f34 final 共享同一动作通道/主进程写面 |
| **G3 回合/治理** | 子代理（R3 lead） | R3-1 / R3-2 / R3-3 | OriginInputId/archive VM、GovernanceGroupVM、截断可见 | 三个叶共享 `clusterTree` VM 扩展和归档快照口径 |
| **G4 视觉系统** | 子代理（R4 lead） | R4-1~R4-7 | V10.3 视觉契约、组件边界、标签预算、集成入口 | 多叶共享组件/样式/相机/装置；必须组级收口 |
| **G5 证据/人类门** | 子代理（R5 lead） | R5-1~R5-4 | 双通道证据包、对账、人类门包 | 共享 MDLT 装置、证据格式、人类裁决材料 |
| **G6 基础设施** | 子代理（F36 lead） | F36-1/F36-2 | 端口/lease/attach-only、共享核窗口 | 共享核/桥是全局装置，必须单点 owner |

**独立叶（不建空壳层）**：

- R3-3（截断/孤儿）可作为 G3 下的独立叶；它只写 `useChildSessions` + 测试，不与其他叶共享组件。
- R2-4 的 F34-D 外部看护可作为 G2 下独立叶；它只写 `f34_hang_guard.py` 与证据。
- R4-1（立方体）是 G4 下独立叶；它只写新 `CubeNode.tsx` + geometry 文件。
- R5-2（MDLT）是 G5 下独立叶；它只写证据域，不写生产。
- **不**为单个 WP 建组级层；R3-3/R4-1/R5-2 均直接挂在对应组 lead 下。

### 3.4 Owner / 并行宽度 / 嵌套深度建议

| 项 | 建议 |
|---|---|
| 主线程 | 只做全局调度、人类信号、闸门裁决；**不写生产代码**、不兼任组 lead |
| 组 lead | G0~G6 各 1 名 `general` 子代理；同一时刻活跃 **2~3 个**（避免组 lead 空转） |
| 叶 | 同一时刻活跃 **4~6 个**；资源门优先于宽度；不设固定数字上限（按 `§4.16`） |
| 嵌套 | 默认 main → group lead → leaf（2 层）；G4 若标签/相机/归档三线并进，可再下沉 1 层；**不写死层数** |
| 推荐第一波宽度 | R0：2~3 叶；R1：3 叶 + R4-0（1 叶）；R2/R3：4~5 叶；R4 集成：2~3 叶；R5：2~3 叶 |
| 装置 | f27 视觉/ MDLT 用 1 个 offset 实例；f34/f36 共享核/桥；禁并存 2 套本支线重栈 |
| 资源门 | spawn 前 `avail ≥ 6144MB`（目标 8192）；单次测试 ≤5min；脚本必须有 deadline；测试装置无窗 |

### 3.5 写面隔离与冲突处理

| 共享写面 | 冲突方 | 处理 |
|---|---|---|
| `EurekaAgentService.ts` | R1-3 状态对账 / R2-1 终止动作 | **R1 期间由 G1 独占**；R2 先把终止逻辑抽到新 `ClusterTerminationService.ts`，只留一个最小注入点；R2 开工前 G1 先收口并做快照 |
| `subagentCallbacks.ts` | R1-2 finish 语义 / R2 回执呈现 | G1 独占；R2 只读消费；若需改回执展示，走 UI 层，不改 callbacks |
| `subagentState.ts` | R1-2 状态机 / R2 动作收据 | G1 独占核心转移；R2 只新增 `applyActionReceipt` 证据函数（新文件），不并行改转移表 |
| `clusterTree.ts` | R1-4 状态 / R3-1 turn / R3-2 governance | **G1 先冻结 C1 基础类型**；G3 以 `turnArchive.ts` / `governanceGroup.ts` 加法扩展；只在 R3 集成时由 G3 lead 做一次小合并 |
| `ClusterTreeIso.tsx` | R2-3 / R4-4 / R4-5 / R4-6 / R4-7 | **R4-0 先拆分**；拆分后每个叶只写自己的新文件；R4-7 独占薄壳 |
| `clusterIso.ts` | R4-1 geometry / R4-2 layout / R4-3 label | R4-0 拆成 `clusterIsoGeometry.ts` / `clusterIsoLayout.ts` / `labelSolver.ts`；各叶只写自己的文件 |
| `f34_eureka_guard.py` / `f34_hang_guard.py` | R2-1 / R2-4 / F34-D | G2 lead 统一分配；F34-D 叶只写 hang guard，不碰 eureka guard 的父通知段 |
| `start_dev.py` / `portSpectrum.ts` / `OpenCodeKernelManager.ts` | F36-1/F36-2 / 任何核重启 | G6 独占；其他组只读；核重启走 infra train + 协同通告 |
| `public/schema/**` | 任何组 | **禁止直接写**；R0-3 判定需要时走 s0601 → Geass → 人类；未批准前用渲染层派生 |
| `模块8_IDE协同面` | 任何人 | **W1-β 不改**；f27 继续在 cherry-v1.9 renderer；若未来迁移，另立 task，不在本波次夹带 |
| `test_reports/f27/**` | R5 / 各组 | 各目录分域：R5 用 `mdlt/` / `evidence/`；各组只写自己的 `wp-*/` 或 `r*/`；共享 harness 由 G5 独占 |

### 3.6 跨支线/infra train

- **F36 W6/W7** 与 **f34 核部署** 共享核/桥/端口，必须作为**串行 infra train**：`F36-1 → 核构建/部署 → F36-2 → F34-2`。
- 任何共享核 4096/桥 8770 重启前，按 `§4.15` 发协同通告并取得 ack；不得单方杀共享面。
- f27 的 MDLT 必须使用本实例 offset；不得连 baseline 9333；共享面重启窗口内暂停 MDLT。
- f36 未完成时，R1/R2/R3 的**单元/契约测试**可继续；**MDLT（B1/B4/B2/B3/B5/B6/B7）必须等 infra train 稳定后再跑**，避免把端口/桥故障误判为产品红。

### 3.7 拓扑自检（准入三问）

| 候选层/叶 | 闭包证据 | 接口证据 | 净收益 | 结论 |
|---|---|---|---|---|
| G1 状态真相 | A1~A7 各自可闭合 | 共享 finish/registry 契约 | 正（三叶共享状态真相，独立验证不可省） | 建组 |
| G2 终止/守卫 | A9/B2/B3 + f34 final | 共享动作/回执通道 | 正（f27 与 f34 同通道，分开会双写） | 建组 |
| G3 回合/治理 | A10/A11/B5/B6 | 共享 VM/归档快照 | 正 | 建组 |
| G4 视觉系统 | A8/A12/A13/B7 | 共享组件/相机/标签/装置 | 正（多叶同文件） | 建组，先拆分 |
| G5 证据/人类门 | 双通道 + 对账 | 共享 MDLT/证据格式 | 正 | 建组 |
| G6 基础设施 | C-f36 | 共享核/端口 | 正 | 建组，串行窗口 |
| 单 WP 再建组 | 无 | 无 | 负（空壳层） | 不建 |

---

## 四、W1-β 波次安排

> 时间 = 工程估算（3~4 个并行 agent、资源门通过的前提下）；不是承诺。人类裁决与外部窗口不计入。

### Phase 0 · 冻结/基线（R0）

| 项 | 内容 |
|---|---|
| 入口 | 人类批准“以 V10.3 为唯一视觉/交互基线，启动 R0” |
| 工作包 | R0-1 契约冻结 / R0-2 红基线 / R0-3 Schema 裁决包 |
| 并行组 | R0-1 与 R0-3 并行；R0-2 在 R0-1 fixture 定稿后启动 |
| Gate | ① 契约矩阵覆盖 C1~C9；② 每条 P0 用例有 RED（期望 `AssertionError`）；③ H1~H4 已裁并写入契约矩阵（A/E/D/A）；④ 无生产代码 diff |
| 人类裁决 | **H1=A / H2=E / H3=D / H4=A 已裁**；R0 只落地契约与红基线，不再重开选项 |
| 装置/资源 | 不启 dev；只跑静态/单测；无需核/桥 |
| 估算 | 0.5~1 工作日 |
| 风险 | 误用已剔除的旧 baseline/geometry → 以 V10.3 NOTES + addendum 为唯一口径；冻结目录不含旧 baseline |
| 退出门 | R0 全绿（H1~H4 已裁）；否则不进 R1 |

### Phase 1 · 状态真相（R1）+ 视觉纯结构准备

| 项 | 内容 |
|---|---|
| 入口 | R0 关闭；H1=A / H2=E / H3=D / H4=A 已裁 |
| 工作包 | R1-1 / R1-2 / R1-3 / R1-4；**并行** R4-0 组件拆分、R4-1 立方体语法、R4-2 镜头布局骨架 |
| 并行组 | G1 三叶并行；G4 的 R4-0 与 R4-1/R4-2 在独立新文件上并行；R1-4 最后串行 |
| Gate | A1~A7 + B1/B4 绿；出生窗口永不 completed；R4-0 既有 browser 测试零行为 diff；R4-1/R4-2 仅组件级单测绿（不接生产 Panel） |
| 人类裁决 | 无（H1~H4 已在 R0 前生效） |
| 装置/资源 | 单元/契约测试为主；B1/B4 MDLT 需 1 个 offset 实例 + 稳定核；≤5min/轮 |
| 估算 | 1.5~2.5 工作日 |
| 风险 | R1 改动导致 f34/f24 旧基线红 → 以 R0 契约测试为准，先修产品再改测试；不得反向锁缺陷 |
| 退出门 | 状态真相双通道绿 + R4-0 结构拆分完成；否则不进 R2/R3 数据层 |

### Phase 2 · 终止 + 回合/治理（R2∥R3）

| 项 | 内容 |
|---|---|
| 入口 | R1 关闭；R4-0 完成；R4-2 接口冻结 |
| 工作包 | R2-1 / R2-2 / R2-4（与 F36 协调）；R3-1 / R3-2 / R3-3；R4-3 标签求解；R4-4/R4-5/R4-6 可开始（按数据就绪） |
| 并行组 | G2 与 G3 并行；G2 内 R2-1→R2-2→R2-4 串行；G3 内 R3-1/R3-2/R3-3 并行、R3 集成串行；R4-3 独立 |
| Gate | A9/B2/B3 绿；父 user diff=0、prompt calls=0；A10/A11/B5/B6 绿；R4-3 标签预算/跟手单测绿 |
| 人类裁决 | 无（H1~H4 已裁；R2/R3 按 A/E/D/A 执行） |
| 装置/资源 | f27 1 个 offset 实例；f34 共享核窗口；f36 infra train 串行；禁止与核重启并行跑 MDLT |
| 估算 | 2~3 工作日 |
| 风险 | R2 与 R3 同时改 `clusterTree` / 主进程 → 用“新模块 + 单点注入”隔离；f34 父通知仍走 prompt → R2-1 先改原子终止帧（H2=E），不得把 fallback 留到 R2-4 |
| 退出门 | 终止/回执/回合/治理数据层绿；F4 旧判据已作废；否则不进 R4 集成 |

### Phase 3 · 视觉集成（R4）

| 项 | 内容 |
|---|---|
| 入口 | R2/R3 数据层绿；R4-1/2/3 组件/算法就绪 |
| 工作包 | R2-3 终止 UI；R4-4 卡片/跳转；R4-5 归档/治理；R4-6 HUD/筛选；R4-7 集成 |
| 并行组 | R2-3 / R4-4 / R4-5 / R4-6 文件级并行；R4-7 最后串行；G4 lead 收口 |
| Gate | A8/A12/A13/B7（按 V10.3 重写）；1600 22/24、1100 13/18、≤2px、380 无溢出、无白框/无 glyph/无图例；真机跳转真实 session |
| 人类裁决 | **CP-V GN-004** 必须先在机器侧完成；不送人类直到 R4 机器绿 |
| 装置/资源 | renderer-browser 分组 BATCH=1；1600/1100/380；1 个 offset 实例；≤5min/组 |
| 估算 | 2~3 工作日 |
| 风险 | 组件拆分不彻底 → 多叶改同一文件；V10.3 样张 mock 字段与生产 VM 不一致 → R0 契约兜底 |
| 退出门 | R4 机器绿 + GN-004 + 真机视觉/交互证据；否则不进 R5 |

### Phase 4 · 双通道/对账（R5）

| 项 | 内容 |
|---|---|
| 入口 | R4 关闭；F36/F34 infra train 稳定 |
| 工作包 | R5-1 通道 A / R5-2 通道 B MDLT / R5-3 对账 / R5-4 人类门包；F36-2；R2-4 final |
| 并行组 | 通道 A 与通道 B 可并行（不同装置），但对账/人类门包串行；F36 收口单独窗口 |
| Gate | 双通道全绿；无选择性跑；K2C=0；f34 C-f34-3/final；红先证/器械自检完整 |
| 人类裁决 | 无（人类门在 Phase 5） |
| 装置/资源 | 真实 dev + offset 实例；共享核/桥稳定；3~4 实例上限；≤5min/轮 |
| 估算 | 1.5~2.5 工作日 |
| 风险 | MDLT 失败被归因为环境 → 先器械自检；共享核重启 → 协同窗口；假绿 → 红先证 |
| 退出门 | 双通道全绿 + 证据包；否则不得进人类门 |

### Phase 5 · 人类门（CP-V / CP5 / CP6 + f34 final）

| 项 | 内容 |
|---|---|
| 入口 | Phase 4 全绿；GN-004 已审；证据包完整 |
| 工作包 | R5-4；人类 CP-V（无图例/状态语法/标签预算/呼吸）、CP5（坐签③ f27+f28）、CP6（T3/交付前）；f34 人类 final；W1-β 闭合裁决 |
| 人类只做 | 观感、体感、价值裁决、最终签收；不重复机器可验项 |
| Gate | 人类批准 + GN-004 + 锚点更新；W1-β 未闭合项显式登记 |
| 估算 | 0.5~1 工作日（人类时间另计） |
| 风险 | 把“机器绿”当“人类批准”；把旧 F1/F2/F4 判据拿给人类 → 先改锚点 |
| 退出门 | CP-V/CP5/CP6/f34 final 全部有结论；未闭合项不得沉默 |

### 4.1 波次总表

| Phase | 主工作 | 可并行组 | Gate | 人类裁决 | 估算 |
|---|---|---|---|---|---|
| P0 | R0 契约/红基线 | R0-1+R0-3；R0-2 后置 | RED 全绿 + H1~H4 映射 | **已裁 A/E/D/A** | 0.5~1d |
| P1 | R1 状态真相 + R4 拆分/原语 | G1 三叶 + R4-0/1/2 | A1~A7、B1/B4；R4-0 零 diff | 无 | 1.5~2.5d |
| P2 | R2 终止 + R3 回合/治理 | G2 ∥ G3；R4-3 | A9/B2/B3、A10/A11/B5/B6 | 无 | 2~3d |
| P3 | R4 视觉集成 | R2-3 / R4-4/5/6；R4-7 串行 | A8/A12/A13/B7；V10.3 视觉 | CP-V GN-004 | 2~3d |
| P4 | R5 双通道/对账 + f36/f34 | 通道 A ∥ B；对账串行 | 双通道全绿；K2C=0 | 无 | 1.5~2.5d |
| P5 | 人类门 | — | 人类批准 + GN-004 | **CP-V/CP5/CP6/f34 final** | 0.5~1d |

> 总计约 **8~13 个工作日**（不含人类等待、共享面协调、外部凭据/模型问题）。若资源门不通过，**减宽度/串行化/缩分片，不得删除语义层**。

---

## 五、锚点调整清单（只列，不执行）

> 原则：先改锚点再改代码；历史表述保留引文，不静默删除；`AGENTS.md` 不动；`public/` 不动（除非 s0601）。

### 5.1 current-note.md

| 位置 | 应写什么 | 说明 |
|---|---|---|
| frontmatter `status` | 追加“V10.3 冻结；W1-β 重开 R0~R5；f27 未闭合；f34/f36 未闭合” | 不再用旧“f27 机器闸门满足”概括 |
| 路由表 f27 行 | “V10.3 为唯一视觉/交互参考；生产 R0~R5 未启动；CP-V/CP5/CP6 未闭合；旧 CP2/CP3 仅 V4 口径” | 指向本文件 + f27 四锚 |
| 路由表 f34 行 | “T1/T8/T2/T3 机器通过（T2/T3 有证据缺口）；root auto 仅 fake；final/人类未闭合” | 不得写“f34 已闭合” |
| 路由表 f36 行 | “B2/W5 有证据；W6/W7 未做；未构建/未重启共享核；未闭合” | 与 f36 四锚一致 |
| 七字段①做到哪里 | 追加 W1-β P0 未启动；R0 首件 = 契约/红基线/裁决包 | 旧历史保留 |
| 七字段④未闭合 | 追加 f27 CP1/CP-V/CP5/CP6；F4 旧判据作废；f34 final；f36 W6/W7；R0~R5 | 这是唯一权威残余清单 |
| 七字段⑥下一步 | 先 R0（H1~H4 已裁）；再 R1；不得先改视觉 | 与 Phase 0 一致 |
| 七字段⑦失败回退点 | 文件级快照（V10.3 只读；R0 前各文件快照）；不冒充 git 回退 | 工作区仍无有效 commit |

### 5.2 f27 `spec.md`

| 位置 | 应写什么 |
|---|---|
| §四 F1 | 删除“图例/几何风造型”；改为“V10.3 立方体状态语法 + 6 桶文本计数 + 筛选；无图例/glyph/状态镜” |
| §四 F2 | 拆成 F2a 点击 = 聚焦 + 开卡；F2b 跳转 = 真实 eureka 子会话 `session_id`；禁止映射会话 |
| §四 F3 | **H1=A**：终止 3 预设 + 自定义 + 无理由；`cancelled` + `cause=human_terminated`；回执 `actor/cause/confirmedAt/evidence` |
| §四 F4 | **H2=E**：人类终止 = 原子终止帧；`note/tags/无理由` 同帧；父 user 差集 0 + `parent_interrupted=false`；禁止 `/prompt`/fallback；不再保留独立留言通道 |
| §四 F5 | 呼吸 active 保留；删除图例相关 BV |
| §四 F6 | 扩为 V10.3：标签预算/跟手/全屏/380/动效/空闲静止 + C1-strict |
| §四 `[V]` 段 | 从“图例造型”改为“无图例 + 状态语法 + 标签预算 + 呼吸”四合一；保留 GN-004 + 人类双闸门 |
| §五 输入 | 加 V10.3 冻结参考；加 `created_at` / `block.messageId` / `governance_type` / 真实 session_id |
| §六 输出 | 加 turn/archive VM、governance VM、label solver、termination receipt、real jump |
| §九 风险 | 加“跳转映射”“归档快照被 live 改写”“标签预算/动效性能” |

### 5.3 f27 `topology.md`

| 位置 | 应写什么 |
|---|---|
| 文首修订记录 | 追加 v5（V10.3 重优化）：旧 WP-A~F 保留为历史基线；新增 R0~R5 工作包图 |
| 新增 §十五（append-only） | R0~R5 依赖图、冲突图、独立集、组级层、写面隔离、infra train |
| §三/§八 旧 WP-B/C | 明确“旧图例/状态托盘/状态镜已被 V10.3 删除；旧 brief 不再作为执行依据” |
| §四 冲突图 | 加 `EurekaAgentService` / `subagentCallbacks` / `clusterTree` / `ClusterTreeIso` / `f34 guard` / `start_dev` 冲突边 |
| §五/§六 | 旧 MIS=4/宽度=3 仅历史；V10.3 新宽度按组级层与资源门，记录实际批次 |
| §十 回退 | 加 V10.3 前快照、R4-0 拆分前快照、R0 契约前快照 |

### 5.4 f27 `tasks.md`

| 位置 | 应写什么 |
|---|---|
| 文首修订记录 | 追加 v11（V10.3 R0~R5 批次与台账） |
| §一 批次 | 新增 P0~P5 波次表；旧 B0~B7 标“历史/V4 口径” |
| §二 台账 | 新 R0~R5 逐次委派行；`actual agent id` 留待回填；禁止填状态描述 |
| 2026-10-22 F4 行 | 保留原文但标“旧判据作废（父 user 命中 = 违规证据）”；新增 F4 新判据 |
| B3-WP-F / F6 行 | 标“V4 口径；V10.3 需重跑”；不得继续称“机器闸门满足” |
| 备注 | 加“V10.3 冻结目录只读；生产实现另开工作区/分支” |

### 5.5 f27 `checklist.md`

| 位置 | 应写什么 |
|---|---|
| §一 F1/F2/F3/F4/F6 | 按 §5.2 同步；F4 旧证据行加删除线/引文并标“作废” |
| §四 CP1 | 保留“未闭合”；注明“过渡设计遗留；GN-004 T2 未调度” |
| §四 CP2/CP3 | 改为“旧 V4 口径已闭合；V10.3 重开，需重跑” |
| §四 CP-V | 重定义为“无图例 + 状态语法 + 标签预算 + 呼吸”；GN-004 未跑 = 未闭合 |
| §四 CP5/CP6 | 保持未闭合 |
| 新增 §八 | V10.3 证据矩阵（R0~R5）+ 红先证/器械自检要求 |
| B6/F6 行 | 保留“机器通过”；加“独立追加批/仅 V4 性能口径”限定 |

### 5.6 f27 `note.md`

| 位置 | 应写什么 |
|---|---|
| 文首修订记录 | 追加 v10（V10.3 重开） |
| §三 未闭合 3/4 | 图例项删除/改写；呼吸保留 active |
| §三 未闭合 10/11/13 | F6 扩围；WP-E 接入；通道 B 重跑 |
| §三 新增 | F4 旧判据作废；R0~R5；f34/f36 联动 |
| §四 接续 | 当前 = R0 契约/红基线（H1~H4 已裁）；不再写“坐签待人类” |
| 审查记录 | 追加 V10.3 冻结登记 + 本分析文件指针 |

### 5.7 f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md`

| 位置 | 应写什么 |
|---|---|
| spec §九 当前进度 | 补“C-f34-3 未全绿；root auto 仅 fake；T2 stream 缺口；T3 结构化父信号缺口；final 未闭合” |
| checklist CP-f34-2 | 保持未闭合；root auto 行标“fake provider 故障注入，不是真实模型” |
| checklist §五 F4 行 | 标“父 user 消息命中 = 旧口径/违规证据；V10.3 要求零 user message” |
| tasks §十一 | T2/T3 证据缺口写清；root auto 真实路径作为 final 前置 |
| topology W6/W7 | W6 部分/W7 已完成登记；W1/W2/W3 已完成；C-f34-3 未全绿 |

### 5.8 f36 四锚

| 位置 | 应写什么 |
|---|---|
| spec/tasks/checklist | W6/W7 未完成；未构建/未重启共享核；不得称 f36 闭合 |
| current-note f36 行 | 与四锚同步；W5 有证据但非收口 |

### 5.9 W1-β 总计划 / 冻结登记

| 位置 | 应写什么 |
|---|---|
| 新增变更档 | `.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md`（现行）记录 R0~R5、H1~H4 裁决（A/E/D/A）、资源/装置、回退 |
| V10.3 冻结登记 | 在 f27 note / current-note 加指针：`v10.3-frozen/FROZEN.md`；**不回写冻结目录** |
| f24/f30/f31/f33/f32 | 不改；只在下游波次引用其基线 |
| `AGENTS.md` | **不动** |
| `public/**` | **不动**；H1~H3 若要求 schema 变更，走 s0601 + Geass + 人类 |

---

## 六、风险与反例（会破坏该拓扑的 12 条）

| # | 风险 | 触发形态 | 后果 | 缓解/检测 |
|---|---|---|---|---|
| 1 | **契约漂移** | V10.3 mock 字段（originInputId、gov group、receipt）被直接当生产字段；旧 baseline/geometry 被照抄 | 双真相源；R4 返工 | R0-1 契约矩阵；V10.3 NOTES/addendum 优先；旧节标 superseded |
| 2 | **双写/文件冲突** | G1 改 `EurekaAgentService`，G2 同时改终止段；R4 多叶改 `ClusterTreeIso` | 合并冲突、行为互相覆盖 | 文件所有权表；R4-0 先拆分；R2 抽新模块；单点注入 |
| 3 | **假绿** | 旧 F4 “父 user 命中”继续当通过；旧 finish 缺省→DONE；只跑 f27 子集 | 把违规/缺陷当闭合 | R0-2 红基线；F4 旧判据作废；全量回归；无选择性跑 |
| 4 | **共享核/桥争用** | f27 MDLT、f34 真机、f36 部署同时重启 4096/8770 | 他路会话面重置；假红 | infra train；协同通告；offset 实例；重启窗口暂停 MDLT |
| 5 | **资源耗尽/呆滞** | 多 subagent + 2 套 dev + playwright + 长循环 | 整机卡死；测试假超时 | 资源门 6144/8192；单实例 2.6GB 预算；≤5min；deadline；无窗 |
| 6 | **人类门被旧判据污染** | 拿旧 F1 图例/F2 点击跳转/F4 留言去问人类 | 人类批准了错误目标 | 先改锚点；CP-V 重定义；人类只看观感/价值 |
| 7 | **跳转映射** | `NAVIGATE_SUBAGENT` 被实现为集群树映射页；目标 session 缺失时造假页 | 违反 V10.3 硬约束 | 只认真实 `session_id`；不可用则禁用 + 说明；`data-nav-current` 真机断言 |
| 8 | **状态回归** | R1 改 finish 门后，f34/f24 旧测试红；有人反向改测试 | 重新锁死缺陷 | R0 契约先冻；红先证；产品修完再改测试；f34 交叉回归 |
| 9 | **治理误分类** | `governance_type` 丢失；unknown 归 Homura；治理节点进主树 | 聚合计数错、相机被抢 | G3 契约测试；origin 唯一；unknown 单独组；主树 `[data-gov-node]=0` |
| 10 | **归档快照被 live 改写** | 归档/回放复用 live registry；live 事件打穿只读 | 历史不可信；回合 id 交集非 0 | 快照 VM；`[data-readonly]`；id 交集断言；live 断流 |
| 11 | **标签/动效性能** | 每节点常驻标签；label solver 无预算/无迟滞；空闲 rAF 常驻 | 全屏失控；C1 红；假死 | R4-3 纯函数 + 预算公式 + 迟滞；idle 静止；reduced-motion |
| 12 | **W1-β 被提前宣称闭合** | CP5/CP-V/CP6/f34 final/f36 W6-W7 任一未闭合却宣布 W1-β 完成 | 交付基线不可信 | 闭合矩阵逐项签字；未闭合项显式登记；人类裁决前不写“已闭合” |

### 6.1 反例：三种“看起来能省事”的错误路径

1. **“先改视觉，状态以后再说”**：V10.3 样张本身是 mock，视觉改完仍然出生即完成；且 R4 会消费错误 VM，返工两次。**否决**。
2. **“保留旧 F4 留言，只把 prompt 改成隐藏”**：只要父会话 user message 差集非 0，就违反 V10.3；隐藏不等于不注入。**否决**。
3. **“把 f27 移到模块8，顺便统一前端”**：跨模块迁移是架构级变更，不在 W1-β；会把视觉修复变成资产搬迁。**本波次否决**，另立 task。

---

## 七、建议决议

### 7.1 推荐（明确单一方案）

**推荐采用本文件 §三/§四 的 R0~R5 组级拓扑；H1~H4 已裁（A/E/D/A），先完成 R0，再启动 R1 生产改动。**

理由：

1. V10.3 已经把“视觉”从旧 WP-B/C 的自由设计变成**冻结契约**；继续用旧工作包会把图例、点击跳转、父留言等已废弃语义带进实现。
2. `merged_plan` 的 R0→R1→R2→R3→R4 顺序是**状态真相优先**的唯一合理顺序；R4 的视觉必须在 R1~R3 的 VM 上消费，否则就是给错误状态换皮。
3. 但 `merged_plan` 没有解决“R4 多叶同文件”的写面冲突；本方案增加 **R4-0 纯结构拆分**，把并行从“人”变成“文件级”，这是 V10.3 规模下必要的拓扑修正。
4. f34 final 与 f27 R2 共享终止/父信号通道，**必须同组**；f36 与核重启共享基础设施，**必须串行窗口**；分开会双写/互阻。
5. 主线程只做调度与人类信号；组级语义层由子代理承载，符合 `§4.17`，也避免上次“主线程直接发 9 叶”的一级事故重演。

### 7.2 需要人类裁决的 4 个点（选择题）

> **已裁（2026-10-23）**：H1=A / H2=E / H3=D / H4=A。以下 A/B/C 表为裁决前分析，保留供对照；执行以本节顶部裁决与本文件顶部裁决块为准。

#### H1 终止状态表示（历史分析；已裁 A）

| 选项 | 内容 | 影响 | 推荐 |
|---|---|---|---|
| **A** | 人类终止 → `cancelled`；回执 `actor=human/cause=human_terminated`；`failed(human_aborted)` 仅保留历史兼容 | 与 V10.3 样张一致；`cancelled` 已在 schema；f34/f27 映射需改 | **✅ 推荐** |
| B | 保持 `failed(human_aborted)`，UI 渲染成 terminated | 少改状态机；但“失败”与“人类终止”语义混淆，V10.3 样张不一致 | 可选 |
| C | 双写 `cancelled` + legacy `failed(human_aborted)` 一个版本 | 迁移平滑；测试/回执复杂，易双源 | 不推荐 |

#### H2 “上级留言”去留/通道（历史分析；已裁 E：原子终止帧）

| 选项 | 内容 | 影响 | 推荐 |
|---|---|---|---|
| **A** | **删除留言入口**；只保留终止理由 `reason_text`；父会话零 user message | 与 V10.3 完全一致；F4 改为结构化回执判据；f34 fallback 需拆 | **✅ 推荐** |
| B | 保留“给上级留言”，但作为父 `task_result` 的结构化字段（renderer hidden），不写 user message | 保留信息通道；需新 schema/契约；实现量中等 | 可选 |
| C | 保留父会话 user message | **违反 V10.3 硬约束**；旧 F4 判据继续假绿 | 否决 |

#### H3 turnKey 来源（历史分析；已裁 D：originInputId）

| 选项 | 内容 | 影响 | 推荐 |
|---|---|---|---|
| **A** | 渲染层派生：`rootSessionId#round_<block.messageId>`；`created_at` 仅辅助；不改 DB/public | 最快；不动 schema；reload 可从消息历史重建；归档需快照 | **✅ 推荐（W1-β 内）** |
| B | DB 持久化 `turn_key`（迁移 + s0601） | 跨重启更稳；但引入 public/schema 变更与迁移，W1-β 变重 | 延后 |
| C | 混合：live 派生 + 归档快照存 `turnKey` | 折中；仍需定义快照契约 | 可选 |

#### H4 root auto-repacing 的 user-message 例外（历史分析；已裁 A）

| 选项 | 内容 | 影响 | 推荐 |
|---|---|---|---|
| **A** | 允许 **root 自身** 的 auto-repacing continuation 走 root user message；禁止任何“子终止→父 user message” | 与 V10.3 “父会话零 user message”不冲突（root 不是父）；f34 root auto 可实现 | **✅ 推荐** |
| B | 所有 user message 一律禁止；root auto 改用 internal/system 通道或关闭 | 最纯；需改核/桥；C-f34-3 root auto 可能延期 | 可选 |
| C | 保持现状 fallback（root 和父都可能收到 prompt） | 违反 V10.3；不推荐 | 否决 |

### 7.3 最终裁决（生效）

| # | 裁决 | 执行口径 |
|---|---|---|
| H1 | **A** | `state=cancelled`；receipt `actor=human`、`cause=human_terminated`；`failed(human_aborted)` 仅历史兼容 |
| H2 | **E（原子终止帧）** | 人类终止 = 一个原子事务；子终态与父级 terminal 投影同帧；`note/tags/无理由` 同帧字段；禁止父 user prompt；不是“先记录后投递” |
| H3 | **D（因果原点）** | 不存 `turnKey`；根用户输入 `originInputId` 为原语；后代继承；UI “回合”只是视图分组；缺失 `derived`/`unassigned` |
| H4 | **A（root 窄例外）** | 只允许 root 自身 continuation 走 user message；synthetic、继承 `originInputId`、不新建回合；禁止子→父 user prompt |

> 以上裁决已写入 R0 契约矩阵输入、f27/f34 四锚与 current-note；R0 gate 不再重复选择题。

---

## 八、证据索引与复算入口

| 证据 | 路径 | 用途 |
|---|---|---|
| V10.3 冻结 | `test_reports/f27/redesign/v10.3-frozen/FROZEN.md` / `index.html` / `NOTES.md` / `evidence/preflight.json` | 视觉/交互唯一参考 |
| V10.3 预闸复算 | `python test_reports/f27/redesign/v10.3-frozen/evidence/preflight_runner.py` | 只读样张；不等于生产验收 |
| 修复路线 | `test_reports/f27/redesign/audit/merged_plan.md` | P0 根因、R0~R4、A/B 用例 |
| 视觉/交互裁决史 | `.trae/documents/20261022_模块0_f27集群树视觉交互重构.md` §七~§十二 | V10.1~V10.3 逐轮修正 |
| f27 锚点 | `.trae/specs/f27-agent-cluster-tree/{spec,topology,tasks,checklist,note}.md` | 旧口径与待改点 |
| f34 锚点 | `.trae/specs/f34-subagent-hang-guard/{spec,topology,tasks,checklist}.md` | final/T2/T3/root auto |
| f36 锚点 | `.trae/specs/f36-kernel-independence/{spec,tasks,checklist}.md` | W6/W7 |
| F6 裁定 | `test_reports/f27/wp-f/F6_DECISION.md` + `bench.json` | C1-strict（仅 build/layout） |
| B6/F4 真机 | `test_reports/f27/b6/REPORT.md` + `test_reports/f34/f34e/b6_live/REPORT.md` | 机器证据；F4 旧口径需重判 |
| W1 现状 | `current-note.md` 七字段 + 路由表 | 唯一权威现状源 |

---

## 九、给主线程的短版执行建议

1. **先不要派 R1 叶**。先派 G0（1 个组 lead + 3 个叶）做 R0-1/R0-2/R0-3，产契约 + 红基线 + H1~H4 裁决映射；R0-2 后置（依 R0-1 fixture）。
2. R0 gate 人类裁完后，再派 G1（3 叶）与 R4-0（1 叶）；**R4-0 必须早做**，否则 R4 多叶会撞 `ClusterTreeIso.tsx`。
3. R1 绿后，G2 与 G3 同时开；G2 内先 R2-1（拆 prompt 注入），再 R2-2/R2-3；R3 内先 R3-1/R3-2/R3-3，最后 R3 集成。
4. R4 集成前，G4 lead 必须先确认“所有叶只写自己的文件”；R4-7 只能一个 owner。
5. R5 之前，F36 infra train 必须收口；f34 final 与 R2 共通道，不另开组。
6. 任何阶段都不得把“旧 CP2/CP3 机器绿”“F4 父 user 命中”“fake provider root auto”当作闭合证据。
7. W1-β 闭合条件 = CP-V + CP5 + CP6 + f34 final + f36 W6/W7 **全部有结论**；任一未闭合，只能写“未闭合”。

---

## 十、未决与边界声明

- 本文件不判断 V10.3 是否“好看”；只判断生产拓扑与判据。
- 本文件不修改任何生产/锚点；H1~H4 已裁，锚点更新由主线程按 §五 执行。
- 本文件不把 V10.3 样张的 mock 字段当作生产契约；字段真相源由 R0-1 决定。
- 本文件不声称 f27/f34/f36/W1-β 已闭合；恰恰相反，**W1-β 未闭合**。
- 本文件不覆盖 `AGENTS.md` / `public/` / `.trae/specs/` / `current-note.md`；这些改动必须在人类裁决后另行执行。
