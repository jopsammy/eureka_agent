# 锚点净化技能——分层解冻与一锅端调优：tasks.md

> 与 spec.md 配套；每个 task 的**预定义闭合判据**即 rules-0 §四-8.5 的闭合信号。
> **同文件串行纪律**：T2→T3→T4→T5 全部改同一文件 `purify_scan.py`，**严禁并行**（rules-0 §七 红线 2 禁行号拼接；并行写同一文件同理）。每完成一条即落盘复核再进下一条。

## Tasks

- [x] Task 1: 解冻令 + 全量改前快照 + 唯一未闭合项台账（**前置，不可跳**）✅ 2026-09-12 闭合（判据 A1~A7 + B1~B2 全通过）
  - [x] SubTask 1.1: 落「解冻令」——数值层冻结清单 / 结构层解冻清单 / 契约层**分层可写**清单（与 spec §四.1.1 一致）→ 落盘至变更文档并回填技能进度 note；**并留痕人类裁定原文**（GN-004 F6：该裁定此前无实体留痕，是解冻的唯一依据）→ 落于结构增强 §八（8.1 裁定原文逐字 / 8.2 数值层 / 8.3 结构层 / 8.4 契约层照抄 / 8.5 禁区 / 8.8 效力）
  - [x] SubTask 1.2: 全量改前快照：**9 件技能本体**（`SKILL.md` / `HISTORY.md` / `skill-canvas.md` / `references/*3` / `scripts/*3`）→ `archive/assets/skill/unfreeze-tune_v3_20260912_改前快照/`；**本轮 3 支探针**（`probe_ps.py` / `probe_ps2.py` / `probe_ps3.py`）**若尚存留则一并快照；若已被系统清理则登记为「已清理」，其唯一产物 = 本轮报告中的输出**（GN-004 F4：该三支仅存在于 `%TEMP%`，实体可能已不存在）→ 已完成：9 件 + 3 支探针**均存留**并快照；主线程实测 9 件 SHA256 `==SNAP==`
  - [x] SubTask 1.3: 建**唯一未闭合项台账**（**25 项**归一：`I 7 + II 6 + III 2 + IV 3 + V 7 = 25`，逐条与 spec §四.3 一致，含编号 / 来源 / 性质 / 本轮归属 T 编号 / 终态）→ 技能进度 note 新增 §五；四份既有变更文档对应条目改为一行指针 → 已完成：note §五 L117-L151（25 行 + 算术 + 出界项）；4 处指针落盘
  - [x] SubTask 1.4: 走 s0401 写前闸门判定（技能本体为可移植资产），记录归类结果 → 已完成：结构增强 §8.7（归类 = 核心资产 + 工程交接锚点；判定 = `ALLOWED`）

- [x] Task 2: **F-A** `_blocks` / `_body_blocks` 层级聚合（治 D3 / D7 / A11）✅ 2026-09-12 闭合（判据 G1·G2·G2b·G2c·G3 全通过）
  - [x] SubTask 2.1: 块结构改为携带祖先链；**继承仅取强历史词**（`HIST_STRONG_HEAD_RE`），宽词（`历史`/`旧`/`路由表`）不继承 → 整棵子树计入 `r_chars` → `_blocks` 返回 4 元组 `(level,title,body,ancestors)`
  - [x] SubTask 2.1b: **同时**把「更新日志」族（`更新日志|更新记录|版本历史|版本记录`）补入 `HIST_HEAD_RE` 与 `HIST_STRONG_HEAD_RE`——**两项须同时生效**（消融已证仅补词表 `R̂` 纹丝不动）→ 已补入两处；因属宽词**已从强词表移除 `路由表`**
  - [x] SubTask 2.2: `_body_blocks` 同步（供「已完成区块」判定，同一层级盲 = 尾巴 IV-2）→ 已同步为 4 元组 + 祖先链
  - [x] SubTask 2.3: 跑 `selftest.py`，新增用例覆盖「父级历史区 + 子级条目」结构与「宽词祖先」反例 → T12/T13/T14/T15/T16/T17（含空转守卫），`rc=0`
  - [x] SubTask 2.4: 取红绿对照：改前 C/report_v1 `R̂=0.013` SKIP → 改后 `R̂≥0.80` 非 SKIP → 实测 `R̂=0.911` / `SHOULD`；实体归因 `R_head_blocks=['六、更新日志']` + 8 条「(继承历史层)」
  - [x] SubTask 2.5: **全局档位回归**：三样本改前/改后档位分布 diff，每一处变化须可指到实体事实（不可解释即 FAIL）→ 见结构增强 §5.5；A/B/C 逐处变化全部归因（report_v1 SKIP→SHOULD、README SKIP→MAYBE、B 9 例 MAYBE→SKIP 且 R̂ 逐例不变）

