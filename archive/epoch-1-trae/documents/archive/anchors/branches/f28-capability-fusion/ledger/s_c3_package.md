# S-C3 · f28 能力融汇静态收口包（2026-11-07）

> **角色**：S-C3（f28 能力融汇静态收口叶）。本包只做**静态设计/裁决包**：不跑 live、不重启共享面、不改产品码、不写 `public/`、不写 `current-note.md`、不写 rules/根 AGENTS、不写模块 0/3 生产写面。
> **写面**：本文件（`f28/ledger/**`）+ `note.md` 最小 append。
> **结论口径**：**f28 未闭合、不可签收**；本包**不宣称 C10/f28 闭合**，不代人类裁决、不代 GN-004 审查。
> **性质**：闸门包 / 裁决输入。所有“推荐”均为建议，不是裁决。

---

## 〇、四锚已读、输入与执行边界

### 0.1 四锚已读（原文）

- `四锚已读: spec.md / topology.md / tasks.md / checklist.md`（`.trae/specs/f28-capability-fusion/`，2026-11-07 10:20-10:35 逐份读原文）；同族 `note.md` 全文（至 2026-11-05 URSL 段）。
- 必读外部材料：`test_reports/f28/closeout_package.md`（rev.2 Q1-Q7 + rev.3）、`test_reports/f28/**` 关键证据、`s5-finalization/ledger/branch_gap_audit.md` §二 f28 行 + §四 C10 行、`s5-finalization/ledger/topology_opt_proposal.md` §2.3 令牌表 / §3.2 S-C 车道 / §3.3 L-10 / §4.1-4.3。
- **§16 说明**：`topology_opt_proposal.md` 全文无“§16”节（结构为 §〇~§十二）。本包按与该文等价的实际锚点消费：**§3.2 S-C3 行（line 173）、§3.3 L-10 行（line 192）、§2.3 TK-6/TK-10（line 119/123）、§4.1 S-C3 行（line 227）**。此偏差如实登记。
- `public/` 契约只读核对：`public/schema/capability/capability_semantics.schema.json`（1.0.0，11-06）、`public/schema/capability/CHANGELOG.md`、`public/schema/CHANGELOG.md` 相关条目。

### 0.2 锚点后新事实（比四锚 append 更新，必须并入现状）

| 新事实 | 时间 | 证据 | 对判据的影响 |
|---|---|---|---|
| i18n canonical 收口，`i18n:check` 红→绿 | 2026-11-05 | `test_reports/f28/w1/c7c8_20261104/i18n_check_after_canonical_20261105.txt`（exit 0）、`i18n_canonical_projection_20261105.md` | **C8-i18n 残余已消**（f28 键绿；`message.subagent` 已机械规范化、值零变更） |
| I4 契约化实现落位（生产者→public schema→消费者→桥端点） | 2026-11-06 21:43-21:49 | `test_reports/f28/w3/i4_impl_20261105/EVIDENCE.md`；`public/schema/capability/**`；`modules/模块0_核适配层/u0_capability_semantics_consumer.py`；`modules/模块3_控制面闸门/capability_semantics_projection.py` | **C2/C3 的“无生产消费者 / I4 直 import”现状被改写**；但 EVIDENCE 自记 **f28 I4 = 未闭合**（待独立核验/合流/部署） |
| 共享桥 8770 当前进程 | 2026-11-07 10:41 只读实测 | 8770 owner **11180**，`StartTime=2026-11-06 22:21:31`；命令 `python -m 模块0_核适配层.u0_http_bridge` | 锚点“8770 仍旧码”需按三维（进程 start / 文件 mtime / 端点）重判，见 §四 |
| 共享核 4096 当前进程 | 同上 | 4096 owner **9892**，`StartTime=2026-11-07 09:45:01`；`opencode serve --port 4096` | f28 不触核（V2 不适用）；仅作部署前置核对 |
| `u0_http_bridge.py` 最新改动 | 2026-11-07 08:45:57 | 273447 B；含 **F3-A mode token/audit**（L3405-3445、L5286/5393/5589）等**非 f28** 变更 | 当前 8770 进程（11-06 22:21 启动）**未加载**该版本；重启会连带部署他车道变更（见 §四风险） |

### 0.3 执行边界 / 资源 / wall

- 未起 dev、未连 CDP、未重启 4096/8770、未触碰人类 Cherry 23333、未 git、未调用 question。
- 资源门：2026-11-07 10:41 只读实测 free ≈ **10.7 GB**（≥6144 MB）、本进程 RSS ≈ **82 MB**（<1 GB）→ 资源门通过。
- **wall 如实登记**：本轮为静态只读整理，自首次工具调用至本包落盘约 **25 min**；若按本任务“静态 ≤5min”硬口径，**本轮超墙**（属只读检索/整理，不是测试执行；无 live、无 spawn、无共享面副作用）。登记为流程偏差，不据此判产品红/绿。

---

## 一、C1 / C2 / C4 / C6 残余 / C8 逐条

> 口径：按 `branch_gap_audit.md` §二 f28 行（未闭组 = C1/C2/C4/C6 残余/C8；C7 单列）。C3/C5 已被该审计移出未闭组，本包只作为 C8/部署依赖引用，不重开。

### 1.1 C1（能力矩阵与融汇设计）

