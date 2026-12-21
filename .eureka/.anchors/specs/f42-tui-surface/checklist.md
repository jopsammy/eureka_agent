# f42-tui-surface · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形=`spec.md` / 结构=`topology.md` / 执行=`tasks.md` / 证据=本文件）。
> **定位**：判据→独立证据映射 / 逐点闭合信号 / 检查点 / 重开 / 对照物 / 双通道 / MDLT recipe。
> **纪律**：判据无独立证据 = 未定义；勾选至多动作完成，闭合须证据。
> **修订**：v2（2026-11-26）按 GN-004 H1/H3/H5/H10/H11 + S5/S8/S9 修正；v2.1（2026-11-26）按 N1/N2/N11 + S（FC4 口径、recipe 补全、CP0 状态）修正；v2.2（2026-11-26）P1.9 语义修正（删除「多标签」）+ recipe_id 归一；v2.3（2026-11-26）SurfaceMode 改「起源判定」+ P1.9 再校正（GUI 人点=人类起源 root）。

## 一、闭合判据 → 工作包 → 独立证据映射

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令/方式 |
|---|---|---|---|
| FC1 | P1.0,P1.1,P1.2 | 构建产物 + 固定帧回放 + CJK 快照 | `cargo build --release` + 回放脚本 + 快照 diff |
| FC2 | P1.3 | 输入/命令状态快照 | recipe `f42_p13_input` + 单测 |
| FC3 | P1.4 | root（终端直起 / GUI 人点）可裁 / spawned（命令信号/管道/SSH）无裁决（**负向：argv/管道/命令信号/后端口**） | recipe `f42_p14_decision` + 负向断言 |
| FC4 | P1.5 | 协议单测 + **无 decision 类**两跑红先证（**SurfaceMode 判定归 P1.4；FC4 只验后端口侧负向**） | recipe `f42_p15_surface` |
| FC5 | P1.6 | retarget 逐环 + 旧桥 session 活跃 | recipe `f42_p16_retarget` |
| FC6 | P1.7 | 只读断言 | 静态 + 运行期无写 hook |
| FC7 | P1.8 | 深链器械自检 + reveal 命中 | CDP/DOM 锚点 |
| FC8 | P1.9 | 一键拉起 + **GUI 人点拉起 = 人类起源 root（TUI 内 question 框）/ 机器起源 = spawned 可见标记** + 裁决关闭 | recipe `f42_p19_multi`（含负向） |
| **FC9** | P2.0 | 入口门证据 | 门记录（见 §四） |
| **FC9a** | P2.1 | TargetResolver 逐环 | recipe `f42_p21` |
| **FC9b** | P2.2 | init 逐环 | recipe `f42_p22` |
| **FC9c** | P2.3 | f42 产库；**F702 注册**；拉起/观测 | recipe `f42_p23` |
| **FC9d** | P2.4 | canonical 对齐（T4 门） | recipe `f42_p24` |
| **FC9e** | P2.5 | 审计样本 + root 可见 | 审计样本 + 可见证据 |
| FC10 | G2 | current-note 差异 | 七字段 diff |

**双向覆盖核对（无漏/无余均需举证；H1 已修）**：
- 判据 → 工作包：FC1→{P1.0,P1.1,P1.2}；FC2→P1.3；FC3→P1.4；FC4→P1.5；FC5→P1.6；FC6→P1.7；FC7→P1.8；FC8→P1.9；FC9→P2.0；FC9a→P2.1；FC9b→P2.2；FC9c→P2.3；FC9d→P2.4；FC9e→P2.5；FC10→G2 —— **无漏**。
- 工作包 → 判据：每点至少 1 条（P1.0→FC1；…；P2.1→FC9a；…；G2→FC10）—— **无余**。
- 跨点判据：FC1 横切 P1.0/P1.1/P1.2；FC9 横切 P2.0（门）；FC9a–e 各自单点。

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号 | 三值 | 证据 |
|---|---|---|---|
| P1.0 | 单文件 + Cargo/main 冻结令牌在案 | 已闭合 | `phase1/p1_0/` |
| P1.1 | 固定帧 + 流式 | 未闭合（R1 thinking 帧未观测） | `phase1/p1_1/` |
| P1.2 | 布局/CJK 快照 + opencode TUI pin | 未闭合（R2 manual 追新 UNDECIDABLE） | `phase1/p1_2/` |
| P1.3 | 输入/命令/档位 | 未闭合（R3 真机粘贴 UNDECIDABLE / IME BLOCKED(platform)） | `phase1/p1_3/` |
| P1.4 | 按起源判定：root（终端直起/GUI 人点）可裁 + spawned（命令信号/管道/SSH）负向 | 未闭合（R4 root 真实裁决 BLOCKED：上游无 permission 生产者） | `phase1/p1_4/` |
| P1.5 | 双向 + 无 decision 类 + [V5] | 已闭合 | `phase1/p1_5/` + `public/schema` |
| P1.6 | 切桥重置 + 旧任务活跃 | 已闭合 | `phase1/p1_6/` |
| P1.7 | 只读树 | 已闭合 | `phase1/p1_7/` |
| P1.8 | 深链器械自检 | 已闭合 | `phase1/p1_8/` |
| P1.9 | 一键 + **GUI 人点=root（TUI 内 question 框）/ 机器起源=spawned 可见标记** + 裁决关闭 | 已闭合 | `phase1/p1_9/` |
| P2.0 | 入口门（§四） | 当前不可判定（gated） | `phase2/gate/` |
| P2.1 | FC9a | 当前不可判定（gated） | `phase2/p2_1/` |
| P2.2 | FC9b | 当前不可判定（gated） | `phase2/p2_2/` |
| P2.3 | FC9c | 当前不可判定（gated） | `phase2/p2_3/` |
| P2.4 | FC9d（另 T4） | 当前不可判定（gated） | `phase2/p2_4/` |
| P2.5 | FC9e | 当前不可判定（gated） | `phase2/p2_5/` |
| G2 | 七字段一致 | 未闭合 | `current-note.md` |

