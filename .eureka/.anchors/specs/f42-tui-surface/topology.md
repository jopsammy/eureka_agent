# f42-tui-surface · 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形=`spec.md` / 结构=本文件 / 执行=`tasks.md` / 证据=`checklist.md`）。
> **定位**：工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派 / 调度 / brief / 回退 / 证据落点。
> **生命周期**：滚动；变更 append。
> **修订**：v2（2026-11-26）按 GN-004 H1/H3/H5/H6/H7/H8 + S3/S4/S10 修正；v2.1（2026-11-26）按 N1/N2/N11 + S（P1.5/P1.6 面重叠、MIS-4 宽、TSL）修正；v2.2（2026-11-26）P1.9 语义修正 + recipe_id 归一；v2.3（2026-11-26）SurfaceMode 改「起源判定」+ P1.9 再校正（GUI 人点=人类起源 root）+「多实例」标签清理。

## 〇、单元定位

模块16 = eureka 桥的又一个全保真显示投影 + 可被编排的后端口；整体方案（客户端 + 后端口 + 裁决规则 + 跳栈）；两阶段（Phase 1 独立 / Phase 2 gated 接线）；与 F702 并行、不写其面。

## 一、工作图总览

- **根**：f42-tui-surface
- **分支**：Phase 1（独立）/ Phase 2（gated）
- **单点工作包**：**16 个（P1.0–P1.9 + P2.0–P2.5；不含 G2；G2 主线程另计）**
- **可选叶层**：按需（不改 N）

```mermaid
flowchart TD
  ROOT["f42-tui-surface"]
  P10["P1.0 骨架/构建(冻结Cargo/main)"]
  P11["P1.1 BridgeClient"]
  P12["P1.2 渲染"]
  P13["P1.3 输入/命令"]
  P14["P1.4 裁决规则"]
  P15["P1.5 后端口(+public/schema)"]
  P16["P1.6 retarget"]
  P17["P1.7 只读树"]
  P18["P1.8 深链(cherry)"]
  P19["P1.9 GUI 一键拉起（人类起源）"]
  P20["P2.0 入口门"]
  P21["P2.1 TargetResolver"]
  P22["P2.2 init"]
  P23["P2.3 spawn_tui"]
  P24["P2.4 canonical"]
  P25["P2.5 审计"]
  G2["G2 主线程"]
  ROOT --> P10
  P10 --> P11
  P10 --> P12
  P10 --> P15
  P11 --> P14
  P11 --> P16
  P11 --> P17
  P12 --> P13
  P13 --> P14
  P10 --> P18
  P10 --> P19
  P14 --> P20
  P15 --> P20
  P20 --> P21
  P20 --> P22
  P20 --> P23
  P20 --> P24
  P20 --> P25
  ROOT --> G2
```

**图例**：实线 = 严格依赖；装置调度边见 §六。

## 二、从交付物反推拆点

| 交付物 | 候选点 |
|---|---|
| Rust 单文件 TUI（连桥流式） | P1.0/P1.1/P1.2 |
| 输入与命令 | P1.3 |
| root/spawned 裁决 | P1.4 |
| 后端口（public 契约） | P1.5 |
| retarget | P1.6 |
| 只读集群树 | P1.7 |
| 深链 | P1.8 |
| GUI 一键拉起（人类起源） | P1.9 |
| Phase 2 入口 + 接线 | P2.0–P2.5 |
| 全局同步 | G2 |

**闭合检验**：每点独立判据见 §三；P1.8/P1.9 以 cherry token 为前提；P1.5 以 s0601+[V5] 为前提。
**粒度双界（E1）**：`L_min` = 可独立机判的最小语义单元；`S` = 单窗可稳定完成量；各点在界内。
**良构五标准**：均满足。

## 三、点级矩阵（六列）

