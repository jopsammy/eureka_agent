# W1-β R9 拓扑优化提案（策略优化 subagent · 只读）

> 角色：W1-β R9 策略优化 subagent（只读）。**未改任何代码 / `public/` / 配置；未重启 dev / 核 / 桥；未杀进程；未发起 live 注入。**
> 输入：主线程草案 `20261027_模块0_W1beta_R9拓扑与串并行规划.md`、`f27/ledger/r9_survey.md`、四份 R9 调研、`current-note.md` 七字段、f27/f34/f36 四锚（重点 tasks 段）、`AGENTS.md §4.15/§4.16/§4.17`、`rules-7 §十一`、`rules-0 §四-4`。
> 本文是**提案**，不是执行记录；**不宣称任何闭合**，不替代 GN-004 审查与人类批准。
> 现场核对（本轮实测，2026-10-27）：baseline dev 在跑（vite `5173` pid 28224 / CDP `9333` / api `23333`）；共享核 `4096` pid 13552；桥 `8770` pid 8896；**offset 14（5187/9347/23347）全部 free**；offset 15（5188/9348/23348）全部 free；`avail=13398MB` / `total=28357MB`；当前 dev 栈 node+electron `RSS≈859MB`。

---

## 〇、结论先行

1. **草案的分层总体成立（保留），但有 4 处必须改**：① `Infra train` 组不成立（无组级产物、无共享窗口，属空壳层，§4.17-1）；② `G3` 的 `C1/C2/C3/C4` 与 `ClusterTreeTrigger.tsx` 形成**三方撞单写文件**；③ `G4` 把「探针编写」与「live 执行」混为 V1–V5，浪费并行宽度；④ **根「准备中」不能做成 SubagentState**（会撞 `public/schema/subagent/subagent_state.schema.json` 九态契约），只能是 VM 呈现字段。
2. **`Module12` 恢复不必全量进关键路径**：**最小可行子集 6 文件**（`turnTimeline`(A) / `turnContinuation`(C ~10行) / `domain/index`(B) / `clusterTree`(A) / `time`(C ~15行) / `workTime`(C ~25行)）即可开写；**推荐子集 16 文件**（把 9 个 A 类逐字拷贝 + `state/arbitration/rootInput/index` 四个 B 类落盘，**只留 `clusterIso`(B) 与 `clusterIsoLayout`(C ~60行) 两个 shim**）——多花 ≈0.7 pd 换 `domainParity` 可跑 + view 侧类型恢复。**高危 `clusterIsoLayout` 与全量 build 解冻移出 R9**。关键路径由草案 2.5–3.5 人日压到 **≈1.1–1.6 天**（6 文件档 1.1–1.4 / 16 文件档 1.3–1.6）。
3. **`ghost` 不值得作为主反馈，但值得保留为「慢路径保险」**：T2→T3 仅 38–150ms，T3→start 帧再加一次 `isRestoredSubagentStart` HTTP，**观测窗口约 40–200ms**。改用**揭示延迟（reveal-delay=150ms）+ 最小驻留（220ms）**，即「只有真正慢了才出现」——这本身就是人类预授权的「按数据降级」，且不需要人工切档。**T0→T4 的真实空洞是 0→10s（非 2.2s）**，必须由根相位 + 入口按钮相位承担（草案漏了入口按钮）。
4. **`intent` 帧不需要 s0601**：`subagent-start` 本身不在 `public/schema/`（仅被 blackbox schema 描述引用），intent 与之同级，属 cherry 内部帧；登记于单一 TS 类型 + 双向契约测试即可。草案「若被判为 public 契约则走 s0601」的悬置可以关闭。
5. **`MessageBlockStatus.CANCELLED` 应加，作为 cherry 内部枚举（非 public）**；但根修不止于此：`blockStatusOfState('cancelled')` 目前返回 `'failed'`（`subagentState.ts:357-363`），`stateFromBlockStatus` 无 `'cancelled'` 分支（`:196-221`），`terminalBlockStatus` 把 cancelled→FAILED（`subagentTerminal.ts:107`），`subagentCallbacks` 把 cancelled 归入 eventFailed（`:437-448`）——**四处都要改，缺一处就复发**。
6. **防御必须做，但落点应是「投影不 throw」而不是「到处 try/catch」**：`ingestBlockStatus`（观测/投影）遇到终态互斥应 **log + no-op**；`driveTo`（显式转移）保持严格。这样一次修掉整类问题，且不削弱证据门。
7. **`f36` 不进本波实机**：其剩余价值是 W7 锚点 + GN-004 T3（纯文书，可立刻并行）+ 需要重启共享核/桥的 live（跨支线协同、影响 baseline）。**文书叶保留，live 另开窗口**。
8. **`f34` 只并入「终止链 live 槽」**（与 R9 V4/R8 E2/E4 共用同一窗口与断言），其实现叶 `R2-4` 可离线并行；**闭合并入需人类单独裁**（不默认并入 R9 闭合）。
9. **验证要拆成三件**：通道 A 汇总（无装置）/ 探针编写（无装置，W0 即可开）/ live 指挥（独占 offset 14，串行队列）。草案把三者打包进 G4，导致 W2 一天内塞 3 套 live，违反 ≤5min/轮与单窗口串行的现实。
10. **GN-004 T2 必须前移到 live 之前**（草案放在 V5 之后）——live 轮次昂贵（≤5min/轮、真实模型花费），先审再烧。
11. **CP-V（视觉 [V]）应在 T0 末做设计闸**，不要等实现完（R5 史证：2026-10-24 人类判「差异巨大」整批重做）。R9 新增了「根相位 / ghost」两种视觉语义，属 V10.3 之外的新增状态，必须先裁再写。
12. **资源上限（本机当前）**：`avail 13398MB` 下，**单 dev + 4 个 subagent** 是安全宽度（≈6.2GB，余 ~7.2GB）；**双 dev + 2 subagent** 是 live 高峰上限（≈7.9GB，余 ~5.5GB，已贴 6144 门）；**双 dev + 3 subagent 不可**。offset 14 足够；offset 15 仅在 avail ≥15.5GB 且 live 是瓶颈时启用。

---

## 一、逐条对照草案（保留 / 修改 / 否决）

