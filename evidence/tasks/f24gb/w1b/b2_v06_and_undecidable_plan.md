# W1-B / L1 · B02-V06 三分叉归因 + 7 UNDECIDABLE 专用 oracle/夹具计划

> **叶**：W1-B（f24 器械修复组）叶 L1。**性质**：静态分支研究，只读 + 只写本文件。
> **结论级别**：本文件**不宣称任何闭合**；不判产品红 / 绿；B02-V06 当前 FAIL 的六值不改写。未跑 live / 未起 dev / 未注入 / 未调用 23333 / 共享核 4096 / 桥 8770；未改产品码 / `public/` / `current-note.md` / rules / 四锚。
> **四锚声明**：本叶 = 分支研究叶；**未读四锚原文**（不在本任务必读清单），**未进入执行**；全部结论以本文件列出的路径/行号为准，不声称闭合、不替代 `checklist.md` 硬闸门。
> **纪律**：`FAIL / BLOCKED / UNDECIDABLE / TIMEOUT` 不得写成 PASS；归因未清前不得当产品红；`接受 ≠ 闭合`。

---

## 〇、证据索引（本文件引用）

| 代号 | 路径 | 用途 |
|---|---|---|
| BR-1 | `.trae/specs/f24-golden-baseline/ledger/b2_brief.md` §13.2（L286–294）、§13.3（L296–302） | B02-V06 = TIMEOUT→FAIL 的精确现状 |
| BR-2 | `.trae/specs/s5-finalization/ledger/decision_reconciliation/volume_02_alignment.md` L22、L117–126、L23、L128–137 | 人类裁决 VGB2-B2-02 / B2-03 的口径 |
| SH-1 | `test_reports/f24gb/channelB/live/run_shard_offset.py` L924–956（V06 shard）、L1108 | V06 act/settle 实现；shard 状态 ≠ 路径六值 |
| PR-1 | `test_reports/f13_b4_case22_homura.py` L53–56、L83–89、L100–116、L128–129 | V06 原探针 oracle（c1/c2/c3） |
| RC-1 | `test_reports/f13_b4_case22_recalc.py` L2–7、L28–41、L51–55 | U1 判据口径修正（显式上报链不落 U1） |
| CG-1 | `test_reports/f24/close_gap/cg_c1/summary.md` L16、L44–48、L61 | 历史铁证：c2 设计内、c3 = 显式 2 + B2 边界 1 |
| GV-1 | `modules/模块0_核适配层/u0_governance_consumer.py` L853–947、L3087–3159、L3162–3182、L3185–3252 | 显式上报路径 / 兜底 settle / Homura spawn 的代码事实 |
| EV-1 | `test_reports/f24gb/channelB/live/f13_evidence/B_47/B4/case22_homura_anchors/run1.json` L46–89 | 本轮 c2/c3 原始证据 |
| EV-2 | `test_reports/f24gb/channelB/live/f13_evidence/B_47/shards/B02-V06/settle/shard_result.json` L11、L26–33 | settle 路径判据 = FAIL、wall 34.526s |
| EV-3 | `modules/模块1_治理事件日志/data/events.jsonl` L10627–10631 | 本轮 U1 窗口 5 行（含 S2:步1/步2 兜底行） |
| PS-1 | `path_status.json`（`test_reports/f24gb/channelB/live/chains/`，按 `six_value` 过滤） | 7 UNDECIDABLE 的 case_id / reason_code / reason |

---

## A、B02-V06 三分叉归因（本次核心）

### A.1 精确现状

| 判据 | 本轮实测 | 证据 |
|---|---|---|
| **c1 锚点文件** | **PASS**：`.anchors/F13_B4_case22-6035493-1.json` / `-2.json` 均存在，`handover_sections` 三段齐，`top.status=当前不可判定`（符合 S2 语义） | `run1.json` L11–45；文件 mtime 12:16:30 / 12:16:40（PowerShell 目录列举） |
| **c2 U1 行数** | **FAIL（探针口径）**：`ref1_rows=0, ref2_rows=0` | `run1.json` L46–52；`PATH` = `settle/shard_result.json` L11 |
| **c3 Homura 子会话** | **FAIL（探针口径）**：`n=4 > expected_max=2` | `run1.json` L53–75 |
| 路径六值 | `FAIL`（settle `path_verdict=FAIL`，wall 34.526s） | `settle/shard_result.json` L11、L33；BR-1 L294 |