> 证据缺失/器械自检不成立 → `当前不可判定`；连续 2 检查点 → 升级请示。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| CP0 规划产物齐 + 自检 + **GN-004 无 HARD** | 四锚齐 + 对照物齐 + 自检过 + GN-004 无 HARD | 已闭合（v3 警示放行，无硬阻断） |
| CP0b 人类 [V] + Homura 固定 | 批准 + `.eureka/.anchors/specs/f42-tui-surface/` 指纹 | 已闭合（FIXED v2.3；[V] 固定 = gen4，本次状态同步升 gen5） |
| CP1 Phase 1 首批收口 | W1 三点达判据 | 已闭合（W1 三点达判据） |
| CP2 Phase 1 交付 | FC1–FC8 全满足 | 未闭合（4 残余 R1–R4；R5 未证） |
| **CP3 Phase 2 入口门** | **Phase 1 收口(P1.0/P1.4/P1.5) + T1∧T2∧T3 + [V2] + C1/C2/C3 记录** | 当前不可判定（gated；T1/T2/T3 未满足） |
| CP4 Phase 2 交付 | FC9 + FC9a–e（P2.4 需 T4） | 未闭合 |
| CP5 追加批 2「opencode TUI 语义对标复刻」验收 | 七域 227 案 0 FAIL + P0 覆盖 81/98 + 挡用残余 ≤3 + 人类试用反馈 | **未闭合**（0 FAIL 已达成；P0 81/98；挡用残余 3 = SS-013 历史水合 / SS-053·055 真实审批·提问；待人类试用） |
| CP6 接线与全量 MDLT | 249/251 PASS + 0 FAIL + 2 平台 UNDEC + 人类试用签收 | **未闭合**（249/251 PASS；0 FAIL；2 UNDECIDABLE(platform IME)；permission 语义切除属产品语义变更；待人类试用签收） |

## 四、Phase 2 启动信号核对（硬门）

> **三硬全成立 + [V2] + Phase 1 收口 + C1/C2/C3 记录** 才二次启动；缺一 = `BLOCKED`。

| 信号 | 归属面 | 唯一记录证据 | 状态 |
|---|---|---|---|
| **T1** 工具注册面可注入 | 面-C | `test_reports/f702/c/tool_registry_freeze.md` + 面-C 通知 | 未闭合 |
| **T2** launcher 按 cwd 起/复用 | 1-01b | `test_reports/f702/pkg/launcher_1_01b.md` + sidecar 解析样本 | 未闭合 |
| **T3** 显式无头 init 调用面 | 3-09（f29） | `test_reports/f702/residual/init_headless_contract.md` + f29 台账（WP1/FC1 已闭合、环7 不可判定） | 未闭合（**无头调用面未在案**） |
| T4 canonical 冻结 | 面-B/面-D | `test_reports/f702/b/canonical_freeze.md` / `d/...` | 未闭合（**仅 P2.4 门**） |
| [V2] 人类批准 | 人类 | 裁决记录 | 未开始 |

> **Phase 1 未收口**（P1.1–P1.4 未闭合：R1–R4）；Phase 2 入口门整体 = `BLOCKED(Phase 2 入口门)`（T1/T2/T3 未满足，见 §四）。

## 五、Phase 2 绑定契约核对（返工最小化）

> 开工前逐条记录实际签名/版本 + 跨语言通道选型于 `test_reports/f42/phase2/contract_bind.md`；未记录不得接线。