| # | 草案条目 | 判定 | 理由与替代 |
|---|---|---|---|
| 1 | §3.1 主线程只做人类门与调度、不发叶 | **保留** | 符合 `rules-7 §十一` 与 f32 事故纠正口径 |
| 2 | R9 group lead（组级契约 + live 窗口 + 集成 + closure matrix + GN-004 T2） | **保留（收窄）** | R9 lead 的必要性来自**组级契约**：id 空间解析器 / 取消词表 / 相位机 / 开关清单 / closure matrix。但 **GN-004 T2 不由 lead 自办**（独立审查必须外部） |
| 3 | G1 = P0 崩溃修复（作为「组」） | **修改** | P0 是**单叶**（6 文件 + 测试 + 红绿），无下游组级产物 ⇒ 直派叶，不建层（防空壳）。V1 live 归 VERIFY 组，不归 G1 |
| 4 | G2 = module12 恢复组（B1→B2→B3→B4 严格串行） | **修改** | 组本身成立（共享「恢复基线 + dist 对账 oracle」），但**串行链过长**：B3 的 3 个 view 测试不依赖 domain，可立刻并行；**B4 拆成 B4a（R9 门：子集 typecheck 基线 + 子集测试）与 B4b（build 解冻，移出 R9）** |
| 5 | G3 = 预委派 + 跨回合组（C1/C2/C3/C4） | **修改（关键）** | ① `C1/C3/C4` 三方都要写 `cherry/.../ClusterTreeTrigger.tsx`（相位源、回合过滤、HUD、VM 装配全在该文件）⇒ **该文件必须声明单写者 = 「宿主接线」叶，最后执行**；② `C4` 名为「domain 集成」不实：usage/instance 语义可全部落在 cherry VM 装配 + 一个纯函数，**不需要改 domain**（见 §七）；③ `C2` 与 `f34 R2-4` 同写 `EurekaAgentService.ts` ⇒ 串行 |
| 6 | G4 = 验证组（V1–V5 五个叶） | **修改** | 组成立（共享 offset 14 + 证据格式），但叶划分错：live 是**串行队列**不是并行叶。改为 `V-A`（通道 A 汇总）+ `V-P`（探针编写，无装置）+ `V-L`（live 指挥，串行 V1→V2a→V2b→V3→V4） |
| 7 | 顶层 `W1-β Infra train`（I1 f34 / I2 f36） | **否决（作为组）** | 二者无组级产物、无共享窗口（f36 要重启共享面，f34 要 R9 的 offset 窗口）⇒ 违反 §4.17-1「组级语义层正类」，是典型空壳层。**拆为**：`DOC` 叶（f36 W7 文书 + GN-004 T3 送审）、`X-1` 叶（f34 R2-4 实现，可选）、f36 live 移出本波 |
| 8 | S0/S1/S2 三态两语义（根准备中 / birth intent ghost / 真实节点） | **修改** | 语义分层对，但**「态」的落点错**：S0 若写成 `SubagentState` 会撞 public 九态契约。改为 **VM 呈现字段 `rootPhase`**（4 值：`preparing/delegating/working/idle`），`node.state` 仍取九态之一；ghost 也不是状态，是「`state=requested` + `synthetic:'intent'`」呈现标记 |
| 9 | 自适应 ghost：P95<300ms 默认不显示 | **修改** | 直接做「**揭示延迟 + 最小驻留**」比「先标定再切档」更省一步：`reveal=150ms` 时，<150ms 的 gap 天然不出现（无闪烁），只有慢路径才显形；P95 只作为「是否把 reveal 调到 0」的依据 |
| 10 | intent 事件落点：cherry `EurekaAgentService.handleSubagentStart` 顶部（登记前） | **保留（补两点）** | ① **必须仅对 `subagent.kind==='task'` 发**，否则治理 spawn 也会出 ghost；② 建议同步把 `isRestoredSubagentStart`（`:1826-1829`）与 `registerChildSession`（`:1805`）**并行化**，既缩短 T3→start，也让 intent 能带 `restored` 而不再拖延迟 |
| 11 | intent 是否属 public 契约 / 是否 s0601 | **否决「需要 s0601」** | 实证：`public/schema/` 无 `subagent-start`（只在 `blackbox/snapshot.schema.json` 的描述里被引用）。intent 同级 ⇒ cherry 内部帧。唯一纪律：**单一 TS 类型 + 生产/消费两侧契约测试 + 非法载荷双拒绝**（rules-3 §五 精神，不落 public） |
| 12 | 跨回合 A：origin 保留 + usage 实例/边 | **保留** | 与 H3=D 一致、archive 交集=0 天然满足（实例 id 不同） |
| 13 | usage 第一版 = renderer 扫 task tool block `arguments.task_id`（直接子） | **保留（补 2 条实现纪律）** | ① 必须同时吃「object 形态」与「JSON 字符串形态」的历史 block（否则历史回合静默 0 命中）；② **同一回合内多次使用同一 child 合并为一个实例**（否则与 `mergeDelegatedSessions` 去重、HUD 计数打架） |
| 14 | P0 = 统一词表 + 防御 + 局部边界 + 红先证 | **保留（补完根修闭环）** | 根修不是 3 处而是 **6 处触点**：枚举（`newMessage.ts`）+ 三处词表映射（`blockStatusOfState` / `stateFromBlockStatus` / `terminalBlockStatus`）+ finish 分支（`subagentCallbacks`）+ 集群动作裸串（`useClusterTreeActions`）；防御落点改为 `ingestBlockStatus` 内部 no-op（见 §八） |
| 15 | module12 路线 B1→B2→B3→B4（A 类/B 类/C 类全量） | **修改** | 全量恢复 2.5–3.5 人日**可信**，但**不该在 R9 关键路径上**；R9 只需 6–15 文件子集（§七）。`clusterIsoLayout` 留 shim（运行期仍走 dist），build 解冻另开批 |
| 16 | 批次 W0(0.5d)/W1(1d)/W2(1d)/W3(0.5d) | **修改** | 方向对、粒度粗：W2 把 3 套 live 压进 1 天且未计探针编写；且「B4→C4」被误放进关键路径。改为 6 个时段 + 显式门（§十.2） |
| 17 | 关键路径 B1→B2/B3→B4→C4→V3/V5（2.5–3.5 人日） | **否决（过长）** | 优化后 ≈1.1–1.4 天（§三） |
| 18 | live 独占 offset 14；baseline 保留人类 | **保留** | 已实测 5187/9347/23347 free；须在 `test_reports/instances/OFFSET_REGISTRY.md` append 登记，运行期以 `runtime_ports_dev-14.json` + 实际 owner（IPv4/IPv6 双栈去重）为准 |
| 19 | 验证：通道 A 清单 + 通道 B 判据 | **保留（补假绿清单与注入装置）** | 见 §九；**ghost 在 40–200ms 窗口不可自然观测 ⇒ 必须加 test-only 延迟注入**，否则该判据恒绿（器械假绿） |
| 20 | 人类批准点 1–5 | **修改** | 第 4 条（intent 是否 s0601）可删；新增「根相位不进状态契约」「子集恢复 vs 全量」两裁（§十-6） |

---

## 二、分层与组级语义层审查

### 2.1 写面冲突矩阵（实测文件 + 行号）

| 写面 | 单写归属 | 其他方处置 | 冲突实况 |
|---|---|---|---|
| `cherry/.../pages/agents/components/ClusterTreeTrigger.tsx`（1259 行；`rootStateOf:493`、`buildHostClusterTree:556-581`、回合过滤 `790-812`、HUD `832-858`、VM `872-889`） | **P-4 宿主接线（最后执行）** | P-1/P-2/P-3 只交**纯函数/hook 新文件** | **草案最大风险**：C1（相位源）+ C3（usage 过滤/HUD）+ C4（VM 装配）都要改它 |
| `cherry/.../services/agents/services/EurekaAgentService.ts`（7535 行） | **P-3（intent）先** | X-1（f34 R2-4）后；二者不得并发 | 草案未标；f34 R2-4 也在此文件族 |
| `cherry/.../services/subagent/subagentState.ts` / `subagentTerminal.ts` / `services/messageStreaming/callbacks/subagentCallbacks.ts` / `pages/agents/AgentChat.tsx` / `pages/agents/hooks/useClusterTreeActions.ts` / `types/newMessage.ts` | **P0 独占** | 其他人只读 | 无第二方，但 `newMessage.ts` 是共享类型，需一次性 grep 全消费面 |
| `modules/模块12/src/domain/**` | **REC 独占** | 产品组只读 | — |
| `modules/模块12/src/view/**` | P-1（`CubeNode.tsx` / `ClusterTreeCanvas.tsx` / `ClusterTreePanel.tsx`）/ P-2（`ClusterTreeHud*.tsx` / `ClusterTreeArchive.tsx` / `NodeDetailCard.tsx`）**分文件**；`view/types.ts` + `view/index.ts` 由 PROD lead 单写 | 交叉只读 | 草案已意识到，但未指定 barrel/types 的归属 |
| `test_reports/f27/r9/**` | VERIFY 各叶按子目录分区（`live/**`、`probe/**`、`achannel/**`） | — | — |
| `.trae/specs/f27-agent-cluster-tree/**` | R9 lead + 主线程 | 叶不改锚点 | — |

