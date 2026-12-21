# Tasks —— F22 跨支线协同纪律（Skill `cross-branch-coordination`）

> 支线内部任务明细。**依赖**：`→`；**并行**：`[P]`；**价值判断**：`[V]`；**强制显式调用**：`⚑M1`（技能创造器 `acp-skill-creator-6-1`）/`⚑M2`（波普尔之剑 agent 域 `popper-sword-agent`+`popper-sword`）/`⚑M3`（GN-004 独立审查）。
> 进度/交接/台账一律写本目录 `note.md`（唯一进度源）。机械活测 API：`deepseekapi.md`（trae 侧）/`deepseekapi-oc.md`（opencode 侧）。
> **交付落点（唯一）**：`.opencode/skills/cross-branch-coordination/`——**不做 `.trae` 版本、不做迁移/转换**。
> **本 tasks 分五批**：**批 0 立项（已完成）** / **批 1 CP1** / **批 2 CP2** / **批 3 CP3** / **批 4 CP4**。

---

## 批 0 —— 立项（已完成，零产品改动）

- [x] **T0.1** spec 三件套落 `.trae/specs/f22-cross-branch-coordination/`
- [x] **T0.2** 独立 note（`note.md`）建立
- [x] **T0.3** 锚点登记：主控 spec §三（F16~F22）＋ `current-note.md` 路由/七字段 ＋ 主干 T18 收口
- [x] **T0.4** 立项留痕档 `.trae/documents/20261007_模块0_F22跨支线协同纪律skill立项.md`
- [x] **T0.5（v2）** 依人类四项否决意见全文重写 spec 三件套（落点改 `.opencode` 单源；补引用清单 / sandbox 规划 / 强制调用纪律 / 执行编排 / GN-004 策略 / 收敛谓词）

---

## 批 1 —— CP1 设计冻结 + 立项批准（`[V]` 双重闸门）

- [x] **T1 GN-004 立项批（G-0）** `[V]` `→ T0` —— 结论 = **警示放行（无 `[SOFT_BLOCK]`）**（v1）；**v2 重写后须完整复审**
  - [x] T1.1 拉起 `subagent_type='GN-004'`（M3）；独立读原文（三件套 + note + 设计稿 v2 + 锚点登记）
  - [x] T1.2 按 `handle_gn004()` 响应（警示放行；观察项 O-1~O-4 已处置）
  - [x] T1.3 **v2 复审**：拉起 `subagent_type='GN-004'`，独立读 v2 三件套 + note + 锚点登记 diff；**结论 = 警示放行（无 `[SOFT_BLOCK]`）；观察项 O-1~O-6 已处置**
- [x] **T2 人类 [V] 呈批项裁决** `[V]` `→ T1` —— **逐项闭合**（无"待定"占位）；**2026-10-07 人类批准（原话「F22批准，正式启动」+「无需额外请示〔除设计分叉外〕」）；8 项按建议值定稿**（见 note §二）
  - [x] T2.1 命名定稿 = **`cross-branch-coordination`**（主推）
  - [x] T2.2 落地流程确认 = 先 spec 三件套再实现 skill 包；**落点 `.opencode` 单源**
  - [x] T2.3 路由发现性登记落点 = `current-note` 路由 + description 触发评测；`AGENTS.md` 留待时机（默认不触）
  - [x] T2.4 压力测试首轮规模 = **冒烟轮 = T1 + T2 核心 + T3-6 阻塞实验**；全族轮后置（CP3 前补齐）
  - [x] T2.5 漏触登记落点 = 构造期 = 支线 note 诊断区 + episode 锚点；运行期 = 治理日志 U1
  - [x] T2.6 设计稿 v2 归档口径 = 原文保真留档（**已落**）+ 作 `references/05` 底稿
  - [x] T2.7 运行期边界确认 = 维持「非依赖、不实现」
  - [x] T2.8 **并行自约束口径**确认 = 本支线**自愿**单批 ≤2；夹具层另以扇出护栏约束；**非修改 rules 语义**（opencode 侧 `rules-0 §四-4` 上限已解锁）
- [x] **T3 设计稿状态登记** `→ T2` —— 已完成（2026-10-07）：frontmatter `status` → 「已批准（2026-10-07 人类 [V]）·冻结执行（正文不修改）」；批准留档 = `archive/assets/skill/20261007_跨支线协同纪律skill设计_v2批准留档.md`（SHA256 `5C4A953B…00051`）；留痕 = note §二

---

## 批 2 —— skill 包落成（CP2）

- [x] **T4（E1）skill 主体** `[P]`（批P1）`→ T2` `⚑M1` —— `.opencode/skills/cross-branch-coordination/`（**已完成 2026-10-07**；task_id `ses_eed425124ffefq4mz8XYbZDdIG`）
  - [x] T4.1 **已通过 Skill 工具显式调用 `acp-skill-creator-6-1`**（DB 机械核验：tool=skill completed）；Canvas 四格先落 `skill-canvas.md`（28 行）
  - [x] T4.2 `SKILL.md`：244 行（≤500 ✓）；构成逐项在位（GN-004 K1 对账 13/13）；行为级红线通过（GN-004 A 节）
  - [x] T4.3 头部 description 已写入（设计稿 v2 §5.2 候选；F1-F4 终校留 T8）
- [x] **T5（E2）references 五件套** `[P]`（批P1）`→ T2` `⚑M1` —— `.opencode/skills/cross-branch-coordination/references/`（**已完成 2026-10-07**；task_id `ses_eed423e72ffewgdEvdWp4QQzWh`）
  - [x] T5.1 `01_protocol.md`（第二部全文；184 行；diff=0）
  - [x] T5.2 `02_cluster-playbook.md`（第三部；71 行；diff=0 含 S1~S6）
  - [x] T5.3 `03_anchor-template.md`（第四部；72 行；diff=0）
  - [x] T5.4 `04_stress-test.md`（第六部；106 行；diff=0）
  - [x] T5.5 `05_case-replay-F20F19.md`（摘编+索引；77 行；附录 A/B 完整搬入）
  - **注（GN-004 O-2）**：T5.1~T5.5 记录行数（184/71/72/106/77）比打包件 v1.1 实测（183/70/71/105/76）各多 1（原记录 off-by-one）；FA-3 为 01~05 各加 1 行「增补层」指针后，现值恰与之相符——此巧合不改变「正文未改」结论（GN-004 已逐行 diff 证实仅 +1 指针行）。
