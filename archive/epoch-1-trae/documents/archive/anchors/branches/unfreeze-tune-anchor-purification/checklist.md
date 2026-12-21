# 锚点净化技能——分层解冻与一锅端调优：checklist.md

> 逐项可独立验证；每项须附实体证据（文件路径 / 命令输出 / 行号），不得以自述充数。
> 未通过项 → 回 `tasks.md` 新增修复任务，修复后重验。

## A. 前置与纪律（不可跳）

- [x] **A1** 解冻令已落盘，明写「数值层冻结 / 结构层解冻 / 契约层**分层可写**」三清单，且每条冻结项附理由；契约层分级与 spec §四.1.1 一致 — 证据：`20260912_模块0_锚点净化结构增强.md` §8.2/§8.3/§8.4（§8.4 逐行照抄 spec §四.1.1）
- [x] **A2** 全量改前快照存在：**9 件技能本体**逐件有字节数/哈希可核对；**3 支探针**若已存留则同快照，若已被系统清理则登记为「已清理」并注明其唯一产物为本轮报告输出 — 证据：`archive/assets/skill/unfreeze-tune_v3_20260912_改前快照/_SNAPSHOT_MANIFEST.md`；主线程实测 9 件 SHA256 与当前文件**逐件一致（==SNAP==）**；3 支探针**存留**并已快照
- [x] **A3** 唯一未闭合项台账存在，**25 项逐条**含「编号 / 来源 / 性质 / 本轮归属 T 编号 / 终态」，且与 spec §四.3 逐条一致（算术 `I 7 + II 组 6 + III 2 + IV 3 + V 7 = 25`） — 证据：`20260912_模块0_锚点净化技能进度note.md` §五 L117-L151
- [x] **A4** 四份既有变更文档中对应条目已改为一行指针，指向台账（不再各写一份） — 证据：4 处指针落盘（进度note L111 / 技能升级 L360 / 结构增强 L125 / 瘦身与归档 L292）
- [x] **A5** **数值层零改动**：`20KB` / `50KB` / `R≥30%` / `L_max≥1500` / `(1−F)≥30%` / `F≥70%` / `0.9` / `0.1` 在改后代码中**逐字未变** — 证据：T1 未改技能本体（9 件 `==SNAP==`）；本项在 T2~T5 改后复验
- [x] **A6** `public/`、`.trae/rules/`、`S阶段缝接表.md` 的 S4.5 行 v5 **零触碰**（mtime 或内容比对为证） — 证据：实测 38 文件（`public/` + `.trae/rules/` + `S阶段缝接表.md`）在快照时间点 `2026-09-12 23:00:24` 后**零修改**
- [x] **A7** 写入前经 s0401 写前闸门判定，归类结果已记录 — 证据：结构增强 §8.7（场景归类 = 核心资产 + 工程交接锚点；判定 = `ALLOWED`）

## B. R1 唯一未闭合项台账

- [x] **B1** 只读台账即可获得全部 **25 项**，无「散落他处」的未闭合项 — 证据：全库检索「唯一权威源」命中 4 处指针 + 1 处台账标题，与 4 份文档一一对应
- [x] **B2** 每项终态取值属于 {已闭合, 当前不可判定, 移交+受让人} 之一，无空值 — 证据：25 行终态列均为 `未闭合（归属 <T编号>）` 形式，无空值、无「已完成」偷换

## C. R2 三样本对照矩阵回归用例

- [x] **C1** `python .trae/skills/anchor-purification/scripts/selftest.py` → `rc=0` — 证据：`T6_selftest.txt` → **rc=0 / PASS 100 / FAIL 0**，`stderr_len=0`
- [x] **C2** 矩阵用例含 **≥6 条必守阴性对照**（R6 的 A/B/C 三条 + R7 的 A/B/C 三条），且逐条可在输出中定位 — 证据：`selftest.py` 新增 **T20**，6 类矩阵项各带 `[矩阵 R6-A]`~`[矩阵 R7-C]` 标签；`grep "\[矩阵"` 得 L100-L119 全部条目；矩阵以**等价合成样本**承载（可移植，不含项目绝对路径/专有词）
- [x] **C3** 对抗实验证明矩阵**非空转**：回退 R6 或 R7 任一条 → 对应用例 FAIL 且 `rc≠0`（须留红绿对照输出） — 证据：`T6_adversarial.txt`（6 变异，**技能本体零改动**、变异仅 `%TEMP%` 副本）：M1→R6-A `rc=1`/FAIL 2（`got MAYBE`）、M2→R6-B `rc=1`/FAIL 6（`R̂=0.991`）、M3→R6-C `rc=1`/FAIL 2、M4→R7-C `rc=1`/FAIL 8、M5→R7-A `rc=1`/FAIL 2、M6→R7-B护栏 `rc=1`/FAIL 4。**6/6 命中，无空转项**

