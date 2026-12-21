# `eureka-promo-9films` · STATE.md（单一真相源 · 易变状态集中承载）

> **性质**：本文件是四锚的**状态单一真相源**。四锚（`spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`）**不再各自复述易变状态**，一律引用本文件。
> **为什么需要本文件**：v1→v4 四轮修正中，GN-004 反复抓到的硬阻断（HB-1 声明不唯一 / HB-2 交接状态互斥）根因都是**同一状态在五份文件各写一份，改一处漏四处**。本文件把易变状态收拢到一处，从结构上消除这类漂移。
> **纪律**：易变状态（版本号 / 拉起历史 / 计数 / 当前断面 / 接续入口）**只写本文件**；四锚中如需提及，写「见 `STATE.md §X`」而非复述数值。
> **本文件不承载**：判据定义（`spec.md §三`）、拓扑结构（`topology.md`）、任务清单（`tasks.md`）、证据映射（`checklist.md`）、过程留痕（`note.md`）。

## 一、版本与当前断面

| 字段 | 值 |
|---|---|
| 四锚版本 | **v11** |
| **当前断面（v11 · 最新）** | **状态推进断面（2026-12-19）**：人类指令「除打包编译与黄金基线外全部支线闭合（含人类活测座签装修完成）」→ 单元三值由 `未闭合` 推进为 `已闭合`；按既有 fixed 协议再固定 v10→v11（人类显式授权；主线程点名 Homura）。仅状态段推进，判据/历史不改。 |
| 当前断面（v10 · 历史，已被上格 v11 取代） | **锚点–磁盘不符对齐断面（v10 · 勘察时点快照 `2026-12-12 20:50:08–21:05:42`，非终态）**：① **9 片成片进度由 v9 记的 1/9 更正为实测 3/9**——`01` / `02` / `03` 三片 `final/*.mp4` 在案，`04`–`09` **无 `final` 目录**（逐片 `final` 目录列举，磁盘优先）。② **A2（02 片）/ A3（03 片）成片已出**（读数见 §三「v10 追加读数」行）→ 二者一律标 **「动作完成（闭合待验收）」**；**FC6 / FC14 / FC4b / FC11 闭合未判**。③ **01 片 v1.2 准备件已部分落盘**（`scene.spec.json` 51,423 B / 8 镜 / 1800 帧 / 60.0 s；`text_plan.md` 3,940 B），但 **`idea.md` / `shots.md` 仍旧版**、旧 `render/`（63 分片 / `plan.json` `total_frames=1890`）与旧成片**未归档**、**无 `_archive*` 目录** → **新 spec 1800 帧 vs 旧 plan 1890 帧口径不一致**（见 §四「v10 追加接续入口」）。④ **B 组零成本批实测：05 已完成 / 08 已完成 / 09 已完成 + 独立复核 v2 / 07 未开始 / 06 未开始**（v9 记「05/08 只落改前快照、写面目标未改」**与磁盘不符**；旧表述见 §四 v9 残差，原文保留）。⑤ **V2 仍未发生** → 05–09 真跑仍被挡。⑥ **D1 未重拉 GN-004**，三值零变化。⑦ **主线程本轮 5 路并发委派写面在勘察时点仍在变动** → 本断面为**时点快照**，不得当作终态 |
| 当前断面（v9 · 历史，已被上格 v10 取代） | **03 片 idea v2 已批准并落盘断面（A3 准备件 v2）**：① 人类 **2026-12-12 批准** `宣传物料/03_对外_技术用户/idea_v2.md`（裁决逐字「批准。落盘。更新好所有文件，使得下一手主进程重新阅读文件后可以正确推进03篇」）→ **03 片唯一方案源 = `idea_v2.md`**；旧 `idea.md` 仅存档（顶部加 1 行指针，**正文逐字节未改**）。② **准备件已落 v2**：`scene.spec.json`（13 镜 / 2490 帧 / 247 节点；读数见 §三）、`text_plan.md`（32 行）、生成脚本 `render/scripts/gen_scene_spec_03.py`（幂等）；旧件全套归档 `03_对外_技术用户/_archive_v1/`；文档三件同步（`shots.md` / `README.md` / `checks/README.md`）；引擎事实 append `INTERFACE.md §15` / `§16`（**引擎代码零改动**）。③ **A3 工作包三值仍 `未闭合`**（理由：**成片未渲染**；「准备件落 v2」≠ 闭合）。④ **9 片成片进度仍 1/9**。⑤ **本轮人类批准的对象是「03 片 idea」，不是 V2 全量预算档位**（见下「人类 [V]」行）。⑥ **D1 未重拉 GN-004**，三值零变化。**待：03 片渲染（唯一剩余实质工作）→ 见 §四「A3 片接续入口」** |
| 建立日期 | 2026-12-09 |
| 单元三值 | **已闭合**（2026-12-19 人类指令：除打包编译与黄金基线外全部支线闭合；状态推进，不改判据） |
| 当前断面（v8 · 历史，已被上格 v9 取代） | **A1 成片 + B 组 prompt 收紧完成断面（v8）**：① **A1（01 片）已出成片**（`宣传物料/01_对内工程Review/final/01_对内工程Review.mp4`；编排审计 BLOCK 48→0；渲染 63 分片 7 轮 PASS；混音读回 I=−16.02 LUFS / TP=−2.65 dBTP；收口件 `A_GROUP_CLOSURE.md` / `PILOT_CONCLUSION.md` 在场）——**动作完成（闭合待验收）**，非闭合；② **B 组波次 1（05–09 prompt 收紧 + 零成本机判）已完成**（37 条可执行行 problems 67→0；37 条 dry-run 全 rc=0；`raw/` 零 mp4、新增仅 `sNN.dryrun.json`；key 扫描 hit=0）；③ **B0 真实样片已在场**（v8 新核：`宣传模块/out/b0_sample/raw/b0_s8_768p.mp4` + `raw/b0_s8.json` ok=true + `_shared/b0_report.md`），但 **U1（实出 1344×768 ≠ 16:9）/ U5（`spec.md §八` 音轨电平描述与实测不符）/ U6（伪文字合成层）仍 未闭合**，FC7 闭合未判；④ **D1 首片观察未完成**（GN-004 两次拉起失败；一次异主体复算叶产物已落盘但**不等于 GN-004 独立审查**）；⑤ **V2 未发生**。**待：V2 提呈（B0 报告已在场）+ A2–A4 放行待 D1 处置** |
| 人类 [V] | **V1 已发生**（依据 `FIXED_RECORD.md`「人类 V1 裁决」）/ **V2 未发生** / V3 未发生。**v9 口径澄清（二者不可混同）**：2026-12-12 人类批准的对象是 **03 片 `idea_v2.md`（片级方案）**，**不是** V2「全量预算与档位裁决」——V2 仍是**未发生**的全局闸门（见 §四 第 1 条与 `checklist.md CP1b`）。**不得**以「人类已批准 03 片 idea」推称 V2 已发生。**v10 附注（只追加）**：本轮无任何新 `[V]` 发生；**01 片 v1.2（账目栏）与 05 / 08 / 09 零成本批的完成事实均不构成任何人类裁决**，不得据以推称 V2 或任何片级批准已发生。 |
| Homura 固定 | **已执行**（`2026-12-10T01:45:11`，见 `FIXED_RECORD.md`；六件 MATCH ×6）。**v7 / v8 追加批均写入固定区六件 → 与 `fixed_manifest.json` 的 v6 指纹已不逐字节一致；两轮均不构成再固定（判定与理由见 §六）。**v9 追加批（2026-12-12）同口径不构成再固定，判定见 §6.4**。**v10 追加批（2026-12-12）同口径不构成再固定，判定见 §6.5**。`MATCH ×6` 自 v7 起仅为历史快照，不得再被当作「固定件与清单一致」的现行判据。** |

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

**v9 附注（2026-12-12 · 只追加，不改上文任何一行）**：本轮**未重拉 GN-004**（理由：人类已就「讨论 → 新 idea → 落盘 → 审查」整套流程亲自裁决，且 idea 层**不属 FC 闭合判定**）→ **D1 状态零变化**：仍 **`未闭合`**，精确口径仍是「观察实质已发生（产物在案）+ 结论陈述层缺失」。**不得**把本轮写成「已观察 / 已通过 GN-004」；本表未新增行，即本轮**无新拉起**。

