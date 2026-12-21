# f42-tui-surface · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形=`spec.md` / 结构=`topology.md` / 执行=本文件 / 证据=`checklist.md`）。
> **定位**：批次 / [P] 组 / 三值 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批。
> **修订**：v2（2026-11-26）按 GN-004 H1/H5/H7/H8/H11/S4 修正；v2.1（2026-11-26）按 N1/N2/N11 修正（W4 改交付里程碑、P2.3 注册归 F702、recipe 补全）；v2.2（2026-11-26）P1.9 语义修正 + recipe_id 归一；v2.3（2026-11-26）SurfaceMode 改「起源判定」+ P1.9 再校正（GUI 人点=人类起源 root）。

## 〇、状态标记约定

- 三值：`已闭合 / 未闭合 / 当前不可判定`；批次级另用 `未开始 / 进行中 / 阻塞 / 已完成`。
- **点级状态只用三值**；"阻塞"仅用于批次/人类搁置，不混用。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **W1** | 串→B1 | P1.0 → {P1.1,P1.2,P1.5} | P1.0 **预建 mod + 冻结 Cargo/main**；B1 三路文件级隔离 |
| **W2** | B2 | P1.3,P1.6,P1.7 | 依赖 P1.1/P1.2；dev 桥错峰 |
| **W3** | B3 | P1.4,P1.8,P1.9 | P1.8/P1.9 cherry token；P1.4 依赖 P1.1/P1.3 |
| **W4** | — | Phase 1 收口 + G2 | 收口后主线程 G2 |
| **W5** | — | P2.0 | **入口门**：Phase1 收口 + T1∧T2∧T3 + [V2] + C1/C2/C3 |
| **W6** | B4 | P2.1,P2.2,P2.3,P2.5（P2.4 另受 T4 门） | 与 F702 协同；不写 F702 面 |

**分配核对**：W1=1(先)+3 + W2=3 + W3=3 + W5=1 + W6=4（+P2.4 单点）= **16 ✅**（P1.0–P1.9=10；P2.0–P2.5=6；G2 主线程另计，不计入 16）。

## 二、工作包任务清单（逐点勾选）

### W1（Phase 1 基座）
- [x] **P1.0**：Rust 工程骨架 + **预建全部 `mod` + 依赖、冻结 `Cargo.toml`/`main.rs`** + 构建单文件　依赖 —　判据 FC1　回退：删目录　**状态：已闭合（构建/单文件/版本/冻结）**
- [x] **P1.1 [P]**：BridgeClient + SSE + 事件适配器（delta/TX4）　依赖 P1.0　判据 FC1　**状态：动作完成；三值 未闭合（thinking 帧未观测）**
- [x] **P1.2 [P]**：渲染核心（分区/流式/虚拟滚动/CJK；opencode TUI 版本 pin）　依赖 P1.0　判据 FC1　**状态：动作完成；三值 未闭合（manual 追新 UNDECIDABLE）**
- [x] **P1.5 [P]**：后端口（双向、消息类 allowlist、无 decision 类；**落 public/schema 走 s0601 + [V5]**）　依赖 P1.0　判据 FC4　**状态：已闭合（契约落盘 1.0.0 + 跨进程 + 三类拒绝）**

### W2
- [x] **P1.3**：输入/命令（composer/IME/paste、斜杠、档位、权限显示）　依赖 P1.2　判据 FC2（`f42_p13_input`）　**状态：动作完成；三值 未闭合（真机粘贴 UNDECIDABLE / IME BLOCKED(platform)）**
- [x] **P1.6**：retarget　依赖 P1.1　判据 FC5（`f42_p16_retarget`）　**状态：已闭合**
- [x] **P1.7**：只读集群树　依赖 P1.1　判据 FC6　**状态：已闭合（真实父子会话 cluster=2）**

### W3
- [x] **P1.4**：裁决规则（SurfaceMode = **起源判定**；root（终端直起/GUI 人点）可裁 / spawned（命令信号/管道/SSH）摘除）　依赖 P1.1,P1.3 + [V6]　判据 FC3（`f42_p14_decision`）　**状态：动作完成；三值 未闭合（root 真实裁决 BLOCKED：上游无 permission 生产者）**
- [x] **P1.8**：深链（cherry token）　依赖 P1.0+token　判据 FC7　**状态：已闭合（Ctrl-O→rundll32→IDE 跳转）**
- [x] **P1.9**：GUI 一键拉起 TUI（连已有实例；**GUI 人点拉起 = 人类起源 root（TUI 内 question 框可裁）；机器起源实例 = spawned（可见标记 + 裁决关闭）**）　依赖 P1.0+token　判据 FC8（`f42_p19_multi`）　**状态：已闭合（存活≥5s + args 正确 + kill by pid）**