BR-1 §13.2 原文：「**B02-V06 TIMEOUT → FAIL**：c1 锚点文件 PASS，但 **c2 U1 rows=0**、**c3 Homura children 4>2**（探针 verdict=失败）；非 shard 造成，待产品/fixture 裁定。」（L294）

探针判定式：`verdict = c1 && c2 && c3`（PR-1 L128–129）；c2 要求 **每 ref 恰 1 行**（PR-1 L100–108），c3 要求 **Homura 会话总数 ≤2**（PR-1 L109–116）。

---

### A.2 对 c2：`U1 rows=0` 属「设计内不落 U1」——成立

**结论：成立（设计内）**。理由与证据：

1. **代码事实**：显式上报入口 `request_checkpoint_anchor()`（GV-1 L3185–3252）**没有任何 `ledger.append`**；它只做两件事——把 ref 标记 `in_flight`，然后 `_write_checkpoint_anchor`（direct 模式）或 `await _spawn_homura()`（spawn 模式）（L3245–3248）。返回体仅为 `{"ok": true, "message": "锚点已写入：<ref>"}`（L3249）。
2. **治理可见性载体**：`_spawn_homura()` 发布 `subagent-start`（带 `ref` + `childSessionId`；GV-1 L901–908）与 `subagent-finish`（带 `ref` + `anchorPath`；GV-1 L929–943）。即显式链的可见性由 **subagent 事件 + 锚点文件**承载，不是 U1。
3. **历史复算口径**：`f13_b4_case22_recalc.py` 明写「显式上报链（webfetch 自定义 ref）与 B2 自动检测（推断 ref=S2:步N）是两条独立链……显式上报链不落 U1（治理可见性经 subagent 事件 + 锚点文件）」（RC-1 L2–7）；其判据已从「==1 行」改为「**≤1 行 / 无重复**」（RC-1 L28–41、L51–55）。
4. **cg_c1 历史铁证**：「custom-ref U1 行 = 0（**显式上报链设计内不落 U1**——治理可见性由 subagent-start/finish + 锚点文件承载；与 f13 2026-09-23 recalc_summary 口径一致）」（CG-1 L46）；该批 B02-V06 按 recalc 口径判 **通过**（CG-1 L16）。
5. **本轮独立复核**：扫描 `events.jsonl`（10652 行）中 `6035493`（本轮 ref 前缀）命中数 = **0**；12:16 窗口 U1 5 行中没有一行含自定义 ref（EV-3 L10627–10631）。与「不落 U1」一致。

**判据定性**：探针 c2 用「自定义 ref 在 U1 恰 1 行」作 oracle，与实现语义相反，因此是 **D-T1 弱/错 oracle**（判据恒假）。应改为：

- **C2'**：自定义 ref 在 U1 **不得重复**（`≤1` 且无同 ref 重复行）；
- 显式链的治理可见性改判：**两个 ref 各有一个 `subagent-start`（`ref`、`childSessionId`）与 `subagent-finish`（`ref`、`anchorPath`）+ 两个锚点文件三段结构齐**；
- 附加负向：**同一 ref 不得出现两个不同 `childSessionId`**（同 ref 双拉起才是真红）。

**红先证设计**：RED = 伪造「ref1 在 U1 有 2 行」→ 断言 `no_dup(ref1)==False`（期望失败）；GREEN = 真实 0 行 → `no_dup==True`。这样保留区分力，不再靠恒假判据。

---

### A.3 对 c3：`children=4>2` 是否回合末辅助子会话——高置信是 **B2 边界链兜底拉起**，不是同 ref 双拉起

本轮 4 个子会话（`run1.json` L55–72）：

| # | child session | title |
|---|---|---|
| 1 | `ses_e4bc75085ffeszxtMAsIdDrydD` | `F13:B4:case22-6035493-2 状态锚点写入` |
| 2 | `ses_e4bc755edffeAjEHjSLIbq8mg9` | `Child session - 2026-11-07T04:16:14.866Z` |
| 3 | `ses_e4bc74b39ffetx72yg2ZhygVRo` | `Child session - 2026-11-07T04:16:17.606Z` |
| 4 | `ses_e4bc75c2affe3s6Zao3SIjWSiR` | `写入 F13:B4 状态锚点 JSON` |

