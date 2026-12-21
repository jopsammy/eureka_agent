# R17-A spec — D_total < 300ms 产品接线与逼近物理下限

> 四锚之一（定形面）。执行前必读；缺本文件 = 未进入执行。
> 语义上游：`.trae/documents/20261119_模块0_R16_6_Dtotal攻坚与D_DOM根因补刀指导.md`（§0 冻结前提沿用）；
> 结论上游：`test_reports/r16_6/R16_6_GATE.json`（`UNDECIDABLE` / `R17 NO_GO`）与 `R16_6_REPORT.md`。
> 人类裁决（2026-11-19，R17-A 授权）逐条落在 §1；R17-A2 续批落在 §8。

---

## 1. 人类裁决与冻结前提（R17-A，不得重开）

| # | 冻结项 | 含义 |
|---|---|---|
| **R17-1** | **R16.6 停止**，不再以「fixture 核真值补测量」推进（G1 否决）。 | fixture 代表树路线作废；不得再把 `rep_tree_trim` 的 kernel 会话合成补进去当产品证据。 |
| **R17-2** | **R17 直接进入产品接线**（不是实验臂）。 | C2 从 default-OFF 实验开关改为**产品默认 ON**；允许改产品（renderer）。 |
| **R17-3** | **C2 目标 = 产品默认 ON**。 | 不是「开一个开关看效果」，而是把 root 终态订阅收窄 / per-node selector / notify 合并做成产品常态。 |
| **R17-4** | **产品 KPI = `D_total` < 300ms**（首屏）。 | `D_DOM` / paint / stop-button 仍是手段与体验参考，不得倒置。 |
| **R17-5** | **小优化不回滚**：只有「正确性/不变量失败」或「负收益（同栈 paired 中位恶化）」才回滚对应改动。 | 每轮增益必须记录；正增益即使小也保留。 |
| **R17-6** | **最大限度逼近物理下限**。 | 目标 `<300ms`；同时对 `A_main` / 核终态段的下限做分解与逼近，剩余差距如实报。 |
| **R17-7** | **真实产品树 = 新 root + 现场生成多级子代理**；`node_count≥10`、`label_count>1`；**不用 R16.6 fixture 投影**。 | 树必须由真实内核会话 + 真实委派登记构成。 |
| **R17-8** | **写面**：`public/`、核、桥、主进程（`EurekaAgentService.ts` / `ChildSessionCoordinator.ts`）**不擅改**；确需动主进程/核/桥 → **先返回闸门包**，不得先斩后奏。 | 不重启共享核/桥；共享面只读 attach。 |
| **R17-9** | 密钥：`D:\eureka_agent\deepseekapi.md` 可用；配置已注入，**不复制/不输出密钥**。 | 真实 provider 模型 ID 固定 `deepseek-flash`（v47）。 |
| **R17-10** | **不伪造**：新 root 无法稳定 ≥10 节点、或产品接线不变量失败 → 如实 `BLOCKED` / `UNDECIDABLE`；不得把 fixture/micro 冒充产品树。 | 四值判定；器械自检不成立不判产品红/绿。 |

沿用 R16.6 §0 未变前提：无物理墙（R13.5c `D_total 352.1`、R11 `317.8`、R10 `363.4` 为已发生事实）；`D_DOM = t_ui − t_commit`（`t_ui` = MutationObserver 任务末投递）；最强解释链 = 终态事实 → 5×notify → app 全局 render → MO 任务末；R16.6 未闭合项（代表树锚定、post-MO、C2 未取得 paired）。

---

## 2. 目标（可判定）

| # | 目标 | 判据 |
|---|---|---|
| **G-1** | 产品接线落地且默认 ON | 三个文件接线 + `readC2` 缺省 true（可单行回滚）；类型检查通过；单元测试通过 |
| **G-2** | 真实代表树成立 | 新 root + 现场多级子代理，`node_count≥10` 且 `label_count>1`，至少 **1 个 valid 代表树样本**（`t_ui` 有值、器械自检成立） |
| **G-3** | 可信产品基线（C0） | 同栈、`observer OFF`、代表树、`n≥21 valid`；`D_total` p50/p95/min/max/mean |
| **G-4** | C2 paired 增益 | 同栈交错 paired，`n≥21 valid`（先 7 对 pilot）；报告 `D_total` / `D_DOM` / `D_commit` / `A_main` / `B_render` 逐项 |
| **G-5** | 产品 KPI | `D_total` p50 **< 300ms**（clean；代表树）→ `PASS`；未达则报剩余差距与物理下限估计 |
| **G-6** | 正确性/不变量 | terminal=1、DOM flip=1、无重复节点、exactly-once、`layout_hash/label_count/node_count` 可比；任一项失败 → 对应改动回滚 |
| **G-7** | 交付 | R17 HTML/MD 报告（首屏 `D_total`）、基线/分解/因果/GATE、arms 九件套、实施记录、台账 |