### W4（Phase 1 交付里程碑）
- [ ] Phase 1 交付里程碑：FC1–FC8 证据齐 + 回归（**Phase 2 入口只需 P1.0/P1.4/P1.5，不因 P1.8/P1.9 cherry 阻塞**）　**状态：未闭合（R1–R4 残余，见 checklist §二/§三）**
- [ ] **G2**（主线程）：current-note 七字段　**状态：未开始**

### W5（Phase 2 入口门；gated）
- [ ] **P2.0**：**Phase 1 收口（P1.0/P1.4/P1.5）** + T1∧T2∧T3 + [V2] + C1/C2/C3 绑定记录　判据 FC9　回退：保持 Phase 1 可用态　**状态：当前不可判定（gated）**

### W6（Phase 2 接线；gated）
- [ ] **P2.1**：TargetResolver 接 1-01b　判据 FC9a（`f42_p21`）　**状态：当前不可判定（gated）**
- [ ] **P2.2**：接 3-09 无头 init　判据 FC9b（`f42_p22`）　**状态：当前不可判定（gated）**
- [ ] **P2.3**：`spawn_tui` 库（**F702 面-C 注册由 F702 执行**）　判据 FC9c（`f42_p23`）　**状态：当前不可判定（gated）**
- [ ] **P2.4**：canonical 对齐（**另受 T4 门**）　判据 FC9d（`f42_p24`）　**状态：当前不可判定（gated）**
- [ ] **P2.5**：跨目录审计（A4）+ root 可见　判据 FC9e　**状态：当前不可判定（gated）**

> 勾选至多表示动作完成；闭合须证据。

### 追加批 2（语义复刻，2026-11-27）
- [x] W0 验证基建（VT 网格 + ConPTY 驱动 + 断言库；recipe 登记 6 域，W6 补 crosscut = 7 域）
- [x] B0/B1 P0 可用化（流式/刷新/滚动/右栏/footer/危险键/会话）
- [x] B2 富文本/主题/命令面板/补全（部分）/对话框/启动态
- [x] W1 prompt 40 案 38 PASS / 0 FAIL（+1 BLOCKED(Phase2) PR-057 @补全 / +1 UNDECIDABLE(platform) PR-052 IME）
- [x] W2 stream_sync 28 案 26 PASS / 0 FAIL / 2 BLOCKED(Phase2)
- [x] W3 session_view 37 案 37 PASS / 0 FAIL
- [x] W4 chrome+shell 72 案 71 PASS / 1 BLOCKED(Phase2)（chrome P0 10/16 实测，其余 GAP/Phase2 显式）
- [x] W5 dialog 29 案 25 PASS / 4 BLOCKED(Phase2)
- [x] W6 crosscut 21 案 21 PASS / 0 FAIL
- 三值：**未闭合**（P0 81/98；挡用残余 3：SS-013 / SS-053 / SS-055；Phase 2 门 BLOCKED）
> 注：七域合计 227 案 = 218 PASS / 0 FAIL / 8 BLOCKED(Phase2) / 1 UNDECIDABLE(platform)，数字以 `test_reports/f42/mdlt/FINAL_REPORT.md` 为准。按 FINAL_REPORT 校正本批交接草案两处：① W1 原记「38 PASS / 0 FAIL」漏列 1 BLOCKED + 1 UNDECIDABLE；② W4 chrome P0 原记 9/16 为 W6 修 CH-024 前值，FINAL 为 10/16。

### 追加批 3（接线 + 全量 MDLT，2026-11-27）
- [x] W7 接线：桥 add-only `GET /api/session`（会话列表合并）、TUI 历史水合、question_card 真链路（`governance/submit` → SSE → 回执）、@ 补全（本地扫描）、静态 models/agents 表、IME 拆两条（机测可判子集 + 组合态人类试用）。
- [x] W8 全量 MDLT：251 案 → **249 PASS / 0 FAIL / 0 BLOCKED / 2 UNDECIDABLE(platform IME)**；2 例 raw FAIL 经隔离各 2 轮重跑全 PASS（FLAKY_TRANSIENT）；空帧 0 / 零断言 0。
- [x] 账本修复：`submission_events.jsonl` 重复 sequence 致桥启动崩 → 备份 + 删被取代行（L4279）+ tolerant 折叠（终态优先 / 末次写入 + 独立修复日志 + fail-soft + `/healthz.governance`）。
- [x] 判据退场：264 → 251（permission 面 / Phase 2 前提被现实取代者退场；信息类 toast 移除后 12 条改写）。
- 三值：**未闭合**（permission 语义按人类裁决切除属产品语义变更；单元待人类试用与 Phase 2 入口门；249/251 ≠ 单元闭合）。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| **B1（P1.1,P1.2,P1.5）** | P1.0 **预建全部 mod 声明 + 依赖并冻结 `Cargo.toml`/`main.rs`** 后，三路只写 `src/{bridge,ui,surface}` 各自文件 → 文件不相交成立（否则 Cargo/main 为隐藏串行边） |
| **B2（P1.3,P1.6,P1.7）** | 文件不相交；依赖满足；dev 桥错峰 |
| **B3（P1.4,P1.8,P1.9）** | 文件不相交；cherry token 独立 |
| **B4（P2.1,P2.2,P2.3,P2.5）** | `src/glue/**` 文件不相交；F702 面由 F702 执行（本支线只调用）；装置错峰；P2.4 单列（T4 门） |

