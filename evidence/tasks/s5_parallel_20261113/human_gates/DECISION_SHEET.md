# S5-PARALLEL · 人类门决策表（44 项 / 129 选项）

> **性质**：只出选择题 + 证据。**不代人类裁决、不宣称任何支线 / 检查点闭合。**
> 生成：E4（general，叶）· 2026-11-13 · 基于上游 `test_reports/s5_global_20261113/human_gates/**`（待复核声明）独立复算 + 各支线四锚 / note 原文校正。
> 复算口径：项数 = 各分支 `## *-D<n>` 段；选项数 = 每段 `**A/B/C(/D)**` 行；证据 = 下列路径逐条机检存在（见 `verify.json`）。
> **上游材料与支线原文的不一致**统一记入 `STALE_CORRECTIONS.md`；本表按校正后事实编写。

## 现在禁止开启（硬清单，先于任何选项生效）

| # | 禁止项 | 依据 |
|---|---|---|
| 1 | **f36 共享核停机窗口**（停/起 guard、杀核、占口、二核；4098 复跑、B-04/R0b attach） | 本叶 / 本组硬约束；任何新窗口须**新人类授权 + 协同 ack + 资源门 + 先写 `test_reports/f36/pre/window.md`** |
| 2 | **f38 550k 执行** | 未授权、未执行；须先裁 F38-D6，且逐轮 `--human-approved --approval-ref` + F40 唯一入口 + 资源门（`D:`≥40GB、avail≥6144MB、RSS≤1GB） |
| 3 | **f29 WP8 live（通道 B）** / WP7 / WP9 live | cherry 主进程写面未补列 + f29 支线级 V2 留痕未落 + 需 dev offset 窗口与资源门 |
| 4 | **f39 WP3/WP4/WP5 写 cherry / f34 交错段** | §4.2.1 逐条补列未做 + f34 ack / JOINT-F34 未签发 + f27/f34 ERRATA 未落 |
| 5 | **URSL public PATCH（V-URSL-2）/ P2c·P5 live** | V-URSL-2 未批；F38 `_contract` 登记未做；桥 `/undo` `/recovery` 端点与 session 腿未接 |
| 6 | 共享核 4096 / 桥 8770 / Cherry 23333 的**重启 / 停止 / 替换 / 写 `/config`** | 只读快照允许；多开并行纪律（AGENTS §4.15） |

> 任何新窗口一律：新授权 + 协同 ack + 资源门 + 先写 `pre/window.md`；本表**不授权任何窗口**。

---

## F36（8 项 / 25 选项）

## F36-D1 · C-f36-1 判据闭合口径
- 现状：设计方案已批准（2026-10-20，`tasks.md` B1）；**判据闭合未发生**；GREEN「共享 4096」覆盖有案，RED 仍为历史引用（`pre/A-12_red.json`）；W6 R1–R8 已在 D-PL-4 下执行（R5a=UNDECIDABLE，其余 PASS），**不等于判据闭合**。
- 证据：`.trae/specs/f36-kernel-independence/checklist.md`；`.trae/specs/f36-kernel-independence/note.md`；`test_reports/f36/w4p3/c_f36_1_green.json`；`test_reports/f36/w6_r/R_SUMMARY.json`；`test_reports/f36/pre/window.md`
- 现在可执行：**否** —— 需人类裁决；裁决后若涉新窗口，仍受「现在禁止开启 #1」约束。
- 停手条件：任何要求重建旧路径 / 停共享核 / 占 4096 的分支 → 立即停手，先走窗口授权流程。
- 选项：
  - **A** 分层条件批准：认可「独立看护机制已实现」，C-f36-1 最终闭合绑定 W6 合规窗口证据 + GN-004 T3 复审 → 后果：解锁 W7/W1-β；条件未满足前文本仍不得写「已闭合」。
  - **B** 要求 RED 全量重做（重建 pre-W3 旧路径，让实例成为共享 4096 owner 再停树） → 后果：证据最强，但重引入已删除耦合、回归风险与成本高，且必须新开共享核窗口。
  - **C** 不批准，维持未闭合 → 后果：零新风险；f36 无法进入 W1-β 联合收口，W6 不作闭合依据。
  - **D** 整体推迟到 W1-β 联合收口一次裁（本项不与 A/B/C 组合；若需分层条件批准请选 A） → 后果：减少反复，但阻塞面扩大、窗口更难排。

## F36-D2 · W6/W7 收口路径
- 现状：W6 未闭合（R1–R8 证据在案，GN-004 T3 / 人类 final / 四锚状态回写未做）；W7 收口文书未启。
- 证据：`.trae/specs/f36-kernel-independence/ledger/w6_r_live_brief.md`；`.trae/specs/f36-kernel-independence/ledger/s_b4_w7_package.md`；`test_reports/f36/w6_r/R_SUMMARY.json`；`.trae/specs/f36-kernel-independence/tasks.md`
- 现在可执行：**否** —— 收口顺序与证据强度取舍属人类门；GN-004 T3 由主线程发起。
- 停手条件：未取得形式 ack（F36-D3）而直接宣称 T3 通过 → 停手。
- 选项：
  - **A** 现在进入 GN-004 T3 复审 → 人类 final → 后果：进度最快；风险 = 形式 ack 仍缺，可能被 T3 记为缺口。
  - **B** 先补 B-04/R0b（offset attach、核计数==1）再收口 → 后果：证据更完整；需新开窗口 / 领 offset，成本与时窗增加。
  - **C** 暂不收口，先做 P0-1 锚点回写 → 后果：零风险；但存在「结论未定先回写」风险。