**时间对齐证据（关键）**：U1 窗口 5 行（EV-3 L10627–10631）：

| U1 行 | 时间（+08） | ref | decision |
|---|---|---|---|
| 10627 | 12:16:13.263 | `S2:步1` | 检测到 checkpoint 边界信号 |
| 10628 | 12:16:13.511 | `S2:步1` | **显式引导未生效，桥接兜底补写锚点** |
| 10629 | 12:16:16.267 | `S2:步2` | 检测到 checkpoint 边界信号 |
| 10630 | 12:16:16.294 | —（空） | EC-L2 信号已记录（U6 notify） |
| 10631 | 12:16:16.416 | `S2:步2` | **显式引导未生效，桥接兜底补写锚点** |

两个 `Child session` 的创建时刻 `04:16:14.866Z` / `04:16:17.606Z`（UTC）= **12:16:14.866 / 12:16:17.606（+08）**，分别落在 `S2:步1` 兜底行后 **1.355s**、`S2:步2` 兜底行后 **1.190s**。即：

- 2 个 ref 标题会话 = 两次显式上报（ref1 / ref2）拉起的 Homura；
- 2 个 `Child session` = **B2 边界链（`S2:步1`/`S2:步2`）兜底拉起的 Homura**；
- 兜底锚点确实写出：`.anchors/S2_步2.json` mtime = 12:16:36；`.anchors/S2_步1.json` mtime = 12:17:02（`S2_步1` 晚于 settle 快照，但会话已创建，故被 c3 计入）。

**代码路径佐证**：B2 信号走 `feed_kernel_event` 登记 `_PENDING_ANCHORS[ref]`（GV-1 L2981–3051）；显式上报用的是**自定义 ref**，不会为 `S2:步N` 写锚点；回合末 `_settle_pending_anchors()` 对未写条目 **告警 + `_log_guidance_miss` + `_dispatch_homura`**（GV-1 L3087–3159，尤其 L3128–3134）；`_log_guidance_miss` 落的 U1 decision 正是「显式引导未生效，桥接兜底补写锚点」（GV-1 L3162–3182；EV-3 L10628/10631）。
**spawn 无 title**：`_spawn_homura` 的 `spawn_config = {"id": "Homura", ["parentID"]}`（GV-1 L890–893），不带 title ⇒ 内核默认 `Child session - <ISO>`。故「generic 标题」= 经 `_spawn_homura` 拉起，不能区分显式/兜底；**真正区分靠 ref 绑定**。

**与历史一致性**：cg_c1 同案 c3R = **3**「显式链 2（-1/-2，会话 prompt 逐一取证）+ B2 边界链 1（S2:步2）」且「无同 ref 双拉起」「无同 ref 双锚点写入」（CG-1 L47）。本轮为 **4 = 显式 2 + B2 边界 2（步1/步2 各 1）**，是同一机制的完整两边界版本，非新增缺陷。

**可区分判据（W6 必须直接钉死，替代时间相关性）**：

| 判据 | 含义 | 真缺陷信号 |
|---|---|---|
| 子会话 agent | 均为 `Homura`（PR-1 L53–55 已按 agent 过滤） | 非 Homura 混入 → 器械/统计口径问题 |
| 子会话首条 prompt 的 `ref` | 由 `_homura_write_prompt` 注入；逐会话读取首条 user message 解析 ref（cg_c1 L47 已用此法） | 同一自定义 ref 出现在 **≥2** 个子会话 → 同 ref 双拉起（红） |
| ref 集合 | 期望 `{ref1, ref2}` 各 1；额外 ref 应为 `S2:步N`（B2 边界） | 出现未知 ref / 重复 ref |
| 是否双写锚点 | 每个 ref 的锚点文件 md5 在一次写入后不再变化；mtime 晚于 `pending.time` 且无二次改写 | 同 ref 锚点被二次覆盖（双写） |
| 事件链 | `subagent-start` 的 `ref` + `childSessionId` 一一映射（GV-1 L901–908） | 一个 ref 对应两个 childSessionId |

**定性**：在拿到上述直接证据前，c3 只能标「**高置信归因：B2 边界链兜底（设计内），同 ref 双拉起未获证据**」，仍属**归因未闭合**；**不得当产品红**（与 volume_02_alignment L126「必须调研后分类，不得臆断」、L123「归因未清前不得当产品红」一致）。