- [x] Task 3: **F-B** 落点显式失败关闭（治 D1 / FN-1,2）✅ 2026-09-13 闭合（判据 D1·D2·D3 全通过）
  - [x] SubTask 3.1: 落点（`landing=True` 且 `C=0`）**不改档位**，新增 `NEEDS_DISK_CHECK` 标记 + 列出该文件自称的「未开始/未闭合」项 → 新增 `unclosed_self_items()`（表格行/列表项·未勾复选框/状态声明行**三类结构来源**）+ `UNCLOSED_MARK_RE`（**与 `POLARITY_*` 独立，不污染互打口径**）；**口径收窄**：另加 `elig == "anchor"`（依据闸门 0）
  - [x] SubTask 3.2: 报告（console + JSON）双通道输出该标记 → 行级 `needs_disk_check`/`unclosed_items`/`unclosed_total` + 顶层 `disk_check_required` + console 段；留证 `T3_console_diskcheck.txt`
  - [x] SubTask 3.3: 取红绿对照：改前 B/nonleo-note 静默 SKIP → 改后出现 `NEEDS_DISK_CHECK` → 实测改前 `grade=SKIP`/字段不存在 → 改后 `grade=SKIP`（**档位不变**）/`needs_disk_check=True`/`unclosed_total=5`（L28~L32 Phase 5~9 未开始）
  - [x] SubTask 3.4: **档位回归对照**：改前/改后全局档位分布逐项相等 → A/B/C `grade_distribution` **全部 `same=True`**；留证 `T3_grade_regression.txt`；`selftest.py` rc=0

- [x] Task 4: **F-C** per-object 极性识别（治 D2 / FN-3 / 缺陷#4）✅ 2026-09-13 闭合（H1·H3·H4·H4b·H4c·H5 通过；**H2 判「当前不可判定」→ 已登记为规格内部张力**，转 T7/T11；GN-004 = 警示放行，无 BLOCK/SOFT_BLOCK）
  - [x] SubTask 4.1: 识别面扩到表格单元格 + 项目符号（结构化提取，非整行匹配）→ `_obj_assertion_of_line()`：表格行取**首格（事项列）**为键；复选框以勾选态为极性；项目符号区分**标签式**与**主语式**
  - [x] SubTask 4.2: 引入**对象键**（`Task N` / `Phase N` / `REQ-NN`）与**同对象跨形态比对**；不同对象的一闭合一未开始＝健康 → `object_self_contradiction()` **仅同键对立**才产出证据；`self_polarity_both()` 改两路（原声明行路径**原样保留** + 对象键路径）
  - [x] SubTask 4.2b: 对象键解析须做**词边界与区间语义**处理（`Task 1` ≠ `Task 10`；`Task 1~10` 为区间写法）→ `\d+` 完整数字 token + 回看护栏 `(?<![A-Za-z0-9_\-])`；区间连接符 `~ ～ - – — 到 至`，护栏 `OBJ_RANGE_SPAN_MAX=50`；selftest T18 三类断言
  - [x] SubTask 4.3: 取红绿对照（真互打须检出）→ H1 (`task1/task2`) 与 H3 (`task8/task9`) **通过**；⚠️ **H2 仅机械成立**：命中证据对（`task2 L28↔L61`）与 spec R7 S1-bullet2 所列信号**不同**，且所列信号与 F-C 定义/H4 **冲突** → 已登记（见 checklist H2 与 note §六 `R-T4-1`）
  - [x] SubTask 4.4: **必守阴性对照 A**：B/`research-non-leo-lagrange/current-note.md` **必须不报**自相矛盾 → 主线程独立复现：`self_polarity_both=None`；目录扫描仅命中 `tasks.md`，`current-note.md` **未报**
  - [x] SubTask 4.4b: **必守阴性对照 C（异体系）**：对 `步骤N`/`Step N`/`里程碑N`/`REQ-NN` 编号体系的健康文档**不得**退回文件级判定；对同体系真互打样本须能报出 → selftest T18 **双向**断言；GN-004 变异测试证非空转（`NULL`→FAIL 5、`FORCE`→FAIL 8）
  - [x] SubTask 4.5: 三样本全量复跑，`contradictions` 增量逐条可解释（无不可解释的新命中）→ A `0→4`/B `2→10`/C `0→0`；`only_old=0`；`cross-anchor` 未变；三样本文件数与字节**前后相等（无外部漂移）**；3 类残差 medium 如实登记