**v10 附注（2026-12-12 · 只追加，不改上文任何一行）**：本轮**同样未重拉 GN-004**，**本表未新增行 = 无新拉起**。理由 = 本轮性质为**锚点–磁盘不符对齐**（状态同步追加），不涉判据 / 不涉任何 FC 闭合判定；且**不判任何 FC / 检查点闭合**。→ **D1 状态零变化**：仍 **`未闭合`**，精确口径仍是「观察实质已发生（产物在案）+ 结论陈述层缺失」；`A1 → D1 → A2–A4` 放行门的口径**本轮不改动**（A2 / A3 成片已出属**动作事实**，**不构成放行，也不构成 D1 结论层补齐**）。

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

| **03 片准备件 v2 读数**（v9 追加 · Homura 读盘实测） | `scene.spec.json` **113,391 B**（sha256 `82ebd91bf956995b8d8b…`）/ **13 镜** / **2490 帧**（序列 `[150,210,180,195,210,195,240,210,180,180,240,150,150]`）/ **247 节点** = shape **215** + text **30** + fragment **2** / fps 30 / 1920×1080 / **83.0 s** / 仿真镜 `["S11"]` / `anim.start_frame > 0` = **143**（旧 v1 为 **0**） | `宣传物料/03_对外_技术用户/scene.spec.json` |
| **03 片 text_plan v2 读数**（v9 追加） | **32 数据行**（`shot` **30** + `fragment` **2** = `badge-simulated::badge-text` / `endcard-signature::endcard-signature-text`）；帧位来源 = `finalize_manifest_nodes` **回读**（非手算）；`shot` 节点统一 `start_frame = 1`、`镜长 − duration_frames = 3`（S1：150 − 147 → `end_frame` 148 → **4.900 s**） | `宣传物料/03_对外_技术用户/text_plan.md` |
| **03 片文档与生成件读数**（v9 追加） | 生成脚本 `render/scripts/gen_scene_spec_03.py` **58,285 B**（同脚本重跑同字节）；`shots.md` **8,514 B**（旧 3,824）/ `README.md` **4,710 B**（旧 2,730）/ `checks/README.md` **5,973 B**（旧 3,604）；旧件归档 `_archive_v1/` **8 件**（`scene.spec.json` 32,022 / `text_plan.md` 4,471 / `idea.md` 5,218 / `shots.md` 3,824 / `README.md` 2,730 / `MANIFEST.json` 651 / `MANIFEST_S2FIX.json` 960 / `MANIFEST_D2.json` 5,314） | 同目录 + `_archive_v1/` |
| **03 片结构自检 7 条**（v9 追加 · 生成脚本 `check_hard` 内置） | ① `shape` + `anim.width` = **0**；② `circle` + `scale` = **0**；③ 同镜数值条 (from.scale, dur, easing) 去重数 = **3**（S6:1 / S8:1 / S9:1）；④ `anim.start_frame > 0` = **143**；⑤ 总帧 **2490** / 13 镜 / 帧序列同上；⑥ 仿真镜 `["S11"]`；⑦ text 30 + fragment 2 = **32**。**登记口径**：本文件只记「这 7 条自检项在脚本内存在，且计数与 Homura 读盘实测一致」——**不入册脚本自报的 PASS 字样**（不自证） | `render/scripts/gen_scene_spec_03.py`（`check_hard`） |
| **引擎事实 append 读数**（v9 追加） | `_shared/engine/docs/INTERFACE.md` **171,986 B**（旧 158,025，+13,961）：新增 **§15**（`shape` 的 `anim.width` 为无效动画；代码证据行号 `html.py` `applyNode` 54-72 / `stateAt` 29-46、`spec.py` `_normalize_anim` 98-130；含三种替代与副作用 + 未闭合项）+ **§16**（§15.4 事实更正：03 片 v2 spec 已落盘），两节均 **append-only**；**`engine/*.py` 代码零改动** | `宣传物料/_shared/engine/docs/INTERFACE.md` |

### 3.1 v10 追加读数（2026-12-12 · Homura 独立读盘实测 · 勘察时点快照 `20:50:08–21:05:42`，**非终态**）

> **读数纪律**：本节全部数值为 **Homura 独立读盘实测**（`os.stat` / `sha256` / `json.load` / 目录列举 / 逐行计数 / 源文件行号引用），**不采信任何执行方自述**。**两读数冲突处一律并列登记**（纪律 9）。**本节不判任何 FC / 检查点闭合**；**「成片已出」≠ 闭合**。主线程本轮 5 路并发委派写面在勘察时点仍在变动 → **本节为时点快照**（`21:05:42` 复测 41 件：字节与 mtime **零变动**）。