## 四、逐次委派台账（字段不可删减）

> `actual agent id` 已按 task 工具返回逐字回填（2026-11-26 Phase 1 状态同步）；未观测到的写 `当前不可判定`；禁止编造 ID。主线程内联注明"主线程（非subagent）"。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| P1.0 | — | `general` | 骨架+冻结 Cargo/main | `topology §八 P1.0` | `modules/模块16_TUI终端面/**` | `note.md` | 删目录 | `ses_dec415251ffeWSkHwn4sTNSEC8`（Phase1 组 lead） | 已完成（点三值见上） |
| P1.1 | B1 | `general` | BridgeClient | `§八 P1.1` | `src/bridge/**` | `note.md` | 无桥连接桩 | `ses_dec3ae538ffeKNarIGwacvcg3Z` | 已完成（点三值见上） |
| P1.2 | B1 | `general` | 渲染核心 | `§八 P1.2` | `src/ui/**` | `note.md` | 最小文本 | `ses_dec3ab813ffeC9WDEV8PeuQS2r` | 已完成（点三值见上） |
| P1.5 | B1 | `general` | 后端口（+s0601） | `§八 P1.5` | `src/surface/**`+`public/schema` | `note.md` | 无后端口纯 TUI | `ses_dec3a8b53ffek6t9pw6C70P8sC` | 已完成（点三值见上） |
| P1.3 | B2 | `general` | 输入/命令 | `§八 P1.3` | `src/ui/{composer,command,modal}` | `note.md` | 单行输入 | `ses_dec303717ffek3pza8uFy4HF37` | 已完成（点三值见上） |
| P1.6 | B2 | `general` | retarget | `§八 P1.6` | `src/surface/retarget.rs` | `note.md` | 无 retarget | `ses_dec301396ffeVChhpN376i6kqj` | 已完成（点三值见上） |
| P1.7 | B2 | `general` | 只读树 | `§八 P1.7` | `src/ui/cluster_tree.rs` | `note.md` | 不显示树 | `ses_dec2fef44ffeyl4dCO8dNBo5gu` | 已完成（点三值见上） |
| P1.4 | B3 | `general` | 裁决规则 | `§八 P1.4` | `src/decision/**` | `note.md` | 仅显示不裁决 | `ses_dec23decdffeNEfpFbPmn9BjN7` | 已完成（点三值见上） |
| P1.8 | B3 | `general` | 深链 | `§八 P1.8` | 模块16+cherry | `note.md` | dev 直接跑 | `当前不可判定（task 返回未显示 id）` | 已完成（点三值见上） |
| P1.9 | B3 | `general` | GUI 一键拉起 + 起源判定（GUI 人点=root / 机器=spawned 标记）+ 裁决关闭 | `§八 P1.9` | 模块16+cherry | `note.md` | 仅 CLI | `当前不可判定（task 返回未显示 id）` | 已完成（点三值见上） |
| P2.0 | — | 主线程 | 入口门 | `§八` | `test_reports/f42/phase2/` | `note.md` | 保持 Phase 1 | 主线程 | 当前不可判定（gated） |
| P2.1 | B4 | `general` | TargetResolver | `§八 P2.1` | `src/glue/target_resolver.rs` | `note.md` | 只连已有 | 待回填（gated，未启动） | 当前不可判定（gated） |
| P2.2 | B4 | `general` | init | `§八 P2.2` | `src/glue/init.rs` | `note.md` | chatbox 级 | 待回填（gated，未启动） | 当前不可判定（gated） |
| P2.3 | B4 | `general` | spawn_tui | `§八 P2.3` | `src/glue/spawn_tool.rs` | `note.md` | 仅 CLI | 待回填（gated，未启动） | 当前不可判定（gated） |
| P2.4 | — | `general` | canonical（T4 门） | `§八 P2.4` | `src/bridge/canonical.rs` | `note.md` | 用桥 raw | 待回填（gated，未启动） | 当前不可判定（gated） |
| P2.5 | B4 | `general` | 审计 | `§八 P2.5` | `data/audit.jsonl` | `note.md` | 仅本地日志 | 待回填（gated，未启动） | 当前不可判定（gated） |
| G2 | — | 主线程 | 全局同步 | — | current-note | `note.md` | — | 主线程 | 未开始 |