- [x] Task 5: **F-D / F-E / F-F** 可审计性与口径（治 D4 / D5 / D6 / A9）✅ 2026-09-13 闭合（判据 E1~E3·I1~I2·J1~J2·K1~K4 全通过；GN-004 = 警示放行，无 BLOCK/SOFT_BLOCK）
  - [x] SubTask 5.1: F-D `--min-bytes` 丢弃清单（路径 + 字节）输出；或对 `*note*`/`spec|tasks|checklist` 豁免 → 采用**列清单**方案（三通道：JSON `min_bytes`/`dropped_count`/`dropped_by_min_bytes` + console 段 + md 第五节）；`collect_files()` 改返回 `(files, dropped)`；E2 实测命中 1022B 的 `…pipeline/current-note.md`
  - [x] SubTask 5.2: F-E-1 MUST 报告区分「互打组数 / 承载成员 / 跟随成员」→ cross-anchor 证据增 `carriers`/`followers`/`member_count`；报告增 `cross_anchor_summary`；console/md 双通道；B 实测 `{2 组, 6 成员, 承载 5, 跟随 1}`，组 2 的 `spec.md` = 跟随成员
  - [x] SubTask 5.3: F-E-2 `status_polarity` 复选框优先降为兜底；note 族禁止由复选框折叠为「闭合」→ 优先级改为 声明行 → 对象级（F-C）→ 复选框兜底；note 族跳过兜底；`0.9`/`0.1` 数值未动；B 两份 note 实测 `pol=1`→`-1`
  - [x] SubTask 5.4: F-F `ASSET_PATH_MARKERS` 与历史词表参数化（项目专有词移入可注入配置）；**并吸收 T4 新增硬编码常量 `OBJ_RANGE_SPAN_MAX=50`**（GN-004 T4 观察项 4）→ 默认值移除 `核文件/`、`/frozen-examples/`；三词表改「默认 pattern + 编译」；`DEFAULT_OBJ_RANGE_SPAN_MAX`；新增 `apply_config()` + `--config`（覆盖语义）
  - [x] SubTask 5.5: 复核 `SKILL.md` 零项目专属词（可移植性）→ **SKILL.md / skill-canvas.md / references×3 全部零命中**；4 处命中全在 `HISTORY.md`（本工程实测留痕，属历史记录性质，保留并登记）

