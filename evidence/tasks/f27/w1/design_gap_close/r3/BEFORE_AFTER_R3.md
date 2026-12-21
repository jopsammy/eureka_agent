> ⚠️ **本文件已被 r4 / r4b 回滚或替代（2026-11-03 追加指针，P2-3）**
> 本文记录的 ③-01 **入口 chip 呼吸**部分的 AFTER 态已由 **r4** 回滚（实现面 = 根立方体 preparing 呼吸），
> 呼吸机制由 **r4b** 修正为「fill-opacity 通道 ×1.30（0.08 → 0.104，低位 0.896）」。
> ③-05（淡入 120ms / 首帧 ≥0.6）部分不受影响，仍然有效。
> 本文仅作历史留痕，**不得作为当前实现依据**。

# r3 BEFORE → AFTER 对账

> 对照设计：`CP_V_DESIGN.md` §4.1（`REAL_FADE_IN_MS=120` / 首帧 ≥0.6）、§5.4（ghost 同帧移除 + real 淡入）、§8.1（锚点）、SUP-R9-01 / SUP-R9-05。

## 一、③-05 真实节点过渡：700ms grow → 120ms fade

| 维度 | BEFORE | AFTER |
|---|---|---|
| 常量 | `CLUSTER_GROWTH_MS = 700`（节点动画直接复用） | `REAL_FADE_IN_MS = 120`；`REAL_FADE_IN_FIRST_FRAME_OPACITY = 0.6`（`CLUSTER_GROWTH_MS=700` **保留**，仅服务既有连接轨 700ms 生长标记窗口） |
| keyframes | `clusterGrowIn`：`0% transform scale(.62) translateY(7px); opacity: 0` → `55% opacity:1` → `100%` | `clusterFadeIn`：`0% opacity: 0.6` → `100% opacity: 1`（无 scale / translate） |
| CSS | `&[data-cluster-growth='1'] > svg { transform-origin: 50% 95%; animation: clusterGrowIn 700ms … }` | `&[data-cluster-growth='1'] > svg { animation: clusterFadeIn 120ms cubic-bezier(0.2,0.7,0.2,1) 1 both }` |
| 首帧 opacity | **0**（判据红） | **0.6**（前 2 帧 ≥0.6；判据绿） |
| reduced-motion | Stage 媒体查询 `animation:none !important` ⇒ opacity 1 | 同左 ⇒ 首帧 1.0（满足「0ms + 首帧 1.0」） |
| 连接轨动画 | `clusterRailGrow` 700ms | **不变**（任务约束：不顺手改其它动画） |
| add-only 锚点 | `data-cluster-growth-ms=700` | 新增 `data-cluster-fade-ms=120` / `data-cluster-fade-first-opacity=0.6`；`data-cluster-growth-ms` 仍为 700（轨窗口，语义未变） |

**离线判定**：computed `animation = "… 120ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both"`；keyframes 0% opacity = 0.6。**live 仍需**：真实替换瞬间的前 2 帧 `getComputedStyle(svg).opacity` 逐帧采样（S2-C15 的 `window=first_2_frames_after_swap`）。

## 二、③-01 入口呼吸：preparing 不呼吸 → 呼吸

| 维度 | BEFORE | AFTER |
|---|---|---|
| 派生 | `data-cluster-tree-breathing={active ? 'true':'false'}` | `breathing = deriveEntryBreathing(active, phase) = active \|\| phase==='preparing'` |
| preparing / active=false | `breathing=false`，`IdleDot` 静态 | `breathing=true`，`IdleDot` + 既有全局 `animation-pulse`（不新增 keyframes / 不新增指示器） |
| working / active=false | `false`，静态 | **`false`**（不变） |
| idle | `false`，静态 | **`false`**（不变） |
| active=true | `true`，`RunningPulse` | **`true`，`RunningPulse`**（不变） |
| `data-cluster-tree-trigger` | `active ? 'active' : 'idle'` | **不变**（活动态只由 `clusterActivity` 决定） |
| `data-cluster-tree-idle` | `active=false` 时存在 | **不变**（preparing 不是「running 活动」） |
| `data-subagent-running` | 仅 active 时由 `RunningPulse` 输出 | **不变**（preparing 不渲染 `RunningPulse`，不伪造运行指示） |
| add-only 锚点 | — | `data-r9-entry-breathing="true"` |
| `clusterActivity` | — | **零改动**（running 子会话判定不变） |

**为何不用 `RunningPulse` 承担 preparing 视觉**：它硬编码 `data-subagent-running="true"`（`RunningPulse.tsx:38`），在无 running 子会话时输出会污染 WP-C「idle/非活跃 ⇒ 无 running 指示器」判据；且该文件不在 `AGENTS.md §4.2.1` 列名面内，不能改其属性。改用既有全局 `animation-pulse`（`assets/styles/animation.css`）＝同一呼吸视觉、零新增动画。

## 三、受影响样例清单（`CP_V_SAMPLES_V2.json`）

| 样例 | 受影响判据 | 离线状态 | 仍需 live |
|---|---|---|---|
| **CPV-S2** slow-path | **S2-C15**（真实节点淡入首帧 opacity ≥0.6，`computed_style`，`first_2_frames_after_swap`） | 离线 DOM/CSSOM：animation=120ms、keyframes 首帧=0.6 ⇒ **实现层转绿**（V2 中 `static_expect:"red"` 是改前快照，未改写判据文件） | ✅ 需要：真实替换后前 2 帧逐帧 opacity |
| CPV-S1 fast-path | 根相位上下文（`data-r9-root-phase` / entry chip） | 呼吸派生不改变任何 S1 判据 | 呼吸视觉未单独入 S1 判据；live 观察可选 |
| CPV-S2 slow-path（其余） | ghost 显形 / 同帧替换 / 不跳位 | 未改动（ghost 语义零改动） | 原样依赖 live |
| CPV-S9 non-delegation | entry phase / 无真实子节点 | 呼吸不影响判据（未委派 ⇒ phase 非 preparing） | 原样依赖 live |
| CPV-S10 reload-no-preparing-flash | reload 后不得 preparing 闪帧 | 呼吸不影响 phase 派生（`deriveRootPhase` 零改动） | 原样依赖 live |

> 呼吸相关：V2 的 126 条判据中**没有** `data-cluster-tree-breathing` 直接判据；本轮新增 `data-r9-entry-breathing` 为 add-only，不改变既有判据集合。

## 四、未执行 / 预存在观察

- `test_reports/f27/w1/design_gap_close/run_probe.py` **本批未重跑**：其 `SOURCES` 中模块12 路径为乱码字面量（`ģ��12_��Ⱥ�����ӻ�`），`os.path.isdir` 为 false（预存在缺陷，不在本叶授权面内修复）；该脚本只做静态 token 扫描，不构成 S2-C15 的 computed-style 判据。
- `CP_V_SAMPLES_V2.json` **未改写**（判据快照归证据域 owner）；本批只在 `SUP_R9_DISPOSITION.md` 更新 01/05 状态并保留原文引文。
