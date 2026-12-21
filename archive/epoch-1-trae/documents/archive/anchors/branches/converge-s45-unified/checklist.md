# Checklist — S4.5「统一闭合」（协同 · MVP-1）

> 验证清单。§一 机械化（执行者勾选）；§三 人类闭合审查（仅人类可勾；F13 替代口径下授权代录）。依据：spec §三 步表 + §四 门槛 G1-G6。
> 回归基线（**历史冻结值**，2026-08-31）：modules 820+14sub｜main 936+8skip｜renderer 3089｜integration 12；**当前终值见 spec §八(3)**（modules 874 / main 1131 / renderer 3131 / browser 66）；基线仅作对照起点。
> v3 裁定落盘（2026-09-01）：F-H 吸收 T7 / F-F 并入 T6 / P4 新增 T10.5 / ④-5④-6 硬门槛 / 缝接表 v5 授权（T18）。

## 一、机械化检查点（按 Task 顺序）

### T1（U6 契约冻结 [V]）
- [x] U6 契约升级经 s0601 + GN-004 + 人类批准冻结（2026-09-01；pyi 2.0.0 + CHANGELOG 落盘 public/）
- [x] 存量消费方清单穷尽（U2 B8 等；B8 未接线新发现）（20260901_模块6 文档 §三）
- [x] governance_question 迁移面清单穷尽（含 A8 姊妹通道同迁）（同文档 §四）
- [x] 工作台四要素现状勘察落盘（20260901_模块0_工作台四要素现状勘察.md）

### T2（B1 P0-2/P0-3）
- [x] 先红入库（两注册→两行；4 红锚 + 1 守卫绿）
- [x] 转绿：单行 + cherryId 返回 + UNIQUE 兜底重查（28 passed）
- [x] P0-3 灰度计数在位、行为不变
- [x] main 无损（941/8/0 = 936+5）

### T3（B2 P1）
- [x] 先红入库（两父各自具现；TS spy 2 calls + PY 4 红锚）
- [x] 转绿：仅真父；双侧重放绿（PY 11 + TS F-Q 族 4）
- [x] 生产侧带 sessionID；广播分支关闭（注入键自然关闭+钉子用例）
- [x] 消费侧归属断言（turn :1177-1192 + relay :2269-2283）
- [x] 缺键 fail-closed warn 证据（registerChildSession 0 次）；透传 fail-open 不破
- [x] H2 finish 归属断言覆盖（缺键透传零具现）

### T4（B3 迁移，s0401）
- [x] DB 快照锚点（agents_pre_data0005_20260901_173208.db，MD5 一致）
- [x] UNIQUE 在库（idx_sessions_agent_session_id_uniq）；脚本幂等可重入
- [x] 先重指后删除留痕（4 表 ×3 对 + DELETE）；消息守恒 0→0；removed 残留 0
- [x] 渲染层缓存失效重建（session_merge_0005.json + useSessionMergeMapReconcile + AgentChat）
- [x] 回滚演练成功（ROLLBACK_VERIFY_RESULT=PASS）

### T5（B5 P0-4）
- [x] 两处回退 grep 零残留（两轮零命中）
- [x] 登记失败显式报错通过（3 用例）

### T6（A1 U6→UI 链路）
- [x] 桥接 SSE/bus 投递（F-F = 复用待投队列；留痕 20260901_模块6_U6投递链路.md §2.4）
- [x] 主进程订阅 + 渲染层 store（turn/relay 双接入点；signal_id 去重 + 四桶）
- [x] 链路单测 + 契约测试绿（test_u6 53 passed）

### T7（A2 U6 真升级）
- [x] notify L2/L3 真呈现（toast 桥 + 治理状态条）
- [x] ask_user 阻塞式裁决界面（U6QuestionCard；契约级 9 用例）
- [x] F-H 裁决中心（裁决点 1）：中心+角标+队列；五原则各有测试（slice 10 + 组件 10）
- [x] U6 单测 + 请示交互绿（test_u6 60 passed；renderer-browser 28）

### T8（A3+A4 迁移 + awaiting_human，s0402）
- [x] 生产侧改道 U6 出口（A1/A8 + signal_gateway；grep 零残留）
- [x] 请示卡切 U6 信号流；回传对齐（旧渲染链全删 + 五键寻址 + reply u6.resolve）
- [x] awaiting_human 接通（P2a-d 四时点 + U6SignalPresenter；7+7 测试）
- [x] 旧通道零残留（六项+B8 范围 0 命中；7777 插桩挂 T11）
- [x] s0402 三重闸门证据（frontend_gate_T8_20260901_2118/；modules 867+14sub / main 970+8）