- [x] Task 6: **回归资产固化**（治 B2，防复发）✅ 2026-09-13 闭合（判据 C1·C2·C3 全通过；GN-004 = 警示放行，无 BLOCK/SOFT_BLOCK）
  - [x] SubTask 6.1: 把「三样本对照矩阵」（含 **≥6 条必守阴性对照**：R6 三条 + R7 三条）固化进 `selftest.py`；**并补 `(?<![A-Za-z0-9_\-])` 回看护栏的专项断言**（GN-004 T4 观察项 3）→ 新增 **T20**：6 类矩阵项逐条带 `[矩阵 Rx-y]` 标签（R6-A 含端到端 `grade==SKIP`）+ 护栏 3 条断言（含 `Task 1` 正对照防自身空转）；矩阵以**等价合成样本**承载（可移植）
  - [x] SubTask 6.2: 对抗实验证明矩阵**非空转**：回退 R6/R7 任一条 → 对应用例 FAIL 且 rc≠0 → `T6_adversarial.py` 6 变异全部 `rc=1` 且目标 FAIL ≥1（M1/R6-A 2 项、M2/R6-B 6 项、M3/R6-C 2 项、M4/R7-C 8 项、M5/R7-A 2 项、M6/护栏 4 项）；**技能本体零改动**，变异仅 `%TEMP%` 副本
  - [x] SubTask 6.3: 红绿对照证据落 `.trae/documents/20260912_模块0_锚点净化结构增强.md` 新增 §5.5 → 因 §5.5~§5.8 已被 T2~T5 占用，实际落 **§5.9**（编号差异已登记）；证据 `T6_selftest.txt` / `T6_adversarial.txt` / `T6_adversarial.py`

- [x] Task 7: 状态收口与勘误（**直接执行并留证，中途不设人类闸门**——见 spec §十 请示策略）✅ 2026-09-13 闭合（判据 L1·L2·L3·L4·L5·L6 全通过；**未就效果类问题请示人类**）
  - [x] SubTask 7.1: SB-B 三项（F1/F2/F3）**直接重定性**：按 T2~T6 实测结果定「已闭合（保留登记）」或「继续悬置」并写明理由；结果落盘并登记（不送人类）→ **三项全部「已闭合（保留登记）」**：F1 本轮 grep 技能本体 `D≥3`/`D=2` **零命中**、F2 `purify_scan.py:761` 明写弃用占位符计数、F3 已就地订正表述；**SB-B 悬置解除**（结构增强 §5.10 / 7.1）
  - [x] SubTask 7.2: §7.1「模糊带宽窄」**直接重新定标**：按人类已确立原则执行，并说明对总验收口径的影响（不送人类）→ **三段式定标**：MUST/SHOULD 收窄不变 / 「不需要」闸门 A SKIP 不变 / **「不确定」MAYBE 有意放宽**；总验收硬线改「显著需净化零漏 + 每条 MAYBE 可指认实体」，**撤销 v3 隐含「阴性案例零 MAYBE」**（§5.10 / 7.2）
  - [x] SubTask 7.3: GN-004 勘误落盘共 **5 条** → ①②③ 指针化至 `波普尔之剑路由与证据强度收窄.md`（L34/L152/L2244）；④ 探针消融 3 损坏 **§8.6 就地标注**；⑤ §5.5.1「8」= `r_blocks[:8]` 显示上限 **就地标注**；规格 L3 写「4 条」与 7.3 写「5 条」的差异已如实登记（§5.10 / 7.3）
  - [x] SubTask 7.4: I-4/I-5/I-7 与 II-2/II-3/II-4 逐条给终态；**II-2（阈值去数值化）登记为「数值层维持冻结，交由下一轮净化实测回验」，本 spec 不改任何阈值** → 六条终态落 §5.10 / 7.4 并回填 note §五终态列（I-4 部分闭合+移交、I-5/I-7 移交、II-2 登记冻结、II-3/II-4 移交）
  - [x] SubTask 7.5: **四份**既有变更文档的未闭合项改为一行指针指向唯一台账 → T1 已落 4 处指针，本轮**核验仍有效**（进度note L111 / 技能升级 L360 / 结构增强 L125 / 瘦身与归档 L292 → note §五）