### 2.2 组级语义层判定（§4.17-1 逐组过）

| 拟建层 | 组级产物 / 共享窗口 | 判定 |
|---|---|---|
| R9 lead | 组级契约（id 解析器、取消词表、相位机、flag、closure matrix）+ 集成 | **保留**（正类） |
| REC（module12 恢复） | 「恢复后的 domain 基线」+ `dist` 对账 oracle | **保留**（正类） |
| PROD（预委派+跨回合） | 「两种立方体语义 + live 视图写面」+ 宿主单写文件 | **保留**（正类） |
| VERIFY | 同一 offset 14 窗口 + 同一证据格式 | **保留**（正类） |
| Infra train（f34+f36） | **无**组级产物、**无**共享窗口 | **否决**（空壳层） |
| G1（P0） | 无下游共享产物 | **降为叶**（不建层） |

### 2.3 叶能否再并行

- `REC`：可拆 3 个写面互斥叶（A 类拷贝 / C 类反拆 / barrel+parity）+ 1 个测试叶；**墙钟约减半**。
- `PROD`：`P-1`（view 相位/ghost）、`P-2`（usage 纯函数 + 归档）、`P-3`（intent 主进程）**三者完全并行**；`P-4` 必须收口串行。
- `VERIFY`：`V-P`（探针编写）与实现并行；`V-A`（通道 A 汇总）与 live 并行；`V-L` 独占窗口。
- 由此**并行宽度 5**（REC×2 + PROD×2 + P0），在单 dev 下仍满足资源门（≈6.2GB）。

---

## 三、关键路径重算

### 3.1 草案 vs 优化

| 阶段 | 草案 | 优化后 | 差异原因 |
|---|---|---|---|
| 备份冻结 | B1 0.25d | B1 0.25d | 不变（必须最先） |
| domain 可用 | B2+B3+B4 **1.5–2.25d** | **6 文件档 ≈0.25d / 16 文件档 ≈0.5d 墙钟**（3 叶并行；16 文件档合计 1.0–1.2 pd） | R9 不需要全量；`clusterIsoLayout` / 全量 typecheck 归零 / build 解冻不在路径上 |
| 集成 | C4（依赖 B4）0.25d | P-4 宿主接线 0.25d（依赖子集 + 视图 + 纯函数） | 解掉「等 build/tc 归零」的假依赖 |
| live | V3 0.25d | V3 0.25d | 不变 |
| 收口 | V5 0.25d | CP5 + GN-004 T3 0.25d | 不变 |
| **合计** | **2.5–3.5 人日** | **≈1.1–1.4 天（6 文件档）/ ≈1.3–1.6 天（16 文件档）** | 压缩约 45–55% |

> 口径说明：以上是**墙钟**估计，按「单 dev + 4 subagent + 一名 live 指挥」的并行度；人日（串行工作量）约 2.0–2.4 pd，与草案的人日量级接近，差异主要来自**并行化**与**去假依赖**，不是压低工作量。

### 3.2 剩余路径（不在 R9 关键路径，但必须在 R9 后收口）

1. **全量 domain 恢复 + `clusterIsoLayout` 反拆 + 6 测试全绿 + `tsc=0`**（≈0.75–1.25 pd）。
2. **build 解冻**（需三项硬校验 + restore drill；建议同时做 `outDir: dist-next` + prebuild 守卫，但改配置须人类批准）。
3. f36 live（共享面重启，跨支线协同窗口）。
4. f34 全双通道闭合 + root auto 真实样本。
5. CP6（交付前 T3 + 全量回归）。

---

## 四、资源与装置

### 4.1 实测与预算

| 项 | 值 | 来源 |
|---|---|---|
| 系统内存 | total 28357MB / **avail 13398MB** | 本轮 `Win32_OperatingSystem` 实测 |
| 单 dev（当前空闲态） | node+electron 合计 ≈859MB | 本轮实测 |
| 单 dev（历史重载） | ≈2.6GB（含渲染/会话/监视） | §4.15 实测口径 |
| 单 subagent | ≈0.9GB | §4.16 实测口径 |
| 硬门 | spawn 前 avail ≥6144MB；软目标 ≥8192MB | §4.15/§4.16 |

### 4.2 并行宽度公式（可直接套用）

```
N_sub_max = floor((avail - 6144 - Σdev_bytes) / 900)
单 dev(2.6GB): (13398-6144-2600)/900 ≈ 5.1  → 实际取 4（CPU/IO/写面冲突先于内存）
双 dev(5.2GB): (13398-6144-5200)/900 ≈ 2.3  → 取 2
```

结论：**编码期 = 无 dev / 单 dev + 4 subagent**（余 ≈7.2–9.8GB）；**live 期 = 单 dev + 3–4 subagent（其中 1 个是 live 指挥）**（余 ≈7.2GB）。**双 dev 只在 avail ≥15.5GB 且「live 是唯一瓶颈」时启用**，且必须把 subagent 降到 2（余 ≈5.5GB，贴 6144 门）。

### 4.3 实例分配（可执行）

| 实例 | 端口（vite/cdp/api） | 用途 | 纪律 |
|---|---|---|---|
| `dev-default`（现有） | 5173 / 9333 / 23333 | **人类自用，R9 不得占用** | 不改、不重启、不注入 |
| `dev-14` | **5187 / 9347 / 23347** | R9 全部 live（V1→V2a→V2b→V3→V4） | 领用登记 + `runtime_ports_dev-14.json` + 实际 owner（v4/v6 去重）+ 单轮 ≤5min + 内建 deadline + 无窗旗标 |
| `dev-15`（条件） | 5188 / 9348 / 23348 | 仅当 avail ≥15.5GB 且 V1/V3 与 V2/V4 需并行 | 只跑**非破坏性** live（不终止、不重启）；破坏性 live 仍回 dev-14 串行 |
| 共享核 / 桥 | 4096 / 8770 | 全部实例共享 | **R9 不重启、不改**；若 f36 需重启 ⇒ 移出本波并走 `cross-branch-coordination` |

### 4.4 live 窗口容量（瓶颈量化）

| suite | 单轮时长 | 轮数 | 需要的窗口 |
|---|---|---|---|
| V1 P0（治理终止崩溃） | ~60–100s（复现脚本含真实 GN-004） | 2（红→绿各 1，修前红已有，修后 2 次确认） | 2 轮 ≈4min |
| V2a 标定（intent P95） | ~20–25s/轮（到 T2 即止，不必等 T5） | 8–10 轮/次 × 2 次 | 2 次 ≈5min/次 |
| V2b ghost（注入延迟） | ~30s/轮 | 6 轮（替换/超时/还原/排除/并发/不可点） | ≈3–4min |
| V3 跨回合 | ~90–150s/轮（两回合 + resume） | 2 轮（红/绿） | ≈5min |
| V4 终止链（E2/E4/f34 T2/T3） | ~90–180s/案 | 4–5 案 | 拆 2 次 ≤5min |
| **合计** | — | — | **≈8 次窗口 / 45–60min 净 live**（+ 实例启动 ~80s × 2–3 次） |

> 结论：**单 offset 足够**；live 不是主要瓶颈，**探针编写与证据整理**才是（因此 `V-P` 必须提前并并行）。

---

## 五、全局 W1-β 串并行

### 5.1 「现在就能并行」清单（不依赖 R9 任何产出）