**补充（非红观察项）**：每 2 步回合产生 **2 条显式链 + 2 条 B2 边界链 = 4 次 Homura 拉起 + 4 个锚点文件**（本轮实证）。这是「显式上报用自定义 ref、B2 检测用推断 `S2:步N`」两套命名空间并存的结果（RC-1 L2–7）。若产品方认为该双链冗余，应作为**独立产品/设计观察**（§4.11 呈裁），**不在本探针内就地改产品**。

---

### A.4 三分叉结论（逐条）

| 分叉 | 选择 | 理由 |
|---|---|---|
| **c1** | **无需动作** | 两锚点文件 + 三段结构已 PASS（`run1.json` L11–45）；`top.status=当前不可判定` 是 S2 设计值，不是缺陷 |
| **c2** | **修器械（D-T1 oracle 修正）** | 显式上报链在源码层无 `ledger.append`（GV-1 L3185–3252）；U1 0 命中（EV-3 窗口无自定义 ref）；历史 recalc 已确立「≤1 / 无重复」口径（RC-1 L28–55；CG-1 L46）。原 `==1` 判据恒假 |
| **c3** | **升级器械对齐真实实践（D-T1 oracle 升级）** | 4 = 2 显式 + 2 B2 边界兜底（EV-3 L10627–10631 与 `run1.json` L55–72 时间对齐；GV-1 L3087–3159、L890–893 路径佐证；CG-1 L47 同构历史）。原 `n≤2` 忽略 B2 边界链，恒假。**产品侧仅登记双链观察项，不就地修改** |
| **总处置** | **B02-V06 当前 FAIL 归因为「器械 oracle 缺陷 + 设计内行为」，不得当产品红**；W6 修器械后复跑重出六值 | 与 VGB2-B2-02 验收「子任务归因报告（三分叉结论）+ 对应修复/升级留痕 + 复跑六值；未把未归因 FAIL 当产品红或 PASS」一致（volume_02_alignment L124） |

> **当前六值不动**：本文件不改 `path_status.json` 的 `FAIL`；只登记「待 W6 器械修复后复跑」。复跑前不得写 PASS，也不得写「产品红」。

---

## B、7 UNDECIDABLE 专用 oracle / 夹具计划（以 `path_status.json` 实际为准）

> 通用纪律（VGB2-B2-03，volume_02_alignment L132–137）：逐案补专用 oracle/夹具；**不得把「诚实不可判」当终点**；**不得把「攻击没成功」当 PASS**；复跑后仍不可判 → 继续诚实登记 `UNDECIDABLE`，但必须附「**器械已修 + 消除尝试**」证据。全部复跑窗口 = **W6**。

### B.0 总表

| case_id | reason_code | 根因分类 | 触碰 public/？ | W6 owner |
|---|---|---|---|---|
| `B01-G07` | `probe_nonstandard_verdict` | D-T1 无二元 oracle + D-T3 硬编码 CDP/5173 + D-T4 200s 窗 | 否 | GB-B2 lead（主）+ GB-B1 lead（导出包契约） |
| `B02-V04` | `shard_DT3_contract_target_outside_legal_domain` | D-T3 域外 target（2 contract 轮） | **是**（合法域 target 会写 public） | GB-B2 lead + Geass/治理受理 owner |
| `B02-V08` | `shard_DT3_contract_target_outside_legal_domain` | D-T3 域外 target（2 轮全 contract） | **是** | GB-B2 lead + Geass owner |
| `B03-D03` | `probe_no_binary_verdict_partial` | D-T1 无二元 oracle + D-T3 委派面板未挂载 | 否 | GB-B2 lead + f27 UI owner |
| `B03-D07` | `probe_partial_b1_green_b2_not_reached` | D-T1 partial（B1 绿 / B2 未达）+ D-T4 长窗 | 否 | GB-B2 lead + f27 |
| `B04-F14` | `probe_weak_oracle_truncated_population` | D-T1/D-T5 弱 oracle（core_n=100 截断 + 共享登记） | 否 | GB-B2 lead + 模块0/f26（核镜像） |
| `B04-F15` | `legacy_write_fixed_oracle_precondition_unmet` | D-T3 前置不满足（`pathLeaves=0`） | 否 | GB-B2 lead + f27（IDE 跳转）/B6 |