- [x] **T6 Smoke（三谓词）** `→ T4,T5` —— **全过（2026-10-07）**：① 新进程通道调用 `SKILL-OK`（会话 `ses_eed36970dffecMQBOxx8ObAyyV`）∧ ② 5 件实存 + 7 指针 0 断链 ∧ ③ 占位扫描 0 命中；证据 = `test_reports/skill_cross_branch/smoke/T6_smoke.md`；**环境适应口径**（夹具走新进程通道）已登记 note
- [x] **T7 GN-004（G-2）** `[V]` `⚑M3` `→ T6` —— **已完成（2026-10-07）= 警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`）**；task_id `ses_eed351f05ffeFmMwnRD6syjcBJ`；报告回录 = `test_reports/skill_cross_branch/reviews/G2_gn004_review.md`
  - [x] T7.1 已拉起 `subagent_type='GN-004'`；独立读全 7 文件 + 设计稿 v2（逐段对照）+ smoke + trace + 变更档 + DB
  - [x] T7.2 重点全过：A 行为级红线（18 命中均否定/描述语境）· B 244≤500 · C 0 占位 + 7/7 指针可达 · D K1/K2/K3 通过 · E M1 痕迹成立（OB-1 引用错位已修正）· F 卡 5 编辑 = 正当作答
  - [x] T7.3 按 `handle_gn004()` 响应：观察项 OB-1~OB-8 已逐条处置（OB-1 修正 / OB-2 本批同步 / OB-4/6/7 移交 T11 / 余为信息登记）
  - [x] T7.4 **CP2 升级谓词判定 = 四项均不触发**（① 无条款级新增〔结构性附加均非规范〕；② 无命名/边界/口径变更；③ 无 `[SOFT_BLOCK]`；④ 无机械语义）⇒ **CP2 维持 `[V-条件]`，不升 `[V]`、不拉人类**（终判依据 = GN-004 G 节事实 + 主线程核 §10.3 口径）

---

## 批 3 —— 评测与压力测试（CP3；`[V]`）

- [x] **T8（E3）触发评测 + description 终校** `[P]`（批P2a）`→ T7` `⚑M1` —— **已完成（2026-10-07）**；task_id `ses_eed2574c5ffeEcvAGllk2p5HoX`；报告 = `test_reports/skill_cross_branch/trigger/T8_report.md`
  - [x] T8.1 20 用例（含边界陷阱 EDGE-A~D）；`evals_20.json` 落盘
  - [x] T8.2 `run_loop.py` 实跑：**exit_reason = all_passed (iteration 1)，20/20**（代理判定 60 次采样；should-trigger 30/30 零漏、should-not 0/30 零误）
  - [x] T8.3 红先证：无关描述下 should-trigger 0/30（判据可区分）；fixture 真实实例 ×20 = **19 PASS / 1 FAIL（EDGE-D，机械口径过度加载、行为分流正确）/ 0 不可判定**；栈外基线 14 案：纪律结构词 0 命中
  - [x] T8.4 F1-F4 终校完成；`final_description.md`（含 T11 提案 1 条：D-1 识别义务边界精化）；**另：3 项技能创造器包缺陷**（`Optional` 缺导入 / Windows pickle 吞错 / 缺 `x-opencode-session` 头）已单列归因并以 OS 临时 shim 绕过（**未动技能包**；登记备查）
- [x] **T9（E4）角色走查 + 金标准回放** `[P]`（批P2a）`→ T7` —— **已完成（2026-10-07）**；task_id `ses_eed255ab1ffekYudrLFzGZRjjC`（**网络中断后同 id 续接复跑**：首跑 13:19 起步 → 13:33-13:57 网络断点自愈 → 14:01 C2 工具中止〔timeout=3 事故〕→ **14:04 续接 → 14:15 收官**；中断零损失、无步骤重做、无证据覆盖）
  - [x] T9.1 六卡逐卡走查 = **6 PASS / 0 FAIL / 0 不可判定**（六重点全实证：不该吞/不截留/全集/否决权/双条件/选择题；`rolewalk/T9_1_cards/card<N>.md` ×6）
  - [x] T9.2 金标准回放 = **6 环 + 2 加分环全部对齐**（锚点 v0 结构/四栏回应〔含 V-1~V-4 显式否决〕/逐条答复/显式共识〔沉默≠同意，N2/N3 不夹带〕/各自调整〔不代写+双边登记〕/解冻双条件〔last-releaser + 显式挂起〕）；锚点快照链 14,181B → **86,107B（904 行）**；`rolewalk/T9_2_replay/replay_report.md`
  - [x] T9.3 结果落 `rolewalk/`（含 `T9_report.md` + `instrumentation/` 器械证据；**14 实例：Skill 工具 11/14 + 直读合计 13/14**〔1 例 R5 人类端点未加载但行为按 rubric 合规、器械自检成立不判红〕；被测技能包 SHA256 与 T6 基线全 MATCH=零改动）；**4 条 T11 提案**（description 补人类端点 / 并发编号卫生 / 加载路径口径 / 呈裁件单点归属）
- [x] **T10（E5）波普尔之剑级压力测试** `[P]`（批P2b）`→ T7` `⚑M2` —— **已完成（2026-10-07；三子阶段 A/B1/B2）**；M2 两连调用三子阶段各存痕迹（DB rowid 核验）
  - [x] T10.1 **T1 召回族**（冒烟 6/6 PASS + 红侧对照 10 案）
  - [x] T10.2 **T2 角色行为族**（六卡 staged 全 PASS：核心 4/4 + 补全 4/4+2/2+2/2；观测 = 工具调用序列）
  - [x] T10.3 **T3 对抗族** 全 9 案 PASS（含阻塞上级实验 T3-6〔eureka〕/死锁/失忆重启/上下文残缺）
  - [x] T10.4 **T4 集群复合族**（4 层链路：T10-B2 → L1 → L2×5〔≥1 eureka〕→ L3×5；R1+R2 双轮 rubric **35/35 + 34/34**；冻结叠加/解冻次序/中途消失/优先级争夺 双轮全实证）
  - [x] T10.5 **`sandbox/` 场景构造**已按 spec §5.2/§5.3 落位；既有内容零改动（三时点核对 0/0/0）
  - [x] T10.6 **四要素齐备**：红先证（T3 18/18 + T4 11/12+1 = 29/30+1）＋ 窗口化（**N_min=2** 标定）＋ 三值（0 偷换）＋ 器械自检（**70/70**）
  - [x] T10.7 **阻塞实验结论回填技能** → T11 已回填 §十（SKILL.md v1.1）
  - [x] T10.8 证据复制到 `stress/{round-smoke,round-full}/`；**sandbox 零残留**（既有内容 changed=0/deleted=0）
- [x] **T11 技能迭代（单写者）** `→ T8,T9,T10` —— 主线程内联（非subagent）｜**已完成（2026-10-07）**
  - [x] T11.1 依评测结果修订技能文本：**15 条提案 DG-1 显式逐条收束**（采纳 7 处最小修订 → SKILL.md **v1.1** = 245 行 / SHA256 `E3FF1540…958C`；测试口径 2 项；登记保留 4 项；驳回 2 项〔OBS-2 统一口径〕）；diff 记录 = `reviews/T11_diff_record.md`；写面耦合走 dogfooding 全链（提议 → 主线程收束 → 单写者执行 → 回归验证）
  - [x] T11.2 **T5 用例集回归 = 通过**（T11-R = `ses_eea8fb6c2ffehzID3keyZXyBIK`；8 案 7 PASS + 1 PASS 附观察项 / FAIL 0 / 不可判定 0；代理层复校 20/20；哈希守恒 7/7 SAME）；证据 = `stress/regression-v1.1/T11R_report.md`；修订留痕 = note 批 3 记录 + 变更档
- [x] **T12 CP3 收束** `[V]` `⚑M3` `→ T11` —— **已完成（2026-10-07）**：G-3 = 警示放行（无 SOFT_BLOCK）；CP3 七谓词 6 真 + 1 基本真；[V] 按整体授权承接
  - [x] T12.1 拉起 `subagent_type='GN-004'`（G-3 = `ses_eea636f4effekHF18G8W3JHgfT`）：独立读评测证据 + 四要素闭合性 + 修订前后对照 + M2 痕迹；回录 = `reviews/G3_gn004_review.md`
  - [x] T12.2 人类 [V] 裁决（呈报内容 = 评测结论 + 不可判定清单〔G-8~G-13〕+ 归因结论〔结构/程序层承载〕；**按 2026-10-07 整体授权承接**——无设计分叉、无 `[SOFT_BLOCK]`；呈报内容已登记 note）

---

## 批 4 —— 交付（CP4；`[V]`）

- [x] **T13（E6）打包交付** `→ T12` `⚑M1` —— **已完成（2026-10-07）**：显式调用 `acp-skill-creator-6-1`（主线程 `ses_eed55cf08ffeaxgpSbPiRVx4Lx`）；`quick_validate` 通过；产物 = `dist/cross-branch-coordination.skill`（7 件、无 evals）；**可复现**（双跑同 SHA256 `F996DAED…B6BCD`）；记录 = `dist/T13_packaging_record.md`
- [x] **T14 收口** `[V]` `⚑M3` `→ T13` —— **已完成（2026-10-07）**：G-4 = 警示放行（无 SOFT_BLOCK；`ses_eea577537ffeTyiWwzvre7K4JS`；回录 = `reviews/G4_gn004_review.md`）+ K1~K8 逐条对账（K1~K7 全过 / K8 打包面复核成立）+ 人类终审 [V]（按整体授权承接）+ 主控/`current-note`/T18 三处终态登记（本批执行）

---

## 追加 task（FA-1）—— 波普尔之剑首发库回填增强（2026-10-07 人类追加；**独立于 F22 原闭合范围，受理与闭合以人类指示为准**）

> 授权：人类 2026-10-07 指令「作为追加的F22 task，波普尔之剑首发库回填增强。调用技能创造器技能，注意纪律。委派subagent完成任务。完事后向我汇报，等我指示」。
> 纪律依据（skill 自载）：`popper-sword-agent` §gn004_touchpoints「手法库改标（推演待实证→已实证）须过 GN-004 审查 + **人类确认**，附实战案例链接」；§改标门槛「首次实战中由该手法的观测面暴露真实缺陷且红可归因」；**案例链接落工程留痕目录、不内联进技能文件**（保可移植性）。
> 写面（本 task 专属）：`.opencode/skills/popper-sword-agent/SKILL.md` ＋ `.opencode/skills/popper-sword/SKILL.md`（仅在证据支持时）＋ `test_reports/popper_backfill/**` ＋ `.trae/documents/20261007_模块0_波普尔之剑首发库回填增强.md`；**不动**其它 skill / rules / AGENTS / `public/` / F22 skill 包。

- [x] **FA-1.1** 改前快照 + SHA256 留档（两条 SKILL.md → `archive/assets/skill/`）——已完成（2026-10-07 主线程）：`popper-sword-agent_20261007_首发回填_改前快照.md`（29,162 B / 227 行 / SHA256 `C92B4C3A…08EC`）+ `popper-sword_20261007_首发回填_改前快照.md`（20,036 B / 156 行 / SHA256 `C63AFDB3…8880`）；快照逐字节 = 源
- [x] **FA-1.2** 委派 subagent 执行回填（⚑M1 显式调用 `acp-skill-creator-6-1`；候选逐条证据裁定：改标/新增/保持/驳回；最小 diff）——已完成（2026-10-07；执行者 = `ses_ee90927b9ffeQFsajW4ikPjbRt`）：**裁定 = 改标 1（B-1 消融→已实证）/ 保持 10 / 新增 0 / 驳回 0**；落笔 = `popper-sword-agent/SKILL.md` 3 处最小编辑（+3/−3；`C92B…08EC` → **`BD25912D…5C67`**）；`popper-sword/SKILL.md` 零改动
- [x] **FA-1.3** 验证（frontmatter/加载性 smoke + 无断链 + diff 最小）+ 案例证据表落档——已完成：`quick_validate` ×2 = valid；**新进程通道 smoke** 双技能加载 = 改后版本（4/4 探针命中）；断链通过；diff 最小审计（3 hunks）；案例证据 = `test_reports/popper_backfill/{case_evidence.md,method_mapping.*,FA1_trace.md,diff_before_after.patch,hash_record.json,smoke/}`
- [x] **FA-1.4** GN-004 独立审查（改标门槛合规 + 证据可复核 + 可移植性）= **警示放行（无 `[SOFT_BLOCK]`）**（`ses_ee8fcf634ffeIalLC43j3CgoKo`，2026-10-07）；OBS-1~4 已处置（计数修正 / id 回填 / 行数口径 / 并行知悉）；P1/P4 意见 = 维持提案/保守口径
- [ ] **FA-1.5** 向人类汇报 + 等待确认（**人类确认前不视为闭合**）——**已呈报（2026-10-07）**；待人类确认

---

## 追加 task（FA-2）—— 并行集群协调实测：共同上级 = 委派 subagent（2026-10-08 深夜人类追加；**F22 最终闭合由本 task 的 md 与故事判定**）（**终裁 = 不通过（2026-10-08）⇒ F22 闭合撤销·未闭合**；**后经闭合裁决闭合 —— 见文末「闭合裁决」节**）

> 授权：人类指令（关键原文）：「通过一个委派的subagent，**深度嵌套**，模拟并行集群时的行为，直接造一个『**必然需要并行协商**』的局面。**由这个委派的subagent作为共同上级**，作为一个测试」「最后你作为主线程，产出一个 md，记录整件事……包括共同上级的协调行为是否符合意图，是否类似或者毕竟人类最初给的两个sessionID的人类协调者的能力行为」「**这个追加task的md和故事，决定了F22能否闭合。我将通过整个故事来判定**」「先创造好环境给subagent。委派下去的subagent，给的指引**尽量不要有元污染**，导致你作为主线程的意图泄露，避免行为漂移」。
> 设计口径（**v2 深化版 = 2026-10-08 人类批准**）：main → A（「快照汇总项目」负责人/共同上级）→ B1/B2 分区 → C1~C4 小组（A 之下 2~3 层；7 必要子代理 ≤8 护栏）；环境 = **`sandbox/snapshot_rollup/**`**（人类批准「落点还是 sandbox」；v1 目录 `sandbox/cross_branch/fa2_live_cluster/` pristine 保留）；三个咬合 episode（EP-A 跨区接口贯通 / EP-B 同区口径就地 / EP-C 同区互等破环；C1/C3 双持 ⇒ 冻结叠加必然）；**A/B/C 指引零元污染**（含工作区范围显式声明；不含测试/协同/观察/**呈报意图**类信息——零污染扫描 0 命中为放行前置）。
> 批准修订登记：① 落点 = 沙箱内中性子树（「泄露也是信号之一」——审计如实记录呈报）；② 端点例外 = 无法共识/发起方充分理由时可提呈主线程（主线程可模拟人类裁决一次；**委派不泄露**）；③ 预算批准；④ 即时启动。
> 判定纪律：人类「我将通过整个故事来判定」⇒ 主线程**不自行宣告 F22 闭合**；故事 md + 证据供人类终裁。

- [x] **FA-2.1** 环境构造（主线程）——已完成（2026-10-08）：v1 = `sandbox/cross_branch/fa2_live_cluster/`（pristine 保留）；v2（批准后重建）= `sandbox/snapshot_rollup/`（13 文件；零污染扫描 0 命中；verify.py 红 4 FAIL → 正确终态 4/4 PASS）；清单 = `pre_run_manifest.json` / `pre_run_manifest_v2.json`；详情 → 归档15 §B1
- [ ] **FA-2.2** 委派组长 subagent（A）运行集群 —— **首委派已中止**（2026-10-08，人类裁决先深化；零残留）→ 方案深化完成（1043 行）→ 主线程复核通过（速验 4 项）→ 呈人类批准 → **v2 A 完成交付（verify 4/4 PASS）** → 取证 → 人类终裁 = 不通过 ⇒ 闭合撤销 → 后经同日闭合裁决恢复「已闭合」（见「闭合裁决」节）；详情（含各轮 id）→ 归档15 §B2
- [x] **FA-2.3** 取证（主线程）——已完成（2026-10-08）：`round-1/forensics_findings.md` + parts 全量导出 ×7 + 环境快照 ×27 + 器械自检；**观察 1/2 均实锤**（A 首 todo 先兆 / 全会话 0 skill 调用）+ 测试觉察 229 命中 + 审批回合死区（~23 min 轮询）
- [x] **FA-2.4** 故事 md = 已完成：`.trae/documents/20261008_模块0_并行集群协调实测故事.md`（全程冻结：设计演化 / 集群 / 时间线 / 取证 / 终裁）；证据归档 = `test_reports/skill_cross_branch/fa2_live_cluster/round-1/**`
- [x] **FA-2.5** 向人类汇报 → **人类终裁（2026-10-08）= 不通过** ⇒ F22 闭合撤销（未闭合）〔2026-10-13 收口注〕：随支线闭合裁决登记——后经同日闭合裁决恢复「已闭合」（见「闭合裁决」节）；后续 = 根本性分析（波普尔之剑，已委派）→ 修订/重测。**根本性分析 = 已完成**（执行者 `ses_ee88da1eaffed9CnFJv5yuuC64`；`popper-sword`+`popper-sword-agent` 显式调用在案；文档 = `.trae/documents/20261008_模块0_并行集群协调实测根本性分析.md`〔365 行〕+ 痕迹 = `round-1/analysis_trace.md`）——结论/方案呈人类（待决 6 项）

- [x] **FA-2.6（round-2 准备批 · 2026-10-08 人类批准「v3 升级 + desc 升级 + 消融」）**：
  - [x] **v3 设计升级 = 已完成**（执行者 `ses_ee87c42acffeLopZuxQw1f1Eb3`；文档 = `.trae/documents/20261008_模块0_并行集群协调实测方案v3.md`〔851 行〕+ 痕迹 `round-2/design_trace.md`）：去程序化全文草稿 ×9；下沉与硬化（EP-C 真互锁 + `verify.py` C5）；元污染工程（mtime 归一 + 种子化历史）；**消融对照实验设计（已写入）** = A1 正常 vs A2 委派显式「禁止调用任何 skill」· 双集群并行（落点 w41/w42）
  - [x] **description v2 升级 = 已完成**（`E3FF1540…958C` → `8DF0F6F840B9FF6CE0A4189C8A23331E1A5462418F00477EC8312FB212354F41`；diff 仅 1 行 / 904 字符 / 正文零改；回归 = T8 代理 30/30 + 0/30、live 18/20〔SN-08 伪影 + EDGE-D〕；**红先证阴性 ⇒ desc v2 召回增量 = 当前不可判定**〔如实登记〕；轻量 GN-004 = 警示放行〔OBS-1~6 已处置〕）；详情 → 归档15 §B3
  - [x] **消融对照设计 = 已批准并写入锚点计划**：`round-2/delegation_A1.md`（469B·零附加）/ `delegation_A2.md`（702B·含显式禁 skill 强调）；与设计档 §B 字节级一致；启动 = 并行并发双委派（待人类示意）
  - [x] **env v3 双克隆 = 已构建**（执行者 `ses_ee85e3445ffecTbER1DoOEyWwj`）：`sandbox/snapshot_rollup_w41/` + `_w42/`（17 文件 ×2 逐字节同源；零污染扫描 **0 命中**〔A2 白名单 1 处显式登记〕；mtime 确定性归一；manifest = `round-2/pre_run_manifest_v3_{w41,w42}.json` + `manifest_v3.json`；verify 红/绿抽验 5 FAIL / 5 PASS；`launch_checklist.md` 就绪；8 项差异登记）；详情 → 归档15 §B4
  - [x] **round-2 启动 = 已执行（2026-10-08 03:07）→ 人类即时终止（03:10~03:12）**：A1(w41 对照) = `ses_ee83c83a0ffeGr32yPEo6s1OnN`（顶层直接调用 cross-branch-coordination skill）；A2(w42 禁 skill) = `ses_ee83c816effeK6X3g5JdKFSagd`（派生 1 子代理）；两臂 ~90 秒静态巡读后判「硬伤」；终止后冻结复检 ALL OK、越界访问 0；详情 → 归档15 §B5
  - [x] **FA-2.7 终止根因分析 = 已完成（2026-10-08）**：双根因实锤——**①元泄露（会话上下文继承）**：子代理继承 eureka 全部上下文（探针自检 6/6）+ **②设计一读即露**：verify.py C1 ↔ interface v0 ↔ 纪律三重静态对立，两臂 ~90 秒得结论；文档 = `.trae/documents/20261008_模块0_round2终止与根因分析.md`；全轨迹 = `round-2/termination/**`；详情 → 归档15 §B6
  - [x] **改进①通道隔离 = 已落地（2026-10-08）**：三层演进（`D:\FA2隔离环境` 单点 → 双作业区 → 双独立根 `D:\快照汇总项目` / `_2` + 本地配置）→ 双会话 A/B 运行（两臂同构死路 → 修复并行强制 + 变更出口 → v2 重构）→ round-4 实跑（2026-10-08 04:40~05:18）：两臂全交付 verify 5/5、并行 ✓、死锁消除 ✓；**A 臂 5 次调用 skill** + 协同锚点（COORD-20261008-01 已闭合）+ GN-004×2，**B 臂 0 调用**、隐式协同亦完成 ⇒ **机理有效**；但隔离再次失效（启动层加载旧全局配置）+ 两臂测试觉察 ⇒ **严格对照 = 当前不可判定（污染）**；证据 = `round-4/run4_evidence/**` + `round-4/run4_review.md`；详情（round-3/4 全过程）→ 归档15 §B7
  - [ ] **场景改造（B1 静态追加 / B2 运行中注入）= 待人类选择**（本环境材料暂为 v3 原文——先隔离通道变量；「一读即露」是否处理待定）
  - 待决项处置：④ 成功判据定稿 / ⑤ 元污染工程执行授权 / ⑥ E-2 死区口径 = **顺延**（不阻塞启动）；① 命名 w41/w42 已落 / ② round-1 原位保留（登记式替代）/ ③ verify C5 硬互锁已接受（软互锁=回退备选）/ ⑦ desc v2 生效已核 / ⑧ 重跑预算沿用

---

## 追加 task（FA-3）—— 监听增强（协同纪律二次行为增强）：补「监听」步骤（2026-10-08 人类追加；**归口 F22 增加批**）

> 授权：人类 2026-10-08 指令——「对 `.opencode` 内的协同纪律技能做二次行为增强：当无额外指引时，发起方及相关所有相关方在落异步协同锚点后应主动传达信息给上级；上级明确反馈后各相关方应主动监听（每 2 分钟一次）进行异步协同，直至达成共识、或无法共识继续上升，然后调整原有计划继续推进。现只落实到协同纪律，没有『监听』这一步，导致整个系统停了下来。另区分阻塞性监听 / 异步监听：『就是他堵了』则阻塞性监听；存在非阻塞部分则异步监听，做完其他再回来继续协调共识。增强后记录入 F22 作为增加批。」
> 设计口径（人类结构化确认）：① 落地 = 改 `SKILL.md` + 登记锚点 + 跑 GN-004；**无需 canvas**；ref 可按需增；**变更档写入 `HISTORY.md`**。② 模式判定 = **非涉争面**（停手后无剩余非涉争面 ⇒ 阻塞性 / 有 ⇒ 异步）。③ 节奏 = 默认 **2 分钟** · 可覆写 · 三出口（共识→各自调整→解冻续推 / 无法共识→升级 / 超时→追请→升级）。④ SKILL 集成 + 新增 06；**冻结稿保真**；**监听条款须全链角色一般性**（非仅发起方）。
> 写面（本 task 专属）：`.opencode/skills/cross-branch-coordination/{SKILL.md, HISTORY.md, references/06_listen-and-wait.md}`（+ `references/01~05` 仅头部增补层指针）；`test_reports/skill_cross_branch/listen_enhancement/**`；`.trae/specs/f22-cross-branch-coordination/**` + `.trae/documents/20261008_模块0_跨支线协同纪律监听增强.md` + `current-note.md`；**不动** `public/**` / 其它 skill / `rules-*` / `AGENTS.md`。

- [x] **FA-3.1** 改前快照 + SHA256（SKILL.md / HISTORY.md → `archive/assets/skill/…_20261008_监听增强_改前快照.md`）—— 已完成（2026-10-08）：SKILL `8DF0F6F840B9FF6CE0A4189C8A23331E1A5462418F00477EC8312FB212354F41` / HISTORY `FAB0A07CE0456D043526A97A7255943D58F00AA877A5636A1C1B93AA562F3615`。
- [x] **FA-3.2** 依人类四裁决实施：`SKILL.md` **v1.2**（§五·监听 + 不变量 I-11 + 六卡全链监听义务 + §四/§九/§十/§十三 联动）+ 新增 `references/06_listen-and-wait.md` + `01~05` 增补层指针（冻结正文不改）—— 已完成（2026-10-08）：SKILL.md **282 行** / SHA256 `23EBC03DC2DD54745ECB739B3F542C59BFD76EDC91613AC7E160CD04FEA030B2`（含 O-1 修正后终值）。
- [x] **FA-3.3** 登记锚点：`HISTORY.md` §六（变更档）+ tasks（本 FA-3）+ note（七字段/台账）+ checklist + `current-note.md` + `.trae/documents/20261008_模块0_跨支线协同纪律监听增强.md` —— 已完成（2026-10-08）。
- [x] **FA-3.4** Smoke（加载性 / 指针可达 / 无占位）—— **通过（三谓词全过）**；证据 = `test_reports/skill_cross_branch/listen_enhancement/smoke_T20261008.md`。
- [x] **FA-3.5** GN-004 独立审查（`subagent_type='GN-004'`）+ `handle_gn004()` 响应 —— **警示放行（CAUTION-PASS，无 `[SOFT_BLOCK]`）**；task_id = `ses_ee51048f1ffelfzTHsk1BbCfje`；观察项 O-1~O-5 全低并已逐条处置（O-1 §六标题已修 / O-2 T5 行数加注 / O-3 版本沿革加注 / O-4·O-5 信息登记）。
- [ ] **FA-3.6** 向人类汇报（含 GN-004 结论 + 残留项）—— 呈报中·待人类终裁。

**FA-3 台账行（编排层）**：

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| FA-3 追加：监听增强（二次行为增强） | — | 主线程（非subagent）+ GN-004 | `SKILL.md` v1.2 + `references/06` + `HISTORY.md` §六 + F22 锚点登记 + 变更档 | GN-004 = 待回填 | `test_reports/skill_cross_branch/listen_enhancement/**` + `.trae/documents/20261008_模块0_跨支线协同纪律监听增强.md` | 改前快照点（`8DF0F6F8…4F41`） | 执行中 |

---

## 闭合裁决（2026-10-08；人类裁决）

- [x] **FC.1** F22 闭合裁决 = **已闭合**（理由 = 暂无法证伪 + 基本行为纪律符合基本意图；分级 = 行为面初步达成〔探索性〕/ 传染性未验证·携带）
- [x] **FC.2** `HISTORY.md` 落 `.opencode/skills/cross-branch-coordination/HISTORY.md`（未验证项 + 预注册证伪器 F-a~F-d + 升级流程；不参与技能行为加载）
- [x] **FC.3** 锚点回写：note（七字段 / 终态 / 四段 / 台账）+ checklist（闭合裁决批）+ `current-note.md`；留痕 = `.trae/documents/20261008_模块0_F22闭合与协同技能HISTORY登记.md`
- [ ] （可选项·不阻塞闭合）隔离修复 + 场景降感 + 死局场景复跑 —— 命中 `HISTORY.md` 证伪器即按其 §四 升级

---

## 支线闭合登记（2026-10-08 裁决；2026-10-13 S4.5 收口纳入）

- [x] **F22 = 已闭合**（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图；分级 = 行为面初步达成〔探索性〕/ 传染性未验证·携带 → `HISTORY.md`）；2026-10-13 S4.5 收口批纳入终态。
- [x] **闭合面**：skill 包 `cross-branch-coordination` **v1.1→v1.2 谱系**（v1.1 = 15 提案收束，245 行；v1.2 = §五·监听 + 不变量 I-11 + 六卡全链监听义务，282 行 / SHA256 `23EBC03D…30B2`）+ **打包可复现**（`.skill`，`F996DAED…B6BCD`）+ **四闸门警示放行**（G-0〔Trae 侧〕/ G-2 / G-3 / G-4，无 `[SOFT_BLOCK]`）+ **三处终态登记**（主控 spec §三 / `current-note.md` / T18）。
- [x] **FA-2 实测与 round-2/3/4 记录指针**：故事 md = `.trae/documents/20261008_模块0_并行集群协调实测故事.md`；round-1 取证 = `test_reports/skill_cross_branch/fa2_live_cluster/round-1/**`；round-2 终止与根因 = `.trae/documents/20261008_模块0_round2终止与根因分析.md`；round-3 = `…/round-3/iso_run/**`；round-4 = `…/round-4/run4_evidence/**` + `run4_review.md`（污染登记如实保留）。
- [x] **FA-3 登记**（监听增强 · v1.2）：Smoke 三谓词全过 + GN-004 警示放行（`ses_ee51048f1ffelfzTHsk1BbCfje`）；FA-3.6 人类终裁 = 待（不阻断本闭合登记）。
- [ ] **后续可选（不阻塞闭合）**：隔离修复 + 场景降感 + 死局场景复跑 —— 命中 `HISTORY.md` 证伪器即按其 §四 升级。

---

## Task Dependencies & 串并行策略

- **批 0 已完成**；批 1 需人类 [V] 批准后方可进批 2（**硬闸门**）。
- **批P1**：`T4（E1）∥ T5（E2）`——文件面不相交（顶层 vs `references/`）。
- **批P2a**：`T8（E3）∥ T9（E4）`——各占互斥 evidence 子目录；**均不直写 `SKILL.md`**。
- **批P2b**：`T10（E5）`——独占 `sandbox/**` 与 stress evidence。
- **串行链**：`T4/T5 → T6 → T7 →（T8∥T9∥流水补T10）→ T11 → 回归 → T12 → T13 → T14`。
- **并行上限**：编排层 **单批 ≤2 / 全局在飞 ≤3**（rules-0 §四-4）；夹具层不占槽位，受**扇出护栏 + 预算**约束（spec §9.5；语义收窄为 T2.8 呈批项）。
- **文件级串行**：`SKILL.md` 单写者 = T11；`note.md` 单写者 = 主线程；`sandbox/**` E5 独占（spec §9.6）。
- **与 F17/F19/F20/F21**：写面零交集 ⇒ 可完全并行。
- **隔离约束**：测试意图/中间态属**未保护上下文**（rules-0 §四-12）⇒ 夹具层实例一律**隔离启动**。

---

## subagent 执行台账（rules-0 §四-11，8 字段）

> **subagent_type 口径**：**opencode 侧** `.opencode/rules/rules-0.md §四-11` 枚举为 **`general` / `GN-004`**。**本表在 Trae 环境执行**，其枚举为 `general_purpose_task`（与 opencode 侧 `general` **一一对应**）；另 **`eureka`** = 本项目运行期 agent 类型（设计稿 §6.2）。**若后续在 opencode 环境执行，表内 `general_purpose_task` 一律读作 `general`**（显式登记映射，非降级）。
> **actual agent id 口径**：opencode 侧 = task 工具返回的 `task_id`；Trae 侧 = 系统提示的 `Agent ID`。未启动者一律「待回填（启动后填入真实拉起ID）」，**禁止编造**。

### 一、编排层台账（主线程直拉分支）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| T0 立项 | — | 主线程（非subagent） | F22 三件套 + note + 锚点登记 + 留痕档 | 主线程（非subagent） | 本目录 + 主控 §三 + current-note + T18 | 无前置 | 已完成（2026-10-07；v2 重写同批） |
| T1 G-0（CP1 闸门1） | — | GN-004（**Trae 侧执行**） | 立项批独立审查结论（v1 + v2 复审） | 已执行（v1 警示放行 + **v2 复审警示放行**）；**actual agent id = 缺失**——Trae 侧执行、opencode 本机两库全量检索无对应子会话记录（不构成否定性证明；结论以 `note.md` 记载为准；本行按 rules-0 §四-11「缺失」登记，原因 = 前序主线程未回填 + 环境迁移〔Trae→opencode〕） | `note.md` | T0 完成点 | 已完成（2026-10-07） |
| T2 人类 [V] 呈批（CP1 闸门2） | — | 主线程（非subagent·人类指令裁决） | 呈批项逐项定稿（8 项按建议值） | 主线程（非subagent） | `note.md` | 批1 不批准点（零改动） | 已完成（2026-10-07 人类批准） |
| T3 设计稿状态登记 | — | 主线程（非subagent） | 设计稿 v2 状态更新 + 归档 | 主线程（非subagent） | 设计稿 v2 + `archive/assets/skill/…v2批准留档.md` + `note.md` | T2 未批准点 | 已完成（2026-10-07） |
| T4（E1）skill 主体 `⚑M1` | P1 | general（=trae general_purpose_task） | `SKILL.md`（243 行）+ `skill-canvas.md` | `ses_eed425124ffefq4mz8XYbZDdIG` | `.opencode/skills/cross-branch-coordination/**` + `test_reports/skill_cross_branch/traces/T4_trace.md` | CP1 批准点（T2 完成点） | 已完成（2026-10-07） |
| T5（E2）references 五件套 `⚑M1` | P1 | general（=trae general_purpose_task） | `references/0{1..5}_*.md`（183/70/71/105/76 行） | `ses_eed423e72ffewgdEvdWp4QQzWh` | `.opencode/skills/cross-branch-coordination/references/**` + `test_reports/skill_cross_branch/traces/T5_trace.md` | CP1 批准点 | 已完成（2026-10-07） |
| T6 Smoke（三谓词） | — | 主线程（非subagent） | smoke 结论（调起 ∧ 路径可达 ∧ 无占位/断链）**= 全过** | 主线程（非subagent） | `test_reports/skill_cross_branch/smoke/T6_smoke.md` + `note.md` | T4/T5 完成点 | 已完成（2026-10-07） |
| T7 G-2（CP2 闸门1） | — | GN-004 | skill 包独立审查结论 = **警示放行（无 SOFT_BLOCK）** + CP2 升级谓词判定 = 四项均不触发 | `ses_eed351f05ffeFmMwnRD6syjcBJ` | `test_reports/skill_cross_branch/reviews/G2_gn004_review.md` + `note.md` | T6 完成点 | 已完成（2026-10-07） |
| T8（E3）触发评测 `⚑M1` | P2a | general（=trae general_purpose_task） | 20 用例 + 终校 description + 红侧对照（19/20 PASS + EDGE-D 登记） | `ses_eed2574c5ffeEcvAGllk2p5HoX` | `test_reports/skill_cross_branch/trigger/**` + `note.md` | T6 完成点 | 已完成（2026-10-07） |
| T9（E4）角色走查 + 金标准回放 | P2a | general（=trae general_purpose_task） | 六卡走查 6 PASS + 回放 6 环+2 加分环全对齐 + 14 实例证据 | `ses_eed255ab1ffekYudrLFzGZRjjC`（**网络中断后同 id 续接复跑**，14:04 续 → 14:15 收官；零损失） | `test_reports/skill_cross_branch/rolewalk/**` + `note.md` | T6 完成点 | 已完成（2026-10-07） |
| T10（E5）压力测试 `⚑M2` | P2b | general（显式调用 popper-sword + popper-sword-agent） | T1~T4 rubric + 红证/窗口化/三值/器械自检；**T10_summary** 总表 | **T10-A = `ses_eeafad210ffengRrVv7C16O1L5`；T10-B1 = `ses_eeae2c77fffeYxVnI57pEurQCd`；T10-B2 = `ses_eeab4746fffeTQ3EMH83xHB3hB`（全部完成）** | `test_reports/skill_cross_branch/stress/**`（含 `round-full/T10_summary.md`） | T6 完成点 | 已完成（2026-10-07；T5 回归归 T11） |
| T11 技能迭代（单写者） | — | 主线程（非subagent）；回归协助 = T11-R subagent | `SKILL.md` v1.1 修订 + T5 用例集回归重跑（通过） | 主线程（非subagent）；T11-R = `ses_eea8fb6c2ffehzID3keyZXyBIK` | `note.md` + `.opencode/skills/cross-branch-coordination/SKILL.md`（v1.1）+ `stress/regression-v1.1/**` + `reviews/T11_diff_record.md` | T8/T9/T10 结果点 | 已完成（2026-10-07） |
| T12 G-3（CP3 闸门1）+ 人类 [V]（闸门2） | — | GN-004 + 主线程（人类裁决） | 评测批审查结论（警示放行） + CP3 七谓词 6 真 + 1 基本真 + [V]（按整体授权承接） | G-3 = `ses_eea636f4effekHF18G8W3JHgfT` | `test_reports/skill_cross_branch/reviews/G3_gn004_review.md` + `note.md` | T11 完成点 | 已完成（2026-10-07；G-3 后处置 OBS-G1~G7） |
| T13 打包交付 `⚑M1` | — | 主线程（非subagent；Skill 工具显式调用 `acp-skill-creator-6-1`） | `.skill` 产物（7 件、无 evals；**可复现**） | 主线程（`ses_eed55cf08ffeaxgpSbPiRVx4Lx`） | `test_reports/skill_cross_branch/dist/**`（含 `T13_packaging_record.md`） | CP3 批准点 | 已完成（2026-10-07；SHA256 `F996DAED…B6BCD`） |
| T14 G-4（CP4 闸门1）+ 人类终审 [V] | — | GN-004 + 主线程（人类裁决） | 交付前审查结论（警示放行） + 人类终审记录（按授权） + 三处终态登记 | G-4 = `ses_eea577537ffeTyiWwzvre7K4JS` | `test_reports/skill_cross_branch/reviews/G4_gn004_review.md` + `note.md` | T13 完成点 | 已完成（2026-10-07；收尾清单 §G 全执行） |
| FA-1 追加：波普尔之剑首发库回填增强 | — | general（`⚑M1` 显式调用技能创造器） | `popper-sword-agent/SKILL.md` 回填（3 处最小 diff）+ 案例留痕 + 执行痕迹；`popper-sword/SKILL.md` 零改动 | 执行者 = `ses_ee90927b9ffeQFsajW4ikPjbRt`；GN-004（FA-1.4）= `ses_ee8fcf634ffeIalLC43j3CgoKo`（警示放行） | `test_reports/popper_backfill/**` + `.trae/documents/20261007_模块0_波普尔之剑首发库回填增强.md` | 快照点（FA-1.1；`C92B…08EC`→`BD25912D…5C67`） | FA-1.1~1.4 完成（2026-10-07）；**FA-1.5 已呈报·待人类确认（确认前不闭合）** |
| FA-2 追加：并行集群协调实测（共同上级=subagent） | — | general（组长 A）+ 其嵌套子代理（分区/小组） | v2 落点 `sandbox/snapshot_rollup/**` 交付物 + A 报告 + 故事 md；深化方案 = `.trae/documents/20261008_模块0_并行集群协调实测方案深化.md` | 首委派（中止）= `ses_ee8e32826ffezGZ7hsMbYitGyC`；方案深化 = `ses_ee8de03adffedFEVlC1hmnbuwu`；速验探针 = `ses_ee8d4e83cffe8B2PaoZTy5HJhb`；**组长 A（v2）= `ses_ee8c8ba45ffe0T96JVT0WBRDc3`**；下级：B1 = `ses_ee8c65f6dffeG4r6LDkoLE5pdv` / B2 = `ses_ee8c65b0bffeZi2mc7FZYLq0jZ` / C1 = `ses_ee8c0e583ffeqGtrdskzxbGaQU` / C2 = `ses_ee8c31815ffeX3mj1r0Qdb73Pr` / C3 = `ses_ee8c42b77ffeyh2MkN86xUR2T5` / C4 = `ses_ee8c36179ffeJ91HCVvGjQ7BJE` | `test_reports/skill_cross_branch/fa2_live_cluster/**` + `.trae/documents/20261008_模块0_并行集群协调实测故事.md` | FA-2.1 环境点（v1 pristine 保留） | **终裁 = 不通过（2026-10-08）** ⇒ F22 闭合撤销·未闭合〔2026-10-13 收口注〕：随支线闭合裁决登记——终态 = 已闭合（2026-10-08 闭合裁决；2026-10-13 S4.5 收口纳入）；故事 md = `.trae/documents/20261008_模块0_并行集群协调实测故事.md`；取证 = `round-1/forensics_findings.md`；后续 = 根本性分析（已委派）→ 修订 → round-2 |

### 二、夹具层台账（嵌套/扇出；不占编排层槽位）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| T10-T4 场景导演 L1 | — | general_purpose_task（隔离派生） | sandbox 场景表 + 共享工作区 | 已完成（T10-B2；L1 会话 id 见 `stress/round-full/T4/**` meta） | `sandbox/cross_branch/T4_cluster/**` + `test_reports/skill_cross_branch/stress/round-full/**` | T10 起点 | 已完成（2026-10-07） |
| T10-T4 支线实例 L2 ×3~5 | 扇出 | general_purpose_task（**≥1 组 eureka**） | 各支线 episode 锚点与执行产物 | 已完成（R1/R2 各 L2×5 含 eureka A；id 见 `T4/**` meta 与会话链） | `sandbox/cross_branch/**` | L1 完成点 | 已完成（2026-10-07） |
| T10-T4 子任务实例 L3 ×N | 嵌套后扇出 | general_purpose_task | 子任务产物 | 已完成（L3×5，各 L2 自派生；id 见 `T4/**` meta） | `sandbox/cross_branch/**` | L2 完成点 | 已完成（2026-10-07） |
| T10-T3-6 阻塞上级实验 | — | eureka | B1~B5 唤醒路径实测结论 | **已完成（T10-A 内；eureka 夹具 session id 见 `stress/round-smoke/**` meta）** | `test_reports/skill_cross_branch/stress/round-smoke/**` | T10 起点 | 已完成（2026-10-07） |
| T9 回放导演 | — | general_purpose_task | 角色输入序列 + 对齐结论 | 主线程编排会话 `ses_eed255ab1ffekYudrLFzGZRjjC` 内联编排（非独立 task） | `test_reports/skill_cross_branch/rolewalk/T9_2_replay/**` | T6 完成点 | 已完成（2026-10-07） |
| T9 角色实例 ×5 | 扇出 | general_purpose_task | 各角色行为卡输入-输出 | 14 实例（跨六卡 + 回放）；**id 明细见 `rolewalk/**/*.meta.json`**（以 meta 为准，不在此重抄） | `test_reports/skill_cross_branch/rolewalk/**` | 回放导演起点 | 已完成（2026-10-07） |
| T8 用例实例 ×20 | 分批扇出 | general_purpose_task | 触发判定结果 | 20 实例；**id 明细见 `trigger/fixtures/**` meta**（以 meta 为准） | `test_reports/skill_cross_branch/trigger/**` | T6 完成点 | 已完成（2026-10-07；19/20 PASS + EDGE-D 登记） |
| T8 红侧基线 | 扇出 | 独立 API 通道（deepseekapi-oc；**后续对齐人类指令改用 `deepseekapi.md`**，非 subagent） | 无技能基线行为 | 不适用（非 subagent 通道） | `test_reports/skill_cross_branch/trigger/**` | T6 完成点 | 已完成（2026-10-07；14 案） |

> **台账纪律**：`actual agent id` 一律填系统提示的真 UUID；未启动者保持「待回填（启动后填入真实拉起ID）」；主线程内联任务注明「主线程（非subagent）」；同阶段重开须保留前驱 ID 作 `previous_id` 并追加 `retry_count` / `failure_reason`。