## F36-D3 · 形式 ack 处置（f27 R9 / f34 T2·T3 / 桥 owner / f37 无在飞动作）
- 现状：**未具备**；不得冒充已具备（W6 窗口授权 = 人类 D-PL-4 + `pre/window.md`，非独立书面 ack）。
- 证据：`.trae/specs/f36-kernel-independence/ledger/w6_r_live_brief.md`；`test_reports/f36/w1/WINDOW_REQUEST.md`；`test_reports/f36/pre/window.md`
- 现在可执行：**否** —— 跨线协同形式要件，需人类裁或他线书面 ack。
- 停手条件：未取得 ack 且未获豁免时，不得把 W6 证据升格为 T3 可采纳证据。
- 选项：
  - **A** 人类书面豁免（记录缺口，不补 ack） → 后果：最快；风险 = 形式要件弱，T3 可能判证据可采纳性不足。
  - **B** 补齐 f27 R9 / f34 T2·T3 / 桥 owner / f37 无在飞动作的书面 ack 后再审 → 后果：最稳；需跨线协同时间。
  - **C** 部分豁免（桥 owner 以只读观测替代，f27/f34 仍需 ack） → 后果：折中；须逐条写清豁免边界。

## F36-D4 · P-1 B7 稳定门处置
- 现状：W0 五判据 0/5、CPU 峰值 43.7%>30%；2026-11-08 D-PL-4 授权窗口已执行 R1–R8，P-1 当时未满足。
- 证据：`test_reports/f36/pre/window.md`；`test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md`；`.trae/specs/f36-kernel-independence/ledger/w6_r_live_brief.md`
- 现在可执行：**否** —— 事后合规追认属治理裁决；不得自行追认。
- 停手条件：未获人类明确「追认」表述前，不得在闭合叙事中写 P-1 满足。
- 选项：
  - **A** 追认 D-PL-4 授权的 2026-11-08 窗口，并记录当时 P-1 未满足 → 后果：尊重既成事实、留痕完整；须人类明确背书「先做后追认」。
  - **B** 以当前 f27 B7 严格 5/5 重评 P-1，满足后取消豁免 → 后果：消除历史豁免；属事后口径变更，须写清时点。
  - **C** 维持 P-1 未满足并标注为 f36 残余 → 后果：最保守；f36 闭合表长期留缺口。

## F36-D5 · SB-B / C-01 判据补正结论
- 现状：SB-B 已登记 + 已补正（R2 派生豁免成立、红先证 4/4、全链复跑 CONSISTENT）；**GN-004 复审包待审**。
- 证据：`test_reports/f36/w6_r/SBB_REGISTRATION.md`；`test_reports/f36/w6_r/verify_evidence.json`；`test_reports/f36/w6_r/verify_redfirst.json`；`test_reports/f36/w6_r/GN004_REVIEW_PACKET_C01.md`
- 现在可执行：**否** —— 测试纪律红线最终认定不得由执行叶自证。
- 停手条件：不接受补正即恢复原判据会重现 D-T1 误判 → 停手并回 GN-004。
- 选项：
  - **A** 接受补正并交 GN-004 复审 → 后果：判据更强且正确；须接受「首跑 FAIL 有缺陷但已修复」的叙事（原文已保留）。
  - **B** 要求补 verifier 修改的字节级 diff / 快照后重跑 → 后果：证据链最完整；但当时无历史快照，只能重建，须登记「不可补真 diff」边界。
  - **C** 暂不接受 → 后果：保持原判据；已知 D-T1 误判继续生效。

## F36-D6 · C-f36-9（P1-4 判据级超范围）
- 现状：`kernel=null` / 回退口分支未测；判据覆盖范围存在超范围争议。
- 证据：`.trae/specs/f36-kernel-independence/checklist.md`；`.trae/specs/f36-kernel-independence/ledger/c01_sbb_redfirst_brief.md`；`.trae/specs/f36-kernel-independence/spec.md`
- 现在可执行：**否** —— 判据边界属产品承诺，需人类裁。
- 停手条件：若选项要求补测 `kernel=null` / 回退口 → 属新窗口，受「禁止开启 #1」约束。
- 选项：
  - **A** 收窄判据（核在回退口 4097 时投影错仍按 lease 连通 + `null` 分支另列），另案登记 → 后果：判据与实际设计一致；需改 checklist 文本。
  - **B** 重做判据并补测 `kernel=null` / 回退口 → 后果：证据最全；成本高且需新窗口。
  - **C** 暂挂，不计入 f36 闭合 → 后果：零成本；f36 判据表留缺口。

## F36-D7 · `asOf` 契约语义 PATCH（s0601）
- 现状：`kernel_sidecar` 的 `asOf` 语义与 OB-2（heartbeat 唯一源）存在双源风险；PATCH 未执行。
- 证据：`.trae/specs/f36-kernel-independence/spec.md`；`.trae/specs/f36-kernel-independence/ledger/s_b4_w7_package.md`；`.trae/specs/f36-kernel-independence/tasks.md`
- 现在可执行：**否** —— `public/**` 契约变更属不可逆路径，须 s0601 + Geass + 人类。
- 停手条件：任何「直接编辑 public/」的做法 → 立即停手（EC-7 保护）。
- 选项：
  - **A** 走 s0601（Geass + 人类）PATCH `kernel_sidecar` 的 `asOf` 语义 → 后果：契约与 OB-2 一致；流程成本较高。
  - **B** 不改契约，仅实现侧兼容 + 锚点登记边界 → 后果：低成本；双源语义长期漂移风险。
  - **C** 暂不处置 → 后果：零成本；C-f36-2 契约一致性留缺口。

## F36-D8 · V2 边界确认
- 现状：本窗口及后续不换核 exe、不改 `opencode/**` 源码；V2 授权面未扩大。
- 证据：`.trae/specs/f36-kernel-independence/spec.md`；`.trae/specs/f36-kernel-independence/topology.md`；`.trae/specs/f36-kernel-independence/ledger/w6_r_live_brief.md`
- 现在可执行：**否** —— 核改动授权边界属人类裁决。
- 停手条件：一旦出现换 exe / 改 `opencode/**` 需求 → 立即停手并重请示 V2。
- 选项：
  - **A** 确认：本窗口及后续不换核 exe、不改 `opencode/**` ⇒ 无需新增 V2 → 后果：边界清晰、不扩大授权。
  - **B** 现在重新划 V2 scope（为可能的核侧改动预留） → 后果：预留空间；授权扩大，与「零基线」叙事冲突。
  - **C** 暂停一切 f36 触核动作直到 V2 明确 → 后果：最保守；阻塞 f36 收口。

---

## F29（12 项 / 32 选项）