- [ ] Task 8: **触发评测 20 用例**（治 B1，三度遗漏）`[P]` ⚠️ **部分完成（未闭合）**：F1·F3 通过；**F2 未达成（推演待实证）** → 见下 SubTask 8.2
  - [x] SubTask 8.1: 编 20 用例：命中类 + 边界类 + **不命中类** → **命中 10 / 边界 5 / 不命中 5**（不命中含 coding N1·N2 / benchmark N3 / 单次 prompt 调优 N4 / 新建文档 N5）；落 `临时波普尔之剑行为记录0912.md` 新节
  - [ ] SubTask 8.2: 窗口化多样本采样（非确定对端），逐条记录触发/未触发 — ⚠️ **未达成**：每条做 3 次判定，但 **60/60 均为语义推演、实证=0**；GN-004 独立判「不满足『窗口化多样本采样』字面要求」→ **保持未勾**（III-1 不得记「已闭合」）；**不构成假闭合**（T8 显式标未闭合、checklist 未勾、台账未擅改）
  - [x] SubTask 8.3: 结果落 `.trae/documents/临时波普尔之剑行为记录0912.md` + 进度 note；手法状态如实标「推演待实证」直至回填案例 → 行为记录 +106 行（252,564→263,607 B）、note §六 +R-T8-1（既有 R-T2-1~R-T6-1 全在）；**手法状态如实标「推演待实证」**，未包装为实证

- [x] Task 9: 工程侧尾巴（V-5/V-6/V-7 + V-3/V-4）`[P]` ✅ 2026-09-13 闭合（判据 M1~M5 全通过；GN-004 = 警示放行，表格外移手法经逐字比对判定**可接受**）
  - [x] SubTask 9.1: **OV-1 处置（V-5/V-7）**：为 `AGENTS.md` / `README.md` / `current-note.md` 各留**基线快照** + 建立「入口类资产写前必留快照」纪律 → 落 `archive/assets/entry/baseline_20260913/`（含 `_SNAPSHOT_MANIFEST.md`）；纪律成文于 `20260912_模块0_锚点瘦身与spec历史归档.md` 新增节（A~F）；**主线程实测 AGENTS.md/README.md `cur==snap`（正文零改动）**
  - [x] SubTask 9.2: `current-note.md` **回填七字段**（V-6）——按 spec §四.1.1 **仅改七字段 + 归档路由表**，走 s0401 + 改前快照 → 行级 diff 仅 3 处（+「技能治理证据路由」节 + 七字段③④追加），**无越界改动**
  - [x] SubTask 9.3: 超长行压缩（V-3）→ f7 tasks **982→497**（实际压 **9 行**，任务说「约 6 行」，属**超集**已登记）/ s2-continuity/spec **818→520**（L104 残留 520 行**不在**明列目标内，已登记未动）/ S阶段缝接表 **816→477**；**AGENTS.md（897）不执行，已登记「移交（待人类授权后另批）」**；**`S阶段缝接表.md` S4.5 行 7 行内容 `snap==cur` → 零触碰**（主线程实测）
    - ⚠️ **S4.5 行 v5 零触碰**：该行修订已授权但**归 T18**（不属本 spec 的 T1~T11）→ 已逐行避让并独立核验
  - [x] SubTask 9.4: C4 `工程目录拓扑.md` 与 `AGENTS.md §5.3` 的 `geass`/`Geass` 口径**登记**（V-4）→ 磁盘实体核对得出更强结论：`工程目录拓扑.md` L28/L58 的 `geass/` 是「三族标准名全局统一」未覆盖的**残留**，磁盘与 `AGENTS.md §5.3` 均为 `Geass`；**仅登记未擅改**（裁决归人类，已给三选项）