### T9（B4 F-N，s0402）
- [x] 先红（自激 50 次（guard 截断），4/4 行为级红）
- [x] 转绿 ≤2 次/分钟/topic（4/4，双环境）
- [x] P3-1/2/3 落盘（AgentSessionMessages.tsx + EurekaAgentService.ts）
- [x] renderer 3118/0failed 零劣化 + 闸门证据（frontend_gate_T9_20260902_0003/）

### T10（B6 重喂 UX，s0402）
- [x] 阻塞中另开显式标记（Banner 8 + presenter 回归 7 = 15/15；先红后绿）
- [x] 三重闸门证据（renderer 3126〔3118+8〕/ main 970+8skip+1error〔T-13〕/ modules 867+14sub / browser 43；frontend_gate_T10_20260902_0055/）

### T10.5（P4 进程内存态恢复语义，v3 并入）
- [x] relay 注销 API + 测试绿（unregisterByCherryId + handlers 挂点）
- [x] recovery_required 续跑/收口 + 测试绿（3 用例）
- [x] 内存态持久化/显式失效（显式失效 + _PROCESS_STARTED_AT 代际锚）+ 测试绿（4 用例）
- [x] 重启模拟无双拉起/双投递（spawn_total 恒 1 + 旧帧不复活 + 幂等 False）
- [x] 变更文档 + modules/main 无损（874+14sub / 974+8skip+1error；p4_gate_T10.5_20260902_0116/）

### T11（B7 插桩 + 对账）
- [x] `[INST-F-` 零命中（两仓 0；7 处插桩 + 7777 全移除；t11_regression_20260902_0136/00_grep_residual.md）
- [x] 四套件链式精确（modules 874+14sub / main 974+8skip+1error / renderer 3126 / integration 12；t11_regression_20260902_0136/）
- [x] **原子性核验（T2-T10 同批同次重启，未拆分）**——**（2026-10-13 收口批）**：随 T17 替代口径勾收。

### T12（《IDE 集成设计书》冻结 [V]）
- [x] 勘察补强落盘（20260902_模块0_IDE集成设计T12勘察补强.md）
- [x] E1-E7 逐项有决策（选型/签名/验收口径/易翻车点；v1 §二；v2 §三重写）
- [x] E8+ 逐项记录（含「不做」显式决策；v2 19 项：实施 16/不做 2/不适用 1）
- [x] E8+ 活测案同步补入 spec 场④ 与本清单 §三（v2 改写 ④-5/6/8/9/10 + ④-11）
- [x] 12.6 v2 重写（裁决 C1；D2/D3 坍缩、E17/E18/E19 收编；v1 归档）
- [x] [V] 双重闸门（v2+v2.1 CAUTION-PASS；人类批准冻结；O-7 已点明）
- [x] 设计书落盘（v1+v2；冻结基线 = v2）

### T13（工作台形态，按 T12 冻结稿）
- [x] 四要素 UI 在位（IdePanel 折叠同窗 + FileDiff/antd Tree/TerminalOutput/u6Signal；E1 IPC 最小集 + E2 指纹闸门）
- [x] EC-7 四要素同屏冒烟（截图 + 内容相关；browser 6/6；ec7_panel_smoke.png）
- [x] s0402 过闸门（frontend_gate_T13_0414/：main 994=974+20 / renderer 3126 / browser 49；GN-004 CAUTION-PASS + M-1 复绿 20/20×2）

### T14（人机协同交互面，按 T12 冻结稿）
- [x] E3 资源管理器→聊天框（DroppedRef chip + sendMessage）
- [x] E4 行选中→聊天框（六判据 fnv1a32 + 原子提取）
- [x] E5 对话流→IDE 跳转（含缺失降级；三态）
- [x] E6 实时追踪（聚合器 + follow/流式/xterm）
- [x] E7 第五端幂等（baseHash 双闸门 + 对抗 20 用例 + O-3=A saveAllDirty）
- [x] E1/E2 核验（契约 1.0.0 冻结 public/schema/ide_panel/ [V] + 61 断言 + 指纹闸门）
- [x] E8+ 按冻结稿实施（E8/E9/E14/E17/E18/E19 + 载体三项 + O-3/O-7）
- [x] 演示证据 + s0402 全 PASS（**O-4=A：截图 5 张；E3/E4/E8/E9/E14 由 browser 承载；融入 T17**；frontend_gate_T14_20260903/）

