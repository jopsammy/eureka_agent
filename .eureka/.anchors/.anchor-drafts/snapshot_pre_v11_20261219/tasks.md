# `eureka-promo-9films` · 执行面（tasks.md）

> **锚位**：四锚之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **定位**：承载**批次 / [P] 组 / 三值状态 / 逐次委派台账 / 双通道测试计划 / 依赖 / 追加批**。读者 = 执行者、主线程。
> **生命周期**：**滚动**；新工作走**追加批**（append-only），不污染既有闭合。

## 〇、状态标记约定

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级另用 `未开始` / `进行中` / `阻塞` / `已完成`。
- **禁止**把「未开始」写成「已完成」，把「不可判定」写成「未闭合」。
- **本文件当前状态**：D1 三值与批次级状态 **见 `STATE.md §二`**（唯一权威）；其余 19 点 `未开始`。

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **0 · 规划收口** | — | D1 | 无装置；GN-004 独立观察四锚草案（**拉起历史见 `STATE.md §二`**） |
| **1 · 基线冻结** | P1a1 | G1, G2 | 写面不相交；G2 用 Chromium；**G1 是 9 片 + C1/C2 + D2 的共同前置，必须先发车** |
| **1 · 基线冻结** | P1a2 | G4, B0, G3, A0 | 写面两两不相交；G4 / A0 依赖 G2 接口约定（`loadFragment`）→ 须在 G2 冻结后发车；B0 用 MiniMax API（1 镜 768P，V2 前唯一付费动作）；G3 用 CPU |
| **1 · 基线冻结** | P1b | C1, C2 | 写面不相交；**二者均严格依赖 G1 口径表**（MIS-1b，不得与 G1 同批）；无装置 |
| **2 · 试点** | — | A1 | 依赖 G1/G2/G3/G4/A0 全部闭合；渲染分片 ≤5min/片；产出试点结论供 A2–A4 |
| **3 · 全量** | P3a-A | A2, A3, A4 | 写面各自独立目录；共用 Chromium（≤3 路并发，错峰）；**A4 另需 C2 结论（C2 挂起则 A4 延后，不阻塞 A2/A3）** |
| **3 · 全量** | P3a-B | B1, B2, B3, B4, B5 | 写面各自独立目录；**限 2 路交替**（按 B1→B5 顺序，先完成让槽）；API 异步提交（inflight ≤30）+ 本地合成错峰；**须先过 V2** |
| **4 · 独立核验** | — | D2 | 脚本经 `test_entry_adapter.py` + **抽帧异主体判读（FC11b）**；**不采信制作方自产对账表** |
| **5 · 人类签收** | — | D3 + 主线程 G2 closeout | 人类活测；主线程更新根 `current-note.md` |

**分配核对**：波次 0 = D1（1）；波次 1 = G1,G2（2）+ G4,B0,G3,A0（4）+ C1,C2（2）= 8；波次 2 = A1（1）；波次 3 = A2,A3,A4（3）+ B1,B2,B3,B4,B5（5）= 8；波次 4 = D2（1）；波次 5 = D3（1）。**合计 = 1+8+1+8+1+1 = 20 点** ✓（与 `topology.md §一` 一致）

## 二、工作包任务清单（逐点勾选）

### 波次 0 · 规划收口

- [ ] **D1 · GN-004 独立观察**：对四锚草案做独立观察，产出反馈　依赖 `四锚 v1`　判据 `FC0`　回退：`四锚 v1 修正版（完整重审）`
  - **首拉** `ses_232jpeygqr3nbotj7ovuikhi`：`terminal_reason=interrupted`（范围过大 / 过度思考；已按人类要求收窄为「只看计划本身」）
  - **二拉** `ses_cpqj4sr34cqilqbai7v26fwr`：`completed`，报 **HB-1 / HB-2 / HB-3 三条硬阻断** + 4 条非硬阻断反馈
  - **拉起历史（首拉~六拉）：见 `STATE.md §二`（唯一权威）**
- [ ] **主线程 · V1 提呈**：GN-004 无硬阻断后提呈人类裁决四锚（**不在本文件勾选范围，见 `checklist.md` CP0b**）

### 波次 1 · 基线冻结（P1a1）

- [x] **G1 · 事实口径与禁区表**：产出 `_shared/facts.md` + `_shared/forbidden.txt`　依赖 `人类裁决 + 00_宣发基线 + V3 + 亮点 JSON + 品牌 README`　判据 `FC1`　回退：`人类裁决原文 + 00_宣发基线`
  - **动作完成（闭合待验收）**：产物 + 收口证据在案（`_shared/g1_closure/CLOSURE_REPORT.md`；`prep/STATUS.md §三` 机判：`missing_ids = []` / 上屏禁区命中 0）。该收口件自报三值 **未闭合**（通道 B 独立主体注入未执行、A7「V3 `#N`」解释歧义待人类裁、`FACT-008` 署名模型 ID 当前不可判定）。**本行不判 FC1 闭合。**
- [x] **G2 · 合成引擎**：产出 `_shared/engine/**`（`renderFrame` / 品牌内联 / 字体 / 缓动 / 截图管道 / ffmpeg / `text_manifest` 导出 / 分片续渲）　依赖 `品牌 SVG + Inter + 本机字体`　判据 `FC2`　回退：`冒烟样片通过态 / Python+pycairo 兜底`
  - **动作完成（闭合待验收）**：`_shared/g2_closure/INDEX.md` 报 FC2 六项信号中 **5 项「证据齐备」**（冒烟 / 品牌几何 28 项 / 字重比值 4.4012 / manifest 导出 + 4 条红先证 / 时间墙五件套），**分片·续渲 1 项「未闭合（已修复+复绿，待判）」**；该索引明示**不宣称 FC2 闭合**、且读数**未经独立盲复算**（复核入口 = `g2_closure/RECHECK.md`）。
  - **v7 新增能力**：镜头级 `plate`（AI 底板合成，11 字段）与多分片丢帧修复，见 `engine/docs/INTERFACE.md §13` / `§14`；**契约冻结件** = `_shared/g2_closure/synthesis/CONTRACT_plate_v1.md`。契约新增**不改 FC2 定义**，仅扩 `spec` 能力面；E2E 于**真实 9 片 spec** 未跑（`§13/§14` 未闭合项）。

### 波次 1 · 基线冻结（P1a2，须在 G2 接口约定冻结后发车）

- [x] **G4 · 片尾 / 角标 / 节奏规范**：产出 `_shared/fragments/**` + `endcard.md` + `rhythm.md`　依赖 `人类裁决（署名 / 节奏）+ G2 loadFragment 接口约定`　判据 `FC4`（**G4 自身闭合，不依赖 9 片**）　回退：`人类裁决原文`
  - **动作完成（闭合待验收）**：`fragments/` 现有 `badge-simulated.fragment.json` / `endcard-signature.fragment.json`（+ 1 测试位）+ `endcard.md` + `rhythm.md`；**权威脚本钉定**见 `_shared/g4_closure/AUTHORITY.md`（6 项经 `test_entry_adapter.py` 真跑；明示**不宣称 FC4 闭合**）。未闭合：`rhythm.md §六` 片尾署名 0.3s/词 豁免仍待人类确认（`§七#1`）。
- [ ] **B0 · 样片验证**：跑 1 镜 768P（先 `--dry-run`），产出原始件 + `_shared/b0_report.md`　依赖 `mmx_video.py + key + promo_plan/05–09`　判据 `FC7`　回退：`--dry-run 预检 / 保留 task_id 续取`
- [x] **G3 · 声场合成器**：产出 `_shared/audio/**`（numpy/scipy 合成 + V4 短音混音 + loudnorm 双遍）　依赖 `模块15 V4 短音（只读）`　判据 `FC3`（**`-16 LUFS ±1.5` + 真峰值 `≤ -1.0 dBTP`**）　回退：`上一版可用配乐 / 纯 numpy 合成`
  - **动作完成（闭合待验收）**：`_shared/audio/README.md` 列 4 条配乐 + 4 件 `_norm` 交付级件 + 5 个 case（均经适配器）；`indep_audit` E12 独立读回 `_norm` 集 `I = -16.00/-16.00/-16.01/-16.00`、`TP = -2.98/-3.95/-3.72/-4.00`（落目标区间）。**残留**：`_raw` 未归一集与 `_norm` 集并存，交付口径仅 `audio/README.md:17` 一行文字钉死；`README` 自报**不宣告 FC3 闭合**。
- [x] **A0 · MG 参考清单**：产出 `_shared/ideas/references.md`（T1–T4 各 ≥3 条 + URL 复验 + 通用手法 + 叙事套路）　依赖 `网络 + G2 预览能力`　判据 `FC5`　回退：`已有刺探结果 + 重新检索`
  - **动作完成（闭合待验收）**：`_shared/ideas/references.md` + `assert_fc5.py` / `assert_fc5_out.json` / `red_green.json` + `fetch_status.py`（URL 复验）+ `indep_verify/`（18 件含独立核对）。**FC5 闭合未判**（URL 可访问性由 D2 / 独立复核承接）。
- [ ] **主线程 · V2 提呈**：B0 报告后提呈人类裁决全量预算与档位（**见 `checklist.md` CP1b**）

### 波次 1 · 基线冻结（P1b，须在 G1 闭合后发车）

- [x] **C1 · 01 文档口径统一**：删 W1-β；2,775 统一为「人类决策」；与 `00 §6.3` 差异对齐或登记呈人类　依赖 `人类裁决 + G1 口径表 + 00 §6.3`　判据 `FC9`　回退：`promo_plan/01 原文（改前必须先存快照）`
  - **动作完成（闭合待验收）**：变更档 `.eureka/documents/20261210_模块0_01口径统一.md`（`status: 已完成`）交通道 A（静态断言 GREEN / 5 项注入红先证）+ 通道 B（独立叶 `ses_csq4idlrihydsah5bxw2kiot`，4 问机判一致）；快照 + diff 落 `_shared/c_closure/snapshot|diff/`。**该档明示「不宣称 FC9 闭合」**；`≥86` vs `≈79（74–86）` 差异已并列留痕并登记呈人类，**未对齐**。
- [x] **C2 · 04 镜6 数字处理**：回源核实「嵌套≥5、全树≥2min」；核到补 `path:line`，核不到删除　依赖 `人类关键剧本.md 剧本2 + G1 口径表`　判据 `FC10`　回退：`promo_plan/04 原文（改前必须先存快照）`
  - **动作完成（闭合待验收）**：变更档 `.eureka/documents/20261210_模块0_04镜6数字处理.md`（`status: 已完成`）走「补 `path:line`」路径（`人类关键剧本.md:41` / `:43`，A6/A7 断言 + 红先证 + 独立叶 `ses_pwroldu5gsjoxp23nosd2jt6` 机判一致）；改前/改后 sha256 与 diff 在档。**该档明示「不宣称 FC10 闭合」**；`04:158` 的 `NUM-` 条目缺口已登记为跨支线依赖（G1 侧）。
  - **C2 是 A4 的跨波次门禁**（镜6 数字口径；C2 在波次 1、A4 在波次 3）；C2 挂起 → A4 延后至 C2 闭合，**不阻塞其余 7 片**（波次 3 实际宽度降为 4）

### 波次 2 · 试点

- [x] **A1 · 01 对内工程 Review 片（试点）**：idea（追溯 A0 + 差异说明）→ 分镜 → 实现 → 渲染 → 校验 → 试点结论　依赖 `G1/G2/G3/G4/A0 全部闭合`　判据 `FC6`（+ `FC14` 时长 ≤90s）　回退：`G2 冒烟样片 + G4 规范`
  - **动作完成（闭合待验收）· v8 追加**：产物在案（读数见 `STATE.md §三`）——成片 `宣传物料/01_对内工程Review/final/01_对内工程Review.mp4`（`h264` / 1920×1080 / 30fps / `nb_frames=1890` / 63.0s / 2,931,443 B / sha256 `6fc950338b7f1608eedc3568ab76d8863d705ff25fab35284efb63b360052d13`）；编排审计 `choreo_audit_baseline→after` 的 `BLOCK 48 → 0`（`WARN 0` / `INFO 7`）；渲染 63 分片（30 帧/片）7 轮全 `PASS`、`DONE` 63/63、残留帧 0；混音 `readback_final_mp4` `I=−16.02 LUFS / TP=−2.65 dBTP / LRA=3.9`；`text_manifest.json` 23 节点、**无 `plates` 键**（引擎导出未手改）；`text_plan.md` sha256 编排前后一致 `b14a39e2…872`。收口件 `A_GROUP_CLOSURE.md`（24,806 B）/ `PILOT_CONCLUSION.md`（61,244 B）/ 变更档 `.eureka/documents/20261212_模块0_A组01片MG制片.md`（42,368 B）。**本行不判 FC6 / FC14 闭合**（闭合归主张者 + 人类裁决）。**负向读数同样在案**：210 帧/片在适配器默认 `--rss-limit-mb 1024` 下 `BLOCKED`（`reason=resource_rss_high`，`child_rss_mb_max=1250.062`）→ 分片参数取 30 帧/片。
  - **v10 追加 · 01 片 v1.2（账目栏）部分落盘读数（只登记，不处置）**：新件 `scene.spec.json` **51,423 B** @ `2026-12-12 20:20:42` / sha256 `d89c3c2f83f888a9e76d93dac1fbd6b0ed48aa72f0d0c1b35f407f80eb991a3f` / `title="01 对内工程 Review · 账目栏 v1.2"` / **8 镜**（`S1,S2,S3,S4,S5,S6,S7,S9`）/ `duration_frames` 序列 `[150,210,300,270,210,255,255,150]` **合计 1800 帧 = 60.0 s @fps30** / 节点 **157**（shape 153 + text 3 + fragment 1）/ **仿真镜 0 个** / 顶层**无 `total_frames`、无 `duration` 字段**；新 `text_plan.md` **3,940 B / 32 行** @ `20:24:09` / sha256 `c5611242…63ab36`；生成件 `prep/gen_scene_spec_01.py` 18,705 B @ `20:20:08` / `prep/gen_text_plan_01.py` 6,812 B @ `20:24:06` / `prep/probe_layout_legal.py` 19,223 B @ `20:18:14` / `prep/layout_probe.json` 25,811 B @ `20:20:42`（逐件 sha256 见 `STATE.md §3.1`）。
  - **v10 追加 · 新旧并存冲突（待裁，本轮零处置）**：① **帧数口径冲突**：新 spec 合计 **1800 帧** vs 旧 `render/plan.json` `total_frames` **1890**（63 分片）vs 旧成片 `nb_frames=1890`（63.0 s）；② **旧渲染链未归档**：旧 `render/`（`plan.json` 4,085 B / `state.json` 16,465 B / `shards/` 63 分片 252 文件 / `snapshots/` 2 件 / `film.mp4` / `ffprobe.json` / `ffprobe_final.json` / `text_manifest.json` 8,599 B / `render_runs.md` 7,764 B / `audio/` / `evidence/` / `verify/` / `CHECKS*.md` / `CHOREO.md` / `choreo_audit_*.json` / `concat.txt`）与旧成片 `final/01_对内工程Review.mp4` **一律仍在原位**；`01_对内工程Review/` 顶层**无任何 `_archive*` 目录**；③ **`idea.md`（4,826 B @ `12-10 22:59`）/ `shots.md`（4,407 B @ `12-10 22:58`）仍旧版**，与 v1.2 spec 不同步。
  - **v10 追加 · 代码级判读（非实跑，不作实跑结论）**：`01_对内工程Review/render/scripts/a_render.py:111` 守卫 `if old.get("plan") != plan or int(old.get("total_frames", -1)) != total:` → `:113` 抛 `plan_mismatch: 已冻结计划与本次不一致（禁止改 shard_frames；…`；`:89` 的 `total = int(norm["total_frames"])` 取自本次 spec。⇒ **在旧 `plan.json` / `state.json` / `shards/` 未归档的前提下，以 1800 帧 spec 续渲与已冻结 1890 帧计划不一致**（**读源码判读，未实跑复现**）。**引擎侧无 `plan_mismatch` 字面**（`_shared/engine/**` 56 个 `.py`/`.md` 全量扫描命中 0）→ 属**片级脚本**，非引擎契约。
  - **v10 追加 · 三条禁令**：**不得**据本条归档或改写任何 `宣传物料/**` 件（本轮**零写入**）；**不得**据本条判 A1 / FC6 / FC14 闭合；**不得**把旧成片（1890 帧 / 63.0 s）当作 v1.2（1800 帧 / 60.0 s）的产物。**待裁项**（归档口径 / 续渲前计划重建方式 / `idea.md`·`shots.md` 同步口径）见 `STATE.md §四`「v10 追加接续入口」B-1。
