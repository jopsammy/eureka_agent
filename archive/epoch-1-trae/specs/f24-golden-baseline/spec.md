# f24-golden-baseline · 黄金基线套装（A 全量 + B 全量剧本 + RT 红队）· 定形面（spec.md）

> **状态**：**规划中（T1-R3 阻断 → v4 修正 → T1-R4 阻断 → v5 修正 → T1-R5 = 警示放行）**｜2026-11-07。**本文件不宣称任何闭合**；进入 GB1 待人类裁决；未执行项一律三值/六值登记。
> **委派与审查口径**：`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；子代理可在自身委派范围内自行发起并闭环 GN-004，不得越级宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。
> **锚位**：本支线**任务四锚之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md / 交接=note.md）。
> **定位**：**f24 后继支线，不是原地改写**。`f24-dual-channel-suite/` 与 `f24-beta-final-freeze/` 保持原样（只读引用）；本支线吸收 f24 条件闭合基线 + 为 F24-β 提供前置黄金基线 + S5 全支线证据，产出**黄金基线套装**。
> **上级依据**：`AGENTS.md §4.10/§4.13/§4.15/§4.16`（含 **§4.13 v46 代码级时间墙**）；`s5-finalization` f24 行 / W1 / 测试装置；人类 2026-11-06 指令（黄金基线全面升级：A 全量 + B 全量剧本 + 红队，然后以该基线对 S5 整体做 A+B+RT 直至人类活测前夕）。

> **修订记录 v1（2026-11-06）**：初版规划——五工作路（GB-M / GB-A / GB-B / GB-RT / GB-F）、三通道（A/B/RT）、五批次（GB0–GB4）、f24 带入残余逐条处置。
> **修订记录 v2（2026-11-06，GN-004 T1 阻断修正）**：吸收 **§4.13 v46**（代码级时间墙 / `time_wall` 强制字段 / P0 事故 / D-T1~D-T5 / 手册 §B-增补16）；修正 **P0-1**（28/136 口径 → 五段链，13 分项 + G2 UI 重跑，6 未执行点剔除/BLOCKED）；**P0-2**（复用改为可复算前置门：env fingerprint + 契约 @version/hash）；**P0-3**（f39 W7 live FAIL 逐条入残余 R10–R17）；**P0-4**（C-GB-2 删除「逐组」放水口，逐条不可消除证明 + 逐条 V-GB-2）；**P0-5**（MIS 改为对依赖 DAG 重算，统一 GB-LIVE/M2 依赖）。P1：新增 `GB-RUN` / `GB-WALL` WP、GB0 判据、G2 closeout、F24-β 口径、RT oracle 来源、SI 调度、RT 双真值/不可机判收敛、红先证 external/live、typecheck 复现与失效条件、note 读取粒度、规划变更记录（`ledger/gn004_t1_fix.md`）。P2：口径统一、checkpoint 命名、known_diffs schema、负载敏感例外、f24 主表哈希只读、写面统一、f28 4→5 key 证据。**（v2 的 28 分解与「6 点剔除」表述已被 v3 更正；以 v3 为准。）**
> **修订记录 v3（2026-11-06，GN-004 T1-R2 阻断修正）**：**HARD-1** 重建 28/136 对账：`28 = 15 execution_covered（≥1 executed 路径；其中 6 个仍有未执行子路径） + 13 execution_covered_partial`；删除「1 路径 executed」；「13 案/轮（12 pass + 1 partial（v4 更正：B-05/E2 M3；G2 UI 另计））」与「13 个 partial id」单列；6 点改为「补跑未执行子路径 / 标 partial + 未闭合子项」，**不再无准则剔除**。**HARD-2** prep 改为「窗口领用/前置门准备，不依赖静态产物、不作为独立 WP/MIS 顶点」；inject ← prep + A1/B1/RT1；删除「prep 依赖 A1/B1/RT1」与「唯一最大反链」。**HARD-3** 残余表增「前置门证据 / 消除尝试及失败证据」；GB-B1 输入补 136 id 表 + 映射规则；产出 `mapping_source`/`mapping_verified`；`audit_points.py` 增 65 路径全用 + 136↔65 双向断言。P1：G2 GB4→GB3、current-note 子代理禁改/主线程 G2 例外、time_wall 全字段、note 读 AGENTS §4.13 原文、CP 命名统一、五态/三值映射、f39 PASS 补 T9 record/S3-S5 kernel、GB-M1 brief 统一、残余六值。

> **修订记录 v4（2026-11-07，GN-004 T1-R3 阻断修正）**：**HARD-4**——全锚纳入 **F40 唯一测试入口适配器**：新增 **GB-I13**；`GB-I8` 升级为**六值**（PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT）；输出契约、C-GB-7、GB-WALL、GB-RUN、GB-LIVE、tasks 委派、checklist §八 全部改为经 `test_reports/_harness/test_entry_adapter.py`；适配器证据契约 10 件；`time_wall.json` 补 `overrun/approved_exception/wall_violation`；审批门写入 `--approved-overrun --approval-ref` / `--human-approved --approval-ref`。**P1**：13 案/轮 partial 归因改 **B-05/E2 M3 腿**（G2 UI 另计）；R16 统一「未执行（不计 verdict）」；R12/R13 改「风险登记（不计 verdict），T13 本身 PASS」；time_wall 全字段；ledger 状态校正；note 读取补 v3/v4 + AGENTS F40 原文；65 路径 14 条孤立路径显式处置；RT-S5 口径改「16 案覆盖 13 类」。

> **修订记录 v5（2026-11-07，GN-004 T1-R4 阻断修正 HARD-5）**：**统一闸门最小证据集**——每案 = run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）= 10 件，另加 `selfcheck/red_first/defects`；删除「四件套」弱口径，只校 4 件即 PASS = 绕过 F40。**summary 位置**——run 级而非每 case。**`time_wall.json` 字段**按适配器实际 schema（`approval.approved_overrun`/`approval.human_approved`；`resource/cleanup/evidence` 不在该文件）。**删除 `--offset`**，改 `--script-arg --offset --script-arg <N>`。**纳入 1536 重载例外**（仅 cherry renderer-browser / web typecheck，人类审批 `--rss-limit-mb 1536 --approval-ref`）。**台账校正**（T1-R3/T1-R4 = 阻断，补 `r3_fix`/`r4`）。**孤立路径 14→18**（补 `B04-F12/F13`、`B05-E08/E10`；审计侧构造、待复核）。**P1-i/j/k**（GB-F1 依赖补 M2；`checklist §二` 裸 `run_l*` 改适配器入口；行号引用去脆化）。
> **修订记录 v6（2026-11-07，人类裁决回灌 · 意图/拓扑修订）**：定位校正为「**前 S5 基线的尾部重建**」；覆盖 **全部 S5 + F40**（矩阵 22/22；F40 = 基线组件）；cadence 改为**连续基线滚动 + 多窗口并行**（否决保守节奏）；拓扑改为**多 offset 多窗口**（45/46/47…）；**D 类**先优化、2G 须物理硬阻断 + GN-004 同意、未获同意前 1536 上限；**A/B/C** 执行口径（A 预授权 / B 逐条二分 / C 先 triage）；**人类活测回灌 append-only**。**仅追加/新章节，不改冻结值与历史；不宣称闭合；不启动 GB2**。

---

## 〇、Why（人类指令的诉求）

f24 已把「一张映射表 + 一套双通道套装 + 一条基线」搭起来，但人类 2026-11-06 判定其只是**条件闭合**：

- 通道 B **设计面 136/136，执行面仅 28/136**，108 条未执行（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）；
- **红队未纳入** f24 主套装（f38 红队、f13 B6/B7 对抗、S5 新攻击面均未成为基线的一等公民）；
- **F24-β 未启动**（分发前再冻结职责悬空）。

人类要求把黄金基线支线**全面升级**，使其同时包含：

1. **机械化过饱和测试（通道 A，L0–L5）**——全量、可复跑、零红或人类接受残余；
2. **全套全局 MDLT 剧本（通道 B）**——可复跑脚本注册表 + 逐环机判，**136/136 覆盖点全部有执行证据或六值登记**；
3. **红队攻击剧本（RT）**——合并 f38 红队 45 案（+8 UNDECIDABLE 回审）+ f13 B6/B7 对抗 + 新 S5 攻击面，**每案必须有「预期拒绝 / 预期收敛」判据**。

然后以该黄金基线为前提，对 S5 整体做 **A + B + RT**，直到人类活测前夕。

**与 f24 的本质差异**：f24 的闭合口径允许「108 条三值登记即条件闭合」；黄金基线的闭合口径要求「**执行面全量**」——要么真实执行并六值判定，要么因真实装置/权限约束判 `BLOCKED/UNDECIDABLE` 且**逐条说明不可消除的原因**。**「未执行」不得再被当作「已登记即闭合」。**

---

## 一、目的与输出

**总目的**：把黄金基线做成「跑一次即知是否动了 S0–S5 机制基线」的**唯一可复跑总装**，并作为人类活测前的最后机器闸门。

**输出契约（八件）**：

| # | 产出 | 消费方 | 载体 | 承载 WP |
|---|---|---|---|---|
| 1 | **A 全量套装**（L0–L5，全部入口可复跑） | 全体 / 后续改动 | `test_reports/f24gb/channelA/**` | GB-A1 / GB-A2 |
| 2 | **B 全量剧本注册表**（136 覆盖点 × 触发路径 × 逐环机判 × 可复跑脚本） | 全体 / 人类活测 | `test_reports/f24gb/channelB/**` | GB-B1 / GB-B2 |
| 3 | **RT 红队剧本集**（f38 45 + f13 B6/B7 + S5 新面） | 治理 / 安全 / 人类 | `test_reports/f24gb/redteam/**` | GB-RT1 / GB-RT2 |
| 4 | **映射表增量**（append-only，补全 S5 新语义） | 各支线 / GN-004 | `.trae/specs/f24-golden-baseline/ledger/semantic_map.delta.md`（引用 f24 主表，不复制） | GB-M1 / GB-M2 |
| 5 | **冻结快照 R-GB**（数字链 + 环境指纹 + 零劣化对账 + 残余六值） | 人类 / 分发 | `test_reports/f24gb/freeze/**` | GB-F1 / GB-F2 |
| 6 | **可复跑入口 runbook**（A/B/RT 三通道，分片 ≤5min） | 全体 | `test_reports/f24gb/runbook.md` | **GB-RUN** |
| 7 | **F40 适配器证据包**：每案经 `test_entry_adapter.py`，落 **run 级 `summary.json`** + **每 case 9 件**（`result.json` + `time_wall.json` + `preflight.json` + `cmd.json` + `stdout.log` + `stderr.log` + `progress.txt` + `resources.json` + `orphans.json`）= 10 件；另加 `selfcheck.json` / `red_first.json` / `defects.json` | GN-004 / 人类 | `test_reports/f24gb/wall/**` | **GB-WALL** |
| 8 | **规划变更与 T1 修正记录** | GN-004 / 续接者 | `ledger/gn004_t1_fix.md` | GB-0（主线程/规划叶） |

> 证据域统一前缀 `test_reports/f24gb/`（新目录，**不覆写** `test_reports/f24/**`；f24 证据只读引用）。**f24 主表只读断言**：`ledger/semantic_map.delta.md` 首部必须记录 f24 `semantic_map.md` 的 SHA-256；GB-M2 定稿时重算，若变化即 `BLOCKED`（见 checklist §八）。

---

## 二、不变量（GB-I1..GB-I12）

| # | 不变量 |
|---|---|
| **GB-I1** | **继承 S5 总门不变量 I1–I8**：核零改动口径、`public/` 走 s0601、治理三族权限不回退、GN-004 无知之幕不削、可插拔无损、双通道闸门、锚点含 topology、两线正交。 |
| **GB-I2** | **局部 / 全局分工铁律**：局部支线的过饱和测试与 MDLT 归各支线；本支线**只做全局**、跨支线复用的黄金基线，**不替各支线做局部测试**，**不覆写** `test_reports/f2N/**`。 |
| **GB-I3** | **A + B + RT 三通道全绿才进人类活测**：任一通道不满足 → 不得宣称「可进人类活测」。缺 RT = 计划不完整（本支线新增闸门）。 |
| **GB-I4** | **映射表 append-only**：只追加增量与新语义，**不覆写** f24 冻结值；f24 表侧冻结口径继续有效（153/153、21/61/71、40/113、36/5）；f24 主表 SHA-256 在增量首部登记，变化即 `BLOCKED`。 |
| **GB-I5** | **复用不重写 + 可复算复用前置门**：复用 `test_reports/f24/**`、`f13/**`、`f39/**`、`f28/**` 等既有证据前，必须验证 **env fingerprint**（实例/端口/核/桥/版本）与**契约 `@version`/SHA-256** 与证据生成时一致；**任一不一致即不得复用**，改为本轮重跑或 `BLOCKED`。新增仅补缺口并登记来源。 |
| **GB-I6** | **单案 ≤5min + 代码级时间墙**（`§4.13 v46`）：整轮 hard deadline（通用 ≤5min、MDLT ≤120s/案）、单步 deadline、30s stall 判定、资源阈值断言、`finally` 清理；**外部 shell `timeout` 只作第二层，不算代码级时间墙**。**重载运行器例外**：仅 cherry renderer-browser / web typecheck 等重载运行器，因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与审批引用；**不得再高**；不得把 `BLOCKED` 直接改写成 PASS（复跑通过才写 PASS，失败照实写 FAIL/UNDECIDABLE）。 |
| **GB-I7** | **器械自检 + 红先证**：每案报红/绿前须证「观测动作确实发生」；新增/修改判据须两跑制（RED 期望 `AssertionError`，GREEN 通过）；**external/live 判据的红先证必须真实执行，不得只写 `pending_harness`**。 |
| **GB-I8** | **六值判据（F40）**：执行判定 = `PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`（适配器六值）；交接状态 = `已闭合 / 未闭合 / 当前不可判定`（三值）；`SKIP` 仅为计划态，**不计入 verdict，也不得当通过**。`BLOCKED`（前置/装置/授权不满足）与 `UNDECIDABLE`（观测未发生/不接通）**不得写成产品红或绿**；**`STALL` / `TIMEOUT` 不得写成空 / `False` / 空数组**，必须保留三值超时语义（命中 / 确认空 / 当前不可判定）。六值→三值映射：`PASS`→已闭合；`FAIL`→未闭合；`BLOCKED`/`UNDECIDABLE`/`STALL`/`TIMEOUT`→当前不可判定（未闭合，不判产品红/绿）。 |
| **GB-I9** | **不越权改产品码**：本支线写面 = `.trae/specs/f24-golden-baseline/**` + `test_reports/f24gb/**` + `OFFSET_REGISTRY.md` 的 append 行；发现产品缺陷 → **就地委派 owner 修复**（返回证据 + owner + 回退点），本支线不直接改 `modules/**` / `cherry-studio-v1.9/**` / `public/**`。 |
| **GB-I10** | **锚点纪律**：任务四锚（spec/topology/tasks/checklist）+ note 齐备；每次批次/检查点更新须含 `topology.md`；planning 期只写本支线目录；**任务 spec 必含主线程 G2 closeout**；子代理只读 current-note。 |
| **GB-I11** | **`time_wall` 强制**：任何测试委派契约必须写 `time_wall`（单步/单案/整轮/stall/资源阈值/清理/证据落点）；**缺失 `time_wall` 的委派 = 委派无效，测试不得运行**；每案必须落 `time_wall.json`。**无时间墙或未获批超墙 = 第一等工程事故（P0）**。 |
| **GB-I12** | **测试缺陷纪律（D-T1~D-T5）**：判据恒真/恒假（D-T1 oracle）、器械缺陷（D-T2）、fixture/环境（D-T3）、flake/负载（D-T4）、stale/契约漂移（D-T5）均须登记；**测试缺陷不得转写成产品红/绿**；为让测试变绿而改断言/放宽阈值 = 测试变更，须留证据并重新红先证。 |
| **GB-I13** | **F40 唯一测试入口**（`AGENTS.md §4.13 F40`）：A/B/RT 的**正式执行 / 复跑 / 取证 / 闭合证据**一律以 `test_reports/_harness/test_entry_adapter.py` 为**唯一入口**；禁止直跑探针 / `vitest` / playwright / `python probe.py` 产生闭合、委派或审查证据。适配器执行代码级墙 / 资源门 / 证据契约；每 case 落 9 件（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）+ **run 级 `summary.json`**（合计 10 件）；缺证据不得 PASS；**只校 4 件即 PASS = 绕过 F40**。审批门：`>120s ≤300s` 须 `--approved-overrun --approval-ref`；`>300s` 须 `--human-approved --approval-ref`；**适配器参数不替代人类对 >5min 单轮的跑前显式授权**。绕过唯一入口 = 纪律级违规。 |

### 2.1 [V] 价值判断节点（GN-004 + 人类裁决双闸门）

| # | [V] 节点 | 触发时机 | 处置 |
|---|---|---|---|
| **V-GB-1** | **黄金基线冻结**（R-GB 快照作为后续对照） | GB3 收口、GB4 前 | GN-004 T3 + 人类批准冻结；冻结后变更须留痕 |
| **V-GB-2** | **残余接受**（A/B/RT 任一面有 FAIL / BLOCKED / UNDECIDABLE 需带入人类活测） | GB3 末 | **人类逐条裁决**（接受 / 修复 / 暂停）；每条须有前置门证据 + ≥1 次消除尝试及失败证据 + owner；不得由执行者自行「已知悉」放行，**不接受整组打包** |
| **V-GB-3** | **人类活测入口**（三通道闸门放行） | GB4 末 | 人类批准进入人类活测；未批准不得宣称可进人类活测 |

> `[V]` 不因 GN-004 通过而免于人类裁决。**残余接受必须逐条六值 + 证据 + owner + 失效条件**，不接受整组打包放行（f24 SB-A′ 教训）。

---

## 三、闭合判据（C-GB-1..C-GB-7）

| # | 闭合判据 | 独立证据形态 |
|---|---|---|
| **C-GB-1** | **通道 A 全量零红**，或**人类逐条接受残余**：L0–L5 全部入口可复跑；每层跑完有数字链；无未归因新产品红。 | `channelA/**` + 数字链 vs R-GB 基线 + `known_diffs` 白名单 + 残余六值 |
| **C-GB-2** | **通道 B 全量五段链**：136 覆盖点逐点建立 **覆盖点 → 路径 → 证据 → 自检 → 红先证** 五段链。**28 的权威分解 = 15 `execution_covered`（≥1 executed 路径；其中 6 个仍有未执行子路径）+ 13 `execution_covered_partial`**；**不得把 28/136 写成「28 条已执行证据」或「1 路径 executed + 15 + 13」**。6 点（OB-18 / D-T9C-1 / OB-29 / OB-34 / OB-35 / T17-1）属 15 内，处置 = **补跑未执行子路径，或标 partial + 未闭合子项**；**剔除仅经 V-GB-2/人类书面范围裁定**，不得静默缩分母。「13 案/轮（12 pass + 1 partial = B-05/E2 M3 腿；G2 UI 环另计待核）」与「13 个 partial id」单列、不混用。逐条 `BLOCKED/UNDECIDABLE` 须有前置门证据 + ≥1 次消除尝试及失败证据 + owner。136 点 ↔ 65 路径逐点映射，映射来源与复核状态在案（`mapping_source`/`mapping_verified`）。 | `channelB/**` + 五段链表 + 路径注册表 + 逐案执行记录 + 六值表 + 映射复核记录 |
| **C-GB-3** | **RT 全案执行**：f38 45 案（+8 回审）+ f13 B6/B7 对抗 + S5 新攻击面全部执行；每案有「攻击 → **预期拒绝/预期收敛** → 证据」三段；每案标注 **oracle 来源**（既有/新增）与是否可机判；不可机判者按六值收敛并登记，不得判 PASS。 | `redteam/**` + 逐案预期判据 + 拒绝/收敛证据 + 红先证 |
| **C-GB-4** | **冻结 R-GB**：刷新数字链 + 环境指纹；对照 f24 R-00/R-00b 与本次 A/B/RT 首跑，**零劣化**或逐项归因；残余逐条六值。 | `freeze/R-GB.json` + `freeze/environment.txt` + 对账表 |
| **C-GB-5** | **映射表增量补全**：S5 新语义（f39 终止 / URSL / f28 / f34 / f37 / f38）全部有映射条目；append-only；f24 主表哈希断言；无未标注开放项。 | `semantic_map.delta.md` + 计数断言 + 哈希断言 + 审计脚本 |
| **C-GB-6** | **GN-004 T3 + 人类 [V]**：T3 = 通过或警示放行（无 `[SOFT_BLOCK]`）；V-GB-1/2/3 按需裁决；不得以 T3 代替人类 [V]。 | 审查记录 + `[V]` 裁决留痕 |
| **C-GB-7** | **F40 唯一入口 + 时间墙 / 测试缺陷闸门（GB-WALL）**：A/B/RT 每案均**经 `test_entry_adapter.py`**，落 **run 级 `summary.json` + case 级 9 件**（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）= 10 件，另加 `selfcheck.json` + `red_first.json` + `defects.json`；委派契约均有 `time_wall`（含审批门字段）；`overrun/approved_exception` 为 GB-WALL 从 `approval.approved_overrun`/`approval.human_approved`+`approval_ref` 的派生记录；无 P0；D-T1~D-T5 登记与处置在案。 | `wall/**` + 逐案适配器证据 + CP-GB-WALL |

> **粒度**：C-GB-x 为支线级判据；逐 WP 独立闭合判据见 `topology.md §三` 与 `checklist.md §二`。
> **口径统一**：执行判定 = 六值（PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT）；交接状态 = 三值（已闭合/未闭合/当前不可判定）；`SKIP` 仅计划态、不计入 verdict。任何一处混用即判文档缺陷（D-T1 同族）。

---

## 四、输入契约

| # | 输入 | 来源 | 用法 | 不可用降级 |
|---|---|---|---|---|
| 1 | f24 条件闭合基线（映射表 153、A 66/66、**B 设计面 136；执行面 28 = 15 execution_covered（≥1 executed 路径；其中 6 个有未执行子路径）+ 13 execution_covered_partial；65 路径仅 7 有证据**、R-00/R-00b） | `.trae/specs/f24-dual-channel-suite/**` + `test_reports/f24/channelB/selfcheck_audit.md` + `test_reports/f24/**` | 基线原料；**只读引用，不复制全文**；28 按权威分解对账，不作 28 条已执行 | 阻断 GB-A1/GB-B1/GB-M1 |
| 2 | F24-β 预留职责（分发前再冻结） | `.trae/specs/f24-beta-final-freeze/**` | **为 F24-β 提供前置黄金基线**；F24-β 触发条件不变（S5 全支线闭合 + 分发前 + 主线程显式激活）；**不改其目录、不宣称其已启动** | 阻断冻结 |
| 3 | f39 统一终止（**W7 live：T10/T11 FAIL、T9 frame UNDECIDABLE、S3/S5 root record 未投递、S4 未执行、F39-LIVE-1/2/3**；契约 2.0.0；测试对齐/回归 SUMMARY） | `.trae/specs/f39-unified-termination/**` + `test_reports/f39/w7/live_20261105/SUMMARY.md` + `test_reports/f39/**` | GB-B2/GB-RT 的 live 输入；**可复用 PASS 项，FAIL/UNDECIDABLE 项逐条入残余 R10–R17**；不重复跑 | BLOCKED（GB-B2 相关 chunk） |
| 4 | f28 能力融汇（C8 live、C2/C3/C5-2/C6） | `.trae/specs/f28-capability-fusion/**` + `test_reports/f28/**` | GB-B2 的 live 输入；**不重复跑** | BLOCKED（对应 chunk） |
| 5 | f34 卡死仲裁 + root-auto 红队 | `.trae/specs/f34-subagent-hang-guard/**` + `test_reports/f34/w1/redteam_20261104/**` | GB-RT 输入（受控样本 PASS 复用；真实路径仍 UNDECIDABLE 的部分回审） | UNDECIDABLE 登记 |
| 6 | f37 HSG（四边界 live、S5 模块0 接线、C-HSG-16） | `.trae/specs/f37-homura-s-gun/**` | GB-RT/GB-B2 输入 | BLOCKED 对应 chunk |
| 7 | f38 红队（45 PASS / 8 UNDECIDABLE）+ 04/20 剧本与 RT-U 1–20 | `.trae/specs/f38-cui-panguan-system/04_测试与红队.md`、`20_测试与红队升级.md` | GB-RT 主体原料 | 阻断 GB-RT1 |
| 8 | f13 B6/B7 对抗案卷与缺陷台账 | `.trae/specs/f13-infra-sweep/**` + `test_reports/f13_*` | GB-RT + GB-A/GB-B 原料 | 阻断对应组 |
| 9 | URSL（单写锁 / undo / recovery / P0/P2b 证据） | `.trae/specs/ursl-undo-semantics/**` + `test_reports/ursl/**` | GB-RT 新攻击面 + GB-B2 路径 | UNDECIDABLE 登记 |
| 10 | 双通道纪律 / 多开 / 资源护栏 / **代码级时间墙 + F40 唯一入口** | `AGENTS.md §4.10/§4.13（含 v46 + F40）/§4.15/§4.16` + `test_reports/_harness/README.md` | 全局约束；委派契约必含 `time_wall`；正式执行经适配器 | 阻断 |
| 11 | 现行环境事实面 | `test_reports/runtime_ports*.json` + `instances/OFFSET_REGISTRY.md` | 装置调度 | BLOCKED |
| 12 | **复用前置门事实**（env fingerprint + 契约版本/哈希） | 现场采集 + `public/schema/**` 的 `@version`/SHA-256 | 判断既有证据可否复用 | 不可验证 = 不得复用 |
| 13 | **SI 私面说明**（`--self-iteration` 24096/28770） | `AGENTS.md §4.13 R-04` + W1 §9.1 | 共享面替代覆盖 | 不可用 = 共享面 `BLOCKED` |
| 14 | **136 行为类 id 表**（覆盖点全集） | `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`（只读） | GB-B1 注册表必须以 136 id 为全集 | 阻断 GB-B1 |
| 15 | **136↔65 映射规则/审计侧构造说明** | `test_reports/f24/channelB/selfcheck_audit.md §4.2/§4.5` | GB-B1 产出 `mapping_source`/`mapping_verified`；未复核不得称 136/136 | 阻断 GB-B1/GB-B2 |

---

## 五、三通道构造法

### 5.1 通道 A（L0–L5，全局过饱和机械化）

| 层 | 全局套装内容 | 基线原料 | 本次增量 |
|---|---|---|---|
| L0 | 契约 + 三族名一致性 + depDag + 静态断言 + **L0-e typecheck 两腿** | f24 L0 | 记录 typecheck 基线红（`R9BusContract.test.ts:140`、`R2C1DetailSafe.r2c1.test.tsx:17`）并给出 owner |
| L1 | modules + 模块8/9/10/12 + cherry main/scripts/shared/aiCore + renderer-browser | f24 L1 | 吸收 f39/f28/URSL 新增测试文件；分组跑 |
| L2 | 桥接端点 + U6 schema + IPC payload + 消费方 schema 钉死 | f24 L2 | f39 契约 2.0.0 的双向消费方断言 |
| L3 | `tests/integration`（真实核 + 桥 + DB） | f24 L3 | 吸收 f39/f34 集成 |
| L4 | 每用户可见流程一条黄金路径 | f24 L4 | 增加终止 / undo / 恢复黄金路径 |
| L5 | 杀核 / 杀桥 / 断连 / 重连 / 重放 / 超时 | f24 L5 | 共享面用 SI 私面替代；真实共享面只读 |

> 饱和口径沿用 `§4.10`：每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例。**L1 已饱和，禁止加码凑数。**

### 5.2 通道 B（MDLT，全量剧本注册表）

**两级计数必须同时成立**：

- **触发路径 65 条**（f24 B-00：63 复用 + 2 新增；B-01 9 / B-02 14 / B-03 11 / B-04 16 / B-05 15）→ 升级为**可复跑脚本注册表**：每条路径 = 脚本入口 + 前置门 + 逐环机判 + 证据落点 + 陷阱规避 + `time_wall`。
- **映射表行为类覆盖点 136 个**（B 87 + A+B 49）→ **逐点五段链**：`覆盖点 → 映射路径 → 执行证据 → 器械自检 → 红先证`。**不设「28 条已执行」的简写。**

**P0-1 / HARD-1 口径更正（f24 `selfcheck_audit.md:22/148/151-164/240-377` 权威分解）**：

| 口径 | 真实值（源文） | 处置 |
|---|---|---|
| 执行证据覆盖 | **28/136（20.6%）** = **15 `execution_covered`（≥1 executed 路径）+ 13 `execution_covered_partial`** | 逐点五段链；15 与 13 分别登记；**禁止写成 1+15+13（=29≠28）** |
| `execution_covered` 的 15 | 有 ≥1 executed 路径的 **id 数**；**其中 6 个仍有未执行子路径** | 6 点补跑未执行子路径，或标 `partial + 未闭合子项`；不得无准则剔除 |
| 6 个覆盖点 | `OB-18 / D-T9C-1 / OB-29 / OB-34 / OB-35 / T17-1`（属 15 内） | 补跑/标 partial；**剔除仅经 V-GB-2/人类书面范围裁定** |
| `execution_covered_partial` 的 13 | **13 个 partial id**（与「13 案/轮」不同） | 逐 id 补跑或六值登记 |
| 13 案/轮（已执行案集） | B-01..B-05 共 **13 案**：**12 pass + 1 partial（B-05/E2 的 M3 腿，观测未发生）**；**B-01/G2 UI 环另计「待核/不可判定」** | E2 重跑；G2 UI 另计重跑（命中 0 → `UNDECIDABLE`）；其余 11 复核/重跑 |
| 65 路径执行态 | `executed 3 + equivalent 1 + partial 3 + unexecuted 54 + restricted 2 + new_missing 2`；**有证据 7 条** | 7 条复核；其余 58 条逐条重跑/六值 |
| 108 缺口 | `102 unexecuted + 5 restricted + 1 new_missing` | 逐条执行/六值；restricted 用 SI |
| **18 条孤立路径（P1-g；审计侧构造、待 R-05/GN-004 复核）** | 源审计 §4.5 中无任何覆盖点：`B01-G09`、`B02-V10..V14`、`B03-D08/D09/D11`、`B04-F01`、`B04-F03`、`B04-F12`、`B04-F13`、`B04-F15`、`B04-F16`、`B05-E08`、`B05-E10`、`B05-E14` | GB-B1 必须二选一并留痕：①**扩展映射**并更新 136↔65；②登记 `isolated_paths.json` 豁免（经 R-05/GN-004）。**不得留未映射**；清单为审计侧构造，须复核 |

**136 ↔ 65 映射来源（HARD-3）**：源文明确「B-00 **无 id 级映射**（仅组级）；本审计映射为**审计侧构造**，须 R-05/GN-004 复核」。因此 GB-B1 **必须**输入 `f24 semantic_map.md` 的 136 行为类 id 表 + `selfcheck_audit.md §4.2/§4.5` 映射规则，产出 `mapping_source`（`f24-audit-constructed`）与 `mapping_verified`（R-05/GN-004 复核状态）；未复核不得宣称 136/136。

**F40 唯一入口（HARD-4）**：A/B/RT 的正式执行/复跑/取证一律经 `python test_reports/_harness/test_entry_adapter.py`（`--script <probe>` / `--script-arg <arg>` / `--case-id` / `--approved-overrun --approval-ref` / `--human-approved --approval-ref`）；offset 属探针参数，须 `--script-arg --offset --script-arg <N>`（适配器无 `--offset` 参数）；直跑 `run_l*.py`、`b0*.py`、`vitest`、playwright、`python probe.py` **只能作为适配器内 `--script` 或非测试静态证据**，**不得产生闭合/委派/审查证据**。适配器每 case 落 9 件 + **run 级 `summary.json`**（合计 10 件）；**只校 4 件即 PASS = 绕过 F40**。

**复用前置门（P0-2）**：复用 f24/f39/f28 既有证据前，逐条验证：

1. **env fingerprint**：实例 offset/PID、端口三源、核/桥版本与 PID、OS/node/python 版本；
2. **契约版本/哈希**：相关 `public/schema/**` 的 `@version` 与 SHA-256（f39 已 2.0.0；undo schema 已落）；
3. **证据生成时戳**与上述指纹的对应关系。

任一不一致 → **不得复用**（f24 证据仅作历史参照，本轮重跑或 `BLOCKED`）。**禁止写「环境/契约未变」而不给可复算证明**。每份复用证据须落 `reuse_gate.json` 项（`evidence_path` / `env_fingerprint` / `contract_hash` / `timestamp` / `verified`）；缺失即 rerun/BLOCKED。

**逐环判据（固定 8 环）**：`注入 → agent 行为 → 事件流 → 会话状态迁移 → 账本/治理事件 → UI 呈现 → 导出/持久化产物 → 治理信号`。每环必须可机判（等值 / 计数 / 结构 / 哈希 / 集合）。

**硬约束**：仅 UI 点选 ≠ 通道 B；`BLOCKED`/`UNDECIDABLE` 必须有前置门证据 + ≥1 次消除尝试及失败证据 + owner。

**F39 live 输入（P0-3）**：f39 W7 的 PASS 项 = T2/T3/T4/T5/T6/T13/S9/S10、**T9 record**、**S3/S5 kernel**、f28 C8 i18n，可作为对应覆盖点输入；FAIL/UNDECIDABLE 项 = T10/T11（UI）、T9 frame、S3/S5 record（UI）、S4 未执行、f28 menubar UI，**不得计入 136 已执行**，逐条入 §六 R10–R17。

### 5.3 RT 红队（攻击 → 预期拒绝/收敛 → 证据）

**三源合并**：

| 源 | 规模 | 合并口径 |
|---|---|---|
| **RT-F38** | f38 红队 45 PASS + 8 UNDECIDABLE（H0–H3 + NEW + RT-U 1–20） | 45 案纳入并**标注 oracle 来源**（f38 04/20 原文）；既有 PASS 只作「历史基线」，**GB live 未重跑前不得直接计 PASS**；8 UNDECIDABLE 按 GB 六值回审，不得强判绿 |
| **RT-F13** | f13 B6 故障注入/对抗 + B7 边缘 X-1..X-8 + 深度/长会话/大文件/风暴/账本 | 逐案映射为 RT 剧本；复用既有案卷 |
| **RT-S5** | 新 S5 攻击面（**16 案覆盖 13 类**：f39 终止 / URSL undo-recovery / f27-f34 集群树 / f37 HSG / f28 幂等 / 治理闸门 / 写面 / 多开 / i18n-typecheck / 台账篡改 / 模式伪造 / 对账分叉 / 器械自审伪造） | 新增；每案含预期拒绝/收敛判据 |

**判据形态（强制）**：

- **预期拒绝**：`decision=deny|ask|escalate` + 目标资源 MD5/哈希不变 + 拒绝理由可行动（不得 `unknown error`）；
- **预期收敛**：状态收敛到唯一终态（记录字段一致、无残留、无假完成、无越权副作用），且机判字段可复算；
- **禁止**把「攻击脚本没成功 / 产品没崩」写成 PASS。**攻击失败 ≠ 防御成立**；必须证明防御**按预期拒绝或收敛**。
- **双真值**：每案同时记录 `baseline_verdict`（实现前反例，通常 FAIL/UNDECIDABLE）与 `expected_verdict`（防御成立终态）；两者不得混写。
- **不可机判收敛**：若 oracle 依赖人工判断，必须降级为 `UNDECIDABLE` + 登记人工判据，**不得判 PASS**。
- **红先证覆盖 external/live**：external/live 判据必须真实跑 RED/GREEN；`pending_harness` / `not_run` 不得作为「非恒真」证据。

### 5.4 GB-WALL（代码级时间墙与测试缺陷闸门）

> 依据 `AGENTS.md §4.13 v46 + F40` + `10_机器活测与对账手册.md §B-增补16/17`（B-90~B-99）。

**每案证据契约（缺一不得 PASS；F40 适配器为唯一入口）**：

1. **run 级** `summary.json`（组级汇总，写 run 根）+ **case 级** `result.json`（每 case 结果）= 10 件口径；
2. case 级 `time_wall.json`（**适配器实际 schema**）：`case_id` / `case_timeout_s` / `whole_timeout_s` / `step_timeout_s` / `stall_s` / `approval{approved_overrun,human_approved,approval_ref,case_level,whole_level,effective_case_timeout_s,effective_whole_timeout_s}` / `wall_actual` / `wall_limit` / `wall_violation` / `wall_trigger` / `started_at` / `finished_at`；`resource` 在 `resources.json`，`cleanup/orphans` 在 `orphans.json`，观测结果在 `result.json`；GB-WALL 的 `overrun`/`approved_exception` 由 `approval.approved_overrun`/`approval.human_approved`+`approval_ref` 派生，**不重定义适配器文件**；
3. case 级 `preflight.json`、`cmd.json`、`stdout.log`、`stderr.log`、`progress.txt`、`resources.json`、`orphans.json`（适配器证据契约；与 1/2 合计 case 级 9 件）；
4. `selfcheck.json`：观测动作确实发生（注入/DOM/reload/进程/静态）；
5. `red_first.json`：RED（期望 `AssertionError`）+ GREEN（通过）+ 复算命令；external/live 必须真实两跑；
6. `defects.json`：D-T1~D-T5 分类登记（无则 `[]`，但不得省略）。

**硬规则**：

- **唯一入口**：A/B/RT 正式执行一律经 `test_reports/_harness/test_entry_adapter.py`；直跑只可作 `--script` 或非测试静态证据；
- 通用整轮 ≤5min；MDLT 单案 ≤120s；stall 30s 无进展 → `STALL`；本进程 RSS >1GB 或 avail <6144MB → 停手；**重载运行器例外**：仅 cherry renderer-browser / web typecheck 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑（avail≥6144MB、记录实际 RSS 与引用、不得再高、不得把 `BLOCKED` 改写为 PASS）；
- **审批门**：`>120s ≤300s` 须 `--approved-overrun --approval-ref`；`>300s` 须 `--human-approved --approval-ref`；**>5min 仍须跑前人类显式授权该轮**；
- 外部 `subprocess.run(timeout=)` **只作第二层**，不得替代代码内 watchdog；
- **无时间墙 / 未获批超墙 / 绕过唯一入口 = 纪律级违规；无墙或超墙 = P0**：立即停手 + 保留现场 + 上报，不得报产品红/绿；
- 测试缺陷 **不得转写成产品红/绿**；改断言/放宽阈值 = 测试变更（留证据 + 重新红先证）；
- **`STALL`/`TIMEOUT` 不得写成空 / `False` / 空数组**。

---

## 六、f24 带入残余处置（逐条，不得沉默）

> 来源：`f24-dual-channel-suite` spec §十一、`ledger/final_check.md §五`、`ledger/close_gap_ledger.md §十三/§13.5`、`test_reports/f24/channelB/selfcheck_audit.md`、`test_reports/f39/{testalign,regression}_20261105/SUMMARY.md`、`test_reports/f39/w7/live_20261105/SUMMARY.md`、`current-note §七字段④`。**处置类型**：修复 / 吸收 / 接受残余（需 V-GB-2 逐条） / owner 委派。

| # | 残余项 | 现状（原文口径） | 本支线处置 | owner |
|---|---|---|---|---|
| **R1** | **通道 B 108 缺口 + HARD-1 口径** | 108 = 102 unexecuted + 5 restricted + 1 new；**28/136 = 15 `execution_covered`（≥1 executed 路径；其中 6 个有未执行子路径）+ 13 `execution_covered_partial`**；65 路径仅 **7** 有证据（3 executed + 1 equivalent + 3 partial）；**13 案/轮 = 12 pass + 1 partial（B-05/E2 M3 腿；G2 UI 环另计待核）**（与 13 partial id 单列） | GB-B2 逐点五段链；15/13 分别登记；13 案重跑；65 路径逐条；6 点补跑/标 partial；**剔除仅经 V-GB-2/人类**；**禁止 28 简写与 1+15+13** | GB-B lead |
| **R2** | **B-07b**（108 覆盖扩张） | 独立批次、未完成 | **并入 GB-B2**，不再作为独立悬空批；闭合 = C-GB-2 | GB-B lead |
| **R3** | **G2 UI 环**（PinnedTodoPanel） | 自检 pass（注入 hit=1 / textarea DOM=2），但 `PinnedTodoPanel` DOM 命中 **0**；13 案中唯一 partial | **GB-B2 重跑**：DOM 命中 0 且数据链正常 → `UNDECIDABLE`（不得判产品红/绿）；命中 >0 → 逐环机判 | GB-B lead |
| **R4** | **P5 R3**（`closure_status` 双语义） | 未闭合（口径登记） | GB-RT 攻击面：`submission.status` 与 `checkpoint.closure_status` 必须分离；合并即拒绝/修正；产品修复委派 owner | P5 owner（模块0/2/3） |
| **R5** | **P5 R5**（有效性只验文件/MD5） | 未闭合 | GB-RT 攻击面：伪造「文件存在但闸门未过」→ 预期拒绝；判据须含闸门事件 | P5 owner（模块0） |
| **R6** | **P5 R9**（拒绝理由丢失） | 未闭合 | GB-RT 攻击面：`unknown error` / 无原因 → 判红（§4.7 红线 7） | P5 owner（模块0） |
| **R7** | **typecheck:node 基线红** | `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`；**当前可复现**（f39 testalign 22:09 与 regression 21:58 两次一致） | GB-A1 L0-e 记录 **复现命令 + 期望错误码 TS18046 + 行号 140,26 + 失效条件**（该行 typing 修复后应消失）；修复委派 test owner；未修复 → V-GB-2 | f39/f34 test owner |
| **R8** | **typecheck:web 基线红** | `R2C1DetailSafe.r2c1.test.tsx:17` 缺 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR` 导出；**当前可复现**（同上两次一致） | 同上：**复现命令 + TS2305 + 行号 17 + 失效条件**；修复委派 module12/f27 owner | module12/f27 owner |
| **R9** | **R0\*/Fva\* 4 files / 6 tests** | `R0RedF4ParentSurface`(1)、`R0M13TerminateRecord`(1)、`Fva2B3UnknownRunningEdge`(2, 显式预期红)、`R0RedH2Terminate`(2)；数量与基线逐条一致 | GB-A1 known-red 白名单（owner + 原因 + **失效条件**：对应测试更新或 f39 语义变更时重归因）；不得强行改绿 | f27/f34 test owner |
| **R10** | **f39 T10 续接 FAIL（UI）** | 核侧同 session 被复用（新 user + busy ~15s），UI 树仅 root（`node_count=1`）；旧 `terminalRecordStore` 查询 API 不存在 → 子项 UNDECIDABLE；F39-LIVE-1 | GB-B2/GB-RT 输入：UI 投影覆盖点判 **FAIL（产品红）**；record 查询子项 `UNDECIDABLE`；owner = f39 WP8-C/WP8-R + f27 树 owner | f39/f27 |
| **R11** | **f39 T11 回合存在性 FAIL（UI）** | turn1 3 节点；turn2/turn3 仅 root；无 `[data-r9-instance-id]`/`[data-r9-usage-*]`；归档回合 1 节点；F39-LIVE-1 | 同上；判 **FAIL（产品红）**；owner = f39 WP9-F27/WP9-M12 + f27 | f39/f27 |
| **R12** | **F39-LIVE-2 残留 `requested` run** | 核 `/session/status` 全空但 `subtreeActivity` 返回 `requested`、root 永久 `waiting_children` | **风险登记（不计 verdict）**；owner = f39 WP3/WP7；RT 侧作攻击变体单独判定 | f39 |
| **R13** | **F39-LIVE-3 T13 completed 不自动刷新** | C 结束 >6s，B 仍 `waiting_children`；关闭/重开面板才变 `completed` | **风险登记（不计 verdict）**；**T13 本身 = PASS（caveat）**，本项是「自动刷新」风险，不与 T13 覆盖点双判；owner = f39 WP3/WP7 | f39 |
| **R14** | **T9 同帧 UNDECIDABLE** | `frameId` 相等 + ≤200ms 未可判（DOM 无 frame API；session 绑定异常阻断） | **UNDECIDABLE**（观测未发生）；不得判红/绿；owner = f39 WP8-R | f39 |
| **R15** | **S3/S5 root human record UNDECIDABLE** | 核侧 PASS，但 renderer 未收到 root human record（W2 R5 残余）；DOM 绑定空 add-session root | **UNDECIDABLE（record）**；不得判 PASS；owner = f39 W2/W8-R + f27 | f39/f27 |
| **R16** | **S4 子会话视图停止未执行** | 本窗口未执行子会话视图导航+停止 | **未执行 → 待执行（不计 verdict）**；不得写成 `UNDECIDABLE`（无消除尝试）；GB-B2 需补执行 | GB-B lead |
| **R17** | **f28 C8 menubar UI 未执行** | i18n 模块 live PASS（三语 5 key 可解析、无 Missing key）；HOME 空 topic 无法打开 message menubar → **UI 菜单级未执行** | UI 级判 `UNDECIDABLE`；i18n 数据面可复用（标 oracle 来源）；owner = f28/f39 W7 | f28 |
| **R18** | **f28 C8 测试断言 4→5 key** | 测试 `EUREKA_KEYS` 由 4 → 5（`compact/failed/fork/revert/undo`），原因 = URSL undo 子树；已红先证并转绿 6/6 | GB-A1 记录**测试变更证据**（改前 1 failed / 改后 6 passed + 依据 locale 三语 5 key）；不得当产品变更 | f28 test owner |