| 项 | 权威值（Homura 实测） | 落点 |
|---|---|---|
| **9 片成片进度**（v10 更正 · 取代 v9 的 1/9） | **3 / 9** —— `final/*.mp4` 在案 = `01_对内工程Review` / `02_对外_一般用户` / `03_对外_技术用户`；`04`–`09` **无 `final` 目录**（逐片 `final` 目录列举）。**旧表述引文（保真）**：v9 记「9 片成片进度仍 **1/9**」/「本轮复核：`宣传物料/0*/final/` 仅 01 有件」 | `宣传物料/0{1..9}_*/final/` |
| **02 成片对象读数**（v10 追加） | `宣传物料/02_对外_一般用户/final/02_对外_一般用户.mp4` **2,660,900 B** @ `2026-12-12 19:31:10` / sha256 `0993fb2d622713795181dee4414ed23f542b85f21213965edc3a123852b5f14c`；`render/ffprobe_final.json`：`h264` / 1920×1080 / **SAR 1:1 / DAR 16:9** / `r_frame_rate=30/1` / `avg_frame_rate=30/1` / `nb_frames=2100` / `duration=70.000000` / `yuv420p` + **aac 48000 Hz 2ch 70.000000**；`format.size=2660900` / `bit_rate=304102`；`render/text_manifest.json` **6,422 B**（`text_nodes=17`，**无 `plates` 键**）；`render/plan.json` **4,540 B** @ `16:56:37`（`total_frames=2100` / `shard_frames=30` / `plan` 70 项）；`render/shards/` **70 分片目录 / 280 文件 / 零字节 0 / 合计 1,383,504 B**（`DONE` 70 / `<sid>.mp4` 70）；`render/state.json` **18,931 B**（`runs` 11 条 / `shards` 70 项）；`render/render_runs.md` **45,503 B / 663 行**；`review/` **13 件**（PNG 11 张 492,497 B，含 `frame_01_S1_60.png` / `frame_11_S15_1980.png` + `frames_index.md` 8,596 B + `extra_frames_readout.json` 1,234 B）；`render/audio/audio_report.json` **6,786 B**（`readback_final_mp4` `input_i=-16.02` / `input_tp=-2.65` / `input_lra=3.9`） | `宣传物料/02_对外_一般用户/**` |
| **03 成片对象读数**（v10 追加） | `宣传物料/03_对外_技术用户/final/03_对外_技术用户.mp4` **4,281,590 B** @ `2026-12-12 19:31:25` / sha256 `296613d5556d989176fdf4ffe258ce9fdf07fb19784374af14c4fdda69539ad5`；`render/ffprobe_final.json`：`h264` / 1920×1080 / **SAR 1:1 / DAR 16:9** / `30/1` / `nb_frames=2490` / `duration=83.000000` / `yuv420p` + **aac 48000 Hz 2ch 83.000000**；`format.size=4281590` / `bit_rate=412683`；`render/text_manifest.json` **12,055 B**（`text_nodes=32`，**无 `plates` 键**）；`render/plan.json` **5,385 B** @ `19:20:16`（`total_frames=2490` / `shard_frames=30` / `plan` 83 项）；`render/shards/` **83 分片目录 / 332 文件 / 零字节 0 / 合计 2,777,890 B**（`DONE` 83 / `<sid>.mp4` 83）；`render/state.json` **24,389 B**（`runs` 21 条 / `shards` 83 项）；`render/render_runs.md` **28,577 B / 316 行**（含 `§十三 本件不宣称的内容` + `§十四 6 条待裁项`）；`review/` **7 件**（PNG 6 张 659,051 B，含 `frame_04_S11_2070.png` + `frames_index.md`）；`render/audio/audio_report.json` **7,263 B**（`readback_final_mp4` `input_i=-16.02` / `input_tp=-2.6` / `input_lra=3.7`） | `宣传物料/03_对外_技术用户/**` |
| **01 片 v1.2 落盘读数**（v10 追加 · 新旧并存） | **新件（v1.2「账目栏」）**：`scene.spec.json` **51,423 B** @ `2026-12-12 20:20:42` / sha256 `d89c3c2f83f888a9e76d93dac1fbd6b0ed48aa72f0d0c1b35f407f80eb991a3f` / `title="01 对内工程 Review · 账目栏 v1.2"` / **8 镜**（`S1,S2,S3,S4,S5,S6,S7,S9`）/ `duration_frames` 序列 `[150,210,300,270,210,255,255,150]` **合计 1800 帧** / fps 30 / 1920×1080 / **60.0 s** / 节点 **157**（shape 153 + text 3 + fragment 1）/ **仿真镜 0 个** / 顶层**无 `total_frames` 字段、无 `duration` 字段**；`text_plan.md` **3,940 B / 32 行** @ `20:24:09` / sha256 `c56112427624d8558ec6ff53dee27189c039a975ba6ec5011b3bc9c09e63ab36`（表格行 6）；`prep/gen_scene_spec_01.py` **18,705 B** @ `20:20:08` / sha256 `3a4e852b…7ebdf`；`prep/gen_text_plan_01.py` **6,812 B** @ `20:24:06` / sha256 `bce78ac3…fcc9f7`；`prep/probe_layout_legal.py` **19,223 B** @ `20:18:14` / sha256 `bcb11d5e…86e932a`；`prep/layout_probe.json` **25,811 B** @ `20:20:42` / sha256 `75b056dd…33f3fcf4`。**仍旧版**：`idea.md` **4,826 B** @ `2026-12-10 22:59:02` / sha256 `24b70f61…9e1dcd`；`shots.md` **4,407 B** @ `2026-12-10 22:58:46` / sha256 `07e931de…591036`。**旧渲染链未归档**：`render/plan.json` **4,085 B** @ `02:41:12`（`total_frames=1890` / `shard_frames=30` / `plan` 63 项）；`render/shards/` **63 分片目录 / 252 文件 / 零字节 0 / 合计 1,783,864 B**（`DONE` 63）；`render/snapshots/` 2 件（`scene.spec.20261211T182252.json` / `scene.spec.20261212T020655.json`，均 14,004 B）；旧成片 `final/01_对内工程Review.mp4` **2,931,443 B** @ `02:53:17` / sha256 `6fc950338b7f1608eedc3568ab76d8863d705ff25fab35284efb63b360052d13`（`nb_frames=1890` / `duration=63.000000`）**仍在场**；**`01_对内工程Review/` 顶层无任何 `_archive*` 目录** | `宣传物料/01_对内工程Review/**` |
| **01 片帧数口径冲突**（v10 追加 · 代码级判读，**非实跑**） | 新 `scene.spec.json` 逐镜 `duration_frames` 合计 **1800** vs 旧 `render/plan.json` `total_frames` **1890** vs 旧成片 `nb_frames` **1890**（63.0 s）。**代码级判读（读源码，未实跑）**：`01_对内工程Review/render/scripts/a_render.py:111` 的守卫为 `if old.get("plan") != plan or int(old.get("total_frames", -1)) != total:` → `:113` 抛 `plan_mismatch: 已冻结计划与本次不一致（禁止改 shard_frames；…`；`:89` 的 `total = int(norm["total_frames"])` 取自本次 spec。⇒ **在旧 `plan.json` / `state.json` / `shards/` 未归档的前提下，以 1800 帧 spec 续渲必然与已冻结 1890 帧计划不一致**。**同式脚本**：`02` / `03` 的 `render/scripts/a_render.py` 同为 176 行、`:111` / `:113` 同式守卫。**引擎侧无 `plan_mismatch` 字面**（`_shared/engine/**` 56 个 `.py`/`.md` 全量扫描命中 0；`engine/pipeline.py` 无 `plan.json` 引用）→ 该错误串属**片级脚本**，非引擎契约。**本行只登记代码判读，不宣称已实跑复现** | `01_*/render/scripts/a_render.py:89,106-113` + `01_*/render/plan.json` + `01_*/scene.spec.json` |
| **05 零成本批读数**（v10 追加） | `storyboard.md` **27,871 B** @ `19:54:53`（改前快照 `snapshots/zero_cost_prep_20261212/storyboard.md` **10,194 B**，sha256 `40de99e1…4156b` vs 现件 `52b2ab8c…89dcd`，**differ**）；`api/PLAN.md` **18,140 B** @ `19:55:39`（快照 `api__PLAN.md` **13,918 B**，sha256 `f53366e2…b6128` vs 现件 `28ae1c1c…e6db7`，**differ**）；`checks/README.md` **5,898 B** @ `19:53:13`（快照 `checks__README.md` **3,855 B**，sha256 `7226924a…fbc94` vs 现件 `97c17426…17cb8b`，**differ**）；`prep/zero_cost_verify_05.py` **27,702 B / 674 行** @ `19:57:23` / sha256 `d5e54525…c023d8`；`prep/B_GROUP_CONTRACT_zero_cost.md` **27,595 B / 348 行** @ `19:17:16`；证据目录 `prep/zero_cost_evidence_05_20261212T180000Z_run7/`（`summary.json` 2,797 B + `adapter.log` 788 B + 子目录 `01_zero_cost_verify_05.py/` 11 件，含 `stdout.log` **15,223 B** / `result.json` 6,559 B / `time_wall.json` 606 B / `orphans.json` 178 B），另有 `run1`–`run6` 六个更早证据目录；`prep/snapshots/zero_cost_prep_20261212/` **在场**（含 `SNAPSHOT.json` 1,005 B + `POST_CHANGE.sha256.json` 2,057 B）。**`05` 无 `review/` 目录** | `宣传物料/05_概念剧本_长程实践/**` |
| **08 零成本批读数**（v10 追加） | `storyboard.md` **29,952 B** @ `19:34:58`（快照 **13,637 B**，sha256 `f1b88b58…7a94757` vs 现件 `1ce45ad7…126769`，**differ**）；`api/PLAN.md` **28,001 B** @ `19:32:31`（快照 `api/PLAN.md` **23,884 B**，sha256 `dc7aaa78…b2c03772` vs 现件 `253f397c…dc1e09`，**differ**）；`checks/README.md` **6,529 B** @ `19:32:37`（快照 **4,131 B**，sha256 `dd99b7f9…d4909` vs 现件 `c647cdeb…20091bc`，**differ**）；`review/README.md` **12,860 B** @ `19:32:50`（快照 **6,041 B**，sha256 `639c9f16…28073c` vs 现件 `31bc8e4d…887fad`，**differ**）；`prep/zero_cost_verify_08.py` **40,903 B / 884 行** @ `19:34:07`；`prep/zero_cost_verify_08_report.json` **49,087 B / 1,821 行** @ `19:35:07`；证据目录 `prep/zero_cost_evidence_08_20261212T113503Z_13928/`（`summary.json` 2,839 B + `adapter.log` 687 B + 子目录 10 件，含 `result.json` 6,919 B / `stdout.log` 203 B），另有 3 个更早证据目录（`_3576` / `_31204` / `_40336`）；`prep/snapshots/zero_cost_prep_20261212/` **在场**（含 `SNAPSHOT.json` 3,971 B + `SNAPSHOT.md` 2,744 B + `POST_CHANGE.sha256.json` 2,037 B + `api/` `checks/` `review/` 三子目录） | `宣传物料/08_概念剧本_独立司法系统/**` |
| **09 零成本批 + 独立复核 v2 读数**（v10 追加） | 零成本批写面目标：`storyboard.md` **26,890 B** @ `16:53:32` / `api/PLAN.md` **27,610 B** @ `16:53:47` / `checks/README.md` **6,261 B** @ `16:53:56` / `review/README.md` **11,150 B** @ `16:54:25`；`prep/snapshots/zero_cost_prep_20261212/` **在场**（仅 `PRE_CHANGE.sha256.json` 891 B + `POST_CHANGE.sha256.json` 1,254 B，**无快照正文副本**）。**独立复核 v2**：`prep/indep_recheck_zero_cost_09.py` **72,927 B / 1,542 行** @ `20:23:23` / sha256 `878a7c16…1243403`；证据目录 `prep/indep_recheck_evidence_09_20261212T122326Z_9036/`（`summary.json` 2,815 B + `adapter.log` 667 B + 子目录 `indep_recheck_zero_cost_09_v2/` 11 件，含 `indep_recheck_readings.json` **78,720 B** / `stdout.log` 78,924 B），另有更早 `indep_recheck_evidence_09_20261212T121510Z_29576/` | `宣传物料/09_概念剧本_前后摇对决/**` |
| **07 零成本批读数**（v10 追加 · **未开始**） | `prep/` **无任何 `zero_cost*` 件**（`prep` 6 项：`STATUS.md` 13,251 B @ `12-10 23:06:35` / `adapter_evidence/` / `b_group_dryrun_report.json` 2,291 B @ `02:52:31` / `b_group_prompt_report.json` 5,384 B @ `02:52:25` / `prompt_tighten_diff_07b.md` **7,232 B** @ `02:53:36` / `snapshot_20261211T182944/`）；**无 `prep/snapshots/` 目录**；写面目标仍为 v8 prompt 收紧后状态：`storyboard.md` **10,350 B** @ `2026-12-10 23:04:47` / `api/PLAN.md` **18,786 B** @ `02:52:13` / `api/COMMANDS.md` **12,729 B** @ `03:23:44` / `checks/README.md` **4,701 B** @ `2026-12-10 23:06:09` / **无 `review/` 目录**；`raw/` 16 件（`README.md` + `sNN.dryrun.json` × 15） | `宣传物料/07_概念剧本_永不遗忘/**` |
| **06 零成本批读数**（v10 追加 · **未开始**） | `prep/` **无任何 `zero_cost*` 件**；`prep/snapshots/` 2 项均为 idea 重做快照（`snapshot_20261212T045338Z_06_idea_redo` / `snapshot_20261212T053701Z_06_idea_redo_complete`），**无 `zero_cost_prep_20261212`**；写面目标：`storyboard.md` **16,105 B** @ `13:43:35` / `scene.spec.json` **20,000 B** @ `13:31:15` / `text_plan.md` **5,552 B** @ `13:43:16` / `api/PLAN.md` **24,605 B** @ `13:33:57` / `api/COMMANDS.md` **11,136 B** @ `13:33:41`；`raw/` 8 件（`README.md` + `sNN.dryrun.json` × 7） | `宣传物料/06_概念剧本_集团军集群/**` |
| **`_shared/prep/snapshots/zero_cost_prep_20261212`**（v10 追加） | **不存在**（`_shared/prep/` **无 `snapshots` 目录**；`os.listdir` 抛 `FileNotFoundError`）。改前快照实际落点 = **各片自己的** `宣传物料/0N_*/prep/snapshots/zero_cost_prep_20261212/`（05 / 08 / 09 在场；06 / 07 无） | `_shared/prep/` |
| **`case_items_present.py` 硬路径**（v10 追加 · 仍待修） | 文件 **7,641 B / 164 行** @ `2026-12-10 22:53:57`（**本轮无变化**）；`:28` = `files = base + ["idea.md", "shots.md"]`；`:88` = `t = _read(d / "idea.md")`；`:93` / `:95` 基于 `idea.md` 做「参考追溯 ≥3 条 / 显式差异说明」；`:96` / `:98` 读 `shots.md`。**全文无 `idea_v2` 引用** | `宣传物料/_shared/prep/case_items_present.py` |
| **02 / 03 / 04 spec 读数**（v10 追加） | `02`：`scene.spec.json` **33,815 B** @ `14:16:33` / sha256 `27426581…a44489f` / `title="02 对外_一般用户 · 一个点走完全程"` / **15 镜** / `duration_frames` 合计 **2100** / fps 30 = **70.0 s** / 节点 **89**（shape 71 + text 15 + fragment 2 + brand 1）/ 仿真镜 `["S1"]`。`03`：`scene.spec.json` **113,391 B** / sha256 `82ebd91bf956995b8d8ba223b146586eecaa99bb5e6a043824dec13ae04df4e5` / **13 镜** / 合计 **2490** / **83.0 s** / 节点 **247**（shape 215 + text 30 + fragment 2）/ 仿真镜 `["S11"]`。`04`：`scene.spec.json` **29,961 B** @ `2026-12-10 23:09:06` / `title="04 · 对外 · 学术研究用户"` / **10 镜** / 合计 **2490** / **83.0 s** / 节点 **86** / 仿真镜 `["S7"]` | `宣传物料/0{2,3,4}_*/scene.spec.json` |
| **v9 记载值 vs 磁盘的时点差异**（v10 追加 · 并列登记） | ① `03/idea_v2.md`：v9 记 **76,580 B / 585 行** → 实测 **80,161 B / 618 行** @ `16:32:26`（sha256 `393f1d6f…82c05`）；② `03/text_plan.md`：v9 记 **5,463 B / 52 行** → 实测 **6,087 B / 53 行** @ `16:32:53`（sha256 `1241b1a5…1eba0f`）；③ `03/README.md`：v9 记 **4,710 B** → 实测 **6,970 B / 68 行** @ `19:44:05`（sha256 `cf772e49…44226`）；④ `.eureka/documents/20261212_模块0_03片idea视觉增强协商.md`：v9 记 **16,118 B** → 实测 **23,183 B** @ `16:33:24`（sha256 `5a21ae46…80eb9`）；⑤ v9 记「`03 render/` **只有 `scripts/gen_scene_spec_03.py`**，无 `plan.json` / `state.json` / 分片台账」→ 实测 `03/render/` **14 项**（含 `plan.json` / `state.json` / `shards/` 83 分片 / `film.mp4` / `ffprobe_final.json` / `text_manifest.json` / `render_runs.md`）。**其余 v9 记载与磁盘一致**（`03/scene.spec.json` 113,391 B + sha256；`gen_scene_spec_03.py` 58,285 B + sha256 `5dcc45ac…bdc97`；`shots.md` 8,514 B；`checks/README.md` 5,973 B；`idea.md` 5,387 B；`_archive_v1/` **8 件指纹逐件一致**）。**成因不作归因**（v9 记录时点早于磁盘后续追加，属时点差异；**不改 v9 任何一行**） | `宣传物料/03_对外_技术用户/**` + `.eureka/documents/**` |
| **`render/scripts/` 件数**（v10 追加 · 澄清 03 `§十四-5` 待裁项） | `01`：`render/scripts/` **4 个 `.py`**（`a_audio.py` / `a_choreo_audit.py` / `a_render.py` / `a_verify.py`）。`02`：**8 个 `.py`**（含 `_a2_launch_adapter.py` / `extract_extra_frames_02.py` / `review_extract.py` / `review_facts_map.py`）。`03`：**9 个 `.py`**（`a_audio.py` / `a_choreo_audit.py` / `a_extract_03.py` / `a_facts_map_03.py` / `a_render.py` / `a_verify.py` / `gen_scene_spec_03.py` / `review_extract.py` / `review_facts_map.py`）+ `__pycache__/` 目录（`os.listdir` 10 项）。**03 `render_runs.md §十四-5` 记「主线程叙述 8 件 / group lead 与本叶磁盘实测 7 件」**——本轮实测 **`.py` 计数 = 9 / 目录项 = 10（含 `__pycache__`）**；**三方读数并列登记，本轮不作归因、不作裁定** | `宣传物料/0{1,2,3}_*/render/scripts/` |
| **04 诊断件读数**（v10 追加 · 勘察时点在飞） | `prep/DIAGNOSIS_04_v1.md` **68,262 B** @ `20:01:41`；`prep/diagnosis_04_readings.json` **235,771 B** @ `19:56:19`；`prep/STATUS.md` **11,393 B** @ `2026-12-10 23:10:14`；`render/` **仅 `scripts/`**；**无 `final` 目录**。**04 诊断叶写面在勘察时点仍在变动**（本轮只登记在场与字节，**不读判其内容、不作任何判定**） | `宣传物料/04_对外_学术研究用户/prep/` |