- [x] Task 10: 工程侧批 4 + `s3a-power-control`（**必须用 T6 后的器械**）✅ 2026-09-13 闭合（判据 N1~N4 全通过；批 4a 主线程 + 批 4b subagent 经主线程独立核验 FAIL=0）
  - [x] SubTask 10.1: 用改后器械重跑 `s3a-power-control/spec.md`——原「F 高 → SKIP」理由已被实测 F̂=0.399 证伪，按判据应重评为 SHOULD；据此决定是否净化 → 实测 `F̂=0.399` / `R̂=0.018` / `L_max=1967` → **SHOULD**（原理由证伪）；据此净化；改后复跑 **SKIP** 且状态互打消解
  - [x] SubTask 10.2: 批 4：`s0-preparation ×3` / `s2-b-delegation ×3` / `s3a-power-control ×3` 的历史体量压缩（每批 ≤6 文件，落盘复核再进下一批）→ 批 4a 改 1（`s0/spec.md` 长行 + 闭合注记）、批 4b 改 3（`s3a` ×3；抽离归档 04/05/06 + 状态修正 + 长行压缩）
  - [x] SubTask 10.3: 各批体量对账（前/后字节与行数实测）+ 零丢失对账 → 合计 **234,323→204,624 B（−12.7%）** / lmax **1967→471**；**零丢失 23/23 命中**；证据 `archive/assets/skill/T10_final_reconcile.txt`

- [ ] Task 11: 交付前审查 `[V]` ⚠️ **部分完成**：T11.1 / T11.3 已闭合；**T11.2 人类裁决闸门 = 悬空（人类跳过）**
  - [x] SubTask 11.1: 主线程拉起 GN-004 交付前审查（完整上下文：本 spec 三件套 + 全部变更文档 + 技能进度 note + 各波快照）→ 结论 **警示放行（CAUTION-PASS），无 BLOCK/SOFT_BLOCK**；报告 `archive/assets/skill/T11_gn004_final_review.md`；其 O-2 观察项（note 中 OV-1 表述不一致）已就地修正，O-1（spec §七 初始态）转 T11.3
  - [ ] SubTask 11.2: 人类裁决（[V] 双重闸门，不因 GN-004 通过而免除）→ ⚠️ **未获取**：已按 `[V]` 触发 `AskUserQuestion`（交付批准 / H2 张力 / OV-1 裁定 / T8 补证 四问），**人类跳过该请示（视为不需要）→ 无裁定产生**。据此**不擅自代裁**，H2 / OV-1 最终裁定 / T8-F2 补证 三项维持「保留登记（未裁定）」，登记为**悬空请示**（rules-0 §四-6）
  - [x] SubTask 11.3: 回填 spec §七 三段交接与最终结果 → `spec.md` §七 改为「终态回填 2026-09-13」；§〇 `spec 状态` → 已执行、`冻结现状` → 解冻令已执行

## 执行顺序

```
T1
 ├─ T2 → T3 → T4 → T5 → T6 → T7          （同文件串行，不可并行）
 ├─ T8  [P]（独立，可并行于 T2~T5）
 └─ T9  [P]（独立，可并行于 T2~T5）
                    T6 ──→ T10            （T10 必须用 T6 后的器械）
 T6/T7/T8/T9/T10 ──→ T11 [V]
```

- 单批并行上限 **2**（rules-0 §四-4）；同文件任务一律串行。
- `[P]` 组：`T8 ∥ T9` 可同批（两者产物不相交：一个落 documents，一个落 archive/锚点）。
- **`[V]` 节点只剩一个 = T11**（人类裁定 2026-09-12「微调」：中途效果类裁决不请示）：
  - **T11**：闸门1 = GN-004 交付前审查；闸门2 = 人类裁决。**不因 GN-004 通过而免除人类裁决。**
- **T7 已降格为普通任务**（直接执行并留证，无人类闸门）。
- **GN-004 仍按 rules-0 §四-8 在关键检查点拉起**（T6 回归资产固化 + T2/T4 的脚本改动 = 关键检查点）——那是**独立审查**，**不是人类闸门**。
- **请示闸门总则**（spec §十）：仅「**关键裁决 / 最后（T11）/ 困惑点**」三类请示人类；其余（含一切效果类判断、档位定性、登记与勘误）**一律直接执行并留证**。