| 项 | 内容 |
|---|---|
| **现状** | **已闭合（设计面）**。冻结矩阵 12 能力；核 in-scope 10 唯一 method+path / 11 有核路径条目；C5 冻结表 9 行（in 5 / out(native) 4）；compact 键 = `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`；触核判定 = **不触核**（V2 不适用）；原始契约判定 = **无需新增/修改 public 契约**。 |
| **证据** | `test_reports/f28/wp0_design/{README,capability_matrix_frozen,intent_alignment_frozen,contract_decision.json,kernel_touch_decision.json,matrix_exhaustive.json,red_first.txt}`；GREEN 两跑、RED `extra|missing|c5-missing|c5-extra|compact-old` 均 AssertionError + rc=1。 |
| **残余 / 缺口** | **R1** `regenerate` 路由条目 `CAPABILITY_ROUTES.path=/session/{sid}/prompt` 是复用哨兵；核实际 `SessionPaths.prompt=/session/:sessionID/message`、`promptAsync=/session/:sessionID/prompt_async`（`session.ts:126-127`）→ **文档/矩阵与核路由字面漂移**；生产桥无 `regenerate` handler（不产生行为错误，但矩阵“有核路径”口径需校正）。**R2** `unrevert` 无 UI 触发点（C5 归属）。**R3** `part.delete` 保留 cherry 原生（设计登记，无缺口）。**R4** I4：原“模块0→模块3 直接 import”在 11-06 已按人类 2026-11-04 裁决 **B（public 契约 + s0601）** 实现，但**未过独立核验/未合流/未部署**；且 C1 原“无需 public 契约”结论需与新增 `capability_semantics.schema.json`（1.0.0，s0601）**口径对齐**（不是违规，是结论演进）。**R5** `opencode/**` 无 pre-f28 全树基线 → C7 弱闭合。 |
| **最小修复 / 验证** | R1：把 route 条目改为 `/prompt_async`（或显式标 `reuse_non_production=true`）+ 重跑 `check_matrix_exhaustive.py` / `test_f28_route_coverage`；**只改文档/矩阵，不改行为**。R2：二选一——补 UI 触发点（C5）或人类确认“unrevert 仅作为 revert 态恢复入口、无独立 UI”的设计。R3：登记接受。R4：GN-004 审 I4 实现批 + 部署后 `GET /api/capability/semantics` 200/12 验证；并把 C1 契约结论追加为“设计期无需；I4 架构裁决后新增 1 条 public 契约（s0601）”。R5：走 C7 治理证据路（§二）。 |
| **owner** | C1/WP0 owner（文档 R1/R2/R3/R5）；C3 owner（R1/R4）；GN-004（R4）；Geass/人类（R4 契约演进口径）。 |
| **影响面** | R1 仅矩阵/文档；R2 UI；R4 架构/契约/部署；R5 治理证据。**不直接改变 f28 产品行为**（R4 已由 I4 实现批改变桥的消费方式）。 |

### 1.2 C2（机制层能力语义与幂等）

| 项 | 内容 |
|---|---|
| **现状** | **未闭合（锚点口径）**。机制语义 12/12、`SEMANTIC_VERSION=1.1.0`、`validate_semantics()` PASS、红先证成立；11-04 曾接“直接 import 模块3”的生产只读消费者（8 passed/1 skip，8770 404 负对照）。11-06 按 I4-B 改为 **生产者 artifact + public schema + 模块0 零模块3 import 消费者 + `GET /api/capability/semantics`**（EVIDENCE：m3 7 passed / m0 23 passed / 桥 72 passed；子进程断言不加载 `模块3...capability_semantics`）。 |
| **证据** | `test_reports/f28/wp1_mechanism/**`；`test_reports/f28/w2/c2_c5_20261104/README.md`；`test_reports/f28/w3/i4_impl_20261105/EVIDENCE.md`；`public/schema/capability/**`；`test_reports/f28/i4_contract_20261104/**`。 |
| **缺口** | ① **独立核验缺口**：I4 实现批自记“未执行独立核验/GN-004、未合流”；② **部署缺口**：8770 当前进程 start 11-06 22:21（晚于 11-06 21:44 consumer），**很可能已加载 I4 消费者**，但这是推断（重启非 f28 发起），需只读端点核对；`u0_http_bridge.py` 11-07 版本未加载；③ **判据口径缺口**：C2 的“运行时幂等”已由 C6 承接；是否以“机制语义 + 只读生产消费者”闭合 C2，需人类/GN-004 明确；④ 锚点正文存在“C2 已闭合（叶 scope）”与“C2 未闭合（机制侧）”并存（append 历史），需一次性收口。 |
| **最小修复 / 验证** | 静态+只读：`pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q`（期望 23 passed）→ 子进程断言 → 临时生产进程 HTTP 200/12 → 若允许，只读 `GET http://127.0.0.1:8770/api/capability/semantics`（应为 200/12/1.0.0/1.1.0）→ GN-004 审 I4 实现批 → 四锚 append 统一 C2 状态。**不改生产码**。 |
| **owner** | C2 owner + I4 实现叶；GN-004；主线程（四锚收口）。 |
| **影响面** | 通过则 C2 可从 P0 移出；不通过则 C2 继续未闭合。消费者为 **fail-closed**：schema/artifact 缺失时桥拒绝启动 → 部署前置必须保证 artifact 随工作区在场。 |

### 1.3 C4（渲染层 chatbox 融汇）

| 项 | 内容 |
|---|---|
| **现状** | **已闭合（rev.2 收窄口径；人类 2026-11-04 任务指令授权）**。新增融汇项 = `{revert, compact, fork}` 接桥；原生 9 项零回归；C4-e“会话标题”= 不适用（归 f29）。机判 GREEN 4/4、RED 2 反事实。 |
| **证据** | `test_reports/f28/w1/c45_20261104/{c4_narrowed.json,check_c4.py,red_first.txt,README.md}`；`wp3_chatbox/`（16 passed + `data-eureka-capability` 锚）。 |
| **缺口 / 残余** | ① **S1 授权终审确认**：收窄授权来自执行侧引述的人类 2026-11-04 任务指令，GN-004 要求人类终审确认（不确认则 C4 口径回到 rev.2 前）；② **C4-e f29 owner ack**：目前是 f28 只读分析，无 f29 owner 确认；③ **URSL P2c overlay**：11-05 在 H 组新增撤销/重做/恢复菜单与收据面板，但桥缺 `POST /api/session/:sid/undo|recovery`（G-P2C-1）、`vitest.config.ts` browser include 未登记（G-P2C-2）→ 运行时不可用；④ `i18n` 新键已由 canonical 收口覆盖。 |
| **最小修复 / 验证** | 人类确认收窄口径；f29 owner ack；把 URSL P2c **明确为 URSL 覆盖层、不静默扩 C4**（或显式纳入并补桥端点/测试登记）；重跑 `check_c4.py` GREEN/RED。 |
| **owner** | C4 owner + f29 owner + URSL owner + 人类。 |
| **影响面** | C4 当前在收窄口径下可视为已闭合；URSL overlay 的桥端点缺口是**独立支线风险**，不应倒灌为 C4 未闭合，但必须在签收材料中列明。 |