> **v10 追加读数的三值纪律（逐字生效）**：① 本节**不判任何 FC / 检查点闭合**；**「成片已出」≠ 闭合**（FC6 / FC14 / FC4b / FC11 / FC11b 闭合一律**未判**）。② 本节**不入册任何脚本自报的 PASS / 全绿 / 零命中小样**（不自证，纪律 1）；`02` / `03` 的 `render/CHECKS.md`（各 2,864 B / 31 行）自报读数**仅作外部机械脚本产出登记，不作 FC 闭合依据**。③ 本节**不自我勾选独立复算项**（纪律 2）。④ 独立复核 v2（`indep_recheck_zero_cost_09.py`）属**外部脚本产物**，**不等于 GN-004 独立审查**，**不得计入 D1**。

> **MIS 名称纪律**：`MIS-3a` / `MIS-3b` 是 **v2 已废弃**的拆法（曾把波次 3 拆 7+1）。**v3 起统一为 `MIS-3 = 8 点`**。历史文档引用 `MIS-3a` / `MIS-3b` 一律视为**变更区归档内容**，不得出现在活动正文。

## 四、接续入口（唯一权威）

**已完成（历史，不重复执行）**：D1 六拉（`ses_4aqygsz2aiz6sfwybjkkvvcs`）→ **V1 已发生** → **Homura 固定已执行**（`2026-12-10T01:45:11`）→ 波次 1（P1a1 / P1a2 / P1b）与 9 片准备包**已交付证据**（三值仍 `未闭合`，待主线程验收 + 人类裁决，见 §一 与 `checklist.md §三`）。**v8 追加已完成批**：A1 成片（动作完成，闭合待验收）+ B 组波次 1 prompt 收紧（动作完成，闭合待验收）+ B0 真实样片（已在场，U1/U5/U6 未闭合）+ 异主体复算（**非 GN-004**，不得计入 D1）。