| 点 | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **P1.0** | `modules/模块16_TUI终端面/{Cargo.toml,src/main.rs}`；**预建全部 `mod` 声明 + 依赖并冻结** | 无 | — | VB-1 | 可隔离 | `cargo build --release` 产出单文件 + `--version`；Cargo/main 冻结令牌在案（FC1） |
| **P1.1** | `src/bridge/{client,event_adapter}.rs` | dev 桥 | P1.0 | VB-1 | 可隔离 | 固定帧解析 + 流式到达（FC1） |
| **P1.2** | `src/ui/{layout,transcript,scroll,cjk}.rs` | 无 | P1.0 | VB-1 | 可隔离 | 分区/CJK 快照（FC1）；opencode TUI 版本 pin 记录 |
| **P1.3** | `src/ui/{composer,command,modal}.rs` | dev 桥 | P1.2 | VB-2 | 可隔离 | 输入/命令/档位状态正确（FC2，recipe `f42_p13_input`） |
| **P1.4** | `src/decision/{mode,root_spawned,reply}.rs` | dev 桥 | P1.1,P1.3 | VB-2 | 可隔离 | 按**起源判定** root/spawned：root（终端直起/GUI 人点）可裁；spawned（命令信号/管道/SSH）无裁决路径 + 等 root；负向：argv/管道/命令信号/后端口不可裁（FC3，`f42_p14_decision`） |
| **P1.5** | `src/surface/{protocol,server,client}.rs`（**不含 retarget.rs**）+ `public/schema/**`(s0601) | 两 TUI | P1.0 | VB-2 | 可隔离 | 双向 + 消息类 allowlist + **无 decision 类**；两跑红先证（FC4，`f42_p15_surface`）；[V5] 记录 |
| **P1.6** | `src/surface/retarget.rs` | 两桥 | P1.1 | VB-3 | 可隔离 | 切桥重置 + 旧任务活跃（FC5，`f42_p16_retarget`） |
| **P1.7** | `src/ui/cluster_tree.rs` | dev 桥 | P1.1 | VB-3 | 可隔离 | 只读树、无控制（FC6） |
| **P1.8** | 模块16 + cherry(协议,token) + 模块8(reveal) | cherry dev | P1.0+token | VB-4 | 可隔离 | 深链器械自检 + reveal（FC7） |
| **P1.9** | 模块16 + cherry(拉起/标记,token) | cherry dev | P1.0+token | VB-4 | 可隔离 | GUI 一键拉起 TUI（连已有实例）+ **GUI 人点拉起 = 人类起源 root（TUI 内 question 框）**；机器起源实例 = spawned 可见标记 + 裁决关闭（FC8，recipe f42_p19_multi） |
| **P2.0** | `test_reports/f42/phase2/**` | 只读 | **Phase 1 收口(P1.0/P1.4/P1.5)** + T1∧T2∧T3 + [V2] | VB-5 | 可隔离 | 三硬逐条留证 + [V2] + C1/C2/C3 记录 + Phase1 收口（FC9）；缺一 BLOCKED |
| **P2.1** | `src/glue/target_resolver.rs` | F702 launcher | P2.0 | VB-5 | 可隔离 | workspace→bridge_url、起栈/复用、资源门（FC9a，`f42_p21`） |
| **P2.2** | `src/glue/init.rs` | F702 3-09 | P2.0 | VB-5 | 可隔离 | 未 init→root 批→init→madoka on；已 init 直开（FC9b，`f42_p22`） |
| **P2.3** | `src/glue/spawn_tool.rs`（F702 面-C 注册由 F702 执行；f42 只产库+约定） | F702 面-C | P2.0 | VB-5 | 可隔离 | 注册进 builtin_tools + ledger；agent 可拉起/观测（FC9c，`f42_p23`） |
| **P2.4** | `src/bridge/canonical.rs` | F702 面-B/D | P2.0 + **T4** | VB-5 | 可隔离 | canonical 对齐、不写第二真相（FC9d，`f42_p24`；T4 未冻结→当前不可判定） |
| **P2.5** | `data/audit.jsonl` + root 可见 | 无 | P2.0 | VB-5 | 可隔离 | 跨目录审计 + root 可见（FC9e） |
| **G2** | `current-note.md`（主线程） | 无 | Phase1 闭合 | — | 主线程 | 七字段一致（FC10） |

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享写面（同文件） | P1.1↔P1.6/P1.7（bridge 接口）；**P1.1/P1.2/P1.5 ↔ `Cargo.toml`/`src/main.rs`** | 串行边 | P1.0 预建 mod/依赖并**冻结 Cargo/main**；接口先冻结 |
| 共享写面（同目录、文件不相交） | P1.1/P1.2/P1.5；**P1.5↔P1.6（`src/surface/` 同目录，P1.5 排除 retarget.rs）** | 调度边 | 文件级隔离 |
| 共享装置（dev 桥） | P1.1/P1.3/P1.4/P1.7 | 调度边 | 同 offset 串行/错峰 |
| 共享装置（cherry dev） | P1.8/P1.9 | 调度边 | 错峰；token 独立 |
| 严格依赖 | P1.0→{P1.1,P1.2,P1.5}；P1.1→{P1.4,P1.6,P1.7}；P1.2→P1.3→P1.4；**P1.4,P1.5→P2.0** | 串行边 | 阻断门禁 |
| 严格依赖（外部） | T1∧T2∧T3→P2.0；**T4→P2.4** | 串行边 | 外部门 |
| 无关系 | {P1.1,P1.2,P1.5} | 并行边 | MIS-1 |