### 1.4 C6（跨层幂等贯通 + 三处一致性）

| 项 | 内容 |
|---|---|
| **现状** | **未闭合（锚点口径）**；机器面与 live 已强。缺陷 1（账本失效边）与缺陷 2（跨层重复触发）在私有桥 28770 + 共享 8770 新码（当时 23416）均 PASS：同 key 同 child；桥删/核删后同 key 新 child；revert 同 target；compact 同边界回放 `1→1→1`；canonical 键 `cap.fork...` / `cap.compact...content-2-...`。 |
| **证据** | `test_reports/f28/wp5_idempotency/{README,live_28770.json,pytest_green_r2.txt,pytest_red_first_r2.txt}`；`w1/residual_live_20261104/{c6_fork_tombstone.json}`；`w2/c2_c5_20261104/{c6_fork_tombstone.json,probe_regression_8770.py}`。 |
| **残余 / 缺口** | ① **O3**：compact 边界 = 非 compaction 消息 id 序列；**编辑既有 part / 切换 provider-model 不改键 → 同键回放旧摘要**（价值/语义取舍，未解决）；② **跨进程 in-flight**：仅单进程 `threading.Lock`，多桥/多进程并发同 key 可能各执行一次；③ **异常映射**：`map_error` 仅测试消费，生产 handler 未消费 → 用户侧错误形状可能不统一；④ **部署/复验**：当前 8770 进程（11180）虽晚于 C6 代码（11-04 15:53），仍须在部署窗后复跑 C6 矩阵；⑤ 生产账本已累计测试/生产行，需确认未污染语义（只读核对）。 |
| **最小修复 / 验证** | O3：三选一（A 接受为已知边界并写入签收材料 / B 把非 compaction 消息内容哈希或 provider-model 纳入键 / C 维持未闭合）；跨进程：A 接受（生产仅 1 桥）/ B 共享锁或核侧幂等 / C 维持；map_error：A 接受 test-only / B 生产 handler 消费；部署后复跑 `probe_regression_8770.py`（≤120s/案，经 F40）。 |
| **owner** | C6 owner；人类（O3/跨进程价值取舍）；C3 owner（map_error）；部署窗 owner（主线程 + TK-6 协同）。 |
| **影响面** | 若接受 O3 + 跨进程残余，C6 可闭合但**必须在 f28 签收材料中明示能力边界**；若选 B，需改键格式/锁架构，**现有账本键会失效**并需重跑 live。 |

### 1.5 C8（双通道全绿 + 回退可执行）

| 项 | 内容 |
|---|---|
| **现状** | **未闭合（锚点口径）**，但 11-04/11-05 后已大幅收窄：**i18n 已红→绿**（11-05 canonical，f28 键 `parent_sorted=true`；`message.subagent` 值零变更）；**C5-2 reload 已 PASS**（11-04 w2，43.6s，四值 PASS）；C3/C6 生产面 PASS；回退 = **沙箱最低口径达成**（`criterion_scope=sandbox_minimum`，`human_acceptance=待裁`）；typecheck = 2 web + 1 node **既有基线**（均非 f28，f28 文件零错误）；**PROD 正式 MDLT v2 = BLOCKED(resource)**（avail <6144），200/同 child 仅为附带观测。 |
| **证据** | `w1/c7c8_20261104/{i18n_check_after_canonical_20261105.txt,i18n_canonical_projection_20261105.md,rollback_drill_20261104.json,rollback_status.json,dual_channel.md,typecheck_*_rerun.txt}`；`w1/c8_live_20261105/SUMMARY.md`；`w2/c2_c5_20261104/{mdlt_c52.json,run_summary.json}`；`w1/prod_8770_20261104/{preflight.json,run_summary.json}`。 |
| **缺口 / 残余** | ① **PROD 正式 MDLT 未转 PASS**：需 `free ≥6144MB`（目标 8192）窗口 + 同一探针 ≤120s + F40 唯一入口；② **typecheck 字面全绿未满足**：2 web（`R2C1DetailSafe.r2c1.test.tsx` 的 `clusterIso`）+ 1 node（`EurekaAgentService.R9BusContract.test.ts`）为既有基线，需人类接受“f28 零错误、基线不计”或由归属车道修复；③ **回退仅沙箱最低口径**：未做 renderer UI live smoke，需人类接受或授权 live；④ **双通道聚合需刷新**：i18n 已绿、C5-2 已 PASS，旧聚合（仍写 i18n 红/BLOCKED）需重算；⑤ **回退清单对 URSL overlay 可能过期**：11-05 新增 H 组文件需并入 manifest。 |
| **最小修复 / 验证** | 资源窗 → 经 `test_entry_adapter.py` 跑 PROD C3/C6 探针（每案 ≤120s、整轮 ≤300s、`--approved-overrun` 仅在 120-300s 且带 approval-ref）；人类裁 typecheck 基线（接受/转 owner）；人类裁回退口径（接受沙箱/授权 live）；刷新 `dual_channel.md` + rollback manifest。 |
| **owner** | C8 owner；live 车道 L-10（主线程/组级）；f27/f34（typecheck 基线归属）；人类（口径接受）。 |
| **影响面** | C8 是 f28 签收的最后硬门；PROD MDLT 是唯一仍未取的 live 绿；typecheck/回退是口径接受项，不是 f28 产品红。 |

---

## 二、C7 public 半项：为何当前不可判定、需要什么、是否阻塞 C10