- [ ] **D1（第二轮）· 首片观察**：GN-004 观察 A1，硬阻断则阻断放行 A2–A4　依赖 `A1 产物`　判据 `FC0`　回退：`A1 重做`
  - **状态：未完成 · v8 追加（如实登记，不得勾选）**：两次拉起均未产出反馈文本——① `ses_h3lqmrvbmgrpqu6f3cvvwoy2` = `EUREKA_NOT_READY`（执行面瞬态）；② **无最终 assistant 文本**，`task_id` 未回传（**记「缺失 + 原因：拉起方未回传」**）。换手降级为 `general` 异主体叶，产物落 `宣传物料/_shared/gn004_feedback/`（`obs_a1_indep_verify.py` 46,045 B + `obs_a1_indep_readings_meta.json` 49,999 B + `obs_a1_indep_readings_pixel.json` 64,000 B + `frames_recheck/` 10 PNG + `_logs/` 32 件，mtime `2026-12-12 05:22–05:24`），但脚本首部自述「**异主体；不等于 GN-004 独立审查**」→ **不得计入 D1、不得据此放行 A2–A4**。处置路径 = `STATE.md §四` 第 2 条。
- [x] **B 组波次 1 · 05–09 prompt 收紧 + 零成本机判**（v8 追加 · 非 20 点之一，属波次 3 P3a-B 的**前置收紧动作**）　依赖 `B0 报告 §四 建议`（`_shared/b0_report.md:218`）　判据：**无新判据**（不改 FC8 / FC14；本行只登记动作与机判读数）　回退：`prompt_tighten_diff_0N.md` 与 `prep/snapshot_*` 为改前基线
  - **动作完成（闭合待验收）**：读数为实测（见 `STATE.md §三`）——37 条可执行行 `problems 67 → 0`、`cjk=0` / `digits=0` / `frozen_clause=37/37`；37 条 dry-run 全 `rc=0` / `ok=true` / `dry_run=true` / `16:9` / `768P`；`raw/` 新增仅 `sNN.dryrun.json` 37 件、`mp4=[]`；key 扫描 `scanned_files=641` / `hit_count=0`；准备层回归 6/6 `PASS`（`wall_actual_total=3.56` / `verdict_conflicts=0`）；收口前后五片 `api/**`+`raw/**` 59 件 `ALL_AGG` 逐字相同（`5192c0f2…662e`）。收口件 `B_GROUP_CLOSURE.md`（54,401 B）/ 变更档 `.eureka/documents/20261212_模块0_B组05-09prompt收紧.md`（31,671 B）。**本行不判 FC8 闭合；05–09 真跑仍被 V2 挡住。**
  - **v10 追加 · 零成本批逐片读数（本行只登记动作事实与读数，不判 FC8 / FC11b / FC14 闭合）**：
    - **05 = 已完成**（v8 之后新增的零成本批）：写面四件已改并与改前快照 sha256 **differ**——`storyboard.md` 10,194 → **27,871 B** @ `19:54:53`；`api/PLAN.md` 13,918 → **18,140 B** @ `19:55:39`；`checks/README.md` 3,855 → **5,898 B** @ `19:53:13`；验证件 `prep/zero_cost_verify_05.py` **27,702 B / 674 行** @ `19:57:23`；组级契约 `prep/B_GROUP_CONTRACT_zero_cost.md` **27,595 B / 348 行** @ `19:17:16`；证据目录 `prep/zero_cost_evidence_05_20261212T180000Z_run7/`（`summary.json` 2,797 B + `adapter.log` 788 B + 子目录 11 件，含 `stdout.log` **15,223 B** / `result.json` 6,559 B），另有 `run1`–`run6` 六个更早证据目录；改前快照 `prep/snapshots/zero_cost_prep_20261212/`（含 `SNAPSHOT.json` + `POST_CHANGE.sha256.json` + 三件正文副本）在场。**`05` 无 `review/` 目录。**
    - **08 = 已完成**：`storyboard.md` 13,637 → **29,952 B** @ `19:34:58`；`api/PLAN.md` 23,884 → **28,001 B** @ `19:32:31`；`checks/README.md` 4,131 → **6,529 B** @ `19:32:37`；`review/README.md` 6,041 → **12,860 B** @ `19:32:50`（四件**全部 differ**）；验证件 `prep/zero_cost_verify_08.py` **40,903 B / 884 行** @ `19:34:07`；报告 `prep/zero_cost_verify_08_report.json` **49,087 B / 1,821 行** @ `19:35:07`；证据目录 `prep/zero_cost_evidence_08_20261212T113503Z_13928/`（`summary.json` 2,839 B + `adapter.log` 687 B + 子目录 10 件，含 `result.json` 6,919 B），另有 3 个更早证据目录；改前快照在场（含 `SNAPSHOT.json` / `SNAPSHOT.md` / `POST_CHANGE.sha256.json` + `api/` `checks/` `review/` 三子目录）。
    - **09 = 已完成 + 独立复核 v2**：写面四件 `storyboard.md` **26,890 B** @ `16:53:32` / `api/PLAN.md` **27,610 B** @ `16:53:47` / `checks/README.md` **6,261 B** @ `16:53:56` / `review/README.md` **11,150 B** @ `16:54:25`；改前快照目录在场但**仅含 `PRE_CHANGE.sha256.json` 891 B + `POST_CHANGE.sha256.json` 1,254 B，无快照正文副本**；**独立复核 v2**：`prep/indep_recheck_zero_cost_09.py` **72,927 B / 1,542 行** @ `20:23:23` / sha256 `878a7c16…1243403`；证据目录 `prep/indep_recheck_evidence_09_20261212T122326Z_9036/`（`summary.json` 2,815 B + `adapter.log` 667 B + 子目录 11 件，含 `indep_recheck_readings.json` **78,720 B** / `stdout.log` 78,924 B），另有更早 `indep_recheck_evidence_09_20261212T121510Z_29576/`。**独立复核 v2 ≠ GN-004 独立审查，不得计入 D1。**
    - **07 = 未开始**：`prep/` **零 `zero_cost*` 件**、**无 `prep/snapshots/` 目录**；写面目标仍为 v8 prompt 收紧后状态（`storyboard.md` 10,350 B @ `12-10 23:04:47` / `api/PLAN.md` 18,786 B @ `02:52:13` / `api/COMMANDS.md` 12,729 B @ `03:23:44` / `checks/README.md` 4,701 B @ `12-10 23:06:09` / 无 `review/`）；`prep/prompt_tighten_diff_07b.md` 7,232 B @ `02:53:36`。
    - **06 = 未开始**：`prep/` **零 `zero_cost*` 件**；`prep/snapshots/` 2 项均为 idea 重做快照（`snapshot_20261212T045338Z_06_idea_redo` / `…_complete`），**无 `zero_cost_prep_20261212`**。
    - **`_shared/prep/snapshots/zero_cost_prep_20261212` 不存在**：`_shared/prep/` **无 `snapshots` 目录**（`os.listdir` 抛 `FileNotFoundError`）→ 改前快照实际落**各片自己的** `0N_*/prep/snapshots/`。
  - **v10 追加 · 本行三值与禁令**：本行**不判 FC8 / FC11b / FC14 闭合**；**不入册任何脚本自报 PASS / 全绿 / 零命中**（纪律 1）；**不自我勾选独立复算项**（纪律 2）；**05 / 08 / 09 的完成事实不构成 V2，也不构成任何片级批准**；**V2 未发生 ⇒ 05–09 真跑仍被挡**。

### 波次 3 · 全量（P3a-A）

- [x] **A2 · 02 对外一般用户片**　依赖 `G1 + G2 + G3 + G4 + A0 + A1（试点结论）+ D1（首片放行门）`　判据 `FC6 + FC14`　回退：`A1 试点通过态`
  - **动作完成（闭合待验收）· v10 追加**：**原勾选为 `- [ ]`**，v10 改为 `- [x]` = **动作完成（闭合待验收）**（勾选至多表示动作完成；闭合须证据，见 `checklist.md`）。产物在案（读数见 `STATE.md §3.1`）——成片 `宣传物料/02_对外_一般用户/final/02_对外_一般用户.mp4`（**2,660,900 B** @ `2026-12-12 19:31:10` / sha256 `0993fb2d622713795181dee4414ed23f542b85f21213965edc3a123852b5f14c`）；`render/ffprobe_final.json` `h264` / 1920×1080 / SAR 1:1 / DAR 16:9 / 30fps / `nb_frames=2100` / `duration=70.000000` / `yuv420p` + aac 48000 Hz 2ch；`render/plan.json` `total_frames=2100` / `shard_frames=30` / `plan` 70 项；`render/shards/` **70 分片 / 280 文件 / 零字节 0**（`DONE` 70 / mp4 70）；`render/state.json` `runs` 11 / `shards` 70；`render/text_manifest.json` **6,422 B**（`text_nodes=17`、**无 `plates` 键**）；`render/render_runs.md` **45,503 B / 663 行**；`review/` **13 件**（PNG 11 张，含 `frame_01_S1_60.png` / `frame_11_S15_1980.png`）；`render/audio/audio_report.json` `readback_final_mp4` `input_i=-16.02` / `input_tp=-2.65` / `input_lra=3.9`；`prep/A2_GATE_PACKAGE_02_v1.md` 17,791 B @ `19:40:22` 在案。**本行不判 FC6 / FC14 / FC4b / FC11 闭合**（闭合归主张者 + 人类裁决）。**「成片已出」≠ 闭合。**
  - **D1 放行门口径（v10 明示）**：`A1 → D1 → A2–A4` 拓扑硬门**本轮未开**（D1 结论层仍缺失）；**A2 成片已出属动作事实，不构成放行，也不构成 D1 结论层补齐**。
- [x] **A3 · 03 对外技术用户片**　依赖 `G1 + G2 + G3 + G4 + A0 + A1（试点结论）+ D1（首片放行门）`　判据 `FC6 + FC14`　回退：`A1 试点通过态`
  - **动作完成（闭合待验收）· v10 追加**：**原勾选为 `- [ ]`**，v10 改为 `- [x]` = **动作完成（闭合待验收）**。产物在案（读数见 `STATE.md §3.1`）——成片 `宣传物料/03_对外_技术用户/final/03_对外_技术用户.mp4`（**4,281,590 B** @ `2026-12-12 19:31:25` / sha256 `296613d5556d989176fdf4ffe258ce9fdf07fb19784374af14c4fdda69539ad5`）；`render/ffprobe_final.json` `h264` / 1920×1080 / SAR 1:1 / DAR 16:9 / 30fps / `nb_frames=2490` / `duration=83.000000` / `yuv420p` + aac 48000 Hz 2ch；`render/plan.json` **5,385 B** @ `19:20:16`（`total_frames=2490` / `shard_frames=30` / `plan` 83 项）；`render/shards/` **83 分片 / 332 文件 / 零字节 0**（`DONE` 83 / mp4 83）；`render/state.json` `runs` 21 / `shards` 83；`render/text_manifest.json` **12,055 B**（`text_nodes=32`、**无 `plates` 键**）；`render/render_runs.md` **28,577 B / 316 行**（含 `§十三 本件不宣称的内容` + `§十四 6 条待裁项`）；`review/` **7 件**（PNG 6 张，含 `frame_04_S11_2070.png`）；`render/audio/audio_report.json` `readback_final_mp4` `input_i=-16.02` / `input_tp=-2.6` / `input_lra=3.7`。**本行不判 FC6 / FC14 / FC4b / FC11 闭合。** **「成片已出」≠ 闭合。**
  - **v9 旧表述引文（保真，不静默删除）**：v9 记「**A3 工作包三值仍 `未闭合`**（理由：**成片未渲染**；「准备件落 v2」≠ 闭合）」/「**9 片成片进度仍 1/9**」/「**A3 成片未渲**：…`03_对外_技术用户/` **无 `final/*.mp4`**」/「**下一步 = 渲染（唯一未做的实质工作）**」/「**渲染装置缺口（必读）**：`03_对外_技术用户/render/` 当前**只有 `scripts/gen_scene_spec_03.py`**，无 `plan.json` / `state.json` / 分片台账」。**v10 磁盘实测**：成片已在场；`03/render/` **14 项**（含 `plan.json` / `state.json` / `shards/` 83 分片 / `film.mp4` / `ffprobe_final.json` / `text_manifest.json` / `render_runs.md` / `CHECKS.md` / `audio/` / `evidence/` / `verify/` / `scripts/` 9 个 `.py` + `__pycache__`）。⇒ **A3 三值仍 `未闭合`**，但**理由由「成片未渲染」改为「FC6 / FC14 / FC4b / FC11 闭合未判」**；**9 片成片进度 1/9 → 3/9**。
  - **D1 放行门口径（同 A2）**：`A1 → D1 → A2–A4` 硬门**本轮未开**；**A3 成片已出不构成放行**。
  - **本片待裁 / 待修项（只登记，不处置）**：`render_runs.md §十四` 6 条（`§十四-1` S7 刻度同色同悬未改稿 / `§十四-2` `idea_v2 §9.1` 八项观感类保持 `当前不可判定` / `§十四-3` `case_items_present.py` 硬路径待修 / `§十四-4` 组级 `review_extract.py`·`review_facts_map.py` 的 01 片硬编码 + `1e-9` 秒级判据待修 / `§十四-5` `render/scripts/` 件数三方读数并列 / `§十四-6` `child_rss_mb_max` 越过 1 GB 线待裁）。