### A3 片接续入口（v9 新增 · 03 片渲染前的唯一推进依据）

> **适用前提**：人类 2026-12-12 已批准 `idea_v2.md`。本小节是「03 片下一步做什么」的**唯一权威**；与其他段落冲突时以本小节为准。**先读第 6 条禁令，再动手。**

**1. 不要再重做 idea。** `宣传物料/03_对外_技术用户/idea_v2.md` 已人类批准（读盘实测 **76,580 B / 585 行**，含末尾 `§R5 修正登记`），是 03 片的**唯一方案源**；`idea.md` 仅存档（顶部 1 行指针，**正文逐字节未改**）。改方案 = 推翻已批准件，须人类另批。

**2. 不要再重建 spec。** `scene.spec.json` 已是 v2（13 镜 / 2490 帧 / 247 节点，读数见 §三）。如需改：**改 `render/scripts/gen_scene_spec_03.py` 后重跑**（幂等：同脚本重跑同字节），**不要手改 JSON**——手改会与生成脚本失同步，并丢掉脚本内置的 7 条结构自检。

**3. 下一步 = 渲染（唯一未做的实质工作），顺序固定：**

   a. **先单独渲 S6 与 S11 两镜取实测 fps**。理由（机制性，非偏好）：`pipeline.plan_shards(total_frames, measured_fps, ...)` 的形参就要求**实测帧率**，故这一步是**分片的前置**，不是可选优化。
      > ⚠️ **盘上实测与 `idea_v2 §9.2` 第 9 项表述不一致，以磁盘为准**：全片节点数排名 = **S7 33 > S8 29 > S11 28 > S6 23 = S10 23 > S9 21 > S3 20**（`anim` 节点数同序：S7 26 > S8 22 > S11 20 > S6 16 = S10 16）。`idea_v2` 的「节点最密 13 / 17 的两镜」是**设计期估算残留**（实测 S6 = 23 节点 / S11 = 28 节点）。→ **按已批准件先渲 S6 / S11 不变；建议同批补渲 S7（全片最密）**，以三镜最慢值反推分片，避免按 S6/S11 的 fps 定分片后 S7 超墙。**是否把 S7 列入必测 = 主线程 / 人类裁**（本文件不擅自改已批准件口径）。
   b. **整片渲染 → `ffprobe` 读回**，须逐项核 **`h264` / `1920×1080` / `30 fps` / `nb_frames = 2490` / `duration = 83.0 s`**（FC14 上限 ≤90 s，余 **7.0 s**）。
   c. **抽帧目视**（≥3 帧；至少含 S11 的仿真角标镜与片尾署名镜）。

**4. 整片渲染前必看两份清单：**

   - `idea_v2 §9.1` 的 **8 条 `当前不可判定`（观感类）**——**渲了才能判**；渲染前不得预写成「已达标」，也不得预写成产品红。`§9.2` 另 3 条（含 §9.2-9 的 fps / 时间墙）同属未验证项。
   - `§8.3(3)` 的 **4 条 spec 硬校验**——已内置在生成脚本 `check_hard`，**重跑脚本即自动执行**；不要绕过脚本手改。
   - `§9.5` 第 12 项（S7 的 21 根样本刻度与子刻度**同色同悬** → 可能被读成「另一种时间刻度」）**本轮未改稿，仍是待裁项**（改色 / 抬离分别触碰 `§3.4` 色分工与 `§4.1` 坐标）。

**5. 渲染须经唯一入口** `test_reports/_harness/test_entry_adapter.py`（AGENTS §4.13）；**单次 ≤5 min**，超则分片（引擎 `plan_shards`；`watchdog.py` `HARD_WALL_CAP_S = 300.0` 为代码级硬墙）。
   > **渲染装置缺口（必读）**：`03_对外_技术用户/render/` 当前**只有 `scripts/gen_scene_spec_03.py`**，无 `plan.json` / `state.json` / 分片台账 → 渲染前须先建。可复用 01 片已跑通的节奏作基线（63 分片 × 30 帧 / 7 轮），但**247 节点 ≫ 01 片，分片数必须按实测 fps 重算，不得照抄**。

**6. 禁（违反即越界，不接受「顺手」）：**

   - **禁改判据**（FC0–FC14 定性不变；「减配」= 改 P4 / P7，须人类另批）；
   - **禁改上屏文字**（改文案 = 改口径，须走口径 owner）；
   - **禁改 `_shared/**` 引擎代码**（本轮 §15 / §16 只是文档登记，代码零改动）；
   - **禁绕适配器直跑**渲染 / 复跑并当作证据；
   - **禁声称闭合**：A3 = `未闭合`；渲完也不等于闭合（FC6 / FC14 闭合归主张者 + 人类裁决）。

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

**v9 追加残差（03 片 · 逐条不静默，全部 `未闭合`）**：

- **A3 成片未渲**：A3 三值 `未闭合`；`03_对外_技术用户/` **无 `final/*.mp4`** → 9 片成片进度仍 **1/9**（本轮复核：`宣传物料/0*/final/` 仅 01 有件）。
- **`idea_v2 §9.3` 待裁项的处置（本轮按「建议值」执行，**可推翻**，逐项登记）**：

  | # | 处置 | 现状 |
  |---|---|---|
  | a | 旧 `idea.md` 加 1 行指针（正文零改动） | **已执行**：5,218 → 5,387 B；剥离该指针行 **及其后空行** 后与旧件**逐字节相同**（sha256 `ac2865fc…592e`）。注：差 **169 B = 指针行 168 B + 分隔空行 1 B** |
  | b | S11「本批」**保留**（`SIM-033` 仿真保真） | 已保留（`text_plan` 中 `badge-simulated` 行 `simulated=Y`） |
  | c | 流转位移 300 / 1460 / 840 px **不受**「入场位移 ≤60 px」护栏约束（该护栏**只约束入场位移**） | 已按此解释落 spec |
  | d | 时长 **83.0 s 保留**（FC14 ≤90 s，余 **7.0 s**）；未采用让与序（80.0 s） | 已保留 |
  | e | 节点数 **≈247 保留**；处置 = 制作阶段先单独渲 S6 / S11 实测 fps 再定分片，**不预删**（减配 = 改 P4 / P7，须人类另批） | 实测 **247** |
  | g | 「四平面是工程推论」**不上屏**（不写即不越界） | 已不写 |
  | §9.5-12 | S7 的 21 根样本刻度与子刻度**同色同悬** → **未改稿，登记为待裁**（改色 / 抬离分别触碰 `§3.4` / `§4.1`） | **仍未裁** |

  > **纪律（关键）**：上表是**按建议值执行的处置**，**不是人类逐项裁定**——人类只批了「批准。落盘。…」。**任何一项都可被推翻**；推翻即回到对应待裁项，**不得**据此说「这些已获人类批准」。