## F29-D1 · CP4 收口（H-CP4-1）
- 现状：CP4 **未闭合**；证据侧（V2b + WP5/FC5 + WP4/FC4 + GN-004 两轮 CAUTION-PASS）已齐，唯一门 = B-2 人类收口。
- 证据：`test_reports/f29/cp4_signoff_sheet.md`；`test_reports/f29/cp4_final_package.md`；`test_reports/f29/cp4_final_gn004_result.md`；`.trae/specs/f29-runtime-config/ledger/s_c4_package.md`
- 现在可执行：**否** —— CP4 收口 = 冻结检查点结论，属 [V] 第二闸门。
- 停手条件：收口后不得据此宣称 CP2/CP3/CP6/f29 闭合。
- 选项：
  - **A** 批准 CP4 收口（`已闭合`） → 后果：解锁 CP6 路径；须写清「收口 ≠ CP2/CP3/CP6/f29 闭合」。
  - **B** 要求补充材料（说明方向） → 后果：更稳；CP4 延后。
  - **C** 暂不收口（保持 `未闭合`） → 后果：零风险；CP6 长期缺 CP4。

## F29-D2 · CP4 边界强度（H-CP4-2）
- 现状：W-2/W-3/W-4 已登记为边界；W-4 = 未补五态读回。
- 证据：`test_reports/f29/cp4_final_gn004_result.md`；`.trae/specs/f29-runtime-config/ledger/s_c4_package.md`；`.trae/specs/f29-runtime-config/note.md`
- 现在可执行：**否** —— 边界可否算闭合属人类裁量。
- 停手条件：选 B 需 dev/受控窗口 → 受「禁止开启 #3」约束。
- 选项：
  - **A** 接受 W-2/W-3/W-4 为已登记边界 → 后果：成本低；「未补五态读回」被长期接受。
  - **B** 要求补证（代表格真实 mask kernel 复跑 / guardian 全局层 / 五态含 `OPENCODE_CONFIG` 读回） → 后果：证据更强；需 dev/受控窗口。

## F29-D3 · CP4 SB-B 登记（H-CP4-3）
- 现状：首轮 GN-004 含 `[SOFT_BLOCK] SB-B`，已按 handle 修正；次轮无 SB-B。
- 证据：`test_reports/f29/cp4_final_gn004_result.md`；`.trae/specs/f29-runtime-config/checklist.md`；`.trae/specs/f29-runtime-config/note.md`
- 现在可执行：**否** —— 测试纪律结论的独立认定属人类。
- 停手条件：未认定前不得把「已修」写成「已独立复核」。
- 选项：
  - **A** 已知悉并接受修正结果 → 后果：认可已修；接受即不再独立复核。
  - **B** 要求另立审查批复核 → 后果：独立性最强；成本高。

## F29-D4 · `H-3=A` 性质（H-CP4-4）
- 现状：`H-3=A` 是「对齐 `cp2_gn004_result.md §5` 选项 A 的推论」，已五处标注；非逐字裁决。
- 证据：`.trae/specs/f29-runtime-config/note.md`；`test_reports/f29/cp4_final_package.md`；`.trae/specs/f29-runtime-config/ledger/s_c4_package.md`
- 现在可执行：**否** —— 历史裁决性质认定属人类。
- 停手条件：不得把推论升级为逐字裁决而不留痕。
- 选项：
  - **A** 认可 `H-3=A` 为推论并保持五处标注 → 后果：诚实标注；追溯性稍弱。
  - **B** 本轮显式补记 `H-3=A` 为逐字裁决 → 后果：追溯性最强；需人类正式表述。

## F29-D5 · f29 支线级 V2 留痕范围
- 现状：**未落**；S5 批#1 不等于 f29 留痕；改核路线阻塞，零核路线不受阻。
- 证据：`.trae/specs/f29-runtime-config/ledger/f29_wp0_wp8_brief.md`；`test_reports/f29/wp8_static/title_chain_manifest.json`；`.trae/specs/s5-finalization/cherry-write-surface.md`
- 现在可执行：**否** —— V2 scope 属核改动授权边界。
- 停手条件：选 A/B 后仍不得直接改 `opencode/**`（须 s0601 + 人类）。
- 选项：
  - **A** 追认 WP8 触核 title 全量（V2 scope 含 `prompt.ts` 子会话命名 + title prompt） → 后果：解锁改核路线；扩大核改动面。
  - **B** 只批 WP0 核查 + 非触核路径（零核改动路线） → 后果：与静态证据一致；不触 `opencode/**`。
  - **C** 不批，维持「S5 批#1 不覆盖 f29」 → 后果：最保守；改核路线 BLOCKED。

## F29-D6 · F-WP8-1 零核 vs 改核
- 现状：静态证据支持零核可行（`PATCH /session/:id` 已存在）；改核需 V2/TK-10（NOT GRANTED）。
- 证据：`test_reports/f29/wp8_static/title_chain_manifest.json`；`test_reports/f29/wp8_static/channelA_green.json`；`.trae/specs/f29-runtime-config/ledger/f04_impl_brief.md`
- 现在可执行：**否** —— 架构分叉 / 不可逆路径。
- 停手条件：选 B 前不得动 `opencode/**`。
- 选项：
  - **A** 零核改动：cherry 渲染层/主进程命名编排 + U0 `title.update` + 索引回填 → 后果：不触核；静态证据支持。
  - **B** 改核：`prompt.ts` 去掉 `parentID` 早退 + title prompt，让核侧自动命名子会话 → 后果：统一入口；触核且仍不能解决索引回填。
  - **C** 混合（核侧只读能力 + 桥侧编排） → 后果：折中；边界复杂。

## F29-D7 · F-WP8-2 命名系统范围
- 现状：chat topic 与 agent session 是两套命名系统；不得把 topic 绿证当 agent session 绿证。
- 证据：`test_reports/f29/wp8_static/title_chain_manifest.json`；`.trae/specs/f29-runtime-config/note.md`；`.trae/specs/f29-runtime-config/ledger/f04_impl_brief.md`
- 现在可执行：**否** —— 产品承诺边界。
- 停手条件：能力面未定时不得合并两套判据。
- 选项：
  - **A** 统一为一套编排（chat topic + agent session 同一命名内核） → 后果：一致性好；改动面大、可能破坏 topic 语义。
  - **B** 两套显式分列并分别闭合（topic 用 `useTopic.ts`；agent session 用 G1/G2） → 后果：边界清晰；两套各自验证。
  - **C** 仅覆盖 agent session，明确不承诺 chat topic → 后果：范围最小；产品体验不一致。