### 2.1 当前不可判定的原因（更新到 2026-11-07）

1. **无 pre-f28 基线**：仓库 `git` 无任何 commit、`public/` 未跟踪（`git_evidence.txt`）；11-03 快照只是“当时当前值”，不是“f28 改前值”。
2. **单快照不能证明“未改”**：11-03 快照聚合 `CACF58…7830`（46 文件）只能与之后同一快照比；窗口内他车道 mtime 变动无法归因。
3. **11-05/11-06 后 public 已发生“授权内”新增**：`public/schema/undo/**`（URSL，s0601/V-URSL-2 A）、`public/schema/capability/capability_semantics.schema.json` + CHANGELOG（f28 I4，s0601 `f28-i4-capability-semantics-20261104-r2`，Geass 执行）、f39 subagent 契约更新（11-06，s0601）——**46 文件聚合已过期**，不能再用“逐字节未变”作为 C7 判据。
4. **触核半项仍弱闭合**：`opencode/**` 自 11-01 零修改（newest 10-24）只是 mtime 证据，无全树 pre-f28 哈希基线；f28 的判定是“不触核”（V2 不适用），但证据强度仍是弱。

### 2.2 需要的独立证据（不由 f28 自证）

| # | 证据 | 产出者 | 判据 |
|---|---|---|---|
| E-C7-1 | **public/ 变更授权台账**：逐文件 sha256 + 变更时间 + 授权通道（s0601 submission_id / 人类裁决 ref）+ owner | Geass + 人类（治理面） | 每一条 public 变更都能映射到授权；无“无主变更” |
| E-C7-2 | **f28 窗口 public 变更清单**：f28 起始至今天的所有 public 增/改/删；明确哪些属 f28、哪些属他车道 | Geass/Homura + 各支线 owner ack | f28 的 public 变更只有 capability schema 一条（s0601），其余均有他车道授权 |
| E-C7-3 | **核零改动声明**：`opencode/**` 全树哈希（或等效快照）+ TK-10 未消费记录 | 核归属方 + f28 | f28 未触核；V2 不适用有记录 |
| E-C7-4 | **当前 public 聚合复算**：新文件集合的逐文件哈希 + 聚合（替代过期 46 文件值） | 任何独立复核者 | 可复算、可对照 E-C7-1 |

> 注：E-C7-1/E-C7-2 必须由 **Geass/人类/他车道 owner** 提供或确认；f28 自己写“我未改”不构成独立证据（自审不算）。

### 2.3 是否阻塞 C10

- **按判据映射：不直接阻塞 S5-C10**。`spec.md §三` 明确“主线判据 = S5-C10：核回滚/压缩/分叉 + cherry chatbox/会话栏能力在机制/桥/渲染贯通——本支线内拆为 f28-C2/C3/C4/C5/C6”。**C10 不含 C7**。
- **但阻塞 f28 签收**：f28 的 `f28-C1~C8` 全满足才是支线门槛；C7 是其中一条。
- **治理口径上的间接前置**：若 S5 收口要求“契约零未授权改动”作为全局声明，则 C7 的授权台账是该项的前提；此时它成为 C10 签收材料的**前置证据**，但不是 C10 判据本体。
- **结论**：**C7 不阻塞 C10 的定义面；阻塞 f28 签收与“契约零未授权”声明。建议与 C10 分开裁决，不要把 C7 的不可判定倒灌成 C10 红。**

---

## 三、Q1-Q7 人类裁决包（逐条，不自行拍板）

> 说明：Q1-Q7 原文见 `test_reports/f28/closeout_package.md` §五（2026-11-03 rev.2）。2026-11-03/11-04 后部分选项已由人类指令/执行批实际推进；下表把“已执行/已裁”和“仍需裁”分开，避免重复裁决，也避免把执行事实冒充裁决。

### Q1 · C1：WP0 正式收口与证据落点

| 项 | 内容 |
|---|---|
| 问题 | `w0/` 设计基线是否可作为 `wp0_design/` 等价证据并补正式收口记录？ |
| 现状 | **已按 A 执行**（人类 2026-11-03 Q1-A）：`w0/` 认定为等价证据；`wp0_design/` 9 件落盘；C1/WP0 = 已闭合（设计面）；H1/H2 已整改。 |
| 选项 | A 确认现有收口 + 只补 R1 路由字面/契约演进口径；B 重跑盘点；C 维持未闭合。 |
| 推荐 | **A**（确认 + 补 R1/R4 口径）。 |
| 影响面 | R1 仅文档；R4 需 GN-004/部署。C1 已不构成 P0。 |

### Q2 · C2：机制层“能力语义”范围

| 项 | 内容 |
|---|---|
| 问题 | C2 是要求“语义模块 + 生产消费者 + 运行时幂等”，还是可收窄？ |
| 现状 | 人类 2026-11-03“全部补干净”→ 实际按 A 走：语义 12/12 + 生产只读消费者（11-04 直 import，11-06 改 public 契约 I4-B）；运行时幂等由 C6 承接。**但 I4 实现未独立核验/未合流/未部署，C2 锚点仍记未闭合。** |
| 选项 | A 确认 C2 = “机制语义 12/12 + 只读生产消费者 + 运行时幂等由 C6 承接”（不再单独 live）；B 要求 C2 自己再做一轮运行时幂等 live（与 C6 重复）；C 维持未闭合。 |
| 推荐 | **A**（与 C6 分工一致，避免重复 live；条件是先过 GN-004 + 部署验证）。 |
| 影响面 | A 可移出 P0；B 增加重复 live/资源成本；C 保留 P0。 |

### Q3 · C3：桥层“贯通”的范围与生产接线