> **T14 闭合（2026-09-03）**：GN-004 CAUTION-PASS + O-3/O-4 裁决 + 四套件零损（main 1131+8skip+1error / renderer 3174+21skip / browser 64 / modules 874+14sub / integration 12）；变更文档五份；代码在盘未重启生效。

### T14.5（模块8_IDE协同面，2026-09-03 裁决新增）

**迁移完整性**
- [x] `modules/模块8_IDE协同面/` 含独立 package.json/tsconfig/vite
- [x] 独立 install 成功；monaco-editor / `@xterm/xterm` 在模块8
- [x] 14 组件 + store + refChip + monacoLoader/monacoEditorWorker 迁入
- [x] governanceStatus.ts 词表迁入；types.ts eureka 13 类型迁出
- [x] 构建 dist/ 可用 + worker 冒烟 + react externalize + d.ts
- [x] 前置 grep 实证落 note（13 类型可分性）

**cherry 薄挂点与零残留**
- [x] vite alias → 模块8 dist；Dock `import '@ide-panel'`
- [x] package.json 移除 monaco/xterm，锁文件一致
- [x] grep：renderer（除 Dock）无 idepanel/monaco/governanceStatus 引用
- [x] grep：packages/shared/agents/ 无 eureka 类型投影

**回归无损**
- [x] 模块8 测试在模块8 构建链跑通
- [x] cherry renderer 定向（Dock/编辑器/搜索/终端）可用
- [x] renderer / browser 对账零损（3174+21skip / 64）

**锚点对齐**
- [x] 工程目录拓扑更新
- [x] AGENTS.md 更新
- [x] 本 spec 载体表述修正
- [x] current-note 断面回填

**V7 边界登记**
- [x] 核侧耦合点（EurekaAgentService 直调 / u0 SSE 绑定 / types 投影）登记 V7 范畴
- [x] 「不解耦核侧」理由登记

**GN-004**
- [x] 交付前审查通过（模块8 迁移面）

### T15（视觉区隔）
- [x] 治理块视觉可区分（两 PNG；真实数据密度核验）
- [x] s0402 过闸门（Test1→2→3 全绿（52+5/8 / 3131 / 66）；summary.json 齐）

### T16（S3b 残余）
- [x] ④-c 探针（Geass 写 .anchors/ deny）——09-04 r5 实质 PASS；连带 F1/F2/F3 修复（O-2/O-4：F2 子断言 → T17 场④）
- [x] ④-d 探针（Homura 写 public/ deny）——段一 09-05 活体过；段二 09-06 r4 物理闸门闭合；连带 F4 过、F5 机械过/活体不可判定（O-1）、F6 收口
- [x] 红线七项全未触发（09-06：六项机械化 + 红线6 边界=四探针、零新实体行/零双拉起）
- [ ] F 系列收口（修复+测试完成；活体 F1/F3/F4 过；**残余登记**：F2 子断言 / F5 委派区 / F6 成因（O-1/O-2/O-4）；**2026-10-13：随 f13 案卷与 S4.5 闭合残余维持登记**；原文 → 归档 08 §7）

## 二、阶段门槛汇总（机械化部分全部闭合后才可提请整体活测）

- [ ] G1 U6 唯一人机信号网关（T6/T7/T8 证据 + 旧通道零残留）
- [ ] G2 支线闭合等价 + P4（T2-T5/T9-T10/T10.5 证据 + 原子性核验）
- [ ] G3 S3b 闭合等价（T16 证据）
- [ ] G4 S4 协同验收机械化前置（T13/T15 冒烟 + 截图）
- [ ] G5 IDE/VSCode 集成（T12 设计书冻结 + T13/T14 落地 + 场④ 活测通过）
- [x] G6 回归无损（T11/T18 对账）——**2026-10-13 收口批**：W6 亲跑 + 链式基线。

## 三、人类闭合审查（整体活测四场坐签，spec §四 A）——仅人类可勾

> 逐案按 spec §四 A 的通过判据坐签；每案勾签时须回看该案的「设计对应点 · 易翻车点」列，不得以观感替代判据。
> **F7 合流口径（2026-09-12）**：本四场即 F7 的 **G-7b 联合活测窗口**——F7 验收五条编入场③；场①②④全程兼作全局卡顿探针；T16 残余四观察项清零为前置（仅相对序）。口径源 = f7 spec §七「联合活测合流」+ f7 tasks Task 7b。
> **F13 机械替代口径（2026-09-30，人类批准）**：本四场由 **f13 支线机器活测（通道 B/MDLT）案卷替代承载**——人类 2026-09-30 裁定「**F13 就是对齐 S4.5 的最后一个活测的任务**」；逐案对照表 → [ledger/46_F13对齐S4.5与AGENTS414收口.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md)。**勾签经授权代录**：已达成 `[x]`；部分达成/无证据保持 `[ ]` 并注明差距。**本节原文一律保留不删**（逐案完整证据与过程注原文 → 归档 08 §8）。