## F29-D8 · F-WP8-3 索引写者归属
- 现状：未定；基线 `sessions.index.jsonl` 1163 行、`parent_session_id` 非空 0。
- 证据：`test_reports/f29/wp0_fingerprint.json`；`.trae/specs/f29-runtime-config/ledger/s_c4_package.md`；`.trae/specs/f29-runtime-config/ledger/f29_wp0_wp8_brief.md`
- 现在可执行：**否** —— 架构分叉（原子性 / 竞态）。
- 停手条件：选任何写者前不得先跑 live 回填。
- 选项：
  - **A** 主进程 `SessionService.updateSession` + `workspaceSessionIndex`（原子性最好） → 后果：与现有 append-only/last-wins 一致；需写面授权（D11）。
  - **B** 新命名 IPC（专用通道） → 后果：隔离性好；成本高、新增契约。
  - **C** U0 直写 `.eureka/sessions.index.jsonl` → 后果：改动小；与主进程写者竞态。

## F29-D9 · F-WP8-4 命名长度口径
- 现状：产品口径与 checker 口径不一致（4–40 vs 4–48）。
- 证据：`test_reports/f29/wp8_static/title_chain_manifest.json`；`.trae/specs/f29-runtime-config/ledger/f29_wp0_wp8_brief.md`
- 现在可执行：**否** —— 判据口径（红/绿边界）需人类定。
- 停手条件：未统一前不得放行命名 checker 判绿。
- 选项：
  - **A** 产品口径 **4–40**（48 仅容忍带） → 后果：与 `naming-prompt.md` 一致；需统一 checker。
  - **B** 以 4–48 为口径（硬上限当口径） → 后果：与现有 checker 一致；超出提示词规则。

## F29-D10 · F-WP8-5 WP9 接线点
- 现状：接线点未定；WP9 未启动。
- 证据：`.trae/specs/f29-runtime-config/ledger/f04_impl_brief.md`；`.trae/specs/f29-runtime-config/ledger/w4p1_static_brief.md`；`test_reports/f29/wp8_static/title_chain_manifest.json`
- 现在可执行：**否** —— 写面与实现路线取舍。
- 停手条件：选 A 须先补列 `ApiService.ts`，否则越界。
- 选项：
  - **A** `ApiService.fetchMessagesSummary`（需写面授权） → 后果：复用现有 summary；需补列 `ApiService.ts`。
  - **B** `sessionNaming.ts` 自带提示词/模型调用（不依赖未授权文件） → 后果：写面最小、易闭合；轻微重复模型调用逻辑。
  - **C** 后置批（WP9 延后） → 后果：零风险；CP3/FC9 延后。

## F29-D11 · cherry 主进程写面补列（B-WP8-1/2/3）
- 现状：**未做 → WP8 执行 BLOCKED**；AUTH/令牌不替代 §4.2.1 逐条列名。
- 证据：`.trae/specs/s5-finalization/cherry-write-surface.md`；`.trae/specs/f29-runtime-config/ledger/f29_wp0_wp8_brief.md`；`.trae/specs/f29-runtime-config/note.md`
- 现在可执行：**否** —— 修改 cherry 本体属受控写面授权。
- 停手条件：未逐条列名即写 cherry 文件 → 立即停手（§4.2.1 违规）。
- 选项：
  - **A** 逐文件补列：`messageThunk.ts`、`SessionService.ts`、`handlers/sessions.ts`、`ApiService.ts`（并按需含 `useUpdateSession.ts`） → 后果：解锁 FC8 全链；cherry 写面扩大须逐条列名。
  - **B** 只补索引关键 2 文件（`SessionService.ts` + `workspaceSessionIndex.ts`） → 后果：范围小；agent session 自动命名仍缺。
  - **C** 不补列，改由 U0 编排（索引仍由主进程写） → 后果：不动 cherry；U0 不 import 模块3，索引回填仍受限。

## F29-D12 · FC3 回填判定
- 现状：FC3 未闭合；WP2 三案 IN-02 `completed` 为强候选证据。
- 证据：`.trae/specs/f29-runtime-config/ledger/s_c4_package.md`；`test_reports/f29/cp4_final_package.md`；`.trae/specs/f29-runtime-config/note.md`
- 现在可执行：**否** —— 判据回填属结论认定。
- 停手条件：未回填前不得把 WP3/FC3 写成已闭合。
- 选项：
  - **A** 以 WP2 三案 IN-02 `completed` 回填 WP3/FC3 = `已闭合` → 后果：消除长期未闭合项；证据为强候选而非专用判据。
  - **B** 保持 `未闭合`，等专用通道 B 证据 → 后果：最保守。
  - **C** 交 GN-004 显式判定（不代裁） → 后果：独立性最好；需一次审查成本。

---

## F38（15 项 / 45 选项）

## F38-D1 · V1 / V1.1 范围与阶段化
- 现状：**V1（原始冻结）已由人类批准（2026-11-03）**；**V1.1 待人类裁决**（D-01..D-15）；WP7–WP14 未开始 / 未闭合。
- 证据：`.trae/specs/f38-cui-panguan-system/spec.md`；`.trae/specs/f38-cui-panguan-system/_contract.md`；`.trae/specs/f38-cui-panguan-system/ledger/s_d1_package.md`；`.trae/specs/f38-cui-panguan-system/note.md`
- 现在可执行：**否** —— 产品范围与阶段承诺不可逆。
- 停手条件：V1.1 未批前，WP7–WP14 不得按 V1.1 执行。
- 选项：
  - **A** V1 = WP7 + WP8 + WP9(opencode) + WP14（FC27-A..E）；V1.1 = native/IDE/OSS/eurekaagent/cluster/迁移；V2 = 集群/跨会话/产品化 → 后果：抗灾最小安全网；避免 Rust/IDE/开源拖入 V1。
  - **B** 全范围一次性冻结（FC19–FC29） → 后果：范围最全；「机制全绿但抗灾未达」漂移风险。
  - **C** 只做 FC27 + 最小 core（删 HAMT/分片/proof/IDE/开源） → 后果：最小；与「全范围保留、分阶段交付」冲突。

