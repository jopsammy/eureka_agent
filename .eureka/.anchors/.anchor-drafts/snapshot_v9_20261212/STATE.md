# `eureka-promo-9films` · STATE.md（单一真相源 · 易变状态集中承载）

> **性质**：本文件是四锚的**状态单一真相源**。四锚（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`）**不再各自复述易变状态**，一律引用本文件。
> **为什么需要本文件**：v1→v4 四轮修正中，GN-004 反复抓到的硬阻断（HB-1 声明不唯一 / HB-2 交接状态互斥）根因都是**同一状态在五份文件各写一份，改一处漏四处**。本文件把易变状态收拢到一处，从结构上消除这类漂移。
> **纪律**：易变状态（版本号 / 拉起历史 / 计数 / 当前断面 / 接续入口）**只写本文件**；四锚中如需提及，写「见 `STATE.md §X`」而非复述数值。
> **本文件不承载**：判据定义（`spec.md §三`）、拓扑结构（`topology.md`）、任务清单（`tasks.md`）、证据映射（`checklist.md`）、过程留痕（`note.md`）。

## 一、版本与当前断面

| 字段 | 值 |
|---|---|
| 四锚版本 | **v8** |
| 建立日期 | 2026-12-09 |
| 单元三值 | **未闭合** |
| 当前断面 | **A1 成片 + B 组 prompt 收紧完成断面（v8）**：① **A1（01 片）已出成片**（`宣传物料/01_对内工程Review/final/01_对内工程Review.mp4`；编排审计 BLOCK 48→0；渲染 63 分片 7 轮 PASS；混音读回 I=−16.02 LUFS / TP=−2.65 dBTP；收口件 `A_GROUP_CLOSURE.md` / `PILOT_CONCLUSION.md` 在场）——**动作完成（闭合待验收）**，非闭合；② **B 组波次 1（05–09 prompt 收紧 + 零成本机判）已完成**（37 条可执行行 problems 67→0；37 条 dry-run 全 rc=0；`raw/` 零 mp4、新增仅 `sNN.dryrun.json`；key 扫描 hit=0）；③ **B0 真实样片已在场**（v8 新核：`宣传模块/out/b0_sample/raw/b0_s8_768p.mp4` + `raw/b0_s8.json` ok=true + `_shared/b0_report.md`），但 **U1（实出 1344×768 ≠ 16:9）/ U5（`spec.md §八` 音轨电平描述与实测不符）/ U6（伪文字合成层）仍 未闭合**，FC7 闭合未判；④ **D1 首片观察未完成**（GN-004 两次拉起失败；一次异主体复算叶产物已落盘但**不等于 GN-004 独立审查**）；⑤ **V2 未发生**。**待：V2 提呈（B0 报告已在场）+ A2–A4 放行待 D1 处置** |
| 人类 [V] | **V1 已发生**（依据 `FIXED_RECORD.md`「人类 V1 裁决」）/ V2 未发生 / V3 未发生 |
| Homura 固定 | **已执行**（`2026-12-10T01:45:11`，见 `FIXED_RECORD.md`；六件 MATCH ×6）。**v7 / v8 追加批均写入固定区六件 → 与 `fixed_manifest.json` 的 v6 指纹已不逐字节一致；两轮均不构成再固定（判定与理由见 §六）。`MATCH ×6` 自 v7 起仅为历史快照，不得再被当作「固定件与清单一致」的现行判据。** |

## 二、GN-004 独立观察拉起历史（唯一权威）

| 拉起 | task_id | 结果 | 硬阻断 |
|---|---|---|---|
| 首拉 | `ses_232jpeygqr3nbotj7ovuikhi` | `interrupted`（范围过大 / 过度思考；按人类指示收窄为「只看计划本身」） | — |
| 二拉 | `ses_cpqj4sr34cqilqbai7v26fwr` | `completed` | HB-1 伪并行/复算失败 · HB-2 矩阵↔冲突图矛盾 · HB-3 FC4 闭合信号不可满足 |
| 三拉 | `ses_bpl6e7bngjdvf7o4pqtagdvo` | `completed` | HB-1' FC11b 写面冲突+CP3 不可满足 · HB-2' MIS 与批次表互斥 · HB-3' 边型三重不一致 |
| 四拉 | `ses_sbhle6rm5f3x7kyrbs5l4oxo` | `completed` | HB-1 §五 并存两套互斥 MIS 块（声明不唯一） |
| 五拉 | `ses_sqt7ijec36s4hvxsc6nrddge` | `completed` | HB-1 声明不唯一（跨文件残留） · HB-2 交接状态互斥 |
| 六拉 | `ses_4aqygsz2aiz6sfwybjkkvvcs` | `completed` | HB-1 状态单一真相源未生效（四锚残留陈旧状态复述）+ SB-B 自证声明被同文件否证 |
| **D1 第二轮（A1 首片观察）· 首拉**（v8 追加） | `ses_h3lqmrvbmgrpqu6f3cvvwoy2` | **`failed`**（`EUREKA_NOT_READY` 执行面瞬态） | — （零反馈文本） |
| **D1 第二轮 · 二拉**（v8 追加） | **缺失** | **无最终 assistant 文本**（拉起方记录：未产出可采信反馈） | — （零反馈文本） |
| **D1 第二轮 · 换手降级叶（异主体，非 GN-004）**（v8 追加） | **缺失**（拉起方未回传；本文件不代填） | 产物已落盘（见下「降级登记」） | — |

**D1 工作包三值** = **未闭合**；**批次级状态** = `进行中`。

**D1 第二轮降级登记（v8 追加 · 语义降级，不得按 GN-004 采信）**：

- **两次 GN-004 拉起均未产出反馈文本**（首拉 `EUREKA_NOT_READY`；二拉无最终 assistant 文本）；按失败处置**换手降级为 `general` 异主体叶**做「独立复算」。
- **降级产物实测在案**（本文件实测磁盘，非采信自述）：`宣传物料/_shared/gn004_feedback/` 目录**存在**，含 `obs_a1_indep_verify.py`（46,045 B）/ `obs_a1_indep_readings_meta.json`（49,999 B）/ `obs_a1_indep_readings_pixel.json`（64,000 B）/ `frames_recheck/` 10 张 PNG / `_logs/` 32 件；mtime 区间 `2026-12-12 05:22–05:24`。**无任何 `.md` 反馈件**（即无 GN-004 反馈正文）。
- **语义边界（关键）**：该脚本首部自述「**异主体；不等于 GN-004 独立审查**」→ 其读数**只能**作「异主体复算读数」，**不得**计入 §二 GN-004 拉起历史，**不得**据此判 D1 完成或放行 A2–A4。
- **主线程读数并列登记（不静默择一）**：主线程报「`gn004_feedback/` 目录不存在、零落盘」；本文件实测为「目录存在且 05:22–05:24 落盘 4 类产物」。两读数并列；磁盘实体支持后者；前者成因（核查时点早于落盘 / 路径拼写 / 其他）**未证实，不作归因**。以磁盘实体为准的**唯一结论**：**产物在案，但 GN-004 反馈不在案** → D1 仍然 `未完成`。
- **本段不宣称任何闭合**：D1 三值仍 `未闭合`；A1→D1→A2–A4 的拓扑硬门**未放行**（A2–A4 零触碰）。

**D1 精确状态（v8.1 细化，替代上文「未完成」的单一口径）**：

> **口径原文**：**D1 = 「观察实质已发生（产物在案）+ 结论陈述层缺失」；三值仍 `未闭合`**。理由：产物证明观察动作真实发生，但**结论层（含硬阻断 / SOFT_BLOCK 声明与逐项三值）缺失** ⇒ **不具备放行 A2–A4 的依据**。

- **缺什么（逐项）**：一份 `.md` 结论文档，至少含 ① 观察范围（被审产物清单与版本）；② 逐项三值结论（PASS / FAIL / BLOCKED / UNDECIDABLE）；③ 硬阻断清单；④ SOFT_BLOCK 清单；⑤ 与 A 组自报的差异说明。**现存件无一条满足**（`gn004_feedback/` 下零 `.md`）。
- **为何「实质已发生」而非「未发生」**：三份读数件（`*_meta.json` 27 项 / `*_pixel.json` 像素段）+ 10 张抽帧 + 32 份外部命令日志（`ffprobe_final` / `ffprobe_film` / `loudnorm_final` / `showinfo_01..10` / `extract_01..10`）**均为观测动作的直接产物**，且读数可复算（本文件 §三「异主体复算读数」一行为其摘录）。
- **两条实质发现（v8.1 新增，比「未完成」这一结论更重要；详见 `checklist.md §二` A1 行与 `note.md §四 审查记录`）**：
  - **C-1 · `j1.hard_unsupported_count = 1`**：节点 `t_s12_01`（S12，上屏「打包待办 · 长尾待收敛」）`cjk_chars_missing=["长"]` / `cjk_runs_not_verbatim=["长尾待收敛"]` / `hard_missing=true`；另 3 条 `soft_run_only`（`t_s4_01` / `t_s4_02` / `t_s13_02`，`hard_missing=false`）。**性质 = PARTIAL（语义有源 / 逐字无源，修辞文案），不是无源捏造**。
  - **C-2 · `forbidden_scan.near_miss_normalized`**：节点 `t_s11_01`（S11，上屏「删掉「审查结论」字段」）`hit_count=0`（合法未命中），near-miss 指向 `forbidden.txt:82` = `审查_结论`（带下划线写法，为**不误伤**该合法叙事）。**性质 = FC11 覆盖缺口（判据层边界），非越界**。
- **处置纪律（三条禁令）**：**不得**据此改上屏文字（改文案 = 改口径，越权）；**不得**据此判任何 FC 闭合；**不得**据此改判据。三条均**列待人类裁定**（见 §四 未闭合残差）。

## 三、权威计数（四锚不得另立数值）

| 项 | 权威值 | 落点 |
|---|---|---|
| 闭合判据总数 | **17**（FC0 / FC1 / FC2 / FC3 / FC4 / FC4b / FC5 / FC6 / FC7 / FC8 / FC9 / FC10 / FC11 / FC11b / FC12 / FC13 / FC14） | `spec.md §三` |
| 工作包总数 | **20**（D1 / G1–G4 / A0–A4 / B0–B5 / C1–C2 / D2 / D3） | `topology.md §三` |
| 检查点总数 | **10**（CP0 / CP0b / CP1a1 / CP1a2 / CP1b / CP1c / CP2 / CP3 / CP4 / CP5） | `checklist.md §三` |
| 对照物项数 | **17**（v5 新增 `STATE.md`；v7 追加 `g4_closure/AUTHORITY.md` 与 `g2_closure/synthesis/CONTRACT_plate_v1.md`；**v8 追加 `_shared/b0_report.md`**，纳入理由与「不纳入 `PILOT_CONCLUSION.md`」的理由见 `checklist.md §五`） | `checklist.md §五` |
| 重开条件条数 | **15**（`topology.md §十三` 与 `checklist.md §四` 两处必须逐条一致） | 两处 |
| 有效 MIS 声明 | **MIS-0(1) / MIS-1a(6) / MIS-1b(2) / MIS-2(1) / MIS-3(8) / MIS-4(1) / MIS-5(1) = 20** | `topology.md §五` |
| 波次 1 理论最大独立集 | **7**（不含 G1）；实际取 6（G1 前置性 > 独立集大小，已归因） | `topology.md §五` |
| 锚点文件件数 | **6**（`STATE.md` / `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`） | 本目录 |
| `facts.md` 条目数 | **195** —— **v8 复核为权威读数**：按 id 行计数 `FACT 45 / NUM 46 / TERM 28 / SIM 43 / SIGN 4 / RULE 29 = 195`，与 `indep_audit` 23:15:47 快照、异主体复算件 `facts_md.entries=195` **三方一致**。旧读数 **194**（`prep/assertions/run_final_20261210T151118Z` 运行期实读）**降级为历史读数**（差异成因未归因；不再并列作权威） | `_shared/facts.md` + 三处读数 |
| `forbidden.txt` 机读串数 | **54**（上屏命中 0；`api/PLAN.md` 命中 77 条全部已登记、`unregistered = 0`） | `_shared/forbidden.txt` + `prep/STATUS.md §三` |
| 9 片准备包件数 | **71 / 71**（A 类 7 件 / B 类 9 件 / 08·09 各 10 件；`case_items_present.py` `problems = 0`） | `_shared/prep/STATUS.md §二` |
| plate 字段数 | **11**（必填 2 = `kind` / `path`；缺省 9） | `engine/docs/INTERFACE.md §13.1` |
| 独立盲复算 | verdict **13 项 `PASS`**（A2 / A3 / A4 / B5 / B6 / B_crosscheck / C7 / C8 / C9 / D10 / D11 / D3 / E12）＋ readiness 9 片；**B6 附登记例外**（片尾署名 0.3s/词 依赖 `rhythm.md §六` 豁免，§七#1 待人类确认）；**blocking gaps 11 条（G1–G11）** | `_shared/indep_audit/INDEP_AUDIT_SUMMARY.json` |
| 波次 1 结构宽 / 实际宽 | **6 / 4** | `topology.md §五` |
| 波次 3 结构宽 / 实际宽 | **8 / 5** | `topology.md §五` |
| **01 成片对象读数**（v8 追加） | **`h264` / 1920×1080 / 30fps / `nb_frames=1890` / `duration=63.000000` / 2,931,443 B / sha256 `6fc950338b7f1608eedc3568ab76d8863d705ff25fab35284efb63b360052d13`**；分片 **63 片 × 30 帧**；混音读回 **I = −16.02 LUFS / TP = −2.65 dBTP / LRA = 3.9** | `宣传物料/01_对内工程Review/final/01_对内工程Review.mp4` + `render/plan.json` / `state.json` + `render/audio/audio_report.json` |
| **05–09 prompt / dry-run 读数**（v8 追加） | **可执行行 37**（5 片：05=6 / 06=7 / 07=7 / 08=8 / 09=9）；`cjk=0` / `digits=0` / `frozen_clause=37/37` / `problems=0`（改前 `problems=67`、`frozen_clause=0/37`、`digits=2`）；37 条 dry-run `rc=0` / `ok=true` / `dry_run=true` / `16:9` / `768P`；`raw/` 新增仅 `sNN.dryrun.json` **37 件**、`mp4=[]`；key 扫描 `scanned_files=641` / `hit_count=0` | `宣传物料/0{5..9}_*/prep/b_group_{prompt_rawfp_sk,dryrun}_report*.json` + `B_GROUP_CLOSURE.md` |
| **异主体复算读数**（v8 追加 · **非 GN-004、不得计入 D1**） | shards 63 / `DONE` 63 / mp4 63 / `residual_frame_files=0`；`facts_md.entries=195`；`forbidden terms=54` / hit 0；`text_manifest` **23 节点 / 无 `plates` 键**；loudness `−16.02 / −2.65 / 3.90` | `_shared/gn004_feedback/obs_a1_indep_readings_meta.json` + `_pixel.json` |

> **MIS 名称纪律**：`MIS-3a` / `MIS-3b` 是 **v2 已废弃**的拆法（曾把波次 3 拆 7+1）。**v3 起统一为 `MIS-3 = 8 点`**。历史文档引用 `MIS-3a` / `MIS-3b` 一律视为**变更区归档内容**，不得出现在活动正文。

## 四、接续入口（唯一权威）

**已完成（历史，不重复执行）**：D1 六拉（`ses_4aqygsz2aiz6sfwybjkkvvcs`）→ **V1 已发生** → **Homura 固定已执行**（`2026-12-10T01:45:11`）→ 波次 1（P1a1 / P1a2 / P1b）与 9 片准备包**已交付证据**（三值仍 `未闭合`，待主线程验收 + 人类裁决，见 §一 与 `checklist.md §三`）。**v8 追加已完成批**：A1 成片（动作完成，闭合待验收）+ B 组波次 1 prompt 收紧（动作完成，闭合待验收）+ B0 真实样片（已在场，U1/U5/U6 未闭合）+ 异主体复算（**非 GN-004**，不得计入 D1）。

**当前下一步（按序，唯一权威）**：

1. **V2 全量预算与档位裁决**（人类闸门，**仍未发生**；但**输入已备**）：B0 真实样片已在场（`宣传模块/out/b0_sample/raw/b0_s8_768p.mp4` 2,038,819 B / `raw/b0_s8.json` `ok=true` / `_shared/b0_report.md` 20,187 B，mtime `2026-12-11 10:04`）——**v8 更正**：v7 本节原写「B0 样片**未跑**」，与磁盘不符，旧表述见 §六。05–09 成本仍为线性估算（**未实测**）。V2 提呈前建议先由人类给出本轮**两条待裁口径**的处置（U1 画幅 / U5 风险描述，见 `checklist.md §五` 与下文「未闭合残差」）。**V2 未发生前不得真跑 05–09。**
2. **D1 处置（A2–A4 放行门，v8 唯一权威下一步；v8.1 口径细化）**：**D1 精确状态 = 「观察实质已发生（产物在案）+ 结论陈述层缺失」，三值 `未闭合`**（见 §二）。候选路径（**须主线程 / 人类裁，本文件不自行择一**）：(a) **补齐结论层**——由主线程决定由谁（GN-004 再拉 / 异主体叶收口 / A 组 lead）产出那份 `.md` 结论文档（观察范围 + 逐项三值 + 硬阻断清单 + SOFT_BLOCK 清单 + 与 A 组自报的差异说明）；(b) **显式登记语义降级**——以「异主体复算 + 人类目视成片」替代 D1，并在 `checklist.md CP2` 与 `tasks.md` 写明「D1 结论层未产出、以降级替代」，**不得写成 GN-004 通过**；(c) 挂起 D1、A2–A4 保持零触碰。
3. **05–09 API 调用（V2 之后）**：`宣传物料/05_*/ … 09_*/api/COMMANDS.md` 已就绪且 **100% 带 `--dry-run`**；v8 新增零成本机判证据：**37 条可执行行 dry-run 全 `rc=0` / `ok=true` / `16:9` / `768P`**、`raw/` 零 mp4（见 §三）→ **真跑的唯一剩余前置 = V2**。
4. **02–04 MG 动画编排与渲染**：唯一入口 `宣传物料/_shared/prep/render_entry.md`；**v8 可复用基线** = 01 片已跑通的节奏（63 分片 × 30 帧 / 7 轮全 PASS / 210 帧片在 `--rss-limit-mb 1024` 下 `resource_rss_high` BLOCKED、峰值 `child_rss_mb_max = 1250.062 MB`）。01 已完成，**不再列为本步对象**。
5. **08 / 09 成片后异主体 FC11b 判读**：抽帧 ≥6 帧 + 逐帧留痕，落各片 `review/`（现只有模板）。
6. **D2 盲复算 → V3 签收 → 主线程 G2 closeout**。注：`_shared/indep_audit/**` 已完成**准备层**独立盲复算（verdict 见 §三），**不等于** D2 / FC11——9 片仅 01 有 `final/*.mp4`，其余无成片可核。

**未闭合残差（不静默）**：C1 的 `≥86` vs `≈79（74–86）` 差异待人类裁决；`FACT-008` 署名模型 ID 待呈人类裁决；`FACT-041/042` 的 FC10 闭合归 C2 + 主线程；`04:158` 的 `+51.4%` 等 `NUM-` 条目缺口归 G1 侧；08 竖版 9:16 画幅口径待裁决；`plate_pipeline --phase=main` 在适配器默认 `--rss-limit-mb 1024` 下 BLOCKED（既有环境条件，见 `engine/docs/INTERFACE.md §14.5`）。

**v8 追加残差（逐条不静默，全部 `未闭合`）**：

- **B0-U1**：AI 样片实出 **1344×768（7:4）非 16:9**，源片无 SAR/DAR → `b0_driver_v2.py` 的 `is_16_9` 断言 FAIL。**待裁两选项**：① 接受 7:4 源 + `plate.fit="cover"` 裁切（1344×768→16:9 需 1344×756）；② 改请求 / 改判据并重跑（重跑 = 新增付费动作，须人类裁决）。
- **B0-U5**：`spec.md §八`「AI 音轨电平极低（−42 / −51 dBFS）」与实测（`mean −14.1 dB / max −0.5 dB`）**不一致** → **待人类裁决是否按实测更新该风险描述**（定形面，Homura 不改正文；已在 `spec.md §十三` 登记）。
- **B0-U6**：AI 底板伪文字风险——prompt 侧已在 B 组收紧，**合成层 `hide_nodes` / 遮罩 / 选镜 + 成片后抽帧目视未做**。
- **B0-U9 / U10**：FC7 未闭合；B0 报告的**独立复核未发生**（判断部分由 V2 人类目视承接）。
- **D1 未完成**（见 §二）：A1→D1→A2–A4 硬门未放行；A2–A4 零触碰。
- **A1 判据未判**：FC6 / FC14 的证据已齐至「可核」程度（成片 / manifest / 编排审计 / 混音读回），但**闭合归主张者 + 人类裁决**，本文件不判。
- **9 片成片进度 = 1/9**：v8 复核 `宣传物料/0*/final/*` **仅 01 有件**；02–04 / 05–09 均无 `final/*.mp4`。

**v8.1 追加待裁项（两条，来自 GN-004 独立复算读数；三条禁令同附）**：

- **C-1 · J1 判据粒度未裁定（`hard_unsupported_count = 1`）**：`gn004_feedback/obs_a1_indep_readings_meta.json` 的 `j1` 报节点 `t_s12_01`（S12 / 上屏「打包待办 · 长尾待收敛」/ `facts=[RULE-012, NUM-022]`）`cjk_chars_missing=["长"]`、`cjk_runs_not_verbatim=["长尾待收敛"]`、`hard_missing=true`；另 3 条 `soft_run_only`（`t_s4_01` / `t_s4_02` / `t_s13_02`，`hard_missing=false`）。**待裁**：J1 原文「必须能在口径表中点到条目」应读作「**按 facts id 存在性**」（则 A 组 `facts_map.md` G-9「23 行 / 23 节点 / 失配 0」成立）还是「**逐字可回源**」（则 C-1 为缺口）。**定性（不作裁定）**：PARTIAL（语义有源 / 逐字无源，修辞文案），与 G 组独立盲复算「27 抽查 7 PARTIAL / 0 UNSUPPORTED」同源，**不是无源捏造**。
- **C-2 · FC11 覆盖缺口（`near_miss_normalized = 1`）**：`forbidden_scan` 报节点 `t_s11_01`（S11 / 上屏「删掉「审查结论」字段」）`hit_count=0`（合法未命中），near-miss 指向 `forbidden.txt:82` = `审查_结论`（带下划线写法，为不误伤该合法叙事而设）。**待裁**：是否补一条归一化扫描规则，或接受该边界并在 `forbidden.txt` 注释中显式声明。**非越界**。
- **三条禁令（对 C-1 / C-2 同时生效）**：**不得据此改上屏文字**（改文案 = 改口径，越权；`宣传物料/01_对内工程Review/**` 本轮零触碰）；**不得据此判任何 FC 闭合**；**不得据此改判据**。裁定权在人类 / 口径 owner。

## 五、失败模式复盘（避免重复踩坑）

| 轮次 | 手法 | 失败原因 |
|---|---|---|
| v1→v3 | 手工 patch 替换 | 改一处漏三处；replace 边界算错导致旧块残留 |
| v4 | 整节重建 + 写后校验 | 解决了单文件内部一致性，但**跨文件状态复述**仍会漂移 |
| v5 | 单一真相源（本文件） | 建立了 `STATE.md`，但**四锚未彻底改为引用**——六拉 HB-1 判定「未生效」 |
| **v6** | **单一真相源 + 写后机械校验强制** | 四锚所有易变状态改为引用 `STATE.md`；自证声明全部移除；`STATE.md` 自身纳入对照物清单 |
| **v7（执行期）** | **多叶并行 + 组级 lead 分包 + 适配器唯一入口** | **`model_stream_stalled` 高发**：单叶承担「大体积读取 + 长 prompt + 边想边写」时，单包体积过大 / prompt 过长触发停滞（本轮 10 个 `task_id` 失败，逐字见 `tasks.md §4.3`）；另有 **1 次「捕获式红先证」导致适配器看不到 FAIL**（红的 rc 被脚本吞掉 → 适配器判成非红）|
| **v8（执行期 · B 组）** | 组级 lead + 片叶 + 收口补齐叶 | **`model_content_filtered` / `model_content_filfiltered`（provider 内容审核）**：B 组前任 lead 在**写收口文档阶段** ~10.8s 即断（`ses_z5vndbajffephrefzvwhgsca`）；前任 07 片叶同类（类别名来自 `prompt_tighten_diff_07b.md` 抬头自报，**未独立核实**）。**与既有 `model_stream_stalled` ×10 不同类别，不合并归类**。处置 = 收口文档**避免逐字罗列敏感词**，改引用式表述（`forbidden.txt:行号` / 机读串 54 条 / `registered_terms` / `frozen_en` 字段 / `见 <文件>:<行号>`） |
| **v8（执行期 · D1）** | GN-004 拉起（观察 A1 首片） | **连续两次未产出反馈**：① `EUREKA_NOT_READY` 执行面瞬态（`ses_h3lqmrvbmgrpqu6f3cvvwoy2`）；② **无最终 assistant 文本**（`task_id` 未回传）。处置 = **换手降级为 `general` 异主体叶**；产物落 `_shared/gn004_feedback/`，脚本首部自述「异主体；不等于 GN-004 独立审查」→ **须登记语义降级**，不得据此判 D1 完成或放行 A2–A4 |

**纪律（由失败换来）**：
1. **不自证**：不在锚点中写「已修 / 零命中 / 校验通过 / 全清」这类自证声明 —— 这类声明会被后续修改否证，成为假闭合温床。校验结果由**外部机械脚本**或 **GN-004** 产出，不写进锚点正文。
2. **不自我勾选独立复算项**：凡「独立复算 / 独立核对 / 三向映射」类自检项，一律 `- [ ]` 未勾选，须 GN-004 确认。
3. **改状态只改本文件**：版本号 / 拉起历史 / 计数 / 断面 / 接续入口只在本文件改；四锚引用。
4. **大包必拆**（v7 新增，源自 `model_stream_stalled` 高发）：单叶读取体积大 / prompt 长 → **换手 + 拆原子包 + 先落盘再思考**；不把「读全部 + 想全部 + 写全部」压给一个叶。
5. **红先证不得被捕获**（v7 新增）：红跑必须让「失败」冒到适配器可见的返回码层（`rc` / case 判定），**不得在脚本内 try/except 吞掉后自行打印 FAIL**——否则适配器看到的仍是「非红」，红先证名存实亡。
6. **固定区追加须登记**（v7 新增）：在固定区做 append 追加后，`fixed_manifest.json` 的旧指纹**必然失效**；须在本文件显式登记「已追加、待再固定」，**不得让人误以为旧 MATCH 仍然成立**。
7. **失败类别不得合并**（v8 新增）：`model_content_filtered` / `model_stream_incomplete` / `model_stream_stalled` **各记各的**——本文件只登记类别与读数，**不推断根因、不合并归类、不以任一类别为闭合依据**。
8. **降级必须留语义**（v8 新增）：把 GN-004 的活交给 `general` 叶时，产物头部必须自述「异主体；不等于 GN-004 独立审查」，且本文件 §二 **单列一行**；降级产物在后续引用中**不得**被当作 GN-004 反馈。
9. **磁盘优先于自述**（v8 新增）：凡「跑没跑 / 有没有」类判断，一律以磁盘实体为准（文件在场 + `ffprobe`/JSON 读数），不采信任何一方的口头读数；两读数冲突时**并列登记**，不静默择一。

## 六、v7 写入登记与「是否构成再固定」判定

| 项 | 值 |
|---|---|
| 本轮写入者 | Homura（状态管理者 / 治理族），主线程点名 |
| 写入性质 | **append-only 追加批**（四锚各自变更区 + `tasks.md §二/§四/§七` 标注 + `checklist.md §三/§五` 状态与清单 + 本文件数值） |
| 写入时点 | 2026-12-10（v7） |
| 事实基准 | 逐项落 `tasks.md §4.3` 台账 / `checklist.md §五` / 本文件 §三；**不采信任何执行方自述结论** |
| 三值影响 | **无**：单元三值仍 `未闭合`；本轮**未把任何工作包标为「已闭合」**（G1/G2/G3/G4/A0/C1/C2 与 9 片准备包只标「动作完成（闭合待验收）」） |
| **是否构成再固定** | **不构成**。理由：① 再固定的定义是「以新 generation 重新提呈 + 人类明确授权 + 全量指纹复核落 `fixed_manifest`」；本轮既无新授权、也无新的提呈动作，只是同一 generation 内的**执行期状态同步追加**；② 六件字节已变，故 v6 的 `MATCH ×6` 只能作为**历史快照**引用，**不得**再被当作「固定件与清单一致」的现行判据；③ 按 `FIXED_RECORD.md §四-3` 的同一口径，改动固定件内容属「新 generation 的再固定」，须重走提呈 / 授权。 |
| 待办 | **草案已更新，待下次固定**：如主线程/人类需要「固定件与清单重新一致」，须显式授权再固定（并说明是否同时同步 `.eureka/specs/eureka-promo-9films/` 草案区——本轮**只写固定区**，草案区保持 v6 原字节）。 |

### 6.2 v8 写入登记与「是否构成再固定」判定（2026-12-12）

| 项 | 值 |
|---|---|
| 本轮写入者 | Homura（状态管理者 / 治理族），人类指令「拉起 Homura 执行现状对齐」 |
| 写入性质 | **append-only 追加批** + **4 处「易变状态复述 → 引用」的收敛改写**（逐处旧表述引文见下） |
| 写入时点 | 2026-12-12（v8） |
| 改前快照 | `.eureka/.anchors/.anchor-drafts/snapshot_v8_20261212/`（六件 + `FIXED_RECORD.md` + `fixed_manifest.json` 逐字节副本 + `SNAPSHOT_MANIFEST.json`；`STATE.md` 改前 sha256 `d4777c16…a12f`、`tasks.md` `c6843be0…0ada`、`checklist.md` `4db2d5ac…8f50`、`spec.md` `59264ced…092e`、`topology.md` `6a10040e…e9e81`、`note.md` `df4f699e…f3a`） |
| 事实基准 | **Homura 独立读盘实测**（不复用任何一方观测值）：成片 `ffprobe` + sha256；`choreo_audit_*.json` 级别计数；`plan.json`/`state.json` 分片与轮次；`audio_report.json` 回读；`text_manifest.json` 键集；B 组 5 份 report JSON；`ALL_AGG` 复算（`sha256(relpath\|bytes\|sha256\|mtime_ns)` = `5192c0f2…662e`，可复现）；`facts.md` 按 id 行计数 = 195；`forbidden.txt` 机读串计数 = 54；`b0_sample/raw/b0_s8_768p.mp4` `ffprobe`（1344×768 / 24fps / 158 帧 / 6.583s / SAR·DAR=null） |
| **本轮修正的锚点–磁盘不符（3 处，均为「陈旧读数」而非判据变更）** | ① `STATE §四` 旧写「B0 样片**未跑**」→ 实测 B0 真实件已在场（详见上文 §四 第 1 条与 `checklist.md CP1a2`）；② `checklist CP1a2` 旧写「无真实 mp4 / `--json`，无 `_shared/b0_report.md`」→ 三件均在案；③ `note.md` / `tasks.md` 中 `194` vs `195` 与 `71/71` 等**计数复述**改为引用 §三（旧表述引文见各文件变更区） |
| 三值影响 | **无**：单元三值仍 `未闭合`；**本轮未把任何工作包 / FC / 检查点标为「已闭合」**（A1、B 组波次 1、B0 样片一律标「动作完成（闭合待验收）」或「未闭合」） |
| **是否构成再固定** | **不构成**（与 v7 同口径）。理由：① 再固定 = 「新 generation 重新提呈 + 人类明确授权 + 全量指纹复核落 `fixed_manifest`」；本轮无新授权、无新提呈，仅同一 generation 内的执行期状态同步；② 六件字节已再次变化 → **v6 的 `MATCH ×6` 自 v7 起即仅作历史快照引用**，本轮进一步确认它**不得**再被当作「固定件与清单一致」的现行判据；③ 按 `FIXED_RECORD.md §四-3` 同一口径，改固定件内容属「新 generation 的再固定」。 |
| 待办 | ① **草案区口径待主线程裁**：`.eureka/specs/eureka-promo-9films/` 草案区是否同步 v8（本轮**只写固定区**）；② 若需「固定件 ↔ 清单」重新一致，须人类显式授权再固定。 |
| 本轮**未改动** | 判据定义（FC0–FC14 共 17 条）/ J1–J9 / `[V]` 节点 / 红线 / 拓扑结构 / 独立集 / 宽度声明 / 输入输出契约 / 重开条件语义 —— **零改动**（`spec.md §十三` 与 `topology.md §十四` 各自登记）。 |

### 6.3 v8.1 补登记批（2026-12-12 续接轮）

| 项 | 值 |
|---|---|
| 本轮写入者 | Homura（状态管理者），主线程复核后指派**三项必补登记** |
| 写入性质 | **append-only 补登记**（无改写；唯一「替换」为 §二 D1 降级登记段中一处措辞精化，旧表述已在同段内保留「未完成」原始判定并给出精确替代口径） |
| 改前快照 | `.eureka/.anchors/.anchor-drafts/snapshot_v8_1_20261212/`（六件 + `SNAPSHOT_MANIFEST.json`；`STATE.md` 改前 sha256 `589e6d3f…b72c`、`tasks.md` `9d76e1b9…e92e`、`checklist.md` `ed9e37b7…f745`、`note.md` `0e41b447…4f87`、`spec.md` `34587b54…26b0`、`topology.md` `032057ce…8c6`） |
| 三项补登记 | **A** Homura 本轮 `task_id`（`ses_clxp6br6kwxpz4xfkbuvucdk`，由拉起方提供）逐字回填 `tasks.md §4.3.1`；**B** D1 精确状态由「未完成」细化为「**观察实质已发生（产物在案）+ 结论陈述层缺失**，三值仍 `未闭合`」，落 `STATE §二` / `§四` + `checklist §二 D1 行` / `§三 CP2`；**C** GN-004 独立复算两条实质发现 **C-1**（`j1.hard_unsupported_count=1`）/ **C-2**（`forbidden_scan.near_miss_normalized=1`）落 `checklist §二 A1 行` + `note.md §四 审查记录` + `STATE §四` 待裁清单 |
| 三值影响 | **无**：单元三值仍 `未闭合`；D1 / CP2 / A1 / 全部 FC **一律未判闭合** |
| **是否构成再固定** | **不构成**（同 v7 / v8 口径）。六件字节再次变化 → v6 的 `MATCH ×6` 仍仅作历史快照；再固定须新 generation + 人类显式授权 + 全量指纹复核落 `fixed_manifest`。 |
| 本轮**未改动** | 判据 / 拓扑 / 检查点闭合值 / 上屏文字 / `宣传物料/**` 任何产物 —— **零触碰**。 |