- [ ] **A4 · 04 对外学术研究用户片**　依赖 `G1 + G2 + G3 + G4 + A0 + A1（试点结论）+ D1（首片放行门）+ C2（镜6 数字口径）`　判据 `FC6 + FC14`　回退：`A1 试点通过态；C2 挂起则延后（跨波次门禁，不阻塞其余 7 片）`
  - **v10 追加（只登记）**：**A4 仍 `- [ ]`**——`04_对外_学术研究用户/` **无 `final` 目录**，`render/` 仅 `scripts/`；`prep/DIAGNOSIS_04_v1.md` 68,262 B @ `20:01:41` + `prep/diagnosis_04_readings.json` 235,771 B @ `19:56:19` 在场（**04 诊断叶写面在勘察时点仍在变动**；本轮**不读判其内容、不作任何判定**）。`scene.spec.json` 29,961 B（10 镜 / 2490 帧 / 83.0 s / 节点 86 / 仿真镜 `["S7"]`）。

### 波次 3 · 全量（P3a-B，限 2 路交替）

- [ ] **B1 · 05 长程实践片**（AI + 代码合成；含 `raw/`）　依赖 `G1 + G2 + G3 + G4 + B0（报告）+ V2（裁决）`　判据 `FC8 + FC14`（≤75s）　回退：`B0 样片 + V2 裁决；raw/ 保留`
- [ ] **B2 · 06 集团军集群片**（同 B1；**须补 API prompt 越界字样排除 + 母题差异化声明**）　依赖 `同 B1`　判据 `FC8 + FC14`　回退：`同 B1`
- [ ] **B3 · 07 永不遗忘片**（同 B1；**须补 API prompt 越界字样排除 + 母题差异化声明**）　依赖 `同 B1`　判据 `FC8 + FC14`　回退：`同 B1`
- [ ] **B4 · 08 独立司法系统片**（同 B1；**须落 `review/fc11b_frames.md`**：独立判读叶抽帧 ≥6 帧逐帧判读，无 APPROVED 盖章 / 证书 / 绿勾 / 放行手势 / 过滤器薄膜）　依赖 `G1 + G2 + G3 + G4 + B0（报告）+ V2（裁决）`　判据 `FC8 + FC11b + FC14`　回退：`同 B1`
- [ ] **B5 · 09 前后摇对决片**（同 B1；**须落 `review/fc11b_frames.md`**：独立判读叶抽帧 ≥6 帧逐帧判读，无血腥 / 凶器 / 真实殴打 + 无具体竞品名）　依赖 `G1 + G2 + G3 + G4 + B0（报告）+ V2（裁决）`　判据 `FC8 + FC11b + FC14`　回退：`同 B1`

### 波次 4 · 独立核验

- [ ] **D2 · 事实盲复算与禁区扫描**：9 片 `text_manifest.json` 逐条映射口径表 + 机读禁区扫描 + 角标覆盖率 + 署名串覆盖 + **B4/B5 视觉隐喻逐帧判读**　依赖 `9 片产物 + G1`　判据 `FC11` + `FC11b` + `FC4b`　回退：`9 片产物 + G1 口径表（可重跑）；问题退回对应叶修`

### 波次 5 · 人类签收

- [ ] **D3 · 人类活测签收**：观感 / 体感 / 价值裁决 / 最终签收　依赖 `D2 通过`　判据 `FC12`　回退：`D2 通过态`
- [ ] **主线程 · G2 closeout**：更新根 `current-note.md` 七字段，或写 `G2=N/A + 理由`　依赖 `D3 签收`　判据 `FC13`　回退：`current-note.md 原状`

### 9 片准备包（v7 追加 · 不是 A1–A4 / B1–B5 的成品闭合）

> **口径**：下列勾选只针对**准备包**（`README` / `idea|storyboard` / `shots` / `text_plan` / `scene.spec.json` / `checks` / `prep/STATUS` / `api/PLAN`+`api/COMMANDS`+`raw/README` / 08·09 `review/README`）。**A1–A4、B1–B5 的「成品片」判据（FC6 / FC8 / FC14 / FC11b）一律仍 `- [ ]` 未完成**——9 片均无 `final/*.mp4`、无 `text_manifest.json`、05–09 无真实 API 原始件。
> **v10 追加口径更正（只追加，不改上句原文）**：上句末「9 片均无 `final/*.mp4`、无 `text_manifest.json`」**已被磁盘推翻** —— 截至 v10 勘察时点（`20:50:08–21:05:42`）**01 / 02 / 03 三片均有 `final/*.mp4` 与 `render/text_manifest.json`**；`04`–`09` 无 `final` 目录。**本行只更正事实描述，不改勾选口径**（「成品片」判据 FC6 / FC8 / FC14 / FC11b 的闭合**一律未判**）。旧表述原文保留于上句。
> **v10 追加 · 防误读（勾选 ≠ 闭合）**：上句「A1–A4、B1–B5 的『成品片』判据一律仍 `- [ ]` 未完成」指**判据闭合未判**，与 §二 中 A1 / A2 / A3 三行的勾选框（`- [x]` = **动作完成（闭合待验收）**）**不矛盾**——本文件 §〇 与 §二 末「勾选至多表示动作完成；闭合须证据」为统一口径。**A2 / A3 的 FC6 / FC14 / FC4b / FC11 闭合一律未判**；`A1 → D1 → A2–A4` 放行门**未开**。

- [x] **01 准备包 7/7 件**：动作完成（闭合待验收）· 14 镜 / 1890 帧 / 63.0s（上限 90s）· 仿真镜 1 · 上屏文字 23 · 只需 MG 动画
- [x] **02 准备包 7/7 件**：动作完成（闭合待验收）· 15 镜 / 67.0s · 仿真镜 1 · 23 节点 · 只需 MG 动画
- [x] **03 准备包 7/7 件**：动作完成（闭合待验收）· 12 镜 / 77.5s（余量 12.5s）· 34 节点 · 只需 MG 动画
- [x] **04 准备包 7/7 件**：动作完成（闭合待验收）· 10 镜 / 83.0s（**余量 7.0s，最紧**）· 镜6 数字已落 `FACT-041/042`（`C2/FC10` 非本片宣称）
- [x] **05 准备包 9/9 件**：动作完成（闭合待验收）· 11 镜 / 60.0s · AI 6 镜 + 代码 5 镜 · 待 V2 后 6 镜 API + 5 镜 MG
- [x] **06 准备包 9/9 件**：动作完成（闭合待验收）· 13 镜 / 69.0s · AI 7（含 6 混合）+ 代码 6 · 12 仿真镜全带角标（残差 R-2）
- [x] **07 准备包 9/9 件**：动作完成（闭合待验收）· 10 镜 / 65.0s · AI 4 / 混合 3 / 代码 3 · 5 条无 `facts` 条目的诗意文案**按 J1 不上屏**；`raw/` 7 个 `*.dryrun.json`（零成本）
- [x] **08 准备包 10/10 件**：动作完成（闭合待验收）· 11 镜 / 66.0s · AI 8（含 2 混合）+ 代码 3 · FC11b **仅模板就绪**，成片后须异主体 ≥6 帧判读
- [x] **09 准备包 10/10 件**：动作完成（闭合待验收）· 10 镜 / 58.0s · AI 9（全混合）+ 代码 1 · FC11b **仅模板就绪**

> **齐备性机判**：`case_items_present.py` `problems = 0`；**件数读数见 `STATE.md §三`**（v8 起本段不复述具体数值，旧表述引文见 §九 v8）。四类机械校验（facts id / 时长上限 / 停留与闪切 / spec 合法性 + 红先证 / 禁区串）整轮 **6/6 PASS**，证据目录 `_shared/prep/assertions/run_final_20261210T151118Z/`；器械自检两向（9 片未落盘判 FAIL；fixture 判 PASS）在 `assertions/selftest_fixture_run1/`。**本段不判任何 FC 闭合**——`prep/STATUS.md` 明示「不作任何 FC 闭合声明」。

> 勾选至多表示**动作完成**；**闭合须证据**（见 `checklist.md`）。

#### v10 追加 · 9 片准备包行数值 vs 磁盘 spec 实测（并列登记 · 磁盘优先 · **只登记，不改上列任何一行**）

> **性质**：本小节是 v10 独立读盘复核中**新发现的锚点–磁盘不符**（不在主线程转述的 7 条内）。**上列 9 行准备包勾选与数值一字未改**；本节只并列登记磁盘实测。**不作归因、不作裁定、不判任何 FC 闭合。**

| 准备包行（上表原文，**未改**） | 磁盘 `scene.spec.json` 实测（Homura 读盘） | 判定 |
|---|---|---|
| `01 准备包 7/7 件` · **14 镜 / 1890 帧 / 63.0s** · 仿真镜 1 · 上屏文字 23 | **v1.2 新 spec**：**8 镜** / 逐镜 `duration_frames` 合计 **1800 帧 = 60.0 s** / **仿真镜 0 个** / spec `text` 节点 **3** / 节点 157（`scene.spec.json` 51,423 B @ `20:20:42`，sha256 `d89c3c2f…91a3f`）。**旧渲染链 manifest**（`render/text_manifest.json` 8,599 B）：`total_frames=1890` / `text_nodes=23` / `title="01 对内工程 Review · 我们付出了多少，我们就有多少底气"` | **不符（新旧并存）** —— 该行与**旧**渲染链一致，与 **v1.2 新 spec 不一致**。见 §二 A1 行 v10 追加与 `STATE.md §四` B-1 |
| `02 准备包 7/7 件` · **15 镜 / 67.0s** · 仿真镜 1 · **23 节点** | **15 镜**（一致）/ `duration_frames` 合计 **2100 帧 = 70.0 s** / 仿真镜 `["S1"]`（**1 个**，一致）/ spec 节点 **89**（shape 71 + text 15 + fragment 2 + brand 1）/ `render/text_manifest.json` `text_nodes=17`（`scene.spec.json` 33,815 B @ `14:16:33`，sha256 `27426581…44489f`） | **部分不符** —— 镜数与仿真镜数一致；**67.0 s vs 实测 70.0 s**、**23 节点 vs spec 89 节点 / manifest 17 文本节点** 口径不一致。**成因不作归因**（02 片 idea 于 `14:16` 增强回写后 spec 已变） |
| `03 准备包 7/7 件` · **12 镜 / 77.5s（余量 12.5s）** · **34 节点** | **v2 spec**：**13 镜** / 合计 **2490 帧 = 83.0 s**（FC14 余 **7.0 s**）/ 节点 **247**（shape 215 + text 30 + fragment 2）/ 仿真镜 `["S11"]` / `render/text_manifest.json` `text_nodes=32`（`scene.spec.json` 113,391 B，sha256 `82ebd91b…4e5`） | **不符（v9 已登记数值漂移，本轮补磁盘实测）** —— v9 §4.3.3 表下注已写「按 v1 数值（32,022 B / 4,471 B / 34 行 / 12 镜 / 2325 帧）的核对均已失效」；本轮**补记 v2 实测值** |
| `04 准备包 7/7 件` · 10 镜 / 83.0s（余量 7.0s） | **10 镜** / 合计 **2490 帧 = 83.0 s**（余 7.0 s）/ 节点 86 / 仿真镜 `["S7"]`（29,961 B @ `2026-12-10 23:09:06`） | **一致** |
| `05 准备包 9/9 件` · 11 镜 / 60.0s | **11 镜** / 合计 **1800 帧 = 60.0 s** / 节点 71 / 仿真镜 **0 个**（15,872 B @ `2026-12-10 23:58:59`） | **一致**（镜数 / 时长） |
| `06 准备包 9/9 件` · **13 镜 / 69.0s** · **12 仿真镜全带角标（残差 R-2）** | **11 镜** / 合计 **1875 帧 = 62.5 s** / 节点 **106** / 仿真镜 **`["S6"]`（1 个）** / `title="同一张版面 · 06 组织与集群（甲案 v1）"`（`scene.spec.json` 20,000 B @ `2026-12-12 13:31:15`） | **不符** —— 镜数 13→11、时长 69.0→62.5 s、仿真镜 12→1。**成因不作归因**（06 片 `prep/snapshots/` 有 `snapshot_20261212T045338Z_06_idea_redo` / `…_complete` 两个 idea 重做快照）。**「12 仿真镜全带角标」这一表述与现行 spec 的 1 个仿真镜不一致 → 登记为待核** |
| `07 准备包 9/9 件` · 10 镜 / 65.0s | **10 镜** / 合计 **1950 帧 = 65.0 s** / 节点 76 / 仿真镜 `["S8"]`（17,107 B @ `2026-12-10 23:58:59`） | **一致** |
| `08 准备包 10/10 件` · 11 镜 / 66.0s | **11 镜** / 合计 **1980 帧 = 66.0 s** / 节点 102 / 仿真镜 `["S6","S10"]`（23,764 B @ `2026-12-10 23:58:59`） | **一致** |
| `09 准备包 10/10 件` · 10 镜 / 58.0s | **10 镜** / 合计 **1740 帧 = 58.0 s** / 节点 127 / 仿真镜 **0 个**（28,440 B @ `2026-12-10 23:58:59`） | **一致** |