- **`case_items_present.py` 对账口径待修**：该 case 的 idea 断言是 **`idea.md` 硬路径**（`case_items_present.py:28` 的 `["idea.md", "shots.md"]`；`:88` 起读 `idea.md` 做「参考追溯 ≥3 条 + 显式差异说明」），**看不到 `idea_v2.md`**。本轮 `idea.md` 正文未改（仅加 1 行指针）→ 该 case **仍成立**；但要机判「方案已迁 v2」须改 `_shared/prep/**`（**不在本批写面**）→ **登记为待修**。
- **两处「简报值 vs 磁盘」不符（以磁盘为准，本轮按实测登记）**：① `idea_v2.md` 简报 71,285 B / 540 行 → **实测 76,580 B / 585 行**（差异 = 定稿叶 16:27 追加的 `§R5 修正登记`，+5,295 B / +45 行）；② `text_plan.md` 简报未给字节 → **实测 5,463 B / 52 行**（16:27 追加 `REG-2（取值假设）` 注，+52 B）。
- **`idea_v2 §9.2-9` 的 fps 建议与实测节点排名不符**：见上文「A3 片接续入口」第 3a 条（**S7 全片最密 33 节点**，S6 / S11 实为 23 / 28）→ **待主线程 / 人类裁是否把 S7 列入必测**。
- **协商留痕在案**：`.eureka/documents/20261212_模块0_03片idea视觉增强协商.md`（16,118 B）+ T-A 双方 R1–R4 立场稿 8 件在 `03_对外_技术用户/idea_rework/`。

### v10 追加接续入口（2026-12-12 · 锚点–磁盘不符对齐批 · **唯一权威，取代上文「A3 片接续入口」中已被磁盘推翻的条目**）

> **适用前提**：本小节记录 v10 勘察时点（`20:50:08–21:05:42`）的**磁盘实体**。与上文 v9「A3 片接续入口」冲突处**以本小节为准**；v9 原文**保留不改**。**本小节不判任何 FC / 检查点闭合**；**「成片已出」≠ 闭合**。

**A · 已被磁盘推翻的 v9 条目（旧表述引文保真，不静默删除）**

| # | v9 旧表述（原文引文） | 磁盘实测（v10） |
|---|---|---|
| 1 | 「**A3 工作包三值仍 `未闭合`**（理由：**成片未渲染**；「准备件落 v2」≠ 闭合）」/「**9 片成片进度仍 1/9**」 | `03_对外_技术用户/final/03_对外_技术用户.mp4` **已在场**（4,281,590 B @ `19:31:25`，sha256 `296613d5…539ad5`）→ 成片进度 **3/9**。**A3 三值仍 `未闭合`**（理由改为：**FC6 / FC14 / FC4b / FC11 闭合未判**；**成片已出不等于闭合**） |
| 2 | 「**下一步 = 渲染（唯一未做的实质工作）**」/「**3a. 先单独渲 S6 与 S11 两镜取实测 fps**」/「**3b. 整片渲染 → `ffprobe` 读回**」/「**3c. 抽帧目视**」 | **03 片整片渲染与抽帧已发生**（`render/plan.json` `total_frames=2490` / 83 分片 `DONE` 83 / `film.mp4` 2,221,088 B / `ffprobe_final.json` `nb_frames=2490` / `review/` 6 PNG + `frames_index.md`）；`render_runs.md §四` 记三镜（S6 / S11 / S7）实测 fps 标定已做、§五 收口轮已做、§九 抽帧为**降级路径**（本片专属 `a_extract_03.py`，非组级正本 `review_extract.py`）。⇒ v9 的「渲染」步骤**已不再是下一步**；本小节**不复述其步骤细节**，v9 原文见上 |
| 3 | 「**渲染装置缺口（必读）**：`03_对外_技术用户/render/` 当前**只有 `scripts/gen_scene_spec_03.py`**，无 `plan.json` / `state.json` / 分片台账 → 渲染前须先建」 | `03/render/` 实测 **14 项**，含 `plan.json` / `state.json` / `shards/`（83 分片）/ `concat.txt` / `film.mp4` / `ffprobe.json` / `ffprobe_final.json` / `text_manifest.json` / `render_runs.md` / `CHECKS.md` / `audio/` / `evidence/` / `verify/` / `scripts/`（9 个 `.py` + `__pycache__`）。⇒ **该缺口已不在场** |
| 4 | 「**A3 成片未渲**：…`03_对外_技术用户/` **无 `final/*.mp4`** → 9 片成片进度仍 **1/9**」（§四 v9 追加残差第 1 条） | 同 #1。旧表述**原位保留**（见上文 §四 v9 追加残差） |
| 5 | 「**9 片成片进度 = 1/9**：v8 复核 `宣传物料/0*/final/*` **仅 01 有件**；02–04 / 05–09 均无 `final/*.mp4`」（§四 v8 追加残差） | **3/9**（01 / 02 / 03 在案；04–09 无 `final` 目录）。旧表述**原位保留** |

**B · v10 追加接续入口（按序）**

1. **01 片（账目栏 v1.2）落盘 + 归档 + 渲染链**——**唯一在场的「新旧并存」冲突面**：
   - **冲突本体**：新 `scene.spec.json` 逐镜 `duration_frames` 合计 **1800 帧 / 60.0 s**（8 镜 / 节点 157 / 仿真镜 0）vs 旧 `render/plan.json` `total_frames` **1890**（63 分片）+ 旧成片 `nb_frames=1890`（63.0 s）+ 旧 `render/shards/` **63 分片**（`DONE` 63）+ 旧 `render/state.json`（63 shards）。**旧件一律未归档**，`01_对内工程Review/` 顶层**无 `_archive*` 目录**。
   - **代码级判读（非实跑）**：`render/scripts/a_render.py:111` 守卫 `if old.get("plan") != plan or int(old.get("total_frames", -1)) != total:` → `:113` 抛 `plan_mismatch: 已冻结计划与本次不一致（禁止改 shard_frames；…`；`:89` 的 `total` 取自本次 spec。⇒ **在旧 `plan.json` / `state.json` / `shards/` 未归档的前提下，以 1800 帧 spec 续渲必然与已冻结 1890 帧计划不一致**。**本条为读源码判读，未实跑复现，不作「必然报错」的实跑结论**。
   - **待裁项（须主线程 / 人类裁，本文件不自行择一）**：① 旧 `render/`（`plan.json` / `state.json` / `shards/` / `snapshots/` / `film.mp4` / `ffprobe*.json` / `text_manifest.json` / `render_runs.md` / `audio/` / `evidence/` / `verify/`）与旧成片 `final/01_对内工程Review.mp4` 的**归档口径**（是否建 `_archive_v1_1890/` 并落 MANIFEST）；② **续渲前的计划重建方式**（重建 `plan.json` / `state.json` / 清 `shards/`，还是另起 `render` 目录）；③ `idea.md`（4,826 B @ `12-10 22:59`）/ `shots.md`（4,407 B @ `12-10 22:58`）**仍旧版**与 v1.2 spec 的**同步口径**（是否须改、谁改、走哪条变更档）。
   - **纪律**：**不得**在本轮归档或改写任何 `宣传物料/**` 件（本轮**零写入**）；**不得**据本条判 A1 / FC6 / FC14 闭合；**不得**把旧成片当作 v1.2 的产物。

2. **02 / 03 验收链**（**成片已出，动作完成；闭合未判**）：
   - **A2（02 片）**：`final/02_对外_一般用户.mp4` 在案（读数见 §3.1）。**动作完成（闭合待验收）**；**FC6 / FC14 / FC4b / FC11 闭合未判**。
   - **A3（03 片）**：`final/03_对外_技术用户.mp4` 在案（读数见 §3.1）。**动作完成（闭合待验收）**；**FC6 / FC14 / FC4b / FC11 闭合未判**。
   - **两片共有的待裁 / 待修项**（本轮只登记，不处置）：① `03 render_runs.md §十四` 的 **6 条待裁项**（含 `§十四-3` `case_items_present.py` 硬路径待修、`§十四-4` 组级 `review_extract.py` / `review_facts_map.py` 的 01 片硬编码 + `1e-9` 秒级判据待修、`§十四-5` `render/scripts/` 件数三方读数并列、`§十四-6` `child_rss_mb_max` 越过 1 GB 线待裁）；② `02 review/frames_index.md` 记「器械判据修正留痕（第 2 轮）」——原判据「唯一像素数 > 1000」为**委派书示例阈值**，**四锚无此判据**，上一轮 `UNDECIDABLE` 根因认定为**器械缺陷非产品缺陷**；③ `03 review/frames_index.md` 自述抽帧为**降级路径**（本片专属 `a_extract_03.py`，非组级正本）。
   - **D1 放行门口径不变**：`A1 → D1 → A2–A4` 的拓扑硬门在本轮**不因 A2 / A3 成片已出而放行**（D1 结论层仍缺失）；**A2 / A3 成片已出属动作事实，不构成放行，也不构成 D1 结论层补齐**。