## D. R3 落点显式失败关闭

- [x] **D1** 对 `landing=True` 且 `C=0` 的文件，报告出现 `NEEDS_DISK_CHECK`，并列出该文件自称的「未开始/未闭合」项 — 已实现：新增 `unclosed_self_items()`（表格行 / 列表项·未勾复选框 / 状态声明行 **三类结构来源**，排除否定语境与引文）；行级 `needs_disk_check`·`unclosed_items`·`unclosed_total` + 顶层 `disk_check_required` + console 段。**口径收窄**：追加 `elig == "anchor"`（依据闸门 0「非锚点不参与判定」）；实测收窄前唯一非锚点命中为模板回执 `部署进度-note.md`（artifact），收窄后 A/B/C 命中 `by_elig` **全为 anchor**（12 / 67 / 5）
- [x] **D2** 以 B 的 `research-non-leo-lagrange/current-note.md` 实测：改前静默 `SKIP` → 改后出现该标记 — 改前（`after_T2_B.json`）`grade=SKIP`、**该字段不存在**（静默）；改后（最终代码定点扫描）`grade=SKIP`（**档位不变**）、`needs_disk_check=True`、`unclosed_total=5`，逐条为 L28~L32「Phase 5~9 未开始」；console 段留证 `T3_console_diskcheck.txt`
- [x] **D3** **档位回归对照**：改前/改后全局档位分布**逐项相等**（纯增量提示，零档位变化） — 最终代码重跑三样本，`after_T2_*` vs `after_T3_*` 的 `grade_distribution` **A/B/C 全部 `same=True`**（A `{SKIP:42, MAYBE:1, SHOULD:1}`、B `{SKIP:462, MAYBE:15, SHOULD:11, MUST:6}`、C `{SKIP:25, MAYBE:1, SHOULD:1}`）；留证 `T3_grade_regression.txt`；另 `selftest.py` rc=0（T1~T17 全 PASS）

## E. R4 丢弃清单可审计

- [x] **E1** 默认参数跑 `D:\空置部署ac范式范例`，输出含「被丢弃清单」 — 证据：`T5_verify_E.txt`；console 段「被 --min-bytes(1024) 丢弃 **7** 项」+ JSON `dropped_count=7` / `dropped_by_min_bytes`（三通道：JSON + console + md 第五节）
- [x] **E2** 清单中出现 `.trae/AC范式架构pipeline/current-note.md`（**1022 B**） — 证据：命中 `D:/空置部署ac范式范例/.trae/AC范式架构pipeline/current-note.md`，`bytes=1022`
- [x] **E3** 退出码与既有输出格式不变 — 证据：`rc=0`；既有字段 `file_count`/`anchor_count`/`grade_distribution`/`contradictions`/`rows` **字段集与输出格式未变**。**口径注**（GN-004 T5 观察项 3）：其**值**按 K3 已登记地改变（默认零专有词所致，C 实测 `file_count=77`/`anchor_count=31`/`{SKIP:29,MAYBE:1,SHOULD:1}`）

## F. R5 触发评测用例集

