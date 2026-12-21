---
task: r16_6-dtotal-ddom-causal
type: spec（定形面：判据/边界/红线/闭合标准）
authority: "D:/eureka_agent/.trae/documents/20261119_模块0_R16_6_Dtotal攻坚与D_DOM根因补刀指导.md"
round: R16.6
created: "2026-11-19"
role: group lead (中层)
---

# R16.6 — D_total 攻坚与 D_DOM 根因补刀 · spec

> 本 spec 是 R16.6 的任务级定形面。语义权威 = 指导书原文（§0 冻结前提）；冲突时以指导书 §0 为准，并回人类裁决。
> R16.6 **不是 R17、不是产品闭合**。只做四件事：①把 `D_total` 校准成可信产品数；②补刀 `D_DOM` 两处断链（哪条 notify 唤醒 app root / post-MO 224.7ms）；③用代表树 / observer OFF / invalid 分层消除测量伪影；④产出 R17 最小臂与 go/no-go。

## 1. 一句话

回答四个问题：可信 `D_total` 是多少、它花在哪、哪条 notify 唤醒 app root、post-MO 224.7ms 是真实还是观测；并给出 R17 到 300ms 的差距与最小臂。

## 2. 冻结前提（指导书 §0，不得重开）

| # | 冻结 |
|---|---|
| P0-1 | `D_total`（点击停止 → 集群树终态 DOM 可见）是**产品终点 KPI**；任何报告首屏为 `D_total`。 |
| P0-2 | `D_DOM` / `D_DOM_paint` / stop-button 是**手段/机制/体验参考**，不得替代产品验收；也不得因 D_DOM 难压改产品 KPI。 |
| P0-3 | **不存在物理墙**：R13.5c `D_DOM 36.0 / D_total 352.1`、R11 single `317.8`、R10 single `363.4` 是已发生事实。当前 `481.8` 是调教/抽象回归。 |
| P0-4 | `D_DOM = t_ui − t_commit`；`t_ui` = **MutationObserver 回调（任务末投递）**，不是属性写入、不是 paint。 |
| P0-5 | 最强解释 = 终态事实 → 5 次 notify → app 全局 render → MO 任务末；**最后一跳未闭合**。 |
| P0-6 | 最大未解释项 = post-MO `224.7ms`（C0 `421.8−197.1` vs C4 `226.3−218.9`）；paint 未自检。 |
| P0-7 | **不做架构级投入**（Worker/Canvas/offload）；只做测量对账 + C2 + paint 自检。 |
| P0-8 | 不写 `public/`、主进程、桥、核、`current-note.md`；不改产品默认值（nplus 保持 ON 冻结）。 |

## 3. 人类裁决（本任务已获授权）

| # | 裁决 | 口径 |
|---|---|---|
| **H-2** | 授权 `useSubagentRunning.ts` / `AgentChat.tsx` / `subagentState.ts` **指定区段** | default **OFF**；单行回滚；**逐文件登记**；仅 C2 需要的区段；未列名区段不得改 |
| **H-5** | 授权 root/subtree commit、notify 源、runId/terminalId、commit seq **只读插桩** | 不改产品语义；有值或 `null+reason` |
| **H-T** | 代表树 fixture = **产品实际树**（真实多子会话树） | 记录 `label_count/node_count/layout_hash`；**不用合成 10 节点树**；2-node 仅作对照 |
| **H-8** | 独立 paint observer = rAF + 独立画面（screenshot / Chromium frame） | 与现 mark 同采；容差 ≤15ms 或 ≤5%；≥90% |
| **H-O** | observer OFF = 产品基线 | ON 只作对照 |
| **H-6** | storm 只跑 C0 21 | C2 storm 留 R17 |
| **H-C2** | C2 默认门槛 `D_total ≥90ms` / `D_DOM_MO ≥45ms` | 可按人类裁量调整 |

## 4. 口径（硬）

| 指标 | 定义 | 用途 |
|---|---|---|
| `D_total` | `t_ui − t_decide`（点击停止 → 集群树终态 DOM 可见） | **产品 KPI** |
| `D_DOM_MO` | `t_ui − t_commit`（MO） | 机制 |
| `D_DOM_paint` | `t_commit → 下一帧 rAF / 独立画面` | 机制/可见性（需 H-8 自检） |
| `t_first_feedback_visible` | 点击 → 停止键/spinner/消息区首个可见变化 | 体验参考 |
| `A_main` | `t_decide → t_frame_emit` | 主进程段 |
| `B_render` | `t_frame_emit → t_ui` | 渲染段 |
| `D_commit` | `store_post → commit` | 渲染段内部 |
| `post_idle` | 停止确认首拍 → 终态帧 | 停止确认段 |