## Task → checklist 闭合判据映射

> 每个 Task 的**预定义闭合判据**显式锚定到 `checklist.md` 的节号（GN-004 F8）。

| Task | 对应 checklist 节 |
|---|---|
| T1 | A1·A2·A3·A4·A5·A6·A7 + B1·B2 |
| T2 | G1·G2·G2b·G2c·G3（+ A5 数值零改动） |
| T3 | D1·D2·D3 |
| T4 | H1·H2·H3·H4·H4b·H4c·H5 |
| T5 | E1·E2·E3 + I1·I2 + J1·J2 + K1·K2·K3·K4 |
| T6 | C1·C2·C3 |
| T7 | L1·L2·L3·L4·L5·L6 |
| T8 | F1·F2·F3 |
| T9 | M1·M2·M3·M4·M5 |
| T10 | N1·N2·N3·N4 |
| T11 | O1·O2·O3·O4·O5 |

## Task Dependencies

- T2~T7 依赖 T1（无快照不得改技能本体——冻结态唯一出口）
- T3/T4/T5 依赖 T2（同文件顺序写，且 T2 的块结构是 T4 对象键的实现基础）
- T6 依赖 T5（回归矩阵须覆盖全部新行为）
- T7 依赖 T6（SB-B 重定性需要 T2~T6 的实测结果）
- T8、T9 依赖 T1，不依赖 T2~T7
- **T10 依赖 T6**（不得用改前器械跑净化——否则沿用带病的判据）
- T11 依赖 T6/T7/T8/T9/T10 全部