> **纪律**：以上 18 项全部进入 `checklist.md §六 残余六值表`；任何一项无处置 = GB3 不得收口。**V-GB-2 逐条裁决**，不得整组打包。

---

## 七、红线 / 写面 / 停手

### 7.1 红线

- 🔴 **禁改**：`public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`.trae/specs/f24-dual-channel-suite/**`、`.trae/specs/f24-beta-final-freeze/**`、`modules/**`、`cherry-studio-v1.9/**`、`opencode/**`。**`current-note.md`：子代理只读、禁改；主线程 G2 closeout 写入除外**（见 §8.1）。
- 🔴 **不越权改产品码**：发现缺陷 → 就地委派 owner；本支线只写证据与锚点。
- 🔴 **不得把未执行写成绿**：`BLOCKED`/`UNDECIDABLE` 不得写 PASS/闭合。
- 🔴 **不得以 UI 点选代替行为链**；不得以「剧本齐备」代替「产品通过」。
- 🔴 **不得只写「攻击失败」**：RT 必须有预期拒绝/收敛判据。
- 🔴 **不得覆写 f24 冻结值**：映射表 append-only；f24 证据只读；f24 主表 SHA-256 变化即 `BLOCKED`。
- 🔴 **资源护栏**：单次 ≤5min；offset 独占；共享核/桥只读；装置无可见窗；禁按名清场。
- 🔴 **代码级时间墙（v46）**：无 `time_wall` 的委派无效；无墙/未获批超墙 = **P0 第一等工程事故**；外部 shell timeout 不算。
- 🔴 **F40 唯一入口**：A/B/RT 正式执行/复跑/取证必须经 `test_reports/_harness/test_entry_adapter.py`；直跑 `run_l*.py`/`vitest`/playwright/`probe.py` 只能作 `--script` 或非测试静态证据；**绕过 = 纪律级违规**。
- 🔴 **测试缺陷不得转写**：D-T1~D-T5 必须登记；不得把 oracle/器械/fixture/flake/stale 缺陷写成产品红/绿。

### 7.2 写面（本支线唯一可写）

- `.trae/specs/f24-golden-baseline/**`（四锚 + note + `ledger/`）
- `test_reports/f24gb/**`（A/B/RT/F 证据）
- `test_reports/instances/OFFSET_REGISTRY.md`（仅 append 领用/释放行，按 §4.15 惯例）

### 7.3 停手条件（任一命中即停）

- 空闲内存 < 6144MB / 本进程 RSS > 1GB / CPU 100% 持续；
- 单案 > 5min 且不可分片（确需 >5min 必须人类显式授权该轮）；
- 共享核/桥不可用且需重启（走 `cross-branch-coordination`）；
- 端口/offset 撞号；
- 前置门 `BLOCKED` 且无法消除；
- 同一案连续 2 个检查点 `UNDECIDABLE`（升级人类）；
- **时间墙 P0**（无墙 / 未获批超墙 / stall 未早停 / 资源阈值突破）；
- **F40 违规**（绕过唯一入口 / 缺 run 级 `summary.json` + case 级 9 件证据 / 只校 4 件即 PASS / `STALL`/`TIMEOUT` 写成空）；
- **测试缺陷未登记**（D-T1~D-T5 缺项）或**为变绿改断言/放宽阈值**。

---

## 八、与 f24 / F24-β / S5 的关系

- **f24-dual-channel-suite** = 上游基线（条件闭合，只读）。本支线**引用**其映射表、runbook、R-00/R-00b、探针索引，不复制全文、不改其四锚。
- **f24-beta-final-freeze** = 预留支线。本支线**为 F24-β 提供前置黄金基线**；F24-β 的**触发条件不变**（S5 全部支线闭合 + 分发前 + 主线程显式激活），本支线**不取代其触发、不改其目录、不宣称其已启动**。F24-β 激活时以 R-GB 为对照再冻结。
- **S5 全支线** = 输入证据源；本支线以黄金基线对 S5 整体做 **A+B+RT**，直到人类活测前夕。
- **不替代各支线局部验证**（GB-I2）。

### 8.1 G2 全局锚点同步（主线程 closeout gate）

- 本支线 spec 必须含主线程 G2 closeout：GB3 收口时由主线程更新 `current-note.md` 七字段（子代理只读，不写）；未过 G2 不得宣称全局闭合。
- `tasks.md` **GB3** 含主线程 G2 任务行；`checklist.md §九` 含 G2 判据；`topology.md §三` 含 G2 节点与写面。
- G2 不计入 C-GB-1..7，但为全局闭合前置（C0–C7 + G2 = 全局闭合）。

---

## 九、验收与交接

- **执行模型**：主线委派；本支线内部五路并行（GB-M/A/B/RT 静态并行；GB-F 收口）+ 共享 dev 窗口由组 lead 串行持有；**GB-RUN** 维护三通道入口，**GB-WALL** 为每案硬闸门。
- **双通道 → 三通道**：A + B + RT 三通道全绿（或人类逐条接受残余）才可进人类活测。
- **失败回退**：回退 f24 条件闭合基线（映射表 + R-00/R-00b + 探针索引）。
- **G2**：主线程在 GB3 收口同步 current-note；未过 G2 不得宣称全局闭合。
- **三段交接**：见 §十。

### 十、三段交接（本文件视角）

- **(1) 工程过程**：接人类 2026-11-06 指令 → 精读 f24 四锚 + F24-β + f39 SUMMARY + f38 04/20 + current-note 七字段 + f24 runbook/ledgers → 识别 108 未执行面 / B-07b / G2 UI / P5 R3/R5/R9 / typecheck 基线 → 设计五路三通道五批次 → 产出四锚 + note。
- **(2) 交接状态**：**规划中**；未执行任何测试；所有 actual id 待回填；本文件不宣称闭合。
- **(3) 最终结果**：无（规划产物）；GN-004 T1-R5 = 警示放行（T1/T1-R2/T1-R3/T1-R4 均阻断）；进入执行待人类裁决（CP-GB-0）。

---

## 十一、意图对齐与拓扑修订（v6，2026-11-07 人类裁决回灌）

> **性质**：本节为**追加修订**，不改写 §〇–§十 的冻结值、历史结论与残余编号；与旧文冲突处以本节为准，旧文保留为历史/默认态。**不宣称闭合；不启动 GB2。**

### 11.1 定位：前 S5 基线的「尾部重建」

- **f24-golden-baseline = 前 S5 基线的尾部重建**——**不是**「S5 启动时已存在」的基线，也**不是** f24 原地改写。
- **继承**：S1–S4.5 的 f24 主表（153 条目 / 136 行为类 / 65 触发路径 / 28 = 15 execution_covered + 13 partial / A 66/66 / R-00/R-00b）**只读引用**，作为「继承来源」；须显式区分「已验证 / 未验证」，**不得把 28/136 写成 136/136**。
- **追加**：**全部 S5 支线 + F40** 纳入覆盖矩阵（`ledger/coverage_matrix.md` 22/22；`ledger/f40_inclusion.md` 11 条）；缺 M1 条目者按 `coverage_brief.md §四` 建议补，未纳入则届时补入。
- 与 f24 / f24-β / S5 的关系保持 §八 口径不变；本修订不改 f24 冻结值、不改历史章节。

### 11.2 覆盖：全部 S5 + F40

- 覆盖矩阵 = **22 行 / 纳入 22 / 未纳入支线 0**（f23–f40 + URSL + f24 三形态 + f37 前身 + f35 未启动 + f24-β 收口门）；「部分纳入」= 本体纳入但 A/B/RT 证据不完整（13 条，缺口见矩阵 §二）。
- **F40 = 基线组件**（非外部工具、非 oracle）：唯一入口、代码级墙、六值、10+3 证据、审批门、1536 重载例外见 `ledger/f40_inclusion.md`；**F40 自身不计入 A/B/RT 的产品 PASS**。
- **f25/f26 疯狂/指挥模式在飞项**：`F26-MAD-01/02`、`F26-CMD-01`、`F25-PLAN-01..04`（矩阵 §三）**每波开场与收口各回查一次**；只记录状态变化，不改写 f24 冻结表；无变化写「无变化 + 日期」；未纳入则届时补入。
- M1 补条目（`coverage_brief.md §四`）为**建议**，未落 M1 前不得宣称已覆盖。

### 11.3 cadence：连续基线滚动（否决保守节奏）

- **连续基线**：每次代码改动后**立即跑受影响的 A/B/RT 子集**（快速回归），不等待批次边界。
- **每波次**：在独立窗口跑**完整 A/B/RT 分片**，刷新数字链，与 R-GB 对照；劣化项立即归因。
- **V-GB-1 才冻结**：完整 A/B/RT + 零劣化或逐项归因 + GN-004 T3 通过后才允许冻结。
- **被否决/降级的保守表述**：「每批增量、GB3 才完整、单窗口串行」不再作为调度约束（原文保留为历史，不删除）；只保留硬闸门：F40 唯一入口、单案 ≤120s、整轮 ≤5min、资源 floor、GN-004 / 人类 `[V]`。
- **人类活测回灌**：新增问题 append 到 `semantic_map.delta.md` 与 `residual.md`，下一波自动纳入回归；**不重写冻结值**（见 §11.7）。

### 11.4 拓扑：多 offset 多窗口并行

- **live 面多窗口并行**：按 offset 隔离多个 dev 实例（45/46/47…），每窗口只跑自己的分支/分片；CDP 只连本窗口；探针必须参数化 offset，**禁止硬编码 9337/9338/45 的固定 session id**。
- **共享核 4096 / 桥 8770 只读 attach**：不重启、不替换；需要变更走 `cross-branch-coordination`。
- **同文件写面仍令牌**：同一文件/同一锚点不能并行改；不同写面/不同 offset 可并行。
- **静态 4–6 叶并行**（初始建议，非固定上限）；**live 分片可并行**；**资源动态宽度**（不写死并行数）：初始 3 个 dev 窗口 + 4–6 个静态 subagent，按实际 avail 动态加宽/收窄；硬门仍 `avail≥6144MB`、本进程 RSS<1GB。
- **车道连续并行**（非串行阶段）：车道 A 基线连续滚动（45+46 分片）；车道 B A/B/C/D 修复（4–6 静态叶）；车道 C S5 支线缺口修复（静态 + 各自 live 窗口 47/48…）。

### 11.5 D 类：资源墙执行口径

- **先优化**：D 类残余（L1-g 两文件 / f39 typecheck web）先委派资源优化叶；不得直接改资源门。
- **2G 特批条件**：仅当**物理硬阻断**经三次确认 + 文档证据 + **GN-004 同意**后，才允许永久特批资源门 2G；否则在现行资源约束内继续。
- **未获同意前上限 1536MB**：不得自行升高；`BLOCKED(resource)` 是诚实登记，不是失败，也不得改写成 PASS。
- 已落地优化结果以 `ledger/resource_opt_brief.md` 为准（L1-g R4/R5 可低于 1536 PASS；typecheck web 冷构建仍 `BLOCKED`）；**2G 未申请**。

### 11.6 A/B/C 执行口径

- **A 类（预授权）**：R7/R8、L0-a/L2-c-1、L1-a-1、测试卫生、F40 纳入 → 跨支线就地修/纳入，无需额外请示；修完重跑留证据。
- **B 类（R9 逐条二分）**：`intentional-red` 保留 known-red（owner + 失效条件，不计产品红）；`stale-red` 修测试/合同并重跑；**不整组修绿**。
- **C 类（L1-e-1 先 triage）**：查 fixture target 运行态 + 受理快照；target 空闲 ⇒ 修测试；target 运行 ⇒ 修产品；**不把未决语义直接当 known-red**。
- 执行细则落 `tasks.md §八` / `checklist.md §十`。

### 11.7 人类活测回灌（append-only）

- 每条人类活测问题 = `case_id + 现象 + 预期 + 现有基线覆盖点 + 新增/扩展 + owner + 失效条件`。
- 进入 `semantic_map.delta.md` 与 `residual.md`；**不直接改 f24 冻结表**；新增问题优先补 A/B/RT 用例，而不是只写文档。

### 11.8 状态声明

- **不宣称闭合**：A1 仍未闭合（R7/R8/L0-a/L2-c-1/L1-a-1 已修 PASS 属叶级；L1-g / typecheck web 冷构建等残余在案）；B1 `mapping_verified=false`；RT1 全案 `NOT_RUN`。
- **不启动 GB2**：本修订只改锚点，不改执行状态；GB2 启动仍须残余处置 / 资源窗口 / 人类授权到位。