> **本小节纪律**：① **上表左列（准备包行原文）一字未改**；② 不改任何判据 / 不判任何 FC 闭合 / 不改任何准备包勾选；③ 「不符」处**只登记实测值**，**不作归因、不作裁定**；④ 06 片「12 仿真镜」与现行 spec 1 个仿真镜的差异**登记为待核**（须主线程 / 口径 owner 核）；⑤ 01 / 03 属**新旧并存**（旧渲染链未归档 / v1→v2 已归档），02 / 06 属**时点差异**（spec 已被后续轮次改写），**成因均不作归因**。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| **P1a1** `{G1, G2}` | 写面两两不相交：G1 = `_shared/facts.md` + `forbidden.txt`；G2 = `_shared/engine/**` ✓；无内部严格依赖 ✓；装置：G2 用 Chromium、G1 无装置 → 无冲突 ✓。**G1 必须先发车**（9 片 + C1/C2 + D2 的共同前置），与 G2 同批不构成返工风险（G2 不消费 G1） |
| **P1a2** `{G4, B0, G3, A0}` | 写面两两不相交：G4 = `_shared/fragments/**` + `endcard.md` + `rhythm.md`；B0 = `宣传模块/out/b0_sample/**` + `_shared/b0_report.md`；G3 = `_shared/audio/**`；A0 = `_shared/ideas/references.md` ✓；无内部严格依赖 ✓；装置：G4/A0 共用 Chromium（串行启动）、B0 用 API、G3 用 CPU ✓。**须在 G2 `loadFragment` 接口约定冻结后发车**（失效隔离：G2 返工会连带 G4/A0） |
| **P1b** `{C1, C2}` | 写面两两不相交：C1 = `promo_plan/01` + 变更档；C2 = `promo_plan/04` + 变更档 ✓；二者之间无严格依赖 ✓；无装置 ✓。**二者均严格依赖 G1 口径表**（产物输入）→ 须在 G1 闭合后发车，**不得与 G1 同批**（HB-1 修正） |
| **P3a-A** `{A2, A3, A4}` | 写面两两不相交（`宣传物料/02_*/` `03_*/` `04_*/`）✓；**波次 3 内两两无严格依赖**（机械推导确认：A2/A3/A4 各自依赖波次 1–2 的 G1/G2/G3/G4/A0/A1/D1，均为跨波次前置）✓；装置共用 Chromium → 限 3 路并发 + 错峰 ✓。**A4 的 C2 前置是跨波次门禁**（C2 在波次 1 P1b）：C2 未闭合则 A4 不得开工，但**不缩小波次 3 的结构宽度**（v3 修正 HB-2'） |
| **P3a-B** `{B1, B2, B3, B4, B5}` | 写面两两不相交（`宣传物料/05_*/` … `09_*/`，各含 `raw/` 与 `review/`）✓；**波次 3 内两两无严格依赖**（机械推导确认：五者各自依赖波次 1 的 G1/G2/G3/G4/B0 + V2，均为跨波次前置）✓；装置：API 异步提交（inflight ≤30，RPM 300）+ 本地合成错峰 ✓。**限 2 路交替**（成本闸门：失败退额不可判定，避免 5 路同时跑偏）。**B4/B5 另须由 group lead 拉起独立判读叶落 `review/fc11b_frames.md`**（判读叶非 20 点之一，写面归本片 `review/`，台账在本片 `storyboard.md` 登记） |
| **跨组 P3a-A ∥ P3a-B** | A 组与 B 组写面不相交；A 组只用 Chromium，B 组用 API + Chromium + ffmpeg → 装置通过调度共存（实际宽度 5 = 3 A + 2 B，`topology.md §五`）✓ |

> **B4 取最大核对**：波次 1 的 8 点中，理论最大独立集 = 7（`{C1,C2,G2,G3,G4,A0,B0}`，不含 G1）；但 G1 是 9 片 + C1/C2 + D2 的共同前置，必须进首批发车，故取 6（`{G1,G2,G3,G4,A0,B0}`）+ 2（C1/C2 置后）。**该取舍已归因**（G1 前置性 > 独立集大小）。**波次 3 的 8 点机械重算确认两两独立 → 8 已最大**（v2 曾拆 7+1 并称「7 已最大」，被 GN-004 三拉 HB-2' 否定，v3/v4 已合并为 MIS-3 = 8）。拆成 a1/a2/b 三批是**失效隔离 + 成本闸门**收窄，非结构缩宽（`topology.md §五` 宽度声明已归因）。

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。**禁止编造 ID**。

### 4.1 本规划回合已发生的委派（波次 0 勘察，8 叶全部只读刺探）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 勘察-01至04要点 | 勘察-P1 | general | 通读 01–04 + 00 + 审查汇总，结构化要点 | 只读；不落盘 | 6 点结构化摘要 | 本台账 | 重跑该叶 | `ses_tuef6d5yfz22qodavsufdzj5` | 已完成 |
| 勘察-05至09剧本 | 勘察-P1 | general | 通读 05–09 + 00，结构化要点 | 只读；不落盘 | 6 点结构化摘要 + 撞车总表 | 本台账 | 重跑该叶 | `ses_e2nrusgoxdeagoqutaw7fmtc` | 已完成 |
| 勘察-API适配器 | 勘察-P1 | general | 宣传模块适配器能力取证（禁付费调用） | 只读；仅 dry-run | 7 点能力勘察 | 本台账 | 重跑该叶 | `ses_yedxszmlyaktzok4vlddaza5` | 已完成 |
| 勘察-渲染技术栈 | 勘察-P1 | general | 本机渲染栈实测探针（%TEMP% 一次性） | 只读；禁装依赖 | 7 点技术栈取证 | 本台账 | 重跑该叶 | `ses_dgwc6ut4ruh73yse4bvjocyd` | 已完成 |
| 勘察-MG参考检索 | 勘察-P1 | general | T1–T4 参考检索 + 通用手法 + 叙事套路 | 只读；禁编造 URL | 6 节参考报告 | 本台账 | 重跑该叶 | `ses_hu4e5dply6w7fptbv2tegmhc` | 已完成 |
| 勘察-素材与品牌 | 勘察-P1 | general | 品牌资产 + 事实底盘 + 亮点池 + 既有视觉素材 | 只读 | 6 节盘点清单 | 本台账 | 重跑该叶 | `ses_3febg6z4loh4pmdt6tqgh6mu` | 已完成 |
| 勘察-仿真可行性 | 勘察-P1 | general | 三路径评估（禁起实例） | 只读；禁 spawn | 6 节路径评估 | 本台账 | 重跑该叶 | `ses_5x7ierb5ta7z555lq6xjg3az` | 已完成 |
| 勘察-音轨能力 | 勘察-P1 | general | 音景资产 + 本地合成 + AI 音轨 + TTS 探查 | 只读；禁付费 | 6 节音轨方案 | 本台账 | 重跑该叶 | `ses_5dxw7a7oqfjx7qupyua4hs33` | 已完成 |

### 4.2 执行期委派（20 点主体行逐点台账；三值与批次级状态见 `STATE.md §二`，本标题不复述）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| D1 | — | GN-004 | 四锚独立观察（+ 波次 2 首片观察） | `topology.md §八` D1 brief；不告知结论 | 反馈记录落 `宣传物料/_shared/gn004_feedback/` | `note.md §四` | 四锚当前版本（完整重审） | **拉起历史见 `STATE.md §二`**（六拉已完成） | **进行中**（见 `STATE.md §二`） |
| G1 | P1a1 | general | 事实口径与禁区表 | `topology.md §八` G1 brief | `_shared/facts.md` + `forbidden.txt` | `note.md` | 人类裁决原文 + `00_宣发基线.md` | 待回填（启动后填入真实拉起 ID） | 未开始 |
| G2 | P1a1 | general | 合成引擎 | `topology.md §八` G2 brief | `_shared/engine/**` + 冒烟样片 + `ffprobe.json` | `note.md` | 冒烟样片通过态 / pycairo 兜底 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| G4 | P1a2 | general | 片尾 / 角标 / 节奏规范 | `topology.md §八` G4 brief | `_shared/fragments/**` + `endcard.md` + `rhythm.md` | `note.md` | 人类裁决原文 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| B0 | P1a2 | general | 1 镜 768P 样片验证 | `topology.md §八` B0 brief | `宣传模块/out/b0_sample/**` + `_shared/b0_report.md` | `note.md` + V2 记录 | `--dry-run` 预检 / 保留 task_id | 待回填（启动后填入真实拉起 ID） | 未开始 |
| G3 | P1a2 | general | 声场合成器 | `topology.md §八` G3 brief | `_shared/audio/**` + 响度读回 | `note.md` | 上一版可用配乐 / 纯 numpy | 待回填（启动后填入真实拉起 ID） | 未开始 |
| A0 | P1a2 | general | MG 参考清单 + URL 复验 | `topology.md §八` A0 brief | `_shared/ideas/references.md` + URL 复验记录 | `note.md` | 已有刺探结果 + 重新检索 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| C1 | P1b | general | 01 文档口径统一 | `topology.md §八` C1 brief | `promo_plan/01` diff + 变更档 | `note.md` | `promo_plan/01` 原文（改前先存快照） | 待回填（启动后填入真实拉起 ID） | 未开始 |
| C2 | P1b | general | 04 镜6 数字处理 | `topology.md §八` C2 brief | `promo_plan/04` diff + 回源记录 + 变更档 | `note.md` | `promo_plan/04` 原文（改前先存快照） | 待回填（启动后填入真实拉起 ID） | 未开始 |
| A1 | — | general | 01 对内工程 Review 片（试点） | `topology.md §八` A1–A4 brief | `宣传物料/01_对内工程Review/**` + 试点结论 | `note.md` | G2 冒烟样片 + G4 规范 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| A2 | P3a-A | general | 02 对外一般用户片 | `topology.md §八` A1–A4 brief | `宣传物料/02_对外_一般用户/**` | `note.md` | A1 试点通过态 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| A3 | P3a-A | general | 03 对外技术用户片 | `topology.md §八` A1–A4 brief | `宣传物料/03_对外_技术用户/**` | `note.md` | A1 试点通过态 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| A4 | P3a-A | general | 04 对外学术研究用户片 | `topology.md §八` A1–A4 brief | `宣传物料/04_对外_学术研究用户/**` | `note.md` | A1 试点通过态；**C2 挂起则延后** | 待回填（启动后填入真实拉起 ID） | 未开始 |
| B1 | P3a-B | general | 05 长程实践片 | `topology.md §八` B1–B5 brief | `宣传物料/05_概念剧本_长程实践/**`（含 `raw/`） | `note.md` | B0 样片 + V2 裁决；`raw/` 保留 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| B2 | P3a-B | general | 06 集团军集群片 | `topology.md §八` B1–B5 brief（+ prompt 越界字样补入 + 母题差异化） | `宣传物料/06_概念剧本_集团军集群/**`（含 `raw/`） | `note.md` | 同 B1 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| B3 | P3a-B | general | 07 永不遗忘片 | `topology.md §八` B1–B5 brief（+ prompt 越界字样补入 + 母题差异化） | `宣传物料/07_概念剧本_永不遗忘/**`（含 `raw/`） | `note.md` | 同 B1 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| B4 | P3a-B | general | 08 独立司法系统片 | `topology.md §八` B1–B5 brief（+ FC11b 盖章红线） | `宣传物料/08_概念剧本_独立司法系统/**`（含 `raw/`） | `note.md` | 同 B1 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| B5 | P3a-B | general | 09 前后摇对决片 | `topology.md §八` B1–B5 brief（+ FC11b 非暴力红线） | `宣传物料/09_概念剧本_前后摇对决/**`（含 `raw/`） | `note.md` | 同 B1 | 待回填（启动后填入真实拉起 ID） | 未开始 |
| D2 | — | general | 事实盲复算 + 禁区扫描 + 视觉隐喻判读 | `topology.md §八` D2 brief；不采信制作方对账表；判读者须异主体 | `_shared/verify/**` | `note.md` | 9 片产物 + G1（可重跑） | 待回填（启动后填入真实拉起 ID） | 未开始 |
| D3 | — | 主线程（非 subagent） | 人类活测签收 | — | 签收记录 | `note.md §三` | D2 通过态 | 主线程（非 subagent） | 未开始 |
| 主线程 closeout | — | 主线程（非 subagent） | G2 全局锚点同步 | — | 根 `current-note.md` 七字段 | `note.md §三` | `current-note.md` 原状 | 主线程（非 subagent） | 未开始 |

> **组级包 / 组级 owner**（rules-0 §四-11 不可留空）：
> - **分支 G 组级包** = `_shared/**` 共享基线（口径 / 引擎 / 声场 / 片尾规范）；owner = G 组 group lead（待拉起，由主线程从 task 结果捕获 `task_id` 后回填）。
> - **分支 A 组级包** = MG 叙事一致性与节奏口径 + A1 试点结论；owner = A 组 group lead（待回填）。
> - **分支 B 组级包** = 混合比例口径（哪些镜 AI / 哪些镜代码）+ B0 实测结论；owner = B 组 group lead（待回填）。
> - **分支 C / D** = 无组级层（已判扁平，`topology.md §七`）；填 `—`。

### 4.3 执行期委派（v7 追加：本轮批次 · 组级 lead 与关键修复 / 失败记录）