- [x] **F1** 20 用例齐备，且**含不命中类**（coding 域 / benchmark / 单次 prompt 调优） — 证据：`临时波普尔之剑行为记录0912.md` 新节 `## T8 锚点净化技能触发评测（20 用例）`；分布 = **命中 10 / 边界 5 / 不命中 5**；不命中含 coding（N1/N2）、benchmark（N3）、单次 prompt 调优（N4）、新建文档（N5）；GN-004 独立复核成立
- [ ] **F2** 每用例有触发/未触发判定 + **窗口化多样本**采样记录（单次不计） — ⚠️ **未达成（判「未闭合（推演待实证）」）**：T8 每条做 **3 次判定**，但 60/60 次均为**基于 description 语义的推演**、**实证 = 0**（T8 已显式标注「推演待实证」，未包装成真实采样）。GN-004 独立判定：**不满足**「窗口化多样本采样」字面要求 → **F2 保持未勾**、**III-1 不得记「已闭合」**；但**不构成假闭合**（T8 从未声称闭合、checklist 三框原样空置、台账未擅改，属合法第三态）。**补证路径**：需多个彼此预先不知情的真实独立 LLM 窗口回放（本环境不具备）
- [x] **F3** 不命中样本**未被触达** — 证据：不命中类 **0/15 = 0%** 触发（用例级 0/5），description 未越界到 coding/benchmark/单次调优/新建文档；**边界误召回风险 2 项已如实登记**（B2「笔记有点乱」因「乱」字面过泛 1/3；B5「排版弄整齐」因「压缩长行」被读成格式美化 1/3）——属**边界类**风险、非不命中类越界；GN-004 复核成立

## G. R6 历史层记账层级聚合 + 词表补入

- [x] **G1** C 的 `report_v1.md`：`R̂ ≥ 0.80` 且档位非 `SKIP`（改前 0.013 / SKIP），且结果**由「层级聚合 + 词表补入 `更新日志`族」两项同时生效取得** — 实测改后 `R̂=0.911` / `SHOULD`；归因 `R_head_blocks=['六、更新日志']`（词表）+ 8 条「(继承历史层) vX.Y.Z」（层级聚合），两项缺一不可（消融已证仅补词表 0.013→0.013）；合成版 T17 亦通过
- [x] **G2** **必守阴性对照 A**：C 的 `checklist.md`、`tasks.md` 与 A 的 `translate-v41-tech-report/tasks.md` **三者仍为 `SKIP`** — 实测 R̂ 分别为 0.518 / 0.424 / 0.63，档位均 SKIP；合成版 T16（全勾大清单 ≥20KB、R̂≥0.9）亦仍 SKIP
- [x] **G2b** **必守阴性对照 B（宽词祖先）**：父级标题含宽词（`历史`/`旧`/`路由表`）但内容为使用说明或活跃任务清单的文件，其子树**不得**因该宽词继承计入 `r_chars`；继承判据只取强历史词 — `HIST_STRONG_HEAD_RE` 已移除 `路由表`；selftest T14 对三宽词逐项断言（`R_head_blocks` 空、无「(继承历史层)」、`R̂<0.1`，含体量守卫）
- [x] **G2c** **必守阴性对照 C（全局回归）**：三样本改前/改后档位分布的**每一处变化都能指到实体事实**；出现不可解释变化即 FAIL — 见结构增强 §5.5：A 2 例 / C 2 例 / B 31 例，逐类归因（report_v1 SKIP→SHOULD 因含 `六、更新日志`；README SKIP→MAYBE 因含 `🔄 更新日志`；B 9 例 MAYBE→SKIP 的 `R̂` **逐例不变**且每例含「路由表」标题 → 强词表移除的直接后果）；B 的 `MUST=6`/`contradictions=2` 改前改后**不变**；**无不可解释变化**
- [x] **G3** `_body_blocks` 已同步修复（不再有同级层盲） — 已改为 4 元组 + 祖先链，2 处调用点（L339/L364）全同步

## H. R7 状态极性 per-object 识别