**非目标**：不做架构级迁移（Worker/Canvas/offload）除非分解证据表明是唯一剩余项并经人类裁决；不改 `nplus` 等既有产品默认值；不做 R18；不写 `current-note.md`（主线程 G2）。

---

## 3. 口径（硬）

| 指标 | 定义 | 用途 |
|---|---|---|
| `D_total` | 点击停止 → 集群树终态 DOM 可见（`t_ui`） | **产品 KPI（首屏）** |
| `A_main` | 点击 → 主进程终态帧 | 主进程段 |
| `B_render` | 终态帧 → `t_ui` | 渲染段 |
| `D_commit` | store 写入终态事实 → React commit | 渲染段内部 |
| `D_DOM` / `D_DOM_MO` | `t_commit → t_ui`（MO） | 机制 |
| `D_DOM_paint` | `t_commit → 下一帧 rAF/独立画面`（需自检） | 机制/可见性 |
| `t_first_feedback` | 点击 → 首个可见反馈 | 体验参考 |
| `post_idle` | 停止确认首拍 → 终态帧 | 停止确认段 |

**六条硬口径**：
1. `D_total` 是产品 KPI；`D_DOM` 是手段，不得倒置。
2. `p50` 不可加；`D_total = A_main + B_render` 只作**逐样本恒等式**（容差 ≤2ms 或文档化）。
3. **同栈 paired**：同实例、同 build、同 owner、同输入、交错顺序；记 `order_index`。
4. **clean / storm 分池**：clean = sessions 0；storm = 199（R15.5g 标准）；不合并。
5. **observer OFF 为产品基线**；ON 只作对照（ON/OFF 差 >15ms 时绝对目标必须用 OFF）。
6. **invalid 不计分母**；报告 attempted / valid / invalid 分层；**不 retry 同号**。

**停止语义固定（R17-A 实测澄清，沿用 H4 口径）**：
- **产品 KPI 的「点击停止」= 输入栏停止/pause（root stop-all，`abortAgentSession`）**，与 H4「点击停止→终止可见」同义。
- 产品事实：**根节点无 terminate 动作**（根 = 主会话自身）；子节点 terminate（`terminateNode(id,'subtree')`）是另一种机制，**只作辅助对照，不作产品 KPI**。
- 因此代表树样本必须在 `node_count≥10 ∧ label_count>1 ∧ root 仍 busy（可 pause）` 的条件下触发 root 停止。

---

## 4. 正确性不变量（C2 改动必须保持）

| # | 不变量 | 检查方式 |
|---|---|---|
| I-1 | `terminal` 事实每样本恰好 1 次 | 事件/账本计数 |
| I-2 | 终态 DOM flip 恰好 1 次（目标节点） | MutationObserver 记录翻转序列 |
| I-3 | 无重复节点（同 id 不重复渲染） | DOM `data-cluster-node` 去重 |
| I-4 | exactly-once（同一终态事实不重复 commit/通知副作用） | commit 计数 + 账本 |
| I-5 | `layout_hash` / `label_count` / `node_count` 在 C0/C2 臂间可比 | 同输入树型 |
| I-6 | `runId` / `terminalId`（有值或 `null+reason`） | 证据字段 |

---

## 5. 写面与回滚（s0401 判定）

| 路径 | 判定 | 约束 |
|---|---|---|
| `.trae/specs/r17-dtotal-under-300/**` | `ALLOWED`（工程交接锚点） | 四锚 + note 格式合规 |
| `test_reports/r17/**` | `ALLOWED`（证据域） | F40 九件套；失败如实 |
| `.trae/documents/20261119_模块0_R17实施记录.md` | `ALLOWED`（rules-6 模板） | 四章 + frontmatter |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts` | `ALLOWED`（R17-A / H-2 授权） | 仅 root 终态订阅收窄 + 逐 node 过滤 + 合并 notify 区段；单行/区段回滚 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx` | `ALLOWED`（R17-A / H-2 授权） | 仅 root 消费区段（`useRunningChildSessions` 调用）；回滚=删第二参数 |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | `ALLOWED`（R17-A / H-2 授权） | 开关默认值一行 + C2 读取面区段；新增读面不改既有 `driveTo`/`apply` 语义 |
| `cherry-studio-v1.9/src/renderer/src/**/__tests__/*` (上述三处) | `ALLOWED` | 新增/扩展测试与不变量用例 |
| `cherry-studio-v1.9/src/main/**`、`modules/模块i*/**`、`u0_http_bridge.py` | **`BLOCKED`** | 需改 → 先返回闸门包（证据 + 选项 + 待决问题） |
| `public/**` | **`BLOCKED`** | 契约变更走 s0601 |
| `current-note.md` | **`BLOCKED`**（执行线程） | 主线程 G2 closeout |
| `nplus` / camera bailout / terminal semantics 默认值 | **冻结** | 不改 |