> **性质**：本表是**执行期实际发生过的拉起**（由主线程在 v7 同步时逐字交出）。`actual agent id` = `task` 工具返回的 `task_id`，**逐字照抄，未改写**。
> **归属纪律**：下表只登记「拉起方给出的标签 + 真实 `task_id`」；**组级 lead 内部叶的逐点归属以各组收口件（`_shared/g1_closure/` / `g2_closure/` / `g4_closure/` / `audio/` / `ideas/` / `prep/STATUS.md §八` 等）为准**，本文件**不臆断标签→工作包的映射**。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 组级 lead A | — | general | 组级 lead（组内叶与残差见该组收口件） | 由拉起方下发；按 `topology.md §八` 通用约束 ①–⑧ | 该组收口件 + 叶台账 | `note.md §四` | 该组最近已知有效状态 | `ses_6tktmqyoho7bmhs532tqslxe` | 已拉起（闭合待验收） |
| 组级 lead B | — | general | 组级 lead | 同上 | 该组收口件 + 叶台账 | `note.md §四` | 同上 | `ses_wfnywifx464krw4rm7susefc` | 已拉起（闭合待验收） |
| 组级 lead C | — | general | 组级 lead（C1 / C2 文档口径修订） | 同上 | `_shared/c_closure/**` + 2 份变更档 | `note.md §四` | `promo_plan/01` / `04` 改前快照 | `ses_32axwva4oghx7bgy322rhtxs` | 已拉起（闭合待验收） |
| 组级 lead D | — | general | 组级 lead（9 片准备包） | 同上 | `_shared/prep/**`（含 `STATUS.md`） | `note.md §四` | 各片准备包原件 | `ses_pnj6rkz2fhworbpg3zezhkqg` | 已拉起（闭合待验收） |
| 组级 lead E | — | general | 组级 lead | 同上 | 该组收口件 + 叶台账 | `note.md §四` | 同上 | `ses_zfmblbgnquw46f22jgsana7l` | 已拉起（闭合待验收） |
| 组级 lead F | — | general | 组级 lead（G4 / FC4 权威脚本钉定） | 同上 | `_shared/g4_closure/AUTHORITY.md` 等 | `note.md §四` | 同组快照 | `ses_bpnxvj5odnwxvydl5sxdg4yu` | 已拉起（闭合待验收） |
| 组级 lead G（独立） | — | general | 独立组级 lead（与制作叶异主体） | 同上；不告知他人结论 | 独立核验产物 | `note.md §四` | 独立重跑 | `ses_xlrxuw7ehtpnc23wysnevebt` | 已拉起（闭合待验收） |
| 组级 lead H | — | general | 组级 lead（plate 合成能力 / §13·§14） | 同上 | `engine/plate.py` + `INTERFACE.md §13/§14` + `CONTRACT_plate_v1.md` | `note.md §四` | 无 `plate` 时旧行为（向后兼容 §13.13） | `ses_5kastkmvo3tfgcxyuo5j65s3` | **超硬顶未终态**（拉起方记录，未给终态） |
| J1 | — | general | 叶 J1（本轮批次） | 同上 | 该叶产物 | `note.md §四` | 该叶最近有效状态 | `ses_23mynuzrj4j4rb4lehetnm5q` | 已拉起（闭合待验收） |
| J2 | — | general | 叶 J2（本轮批次） | 同上 | 该叶产物 | `note.md §四` | 同上 | `ses_hg6qkepmuzpckhptl2zga7yx` | 已拉起（闭合待验收） |
| I | — | general | 独立盲复算（准备层） | 只给 9 片准备包 + `_shared` 基线；**不预告知结论** | `_shared/indep_audit/**`（`REPORT.md` + `INDEP_AUDIT_SUMMARY.json`） | `note.md §四` | 可重跑（脚本 + 证据目录在案） | `ses_jna4ly62iwdpwolt7wngdn6s` | 已交付（闭合待验收） |
| K-fix | — | general | 关键修复叶（plate 多分片丢帧 / P0·P1） | 同上；红先证 + 绿后证须经适配器 | `g2_closure/synthesis/fix/**` + `INTERFACE.md §14.4` 证据表 | `note.md §四` | 回滚到修复前引擎快照 | `ses_ktk4gxabtv2vf6vlr5bbdwcj` | 已交付（闭合待验收） |

**失败记录（`model_stream_stalled`，逐字 `task_id`；均**无产物落盘 / 已换手重派**）**：

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 失败-01 | — | general | 该次拉起的任务包 | — | 无（未落盘） | 本条台账 | 换手 / 拆原子包重派 | `ses_tefb7q7fppxekpwq5nxnsptf` | **失败（`model_stream_stalled`）** |
| 失败-02 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_elcwidyrwqf7mewxuio6fips` | **失败（`model_stream_stalled`）** |
| 失败-03 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_r22ivv77cg5bourppcgfbkti` | **失败（`model_stream_stalled`）** |
| 失败-04 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_vbu62tbvv25cvm7nj72xuxx6` | **失败（`model_stream_stalled`）** |
| 失败-05 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_invkzeoufp6e56qcft3ojsyu` | **失败（`model_stream_stalled`）** |
| 失败-06 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_vb3mvsq3f4ughlfxp5ftfswy` | **失败（`model_stream_stalled`）** |
| 失败-07 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_koj7p2xaejiy44lusq34i2ma` | **失败（`model_stream_stalled`）** |
| 失败-08 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_xsmb6zhv35py3xjfxvynhq6e` | **失败（`model_stream_stalled`）** |
| 失败-09 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_px35nvvscbnexynqnnnuydjn` | **失败（`model_stream_stalled`）** |
| 失败-10 | — | general | 同上 | — | 无（未落盘） | 本条台账 | 同上 | `ses_fu6v5aclzjnv5kgkdyxdgiaj` | **失败（`model_stream_stalled`）** |

> **失败模式（记入 `STATE.md §五`）**：单包读取体积过大 / 长 prompt → 停滞；处置 = **换手 + 拆原子包 + 先落盘再思考**。
> **另 1 处已修复记录的失败**（非本表 id）：`g1_closure/CLOSURE_REPORT.md` 记前驱 `ses_ejcdv52numozrfol6izcjxkl` 亦因 `model_stream_stalled`（latency 175805ms）零落盘失败 → 由 `retry_count = 2` 的收口叶接续。C1 通道 B 独立叶 `ses_csq4idlrihydsah5bxw2kiot` 首拉亦停滞、**同一 `task_id` 续接后 completed**。

#### 4.3.1 v8 追加批（2026-12-12 · A 组 01 制片 / B 组 prompt 收紧 / D1 第二轮）

> **来源纪律**：本小节 `task_id` 由**主线程在 v8 同步时逐字交出**（本文件照抄，未改写、未补全）。**无 `task_id` 者写「缺失 + 原因」，不代填。** 组内叶的逐点归属仍以各组收口件为准。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| A 组 lead（v8） | — | general | 组级 lead · 01 片制片到成片（编排 / 渲染 / 混音 / 收口） | 由拉起方下发；片内写面隔离 | `A_GROUP_CLOSURE.md` + `PILOT_CONCLUSION.md` + 变更档 | `note.md §十` | 01 片 `render/snapshots/` 与 `text_plan.md`（sha256 `b14a39e2…872`） | `ses_ekv5vqqtdtcyki4v4jqe5sk5` | 已拉起（`completed`；闭合待验收） |
| A 组叶 L0（v8） | — | general | 叶 L0（渲染装置探针：`_probe/probe_{render,shard210}*`） | 同上 | `_probe/**` 读数 | 本条台账 | 重跑探针 | `ses_d3mxeptjgwxs7ia3uszh6xco` | 已拉起（闭合待验收） |
| A 组叶 L1（v8） | — | general | 叶 L1（按组收口件登记，本文件不臆断其逐点归属） | 同上 | 组收口件登记的该叶产物 | 本条台账 | 该叶最近有效状态 | `ses_oaqc5lcxfygfotb26bxu4twd` | 已拉起（闭合待验收） |
| A 组叶 L2（v8） | — | general | 叶 L2（渲染分片执行；`render_runs.md` 为本叶台账） | 同上 | `render/shards/**` + `render_runs.md` | 本条台账 | 复用已 `DONE` 分片 | `ses_fczepiagghv62xsdnnk5yb4m` | 已拉起（闭合待验收） |
| A 组叶 L3（v8） | — | general | 叶 L3（按组收口件登记） | 同上 | 组收口件登记的该叶产物 | 本条台账 | 同上 | `ses_fqpeml7w7neyt7ivdjeb5itc` | 已拉起（闭合待验收） |
| A 组叶 L4（v8） | — | general | 叶 L4（按组收口件登记） | 同上 | 组收口件登记的该叶产物 | 本条台账 | 同上 | `ses_tqpqegkye2e5jjaj3hsi6zwz` | 已拉起（闭合待验收） |
| A 组叶 L5（v8） | — | general | 叶 L5（混音 / 响度；`render/audio/audio_report.json`） | 同上 | `render/audio/**` | 本条台账 | `mix_raw.wav` 重跑 | `ses_2ixxomffgtz62byzoyvribsy` | 已拉起（闭合待验收） |
| A 组叶 L6（v8） | — | general | 叶 L6（抽帧 / 校验；`review/` 10 帧 + `CHECKS*.md`） | 同上 | `review/**` + `render/CHECKS*.md` | 本条台账 | 重抽帧 | `ses_4ljmtx3hqjf6qojet5wvw5v4` | 已拉起（闭合待验收） |
| B 组 lead · 首拉（v8） | — | general | 组级 lead · 05–09 prompt 收紧 + 零成本机判 | 同上 | （零落盘） | 本条台账 | 换手重派 | `ses_rvrxnlgyifmz5g7nnw4lpvih` | **失败（`model_stream_incomplete`；类别名由拉起方给出）** |
| B 组 lead · 二拉（v8） | — | general | 同上 | 同上 | **产物已全部落盘**（prompt/dryrun/rawfp/sk 五组报告 + diff 件）；失败发生在**写收口文档阶段** | 本条台账 | 换手补齐 | `ses_z5vndbajffephrefzvwhgsca` | **失败（`model_content_filtered`；类别名由拉起方给出）** |
| B 组收口补齐叶（v8） | — | general | 收口补齐（`B_GROUP_CLOSURE.md` + 变更档） | 同上 | `05_*/prep/B_GROUP_CLOSURE.md` + `.eureka/documents/20261212_模块0_B组05-09prompt收紧.md` | 本条台账 | 重建收口件 | `ses_f7lvy6mezofjmpzz56h42b34` | 已拉起（闭合待验收）。**保留意见**：该 id 在收口件内由「`title` + `parentID` 读数匹配」得出（非 `task` 工具逐字返回），收口件自标 `§八 U-taskid` 待拉起方复核；本行按主线程交出值登记 |
| D1 第二轮 · 首拉（v8） | — | GN-004 | 观察 A1 首片（硬阻断则阻断 A2–A4） | 无知之幕；只读被审产物 | （零反馈文本 / 零落盘） | `STATE.md §二` | 重拉 / 降级 | `ses_h3lqmrvbmgrpqu6f3cvvwoy2` | **失败（`EUREKA_NOT_READY`，执行面瞬态；零落盘）** |
| D1 第二轮 · 二拉（v8；**v8.1 状态栏更正**） | — | GN-004 | 同上 | 同上 | **实质产物在案**（`宣传物料/_shared/gn004_feedback/`：`obs_a1_indep_verify.py` 46,045 B + `readings_meta.json` 49,999 B + `readings_pixel.json` 64,000 B + `frames_recheck/` 10 PNG + `_logs/` 32 件；mtime `2026-12-12 05:22–05:24`）；**结论层缺失**（零 `.md`） | `STATE.md §二` / `§三` | 降级为异主体叶 / 补结论层 | **缺失** | **失败（无最终 assistant 文本）** → **v8.1 更正**：D1 精确状态 = **观察实质已发生（产物在案）+ 结论陈述层缺失**；三值仍 **`未闭合`**。`task_id` 缺失原因 = 拉起方未回传，**不代填** |
| D1 降级叶（异主体，非 GN-004）（v8；**v8.1 状态栏更正**） | — | general | 独立复算（A1 首片）：hash / ffprobe / manifest / 禁区 / 响度 / 分片 / 自证扫描 | 只读被审产物；写面仅 `_shared/gn004_feedback/**` | 同上三份读数件 + 抽帧 | `STATE.md §三` | 重跑脚本 | **缺失** | 已交付（**非 GN-004**；`task_id` 缺失原因 = 拉起方未回传，不代填）。其读数报出 **C-1**（`j1.hard_unsupported_count=1`）与 **C-2**（`forbidden_scan.near_miss_normalized=1`）→ 见 `note.md §四 审查记录` |

> **B 组叶清单（来源 = `B_GROUP_CLOSURE.md §十`，叶自报，**未经拉起方逐字复核**，故不并入上表 `actual agent id` 栏）**：05 `ses_ido723gz5kgrzjworqyzbwjy` / 06 `ses_262it37knvzwk7ivtinoaszr` / 07 首拉 `ses_e25urxtnji7ibemgzdyjimtg`（failed）/ 07b 换手 `ses_swqvwne7ez4zhx5glvelgu4v` / 08 `ses_lt3aqfffi3ps7pu5nh4dfj32` / 09 `ses_kqmcjbztkwuz5ow5hapw3lsn` / 独立盲复算 `ses_kczjrwhqo3nfejwdfn6w37tu`。**复核要求**：拉起方以 `task` 工具返回逐字确认后方可转正入表。

#### 4.3.2 v8.1 补登记批（2026-12-12 续接轮 · 主线程复核后指派）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| **Homura · v8 现状对齐与追加批** | — | **Homura** | 状态管理者：① 独立读盘复核 19 条事实基准；② 六件锚点 v8 追加批（含三处锚点–磁盘不符更正）；③ 净化判断（量化 + 档位建议，不执行）；④ v8.1 三项补登记（本表 / D1 精确状态 / C-1·C-2 实质发现） | 读面全仓；写面 `.eureka/.anchors/**` + `.eureka/documents/**`；**禁写** `current-note.md` / `public/**` / `.eureka/rules|skills|config/**` / `modules/**` / 宣传侧只读 | 六件 v8（`STATE` / `tasks` / `checklist` / `spec §十三` / `topology §十四` / `note §十`）+ 变更档 `.eureka/documents/20261212_模块0_锚点v8现状对齐.md` | `note.md §十` / `STATE.md §6.2`·`§6.3` | 改前快照 `snapshot_v8_20261212/` 与 `snapshot_v8_1_20261212/`（逐件 sha256）逐件覆盖回退 | `ses_clxp6br6kwxpz4xfkbuvucdk` | 已交付（**闭合待验收**，由主线程复核）。**本行不宣称任何 FC / 检查点闭合** |

> **归属说明**：本行 `actual agent id` 由**拉起方（主线程）逐字提供**，本文件照抄；同轮另有两条 GN-004 拉起失败记录（首拉 `ses_h3lqmrvbmgrpqu6f3cvvwoy2` = `EUREKA_NOT_READY` 零落盘；二拉**无 ID 回传** = 写「缺失 + 原因」，见 §4.3.1）与一条异主体降级叶（**ID 缺失**，不代填）。