## F38-D2 · FC22 拆分
- 现状：FC22 未拆；native 面未实现。
- 证据：`.trae/specs/f38-cui-panguan-system/spec.md`；`.trae/specs/f38-cui-panguan-system/tasks.md`；`.trae/specs/f38-cui-panguan-system/19_性能预注册专项.md`
- 现在可执行：**否** —— 是否把 native/三平台拖入 V1 门属人类裁。
- 停手条件：未裁前 native 不得作为 V1 前置。
- 选项：
  - **A** FC22a（纯 Python + C 库）为 V1 门；FC22b（native 对拍/fuzz/三平台）后置 V1.1 → 后果：不让 native 阻断 V1。
  - **B** 单条 FC22 为 V1 门 → 后果：一次到位；原生未装/三平台 CI 直接阻断。
  - **C** 删除 native 面 → 后果：最简；与「全范围保留」冲突。

## F38-D3 · root 身份与后端（分层 Merkle vs git tree OID）
- 现状：已裁「自建分层 root」为方向；`manifest_oid` 仅迁移输入。
- 证据：`.trae/specs/f38-cui-panguan-system/_contract.md`；`.trae/specs/f38-cui-panguan-system/spec.md`；`.trae/specs/f38-cui-panguan-system/ledger/s_d1_package.md`
- 现在可执行：**否** —— 架构分叉 / 不可逆路径。
- 停手条件：不得引入双 root 并存。
- 选项：
  - **A** `global_root_hash`/分层 Merkle 为唯一 root；`manifest_oid` 仅迁移输入；git tree OID 只读导出不作身份 → 后果：与已裁口径一致。
  - **B** git tree OID 作 root → 后果：已被人类否决；与零基线冲突。
  - **C** 双 root 并存 → 后果：双源漂移，违反单点。

## F38-D4 · shard / proof 的 V1 范围
- 现状：审计已判 O(1)/O(Δ) 不成立、单 shard 有风险；proof 未闭合。
- 证据：`.trae/specs/f38-cui-panguan-system/_contract.md`；`.trae/specs/f38-cui-panguan-system/14_统一底座_验证与红队.md`；`.trae/specs/f38-cui-panguan-system/02_关键验证.md`
- 现在可执行：**否** —— 判据复杂度与审计结论需人类裁。
- 停手条件：未裁前不得把全量 proof / split-merge 纳入 V1 门。
- 选项：
  - **A** V1 固定 `shard_count=1`；split/merge 显式拒绝 `CUI-E-224/225`；proof 可选/后置 → 后果：避免未闭合算法进 V1。
  - **B** V1 全量 proof + shard split/merge → 后果：最强；但审计已判 O(1)/O(Δ) 不成立、单 shard 风险。
  - **C** 删除 shard/proof → 后果：与「全范围保留」冲突。

## F38-D5 · Git 适配器范围
- 现状：`cui.adapters.git` 有名无契约（`16`）；未参与 root/IDE/checkpoint。
- 证据：`.trae/specs/f38-cui-panguan-system/_contract.md`；`.trae/specs/f38-cui-panguan-system/19_性能预注册专项.md`；`.trae/specs/f38-cui-panguan-system/14_统一底座_验证与红队.md`
- 现在可执行：**否** —— 是否把外部 git 行为引入抗灾门属人类裁。
- 停手条件：未裁前 Git 不得进入 root / checkpoint 路径。
- 选项：
  - **A** V1 只保留只读 export 契约与 seam；默认关闭；不参与 root/IDE/checkpoint → 后果：不把外部 git 行为引入抗灾门。
  - **B** V1 实现完整 import/export → 后果：功能全；外部 git 行为进 V1 门。
  - **C** 删除 Git 面 → 后果：与「全范围保留」冲突。

## F38-D6 · 550k 硬门与授权口径
- 现状：**550k 未授权 / 未执行**；`586s/122MB` 是前序参照值（`[实证/参照]`），**不是本轮 V1.1 证据**；冷建旧估 ~1504s/~7.6GB RSS 不可当承诺。
- 证据：`.trae/specs/f38-cui-panguan-system/_contract.md`；`.trae/specs/f38-cui-panguan-system/19_性能预注册专项.md`；`.trae/specs/f38-cui-panguan-system/03_实验预注册.md`；`test_reports/investigation/cui_spec_generalization_20261102/_bench/m4_550k.py`；`test_reports/investigation/cui_spec_generalization_20261102/raw/m4/550k_build.json`
- 现在可执行：**否** —— 未授权；须先裁本项，再逐轮授权。**550k 现在不得启动。**
- 停手条件：任何 `>5min` 单轮无人类逐轮显式授权 / 无 F40 / 无资源门 → 立即停手（第一等工程事故）。
- 选项：
  - **A** V1 硬门 = **≤600s normalized / ≤150MB merge / ≤1GB RSS**；单轮/单分片 ≤300s；超 300s 的特定轮次逐轮人类授权 + `approval_ref`；同时报告「分片执行 / 规范化全量」双口径 → 后果：与 `_contract §12.3` + `19 §2.2` 一致；600s 门仍可能被冷建超时，须代码级墙 + 资源门。
  - **B** 把 300s 作为 V1 硬门 → 后果：更严；当前无 Rust/无证据，V1 直接被性能门阻断。
  - **C** 把 550k 后置（V1 不要求） → 后果：零执行风险；FC12/FC19/FC27-B 证据缺失，不得宣称平台达标。