**回滚条件（只此两类）**：
1. **正确性/不变量失败**（I-1..I-6 任一）→ 回滚对应改动区段。
2. **负收益**：同栈 paired 中位 `D_total` 恶化（或目标段未改善且引入可测劣化）→ 回滚该区段。

除上述外，正增益（含小增益）**一律保留**。

---

## 6. 时间墙、器械与资源（不可协商）

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）；禁止直跑探针/vitest/playwright 产生闭合证据。
- 单案 ≤120s；单批 ≤300s；step ≤30s；stall ≤30s；资源门 `avail≥6144MB` 且本进程 RSS <1GB；finally 按自起 PID 树精确清理；禁止按名/端口模糊杀。
- 无窗旗标（py `creationflags=0x08000000`；node `windowsHide`）。
- offset 领用登记；共享核/桥只读 attach、不重启；owner 漂移 → `BLOCKED`。
- 器械自检：MO/attrs 命中 >0；commit seq 非 null 或 `null+reason`；terminal ingress >0；PID/端口 owner 一致。
- 红先证：每新增/修改判据先 `AssertionError` 反事实，再正向通过。
- 四值：`PASS / FAIL / BLOCKED / UNDECIDABLE`；器械自检不成立 → `UNDECIDABLE`，不得报产品红/绿。

---

## 7. 闭合标准（谁判）

| # | 条件 | 证据落点 | 判定者 |
|---|---|---|---|
| C0 | 四锚齐备且互不冲突 | `.trae/specs/r17-dtotal-under-300/**` | group lead 自检 |
| C1 | 产品接线默认 ON + 测试通过 | `test_reports/r17/arms/c2/**` + 测试输出 | 独立复核（GN-004） |
| C2 | 真实代表树 valid ≥1（≥10 节点 / >1 label） | `test_reports/r17/tree/**` | 器械自检 + 独立复核 |
| C3 | C0 基线 n≥21 valid | `test_reports/r17/baseline/**` | 独立复核 |
| C4 | C2 paired n≥21 valid + 不变量 | `test_reports/r17/paired/**` | 独立复核 |
| C5 | `D_total` < 300ms 判定 | 报告首屏 + GATE | 人类 [V] |
| C6 | 报告/GATE/arms/实施记录/台账齐 | `test_reports/r17/**` + `.trae/documents/20261119_模块0_R17实施记录.md` | 独立复核 |
| C7 | 爆炸半径：未越界写 | GATE `write_surface_check` | 独立复核 |
| **G2** | 主线程 closeout 同步 `current-note.md` | `current-note.md` | 主线程（**非本执行线程**） |

`C0–C7 + G2 = 全局闭合`；本执行线程只能宣称「R17-A 组级交付」，不得宣称全局闭合。

---

## 8. R17-A2 追加范围（2026-11-19 人类续批；不重开 §1 冻结项）