| # | 项 | 写面 | 装置 | 备注 |
|---|---|---|---|---|
| 1 | B1 备份/冻结（module12 dist 44 + src 47 + 配置 + 三方 MD5 + drill） | `test_reports/f27/r9/backup/**` | 无 | **必须先于任何 module12 写** |
| 2 | P0 修复 + 通道 A（cherry renderer 6 文件） | cherry renderer | 无 | 红先证已有（`repro_attempt3.py` R1–R6） |
| 3 | module12 子集恢复（6 文件，3 叶） | `module12/src/domain/**` | 无 | 与 R9 后续写面互斥 |
| 4 | 3 个 view 测试等价重写（cardModel/cubeOrbit/hudMeta）+ `twoTurnTrajectory` fixture 重建（可用 2026-10-26 真实样本） | `module12/src/__tests__/**` | 无 | 不等 domain |
| 5 | intent 帧类型 + 主进程发送（P-3） | `EurekaAgentService.ts` + 新文件 | 无 | 与 f34 R2-4 串行 |
| 6 | 根相位/ghost 视觉样张（静态 HTML，`test_reports/f27/r9/cpv/**`） | 证据域 | 无 | 供 CP-V 设计闸 |
| 7 | f36 W7 锚点回写 + GN-004 T3 送审材料（`DOC`） | `.trae/**` + `test_reports/f36/**` | 无 | 纯文书 |
| 8 | f34 R2-4 实现 + 单测（`X-1`，可选） | cherry main / U0 侧终止投影 | 无 | 与 P-3 串行同文件 |
| 9 | 探针编写 `V-P`（timeline 扩 intent 标记、ghost 延迟注入、跨回合、终止链） | `test_reports/f27/r9/probe/**` | 无 | 复用 `probe_timeline.py` / `repro_attempt3.py` |

### 5.2 「必须等 R9（或等具体门）」清单

| # | 项 | 等待什么 |
|---|---|---|
| 1 | V3 跨回合 live | 子集恢复 + P-4 宿主接线 |
| 2 | V4 终止链 live（E2/E4 + f34 T2/T3） | V1 先绿（否则崩溃污染证据）+ 同一窗口 |
| 3 | CP5 人类坐签 | V5 + GN-004 T3 |
| 4 | build 解冻 / 全量 domain / `tsc=0` | 全量恢复批（R9 之后） |
| 5 | f36 live（W6/W7 端到端） | 共享核/桥重启窗口 + 跨支线协同 ack |
| 6 | f34 全双通道闭合 / root auto 真实样本 | R2-4 + 独立窗口 |

### 5.3 f34 / f36 处置结论

- **f36**：`DOC` 叶进本波（W7 锚点 + GN-004 T3）；**live 与共享面重启移出**。理由：f36 剩余价值不在 R9 链路，且重启共享核会影响 baseline 与所有支线（§4.15 协调触发②③）。
- **f34**：`X-1`（R2-4 去父级 fallback）可进本波实现（离线单测），**live 只借 R9 的终止链槽位**；**闭合不并入**（C-f34-3 双通道全绿仍归 f34 自己的门）。
- 这样「Infra train」从 2 个实现叶缩为「1 文书叶 + 1 可选实现叶 + 1 共享 live 槽」，去掉空壳层。

### 5.4 f27 CP5 / CP-V / CP6 时点

| 门 | 原草案 | 优化后时点 | 理由 |
|---|---|---|---|
| **CP-V**（视觉/状态语法 `[V]`） | V5 后 | **T0 末：设计闸**（样张 + token 表 + 文案集）→ 实现后再做一次「实现对照」确认（T3） | R5 史证：视觉先做后判 ⇒ 整批重做（2026-10-24「差异巨大」） |
| **CP5**（人类坐签） | W3 | **T5（V5 + GN-004 T3 后）** | 不变，但前置证据更硬 |
| **CP6**（交付前 T3 + 全量回归） | — | **R9 后独立批**（含 build 解冻 + 全量 domain） | 与全量恢复批同批，避免二次回归 |

---

## 六、预委派设计优化

### 6.1 事实约束（决定设计上限）

| 事实 | 值 | 设计含义 |
|---|---|---|
| T1（发出委派）可观测提前量 | **~1ms**（`ctx.ask` 与 child created 同毫秒） | 不可作为 UI 触发 |
| T0→T2 | 9.3–10.2s（历史 18s） | **真正的空洞在这里**，必须由根相位覆盖 |
| T2→T3（登记） | 38–150ms | ghost 的主战场只有这一段 |
| T3→start 帧 emit | 未插桩；含一次 `isRestoredSubagentStart` HTTP（`:1826-1829`） | **关键未知**：若该 HTTP 慢，窗口可达数百 ms–秒级 |
| T3→T4（当前 DOM 首现） | 2.08–2.47s | 由 A（真实节点提前）消除 |
| 父首个 part（step-start/reasoning） | **T2+5.2s（≈T0+14.5s）** | 「首个 chunk」不是好的相位退出点（太晚） |

**推论**：人类感受到的「发呆」是 **0→10s**，不是 2.2s。草案把重心放在 ghost 上是**权重错配**；根相位 + 入口按钮相位才是主解。

### 6.2 根相位：语义 / 视觉 / 退出（修改草案 S0）

**落点（必须）**：`rootPhase` 是 **VM 呈现字段**，不是状态。
```ts
// module12/src/view/types.ts（或 ClusterTreeVM 扩展，renderer 内部 C1，非 public）
export type RootPhase = 'preparing' | 'delegating' | 'working' | 'idle'
```
- `node.state` 仍只取九态（`/public/schema/subagent/subagent_state.schema.json`）；**新增第十态 = 契约违规**，本提案否决。
- 状态机测试必须断言：`clusterTree.nodes[root].state ∈ 九态`，且 `rootPhase` 不进入 `subagentStateRegistry`。

**相位机（事件驱动，非计时器驱动）**：

| 相位 | 进入条件（可观测） | 标签（诚实） | 退出 |
|---|---|---|---|
| `preparing` | `generating=true` 且 **无任何进度证据**（无子节点、无 assistant 块内容） | 「准备上下文 / 建立工作区」+ **真实 elapsed 计时** | 任一进度证据到达 |
| `delegating` | 出现**任一**子节点（ghost 或真实） | 「已发出委派 · 子会话接入中」 | 子节点进入 running，或首个 assistant 块 |
| `working` | 首个 assistant 块（reasoning/text/tool）到达 | 「执行中」 | `generating=false` 且无活动子节点 |
| `idle` | 回合结束 | 「已完成」 | — |

- **不得用固定 8.5s/14.5s 切相位**（那是无观测依据的表演）。`preparing` 的诚实性由「确实没有进度证据 + elapsed 真实递增」保证。
- **面板中途打开 / reload 后必须从数据推导**（用 `rootTurn.startedAt` + `firstProgressAt` + `childActive`），禁止「挂载即 preparing」的闪烁。

**视觉（交 CP-V 定稿，此处为提案下限）**：根立方体慢呼吸振幅 +30%、外环虚线 0.9 圈/s、elapsed `mm:ss` 常显；`prefers-reduced-motion` 下只保留计时与静态虚线。

**草案遗漏（必须补）**：**入口按钮 `ClusterTreeTrigger` 也必须有相位**（`activity.active` 目前只有呼吸/计数）。面板未开时人类看到的是入口按钮——「不让人类觉得发呆」在入口同样成立。建议入口 chip 文案：`准备中` / `委派 N` / `运行中`（复用同一 `rootPhase`，零新增数据源）。

### 6.3 birth intent ghost：是否值得做

**判定：值得做，但降级为「慢路径保险」，不承担主反馈。**