### 场① 治理链路场
- [x] 案 ①-1 请示卡 U6 全链路——f13 案号 18/19；三值=已达成；证据 `evidence/B4/case18_ask_question/` + `case19_adjudication/`；代录
- [x] 案 ①-2 awaiting_human 可见（不死寂）+ 裁决后消散——f13 案号 20/36；三值=已达成（出现/消散/计数恰 1；90s 长挂恒在场）；证据 `evidence/B4/case20_threetype/` + `evidence/B5/case36_d_b5_4a_awaiting_hang/`；代录
- [x] 案 ①-3 ④-c/④-d 复核 + GN-004 硬拉起——f13 案号 17/23；三值=已达成（GN-004 prompt 源口径差异登记）；证据 `evidence/B4/case17_4c4d_rerun/` + `case23_gn004_hardspawn/`；代录

### 场② 渲染观感场
- [ ] 案 ②-1 逐字流式 + 列表单行——f13 案号 5/26/27/29；三值=部分达成（逐字流式子判据未绿；单行无单列机判）；证据 `evidence/B3/case5_gn004/` + `evidence/B5/case26_f5_deleg_zone/` + `case29_d_b5_2_nest/`；**保持 `[ ]`**（差距 → ledger/46）
- [x] 案 ②-2 Homura 单次拉起（两轮）+ U1 无重复 + guidance_miss——f13 案号 22/61/67；三值=已达成（guidance_miss 未单列断言）；证据 `evidence/B4/case22_homura_anchors/` + `evidence/B7/case61_x8_longcheckpoints/` + `case67_ledger_burst/`；代录
- [ ] 案 ②-3 重喂显式标记（刷新不丢失）——f13 案号 36；三值=部分达成（banner+不丢失由 T10 8 用例承载）；证据 `evidence/B5/case36_d_b5_4a_awaiting_hang/`；**保持 `[ ]`**
- [x] 案 ②-4 U1/bridge.log 抽查——f13 案号 67 + 各批红线；三值=已达成（缺键/双行/双拉起/seq 全零）；证据 `evidence/B4/_redline/B4_final_redline.json`、`B5/_redline/B5A~C_final_redline.json`、`B6/_redline/B6A~C_final_redline.json`、`B7/closeout_B7_final.json`；代录

### 场③ IDE 实证场
- [ ] 案 ③-1 EC-7 三区同屏有内容且相关——f13 案号 42；三值=部分达成（**diff 恒空 D-B6-D；终端空 D-B6-C**）；证据 `evidence/B6/case42_ec7_workbench/`；**保持 `[ ]`**
- [x] 案 ③-2 四件治理实证截屏级——f13 案号 43；三值=已达成（机械证据替代）；证据 `evidence/B6/case43_four_gov/`；代录
- [x] 案 ③-3 非 chatbot 代偿 + 视觉区隔——f13 案号 44；三值=已达成；证据 `evidence/B6/case44_visual_sep/`；代录