| 项 | 内容 |
|---|---|
| 问题 | compact 参数来源、生产 handler 消费路由表/账本、桥层幂等账本是否补齐？ |
| 现状 | **已按 A 执行**：compact 无 body → 200 `{"data":true}`（生产面）；9 handler 消费 `CAPABILITY_ROUTES`；账本 tombstone/liveness/compact 边界键落地；I4 按人类 2026-11-04 裁 **B（public 契约 + s0601）** 于 11-06 落位。残余：`map_error` 仅测试消费；`regenerate` 路由字面哨兵；I4 实现待核验/部署。 |
| 选项 | A 接受 `map_error` test-only + 修 R1 字面 + 部署验证；B 让生产 handler 消费 `map_error` + 修 R1；C 维持未闭合。 |
| 推荐 | **A**（最短路径；`map_error` 的用户侧收益需 UI 证据，当前无消费者）。若 UI 错误形状是签收关注点，则 B。 |
| 影响面 | A 仅文档/部署；B 改生产 handler + 回归 + 重新 live。 |

### Q4 · C4：菜单判据口径（C4-e 与原生项）

| 项 | 内容 |
|---|---|
| 问题 | C4 是“新增 revert/compact/fork 接桥 + 原生项零回归”（收窄），还是“原生项也接桥”（宽口径）？C4-e 会话标题归属？ |
| 现状 | **已按 A 执行**（人类 2026-11-04 任务指令）：收窄机判 GREEN/RED；C4-e 归 f29；原生 9 项零回归。**人类终审确认尚未落**（GN-004 S1）。 |
| 选项 | A 确认收窄 + f29 ack + URSL overlay 另算；B 扩大原生项接桥；C 维持未闭合。 |
| 推荐 | **A**（成本最低、与 11-04 指令一致）。 |
| 影响面 | A 只差确认；B 跨 f29/原生链路，高成本。 |

### Q5 · C5：会话栏判据整体

| 项 | 内容 |
|---|---|
| 问题 | 项集合 / reload 持久化 / f29 对账是否足够闭合 C5？ |
| 现状 | **已按 A 执行**：C5-1 项集合（冻结矩阵 9 行/in5/out4）闭合；C5-3 f29 只读对账闭合；**C5-2 reload 已 PASS（11-04 w2，43.6s，四值）**；已知边界：localStorage 是 UI 投影缓存、topic 删除不回收、UI 外 unrevert 不对账。 |
| 选项 | A 确认 C5 闭合 + 登记缓存生命周期边界；B 追加 home 有机路径/缓存回收；C 维持未闭合。 |
| 推荐 | **A**（边界已登记；B 可作为后续优化，不阻塞）。 |
| 影响面 | A 移出未闭组；B 需改 UI/缓存 + 重跑 live。 |

### Q6 · C6：跨层幂等范围（价值取舍）

| 项 | 内容 |
|---|---|
| 问题 | 是否接受 O3（compact 内容盲区）与跨进程 in-flight 残余，以换取签收？ |
| 现状 | 新码 live PASS；O3/跨进程残余如实登记；`map_error` test-only；8770 当前进程需部署窗复验。 |
| 选项 | **A（价值损失选项，明确标注）** 接受 O3 + 跨进程 + `map_error` test-only 为已知边界，C6 以“单桥、消息 id 边界”口径闭合；**B（价值对齐）** 把内容哈希/provider-model 纳入 compact 键 + 共享锁/核侧幂等 + 生产错误映射，重跑 live；C 维持未闭合。 |
| 推荐 | 若目标是**最短可签收**：A（但必须在签收材料明示“编辑既有 part / 换模型后压缩可能回放旧摘要”）；若目标是**严格 I2**：B。 |
| 影响面 | A 登记残余即可；B 改键格式（旧账本键失效）、改锁/核接口、全量 live 重跑。 |

### Q7 · C7 / C8：指纹基线与回退

| 项 | 内容 |
|---|---|
| 问题 | C7 无 pre-f28 public 基线；C8 的 typecheck/回退/PROD MDLT 如何收？ |
| 现状 | C7 = 当前不可判定（无基线；新增授权变更使 46 文件快照过期）；C8：i18n 已绿、C5-2 PASS、回退=沙箱最低口径（待裁）、PROD 正式 MDLT=BLOCKED(resource)、typecheck 2 web+1 node 既有基线。 |
| 选项（C7） | A 接受“无字节基线”，改以 **public 变更授权台账 + 当前复算** 闭合；B 设法补历史基线（若无备份则不可行）；C 维持不可判定。 |
| 选项（C8） | A 资源窗跑 PROD MDLT + 人类接受 typecheck 基线 + 人类接受沙箱回退；B 归属方修 typecheck + 授权 renderer UI live 回退 smoke；C 维持未闭合。 |
| 推荐 | **C7-A + C8-A**（最短；但价值损失必须明示：C7 无法字面证明“逐字节未变”，C8 回退仅沙箱最低口径/typecheck 仅“f28 零错误”）。 |
| 影响面 | C7-A 需 Geass/各 owner 出授权台账（不是 f28 自证）；C8-A 需一次资源窗 + 两项人类接受。 |

### 3.8 待裁清单（只列仍需人类动作的）

1. Q4：确认 C4 收窄口径（否则 C4 回到未闭合）。
2. Q2：确认 C2 = 机制语义 + 只读生产消费者（运行时幂等由 C6 承接）。
3. Q3：`map_error` test-only 是否接受；R1 修字面是否授权。
4. Q6：O3 + 跨进程 in-flight 是接受（A）还是投资（B）。
5. Q7-C7：是否接受“无 pre-f28 字节基线 + 授权台账”闭合路。
6. Q7-C8：是否接受 typecheck 基线 / 沙箱回退；是否排资源窗跑 PROD MDLT。
7. 最终：`[V]f28-1`（与 f27 合并坐签）——**必须待全部判据闭合/人类接受后**。

---

## 四、8770 部署面“仍旧码”：文件 / 区段 / 令牌 / 迁移 / 风险 / 回退

> **不执行**。以下为静态迁移包；任何重启必须按 TK-6 协同窗口执行。

### 4.1 当前只读事实（2026-11-07 10:41）

