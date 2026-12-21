# R15.5g · 组级契约（收口 + R16；A 通知去重 / B nplus 默认 ON / C 可选）

> 角色：R15.5g **中层（group lead）**。**不自闭合**；最终验收归上级 / 人类。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 上游：`test_reports/r15_5f/R15_5F_REPORT.md`（D_DOM 118.2 / D_commit 96.5 / D_total 两干净样本 342.3/358.4 / p50 483.4）。
> 证据根：`test_reports/r15_5g/**`。**R16 未启动（BLOCKED：resource_avail_low）**；不跑 E4b / IS；共享面只读；`public/` / 主进程 / `current-note.md` 未写。

---

## 1. 冻结目标

| 门 | 判据 | 现状 |
|---|---|---|
| G-A（A） | `subagentState.apply` 投影同态不 notify；`driveTo`/`reconcileTerminalFromEvidence` 合并；先红后绿 | **代码 + 红绿已闭**（§3） |
| G-B（B） | `__eureka_r13_nplus` 默认 ON（显式 false 可回滚）；红先证 | **代码 + 红绿已闭**（§3） |
| G-C（C） | 仅当 A+B 后 `D_DOM > 60` 且证据支持，收窄 `useRunningDelegatedSessions` 订阅 | **未实施**（无 live 证据） |
| G-D（D_total） | `D_total p50 < 352.1`（A_clean 同输入） | **UNDECIDABLE**（live BLOCKED） |
| G-R16 | n≥21 valid、全 7 分量、干净/风暴分臂不混算、≤6 例/实例、`post_idle p95≤100`、F40、独立 offset、时间墙、不 retry | **未启动（BLOCKED）** |

## 2. 写面（s0401 归类）

| 路径 | 状态 |
|---|---|
| `test_reports/r15_5g/**` | **可写**（证据域） |
| `.trae/specs/r15-stop-scope-identity/{tasks.md,checklist.md,note.md,topology.md}` | **可写**（追加式） |
| `.trae/documents/20261119_模块12_R155g_nplus与通知去重.md` | **已写**（rules-6） |
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | **R15 写面（人类追认）**；B 缺省值 |
| `modules/模块12_集群树可视化/src/view/LabelLayer.tsx` | **R15 topology §4.1a**；B 缺省值 |
| `cherry-studio-v1.9/.../ClusterTreeTrigger.tsx` | **cherry-write-surface 行 S**；仅 `isR13NPlusEnabled` 缺省值 |
| `cherry-studio-v1.9/.../subagentState.ts`（+ 测试） | **cherry-write-surface 行 S**；A 通知去重/合并 |
| `cherry-studio-v1.9/.../useRunningDelegatedSessions.ts` | **行 S 预留（C）**；本轮未写 |
| `public/**` | **禁写** |
| 共享核/桥 8770 / 23336 / 23333 / 4096 | **只读 attach，不重启** |

## 3. 装置与资源

| 项 | 值 |
|---|---|
| offset / tag | **67** / `dev-67` |
| 实例端口 | vite **5240** / cdp **9400** / api **23400** |
| 专属桥 / 隔离核 | **8777** / **23339** |
| userData | `instances/dev-67/userData` → junction → `r15_5g/arms/<arm>/userData` |
| 臂 | `clean`（sessions=0、F02R9B=0）· `storm`（199 sessions、F02R9B=1） |
| 墙 | 单案 ≤120s / 整轮 ≤300s / step ≤30s / stall ≤30s；无 retry |
| 资源门 | spawn 前 avail ≥6144MB；readiness 时 avail <6144 ⇒ `BLOCKED`，立即清场 |
| 清场 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；禁止按名杀 |

## 4. 止损

1. A+B+C 后 `D_total` 仍 >352.1 或 R16 不达标 → 照实汇报，不伪造、不无界迭代。
2. 资源门 `BLOCKED` / 器械自检不成立 / 超墙 → 该批证据不作产品红绿；按四值记账。
3. 需改 `public/` / 契约 / 主进程 / 共享面 → 停手上报。