3. **07 补做（零成本批）**：**07 零成本批未开始**（`prep/` 零 `zero_cost*` 件、无 `prep/snapshots/`、写面目标仍为 v8 prompt 收紧后状态）。**06 零成本批同样未开始**（`prep/snapshots/` 只有 idea 重做快照）。**补做与否由主线程调度**（本文件不派活、不改拓扑）；**V2 未发生 ⇒ 05–09 真跑仍被挡**。

4. **05 / 08 / 09 零成本批已完成（动作事实）**：写面目标已改（05 / 08 四件、09 四件均与改前快照 sha256 **differ**，见 §3.1）；05 证据 `run7`、08 证据 `_13928`、09 独立复核 v2 证据 `_9036` 在案。**本条不判 FC8 / FC11b / FC14 闭合**；**09 独立复核 v2 不等于 GN-004 独立审查，不得计入 D1**。

5. **V2 仍挡 05–09 真跑**（**V2 未发生**，本轮无任何新 `[V]`）：见 §四 第 1 条与 `checklist.md CP1b`。**不得**以「零成本批已完成」推称 V2 已发生。

6. **`case_items_present.py` 硬路径待修**（本轮无变化，7,641 B @ `2026-12-10 22:53:57`）：`:28` / `:88` / `:93` / `:95` / `:96` / `:98` 全部指向 `idea.md` / `shots.md`，**全文无 `idea_v2` 引用**。改 `_shared/prep/**` **不在本批写面** → **仍登记为待修**。

7. **04 诊断叶写面在飞**（勘察时点）：`prep/DIAGNOSIS_04_v1.md` 68,262 B @ `20:01:41` + `prep/diagnosis_04_readings.json` 235,771 B @ `19:56:19`；`04/render/` 仅 `scripts/`；**无 `final` 目录**。本轮**只登记在场与字节，不读判其内容、不作任何判定**。

**C · v10 追加残差（逐条不静默，全部 `未闭合`）**

- **9 片成片进度 3/9**（v9 记 1/9，已更正）；**04–09 无 `final` 目录**。
- **A2 / A3 = 动作完成（闭合待验收）**；**FC6 / FC14 / FC4b / FC11 / FC11b 闭合一律未判**。
- **01 片 v1.2 新旧并存**：1800 帧 spec vs 1890 帧旧 plan / 旧成片；旧 `render/` 与旧成片**未归档**；`idea.md` / `shots.md` **仍旧版**；**无 `_archive*` 目录** → **续渲前置未解**（代码级判读指向 `plan_mismatch`，**未实跑复现**）。
- **07 / 06 零成本批未开始**（07 无 `prep/snapshots/`；06 仅有 idea 重做快照）。
- **`_shared/prep/snapshots/zero_cost_prep_20261212` 不存在**（改前快照实际落各片 `0N_*/prep/snapshots/`）。
- **`case_items_present.py` 硬路径待修**（本轮无变化）。
- **v9 记载值 vs 磁盘的时点差异 5 处**（`idea_v2.md` 76,580→80,161 B / `text_plan.md` 5,463→6,087 B / `README.md` 4,710→6,970 B / 协商档 16,118→23,183 B / `03 render/` 装置缺口已不在场）——**并列登记，成因不作归因**。
- **`03 render/scripts/` 件数三方读数并列**（`§十四-5` 记 8 / 7；本轮实测 `.py` 9 / 目录项 10）——**不作裁定**。
- **D1 仍 `未闭合`**（未重拉 GN-004，结论层仍缺失）；`A1 → D1 → A2–A4` 放行门**未开**。
- **V2 仍未发生**；05–09 真跑仍被挡。
- **主线程本轮 5 路并发委派（A-01 lead / A-23 lead / B 组 lead / 独立核验叶 / 04 诊断叶）写面在勘察时点仍在变动** → 本批全部读数为**时点快照**，**不得当作终态**；`task_id` **待主线程回填**（见 `tasks.md §4.3.4`）。
- **既有残差不因本批改变**（全部原样保留）：C1 `≥86` vs `≈79（74–86）`；`FACT-008` 署名模型 ID；`FACT-041/042` / `04:158` 的 `NUM-` 缺口；08 竖版 9:16 画幅；`rhythm.md §六` 0.3s/词豁免；`plate_pipeline --phase=main` 在 `--rss-limit-mb 1024` 下 BLOCKED；B0-U1 / U5 / U6 / U9 / U10；C-1 / C-2 待裁；`indep_audit` G5–G11。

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
| **v10（本轮 · Homura 写入）** | **`edit` 替换块漏写节标题 → 静默删掉 `## 五、失败模式复盘` 标题** | **失败类别 = `anchor_section_header_dropped`（Homura 写入器械缺陷；与 `model_stream_stalled` / `model_content_filtered` / `model_stream_incomplete` / `EUREKA_NOT_READY` 各为不同类别，不合并）**。成因 = 本轮向 `STATE.md §四` 追加「v10 追加接续入口」时，`oldString` 尾部含 `## 五、失败模式复盘（避免重复踩坑）` 而 `newString` 漏写该标题 → 替换后该二级标题被删。**影响面**：仅 `STATE.md` 一处标题缺失（§五 正文表与纪律条目**未被删**）；**未触及**任何判据 / 拓扑 / 三值 / 读数；**未触及**其它五件；**未触及** `宣传物料/**`。**处置**：① `grep` 定位（`失败模式复盘` / `^## 五` 命中 0 → 确认缺失）；② 以 `edit` 在残差段与表头之间**补回原标题**（逐字 `## 五、失败模式复盘（避免重复踩坑）`）；③ 写后 `read` 复核标题在场、§五 表与纪律条目完整。**教训（转纪律 10）**：凡 `edit` 的 `oldString` 尾部含**节标题**，必须先核 `newString` 尾部**逐字复现该标题**；**替换后必 `grep` 一次被替换区段的标题行**（不得只看返回的 `replacements: 1`） |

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
10. **替换块须复现节标题 + 写后必核标题**（v10 新增，源自本轮 `anchor_section_header_dropped`）：凡 `edit` 的 `oldString` 尾部或首部含**节标题行**，`newString` 必须在同一位置**逐字复现该标题**；替换后**必须**对被替换区段 `grep`/ `read` 一次标题行在场（`replacements: 1` 只证替换发生，**不证标题未丢**）。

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

### 6.4 v9 追加批登记与「是否构成再固定」判定（2026-12-12）

| 项 | 值 |
|---|---|
| 本轮写入者 | Homura（状态管理者 / 治理族），主线程点名；人类指令逐字「批准。落盘。更新好所有文件，使得下一手主进程重新阅读文件后可以正确推进03篇」 |
| 写入性质 | **append-only 状态同步追加**：`STATE` §一 / §二 / §三 / §四 / §6.4；`tasks` §4.3.3 / §七 / §九；`checklist` §二 A3 行 / §8.1 / §十；`note` §二 / §三 / §四 / §十一 |
| 写入时点 | 2026-12-12 |
| 改前快照 | `.eureka/.anchors/.anchor-drafts/snapshot_v9_20261212/`（六件 + `FIXED_RECORD.md` + `fixed_manifest.json` 逐字节副本 + `SNAPSHOT_MANIFEST.json`；`STATE.md` 改前 sha256 `6d0a47d5…219c`、`tasks.md` `a56e8d0d…d794`、`checklist.md` `36086992…9202`、`note.md` `a18673f1…7177`、`spec.md` `34587b54…26b0`、`topology.md` `032057ce…8c6`） |
| **本轮未动** | `spec.md` / `topology.md` **零改动**（FC0–FC14 定性不变 / J1–J9 不变 / 拓扑与独立集不变）；`宣传物料/**` **零写入**；`.eureka/specs/**` 草案区**零写入**；`public/**` 零触碰 |
| 三值影响 | **无**：单元三值仍 `未闭合`；**A3 = `未闭合`**（成片未渲）；**D1 = `未闭合`**（未重拉 GN-004）；**9 片成片进度 = 1/9**；**未把任何工作包 / FC / 检查点标为「已闭合」** |
| **是否构成再固定** | **不构成**（同 v7 / v8 / v8.1 口径）。理由：① 再固定 = 「新 generation 重新提呈 + 人类明确授权 + 全量指纹复核落 `fixed_manifest`」——本轮**无新 generation、无新提呈、无人类再固定授权**，仅同一 generation 内的执行期状态同步；② 六件字节再次变化 → v6 的 `MATCH ×6` **自 v7 起即只作历史快照**，本轮进一步确认其**不得**再被当作「固定件与清单一致」的现行判据；③ 按 `FIXED_RECORD.md §四-3` 同一口径，改固定件内容属「新 generation 的再固定」。 |
| 待办 | ① `.eureka/specs/eureka-promo-9films/` 草案区是否同步 v9（本轮**只写固定区**，草案区保持原字节，且仍多一个 `verify_topology.py`）；② 若需「固定件 ↔ 清单」重新一致，须人类显式授权再固定。 |

