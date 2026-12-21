# f42-tui-surface · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形=`spec.md` / 结构=`topology.md` / 执行=本文件 / 证据=`checklist.md`）。
> **定位**：批次 / [P] 组 / 三值 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批。
> **修订**：v2（2026-11-26）按 GN-004 H1/H5/H7/H8/H11/S4 修正；v2.1（2026-11-26）按 N1/N2/N11 修正（W4 改交付里程碑、P2.3 注册归 F702、recipe 补全）。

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
- [ ] **P1.0**：Rust 工程骨架 + **预建全部 `mod` + 依赖、冻结 `Cargo.toml`/`main.rs`** + 构建单文件　依赖 —　判据 FC1　回退：删目录
- [ ] **P1.1 [P]**：BridgeClient + SSE + 事件适配器（delta/TX4）　依赖 P1.0　判据 FC1
- [ ] **P1.2 [P]**：渲染核心（分区/流式/虚拟滚动/CJK；opencode TUI 版本 pin）　依赖 P1.0　判据 FC1
- [ ] **P1.5 [P]**：后端口（双向、消息类 allowlist、无 decision 类；**落 public/schema 走 s0601 + [V5]**）　依赖 P1.0　判据 FC4

### W2
- [ ] **P1.3**：输入/命令（composer/IME/paste、斜杠、档位、权限显示）　依赖 P1.2　判据 FC2（`f42.p13.input`）
- [ ] **P1.6**：retarget　依赖 P1.1　判据 FC5（`f42.p16.retarget`）
- [ ] **P1.7**：只读集群树　依赖 P1.1　判据 FC6

### W3
- [ ] **P1.4**：裁决规则（SurfaceMode 不可伪造；root 可裁/spawned 摘除）　依赖 P1.1,P1.3 + [V6]　判据 FC3（`f42.p14.decision`）
- [ ] **P1.8**：深链（cherry token）　依赖 P1.0+token　判据 FC7
- [ ] **P1.9**：多实例 + GUI 一键（已有实例；**拉起=spawned 无裁决**）　依赖 P1.0+token　判据 FC8（`f42.p19.multi`）

### W4（Phase 1 交付里程碑）
- [ ] Phase 1 交付里程碑：FC1–FC8 证据齐 + 回归（**Phase 2 入口只需 P1.0/P1.4/P1.5，不因 P1.8/P1.9 cherry 阻塞**）
- [ ] **G2**（主线程）：current-note 七字段

### W5（Phase 2 入口门；gated）
- [ ] **P2.0**：**Phase 1 收口（P1.0/P1.4/P1.5）** + T1∧T2∧T3 + [V2] + C1/C2/C3 绑定记录　判据 FC9　回退：保持 Phase 1 可用态

### W6（Phase 2 接线；gated）
- [ ] **P2.1**：TargetResolver 接 1-01b　判据 FC9a（`f42.p21`）
- [ ] **P2.2**：接 3-09 无头 init　判据 FC9b（`f42.p22`）
- [ ] **P2.3**：`spawn_tui` 库（**F702 面-C 注册由 F702 执行**）　判据 FC9c（`f42.p23`）
- [ ] **P2.4**：canonical 对齐（**另受 T4 门**）　判据 FC9d（`f42.p24`）
- [ ] **P2.5**：跨目录审计（A4）+ root 可见　判据 FC9e

> 勾选至多表示动作完成；闭合须证据。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| **B1（P1.1,P1.2,P1.5）** | P1.0 **预建全部 mod 声明 + 依赖并冻结 `Cargo.toml`/`main.rs`** 后，三路只写 `src/{bridge,ui,surface}` 各自文件 → 文件不相交成立（否则 Cargo/main 为隐藏串行边） |
| **B2（P1.3,P1.6,P1.7）** | 文件不相交；依赖满足；dev 桥错峰 |
| **B3（P1.4,P1.8,P1.9）** | 文件不相交；cherry token 独立 |
| **B4（P2.1,P2.2,P2.3,P2.5）** | `src/glue/**` 文件不相交；F702 面由 F702 执行（本支线只调用）；装置错峰；P2.4 单列（T4 门） |

## 四、逐次委派台账（字段不可删减）