## Subagent 执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| T1 快照与台账 | — | `general_purpose_task` | 快照目录 + 台账 §五 | **缺失**（Task 工具未回传可见 agent 标识符；本次派发为单次内联调用，无 previous_id） | 技能进度 note §五 | 无（纯新增，失败即无副作用） | 已完成（2026-09-12，判据 A1~A7 + B1~B2 全通过） |
| T2 F-A 层级聚合 | — | `general_purpose_task` | 改后 `purify_scan.py` + selftest 用例 | **缺失**（Task 工具未回传可见 agent 标识符；含网络中断前序与续跑两次内联派发，两次均无 ID） | `.trae/documents/20260912_模块0_锚点净化结构增强.md` §5.5 | T1 快照 | 已完成（2026-09-12，判据 G1·G2·G2b·G2c·G3 全通过；`selftest.py` rc=0；diff 与快照对照已留档 `T2_diff_snap_vs_cur.diff`） |
| T3 F-B 落点出口 | — | 主线程（非 subagent） | 改后 `purify_scan.py` + 档位回归对照 | **主线程（非 subagent）**——同文件串行改、须「一写一读」防丢更新，故内联执行（台账明许的内联项） | `.trae/documents/20260912_模块0_锚点净化结构增强.md` §5.6 | T2 完成点 | 已完成（2026-09-13，判据 D1·D2·D3 全通过；`selftest.py` rc=0；证据 `T3_grade_regression.txt` / `T3_console_diskcheck.txt` / `after_T3_{A,B,C}.json`） |
| T4 F-C per-object 极性 | — | `general_purpose_task` | 改后 `purify_scan.py` + 真互打/阴性对照证据 | **缺失**（Task 工具未回传可见 agent 标识符；单次派发，无 previous_id） | `.trae/documents/20260912_模块0_锚点净化结构增强.md` §5.7 | T3 完成点 | 已完成（2026-09-13，判据 H1·H3·H4·H4b·H4c·H5 通过；**H2 判「当前不可判定」**；GN-004 = 警示放行；`selftest.py` rc=0 / PASS 68） |
| T5 可审计性与口径 | — | 主线程（非 subagent） | 改后 `purify_scan.py` + `selftest.py`（含 T19）+ 三样本 default/legacy 对照 | **主线程（非 subagent）**——同文件串行改、须「一写一读」防丢更新，故内联执行（台账明许的内联项）；GN-004 独立审查已另行拉起 | `.trae/documents/20260912_模块0_锚点净化结构增强.md` §5.8 + `archive/assets/skill/T5_gn004_review.md` | T4 完成点 | 已完成（2026-09-13，判据 E1~E3·I1~I2·J1~J2·K1~K4 全通过；GN-004 = 警示放行，无 BLOCK/SOFT_BLOCK；`selftest.py` rc=0 / PASS 79） |
| T6 回归资产固化 | — | 主线程（非 subagent） | `selftest.py` 新增 T20（矩阵+护栏断言）+ 对抗实验器与留证 | **主线程（非 subagent）**——与 T5 同文件串行、须「一写一读」；GN-004 独立审查已另行拉起 | `.trae/documents/20260912_模块0_锚点净化结构增强.md` §5.9 | T5 完成点 | 已完成（2026-09-13，判据 C1·C2·C3 全通过；`selftest.py` rc=0 / PASS 100；对抗 6/6 命中） |
| T7 状态收口与勘误 | — | 主线程（非 subagent） | 结构增强 §5.10（重定性/重定标/5 条勘误/台账终态）+ note §五终态列 | **主线程（非 subagent）**——纯登记/勘误类、须多处一致回填 | 技能进度 note §二/§五 + 结构增强 §5.10 | T6 完成点 | 已完成（2026-09-13，判据 L1~L6 全通过；SB-B 悬置解除；**中途无人类闸门**） |
| T8 触发评测 | `[P]` | `parallel-sub-agent` | 20 用例与召回矩阵 | **缺失**（Task 工具未回传可见 agent 标识符；单次派发，无 previous_id） | `临时波普尔之剑行为记录0912.md` + note §六 `R-T8-1` | T1 完成点（与 T2~T5 无耦合） | **部分完成（未闭合）**：F1·F3 通过；**F2 未达成（推演待实证）** → III-1 维持未闭合；GN-004 = 警示放行、**不构成假闭合** |
| T9 工程侧尾巴 | `[P]` | `parallel-sub-agent` | 三份入口资产快照 + 超长行压缩 + 口径登记 | **缺失**（Task 工具未回传可见 agent 标识符；单次派发，无 previous_id） | `.trae/documents/archive/assets/entry/baseline_20260913/` + `20260912_模块0_锚点瘦身与spec历史归档.md` | T1 完成点（与 T2~T5 无耦合） | 已完成（2026-09-13，判据 M1~M5 全通过；GN-004 = 警示放行） |
| T10 工程侧净化 | — | `general_purpose_task`（批 4b；批 4a 由主线程内联） | 3 档归档 + 体量对账 + 零丢失对账 | **缺失**（Task 工具未回传可见 agent 标识符；单次派发，无 previous_id） | `20260912_模块0_锚点瘦身与spec历史归档.md` §批 4 结果 + `archive/assets/skill/T10_final_reconcile.txt` | T6 完成点 | 已完成（2026-09-13，判据 N1~N4 全通过；主线程独立核验 FAIL=0） |
| T11 交付前审查 | `[V]` | `GN-004` | 交付前审查记录 | **缺失**（Task 工具未回传可见 agent 标识符；单次派发，无 previous_id） | `archive/assets/skill/T11_gn004_final_review.md` + 本 spec §七 + note `R-T11-1` | T10 完成点 | **部分完成**：T11.1 GN-004 = 警示放行（无 BLOCK/SOFT_BLOCK）；T11.3 = 三段交接已回填；**T11.2 人类裁决 = 悬空（人类跳过，未代裁）** |

> 降级规则：若指定 `subagent_type` 不可用，须在台账记录降级路径并保持可追溯；`actual agent id` 缺失时须注明「缺失」及原因，禁止以状态描述替代。