### 4.2 冲突图

```
P1.0 ──(严格)── {P1.1, P1.2, P1.5}
P1.1 ──(严格)── {P1.4, P1.6, P1.7}
P1.2 ──(严格)── P1.3 ──(严格)── P1.4
{P1.4,P1.5} ──(严格)── P2.0
{T1,T2,T3} ──(外部门)── P2.0 ──(严格)── {P2.1..P2.5}
T4 ──(门)── P2.4
```

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-1 = { P1.1, P1.2, P1.5 }   （P1.0 后；Cargo/main 已冻结）
MIS-2 = { P1.3, P1.6, P1.7 }
MIS-3 = { P1.4, P1.8, P1.9 }
MIS-4 = { P2.1, P2.2, P2.3, P2.5 }（P2.0 后；P2.4 另受 T4 门）
```

- **逐对复算**：MIS-1 在 P1.0 **预建 mod + 冻结 Cargo.toml/main.rs** 后，三路只写各自 `src/{bridge,ui,surface}` 文件，不再争写 Cargo/main → 文件不相交成立。
- **B4 未缩宽**：Phase 1 结构宽 = 3；Phase 2 MIS-4 结构格 = 4（受 F702 装置/协同约束后实际 ≤3）。

> **宽度声明**：Phase 1 结构可并行宽 = **3**；Phase 2 结构格 = 4，实际 ≤3。
> **非对称**：P1.5 可并行起步，但定稿需 [V5]+s0601，s0601 前不得收口。**Phase 2 入口不因 P1.8/P1.9（cherry token）阻塞**。

## 六、调度设计

| 共享面/装置 | 调度 |
|---|---|
| `Cargo.toml`/`src/main.rs` | **P1.0 单写并冻结**；后续点只加模块文件，不改这两文件（需改→单写令牌 + 串行） |
| `src/bridge/client` 接口 | 串行：P1.1 冻结接口 → P1.6/P1.7 挂接 |
| dev 实例桥 | 同 offset 串行；跨点不同 offset/错峰 |
| cherry dev | P1.8/P1.9 错峰 |
| F702 launcher/init/tool | Phase 2 协同通告 + 错峰；不重启共享核/桥 |
| 资源门 | `avail ≥6144MB`、单实例 ≈2.6GB、串行启动 |

## 七、委派结构与深度

| 分支 | ①闭包 | ②接口 | ③净收益 | 结论 |
|---|---|---|---|---|
| Phase 1 | FC1–FC8 | §九 | 省主线程注意力 | 建中层 |
| Phase 2 | FC9a–e | §九 + C1–C5 | 省主线程注意力 | 建中层（gated，TSL 协同） |

**深度自定**：按 MIS 批次并行；可下钻，不固定级数。

## 八、逐点委派就绪 brief

**P1.0**：边界 = `modules/模块16_TUI终端面/**`；**预建全部 `mod` 声明 + 依赖，冻结 `Cargo.toml`/`main.rs`**；判据 FC1；禁区 = 不碰其他模块。
**P1.1**：边界 = `src/bridge/**`（不改 main/Cargo）；接口 = 桥契约；判据 FC1；禁区 = 不写桥/第二真相。
**P1.2**：边界 = `src/ui/**`；语义参照 = opencode TUI（pin 版本，排除 IDE 特性）；判据 FC1；禁区 = 不引外部渲染器。
**P1.3**：边界 = `src/ui/{composer,command,modal}`；判据 FC2；禁 = 文件编辑/diff。
**P1.4**：边界 = `src/decision/**`；按**起源判定** root/spawned；判据 FC3；禁 = spawned 加载裁决路径；负向 argv/管道/命令信号/后端口。
**P1.5**：边界 = `src/surface/**` + `public/schema`(s0601)；判据 FC4；禁 = decision 消息类；需 [V5]。
**P1.6**：边界 = `src/surface/retarget.rs`；判据 FC5；禁 = 杀旧桥任务。
**P1.7**：边界 = `src/ui/cluster_tree.rs`；判据 FC6；禁 = 写/控制。
**P1.8**：边界 = cherry 逐文件 token + 模块16；判据 FC7。
**P1.9**：边界 = cherry 逐文件 token + 模块16；判据 FC8；必须断言「GUI 人点拉起 = 人类起源 root（TUI 内 question 框）；机器起源实例 = spawned + 可见标记 + 裁决路径未注册」。
**P2.1–P2.5**：边界 = `src/glue/**`（**不写 F702 面，含 J5 列表外 F702 文件**）；判据 FC9a–e；禁 = 编辑 F702 文件（由 F702 执行）。

**证据落点**：P1.x→`test_reports/f42/phase1/<点>/`；P2.x→`test_reports/f42/phase2/<点>/`；G2→`current-note.md`；第二落点 `note.md`；台账 `tasks §四`。

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 | seam |
|---|---|---|---|---|
| 桥（U0） | 只读消费方 | REST+SSE | `public/schema` | S3 |
| F702 面-C | `spawn_tui` 库 | 工具注册 + 台账 | `builtin_tools.py`/`capability_ledger.py`（F702 写） | S2 |
| F702 1-01b | TargetResolver 调用 | launcher | `OpenCodeKernelManager.ts`（F702 写） | S1 |
| F702 3-09（f29） | DecisionRouter 调用 | 无头 init + 请示 | f29 文件（F702 写） | S1/S4 |
| F702 面-B/面-D | StateReader 对齐 | canonical | `public/schema` | S3 |
| cherry 主进程 | 深链/一键 | token | cherry 写面 | — |
| 模块8 | reveal 载荷 | reveal 入口 | 模块8 | — |

## 十、失败回退锚点

| 点 | 回退 |
|---|---|
| P1.0 | 删除模块目录 |
| P1.5 | 回退"无后端口纯 TUI" |
| P1.8/P1.9 | 回退 dev 直接跑（cherry 改前快照恢复，见 S6） |
| Phase 2 | 回退 Phase 1"只连已有桥" |
| 单元级 | 删除 `modules/模块16_TUI终端面/` |

## 十一、树级自检（A–F）

- A 结构完整：A1 16 点 ↔ FC1–FC10 双向覆盖 ✓；A2 六列满 ✓；A3 边标型 ✓。
- B 并行：B1（P1.0 冻结 Cargo/main 后）逐对复算 ✓；B2 串行归因 ✓；B3 前置真需 ✓；B4 未缩宽 ✓。
- C 调度：C1 每共享面有调度（含 Cargo/main）✓；C2 批次合并 ✓。
- D 可复算：D1 一致 ✓；D2 假设见 §十二 ✓。
- E 风险：E1 回退见 §十 ✓；E2 重开见 §十三 ✓。
- F 树级：F1–F6 见 spec/tasks；无未归因项。

## 十二、假设清单

**已验证**：
- 桥语言无关 HTTP+SSE（`u0_cui_producer.py` 先例）。
- 仓内无既有 TUI；`CUI` 已被模块14 占用。
- opencode TUI = TS/Solid/opentui（仅选 TS 时参考）。
- F702 owns 面-C/1-01b/3-09/面-B/面-D。
- **f29 现状（更正）**：WP1/FC1 已闭合（探测+init UI/骨架），环 7 EACCES = 当前不可判定；**无头 init 调用面尚未在案** → T3 未满足。
- Tier-1：Bun 47.6MB/93ms/93.2MB；Rust 3.8MB/22ms/0.1MB（**空程序下界**）。

**推断（不用于合并/拆分）**：
- 真实 Rust+ratatui TUI 的 idle/启动（下界之上）。
- F702 各接口最终签名（Phase 2 前对表）。
- CJK/IME 在 WT+现代终端的具体行为。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| F702 面归属变更 | 重评 T1–T4 / C1–C5 |
| T3 无头 init 面长期未交付 | Phase 2 维持 BLOCKED |
| 桥契约破坏性变更 | 重评 P1.1 |
| cherry token 未批 | P1.8/P1.9 延后 |
| `工程目录拓扑.md` 未登记 module16 | 执行前补登记（S11） |

## 十四、变更区（append-only）

> v1（2026-11-26）：初版。
> v2（2026-11-26）：GN-004 H1/H3/H5/H6/H7/H8 + S3/S4/S10 修正。
> v2.2（2026-11-26）：P1.9 语义修正（删除「多标签」，改为拉起 + spawned + 可见标记 + 裁决关闭）+ recipe_id 归一（点号→下划线）。
> v2.1 补登记（2026-11-26，Homura）：v2.1 内容已并入 v2 修订行与 FIXED anomalies，此处补登记以防断链。
> v2.3（2026-11-26）：SurfaceMode 改「起源判定」——P1.4 判据按起源判 root/spawned（负向补命令信号）；P1.9 再校正为「GUI 人点拉起 = 人类起源 root（TUI 内 question 框）；机器起源 = spawned 可见标记」。

## 十五、交接（三段）

- (1) 工程过程：F702 核查 → 两阶段 → Tier-1 → 四锚 v1 → GN-004(H1–H11) → v2。
- (2) 交接状态：v2 待重审；三值 = **已闭合**（2026-12-19 人类指令；历史「未闭合」记录保留见上）。
- (3) 最终结果：结构面 v2；接续 = `tasks.md §一 W1`（P1.0 先行）。