| 项 | 实测 |
|---|---|
| 共享桥 8770 | owner **11180**；`StartTime=2026-11-06 22:21:31`；`python.exe -m 模块0_核适配层.u0_http_bridge` |
| 共享核 4096 | owner **9892**；`StartTime=2026-11-07 09:45:01`；`opencode.exe serve --port 4096` |
| 桥代码最新 mtime | `u0_http_bridge.py` **2026-11-07 08:45:57**（273447 B） |
| 结论 | 当前 8770 **早于** 11-07 桥改动；f28 的 11-04 C6 代码（15:53）与 11-06 I4 消费者（21:44）**早于** 进程 start → **可能已加载**，但重启非 f28 发起，必须只读端点核对后才能改写“仍旧码”口径 |

### 4.2 部署差异（f28 相关文件 / 区段）

| # | 文件 | 区段 / 行 | 作用 | 当前 8770 是否可能已加载 |
|---|---|---|---|---|
| D1 | `modules/模块0_核适配层/u0_http_bridge.py` | L98-176（imports + consumer + `capability_semantics_projection`）；L344-413 `_build_capability_request`；L443-482 `_replay_is_alive`/key lock；L3501-3610 `_forward_capability`/账本/dedupe；L3620-3730 能力 handler；L2991 `/api/capability/semantics` 路由；L4131-4133 handler | f28 C2/C3/C6 生产面 | 11-06 版本：**可能**（start 22:21 > 21:44）；11-07 版本：**否** |
| D2 | `modules/模块0_核适配层/u0_capability_ledger.py` | L51-284（`LEDGER_CREATIVE_CAPABILITIES` / `REPLAYABLE_CAPABILITIES` / tombstone / liveness / resource_ids） | C6 | **是**（mtime 11-04 15:53 < start） |
| D3 | `modules/模块0_核适配层/u0_session_capability_bridge.py` | L39-140（`CAPABILITIES`/`CAPABILITY_ROUTES`）；L247-328 `build_request`；L361+ `map_error` | C3 路由表 | **是**（mtime 11-04 14:35） |
| D4 | `modules/模块0_核适配层/u0_capability_semantics_consumer.py` | 全文件（public schema 校验 + mtime 缓存 + 深拷贝 + fail-closed） | C2/I4 | **大概率是**（mtime 11-06 21:44 < start 22:21） |
| D5 | `modules/模块3_控制面闸门/capability_semantics_projection.py` + `data/capability_semantics.projection.json` | 生产者 / artifact（12 项 / schemaVersion 1.0.0 / semanticVersion 1.1.0） | C2/I4 | artifact 被 D4 读；生产者本身不被桥 import |
| D6 | `modules/模块3_控制面闸门/capability_semantics.py` | 全文件（12/12 语义） | C2 | **是**（mtime 11-04 15:28） |
| D7 | `public/schema/capability/capability_semantics.schema.json` + `public/schema/capability/CHANGELOG.md` | 契约 1.0.0 | C2/I4 | consumer 冷路径读取（已落位 11-06 21:15） |

### 4.3 令牌

| 令牌 | 与本次部署的关系 | 要求 |
|---|---|---|
| **TK-6 共享核 4096 / 桥 8770** | **必需**：8770 是全机共享、所有支线 attach；重启影响所有会话 | **只读 attach；不重启/不替换；变更走协同**。必须经 `cross-branch-coordination`：落协同锚点 → 逐级请示 → 涉争面冻结 → 获各支线 ack 与避让窗口 → 才可重启；**不得单方重启**。 |
| **TK-10 `opencode/` 触核写面** | **不消费**：f28 判定不触核（V2 = 不适用）；核 `session.ts` 零改动 | 本次部署**不需要** TK-10；**不得**在部署中顺带改核。若未来需改核，重开 V2 + TK-10（f28→f29 顺序）。 |
| TK-3 `modules/模块0` U0 桥 | f28 WP2 写面；本次部署不写代码，只重载 | 部署窗口内**不得**有其他支线写 `u0_http_bridge.py`；先快照再重启。 |
| TK-2 `modules/模块3` | f28 WP1；本次只读 artifact | 部署窗口内不得重生成 artifact（除非确认语义/契约未变）；`--check` 通过。 |
| TK-4 `public/` | f28 I4 契约已由 Geass 落位 | 本次**不新增/不改** public；若需回退契约，走 s0601，不得直接编辑。 |

### 4.4 迁移步骤（不执行；按 F40 唯一入口）

1. **只读前置**：8770/4096 owner + start；`runtime_ports*.json` 三源；`/healthz` / `/api/health`；free ≥6144MB（目标 8192）；确认无 in-flight 会话；确认无其他支线在写 `u0_http_bridge.py`。
2. **协同**：按 TK-6 发协同通告，取得各 attach 支线 ack + 避让窗口；冻结共享面；登记窗口 owner。
3. **快照**：把 D1-D7 当前字节复制到 `test_reports/f28/deploy_<date>/pre/`；记录 sha256（**无 git 基线，快照是回退唯一依据**）。
4. **语义/契约前置**：`python -m 模块3_控制面闸门.capability_semantics_projection --out ... --check` 绿；`public/schema/capability/capability_semantics.schema.json` sha256 与 manifest 一致；artifact 在场。
5. **重启**：只停 8770 的 **PID 树**（不按名、不 `/T` 模糊杀），按 launcher 起当前工作区代码；确认新进程 start 晚于 D1 mtime；4096 不动。
6. **部署后回归（每案 ≤120s，整轮 ≤300s；经 `test_entry_adapter.py`）**：
   - C2：`GET /api/capability/semantics` → 200 / 12 / schemaVersion 1.0.0 / semanticVersion 1.1.0；子进程断言不加载 `模块3...capability_semantics`。
   - C3：`POST /api/session/:sid/summarize` 无 body → 200 `{"data":true}`；compaction 0→1。
   - C6：同 key ×2 fork → 同 child；桥删/核删 → 同 key 新 child；revert 同 target；compact 同边界回放计数不增。
   - 负对照：能力端点无 404；`/healthz` 200；kernelChannel up；4096 owner 不变。