## F38-D7 · RTO/SA 是否 V1 前必须实测
- 现状：`rto_ms=null` / `sa=null`；**未实测**；抗灾不变量未达成。
- 证据：`.trae/specs/f38-cui-panguan-system/14_统一底座_验证与红队.md`；`.trae/specs/f38-cui-panguan-system/18A_意图与FC27修复方案.md`；`.trae/specs/f38-cui-panguan-system/checklist.md`
- 现在可执行：**否** —— 「机制正确」vs「抗灾达成」分界属人类裁。
- 停手条件：未测前不得写「抗灾达成」。
- 选项：
  - **A** V1 [V] 前必须完成 RTO（n≥20，p50/p95）与 SA（≥5 个 D 点、R2≥0.99、最终 root 对账）；未测则 V1 抗灾不成立 → 后果：防「机制正确」冒充「抗灾达成」。
  - **B** 允许 spec + 旧证据签 V1，RTO/SA 后置 → 后果：快；假闭合风险。
  - **C** 删除 FC27-A/B → 后果：与 CUI first-class 目标冲突。

## F38-D8 · 性能阈值单点
- 现状：存在两套阈值口径（10/50/300 vs 20/100/500）。
- 证据：`.trae/specs/f38-cui-panguan-system/19_性能预注册专项.md`；`.trae/specs/f38-cui-panguan-system/02_关键验证.md`；`.trae/specs/f38-cui-panguan-system/_contract.md`
- 现在可执行：**否** —— 判据放水/收紧属价值判断。
- 停手条件：未冻结单点前不得按任一阈值判绿。
- 选项：
  - **A** 10/50/300ms 为唯一 V1 门；20/100/500 仅告警；RTO p95 n≥20（n<20 只报 p50 `[小样本]`） → 后果：与 `19 §2.0` 冻结一致。
  - **B** 以 20/100/500 为门 → 后果：放水且与 FC19 冲突。
  - **C** 每 case 自定阈值 → 后果：违反单点。

## F38-D9 · DE 校正口径
- 现状：corrected≤0.05 主判据成立；18.55% 未复现，登记 `[推导]`。
- 证据：`.trae/specs/f38-cui-panguan-system/02_关键验证.md`；`.trae/specs/f38-cui-panguan-system/03_实验预注册.md`；`.trae/specs/f38-cui-panguan-system/note.md`
- 现在可执行：**否** —— 是否要求复现历史数值属人类裁。
- 停手条件：不得把未复现数值写成实测。
- 选项：
  - **A** corrected≤0.05 为主判据；18.55% 标 `[未复现]/[推导]`；DE 只作解释性校正 → 后果：诚实标注。
  - **B** 要求 18.55% 复现才签 V1.1 → 后果：证据最强；无限期阻断风险。
  - **C** 删除 DE → 后果：静默 σ 预算缺口。

## F38-D10 · 9.9 定位
- 现状：R7 冻结裁决 = 口径命名常数；未独立测 `α_ret`。
- 证据：`.trae/specs/f38-cui-panguan-system/19_性能预注册专项.md`；`.trae/specs/f38-cui-panguan-system/03_实验预注册.md`；`.trae/specs/f38-cui-panguan-system/note.md`
- 现在可执行：**否** —— 对外表述与预算外推属人类裁。
- 停手条件：未测 `α_ret` 前不得宣称恒等式。
- 选项：
  - **A** `NINE_NINE=9.912` 为口径命名常数；未独立测 `α_ret` 前不谈恒等式 → 后果：与 R7 冻结裁决一致。
  - **B** 现在就宣称恒等式 → 后果：审计已判「9.9 循环」，污染外推。
  - **C** 删除 9.9 → 后果：与 R7 冲突。

## F38-D11 · 跨域 ECE 0.061 域处置
- 现状：阈值 0.06；0.061 域未 held-out 重测。
- 证据：`.trae/specs/f38-cui-panguan-system/02_关键验证.md`；`.trae/specs/f38-cui-panguan-system/03_实验预注册.md`；`.trae/specs/f38-cui-panguan-system/checklist.md`
- 现在可执行：**否** —— 阈值不放宽 vs 放宽属价值判断。
- 停手条件：不得事后改阈值。
- 选项：
  - **A** 阈值保持 0.06；0.061 域 held-out 重测；仍超 ⇒ 该域 `UNDECIDABLE` → 后果：守预注册纪律。
  - **B** 放宽到 0.061 → 后果：事后改阈值，违反预注册。
  - **C** 直接排除该域 → 后果：掩盖缺口。

## F38-D12 · external oracle 接线阶段
- 现状：未接线；带 external 的 case = `UNDECIDABLE`（当前 56 条，fixtures 28/84）。
- 证据：`.trae/specs/f38-cui-panguan-system/14_统一底座_验证与红队.md`；`.trae/specs/f38-cui-panguan-system/04_测试与红队.md`；`test_reports/f38/fixtures5_20261112/GROUP_LEDGER.md`；`modules/模块14_崔判官系统/evidence/oracle`
- 现在可执行：**否** —— 测试可信度与解除路径属人类裁。
- 停手条件：未接线前不得把 UNDECIDABLE 写成红/绿；不得直跑 runner 产生闭合证据。
- 选项：
  - **A** 分三阶段：O-1（19 个 A 核心 oracle）→ O-2（红队 29）→ O-3（B live）；每阶段红先证 + 自检 + 证据；未接线继续 `UNDECIDABLE` → 后果：解除 UNDECIDABLE 的唯一诚实路径。
  - **B** 继续只跑 builtin → 后果：零成本；V1.1 取不到执行级证据。
  - **C** 人工点选替代 → 后果：违反「行为系统必须提示词注入」红线。

## F38-D13 · Track A/B 术语
- 现状：Track A/B = 历史术语；活性实施 = `cui.core` + 双适配（`ledger/s_d1_package` 已校正）。
- 证据：`.trae/specs/f38-cui-panguan-system/ledger/s_d1_package.md`；`.trae/specs/f38-cui-panguan-system/spec.md`；`.trae/specs/f38-cui-panguan-system/note.md`
- 现在可执行：**否** —— 文档一致性与实现范围需人类确认。
- 停手条件：不得保留双轨活性表述造成两套语义。
- 选项：
  - **A** 冻结为历史；活性只写 `cui.core` + 双适配 → 后果：单套语义。
  - **B** 保留双轨活性表述 → 后果：两套语义、重复实现。
  - **C** 删除历史段 → 后果：切断证据链。