理由（数据）：
1. ghost 仅覆盖 `T2 → start 帧渲染`。T2→T3 = 38–150ms；即使 `isRestoredSubagentStart` 再加 100ms，P95 大概率 <300ms ⇒ 若「总是显示」会 100% 闪烁一次。
2. 但慢路径真实存在（BFS/reload/DB 冷/HTTP 慢），窗口可达秒级；`A` 只把 T3→DOM 拉到 ~T3+ε，**对 T2→T3 与 restored HTTP 无能为力**。
3. 人类的「按数据降级」授权 + 「必须时刻有反馈」两条同时满足的唯一做法 = **揭示延迟**（见下）。

**最小且不纯装饰的实现边界**：

| 维度 | 决定 |
|---|---|
| 事件源 | cherry main `EurekaAgentService.handleSubagentStart` 顶部（与 `subagent-start` 帧同一位置），**仅当 `subagent.kind==='task'`**（治理 spawn / 普通回合 / restored 不发） |
| 帧类型 | `subagent-intent`（cherry 内部 raw chunk；**不落 public**；单一 TS 类型 + 双向契约测试） |
| 载荷（最小） | `childKernelSessionId` / `parentSessionId` / `ref` / `task` / `subagent{name,kind}` / `atMs` / `restored?` |
| 节点 id | `intent:<childKernelSessionId>`（**不写 registry / 不建 block / 不落 Dexie / 不写 terminalFacts**） |
| 状态投影 | `stateOf(intentId) = 'requested'`（合法九态） + `synthetic:'intent'` 呈现标记；**stats 不计入子节点数**（单列 `stats.preparing`） |
| 替换 | `subagent-start`（同时含 kernel id + cherry id）到达 ⇒ **同一帧内**删 ghost、插真实节点、保持相机/焦点；以 `childKernelSessionId` 配对 |
| 失败 | `registerChildSession` 返回 null/throw ⇒ 显式 `subagent-intent-cancelled`；无 start 兜底 3s；`restored=true` ⇒ 不建 ghost（若已建则静默删除，不淡出） |
| 参数 | `GHOST_REVEAL_DELAY_MS = 150`（区间 100–250）/ `GHOST_MIN_DWELL_MS = 220` / `GHOST_TIMEOUT_MS = 3000` / crossfade 120ms |
| 不可点 | `pointer-events:none` + 命中测试显式跳过（`ClusterTreeCanvas` pointerdown 分支加 `if (node.synthetic) return`），不产生 selection / NodeActionPanel |
| 文案（5 条，2.4s 轮播，只描述「等待/接入」） | ① 正在接入集群拟态神经… ② 正在为子会话建立连接… ③ 正在同步工作区视图… ④ 等待子会话登记完成… ⑤ 正在校准节点坐标… |
| 视觉 | opacity 0.35、虚线棱边 1.2s 流动、噪声振幅 ≤2px、scale 0.98、无 role 徽标、无工具计数；`reduced-motion` ⇒ 静态虚线 + 无噪声 |
| 开关 | `EUREKA_SUBAGENT_GHOST=off|on`（默认 on，reveal-delay 生效）；intent 发送**始终 on**（纯数据，供标定） |

**为什么「揭示延迟」= 自动降级**：gap <150ms 时幽灵从未出现（无闪烁、无浪费）；gap ≥150ms 才显形，且最小驻留 220ms 保证可感知。P95<300ms 的结论自动等价于「几乎不显示」，无需人工切档；若标定发现 P95≥300ms，把 `reveal` 调 0 即变为常显。**同一份代码覆盖人类给的两条分支。**

**测试可观测性（否则恒绿）**：40–200ms 的自然窗口无法稳定观测 ⇒ 加 **test-only** 注入 `EUREKA_TEST_INTENT_DELAY_MS`（主进程 sleep 后 emit，默认 0 且生产路径不读）。用它把窗口拉到 800ms，才有确定性判据；证据中必须标注「注入」。

### 6.4 根「准备中」的语义/视觉/退出是否合理（草案 S0 评价）

- **语义合理**（核内 pre-stream 确有 snapshot/watcher/location 工作，调研已坐实），**但退出条件不合理**：草案写「首个真实子事件（T2/T3）到达时切出」，若 ghost 关闭且 A 未落地，则 T0→T3 的 10s 中**没有任何子事件**，相位无法退出；反之若以首个 chunk 退出，则要等 14.5s。
- **修正**：退出条件必须是**三选一**（子节点出现 / assistant 块出现 / generating=false），且 `delegating` 与 `working` 分开。这样无论 ghost 开/关都有确定的退出点。

---

## 七、module12 恢复优化

### 7.1 2.5–3.5 人日估计：**可信**（针对全量）

拆解复核（与 P4 调研一致，我按工作项重估）：

| 工作项 | 估时 | 风险 |
|---|---|---|
| A 类 9 文件逐字落盘 + 逐文件符号面对账 | 0.25 pd | 低（`identity` 与 `view/subagentVisual` 重复，须二选一） |
| B 类 5 文件重建（`state`/`arbitration`/`rootInput`/`clusterIso`/`domain/index`） | 0.4 pd | 中（`arbitration` 须补 2 个常量数组；`clusterIso` 为 barrel 属推断） |
| C 类 4 文件反拆（`clusterIsoLayout` 占大头） | 0.5–0.9 pd | **高**（R5 轴语义 + 标签预算/包围盒） |
| 6 个丢失测试（1 逐字 + 5 等价）+ fixture 重建 | 0.6–1.0 pd | 中（`twoTurnTrajectory` 已丢，须用真实样本重建） |
| `tsc=0` 归零（shim 类型退化暴露的隐式 any） | 0.25–0.5 pd | 中（可能在 view 侧暴露新错） |
| 证据/红先证/逐函数对账/演练 | 0.25 pd | 低 |
| **合计** | **2.3–3.3 pd** | 与 2.5–3.5 一致 ⇒ **可信** |

### 7.2 R9 子集（两档：最小可行 / 推荐）

**A. 最小可行子集（6 文件，够开写、不够跑 domainParity）**

| 文件 | 类 | 为什么 R9 需要 |
|---|---|---|
| `turnTimeline.ts` | A | 回合计划；R9-3 usage 的新纯函数（`planUsageInstances`）落这里 |
| `turnContinuation.ts` | C（~10 行） | `turnTimeline` / `rootInput` 的依赖 |
| `clusterTree.ts` | A | VM 类型 + `buildClusterTree`（可选加 `instanceId?`/`usageOriginInputId?`） |
| `time.ts` | C（~15 行） | HUD `formatClock/formatDuration`（须保留 `<1000ms ⇒ null` 既有口径） |
| `workTime.ts` | C（~25 行） | HUD 工时（复用实例需要「本次使用区间」口径） |
| `domain/index.ts` | B | barrel 导出（R1 清单 + `turnTimeline/turnContinuation/time/workTime`） |

> 代价：`clusterTree` 的四个 domain 依赖（`arbitration` / `identity` / `state` / `forest`）仍是 shim ⇒ 类型仍退化，`domainParity` 跑不了。

**B. 推荐子集（16 文件，≈1.0–1.2 pd，3 叶并行墙钟 ≈0.5 天）**

在 A 的基础上补：**A 类余下 7 件**（`clusterIsoGeometry` / `forest` / `governanceGroup` / `identity` / `labelSolver` / `navPath` / `turnArchive`——其中 `identity` 须与 `view/subagentVisual` 二选一，见 §7.4）+ **B 类 3 件**（`state` / `arbitration` / `rootInput`）。
**只留 2 个 shim**：`clusterIso`（B，推断为 barrel）、`clusterIsoLayout`（C，~60 行，最高风险）。
收益：`domainParity.r1` 可逐字重放（8 用例覆盖 rootInput/state/identity/governanceGroup/turnArchive）；view 侧类型恢复；`turnTimeline/workTime` 等价重写可跑；`tsc` 错误面大幅收窄。