- [x] **H1** A 的 `.trae/specs/translate-v4-tech-report/tasks.md` 检出真互打 — 主线程独立复现：`key=task1 L10 closed ↔ L99 open(「- 未开始：Task 1~10」)`；`key=task2 L126 closed（台账 `| Task 2 | … |`） ↔ L19 open（`- [ ] Task 2`）`
- [ ] **H2** A 的 `current-note-v4.md` 检出真互打 — ⚠️ **判「当前不可判定」**：机械检出**成立**（`key=task2 L28 closed ↔ L61 open`），但**证据对与 spec 所列信号不同**。spec R7 Scenario-1 第 2 项所列 `Task 2 已完成` ↔ `Task 3~10 未开始` 按 F-C 定义属**不同对象 = 健康**（与 H4 同形；若判报则直接违反 H4），其另一半「磁盘已有 `figures/fig01~15.png`」属 **note↔磁盘型**，超出 F-C 对象键模型设计域。**此为规格内部张力**（R7 S1-bullet2 与 F-C 定义 / H4 冲突）→ 已登记，转 T7 重定性 + T11 人类裁决（见 note §五 IV-3、§六 `R-T4-1`）
- [x] **H3** B 的 `close-stage-two-evidence-gaps/current-note.md` 检出真互打 — 主线程独立复现：`key=task8 L33 closed ↔ L40 open(「- 当前未闭合：Task 8、Task 9 均未开始」)`；`key=task9 L34 ↔ L40` 同
- [x] **H4** **必守阴性对照 A（关键）**：B 的 `research-non-leo-lagrange/current-note.md` **不报**自相矛盾 — 主线程独立复现：`self_polarity_both(...) = None`；目录级扫描该目录**仅命中 `tasks.md`**，`current-note.md` **未被报**（`Phase 0..4` 闭合 vs `Phase 5..9` 未开始 = 不同对象 → 健康）
- [x] **H4b** **必守阴性对照 B（数字边界/区间）**：`Task 1` 与 `Task 10` **未被误并**；`Task 1~10` 区间写法按区间语义处理，未把未列出的编号算进来 — selftest T18 三类断言；**GN-004 变异测试证明非空转**：`(\d+)→(\d)` → FAIL 3 项；去掉区间护栏 → FAIL 1 项
- [x] **H4c** **必守阴性对照 C（异体系）**：对 `步骤N`/`Step N`/`里程碑N`/`REQ-NN` 体系的**健康**文档不报矛盾；对同体系**真互打**样本须能报出 — selftest T18 **双向**断言；**GN-004 变异测试**：`object_self_contradiction=NULL` → FAIL 5 项（「一律放过」被捕获）、`=FORCE` → FAIL 8 项（「一律报」被捕获）
- [x] **H5** 三样本全量复跑，`contradictions` 的每一处增量都可逐条解释（无不可解释新命中） — A `0→4`、B `2→10`、C `0→0`；**`only_old=0`（无旧命中丢失）**；`cross-anchor` 计数未变（A 0→0 / B 2→2 / C 0→0）；三样本 `file_count`(`114/1452/77`) 与 `total_bytes` **前后完全相等 → 无外部漂移**；增量逐条归因见 `T4_contradictions_delta.txt`（含 3 类残差 medium 如实登记）

## I. R8 MUST 计数口径

- [x] **I1** 对 B 运行后，报告显式给出「2 组 × 3 成员」 — 证据：`T5_verify_I.txt`；`cross_anchor_summary={groups:2, members_total:6, carriers_total:5, followers_total:1}`；console 同源「组数=2 成员合计=6（其中承载 5 / 跟随 1）」；JSON/md 双通道亦输出
- [x] **I2** 组 2 的 `spec.md` 被标注为**跟随成员**（不在互打明细中） — 证据：组 2 `izsha-12th-persuasion-architecture`：`carriers=['checklist.md','tasks.md']`、`followers=['spec.md']`，`detail` 不含 spec.md

## J. R9 文件级极性判定

- [x] **J1** B 的两份 note 不再返回极性 `1`（不再被复选框 `1.0` 折叠为「闭合」） — 证据：`T5_verify_J.txt`；`close-stage-two-evidence-gaps/current-note.md`（`prog=[1.0,8]`）与 `research-non-leo-lagrange/current-note.md`（`prog=[1.0,21]`）均 **`pol=-1`**（改前 `pol=1`）。**归属**（GN-004 T5 观察项 1）：后者由分支③「note 跳过复选框兜底」承担，前者由分支②「对象级对立（F-C）」承担
- [x] **J2** 存在声明行/对象级信号时，复选框比例不单独决定文件级极性 — 证据：note 族仍 `pol=1` 的 **5 项全部** `prog=[None,0]`（走**声明行**路径给出闭合，非复选框折叠）；`status_polarity` 优先级已改为 声明行 → 对象级 → 复选框兜底；`0.9`/`0.1` 数值未动（仅改优先级）；GN-004 变异测试：去掉 note 分支 → `research-non-leo`/合成样本回 `pol=1`（非空转）

## K. R10 可注入化