## F38-D14 · V1.1 证据等级（CP5）
- 现状：CP5 未闭合；只有 fixtures/probes 静态写，产品码未开。
- 证据：`.trae/specs/f38-cui-panguan-system/checklist.md`；`.trae/specs/f38-cui-panguan-system/15_GN004_READINESS.md`；`.trae/specs/f38-cui-panguan-system/04_测试与红队.md`
- 现在可执行：**否** —— 防「剧本齐备=产品通过」假闭合属人类裁。
- 停手条件：文档齐备不得写成产品通过。
- 选项：
  - **A** 只认执行级证据（module14/evidence + oracle result + 自检 + 红先证）；文档齐备只能判「就绪」 → 后果：防假闭合。
  - **B** 文档齐备 + GN-004 无 HARD 即签 → 后果：快；重演「剧本齐备=产品通过」。
  - **C** A 口径证据替代 CP5 → 后果：确定性闭环冒充全量。

## F38-D15 · 模块14 / 相邻面边界
- 现状：写面规划 = 仅 `modules/模块14_崔判官系统/**`；f28/模块8/U6 只读接口。
- 证据：`.trae/specs/f38-cui-panguan-system/_contract.md`；`.trae/specs/f38-cui-panguan-system/topology.md`；`.trae/specs/f38-cui-panguan-system/spec.md`
- 现在可执行：**否** —— 写面越界风险属架构边界裁决。
- 停手条件：任何直写 f28/模块8/U6 的动作 → 立即停手。
- 选项：
  - **A** 产品码/测试/证据只落 `modules/模块14_崔判官系统/**`；f28/模块8/U6 只读接口；新增公共契约走 s0601 → 后果：边界清晰。
  - **B** 允许 f38 直写 f28/模块8/U6 → 后果：越界。
  - **C** 把 CUI 拆回 cherry 主进程 → 后果：违反模块归属裁决。

---

## F39（5 项 / 15 选项）

## F39-D1 · V3 聚合/guard 落地前置包
- 现状：WP5 未实现（一次仲裁 = 一条聚合 record）；T3-5/C-f34-3 四覆盖重算未做；WP5 **BLOCKED**。
- 证据：`.trae/specs/f39-unified-termination/spec.md`；`.trae/specs/f39-unified-termination/ledger/s_d3_package.md`；`.trae/specs/f39-unified-termination/note.md`
- 现在可执行：**否** —— [V] 双闸门；涉 f34 既有证据口径重算。
- 停手条件：f34 owner ack / JOINT-F34 未取得前不得写 f34 交错段。
- 选项：
  - **A** 批准 V3 前置包（确认 G1 已定，不再问 G1/G2；要求 f34 owner ack + JOINT-F34 + T3-5 四覆盖重算 + root guard/human 统一记录） → 后果：解锁 WP5；须接受 C-f34-3 记「未达成」而非旧绿证。
  - **B** 先只批「f34 ack + 四覆盖重算」，暂不批 root 统一记录 → 后果：范围小；root 记录延后。
  - **C** 暂缓 WP5（维持 guard 逐层 N 条 record 现状） → 后果：零风险；f39 单 record 语义不成立。

## F39-D2 · JOINT-F34 联合令牌
- 现状：**授权范围已登记**（`authorization.md` JOINT-F34 行：`buildHumanTerminalRecord:5614-5657` / `buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` cause 分支 + `abortK?: KTarget`），但 **f34 owner + 人类签字未取得 = 未签发**；不是只读。
- 证据：`.trae/specs/f39-unified-termination/ledger/authorization.md`；`.trae/specs/f39-unified-termination/spec.md`；`.trae/specs/f39-unified-termination/tasks.md`
- 现在可执行：**否** —— 跨支线写权 + 人类联合授权。
- 停手条件：未签发前写 f34 区段 → 立即停手。
- 选项：
  - **A** 签发（f34 owner + 人类），范围严格限定上述逐段列名 → 后果：解锁 WP5/WP8-R；跨支线写权扩大，须逐段列名。
  - **B** 仅允许 f39 只读 f34 段，不改 f34 cause 分支 → 后果：风险最低；f39 无法统一 guard/human 归因。
  - **C** 暂不签，WP5 保持 BLOCKED → 后果：零风险；f39 收口延后。

## F39-D3 · V5 UI 冻结面变更
- 现状：f39 单按钮 / 去 node-subtree 二选一未实施；f27 F3 / V10.3 冻结 UI 未取得 owner ack。
- 证据：`.trae/specs/f39-unified-termination/spec.md`；`.trae/specs/f39-unified-termination/ledger/authorization.md`；`.trae/specs/f39-unified-termination/checklist.md`
- 现在可执行：**否** —— 冻结 UI 变更不可逆，需 f27 owner ack。
- 停手条件：f27 ERRATA 未落时不得改冻结 UI。
- 选项：
  - **A** 批准 f39 单按钮 + 去 node/subtree 二选一；要求 f27 owner 在 V5 前 append/ERRATA（f27 F3 / V10.3） → 后果：产品一致（一次终止 = 一条 record）；需 f27 四锚同步。
  - **B** 保持 f27 现有 node/subtree 二选一 → 后果：零变更；与 f39 单按钮语义冲突。
  - **C** 推迟到 f27 owner 完成后另裁 → 后果：不阻塞其他面；WP4/WP9 延后。

## F39-D4 · V4 人类终验
- 现状：双通道未全绿；GN-004/人类 [V] 未取得；残余 W1-12/13/16..25。
- 证据：`.trae/specs/f39-unified-termination/checklist.md`；`.trae/specs/f39-unified-termination/note.md`；`.trae/specs/f39-unified-termination/ledger/w1_closure_ledger.md`
- 现在可执行：**否** —— 终验裁决机器不可替代；前置未齐。
- 停手条件：残余 W1 项未闭合时不得批准无条件终验。
- 选项：
  - **A** 批准（体验/价值通过） → 后果：可进 CP6 收口；残余 W1 项须先闭合。
  - **B** 有条件批准：列明「双通道全绿 + GN-004 T3 + G2 + 残余 W1 项」为条件 → 后果：诚实收口；条件须可机判。
  - **C** 不批准 → 后果：零风险；f39 长期未闭合。