五条硬口径：①`D_total` 是产品 KPI；②p50 不可加，`D_total = A_main + B_render` 仅逐样本恒等式（≤2ms）；③同栈 paired（同实例/同 build/同 owner/同输入/交错顺序 + `order_index`）；④clean（sessions 0）/ storm（199）分池不合并；⑤observer OFF 为产品基线，ON 仅对照。

## 5. 臂

| 臂 | 内容 | 写面 |
|---|---|---|
| C0-OFF | 当前产品代码，C3 观测器 OFF，代表树 | 零改动 |
| C0-ON | 当前产品代码，C3 观测器 ON（同实例/同 ramp） | 只读插桩 |
| C2 | root 不订阅终态；per-node selector；只提交集群树子树；`driveTo`/`reconcileTerminalFromEvidence` 合并；**default OFF** | H-2 文件/区段 |
| PAINT-IND | 独立 paint observer（rAF + 独立画面）与现 mark 同采 | 只读插桩 |
| INSTR | root/subtree commit、notify 源、runId/terminalId、commit seq | H-5 只读插桩 |
| C4 | R13.5 replay（n=9，已完成，**不重跑**） | 只读 |

## 6. 批次与门（详见 topology）

- **B1a** C0-OFF vs C0-ON（代表树 21+21；2-node micro 7+7 pilot）：`D_total` paired 差 **≤15ms**；invalid 分层；identity ≤2ms。
- **B1b** 代表树 `label_count>1 / node_count≥10`，C0-OFF n≥21；与 2-node 差 **≤10%** 或声明外推边界。
- **B1c** invalid 分层（face 早退 / ui_anchor_zero / route_mismatch / 资源），判是否与快慢相关。
- **B1d** 独立 paint observer（C0-OFF 21 valid）：独立 paint vs mark **≤15ms 或 ≤5%，≥90%**；H-A/H-B/UNDECIDABLE；post-MO 224.7。
- **B1e** C2 vs C0 paired（7 对 pilot → 21 对 clean；交错）：`D_total ≥90ms`、`D_DOM_MO ≥45ms`、paint 不劣化 >15ms、不变量。
- **B1f** INSTR 随 B1a/B1e。
- **C0 storm** 仅 C0 21（压力复验；不混 clean）。

## 7. 写面（s0401）

可写：`test_reports/r16_6/**`、`.trae/documents/20261119_模块0_R16_6实施记录.md`、`.trae/specs/r16_6-dtotal-ddom-causal/**`。
限定可写（H-2/H-5）：`cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts`、`cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx`、`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（指定区段，default OFF）、`cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts`（只读插桩）、`modules/模块12_集群树可视化/src/**`（default-OFF 开关 + 只读插桩，逐文件登记）。
禁写：`public/**`、主进程 `EurekaAgentService.ts`/`ChildSessionCoordinator.ts`、桥 `u0_http_bridge.py`、核 `模块i`、`current-note.md`、任何产品默认值（nplus / camera bailout / terminal semantics）。

## 8. 红线（违反即 R16.6 失败）

- 不跑 R17；不做产品修复；不做架构级迁移；不改产品默认值；不改 nplus。
- 不重跑 R16；不宣称 R16 数据；不把 R16.6 写成产品闭合。
- 不重启共享核/桥；只读 attach；owner 前后一致。
- 不把 `D_DOM ≤60` 当产品 PASS；不把 `481.8` 当产品回归（先校准）。
- 不单换旧核当 A/B；不跨栈绝对 ms 相减；不 p50 相加；不删离群；不 retry 同号；不混 clean/storm。
- 不把 `BLOCKED`/`UNDECIDABLE` 写成 PASS。
- 时间墙：单案 ≤120s / 单批 ≤300s / step ≤30s / stall ≤30s / 资源门（avail ≥6144MB、RSS <1GB）/ finally 精确清理；F40 唯一入口；禁止按名杀。

## 9. 交付与闭合

交付：`R16_6_REPORT.md/.html`（首屏 D_total）、`R16_6_BASELINE.csv/.md`、`R16_6_DECOMP.md`、`R16_6_CAUSAL.md`、`R16_6_GATE.json`、`arms/{C0-OFF,C0-ON,C2,PAINT-IND,INSTR}/**` 九件套、`_harness/**`、实施记录（rules-6）。
闭合：B1a/B1b/B1d/B1e/B1f 各有 attempted/valid 与四值结论；GATE 给 `R17_GO / R17_NO_GO / UNDECIDABLE` + 可信 D_total + 到 300 差距 + 最小臂 + 人类裁决项；红先证 + 器械自检成立；cleanup PASS；共享面未触；未越界写。
G2 = N/A（执行线程不写 `current-note.md`；由主线程 closeout）。