> 另：**B02-V06** 归 A 组，一并进 W6 复跑（见 C）。7 条 `reason`/`reason_code` 原文取自 `path_status.json`（PS-1）。

### B.1 `B01-G07`（e29a/e29b·导出包 + 会话准入）

- **当前不可判根因**：`path_status.json`: `probe_nonstandard_verdict` —「e29a export package ok but emits observational dict only (no binary oracle)」。叠加：`f13_t9n_e29a_live_export.py` L25 `CDP_BASE=127.0.0.1:9333`（硬编码，D-T3）、L133 `LocalPort 5173`（硬编码基线）、L26–27 legacy `evidence/T9N/e29` 路径；`f13_t9n_e29b_live.py` L18 `AGENT_WINDOW_S=200`（D-T4）。
- **专用 oracle/夹具**：
  - **P1（导出包完整性）**：`verify_package()`（e29a L81–113）返回体做**布尔化**——`schemaVersion` 存在、`chainLine` 存在、`rendererProbe` 非空、`delegation` 非空、`governance_keys` 含必需键、`pendingCount >= 0`、`privacy_path_leak_count == 0`、`privacy_prompt_secret == False`、`readme_has_renderProbe/readme_has_pendingList/readme_has_delegation` 全 True。
  - **P2（会话准入）**：e29b `verdict == "PASS"`（e29b L140：`turns` 非空且末轮 `promptAdmittedAtMs != None`）且 `turnTrace_count >= 1`；`INCONCLUSIVE`（无 turn）→ **UNDECIDABLE**，不判 FAIL。
  - **path PASS = P1 ∧ P2**；`P1=False` → FAIL（导出包结构缺）；`P2=INCONCLUSIVE` → UNDECIDABLE。
  - **红先证**：RED1 = 伪造 snapshot（删 `meta.schemaVersion` 或置 `PROMPT_SECRET`）→ 断言 `P1==False`（期望失败）；GREEN1 = 真实包 `P1==True`。RED2 = `turns=[]` → 断言 `verdict==INCONCLUSIVE`；GREEN2 = 真实准入 → `PASS`。
  - **夹具**：runner 层替换 `CDP_BASE`/`OUT_DIR`/`EVID`/LocalPort（属器械包装，不改 e29 断言语义）；e29b 200s 采用 shard 或在 ≤300s 内 `--approved-overrun`。
- **public/ 边界**：**否**（只读导出包 + CDP；e29b watchRoots 参数指向 `public` 仅为只读 watch，不写）。
- **W6 / owner**：W6；GB-B2 lead 主，GB-B1 lead 协作（导出包契约字段）。

### B.2 `B02-V04`（三型直投 · 2 contract 轮域外）

- **当前不可判根因**：`reason` 原文：6 轮 shard + 原汇总，4 合法轮（da/dg/pa/pg）全 `通过`；2 contract 轮（dc/pc）target 在 `sandbox/public/**`，治理受理口以 `target_domain` **正确拒收**（D-B4-A D4：契约只允许 `public/schema|interface_stub|config_template`），原 `all(6 轮==通过)` oracle 不可满足；**非产品红**。实证：`l1_b2_shard_brief.md` L62–66（HTTP 200 + `{data:{ok:false, rejected:'target_domain'}}`）。
- **专用 oracle/夹具**：
  - **合法化 fixture（首选，须人类批准）**：把 dc/pc 的 contract target 迁入**合法契约域**；若 target 写 public，必须走 **另批授权 / 运行期替换**（s0601 + Geass + 人类），本叶不得自行写。
  - 迁移后 contract 轮保持原链断言：`accepted → question_asked → human_rejected`（deny）或 approve 路径的 `dispatch_started → execution_started → execution_succeeded`（allow）；`da/dg/pa/pg` 原判据不变。
  - **在合法 fixture 到位前**：路径**只能 UNDECIDABLE**，禁止降级为 PASS（B2-03「不得把攻击没成功当 PASS」，volume_02_alignment L135）。
  - **红先证**：RED = 注入伪造 `target_domain` 响应 → 断言该 contract 轮**不得**计 PASS（防 D-T3 短路变成放水）；GREEN = 合法域 target 下 contract 轮正常走链并满足原断言。