## F39-D5 · f34 `N6`/`N13` 与 `C-f34-3` 双态
- 现状：`N6`/`N13` 维持待裁、不退役；`C-f34-3` 双态（f34 §23.2 授权闭合 / f39 重算未达成），ERRATA 未落。
- 证据：`.trae/specs/f39-unified-termination/spec.md`；`.trae/specs/f39-unified-termination/topology.md`；`.trae/specs/f39-unified-termination/ledger/authorization.md`
- 现在可执行：**否** —— f34 证据语义变更不得静默退役。
- 停手条件：ERRATA 落盘前不得引用 C-f34-3 为绿证。
- 选项：
  - **A** 维持 `N6`/`N13` 待裁、不退役；`C-f34-3` 记「未达成」，ERRATA 前不得引用为绿证 → 后果：与现锚点一致；f34 收口长期留缺口。
  - **B** 退役 `N6`/`N13`，统一由 f39 处置 → 后果：简化；静默退役旧证据语义，违反现纪律。
  - **C** 转 W1-β 联合收口一次裁 → 后果：减少反复；延后。

---

## URSL（4 项 / 12 选项）

## URSL-D1 · V-URSL-2（public `sa` description PATCH）
- 现状：**V-URSL-1 已批准（2026-11-04）、V-URSL-3 已裁 C 混合（2026-11-05）、H-1~H-6 已采用**，不重开；**V-URSL-2 未批**；public 未改。
- 证据：`.trae/specs/ursl-undo-semantics/spec.md`；`.trae/specs/ursl-undo-semantics/ledger/s_d2b_w0_brief.md`；`.trae/documents/20261108_模块0_URSL_f38契约缺口_s0601_patch.md`
- 现在可执行：**否** —— `public/**` 契约变更属受保护 / 不可逆路径。
- 停手条件：任何直接编辑 `public/**` 的动作 → 立即停手（须 Geass + 人类 + s0601）。
- 选项：
  - **A** 批准 PATCH，走 s0601（Geass 落盘 + CHANGELOG + 消费者审计） → 后果：契约与实现一致；public 变更流程成本。
  - **B** 暂不 PATCH，保持 public 现状，在 F38 `_contract` 内登记差异 → 后果：零 public 变更；双源语义漂移风险。
  - **C** 合并到下一次 public 批量（与其他契约一起） → 后果：减少批次；URSL 契约一致性长期挂账。

## URSL-D2 · C-01～C-03 状态归一确认
- 现状：S-D2b 已静态归一（append-only 较新记录优先、历史不重写）；**仍需人类/主线程确认该规则**。
- 证据：`.trae/specs/ursl-undo-semantics/note.md`；`.trae/specs/ursl-undo-semantics/ledger/s_d2b_w0_brief.md`；`.trae/specs/ursl-undo-semantics/checklist.md`
- 现在可执行：**否** —— 归一规则改变「已批/待裁」判定口径，属结论认定。
- 停手条件：未确认前四锚顶部与 append-only 台账并存，不得据此判全局状态。
- 选项：
  - **A** 认可「append-only 较新记录优先、历史不重写」；G2 时 append 同步四锚 + `current-note` → 后果：消除长期 `当前不可判定`；依赖「较新记录」判定，须写清时点。
  - **B** 要求重签（V-URSL-1 / H-1~H-6 / V-URSL-3 全部重新呈裁） → 后果：最严谨；成本高、重复已裁。
  - **C** 暂维持 `当前不可判定`，不改四锚顶部 → 后果：零风险；后续叶无法据此判定全局状态。

## URSL-D3 · P5.3 终验 [V]
- 现状：U2–U12 未闭合；P2c/P5 live 未跑；GN-004 终审未取得。
- 证据：`.trae/specs/ursl-undo-semantics/checklist.md`；`.trae/specs/ursl-undo-semantics/note.md`；`test_reports/ursl/w4_20261108`
- 现在可执行：**否** —— 终验裁决（价值/体验）机器不可替代；前置未齐。
- 停手条件：U2–U12 未全绿时不得无条件批准。
- 选项：
  - **A** 批准（六场景 + 终验包通过） → 后果：可进收口；残余 U2–U12 未闭合不可混同。
  - **B** 有条件批准：条件 = U2–U12 全绿 + 双通道 + GN-004 终审 + G2 → 后果：诚实收口。
  - **C** 不批准 → 后果：零风险；URSL 长期未闭合。

## URSL-D4 · P2c / P5 live 窗口授权
- 现状：P2c/P5 live 未跑；桥 `/undo` `/recovery` 端点缺失（G-U-02）；session 腿未接 F28（G-U-03）。
- 证据：`.trae/specs/ursl-undo-semantics/ledger/w4_ursl_brief.md`；`.trae/specs/ursl-undo-semantics/ledger/s_d2b_w0_brief.md`；`test_reports/ursl/p3_2_dr_20261105`
- 现在可执行：**否** —— live 需真实 dev/会话；须领 offset + 资源门 + F40 + 共享面只读 attach。
- 停手条件：未获本项授权 → 不得起 dev / 开窗口（受「禁止开启 #5」约束）。
- 选项：
  - **A** 批准单窗 live（offset 实例，attach 共享核/桥只读；F40；单案 ≤120s / 整轮 ≤300s） → 后果：取得 live 证据；资源/时窗风险。
  - **B** 只批只读静态复核，不跑 live → 后果：零风险；P2c/P5 live 证据缺失。
  - **C** 不批 → 后果：零风险；终验前置缺。

---

## 附：复算与校验

- 项数：F36=8 / F29=12 / F38=15 / F39=5 / URSL=4 = **44**。
- 选项数：25 + 32 + 45 + 15 + 12 = **129**。
- 每项选项数均在 2–4；证据路径逐条机检（含 glob 展开），结果见 `verify.json`。
- 本表**不含**闭合声明；所有「推荐」类表述均未使用（本表不设推荐位，避免代裁）。