- [x] **K1** `ASSET_PATH_MARKERS` 与历史词表可经外部配置覆盖 — 证据：新增 `apply_config()` + `--config`（覆盖语义，支持部分覆盖）；`--config` 注入旧词表 → 三样本 A/B/C = `44/494/27` 与 T4 基线**逐项相等**；selftest **T19** 11 项断言（含非空转对照：未注入时 `核文件/` 判 anchor、注入后判 asset）；GN-004 变异测试：`apply_config` 改 no-op → T19 **14 FAIL / rc=1**
- [x] **K2** 默认值不再固化项目专有词（`核文件/`、`/frozen-examples/`） — 证据：默认 `ASSET_PATH_MARKERS=('/skills/','/rules/','/templates/','/workspace/outputs/')`；`DEFAULT_ASSET_PATH_MARKERS` 为唯一默认源；T19 断言零专有词
- [x] **K3** 三个既有样本的判据方向不变（改前/改后判据方向对照） — 证据：`T5_verify_K.txt`。**⑴ 注入旧词表**：A/B/C 的 `anchor_count`/`grade_distribution` 与 T4 改前**逐项完全相等**（A `44`/`{SKIP:38,MAYBE:5,SHOULD:1}`、B `494`/`{SKIP:454,MAYBE:23,SHOULD:11,MUST:6}`、C `27`/`{SKIP:25,MAYBE:1,SHOULD:1}`）。**⑵ 默认（无注入）**：差量 A `+4`/B `+44`/C `+4`，**100% 落入 SKIP**，`MUST`/`SHOULD`/`MAYBE` **零变化** → 方向不变（`核文件/` 下资产由 `N/A` 非锚点 → `SKIP` 无需净化）。差量为「默认零专有词」的必要代价，**已显式登记**（结构增强 §5.8「K3 说明」）
- [x] **K4** `SKILL.md` 零项目专属词（可移植性复核） — 证据：全技能目录 grep，**SKILL.md / skill-canvas.md / references×3 全部零命中**；4 处命中全在 `HISTORY.md`（本工程实测留痕，属历史记录性质，**保留并登记**）

## L. 状态收口与勘误

- [x] **L1** SB-B 三项**已直接重定性**（转「已闭合（保留登记）」或继续悬置并写明理由），结果已落盘留证；**未静默贴齐** — 证据：结构增强 **§5.10 / 7.1**；F1（`D≥3`/`D=2`）本轮 grep 技能本体**零命中**、F2（占位符计数）`purify_scan.py:761` 明写弃用、F3（末段 MAYBE 表述）已就地订正（§2.1 ② 加〔勘误②〕）→ **三项全部「已闭合（保留登记）」**，SB-B 悬置解除
- [x] **L2** §7.1「模糊带宽窄」**已按「模糊带宜宽 + 显著需净化必须判出」原则直接重新定标**，并说明对总验收口径的影响；结果留证 — 证据：结构增强 **§5.10 / 7.2**；三段式定标（MUST/SHOULD 收窄不变 / 「不需要」闸门 A SKIP 不变 / **「不确定」MAYBE 有意放宽**）；总验收硬线改为「显著需净化零漏 + 每条 MAYBE 可指认实体」，**撤销 v3 隐含的「阴性案例零 MAYBE」**；三样本实测支撑
- [x] **L3** GN-004 本轮 4 条勘误已落盘：①D3「数百个」更正为 **32 个 `###` + 4 个 `####`**；②D1 表述收紧为「未识别出的矛盾被 SKIP，因果依赖 D2」；③D7 并入 D3；④探针 `probe_ps.py` 消融 3 已损坏须标注 — 证据：结构增强 **§5.10 / 7.3**（**实际落 5 条**：①②③ 指针化至 `波普尔之剑路由与证据强度收窄.md`，④**§8.6 就地标注**〔勘误④〕，**⑤**（规格 L3 未列，源自 T2 检查点 `R-T2-1` 观察项 3）§5.5.1「8」实为 `r_blocks[:8]` 显示上限、已就地标注〔勘误⑤〕——规格 L3 写「4 条」与 tasks 7.3 写「5 条」的差异**如实登记**，按 5 条落盘）
- [x] **L4** I-4/I-5/I-7 与 II-2/II-3/II-4 逐条有终态，无悬空；**II-2（阈值去数值化）登记为「数值层维持冻结，交由下一轮净化实测回验」，本 spec 未改动任何阈值** — 证据：结构增强 **§5.10 / 7.4** + 进度 note §五终态列（I-4 部分闭合+移交 / I-5、I-7 移交 / II-2 登记冻结 / II-3、II-4 移交）；数值层 8 项字面量 T5/T6 逐项 `same=True`
- [x] **L5** IV-1（探针损坏/无生命周期）、IV-2（`_body_blocks` 层盲）、IV-3（GN-004 4 条勘误）三项均已入台账并有终态 — 证据：note §五：IV-1 **已闭合（保留登记）**（探针已快照 +〔勘误④〕标注）、IV-2 **已闭合**（T2 4 元组 + 祖先链）、IV-3 **已闭合**（五条勘误落盘；第 6 条 = H2 规格内部张力 → 转 T11 人类裁决）
- [x] **L6** **中途无人类闸门**：T7 的三项定性/定标均**直接执行并留证**，未就效果类问题请示人类（符合 spec §十 请示策略） — 证据：T7 全程无 `AskUserQuestion`（本轮唯一的人类请示 = T6 的 `[SOFT_BLOCK]` 处置 `REQ-20260913-01`，属 **rules-0 §四-8.3 强制闸门**，非 T7 效果类请示）；T7 五项 SubTask 均直接落盘（结构增强 §5.10）