#### 4.3.3 v9 追加批（2026-12-12 · 03 片 idea v2 落盘批）

> **来源纪律**：本小节 `task_id` 由**主线程逐字提供**，本文件照抄，未改写、未补全。**无 ID 者写「缺失 + 原因」，不代填。**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| 代表 A（T-A 协商方） | — | `lelouch-a` | 03 片 idea 视觉增强协商（R1–R4 立场稿 A 侧 + 独立复算） | 由拉起方下发；只读被审件 | `03_对外_技术用户/idea_rework/r{1,2,3,4}_lelouch-a.md` | `note.md §十一` | 该侧上一轮立场稿 | `ses_2bnhg4szeojwkjqymzle25zh` | 已拉起（闭合待验收） |
| 代表 B（T-A 协商方） | — | `schneizel-b` | 同上（B 侧） | 同上 | `.../r{1,2,3,4}_schneizel-b.md` | `note.md §十一` | 同上 | `ses_clstbrupqahay7rgjrqjzabm` | 已拉起（闭合待验收） |
| 代表 B · 首拉（失败） | — | `schneizel-b` | 同上 | 同上 | 无（**零产出**） | 本条台账 | 重拉 | `ses_iskkyd4nvvunnfkmm6udwldd` | **失败（`EUREKA_NOT_READY`；零产出）→ 未计入表决** |
| 落盘叶 S | — | general | 03 片 spec 生成脚本 + `scene.spec.json` 落盘 | 由拉起方下发 | `render/scripts/gen_scene_spec_03.py` + `scene.spec.json` | `checklist.md §8.1` | 重跑脚本（幂等） | `ses_nuinvddrwd7uelbvslsb6hq6` | 已拉起（闭合待验收） |
| 落盘叶 D | — | general | 03 片 `text_plan`（manifest 回读取帧位） | 同上 | `text_plan.md`（32 行） | `checklist.md §8.1` | 重跑回读 | `ses_c52xwhjraqasim5xgskllnqt` | 已拉起（闭合待验收） |
| 落盘叶 E | — | general | 03 片文档三件 + `_archive_v1` 归档 | 同上 | `shots.md` / `README.md` / `checks/README.md` + `_archive_v1/` | `checklist.md §8.1` | `_archive_v1/` 原件 | `ses_f7afkmfjvr7oujzmdxigyfk7` | 已拉起（闭合待验收） |
| 定稿叶 | — | general | `idea_v2.md` 定稿 + `§R5 修正登记`（贴边口径回改「镜长−3」） | 同上 | `idea_v2.md` 的 `§R5` 段 | `checklist.md §8.1` | 改前快照 | `ses_5r2dpzlonuguiq7i7n6kynq5` | 已拉起（闭合待验收） |
| **Homura · v9 追加批** | — | **Homura** | 状态管理者：① 独立读盘复核（7 条结构自检复算 + `anim.start_frame>0` 计数 + 逐件字节 / sha256）；② 四锚 v9 追加批；③ 数值差异逐条比对 | 读面全仓；写面 `.eureka/.anchors/**`；**禁写** `宣传物料/**` / `.eureka/specs/**` / `public/**` / `current-note.md` | `STATE` / `tasks` / `checklist` / `note` v9；`spec.md` / `topology.md` **零改动** | `STATE.md §6.4` | 改前快照 `snapshot_v9_20261212/`（逐件 sha256） | **缺失**（拉起方未回传；本文件不代填，待回传后补登记） | 已交付（**闭合待验收**） |

> **归属说明**：代表 A / B 与四条叶的 `task_id` 均由主线程**逐字提供**；`ses_iskkyd4nvvunnfkmm6udwldd` = 代表 B 首拉失败、**零产出、未计入表决**。
>
> **⚠️ 数值漂移提醒（下一手必读）**：`scene.spec.json` 与 `text_plan.md` 已由 **v1 换为 v2**；`_archive_v1/` 是 v1 的**唯一权威副本**。任何按 v1 数值（32,022 B spec / 4,471 B text_plan / 34 行文字 / 12 镜 / 2325 帧）做的核对**均已失效**。

#### 4.3.4 v10 追加批台账（2026-12-12 · 锚点–磁盘不符对齐批）

> **来源纪律（本小节最硬的一条）**：本小节**所有 `actual agent id` 栏一律写「待主线程回填」**。理由：① 本轮 5 路委派由**主线程**拉起，`task_id` 只能由**拉起方**从 `task` 工具返回逐字捕获（`rules-7-a §二`：`actual_agent_id` 唯一来源 = 拉起方捕获，**不采信 subagent 自述**）；② Homura **不得代填**、**不得推测**、**不得用标签 / 文件名 / 序号充当 ID**；③ 主线程回传后由主线程回填，或由主线程指派补登记。**本轮 Homura 自身的 `task_id` 同样写「待主线程回填」**（与 v9 行同一口径，不自报）。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| **A-01 lead**（主线程本轮 5 路之一） | — | general | 由主线程下发（本文件**不臆断其逐点归属**） | 由拉起方下发 | 由拉起方定义 | `note.md §十二` | 由拉起方定义 | **待主线程回填** | **进行中（写面在勘察时点仍在变动）** |
| **A-23 lead**（主线程本轮 5 路之一） | — | general | 同上 | 同上 | 同上 | `note.md §十二` | 同上 | **待主线程回填** | **进行中（写面在勘察时点仍在变动）** |
| **B 组 lead**（主线程本轮 5 路之一） | — | general | 同上 | 同上 | 同上 | `note.md §十二` | 同上 | **待主线程回填** | **进行中（写面在勘察时点仍在变动）** |
| **独立核验叶**（主线程本轮 5 路之一） | — | general | 同上 | 同上 | 同上 | `note.md §十二` | 同上 | **待主线程回填** | **进行中（写面在勘察时点仍在变动）** |
| **04 诊断叶**（主线程本轮 5 路之一） | — | general | 04 片诊断（`prep/DIAGNOSIS_04_v1.md` 68,262 B @ `20:01:41` + `prep/diagnosis_04_readings.json` 235,771 B @ `19:56:19` 在场） | 同上 | 同上 | `note.md §十二` | 同上 | **待主线程回填** | **进行中（写面在勘察时点仍在变动）** |
| **Homura · v10 追加批** | — | **Homura** | 状态管理者：① 独立读盘复核 7 条锚点–磁盘不符（+ 新发现 1 类：9 片准备包行数值 vs spec）；② 改前快照 `snapshot_v10_20261212/`；③ 四锚 v10 追加批；④ 变更档 `.eureka/documents/20261212_模块0_锚点v10现状对齐.md` | 读面全仓（含 `宣传物料/**` / `.eureka/documents/**` / `.eureka/specs/**` / 根 `AGENTS.md` / `current-note.md` **只读**）；写面 = `.eureka/.anchors/specs/eureka-promo-9films/**` + `.eureka/.anchors/.anchor-drafts/snapshot_v10_20261212/**` + `.eureka/documents/20261212_模块0_锚点v10现状对齐.md`；**禁写** `宣传物料/**` / `.eureka/specs/**` / `public/**` / `.eureka/rules|skills|config/**` / 根 `current-note.md` / `modules/**` / `promo_plan/**` / `宣传模块/**` / 参考仓 | `STATE`（§一 / §二 / §3.1 / §四 / §五 / §6.5）/ `tasks`（§二 / §4.3.4 / §七 / §九）/ `checklist`（§二 / §三 CP3 / §十）/ `note`（§十二）；`spec.md` / `topology.md` **零改动** | `STATE.md §6.5` / `note.md §十二` | 改前快照 `snapshot_v10_20261212/`（六件 + `FIXED_RECORD.md` + `fixed_manifest.json` 逐字节副本 + `SNAPSHOT_MANIFEST.json`，逐件 sha256）逐件覆盖回退 | **待主线程回填**（拉起方未回传；本文件**不代填、不自报**） | 已交付（**闭合待验收**）。**本行不宣称任何 FC / 检查点闭合**；**未把任何工作包 / FC / 检查点标为「已闭合」** |

> **归属说明**：① 上表 5 路委派的存在性来自**主线程转述**（`A-01 lead` / `A-23 lead` / `B 组 lead` / `独立核验叶` / `04 诊断叶`）；Homura **独立可核的只有写面痕迹**（如 04 片 `prep/` 两件在场），**任务包内容 / brief / 预期产物 / 回退点一律不臆断**，故写「由拉起方下发 / 定义」。② **5 路委派的写面在 v10 勘察时点仍在变动** → 本批全部读数为**时点快照**（`20:50:08–21:05:42`；`21:05:42` 复测 41 件零变动），**不得当作终态**。③ **本表不判任何一路的完成 / 失败**——状态栏一律「进行中（写面在勘察时点仍在变动）」，**不得**据磁盘在场推断某路已完成。

## 五、任务依赖

- **外部**：
  - `promo_plan/00–09` + `_审查意见汇总.md` + `_reviews/`（稳定）
  - `test_reports/promo_research/RESEARCH_REPORT_V3.md` + `RESEARCH_EVIDENCE_FINAL.json`（稳定）
  - `modules/模块11_品牌资产/`（只读，稳定）
  - `modules/模块15_音景资产/assets/audio/` V4（只读，稳定）
  - `宣传模块/adapters/mmx_video.py` + key（代码稳定 / **额度波动**）
  - 本机渲染栈（稳定）
  - 人类裁决 6 项 + 片尾署名（**已冻结**）
- **内部严格链**（**仅产物输入关系**；接口边 / 调度边不在此列，见 `topology.md §4.1` 接口边行）：
  - `四锚 v1 → D1 → V1 → Homura 固定 → 波次 1`
  - `G1 → {A1,A2,A3,A4,B1,B2,B3,B4,B5,C1,C2,D2}`（**含 C1 / C2 = 产物输入，HB-1 修正**）
  - `G2 → {A1,A2,A3,A4,B1,B2,B3,B4,B5}`；`G3 → 同`；`G4 → 同`
  - `A0 → {A1,A2,A3,A4}`
  - `B0 → V2 → {B1,B2,B3,B4,B5}`
  - `A1 → D1(首片观察) → {A2,A3,A4}`（**放行门**）
  - `C2 → A4`（**镜6 数字口径，HB-2 修正为串行边**）
  - `9 片 → D2 → D3 → 主线程 G2 closeout`
- **门（[V] / 人类裁决点）**：
  - **V1**（四锚批准）— 波次 0 末
  - **V2**（全量预算与档位）— 波次 1 P1a2 末（B0 后）
  - **V3**（交付前终验签收）— 波次 5
  - **潜在请示点**：C1 口径无法对齐（`≥86` vs `≈79（74–86）`）→ 呈人类；B0 判 AI 不可用 → 呈人类重裁；额度耗尽 → 呈人类；**时长超 FC14 上限 → 声明理由 + 呈人类**；**片尾署名模型 ID 与实际不符 → 呈人类**；**渲染分片后单片仍 >5min → 呈人类请示豁免**
- **三段交接**：由 `spec.md §十` + `note.md` 承载。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| **D1** | 四锚字段完整性静态扫描（对照物清单齐备，计数见 `STATE.md §三`） | GN-004 盲测探针：抽样重入（把四锚交给无上下文新会话接续）+ 拓扑独立复算 + 对照物完整性 | GN-004 反馈记录 |
| **G1** | 静态断言：口径表条目数 + 逐条来源字段非空 + 禁区词表存在 + 人类裁决口径条目存在 | **注入验证**：向独立主体提供 `facts.md`，要求其只用该表回答 9 片候选文案的口径归属 → 机判「答不出 / 答错」= 口径表不完备 | `_shared/facts.md` + 断言输出 + 注入记录 |
| **G2** | 冒烟渲染 1s 样片 + `ffprobe` 读回（h264 / 分辨率 / 帧率 / 帧数）+ 品牌几何像素断言 + 中文字重断言 + `text_manifest.json` 导出断言 + 分片/续渲/≤5min 时间墙断言 | **注入验证**：向引擎传入一段含「仿真界面镜头 + 数字 + 品牌 logo」的测试分镜 → 渲染 → 断言输出片含角标串 / 数字串 / logo 像素特征；并断言故意传非法参数会失败（红先证） | `_shared/engine/**` + 冒烟样片 + `ffprobe.json` + 注入记录 |
| **G3** | 产物 wav 存在 + 时长 ≥30s + `loudnorm` **双遍测量**读回落在 **`-16 LUFS ±1.5`（`-17.5 ~ -14.5 LUFS`）** + 真峰值 **`≤ -1.0 dBTP`** + 与 V4 短音混音 rc=0 **且混音后复测仍落同一区间** | **行为验证**：ffmpeg 无限源陷阱红先证（故意缺 `d=` 应被脚本拒绝 / 已被 `-t` 上限兜住，不写盘爆炸） | `_shared/audio/**` + `loudnorm` 双遍 JSON + 响度读回 + 混音后复测 |
| **G4** | 片尾署名串逐字比对（§五 O6）+ 角标片段存在 + `rhythm.md` 含「关键信息位停留 ≥2.0s」「无 <0.3s 闪切」「字幕每行 ≥0.3s/词」三条可 grep 条文。**G4 自身闭合不依赖 9 片**（v2 修正，HB-3） | **注入验证**：向 G2 引擎传入「片尾 + 仿真镜头」测试分镜 → 渲染 → 断言输出片含署名串与角标串（**用引擎验证片段可用性，不依赖 9 片成品**） | `_shared/fragments/**` + `endcard.md` + `rhythm.md` + 片段渲染样片 |
| **A0** | URL 复验（HTTP 状态码全部 200/可访问）+ T1–T4 各 ≥3 条计数 + 每条 5 字段非空 | **独立复核**：由独立主体抽查 ≥2 条参考的手法归纳是否与原文一致（防编造） | `_shared/ideas/references.md` + URL 复验记录 |
| **B0** | `--dry-run` 预检 rc=0 + 原始件存在（mp4 / json / log / prompt）+ `ffprobe` 读回 | **红先证**：故意传非法参数（如 `--duration 3`）应 rc=2（实测已证）；真跑 1 镜并断言画面内是否出现可读中文 / logo（验证 J3 判断） | `宣传模块/out/b0_sample/**` + `_shared/b0_report.md` |
| **C1** | 01 原文静态扫描：W1-β 零命中 + 「拍板」与「决策」用词一致性 + 与 `00 §6.3` 差异清单 | **注入验证**：向独立主体提供修订后 01，要求其判断「2,775 是什么口径、拍板是多少」→ 机判答案是否与 G1 一致 | `promo_plan/01` diff + 变更档 |
| **C2** | 04 原文静态扫描：镜6 数字是否带 `path:line`；回源记录存在 | **注入验证**：向独立主体提供 `人类关键剧本.md`，要求其独立判断「嵌套≥5、全树≥2min」是否有出处 → 机判是否与 C2 结论一致 | `promo_plan/04` diff + 回源记录 + 变更档 |
| **A1–A4** | `ffprobe`（h264 / 16:9 / 帧数 / **时长 ≤90s**=FC14）+ `text_manifest.json` 与口径表对账（差异为空）+ 仿真镜头角标串断言 + 片尾署名串断言（FC4b 由 D2 核验）+ 抽帧（每片 ≥3 帧，**判读者须异主体**） | **端到端行为链**：从「idea 文档 → 分镜 → 渲染 → 成品片」全链复跑（由独立主体按 `storyboard.md` 重跑，不采信制作方渲染记录）；并断言关键信息位停留 ≥2.0s、无 <0.3s 闪切（按 `text_manifest.json` 时间码机判） | `宣传物料/0N_*/**`（`ffprobe.json` / `facts_map.md` / `text_manifest.json` / `final/*.mp4`） |
| **B1–B5** | 同 A1–A4（**时长 ≤75s**=FC14）+ `raw/` 清单完整性断言（每镜 mp4 / json / log / prompt 四件齐）+ 精确层代码合成断言（AI 镜内不得含上片文字，文字须在 `text_manifest.json` 且标注来源为合成层）+ **母题差异化声明存在** + **B2/B3 prompt 含越界字样排除** + **B4/B5 落 `review/fc11b_frames.md`**（FC11b，判读叶 task_id 登记于本片 `storyboard.md`） | **端到端行为链**：从「storyboard → API 原始件 → 合成 → 剪辑 → 成品片」全链复跑；并断言 `raw/` 与成品的时间码对应关系可追溯 | `宣传物料/0N_*/**`（含 `raw/`） |
| **D2** | 9 片 `text_manifest.json` 逐条映射口径表（**独立重算，不采信 `facts_map.md`**）+ **机读禁区词表扫描零命中** + 角标覆盖率 100%（FC4b）+ 署名串覆盖 9/9（FC4b）+ **B4/B5 抽帧 ≥6 帧/片** | **盲复算**：D2 由独立主体执行，其输入只有 9 片产物 + G1 口径表；**红先证**：故意往一份临时副本注入一条越界词与一条无来源文字，断言扫描能报出（两跑制）。**FC11b 视觉隐喻判读**：判读者须与制作该片的叶不同主体，逐帧留痕（帧号 + 判定 + 依据） | `_shared/verify/**`（对账表 + 扫描输出 + 逐帧判读表） |
| **D3** | — （人类活测，非机测） | 人类观感 / 体感 / 价值裁决 / 最终签收 | 签收记录 |