> 纪律：**先「逐字恢复 + 与 dist 逐函数对账（红先证）」→ 再**加 `planUsageInstances` 新导出（两步分开留痕，便于回退）。

### 7.3 C 类可否延后

- **可延后**：`clusterIsoLayout`（最高风险，仅几何布局；R9 视觉改动在 `CubeNode`/`ClusterTreePanel`，不改布局求解）⇒ **留 shim，不进 R9**。`clusterIso`（B，barrel 属推断）同理留 shim。
- **不可延后**：`turnContinuation` / `time` / `workTime`（小体量，且被 R9 直接踩到）。
- **可延后但便宜**：`rootInput`（B，只有 JS 编译产物可依，JS→TS 只差类型注解）——若为跑 `domainParity` 则顺手落，否则留 shim。

### 7.4 两个必须先裁的恢复细节

1. **`identity.ts` 与 `view/subagentVisual.ts` 同名重复**（`visualMarkOf` / `colorForRole`）：必须二选一，另一处改为 re-export 或删除对应实现，否则「语义双源」。建议：domain 为唯一实现，`view/subagentVisual.ts` 降级为 re-export 薄壳（改动 1 文件）。
2. **`arbitration.ts` 必须补 2 个常量数组**（`ARBITRATION_STATUSES` / `ARBITRATION_STATUS_LABELS`，见 `dist/index.js:336-412`），否则 view 的 `ARBITRATION_STATUS_LABELS` 断裂；R1 生成器版本不含这两项。

### 7.5 测试恢复能否并行

**能，且应拆三路**：
1. `cardModel.r2c2` / `cubeOrbit.r5c` / `hudMeta.r5c` —— 纯 view，**现在就能写**（不等 domain）。
2. `domainParity.r1` —— 可逐字重放（`write_r1_files.py:496-635`），但依赖 `state/identity/governanceGroup/turnArchive/rootInput` ⇒ 排在 A/B 类落盘后。
3. `turnTimeline`（fixture 重建）/ `workTime`（口径边界：`formatDuration(<1000ms)=null`、无有效子工时 ⇒ null）—— 排在子集恢复后。
> 验收口径：**「≥目标用例数 + 等价判据通过」**，不承诺 117 精确（P4 §2.1 已证 48 的逐文件分解差 13）。

### 7.6 build 解冻安全门（移出 R9）

四条同时满足才解冻：① 备份三方 MD5 一致（`65FDEF0E63D126ECD0DA2E5B388A8F2F` / 474,121B）；② 全 18 domain 为真实源（无 `export * from '../../dist/index.js'`）；③ `tsc --noEmit = 0`；④ 测试 ≥ 目标数；⑤ 演练目录还原校验通过。
**加固建议（需人类批准，另批）**：`build.outDir='dist-next'` + `vite-plugin-dts outDir` 显式 + `prebuild` 守卫（命中 shim 即 fail）+ 原子替换发布。当前**不得**先跑 build。

---

## 八、P0 修复优化（治理族终止崩溃）

### 8.1 根修闭环（六处触点，缺一复发）

| # | 位置 | 现状 | 改法 |
|---|---|---|---|
| 1 | `types/newMessage.ts:40-56` | 无 CANCELLED | 加 `CANCELLED='cancelled'`（**cherry 内部枚举，非 public**） |
| 2 | `services/subagent/subagentState.ts:357-363` `blockStatusOfState` | `cancelled → 'failed'` | `cancelled → 'cancelled'`（生产投影） |
| 3 | 同文件 `:196-221` `stateFromBlockStatus` | 无 `'cancelled'` 分支（落 default→unknown） | 加 `case 'cancelled': return 'cancelled'` |
| 4 | `services/subagent/subagentTerminal.ts:107-108` `terminalBlockStatus` | `cancelled → FAILED` | `cancelled → CANCELLED` |
| 5 | `callbacks/subagentCallbacks.ts:437-448` `eventFailed` | cancelled 与 failed 合并 | 拆分：`cancelled → CANCELLED`，`failed/error → FAILED` |
| 6 | `hooks/useClusterTreeActions.ts:200` | 裸串 `'cancelled' as MessageBlockStatus` | 改用 `MessageBlockStatus.CANCELLED`（去 cast 漂移） |

**互逆不变量**：`stateFromBlockStatus(blockStatusOfState(s)) === s` 要对**九态全覆盖**（现测试只覆盖 running/succeeded/failed/unknown，`subagentState.test.ts:189-193`）——这是最好的红先证载体。

> 精度补注：`coerceLegacyState`（`:336-340`）因 `STATE_SET` 已含 `'cancelled'`，读路径**当前就能直通**该 token（`useClusterTreeActions.ts:196` 也因此已把取消块判为终态），**无需改动**；但互逆测试必须把它一并纳入，否则未来动 `STATE_SET` 会静默破坏读路径。真正坏的是「生产投影」`blockStatusOfState`（把 cancelled 写回 failed）。

### 8.2 防御：投影不得成为崩溃源

- **落点**：`ingestBlockStatus`（`:618-631`）内部对「终态→另一终态」的请求 **log.warn + 返回当前记录（no-op）**，不抛。
  - 依据：block status 是**投影**，不是转移证据；`driveTo`（显式转移、含证据门）保持严格。
  - 必须带结构化诊断（`from/to/sessionId/asOf`）与计数器，否则等于把矛盾静默掉。
- 对 `subagentCallbacks.ts:475`、`:1108`、`AgentChat.tsx:634` 统一改用同一 safe 入口（不各写 try/catch）。
- **局部错误边界**：包 `AgentChat` 消息区（不是整个 `AgentChat`），tombstone + 重试 + 关闭；复用 `ClusterPanelErrorBoundary` 形态（`ClusterTreeTrigger.tsx:470-480` 已有可抄样式）。

### 8.3 是否为 cherry 内部枚举 / 回归面

- **是**：`MessageBlockStatus` 在 `types/newMessage.ts`，public 契约是 `subagent_state.schema.json`（九态，含 `cancelled`）⇒ 新增块 token 只是把「同一语义」写对，**不改 public、不需 s0601**。
- **回归面（逐项）**：
  1. `MessageBlockStatus` 全消费点 grep（状态→标签/颜色/筛选、`isActiveBlockStatus`、sweep、backfill）——新 token 必须显式处理或显式不适用；
  2. 旧 Dexie 数据里 `'failed'` 的取消块：**保持可读**（不做迁移），仅新块写 `'cancelled'`；
  3. `computeRestoredResidueSweep`（`AgentChat.tsx:169-191`）与 `reconcile`（`:650-661`）不得把取消块重结算（现已因 default→unknown 而非 active 被跳过；加显式分支后必须仍跳过 → 加回归用例锁死）；
  4. `useClusterTreeActions` 与 terminal frame 两路径对同一终止写出**同一 token**（G6 三面交叉）；
  5. `subagentCallbacks` finish 路径（G8）；
  6. `blockStatusOfState` 的其它调用点（`AgentChat.tsx:714` running 不受影响）；
  7. 主进程镜像 `channels/subagentState.ts:213-230 mapMadokaStatus`：仍无 `cancelled`（fail-closed），不得因本次修复把终态写成 failed；补一条显式测试说明其边界。

---

## 九、验证优化

### 9.1 通道 A（必须能红）