7. **证据/清理**：落 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / stdout/stderr / resources / orphans；清理测试会话；按 PID 精确处理；owner 前后对照。
8. **回滚（同窗口预授权）**：见 4.6。

### 4.5 风险

| # | 风险 | 说明 | 缓解 |
|---|---|---|---|
| R-1 | **连带部署他车道变更** | 11-07 `u0_http_bridge.py` 同时含 F3-A mode token/audit（L3405-3445 等）、11-07 `u0_governance_consumer.py`、prompt segment sink、f34 等变更；重启会一并加载 | 选 A：联合部署，他车道 owner 到场 ack 并各自回归；或选 B：f28 先用私有桥 28770 验证，共享 8770 等联合窗口 |
| R-2 | **无 git 基线** | 仓库无 commit，回退只能靠文件快照 | 部署前必须做 D1-D7 字节快照 + sha256；不得跳过 |
| R-3 | **fail-closed 消费者** | artifact/schema 缺失或非法 → 桥拒绝启动 | 部署前 `--check` + schema/artifact 在场检查；失败即回退 |
| R-4 | **共享桥重启影响全体** | 所有 attach 支线的会话面/事件流会重置 | TK-6 协同 + ack + 避让窗；窗口内暂停其他重活 |
| R-5 | **账本键/内容** | 生产 `data/capability_ledger.jsonl` 已累计行；改键或回滚可能造成回放语义漂移 | 只读快照账本；本次不改键；O3 若选 B 需单独批 |
| R-6 | **重启后行为漂移** | 非 f28 变更可能改变 mode/governance 行为 | 部署后跑 f26/f39/f34 的最小 smoke（由各 owner 提供） |
| R-7 | **资源不足** | 重启峰值 + 他车道负载可能 <6144MB | 前置资源门；不满足则 `BLOCKED(resource)`，不硬起 |

### 4.6 回退（分级）

| 级 | 动作 | 前提 / 代价 |
|---|---|---|
| **L1（首选）** | 用部署前 `pre/` 快照覆盖 D1-D7，再按同窗口第二次协调重启 8770 | 必须有字节快照；第二次重启仍在协同窗口内（预授权） |
| **L2（I4 回退）** | 按 `test_reports/f28/i4_contract_20261104/ROLLBACK.md`：恢复桥 `from 模块3... import capability_semantics`，删 consumer/生产者/artifact，撤销 public schema + CHANGELOG，恢复测试 | 需改代码 + 第二次重启；I4 状态回到 `未闭合（G-C2-I4-1）`；**不得**宣称 I4 已闭合 |
| **L3（停桥）** | 精确停 8770，通知各支线；由 owner 协商恢复 | 影响全体；只在 L1/L2 不可行时使用 |
| **不可逆点** | 无（契约是新增、无数据迁移）；但**无 git 时**回退依赖快照 | 快照是硬前提 |

---

## 五、收口预审闸门包（P0/P1 + 最短路径）

### 5.1 P0（不解决则 f28 不可签收）

| # | P0 | 现状 | 最短动作 | owner | 预估 |
|---|---|---|---|---|---|
| P0-1 | **Q2/Q3/Q4/Q5/Q6/Q7 人类裁决** | Q1 已裁；其余部分已执行但终审未落 | 一次性呈 H1 裁决包（§三 3.8） | 人类 + 主线程 | 0.5 天 |
| P0-2 | **I4 实现独立核验 + 合流** | 11-06 实现绿；未 GN-004/未合流 | GN-004 审 `w3/i4_impl_20261105` + `i4_contract_20261104`；通过后合流 | GN-004 + f28 owner | 0.5-1 天 |
| P0-3 | **8770 协同部署 + 部署后回归**（或人类显式接受“共享面不部署、仅私有桥验证”） | 当前 8770 早于 11-07 桥代码；f28 代码可能已部分加载但未证实 | 按 §4.4 执行；先只读核对，再联合窗口（R-1） | 主线程 + TK-6 协同 + 各 owner | 1 窗口（≤5min 测试 + 协调） |
| P0-4 | **C8 PROD 正式 MDLT** | 正式 = BLOCKED(resource) | `free ≥6144`（目标 8192）窗口 + F40 适配器 + C3/C6 探针 ≤120s | L-10 + S-C3 | 1 窗口 |
| P0-5 | **C7 public 授权台账** | 无 pre-f28 基线；新增授权变更使旧快照过期 | Geass/各 owner 出 E-C7-1/E-C7-2；f28 复算 E-C7-4 | Geass + 各 owner | 0.5-1 天（并行） |
| P0-6 | **C8 口径接受**：typecheck 基线 + 沙箱回退 | 2 web + 1 node 既有；沙箱最低口径待裁 | 人类接受或转 owner 修；回退接受沙箱或授权 live | 人类 + f27/f34 owner | 0.5 天 |
| P0-7 | **最终 GN-004 T3 + `[V]f28-1`** | T3 第二轮 = 警示放行；签收未达 | 全部 P0 清后复审 + 与 f27 合并坐签 | GN-004 + 人类 | 1 天 |

### 5.2 P1（不阻断签收，但应在收口材料中闭环/登记）

| # | P1 | 最短动作 |
|---|---|---|
| P1-1 | C1 R1 `regenerate` 路由字面漂移 | 改 route 条目为 `/prompt_async` 或标 sentinel + 重跑矩阵机判 |
| P1-2 | C1 R2 `unrevert` 无 UI | 人类确认“无独立 UI”或 C5 补触发点 |
| P1-3 | C1 契约结论演进 | 追加“设计期无需 public；I4-B 后新增 1 条（s0601）” |
| P1-4 | C2 锚点状态并存 | 四锚 append 统一为“机制+只读消费者（待核验/部署）”或“已闭合（裁决后）” |
| P1-5 | C3 `map_error` test-only | 人类接受或生产 handler 消费 |
| P1-6 | C6 O3/跨进程登记 | 写入签收材料“能力边界” |
| P1-7 | C8 双通道聚合刷新 | 用 i18n 绿 / C5-2 PASS 重写 `dual_channel.md` |
| P1-8 | C8 回退 manifest 纳入 URSL overlay | 补 11-05 H 组文件 |
| P1-9 | URSL P2c 桥端点/include（G-P2C-1/2） | 转 URSL/集成叶，不静默算入 C4 |
| P1-10 | typecheck 基线归属 | 转 f27/f34 owner 或登记 |