## M. 工程侧尾巴

- [x] **M1** 三份入口资产（`AGENTS.md` / `README.md` / `current-note.md`）**基线快照**已落归档资产区；**`AGENTS.md` 与 `README.md` 正文零改动**；`current-note.md` **仅改七字段 + 归档路由表**（附改前快照） — 证据：`archive/assets/entry/baseline_20260913/`（4 件含 `_SNAPSHOT_MANIFEST.md`）；主线程独立实测 **AGENTS.md `ae26f788…`、README.md `7b4753b1…` 均 `cur==snap`（零改动）**；`current-note.md` 行级 diff 仅 3 处（+「技能治理证据路由」节 + 七字段③④追加），无越界
- [x] **M2** 「入口类资产写前必留快照」纪律已成文 — 证据：`20260912_模块0_锚点瘦身与spec历史归档.md` 新增节「入口类资产基线快照与『写前必留快照』纪律（T9 / OV-1 处置）」A~F
- [x] **M3** `current-note.md` 已回填本轮技能侧信息（七字段） — 证据：同 9.1 落点；回填含 T1~T7 已闭合（六条结构修复 / T19+T20 回归矩阵 / SB-B 重定性 / 5 条勘误 / 台账终态）+ 剩余 T8~T11 + 归档证据路由（`T2_*`~`T6_*` + `T5_selftest_reconstructed.txt`）
- [x] **M4** 超长行压缩完成：f7 tasks（982→**497**）/ s2-continuity/spec（818→**520**）/ S阶段缝接表（816→**477**，**且仅限非 S4.5 行——S4.5 行 v5 零触碰**）；**`AGENTS.md`（897）已登记为「移交（待人类授权后另批）」** — 证据：`T89_verify.txt` 主线程实测；缝接表 diff 仅 L64 + 新增 5 行注，**S4.5 行 7 行内容 `snap==cur`**；f7 实际压缩 **9 行**（任务/note 说「约 6 行」，属**超集**，已登记）；s2 残留 **520 字符行（L104）不在任务明列「818」目标内**，已登记未动
- [x] **M5** C4 `geass`/`Geass` 口径差异已登记（含裁定源） — 证据：登记于 T9 追加节。**磁盘实体核对得出更强结论**：`modules/模块3_控制面闸门/agent_config/Geass`（同级 `Homura`/`GN-004` 均首字母大写）存在；`工程目录拓扑.md` L28/L58 的 `geass/` 是 **2026-08-28「三族标准名全局统一」未覆盖的残留**；`AGENTS.md §5.3` 与磁盘一致。**仅登记未擅改**（口径裁决归人类，已给三选项、推荐订正为 `Geass`）

## N. 工程侧净化（T10）