## 五、任务依赖

- **外部**：Phase 1 只需可连桥（现有实例 / `start_dev.py`）；Phase 2 需 T1∧T2∧T3（spec §十四）+ **Phase 1 收口（P1.0/P1.4/P1.5）**；P2.4 另需 T4。
- **内部严格链**：P1.0→{P1.1,P1.2,P1.5}；P1.1→{P1.4,P1.6,P1.7}；P1.2→P1.3→P1.4；{P1.4,P1.5}→P2.0；P2.0→{P2.1..P2.5}。
- **门**：P1.8/P1.9 cherry token；P1.5 s0601+[V5]；P1.4 [V6]；**Phase 2 入口 = P1.0/P1.4/P1.5（P1.8/P1.9 不阻塞入口）+ T1∧T2∧T3 + [V2]**；P2.4 = T4。
- **三段交接**：spec §十 + note。

## 六、双通道测试计划（缺通道 B = 计划不完整）

| 工作包 | 通道 A | 通道 B（recipe） | 证据落点 |
|---|---|---|---|
| P1.0 | 构建+version+单文件 | 启动→主界面快照 | `phase1/p1_0/` |
| P1.1 | 固定帧回放+红先证 | 连桥→prompt→流式帧（`f42_p11`） | `phase1/p1_1/` |
| P1.2 | 布局/滚动/CJK 快照 | 长历史+中文（`f42_p12`） | `phase1/p1_2/` |
| P1.3 | 状态机单测 | 输入/斜杠/切档（`f42_p13_input`） | `phase1/p1_3/` |
| P1.4 | root/spawned 分支+**argv/管道/后端口负向** | spawned 遇权限→等 root；root 可裁（`f42_p14_decision`） | `phase1/p1_4/` |
| P1.5 | 协议单测+**无 decision 类**两跑 | 父注入 navigate/observe；发 decision→拒绝（`f42_p15_surface`） | `phase1/p1_5/` |
| P1.6 | 状态机单测 | 切桥→重置+旧任务活跃（`f42_p16_retarget`） | `phase1/p1_6/` |
| P1.7 | 只读断言 | 子会话→文本树正确（`f42_p17`） | `phase1/p1_7/` |
| P1.8 | 深链载荷 | 触发 reveal（`f42_p18`，器械自检） | `phase1/p1_8/` |
| P1.9 | 连接模型单测 | 一键拉起 + spawned 可见标记 + 裁决通道关闭（`f42_p19_multi`） | `phase1/p1_9/` |
| P2.0 | 信号核对（F702 记录）+ Phase1 收口核对 | —（门） | `phase2/gate/` |
| P2.1–P2.5 | 各自单测+契约签名绑定 | 新目录拉起逐环（`f42_p2x`） | `phase2/p2_x/` |

**红线**：器械自检；红先证两跑；行为走提示词注入；单测≤5min / MDLT≤120s / avail≥6144MB / RSS≤1GB。

## 七、追加批

| 批次 | 内容 | 前置门 | 产物 |
|---|---|---|---|
| 追加批 1 | Phase 2 | 入口门 | `test_reports/f42/phase2/**` |
| 追加批 2 | opencode TUI 语义对标复刻（B0/B1/B2 + W0–W6 MDLT 七域 227 案） | 无（纯 TUI 语义，Phase 2 前可做） | `test_reports/f42/mdlt/FINAL_REPORT.md`、`test_reports/f42/semantics/` |
| 追加批 3 | 接线 + 全量 MDLT（W7 接线：桥 add-only 会话列表 / 历史水合 / question_card 真链路 / @ 补全 / 静态模型·agent；W8 全量 251 案；账本重复序列鲁棒性；判据退场 264→251） | 无（Phase 2 前可做） | `test_reports/f42/wiring/**`、`test_reports/f42/mdlt/WAVES/W8_FINAL3.md`、`test_reports/f42/mdlt/runs/w8final3_7k2_20261127/**` |

## 八、交接（三段）

- (1) 工程过程：F702 核查→两阶段→Tier-1→四锚 v1→GN-004→v2。
- (2) 交接状态：v2 待重审；三值 = **已闭合**（2026-12-19 人类指令；历史「未闭合」记录保留见上）。
- (3) 最终结果：Phase 1 波次就绪（W1 可开）；Phase 2 gated。
- 2026-11-26 v2.3：SurfaceMode 改「起源判定」（root = 终端直起 / GUI 人点；spawned = 命令信号 / TUI 内命令 / 管道 / SSH）；P1.9 再校正为「GUI 人点=人类起源 root（TUI 内 question 框）；机器起源=spawned 标记」；agent 完全模拟人类启动不在防护范围。