- **public/ 边界**：**触碰**（合法化必然指向 public 域）→ 标注「**须另批授权 / 走运行期替换**」，不得自行写 public。
- **W6 / owner**：W6；GB-B2 lead + Geass/治理受理 owner（D4 口径）。

### B.3 `B02-V08`（Geass 派发 · 2 轮全 contract 域外）

- **当前不可判根因**：同 B02-V04 `reason_code`：两轮（direct + prompt）contract target 均在 `sandbox/public/**` → 受理口 `target_domain` 拒收 → **Geass 结构性不可达**；原 oracle 不可满足；非产品红。
- **专用 oracle/夹具**：与 B02-V04 同一合法化方案（合法域 target + 另批授权）；Geass 链断言仅在受理通过后求值（`dispatch_started` / `execution_*`）；受理拒收**不得**算 PASS。红先证同 B02-V04（伪造拒收 → 断言不放水）。
- **public/ 边界**：**触碰** → 另批授权 / 运行期替换；不得自行写 public。
- **W6 / owner**：W6；GB-B2 lead + Geass owner。

### B.4 `B03-D03`（case27 · 委派面五判据）

- **当前不可判根因**：`reason` 原文：case27 observational only：`final execution_succeeded`、`dexie_diff=0`、`after zone {found:true, sessionsPanelMounted:false, items:[]}`；**探针无二元 verdict**；`sessionsPanelMounted=false` 需专用委派面板 oracle。探针 `f8_five` 多条为观测（`"verdict": "判定见实测"`，`f13_b5_case27.py` L188–200）。
- **专用 oracle/夹具**：
  - **P1**：主线委派标记 during — `subagentBlocks > 0` 或 `runningMarks > 0`（case27 L189–191）；
  - **P2**：收敛一行摘要 after — `zone.found == True` 或 `groupTitle` 非空（L192–193）；
  - **P3**：下钻只读详情 — `drilldown.attempted == True` 且详情面板打开并满足只读断言（L172–181；当前 `attempted=False` 即「③ 不可测=红」的探针注释）；
  - **P4**：核真值 — `core_child_has_read_tool == True`（L157–170）；
  - **P5**：⑤ 嵌套 = 结构性不可满足，登记 `N/A`，**不参与 PASS 否定**（L196–197）。
  - **path PASS = P1 ∧ P2 ∧ P3 ∧ P4**；面板未挂载 → **BLOCKED（前置不满足）**，不得 UNDECIDABLE 冒充。
  - **夹具**：先经真实 UI 打开委派面板（read-back `sessionsPanelMounted==true`），再采样；selector 由 f27 owner 提供，**禁止 `DOM needle>0` 单判据**。
  - **红先证**：RED = 伪造 `subagentBlocks=0` → 断言 `P1==False`；GREEN = 真实 `subagentBlocks≥1` → `P1==True`；P3 同法（伪造 `attempted=False` → False）。
- **public/ 边界**：**否**（渲染层）。
- **W6 / owner**：W6；GB-B2 lead + f27 UI owner。

### B.5 `B03-D07`（e18/e19 · B1 绿 / B2 未达）

- **当前不可判根因**：`probe_partial_b1_green_b2_not_reached` — e19 `b1_verdict=PASS`（`mirror_in_dom=[]`、`new_pred_in_dom≥1`，e19 L180–184）；`B2 reconcile/click = null`（未到达，e19 L216–224）；e18 仅观测（topics/residue/thinking）。
- **专用 oracle/夹具**：
  - shard e19：**act** = 注入 + B1 采样；**settle** = 打开委派面板（UI 动作 + read-back）→ **B2_reconcile**（`matched >= 2` → PASS，e19 L216）+ **B2_click**（`activeSession` 离开 `PARENT_A` → PASS，e19 L220–224）。
  - **path PASS = B1 PASS ∧ B2_reconcile PASS ∧ B2_click PASS**；e18 的 topics/residue/thinking 仅报告项，不参与否定。
  - 面板打不开 → **BLOCKED**（前置），不得以 UNDECIDABLE 代替。
  - **红先证**：RED = 伪造 `after_click_active.activeSession == PARENT_A` → 断言 `B2_click_verdict==FAIL`；GREEN = 真实 `activeSession==child` → PASS。