| # | 追加项 | 判据 |
|---|---|---|
| **A2-1** | **root-stop-all 产品可见终态标记**：root 节点消费 root 终态事实，渲染可达终态（`data-state=cancelled/failed` + 可见文案）。不是 fixture、不是只改探针。 | 红先证：修复前 root 在 stop-all 后无终态可观测 → `AssertionError`；修复后 `data-state` 翻转 1 次且文案可见 |
| **A2-2** | **`t_ui` 产品定义保持**：`D_total = 点击停止（输入栏 pause / stop-all）→ 集群树终态 DOM 首次可见`。`t_ui_root` 由 A2-1 提供；`t_ui` = `min(首个 root 终态 flip, 首个非 root 终态 flip)`。 | GATE/报告必须双报 `t_ui_root` 与 `t_ui_first_nonroot`，并声明采用值 |
| **A2-3** | **主进程终态时间戳**：优先消费既有只读字段（`SubagentTerminalRawValue.atMs` / `terminalProjection.confirmedAt`）计算 `A_main = t_main − t_click`、`B_render = t_ui − t_main`；确需新增字段才改主进程（只读、additive），**不改桥/核语义**。 | 逐样本恒等式 `|D_total − (A_main+B_render)| ≤ 2ms`；字段缺失须 `null+reason` |
| **A2-4** | **采样窗口扩宽（测试实例可配，无源码改动优先）**：`EUREKA_LEASE_TTL_MS` / `EUREKA_TASK_MAX_DEPTH` / `EUREKA_MAX_TOOL_ROUNDS` 已存在 env 旋钮（`session/config.py:138`、`builtin_tools.py:249`、`config.py:146`）；R17 隔离 kernel 启动时注入并在证据中记录 readback。 | 注入值可读回；root-stop gate 命中率显著提升（目标 ≥2/3） |
| **A2-5** | **代表树 n≥21 valid + C0/C2 同栈 paired**（真实新 root + 现场多级子代理，禁 fixture/aux 替代）。 | n≥21 valid；invalid 分层；不 retry 同号 |
| **A2-6** | **性能迭代**：按 `A_main/B_render/D_commit/D_DOM/build/label` 逐项压；正收益（含小）保留，仅正确性/不变量失败或负收益回滚；记录累计增益。 | 每轮前后值 + 是否保留 + 理由 |
| **A2-7** | 产品改动默认生效（C2 ON 保持）；每项保留单行/区段回滚；测试 + 红先证 + 不变量。 | 回滚说明 + 测试证据 |

**A2 写面**：renderer（`useClusterTerminalFacts.ts` / `ClusterTreeTrigger.tsx` / `terminalFacts.ts` / `subagentState.ts` / `useSubagentRunning.ts` / `AgentChat.tsx` 及 `__tests__`）；主进程仅只读 additive 时间戳（如既有字段够用则零改）；`test_reports/r17/**`。**仍禁写** `public/**`、核/桥源码（env 注入不算改源码）；核/桥若要改源码 → 闸门包。

---

## 9. R17-A3 追加范围（2026-11-19 人类续批「全部批准、能继续就打」）

| # | 追加项 | 判据 |
|---|---|---|
| **A3-1** | **G-LEASE-WIRE（核 additive）**：`session/server.py::_start_inline_gateway` 增加 `lease_ttl_ms` 形参并传 `WriteGateway(..., lease_ttl_ms=config.lease_ttl_ms)`；**默认 30000 不变**；`EUREKA_LEASE_TTL_MS` 仅测试实例使用；不改 fencing 语义、不改 `lease.py` 硬默认。 | 红先证（默认路径不变 + env 路径生效）；`aep_lease.expires_at_ms − acquired_at_ms` 反映注入值；8/13 `lease_expired` 消失或显著下降 |
| **A3-2** | **只读 commit 标记**：为 `D_commit` / `D_DOM` 补只读 mark（不改变业务语义）；renderer 侧优先；确需主进程/桥只读插桩。 | `commit_seq`/`commit_at` 有值或 `null+reason`；mark 无副作用；红先证 |
| **A3-3** | **n≥21 valid + C0/C2 paired**：真实新 root + 现场多级子代理；gate `node≥10 ∧ label≥2 ∧ root busy`；clean；不 retry 同号；invalid 不计分母。 | 每臂 n≥21 valid（或如实报实际 n + BLOCKED） |
| **A3-4** | **性能迭代（主刀 B_render）**：`B_render` 当前 243–450ms；逐项 build/label/D_commit/D_DOM；正收益（含小）保留；仅不变量失败/负收益回滚；记录累计增益。 | 每轮前后值 + 保留/回滚 + 理由；目标 `<300ms` |
| **A3-5** | **KPI**：`D_total` 首屏；`t_ui=min(root, first nonroot)` + root marker 按人类已批准记录；root/child 分项如实；child-stop 不冒充。 | 双报 + 采用值 + 判定 |
| **A3-6** | 产品默认：C2 ON、root marker 保留；单行/区段回滚；测试 + 红先证 + 不变量。 | 回滚说明 + 证据 |

**A3 写面**：`modules/模块i_EurekaProkaryon/session/server.py`（仅 additive 传参，默认不变）；renderer（只读 commit mark）；`test_reports/r17/**`。**仍禁写** `public/**`、`event/lease.py` 默认值、桥、`current-note.md`。共享核/桥不重启；测试实例隔离。