- [x] **N1** `s3a-power-control/spec.md` 用**改后器械**重跑，F̂ 实测值与档位重评结论落盘 — 证据：`T10_s3a_rescan.{json,md,console.txt}`；**F̂=0.399**（<70%，原理由「F 高→SKIP」**证伪**）、`R̂=0.018`、`S=91,662`、`L_max=1967` → 档位 **SHOULD**（原 SKIP）→ 据此净化。改后复跑（`T10_three_dirs_after.json`）：档位 **SKIP**、状态互打**已消解**（三目录 `contradictions` 2→1）
- [x] **N2** 批 4 三目录的历史体量压缩完成，每批 ≤6 文件且落盘复核 — 证据：**批 4a**（`s0-preparation`×3 + `s2-b-delegation`×3，6 文件，主线程；实际改 1 = `s0/spec.md` 长行拆分 + 闭合注记；其余实测无腐败/无 ≥400 长行 → 登记不改）；**批 4b**（`s3a-power-control`×3，subagent + 主线程独立核验 FAIL=0）；新增归档 3 档 `archive/anchors/spec/04~06`（逐字搬运，抽样逐字校验 4/4 ×3）
- [x] **N3** 各批体量对账表（前/后字节与行数，Python 实测）落盘 — 证据：`T10_final_reconcile.txt`（9 件全表 + 3 归档）；合计 **234,323 → 204,624 B（−12.7%）**、**lmax 1967 → 471**；`s3a/spec.md` **91,662 → 58,633（−36%）**
- [x] **N4** 零丢失对账：≥10 组关键信息串在归档命中 — 证据：`T10_final_reconcile.txt` §三：**23 组**（改前存在者）在「归档档 **或** 改后原文件」**全部命中，未命中 0**（含 `S3A-V-RBD-01` / `governance_submit` / `prompt_async` / `not_found_ok` / `madoka_compiler` / `Case 8` / `handover_sections` 等）。**残留（如实登记）**：`tasks.md` `task10` 互打 = 真实的「主体闭合 / 尾项未闭合」分层态（10.5 GUI 渲染实测待人类），已原位加口径更正登记；`checklist.md` §四 8 Case `[ ]` 保留（历史 Case 已被新语义废止）

## O. 交付闸门

- [x] **O1** 全部改动均有改前快照 + 红绿对照证据 — 证据：技能本体改前快照 `archive/assets/skill/unfreeze-tune_v3_20260912_改前快照/`（9 件 + 3 探针）；入口资产 `archive/assets/entry/baseline_20260913/`；T9/T10 快照 `archive/assets/spec/{T9_20260913_改前快照,T10_20260913_改前快照}/`；红绿对照 `T2_*`~`T6_*` 证据族 + T10 `T10_three_dirs{,_after}.json`
- [x] **O2** 主线程已拉起 GN-004 交付前审查（完整上下文，未选择性提供） — 证据：`T11_gn004_final_review.md`；上下文含 spec 三件套 + 4 份变更文档 + note + 各波快照 + 全部证据族；结论 = **警示放行，无 BLOCK/SOFT_BLOCK**；其 O-2 观察项（note 中 OV-1 表述不一致）**已就地修正**
- [ ] **O3** 人类裁决已完成（[V] 双重闸门，不因 GN-004 通过而免除） — ⚠️ **未完成（悬空请示）**：已按 `[V]` 触发 `AskUserQuestion`（含交付批准 / H2 张力 / OV-1 裁定 / T8 补证 四问），**人类跳过该请示（视为不需要）→ 无裁定产生**。据此**不擅自代裁**：H2 / OV-1 最终裁定 / T8-F2 补证 三项**维持「保留登记（未裁定）」**，登记为悬空请示（note 待记）。**本项保持未勾**，不得以「GN-004 已通过」或「人类跳过」冒充裁决完成
- [x] **O4** spec §七 三段交接（过程 / 状态 / 结果）已回填终态 — 证据：`spec.md` §七 已由「初始态」改为「**终态回填 2026-09-13**」；同文件 §〇 的 `spec 状态` → 「已执行（2026-09-13）」、`冻结现状` → 解冻令已执行
- [x] **O5** 未闭合项如实登记，无「默认完成」偷换 — 证据：note §五 台账 25 项终态合法（III-1 = 未闭合（推演待实证））；T8-F2 / H2 / OV-1 / `s3a` task10 分层态 / checklist 8 Case 均**显式登记**而非默认完成；spec §七 (2) 三值标记未降级