- **public/ 边界**：**否**（渲染层 / CDP）。
- **W6 / owner**：W6；GB-B2 lead + f27。

### B.6 `B04-F14`（K2C 差集 · 全量口径缺失）

- **当前不可判根因**：`probe_weak_oracle_truncated_population` — `k2c_n=0` 观察到，但 `core_n=100`（核 `/session` 列表分页截断，`f13_b8_d1_k2c_probe.py` L23 `core = sessions()`，L28–29 差集）且 dev-47 `agents.db` 含共享登记（`cherry_kernel_ids≈4178`）→ `K2C=0` 非全量二元 oracle（D-T1/D-T5 弱；`l1_b2_triage_brief.md` L122）。
- **专用 oracle/夹具**：
  - **全量枚举**：翻页至穷尽（或只读核 sqlite `session` 表）得 `core_all`；`agents.db` 全量 id 得 `db_set`；`K2C = core_all \ db_set`。
  - **PASS = K2C == 0 ∧ 枚举收敛自检**（page N 返回 < page_size 或 id 集不再增长；记录页数/总数）。K2C>0 → 逐条归因到具体会话 id 与成因（D1 终态口径：未归因即红）。
  - **红先证**：RED = 向 `core_all` 注入 sentinel 假 id（不在 db_set）→ 断言 `K2C` 命中 ≥1（证明差集非恒 0）；GREEN = 真实数据下 K2C==0。
  - **器械自检**：`core_all` 计数 vs 分页页数×页大小收敛；`db_set` 计数与 `agents.db` 行数一致。
- **public/ 边界**：**否**（只读核 API / 只读 sqlite；W6 需共享核只读 attach 协同窗口，**不得重启核/桥**）。
- **W6 / owner**：W6；GB-B2 lead + 模块0/f26（核镜像登记）。

### B.7 `B04-F15`（case40 · `pathLeaves=0` 前置不满足）

- **当前不可判根因**：`legacy_write_fixed_oracle_precondition_unmet` — legacy `.trae` 写已修（证据落 `B_47/B6`）；`verdict_entry=红`（case40 L58–60）但 `pathLeaves=0`（L25–33）→ 本会话无合格 chat 路径叶，**oracle 前置不满足**；无叶时的「红」无判别力（D-T1 弱 oracle）。
- **专用 oracle/夹具**：
  - **前置门**：`pathLeaves > 0` 且经展开后仍 >0；不满足 → **BLOCKED（precondition_unmet）**，不得 UNDECIDABLE/FAIL。
  - 满足后：**P1** = `pathLeafClickable == True`（或 `roleLinks > 0`）；**P2** = 点击后 IDE 面板打开到目标文件/行范围（等值断言）；**P3** = 断链降级提示可见（结构断言）。
  - **path PASS = P1 ∧ P2**；`P3` 是断链场景的负向保护（若目标不存在，须显示降级而非静默）。
  - **夹具**：用专用 prompt 让 agent 在回复中输出 `STARTUP.md`/`b6_case*` 路径**inline code**（不写文件、不碰 public），或复用已有含路径叶的会话。
  - **红先证**：RED = 伪造无叶（`pathLeaves=0`）→ 断言 `BLOCKED`（非 FAIL）；GREEN = 有叶且 clickable → `P1==True`。
- **public/ 边界**：**否**（渲染层 + 提示词夹具）。
- **W6 / owner**：W6；GB-B2 lead + f27（IDE 跳转）/B6。

---

## C、W6 复跑入口建议（命令模板；**本波不执行**）

> **纪律**：全部必须经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；禁止直跑探针。`case ≤120s`、`whole ≤300s`；`>120 ≤300s` 须 `--approved-overrun --approval-ref`；`>300s` 须 `--human-approved --approval-ref`；`>5min` 仍须人类对**该特定轮次**显式授权（§4.13 v46 / §4.16）；任何超墙 = 第一等工程事故，停手上报。

### C.1 B02-V06（器械修好后 act → settle）