| 面 | 判据（机判） | 红先证（两跑） |
|---|---|---|
| 取消词表 | 九态互逆表全过；三面（terminal frame / cluster action / finish）对同一终止产出同一 token | 改回任一处 → 表项失败 |
| ingest 防御 | `registry=cancelled + block=failed` ⇒ 不抛、记录保持 cancelled、诊断计数+1 | 断言 `not.toThrow` 在修前必失败 |
| 根相位 | 相位机 4 值转移（事件驱动）；`node.state` 恒 ∈ 九态；reload 后不闪 preparing | 把 `preparing` 塞进 state → 契约断言失败 |
| ghost | 6 例：替换后 ghost=0/real=1；`start` 在 reveal 前 ⇒ 0 ghost；超时 3s ⇒ 0；restored ⇒ 0；治理 ⇒ 0；2 并发 ⇒ 2 且各自替换 | 任一期望取反 |
| usage | 直接子派生（object + JSON 字符串两种 `arguments`）；同回合多次使用合并；祖先缺失 ⇒ unassigned 不伪造；archive 跨回合 id 交集 0 | 构造「同 id 两回合」⇒ 必须 fail-loud |
| HUD | 复用实例工时 = usage 区间或 null（不得用旧 `created_at`） | 用旧 created_at ⇒ 断言失败 |

### 9.2 通道 B（live，逐案机判）

- **V1**：复用 `repro_attempt3.py`；断言 G1–G8（无 alert / 无 SubagentStateError / 主聊天存活 / 面板与 dock 存活 / `timeOrigin` 不变 / 终态单一且为 cancelled / terminal fact 落盘 / finish 不抛）。**先跑 1 次修前红（已有），修后跑 2 次绿。**
- **V2a 标定**：扩展 `test_reports/f27/r8/speed2/probe_timeline.py`（已有 `ROUND_DEADLINE_S=280`、CDP 9333、`ensure_panel`、DOM 轮询）→ 加 intent 标记，输出 `T2(intent) → start帧 → DOM首现` 的 P50/P95。**器械自检：intent 帧计数 >0，否则判「当前不可判定」**。
- **V2b ghost**：`EUREKA_TEST_INTENT_DELAY_MS=800` 注入 → 6 例；证据标注「注入」。
- **V3**：真实 `task_id` resume；断言旧回合保留原节点、新回合出现实例（`instanceId≠sessionId` 同 session）、点击跳转同一真实 session、archive 不抛、HUD = usage 或 null。
- **V4**：E2（subtree 覆盖全部后代）/ E4（终止→反馈→再委派→running）/ f34 T2/T3（父级零 user message，H2=E/H4=A）。
- **器械自检（每案必交）**：DOM 锚点命中 >0；`reload` 类 `timeOrigin` 变 + `nav_type=reload`；注入内容核侧可检索；端口/PID owner（IPv4/IPv6 全枚举去重）。任一不成立 ⇒ 「当前不可判定」，不报红绿。

### 9.3 假绿风险清单（本波特有）

1. **ghost 恒在**：只测「出现」不测「替换后归零」⇒ 假绿。必须 ghost=0 且 real=1。
2. **自然窗口不可观测**：40–200ms 内跑不出稳定样本 ⇒ 用注入延迟，否则判据恒绿（D-B5-1 教训）。
3. **usage 只吃 object 形态**：历史 block 是 JSON 字符串 ⇒ 样本不覆盖时「0 usage」被当通过。
4. **相位用计时器**：定时切相位在测试里很稳、在生产不诚实；测试必须断言「子节点出现即切」。
5. **P0 G6 只看不崩**：必须三面交叉（block / registry / terminal fact），否则 catch 掉即绿。
6. **archive 只测不抛**：还要断言实例 id 与真实 id 不同、因果组仍按 origin。
7. **live 沿用 baseline**：任何 live 若连 9333（人类实例）都会污染证据 ⇒ 一律连 9347。

### 9.4 GN-004 时点（修改草案）

| 点 | 时点 | 范围 |
|---|---|---|
| G-T1 | **本提案批准前**（主线程拉起） | 轻审查：拓扑是否有逻辑硬阻断 |
| G-T2 | **通道 A 全绿 + 实现自测通过后、live 之前** | 阻断/警示：防「先烧 live 再发现假闭合」；CP-V 也在此前完成 |
| G-T3 | 收口（V5 后） | 全证据 + 锚点 + closure matrix |

---

## 十、优化后拓扑（可直接替换草案 §三 / §四）

### 10.1 结构图

```
W1-β root（主线程 = 人类门 + 全局调度 + 台账；不发叶）
└─ R9 lead（general；组级契约：id 空间解析器 / 取消词表 / 相位机 / flag 清单 / closure matrix / 集成）
   ├─ P0（叶；cherry renderer 6 文件 + 测试；P0 优先级，T0 即启）
   ├─ REC 恢复组 lead（G2）
   │   ├─ R-A  A 类逐字落盘（9 文件；含 turnTimeline / clusterTree / turnArchive）
   │   ├─ R-C  C 类反拆（turnContinuation / time / workTime；clusterIsoLayout 留 shim）
   │   ├─ R-B  B 类重建 + domain barrel（state / arbitration / rootInput / index；barrel 最后写）
   │   └─ R-T  测试：domainParity 重放 + turnTimeline/workTime 等价重写 + fixture 重建 + view 测试 3 件
   ├─ PROD 产品组 lead（G3）
   │   ├─ P-1  view：相位呈现 + ghost 组件 + 命中排除 + 入口 chip（module12 view）
   │   ├─ P-2  usage 纯函数 + 实例节点装配 + HUD/归档口径（module12 view 纯函数 + 测试）
   │   ├─ P-3  intent 帧类型 + 主进程发送（cherry main；仅 kind==='task'）
   │   └─ P-4  宿主接线（cherry ClusterTreeTrigger.tsx 单写；最后执行）
   ├─ VERIFY 组 lead（G4）
   │   ├─ V-P  探针编写（无装置；T0 起）
   │   ├─ V-A  通道 A 汇总 + 红先证台账（无装置）
   │   └─ V-L  live 指挥（独占 offset 14；串行 V1→V2a→V2b→V3→V4）
   ├─ DOC（叶；f36 W7 锚点回写 + GN-004 T3 送审材料）
   └─ X-1（叶，可选；f34 R2-4 终止投影去父级 fallback；与 P-3 串行同文件）
```

层级深度 3；并行宽度 5（R-A/R-C/P0/P-1/P-3）→ 受资源门限制取 4。

### 10.2 批次表（时段，非工程日）

| 时段 | 并行项（写面互斥） | 串行门 | 产出 / 证据 |
|---|---|---|---|
| **T0（≈2–3h）** | ① B1 备份+`RECOVERY_LOCK` ② P0 红复跑+修复+通道A ③ P-3 intent 类型+发送 ④ V-P 探针（timeline 扩 intent / 延迟注入 / 跨回合）⑤ DOC f36 文书 ⑥ CP-V 样张 | **① 先于任何 module12 写** | 备份 manifest+drill；P0 代码+单测；intent 帧；探针脚本；CP-V 样张 |
| **T1（≈2–3h）** | ① R-A/R-C/R-B（3 叶）② R-T 的 view 测试 3 件 + fixture ③ P-1 相位+ghost 组件 ④ P-2 usage 纯函数 ⑤ P0 通道 A 完成 | R-B barrel 依赖 R-A/R-C | 子集 domain + parity 证据；ghost 组件+测试；usage 纯函数+测试 |
| **T2（≈2h）** | ① P-4 宿主接线（**单写**）② V-L 开窗跑 **V1**（P0 live，2 轮）③ R-T domain 测试 ④ X-1 f34 R2-4（若批） | P-4 依赖 T1 全部 | 接线完成；V1 绿；测试恢复计数 |
| **T3（≈3h）** | ① V-L **V2a 标定**（2×8–10 轮）→ **V2b ghost 注入 6 例** ② V-A 汇总 ③ GN-004 **T2**（全量实现）④ CP-V 实现对照 | **GN-004 T2 通过后**才可进 V3/V4 | P95 表；ghost 6 例；审查记录 |
| **T4（≈3h）** | ① V-L **V3 跨回合** ② **V4 终止链**（E2/E4/f34 T2/T3 + R8 GN-004 材料）③ V-A 收口 matrix | V4 依赖 V1 绿 | live 证据；closure matrix 草稿 |
| **T5（≈1.5h）** | ① GN-004 **T3** ② 锚点回写（f27 四锚 + `r9_survey` 台账 + current-note）③ **CP5 呈人类** | 全部前序 | 审查结论 + 待签材料 |
| **后置批（R9 之外）** | 全量 domain 恢复 / `clusterIsoLayout` 反拆 / `tsc=0` / build 解冻 / f36 live / f34 全闭合 | 各自门 | — |