**红线**：
- **器械自检**：报红 / 绿前须提交「观测动作确实发生」的证据；不成立 → 该案判 `当前不可判定`。
- **红先证（两跑制）**：新增 / 修改判据先证能红（RED = 反事实断言期望 `AssertionError` / 非零 rc；GREEN = 正向断言）；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**：不得以 UI 点选代替（本任务无 UI 点选场景；但 G2 引擎与 D2 对账的验证不得以「看一眼渲染结果」代替机判）。
- **执行入口**：正式执行 / 复跑 / 取证一律经 `test_reports/_harness/test_entry_adapter.py`；直跑探针不构成证据（AGENTS §4.13）。不支持该类脚本时登记降级路径 + 理由，**不得静默绕过**。

## 七、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据 / 负责人 / 回退点），不污染既有闭合；追加不覆写。

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| （待追加） | 人类 V2 若改档（768P → 480P / 减镜）→ B1–B5 镜数与成本重算 | V2 裁决记录 | 更新后的镜数表 + 预算表；`raw/` 已有件保留 |
| （待追加） | C1 若发现 `≥86` 与 `≈79（74–86）` 无法对齐 → G1 口径表修订 + A1 重渲（若已渲染） | 人类裁决 | 口径表 diff + 重渲记录 |
| （待追加） | B0 若判 AI 不可用 → B 组改「代码 MG 主导 + AI 点缀」并重评拓扑与预算 | 人类重裁 V2 | 新拓扑 + 预算表 |
| **v7-1 · plate 合成能力**（H 组，2026-12-10） | 引擎新增镜头级 `plate`（11 字段：AI 视频 / 图片垫在最底层，代码层节点 alpha 叠加）；**未声明 `plate` 时旧行为逐字不变**（向后兼容 §13.13） | 无（能力面追加；不替代 V2 预算裁决） | `engine/plate.py` + `engine/docs/INTERFACE.md §13` + 组级冻结基线 `_shared/g2_closure/synthesis/CONTRACT_plate_v1.md`；**不判 FC2 闭合**；**E2E 未在真实 9 片 spec 上跑** |
| **v7-2 · plate 多分片丢帧 P0 / 90 帧尾帧 P1 修复**（K-fix，2026-12-10） | 根因 = Chromium 透明截图对不透明帧省 alpha（rgba / rgb24 混装）→ ffmpeg `overlay` 重建后静默丢帧；修法 = overlay 前把序列归一化为 uniform RGBA（只走 `plate` 分支） | 无 | `INTERFACE.md §14`（红先证 60/90 FAIL → 绿后证 90/90 + 8 项回归 PASS）；**残差**：`plate_pipeline --phase=main` 在适配器 `--rss-limit-mb 1024` 下 BLOCKED（既有环境条件）+ `-reinit_filter 0` 1080p 崩溃未深挖 |
| **v7-3 · 9 片准备包**（D 组，2026-12-10） | 9 片逐片准备包（`text_plan` / `scene.spec.json` / `idea|storyboard` / `shots` / `checks` / `prep/STATUS` / `api/PLAN`+`COMMANDS`+`raw/README` / 08·09 `review/README`） | 无（成品仍需 V2 + 制作） | **71/71 件**，`_shared/prep/STATUS.md` + `assertions/run_final_20261210T151118Z/`（6/6 PASS）；**9 片仍无 `final/*.mp4` / `text_manifest.json`** |
| **v7-4 · 独立盲复算（准备层）**（I 叶，2026-12-10） | 与制作叶异主体，只给 9 片准备包 + `_shared` 基线，不预告知结论；经 `test_entry_adapter.py` | 无 | `_shared/indep_audit/REPORT.md` + `INDEP_AUDIT_SUMMARY.json`（verdict 13 项 PASS；blocking gaps 11 条 G1–G11，其中 G1「05–09 AI 底板↔代码层无合成承载」由 **v7-1 plate** 承接**能力面**、**仍缺 9 片 spec 声明与实测**）；**不等于 D2 / FC11** |
| **v8-1 · A1（01 片）制片到成片**（A 组，2026-12-12） | 编排（`scene.spec.json` 关键帧细化 + 编排审计）→ 63 分片渲染 → 混音 → 收口；**不新增工作包**（A1 原属 20 点之一） | 无（成品判据 FC6/FC14 的闭合仍归主张者 + 人类裁决） | 成片 + `A_GROUP_CLOSURE.md` + `PILOT_CONCLUSION.md` + 变更档；读数见 `STATE.md §三`；**负向读数**：210 帧/片在 `--rss-limit-mb 1024` 下 `resource_rss_high` BLOCKED |
| **v8-2 · B 组波次 1 prompt 收紧 + 零成本机判**（B 组，2026-12-12） | 05–09 `api/COMMANDS.md` prompt 按 `b0_report.md §四` 建议收紧（移除画面内文字 / 数字 / logo / 字幕 / UI 类诉求）+ 37 条 dry-run 复跑 + `raw/` 指纹与 key 扫描 + 准备层回归 | 无（**05–09 真跑仍须 V2**；本批零真实 API 调用） | `b_group_prompt_report_full.json`（`problems 67→0`）/ 5 份 `b_group_dryrun_report.json` / `b_group_rawfp_report_full.json` / `b_group_sk_report_full.json` / `B_GROUP_CLOSURE.md`；`ALL_AGG` 收口前后逐字相同 |
| **v8-3 · D1 第二轮（A1 首片观察）· 未完成登记**（D1，2026-12-12） | GN-004 两次拉起（`EUREKA_NOT_READY` / 无最终文本）→ 换手降级为 `general` 异主体叶做独立复算 | **无（本批不构成通过）** | `_shared/gn004_feedback/**`（复算读数 + 抽帧 + 日志）；**语义降级已登记**：异主体复算 ≠ GN-004 独立审查；**A2–A4 未放行** |
| **A3-v2 · 03 片 idea v2 落盘（准备件 v2）**（制作叶 S / D / E + 定稿叶，2026-12-12） | ① 旧 `idea.md` 加 1 行指针（**正文逐字节未改**）；② 新 `scene.spec.json`（13 镜 / 2490 帧 / 247 节点）+ `text_plan.md`（32 行）+ 生成脚本 `gen_scene_spec_03.py`（幂等）；③ 旧件全套归档 `_archive_v1/`；④ 文档三件 `shots.md` / `README.md` / `checks/README.md` 同步；⑤ 引擎事实 append `INTERFACE.md §15` / `§16`（**引擎代码零改动**）；⑥ 两处真缺陷修复（S2 事件块时序起跳 / 贴边口径回改「镜长−3」） | **人类批准 `idea_v2.md`**（2026-12-12）。⚠️ **片级批准 ≠ V2 全量预算档位裁决** | 读数 **见 `STATE.md §三`**（本表不复述数值）；证据落点见 `checklist.md §8.1`（A3-v2 批）；**三值 = `未闭合`**（成片未渲染）。**⚠️ `scene.spec.json` 与 `text_plan.md` 现已不是 v1 —— 下一手不要按 v1 数值核对** |
| **v10-1 · A2（02 片）成片已出**（动作事实，2026-12-12） | 02 片整片渲染 → 混音 → 抽帧 → 成片；**不新增工作包**（A2 原属 20 点之一） | **无新前置门**；**A1 → D1 → A2–A4 放行门本轮未开**（成片已出属动作事实，不构成放行，不构成 D1 结论层补齐） | `final/02_对外_一般用户.mp4` 2,660,900 B @ `19:31:10` / sha256 `0993fb2d…b5f14c`；`render/plan.json` 2100 帧 / 70 分片；`shards/` 70 分片 `DONE` 70；`text_manifest.json` 17 节点无 `plates` 键；`render_runs.md` 45,503 B / 663 行；`review/` 13 件；读数见 `STATE.md §3.1`。**动作完成（闭合待验收）；FC6 / FC14 / FC4b / FC11 闭合未判** |
| **v10-2 · A3（03 片）成片已出**（动作事实，2026-12-12） | 03 片整片渲染（83 分片）→ 混音 → 抽帧（**降级路径**，本片专属 `a_extract_03.py`）→ 成片；**不新增工作包** | 同 v10-1（**放行门未开**）。**⚠️ 上行 `A3-v2` 批「三值 = `未闭合`（成片未渲染）」的括号理由已被磁盘推翻**（成片已在场）；**该行原文保留不改**，本行只登记更正 | `final/03_对外_技术用户.mp4` 4,281,590 B @ `19:31:25` / sha256 `296613d5…539ad5`；`render/plan.json` 5,385 B @ `19:20:16`（2490 帧 / 83 分片）；`shards/` 83 分片 `DONE` 83；`text_manifest.json` 12,055 B / 32 节点无 `plates` 键；`render_runs.md` 28,577 B / 316 行（含 `§十三` / `§十四` 6 条待裁项）；`review/` 7 件。**动作完成（闭合待验收）；FC6 / FC14 / FC4b / FC11 闭合未判；A3 三值仍 `未闭合`**（理由改为「闭合未判」） |
| **v10-3 · 01 片 v1.2（账目栏）部分落盘**（动作事实 + 冲突登记，2026-12-12） | 新 `scene.spec.json`（8 镜 / 1800 帧 / 60.0 s / 节点 157）+ 新 `text_plan.md`（3,940 B）+ 4 件生成 / 探针件落盘；**旧 `render/`（1890 帧 / 63 分片）与旧成片未归档**；`idea.md` / `shots.md` 仍旧版 | **待裁**（归档口径 / 续渲前计划重建方式 / `idea.md`·`shots.md` 同步口径）→ **须主线程或人类裁**；本批**零处置** | 新件 51,423 B @ `20:20:42` / sha256 `d89c3c2f…91a3f`；旧 `plan.json` `total_frames=1890`；旧成片 2,931,443 B / `nb_frames=1890`；**`01_对内工程Review/` 无 `_archive*` 目录**；**代码级判读（非实跑）**：`render/scripts/a_render.py:111`→`:113` 抛 `plan_mismatch`；引擎侧无该字面。读数见 `STATE.md §3.1`；冲突与待裁见 `STATE.md §四` B-1。**不判 A1 / FC6 / FC14 闭合；不得把旧成片当作 v1.2 产物** |
| **v10-4 · 05 / 08 / 09 零成本批完成 + 09 独立复核 v2**（动作事实，2026-12-12） | 05 / 08 / 09 写面四件按零成本批改写（与各片 `prep/snapshots/zero_cost_prep_20261212/` 改前快照 sha256 **differ**）；09 另落独立复核 v2 脚本与证据 | 无（**05–09 真跑仍须 V2**；本批零真实 API 调用）；**09 独立复核 v2 ≠ GN-004 独立审查，不得计入 D1** | 05：`storyboard.md` 10,194→27,871 B / `api/PLAN.md` 13,918→18,140 B / `checks/README.md` 3,855→5,898 B + `zero_cost_verify_05.py` 27,702 B + `run7` 证据（`stdout.log` 15,223 B）；08：四件全 differ（`storyboard.md` 13,637→29,952 B 等）+ `zero_cost_verify_08_report.json` 49,087 B + `_13928` 证据；09：四件 + `indep_recheck_zero_cost_09.py` 72,927 B + `_9036` 证据（`indep_recheck_readings.json` 78,720 B）。**不判 FC8 / FC11b / FC14 闭合；不入册脚本自报 PASS** |
| **v10-5 · 06 / 07 零成本批未开始**（登记，2026-12-12） | 06 / 07 `prep/` **零 `zero_cost*` 件**；07 **无 `prep/snapshots/` 目录**；06 `prep/snapshots/` 仅 2 个 idea 重做快照（无 `zero_cost_prep_20261212`） | 无 | 07 写面仍为 v8 prompt 收紧后状态（`api/COMMANDS.md` 12,729 B @ `03:23:44` / `prompt_tighten_diff_07b.md` 7,232 B @ `02:53:36`）；06 `scene.spec.json` 20,000 B @ `13:31:15`。**补做与否由主线程调度**（本文件不派活、不改拓扑）；**V2 未发生 ⇒ 05–09 真跑仍被挡** |
| **v10-6 · 锚点–磁盘不符对齐批（本批）**（Homura，2026-12-12） | ① 独立读盘复核 7 条不符（+ 新发现 1 类：9 片准备包行数值 vs spec）；② 改前快照 `snapshot_v10_20261212/`；③ 四锚 v10 追加批；④ 变更档 `.eureka/documents/20261212_模块0_锚点v10现状对齐.md` | 无（**不判任何闭合**；不改判据 / 拓扑 / 上屏文字） | 快照 8 件 + `SNAPSHOT_MANIFEST.json`（`STATE.md` `eaa41f44…21189` / `tasks.md` `dc7a2e9a…1cb1b` / `checklist.md` `1e1fa5cb…f17da` / `note.md` `c5439a06…9e226` / `spec.md` `34587b54…26b0` / `topology.md` `032057ce…8c6` / `FIXED_RECORD.md` `087ca706…14ace` / `fixed_manifest.json` `b7b50c23…80824`）；读数见 `STATE.md §3.1`；台账见 `§4.3.4`；判定见 `STATE.md §6.5`；**5 路委派 `task_id` 待主线程回填** |