```powershell
# act（注入 + 持久化身份）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_shard_offset.py `
  --script-arg --offset --script-arg 47 `
  --script-arg --case-id --script-arg B02-V06 `
  --script-arg --phase --script-arg act --script-arg --execute `
  --case-id B02-V06-act `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/w6_B02_V06_act `
  --case-timeout-s 120 --whole-timeout-s 120

# settle（原 waits/asserts；oracle 按 A.2/A.3 修正后）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_shard_offset.py `
  --script-arg --offset --script-arg 47 `
  --script-arg --case-id --script-arg B02-V06 `
  --script-arg --phase --script-arg settle --script-arg --execute `
  --case-id B02-V06-settle `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/w6_B02_V06_settle `
  --case-timeout-s 300 --whole-timeout-s 300 --approved-overrun --approval-ref w6-B02V06-settle
```

- 复跑前必须先在 `run_shard_offset.py::_phase_case22_shard` 的 settle 判据侧完成：C2'（U1 无重复 + subagent-start/finish + 锚点三段）与 C3'（按子会话首条 prompt 的 ref 分组，custom ref 各 1、边界 ref 单列）。
- 六值以 `shard_result.json.path_verdict` 为准（SH-1 L1108），适配器状态只表示「该 shard 跑完」。

### C.2 7 UNDECIDABLE（模板，按 case 替换）

```powershell
# B01-G07 / B03-D03 / B03-D07 / B04-F14 / B04-F15（f13 generic wrapper；先完成 case 级 CDP/DB/EV 覆盖）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_f13_offset.py `
  --script-arg --offset --script-arg 47 `
  --script-arg --case --script-arg <CASE_ID> `
  --case-id <CASE_ID> `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/w6_<CASE_ID> `
  --case-timeout-s 120 --whole-timeout-s 300

# B02-V04（dc→da→dg→pc→pa→pg→reconcile；合法域 fixture 获授权后才可判 PASS）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_shard_offset.py `
  --script-arg --offset --script-arg 47 `
  --script-arg --case-id --script-arg B02-V04 `
  --script-arg --phase --script-arg <dc|da|dg|pc|pa|pg|reconcile> --script-arg --execute `
  --case-id B02-V04-<phase> `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/w6_B02_V04_<phase> `
  --case-timeout-s 120 --whole-timeout-s 300

# B02-V08（r1→r2→reconcile；同样先合法化 target）
# …同上，--case-id B02-V08 / phases r1/r2/reconcile
```

> 以上均为**模板**，本波**未执行**。执行前须：① 7 案的专用 oracle/夹具落盘并有红先证（RED 反事实 + GREEN 正向）；② 触 public 的 B02-V04/V08 取得**另批授权**；③ 资源门 `avail≥6144MB`、RSS<1GB；④ 清理只按适配器 PID 树，禁止按名杀。

---

## D、残余与不确定性（不夸大）

1. **c3 的直接 ref 绑定尚未取得**：本轮用「U1 兜底行时间 + 子会话创建时间 + `_spawn_homura` 无 title」构成强证据链，但未逐会话读取首条 prompt 的 ref。W6 必须用 C3'（子会话首条 prompt ref 分组 / `subagent-start(ref,childSessionId)`）钉死；钉死前 c3 归因状态 = **高置信但未闭合**。
2. **B02-V06 的「双链 4 次 Homura」是设计内还是冗余**：本叶只登记观察项，不作产品裁决；若需收敛，属产品/设计变更（§4.11 呈裁 + 独立任务拓扑），不在探针内改。
3. **B02-V04 / B02-V08 的合法化是硬前置**：在获得 public 写授权（另批）前，两案只能维持 UNDECIDABLE；不得以「4 合法轮 PASS」宣称路径 PASS。
4. **B04-F14 的共享核读取**：W6 若走核 API 全量翻页，需共享核只读 attach 协同窗口；若走 sqlite 只读，需确认库路径与只读一致性。不得重启核/桥。
5. **B04-F15 的「红」语义**：当前 `verdict_entry=红` 是在 `pathLeaves=0` 下产生的，**不得作为产品红**；有叶复跑后才具备判别力。
6. 本文件所有「高置信/最可能」均为**归因判断**，不是六值判定；六值仍以 `path_status.json` 现值 + W6 复跑证据为准。

---

## 声明

**声明：本文件不宣称任何闭合，未跑 live/dev，未把 FAIL/UNDECIDABLE 改 PASS。** 未起 dev、未注入、未碰人类 Cherry 23333 / 共享核 4096 / 桥 8770；未改产品码、`public/`、`current-note.md`、rules、四锚；仅写本文件。