| # | 对象 | 契约 | seam | 硬门 | 状态 |
|---|---|---|---|---|---|
| C1 | 面-C | `builtin_tools.py` 注册 + `capability_ledger` schema | S2 | 入口 | 未记录 |
| C2 | 1-01b | `OpenCodeKernelManager.ts` spawn/cwd + sidecar | S1 | 入口 | 未记录 |
| C3 | 3-09（f29） | 无头 init + 请示 | S1+S4 | 入口 | 未记录 |
| C4 | 面-B | `public/schema` V2/G07 + TX4 + status | S3 | P2.4 | 未记录 |
| C5 | 面-D | canonical 终态/树 | S3 | P2.4 | 未记录 |

## 六、MDLT recipe 计划（H11）

manifest 落 `skills/mdlt-machinery/references/manifests/`；登记前该 FC 判 `当前不可判定`。

| 判据 | recipe_id | 适配器命令 |
|---|---|---|
| FC1 | `f42_p11` / `f42_p12` | `--recipe f42_p11` / `f42_p12` |
| FC2 | `f42_p13_input` | `--recipe f42_p13_input` |
| FC3 | `f42_p14_decision` | `--recipe f42_p14_decision` |
| FC4 | `f42_p15_surface` | `--recipe f42_p15_surface` |
| FC5 | `f42_p16_retarget` | `--recipe f42_p16_retarget` |
| FC6 | `f42_p17` | `--recipe f42_p17` |
| FC7 | `f42_p18` | `--recipe f42_p18` |
| FC8 | `f42_p19_multi` | `--recipe f42_p19_multi` |
| FC9a | `f42_p21` | `--recipe f42_p21` |
| FC9b | `f42_p22` | `--recipe f42_p22` |
| FC9c | `f42_p23` | `--recipe f42_p23` |
| FC9d | `f42_p24` | `--recipe f42_p24` |
| FC9e | `f42_p25` | `--recipe f42_p25` |

> **登记状态**：p11–p19 已实践验证升 1.0.0（f42 的 MDLT 手法已入 runbook TUI 节）；p21–p25 保持 0.1.0/BLOCKED。

## 七、重开条件

| 触发 | 动作 |
|---|---|
| F702 面归属变更 | 重评 T1–T4/C1–C5 |
| T3 无头 init 长期未交付 | Phase 2 维持 BLOCKED |
| 桥契约破坏性变更 | 重评 P1.1 |
| cherry token 未批 | P1.8/P1.9 延后 |
| `工程目录拓扑.md` 未登记 module16 | 执行前补登记 |

## 八、对照物清单（独立审查必备输入）

- [ ] spec / topology / tasks / checklist（本文件）/ note
- [ ] 点级矩阵、冲突图、MIS、调度、台账、双通道、假设清单、回退点、逐点 brief
- [ ] Phase 2 启动信号 + 绑定契约 + seam
- [ ] MDLT recipe 计划

## 九、双通道要点

- 通道 A + B 全绿才进人类活测；器械自检；红先证两跑；行为走提示词注入；无法执行→`当前不可判定`。

## 十、交付前校验

- [ ] FC1–FC10 信号满足；判据/节点对账空；note 终态标注；三段完整；未闭合项显式；含 topology；[V] 在案；Phase 2 未开时标 `BLOCKED(等 F702)`。

## 十一、G2 全局锚点同步

- 判据：closeout 时 current-note 七字段更新；证据：current-note 差异；归属：主线程。
- 非 N/A：新增活跃支线 f42。

## 十二、证据落点

| 判据 | 主落点 | 第二落点 |
|---|---|---|
| FC1–FC8 | `test_reports/f42/phase1/**` | `tasks.md §四` |
| FC9/FC9a–e | `test_reports/f42/phase2/**` | `spec.md §十四` |
| FC10 | current-note 差异 | `note.md` |
| 语义清单（B0 前置） | `test_reports/f42/semantics/**` | `scope` |
| MDLT 七域（W0–W6） | `test_reports/f42/mdlt/{FINAL_REPORT.md,runs/**,WAVES/**}` | `defects.json` |
| 接线（追加批 3 · W7） | `test_reports/f42/wiring/**` | `note.md §二/§三` |
| 全量 MDLT（追加批 3 · W8 FINAL3） | `test_reports/f42/mdlt/WAVES/W8_FINAL3.md`、`test_reports/f42/mdlt/runs/w8final3_7k2_20261127/**` | `checklist.md §三 CP6` |
| 账本鲁棒性（追加批 3） | `test_reports/f42/wiring/LEDGER_ROBUSTNESS.md`、`evidence/ledger_robustness/**` | `test_reports/f42/wiring/LEDGER_REPAIR_20261127.md` |

## 十三、交接（三段）

- (1) 工程过程：F702 核查→两阶段→Tier-1→四锚 v1→GN-004(H1–H11)→v2。
- (2) 交接状态：v2 待重审；三值 = **已闭合**（2026-12-19 人类指令；历史「未闭合」记录保留见上）。
- (3) 最终结果：证据面 v2；接续 = `tasks.md §一 W1`。