> 净工作量 ≈ 13–15h 墙钟（含 2 次人类门等待）；live 净时长 45–60min；实例启动 2–3 次（每次 ~80s），**不得**在 live 期间跑全量 vitest。

### 10.3 关键路径

```
B1(0.25) → R-A/R-B/R-C(0.5, 3叶) → P-2(0.2, 与R并行) → P-4 接线(0.25) → V3(0.25) → GN-004 T3 + CP5(0.25)
                                                                  ↑
                                       V1 先绿（P0）—— 不在 CP 上但阻塞 V4
≈ 1.1–1.4 天（6 文件档）/ 1.3–1.6 天（16 文件档）
```

### 10.4 资源分配（可执行）

| 时段 | dev | 并发 subagent | 剩余 avail（按 avail=13398、dev=2.6GB、sub=0.9GB 估算） | 备注 |
|---|---|---|---|---|
| T0 | 无（不改运行态） | 4–5 | ≈8.9–9.8GB | 全离线；仅 B1 拷贝 IO |
| T1 | 无 | 4–5 | ≈8.9–9.8GB | 全离线 |
| T2 | **dev-14**（5187/9347/23347） | 4 | ≈7.2GB | V1 live 串行；其余离线；**勿再抬宽度** |
| T3 | dev-14 | 3 | ≈8.1GB | 标定 2 次窗口 |
| T4 | dev-14 | 3 | ≈8.1GB | V3/V4 串行；**不跑全量 vitest** |
| T5 | 无 | 2 | ≈11.6GB | 文书 + 审查 |
| 后置批 | dev-14 或 SI | 4 | 按门 | build 与全量回归**分离执行** |

> 硬约束：任何时刻剩余 avail ≥6144MB；若跌破，先减宽度（不自减语义层），再考虑收窗。

### 10.5 回退点

| 点 | 触发 | 回退 |
|---|---|---|
| RB0 | 任何异常 | 恢复 `test_reports/f27/r9/backup/src_20261027` + `dist_20261027`（三方 MD5 校验后） |
| RB1 | 子集恢复与 dist 行为有差 | 单文件回退为 shim（`export * from '../../dist/index.js'`），保留其余成果 |
| RB2 | P0 修复引入状态机契约冲突 | 回退 6 文件（保留红先证证据），改「仅防御」最小方案再复审 |
| RB3 | ghost 在高频路径闪烁/干扰 | `EUREKA_SUBAGENT_GHOST=off`（intent 数据保留，判据仍可跑） |
| RB4 | 宿主接线引入回归 | 单文件 `ClusterTreeTrigger.tsx` 回退；P-1/P-2/P-3 产物保留 |
| RB5 | 跨回合实例 id 泄漏到动作/详情 | 关闭 usage 投影（flag），保留旧回合行为；登记「当前不可判定」 |
| RB6 | live 证据不可判定 | 按 §4.13 判「当前不可判定」，不报红绿；不重跑超过 5min |

### 10.6 人类裁决点（修订草案 §六）

| # | 裁决 | 建议 |
|---|---|---|
| HD1 | 拓扑与批次（本文 §十） | 批准 |
| HD2 | **根相位不得成为第十态**（改为 VM 呈现字段） | 批准（契约硬约束） |
| HD3 | ghost = 揭示延迟方案（非「先标定再切档」）；intent 常发；ghost 可一键关 | 批准 |
| HD4 | **intent 帧不走 s0601**（cherry 内部，等同 `subagent-start` 先例） | 批准（省一轮契约流程） |
| HD5 | module12 **子集恢复（6 文件最小 / 16 文件推荐）**先进 R9；全量恢复 + build 解冻移出 R9 | 批准 |
| HD6 | f36 只进文书叶、live 另开；f34 只借终止链 live 槽、闭合不并入 | 批准 |
| HD7 | CP-V **前移到 T0 末设计闸**；GN-004 T2 前移到 live 之前 | 批准 |
| HD8 | live 使用 offset 14；破坏性 live 一律 offset 14 串行 | 批准 |
| HD9 | （后置批）build 加固（`dist-next` + prebuild 守卫） | 需要另批批准 |

---

## 十一、风险与当前不可判定

| 风险 | 影响 | 缓解 / 回退 |
|---|---|---|
| `isRestoredSubagentStart` HTTP 实际耗时未知（P1 §九-4） | ghost 窗口可能远超预估；也可能相反 | T2a 标定**分段**：T2→intent→T3→start→DOM，逐段出数；并行化 restored/register 后再测 |
| `generating` 是否在 T0 立即为 true 未实测 | 根相位可能晚于 T0 起 | V2a 增加 `T0→generating=true` 断言；若延迟 >500ms，改用「发送派发」信号源（另裁） |
| 子集恢复暴露 view 侧隐式 any（原被 shim 掩盖） | `tsc` 基线漂移 | 只以「不新增于 `src/view`」为口径；类型修复计入后置批 |
| 实例节点 id 空间泄漏到动作/详情/统计 | 误操作到错误 session | 单一解析器 `sessionIdOf(nodeId)` + 每个消费点一个契约测试；stats 单列 |
| usage 第一版只覆盖直接子 | 孙辈复用仍不可见 | 显式「未观测不显示」，不伪造；第二版走 U0 事件（另批） |
| f34 R2-4 与 P-3 同文件 | 合并冲突 | 固定顺序 P-3 先，X-1 后；或同一 owner |
| 双 dev 触发 6144 门 | 系统风险 | 默认单 dev；双 dev 需 avail ≥15.5GB 且 subagent ≤2 |
| 探针复用旧资产未加无窗旗标 | 人类观感红线 | 复用前逐件检查 `creationflags=0x08000000` / `windowsHide`（§4.15） |

**当前不可判定（显式）**：
1. T3→start 帧的真实组成（含 restored HTTP 与 emit 开销）——未插桩。
2. `generating` 的置位时点与可靠性。
3. `probe_timeline.py` 能否在目标轮次内稳定捕获 intent（需先加标记）。
4. 子集恢复后 `tsc` 错误数的具体落点。
5. f34 T2/T3 在 H2=E/H4=A 口径下的父级零 user message 是否已完全达成（R2-4 未实现）。

---

## 十二、动作声明

- 本轮**只读**：源码、`dist` 文本、sqlite（只读比对不在本轮执行）、`public/` 只读检索（grep）、端口/内存探测。
- **未改**任何代码 / `public/` / 配置；**未重启** dev / 核 / 桥；**未杀**进程；**未发起** live 注入；**未跑** 构建。
- 本文件为 R9 拓扑优化**提案**，交付主线程 → GN-004 轻审查（G-T1）→ 人类批准；**不宣称 R9 / W1-β / 任何任务闭合**。