## 八、交接（三段，强制）

- **(1) 工程过程**：波次 0 勘察（8 只读刺探叶，`task_id` 见 §4.1）→ 6 项定形分叉请示 → 人类裁决 6/6 → 四锚 v1 落盘 → GN-004 五次拉起（历史见 `STATE.md §二`）→ v2/v3/v4/v5 四轮修正。
- **(2) 交接状态**：**见 `STATE.md §一`（唯一权威）** · 本文件不重复版本与断面。
- **(3) 最终结果**：产出 = 本文件（波次分批 / 20 点清单 / [P] 合法性逐对复算 / 委派台账 / 依赖链 / 双通道测试计划）；验证结论 = 分配核对 20 点与 `topology.md §一` 一致；未闭合项与接续入口 **见 `STATE.md §一` / `§四`**。

## 九、变更区（append-only）

> **v1（2026-12-09）**：初版。
>
> **v2（2026-12-09，GN-004 二拉反馈修正）**：
> 1. **HB-1 修正**：波次 1 分批由 `P1a{G1,G2,G4,B0}` + `P1b{G3,A0,C1,C2}` 改为 **`P1a1{G1,G2}` + `P1a2{G4,B0,G3,A0}` + `P1b{C1,C2}`**（C1/C2 严格依赖 G1 口径表，不得与 G1 同批）。
> 2. **HB-2 修正**：C2 → A4 统一为串行边（v1 在 `topology.md §4.1` 判并行、在依赖列判严格，互斥）；A4 依赖列补 `D1 首片放行门`。
> 3. **HB-3 修正**：G4 闭合判据去掉「9 片 manifest 汇总」依赖；9 片消费改由 FC4b / D2 核验。
> 4. **FC 编号同步**：FC3 补容差带（`-16 LUFS ±1.5` + `≤ -1.0 dBTP`）；新增 FC4b / FC11b / FC14；判据总数 14 → **17**。
> 5. **写面收窄**：B1–B5 原始件改落 `宣传物料/0N_*/raw/**`，不经 `宣传模块/out/` 中转。
> 6. **B 组组级口径补入**：API prompt 越界字样排除（B2/B3 必补）、母题差异化声明、亮点编号统一用 JSON H/S/C id。
> 7. **双通道计划同步**：A/B 组加 FC14 时长断言；D2 加 FC11b 异主体逐帧判读 + FC4b 覆盖率。
> 8. **状态用词统一**：D1 由 `未开始` 改 `进行中`（首拉 / 二拉已发生）；`部分达成` 等非三值词已清除。

> **v7（2026-12-10，机械化准备断面同步 · append-only）**：
> 1. **§二 动作标注**：G1 / G2 / G3 / G4 / A0 / C1 / C2 七点由 `- [ ]` 改 `- [x] **动作完成（闭合待验收）**` 并逐点挂证据路径与该收口件自报的三值；**未把任何点标为「已闭合」**（七处收口件均自报「不宣称 FC 闭合」）。
> 2. **§二 新增「9 片准备包」段**：9 片准备包逐片勾选 `- [x] 动作完成（闭合待验收）`，并**显式声明** A1–A4 / B1–B5 的**成品判据（FC6 / FC8 / FC14 / FC11b）仍 `- [ ]`**（无 `final/*.mp4`、无 `text_manifest.json`、05–09 无真实 API 原始件）。
> 3. **§4.3 新增执行期台账**：12 行组级 lead / 关键修复叶（`actual agent id` 逐字）+ 10 行 `model_stream_stalled` 失败记录；**不臆断标签→工作包的映射**（逐点归属以各组收口件为准）。
> 4. **§七 追加批 +4 行**：plate 合成能力 / plate 多分片丢帧修复 / 9 片准备包 / 独立盲复算（准备层）。
> 5. **本文件不动**：波次结构、20 点清单、[P] 合法性依据、双通道测试计划、依赖链**均未改**；没有新增或删除工作包（仍 20 点）。

> **v8（2026-12-12，现状对齐 + 两处收敛改写 · append-only）**：
> 1. **§二 A1 行**：`- [ ]` → `- [x] **动作完成（闭合待验收）**` + 证据子项（成片 / 编排审计 / 分片 / 混音 / manifest / 收口件）+ **负向读数**（210 帧/片 `resource_rss_high` BLOCKED）。**未判 FC6 / FC14 闭合。**
> 2. **§二 D1（第二轮）行**：保持 `- [ ]`，补「未完成」实测（两次拉起失败读数 + 降级叶产物 + **语义降级声明**）。
> 3. **§二 新增一行「B 组波次 1 · 05–09 prompt 收紧 + 零成本机判」**：动作完成（闭合待验收）；**明确不新增判据**（不改 FC8 / FC14），只登记动作与机判读数。
> 4. **§4.3 新增 §4.3.1 v8 追加批**：13 行 `task_id`（A 组 lead + 7 叶 / B 组 lead 两次失败 + 收口补齐叶 / D1 两次失败 + 降级叶）；**无 `task_id` 者写「缺失 + 原因」，零代填**；B 组片叶 7 条以「叶自报、未经拉起方逐字复核」单列，不并入 `actual agent id` 栏。
> 5. **§七 追加批 +3 行**：v8-1 A1 成片 / v8-2 B 组 prompt 收紧 / v8-3 D1 未完成登记（后者**不构成通过**）。
> 6. **两处「易变状态复述 → 引用」收敛改写**（旧表述引文，保真）：
>    - `§4.2` 标题旧表述：「### 4.2 执行期委派（20 点：D1 进行中，其余 19 点未开始）」→ 现为「（20 点主体行逐点台账；三值与批次级状态见 `STATE.md §二`，本标题不复述）」。
>    - 「9 片准备包」段旧表述：「**71/71 件零缺失**（A 类 7 / B 类 9 / 08·09 各 10）」→ 现为「**件数读数见 `STATE.md §三`**（v8 起本段不复述具体数值）」。
>    - 改写理由 = v6 既定纪律「四锚所有易变状态改为引用 `STATE.md`」；**未改任何结论语义**（件数与状态值本身在 §三 / §二 原样保留）。
> 7. **本文件不动**：波次结构、20 点清单、[P] 合法性依据、双通道测试计划（§六）、依赖链（§五）**均未改**；工作包仍 20 点。

> **v8.1（2026-12-12 续接轮 · 补登记 · append-only）**：
> 1. **§4.3.2 新增**：回填 Homura 本轮 `actual agent id` = `ses_clxp6br6kwxpz4xfkbuvucdk`（**由拉起方逐字提供**，本文件照抄）+ 归属说明（同轮两条 GN-004 失败记录 / 一条异主体降级叶 ID 缺失，见 §4.3.1）。
> 2. **§4.3.1 D1 三行「状态」栏更正**（不改 `task_id` 栏、不改「缺失 + 原因」措辞）：按主线程实测，二拉与降级叶的**实质产物在案**（`_shared/gn004_feedback/` 4 类 49 件，mtime 05:22–05:24）→ 状态由「失败 / 零反馈」精化为「**失败（无最终 assistant 文本）→ D1 精确状态 = 观察实质已发生（产物在案）+ 结论陈述层缺失；三值仍 `未闭合`**」；降级叶状态补「其读数报出 C-1 / C-2」。
> 3. **旧表述引文（保真）**：二拉原状态栏为「**失败（无最终 assistant 文本）；`task_id` 缺失，原因 = 拉起方未回传，本文件不代填**」；降级叶原状态栏为「已交付（**非 GN-004**；`task_id` 缺失，原因 = 拉起方未回传，不代填）」。二者**均保留在本节，仅状态判定按磁盘实体精化**。
> 4. **本文件不动**：§二 工作包清单与勾选、§三 [P] 依据、§五 依赖链、§六 双通道计划、§七 追加批 —— **均未改**；工作包仍 20 点；**未把任何工作包 / FC 标为已闭合**。

> **v9（2026-12-12，03 片 idea v2 落盘 · append-only）**：
> 1. **§七 追加批 +1 行**：`A3-v2 · 03 片 idea v2 落盘（准备件 v2）`——前置门 = 人类批准 `idea_v2.md`（**片级批准 ≠ V2 全量预算裁决**）、产物七项、**三值 = `未闭合`**（成片未渲）。
> 2. **§4.3.3 新增**：v9 追加批台账 8 行（代表 A / B + 代表 B 首拉失败 + 落盘叶 S / D / E + 定稿叶 + Homura）。`actual_agent_id` 由主线程**逐字提供、照抄未改写**；首拉失败 `ses_iskkyd4nvvunnfkmm6udwldd` 零产出、**未计入表决**；Homura 本轮 ID 未回传 → 写「缺失 + 原因」，**不代填**。
> 3. **数值漂移提醒入表**（§4.3.3 表下注）：`scene.spec.json` / `text_plan.md` 已 **v1 → v2**；`_archive_v1/` 为 v1 **唯一权威副本**；按 v1 数值（32,022 B / 4,471 B / 34 行 / 12 镜 / 2325 帧）的核对**均已失效**。
> 4. **本文件不动**：波次结构、20 点清单与勾选、[P] 合法性依据（§三）、依赖链（§五）、双通道测试计划（§六）—— **均未改**；工作包仍 **20 点**；**未把任何工作包 / FC 标为已闭合**（**A3 仍 `未闭合`**：成片未渲染）。

> **v10（2026-12-12，锚点–磁盘不符对齐 · append-only）**：
> 1. **§二 A2 / A3 行**：`- [ ]` → `- [x] **动作完成（闭合待验收）**` + 成片对象读数（字节 / mtime / sha256 / ffprobe / plan / shards / state / text_manifest / render_runs / review / audio）+ **v9 旧表述引文逐字保留**（A3「成片未渲染 / 无 `final/*.mp4` / 下一步 = 渲染 / 渲染装置缺口」四处）+ **`D1` 放行门口径明示（门未开）**。**未判 FC6 / FC14 / FC4b / FC11 / FC11b 闭合**；**「成片已出」≠ 闭合**；A3 三值仍 `未闭合`（理由由「成片未渲染」改为「闭合未判」）。
> 2. **§二 A1 行**：追加 4 条 v10 子项（v1.2 部分落盘读数 / 新旧并存冲突 / 代码级 `plan_mismatch` 判读（**非实跑**）/ 三条禁令）。**A1 三值不变**。
> 3. **§二 A4 行**：追加 v10 只登记子项（无 `final` 目录；`render/` 仅 `scripts/`；04 诊断件在场、**不读判其内容**）。**A4 仍 `- [ ]`**。
> 4. **§二 B 组波次 1 行**：追加 v10 零成本批逐片读数（05 已完成 / 08 已完成 / 09 已完成 + 独立复核 v2 / 07 未开始 / 06 未开始 / `_shared/prep/snapshots` 不存在）+ 三值与禁令。**不判 FC8 / FC11b / FC14 闭合**。
> 5. **§二「9 片准备包」段**：① 口径行末「9 片均无 `final/*.mp4`、无 `text_manifest.json`」追加 **v10 口径更正**（原文保留）；② 追加防误读行（勾选 ≠ 闭合）；③ 新增 **「v10 追加 · 9 片准备包行数值 vs 磁盘 spec 实测」** 对照表 9 行（**上列 9 行准备包勾选与数值一字未改**，只并列登记磁盘实测；01 / 02 / 03 / 06 四片**不符**，04 / 05 / 07 / 08 / 09 一致）。
> 6. **§4.3.4 新增**：v10 追加批台账 6 行（主线程 5 路委派 + Homura）。**全部 `actual agent id` 栏写「待主线程回填」**——**不得代填、不得推测、不得自报**；5 路任务包内容 / brief / 预期产物 / 回退点**一律不臆断**（写「由拉起方下发 / 定义」）；状态一律「进行中（写面在勘察时点仍在变动）」，**不据磁盘在场推断某路已完成**。
> 7. **§七 追加批 +6 行**：v10-1 A2 成片 / v10-2 A3 成片 / v10-3 01 片 v1.2 部分落盘（冲突登记）/ v10-4 05·08·09 零成本批 + 09 独立复核 v2 / v10-5 06·07 零成本批未开始 / v10-6 本批。
> 8. **本文件不动**：波次结构（§一）、20 点清单与勾选（§二 的行结构）、[P] 合法性依据（§三）、依赖链（§五）、双通道测试计划（§六）—— **均未改**；工作包仍 **20 点**；**未新增 / 未删除 / 未改任何 FC 判据**；**未把任何工作包 / FC / 检查点标为「已闭合」**。
> 9. **本轮失败记录**：无本文件侧失败（1 条 `anchor_section_header_dropped` 发生在 `STATE.md`，处置见 `STATE.md §五` v10 行与纪律 10）。