### 场④ 人机协同场
- [x] 案 ④-1 文件拉入对话——f13 案号 38；三值=已达成；证据 `evidence/B6/case38_ref_pull/`；代录
- [x] 案 ④-2 行选中拉入——f13 案号 39；三值=已达成（初红→v2 通过）；证据 `evidence/B6/case39_line_ref/`；代录
- [ ] 案 ④-3 对话流→IDE 跳转 + 缺失降级——f13 案号 40；三值=部分达成（断链降级=**当前不可判定**，单测 E5 承载）；证据 `evidence/B6/case40_chat_jump/`；**保持 `[ ]`**
- [ ] 案 ④-4 coding 实时追踪【v2.1 补强】——f13 案号 41；三值=部分达成（流式 v2 通过 19→93；终端腿未复跑）；证据 `evidence/B6/case41_live_trace/` + `d_b6_fix/case41_v2_stream.json`；**保持 `[ ]`**
- [x] 案 ④-5 门控+重放对抗【硬门槛】——f13 案号 45/52/62；三值=已达成（锁+拒+SHA×3；重放零重复）；证据 `evidence/B6/case45_gate_adversarial/` + `case52_reconnect_replay/` + `evidence/B7/case62_x3_replay_combo/`；代录
- [x] 案 ④-6 重启重建【硬门槛】——f13 案号 46；三值=已达成（六判据；diff 471→473→475）；证据 `evidence/B6/case46_restart_rebuild/`；代录
- [ ] 案 ④-7 E8+ 补全项逐项活测（条件案）——承载 ④-8/9/10/11（f13 案号 36/60/54/46/40）；三值=部分达成；**保持 `[ ]`**
- [x] 案 ④-8 状态条 awaiting + 锁态同现 + 同步消散 + 无第二入口【v2】——f13 案号 36；三值=已达成（消散 1193/328ms）；证据 `evidence/B5/case36_d_b5_4a_awaiting_hang/`；代录
- [x] 案 ④-9 多 root 锁独立【v2】——f13 案号 60；三值=已达成（10/10；长挂 62.7s×3 锁恒）；证据 `evidence/B7/case60_x7_multiroot_lock/`；代录
- [x] 案 ④-10 fail-closed 对抗【v2】——f13 案号 54；三值=已达成（拒写零盘 + 2.0s 解锁）；证据 `evidence/B6/case54_failclosed/`；代录
- [ ] 案 ④-11 注意力带宽案【v2】——f13 案号 46/40；三值=部分达成（无单一整合案）；证据 `evidence/B6/case46_restart_rebuild/` + `case40_chat_jump/contrast_search_jump.json`；**保持 `[ ]`**

### 红线复核
- [ ] spec §〇 红线全未触发——f13 各批红线零触发；三值=部分达成（**「原子批未拆分」无 f13 证据**——属 T11）；证据 `evidence/B4/_redline/` 等 + `evidence/B7/closeout_B7_final.json`；**保持 `[ ]`**

## 四、收口（T18）

- [x] 回归总对账（四套件链式自洽）——**（2026-10-13 收口批）**：modules/integration 亲跑 = `test_reports/s45_t18/**`〔W6〕；main/browser/typecheck 承 F21 收口链 + F20RT 批后复核〔零新增红〕；链式数字与亲跑发现（含 9F/2F 归因）以 W6 报告为准；残余 → current-note 七字段④。
- [x] 缝接表 S4.5 行 + 修订记录落盘（v5，裁决点 5 已授权：三场→四场、G5 扩展口径）；S3a/S3b/支线 spec 终态标记——**（2026-10-13 收口批）**：缝接表 v5 已落盘（本批执行）；三件套终态与 spec 终态标记口径见收口登记档 §2.3。
- [x] F7 锚点闭合吸收（模块9 拓扑终态 + 变更文档状态机 + 缝接表 v5 登记模块9；授权留痕 = v5 修订记录，按裁决点 5 先例）——**（2026-10-13 收口批）**：模块9 终态在位（拓扑 §一 12 模块 / §二 所有权 / 修订 v3）。
- [x] current-note 断面带更新（七字段）；本 spec §八 三段填齐——**（2026-10-13 收口批）**：note 断面带 = 本批执行；§八 (4) 闭合登记已落盘。
- [x] GN-004 T3 通过 + 人类批准 MVP-1——**（2026-10-13 收口批）**：GN-004 T3 = 2026-10-13 收口批交付前审查（合并锚点净化批）；人类批准 MVP-1 = 2026-10-13 指令「S4.5正式全部闭合」（结论/观察项 → 收口登记档 §结果）。
- [x] **S4.5 收敛 task 支线吸收**（`converge-s45-render-alignment`：F16\~F22，含 F22 跨支线协同纪律 Skill〔2026-10-07 立项〕）——**（2026-10-13 收口批）**：F16\~F22 全闭合纳入（**F22 = 2026-10-08 闭合裁决**：暂无法证伪 + 基本行为纪律符合基本意图；传染性未验证·携带 → `HISTORY.md`；状态更正链 10-07→10-08 原文 → 归档 08 §9）（2026-10-13 冷藏收纳：支线三件套+note → `archive/anchors/branches/**`；子 task 台账 = spec §九）。
- **指针（2026-09-30）**：本区与四场坐签相关部分（缝接表 S4.5 行 / spec §八 三段 / current-note）的证据由 f13 机器活测案卷承载（对照表 → [ledger/46](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/ledger/46_F13对齐S4.5与AGENTS414收口.md)）；T18 项按域流程勾收（2026-10-13 已全项勾收，见下）。
- **2026-10-13 S4.5 收口批**：本区全项勾收（残余登记见 current-note 七字段④）。