### 5.3 最短路径（建议顺序）

1. **呈 H1 裁决包**（P0-1，含 §三 3.8 的 6 个待裁项）。
2. **并行静态**：P0-5 C7 授权台账（Geass/各 owner）+ P1-1/P1-3/P1-4/P1-7 文档收口。
3. **GN-004 审 I4 实现**（P0-2）。
4. **联合 8770 部署窗**（P0-3）：先只读核对；若 8770 已含 f28 代码，则只跑回归；若不含，则按 §4.4。部署后立即 C2/C3/C6 回归。
5. **资源窗 PROD MDLT**（P0-4）+ C8 口径接受（P0-6）。
6. **最终 GN-004 T3 + 人类 `[V]f28-1`**（P0-7，与 f27 合并）。
7. 全程不宣称 C10/f28 闭合；每步留三段交接与证据。

---

## 六、三段交接（rules-5 §二）

### (1) 工程过程

读 f28 四锚原文（spec/topology/tasks/checklist）+ note；读 closeout_package rev.2/rev.3、branch_gap_audit f28 行与 C10 行、topology_opt_proposal 令牌/S-C/L-10 行；读 `test_reports/f28/**` 关键证据（wp0/wp1/wp5/w1 各批/w2/w3/i4_contract）；只读核对 public capability 契约、模块0/3 关键代码区段、当前 8770/4096 owner 与 start、文件 mtime；产出本包 + note append。

### (2) 交接状态

- **三值：未闭合**。`f28 整体未闭合、不可签收`；本包不宣称 C10/f28 闭合。
- 判据现状：C1 已闭（设计面，R1-R5 残余）；C2 未闭（实现/消费绿，待独立核验+部署+口径）；C3 生产面闭（map_error/R1/部署残余）；C4 已闭（收窄，待终审确认 + URSL overlay）；C5 已闭/待确认（C5-2 PASS）；C6 未闭（O3/跨进程/map_error/部署复验）；C7 当前不可判定（无基线 + 授权变更）；C8 未闭（PROD MDLT/typecheck/回退口径）。
- 决策面：Q1 已裁；Q2-Q7 仍有待裁项（§3.8）；8770 部署未执行；GN-004 T3 仍为警示放行。
- 接续入口：本包 §三（裁决）、§四（部署）、§五（最短路径）；原始证据 `test_reports/f28/**`。

### (3) 最终结果

- 产出：`.trae/specs/f28-capability-fusion/ledger/s_c3_package.md`（本文件）+ `note.md` 最小 append。
- 边界：未写 `current-note.md`、`public/**`、产品码、rules、根 AGENTS、模块0/3 写面；未起 dev；未重启 4096/8770；未触碰 Cherry 23333；未 git；未调用 question。
- 资源：free ≈10.7GB（≥6144）、本进程 RSS ≈82MB（<1GB）。
- wall：静态只读整理约 25min（超本任务 5min 静态口径，已登记为流程偏差；非测试执行、无 live/无 spawn/无共享面副作用）。

---

## 附录 A · 关键证据索引

| 主题 | 路径 |
|---|---|
| C1/WP0 | `test_reports/f28/wp0_design/**` |
| C2 机制 | `test_reports/f28/wp1_mechanism/**` |
| C2 生产消费 | `test_reports/f28/w2/c2_c5_20261104/**`；`test_reports/f28/w3/i4_impl_20261105/**` |
| C3/C6 live | `test_reports/f28/wp5_idempotency/**`；`w1/residual_live_20261104/**`；`w2/c2_c5_20261104/**` |
| C4/C5 | `test_reports/f28/w1/c45_20261104/**`；`c5_wire_20261103/**`；`c5_agents_20261103/**` |
| C7/C8 | `test_reports/f28/w1/c7c8_20261104/**`；`w1/c8_live_20261105/**` |
| PROD 8770 | `test_reports/f28/w1/prod_8770_20261104/**` |
| I4 契约 | `test_reports/f28/i4_contract_20261104/**`；`public/schema/capability/**` |
| 当前 public 快照 | `test_reports/f28/public_fingerprint_snapshot_20261103.json`（已过期，仅历史） |

## 附录 B · 复算命令（只读/测试；执行须经 F40 唯一入口）

```powershell
# C2 消费者（通道 A）
python -m pytest modules/模块0_核适配层/test_f28_capability_semantics_consumer.py -q
# C2 生产者/契约
python -m pytest modules/模块3_控制面闸门/test_capability_semantics_projection.py -q
python modules/模块3_控制面闸门/capability_semantics_projection.py --out modules/模块3_控制面闸门/data/capability_semantics.projection.json --check
# C3/C6 回归（需 8770 可 attach；HTTP-only）
python test_reports/f28/w2/c2_c5_20261104/probe_regression_8770.py
# C4/C5 机判
python test_reports/f28/w1/c45_20261104/check_c4.py
python test_reports/f28/w1/c45_20261104/check_item_sets.py
# C7 复算（当前 public 聚合；替代过期 46 文件值）
# 见 `test_reports/f28/w1/c7c8_20261104/public_aggregate.txt` 的口径，重新枚举当前文件
# C8
python run_pnpm.py run i18n:check
python run_pnpm.py run typecheck:web
python run_pnpm.py run typecheck:node
```

> 正式执行/复跑/取证一律经 `test_reports/_harness/test_entry_adapter.py`（AGENTS §4.13 F40）；本包未执行上述命令。