### 6.5 v10 追加批登记与「是否构成再固定」判定（2026-12-12）

| 项 | 值 |
|---|---|
| 本轮写入者 | Homura（状态管理者 / 治理族），主线程点名；任务 = **四锚 v10「锚点–磁盘不符」对齐追加批**（只做状态同步追加） |
| 写入性质 | **append-only 状态同步追加** + **1 处 `STATE.md §一` 断面行新增（v10 断面；v9 断面行原位保留并标「已被取代」）**。逐文件落点：`STATE` §一 / §二 / §3.1（新增）/ §四（新增「v10 追加接续入口」+「v10 追加残差」）/ §五（+1 失败类别 + 纪律 10）/ §6.5；`tasks` §二（A1 / A2 / A3 / B 组零成本批行）/ §4.3.4（新增）/ §七 / §九；`checklist` §二（A2 / A3 行三值说明）/ §三 CP3 / §十；`note` §十二（新增） |
| 写入时点 | 2026-12-12（勘察窗 `20:50:08–21:05:42`；写批时点约 `21:10–21:25`） |
| 改前快照 | `.eureka/.anchors/.anchor-drafts/snapshot_v10_20261212/`（六件 + `FIXED_RECORD.md` + `fixed_manifest.json` 逐字节副本 + `SNAPSHOT_MANIFEST.json`，写后回读逐件 identical）；逐件 sha256：`STATE.md` `eaa41f44…21189`、`spec.md` `34587b54…26b0`、`topology.md` `032057ce…8c6`、`tasks.md` `dc7a2e9a…1cb1b`、`checklist.md` `1e1fa5cb…f17da`、`note.md` `c5439a06…9e226`、`FIXED_RECORD.md` `087ca706…14ace`、`fixed_manifest.json` `b7b50c23…80824`；`SNAPSHOT_MANIFEST.json` 自身 `4dfef4ae…6d4638` |
| 事实基准 | **Homura 独立读盘实测**（`os.stat` / `sha256` / `json.load` / 目录列举 / 逐行计数 / 源文件行号引用），**不采信主线程转述、不采信任何执行方自述**；两读数冲突处**并列登记**（纪律 9）。勘察窗内 41 件 `21:05:42` 复测 **零变动**（字节 + mtime） |
| **本轮修正的锚点–磁盘不符** | **7 条**（逐条结论见 `note.md §十二`）：① 9 片成片进度 1/9 → **3/9**；② A3 成片「未渲染 / `final/*.mp4` 不存在」→ **03 成片已在场**；③ 01 片 v1.2「未落盘」→ **部分落盘（新 spec 1800 帧 / 旧 plan 1890 帧 / 旧成片与旧 render 未归档 / `idea.md`·`shots.md` 仍旧版）**；④ 「05 / 08 零成本批只落改前快照、写面目标未改」→ **05 / 08 均已完成（写面四件与快照 sha256 differ）**；⑤ 「09 零成本批已完成」→ **属实，另新增独立复核 v2**；⑥ 07 无零成本批活动 → **属实（未开始）；另 06 亦未开始**；⑦ `case_items_present.py` 硬路径待修 → **仍待修（本轮无变化）** |
| **本轮未动** | `spec.md` / `topology.md` **零改动**（FC0–FC14 共 17 条定性不变 / J1–J9 不变 / `[V]` 节点不变 / 拓扑 20 点不变 / MIS 与宽度声明不变 / 红线不变）；`宣传物料/**` **零写入**；`.eureka/specs/**` 草案区**零写入**；`public/**` 零触碰；`.eureka/rules|skills|config/**` 零触碰；根 `current-note.md` **零写入**（主线程 closeout 专属）；`modules/**` / `promo_plan/**` / `宣传模块/**` / 参考仓 零触碰；**上屏文字零改动** |
| 三值影响 | **无**：单元三值仍 `未闭合`；**A2 / A3 = 「动作完成（闭合待验收）」**（成片已出，**FC6 / FC14 / FC4b / FC11 / FC11b 闭合一律未判**）；**A1 / D1 / B0 / G1–G4 / A0 / C1 / C2 / B1–B5 / D2 / D3 三值一律未改**；**CP3 仍 `未闭合`**；**未把任何工作包 / FC / 检查点标为「已闭合」**；**未写「已通过 / 全绿 / 零命中 / 校验通过」** |
| **是否构成再固定** | **不构成**（同 v7 / v8 / v8.1 / v9 口径）。理由：① 再固定 = 「新 generation 重新提呈 + 人类明确授权 + 全量指纹复核落 `fixed_manifest`」——本轮**无新 generation、无新提呈、无人类再固定授权**，仅同一 generation 内的执行期状态同步追加；② 六件字节再次变化 → v6 的 `MATCH ×6` **自 v7 起即只作历史快照**，本轮进一步确认其**不得**再被当作「固定件与清单一致」的现行判据；③ 按 `FIXED_RECORD.md §四-3` 同一口径，改固定件内容属「新 generation 的再固定」。 |
| 待办 | ① `.eureka/specs/eureka-promo-9films/` 草案区是否同步 v10（本轮**只写固定区**，草案区保持原字节）；② 若需「固定件 ↔ 清单」重新一致，须人类显式授权再固定；③ 本轮 5 路委派 `task_id` **待主线程回填**（`tasks.md §4.3.4`）；④ 01 片 v1.2 归档 / 续渲前置 / `idea.md`·`shots.md` 同步口径 **待主线程或人类裁**（`STATE.md §四`「v10 追加接续入口」B-1） |
| 本轮**失败记录** | 1 条 `anchor_section_header_dropped`（Homura 写入器械缺陷）：`edit` 替换块漏写 `## 五、失败模式复盘（避免重复踩坑）` 标题 → 已 `grep` 定位 + `edit` 补回 + `read` 复核；处置与教训见 §五 表 v10 行与纪律 10。**与既有失败类别不合并**（纪律 7） |

### 6.6 v11 状态推进与再固定登记（2026-12-19）

| 项 | 值 |
|---|---|
| 本轮写入者 | Homura（状态管理者 / 锚点正式化者），主线程点名 |
| 人类依据 | 人类 2026-12-19 指令：除打包编译（1.0.0-c 目标机安装/首启待验）与黄金基线（f24-golden-baseline / f24-beta-final-freeze）外全部支线闭合（含人类活测座签装修完成）；主线程点名 Homura 对齐现状/更新锚点（锚点净化激进档） |
| 写入性质 | 状态段推进（`STATE.md §一` 单元三值 `未闭合`→`已闭合`；新增 v11 断面行 + 本登记）；不改判据/证据正文 |
| 是否构成再固定 | **构成再固定**（v10→v11）：人类显式授权 + 全量指纹复核写入 `fixed_manifest.json`；旧版六件 + `FIXED_RECORD.md` + `fixed_manifest.json` 快照存 `.eureka/.anchors/.anchor-drafts/snapshot_pre_v11_20261219/`（未删除） |
| 三值结果 | 单元三值 = **已闭合**（2026-12-19 人类指令）；各工作包 / FC / 检查点历史判定不改写 |
| 校验 | anchor_validate.py 实测结果见 `fixed_manifest.json` 的 `post_write_validation`（不伪造） |