> `actual agent id` 待回填；禁止编造 ID。主线程内联注明"主线程（非subagent）"。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| P1.0 | — | `general` | 骨架+冻结 Cargo/main | `topology §八 P1.0` | `modules/模块16_TUI终端面/**` | `note.md` | 删目录 | 待回填 | 未开始 |
| P1.1 | B1 | `general` | BridgeClient | `§八 P1.1` | `src/bridge/**` | `note.md` | 无桥连接桩 | 待回填 | 未开始 |
| P1.2 | B1 | `general` | 渲染核心 | `§八 P1.2` | `src/ui/**` | `note.md` | 最小文本 | 待回填 | 未开始 |
| P1.5 | B1 | `general` | 后端口（+s0601） | `§八 P1.5` | `src/surface/**`+`public/schema` | `note.md` | 无后端口纯 TUI | 待回填 | 未开始 |
| P1.3 | B2 | `general` | 输入/命令 | `§八 P1.3` | `src/ui/{composer,command,modal}` | `note.md` | 单行输入 | 待回填 | 未开始 |
| P1.6 | B2 | `general` | retarget | `§八 P1.6` | `src/surface/retarget.rs` | `note.md` | 无 retarget | 待回填 | 未开始 |
| P1.7 | B2 | `general` | 只读树 | `§八 P1.7` | `src/ui/cluster_tree.rs` | `note.md` | 不显示树 | 待回填 | 未开始 |
| P1.4 | B3 | `general` | 裁决规则 | `§八 P1.4` | `src/decision/**` | `note.md` | 仅显示不裁决 | 待回填 | 未开始 |
| P1.8 | B3 | `general` | 深链 | `§八 P1.8` | 模块16+cherry | `note.md` | dev 直接跑 | 待回填 | 未开始（token） |
| P1.9 | B3 | `general` | 多实例/一键 | `§八 P1.9` | 模块16+cherry | `note.md` | 仅 CLI | 待回填 | 未开始（token） |
| P2.0 | — | 主线程 | 入口门 | `§八` | `test_reports/f42/phase2/` | `note.md` | 保持 Phase 1 | 主线程 | 当前不可判定（gated） |
| P2.1 | B4 | `general` | TargetResolver | `§八 P2.1` | `src/glue/target_resolver.rs` | `note.md` | 只连已有 | 待回填 | 当前不可判定（gated） |
| P2.2 | B4 | `general` | init | `§八 P2.2` | `src/glue/init.rs` | `note.md` | chatbox 级 | 待回填 | 当前不可判定（gated） |
| P2.3 | B4 | `general` | spawn_tui | `§八 P2.3` | `src/glue/spawn_tool.rs` | `note.md` | 仅 CLI | 待回填 | 当前不可判定（gated） |
| P2.4 | — | `general` | canonical（T4 门） | `§八 P2.4` | `src/bridge/canonical.rs` | `note.md` | 用桥 raw | 待回填 | 当前不可判定（gated） |
| P2.5 | B4 | `general` | 审计 | `§八 P2.5` | `data/audit.jsonl` | `note.md` | 仅本地日志 | 待回填 | 当前不可判定（gated） |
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
| P1.1 | 固定帧回放+红先证 | 连桥→prompt→流式帧（`f42.p11`） | `phase1/p1_1/` |
| P1.2 | 布局/滚动/CJK 快照 | 长历史+中文（`f42.p12`） | `phase1/p1_2/` |
| P1.3 | 状态机单测 | 输入/斜杠/切档（`f42.p13.input`） | `phase1/p1_3/` |
| P1.4 | root/spawned 分支+**argv/管道/后端口负向** | spawned 遇权限→等 root；root 可裁（`f42.p14.decision`） | `phase1/p1_4/` |
| P1.5 | 协议单测+**无 decision 类**两跑 | 父注入 navigate/observe；发 decision→拒绝（`f42.p15.surface`） | `phase1/p1_5/` |
| P1.6 | 状态机单测 | 切桥→重置+旧任务活跃（`f42.p16.retarget`） | `phase1/p1_6/` |
| P1.7 | 只读断言 | 子会话→文本树正确（`f42.p17`） | `phase1/p1_7/` |
| P1.8 | 深链载荷 | 触发 reveal（`f42.p18`，器械自检） | `phase1/p1_8/` |
| P1.9 | 连接模型单测 | 一键拉起+多标签+**spawned 无裁决**（`f42.p19.multi`） | `phase1/p1_9/` |
| P2.0 | 信号核对（F702 记录）+ Phase1 收口核对 | —（门） | `phase2/gate/` |
| P2.1–P2.5 | 各自单测+契约签名绑定 | 新目录拉起逐环（`f42.p2x`） | `phase2/p2_x/` |

**红线**：器械自检；红先证两跑；行为走提示词注入；单测≤5min / MDLT≤120s / avail≥6144MB / RSS≤1GB。

## 七、追加批

| 批次 | 内容 | 前置门 | 产物 |
|---|---|---|---|
| 追加批 1 | Phase 2 | 入口门 | `test_reports/f42/phase2/**` |

## 八、交接（三段）

- (1) 工程过程：F702 核查→两阶段→Tier-1→四锚 v1→GN-004→v2。
- (2) 交接状态：v2 待重审；三值 = **未闭合**。
- (3) 最终结果：Phase 1 波次就绪（W1 可开）；Phase 2 gated。
