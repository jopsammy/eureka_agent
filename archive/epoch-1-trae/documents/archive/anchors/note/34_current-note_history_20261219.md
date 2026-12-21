# current-note.md 历史断面归档（2026-12-19 锚点净化 · 激进档迁移）

> **来源**：`current-note.md`（2026-12-19 18:10 净化前原文 / sha256 `500ceeb7435241ba3c7a3168122a716b4498c5f86f4b34511a5f6e1825149c4d` / 690712 B）。
> **抽离日期**：2026-12-19；**原文逐字节搬运、未改写**（按原顺序：先 7 行起 2026-12-19 03:55 等 3 节，再 86 行起 2026-12-18 21:40 及以前全部）。
> **覆盖范围**：`current-note.md` 2026-10-13 ~ 2026-12-19 03:55 的全部断面（含口径更正登记、现行约束旧文、活跃支线路由旧表、历史归档指针等）。
> **回退**：按 `.trae/documents/archive/anchors/purification_20261219/current-note_pre.md` 文件级重建。

## 2026-12-19 03:55 · 教学短片英文版《Eureka 上手指南_EN》（主线程 G2 · 宣传物料 · 未宣称闭合：人类签收未发生）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类「非常满意。现在，再制作多一份英文版。截图本身是中文的不影响，所有文字内容改英文版就行。但歌词仍然是法语和中文双语不要改变」。主线程派 EN group lead `ses_a652axdihyql6u7my7v4eeu2`（10 子叶 T1–T10：翻译 / 语言层 / 独立翻译审校 / 4 镜组 / 渲染组装 / 文档 / 独立复核）。

- **英文版成片**：`宣传物料/eurekaagent教学原始资料/final/Eureka_上手指南_EN.mp4` — **42,117,072 B** · sha256 `18e9e34aa24512cc07722a56b4fc83d0709a671aa29c25f2fa6fe0c6a152d7db` · H.264 High yuv420p 1920×1080 30/1 · **2641 帧** · 88.033333 s · AAC LC 44100 2ch 195 kbps · faststart · 解码 0 error · ebur128 **I −16.1 LUFS / LRA 7.2 / TP −1.5 dBTP**。主线程独立复算 size/sha256/ffprobe/解码/ebur128 一致；抽帧 OCR 抽检英文上屏（`01/09 · Start` / `Click top-left to start full Eureka` / `Nine actions. Follow along.` / `03/09 · Advance Modes` / `Sage` / `05/09 · Cluster Tree` / `Open any node: watch, manage, stop anytime` / `06/09 · Anchor Orbit` / `07/09 · Tidy Progress` / `08/09 · Multi-window` / `09/09 · blackbox` / `Fully transparent runtime` / `System frozen · Task unhealthy · Upstream API unstable` / `Illustrative frame · not an actual screenshot` / S16 `Nine actions. Start now.` + 九短名 `Start · Plan Mode · Advance Modes · Commander·Council · Cluster Tree · Anchor Orbit · Tidy Progress · Multi-window · blackbox` + 金句 `Being smart is a start. Being dependable is the craft.` / S17 `Eureka Agent` + 两行署名），歌词仍为法文+中文（OCR 抽查 `Respire … / 深呼吸…`、`Et si ça bloque… / 就算卡住…` 仍在）。
- **数据源 / 实现**：新建 **`教学短片规划/02_分镜表_EN.md`**（EN v1.1 = 英文唯一数据源，78 行 / 77 上屏 / 行 01 withdrawn；行号·镜号·时窗同 zh `02_分镜表.md` §3；含术语表 / 中英对照 / 长度预算；由翻译叶出稿 + 独立翻译审校叶（`TRANSLATION_REVIEW_EN.md` PASS_WITH_NOTES / 0 阻断，采纳 9 条 → v1.1））。`motion_data.py` 增 `EUREKA_FILM_LANG`（zh 默认 / en）+ `_validate_en()`（78/77/inactive/时窗/forbidden 54 条 0 命中/无 CJK 除白名单）；`motion.py` EN → `motion_out_en/` `motion_preview_en/` `motion_evidence_en/`（zh 默认不变）；`motion_assemble.py` EN → `final/Eureka_上手指南_EN.mp4` + 复用 v4 音频（`_audio_bgm.wav/.m4a` sha 一致，`wav_equal/m4a_equal=True`，未重编，PCM 比对 max_abs_diff 0）+ `zh_final_unchanged_ok`。EN 版式微调（EN-only，zh 不受影响）：`motion_shots_pilot.py` title block 小字量测/绘制同源 + family、`motion_shots_b.py` 引线标 family + S08 折点微移、`motion_shots_c.py` S16 金句 y 984→981；`motion_shots_a.py` 零改动；EN `layout` 17/17 0 issues。
- **关键译文**：行 02 `Nine actions. Follow along.`；行 75 `Nine actions. Start now.`；行 76 `Being smart is a start. Being dependable is the craft.`；行 78 两行：L1 `Completed end-to-end by Eureka Agent: planned by Deepseek-v4.1-flash, produced by Deepseek-v4.1-flash` / L2 `Executed by mixed models · BGM \"AC Tune No. 4\" designed by Sammy Zeng, produced by Deepseek-v4.1-flash`；行 15 `Illustrative frame · not an actual screenshot`。术语：Sage / Command / Commander·Council / Madness（en-us `eureka.mode.tier.*`）、Tidy Progress（en-us `eureka.f25.alignEntry.label`）、Plan Mode、Cluster Tree、Anchor Orbit、Multi-window、Advance Modes、blackbox；曲名 `AC小曲四` → `AC Tune No. 4`。
- **独立复核叶（T10，非写者盲核）**：`motion_evidence_en/INDEPENDENT_REVIEW_EN.md` → **PASS / 阻断 0（FAIL 0 / UNDECIDABLE 0）**；NCC 25/25、OCR 25/25、无中文残留 0（51 帧扫）、歌词 5/5 读出法+中双语且样式不变（`lyrics.json` sha 未变）、D1 17×3 帧 issues 0、S16 九短名 9/9 在卡内、S17 两行 1171/1215 ≤1440 可见 4.601 s、zh 只读面 0 diff、文档 12 份在位。
- **文档**：`01/02/03` 均 → **v2.4**（加英文版指针 + 修订行，旧文保留）；新建变更档 **`.eureka/documents/20261219_模块11_教学片英文版.md`**（status 已完成）；`_work/render/README.md` 增英文版复现段；证据 `motion_evidence_en/`（`TRANSLATION_EN.md`、`TRANSLATION_REVIEW_EN.md`、`LAYOUT_NOTES_EN.md`、`FINAL_REPORT_EN.md`、`TASK_IDS_EN.md`、`INDEPENDENT_REVIEW_EN.md`、`final_probe_en.json`、`layout_check*.json`、`_review_en/**`）。
- **未动确认**：中文版 v4 `final/Eureka_上手指南.mp4` = 41,846,517 B / `5c2fa3494c1f0f77dea51466bdb9a12cce1941a92fbf8a060a07f014991d3cd7`（主线程复算一致）；rough 7,419,062 B `fedb0886…`；`motion_out/S*.mp4`、`_v2_final`、`_v3_final`、`motion_evidence_r3/r4`、`lyrics.json`、`_work/AI/**` 未改（EN 侧 `_zh_baseline_hashes.json` 3181 文件 diff 0）。
- **残余 / 未闭合（非阻断）**：① **人类观感/听感/价值签收未发生**（唯一实质缺口）；② S13 两类动画瞬态框重叠（`win_s13 x txt_56` EN fi 59–71 / `ring_s13 x title_small0` EN fi 112–119，ring α≤0.28；画面级非阻断）；③ 行 54 `State anchor` 右缘 1878（余 2 px）、行 21 488/492、行 23 199/201、行 28 右缘 1830（紧但合法）；④ 行 78 读速 6.59 words/s（时窗锁 zh 未改）；⑤ 行 23 `Pace↑ Quality↑`（"Progress↑ Quality↑" 248 px > 201 px pill，缩写）；⑥ 未拉 GN-004（以独立复核叶替代级独立核查）；⑦ EN 版无独立 `video` 字幕/配音（与 zh 同：无旁白）。
- **本轮 task_id**：EN group lead `ses_a652axdihyql6u7my7v4eeu2`；T1 翻译 `ses_5nfc4lvhhluzfk7vci5zqhbj`；T2 语言层 `ses_vzr4ep2k7oddvi5r5bnuu22u`；T3 独立翻译审校 `ses_fttccqodhujdva3cq5dgt6ac`；T4 pilot `ses_xbd6jib5zahn7ue2h37qyxyx`；T5 A 组 `ses_wnhl4i2yj35ma2thll3q55nl`；T6 B 组 `ses_y4tew7zzoiwnzbzuzznqbarc`；T7 C 组 `ses_5dmnforlemhsdvdpgevty4bo`；T8 渲染/组装 `ses_3wydeiuth2oplpg5zd23kdit`；T9 文档 `ses_gjhmwa5m27orrpbxof3tcjsv`；T10 独立复核 `ses_yfizrxbyktabhoei367uaw3g`。
- **接续入口**：人类看 `final/Eureka_上手指南_EN.mp4`（中文版 `final/Eureka_上手指南.mp4` 不动）；改英文文案 → 改 `02_分镜表_EN.md` §3 → `EUREKA_FILM_LANG=en python motion.py validate` → render → build。回退 = 删 EN 成片即可（zh 未受影响）。

## 2026-12-19 02:50 · 教学短片 v4：7 项反馈修订（88.033 s 整曲）+ 歌词时轴对齐（主线程 G2 · 宣传物料 · 未宣称闭合：人类签收未发生）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：本段合并两轮人类反馈。① 人类对上版（78.5 s）给 7 项反馈（BGM 裁切生硬/歌词错 + S01 重复 Eureka + S02 纸黄矩形 + S08 引线凹向下压「跳转会话」+ S13 橙点偏左 + S16 主文案 + S17 双 logo/橙点飞入 E/署名两行去逗号）→ 组 lead（新 `ses_wrcw4w4hlq4be7e4no6tnhtf` 的前一轮，r3）改为**整曲 AC小曲四 不裁切**、成片 88.0333 s / 2641 帧（基准轴 × K=1.121443，`motion_data.OUT_*` + Canvas 时间映射）、修 7 项画面、文档升 v2.2（该轮在独立复核阶段 interrupted，无 FINAL_REPORT_R3；已把 `20261219_模块11_教学片二次修订.md` §5.2 待回填按 r3 final_probe 填实）。② 人类再反馈「我已经基本满意；但歌词明显对不上：第一句歌词从第 12 秒才开始，最后一句 71 秒已唱完」→ 主线程派 R4 group lead `ses_wrcw4w4hlq4be7e4no6tnhtf`（4 叶 A/B/C/D）做歌词时轴对齐。

- **最终成片（v4）**：`宣传物料/eurekaagent教学原始资料/final/Eureka_上手指南.mp4` — **41,846,517 B** · sha256 `5c2fa3494c1f0f77dea51466bdb9a12cce1941a92fbf8a060a07f014991d3cd7` · H.264 High yuv420p 1920×1080 30/1 · **2641 帧**（-count_frames 实读 2641）· 88.033333 s · AAC LC 44100 2ch 195 kbps · faststart · 解码 rc 0 / 0 error · ebur128 **I −16.1 LUFS / TP −1.5 dBTP / LRA 7.2**。主线程独立复算 size/sha256/ffprobe/解码/ebur128 一致，并抽帧 OCR 抽检：t=8.0/10.0 无字幕，t=13.5=#1、16.5=#2、22.8=#4、30.0=#6、37.2=#8、44.0=#10、50.5=#12、60.0=#14、68.5=#16、70.6=#17，t=76.0/85.0 无字幕；S17 `Eureka Agent` + 两行署名（第 1 行止于「多模型混合执行」无逗号）OCR 命中。
- **歌词对齐（R4）**：证据 `_work/render/motion_evidence_r4/`（`ASR_ALIGNMENT.md/json`、`asr_raw_*.json`、`final_probe.json`、`INDEPENDENT_REVIEW_R4.md`、`FINAL_REPORT_R4.md`、`TASK_IDS_R4.md`、`RENDER_ASSEMBLY_R4.md`、`_review_r4/**`）。方法：faster-whisper small/medium/large-v3（含 cond on/off，CPU int8，fr，word_timestamps）+ VOSK `vosk-model-small-fr-0.22` + 信号探针（Silero VAD / 能量包络 / chroma-mel 自相似 / 中侧声道）交叉；归一化词序列 DP 对齐；副歌两遍由顺序 + 结构自相似（lag 30.675 s）落 6–8 / 14–16。17 组显示窗（`_work/render/lyrics.json`）：#1 12.09–15.18 · #2 15.18–18.13 · #3 18.13–21.69 · #4 21.69–24.43 · #5 24.43–27.95 · #6 27.95–31.49 · #7 33.73–36.53 · #8 36.53–39.78 · #9 39.78–42.73 · #10 42.73–45.99 · #11 45.99–49.28 · #12 49.28–52.33 · #13 54.84–58.21 · #14 58.21–62.57 · #15 64.45–67.23 · #16 67.23–70.30 · #17 70.30–71.90。锚点：起唱 12.24 s（独立复核 12.17；锚 12±0.8 PASS）、最后人声结束 70.45 s（复核 70.36–70.50；锚 71±1.2 PASS）；71.90 s 后无字幕（S16/S17 无字幕）。显示窗规则：start=vs−0.15，end=min(ve+0.25, next start)，每组 ≥1.6 s，无重叠（min 1.60 s，overlaps 0）。
- **重渲/重建**：全 17 镜重渲（4 批 ~3 min，verify 17/17 OK，validate PASS，layout 17/17 0 issues）；音频未重编（`_audio_bgm.wav/.m4a` sha 未变；与源 AC小曲四 0–88.0333 s 一致，无裁切/无拼接）；`-c:v copy` 拼接收口。核心渲染源码 `motion_core.py / motion_data.py / motion.py / motion_shots_*.py / motion_assemble.py` sha 未变（仅 `lyrics.json` 17 组 start/end 改 + 新增 `align_lyrics.py` / `asr_*.py` / `vosk_*.py` / `lyrics_verify.py` 等脚本 + `_work/render/_asr/` 局部依赖与模型缓存）。
- **独立复核叶 D**（`ses_iv3hdfli6n7cv42kap3s2gdg`，非写者）：`INDEPENDENT_REVIEW_R4.md` → **PASS｜阻断 0**；OCR 17/17、旧错位时刻 10/10 符合、26 边界帧淡入淡出吻合、无演唱中 >0.6 s 漏空、上轮 7 项画面未改、文档/存档/未动检查通过；局部 UNDECIDABLE 1 处（#17 窗口 71.10 s 在 S15 暗雾低对比 OCR 读不出）已由 70.40 s 帧 OCR + 字形掩码 α 0.94 补足。
- **文档**：`01_设计理念.md` / `02_分镜表.md`（§7 17 行新时窗表 + v2.2→v2.3 新旧对照 + §9）/ `03_AI扩散提示词计划表.md` 均升 **v2.3**（现行口径 = 已按演唱对齐；旧「估算/未逐句听校」仅存于历史修订行）；上一轮变更档 `20261219_模块11_教学片二次修订.md` §5.2 已回填 r3 真值；新建 `.eureka/documents/20261219_模块11_教学片歌词时轴对齐.md`（status 已完成）；`_work/render/README.md` 更新。
- **存档/未动**：`_work/render/motion_out/_v3_final/Eureka_上手指南_v3_88.033s_before_lyrics.mp4`（41,875,147 B / `ca52eded…`）+ `final_probe_r3.json`；`_v2_final/Eureka_上手指南_v2_78.5s.mp4`（37,308,201 B / `11c8c5a8…`）；`final/Eureka_上手指南_rough.mp4`（7,419,062 B）与 `教学短片规划/final/Eureka_上手指南_rough.mp4`（9,025,317 B）未动；`motion_evidence/`、`motion_evidence_r3/` 未改；`_work/AI/**` 未动。
- **残余 / 未闭合（非阻断）**：① **人类观感/听感/价值签收未发生**（唯一实质缺口）；② 第 17 组（`Ouh, tout est là`）无独立可辨演唱（多模型/VOSK/VAD/自相似均无确定人声）→ 显示窗 70.30–71.90 为 ≥1.6 s 规则右扩，超出最后人声 ≈1.45 s（若人类要求「71 s 后不再出现」需裁决改时窗并重渲）；③ 低置信行 #3/#5/#13/#14（估计误差 vs≤±0.39 s / ve≤±0.66 s；独立复核逐行最大偏差 start +0.17 s、end +0.42 s）；④ 紧邻句末音节 0.15–0.35 s 早淡出（规则设计）；⑤ S15 暗雾上 #17 字幕低对比（既有条件）；⑥ 上轮修复细节中有两处旧文未逐字罗列（S01 副文案下移、lockup 下移幅度见 v2.2 修订行）；窗高 0.72 历史组级裁定未变。
- **本轮 task_id**：R4 group lead `ses_wrcw4w4hlq4be7e4no6tnhtf`；叶 A（ASR 对齐）`ses_rqn5nqkhfjgi4z5crnpgqz7b`（续接 2）；叶 B（重渲/组装）`ses_gxdyqz2622o2ix55225vlbys`；叶 C（文档）`ses_vhxmizeavghrb6kwq4skhvrd`（续接 2）；叶 D（独立复核）`ses_iv3hdfli6n7cv42kap3s2gdg`。（r3 轮组 lead `ses_jdye3clovfnwegmaf3warffg` 续接为 interrupted，其子叶见 `motion_evidence_r3/TASK_IDS_R3.md` 若在场，否则见变更档 `20261219_模块11_教学片二次修订.md`。）
- **接续入口**：人类看/听 `final/Eureka_上手指南.mp4`；若需微调时轴 → 改 `_work/render/lyrics.json` → `motion.py validate` → 重渲 17 镜（`README.md` 复现命令）→ `motion_assemble` build → 新独立复核叶。回退件 = `_v3_final`（88 s 未对齐）/ `_v2_final`（78.5 s）/ rough。

## 2026-12-19 00:10 · 教学短片《Eureka 上手指南》全片成品（主线程 G2 · 宣传物料 · 未宣称闭合：人类签收未发生）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「继续完成全片成品」。主线程勘察（旧 rough 为静帧 plate + 纸层遮截图 + 光标不动；`motion.py` 不存在）→ 派 group lead（`ses_jdye3clovfnwegmaf3warffg`）组级闭环：先导 core/S01–S02 → 并行 3 叶（S03–S06 / S07–S12 / S13–S17）→ 组装叶（音频 + 拼接）→ 独立复核叶（新建、非写者）→ 收口。**未改** 01/02/03 md、`_work/AI/**`、旧 `build.py` 等、旧 rough、`public/**`、根规则。

- **成片**：`宣传物料/eurekaagent教学原始资料/final/Eureka_上手指南.mp4` — 37,308,201 B · sha256 `11c8c5a8744d68b0f86a7566b2fbedbe0196a8e32d8ce76608e0c9a71e90ffdd` · H.264 High yuv420p 1920×1080 30/1 · nb_frames **2355** · 78.500000 s · AAC LC 44100 2ch 195 kbps · faststart（ftyp@0 → moov@32 → free@85,792 → mdat@85,800；独立复核实扫）· 解码 rc 0 / 0 error · ebur128 **I −16.1 LUFS / TP −1.3 dBTP / LRA 7.5** · 0.3 s 淡入 / 1.0 s 淡出。主线程已独立复算 sha256/size/ffprobe（-count_frames 2355）/解码/ebur128 一致；旧 `final/Eureka_上手指南_rough.mp4` 7,419,062 B（`fedb0886…d5dd`）与 `教学短片规划/final/…rough.mp4` 9,025,317 B 未动。
- **制作**：`_work/render/motion_data.py`（运行时解析 02 §3 的 78 条 + 自校验；17 组歌词；13 截图；7 AI 底；接力）/ `motion_core.py`（PIL+pycairo 逐帧合成原语）/ `motion.py`（CLI validate/layout/preview/frames/render/probe）/ `motion_shots_{pilot,a,b,c}.py` / `motion_assemble.py`（AC小曲四裁切拼接 + 响度 + 拼接 + 复核）/ `motion_guide.md`；输出 `motion_out/S01..S17.mp4`、`motion_preview/`、`motion_evidence/`（`FINAL_REPORT.md` / `INDEPENDENT_REVIEW.md` / `TASK_IDS.md` / `SHOTS_A|B|C.md` / `AUDIO_AND_ASSEMBLY.md` / `audio_*.json` / `final_probe.json` / `layout_check.json`）。变更档 `.eureka/documents/20261218_模块11_教学片动效.md` 已补全至 `status: 已完成`；`_work/render/README.md` 已更新。
- **自检**：`motion.py validate` PASS（78 条逐字 / 17 组歌词 / forbidden 54 条 0 命中 / 署名 123 字逐字 / S01 主文案 = `Eureka` 无「上手指南」）；`layout` 17/17 0 issues；17 镜帧数 120/120/150/150/195/135/120/120/90/120/120/90/180/180/165/120/180 = 2355；13 张截图全用（contain；#1 红箭头 `#F3EDE2` 除去；#8/#10 顶条遮挡）；7 条 AI 底逐帧运动（独立复核：AI 条带隔 2 帧差 0.019–1.484 vs 非 AI 对照恒 0.0）；字幕 17/17 组上屏（S17 暗场色 #9AA1AC；S16 70.0–72.5 s 让位）；光标 17 镜贯通 + 16 处镜间接力（全 34 端点 |Δ| ≤ 6.6 px）。
- **独立复核**：第 1 轮 17 PASS / 1 FAIL（阻断 C13：S02 末帧光标停按钮未到接力点 Δ 415.2 px）→ 修 `draw_s02` 末 0.75 s 飞向 `cursor_out` + `draw_s01` hob → 重渲 S01/S02 → 重建 → 第 2 轮 **18 PASS / 0 FAIL / 0 UNDECIDABLE**。独立复核是独立观察，不构成通过授权。
- **组级裁定（非规范变更，供人类知悉）**：① 全片窗高上限 0.72（规范 S08/S11 0.80、S14 主窗 0.78 在「标题栏 y≤166 + 字幕带 y≥952」版面下放不下）；特写感由取景框 Ø380（≤1.8×）与 S14 推近 0.626→0.72（=1.0→1.15×）承担；② `02 §2` S04 的 4 句文案（先问清目标/定优先级/请你确认/已批准·开始执行）不在 78 条 → 未上屏，以折线引线 + 金点几何替代；③ S17 光标句点贴 lockup 末端 (1152,588)；④ 点击锚点以截图实查为准（非语义方位）；⑤ S12/S16 九签按 §3 no=55/74 拆为 9 个独立小签（S16 短名逐字取 no=74）；⑥ S16 字幕让位：tg ∈ [70.0, 72.5) 停画字幕（主文案/金句占字幕带）→ 该窗内 #15/#16 组歌词不出。Homura 已对齐：`.eureka/.anchors/state/2026-12-19_教学短片全片成品关键进展对齐.json`（未闭合）；另检出 `.eureka/specs/tutorial-motion/` 早期草案四锚未冻结且已偏离实际形态、`tutorial-motion.json` 为占位锚点（均未改，待人类裁：作废 / 重写 / 补 freeze）。
- **残余 / 未闭合（非阻断）**：R1 歌词字幕时轴 = `lyrics.json` 预排估算（按 caption 分段等比缩放，未逐句听校；67.5 s 后剪 9.538 s 使该段与实唱有内容偏移）；R2 音频裁点 B=67.500 s 拼接 T=77.038458 s（保 0–67.5 + 尾段自然衰减，25 ms 交叉淡化；听感待人类试听）；R3 字幕/音频 67.5 s 后 9.5 s 内容偏移（R1 一部分）；R4 窗高上限裁定（改 0.78/0.80 需改规格）；R5 S01 末帧 hob 6.6 px / S12 末帧光标被图签半透明压色（位置对）；R6 停留段近静止最长 1.60 s（S16）；R7 S08/S11 取景框 1.8× 像素感；R8 S04 四句未上屏；R9 **人类观感/听感/价值签收未发生**；R10 未走 §4.13 `test_entry_adapter.py`（按主线程指令 ≤5 min 自律 + `motion.py` 内置 Deadline 执行）。
- **子叶 task_id**：group lead `ses_jdye3clovfnwegmaf3warffg`；叶 A（S03–S06）`ses_fyyo6ebqu4z4n3w6kl5f56vi`；叶 B（S07–S12）`ses_mu3qmwzjlystqfwbltya35jq`；叶 C（S13–S17）`ses_hl36giy6wjsx46qymenedkvh`；叶 D（音频/组装）`ses_m5lmxz56d66urkf2wafdonnb`（续接 2）；独立复核叶 `ses_fqu7hyokbaksta32sstrpqoa`（续接 1）。
- **接续入口**：人类看片 `final/Eureka_上手指南.mp4` → 听感/字幕时轴意见 → 若要精修：改 `lyrics.json` 或 `motion_assemble.py` 音频裁点 → `motion.py render --shots …` / `motion_assemble.py build`。回退件 = `final/Eureka_上手指南_rough.mp4`。


---

## 2026-12-18 21:40 · 正式打包前再次检查（上下文微调后）与就绪待命（主线程 G2 · 打包准备 · 未宣称打包闭合）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「刚才针对自动压缩、回合中断显示进行了微调。正式打包前，再次检查，是否需要调整，是否有陈旧代码。再次进行检查，做好准备。做到我一声指示后即可可以开始编译打包」。**未运行 electron-builder/makensis/完整打包，未产出 setup.exe，未停止 dev 栈。**

- **检查结论**：代码/信号链路无阻断性陈旧代码；三侧测试全绿（内核 102 / TUI 676+1 ignored / GUI wp4 21→22）；发现并处理 2 项：① `provider_contract.json` 种子 `deepseek-flash.limit.context=1380000` 高于实测窗口约 1,048,576 → 90% 阈值 1,242,000 不可达；经人类选择题裁决采用 **1000000**（沿用 2026-12-09 人类 1M 裁决，90% 阈值 900,000）；② `EurekaAgentService.ts` `lookupKernelTerminalFailure` 非溢出超时兜底仍读顶层 `terminal_error_code/terminal_reason`（真实桥 strict `/state` 仅 `terminal.error_code/terminal.reason`）→ 已改用 `terminalErrorCodeOfState`/`terminalReasonOfState`，并补 red-first 测试。
- **裁决落账 / 改动**：① 源 `modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 仅 `deepseek-flash.limit.context` 1380000→**1000000**（sha256 `DEE9A6307EF940379308CF6B52613A83A97CE20B758347138D5EB8AC39740155`），staged 副本同步；变更档 `.trae/documents/20261218_模块i_上下文窗口种子修正1000000.md`，证据 `test_reports/packaging_prep_20261218/seed_context_1000000/`。② `EurekaAgentService.ts:1970-1997` 超时兜底修复（comment + helper）；测试 `wp4TerminalReconcile.test.ts` 新增 strict 非溢出用例（22 passed；RED 1 failed→GREEN），变更档 `.trae/documents/20261218_模块0_终态超时兜底陈旧取值修正.md`，证据 `.../gui_timeout_stale_fix/`。
- **构建物刷新**：Cherry `out/main/index.js` 重建 @21:35:33，size **27,258,618B**，sha256 `f021840166622483707019d8326bd93688f87e5c89890b6f74480a46ee6943ac`（含 `model_context_overflow`；源 21:34:48 早于 out）；TUI release 仍为 21:11:44 / 2,949,632B / `571B2100…F83BB`。**staging 已二次刷新**：`resources/runtime` 与 `resources/eureka-tui` 均同步（session 三文件源/staged 同 hash、TUI 三处同 hash、provider_contract 源/staged 同 hash、manifest @21:38:35 / modulesMirror 20 模块·784 文件·30,332,611B；新增 `test_context_*.py` 未入包；`dist/` 空）；证据 `test_reports/packaging_prep_20261218/prepack_recheck/REPORT_FINAL.md` + `run2/`。
- **验证**：独立复核叶 `test_reports/packaging_prep_20261218/final_prepack_verify/REPORT.md` **无阻断**（源/staged seed=1000000；`context_limit()`=1000000；GUI 22 passed；内核种子相关 4 文件 76 passed；preflight **311 PASS / 0 WARN / 0 FAIL**；OpenAPI check passed/spec 未变；安装器说明页 `443-478` 完整；runtime 无 `test_context_*.py`；dist 空；无阻塞陈旧残留）。审计报告 `.../context_microchange_audit/REPORT.md`（代码无阻断，仅配置种子 1 项需裁决 + 相邻超时兜底陈旧用法）。
- **残余 / 未闭合**：① 代码尚未在运行态激活：当前 dev 核启动于 19:56（早于内核改动 20:36–21:08），需停/协调 dev 后重启核/Cherry/TUI 才生效；② 真打包前仍需人类一声指令 → 停 dev → `pnpm rebuild selection-hook`（`.node` 仍被锁）→ `preflight` → `pnpm pack:win:x64`；③ `kernelCredentialErrors.ts` 归并写面闸门包仍待裁；④ `makensis` 真编译/安装截图/干净机验收未做；真实 provider 端到端活测未做；⑤ 既有运行时非阻断注记：自动 `session.compaction.failed` 事件实际只有 `auto:true` 无 `initiator`（文档表述轻微漂移，无功能影响）。
- **本轮 task_id**：审计 `ses_d76aee7d1fferC1Lpkf4z16wc6`；暂存刷新 `ses_d76aecdc9ffeZwdxMqlsMmt1yo`；种子修正 `ses_d76a44d90ffe99uAhVe2k7Iqvy`；GUI 修复 `ses_d76a43582ffeadD7k7U3OfTMlf`；独立复核（续接审计）`ses_d76aee7d1fferC1Lpkf4z16wc6`。

## 2026-12-18 21:15 · 上下文爆自动压缩 + 溢出正确显示（主线程 G2 · 上下文修复 · 代码/测试/构建完成，待重启激活）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「立刻修复。90%的limit的时候强制压缩。如果在设置页里context没有填，则无压缩，不生效」+ 隐意图「在由于上下文爆带来的中断时，gui和tui都应该有正确的显示，而不是简单的显示一个"回合中断"」。

- **根因现场（已核实）**：会话 `ses_i4qyhuocmgg4dx46hlbmfsuu` 上下文涨到 ~1M（`total_tokens=1,048,576=2^20`）、`session.compaction*` 事件=0；3 次 `model_http_400`（20:08:03/20:09:00/20:10:28，`error_details` 仅 `http_status/latency_ms`，上游 body 丢失）→ `failed`；20:13:59 `text="" tool_calls=[] reasoning=8062` → reasoning-only 守卫 → `interrupted(resumable=true)`（用户所见「回合中断」）。上游 400 属合法拒绝，非上游故障；系统侧缺上下文预算防线。
- **实现（group lead `ses_d76e11d95ffeaOg7ecGbOKjEdQ`；契约 `test_reports/context_overflow_fix_20261218/CONTRACT.md`；整合报告 `GROUP_REPORT.md`）**：
  - 内核（K 叶 `ses_d76dd284cffe9tI9GgjtcXrC38`）：`limit.context` 为合法正整数时，每次模型调用前 `last_prompt_tokens*10 >= limit*9`（90%）→ 自动强制压缩（复用既有 compaction 摘要/事件/截断；`auto:true`；同 turn 上限 2；失败/超时不挂死；边界=当前 user seq-1）；缺失/null/非法 → 不压缩不生效。压缩成功（自动/手动）清零 `last_prompt_tokens`；`_latest_prompt_tokens_from_events` 只采信最新 committed compaction `upto_seq` 之后的 usage（adopt/重建不复活旧值）。HTTP 400/413 上游正文落盘 `error_details.message`（≤1000）；识别上下文超限 → `error_code="model_context_overflow"` + `error_details.category="context_overflow"`（+http_status/prompt_tokens/limit_context）；非超限 400 仍 `model_http_400` 带 message；reasoning-only 守卫在 prompt≥90% 或 total≥limit → failed `model_context_overflow`（不 enqueue_resume），否则保持原 interrupted。
  - GUI（G 叶 `ses_d76dd0c59ffeYt16z724SYZMYW`）：`EurekaAgentService.ts` 映射上下文溢出 → 可行动中文文案+原码（事件路径带 details 摘要；`/state` 兜底只靠 error_code 固定文案——桥 `/state` 受 public schema `additionalProperties:false` 约束无法带 details，裁决不改桥）；普通 failed/interrupted 不回归。`kernelCredentialErrors.ts` 未列名 cherry-write-surface，未改（写面闸门包待人类裁决）。
  - TUI（T 叶 `ses_d76dcf853ffeGbMdPoblyI4q4l`）：`event_adapter.rs` terminal 终态不再静默——context overflow → `push_error` 中文可行动文案+原码+`error_banner`；普通 failed 一行；interrupted 仅标当前 turn assistant（无则 fallback 行）；completed 不增噪声。
- **验证**：独立复核叶 `ses_d76cc2bacfferGhig75XOBgElv`（两轮）最终 PASS / 可合流；K 8 文件 `102 passed`（含 red-first：reasoning-only total≥limit、陈旧 usage 自动/手动/adopt）；G `wp4TerminalReconcile.test.ts` 21 passed；T `cargo test --offline` 676 passed / 0 failed / 1 ignored（`TUI_TERM_TURN_RED` 反事实可红）。
- **构建物已就位（未重启任何进程）**：`cherry-studio-v1.9/out/` 重建（21:11:08，`out/main/index.js` 27,258,264B sha256 `d4a9c1df…`，含 `model_context_overflow`；备份 `test_reports/context_overflow_fix_20261218/build/out_backup_pre_ctxfix/`）；TUI `modules/模块16_TUI终端面/target/release/eureka-tui.exe` 2,949,632B @ 21:11:44 sha256 `571B2100…`。
- **变更档**：`.trae/documents/20261218_模块i_自动压缩与上下文溢出信号.md`、`20261218_模块0_上下文溢出GUI提示.md`、`20261218_模块16_TUI终止原因显示.md`。
- **交接状态（三值）**：**未闭合（待激活/活测）** —— 已闭合：代码 + 测试 + 独立复核 + 构建物；未闭合 = 激活需协调重启共享核 23336 / Cherry 重载 / TUI 重新拉起；真实模型端到端活测未做。
- **残余 / 待人类决策**：① `provider_contract.json` `deepseek-flash.limit.context=1380000` vs 实测约 1,048,576 → 90% 阈值 1,242,000 可能永不触发，需人类在设置页把 context 改正确；② `kernelCredentialErrors.ts` 写面闸门包（未列名 cherry-write-surface）；③ 重启共享核/Cherry/TUI 的窗口需人类指示（§4.15 跨线协调）。
- **本轮 task_id**：group lead `ses_d76e11d95ffeaOg7ecGbOKjEdQ`；K `ses_d76dd284cffe9tI9GgjtcXrC38`；G `ses_d76dd0c59ffeYt16z724SYZMYW`；T `ses_d76dcf853ffeGbMdPoblyI4q4l`；独立复核 `ses_d76cc2bacfferGhig75XOBgElv`。

## 2026-12-18 16:45 · 教学短片 AI 素材：人类六项裁决落账 → 素材定稿交剪辑（主线程 G2 · 宣传物料 · 未宣称闭合：剪辑/合成未做）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类 2026-12-18 六项裁决已全部落盘：① 四首法语阿卡贝拉全保留为资产；② 命名 **AC小曲一–四**（seed 9001/9002/9003/9004），**本次短片采用 AC小曲四**（88.038458s → 剪辑裁到 78.5s）；③ 新增**中法双语歌词字幕**（「像 MV 一样」、字体优雅、小、不喧宾夺主）——写入三份规划 md（01 新增 P10 + §3.8 规范 / 02 新增 §7 字幕表 17 组 / 03 §4 定稿块 + §5.3 字幕层；三份 v2.0→**v2.1**）；④ **V01 采用 r3**（`pick/V01_paper_ink.mp4`；字标须深色 + 描边/衬底）；⑤ **V04 选 B 混用**（0–1.6s = `pick/V04_tangle_align_0-1.6s_head.mp4`（r3 截段，-an，1.625s/39f）+ 其后 MG 细线抖动→平行线生长）；⑥ 片尾署名改 **77 字新串**「本简介短片由Eureka Agent完整完成，由Deepseek-v4.1-flash总策划、Deepseek-v4.1-flash主制作、多模型混合执行」（旧 102 字串作废）；⑦ 轻度 review（非精致级）通过。

- **落盘**：`_work/AI/audio/AC小曲{一,二,三,四}.mp3`（copy2 自 `bgm_fr_acap_s900{1..4}.mp3`，sha256 4/4 一致）· `pick/V01_paper_ink.mp4`（= r3 raw，9b1faf044028）· `pick/V04_tangle_align_0-1.6s_head.mp4`（8f983c3ee168，1.625s/39f/无音轨）· `pick/_pending/` 已清空移除 · `MANIFEST.json`（chosen_round/seed/file + `audio_assets` + `decisions_20261218`）· `TAKE_LOG.md`（V01 r3/V04 r3/ BGM 4 行结论 + §三 采用 7/7）· `SUMMARY.md` · **`ASSETS_INDEX.md`（新，下一手唯一入口）** · 三份规划 md v2.1 · 变更档 `.eureka/documents/20261218_宣传物料_教学短片AI素材抽卡.md` 追加节「人类六项裁决落账（2026-12-18 16:33）」。
- **轻度 review 结果**：新串 77 字在 01(/4 处)、02(/3 处) 逐字一致；`102 字`/旧串 仅在历史修订记录中出现（0 误残留）；三份 md 均 v2.1 且 `01 §3.8`/`02 §7`/`03 §4 定稿块` 在场；`audio/` 有 AC小曲一–四、`pick/` 有 7 个终选 mp4、`ASSETS_INDEX.md` 在场；发现并修正 1 处过时注（ASSETS_INDEX §四 原写「03 尚为 v2.0」→ 已改「三份均 v2.1」）。
- **交接状态（三值）**：**未闭合** —— 已闭合：六项裁决落账、素材终选、三文件口径同步、轻量 review；未闭合 = **剪辑/合成**（中法双语字幕烧录、配乐 AC小曲四 88.04→78.5s 裁切、成片）；02 §7 字幕时窗为**估算**（待按实际演唱对齐）；字幕字体（Georgia Italic / 思源宋体）本机可用性待剪辑确认（回退见 01 §3.8 末）。
- **接续入口**：`_work/AI/ASSETS_INDEX.md` → `01/02/03` v2.1 → `verify/` 三份报告 → `prompts/BGM_fr_acappella_prep.md §③`（法文歌词中文释义）。**勿误导**：`raw/` 12 条抽卡件只作回溯、终选只在 `pick/`；`bgm_s8001..8103` 9 条器乐候选**未采用**；V04 是混用（0–1.6s 截段 + MG）。
- **本轮叶 task_id**：A 资产定名/终端 `ses_ss5scgxxuotjbbs6zaw6svv6`；B 01_md `ses_smbicoz7heeew45bja773gxh`；C 02_md `ses_jjecnsuke25ffgshq3kci5df`；D 03_md `ses_zwpxd5wlntuypzsqmiye76t5`；E 变更档 `ses_4kxdzkfqnjhboap55bs7uttt`。

---

- **补裁（2026-12-18 16:59，人类「小修改」）**：① S01 上屏主文案 `Eureka 上手指南` → **`Eureka`**（`02` §1 总表/§2 S01/§3 第 01 行：当量 7.5→3、秒/当量 0.37→0.93、停留 2.8 s 不变；`01` §0 片名行与 §3.6 S01 行加注「上手指南不上屏」）；② 片尾署名 → **123 字新串**：`本简介短片由Eureka Agent完整完成，由Deepseek-v4.1-flash总策划、Deepseek-v4.1-flash主制作、多模型混合执行，BGM《AC小曲四》由Sammy Zeng设计，Deepseek-v4.1-flash制作`（`Deepseek-v4.1-flash` 3 处；`77 字`→`123 字`；三份 md + `ASSETS_INDEX.md` §五 + `MANIFEST.json` decisions + 变更档追加节「人类小修改补裁」同步）；三份 md 仍 v2.1。

## 2026-12-18 16:51 · 首次实际打包待命（版本 1.0.0-a；主线程 G2 · 未宣称闭合）

> **G2（主线程已同步本文件）**：人类指令「正式首次实际打包；版本号为1.0.a」。electron-builder `normalizePackageData` 强制 semver（`1.0.a` → Invalid version），经 question 请示，人类选择 **`1.0.0-a`**；并答停 dev 栈询问：「**做好其他准备。我一给出指示立刻可以进行打包编译**」。

- **版本落地**：仅改 `cherry-studio-v1.9/package.json` version `1.9.13 → 1.0.0-a`；semver valid、normalizePackageData 归一化 `1.0.0-a`、`pnpm openapi:check` 通过（`EurekaAgent@1.0.0-a`）；preflight 仍 **306 PASS / 0 WARN / 0 FAIL**（脚本无版本断言，未改）；未改 `electron-builder.yml`（artifactName 用 `${version}`）→ 预期产物 **`Eureka-Agent-1.0.0-a-x64-setup.exe`**；未改 pnpm-lock/源码；变更档 `.trae/documents/20261218_模块0_首次打包版本号1.0.0-a.md`；证据 `test_reports/packaging_prep_20261218/version_bump/`。
- **待命原因**：`selection-hook.node`（2026-09-11，270,848B）被运行中的 Electron 锁住（open r+b `PermissionError`）；运行中 dev-default/dev-100、共享核 23336、桥 8770 等（约 30 个 eureka 相关进程）。按人类答复**本轮未停任何进程、未运行 `pnpm rebuild selection-hook` / electron-vite build / electron-builder / makensis**。
- **人类一声令下后的执行序**：(1) 停/协调 dev Electron 实例（保留数据；`start_dev.py` 精确停止/按实例 PID），使 `.node` 解锁；(2) `pnpm rebuild selection-hook`；(3) `pnpm pack:win:x64:preflight`（306 PASS）；(4) `pnpm pack:win:x64`（自动 generate:openapi + electron-vite build + staging + TUI copy + selection-hook rebuild + electron-builder）；(5) 产物 `Eureka-Agent-1.0.0-a-x64-setup.exe`；(6) postpack asar/resources 审计 + 安装/干净机验收。注意不设 `EUREKA_SKIP_RUNTIME_STAGE=1` / `EUREKA_SPECTRUM_OFFSET`。
- **安装器说明页已加（人类新增要求）**：`build/nsis-installer.nsh:443-478` `customWelcomePage` 内保持欢迎页第一，紧接 `EurekaNoticePageCreate` 第二页（header「使用说明/安装前请阅读」；3 个 label 高 43u/17u/34u 总高 98u；三条原文含 `1./2./3.` 编号、仅自然标点换行未改字）；`scripts/packaging-preflight.js:365-408` 新增顺序/函数/逐字断言 → **preflight 当前 311 PASS / 0 WARN / 0 FAIL**（原 306）；变更档 `.trae/documents/20261218_模块0_安装器说明页.md`；证据 `test_reports/packaging_prep_20261218/nsis_notice_page/`；未 makensis 真编译/未安装截图。X6 skill 同步 I-16/A30/P-42（430 行）。
- **其余准备已就绪**：最新代码/out/TUI/staging 一致性已二次确认（独立复核 `latest_code_reconfirm/REPORT.md`）；staging 4202 files/1.81GB；NSIS 缓存/dists；`dist/` 空；旧 dist/stray 已归档。

## 2026-12-18 16:25 · 打包 exe 前置准备就绪（主线程 G2 · 打包准备 · 未宣称打包闭合）

> **G2（主线程已同步本文件）**：人类「整体系统已经处于我认可的问题，基本功能定型没有问题。现在正式开始准备打包exe的前置工作。搞清楚现在最新的情况，做好exe打包编译前的准备」。本轮只做前置准备，**未执行 electron-builder / NSIS 完整编译 / 安装 / asar 审计 / 真机首启**，未产出 setup.exe；按 X6 仍待人类明确「开始打包」与停/协调 dev 栈窗口。

- **staging 冒烟（首次真实全量模拟 `before-pack` windows 路径）PASS**：经 Python→node 调 `scripts/before-pack.js` default(fake win context)，rc=0 / 21.36s；`resources/runtime` **4202 files / 1,810,403,960B（1.81GB）**；module mirror **20 / 784 files / 30.29MB**、violations=[]；manifest 含 modulesMirror/components（TUI sha256）；`resources/eureka-tui/eureka-tui.exe` 2,937,344B、sha256 `009D6DBB…C75B` 与模块16 release 一致；`python313._pth` 无盘符；`git/usr/bin/bash.exe` == `sh.exe`（+2.45MB）；python import yaml 6.0.3 / pydantic 2.13.4、bash GNU 5.3.20、node v24.11.1 均 rc=0；关键件齐（templates agents 5 件、vc_redist 25.64MB、llama 三后端、model 432,041,824B）；禁入扫描 X6/pycache/pyc/db/out-offset/test_reports 0（仅 4 个第三方 vendored tests 目录）。证据 `test_reports/packaging_prep_20261218/staging/`；文档 `.trae/documents/20261218_模块0_打包staging冒烟.md`。
- **工具链/NSIS 缓存 PASS**：经 app-builder-lib@26.8.1 `getBinFromUrl` 预取 `Cache\nsis\nsis-3.0.4.1-nsis-3.0.4.1` 与 `nsis-resources-3.4.1-nsis-resources-3.4.1`（9.8MB/365 files；sha512 与源码常量一致；`makensis.exe /VERSION`=v3.04；plugins/nsis7z.dll 在）；Electron 41.2.1 缓存/安装/version 一致；winCodeSign-2.6.0 可用；electron-builder 26.8.1 / electron-vite 5.0.0 / tsx 4.21.0 / pnpm 10.27.0 / node 24.18.0；`pnpm openapi:check` passed；关键配置文件 hash 前后未变；rtk win32-x64 缓存命中；无签名 env → win-sign no-op、notarize 非 darwin no-op；GitHub 可达。证据 `test_reports/packaging_prep_20261218/toolchain/`；文档 `.trae/documents/20261218_模块0_打包工具链就绪.md`。
- **输入一致性核查 + 卫生修复**：out 新鲜（最新 src 03:56 < out 03:59:22；关键修复标记齐全）；TUI 04:11:40 晚于源码且三处 hash 一致；12-16 后运行必需改动均覆盖（Cherry→out、模块0/i/13/10/12、模板/public、TUI、provider_contract）。A9 发现 Tesseract OCR 排除缺陷（原 `electron-builder.yml:67-69` 排除全部 LSTM 核心；默认 OEM.LSTM_ONLY → 可选 OCR 失效）→ 删除三行排除保留 `tesseract.js-core@6.1.2` 全量核心（净增约 22.24MB）；Cherry 根 6 个杂散文件（`0`/`opt_env.json`/`_tmp_e51_o2_verify.mts`/`electron.vite.config.1796390734711.mjs`/两条扭曲名）移入 quarantine（未删）并在 files 加精确排除；旧 `dist`（267 files/822,656,554B + builder-debug.yml）移入 quarantine，`dist/` 空；模块13 `ui/data` 复核为 HSG `SNAPSHOT_TEMPLATE` fallback/演示数据与 `constellation.js/main.js` 静态种子，**保留**不排除。**preflight 当前 306 PASS / 0 WARN / 0 FAIL**（原 268；修复叶新增 25 条）。证据 `.../input_audit/`、`.../hygiene_fix/`；文档 `20261218_模块0_打包输入一致性核查.md`、`20261218_模块0_打包内容卫生修复.md`。
- **独立复核 PASS**：独立叶重跑 preflight 306/0/0、复算 staging 关键项/hash、NSIS 缓存/checksum/makensis、卫生修复/quarantine/module13 ui/data、源码配置窗口变更，未发现虚报；报告 `test_reports/packaging_prep_20261218/independent_verify/REPORT.md`。
- **未闭合/下一步**：真打包前需（a）人类明确命令 + 可停/协调当前 dev 实例（23333 electron / 23336 核 / 8770 桥，14 electron/3 node）；（b）执行 `pnpm rebuild selection-hook`（本轮刻意未跑，`.node` 仍 2026-09-11，运行中可能锁文件）；（c）`pnpm pack:win:x64:preflight`（306 PASS）→ `pnpm pack:win:x64`（自动重跑 openapi / electron-vite build / staging / TUI 复制 / selection-hook rebuild）产出目标 `Eureka-Agent-1.9.13-x64-setup.exe`；（d）postpack asar/resources 清单审计 + 干净机安装/首启/退出/清理工具/升级缓存验证。签名无需配置（无 `WIN_SIGN` no-op）；旧 dist 已移走。X6 skill 已同步 I-14/§3/§5/§6（400 行）。

## 2026-12-18 15:54 · BGM 二次准备 + 法语阿卡贝拉重抽（主线程 G2 · 宣传物料 · 未宣称闭合：78s 未精确命中，待人类试听）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「再次阅读目标仓的音乐生成 skill（已更新），在原有提示词基础上增强，以法文制定歌词，配以阿卡贝拉，做好二次准备，然后再次调度生成逼近 78 秒的 bgm」。skill 新增 `references/music3-prep.md`（早停机制=AR EOS、`--duration` 只是 cap；生成前准备=歌词预算每 10s 12–16 唱词 / 段标签写全曲式 / Structured Caption 三标题 420–720 词且避免留白词 / cap=估长×1.25+15 / seed 抽卡）。**原 9 seed 器乐全早停的根因** = `--instrumental` 只写单个 `[Instrumental]` 标签（写不出曲式）+ 原文 caption 含 sparse/reflective/long reverb tail 留白词。

- **二次准备（叶 `ses_bbh2jnpbqzlrcymesvizkfcn`）**：`_work/AI/prompts/BGM_fr_acappella_lyrics.txt`（法文歌词 746 字符：唱词 125 词 / 18 行 / 8 标签 `[Intro][Verse 1][Pre-Chorus][Chorus][Verse 2][Bridge][Chorus][Outro]`，两遍 Chorus **逐字重写**）、`BGM_fr_acappella_caption.txt`（Structured Caption 三标题 `Global Metadata`/`Vocal Details`/`Arrangement`，**538 词**，留白词扫描 0 命中；写明 a cappella / all sounds are human voices / no instruments at all / French lyrics / about 78 seconds total / 逐段时间 / natural ending / no sudden fade-out / no hard cut）、`BGM_fr_acappella_prep.md`（10 条前置检查 ✔ + 增强对照 + 法文逐行释义）、`tools/state/BGM_fr_acappella_dryrun.json`（rc=0、27 键、lyrics/caption 与文件**逐字相等**、instrumental=false、max_duration=120）。cap：78×1.25+15=112.5→`--duration 120`。
- **生成（叶 `ses_2cpu2qfq5gnxn3v4u7g5dvaa`，zimage profile，串行，`--tier balanced --duration 120 --lyrics-file <歌词> --caption <逐字> --seed N`；停规则 首个∈[70,92] 即停）**：**9001=90.708753s**（task `mm_music_20261218_153355_f876`，2,821,311 B，sha256 `b42337dc…`）→ 收窄 [74,84] 再抽：**9002=107.276190s**（`mm_music_20261218_153924_53a2`，3,356,568 B `bcbad3e5…`）、**9003=105.917823s**（`mm_music_20261218_154445_6778`，3,391,926 B `8f74ed86…`）、**9004=88.038458s**（`mm_music_20261218_154833_9aef`，2,868,593 B `a04cf98c…`，**最接近 78s，+10.04s**）。全部 mp3/44100/2ch/rc=0/retries=0 → `_work/AI/audio/bgm_fr_acap_s{9001..9004}.mp3`；每 seed 后 `POST /free`；收尾 `comfyui_ctl.py stop --json`（state PID），health 不可达，无 GPU 锁。
- **落盘回填（叶 `ses_6rvfns2rh4ng2oakjwfncexk`）**：`SUMMARY.md` §二 → 13 条候选（9 器乐 + 4 法语阿卡贝拉）；`TAKE_LOG.md` §三 配乐状态更新（BGM 区 4 行 BGM-fr-acap 已追加）；变更档 `.eureka/documents/20261218_宣传物料_教学短片AI素材抽卡.md` 追加「BGM 二次准备与法语阿卡贝拉重抽」节（frontmatter related_files +8）。**未改既有章节**；旧「经验教训 3（早停不可行）」在追加节里注「被修正」。
- **未闭合 / 待裁**：① **78s 未精确命中**（最接近 88.04s）——人类试听后：接受 88.04s 剪辑裁到 78.5s，或再抽 seed，或换 caption 微调；② **法文歌词 + 纯阿卡贝拉属本仓首次实测**（skill 标注 `[推断]`）——听感/法文咬字需人眼人耳复核；③ 前序未变：V01/V04 待裁、BGM 从 13 条候选选 1。
- **接续入口**：人类试听 `_work/AI/audio/bgm_fr_acap_s9004.mp3`（最接近 78s）与 9001–9003、旧 9 条器乐 → 定 BGM；回看 `_work/AI/prompts/BGM_fr_acappella_prep.md` 与 `SUMMARY.md`。

## 2026-12-18 15:19 · 教学短片 AI 底素材抽卡（主线程 G2 · 宣传物料 · 视频 r1/r2/r3 + 配乐 9 seed；未宣称闭合：V01/V04/BGM 待人类裁）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「阅读本仓计划文件，提前制作相关的素材。利用 D:\视频与音乐产出模块 的能力，制作对应的视频、配乐。注意本机资源，需要串行。合理规划委派完成任务。素材复制过来本仓作材料素材用」。输入 = `宣传物料/eurekaagent教学原始资料/教学短片规划/{01_设计理念,02_分镜表,03_AI扩散提示词计划表}.md` (v2.0) + 13 张截图 + `需要讲述的使用点.md`；产出落点 = `宣传物料/eurekaagent教学原始资料/教学短片规划/_work/AI/`；变更档 = `.eureka/documents/20261218_宣传物料_教学短片AI素材抽卡.md`；一页汇总 = `_work/AI/SUMMARY.md`；抽卡台账 = `_work/AI/TAKE_LOG.md`；独立验收 = `_work/AI/verify/VERIFY_V01_V07.md` / `VERIFY_R2_V01V04V07.md` / `VERIFY_R3_V01V04.md`（+ .json）。

- **人类裁决（本轮）**：① 规格 = **1344×768（面积上限）/ 全 5s / 24fps（124 帧）/ balanced · turbo on · steps 8**；② 抽卡策略 A：每条先 1 次，不过硬验收再换 seed 重抽，单条上限 3 次；③ 配乐：6 seed 全早停后「**直接不做早停，抽 3 条；先对情绪再考虑其他**」；④ V03 不重抽；⑤ 批准重抽 V01/V04/V07。
- **拓扑（GPU 单卡串行）**：准备叶（抽 prompt 逐字 9/9 + RUNBOOK + TAKE_LOG + MANIFEST）→ 生成叶 A（V01–V04 r1）→ 生成叶 B（V05–V07 r1）‖ 独立验收叶（CPU，无 GPU）→ 配乐叶（6 seed）→ 人类裁 → 配乐叶（3 seed 8101–8103）→ r2 叶（V01/V04/V07）→ 验收叶 → r3 叶（V01/V04）→ 验收叶 → 收口叶（台账合并 + pick 拷贝 + SUMMARY + 变更档）。**叶 task_id**：准备 `ses_fpf2vrcmt5r6mpcb62e4ae4d`；r1 生成 V01–V04 `ses_4keicbgmhkjlkbe7x5hcdrcn`；r1 生成 V05–V07 `ses_3j644wp3ucu47nqxtlclslse`；独立验收叶 `ses_dm6a47ocv2y5fui4vnxq7c5u`（首轮 TX_UNAVAILABLE 后续接完成，r1/r2/r3 均同一 child）；配乐叶 `ses_k3oqwimynzipbwd3du4jtuae`（6 seed）；配乐叶 `ses_reogc4bojmg5c44dh5vscfd5`（3 seed）；r2 生成 `ses_2lzbh6q44cydeloa6xuvt3yo`；r3 生成 `ses_qdsfmyl66ldkrfyzszichygb`；收口叶 `ses_itdetdiparmvz5pk7omwb6hv`。
- **结果（视频 7 条）**：技术指标 12 个文件全部通过（sha256 两次复算一致 · 1344×768 · 24/1 · 124 帧 · h264 · aac 32000 2ch · 5.166688s）。独立验收建议：**采用 5/7 = V02(r1,7002) / V03(r1,7003) / V05(r1,7005) / V06(r1,7006) / V07(r2,7107，r1 中央 OCR 文字亮块已消)**，已拷 `_work/AI/pick/`；**待人类裁 2**：**V01**（r3 seed 7201 改善：无暗角+回暖纸白+4.0s 仅 3.92%，但 0.96–2.46s 中心橙斑深字对比 3.27–4.24 <4.5 → 有条件可用（深色字标加描边/衬底）或回退纯纸白+字标；候选 `pick/_pending/V01_paper_ink_r3_candidate.mp4`）、**V04**（r3 seed 7204 退化：等距性 gap std 16.65、全宽横线穿中心、扫光 45.3% → 验收建议回退「纯纸白 + MG 细线」）。
- **结果（配乐 BGM）**：9 条候选均 mp3/44100/2ch、**无一 ≥78.5s**（40.99 / 17.55 / 48.63 / 15.15 / 32.83 / 54.39 / 29.92 / 30.48 / 63.91s；最长 63.91 = seed 8103）→ 全部拷 `_work/AI/audio/bgm_s8001..8006,bgm_s8101..8103.mp3` 待人类试听选曲；时长靠后期剪辑（循环/拼接）解决。
- **未闭合 / 待裁**：① V01 采用 r3（加描边）或回退；② V04 回退或另裁（可混用 r3 0–1.6s + MG）；③ BGM 选定哪条（或再抽）；④ **验收叶无视觉通道**（attach_file 只回 file_id；结论 = 像素统计 + Windows OCR zh-Hans-CN 阳性对照），若干「请人眼复核」项（V01 r3 f048 的 OCR '0' 判墨斑误检、V04 暗蓝灰、V06 偏暗颗粒）未人眼确认；⑤ V08 备用未抽；⑥ 7 条视频均带 aac 音轨（与规划 §0.2 G7「无音轨」有判据冲突，剪辑时 `-an` 或忽略，待人类知悉）。
- **留痕/偏差（如实）**：① r1 执行叶一次误操作：探针命令漏 `--dry-run` 真提交了一个 3s GPU 任务（`mm_video_20261218_054001_24c7`），已 `POST /interrupt`，无产物无影响；② `--allow-video` 双门归 `comfyui_ctl.py` 非 `video.py`（RUNBOOK 已纠）；③ detach 需 WMI `Win32_Process.Create`（普通 Popen 会被回收）；④ TAKE_LOG BGM 区表头 13 列 vs 数据行 12 列（既有状态，未擅改）；⑤ 每轮收尾 `comfyui_ctl.py stop --json` 均按 state PID（无按名清场）；当前无 server、无 GPU 锁、avail ≈ 21 GiB。
- **接续入口**：读 `_work/AI/SUMMARY.md` → 人类试听 `_work/AI/audio/` 9 条 + 看 `pick/` 5 件 + `pick/_pending/V01_..._r3_candidate.mp4` → 裁 V01/V04/BGM → 剪辑/合成阶段（不在本轮范围）。**素材源件亦留在 `D:\视频与音乐产出模块\out\promo_AI\`**。

## 2026-12-18 04:16 · TUI 渲染错位与历史/工具顺序修复（主线程 G2 · 模块16/模块i/模块0/Cherry renderer · 源码修复 + 三轮独立复核 PASS + 构建完成；未重启活栈，待重启生效与屏幕活测）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「tui 渲染有点奇怪：滚上滚下对不齐、上下滚动后错位/不主动刷新乱码感（悬浮 1、左侧恒定 D、半个 emoji）、窗口化↔全屏切换后更明显；重启并切换会话后会话流顺序和工具顺序很怪。检查并修复问题」。变更档 = `.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`；证据 = `test_reports/tui_render_order_20261218/`（独立复核 `verify_REND.md`+`verify_REND_round2.md`、`verify_ORDER_round2.md`+`verify_ORDER_round3.md`）；cherry 写面 = `cherry-write-surface.md §BL`。**不宣称全局闭合**：未重启共享核/Cherry/TUI 活栈（当前有 live 会话），生效需重启 + 人类屏幕级活测。

- **渲染根因与修复**：根因 = ①Cherry 内嵌 xterm.js v6.0.0 默认 `UnicodeV6` 宽度表把 emoji/astral 算 1 列（Rust ratatui/unicode-width 0.2.3 算 2 列）→ 每 emoji 光标少走 1 列，连续更新错位 + ratatui diff 残留（悬浮 1/恒定 D/半 emoji/不刷新）；②TUI 按 char 而非 grapheme 折行/截断（ZWJ/VS16/组合符被切开）；③滚动/搜索逻辑行与渲染宽度上下文不一致（`styled_len()` width=None vs 渲染 `Some(inner_width)`）；④`convertEol: true` 等。修复：`cherry-studio-v1.9/src/renderer/src/tuiTerminal/{main.ts,xtermUnicodeProvider.ts}`（自定义 Unicode width provider 对齐 unicode-width 0.2.3 序列状态机 + Rust `normalize_visible`：FE00..FE0E 剥离、VS16+modifier/FE0F 处理、半角假名浊音合成全角、畸形簇安全化；`allowProposedApi: true`、`convertEol: false`、首写前注册激活）；模块16 `cjk.rs`/`transcript.rs`/`markdown.rs`/`layout.rs`/`scroll.rs`/`cluster_tree.rs`/`app.rs`（grapheme-safe 折行/截断 + 与 ratatui `CellWidth` 对齐的半角浊音 +1 + width-aware `styled_len_at`/滚动/搜索/clamp；`ｶﾞX` 宽 3 不丢 X）。独立复核：emitted 宽度 realistic 0/30 mismatch，`cjk` vs ratatui 0；残余 `U+17D8`×4、畸形 `😀‍☀`×1（已论证低风险）。
- **顺序/身份根因与修复**：根因 = ①TUI 初始历史固定 `after_seq=-1&limit=100` 只取最旧一页、`merge_history` 永远 prepend → LoadMore 更新页倒序、长会话丢最新内容；②live tool 只用 `call_id` 忽略 `message_id/part_id`、挂最后一条 assistant；`part_index` 仅按全局 part_id；③内核 readmodel `_upsert_part`/消息 upsert 冲突更新覆盖 `seq`/`created_at_ms` → parts 按最后更新 seq 排序，text 被推到 tool_call 之后、流式消息错序；④桥 compat 等毫秒 tie 反转。修复：TUI `bridge/client.rs` 初始 worker 有界前向翻页（`limit=200`、25 页/5000 条、`next_cursor` 可续）；`event_adapter.rs` `merge_history` 按时间序 region 归位 + `(message_id,part_id)`/`(message_id,call_id)` 双键去重 + tool 带 id 挂所属消息 + `message.assistant` parts 分 part settle + live delta 真正 append（第三轮删除 hydrated/无 key 内容猜测性防重，稳定 `frame_key` 重放幂等；legacy cumulative settle/stale 保留）；`ui/transcript.rs` `part_index`/`tool_call_index` 消息作用域、`upsert_tool_identified`、fallback 带消息前缀；内核 `projector.py` 冲突更新保留首次 seq/created_at_ms、`query.py::list_parts ORDER BY rowid ASC`（存量 parts 亦恢复首次创建序）；桥 `_bp2_compat_messages_with_seq` `(created_ms,seq)` 降序 tie-break。`navigate_session` 清工具计数。
- **测试/复核/构建**：模块16 `cargo test --offline` 红先证多轮（R 12 failed→绿、O 7/3 failed→绿）→ **666 passed / 0 failed / 1 ignored**；Cherry provider vitest **52 passed**；内核 `readmodel/test_part_order.py` **5 passed**、`test_20261218_compat_order_tiebreak.py` **2 passed**、readmodel 全量 **129 passed**、桥/历史相关回归 30+12 passed；独立复核叶：渲染 R2 **PASS**（emit realistic 0/30、残余 `U+17D8`/`😀‍☀`）、顺序 R3 **PASS**（666 独立复跑、8 个误伤场景修正、判据非恒真）。构建：`modules/模块16_TUI终端面/target/release/eureka-tui.exe` **2,937,344 B** @ `2026-12-18 04:11:40`；Cherry `out/` 重建 rc=0（备份 `test_reports/tui_render_order_20261218/build/out_backup_pre_tui_fix/`），`out/main/index.js` 27,255,656 B @ 03:59:14 SHA256 `f0807e88…`、`out/renderer/assets/tuiTerminal-CogJeKV5.js` 29,802 B @ 03:59:22 SHA256 `57ee44a6…`（含 provider/allowProposedApi/convertEol false）。
- **交接状态**：源码 + 红先证/回归 + 三轮独立复核 PASS + 构建完成；**未重启/终止任何 live 进程**，未做真实 GUI/TUI 屏幕活测。未闭合/残余：①生效需重启共享核（readmodel 顺序修复）、重启 Cherry（加载新 `out/` 与 xterm provider）、新拉起 TUI（新 exe）；②人类屏幕活测：滚动上/下、窗口化↔全屏、重启→切换会话、>100 消息长会话含工具交错与中英文/emoji；③残余：旧库被旧语义覆盖 `rm_message.seq` 的存量消息（无迁移；`rebuild_all()` 可恢复）、`u0_kernel_adapter._project_prokaryon_messages` 毫秒 tie、`U+17D8`/畸形无 VS16 ZWJ、无稳定 `frame_key` 重放可重复（已换不误伤合法 delta）、桥单事件三派生帧共享 id 既有交互、工具 `Part.hydrated` 子串启发式、`normalize_visible` 显示层规范化代价（原始 Part.text/composer 保留；半角假名显示层转全角；孤立 FE/浊音可能被剥离）。
- **接续入口**：人类择窗重启共享核 + Cherry → 只读核对 bridge `/api/session/{id}/message?after_seq=-1&limit=200` 顺序与 `rm_part rowid` 次序；新拉起 TUI（或 GUI TUI 按钮）做上述屏幕活测；异常回看变更档与 `test_reports/tui_render_order_20261218/`。
- **task_id**：组 lead `ses_d7aad8283ffe5yzrs2bck6yadH`；叶 R `ses_d7aac5460ffe254W4V8FozXa3l`、叶 X `ses_d7aac2ed3ffecFeBjsLf9kaZPt`、叶 K `ses_d7aac0fa8ffeT3UV4sCXt2nQAk`、叶 O `ses_d7aa1d9e1ffefYGDFyBTpaM0aN`；独立复核（渲染）`ses_d7a8bf8c5ffetj4FirtQeOb66m`、独立复核（顺序）`ses_d7a8bd546ffeQwtkeF4zyR1ZI2`。

## 2026-12-18 01:46 · 会话映射全量幂等统一（主线程 G2 · 模块0/桥/TUI · 源码修复 + 独立复核 PASS R2 + 构建完成；未重启活栈，待重启生效与活测）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类裁决「**全量统一**：gui、tui 不同实例，对应不同工程仓，看到的会话应该是一样的。不同工程仓的会话应该隔离，但不同实例和操作界面不应该不一样，应该完全幂等。只有深隔离实例（自迭代开发）才存在完全隔离（必须彻底真实隔离），除此之外的多开应该要完全幂等」。变更档 = `.trae/documents/20261218_模块0_会话映射全量幂等统一.md`；冻结设计 = `test_reports/session_idempotency_20261218/PLAN_FREEZE.md`；证据 = `test_reports/session_idempotency_20261218/`（含 `verify/INDEPENDENT_REVIEW.md` R1 FAIL→`verify/INDEPENDENT_REVIEW_R2.md` PASS）。**不宣称全局闭合**：尚未重启 Cherry/共享桥（在飞 busy 会话存在），重启后需人类屏幕级活测（同仓 GUI 多开/TUI 同集且互相可见、跨实例新建/改名/删除/切仓、SI 仍彻底隔离）。

- **统一模型**：同工程仓会话唯一真相 = 共享目录 `<workspace>/.eureka/sessions.index.db` 的 `root_sessions` 根用户行（`deleted=0 AND parent_session_id IS NULL AND source='user'`，`sort_order ASC, created_at DESC, id DESC`）；浅隔离 GUI（default、多开 dev-<offset>）与 TUI 同读同写同一目录；**仅 SI 深隔离**（`EUREKA_SELF_ITERATION=1` / tag `self-iteration-*`）继续使用 `.eureka/instances/<scope>/sessions.index.db` 私有目录；不同工程仓保持 `workspace_key` 严格隔离。身份映射：目录 `id`（Cherry `session_...`）↔ `agent_session_id`（内核 `ses_...`）；TUI 以目录列表为真相、接受双 id 并把操作映射到内核 id；archived 语义两端一致（列表展示但不可打开）；桥 `POST /api/session` 创建即幂等 upsert 目录行（确定性 `session_<sanitize(kernelId)>`；同内核 live 行复用 id），add-only `GET /api/session/catalog` 供 TUI 只读目录。
- **根因与改动**：根因 = ①`workspaceSessionDirectory.ts` `instanceDirectoryScope()` 把浅多开也隔离；②TUI 只读内核全量会话（含子会话、无 archived/sort_order/目录 id，且忽略分页）；③镜像登记丢失内核 `workspace_root`（按最近活动仓写错仓）+ 多实例随机 Cherry id 产生重复目录行；④桥创建会话不登记目录。改动：Cherry main `workspaceSessionDirectory.ts`/`SessionService.ts`/`EurekaAgentService.ts`（SI-only scope、`kernelMirrorCherryId`、`findLiveRootSessionByKernelId`、`listKnownRootSessionIds`、目录 name/归档显示权威、backfill 跳过既有含墓碑、`preserveDirectoryDisplayName`、镜像 workspaceRoot 归属与 canonical id、透传 workspace_root）；桥 `u0_http_bridge.py`（catalog + create 登记 + SI scope/路径/workspace_key 归一化）；TUI `src/bridge/client.rs`/`src/app.rs`/`src/ui/layout.rs`（catalog 拉取/双 id/archived/排序/分页/映射/回退）；写面 `cherry-write-surface.md` BF 行。
- **测试/复核/构建**：Cherry 红 3 failed/81 passed → 绿 3 files/84 passed → 7 文件回归 184 passed/0 failed；Bridge 红 19 tests 2 failed → 19 OK + 回归 14/3/28 OK；TUI `cargo test` 606 passed/0 failed/1 ignored（红：12 新测试编译失败 26 errors）。独立复核 R1 FAIL（1 项：镜像根出生 upsert 覆盖目录改名）→ 回修 → R2 **PASS**（复核重跑 Cherry 184、Bridge catalog 19、TUI 606；阻断 0）。构建：Cherry `out/` rc=0（out/main/index.js 01:42:38，27,255,865B，SHA256 `df0d9977…46ab`，含 `preserveDirectoryDisplayName` 等，备份 `evidence/out_backup_pre_unify/`）；TUI release `target/release/eureka-tui.exe` 01:29:26（2,905,600B）。
- **交接状态**：三端源码 + 红先证/回归 + 独立复核 PASS + 构建完成；**未重启任何 live 进程**（当前默认实例 23333 owner 20336 / 23336 owner 22596 / 8770 owner 6264；有 2 个 busy 会话在飞，不擅动）。未闭合：① 需重启 Cherry（加载新 out）+ 重启共享桥 8770（加载 catalog/登记）后生效；② TUI 新 exe 由重启后 GUI 拉起或人工运行验证；③ 人类屏幕级活测：同仓默认/多开 GUI 与 TUI 列表同集且互见、跨实例新建/改名/删除/切仓幂等、archived 口径一致、SI 仍彻底隔离；④ 残余：旧 `instances/dev-*` scoped 目录保留磁盘不自动合并（下次启动 backfill 回写共享目录）、旧 kernel-only 根会话依赖 GUI 重启对账/backfill 补齐、旧 24 条无内核行仍按 baseline 显示、桥登记 TUI 新建行 `agent_id=''`（GUI 镜像/打开补真实 id）、`test_u0_blackbox.py` 1 项既有 os.stat 失败不在范围、未做 live GUI/TUI 手测。
- **接续入口**：重启 Cherry + 共享桥（或在人类授权窗口受控执行）→ 只读/屏幕验证四项；详 `test_reports/session_idempotency_20261218/{PLAN_FREEZE.md,evidence/,verify/}`。
- **task_id**：group lead（本轮）不可自述（主线程按 task 返回捕获；若需登记由主线程补）；叶 C（Cherry main）`ses_d7af68177ffea14sQOnhWvGvdM`、叶 B（Bridge）`ses_d7af651c7ffe3jWDGWP8JagxKl`、叶 T（TUI）`ses_d7af61fabffeCGsN02iqQmZ62j`、叶 V（独立复核）`ses_d7aee240dffe3l0HUcg04tRolc`。

## 2026-12-18 00:42 · 历史会话消失 + 新会话切工程仓变「仅摘要/内核映射丢失」修复（主线程 G2 · 模块0/Cherry main · 源码修复 + 独立复核 PASS + 默认实例恢复）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类反馈「所有历史会话消失；刚开启的会话切换工程仓再返回变成未知会话，显示原始内容和内核映射失败」。变更档 = `.trae/documents/20261218_模块0_会话搬仓误归档修复.md`；证据 = `test_reports/incident_20261218_dev100_archived/`（含 `verify/independent_verify_report.md`）。**不宣称全局闭合**：屏幕级活测（默认实例左侧栏历史/新会话切仓）待人类复核。

- **根因（两条独立）**：
  1. **历史未丢**：当时运行的是多开隔离实例 **dev-100**（`EUREKA_SPECTRUM_OFFSET=100`，独立 userData `test_reports/instances/dev-100/userData` + `instanceDirectoryScope` 独立目录），其本地仅有 1-2 条会话；默认实例数据完好（默认 DB 1809 行；根 user 会话 d:/eureka_agent 1291、D:/视频与音乐产出模块 21；默认目录 live 1295/21），dev-default 于 23:52:40 因 renderer OOM 崩溃挂起（state=failed）。
  2. **真缺陷**：`SessionService.rootRowFromSession()`（:400-403）对 `agent_session_id=''` 的新会话产出 `content_state='archived'`；`createSession` 手动覆写 available，但 `updateSession` 搬仓路径（tombstone 旧仓 → rootRowFromSession → upsert 新仓）与 `syncRootSessionToDirectory` 未保留 available → 新会话切工程仓往返后变成 archived（侧栏「仅摘要（原始内容与内核映射已丢失）」/点击 toast）。现场：dev-100 scoped 目录 d:/eureka_agent 下 `session_1797524921317_nf2woyn8e` content_state=archived、video scoped 同 id tombstone available。
- **修复**：`SessionService.ts` 新增 `preserveAvailableContentState()`（:415-436，仅当既有目录行含 tombstone 为 available 才保留，archived 不洗白）；`updateSession`（:1689-1701，候选 [newWorkspaceKey, oldWorkspaceKey]）与 `syncRootSessionToDirectory`（:1270-1273）upsert 前调用；测试 `SessionService.sessionDirectory.test.ts` M1（空 kernel id 搬仓往返 available）/M2（历史 archived 保持）/M3（同仓 patch 不降级）；写面 `cherry-write-surface.md` BE 行。
- **测试/构建/复核**：红先证 1 failed / 38 passed → 39 passed；回归 `workspaceSessionDirectory` 22/22、`SessionService` 51/51（独立复核重跑 3 文件 112 passed）；`out/` 重建 rc=0（00:39:59，含 `preserveAvailableContentState` 且保留并行线 OOM/GetHistory 标记）；独立复核 `verify/independent_verify_report.md` **PASS**（阻断 0；非阻断 F1 backfill 空目录行仍默认 archived、F2 sync 候选仅本仓、F3 存量误归档不追溯、F4 屏幕级渲染不可判定）。
- **实例恢复（受控，按 STARTUP 精确操作）**：停 dev-100（`--stop --json` stopped，23433 释放，dev-100 userData 保留）；起默认 dev-default（`start_dev.py --target chatbox --renderer prebuilt --json`，start_dev 14936 / electron 23284，API 23333 owner 23284，kernel 16464/23336、bridge 24080/8770 复用；user-data-dir=`%APPDATA%\EurekaAgent`）；默认日志无 OOM/crash；blackbox ring 00:42 `tree.totalCount=1809`/`sessionRing=1785`。
- **交接状态**：源码修复 + 测试 + out 重建 + 独立复核 PASS + 默认实例恢复完成；未闭合：屏幕级 UI 复核待人类（看默认实例左侧历史会话恢复、新会话切工程仓往返不再「仅摘要/内核映射丢失」）；dev-100 隔离 userData 内已误归档测试行未回写；backfill 无既有目录行时新会话仍可能默认 archived（F1，待后续）。
- **接续入口**：人类在已启动的默认实例窗口确认历史会话列表与切仓行为；若仍有异常按 `test_reports/incident_20261218_dev100_archived/` 证据续查。
- **task_id**：实现叶 `ses_d7b2310eeffeiHm28Z2VKldtcl`；独立复核叶 `ses_d7b1e9e43ffe3ogYSubpHJyorX`。

## 2026-12-18 01:05 · 隔壁重开 eureka 后复启活测核验（主线程 G2 · 只读检查）

> **G2（主线程已同步本文件）**：实验舱主线重开 dev-default（00:46:37 起；kernel 22596 / bridge 6264 / electron 20336，API 23333；加载 out/ 00:40 产物含本次修复标记）。只读核验：
> - **GetHistory 自激已解决（线上实测）**：00:48–01:03 共 29 次（per-min 最多 5）；子会话 G-B0（`session_1797526558479_md812gria`）≤3 次/分、主会话 ≤2 次/分；00:57:13–01:02:43 `clusterTree.open=true, runningCount=2` 期间不再爆炸（对比事故前 G-B4 55 次/分 / 总 55–75 次/分）。out 命中 `SessionHistoryFetchGate`/`nextAllowedAt`/`bypassCooldownOnce`。
> - **renderer 内存稳定**：复启后 WS 441–495MB（peak 573MB），treeOpen=true 期间无 1.17GB 级跃升；无新 Crashpad dump（最新仍 23:52）；app 日志 0 次 crash/reload/oom；仅 1 次 `Failed to submit AskUserQuestion answers`（00:49:54，主会话 00:51 已继续）。
> - **在飞状态**：主会话 `ses_k2wq…` 已续跑 `run_id rs2919`，`busy/running/suspend_kind=task`（等子任务）；新子会话 G-B0 `ses_b4amlx…`（"G-B0 修复任务 · 诊断+输入通路+H3 loader"）`busy/liveness=active`（01:03 仍在写）；实验仓 `.eureka/documents/20261218_模块0_N14输入通路与T3闪退全修.md` 已写（00:55:32，related_files 含 comfyui_ctl/video/jobs/preflight_env 等），但 01:03 时 `scripts/comfyui_ctl.py` 等源码尚未落盘修改；`comfyui_video.log` 仍是 23:52:29（video 未重跑）。
> - **未闭合/风险**：OOM reload 修复已加载但未真实触发（无 OOM 注入）；实验仓护栏未落地；`D:\pagefile.sys` 仍未生效（PageFileUsage 仅 C: 8192MB）；ComfyUI zimage PID 7888 仍占 private 7.37GB；commit free 9.2GB / RAM free 16.4GB；00:00 后无新 Event 2004/26、无新 App Error。video profile 重跑前须等实验舱护栏落地。

## 2026-12-18 00:41 · 23:52 闪退后续：实验仓诊断 md + Eureka GetHistory 自激/OOM reload 修复（主线程 G2 · 模块0/Cherry main+renderer · 独立复核 PASS；未重启活栈）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指示「实验舱止血→实验仓根目录写诊断 md 留给实验舱主线程」「Eureka 两项批准修复」。已完成：诊断 md 落盘 + Eureka 修复实现/红先证测试/out 重建/三轮独立复核 PASS。**不宣称全局闭合**（Cherry 需重启生效；线上 GetHistory 频次/真实 OOM 注入未活测；实验仓护栏归其主线程）。

- **工程过程**：诊断 md 叶 `ses_d7b2e4315ffeEBIEE4F8IM2956` 写 `D:\视频与音乐产出模块\诊断_20261218_闪退OOM_给实验舱主线程.md`（36,729 B，~200 行；只写该文件、未碰其他文件/进程；含一页结论/时间线/根因链行号/立即止血 P0/P1（video preflight avail_phys≥16GiB & commit_headroom≥24GiB、server 启停互斥+崩溃冷却、D pagefile 实际生效校验、safe 等价重试 fail-fast）/根因修复 P2（避 GGUF legacy、换非 GGUF TE/修 ComfyUI-GGUF clone/pin）/验收/证据索引）。Eureka 修复：group lead `ses_d7b98a9d9ffe9aaEdmIkCGwhT3` + GetHistory 叶 `ses_d7b2c758fffefz46yPsf1KZFB9` + OOM reload 叶 `ses_d7b2c645dffeImloeg1vskcOGz` + 独立复核叶 `ses_d7b24a1ecffeJTzV5mvMVK3QYX`。
- **修复 1（GetHistory 2s 自激）**：根因=ClusterTree 面板两个 2s 轮询 hook（`useClusterTurnToolCount.ts` + `useClusterChildDetail.ts`）直接调 `fetchMessages(topicId,true)` → IPC GetHistory；环 `treeOpen` 23:40–23:46 与 G-B4 200/N14 51/N15 46 次吻合，关面板即停；`FinalReplyReconciler` 为次级潜在放大（非本次已证实主因，复核口径修正）。修复：新增 `services/db/sessionHistoryFetchGate.ts`（按 session 单飞 + 5s 冷却 + 无变化指数退避 5→30s + 变化重置 + 失败不缓存）；两个 hook 改轮询语义 `fetchMessages(topicId,false)` + 自适应退避；`AgentMessageDataSource` 轮询经 gate、权威快照 force 保持新鲜；`finalReplyReconcile` 5s 最小对账+退避+dirty 合并+`bypassCooldownOnce`；新测试 `sessionHistoryFetchGate.test.ts` / `getHistoryPollingRateLimit.test.ts`（红 4 failed→绿后 8/8）。
- **修复 2（OOM 自动 reload 二次崩溃面）**：新增 `src/main/services/rendererCrashRecovery.ts` 纯函数 `decideRendererCrashRecovery`：`oom`→`notify_oom`（不 reload/不 loadURL/不 exit；记录 logger.error+details/exitCode/ISO 时间 + `dialog.showErrorBox` 提示 + 保留失败窗）；非 OOM：>60s 且 10min 滚动 <3 次→reload，否则 exit（频率上限）；`WindowService.ts` 接入。新测试 `rendererCrashRecovery.test.ts` 17/17（红先证旧语义 9 passed/8 failed）。
- **测试/复核/构建**：独立复核 `test_reports/incident_20261217_oom/fix/independent_verify_round3.md` 最终 **PASS（无阻断）**；独立重跑 main 3 文件 26/26 passed、renderer 7 文件 59/59 passed、回修后 25/25；`out/` 重建 rc=0（00:39–00:40，`fix/build_out.log`），main 命中 `decideRendererCrashRecovery`/`oom-auto-reload-suppressed`，renderer 命中 `SessionHistoryFetchGate`/`nextAllowedAt`/`bypassCooldownOnce`；变更档 `.trae/documents/20261218_模块0_GetHistory自激与OOM重载修复.md`；写面 `cherry-write-surface.md` BD 行（src 近改 10 文件匹配）。注：复核窗口有外部并发 stop/rebuild/start 与另一并行 docs（会话列表归档修复），out 最终由复核确认含本轮标记。
- **交接状态**：源码+测试+out 完成，独立复核 PASS；**未重启/未终止任何进程**（内核 16464/桥 24080/dev-100/ComfyUI 未动）→ 修复需**重启 Cherry** 加载新 out 生效；残余（非阻断）：`notifyTurnSettled` inFlight 吞后最坏 30s 补跑、force 与轮询共享单飞窄竞态、hook+gate 叠加最坏相位近 60s、gate 无 LRU、OOM 提示未配置化/无节流、无真实 Electron OOM 注入活测与重启后线上频率实测、main `0x80000003` 精确 CHECK 缺 PDB 不可判定。
- **最终结果**：实验仓诊断 md 36.7KB（见上）；Eureka 变更档+复核 `test_reports/incident_20261217_oom/fix/{get_history_impl_report.md,oom_reload_impl_report.md,independent_verify_round3.md,build_out.log,task_ids.md}`；task_id：诊断叶 `ses_d7b2e4315ffeEBIEE4F8IM2956`、group lead `ses_d7b98a9d9ffe9aaEdmIkCGwhT3`、GetHistory 叶 `ses_d7b2c758fffefz46yPsf1KZFB9`、OOM reload 叶 `ses_d7b2c645dffeImloeg1vskcOGz`、复核 round3 `ses_d7b24a1ecffeJTzV5mvMVK3QYX`。写保护：未改 `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、实验仓除诊断 md 外未改；未重启进程。
- **接续入口**：① 人类择窗重启 Cherry（dev-100/dev-default）加载新 out/ → 观察 GetHistory 不再 2s 自激（可复测看子会话/开集群树窗口频率）；② 实验仓主线程按 `诊断_20261218_闪退OOM_给实验舱主线程.md` 做 P0/P1 止血；③ 残余项后续登记。

## 2026-12-18 00:17 · 23:52 闪退事故现场定位（主线程 G2 · 分析归档 · 波普尔独立复核）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类报告实验工程仓 `D:\视频与音乐产出模块` 在飞 eureka 于 23:52 闪退。主线程只读勘察 + 波普尔独立复核叶 + 工作负载分析叶，结论：**非自身自杀、非未知随机崩溃、非 Eureka 主因 bug**；直接原因为**系统级 commit/虚拟内存耗尽**导致 Electron renderer OOM。证据 = `test_reports/incident_20261217_oom/{verify_report.md,workload_report.md,raw/}`。**不宣称修复闭合**（仅调查归档；Eureka 侧非主因问题与实验仓护栏均未改码，待人类裁决后续）。

- **工程过程**：主线程只读定位（app 日志/Crashpad/Windows Event 2004/ring 内存序列/truth DB/ComfyUI 日志）→ 独立复核叶 `ses_d7b46b347ffebXVKCN81BSURx5`（子叶 H1/H5 `ses_d7b465157ffeZLi5zRP7UENkeh`、H3/H4 `ses_d7b46460fffeCgFYTrNd1ou7mf`、H2 `ses_d7b463afeffe8G0limVRdLzUow`）按 popper-sword 六步对抗性复核 → 工作负载叶 `ses_d7b469efbffelaI1qRAezYcWJ4` 分析实验仓 ComfyUI/资源护栏。
- **现场与根因（三值）**：
  - `[已证实]` 崩溃：23:52:39 renderer Crashpad dump（pid 22044，tid `Compositor`，code `0xe0000008` PartitionAlloc OOM，失败分配 32KiB，可用提交仅 4.15MiB）；23:52:40 app 日志 `Renderer process crashed with: {"reason":"oom","exitCode":-536870904}`；main dump（pid 6536，`CrBrowserMain`，`0x80000003`，`electron.exe+0x2221a12`）随后二次崩溃，`detached_child.out.log` `chatbox prebuilt 已退出（exit=2147483651）`。
  - `[已证实]` 主因：Windows System Event 2004 于 23:52:29（commit 38,081,093,632 / 38,324,260,864 = 99.37%，物理 92.66%），top `python.exe (16324)` 启动 23:51:03 commit **17,986,146,304 B** + `opencode.exe (21720)` 2.41GB + `opencode.exe (7108)` 2.13GB；23:46:06 同类事件（python 23956 = 18.31GB）+ 23:46:05 Event 26「虚拟内存不足」弹窗。两次 python 均指向 `D:\视频与音乐产出模块\engines\comfyui\python_embeded\python.exe`（Application Error 23:46:21 c10.dll / 23:52:44 VCRUNTIME140.dll 0xc0000005）。ComfyUI 日志 `comfyui_video.log` 23:52:29 止于 `Requested to load MiniMaxH3TEModel_` → `Windows fatal exception: access violation`（ComfyUI-GGUF ops.py:58 / detach→unpatch_model→model.to(cpu)）。
  - `[已证实]` 工作负载机制（workload_report）：video profile `CLIPLoaderGGUF` 加载 Qwen3VL-32B 11.77GiB GGUF TE；`GGUFModelPatcher.clone` 将 DynamicVRAM 降为 legacy `ModelPatcher`，12.8GiB 模型 > 12GB 显存 → OOM 回退 → `pin_weight_to_device` mmap 物化拷贝 + `detach/model.to(cpu)` + token_embd fp16 反量化（+1.03GiB）+ 两份 VAE → python ~18GB；且 `D:\pagefile.sys` 配置 32768MB 当前未生效（commit limit ≈35.69GiB）；`scripts/comfyui_ctl.py start` 无内存 preflight/无等待回收/无并发锁，G-B4 在 23:44/23:49/23:50 多次重启 video profile；N15 `safe` 回退与 balanced 复引同一 TE/DiT（等价重试）。
  - `[已证伪]` 自身自杀：23:52:39 前无 stop/kill；`aborted by client` 是 renderer 断开下游（messages.ts / EurekaAgentService abort 路径）；watchdog 23:52:27 tree-active 不 fail-close；f34e 23:52:28 `resource_guard_stop` 是守护自停（不碰 Electron）；start_dev cleanup 在 dev.wait() 之后。`[已证伪]` GPU/随机（窗口内无 nvlddmkm/TDR；23:53:56 zimage 启动、23:55:59 成功执行 48.12s）。`[已证伪]` V8 heap OOM（异常线程 Compositor 非 CrRendererMain，无 V8 fatal 文本）；`[已证伪]` 23:12/C1 回归（本次加载 23:31 自动重建 out/；18GB 属 ComfyUI python）。renderer 内存：23:40:04 WS 峰值 ~1.17GiB（与 23:39 查看 G-B4/N14 + 2s GetHistory 轮询相关，23:49:34 回落），崩溃前 23:52:34 WS=497.3MiB → 非系统耗尽主因。
  - `[当前不可判定]`：main `0x80000003` 精确断言（高置信为 renderer 崩溃处理/reload 路径低内存二次触发；历史 3 个 main dump 同偏移）；ComfyUI AV 是纯 OOM 次生还是 GGUF 自身 bug（未解析 WER mdmp）；GetHistory 2s 自激循环根因。
- **交接状态**：事故现场/因果链已定位并经独立复核（PASS）；OOM 发生于 dev-default（renderer 22044/main 6536 已退，start_dev state failed）；共享内核 16464 / 桥 24080 / dev-100 实例在存；主会话 `ses_k2wq…` 当前 `busy/running/suspend_kind=question`（G-B4/N15/N16 已 terminal completed）。**未闭合/待人类裁决**：① 实验仓 `D:\视频与音乐产出模块`（在飞任务资产）未改：video profile 内存 preflight（建议 commit headroom ≥24GiB/avail_phys ≥16GiB）、避免 GGUF legacy 路径（换非 GGUF TE 或修 ComfyUI-GGUF clone/pin）、修复 D 页面文件生效、server 启停互斥/崩溃后冷却、等价 safe 重试 fail-fast；② Eureka 侧非主因问题（待裁）：`GetHistory` 2s 级自激（已证实 200/51/46 次，根因当前不可判定；建议单飞+退避+间隔）、`WindowService` renderer OOM 后立即 `reload()` 二次崩溃面（建议 OOM/低内存时延后/提示而非立即 reload）；③ opencode.exe ×2 常驻 ~4.5GB 建议错峰/收敛；④ 旧 GPU exit34/其他噪声未纳入。
- **最终结果**：证据与报告 `test_reports/incident_20261217_oom/{verify_report.md,workload_report.md,raw/}`；task_id：复核叶 `ses_d7b46b347ffebXVKCN81BSURx5`（子叶 `ses_d7b465157ffeZLi5zRP7UENkeh` / `ses_d7b46460fffeCgFYTrNd1ou7mf` / `ses_d7b463afeffe8G0limVRdLzUow`）、工作负载叶 `ses_d7b469efbffelaI1qRAezYcWJ4`。写保护：未改任何源码/用户资产/进程（只写证据与 current-note G2）。
- **接续入口**：① 人类裁决是否按 workload_report §六 修实验仓护栏（1/2/3/4/5）与是否授权改 Eureka 侧 GetHistory 循环 / OOM reload 行为；② 若要复现验证需在隔离窗口做（videos profile 当前仍有 OOM 风险，勿直接重跑）；③ 相关报告见上。

## 2026-12-17 深夜 · 左侧会话栏排序二次修复（主线程 G2 · 模块0 Cherry main+renderer · 源码修复 + 两轮独立复核收口；未重启活栈、GUI 活测未做）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类反馈「之前修过左侧会话栏顺序（拖动后弹回出生顺序、活跃会话不自动顶到最前），找上次记录观察现状做二次修复」。上次修复 = `.trae/documents/20261210_模块0_会话列表排序持久化修复.md`；后续 `.trae/documents/20261214_模块0_会话级工程仓与切换替换.md` + `.trae/documents/20261217_模块0_会话侧栏按工程仓过滤.md` 把工程仓改为会话级/侧栏按活动会话仓过滤，上次修复失效。变更档 = `.trae/documents/20261217_模块0_会话列表排序二次修复.md`。**不宣称全局闭合**：未重启 Cherry、GUI 活测待人类。

- **工程过程**：主线程只读勘察（代码 + 运行库只读）→ 实现叶 `ses_d7b8dc001ffeNx9Vql3iOg0yFH`（BC 写面行逐文件登记先行）→ 独立复核叶 `ses_d7b7de8e7ffemS7HT7UMse6JGL` 两轮（发现 4 项重要边界 → 同叶续接修复 → 复验无阻断/无重要）。根因：① `SessionService.reorderSessions` 用 `resolveAgentWorkspaceKey(agentId)`=agent 默认根（`D:\eureka_agent`）写目录，而侧栏读活动会话仓目录（用户现场 `D:\视频与音乐产出模块`：读库 `root_sessions.sort_order` 21 行全 0 vs 本地 `agents.db` 同行 0..11+ = 写错目录）；② 渲染层未传当前 workspaceKey、API/handler 无 `workspace_key`；③ GUI 交互式发送不触发 `AgentSession_Changed`，活跃上浮只挂事件路径永不触发。
- **修复（逐文件）**：`SessionService.ts` 新增 `resolveReorderWorkspaceKey`（显式 `workspaceKey` 归一 → orderedIds 本地会话有效归属派生 → agent 默认回退；显式与本地归属完全不一致 warn+回退派生）；`handlers/sessions.ts` 透传可选 `workspace_key`；`api/agent.ts` 可选第三参；`useSessions.ts` 透传当前 `workspaceKey`、抽出 `persistReorder`、`promoteSessionToTop(sessionId,{allowMissing?})`（active 缺失页 `[sessionId,...ids]` + 重拉；事件路径严格 `index>0` 防跨仓写）、导出 promote；`Sessions.tsx` 订阅 `useRunIntent` + `runIntentStartedAt` 边沿触发（同 run 一次，拖动/失败回滚不覆盖不循环）。测试：main `SessionService.sessionDirectory.test.ts` R1–R5 / `sessions.test.ts` handler 透传；renderer 新增 `useSessions.reorderWorkspace.test.tsx`、`Sessions.runIntentPromote.test.tsx`。
- **交接状态**：源码修复 + 两轮独立复核（复验无阻断/无重要问题）完成；未闭合/残余：① 真实 GUI 活测（人类重启 Cherry 后验证拖动持久化、运行中拖动不被覆盖、21st 会话上浮）；② 真实用户目录 `sort_order` 仍全 0，需下次拖动/活跃触发后写入；②′ prebuilt `cherry-studio-v1.9/out` 构建于 23:12，早于最终渲染层改动 23:15——活测前需重建 `out/` 或从源码跑 dev 并重启 Cherry；③ 事件路径 `index===-1` 保守忽略（防跨仓）；active 缺失路径 PUT 失败不自动重试（保守防循环）；④ 既有 `Sessions.test.tsx` browser `formatAgentServerError` import 错误未处理（与本轮无关）；未跑全量 typecheck。
- **最终结果（可独立复核）**：变更档 `.trae/documents/20261217_模块0_会话列表排序二次修复.md`（含两轮复核追加）；写面 `.trae/specs/s5-finalization/cherry-write-surface.md` BC 行；测试：独立复核重跑 main `SessionService.sessionDirectory.test.ts` 36 passed / renderer 新增 2 文件 14 passed / handler 21 passed / 回归子集 EXIT_CODE=0（详见变更档）。task_id：实现叶 `ses_d7b8dc001ffeNx9Vql3iOg0yFH`｜独立复核叶 `ses_d7b7de8e7ffemS7HT7UMse6JGL`。
- **接续入口**：① 人类重启 Cherry 后做 GUI 活测（拖动后重拉/重启顺序稳定、运行中拖动不被覆盖、真实发送活跃上浮、21st 会话上浮）；② 如有异常，取对应 workspace `.eureka/sessions.index.db` `root_sessions.sort_order` 与本地 `agents.db` 对齐对账；③ 变更档/复核记录见上。

## 2026-12-17 晚 · 重启后主线会话假委派/运行态异常精准修复（主线程 G2 · 模块i/模块0/Cherry main+renderer · 源码修复 + 独立复核 PASS + 受控重启 + 重启后只读验证；屏幕级活测待人类）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类反馈 22:15 重启后，生产任务仓 `D:\视频剪辑模块` 主线会话（kernel `ses_k2wqv4ykh6vmzbqhfwrs57py` / Cherry `session_1797491930006_22ecwt7mt`）GUI 持续弹出「未知子会话正在委派/正在执行子任务」、停止按钮、主会话样貌与首条指令异常。三线调查 + 两轮独立复核 + 人类裁决「改 Cherry C1」+ 授权受控重启验证。变更档 = `.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md`；证据 = `test_reports/incident_20261217_restart_delegation/`。**不宣称全局闭合**：屏幕级 UI 确认（G-B4 卡片「已中断·可续」/停止按钮/首条指令呈现）待人类点开主线会话复核；残余见下。

- **工程过程**：
  1. 主线程只读勘察定位现场（生产仓 `D:\视频剪辑模块`，主会话 terminal/interrupted seq2627，重启后 bridge `tail=1` 全历史重放；F19 R4a restore 7 子；app/bridge/blackbox/kernel 日志与状态冻结）。
  2. group lead `ses_d7b98a9d9ffe9aaEdmIkCGwhT3` + 三线叶（renderer `ses_d7b98279fffeCC0ngW9Eaheylm` / main `ses_d7b981cfcffenJDvF3mlpxXOq0` / bridge-kernel `ses_d7b9810a2ffeztY1ZDMUMTDSi9`）+ 独立复核叶 `ses_d7b8ab210ffekjNADB5hzX26he`。
  3. 根因：**主因 P0** 内核 tail=1 冷启动时 `event_tail_cursors_snapshot()` 仅枚举内存 `_meta`（shard 冷启为空）→ 空快照 → `default_after=-1` → 20 个历史会话从 seq0 全量重放（59682 帧）；桥 task 合成器对重放的 18 个 `session.created` 合成 `subagent-start`，下游按 live 处理。**放大**：桥未过滤 tail 历史帧；restore 每次订阅重发 7×7 且协调器 `attach` 在 stopping/running 无订阅时非法 `beginRun`；renderer restored 消费清除 replay 标记；`GetHistory persistedCount=2` 为 1 user + 62 assistant step 合并（机制正常，非 DB 写回；首条 user 完整）。已排除：会话侧栏按仓过滤改动未造成映射写回覆盖（agents.db 只读复核完整）。
  4. 首轮修复（K1 内核 durable readmodel tail 快照 + fail-closed；B1 桥 `tail_fresh` 丢弃早于建连>5s 历史帧且先判丢弃再 `_accept_raw`；M1 协调器 attach busy typed 错误；M2 backfill `skippedRoot`；R1 renderer 保留 `eurekaRestored` + hooks 跳过 replay 块重激活）。
  5. 人类 2026-12-17 裁决：**改 Cherry C1**（`interrupted(resumable=true)` 不再冒充 running/等待自动续跑；呈现「已中断·可续」非运行态；内核 W2 冻结语义不变）。第二轮修复：Cherry main `interruptedSettlement` 三态非 running + `ChildSessionCoordinator.settleInterrupted`；renderer restored interrupted 三态非运行落点 + 问题5 restored running 无 fact 无 fresh-run 不重开 WRITING；桥移除 24h 豁免/可注入时钟；内核 readmodel catch_up 失败/空投影 fail-closed；tail_fresh+prelude 组合清理；更新 `canonicalAxes.test.ts` 期望（新 `EurekaAgentService.c1InterruptedRuling.test.ts` 红 7 failed→绿）。第二独立复核 `verify/independent_verify_round2.md` 首轮 FAIL（F1/F2/F3）→ 回修 → **PASS**。
  6. 人类授权受控重启（在飞已全停）：`start_dev.py --stop` 精确停 15600/21048；`u0_kernel_standalone --restart` 旧 guard 17092/kernel 20648 → 新 guard **16784**/kernel **23748**；重启 dev（prebuilt）→ dev node 5916/electron 19752（API 23333）；bridge guard 25944 → bridge **26268**（8770）；未按名全局杀。
  7. 主线程复验：kernel 23748 `/healthz` ok、`events_appended_since_start=0`、`stale_busy_healed_total=0`；bridge 26268 channel=up stale=false；新 ring `eventTail.aggregatedCount=0/droppedCount=0/transitions=0`（对比事故 59682/101/20）；delegation 19 子全 idle；主会话/G-B4 kernel state 均 terminal/interrupted/terminal_resumable=true；`/message` 63 条一致、首条 user 完整；backfill `listed=401 skippedRoot=400 skippedNoParent=1`。
- **交接状态**：主因与放大因素源码修复 + 两轮独立复核 PASS + 受控重启 + 重启后只读验证无回放均已完成；**未闭合/残余**：① 屏幕级 UI 复核（新应用落 Home，`activeSessionId=null`；需人类点开主线会话确认 G-B4 卡片「已中断·可续」/无停止按钮常驻/首条指令呈现正常）；② R3 停止按钮历史快照 `processing`/runIntent 锁死未强改（证据缺口，留残余）；③ `AgentChat.tsx:877`/`delegationAbort.ts:176` 单参 `mapMadokaStatus` 仍把 interrupted 映 cancelled（非运行，文案非「可续」；未在写面）；④ 桥 `/state` 仍 ~6s 轮询触发 `after_seq=2626/318` 单帧回放（既有性能噪声，非事故级）；⑤ 复核边界问题（部分问题4/5 边界、MDLT 设备级活测未跑）。**闪退调查**（次优先）：`test_reports/incident_20261217_crash/findings.md` —— 22:07–22:16 为 Windows Update 重启（Event 1074/TrustedInstaller），非崩溃；12-17 未找到可信 Electron/Cherry 崩溃闪退现场（最近 dump 12-16 20:02:31 renderer crash，非本次；GPU exit 34 与 nvlddmkm 相关自行恢复）。
- **最终结果（可独立复核）**：变更档 + `test_reports/incident_20261217_restart_delegation/{A_renderer_findings.md,B_main_findings.md,C_bridge_kernel_findings.md,verify/independent_verify_report.md,verify/independent_verify_round2.md,round2_restart_evidence.md,CLOSEOUT.md,task_id_ledger.md}`；task_id：group lead `ses_d7b98a9d9ffe9aaEdmIkCGwhT3`、首轮三线 `ses_d7b98279fffeCC0ngW9Eaheylm`/`ses_d7b981cfcffenJDvF3mlpxXOq0`/`ses_d7b9810a2ffeztY1ZDMUMTDSi9`、独立复核 `ses_d7b8ab210ffekjNADB5hzX26he`、轮2 C1-main `ses_d7b7e4cadffeVFDi0k3q2dmy4j`/C1-renderer `ses_d7b7e3e0affeW8vfsZC56LfSwj`/bridge-kernel `ses_d7b7e3450ffeGK2LU4JOUPhMVx`/复核round2 `ses_d7b78aecfffe7MHujnJOVTEsYu`、闪退调查叶 `ses_d7b7f6949ffelV1z1plRktiVQ1`。写保护：未改 `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、用户 `D:\视频剪辑模块` 资产/agents.db 写面。
- **接续入口**：① 人类点开主线会话做屏幕级复核（确认无「未知子会话正在委派」刷屏、无停止按钮常驻、G-B4 卡片「已中断·可续」、首条指令显示正常）；② 残余项按当前优先级后续处理（R3、单参 mapMadokaStatus 文案、桥 /state 轮询优化、MDLT 设备级活测）；③ 变更档与证据见上。

## 2026-12-17 · 内核 HTTP Connection: close 大响应截断修复（N-1）与有界写加固（主线程 G2 · 模块i · 源码修复 + 红先证绿 + 回归完成；未重启共享核，生效待人类裁决）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：波普尔之剑追加调查确认确定性缺陷 N-1（`http_api.py::_write_body_bounded` 把 `self.close_connection` 协议标志误当断连探针 → `Connection: close`/HTTP/1.0 + >64KiB 响应 body 0 字节；f34 guard urllib 翻页 `invalid prokaryon page` 的直接来源）。变更档 = `.trae/documents/20261217_模块i_内核HTTP连接关闭大响应截断修复.md`；证据 = `test_reports/popper_20261217/{http_bug.md,stability_stats.md,known_defects.md,verify.md}`。**不宣称全局闭合**（共享核未重启，live 仍跑旧码；重启会打断在飞支线 N5 下载，先请示人类）。

- **工程过程**：波普尔之剑三叶并行调查（HTTP bug 确认 / 统计判别 / 已知缺陷盘点）+ 独立复核叶确认（C1/C2/C3 均确认）→ 实施叶 `ses_d7bf87e4dffeoeHyVLN0L6gEgt`：先写变更档 → 在 `test_http_bounded_write.py` 添加 R3（`Connection: close`）/R4（HTTP/1.0）/keep-alive 对照 → RED（2 failed, 3 passed：`body=b''`，`assert 0 == 2097197`）→ 修 `http_api.py`（删除 `_write_body_bounded` 的 `if self.close_connection: raise`；`_handle_mcp_artifact` 200 分支接入写超时 + `_write_body_bounded`）→ GREEN（5 passed）→ 回归 8 文件全绿（主线程复跑 `test_http_bounded_write.py`+`test_mcp_api.py`+`test_http_keepalive_timeout.py` = 13 passed）。
- **交接状态**：源码修复 + 红先证绿 + 回归完成；未闭合：① 共享核（23336）未重启 → 修复未在 live 生效（f34 guard 仍因 >64KiB close 截断 `invalid prokaryon page`）；② 重启共享核会影响在飞支线（root `ses_k2wq…` / mid `ses_q5amfy…` 等 task、N5 `ses_aswe4z…` 正在跑 `fetch_models.py` 下载）→ 已请示人类，未擅自动手（人类裁决 2026-12-17：先只做只读收尾，重启等人类通知；只读快照 20:56：N5/mid 已 `terminal completed`（20:43:37/20:47:22）、root 20:50:20 新派 G-B2 中层仍在飞、kernel `build.stale=true` 为源码新于加载的观测标志无自动重启）；③ `_write_body_bounded` 引入 commit 不可考（仓库 0 commit）；④ 同族残余：内核偶发 10–20s 慢（13 K episode，1.45% 窗口；与 cold/DB 锁高相关，代码级根因未定）、`f34_to_kernel=abnormal` 成因未查、健康闸门 502→终止丢失无恢复重试（N-3）、`/healthz` 仍同步调 `port.counters()`（20261120 根因未修）。
- **最终结果（可独立复核）**：
  - `modules/模块i_EurekaProkaryon/session/http_api.py:1403-1423`：`_write_body_bounded` 删除 `close_connection` 预判（保留 64KiB 分块 + 写超时/写异常收口），docstring 记录协议标志语义；`:2297-2324`：`_handle_mcp_artifact` 200 分支写前设 `_write_timeout_s()`、改用 `_write_body_bounded(raw)`、成功补回空闲超时重置。
  - `modules/模块i_EurekaProkaryon/session/test_http_bounded_write.py`：+R3 `test_close_connection_large_response_complete` / R4 `test_http10_default_close_large_response_complete` / keep-alive 对照（真 socket，2MB 载荷，断言 Content-Length 与 JSON 内容）。
  - RED/GREEN 原始输出：`C:\Users\jopsa\AppData\Local\Temp\opencode\popper_impl\{red,green}.txt`；回归数字见变更档。
  - 写保护：`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`（本次主线程 G2 除外）、`cherry-studio-v1.9/**` 未改；未重启/终止任何进程；live 内核未收到任何写请求。
  - task_id 台账：叶 A `ses_d7c2b7ed2ffeAgCaV6oR1FW3cb`（HTTP bug）｜叶 B `ses_d7c2b4f8effed46XIJvmgOrAAd`（统计判别）｜叶 C `ses_d7c2b2f88ffe1SJVA07A16LTAB`（已知缺陷）｜独立复核 `ses_d7c1322f7ffeIpdVKv3PZqSlqS`｜实施叶 `ses_d7bf87e4dffeoeHyVLN0L6gEgt`。
- **接续入口**：① 人类裁决共享核重启窗口（重启即生效，f34 guard 翻页恢复）→ 重启后只读复核 `GET /session?limit=200` + `urllib` 客户端读到完整 body 与 guard `invalid prokaryon page` 消失；② 其余低风险/决策项：`/healthz` 纯内存化、健康闸门策略、终止链恢复后重试（N-3）待裁决；③ 变更档 / 证据路径见上。

## 2026-12-17 · TUI 工程仓过滤 + GUI 初始工程仓传递（主线程 G2 · 模块16 / 模块i / 模块0桥 / Cherry main+renderer · program-level 实现完成 + 独立复核 PASS，未重启共享面、未做 GUI/TUI 活测）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「修。tui我觉得语义应该是，gui启动的，一开始就是取对应gui的当前的；但也要允许tui本身自己改工程仓路径，并不绑死，然后切换后也同语义过滤」。变更档 = `.trae/documents/20261217_模块16_TUI工程仓过滤与GUI初始仓传递.md`；cherry 写面 = `.trae/specs/s5-finalization/cherry-write-surface.md` BK 行（先登记后改）。**不宣称全局闭合**（未重启共享核/桥/他路实例、未做真实 GUI/TUI 活测；dev 重启加载新源码，prebuilt/packaged 需重建 out）。

- **工程过程**：主线程只读勘察（TUI 列表走桥 `/api/session`→核 `/session` 无 workspace 过滤、TUI 解析丢 workspace、create 不带 location、GUI 拉起无当前仓传递；核已支持 metadata.workspace_root/location.directory）→ 中层 group lead `ses_d8007dbcfffe67xhyrVvCtczxA` 冻结组级契约 + 写变更档 + BK 写面 → 三叶并行：叶 K 核+桥 `ses_d8002a894ffeVd4hIF6uzi1I6x`、叶 T TUI Rust `ses_d80026a54ffeEXcnvhEcH2cFuS`、叶 C Cherry 拉起传递 `ses_d80022b3bffeP0jZM679P6QuKs` → 独立复核叶 `ses_d7ff3030effe9f4NvEKzftg7YY` 首轮判阻断（核过滤仅读 `_meta` 漏 durable；TUI `/switch` 可跨仓 + 集群树未过滤；切仓/在途新建竞态）→ group lead 续接修复（readmodel 全量枚举+durable 事件取有效仓+先过滤后分页；TUI switch/集群树按仓过滤；set_workspace bump epoch+清 send+创建时 workspace 绑定；归一化对齐；LaunchTuiButton pending 语义）→ 复核复验 PASS（阻断 1/2/3 + A/B/C 闭合）→ 叶 T 重建 release 二进制（`target/release/eureka-tui.exe` 02:43:56 / 2,888,192B）。
- **交接状态**：program-level 实现完成 + 独立复核 PASS；未闭合：① 共享核（23336）/共享桥（8770）仍运行旧进程代码 → 真实链路生效需择窗重启共享面（按 §4.15 协同/人类窗口）；② Cherry dev 重启加载新 main/preload/renderer 源码（当前 `out/main/index.js` 01:43 早于源码 01:57，prebuilt/packaged 须重建 out）；③ 未做真实 GUI/TUI 活测（GUI 拉起 TUI 初始仓=当前活动会话仓；TUI `/workspace <path>` 切仓后列表/水合/集群树/@补全/新建会话跟随；独立启动取 cwd）。
- **最终结果（可独立复核）**：
  - 核（Prokaryon）：`GET /session` 可选 `workspace_root`（先过滤后分页；有效仓 = metadata.workspace_root → repo_root → 默认 `_repo_root(config)`；readmodel 全量枚举 ∪ `_meta` 补集，durable-only 行从 session.created 取有效仓；行 add-only `workspace_root`；归一化 win 大小写/斜杠/尾分隔符/盘符，保留 POSIX 根 `/`）；`http_api.py` 兼容旧三参 fake service；`list_sessions_start`/`no_reclaim` 兼容。
  - 桥（U0）：`GET /api/session` 可选 `workspace_root` 透传核；`_session_list_row` add-only 投影 `workspace_root`（缺省不伪造、无参行为不变）。
  - TUI（模块16）：`src/workspace.rs` 归一化/初始仓（env `EUREKA_TUI_WORKSPACE_ROOT` 优先→cwd）；`/workspace [path]` 命令（无参显示/绝对存在目录切换/非法保留原值）；列表/启动水合/本地 SSE 合并/集群树按当前仓严格过滤；`/switch` 跨仓 id 明确报错提示 `/workspace`；状态栏 cwd 与 `@` 补全根跟随；新建会话 body 带 `location.directory` 且创建时 workspace 绑定（切仓递增 epoch 丢弃在途结果）。
  - Cherry：`eureka-tui:spawn` 可选 `{workspaceRoot}`；`LaunchTuiButton` 经 `resolveWorkspaceListGating` 取当前活动会话仓根（加载中不传/不回退 agent 默认）；main 消毒后非空才注入 env（`EUREKA_TUI_WORKSPACE_ROOT` 入消毒清单）。
  - 测试：核 pytest 新测 18 + 相关回归 74 passed；桥 17 passed；`cargo test` 594 passed（1 ignored）；Cherry main 4 文件 23 passed（1 skipped）、renderer 2 文件 14 passed、renderer-browser f702 7 passed；均 EXIT_CODE=0。release 二进制重建 2026-12-17 02:43:56（2,888,192B）。
  - 写保护：`public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`（主线程 G2 除外）未改；未重启/终止任何进程；cherry BK 行逐文件列名。
  - task_id 台账：group lead `ses_d8007dbcfffe67xhyrVvCtczxA`｜叶 K `ses_d8002a894ffeVd4hIF6uzi1I6x`｜叶 T `ses_d80026a54ffeEXcnvhEcH2cFuS`｜叶 C `ses_d80022b3bffeP0jZM679P6QuKs`｜独立复核 `ses_d7ff3030effe9f4NvEKzftg7YY`。
  - 证据：变更档 `.trae/documents/20261217_模块16_TUI工程仓过滤与GUI初始仓传递.md`（含组级契约/各轮修法/测试命令/构建记录/遗留）。
- **接续入口 / 人类活测**：① 择窗重启共享核/桥 + Cherry dev（加载新源码/新 release TUI 二进制；prebuilt 需重建 out）；② 验证：GUI 当前在某仓（如 D:\视频剪辑模块）点「新建 TUI」→ TUI 状态栏/`/sessions` 只显示该仓会话；TUI 内 `/workspace D:\eureka_agent` → 列表切到该仓会话、`/new` 后新建会话归属该仓；TUI 内 `/workspace` 无参显示当前仓；独立启动 eureka-tui 初始取 cwd；③ 剩余非阻断遗留：durable 事件读取异常降级默认根（极端故障可能误归属）、过滤查询 O(N) 读放大/2000 页上限、切仓不重置当前活动会话（保留旧仓会话绑定）、TUI 快速切仓旧 FileIndex 扫描不取消、Cherry 冷启动 persisted-active-session 未传给 TUI。

## 2026-12-17 · 左侧会话栏按当前工程仓严格过滤（主线程 G2 · Cherry main/renderer · program-level 修复完成 + 独立复核 PASS，未重启活栈、GUI 活测未做）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「现在的左侧会话栏我觉得有点问题。按人类朴素的直观理解，应该是当我切换工程仓之后，只显示这个对应工程仓的会话才对，而不是一股脑的所有会话都展现出来并且一点到对应会话工程仓还跟着变。检查现在的实现，然后达到这个朴素效果」。变更档 = `.trae/documents/20261217_模块0_会话侧栏按工程仓过滤.md`。**不宣称全局闭合**（未重启运行中 Cherry、未做 GUI 活测；dev 源码重启生效，prebuilt/packaged 需重建 `out/`）。

- **工程过程**：主线程只读勘察（live `agents.db` + API 23333 实证：`workspaceKey=D:\视频剪辑模块` 返回 total 1186 全为 `D:\eureka_agent` 会话；根因 = 1186 条 12-02..12-10 旧 kernel-mirror 根行 `workspace_key=NULL` + `listSessionsFromLocalDb` 谓词 `OR workspace_key IS NULL` + `backfillWorkspaceDirectoryOnce` 对 NULL 根镜像放宽，导致 `D:\视频剪辑模块\.eureka\sessions.index.db` 被灌 1186 错仓行）→ 实施叶 `ses_d80684d8bffe8BgLDX4acH59oe` 四轮（main 严格过滤/data_0010/目录自愈 → renderer R-1~R-4 → 复核缺口 #1~#7 → N1/N2）→ 独立复核叶 `ses_d804ef1d6ffet6p1lL1FgS1eIN` 四轮（首轮有非阻断建议、末轮 PASS：N1/N2 闭合，可关闭并进入人类活测）。
- **交接状态**：program-level 修复完成 + 独立复核 PASS；未闭合：① 未重启运行中 Cherry/栈（当前进程仍旧源码；`out/` 为 2026-12-16 旧构建，dev 重启即用源码生效，prebuilt/打包运行须重建 out/）；② 下次启动 `data_0010` 回填 1619 条 NULL workspace_key 行、首轮列表 heal 收敛 `D:\视频剪辑模块\.eureka\sessions.index.db` 1186 错仓行；③ 未做 GUI 真机活测（切仓只显示当前仓、点击同仓会话工程仓不变、冷启动回上次仓）。
- **最终结果（可独立复核）**：
  - main：`SessionService.ts` 本地回退严格 `workspace_key = key`（去 OR NULL）；backfill 归属明确（`effectiveWorkspaceKeyOfRow === workspaceKey` 才 upsert）；新增 `healWrongWorkspaceDirectoryRowsOnce`（每 workspace 一次，本地存在且有效 key≠当前 → tombstone；无本地行远端行保留；失败/空/false 从 per-workspace Set 移除可重试）；`registerChildSession` 补写 workspace_key；`SessionMessageService.ensureSessionRowForAbortPersistence` 补写 workspace_key；`DataMigrationService.ts` 新增 `version:10010 / data_0010_backfill_sessions_workspace_key`（全量 NULL 回填、幂等不覆盖已有、毒化保持 NULL、失败上抛不记账可重试）；`workspaceSessionDirectory.ts` 无需改（复用 `listAllLiveRootSessions`/`tombstoneRootSessions`）。
  - renderer：新增 `sessionsListCache.ts`（4 元素 infinite key 构造/序列化/同源归一化比较）；`useSessions`/`useUpdateSession` key 对齐并处理搬仓旧/新缓存；`agentWorkspace.resolveWorkspaceListGating`（已选 active 未就绪 / persisted 恢复挂起 / 显式空根 / 无根均 `listReady=false`，阻断无 workspaceKey 全仓请求）；`Sessions`/`useCreateDefaultSession` 接同一 gating（错误态仅 404 清理、瞬时错误保留、自动选首项加 `!sessionError && !gating.pending`、创建被 gate 时 toast）；`useAgentSessionInitializer` 持久化 id 直查 `getSession`、仅 404/none 清理、瞬时错误有界重试（3×1s、耗尽保守挂起）；`lastActiveSession.isSessionNotFoundError` 共享纯函数。
  - 测试（经 `run_pnpm.py`，cwd=`cherry-studio-v1.9`）：main 相关 5 文件 67 passed + 回归 7 文件 105 passed；renderer 4 文件 35 passed + 回归 9 文件 45 passed；renderer-browser `useSessions.r17d5` 6 passed；均 EXIT_CODE=0。改动文件 tsgo 零新增错误（既有基线错误保留）。
  - 写保护：`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、运行中用户 `agents.db` 与 `D:\视频剪辑模块\.eureka\sessions.index.db` 未改；未重启/终止任何进程；cherry 写面已在 `.trae/specs/s5-finalization/cherry-write-surface.md` BA 行逐文件登记（四轮先登记后改码）。
  - task_id 台账：实施叶 `ses_d80684d8bffe8BgLDX4acH59oe`（含 4 轮续接）｜只读诊断叶 `ses_d806816cbffeN4kqVErTgrHe4O`｜独立复核叶 `ses_d804ef1d6ffet6p1lL1FgS1eIN`（含 4 轮续接）。
  - 证据：变更档 `.trae/documents/20261217_模块0_会话侧栏按工程仓过滤.md`（含各轮修法/测试命令/推翻旧语义记录/遗留）。
- **接续入口 / 人类活测**：① 重启 Cherry/栈（dev 模式重启即加载源码；如有 prebuilt/打包产物须重建 `out/`），首次启动会跑 `data_0010` 回填 NULL 行；② 验证：切到 `D:\视频剪辑模块` → 左栏只显示该仓会话（不再出现 `D:\eureka_agent` 历史会话；错仓目录行首轮列表自愈 tombstone）；点同仓任意会话顶部工程仓不再跳；冷启动回到上次活动会话所在仓；③ 剩余非阻断遗留：initializer 重试耗尽后保持 persisted 挂起（需重载/切 agent）、自动选首项尚未排除 archived 行（极端陈旧目录数据形态）、全量 typecheck / 其余 renderer-browser 未跑。

## 2026-12-16 · Eureka 内核自定义请求头透传（主线程 G2 · 模块0/模块i/Cherry main · program-level 实现完成 + 独立复核复验 PASS_WITH_CAVEATS，待人类重启活栈重试）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「使得自定义头对Eureka内核侧对自定义请求头也生效。这也算是一个较为关键的能力」。把 Cherry GUI「自定义请求头」（`provider.extra_headers`）端到端透传到 Prokaryon 内核请求。变更档 = `.trae/documents/20261216_模块0_Eureka内核自定义请求头透传.md`。**不宣称全局闭合**（未重启活栈、GUI 真机编辑自定义头→Eureka 会话未活测）。

- **工程过程**：主线程勘察冻结组级契约（`providers.<name>.headers?: Record<string,string>`；正则/RFC token/CR-LF/NUL 校验；保留头 `authorization/proxy-authorization/host/content-length/content-type/transfer-encoding/connection/upgrade/te/trailer` 大小写不敏感双端过滤；请求头优先级 基础头→opencode 自动 session→自定义 headers）→ 中层 group lead `ses_d821d730bffeHQIvrwcqjLrmmL` 先写变更档、并行派两叶（叶 A Cherry main 契约同步 `ses_d821be8d1ffevXF3ohjUtmpqHg` / 叶 B Prokaryon 内核+catalog+真实链路 `ses_d821b71a8ffelhGwJuSB0OnAqv`）→ 独立复核叶 `ses_d8213dc7cffeRmz76i0Hn2kX4W` 首轮 **FAIL**（阻断：Python `re.match("^...+$")` 会接受尾随换行 `"X-Bad\n"` 致 `Invalid header name`；另文档最小命令计数 GAP）→ group lead 续接修复（`fullmatch` + 2 新增测试 + 文档回修）→ 独立复核复验 **PASS_WITH_CAVEATS**（边角 21 passed、原 6 失败断言全转 PASS、Python 10 文件 `140 passed, 6 subtests passed`、Cherry main `51 passed`）→ 主线程回修文档 2 文件计数 `45→47` 并 G2。
- **交接状态**：program-level 实现完成 + 独立复核复验 PASS_WITH_CAVEATS；未闭合：① 未重启活栈（新 `out/main/index.js` 16:09:27 与 Python 源码下次重启生效）；② 未做 Cherry GUI 编辑自定义头→Eureka 会话真实活测；③ 既有残差（legacy opencode 后端未覆盖、`u0_provider_catalog` 非生产主链、`getAvailableProviders` 10s 缓存窗口、自定义头值明文落盘本地 provider_contract 提示）。
- **最终结果（可独立复核）**：
  - Cherry main `src/main/services/agents/services/prokaryonProviderContract.ts`：`ProkaryonProviderEntry.headers?`、`ProkaryonProviderInput.extra_headers?`、`normalizeCustomHeaders`（RFC token 名/string→string/去 CR-LF-NUL/保留头大小写不敏感过滤）；`buildProkaryonProviderEntry` 仅非空写 headers；`mergeProviderIntoContract` 无 headers 时 `delete nextEntry.headers`（清空 GUI 自定义头不残留）；测试 +5 项（含 `'X-Bad\n'` 断言）→ `51 passed`。
  - Prokaryon：`session/model_runner.py` `sanitize_custom_headers` / `_parse_contract_custom_headers` / `ModelRunner.__init__(headers=...)` / `from_provider_contract` / `_build_request`（大小写不敏感合并；`Authorization`/`Content-Type` 等保留头永不覆盖；自定义可覆盖 `User-Agent`/`x-opencode-session`；`status()` 不输出 headers）；`session/provider_runner_pool.py` `_ProviderSpec.headers`/严格类型校验/`_runner_for` 透传；`session/test_model_runner_custom_headers.py` 新增；`modules/模块0_核适配层/u0_provider_catalog.py` `_provider_headers`（headers/extra_headers 别名、同规则、非法类型 typed error、空省略）；`test_u0_provider_catalog.py` 追加；Python 10 文件 `140 passed, 6 subtests passed`；边角复验 `21 passed`（含 trailing-LF 丢弃、fake server 请求头实际到达、保留头不覆盖、status 不泄漏）。
  - **真实连通**：临时 contract（`x-opencode-session: eureka-custom-<uuid>` + `x-eureka-probe`）经 `ProviderRunnerPool` 真实调用 `https://opencode.ai/zen/go/v1` `deepseek-v4.1-flash` → HTTP 200 text `OK`（latency ~3.2–5.1s）；缺 session 反事实 400 `MissingSessionID`；密钥扫描（verify 145 + verify_recheck 60 + fix_trailing_lf 39 + leaf_a 44 + leaf_b 80 + group_lead_verify 38 文件）`secret_hits=0`。
  - `out/` 重建：`cherry-studio-v1.9/out/main/index.js` 16:09:27（15.60s），`out_grep_evidence.txt` 命中 `normalizeCustomHeaders`/`RESERVED_HEADER_NAMES`/`delete nextEntry.headers`。
  - 写保护：`public/**`、`.eureka/**`（本任务）、`.trae/rules/**`、根 `AGENTS.md`、生产 `provider_contract.json`、`current-note.md`（本次主线程 G2 除外）、Cherry 持久化 provider 存储、`opencode/**`、`node_modules/**` 未改；未重启/终止任何现有进程。
  - task_id 台账：group lead `ses_d821d730bffeHQIvrwcqjLrmmL`｜叶 A `ses_d821be8d1ffevXF3ohjUtmpqHg`｜叶 B `ses_d821b71a8ffelhGwJuSB0OnAqv`｜独立复核 `ses_d8213dc7cffeRmz76i0Hn2kX4W`。
  - 证据：`test_reports/provider_headers_20261216/{leaf_a,leaf_b,group_lead_verify,verify,verify_recheck,fix_trailing_lf}/`。
- **接续入口 / 人类活测**：① 重启 Cherry（加载 16:09 新 `out/main/index.js`）并重启栈/内核（加载新 Python 代码）；② Cherry 模型服务里给目标 provider 填「自定义请求头」JSON（如 `{"x-api-key":"..."}` 或其它非保留头；保留头会被丢弃）；③ 在 Eureka 会话发消息 → 该 provider 的下一次 invoke 会同步 `provider_contract.json` 的 `headers`，内核请求应携带该头（可用抓包/本地网关验证）；④ 清空自定义头后再发消息，契约旧 `headers` 会删除；⑤ 复核入口见变更档最小复算命令与 `test_reports/provider_headers_20261216/verify_recheck/verification_report_recheck.md`。

## 2026-12-15 晚 · anyaforger-full-wiring：模块17 全面接线 + 旧防呆/状态机统一（主线程 G2 · 程序级完成，独立条件 PASS；未宣称全局闭合）

> **G2（主线程同步：status_now 前置段 + 本节）**：人类 2026-12-15 三项裁决（四轴为 canonical；授权 s0601 + cherry 逐文件列入；f34e 统一不杀/退役旧 terminate）+ 批准四锚 v3 [V] + 直接授权 Geass 落盘契约。**不宣称全局闭合**：通道 B 隔离活测 `BLOCKED(资源门/环境)`、人类 GUI/真实栈活测 V6 未执行、若干 SOFT 残余。四锚已由 Homura 固定（freeze-anyaforger-full-wiring-20261215T194101，`.eureka/.anchors/specs/anyaforger-full-wiring/`）。

### (1) 工程过程
① 勘察四叶（A/B/C/D，报告 `test_reports/anyaforger_audit/`）→ 人类三问裁决 → 四锚 v1-v3（`.eureka/specs/anyaforger-full-wiring/`）→ GN-004 四轮完整重审至无 HARD（`ses_d869b39b6ffe1Omd8SKfLL0C8q`）→ 人类 [V] 批准 → Homura 固定（`ses_d867edd5affe4rfkO8KFBln6RU`）。
② P0：契约提案 `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + drafts；7 项 governance_submit(contract) 提交（人类直接授权 Geass）→ Geass 落盘 `public/**`（`ses_d866080f1ffeD3flDkvmIDP53V`；变更档 `20261215_模块17_anyaforger契约与写面.md`）；`cherry-write-surface.md` 增 BG-1/2/3/4 逐文件行；总档 `20261215_模块17_anyaforger全面接线.md`。
③ M1（`ses_d8655912cffewueR6OuLVvHNN0`）：模块17 重建（state_envelope/anyaforger_public；canonical 四轴+双轴信封+Decision/Exemption/PaceContract/threshold `anyaforger-thresholds/1`+transport port 注入；49 passed；公开入口 sys.path+`from anyaforger_public import create_provider, AnyAForgerProvider`）。
④ W2 三组并行（group lead：kernel `ses_d863f87daffet6pPsX4HHIWcQr`｜module0 `ses_d863f3926ffeayi5025j3LaPI6`｜cherry `ses_d863eddc6ffe2bvmPdRR4hrq89`）：
   - K1a `ses_d863d13f0ffe04G7YJzaBCqykN`：live/durable `/state` 同形（router 补 liveness/suspend_kind/run_id）、terminal_resumable 三态、run_id 单源说明、shadow 退役、pin 1.4.0。
   - K1b `ses_d863ccadfffevAXrwL2mYOrCNW`：projector/query/rewind/event 对齐新契约；V1 残余返修补 `event/port.py`+`gateway.py` `run_opener_seq` 透传（42/128/252 passed）。
   - K2 `ses_d8623ac9bffeordf5Nal6cnRj5`：execution lease/reclaim/V1V2V3 经 module17 policy/独立证据；读面默认无 reclaim；阈值 `anyaforger-thresholds/1` 单源；父接口 `builtin_tools` task_status/await_child_outcome 消费；P3 自动续跑验证。
   - G1 `ses_d863d8c16ffeCen13LHDqIMdQl`：U0/bridge/comm 消费 module17（axes 1.4.0 透传/校验）；桥 list/status axes add-only；comm 真实采样/显式 unknown、healthz 单真。
   - G2 `ses_d863d1f81ffeM48C9eSV80VLzJ`：f34e/基类 terminate 退役（仅独立死亡证据可达）；bridge_guardian health-miss 不杀（仅进程死/owned 证据重启）；kernel_guardian 对齐；u0_aux_guardian 处置；start_dev chatbox ensure 覆盖；阈值接 module17。
   - C1 `ses_d863c4629ffe01GmNYBPzImWnu`：EurekaAgentService watchdog/reconcile 消费四轴+terminal_resumable（interrupted resumable=true 不 abort）、reclaimed 对齐 v2、lease_expired 非死亡、awaiting-human、task truth、channels/ChildSessionCoordinator、BridgeProcessManager 处置；V1 HARD-1（`channels/subagentState.ts` 块语法破坏 R-A12 镜像解析）已返修（单行 case+helper）并复验 245 passed。
   - U1a `ses_d863be6bfffeZr1HHvMC03En6p`：renderer 7 文件+blackbox/index.ts canonical 状态/可续语义/词汇对齐；U1b `ses_d863b8b03ffe4KxLjgvWOlD8xH`：模块12+模块10 canonical 消费/黑盒仅观察；模块12 `src/domain/**` f27 owner ack 未取得（已登记）。
⑤ V1 独立验证 `ses_d85f6e793ffepUxg0dLxVhIxkl`：`verify.md`/`audit_reconciliation.md`/`lived/{BLOCKED.md,manifest.md}`；条件 PASS（无开放 HARD；HARD-1 返修后复验；对账 64 项全覆盖）。
⑥ D1 `ses_d85c8cbe9ffeVEyPmIAPh3NEZJ`：12 份变更档收尾 + 21 份旧档 superseded 指针 + D1 报告；P0 提案加已落盘状态（追加不改旧正文）。

### (2) 交接状态：程序级实现完成 + 独立验证条件 PASS；**未闭合**（通道 B / 人类活测 / 残余）
- **契约（已落盘 Geass）**：`public/schema/module17/state_envelope.schema.json@1.0.0`、`public/interface_stub/anyaforger_api.pyi@1.0.0`、`terminal/session_state_view` 1.4.0（optional `axes`+run_id pattern 修 B04）、`session/rm_session_columns` 1.2.0、`session/rm_terminal_columns` 2.0.0（对齐实际 7 列）、`session/rm_terminal_quarantine_columns` 1.0.0、`prokaryon/event_envelope` 1.4.0；`session_lifecycle` 2.0.0 no-change；CHANGELOG 5 份。
- **验证（V1，证据 `test_reports/anyaforger_full_wiring/runs/adapter_evidence/**`）**：FC1 PASS；FC2 PASS；FC3/4/5 PASS（K 套件 M17 49/NEW 87/SESSION 83/READMODEL+EVENT 252；module0 G1 121/119、G2 26/145/209/20）；FC6/7 PASS（U1A_RENDERER_REG 245、C1_BG3_BG4 92、U1A_NEW 62、M12_NEW 42/M12 644+2既有、M10 453、tsc 改动文件 0 新增错误）；FC8 对账完成；FC9 条件 PASS（通道 A 经适配器；通道 B BLOCKED）；FC10 待本条+Homura。
- **通道 B**：`BLOCKED(资源门/环境)`——avail 8382MB，spawn 峰值投影后<6144MB 硬门；活栈在跑不可动；无隔离 offset 窗口；manifest 未注册。人类活测清单（12 项）见 `test_reports/anyaforger_full_wiring/lived/BLOCKED.md`；未伪造 PASS。
- **残余/SOFT（显式）**：模块12 f27 owner ack 未取得；模块12 全量适配器 RSS 门阻断未独立复现（既有基线 2 失败）；既有 tsc/测试失败（cherry tsc 18/20 既有、standalone 3、chatbox_hsg 3、startup_defects 2、start_dev_reclaim 1 等，非本次新增）；O8 参数未完全单源、五通道采样未全接、blackbox N1/BRG 契约、12-14 L2-4/L3、2 个 BOM、Inputbar 多块去重、OBS-1；并发漂移：`session/router.py`/`http_api.py`/u0_kernel_adapter/u0_http_bridge 被并行任务改过，V1 对当前 hash 复跑相关套件全绿（归因记录 verify.md）。
- **旧修复重核**：`audit_reconciliation.md` 64 项（O1–O8/S1–S11/B-C1..B-C13/C-C1..C-C10/D§⑤ 22）逐项处置；旧档 21 份已加 2026-12-15 superseded/更新指针。
- **task_id 台账**：`test_reports/anyaforger_full_wiring/TASK_LEDGER.md`（含本次全部叶/中层/治理 id）。**freeze_id**：freeze-anyaforger-full-wiring-20261215T194101。

### (3) 最终结果 / 接续入口
- **接续（人类活测停点 V6）**：① 重启 Cherry/桥/核（或按 `lived/BLOCKED.md` 清单/隔离资源重跑通道 B，avail≥~9GB 时执行 `test_reports/anyaforger_full_wiring/lived/` 方案）；② 人类按 12 项清单验证：`/state` 含 axes、question 等待不误杀、interrupt(resumable=true) 自动续跑/不 abort、健康 miss 不杀桥、f34 无 terminate、UI suspended/stalled/可续显示、黑盒仅观察等；③ 补取模块12 f27 owner ack；④ 后续追加批清零 O8 参数/通道采样/N1/BRG/L2-4/L3 等 SOFT 残余。
- **证据落点**：`test_reports/anyaforger_full_wiring/{verify.md,audit_reconciliation.md,TASK_LEDGER.md,D1/DOCS_REPORT.md,P0/contract_proposal.md,kernel|module0|cherry/GROUP_PACK.md,lived/}`；变更档 `.trae/documents/20261215_*.md`（12 份收尾 + 21 份旧档指针）。

## 2026-12-15 · opencode-go「连接失败」修复：Cherry 自身 aiCore 请求路径补 x-opencode-session 头（主线程 G2 · 模块0 · program-level 实现完成 + 独立复核 PASS_WITH_CAVEATS，待人类重载 Cherry / 重启内核重试）（主线程 G2 · 模块0 · program-level 实现完成 + 独立复核 PASS_WITH_CAVEATS，待人类重载 Cherry / 重启内核重试）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类反馈「我试了下 opencode go 连接失败」。主线程只读勘察定位：失败发生在 **Cherry 渲染层自身 aiCore 路径**（provider 设置页健康检查/检查连接或 Cherry 对话；日志 20:15:13/20:15:29 `Provider ID not found in registered extensions, using as-is`, `providerId:"opencode-go"` 来自 `aiCore/provider/factory.ts`），该路径走 `@ai-sdk/openai-compatible` 的 `providerConfig.ts` `buildCommonOptions`，请求头缺 `x-opencode-session` → OpenCode 端点 HTTP 400 `MissingSessionID`（上一轮只修了 Prokaryon 内核 `model_runner.py`）。变更档 = `.trae/documents/20261215_模块0_opencode连接失败_aiCore请求头修复.md`。**不宣称全局闭合**（未重启活栈、GUI 真机点击活测未做）。

- **工程过程**：主线程只读勘察（app 日志 + 运行进程 + truth db + preload/out 时间线）→ 单叶实施 `ses_d8656839bffeuA5oh3F9PrnL9E`（先写变更档 → `providerConfig.ts` 注入 → RED→GREEN → 真实 SDK 实测 → 重建 out）→ 独立复核叶 `ses_d865026caffepYpsfmadoNFEuy` 不采信自述逐项复核。
- **交接状态**：program-level 实现完成 + 独立复核 PASS_WITH_CAVEATS（不阻塞人类重试）；未闭合：人类重载 Cherry 加载新 `out/` 并重试 opencode-go 连接、运行中 Prokaryon 内核（18:26 启动，早于上一批 Python 修复）需重启加载新 `model_runner.py`（若走 Eureka 会话路径）、opencode Zen 本机 key 401 既有残差。
- **最终结果（可独立复核）**：
  - `src/renderer/src/aiCore/provider/providerConfig.ts`：新增 `isOpenCodeProvider`（`provider.id` 小写前缀 `opencode` 或 apiHost host `opencode.ai`/`*.opencode.ai`）、`createOpenCodeSessionId`（`eureka-<crypto.randomUUID>` + fallback）；`buildCommonOptions` headers = `defaultAppHeaders()` → 仅 opencode 家族 `x-opencode-session` → `extra_headers`；`buildOpenAICompatibleConfig` / `buildGenericProviderConfig` 均覆盖；非 opencode 家族不注入。
  - `providerConfig.test.ts` 新增 4 用例；RED（改前）`3 failed | 61 passed` → GREEN `1 file / 64 passed`（独立复跑同尾行，rc=0）。
  - 真实 SDK 实测（经 adapter，key 运行时读 auth.json 不落盘；脱敏扫描 `secret_hits=0`）：`@ai-sdk/openai-compatible` + headers 带头 → HTTP 200 text `OK` / finishReason stop；缺头反事实 → HTTP 400 `MissingSessionID`。
  - `out/` 已重建（20:29:10；renderer 10.31s，耗时 17.68s），`out/renderer/assets/useAgentClient-BNVJD-80.js` 实读命中 `x-opencode-session` 1 次；独立复核核对 mtime 晚于源码修改。
  - 写保护：`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、生产 `provider_contract.json`、上一批 `model_runner.py`/`execution.py`、Cherry 持久化 provider 存储、`opencode/**`、`node_modules/**` 均未改；未重启/终止任何现有进程。
  - task_id 台账：实施叶 `ses_d8656839bffeuA5oh3F9PrnL9E`｜独立复核 `ses_d865026caffepYpsfmadoNFEuy`。
  - 证据：`test_reports/opencode_provider_20261215/fix_aiCore/`（RED/GREEN、`live_ai_sdk_result.json`、`out_grep_evidence.txt`、`build_startdev_style.txt` 等）与 `test_reports/opencode_provider_20261215/verify_aiCore/`（`REPORT.md`、`summary.json`、`live_aiCore_result.json`、adapter 目录等）。
- **观察项/残差**：`aiCore/services/listModels.ts` 的 `defaultHeaders()` 未注入该头，但 `/models` 实测无头 200（非阻塞，未扩面）；变更档最小复算命令的 `r2` 命名已回修；全量/定向 typecheck 未跑（以 vitest + 构建验证，范围最小 helper + 4 用例）；未做 GUI 真机点击活测。
- **接续入口 / 人类重试**：① **重启或重载 Cherry**（加载 20:29 新 `out/`）→ provider 设置页对 `opencode-go` 点健康检查/检查连接（填有效 key）应 200；② 若走 Eureka 会话：同时重启栈/内核（加载上一批 `model_runner.py` "x-opencode-session" 修复，当前运行内核启动于 18:26 为旧码）；③ 重试入口/复算脚本见变更档 §4 与 `test_reports/opencode_provider_20261215/verify_aiCore/`。

## 2026-12-15 · 内置 opencode / opencode-go provider 接入 + Prokaryon 链路通畅（主线程 G2 · 模块0/模块i · program-level 实现完成 + 独立复核 PASS_WITH_CAVEATS，未重启活栈、GUI 活测未做）

> **G2（主线程已同步本文件：status_now 前置段 + 本节）**：人类指令「为 eureka 内置做好的 provider 内，专门增加一个 opencode 和 opencode 的 provider，并且使其确保通畅」；人类裁决 = 同时新增 `opencode`（OpenCode Zen）与 `opencode-go`（OpenCode Go）；API Key 不预填进 Cherry 持久化存储（GUI 留空由人类填写），用本机 `~/.local/share/opencode/auth.json` 现有 key 做真实调用验证；不重启运行中活栈。变更档 = `.trae/documents/20261215_模块0_opencode内置provider接入.md`。**不宣称全局闭合**（活栈未重启、GUI 活测未做、opencode Zen 本机 key 401 待人类刷新）。

- **工程过程**：主线程只读勘察（定位 Cherry `SYSTEM_PROVIDERS_CONFIG` 注册面 + 发现 opencode-go 要求 `x-opencode-session` 头）→ 回合启动 question 对齐（人类选「两个都加 + 仅保证链路」）→ 中层 group lead `ses_d86c44d78ffe03sUGQRbuVDCz3` 持组级契约编排两叶（叶 A Cherry 渲染层注册 `ses_d86bf6bfaffeg6Se5w8ECO9BM7` / 叶 B 内核 transport+真实连通 `ses_d86a5cd31ffesTGZjWtgFRe4u1`）→ 独立复核叶 `ses_d867cc459ffe389Aj4xzCDz5xH` 不采信实施自述逐项复核 → 主线程回填补文档 frontmatter + G2。
- **交接状态**：program-level 实现完成 + 独立复核 PASS_WITH_CAVEATS；未闭合：人类重启 Cherry/内核加载新 out/ 与 GUI 活测、opencode Zen key 刷新、全量 typecheck 既有无关 error、未跑全量 Python session 测试集。
- **最终结果（可独立复核）**：
  - 渲染层（Cherry）：`types/provider.ts`（SystemProviderId 加 `opencode`/`opencode-go`）、`config/providers.ts`（SYSTEM_PROVIDERS_CONFIG：OpenCode Zen `https://opencode.ai/zen/v1` / OpenCode Go `https://opencode.ai/zen/go/v1`，type openai、apiKey ''、enabled false、isSystem true；PROVIDER_LOGO_MAP/PROVIDER_URLS）、`config/models/default.ts`（实时 `/models` chat 模型：opencode 85 / opencode-go 31，含 `deepseek-v4.1-flash`）、`i18n/label.ts` + 三语 locale、`assets/images/providers/opencode.svg`、`store/migrate.ts` `'214'` addProvider、`store/index.ts` `version: 214`；新增 `config/__tests__/opencodeProviders.test.ts`；`out/` 重建 rc=0（renderer 19:36:46，产物含新 provider 字符串）。测试：新增渲染层 7 passed（RED 7 failed）、既有 provider 18 passed、migrate 9 passed、Cherry main 契约 50 passed、`test_execution.py` 21 passed、受影响 web typecheck 修改文件 0 error（20 条既有无关 error）、全量 tsgo rc=2 同 20 条既有无关 error。
  - 内核（Prokaryon）：`model_runner.py` 对 opencode 家族（provider 前缀 opencode 或 base_url host opencode.ai/子域）加 `x-opencode-session`（`chat(session_id=...)` 缺省回退每 runner 稳定 `eureka-<uuid4hex>`；chat/streaming/responses 共用 `_build_request`；非家族不加头）；`execution.py` `_runner_accepts_session_id` 透传 `sess.session_id`（stub 兼容）；新增 `test_model_runner_opencode_session_header.py` 8 项；内核新增+回归 72 passed；stub 相关 53 passed。
  - **真实连通**：opencode-go `deepseek-v4.1-flash` stream=False/True 均 HTTP 200 text `OK`；`ProviderRunnerPool` + 临时契约 resolve→chat HTTP 200；反事实无 `x-opencode-session` → HTTP 400 `MissingSessionID` / 有头 → 200；**残差：opencode（Zen）本机 auth.json key HTTP 401 `Invalid credential`（端点可达，需人类刷新 key）**。
  - 写保护：`public/**`、`.eureka/**`（本任务）、`.trae/rules/**`、根 `AGENTS.md`、生产 `provider_contract.json`、Cherry 持久化 provider 存储未改；未打印/落盘密钥（证据目录 630 文件扫描 key 命中 0）；未重启/终止任何运行中进程。
  - task_id 台账：group lead `ses_d86c44d78ffe03sUGQRbuVDCz3`｜叶 A `ses_d86bf6bfaffeg6Se5w8ECO9BM7`｜叶 B `ses_d86a5cd31ffesTGZjWtgFRe4u1`｜独立复核 `ses_d867cc459ffe389Aj4xzCDz5xH`。
  - 证据：`test_reports/opencode_provider_20261215/{leaf_a,leaf_b,group_lead_verify,verify}/`（含 `verify/VERIFY_REPORT.md` `verify_summary.json` 及 adapter run-scoped 目录）。
- **接续入口 / 人类活测**：① 重启 Cherry（加载新 `out/`）→ 模型服务内置 provider 列表应见 `OpenCode Zen` 与 `OpenCode Go`；填入 API Key 启用 → eureka 会话选 `opencode-go:deepseek-v4.1-flash` 发消息应正常回复（本机 opencode-go key 可用；Zen 本机 key 当前 401，需要刷新/换新 key）；② 内核如仍在跑需重启加载新 `model_runner.py`/`execution.py`；③ 复核入口见变更档 §4（真实连通脚本经 `test_entry_adapter.py`）与 `test_reports/opencode_provider_20261215/verify/`。

## 2026-12-15 · 生产活测事故（13:2x–14:1x 桥失联 / 输入没反应 / 会话停）：根因勘察 + 修复批（主线程 G2 · 模块i/模块0/Cherry main · program-level 完成，待人类重启活测）

> **G2**：人类指令「刚才进行了生产级活测……输入了内容没反应。看了下 blackbox 是桥没了。但一直等待也没复活，时间到了直接整个会话停了（现在也在运行中，有现场）。1，为什么桥会炸了，修复缺口；2，为什么桥守护进程没生效，修复缺口」；追问确认未主动杀桥、时段约 13:2x–14:1x、“两个都有问题”。**不宣称全局闭合**（活栈未重启，重启活测未做）。

### (1) 工程过程
① 主线程只读勘察（process/ports/bridge.log/app.log/kernel logs/truth db/f34e/blackbox ring）→ 确认桥 PID 28484 自 12:53:22 全程存活、无退出重启；对现场归属存疑 → 回合启动 question 向人类指认，人类确认未杀桥且“两个都有问题”。
② 三叶并行只读勘察：桥失联根因 `bridge_failure_REPORT.md`｜守护未生效根因 `guardian_REPORT.md`｜会话停/输入无反应链路 `session_stop_REPORT.md`。
③ 四叶并行修复（先写变更档再改码，红先证→GREEN）：K 内核读面、G 桥守护、F f34e 传输/到期、W watchdog 等待人类。
④ 两叶独立对抗复核：V1（K+F）发现高 GAP 两条：K 游标在 rewind/冷重建丢事件；F `connected+rootStrict` 无 confirmed 死亡证据即终止（与 G-1 A 冲突）。V2（G+W）PASS（条件：start_dev.py 并发写冻结）。
⑤ 回修：K2（每轮锚点校验 + rewind 重置重扫 + 冷重建游标归零）→ V1 二轮复验 PASS（带 2 条低风险残余）；F2（默认改 False/opt-in + 升级等待人类）→ V1 复验 PASS；V2 最终冻结复验：G/W PASS、start_dev.py hunk 完好（外部 SI 任务并发改过，hash 3D83D816…）。

### (2) 交接状态：program-level 实现完成 + 独立复核 PASS/条件 PASS；未闭合：活测、2 项裁决、残余
- **K（内核读面，P0）**：`readmodel/projector.py` 新增 `rm_projection_cursor`（rowid 全局增量 + 每轮 `event_id` 锚点校验；rewind/`MAX<游标` 归 0 + legacy 重扫；`rebuild_all` 冷源游标归 (0,None)）；`iter_unprojected` 改 `WHERE e.rowid > ? ORDER BY rowid`；`session/router.py` 非核 id miss 快速 404 不触发 discover/readmodel_state/catch_up、`active_session_ids` busy 扫描 `reclaim=0`；`session/execution.py`+`http_api.py` `list_sessions_no_reclaim`/`reclaim=0`。**实测（临时副本 715k 事件）**：旧 LEFT JOIN 715ms → steady catch_up 0.05ms；`/session/status` 热 3.5ms（冷 20.8ms）；新增 1 事件 catch_up 6.3ms。
- **G（桥守护，P0）**：`start_dev.py` chatbox 分支 spawn electron 前 `_ensure_chatbox_bridge_standalone`（只 ensure 桥、lazy 保持），成功且 kernelBase 匹配 → 注入 `EUREKA_BRIDGE_EXTERNAL=1`，失败 WARN 降级不阻断；`bridge_guardian.py` `SharedBridgeSupervisor` owned-hung（健康 miss×2 + 端口监听 + 严格 owned/sidecar pid 身份）→ 精确 terminate+清 stale sidecar+`_restart_once('owned_hung')`；外来占口保持 `skipped_occupied` 不杀；`BridgeGuardian` opt-in 周期探活（dedicated 分支开启）；`u0_bridge_standalone.py` strict 显式 base 保留（lazy 核后起）。新测试 13 passed；相关回归 82 passed/9 既有失败（非本批）。
- **F（f34e，P1）**：`f34_eureka_guard.py` 实际接线 `f34_to_kernel` 采样（`/healthz`，fallback status）；接线失败/未接线 → `transportWired:false` + WARN + 事件；rootStrict 到期默认**不**终止（`transport_root_strict_connected_terminate=False` opt-in，契约修订待人类裁）→ 抑制降频 + EC-6/L2 升级 + `awaitingHumanDecision`；boot 重启 warm-up fast path（inventory 完整+stream ready+已超阈值）。测试 14 passed；F34 三组 91/87/117 passed。
- **W（watchdog，P1，cherry main AY 区段）**：`EurekaAgentService.ts` pending question/awaitingHuman（`/state suspend_kind=question` + 既有 `KernelQuestionRelay` 双证据）不计 `busyWindows`、不升级 `kernel slow/unobservable`、文案改“等待人类回答”，新事件/reply/reject/terminal 清零；非等待人类真 slow 语义不变。新测试 4/4；相关 9 文件 78 passed/2 既有无关失败（timing `logger.debug` 断言 binnacle）；typecheck 改动 0 error。
- **未闭合/残余**：① **活栈未重启**——K 需重启内核、G/F 需重启栈（start_dev+f34e+桥）、W 需重启 Cherry main，**重启后人类活测**：桥/核请求延迟、question 挂起不再误报、f34e 接线/turn 终止链路、桥挂起自愈（隔离注入）。② **待人类裁决**：f34e `connected+rootStrict` 是否作为独立证据允许终止（需修订 P3 / G-1 A 契约；当前默认关闭，只升级）；K 低风险残余 R2-A（rewind 后同 event_id+同 rowid 复用极端场景）/R2-B（无 after_rowid 包装源）是否立即加固。③ 并发写冻结：`start_dev.py`（16:00:46 被 SI 任务改过，G hunk 完好）、`modules/模块0/*` 仍在被其他活跃任务改（`u0_http_bridge.py`/`kernel_guardian.py`/`u0_kernel_adapter.py`/`f34_hang_guard.py`），最终冻结需静默窗口重算 hash+复跑。④ **未修 GAP**：bridge 每条下游 `/api/event` 开一条内核 SSE（48 预算打满 31×503）；blackbox N1 300ms 过紧 + BRG 不显 kernelChannel + ring 仅 10 帧；renderer 输入/问题卡静默吞输入（InputbarCore/AgentSessionInputbar/AskUserQuestionCard）与 renderer INFO 不落盘（cherry 写面未授权）；bridge `BridgeProcessManager`（Cherry）仍 exit-only（本形态已由 standalone 接管；packaged 面待后续）；bridge 运行构建 `build.stale`（重启加载新码）。
- **task_id 台账**：勘察 A `ses_d878d15a9ffecSLX5dC7XPf8eY`｜勘察 B `ses_d878cc6eeffel2ePkCvncUHZQz`｜勘察 C `ses_d878c6a77ffeia76cxaD52q4bO`｜K `ses_d87641a95ffeoGxmiXj7YqvcGn`｜G `ses_d8763ec70ffe1LXzeyAccRadzt`｜F `ses_d8763c62affeFRVpCcZj1f9801`｜W `ses_d8763a467ffePVGBpdjZZZV0E6`｜复核 V1 `ses_d874e4bc0ffeBszD4YFZHGFZC1`｜复核 V2 `ses_d874e2540ffeoZ2gwDDMKrSHQg`｜K2 `ses_d8733bc02ffexYMm1r2DOi8Y7w`｜F2 `ses_d8733a8dbffevJWnO1MpNF7O4W`。
- **证据落点**：`test_reports/incident_20261215_bridge/{NOTE.md,bridge_failure_REPORT.md,guardian_REPORT.md,session_stop_REPORT.md,verify_kernel_f34.md,verify_guardian_watchdog.md}`；变更档 4 份（见 status_now）。保护面：`public/**`、`.eureka/**`、中 cherry 他组区段零触碰（各叶 hash 前后记录）。

### (3) 最终结果（可独立复核）
- `bridge_failure_REPORT.md`：桥未死；根因=内核 `iter_unprojected` 全索引扫描 1712ms + catch_up 锁串行 + 404 洪水/SSE 扇出放大；14:10:34 停 = 人类 stop-all。
- `guardian_REPORT.md`：本形态无独立桥守护、唯一在岗 Cherry 管理器仅 exit-only → “一直等待没复活”结构必然；`build.stale` 仅观测字段。
- `session_stop_REPORT.md`：14:01–14:10 输入未到桥（UI 静默吞/问题卡提交静默）；f34e `transportHealth:{}` 永抑制解释 ses_26t64 “时间到了没停”。
- `verify_kernel_f34.md`：首轮 2 高 GAP → 二轮复验 K PASS / F PASS（附低风险残余与待裁项）。
- `verify_guardian_watchdog.md`：G/W PASS（条件：start_dev 并发冻结；已复验 hunk 完好）。

### 接续入口
① 人类重启栈（start_dev chatbox/prebuilt + Cherry）加载新码 → 按上面活测清单验证（桥/核延迟、question 不误报、f34e、桥守护自愈）；② 裁决 f34e opt-in 与 K R2-A/R2-B；③ 静默窗口冻结 hash（start_dev/module0 并发任务收口后）；④ 下一波 GAP：bridge SSE 单上游复用、blackbox N1/历史 ring、renderer 输入/问题卡可观测性（需 cherry 写面授权）。

### 追加（2026-12-15 稍后，人类「blackbox 也修一下」）：blackbox 判别与取证窗口修复（2 修复叶 + 独立复核 V3）

- **背景**：二次确认发现 blackbox 判别缺口 —— 16:54 `/healthz` 自相矛盾（`kernelChannel:up` + `kernelCheckedAtMs:15:25:32` 冻结 + `kernel_backend:{health:false,state:down}`），ring 显示 BRG IDLE + kernelChannel up，而核 23336 实际 ConnectionRefused；panel BRG 无任何 extras；ring 只留 10 帧（~5min）；N1 300ms 易被主循环抖动误判 UNKNOWN。
- **B1（`ses_d86ff3bd3ffeSlSgOnRqTzCk2C`）**：变更档 `.trae/documents/20261215_模块0_桥healthz通道真值修复.md`。`u0_kernel_adapter.py`：`mark_kernel_channel_up` 1s 节流刷新 `checkedAtMs`；`_ensure_strict_ready` 各失败/成功路径、`kernel_backend_info(refresh=True)`、strict reanchor、native SSE 失败同步 down/up。`u0_http_bridge.py`：新增 `KERNEL_CHANNEL_STALE_MS=60000` + `effective_kernel_channel_block`（backend down 压过 up；陈旧 up 无后端佐证→unknown）；healthz 输出有效 `kernelChannel/kernelCheckedAtMs` + add-only `kernelChannelAgeMs/kernelChannelSource`。新测试 `test_healthz_channel_truth.py` 14 passed（RED 9f/4e→GREEN 14p）；相关回归通过（既有失败逐条列在档内，含 m17 comm `rtt_ms` 覆盖）。
- **B2（`ses_d86ff205fffe4X9G1hK7FJUlpU`）**：变更档 `.trae/documents/20261215_模块10_blackbox判别与历史窗口修复.md`。`modules/模块10_黑盒真相感知/src/ui/panelModel.ts` `busRowExtras` 增 BRG 分支（`channel …` / `checked Ns ago (stale)` >60s / `backend state=… health=…` / `build stale`；只用 `row.asOfMs`、缺字段不补；优先 `row.detail.data` 回退扁平）；`panelModel.test.ts` +3 用例（RED 3f→GREEN 27p；模块10 全量 436 passed；dist 重建 17:25:22）。`cherry-studio-v1.9/src/main/services/blackbox/index.ts` `RING_KEEP` 10→240（~2h / ~21.7MB userData）；cherry blackbox vitest 16 files/130 passed（实施方）；`out/main/index.js` 重建 17:26:33 含 `RING_KEEP = 240`。
- **独立复核 V3（`ses_d86f24b68ffeeX78Yt14u7fSk4`）**：`test_reports/incident_20261215_bridge/verify_blackbox.md` — B1 PASS（条件：残余 timeout/terminal helper 连接失败 raw channel 靠 5s TTL 兜底+护栏；空闲>60s→unknown 语义变化；m17 既有失败非本轮）；B2 PASS（条件：cherry 全量独立复跑因 child RSS 1145.9MB 撞 1GB 资源门 BLOCKED，未独立复现 130p；源码/dist/out 静态核对通过；`out/` 对 17:36–17:37 他任务源改动已陈旧，需静默窗口重建）。保护面：`public/**`/`.eureka/**` 未改。**17:58 已由外部重启栈加载新码**（start_dev 40132；`u0_bridge_standalone` 41564 为桥 24692 父进程=G 修复生效；healthz `build.stale=false`；18:05 实测 BRG detail 含 `kernelChannelAgeMs/src`、ring 26 帧→240 档；homura 18:04 已同步运行态锚点）。
- **待人类/后续**：① N1 timeout 300ms 与 BRG 状态迁移持久化需 s0601 契约批准（建议 1000ms 或 `/healthz?lite=1` 与主循环解耦）；② 人类在 17:58 新栈上活测签收（桥/核延迟、question 不误报、f34e、桥守护自愈、blackbox BRG extras/通道真值/ring）；③ 静默窗口复跑 cherry blackbox 全量（V3 因 1GB 资源门 BLOCKED）；④ 残余低风险项见 verify_blackbox.md。
- **18:13 回归事故 + 恢复（主线程认领：由本轮 F 传输观测触发潜伏死锁）**：17:58 重启后 18:13 起内核无响应（provider 全败、bridge healthz `kernelChannel=down`）；py-spy 定案 ABBA 死锁（`Pool.snapshot_nonblocking` 持 pool 锁 → `Autoscaler.status` 等 autoscaler 锁；aep-autoscaler 持 autoscaler 锁 → `Pool.alive_shards` 等 pool 锁；64 handler 槽耗尽 → accept 阻塞 → backlog 满 → 连接被拒）。**缺陷潜伏于今晨 G7 `snapshot_nonblocking/_snapshot_locked`，触发源 = F 新传输观测首次调用内核 `/healthz`（此前无人调 kernel /healthz，单测未覆盖同池+autoscaler 运行态）**。修复叶 P `ses_d86caf655ffeByoPnUNkt13elC`：变更档 `.trae/documents/20261215_模块i_内核healthz池快照ABBA死锁修复.md`（锁序统一 autoscaler→pool；`_snapshot_locked` 只建 pool 块、释放池锁后 `_merge_autoscaler_status`；`Autoscaler.status(current=None)/status_snapshot` 不触碰 pool + 缓存降级；新测试 `aep/test_pool_autoscaler_lock_order.py` RED 4.45s→GREEN 4p，aep/session 回归通过）。独立复核 V4 `ses_d86c20df7ffec2TSNKX29B40Kl`（`verify_pool_deadlock.md`）**PASS**（并发 storm 无死锁；/healthz 5 连最大 37.1ms；残余低风险 GAP-1/GAP-2 待小修）。现场恢复：精确 PID 杀旧内核 300 → guardian 自动 respawn 新内核 24404（18:26:53 加载新码）；实测 `/healthz`、`/api/health`、桥 `/api/providers/catalog`、`/api/session/status` 均 200、`kernelChannel=up`。教训：集成修复重启后必须先跑新触发路径冒烟（/healthz、provider catalog）；相关共享锁/快照路径要有并发死锁红先证。
- **追加（人类「修。以桥核鲁棒性最好、最稳定为立场，修干净」）桥核鲁棒性加固波**：
  - **HK（`ses_d868b9ff0ffeFRhMqMEdKQJRMw`）**：`.trae/documents/20261215_模块i_桥核鲁棒性加固_内核快照与投影游标.md` —— `aep/pool.py`/`autoscaler.py` 快照 autoscaler 四字段恒完整（缺失/畸形/锁忙/无缓存均归一化）、`autoscaler_status_stale` fail-closed（仅显式 `stale is False` 为新鲜；池锁忙缓存恒 True）；`readmodel/projector.py` 游标锚点四分量（`event_id+seq+type+sha256(data)`）+ 老库补列迁移 + R2-A/R2-B 全量回退；`event/rewind.py` 事务内归零并清空 `rm_projection_cursor`（无表/冷库幂等）。测试：pool 11、leafK 13、readmodel 108、aep 40、event 33 passed。**HK2 `ses_d866080e2ffe9pDNgML4Kaag4t`** 回修 V5 残余（stale fail-closed + 相同锚点精确重放 + R2-B `fresh_with_existing_watermarks`）。
  - **HB（`ses_d868b2e79ffe3EqdWz3Dm4suC4`）**：`.trae/documents/20261215_模块0_桥通道真值补全与healthz稳健.md` —— `u0_kernel_adapter.py` strict 成功/连接失败/健康False/无base/超时/SSE/`_tx_http_json`/`_tx_replay_raw_events` 全出口同步通道真值；**超时→unknown（不置 down、不改 backend 缓存；HB2 `ses_d866064b7ffebUuW6t2v44flEI` 按 V5 裁决夹紧）**；`u0_http_bridge.py` healthz 诊断块（b7/f34_guard）1s TTL 指纹缓存、核心字段实时、外层恒 200、慢 ≥500ms 告警、worker 槽豁免确认。测试 `test_healthz_channel_truth.py` 41 passed + 桥聚焦 60 passed。
  - **V5 独立复核（`ses_d867483dcffe872Ndex5ns720z`）**：`test_reports/incident_20261215_bridge/verify_robustness.md` —— 首轮 HK GAP（stale 语义 + 相同锚点重放）/ HB 关键风险（单次超时 down 矛盾）→ 二轮回修后 **HK PASS / HB PASS（条件）**；发现 `event/purge.py` 同型精确重放丢事件（**未改他任务文件，待 purge owner 事务内归零/清空游标或世代 token**）。
  - **现场加载**：20:39 精确 PID 杀旧内核 24404 → guardian respawn **41524**；20:40 精确 PID 杀旧桥 24692 → standalone 守护 respawn **23200**（8s，自愈路径实证）；实测 kernel `/healthz` 5 连 3.4–50ms、`/api/health` 200、桥 `/api/providers/catalog` 200、`/api/session/status` 200、healthz `ch=up src=kernel_channel build.stale=false`。当前栈：start_dev 40132 / u0_bridge_standalone 41564 → 桥 23200 / electron 19248 / kernel_guardian 24600 → 内核 41524。
  - **残余/待办**：`event/purge.py` 同型风险（转 purge owner）；`event/rewind.py` 归零后首次重扫一次 O(全量)（9.6ms@20k）；1s 诊断缓存有界陈旧；HB `_consume_event_stream` 帧读超时不写 unknown / SSE PoolTimeout 与非2xx 不写 channel；`public/**` 20:15–20:24 他任务契约改动（非本波，需对账）；此前未决项（N1 300ms 契约、BRG 迁移持久化、f34e opt-in、cherry blackbox 130p 资源窗口、bridge SSE 扇出、renderer 输入可观测性等）不变。

## 2026-12-15 · 锚点系统全链路修复：固定机械头 / 草稿归档 / 星座缓存失效 / HSG 信号卡跟工程仓（主线程 G2 · 模块0/2/13 · program-level 实现完成 + W3 独立复验 PASS，待人类实验舱强制初始化活测）

> **G2（主线程本档已同步：status_now 前置段 + 本节）**：人类 2026-12-15 裁决 D1 固定时 Homura 写机械头；D2 草稿移入 `.eureka/specs/_draft-archive/<task>/`；D3 HSG 保持原设计并按工程仓注入信号卡；D4 星座严格只扫机械头；并批准 `.eureka/rules`+`.eureka/agents` 受保护面列名写入。最终效果口径：**手工在实验舱强制初始化 eureka 后能力完整使用**。**不宣称全局闭合**（人类活测未发生；三值=未闭合）。

- **工程过程**：三线并行（W1-A 固定工具 / W1-B HSG 跟仓 / W2-C 缓存失效 / W2-D 规则提示词模板）→ W3 独立端到端验证（发现 P2 prompt supersedes 矛盾 + P3 HSG repo leaves 缺失 authority/registry 误报）→ F1/F2 修复 → W3 复验轮全部 CONFIRMED、P2/P3 CLOSED。
- **交接状态：program-level 实现完成 + 独立复验 PASS；未闭合 = 人类实验舱强制初始化活测未发生**。
- **最终结果（可独立复核）**：
  - `anchor_freeze.py`（canonical `modules/模块13_Homura-s-gun锚点契约/tools/` + 模板副本 `.eureka/agents/Homura/tools/`，sha `AE6A44C3…2335846`）：`freeze`/`renew`；整树封存 + 5 件 anchor-header/v1 + 本地 `.eureka/.anchors/scopes.yaml` + FREEZE.json + README + 草稿归档 + 事务回滚/自校验；pytest 14 passed + 真实 validator PASS（freeze/declared/closed）。
  - `u0_hsg_signal.py` + `u0_http_bridge.py` + `signal_api/push.py`（add-only registry）：会话工程仓解析（location.directory → kernel metadata.workspace_root）、repo_fs 声明头段、完整 AnchorLeaf（authority/evidence/valid_until 透传）、仓级 registry；pytest 27 passed；健康锚点卡 OK 不注入、非 OK 真实条件注入；W3 证据 `test_reports/anchor_chain_20261215/W3/`。
  - `ui/serve.py`：repo 快照指纹 sidecar 失效，renew 后无手工 refresh 自动重算；pytest 8 passed + 红先证 + 既有 serve summary PASS。
  - 模板/规则/提示词：`.eureka/rules/rules-{1,2,5}.md` + `.opencode` 镜像 add-only 追加；4 份同文 Homura prompt（`.eureka`/`.opencode`/module2/migration 参考）sha `C92DE9DE…501516F3`；`tools/anchor_freeze.py`+`anchor_header.schema.json` 与 canonical/public sha 一致；force-init 模板复制模拟 127 文件含 tools；`EurekaProjectInitService.copyTemplateTree` 递归子目录（`:442/:471/:500-508`）。
- **task_id 台账**：W1-A `ses_d87838969ffeA7AuP2f2tQQibF`｜W1-B(+F1) `ses_d87833f64ffexVEi2WFhQjm0hx`｜W2-C `ses_d8770a585ffehon67kZUsR2SdY`｜W2-D(+F2) `ses_d87705387ffetonuDIbUgYd3xt`｜W3 独立验证(+复验) `ses_d87631dcdffeJa69M9Oom07xSd`。
- **变更档**：`.trae/documents/20261215_模块0_锚点系统全链路修复总控.md`、`20261215_模块13_锚点固定机械头与草稿归档.md`、`20261215_模块0_HSG信号按工程仓注入.md`、`20261215_模块13_HSG信号推送支持仓级registry与权威透传.md`、`20261215_模块13_星轨仓库快照缓存失效.md`、`20261215_模块2_Homura固定操作卡与锚点模板下发.md`；证据 `test_reports/anchor_chain_20261215/W3/VERIFY.md`；改前快照 `.trae/documents/archive/assets/anchor_chain_20261215/`。
- **接续入口 / 人类活测**：**需重启 Cherry / 桥 / HSG 以加载新 Python 运行时代码（模板文件运行时读取，无需重建 out/）** → 实验舱工程仓「强制初始化 eureka」→ 确认 `.eureka/agents/Homura/tools/anchor_freeze.py`、`.eureka/agents/Homura/prompt.md`、`.eureka/rules/rules-{1,2,5}.md` 为新版 → 产出四锚+note 草稿 → 人类 [V] → 调度 Homura 运行 `freeze` → 期望：正式区 5 件含 anchor-header、草稿在 `.eureka/specs/_draft-archive/<task>/`、星座显示 5 个未闭合锚点、会话 prompt 含 `[HSG 声明头 · 自动注入]`、健康态无噪声信号卡、异常态注入 `[HSG 信号卡]`；关键进展 `renew` 后星轨自动刷新。真实 `D:\视频与音乐产出模块` 未改动（旧 no-header 固定件需重新初始化+迁移）。

## 2026-12-15 · 黑盒深隔离按钮与启动修复（主线程 G2 · 模块0/8 · program-level 实现完成，待人类重启 Cherry 活测）

> **G2**：人类追加指令「追加检查，blackbox 的深隔离实例按钮和启动功能是否正常」。**结论：异常，已修**。变更档 = `.trae/documents/20261215_模块0_黑盒深隔离按钮与启动修复.md`。**不宣称通道 B/全局闭合**（人类 GUI 活测未签收；真实 SI spawn 正式判定 BLOCKED（资源门），功能面证据齐备）。

- **根因（独立复核）**：① 深隔离藏钮（Blackbox 面板内暗红钮）`SelfIterationTrigger.tsx` 仍 `if (!dev || !panelOpen) return null`，生产构建 chunk 实读 `dev = false` → 隐藏；② SI 子实例 spawn env 继承父（prebuilt chatbox）的 `EUREKA_TARGET=chatbox / EUREKA_RENDERER=prebuilt / EUREKA_MADOKA_ENABLED=0` → 子 `start_dev.py --self-iteration` 进 `_startup_chatbox`，**跳过独立核/桥/HSG**，且 awaitReady 可能凭 `chatbox_ready` 假就绪；③ `--self-iteration` flag 仅在 `build_instance_env` 内才设 `EUREKA_SELF_ITERATION=1`，早段 `_rp.instance_tag()/offset()` 误判 `dev-default/0`（改前 `--self-iteration --status --json` 实测 `tag=dev-default, offset=0`）；④ SI 缺 `EUREKA_ISOLATION=full` → 核口回落共享 23336/共享 truth DB；共用消毒表缺 full 隔离/守护 per-instance 键。Blackbox 面板本体（模块10）无 DEV 门控、生产可见。
- **改动**：`SelfIterationTrigger.tsx`（新增 `prod = import.meta.env.PROD` seam，门控 `if (!(dev || prod) || !panelOpen) return null`）；`SelfIterationTrigger.f21e5.test.tsx`（prod 可见+点火+3 反事实，保留 dev=false 隐藏断言）；`EurekaInstanceLauncher.ts`（`INSTANCE_STATE_ENV_KEYS` 扩 76 键覆盖 `guardian_config.instance_guard_env` 44 键 + `EUREKA_ISOLATION/PROKARYON_PORT/HSG_PORT/TRUTH_DB/LOCAL_MODEL_SIDECAR/PROVIDER_KEYS_PATH` 等；`buildSelfIterationSpawnEnv` 额外删 `EUREKA_TARGET/EUREKA_RENDERER/EUREKA_MADOKA_ENABLED` + 设 `EUREKA_ISOLATION='full'`；`buildRegularSpawnEnv` 保留三键不回归上一轮 prebuilt 多开）；`start_dev.py`（`main()` parse_args 后立即为 `--self-iteration` 设 `EUREKA_SELF_ITERATION=1`；`_startup_and_wait` 先解析 self_iteration、SI 且非 full 时 WARN 并强制 `isolation='full'`）；新增 `EurekaInstanceLauncher.siSpawn.test.ts`（4 例）。
- **验证（独立验证叶，未采信实施方自述）**：9 测试文件经 adapter 全绿 **129 passed / 0 failed**（renderer-browser 29 + main 100）；RED 先证真实（renderer `prod 门控` 1 failed；main siSpawn 4 failed：target/BIOS 泄漏与顺序断言）；`electron-vite build` rc=0 / 21.5s；`out/main/index.js` 16:09:44、renderer 新 chunk `AgentPage-BI3yUTPW.js` 16:09:56，实读 `dev = false, prod = true` 门控与 76 键消毒/三键删除/`EUREKA_ISOLATION="full"`。**真实 SI spawn（offset 20000，独立探针）**：env 差异仅 `EUREKA_ISOLATION/EUREKA_PROJECT_ROOT/EUREKA_SELF_ITERATION_SUFFIX`（三键零残留）；私有 kernel 43336（owned/reused=false）、私有桥 28770（dedicated）、vite 25173 / cdp 29333 / api 43333 LISTENING；truth DB `instances/self-iteration-20000/kernel-data/truth_eureka.db`；XDG 四根 + userData + `.anchors` 落 `.eureka-self-iteration/self-iteration-20000/`；`~71s` 达 `phase=ports_ready/status=degraded`（warnings：f34 guard absent、HSG 15s 未就绪；父 detach rc=0 <120s、<awaitReady 180s）；共享核 23336/共享桥 8770 与人类 GUI 前后不变；`start_dev.py --self-iteration --stop --json` 清理后残留 0、端口全释放、avail 回升。**正式 D = BLOCKED（资源门）**：运行中 avail 跌至 5848.8MB < 6144（基线并发 5×opencode + 人类 GUI；SI 全栈 ≈3.0GB）按 §4.16 停手，不伪造 PASS；功能面证据完整。报告 = `test_reports/spawn_fix_20261215_si/verify/INDEPENDENT_VERIFICATION_REPORT_SI.md`。
- **未闭合/残余**：① 人类 GUI 活测未发生（当前运行 GUI 15:25 启动，早于 16:09 重建 → **需重启 Cherry 加载新 out/**，开 Blackbox 面板见暗红藏钮→点击→「我就要按下去」→ 等待 ~70s 就绪）；② 正式 SI spawn PASS 需在 avail ≥ ~9.5GB 重跑 `test_reports/spawn_fix_20261215_si/verify/real_si_spawn/real_spawn.py`，或人类接受「BLOCKED(资源)+功能证据」；③ SI 新窗口默认 UI 仍是 chatbox 首页（fresh store `madokaEnabled=false`，点 eureka 后正常 engage）——是否要求 SI 自动进 eureka 属产品语义，**待人类裁决**（本轮不改默认）；④ `EurekaTuiLauncher.ts` 的 `TUI_SANITIZE_ENV_KEYS` 未同步 76 键（非本批写面）；⑤ `computeSelfIterationPorts` 预览 kernel 字段仍显示 4096+offset（旧口径，仅显示面）；⑥ `cmd_detach` 父 120s 预算 vs SI 71s（慢机风险）；⑦ siSpawn 的 start_dev 项为源码结构断言；launcher 头部旧注释未同步。
- **task_id 台账**：组 lead（续接）`ses_d87877525ffe1FNssfZwMv8CUt`｜渲染叶 `ses_d8749e285ffeSlWmtCkStWxw20`｜主进程/启动叶 `ses_d87494b28ffebfNLO78a3ZhbE7`｜独立验证叶 `ses_d8744a045ffeKAytJIqovZ1iGL`。
- **接续入口**：人类重启 Cherry（加载新 out/ `AgentPage-BI3yUTPW.js`）→ 打开 Blackbox 面板 → 右下角暗红小圆钮可见 → 悬停「不要点这个按钮」→ 点击 → 确认「我就要按下去」→ 等 toast 就绪（首次 dev 渲染器较慢 ~70s）→ 新窗口为隔离栈（独立核/桥/数据面）；异常日志 `test_reports/start_dev_self-iteration-20000.log` 与 `.eureka-self-iteration/self-iteration-20000/` 日志。

## 2026-12-15 · 多开按钮恢复 + prebuilt 多开修复（主线程 G2 · 模块0/8 · program-level 实现完成，待人类 GUI 活测）

> **G2**：人类指令「eureka 上 gui 的多实例按钮消失了。修复该问题。既要多实例按钮（多开）存在，也要按钮好使。我现在不确定只是按钮没了，还是真的多开实例的能力没了」。变更档 = `.trae/documents/20261215_模块0_多开按钮恢复与prebuilt多开修复.md`。**不宣称通道 B/全局闭合**（人类 GUI 点击活测未发生；人类重启 Cherry 加载新 out/ 后需点击确认）。

- **根因（已证实，独立验证叶复核）**：① 按钮生产构建隐藏——`SpawnInstanceButton.tsx` 门控 `if (!dev) return null`，当前 GUI 为 `start_dev.py --target chatbox --renderer prebuilt`（`import.meta.env.DEV=false`、`PROD=true`）；② 多开能力确实也坏了（prebuilt regular 子实例）：`config.ts` 仅 `isDev || isSelfIteration()` 重定向 userData → prebuilt 子实例与父共用默认 `%APPDATA%/EurekaAgent` → `requestSingleInstanceLock()` 失败退出；③ `awaitReady` 要求 runtime_ports 的 vite+api 均 LISTENING，但 prebuilt chatbox 无 vite（runtime_ports 仅 api）⇒ 就绪判定必 timeout（假「未就绪」）；④ out-offset-100 stale → 子实例启动前同步构建实测 33.4s / 端到端 43.7s（在 180s 窗内，非缺陷）；⑤ madoka 门控既有语义不变（eureka 开着时 override=true 放行，chatbox 态 fail-closed 带理由）。
- **改动**：`SpawnInstanceButton.tsx`（`prod = import.meta.env.PROD` seam，门控 `if (!(dev || prod)) return null`；tooltip「多开新实例」）；`config.ts`（条件补「显式 `EUREKA_DEV_USER_DATA` 非空」；dev-default 不注入该 env ⇒ 基线 userData 不迁移）；`EurekaInstanceLauncher.ts`（`parseStartDevState`/`isStartDevStateFresh`（容差 2s）/`stateFileFor`/`readStartDevState`；awaitReady：新鲜 state `failed` → failed 快路径、`phase=chatbox_ready && status∈{ready,degraded}` → ready，否则回落既有 runtime_ports+端口判据）；`tests/main.setup.ts` 补 `app.setPath` mock；新增 `EurekaInstanceLauncher.prebuilt.test.ts`；`SpawnInstanceButton.f21e4.test.tsx` 增 prod 门控/消融/回归三例。
- **验证（独立验证叶，未采信实施方自述）**：7 套件经 `test_entry_adapter.py` 全 rc=0，合计 **112 passed / 0 failed**（renderer f21e4 13 + f21r4b 3；main prebuilt 14 + r8 24 + f21e4 25 + f21e5 16 + f21r4b 17）；红先证成立（renderer RED `prod=true 应渲染多开按钮`、main RED 5 failed/7 passed）；`electron-vite build` rc=0 23.77s，`out/` 已重建（main 15:25:02 / renderer 15:25:10，chunk `AgentPage-Cajk5SeD.js` 实读 `prod = true` + `if (!(dev || prod)) return null`；`out/main/index.js` 命中 `isStartDevStateFresh` / `explicitDevUserData`）；真实 spawn（offset 100，独立探针）：run2 同步构建 33.4s → 43.72s `status=ready, phase=chatbox_ready`，run3（out-offset-100 fresh）7.54s ready；子 Electron `--user-data-dir=test_reports/instances/dev-100/userData`；清理仅自有 PID 树（remaining=[]，当前 GUI 22 锚点存活）。报告 = `test_reports/spawn_fix_20261215/verify/INDEPENDENT_VERIFICATION_REPORT.md`。
- **未闭合/残余**：① 人类 GUI 活测签收未发生（按钮可见/点击/弹层/toast/新窗口观感）；② `start_dev_state.json` 10s 心跳刷新 mtime → 极端同 tag 旧存活实例可能被新鲜度闸门误判（建议后续加 runId/pid 校验）；③ 同步构建与 awaitReady 同为 180s 超时（实测余量 ~4×）；④ 2s 新鲜度容差对时钟回拨敏感；⑤ `config.ts` 依赖基线不注入 EUREKA_DEV_USER_DATA 的环境假设；⑥ `EurekaInstanceLauncher.ts:10` 头部旧注释未同步（仅注释）；`InstanceBadge`/`SelfIterationTrigger` 仍 dev-only（非本轮诉求）；⑦ `parent_result` prebuilt `degraded(owner_check_unavailable)` 为既有跟踪假阴性。
- **task_id 台账**：组 lead = 当前会话（主线程委派返回 `ses_d87877525ffe1FNssfZwMv8CUt`）｜渲染叶 `ses_d877df2fcffeSPstYsb35gi5TD`｜主进程叶 `ses_d877d67a7ffeg2vQKoNKXtQgpz`｜独立验证叶 `ses_d87745096ffe8GKOlU6uVBds5D`。
- **接续入口**：人类重启已加载新 out/ 的 Cherry（当前 GUI 15:25:13 起即新 out/）→ 顶栏应见「多开新实例」图标 → 点开确认弹层 → 拉起 dev-100 → 等 toast「已就绪」（首次含 out-offset-100 同步构建 ~35-45s）→ 验证第二窗口出现且 eureka 可用；若有异常回传日志 `test_reports/start_dev_dev-100.log` 与 app 日志。

## 2026-12-14 · 锚点星轨跟随工程仓 + 治理闭环全链路落地（主线程 G2 · 模块0/8/13/Cherry/模块i/模块3/模块2 · program-level 实现完成 + 独立二次验证 PASS，待人类 GUI 活测）

> **G2**：人类逐项裁决「全链路闭环」：锚点星轨跟工程仓走；Homura 规范纪律升级；三族治理提示词深度自定义；紧接着追加「修复增强完成后二次验证下次 eureka 初始化已同步最新、无旧版本残留」。**不宣称通道 B/全局闭合**（人类 GUI 活测未发生）。

- **裁决落点/改动**：
  - **WP-A（IDE 工程仓/会话根）**：会话级工程仓跟随活动会话；`SessionWorkspaceMeta` 切换=替换主根 `[selected]`；`SessionService` 允许空 `accessible_paths` 持久化（不再 500 回滚）；显式空根进入未选工程仓引导态（renderer/新会话/镜像/侧栏/治理设置均不回退 `eureka_agent`，仅无会话/字段未定义才回退）；重启用 localStorage 恢复上次活动会话；`idePanelStore.requestJump` 对 `anchor_doc` 不 `addRoot`/不写回，仓外抛错。变更档 = `.trae/documents/20261214_模块0_会话级工程仓与切换替换.md`、`20261214_模块8_会话级roots与anchor跳转不改root.md`。
  - **WP-B（HSG 跟当前工程仓）**：`serve.py`/`real_snapshot.py` 支持 `?repo=` / `--repo-root`（`.eureka/.anchors` 优先 + 根 `.anchors` 兼容；空仓合法空快照；repo 缓存隔离 `ui/data/repos/<hash>.json`；默认/本仓保持 135 三语料）；新增 `/api/snapshot`、`/api/repo-file` 安全预览；`constellation.js` 与 `@eureka/hsg-ui` `HsgEntry` 全链路携带 repo；cherry wrapper 取活动会话 `accessible_paths[0]` 为 repoRoot；`eureka-hsg:info` IPC + 端口 `EUREKA_HSG_PORT > 8779+EUREKA_SPECTRUM_OFFSET` 多实例一致；`ui/dist` 已重建。变更档 = `.trae/documents/20261214_模块13_HSG跟随当前工程仓.md`、`20261214_模块0_HSG端口与IPC.md`。
  - **WP-C（Homura/规范/提示词）**：运行态所有锚点写入点统一到事件会话工程仓 `.eureka/.anchors/state/`（旧根 `.anchors` 仅历史兼容；无会话安全回退不污染他仓）；`prompt_assembly` 三族治理提示词 `<workspace_root>/.eureka/agents/<Family>/prompt.md` 优先（回退 app `.eureka` → 旧默认）；`.opencode/rules` 与 `.eureka/rules` 的 rules-0/5/7-a/7-b 及其指挥/疯狂档提示/Lelouch 提示写入「关键进展必须调度 Homura（纯文档/记录/留痕不算；仅规范纪律，不叠加运行时自动兜底）」；Geass/GN-004 默认正本同步最新（`.eureka`≡`.opencode`≡模块正本≡迁移 skill references）。变更档 = `.trae/documents/20261214_模块0_锚点契约统一与关键进展纪律.md`、`20261214_模块i_治理提示词工程仓优先.md`、`20261214_模块3_三族默认提示词同步最新.md`。
  - **WP-D（三族提示词自定义 + 初始化最新性）**：新增 `EurekaGovernancePromptService` + `eureka-governance-prompt:{resolve-default,read,write,reset}` IPC + preload `window.api.eurekaGovernancePrompt` + Eureka 设置页深处折叠入口（独立面板，只改当前活动会话工程仓副本、一键还原默认/全部、无活动根禁用）；`EurekaProjectInitService` 初始化永远覆盖三族 prompt 为最新默认，缺模板根/缺族 fail-closed（`ok=false`+`failed`），复制跳过 `__pycache__/*.pyc/*.pyo`。变更档 = `.trae/documents/20261214_模块0_三族治理提示词自定义与初始化重置.md`。
- **二次验证（独立叶 WP-V，未采信实施方自述）**：全新真实 init → 三族 prompt 与默认源/模块正本 sha256 全等、rules 含新条款且复制一致、skills 107 文件无 pycache；篡改后普通 init 恢复三族 prompt、force 刷新 rules/skills 无旧残留；缺模板根/缺族 `ok=false`+failed；迁移 skill references 哈希同步最新，活跃旧副本扫描 11/11 最新、旧措辞 0 命中；显式空 root 不回退（120 main + 117 renderer 等测试绿）；cherry `out/` 已重建（22:35–22:36）且新 IPC/标记 grep 命中；模块13 ui/dist、模块8 dist 为新。**PASS**。
- **未闭合/残余**：① 人类 GUI 活测未做（需重启 Cherry 验证：切仓/删末root/重启恢复、星轨跟当前仓与多实例、三族提示词深处入口/还原、重初始化）；② 旧工程仓 `D:\对ds1214调研` 仍为旧 Geass/GN-004 prompt 与旧 rules/skills（下一次初始化会重置三族 prompt；旧 rules/skills 完整刷新需原地 `force:true` 重初始化）；③ 空根会话内核内部 cwd 仍兜底 `EUREKA_PROJECT_ROOT`（不写回会话/IDE/UI）；④ B7 单目录读面、模块13 v3 `relations.v3.test.mjs` jsdom 基建失败、e62 临时目录残留为既有残差；⑤ 全量 typecheck 既有无关错误未处理。
- **task_id**：WP-A `ses_d8b27588dffeTt0IROKJn5GXHi`｜WP-B `ses_d8b273c33ffetbbew03e767WHv`｜WP-C `ses_d8b27240effecEpA7OxfxzEyOV`｜WP-D `ses_d8b1b4e5fffeINwD2J1oKVmoR4`｜独立验证 `ses_d8b1753caffelh5Al7lhU15R3G`。
- **接续入口**：人类重启 Cherry（加载新 out/）→ 切到 `D:\对ds1214调研` 会话做初始化/验证星轨跟仓；空仓/切仓/删末root/重启恢复；设置页深处「三族治理提示词」编辑+还原；如需旧仓 rules 最新，做一次原地重初始化（force）。

## 2026-12-14 · 初始化白屏修复 + 真实进度演出（主线程 G2 · 模块0/Cherry · program-level 实现完成，待人类重启活测）

> **G2**：人类指令「第一修复切换新工程仓 GUI 白屏卡死；第二初始化阶段要有视觉可感知的实质进展，参考 blackbox 启动演出的设计理念/思想（不是视觉对标）」。变更文档 = `.trae/documents/20261214_模块0_初始化白屏修复与真实进度演出.md`。**不宣称通道 B/全局闭合**。
> - **白屏根因（已证实）**：`app.2026-12-14.log` 20:43:03 renderer 未捕获 styled-components errors.md#12（`Args: hImUDC`）= `EurekaProjectInitPerformance.tsx` 在 styled 函数插值里把 `keyframes` 对象嵌进未标记模板字符串（`${pairPop}`/`${badgeRise}`/`${shake}`）；判据修复后初始化首次真实渲染即崩。
> - **修复/设计**：重写 `EurekaProjectInitPerformance.tsx`（无 keyframes 对象插值；scoped `<style>` 原始 keyframes；暖色浅底卡；只渲染已揭示真实步骤行 + done/error 摘要 + 跳过演出）；主进程 `EurekaProjectInitService` 增 `steps/elapsedMs/onProgress`（六对标物固定顺序、真实计时与模板文件计数）；`eureka-project:init-progress` 通道 + preload `onInitProgress`；渲染层 `eurekaProjectInitCore` 逐项低保揭示（`stepBeatMs=180`、`assemblyMs=220`、`doneHoldMs=700`、`errorHoldMs=1400`；`computeRevealedStepCount`；慢步骤不提前收束；失败诚实不写 initialized；`skipReveal`；`normalizeRootKey`）。
> - **验证**：白屏真浏览器 RED（6 failed，`keyframe declaration (hImUDC) into an untagged string`）→ GREEN；独立复核首轮 PASS_WITH_CAVEATS（4 低优先项）→ 修复后二轮 **PASS**；独立重跑 main 25/25、renderer 51/51（core 34 + static 17）、renderer-browser 7/7；`electron-vite build` RC=0（10.54s；out/main 含 `eureka-project:init-progress`、out/preload 含通道、renderer 资产 `index-ZO5J157R.js`）。
> - **未闭合/残余**：① 人类重启 Cherry 后 GUI 活测（切到空壳 `.eureka` 新目录 → 初始化框 → 确认 → 逐项真实落定/失败/跳过/无白屏）；② 全量 typecheck/lint 未复跑（改动相关 tsgo 定点 0 error）；③ 旧 WP1 `useEurekaProbe`/`EurekaProbeButton` 未改；④ 极端大小写差异不在 root 归一覆盖。
> - **task_id**：实施 `ses_d8b67a300ffewtXDLkbFw4xulQ`；独立复核 `ses_d8b62affaffe0c1TKmIE9CkxW5`。
> - **接续入口**：人类重启 Cherry（加载 new out/）→ 切到 `D:\对ds1214调研` 会话 → 触发初始化 → 观察逐项步骤行与摘要、无白屏；若有不满意再调演出观感/时序。

## 2026-12-14 · 工程仓初始化判据修复（路线 A）（主线程 G2 · 模块0/Cherry · program-level 实现完成，待人类重启活测）

> **G2**：人类裁决「按A修」——把「初始化完成」判据从「`.eureka` 目录存在」改为「六对标物（rules/skills/agents/specs/config/documents）齐全且非 degraded」。变更文档 = `.trae/documents/20261214_模块0_工程仓初始化判据修复.md`（勘察档 = `20261214_模块0_工程仓初始化未触发勘察.md`）。**不宣称通道 B/全局闭合**。
> - **根因**：会话搬仓 `workspaceSessionDirectory` 抢先 `mkdirSync(<ws>/.eureka)` 建 `sessions.index.db` → 旧 `probe.exists`（只判目录）令 `decideInitPrompt` 误判已初始化 → 永不弹框、不复制模板骨。
> - **改动**：`EurekaProjectInitService.ts`（`initialized` add-only；fail-closed）；`eurekaProjectInitCore.ts`（新增 `isProjectInitialized`；`decideInitPrompt`/`approveInit`/`failInit canRetry` 改用新判据）；`useEurekaProjectInit.ts` re-export；Dialog 头注释。旧 WP1 `useEurekaProbe`/`EurekaProbeButton` 未改（残余）。
> - **验证**：RED（main 5f/11p；renderer 7f/16p）→ GREEN；独立复核两轮 PASS（补 pair/legacy 权限错与 timeout fail-closed、旧载荷回退兼容测试）；独立重跑 main 19/19、renderer 38/38；`electron-vite build` RC=0（15.2s，out/main 20:32:34 含新符号）。
> - **未闭合/残余**：① 人类重启 Cherry 后活测新空目录（已有 `.eureka/sessions.index.db` 空壳）→ 开启 eureka 应弹初始化框并可初始化出六对标物+模板骨；② typecheck 全量/build/lint 未跑（改动文件 typecheck 零报错）；③ 旧 WP1 口径未改；④ 路线 C（切目录即时提示）未做。
> - **task_id**：实施 `ses_d8b799098ffegRgI7atfpjwope`；独立复核 `ses_d8b787277ffeTUwsSCR3sMKFGj`；构建 `ses_d8b75c608ffeAN0v3XahaN4YaV`。
> - **接续入口**：人类重启 Cherry（加载 new out/）→ 打开 `D:\对ds1214调研` 对应会话 → 开启 eureka → 观察初始化弹框 → 批准后核 `.eureka` 六对标物 + rules/skills/agents 模板内容。

## 2026-12-14 · 会话物理硬删：点击删除 = 核 + 本地 + 备份真删除（主线程 G2 · 模块i/模块0/Cherry · program-level 实现完成，待人类 GUI 活测）

> **G2**：人类裁决「点击删除 = 物理硬删、彻底不可逆」→ 选「直接做物理硬删」；追加裁决：**级联删除子会话**、**连整份备份归档一起删**（U1 治理日志保留、冷归档 gzip 本波不重写）。**不宣称产品全绿/全局闭合**；通道 B（真实点击端到端）与远端备份真实连通归人类活测座签。

**(1) 工程过程**
① 勘察证实原删除只是表面删除：GUI→本地 API→`agents.db` 删 sessions/session_messages + 目录墓碑 `deleted=1`，**不调桥/核**；Prokaryon 无 `DELETE /session` 路由（404），event/cold/rm 全保留；运行时找到 **32 个「GUI 已删、核仍完整」纯孤儿**（如 52 消息/1586 事件）。
② 设计合同：核热真相单事务（event/outbox/event_run_terminal/event_sequence/aep_lease/rm_*/rm_watermark）+ cold.db + terminal_txn + 附件 + 本地物理删 + 目录墓碑 name 擦除 + 备份整份 + 级联；桥 kernel-first；静态守卫从「唯一 rewind 删除点」升级为「rewind + purge 两条受控路径」。
③ 三叶并行实施 + 两轮独立复核：首轮复核判 FAIL（冷面/附件/远端备份「能力有、生产未接线」+ 级联 txn 缺口）→ 回灌 D1–D12；二轮复核 PASS（附 ND1–ND5）→ 收口轮修 ND1/ND3/ND4/ND5 并跑真实核 HTTP 冒烟。

**(2) 交接状态：program-level 实现完成；未闭合 R1–R11；人类 GUI 活测未发生**
- **已实现**：核 `event/purge.py` + `EventStore.purge_session`（单事务、`secure_delete` + `wal_checkpoint(TRUNCATE)`、计数重算、失败 rollback）；`cold/purge.py` + `cold_purged` 墓碑 + 迟到 ingest 防复活；`terminal_txn` 清理；gateway `/internal/event/purge` + port/EventPort/Fake；`DELETE /session/{id}`（幂等/409 busy/children/in-flight）；router 级联 + 跨 shard 子先删 + txn/cold 全量清理 + partial；桥 kernel-first（404 归一 `already_absent`、409/503 阻断且不动本地、partial 透传）；Cherry 本地物理删 + 墓碑 name 擦除 + 保 `agent_session_id` + 广播/relay + 子链；附件 best-effort；备份整份删（本地/自选/WebDAV/S3 配置经 DELETE body 传入）；Eureka 单条/组消息删除按钮隐藏；`public/**`/`.eureka/rules/**` 零改动。
- **真实核 HTTP 冒烟 31/31 PASS**（临时目录/DB/端口，非生产核）：A/B+子 C 驱到 terminal；DELETE A→200 `purged=[C,A]` `removed_events=14`；GET A 404/B 200；truth `event/outbox/event_run_terminal/event_sequence/aep_lease` A/C=0、B 7→7；`rm_*` A/C=0；cold A/C=0、B=7；terminal_txn A/C=0；重启同 DB→A 404/B 200；临时进程精确清理。
- **测试尾行**（主线程独立复跑）：K `27 passed`；桥 `7 passed`；主进程 `4 files / 98 passed`；渲染 `4 files / 29 passed`。独立复核叶判 **PASS（附条件）**，非自审。

**(3) 最终结果（可独立复核的产物）**
- 四锚：`.trae/specs/session-hard-delete/{spec,topology,tasks,checklist,note}.md`（四锚已读，2026-12-14 20:04）。
- 变更档：`.trae/documents/20261214_模块i_会话物理硬删.md`、`.trae/documents/20261214_模块0_会话删除桥接线.md`。
- task_id 台账：中层 lead `ses_d8bef9f37ffepGV0yb5GWOU0Sw`；K `ses_d8be981b5ffeenImG8asQOmFsG`；W `ses_d8be9483cffe1EoDCoX8kgyxnk`；B `ses_d8be9110bffeJ4aQVGFWlGnCIG`；独立复核 `ses_d8bd0db6cffejsk1LAoSn6L67o`。
- 残差：R1 U1 日志保留不删；R2 冷归档 `archive/*.db.gz` 不重写；R3 SSD/OS/文件系统残留（secure_delete+checkpoint 已尽力）；R4 备份整份删会波及其他会话（人裁接受）；R5/R10 跨 shard 未知子仅已知子孙；R6 归档会话核 id 缺失跳核删本地；R7 远端/自选备份已接线但真实连通未活测；R8 既有 `event/test_rewind.py::test_rewind_is_single_transaction` 陈旧断言（与 purge 无关）；R9 fork 非子会话不纳入级联；R11 新建未跑会话持 create 期租约 → purge 409 `EUREKA_PURGE_BUSY`（既有 lease 语义，fresh-idle 可删性待裁决）。
- **接续入口**：① 人类重启 GUI 做通道 B 活测（建会话→发消息→删除→核 `GET` 404 + 重启仍在 + 另一会话可读；附件/备份按配置核验）；② R11 是否修（create 后释放租约 / purge 识别 idle-only）；③ R7 远端真实连通；④ R8 是否独立修；⑤ R9/R10 边界是否接受；⑥ 全仓 `typecheck`/`lint` 未跑（时间墙，如实登记）。

## 2026-12-14 · 05 片 v2：文案改版 + MG 画面重制（主线程 G2 · 宣发支线 · 成片定稿，待人类目视签收）

> **G2**：已同步本文件（七字段 status_now 前置一段 + 本节）；子代理只读，未代写。任务四锚 = 05 片专属（`宣传物料/05_概念剧本_长程实践/{scene.spec.json,text_plan.md,storyboard.md,checks/README.md}`）+ 组级 `.eureka/.anchors/specs/eureka-promo-9films/`；**不宣称全局闭合**（12 条未闭合、人类未目视签收）。

**(1) 工程过程**
① 主线程勘察 → 定 4 处硬冲突并集中请示人类（无源数字 / 顶掉强制角注 + 母题越界 / 数字口径偏差 / 范围）→ 人类全部答「按我的改」+ 范围「A 文案＋画面一起」。
② 三叶并行勘察（`L1` 口径审计 = `ses_52koem3ftfqkqc3jpcob5iey`｜`L2` 引擎与重制勘察 = `ses_o7wysf4puo6gwf7rmywraqyc`｜`L3` 闸门勘察 = `ses_kxsk2kmbibeckladj466tfvn`），产出 `prep/copy_v2_20261214/L{1,2,3}_*.md`。
③ 两条线并行执行：build 组 lead `ses_p2k4rk2lsmcfqf72j3tsilm7`（下辖 spec 写面 `ses_ardztuorrsjj2w5cxprgvhvg` / 渲染准备 `ses_pbwie4cpko2ovvfs34oqbmwd` / 独立验证 `ses_6tktj3rbtn5x4qwo2jtrqyf5`）｜留痕线 `ses_fjknodsb5mhhfspsdm2lf3jb`（变更档 + facts.md 追加登记 + STATE 草案）。
④ 二次攻坚 `ses_lhhzxo3k4w7gqlmvfim6moio`（S6 帧表补齐、S9 真共点、S11 双 logo 判定）→ 独立复算 `ses_v5lfgjnrzoe6kumxf5juiynu`（未采信任何既有报告）→ 按其发现收尾修（#7 折行同窗、ffprobe_final 重探）→ 留痕线第四轮终态读数回填。

**(2) 交接状态：成片定稿，人类目视签收未发生；未闭合 12 条**

- **已完成**：10 条文案按人类原文逐字落盘（独立复算 V1 双侧逐码点 14/14 MATCH，含 U+FF1C / U+0020 / U+FF0C 全位）；四文件一致 15/15/15/15（manifest 由引擎重算，0 偏差）；MG 重制落地 35 条 L-A 诉求；引擎 add-only 改动向后兼容经硬证据（逐字节对照 7/7 一致 + 08 注入 80 处 false 两帧相同 + engine 自测 2/2）；成片规格与响度双法复测达标；四代归档互异且双向 MATCH。
- **本片未闭合（须人类裁）**：T-01 S11 双 logo + 片段 1740 截断（三子项耦合，单独删会更差）｜**T-02 RULE-025 角注已被替换 → HG-14 红**（人类已裁豁免，但 `checks/README.md §8` 判据仍写「必须保留」，判据层自相矛盾待裁）｜T-03 字标拥挤（建议 `y≈500` 会新撞署名，可行域 458–494）｜T-04 远沿无 x 梯度（需渐变遮罩 = 引擎 L-C）｜T-05「收成一点」44.8→32px｜T-06 ✅已消·W5（ffprobe_final 陈旧）｜T-07 S6 熄灭实测 loc 73（在 66–78 内，属判读口径）｜T-08 **3 条口径偏离照写不消账**（#6/#9/#7）｜T-09 其余 4 片同构 S11 问题。
- **他片 / 组级 / 引擎 / 锚点**：T-10 02·03 存量缺口（`case_items_present` 红因，须授权改他片）｜T-11 05 母题已掺入「集群」（06 母题）待组级复核｜T-12 引擎能力扩展 14 项（L-B/L-C/L-D 未落地）｜T-13 锚点固定待 Homura（第三版草案 `eureka-promo-9films_STATE_v11_r3.20261213215500.draft.*`，前三版 05 读数全过期）｜T-14 机判结构缺陷 `prep_common.run_case()` 退出码恒 0（UNDECIDABLE 掩盖 FAIL）。
- **不得宣称**：「机判全绿于当前磁盘状态」（`case_items_present` 仍 FAIL）。

**(3) 最终结果（可独立复核的产物）**

| 件 | 落点 | 关键读数 |
|---|---|---|
| 成片 | `宣传物料/05_概念剧本_长程实践/final/05_概念剧本_长程实践.mp4` | 17,289,730 B / sha256 `7c9b505b5f0c0cfd2df6c12a60b0d93da4ac1935b19b49124660d226b6566430` / 1920×1080 / 30fps / 1800 帧 / 60.000s / I −16.02 LUFS / TP −2.73 dBTP / LRA 3.90 |
| 变更档 | `.eureka/documents/20261214_模块0_05片文案v2与MG画面重制.md` | 6 章 + §5 口径偏离登记（D1–D14）+ §6 终态；`status=已完成`（**未写已关闭**） |
| 口径豁免登记 | `宣传物料/_shared/facts.md §十二`（`EX-05V2-01`） | 纯 append；条目总数 195→195，九片基线不变 |
| 独立复算 | `review/verify_w3/VERIFY.md`、`review/verify_w5/VERIFY.md` | V1–V7 逐项 + 与既有报告差异 6 条（其中 2 条已据此修正） |
| 过程包 | `prep/copy_v2_20261214/{L1,L2,L3,M0,M1,M2,M4,W1,W5}*` | 勘察 / 组级契约 / 建片日志 / 残差清单 / 二次攻坚 |

> **接续入口**：① 人类目视成片 → 签收或提观感修改；② 逐条裁 T-01/T-02/T-03 与「判据层是否随豁免一起改」；③ Homura 固定第三版 STATE 草案；④ 若裁「集群文案纳入 05」→ 组级母题差异化需连带复核 06。

## 2026-12-12 · 03 片 idea 视觉增强：人类批准 + 全量落盘（主线程 G2 · 宣发支线 · **可进制作**）

> **G2**：人类指令「现在03的idea有问题。我认为现在的视觉分镜太简单，不光没有任何视觉修饰，并且完全是文字播报。对整个03的idea进行增强。先充分讨论，然后形成一个新idea，落盘，然后向我汇报，让我审查」→ 协商定稿后人类裁决「批准。落盘。更新好所有文件，使得下一手主进程重新阅读文件后可以正确推进03篇」。**本轮零渲染、零 API、零成片**。
> - **人类裁决**：`idea_v2.md` 获批为 03 片**唯一方案源**；`§9.3` 七项待裁**按建议值执行**（任一项可推翻）：a 旧 `idea.md` 加 1 行指针｜b「本批」保留｜c 流转位移不受「入场位移 ≤60px」护栏｜d 83.0s 保留｜e ≈247 节点保留、渲染阶段先实测 fps｜g 四平面不上屏｜§9.5 S7 刻度同色同悬**仍待裁**。
> - **新 idea 一句话**：**全片只有一把尺**——Ember 短线（`#C2410C`）从 01 的「一条短线」长成刻度尺（`k = 0.66`，100ms/格恒定），13 镜里尺不动、内容动；每个结论由尺上的几何直接量出来（长度 / 差值带 / 区间带 / 未收尾的方末端），文字只负责命名与口径。
> - **病症诊断（旧版为何是播报体，三条可复算）**：① 旧 12 镜 39 个 shape 里 12 个纯底色 ⇒ 真信息形状仅 **27**（每镜 2.25）；② 全片 `x` 与 `scale` 各用 **0 次**，唯一运动是「淡入 + 上浮 24px」；③ **4 处 `width` 动画全部无效**（`html.py::applyNode` 仅 brand 分支写 `style.width`，shape 宽高构建期写死）——旧片连「条在长」都没有。
> - **定稿参数（实测）**：**13 镜 / 2490 帧 / 83.0s**（FC14 ≤90s，余 7.0s）/ **247 节点**（shape 215 + text 30 + fragment 2；共用骨架 86 跨 13 镜重声明）/ 文字 **32 条**（旧 34，净 −2；shot 30 + fragment 2）/ 仿真镜 **1**（S11）/ `anim.start_frame>0` **143**（旧 v1 为 0）/ `shape`+`width` **0 处** / `circle`+`scale` **0 处** / 最紧 `s/词` **0.393** / 最短关键位停留 **4.900s** / 同屏主文案 max **3**。
> - **视觉语言系统**：母题 = 一把尺（轨 + 5 主刻度 @500ms/330px + 10 子刻度 @100ms/66px + 尺头，几何 13 镜逐字恒定）｜图形语法 **10 种**（刻度尺 / 同尺对照条 / 差量带 / 区间尺 / 样本刻度 / 账本轨 / 写面带+互斥标记 / 未收敛尾 / 星轨三环 / 事件流分路）｜运镜 `x` 11 处 + `scale` 14 处｜色双层语义（`#C2410C` 圆角=母题、方角 `rx=0`=差/劣/未收敛；`#F5A623`=改善）｜转场主手段 = 同元素延续（尺不动）。
> - **落盘清单**：`idea_v2.md` **80,161B / 618 行**（含 R4/R5/R6 三段修正登记）｜`scene.spec.json` **113,391B**｜`text_plan.md` **6,087B**（32 行，帧位 = `finalize_manifest_nodes` 回读）｜`render/scripts/gen_scene_spec_03.py` **58,285B**（幂等，内置 7 条结构自检 + S2 时序自检）｜`shots.md` 8,514B（13 镜 + 视觉主语列）｜`README.md` 4,710B｜`checks/README.md` 5,973B｜`idea.md` 5,387B（仅 1 行指针）｜`_archive_v1/` 8 件｜`_shared/engine/docs/INTERFACE.md` **171,986B**（append-only §15 + §16；引擎代码零改动）。
> - **本轮修掉 4 处真缺陷**：**D-1** `S2` 三块事件块 f0 即存在且 b/c 几何重合（f0 热带上就叠着两块）→ 改节点级 `start_frame=24/44/62` + `from` 含 `opacity:0`，时序自检 10 条 PASS；**D-2** `shots.md`/`idea_v2 §8.3(2)` 的「镜长−2」与 `text_plan` 4.900s 不符 → 权威值 **镜长−3**；**D-3** `idea_v2 §9.2`「节点最密 S6(13)/S11(17)」实为 §8.2「镜特有几何」列，实测 **S7 33 > S8 29 > S11 28 > S6 23** → 必须同批补渲 S7（否则按 S6/S11 定分片，S7 有超 300s 硬墙风险）；**D-4** `shape` 的 `anim.width` 静默无效（与 02 片独立实测同结论）→ INTERFACE §15 登记 + 可复算自检片段供 02/04/05–09 复用。
> - **未闭合（三值）**：① **成片未渲染**（`final/*.mp4` 不存在）⇒ **A3 = 未闭合**；② `§9.1` 八项观感 `当前不可判定`（`scale` 生长过程厚度偏薄 / 262 处归档点是否被读成第四环 / 引擎无 `stroke` 三环是否可辨 / `#2A2E36` 对比度 ≈1.45:1 / 48 号字密度 / S5 硬出现 / S2 两路无标签 / FAIL 是否同权）——渲了才能判；③ `§9.5` S7 刻度同色同悬待裁；④ `pre-fix` 快照缺失（部分轮次仅记 bytes，sha 未捕获）；⑤ 引擎侧是否加 `shape+anim.width` fail-loud 守卫**待人类裁**；⑥ `case_items_present.py` 的 idea 断言为 `idea.md` 硬路径，看不到 `idea_v2.md`（要机判须改 `prep/**`，登记待修）；⑦ **V2 未发生**——本轮人类批准的是**片级 idea**，**不是** V2 全量预算档位，二者不可混同。
> - **task_id 台账**：代表 A `ses_2bnhg4szeojwkjqymzle25zh`｜代表 B 首拉 `ses_iskkyd4nvvunnfkmm6udwldd`（`EUREKA_NOT_READY` 零产出，未计入表决）/ 续任 `ses_clstbrupqahay7rgjrqjzabm`｜定稿叶 `ses_5r2dpzlonuguiq7i7n6kynq5`｜落盘叶 S `ses_nuinvddrwd7uelbvslsb6hq6` / D `ses_c52xwhjraqasim5xgskllnqt` / E `ses_f7afkmfjvr7oujzmdxigyfk7`｜Homura `ses_5xh62agu2wuh5bpdp4pf4app`。
> - **接续入口（下一手按此推进，唯一权威见 `.eureka/.anchors/specs/eureka-promo-9films/STATE.md §四`）**：① **不要重做 idea**（`idea_v2.md` 已批，改 = 推翻已批准件须人类另批）；② **不要重建 spec**（要改就改生成脚本后重跑，**禁止手改 JSON**）；③ **下一步 = 渲染**：先单渲 **S6 / S11 / S7 三镜**取实测 fps（S7 是实测最密镜，必测）→ 定分片 → 整片渲染 → `ffprobe` 核 `h264 / 1920×1080 / 30fps / nb_frames=2490 / 83.0s` → 抽帧目视（S11 角标 + S13 署名必查）；④ 渲染须经 `test_reports/_harness/test_entry_adapter.py`，单次 ≤5min；⑤ `render/` 目前**只有 `scripts/`**，无 `plan.json`/`state.json`/分片台账，渲染装置须先建（01 片节奏可参考但**不得照抄分片数**：247 节点 ≫ 01）。
> - **协商留痕**：`.eureka/documents/20261212_模块0_03片idea视觉增强协商.md`（v2，含共识台账 / 逐方确认 / 人类裁决 / 落盘台账 / 解冻记录 / 4 处缺陷登记）；代表立场稿 8 件在 `宣传物料/03_对外_技术用户/idea_rework/`（R1×2 / R2×2 / R3×2 / R4×2）。

## 2026-12-12 · 01 片 idea 重做：三轮协商 + v1.1 提案落盘（主线程 G2 · 宣发支线 · 待人类裁）

> **G2**：人类 I-1 已裁「review 片的 idea 非常差，现在看起来就是纯文字播报……这个片的 idea 要重新想」。本轮按其执行：**双代表协商 → 提案落盘 → 双面独立复核 → v1.1**。**零制作动作**（不改 `idea.md` / `shots.md` / `text_plan.md` / `scene.spec.json` / `facts_map.md` / `final/**` / `render/**`；不调 API、不渲染）。**方法论同 06 片**（翁法罗斯之环 M4 + TSL + G0 逐节点召回；`lelouch-a` 创意侧 / `schneizel-b` 约束侧）——06 同路径已于本日 **7/7 机判 PASS + 人类批准新 idea**，说明该协商路径可走通。
> - **协商链（9 份产物，均在 `宣传物料/01_对内工程Review/prep/`）**：R1 独立立场 ×2（A 20,214 B / B 64,016 B）→ R2 交叉表态 ×2（A 42,093 / B 67,209，X-1~X-11）→ R3 分歧收敛 ×2（A 40,185 / B 49,065，Δ-1~Δ-4 **全收敛零死局**）→ 提案 v1（66,064）→ 双面独立复核 ×2（A 29,138 创意忠实度 / B 54,729 约束合规）→ **提案 v1.1（92,452 B / 859+ 行）** → 协同锚点 `DISCUSSION_ANCHOR_01_v1.md`（64,194 B / 301 行 / 九节 / 八节点召回齐 8 行）。
> - **新 idea =《一份不许划掉的账》**（三方向 A/B/C 中取 A 为主线，吸收 B、C 各一镜）：纵向累加账目栏，**全片唯一物理定律 = 行一旦落进栏里就不消失**；**9 镜 / 1800 帧 / 60.0s / 3 条读数真文字 / 覆盖 35.8% / 最紧 0.500 s-词 / ≈179 节点（推算，非机判）**；全片真文字 5 节点（主文案 3 + 品牌 1 + 署名 1）。
> - **病症诊断（旧版为何是播报体）**：**S-1** 画面信息量 ≡ 0（14 镜中 12 镜只有「短线重绘」装饰性重复，不编码信息）；**S-2** 五镜讲同一件事（同句式喂五次，无递进无因果）；**S-3**「未收敛」被降成并列字幕而非结构。⇒ 重做判据 = **拿掉全部文字后 ≥3 镜仍在说话、且说的不是同一件事**（A 自立的可证伪条件，已升格为正式判据 + B 的 M-1~M-4 机判代理）。
> - **装置真相（本轮源码级硬收获，与 02 片独立互证）**：① **折返不可渲**（单节点单 `anim`、`t` 钳制 [0,1] 单向）；② **断笔不可渲**（`width` 动画**只对 brand 生效**，shape/text 静默无效 → 渲染通过但视觉零变化；02 片亦独立实测同结论）；③ 竖线「生长」须降级为 y 滑入（`scale` 等比会同时变细变短）；④ 颜色动画不可（`fill` 不在 `ANIM_PROPS`）；⑤ **抖动/回弹/弯曲不可渲**（需往返 → 撞 `rhythm.md` 禁频闪）⇒ **方向 B《加载》被装置边界毙掉**。
> - **关键约束澄清**：01 是 **A 类纯代码 MG、零 AI 镜**（`case_spec_legal.py` 断言 `plate_shots == 0`）⇒ 原「U-1 是否允许 AI 底板」**不是价值裁而是工程约束，已撤回上呈**（改 B 类须改 `GROUP_CONTRACT.md §二` + 改断言 + 过 V2，三处均非本片写面）；F11 同屏主文案 ≤3 ⇒ **行内不写字**、全片真文字 ≤3 条（+ 品牌 + 署名）。
> - **双面复核结论**：约束侧 **E-1~E-7 全合规**（60.0s ≤ 90s 余量 30s／最紧 0.500 ≥ 0.3／35.8% 非约束／同屏峰值 1 ≤ 3）；创意侧判 **4 项走形** → v1.1 **10 项全修**（B 的 M-1~M-6 + A 的 4 项）。**M-2/M-3 前提已实读坐实**：`facts.md:15-20` FACT-001 **含「人类」**（N1 已补回「约 2,775 次**人类**决策」）；`facts.md:1177-1181` RULE-025 **要求保留**「child p95 仍 FAIL / 尾部未收敛」（N3 已恢复）。
> - **判据缺陷（真发现，非口径之争）**：禁域 B 旧正则（数字+量词）会**误抓本片全部事实口径**（`2,607 份` / `7,661 条` / `19 个` / `196 个`），不止 `775 次` 一条 ⇒ 已换 `B_FINAL` 进度语境四段式（A 主张「不改正则靠人工留痕」，**采 B 的实测方案**，A 的人工留痕作补充保留）。
> - **待人类裁 3 条（阻塞提案获批）**：**H-A/V-1（价值）** 牺牲精确读数上屏是否可接受（双方推荐 ② 保留 ≤3 条真文字）｜**H-B/V-2（观感）**「未收敛」呈现强度（双方推荐 ① 断笔不收）｜**H-C/V-3（观感）** 与 06 差异化是否足够（双方推荐 ① 接受声明）。另 1 条条件上呈 **V-4**（仅当金丝雀重标定后仍 BLOCKED 才需人类选：减密度／缩片长／申请豁免）。
> - **仍存未决（不阻塞提案审查）**：**`U-05` 合格镜 7 镜（A 判，S9「定格」撞 M-2）vs 8 镜（B 复核独立复算 S2–S9，未查 S9 的 M-2）**——均 ≥3，判据结论不变｜`U-06` **≈179 节点为推算非机判**（B 只复核过 v1 的 ≈157）。
> - **task_id 台账**：`lelouch-a` = `ses_ogsbmejbgbsn33d6znutanor`（R1→R2→R3→复核，四节点同一 child 续接）；`schneizel-b` = `ses_6whl35ajqhz2c2zyqt2w6fv5`（首轮 `TX_UNAVAILABLE` / `EUREKA_FENCING_STALE` **零落盘 → 续接同一 child 补完，非换手**；R1→R2→R3→复核）；写作叶 = `ses_nlfl2oqulwhhs3vhobo2kxpi`（提案 v1 → v1.1 同一 child）；锚点汇编叶 = `ses_znfrye46fkckurasnnlt6k3a`。
> - **未闭合**：提案仍是 **idea 提案**（非 storyboard、非 spec、非执行令）；3 条人类裁未裁 ⇒ **未获批准前零改动既有产物**；`U-05` / `U-06` 仍存；01 成片 `final/01_对内工程Review.mp4`（2,931,443 B）按 I-1 **不再作方向基准**，获批后须重渲。
> - **人类三条裁决（2026-12-12，已裁）**：**H-A = ⑤**（② 保留 ≤3 条真文字 + 明确接受「契约被切薄」）｜**H-B = 自由输入「直接取消这个点。这个点对于宣发口径没有意义」** ⇒ **「未收敛」整议题从 01 片撤掉**（断笔取消、N3 不上屏、四类承载降为三类；与 I-8 删 S12 同逻辑）｜**H-C = ①**（接受与 06 差异足够）。末问「无补充，按上述执行」。
> - **裁决执行 → v1.2 定稿**：`NEW_IDEA_PROPOSAL_01_v1.md` **121,312 B / 1,076 行**。改动 = R4 收口 27 处 + 父层 3 处 + 连带 6 处 + 定稿微修 4 处。**创意侧 R4 收口**：末镜改「镜头离开时账还在长」（落 2 行、不停半途）；红标行**留**（红=「抹不掉」痕迹语义 ≠ 断笔=「没做完」进度语义）但删「停住」一词 + S6 期间行数 20→21；**门槛④「≥1 镜承载边界未闭合」正式作废**；A **自认 R1 诊断偏了**（「把『必须展示失败项』当成诚实的必要条件，这是偏的」）→ 判撤掉后**更强更干净**。
> - **v1.2 数值（`prep_common.word_count` 实跑 + 逐镜加总）**：**8 镜 / 1800 帧（150+210+300+270+210+255+255+150，帧区间连续无间隙）/ 60.0s / 2 条读数真文字（+品牌+署名 = 4 节点）/ 覆盖率 29.2%（17.5÷60）/ 最紧 N1 = 12 词 ÷ 5.0s = 0.4167 s-词（下限 0.3，余量 0.1167）/ ≈155 节点（行 125·刻痕 15·其他 15；行数与刻痕数逐镜单调不减 ⇒ R1 的 M-5 「节点数与行永不消失冲突」已消解）**。
> - **`RULE-025` 跨片误用已更正（重要）**：原文主语是「**05 S8 角注**」（`facts.md:1179`），**不约束 01 片**；`NUM-022` 是「禁止写『性能全绿』」（不得说谎）**不是「必须展示」** ⇒ **01 删 N3 合规**。B 已自我更正（M-3 降级为可留残余、M-5 升级为已闭合）。
> - **v1.2 增量复核（约束侧）**：**F-1~F-7 全合规**（帧加总 1800 对／60.0s ≤ 90s／F11 峰值 1 ≤ 3／0.4167 ≥ 0.3／行与刻痕单调不减／S9 按引擎 `f_end=min(f_start+120,shot_end)` 品牌 5.0s + 署名 4.0s）；4 处必须修**已全修**（含**实质数值错**：最紧行 N2→**N1**、N1 词数 7→**12**——根因 = A 手算「7 词」对 v1.1/v1.2 两版都偏低、v1.2 改回「人类决策」后未重跑词数工具）。**可留残余 0 条新增**。
> - **仍存未决**：**`U-05` 合格镜 6 镜（S2–S7）** ≥3 成立，但**类别只剩 3 类（规模/口径/诚信）、零余量**；**若评审认为「规模」与「口径」属同一类 ⇒ 只剩 2 类 ⇒ A 案按自设判据不成立**（该失效路径**已原样写在 §11.4.b 明处**，未打补丁）｜**`Z-1` 可选补救**：本片现在一条性能都不讲，可选用正向性能事实（如 `root p50 ≈811ms`）替换 N3 位置——**本轮未采用**（人类说「取消这个点」，未说「换成正面」），须人类一句话点头才加。
> - **接续入口（更新）**：① 人类若点头 `Z-1`（加正向性能事实）→ 才动 §4/§5；② 否则按 v1.2 进制作层：**先写 `layout_probe.json` 跑 `case_spec_legal` 验装置可落** → 改 `storyboard` → 改 `scene.spec.json` → 回填 `text_plan`（补 `source_check` 列）→ 6 case 预跑 → 渲（`--shard-frames 30` + 2 片金丝雀，门 `child_rss_mb_max < 1000 MB`）。

## 2026-12-12 · 左侧栏会话二重投影修复（主线程 G2 · 模块0/8；代码已修 + out/ RC=0 + 独立复核 PASS；待人类重启活测）

> **G2**：人类指令「左侧栏新开会话会出现多出来一个 eureka 会话，点进去要么无法加载、要么与正在运行的会话一模一样；明显是二重投影，修复」。**首屏七字段大状态/阶段不变**（局部投影收敛，不宣称全局闭合）。变更档 = `.trae/documents/20261212_模块0_会话二重投影修复.md`；写面登记 = `cherry-write-surface.md` AZ 行。
> - **根因（live 实证）**：同一核会话双身份——UI 行（`session_*`，ks 先空）+ 核镜像出生行（name 回落 `eureka`，ks=ses_*，source=user/parent=null 命中 `isRootBirth` 写 workspace 目录）；回合末 `persistAgentSessionId` 只合并本地镜像行并 `syncRootSessionToDirectory(UI)`，**从不 tombstone 镜像目录行** → 目录同 ks 两活行。合并前点 eureka 行=同一会话（内容一模一样）；合并后镜像目录行成 orphan → `materializeDirectoryShadow` 仍打开同一核会话，核会话不可用则「无法加载」。活行可见污染 **12 组**（全表 1130 含 deleted=1 历史行，非可见口径）。
> - **修复（逐文件）**：`EurekaAgentService.ts` = `createKernelSession` 返回后立即 `bindKernelSessionMappingSafely`（复用/新建均幂等，失败 warn 不阻断）；`SessionService.ts` = 新增 `bindKernelSessionMapping`（镜像 holder 并入→重指 4 表→删→tombstone 其目录行；非镜像 fail-closed；ks+COALESCE(source)；孤儿父锚自愈；sync；同 ks 目录防御收敛）+ `repairWorkspaceDirectoryDuplicatesOnce`（每 workspace 一次；**仅组内有本地非镜像 owner 才收敛**；loser 仅本地镜像行；orphan 仅 ks 归属本地非镜像行才删；远端/fork/历史保留）；`SessionMessageService.persistAgentSessionId` 委托同一实现；`workspaceSessionDirectory.ts` 新增 `listAllLiveRootSessions` / `tombstoneRootSessions`（不动 UPSERT/排序）。
> - **验证**：实现叶 RED 4+1+3 failed → GREEN；独立验证叶（异主体）**13 passed + F40 adapter PASS**（child RSS 569.0MB<1024、avail 9750MB）；live DB 副本 dry-run（含 WAL/SHM）`1276 / 12 组 / 12 tombstone / 误删 0 / fork 保留 1213`；`electron-vite build` **RC=0**（out/main 14:26:50 含最终符号）；既有 failed（sessionDirectory:15 / e62:635 / e19:361）独立判**无关**（2026-12-10 根镜像写目录 / 测试内存表缺列）。
> - **task_id**：实现 `ses_d9732d26affems56srqWjNhxg7`；独立验证 `ses_d97239dacffemAtvPQj3hpENNc`。
> - **未闭合/残余（三值）**：① **需人类重启 Cherry** 加载新 out/main 后活测（新建会话首条 → 左侧仅 1 条、无多余 eureka、点击正常；首开目标 workspace 列表触发 repair → 原 12 组重复消失；fork/历史/治理子会话可见性不变）；② 活测前运行时生效 = **当前不可判定**；③ INFO：`bind` 防御收敛仍无条件同 ks tombstone（跨实例极端同核 id 复用理论风险，本轮未触发）；④ LOW：persist fail-closed 仍打 debug「Persisted…」、repair 在 owner 目录行缺失极端下理论退保留 1 orphan。
> - **接续入口**：人类重启 → 观察左侧列表 → 若仍有重复，取 `root_sessions`（deleted=0 同 ks 组）+ logs `workspace directory duplicate repair` 对账。

## 2026-12-12 · 委派续接与子会话可观测全面修复（主线程 G2 · 模块i · 待人类活测）

> **G2**：人类座测根因判定「父 agent 倾向重开 child 而非续接」→ 指令「五层都做，全面修复」。**五层 = 真值/机制/信息/工具/知识**；本批为代码级修复 + 红先证 + 独立复核，**未重启共享核/桥**。
> - **座测事实（取证）**：`ses_heb75wpvgshttcavtc7oabhc`（schneizel-b）05:03 起跑，05:07:34 被瞬态 `EUREKA_NOT_READY` 在 msg19 中途砍断并写 durable `failed/TX_UNAVAILABLE`；此时已 **26 msg / 186 parts / 763KB**。父收到只含错误码的失败结果、推断「零产出」并重开（"重派1"，prompt 写死「零产出」），人类 `user_interrupt` 打断；父后读 `/message`=763KB 证伪，`task(task_id=…)` 续接**同一 child 成功**（completed，同 child），R2–R4 全在该 child。
> - **根因五层**：① 真值层 = 在飞会话被瞬态可用性错误砍断（autoscaler busy-defer fail-open 已知，**源码已 fail-closed**；05:07 为旧核未加载 → 部署缺口）；② 机制层 = `_TASK_TRANSIENT_RESUME_CODES` 只含 `model_*`，漏 `TX_UNAVAILABLE`/`EUREKA_NOT_READY` → 自动续推不触发；③ 信息层 = `_child_terminal_failure` 无进度遥测；④ 工具层 = 无 child 观测工具（父需 netstat+HTTP 手查）；⑤ 知识层 = task 描述未说明「终态可续接、开新 run」，父误以为「终态续接=typed error」（实现实为开新 run）。
> - **已落地（`session/builtin_tools.py`）**：P1 `+TX_UNAVAILABLE/EUREKA_NOT_READY` + `_TASK_TRANSIENT_SOURCE_CODES` + `_is_transient_terminal`（兼看 `error_details.source_code`），`await_child_terminal` 终态分支改判、有界 3 次；P2 `_child_progress` + `progress/resumable/resume_hint`（add-only，诚实降级）；P3 新只读工具 `task_status`（owner 校验→typed forbidden、messages 单页 limit=200 有界、永不抛；登记 `_PRODUCTION_TOOL_NAMES`+spec+dispatch）；P4 task 静态/动态描述补「terminal child 可续接、开新 run、NOT rejected、优先续接」。
> - **真值层（P0）核验**：`aep/autoscaler.py::_busy_sessions_on` 已 fail-closed（`shrink_deferred:busy_unknown`）；`router._recover` 已二次探活（serviceable→不写 failed）；两测试合并 `23 passed`；**本批未改这两文件**。05:07 归因 = 旧核未加载 2026-12-10 autoscaler 修复的部署缺口（审计叶报告现役 23336 owner PID 17348 启动 2026-12-12 13:25:58，晚于修复 mtime）。
> - **验证**：实现叶红先证（改前 `14 failed` → 改后 `84 passed`，单轮<120s）；独立复核叶 `PASS_WITH_CAVEATS`——84 passed 复现、**突变抽验证明新测试非恒真**（helper 在→自动续推；patch 掉→直接 `task_failed`）、无本批越界写、`task_status` 安全有界；两处文档缺口已补并读回自证。
> - **变更档**：`20261212_模块i_委派续接与子会话可观测全面修复.md`（11,511 B；含真值层核验节）；0 字节空档 `20261210_模块i_EurekaProkaryon_委派续接最小修复.md` 已补为「现状契约说明」并声明非变更档（2,451 B）。
> - **task_id 台账**：WP-K 内核组级 lead = `ses_d974548a4ffeqF6a2WxYcyFoWB`（含 doc 补）；WP-T 真值层审计叶 = `ses_d9745228cffeqBjZcDJjlDurAU`；WP-V 独立复核叶 = `ses_d973cf6ceffe3n8Brj0RzWqNxD`。
> - **残余/待人类**：`elapsed_ms` 生产面常 None（frame 缺 `created_at_ms`，真值层域，未改 `execution.py`）；`task_status.resumable` 恒 True（归属通过即视为可续）；manual/settings `pool.scale()` 弱探针（`active_sessions==0`）登记不修；**部署缺口需人类决定是否/何时重启共享核**（本批不重启）。
> - **接续入口**：人类活测座签（父遇 child 瞬态失败应自动续推 / 见进度遥测 / 可 `task_status` 观察 / 优先续接而非重开）→ 通过则本批 program-level 闭合；若需补 `created_at_ms` / 弱探针 / 契约级 retryable 再起小项。

## 2026-12-12 · 02 片 idea 增强：人类裁决 + 7 件全量落盘（主线程 G2 · 宣发支线 · **可进制作**）

> **G2**：人类裁决（5 项）后执行全量落盘。**本轮零渲染、零 API、零成片**。
> - **人类裁决**（2026-12-12）：**① 文案 = A【保信息】15 句 / ~98 词**（加回「不能给自己打分」+「首字 ≈0.84s」，压短 3 句腾配额）｜**② H-1 = 采 S 案 + 亮度差 ≥0.04 门槛**（不采 L 全片光带）｜**③ H-2~H-5 打包按推荐**：H-2 缩放元素跨度按最终长边（实现为「长度变化量 `w·|Δs|`」）· H-3 放宽为「无连续 2 镜同动作 + 每动作 ≤5 镜」· H-4 全屏明暗计入画面在动（`S4`/`S14` 算）· H-5 `S14` 保持留白｜**④ H-6 = 授权回写 `promo_plan/02`**｜⑤ 无补充。
> - **落盘 7 件（全量重写）**：`scene.spec.json`（**33,815 B**；程序化生成 + 从磁盘读回 `normalize_spec` 复验 OK）、`text_plan.md`（3,628 B；由 manifest 实算回填，**F15 逐条一致 YES**）、`shots.md`（12,061 B；15 镜 + **坐标接力表** + 引擎硬限制 + **C-6 达标表**）、`idea.md`（11,653 B；新内核 + 五层杠杆 + T2 差异 + 八项取舍登记）、`README.md`（4,691 B）、`checks/README.md`（6,582 B；含 **C-1~C-6 人工核对表**）、`prep/STATUS.md`（9,837 B）。**另**：`promo_plan/02_对外_一般用户.md` §6.5 回写（**原文保留 + 标「已过期」**，新增 §6.5.1 回写版）；变更档 `.eureka/documents/20261212_模块0_02片idea增强与回写.md`（10,482 B）。
> - **新 idea《一个点走完全程》实测定稿参数**：**15 镜 / 2100 帧 / 70.00s**（上限 90s，余量 20.0s）/ **91 节点** / 17 文字节点（**15 shot + 2 fragment**）/ shot 文字 **15 条 / 94 词**（旧 19 条/149 词 ⇒ 条 −21%、词 −37%）/ **非文字节点带 anim 53-74 = 71.6%**（旧 **0/48**）/ **有效零文字镜 2 个**（`S3`/`S9`；`S15` 仅署名不计）/ **14 个镜边界接力残差 0.00px** / 单镜形状 ≤10 / `width` 动画 0 处 / 重复 `node_id` 0。
> - **机判自查（本地自算，非适配器正式运行）全过**：F9 最小 4.000s｜F8 最紧 `t_s13_01` **0.455 s/词**（旧 0.333，余量 +52%）｜F10 最小 4.000s｜F11-A max **2**｜F11-B max **1**｜layer 15 镜全 ≤3｜C-1 15/94 ✅｜C-2 71.6% ✅｜C-3 15/15 ✅｜**C-6 15/15** ✅。
> - **C-6 公式漏洞已修（本轮新发现）**：原 S 案 `span = dx + w`，当 `dx=0` 时会把**任何 ≥480px 宽的静态元素**判为达标（1920 宽全屏 scrim 平凡通过）⇒ 加前置条件「必须真有位移或缩放」，纯明暗改走「面积 ≥20%」独立通道。修后仍 15/15（`S4`/`S14` 走明暗通道，已如实标注）。
> - **技术推翻 ×3（均实跑取证，非转述）**：① **`width` 动画对 shape/text 静默无效**（`html.py::applyNode` 仅 brand 分支写 `style.width`）⇒ 全片禁用；② **多仿真镜在 `normalize_spec` 层合法**（S 实测推翻主持 V-4、L 复现、**主持实跑复现** `nodes=6 / DUP=badge-simulated::badge-*×2`）——但本片不该用（`S8` 撞 `SIM-024` 三字段、`S9` 撞 `SIM-001`）；③ **接力精度公式修正** `anim.duration_frames = (node_end−1) − (node_start+anim.start_frame)`（旧式「节点时长−1」只在 `start_frame=0` 成立）。
> - **仍未闭合（三值）**：① **纯 shape 渲染成本（91 节点/1080p）= 当前不可判定**（N-3 禁渲染；plate 读数不可外推）⇒ **制作前必须先跑 `cost`**；② **6 个 prep case 经适配器的正式运行 = 未做**（须 group lead 不过滤运行）；③ 接力残差 0.00px = **静态推算**，成片须抽帧比对（重点 `S1→S2`）；④ **两条改写句的逐字可回源性 = 未闭合**（`t_s2_01`「不能给自己打分」→`TERM-016`；`t_s4_01`「它只观察，不判决」→`RULE-010`）；⑤ 观感完全未验证（零渲染）；⑥ `S14` 留白按 H-5 保持，**最可能被判「还是没修饰」**，若不可接受须另起裁决，制作叶不得自行加元素。
> - **制作叶禁区（写进 `prep/STATUS.md §五`）**：不得改 `scene.spec.json` 的几何/帧位（会破坏接力表）；不得加元素救 `S14`；不得用 `width` 动画；不得用多仿真镜。
> - **task_id**：`lelouch-a` = `ses_ppqv5bwvosq27r7a3cc4vap4`（R1→R4 同一会话）；`schneizel-b` = `ses_rbx32ssnyds4l424uh3rdozq`（R1→R4 同一会话）。
> - **接续入口**：① 跑 `cost` → ② 按 `scene.spec.json` 渲染 2100 帧（`--shard-frames 30`，先 2 片金丝雀，门 `child_rss_mb_max < 1000 MB`）→ ③ 字幕肉眼复核（`t_s13_01` 0.455、`S1` 角标、`S15` 署名 4.0s、`S14` 留白）→ ④ 抽帧核 14 边界 → ⑤ `S3`/`S9` 盲读（C-4：异主体 + 题面冻结）→ ⑥ `ffprobe` 对账 → ⑦ 人类活测座签。

## 2026-12-12 · 02 片 idea 增强：协商定稿 + 新提案落盘（主线程 G2 · 宣发支线 · 待人类审查）

> **G2**：人类指令「现在 02 的 idea 有问题。我认为现在的视觉分镜太简单，不光没有任何视觉修饰，并且完全是文字播报。对整个 02 的 idea 进行增强。先充分讨论，然后形成一个新 idea，落盘，然后向我汇报，让我审查」。**本轮零制作动作**（不改 `idea.md` / `shots.md` / `text_plan.md` / `scene.spec.json` / `checks/**` / `prep/STATUS.md` / `promo_plan/**` / `_shared/**`；零 API、零渲染）。
> - **协商**：双代表（`lelouch-a` 创意侧 / `schneizel-b` 约束侧）经 **R1 独立立场 → R2 交叉表态 → R3 定稿 → R4 收口** 四轮，**同一会话续接**；锚点 = `宣传物料/02_对外_一般用户/prep/DISCUSSION_ANCHOR_02_v1.md`（33,497 B；K-1~K-14 共识 + H-1~H-6 呈裁）。8 份双方立场原文同目录 `R1_L`/`R1_S`/`R2_L`/`R2_S`/`R3_L`/`R3_S`/`R4_L`/`R4_S`。
> - **提案**：`宣传物料/02_对外_一般用户/prep/NEW_IDEA_PROPOSAL_02_v1.md`（34,466 B / 14 节 + 附 A/B）。**明确标注「是 idea 提案，不是 storyboard；未获人类批准前不改动任何既有产物」。**
> - **新 idea**：《一个点走完全程》——全片唯一高对比饱和主体（`circle r=9 #F5A623`）**跨 15 镜坐标接力**，每镜换一个身份（等待→睁眼→穿越→落地存档→端点→句号）；`dot` **永不放大**。**15 镜 / 2100 帧 / 70.00s**（上限 90s，余量 20s）；**零文字镜 3 个**（S3/S9/S11）；shot 文字 **13 条 / 92 词**（现片 19 条/149 词 ⇒ 条 −32%、词 −38%）；节点 89；单镜形状 ≤8。**14 个镜边界接力残差 0.00px**（软转场由「点的连续」造出，不靠硬切）。
> - **诊断（本轮最关键的认知修正）**：人类说「完全是文字播报」**不是字太多**，而是**画面承担 0% 信息**——现片 67 节点中**有动画的非文字节点 = 0/48**，镜内位移 ≥40px 的节点全片 1 个且是文字，`duration_frames` 全缺省（整镜匀速淡入、无中途事件）⇒ 判据必须考「画面独立承载信息」，只考「字变少」会假通过。
> - **技术推翻 ×3（双方各自独立 + 我实跑复现）**：① **`width` 动画对 shape/text 静默无效**（`html.py::applyNode` 仅 brand 分支写 `style.width`，spec 合法但渲染零变化 = 假闭合）⇒ 全片禁用；② **多仿真镜合法**（S 实测推翻我 V-4、L 复现、**我实跑复现**：`normalize OK / nodes=6 / DUP=badge-simulated::badge-*×2`；根因 `spec.py:531-533` 唯一性检查只收镜头节点自身 id，fragment 分支 `continue` 跳过）——但**本片不该用**（S8 撞 `SIM-024` 三字段、S9 撞 `SIM-001`）；③ **对齐式修正** `anim.duration_frames = (node_end−1) − (node_start+anim.start_frame)` ⇒ 末帧 `t=1.0` 恰好等于 `to`，零残差。
> - **双方各自撤回**（实测驱动，非妥协）：L 撤回 4 条（「唯一性可替代尺度」「成本最低」「错峰第一」「文字≤8 条」）；S 撤回 3 条（「多仿真镜未解锁」「区间错位=过程感首选」「**自己 R3 的 8% 面积阈值**」——自陈「未实测就给阈值，违反自算纪律」）。
> - **待人类裁 6 项（H-1~H-6，未决）**：**H-1 C-6 采不采/采哪案**（我自算实测：**S 案 11/15 达标**，不达标 S2/S4/S14/S15；**L 案 0/15**，需全片 +30 节点、全片亮度 ×1.52；我推荐 S 案 + 吸收 L 的 `dL≥0.04`，但**不代裁**）｜H-2 仅 scale 的 span 口径｜H-3「相邻 3 镜不同动词」严格 3-着色 vs 放宽｜H-4 全屏压暗是否计过程感（影响 15/15 vs 13/15）｜H-5 S14 留白 vs 加修饰｜H-6 剧本源陈旧化处置。
> - **未闭合（三值）**：**C-6 采不采 = 当前不可判定**（人类价值判断）；**纯 shape 渲染成本 = 当前不可判定**（缺 `cost` 实跑，N-3 禁渲染；plate 读数不可外推）；**L 的 15 镜自查「15/15 全过」/ 残差 0.00px = 未闭合**（单方读数，S 声明无 spec 无法核，我未复跑）；`t_s13_01` 13 词逐字回源 = 未闭合（现片既有争议面）。
> - **task_id**：`lelouch-a` = `ses_ppqv5bwvosq27r7a3cc4vap4`（R1→R4 同一会话）；`schneizel-b` = `ses_rbx32ssnyds4l424uh3rdozq`（R1→R4 同一会话）。
> - **接续入口**：人类裁 H-1~H-6 → 才可按提案改写 `scene.spec.json`（先写 `layout_probe.json` 跑 `case_spec_legal` 验可落）→ 回填 `text_plan` 的 facts → 其余件 → 6 case 预跑。**裁前本片停手。**

## 2026-12-12 · 06 片 idea 重做：全面落盘完成 + 7/7 机判 PASS（主线程 G2 · 宣发支线 · 待人类审查）

> **G2**：人类「06 的 idea 有问题 → 充分讨论 → 形成新 idea → 落盘 → 汇报审查」→ 讨论定稿（甲案）→ 人类「批准。全面落盘」→「更新好所有新的 idea 以及文档，到时候由主线程执行」。**本轮只落文档与 idea，未进制作层**（零真实 API 调用、零成片、零整片渲染）。
> - **协商**：双代表 `lelouch-a`（创意）/`schneizel-b`（约束）经 R1 独立立场 → R2 交叉表态 → R3 定稿 → R4 收口，**已收敛无未决分歧**。锚点 = `宣传物料/06_概念剧本_集团军集群/prep/DISCUSSION_ANCHOR_06_v1.md`（§九 共识 C-1~C-14 + 呈裁 H-1~H-4）。
> - **新 idea（人类已批准）= 甲案《同一张版面》**：一张摊在桌上的大版面（纸）+ 可移动字块 + **一只不属于主角的手**。内核「一堆稿子各自写得再快，也拼不出一张能印的版面；拼得出来的那张，每一栏都知道自己在等谁。」
> - **定稿参数**：**11 镜 / 1875 帧 / 62.5s**（上限 75s，余量 12.5s）｜AI 底板 6 镜（34.5s）+ 纯代码 5 镜（28.0s）｜仿真镜 **1**（S6 集群树 5.0s + 角标）｜文字节点 **9**（主文案 7 + 角标 1 + 署名 1）｜最紧 **0.3438 s/词**（S10）｜同屏主文案峰值 1｜字幕覆盖 **68.0%**（旧 94.20%）。
> - **落盘 9 件 + 2 件支撑**：`scene.spec.json`（重写）/`text_plan.md`（重写，9 行 manifest 回填）/`storyboard.md`（重写，含母题差异化「不做 matched cut」「无合流镜」+ 时长重算留痕 + F13 排除句 + 引擎三条硬限制 + `SIM-017` 弃用登记）/`api/PLAN.md`（6 个 AI 镜）/`api/COMMANDS.md`（6 条，6/6 带 `--dry-run`）/`README.md`/`checks/README.md`/`prep/STATUS.md`；另有 `prep/military_term_scan_06.py` 重写 + `prep/NEW_IDEA_PROPOSAL_06_v1.md`。
> - **机判（正式证据，经适配器）**：两轮复跑同结果 —— `run_id = 20261212T054448Z_37268`（首轮修红后）与 `run_id = 20261212T054832Z_35972`（README 措辞收口后终轮）→ **均 7/7 PASS**（6 组级 case + 军语扫描器），`verdict_conflict = 0`，`counts = {PASS:7,FAIL:0,BLOCKED:0,UNDECIDABLE:0}`，`avail_mb 7132.6`（门 6144），`wall_actual_total 4.83s / 4.24s`（墙 118s）。证据 = `test_reports/f40_test_adapter/runs/20261212T054448Z_37268/` 与 `.../20261212T054832Z_35972/`。**首轮两红已修**：`prep_spec_legal`「AI 底板镜数 6 ≠ 回归锚 7」→ 同步 `EXPECTED_PLATE_SHOTS["06"]` 7→6（**唯一组级改动，仅一个键**）；`prep_forbidden`「PLAN.md 9 行未登记」→ `prep/STATUS.md §禁区命中判读` 逐行逐串补齐。
> - **军事喻体被结构性替换（非换词）**：旧串全部撤下（「不是乌合之众，是集团军」/`Not a mob. An army.`/`in formation`/「整队归位」/「编队」/「你指挥，而不是被指挥」）；新 7 条主文案**逐条可回源且实读核验**：`TERM-022`×2 / `NUM-039`+`FACT-035`+`TERM-009` / `FACT-033` / `SIM-008`+`SIM-013`+`TERM-021` / `TERM-028` / `TERM-014`。军语扫描器 A 面三子面（上屏 / prompt 正文 / title·label）命中 **0**，路径子面 21 项**显式排除**（目录名组级冻结），红先证 6/6 触发。
> - **未闭合（三值）**：S6 5.0s 能否读出 4 leader / ≥5 层 = **当前不可判定**；AI 底板是否渲字形/军事残留 = **当前不可判定**（零真实调用、V2 未裁）；`SIM-017` = **登记弃用**（条件回退 `S6b` 3.0s → 65.5s/仿真 2）；旧 `raw/*.dryrun.json` **7 件已陈旧**（保留不删，待新前缀重跑）；`checks/README.md` **改前字节当前不可判定**（git 无 HEAD + 旧快照未收录 + 已覆盖，已如实登记不伪造）；`storyboard`/`api/**` 里旧 dryrun 与新 prompt 的 stale 关系待真跑阶段消除。
> - **待人类裁（4+1 项，仍未裁）**：H-1 仿真镜 1 vs 2｜H-2 `facts.md` 是否新增 1 条「版面/格」（须 G1 走 contract）｜H-3 军语词表口径三档｜H-4 回源粒度｜**目录名「不改名」**（双方一致推荐，但人类点名过「集团军」，须人类点头）。
> - **task_id**：`lelouch-a` = `ses_c2ueixwq4q5fukgsc74xnhog`；`schneizel-b` = `ses_heb75wpvgshttcavtc7oabhc`（首轮 `TX_UNAVAILABLE` 截断于 §A-18，**续接同一 child 补完**，非换手）；提案落盘叶 `ses_lzr2acs3mqvx354zercr2wry`；api 叶 `ses_f53uhw3hhnfxvwjipy57m4gh`；README/checks/STATUS 叶 `ses_e4r3w6a6j6g4rskdcen72xtw`；扫描器+快照叶 `ses_wjbt5vctyqtc2oqy2sozgon6`。
> - **变更档**：`.trae/documents/20261212_模块0_06片idea重做落盘.md`（含组级回归锚同步理由 + 首轮两红留痕 + 5 条经验）。
> - **接续入口（执行阶段 = 主线程）**：① 人类裁 H-1~H-4 + 目录名 → ② 需要时按 `api/COMMANDS.md` 去掉 `--dry-run` 真跑 6 个 AI 镜（前置 = V2 预算裁决 + 人类批准，≈¥17.3 估算）→ ③ 按 `scene.spec.json` 做 5 个纯代码镜 MG 合成 + 7 条主文案 → ④ S6 读树人工判读（不足则启用 `S6b`）→ ⑤ 全片渲染 + 抽帧异主体判读 → ⑥ 交人类。



> **G2**：人类指令「06 的 idea 有问题。先充分讨论，然后形成一个新 idea，落盘，然后向我汇报，让我审查」。**本轮零制作动作**（不改 `storyboard` / `text_plan` / `scene.spec.json` / `api/**` / `README` / `prep/STATUS` / `raw/**`；不调 API、不渲染）。
> - **协商**：双代表（`lelouch-a` 创意侧 / `schneizel-b` 约束侧）经 R1 独立立场 → R2 交叉表态 → R3 定稿 → R4 收口，**已收敛**（无未决分歧）。锚点 = `宣传物料/06_概念剧本_集团军集群/prep/DISCUSSION_ANCHOR_06_v1.md`（38,153 B；§九 共识 C-1~C-14 + 呈裁 H-1~H-4）。
> - **落盘**：`宣传物料/06_概念剧本_集团军集群/prep/NEW_IDEA_PROPOSAL_06_v1.md`（39,845 B / 406 行 / 14 节）。**明确标注「是 idea 提案，不是 storyboard；未获人类批准前不改动任何既有产物」。**
> - **新 idea**：甲案《同一张版面》——纸面母题（摊开的大版面 + 可移动字块 + 一只局外的手）；**默认 11 镜 / 1875 帧 / 62.5s**（上限 75s，余量 12.5s）；仿真镜 **1**（S6 集群树 5.0s + 角标）；主文案 **7 条**（旧版 19 条），字幕覆盖 ~68%（旧版 94.2%）；最紧 **0.344 s/词**（S10）。
> - **关键改判（军事喻体被结构性替换，非换词）**：口号「不是乌合之众，是集团军」/`army`/`in formation`/「整队归位」/「编队」**全部撤下**；新主口号「每一条委派，都写着验收。」（`TERM-022` 逐字含「委派」「验收」）、「这里未知。」（`SIM-008`+`SIM-013`+`TERM-021`）、CTA「没有契约，就不算委派」（`TERM-022`）、理由条「不符合人类意图，重新委派」（`FACT-033` 逐字）。
> - **上一轮「换词」为何不收敛（已实证）**：目录名在 `GROUP_CONTRACT.md §二` 逐字冻结 + `prep_common.py:50` 硬编码 → slug / title / 7 处 `plate.path` / COMMANDS 14 处路径永远含旧字眼；`military_term_scan_06.py` 引用不存在的 `MILITARY_TERM_MAP.md` 且断言需其登记 → **脚本自带不可满足条件**；SOFT 词表含「指挥」与 `TERM-012/023/027` 及 `forbidden.txt:29` 冻结定名**冲突**。
> - **待人类裁（5 项，未决）**：H-1 仿真镜 1 vs 2（+S6b 3.0s → 65.5s，保 `SIM-013`/`SIM-017`）｜H-2 `facts.md` 是否新增 1 条「版面/格」（须 G1 走 contract）｜H-3 军语词表三档｜目录名「不改名」（双方一致推荐，但须人类点头）｜H-4 回源粒度（建议仅对新写文字加 `source_check`）。
> - **未闭合（三值）**：S6 5.0s 内能否读出 4 leader/≥5 层 = **当前不可判定**（须 spec 落位后人工判读）；AI 底板是否渲字形/军事视觉残留 = **当前不可判定**（零真实调用、V2 未裁）；`SIM-017` 终止面在默认版 = **登记弃用**；旧版 A-9 已复算坐实（19/19 center、`x=960`、`anim` 16/19、y 186–900、字幕覆盖 1950/2070=94.20%）。
> - **task_id**：`lelouch-a` = `ses_c2ueixwq4q5fukgsc74xnhog`；`schneizel-b` = `ses_heb75wpvgshttcavtc7oabhc`（首轮 provider `TX_UNAVAILABLE` 截断于 §A-18，**经续接同一 child 补完**，非换手）；落盘叶 = `ses_lzr2acs3mqvx354zercr2wry`。
> - **接续入口**：人类裁决 H-1~H-4 + 目录名 → 才可按提案改写 `storyboard` / `scene.spec.json`（先写 `layout_probe.json` 跑 `case_spec_legal` 验甲案装置可落）→ manifest 回填 `text_plan` → 其余件 → 6 case 预跑。



> **G2**：人类指令「**先记录好所有问题，把我意图固定下来，而不是现在要你去动手做**」。**本轮零修复动作**（不改判据 / 不改文案 / 不重渲 / 不动片目录产物 / 不派制作叶）。
> 权威锁文件 = `.eureka/documents/20261212_模块0_宣发问题清单与人类意图锁定.md`（16,412 B；4 条意图重定向 + 4 条口径裁决 + 30 项问题台账 + 9 项待指令动作）。
> - **方向性重定向（最高优先，覆盖此前的口径打磨路线）**：**I-1** 01 片 idea「非常差、纯文字播报」→ **idea 重做**（非改动效）；**I-2** 「军队/集团军」字眼已实测会出问题 → **06 idea 重做，换措辞保留组织/集群意图**；**I-3/I-4** **上层不再纠结口径问题**（记录即止，资源转向片子本身）。
> - **本轮口径裁决（已定，不再讨论）**：**I-5** U1 画幅 = 接受 7:4 + `fit=cover` + `setsar=1`，用 05 首镜顺带复验、**不付费复测**；**I-6** U5 音轨 = 仅记录，具体片子具体分析；**I-7** C-2 = 接受 `forbidden.txt:82` 边界 + 文件内显式声明；**I-8** 01 片 S12「打包待办 · 长尾待收敛」**删除**（宣传片讲进度无意义）→ J1 逐字无源问题随之消解。
> - **本轮已完成但按新方向将部分作废**：01 成片（`final/01_对内工程Review.mp4` 2,931,443 B、63 分片 7 轮 PASS、BLOCK 48→0、混音 I=−16.02/TP=−2.65）**不再作方向基准**，idea 重做后须重渲；B 组 05–09 prompt 收紧（37 条 cjk=0/digits=0/排除句在场、raw 指纹 12/12、**零真实调用**）**有效保留**。
> - **D1 状态**：GN-004 两拉皆未产出；**异主体结论文档已产出**（`宣传物料/_shared/gn004_feedback/A1_first_film_observation_20261212.md` 41,702 B：硬阻断 **0** / SOFT_BLOCK **9** / 不可判定 **7**），但自述「不等于 GN-004 独立审查」→ **语义降级，人类是否采信待定**；`A1 → A2–A4` 门仍闭。
> - **待你指令的 9 项**（一件未做）：01 idea 重做 / 06 idea 重做 / 02–04 与 07–09 是否同病判定 / 02–04 编排启动 / V2 提呈 / current-note 净化（保守档已选未执行）/ `forbidden.txt` 边界注释 / 意图是否现在折入四锚 / D1 降级是否采信。
> - **task_id**：D1 结论文档叶 `ses_5az7cihpfurqhsrnnmusia32`；Homura v8+v8.1 `ses_clxp6br6kwxpz4xfkbuvucdk`。


## 2026-12-12 · eureka-promo-9films 制片推进 + Homura v8/v8.1 现状对齐（主线程 G2 · 宣发支线）

> **G2**：人类指令「继续推进 eureka-promo-9films；检查进度，全面动手，全面制片」+「拉起 Homura 执行现状对齐」。**首屏七字段已同步**（见上方 frontmatter）。四锚现状 = `.eureka/.anchors/specs/eureka-promo-9films/STATE.md`（**v8.1**；Homura 2026-12-12 写入，`anchor_validate` block=0 / verdict=PASS / 7 warn 全为既有 AH-MISSING；`purify_scan` contradictions=0）。变更档 = `.eureka/documents/20261212_模块0_锚点v8现状对齐.md`。
> - **A 组波次 1 · A1 成片（动作完成，闭合待验收）**：`宣传物料/01_对内工程Review/final/01_对内工程Review.mp4` 2,931,443 B / sha256 `6fc950338b7f1608eedc3568ab76d8863d705ff25fab35284efb63b360052d13`；ffprobe h264 / 1920×1080 / DAR 16:9 / 30fps / nb_frames 1890 / 63.000s（≤90s）。编排审计 BLOCK **48 → 0**（WARN 0 / INFO 7）；准备层 6/6 PASS（整轮不过滤）；**文字零改动**（`text_plan.md` sha256 `b14a39e2…9872` 前后一致）；63 分片（30 帧/片）7 轮全 PASS、DONE 63/63、残留帧 0；混音 `readback_final_mp4` **I=−16.02 LUFS / TP=−2.65 dBTP**；`text_manifest.json` 23 节点 / **无 `plates` 键** / CRLF 字节可复现（引擎导出未手改）；210 帧/片 = **BLOCKED**（`resource_rss_high` 1250.062 MB，峰值在编码阶段）。收口件 `A_GROUP_CLOSURE.md` + 试点结论 `PILOT_CONCLUSION.md` + 变更档 `20261212_模块0_A组01片MG制片.md`。
> - **B 组波次 1 · 05–09 prompt 收紧（动作完成，闭合待验收）**：37 条可执行行 **cjk=0 / digits=0 / 越界排除句逐字在场**（改前 0/37）；`problems` **67 → 0**；37 条 dry-run 全 `rc=0`/`ok`/`dry_run`/16:9/768P；`raw/` 指纹 **12/12 match** + `mp4=[]`（基线件零删除零覆盖）；key 扫描 641 文件 **hit=0**；准备层回归 6/6 PASS；收口前后五片 `api/**`+`raw/**` 59 件聚合 `ALL_AGG` 逐字相同。**零真实 API 调用**。收口件 `B_GROUP_CLOSURE.md` + 变更档 `20261212_模块0_B组05-09prompt收紧.md`。
> - **B0 真实样片（已在场）**：`宣传模块/out/b0_sample/raw/b0_s8_768p.mp4` 2,038,819 B；ffprobe **1344×768 = 7:4（非 16:9）** / 24fps / 158 帧 / 6.583s / SAR·DAR = null；AI 音轨 **mean −14.1 dB / max −0.5 dB（不静音）**。⇒ `spec.md §八` 旧描述「−42/−51 dBFS」与实测不符（**U5 待裁**）；画幅 7:4（**U1 待裁**）。
> - **D1（GN-004 观察 A1 首片）= 未闭合**：两次拉起均未产出结论文本（① `ses_h3lqmrvbmgrpqu6f3cvvwoy2` `EUREKA_NOT_READY` 瞬态、零落盘；② 无最终 assistant 文本、**无 ID 回传**）；但**观察产物在案** —— `宣传物料/_shared/gn004_feedback/{obs_a1_indep_verify.py, obs_a1_indep_readings_meta.json, obs_a1_indep_readings_pixel.json, frames_recheck/(10 PNG), _logs/(32 件)}`（mtime 12-12 05:22–05:24），**零 `.md` 结论文档**。⇒ **A1 → D1 → 放行 A2–A4 的门未打开**。（口径 = 观察实质已发生 + 结论陈述层缺失。）
> - **GN-004 独立复算的两条实质发现（待人类裁，不得据此改文案 / 改判据）**：**C-1** `j1.hard_unsupported_count=1` —— `t_s12_01`「打包待办 · 长尾待收敛」中「长尾待收敛」在 `RULE-012` / `NUM-022` 里**逐字无源**（缺「长」；`RULE-012` 只逐字允许「打包待办」，`NUM-022` 为「尾部未收敛」）；另 3 条 `soft_run_only`（`t_s4_01` / `t_s4_02` / `t_s13_02`，缺连接 / 修饰语）。定性 = **PARTIAL（语义有源 / 逐字无源，修辞文案）**，与 G 组独立盲复算「7 条 PARTIAL、0 条 UNSUPPORTED」同源；暴露 **J1 判据粒度未裁**（「点到条目」vs「逐字可回源」）。**C-2** `forbidden_scan.near_miss_normalized` —— `t_s11_01`「删掉「审查结论」字段」未命中（合法），但 `forbidden.txt:82` 为 `审查_结论`（**故意带下划线以不误伤该句**）⇒ 该表对「审查结论」不具拦截力 = **FC11 覆盖缺口**，非越界。
> - **Homura 净化判断**：`eureka-promo-9films` 族 = **SKIP**（互打 0 / R~ 0.7–30% / L_max ≤1051 <1500 / 改后 contradictions=0）；**`current-note.md` = MUST**（L_max 2390 承载现状 + 接续第一落点陈旧）；**`ANCHORSHISTORY.md` = SHOULD**（268–270 KB + L_max 2066）。**本轮未执行净化**（需人类选档：保守 / 激进）。
> - **task_id 台账**：A 组 lead `ses_ekv5vqqtdtcyki4v4jqe5sk5`（completed）+ 7 叶（L0 `ses_d3mxeptjgwxs7ia3uszh6xco` / L1 `ses_oaqc5lcxfygfotb26bxu4twd` / L2 `ses_fczepiagghv62xsdnnk5yb4m` / L3 `ses_fqpeml7w7neyt7ivdjeb5itc` / L4 `ses_tqpqegkye2e5jjaj3hsi6zwz` / L5 `ses_2ixxomffgtz62byzoyvribsy` / L6 `ses_4ljmtx3hqjf6qojet5wvw5v4`）；B 组两次失败（`ses_rvrxnlgyifmz5g7nnw4lpvih` `model_stream_incomplete` / `ses_z5vndbajffephrefzvwhgsca` `model_content_filtered`）+ 收口补齐叶 `ses_f7lvy6mezofjmpzz56h42b34`；D1 两次失败（`ses_h3lqmrvbmgrpqu6f3cvvwoy2` / **缺失**）；Homura `ses_clxp6br6kwxpz4xfkbuvucdk`（v8 + v8.1 同 ID 续接）。
> - **新失败类别（已入 `STATE.md §五`）**：① `model_content_filtered`（provider 内容审核，10.8s 即断）—— 处置 = 收口文档避免逐字罗列敏感词、改引用式表述；② GN-004 连续两拉未产出 —— 处置 = 换手降级为 `general` 异主体叶，**须登记语义降级**。
> - **未闭合 / 残余（三值）**：D1 结论层；V2 预算（未发生）；A2–A4 未放行；仅 01 有成片（02–04 / 05–09 无）；B0 U1 / U5 / U6；C-1 / C-2；既有 10 条（`FACT-008` / 08 9:16 / `+51.4%` / 片尾署名 0.3s 词豁免 / `04:158` 的 `NUM-` / `plate_pipeline --phase=main` 1024MB BLOCKED / 他支线互打 ×2（f42-tui-surface、f48-gui-tray-lifecycle）/ `.eureka/specs/` 草案区未同步 v8 / 再固定授权）。
> - **接续入口**：① 处置 D1 结论层（补齐 / 语义降级 / 挂起）→ ② V2 + U1/U5/C-1/C-2 呈裁 → ③ A2–A3 MG（照抄 A1 的 `--shard-frames 30` + 先 2 片金丝雀（门 `child_rss_mb_max < 1000 MB`）+ `plan.json` 冻结 + **不抬 RSS 门 / 不加特批**）/ A4 待 C2 结论 → ④ B 组波次 2（plate + 伪文字 + 母题差异化 + 08/09 判读）→ ⑤ D2 → V3。



## 2026-12-12 子会话模型归因与分段修复（单叶 + 独立复核；模块8 渲染层）

> **G2**：人类指令「修」。**修复**：子会话只读视图实时流误用全局 `agent.model` 贴头像、实时消息无 turnId 被 `turnCoalesce` 拆段。**改动（逐文件）**：`AgentSessionMessages.tsx`（读取既有 `getKernelSessionState` 的 `state/model/run_start_seq`，纠正实时 assistant 的 model；仅在同回合校验通过时补 `turnId`——opener user.seq > run_start_seq，任一不确定不补）、`AgentSessionMessages.r13d.test.tsx`（T4 model/provider、T5 正例、T6 自主回合负例）。**证据**：adapter `AX-final-r13d` PASS，6/6；child RSS 1329.1MB ≤2048、avail 7689.9MB ≥6144；RED（T6 未硬化误挂）`test_reports/f40_test_adapter/runs/r13d_hardening_red_29036_20261212T031631`，GREEN `...green_30128_20261212T031700`。**独立复核**：`ses_d9984e449ffei67rU7RSXUWmW6`（CAUTION→硬化后复跑 PASS；残余见下）。**task_id**：实现叶 `ses_d9991bbd4ffeoqvAvJP9qHAI5p`。**残余**：①子会话 Cherry 行 `model=''` 未修（外部 API/Scheduler 路径自愈重绑风险，需单独授权）；②`run_start_seq` 缺失时宁可不补 turnId（可能保留"多开一段"）；③browser 全组回归被资源门 BLOCKED（未提额，非产品红）。

## 2026-12-11 · fork 压缩语义与可用性加固（主线程 G2 · 模块i/16 + Cherry；代码已修 + 构建 RC=0 + 独立复核 PASS；待人类重启活测）

> **G2**：人类观察「fork 完后不能再次 fork；压缩后 fork 只剩用户输入、上下文全没；压缩摘要本身不能 fork」并要求全面 review + 波普尔之剑 + 同构/共性加固。**首屏七字段大状态/阶段不变**（局部 fork 语义/UI 修复，不宣称全局闭合）。变更档 = `.trae/documents/20261211_模块i_fork压缩语义与可用性加固.md`。用户裁决：压缩后 **混合有效上下文**（压缩点前 raw；压缩点后摘要+压缩后消息；摘要按钮=摘要+当前压缩后消息）；同消息重复 fork **保持幂等** + “再次分叉”显式新建；消息级 **exclusive（该消息之前）**。
> - **根因（已证实）**：① `seq < boundary` + assistant 的 boundary 取 part min seq → 选 assistant 只复制首条 user；② 空结果仍 201；③ `_FORK_COPY_TYPES` 不含 `session.compaction`，压缩后子会话无摘要；④ 摘要不是 Message，无入口；⑤ 确定性 request id 导致同消息重复 fork 回放同一 child；⑥ K 首版误设 `parentID=parent` → Cherry 归为 delegation child / 不进根列表 / 剥离 question（独立复核发现并回归修复）。
> - **修复**：核 boundary 改 `message.user/assistant` 事件 seq；raw/effective/full 三模式；`cmp_` summary target；空结果先判后建 400；busy/compacting 409；幂等预检校验 messageID；最新 model.selected；合成 compaction operation 读面。lineage 改 `parentID=None` + metadata `fork_parent_session_id/source_message_id/boundary_seq/mode`；router `parent_id=""`。GUI 摘要块 fork/再次分叉、无 boundary 顶部兜底、首条/未同步禁用、`forkFull` legacy 入口、nonce request id、错误/childId 提示、三语 i18n；**2026-12-12 01:40/13:04 现场补丁**：默认「分叉」改为 full（无 messageID，整会话有效上下文）；GUI 菜单移除 exclusive（底层 API / TUI 保留）。TUI 裸 `/fork` 无 messageID 全量；显式 `/fork <mid>` exclusive；空 child 错误。
> - **验证**：核 `test_session_fork` 28 + `test_compaction_redteam` 25 + `test_compaction` 13 + `test_fork_model_projection` 7 + 旁路 22 = **95 passed / 0 failed**；GUI renderer 纯逻辑 **84 passed**、renderer-browser **83 passed**、`electron-vite build` **RC=0**；TUI **562 passed / 1 ignored**；独立复核核 95/GUI 102/TUI 562 全绿，契约 1–10、12 PASS。
> - **live（kernel 重启后）**：`ses_a3s...` legacy compaction（operation_id=null）full fork 201 → child 合成 `cmp_` 摘要、`parentID=None`；`ses_4wy...` 压缩后 fork assistant `msg_fiu...` → child 2 条压缩后消息 + 摘要（无压缩前原文），再 fork child summary 201；`ses_bxw...` 首条 user fork 400 `fork target has no copyable history` 且 child 404（未创建）；Cherry `agents.db` fork child `parent_session_id=None/source=user/workspace_key=d:/eureka_agent`，`sessions.index.db` 已含行 → 根列表可见。
> - **task_id**：group `ses_d9d43b22bffe7DmNkiKdiBmgCB`；K `ses_d9d3c7e02ffeXKqfg7t5Y5Q1Wc`；G `ses_d9d3c31b7ffeDrsOyHXTDFWWRt`；T `ses_d9d3bf7beffeVG4tTPUu908320`；独立复核 `ses_d9d07fe57ffe7maD9mwVgWBmL4`。
> - **未闭合/残余（三值）**：① 人类需重启 Cherry 加载新 renderer/main（build 已更新）；② GUI 真实浏览器点击摘要块/再次分叉未做（纯逻辑/组件测试已覆盖）；③ legacy 已压缩会话无 applied summary 且无消息 → 400 属预期；④ `public/schema/terminal/**` 2026-12-11 改动属另一 terminal 线，不在本变更写面。
> - **接续入口**：重启 Cherry → 打开压缩会话 → 摘要块「分叉」/「再次分叉」；消息菜单「分叉」保持幂等、「再次分叉」新建；TUI 裸 `/fork` 为全量。

## 2026-12-10 · eureka-promo-9films 机械化准备完成（主线程 G2 · 宣发支线）

> **G2**：人类指令「继续推进 eureka-promo-9films；策略改变：先把机械化的任务全部完成，直至只剩下调用 api、动手制作 mg 动画之前为止，把所有准备工作做好」。**首屏七字段大状态/阶段不变**（宣发支线内部推进，不宣称闭合）。四锚现状 = `.eureka/.anchors/specs/eureka-promo-9films/STATE.md`（v7 机械化准备断面；Homura 2026-12-10 同步，anchor_validate `verdict=PASS/block=0`）。
> - **基线证据（G1/G2/G3/G4/A0 + C1/C2）**：G1 口径表 **195 条**（FACT45/NUM46/TERM28/SIM43/SIGN4/RULE29），断言 **7 pass / 2 registered / 0 fail** + 「删除条目必红」期望值断言；G2 引擎 FC2 六项证据齐备（冒烟 h264/1920×1080/DAR16:9、品牌几何 28 项 delta 0、字重比 4.40、`text_manifest`、分片续渲、≤5min 代码级墙），器械修复并抓到真缺陷 `-start_number`；G3 三首配乐 + 混音，`loudnorm` 双遍 **I=-16.00 / TP ≤ -3.72** 4/4 达标；G4 片段 + `endcard.md` + `rhythm.md`（三条文 3/3）+ 通道 B 真渲染（署名 **133 字符逐字**、角标 14 字）；A0 参考 **17 条**（T1 5/T2 4/T3 4/T4 4），URL **28/28** 通过；C1 改 11 处（`W1-β` 0 / `拍板` 0 / `2,775` 五处带 ≈+区间）；C2 回源命中 `人类关键剧本.md:41`（嵌套≥5）/`:43`（全树≥2min）。
> - **新增能力（H/K）**：引擎新增 **AI 底板 + 代码 overlay 合成**（`spec.shots[].plate`；透明 PNG + ffmpeg overlay；音轨默认 `-an`；manifest `plates[]` add-only；`INTERFACE.md §13` + `CONTRACT_plate_v1.md`）；修 **P0 多分片丢帧**（根因 = Chromium 对完全不透明帧省略 alpha → rgba/rgb24 混装 → filtergraph 重建后 overlay 静默丢帧；红 90→60 → 绿 90/90；回归 9/9 PASS）与 **P1** 帧数对齐。
> - **9 片准备包（D）**：`宣传物料/01_*…09_*/` **71 件齐备**（README / idea 或 storyboard / shots / text_plan / scene.spec / checks / prep 状态；05–09 另 `api/PLAN+COMMANDS`、`raw/`；08/09 另 `review/` 模板）；上片文字 **195 行 / 87 个 facts id / 差集 ∅**；时长 63/67/77.5/83s（01–04）与 60/69/65/66/58s（05–09）**全在 FC14 内**；停留/闪切/字幕速率 **0 违规**；9 份 spec 全过 `normalize_spec`（4 例 RED）。
> - **规模验证（M）**：1080p **600 帧 / 4 分片**，逐片 `expected==got`，总 `nb_frames 600 == total`，底板在场（灰度差 66.7 / 四角差 ≤1.49）、overlay 在场（ROI p99 212.8）；**60s@1080p 预算 = 3–5 片、总渲染 ≈321s、单次 ≤240s**。
> - **独立盲复算（G）**：27 条抽查 **20 SUPPORTED / 7 PARTIAL / 0 UNSUPPORTED**（PARTIAL 全为修辞文案，非无源）；时长/节奏 0 违规；署名逐字；9 份 spec 全过；抽 01 片 S8 真渲染 6 帧 ffprobe PASS；声场交付集 4/4 达标（**原始 wav 未归一，不得直接用**）。
> - **未闭合/残余（三值）**：① **B0 未跑**（`宣传模块/out/b0_sample/` 仅 dry-run/红先证件，无真实 mp4/json/`b0_report.md`）→ V2 无输入；② 9 片无 `final/*.mp4`、无成品 `text_manifest`、05–09 无真实 AI 原始件；③ FC11b 未判读；④ 待人类裁决：V2 预算档位（05–09 估算 ≈¥16–26/片）、`≥86` vs `≈79（74–86）`、署名模型 ID、A7 `#N` 判据歧义、片尾署名 0.3s/词 豁免、08 是否出 9:16、`+51.4%` 上片约束、plate 1080p 编码 RSS 1490–1580MB 超 §4.16 1GB 口径；⑤ 变更档 issue_id 与 C1/C2 双冲突；⑥ 多叶 `model_stream_stalled`（换手 + 拆包处置）。
> - **task_id 台账**：A `ses_6tktmqyoho7bmhs532tqslxe`；B `ses_wfnywifx464krw4rm7susefc`；C `ses_32axwva4oghx7bgy322rhtxs`；D `ses_pnj6rkz2fhworbpg3zezhkqg`；E `ses_zfmblbgnquw46f22jgsana7l`；F `ses_bpnxvj5odnwxvydl5sxdg4yu`；独立盲复算 `ses_xlrxuw7ehtpnc23wysnevebt`；H `ses_5kastkmvo3tfgcxyuo5j65s3`（超硬顶未终态）；J1 `ses_23mynuzrj4j4rb4lehetnm5q`；J2 `ses_hg6qkepmuzpckhptl2zga7yx`；I `ses_jna4ly62iwdpwolt7wngdn6s`；K-fix `ses_ktk4gxabtv2vf6vlr5bbdwcj`；M `ses_sz73tetzbl3wtrosoiskqby6`；N `ses_vmvaye3zysmyp6eff5yuewdt`；Homura `ses_tm3hs4nrm7cbuxotudune4p6`。
> - **接续入口**：V2 裁决 → B0 样片（1 镜 768P，`--dry-run` → 真跑，`raw/` 四件齐）→ 05–09 API 真跑（`api/COMMANDS.md`）→ 01–04 MG 编排渲染（`prep/render_entry.md`；1080p plate 3–5 片/60s）→ 08/09 异主体 FC11b 判读 → D2 盲复算 → V3 签收 → 主线程 G2 closeout。

## 2026-12-10 · 投影鲁棒性加固程序（GUI↔TUI 共用投影地基；group lead · 模块0/i/16 + cherry；代码已合流 + 构建通过 + 独立验证 PASS + 重启 live 数据层 PASS）

> **G2**：人类裁决「鲁棒性为一等目标；GUI/TUI 是投影两侧共享稳定 id 地基；授权杀实例重启；#1 读侧全面授权」。**首屏七字段大状态/阶段不变**（局部投影地基加固，非架构重写）。基线契约 = `.trae/documents/20261210_模块0_投影鲁棒性基线.md`（INV-1..INV-8）；收口 = `.trae/documents/20261210_模块0_投影鲁棒性加固收口.md`。
> - **基线（先于实现冻结）**：权威源=核 per-aggregate `seq`；投影只单调归约+非盲 REPLACE；快照带版本且不低于水印才应用；显式 `turnId`（回合开跑 user 的 message_id）断回合，弃「相邻 assistant」启发式；单一写仲裁；失败三值分离；顺序无关幂等。补丁移除表（相邻折叠/同签名跳过/2s 轮询/optimisticProtect）。
> - **P1（modules）**：`u0_kernel_adapter.py:116-121/2063-2067/2213-2218` 透传 message `seq`；`u0_http_bridge.py:462-480/8992-9002/9389` 历史响应顶层 `projectionSeq`（=max seq，空→0）。审计确认核已具备 message.seq/part_id/watermark 单调（`query.py` 未改）。
> - **P2（cherry）**：`newMessage.ts:140-263` 单调版本门+非盲差集+保留乐观 user；`turnCoalesce.ts:90-142` 按 turnId 分组；`messageThunk.ts:2066/2112-2165` 版本+status+块序幂等；`EurekaAgentService.ts:3514-3526/3570/3666-3710/3994-4005` 信封 projectionSeq + 回合 turnId/seq；`AgentMessageDataSource.ts:99/277/295/315/656` 透传。
> - **P3（modules/16）**：`transcript.rs` R1 匿名不折叠真实 id、R2 settle stale 守卫；`cargo test` 543 passed/0 failed/1 ignored（改前 4 RED）。
> - **验证**：P1 9 例 + P2 新+回归 renderer 58/9 files（red-first 4 例改前 RED）+ 独立验证叶（不复用实现者）INV-1/2/3/4/5/7/8 PASS、INV-6 CAVEAT、故障注入全 PASS。既有无头 flaky（r12b×3/f17r4/upcProjection）独立判为无关（无 git 基线→绝对 pre-existing 不可判定）。
> - **P4（已执行）**：`electron-vite build` EXIT 0（out/main 19:55 重建）；`repair_sessions_index.py --apply`（修 WAL 安全备份）备份 `sessions.index.db.bak.20261210-195807`，墓碑 8298 污染（1222 真实根保留，可撤）；按 PID 树重启 preview（kernel 23336 未动存活）；重启后 pid kernel 13556 / bridge 12872 / electron 39168。**live 数据层 PASS**：桥 history `projectionSeq=1110`+逐条 seq；座签会话 5/5 user 带正文（parts 形恢复）；root_sessions 8299 墓碑/1222 存活（无目录独有污染）。
> - **task_id**：P1 `ses_da054b9f7ffeT9CMNNhaNFsn9g`；P2 `ses_da054754cffeeiIbweW5BMKKdf`；P3 `ses_da05449fbffe76i4OGFvkvjhDR`；独立验证 `ses_da03d7548ffe4rmh4UhMyLKzaJ`。
> - **未闭合/残余（三值）**：① INV-6 全量事件溯源单归约器 = deferred（live 文本流仍独立 reducer）；② GUI 视觉确认需人类目视（preview 无 CDP）；③ reducer `source===undefined` 空载荷仍清空（依赖调用方纪律）；④ TUI P3 变更 exe 未 `cargo build --release`（源码+测试已绿）。
> - **接续入口**：人类打开 eureka GUI 目视——左侧仅真实根会话（无 GN-004/Homura/fork 幽灵）、点开历史用户消息可见、无上下闪滚/重复/旧内容闪入；TUI 下次启动前 `cargo build --release`（模块16）。

## 2026-12-10 · task 可选续接（task_id）最小修复：模型可见暴露 + 核内复用同一 child（主线程 G2 · 模块i/模块0；代码已修 + 复核 PASS + live PASS）

> **G2**：人类「批准。全面追加修复」——在 eureka 产品运行时暴露"task 可选续接"：模型看得见 task_id、内核真的复用同一 child，默认仍新建、不逼复用；rules 只做最小自洽。**首屏七字段大状态/阶段不变**（局部工具面 + 文本修复，不宣称全局闭合）。变更档 = `.trae/documents/20261210_模块i_EurekaProkaryon_委派续接最小修复.md`。
> - **根因（已证实）**：① Prokaryon `task` schema 无 `task_id`，`_run_task` 无条件 `create_session`，额外 `task_id` 被静默忽略；② 结果只回 `child_session_id`，task 描述无续接提示；③ `.eureka/rules/rules-7-a/b` 与 `.opencode` 字节相同（opencode 口径），规则写"task_id 续接"但实现不支持；④ 动态 `_task_tool_spec()` 会覆盖 base 描述（复核发现）。
> - **修复（逐文件）**：`builtin_tools.py` task 增可选 `task_id`（描述=上次 `child_session_id`）；`_run_task` 增复用分支（`state` → 父归属校验 → `prompt(existing)` → 同步等待/异步登记；非法/不存在/跨父均 typed error，不静默新建）；成功/异步/错误 content 统一加 `task_id` 别名；修 `_task_tool_spec` 保留续接描述。`prompt_assembly.py` 委派 hint 加"传 task_id 可续接"；`council_discipline.py` 加"后续节点可传 task_id 续接代表（可选）"；rules-7-a 加返回形态注、rules-7-b §五-5 改"续接可选"（双本同批、MD5 一致）。
> - **验证（通道 A）**：`test_task_resume.py` 9 例（续接/新建回归/不存在/空串/终态/异步/动态 spec/跨父 forbidden/非驻留 adopt）；`test_task_resume + test_task_bash + test_task_child_error_passthrough + test_tool_specs_discoverability` = **51 passed**；`test_prompt_segments` = **37 passed/16 skipped**；`test_prompt_assembly_system_hint` = **20 passed**；rules 双本 MD5 一致。独立复核叶 **无阻断、建议合流**，另以真实 ExecutionService 验证跨父/root=forbidden、同父/非驻留=复用同一 child。
> - **未闭合/残余（三值）**：① **live 已验证 PASS**（2026-12-10 人类执行）：步骤2 同一 child `ses_t52hywr5wbqxa3zf5nlwaap4` 回显 nonce `EK-7F3A9C21`；步骤3 新 child `ses_z4kdy6mlm3seseyb4yfthzps` 回 UNKNOWN；task_id 暴露可见。MDLT 正式案未跑。② busy child 续接（默认 steer/queue）未单测；③ 多 shard 跨 shard 续接未验证（依赖既有 adopt/lease）；④ child terminal 但无最终文本走 `_error` 不带 child id（pre-existing，未动）。
> - **task_id 台账**：实现 `ses_da0ac3f07ffet2Uwa6yfVj7c1d`（3 段）；rules `ses_da0ac248bffe1FCFIZmAtLymHE`；提示词 `ses_da0ac0d64ffe1rTVsCOCF8424L`；独立复核 `ses_da0a4b872ffeP60auj6XcQjAGh`。
> - **接续入口**：重启 Prokaryon/实例（或 app）后活测——父会话 task 建 child → 第二个 task 带 `task_id`（= 上次 `child_session_id`）→ 确认仍是同一 child 且保留前序 messages/tool outputs；不传 task_id 则新 child。若异常，查 `task_resume_not_found/forbidden/failed` typed error 与 child session 事件。

---

## 2026-12-10 · 「委派 subagent 偶发已完成但 UI 仍进行中、刷新才正确」修复：自然完成补发权威终态帧 + 跨源单帧 + 词表双镜像（主线程 G2 · 模块0）

> **G2**：人类指令「委派 subagent 后偶发 subagent 已返回内容并完成，但 UI 仍显示进行中；刷新后正确；GUI/TUI 对 session/subagent 运行态显示不幂等；波普尔之剑定位并修复」。人类裁决：修复路线 = A 主修（A1+A2+A3）；写面独占；批准扩展 `cherry-write-surface.md`。**首屏七字段大状态/阶段不变**（局部运行态投影修复，非架构变更）。变更档 = `.trae/documents/20261210_模块0_subagent运行态幂等修复.md`；根因包 = `test_reports/subagent_state_idempotence_20261210/INVESTIGATION_ROOT_CAUSE.md`；复验 = `test_reports/subagent_state_idempotence_20261210/verify/VERDICT_FINAL.md`。
> - **根因（已证实，机制层）**：自然完成的 subagent **从不发权威终态帧**（`natural-settle` 仅类型联合；6 发射点全 stop/cascade）；直播终态唯一实时通道 = 父会话 `subagent-finish`（绑定父视图挂载 + 块配对，未配对进孤儿缓冲不结算）⇒ 事件流断档/未订阅/未配对时 registry 停在 running/settling → UI「进行中」；刷新走核 HTTP 真值 + GetHistory + 空 registry 默认非运行 ⇒ 刷新总对。伴生：stop 终态帧 dedup 键 `child+terminal` ⇒ 同 child 可 failed+cancelled 双发；自愈反查词表缺 completed/done/cancelled/interrupted。TUI「进行N」经查为工具态计数、非子会话运行态；本轮修复面 = GUI 运行态投影（TUI 不受同一面影响）。
> - **修复（A 主修，逐文件）**：A1 子会话常驻 relay（`registerChildRelay`）补自然终态观测，单点发 `cause='natural-settle'` 权威帧（completed→succeeded；failed/error*→failed；停止 reason 不发）；A2 幂等键改 per-child run epoch（同 run 跨 natural/stop/cascade first-wins 恰一帧，不同 run 放行）；A3 双镜像 `mapMadokaStatus` 补 9 token（`human_approved/dispatching/executing→running`、`rejected→cancelled`、`cancelled/execution_cancelled/interrupted→cancelled`、`completed/done→succeeded`；词表外 fail-closed）。写面：`cherry-write-surface.md` 追加 AU 组（`channels/subagentState.ts` + 测试；其余在册核对不重复）。
> - **验证**：红先证（A1 改前 0 帧 / A2X 正反双向 2 帧 / A3 改前 null → 绿）；独立验证叶盲复算 **PASS（主不变量闭合）+ 低风险 CAVEAT**；回归 terminalFrame 19/20（唯一 failed=KB-2b 改前既有）、main 30/30、renderer 110/110（A3 62 + 回归 48）；typecheck:node 无改动文件新错；越界零违规（仅 6 个 AU 登记文件）。
> - **未闭合/残余（三值）**：① epoch 新 run 判别无 seq/event-id 去重——重放/乱序下会误 bump（同 run 双帧）或无 busy 时漏帧；当前不可判定/低风险（桥注释指向 SSE 不重放），建议后续加 seq/单调守卫；② kernel-only 子会话无 cherry relay ⇒ 自然完成不观测（设计覆盖缺口，已登记）；③ KB-2b 改前既有；④ web typecheck 未跑；⑤ **真实 GUI 活测未做**——主进程/渲染层改动需重启 app（或重建）才加载。
> - **task_id 台账**：调查 lead `ses_da1b6fbb2ffeZgB4bpgCGjXUHy`；Leaf A `ses_da1b4b11cffekcm7h21f7nHy7y`；Leaf B `ses_da1b4711bffeZ4fjjsGFahHmJz`；修复 lead `ses_da1770f8fffeJuBhXvEyC2Fbgh`；独立验证 `ses_da162e4a6ffe1k2uJMuyrWosLU`。
> - **接续入口**：人类重启/重建 app → 委派一个 subagent，等待其自然完成 → 观察任务卡/委派区/集群树是否实时转「已完成」（不再需刷新）；再刷新确认一致；会话复用第二 run 再验一次（防漏帧）；若仍卡 running，取 `app.2026-12-10*.log` 中 `F20 terminal frame emitted/consumed` 与 `agents.db` 对账。

---

## 2026-12-10 · 重启后旧回合闪入/重复渲染 + 子代理派发后停住（主线程 G2 · 模块0/8；代码已修 + 独立复核 PASS，待重建重启活测）

> **G2**：人类现场「重启 eureka 后再次输入指令，上回合内容闪到本次回复之上；正确运行后主 UI 流仍重复渲染；subagent 派发后停了，无法判断是 UI 没显示还是确实没产出」。**首屏七字段大状态/阶段不变**（局部回合终态与呈现链修复；不宣称全局闭合）。事故现场 = `2026-12-10 11:01–11:16`，当前进程仍为 11:04 旧构建。
> - **根因（三处，已证实）**：① **C 父回合陈旧终态**：核复用会话发新 prompt 时重放上一 run 的 `session.terminal(interrupted)`；`subscribeTurn` 缺 per-run seq 基线守卫 → 新回合 ~40ms 被误判失败，父回合摘监听，子代理已派发却无人收口（11:09 四子会话无 `POST /prompt`，11:12 被 stop 级联 cancelled）。② **A 呈现重放**：`liveTurnStallMerge` 对“首个已 present 块之前”的缺失块 `insertAt=0` 头部前插（旧回合块闪到新回复头）；重启首挂载 `hasSynced=false` 时 RELEASE REPLACE 也可冲掉乐观回合。③ **B 登记竞态**：`isUniqueConstraintError` 只查顶层 code/message，未沿 drizzle `.cause` 识别 `LibsqlError` → 唯一冲突兜底不触发，`kernel mirror birth registration failed` 只 warn 丢行。
> - **修复（逐文件）**：C `EurekaAgentService.ts:2287-2295/2450-2467/2676+` 捕获基线 + `seq<=baseline` 忽略旧 terminal；复用分支订阅前 canonical `/state` 取 terminal.seq，不可达有界失败关闭。A `liveTurnStallMerge.ts:214` 前插守卫 + `kernelSnapshotDecision.ts`（`!hasSynced∧turnInProgress→merge`）+ `optimisticTurnProtect.ts` / `messageThunk.ts:2117-2144` 应用层保护。B `SessionService.ts:60-79` cause 链识别（unique code/extendedCode/rawCode 2067/message）。
> - **验证（独立复核 PASS）**：三处独立复跑 **88 passed / 10 files**（main 52 / renderer 23 / browser 13），0 failed；红先证均成立（C 消融复用门控 → 旧 terminal 秒杀；A 改回旧决策 → `runStallMerge=0`；M1 关保护 → 乐观 user 丢失）。变更档 = `20261210_模块0_终态丢失与重渲染事故取证.md`、`20261210_模块8_回合重放与重复渲染修复.md`、`20261210_模块0_子代理登记竞态与停住修复.md`、`20261210_模块0_父终态后子代理未投递修复.md`、`20261210_模块0_三处修复独立复核.md`。
> - **运行态**：源码已修，但当前 GUI/主进程仍是 11:04 旧构建；**需重建 `out/` 并重启 Eureka app** 才生效。共享核/桥**无需重启**（C 守卫在主进程；B/A 不依赖核改动）。
> - **未闭合/残余（三值）**：① 核侧仍会重放旧 terminal（客户端守卫已封堵；核侧按 run/generation 过滤需共享面重启窗口，未做）；② C `resolved:true && seq:null` 仅剩 rm_terminal 投影滞后窄窗；③ A `runStallMerge` thunk 本体无集成测试（组件/纯函数已测）；④ R9 P0 `cancelled→failed` 投影分叉非本次因果，建议单点收敛；⑤ 既有 flaky `messageThunk.f17r4/r12b`、`terminalFrame KB-2b:4096` 与 timing P0-3 灰度非本次引入。
> - **task_id**：A `ses_da1fa55e5ffe3l6dLpdI8Lxt23`（3 段）；B `ses_da1edce83ffeevDdYDJI8ezqQ2`；C `ses_da1e1889bffemNdvX5oQMqTWqB`（2 段）；独立复核 `ses_da1caae11ffe5A3Tj1HUA7rSGc`（2 轮）。
> - **接续入口**：重建/重启后复跑「重启 → 首挂载 → 立即发指令 → subagent 派发 → 叶返回 → 父继续」；观察旧内容不再前插、主 UI 流无重复、子代理有 `POST /prompt` 且终态收敛。

## 2026-12-10 · 会话/话题命名稳定 + 首轮问答命名（主线程 G2 · 模块0；代码已合流，待人类活测）

> **G2**：人类现场「现在重命名出来的话题名很奇怪；发生过重命名（不管自动还是手动）后不应再有任何情况自动再次重命名，session 命名应稳定」。人类裁决：命名输入改「首轮问答」；历史坏名只修以后、不做迁移。**首屏七字段大状态/阶段不变**（局部命名链行为修复）。变更档 = `.trae/documents/20261210_模块0_会话命名稳定与首轮命名.md`；写面 = `cherry-write-surface.md` P/H 行列名文件。
> - **根因（已证实）**：① `messageThunk.renameAgentSessionIfNeeded` 每轮回复后调用且无「已命名即冻结」门（仅判生成名≠当前名就写回）→ 名字随对话漂移；② `useTopic.autoRenameTopic` 关闭 AI 命名分支每轮无条件覆盖话题名，LLM 分支手动「生成话题名」后 `isNameManuallyEdited` 仍 false，稳定性依赖隐式条件；③ 命名输入取最后 5 条消息，名字受后续对话干扰。
> - **修复（逐文件）**：`sessionNaming.ts` 新增 `isPlaceholderSessionName` / `selectNamingContext`（首轮问答）/ `shouldAttemptAutoRename`，占位形态（eureka/默认话题/New|Child session/fork #n 等）入校验器；`messageThunk.ts` 占位门前置（force 绕过，已命名不再白拉消息）+ 首轮问答；`useTopic.ts` 两分支统一占位门、关闭分支过校验器、降级名写入前复验；`Topics.tsx` 手动「生成话题名」成功即置 `isNameManuallyEdited=true`（人类命名主权）；不改 `ApiService` 取窗（调用点先筛）。
> - **验证**：`sessionNaming.test.ts` **45 passed**（红先证含行为红与平凡红区分）；tsgo 改动文件 **0 条新诊断**（余 4 条既有无关基线）；GN-004 独立观察 **CAUTION-PASS 无硬阻断**（5 警示：已修 3、已说明 1、保留边缘 1）。
> - **未闭合/残余（三值）**：① **通道 B / MDLT 真实 UI 活测未跑** → 端到端「命名后不再改名」**当前不可判定**；renderer 改动需重新构建/重启 GUI 才生效。② 历史坏名（`eureka`、`未命名: 子任务 1: : 子任务 1`、`fork #1 (fork #1)` 等）按裁决不迁移、原样保留。③ 人工把名字编辑成占位值（如 eureka）属极端边缘，未特判。
> - **task_id**：实现叶 `ses_da1c7de2bffeCzGnnxFy1m7f1E`（含 2 轮回修）；独立观察 GN-004 `ses_da1c25d2bffeHzV2tvIxGYC80C`。
> - **接续入口**：重新构建/重启 GUI 后活测——同一 agent 会话连续多轮对话（第一轮后名字应固定不再变）；手动「生成话题名」后再对话（应不再变）；chatbox 话题同样验证；若仍变，取 `app.2026-12-10*.log` 的 `agent session naming degraded` / `chat topic naming degraded` 与 agents.db `sessions.name` 对账。

## 2026-12-10 · 全支线闭合与锚点净化（主线程 G2 · 模块0）

> **G2**：人类指令「锚点净化。现在所有支线，除了黄金基线这一支线外，使得全部支线闭合。现在已经进入人类活测座签及最后装修阶段」。本回合人类裁决：除黄金基线支线、eureka 宣发支线外全部闭合；黄金基线仅 `f24-golden-baseline` 活动（`f24-beta-final-freeze` 子线保留）；残余视作人类裁决通过、进入活测座签；收敛深度 = 激进档。
> - **范围**：`.trae/specs` 90 目录 = 22 已桩（前波次）+ **47 折叠**（本批）+ 3 空目录登记 + 2 豁免（f24-golden / f24-beta）。**REMAINING_FULL=0**（豁免除外）。
> - **交付**：每族冻结到 `archive/anchors/branches/<family>/`（逐族 `_SHA256_manifest.json` + `FROZEN.md`）；顶层锚点文件（spec/topology/tasks/checklist/note）改指针桩；非 md 证据原位不动。
> - **对账（脚本复算）**：47 族 / 归档 md **773** 件 / sha256+bytes **773/773 命中** / 失配 0 / 缺失 0；指针桩链接 OK **213** / BAD **0**。
> - **豁免**：`f24-golden-baseline`、`f24-beta-final-freeze`（黄金基线）；`eureka-promo-9films`、`mmx-media-adapters`（宣发）。
> - **台账**：`ANCHORSHISTORY.md §七-10`（47 行 + 残余/复开口径）。
> - **改前快照**：`.trae/documents/archive/anchors/purification_20261210/`（current-note / ANCHORSHISTORY / AGENTS / README）。
> - **未闭合**：`.eureka/specs` 产品侧任务闭合（固定锚经 Homura 协议）；`verify_routing` 全仓复跑；GN-004 独立观察（资源门限制）。
> - **接续入口**：人类活测座签——按 `status_open` 的「活测座签/最后装修项」逐项签收；活动支线仅黄金基线与宣发。

## 2026-12-10 · 左侧会话拖动排序被运行事件闪回旧顺序修复（主线程 G2 · 模块0；代码已合流，待人类活测）

> **G2**：人类现场「拖动左侧会话顺序（如把某会话拉到前面），当另一个会话运行后左侧栏闪回旧顺序；期望拖动可调整顺序、活跃会话更新并弹到最上方」。**首屏七字段大状态/阶段不变**（局部会话列表排序源修复）。变更档 = `.trae/documents/20261210_模块0_会话列表排序持久化修复.md`；写面 = `cherry-write-surface.md` AT 行。
> - **根因（已证实）**：会话目录架构后列表默认源 = workspace 目录 `root_sessions`（`ORDER BY created_at DESC`）；拖动 `reorderSessions` 只写本地 `agents.db.sessions.sort_order`，目录无 sort_order 列 → 运行事件 `broadcastSessionChanged`/`broadcastSessionsListChanged` 触发 `useSessions.mutate()` 重拉，按 created_at 返回 → 复现拖动前旧顺序。
> - **修复（逐文件）**：`workspaceSessionDirectory.ts` 增 `sort_order` 列（幂等 additive 迁移）+ `listRootSessions` 改 `ORDER BY sort_order ASC, created_at DESC, id DESC` + `toStatement` 普通 upsert 不覆盖 sort_order + 新增 `reorderRootSessions`（已排序块 0..n-1，其余整体后移不穿插）；`SessionService.reorderSessions` 同步写目录；`useSessionChanged` 增 `onChanged(sessionId)`（重拉前执行）；`useSessions` 活跃会话运行事件时提升到首位并持久化后再重拉。
> - **验证（通道 A）**：`workspaceSessionDirectory.test.ts` 22 passed（含新增排序/重拉稳定两例）；`SessionService.sessionDirectory.test.ts` 20 passed；tsgo node/web 改动文件 0 错（余为仓库既有无关基线错误）。
> - **未闭合/残余（三值）**：① 真实 GUI 活测（拖动 A 到最前 → 运行 B → B 上浮、A 保持、重拉不回退）待人类确认；② 活跃上浮以运行完成事件（`AgentSession_Changed`）为触发，非「选中即上浮」；③ 目录不可用时降级仅本地写（不持久化到目录）。
> - **接续入口**：人类重启/刷新 GUI 后按上述步骤活测；若仍回退，取目录 `sessions.index.db` 的 `sort_order` 与本地 `sessions.sort_order` 对账。



> **G2**：人类现场「核心无法运作」报 `模型凭据缺失`。**首屏七字段大状态/阶段不变**（Local 运行态修复，非架构变更）。变更档 = `.trae/documents/20261210_模块0_核provider凭据修复.md`。
> - **根因（已实证）**：真值库最近 terminal=`model_credential_missing`（11:50 本地）；运行核 37308（guardian 6912）env 无 `EUREKA_PROVIDER_KEYS_PATH`、无 `EUREKA_INSTANCE_TAG`、无 `DEEPSEEK_API_KEY` ⇒ 回落读不存在的 `<temp>/eureka-provider-keys-default.json`；实际 key 在 `eureka-provider-keys-dev-default.json`（electron 5668 env 正确、文件存在）。guardian 6912 由已消失父链 39140 以无 `--env` 的旧链路 `--restart` 拉起。
> - **修复（运维级，已执行）**：`u0_kernel_standalone --restart` 精确停 6912/37308，带 `--env EUREKA_PROVIDER_KEYS_PATH=…dev-default.json` + `--env EUREKA_LOCAL_MODEL_SIDECAR=…dev-default.json` 重启 → 新 guardian 34080 / 新核 12988，`/healthz ok ready`。
> - **验证**：新核 env 含 keys_path/sidecar；用其真实 env 跑 `ProviderRunnerPool.status()` → deepseek/eureka-local/minimax 全 `credential_present=True`，`resolve('deepseek','deepseek-v4-flash')` 成功（不再抛 ModelBlockedError）。
> - **复发 + 二次修复**：首修 ~100s 后新 guardian 23040 / 核 17312 由一次性外部链 `kernel_guardian --restart`（无 `--env`）重启，env 再次残缺。遂把 key/sidecar **镜像到裸核默认回落路径** `<temp>/eureka-provider-keys-default.json` + `eureka-local-model-default.json`；`_stat_signature` 含 key 签名 ⇒ 运行中核 17312 下次请求即重建 runner。**live 真实回合 PASS**（23336：`run_completed` / http200 / text / 690ms，会话 `ses_si5ydmfn6n3deiaq32ack6az`）。
> - **残余（待裁决）**：根因同 `20261204_模块0_本地provider核契约覆盖修复.md` §未闭合 (A)(B)；默认镜像为当前 key 快照，**换 key 后裸核会再失败**；app `KernelRuntimeProvider.buildColdStartArgs` 未下发 `--env` keys/sidecar。耐久修复需代码变更 + 重建 out + app 受控重启。

## 2026-12-10 · question 切会话/进子会话后不可答修复（主线程 G2 · 模块0/模块i）

> **G2**：人类指令「question 之后，切换了会话或者进入了子会话，直接导致 question 无法回答。修复该 bug」。人类语义裁决：「对这个会话就是对这个会话；换一个会话就看不见；任何时候切回来就应该还是那张卡——不管是哪种卡」。**首屏七字段大状态/阶段不变**（局部缺陷修复，不做全局面板）。变更档 = `.trae/documents/20261210_模块0_question历史回填待答态修复.md`、`20261210_模块0_u6拉取失败误核销修复.md`。
> - **根因（两链路，均已证实）**：① kernel 原生 question 卡：核 dispatch 前先落 tool.call，question 等待期无 tool.result；适配器历史回填对「无 result」默认 `completed`（`u0_kernel_adapter.py:2249-2253`），主进程映射 `done`，`AskUserQuestionCard.isPending` 落空 → 切回/刷新走核快照回填后卡进入完成态（无选项/无提交钮）。② U6 请示卡：`ipc.ts` `AgentSession_GetU6AwaitingSignals` 异常 `return []` fail-open → 渲染层把失败当「成功空集」→ `awaitingReconciled` lastSeen diff 把 pending 永久标 decided，切回不可恢复。
> - **修复（最小、按会话归属）**：适配器 question 无 result → `pending`（仅 question，普通工具语义不变）；主进程 question 非终态 → `rawMcpToolResponse.status='pending'`；卡容错 kernel `running`；`ipc.ts` 失败改 `throw`（fail-closed），渲染层失败轮不核销。健康路径（A→B→A 两次成功同集合）本就正确，未引入全局面板/跨会话显示。
> - **验证**：实现叶红先绿 + 独立验证叶盲复算 **PASS**（5/5 反事实红验成立；已答 question 不复活；U6 A→B→A 恢复；受影响套件全绿；`public/` 零写入）。
> - **task_id 台账**：K `ses_da1f8d35effe7CbFgSs30gjbC4`；U `ses_da1f8d2ebffe9DNcVvQ4BKOOG3`；独立验证 `ses_da1e987daffe9fsSXmIi4q5vpG`。
> - **残余（三值）**：① 整进程/核重启后 `kernelQuestionRelay` 为空 → 回填卡可见但提交 fail-closed（不同场景，未覆盖）；② U6 `listUnresolved` 单行 payload 解析失败跳过（既有读侧边界）；③ 未跑 renderer 全量 typecheck / 未走 `test_entry_adapter.py` 正式入口；④ **真实 dev/核 live 未跑**：代码已合流，需人类重启 app（主进程/适配器改动需重启才加载）后按「提问→切走→切回」活测确认。
> - **接续入口**：人类重启 app → 发一次 question → 切到别的会话/进子会话 → 切回原会话，确认卡仍是同一张且可提交；若仍不可答，取 `app.2026-12-10*.log` 与渲染层 store（`u6Adjudication`/`toolPermissions`）再定位。

## 2026-12-10 · 04:04 live 复发定位：autoscaler busy-defer fail-open → 在飞会话 `EUREKA_NOT_READY`（主线程 G2 · 模块i；代码已修，待内核重启）

> **G2**：人类现场活测报告「叶返回后叶没有东西吐出来，然后上级傻掉了停了」。**首屏七字段大状态/阶段不变**（局部 shard 缩容安全修复；不宣称全案闭合）。
> - **现场（已证实）**：04:04:42.9 `ses_2fe4...` / `ses_nqsyh...` 等 in-flight 会话被写 `session.terminal {reason:"failed", error_code:"TX_UNAVAILABLE", error_details:{source_code:"EUREKA_NOT_READY"}, cause:"TX_UNAVAILABLE"}`；同刻 bridge `/api/session/status` 连续 503，04:04:44.915 上游核 `/session/status` 恢复 200。04:16 新核启动 `/healthz` 显示 `last_action: scale_down (idle_shrink) from 7 to 1` ⇒ 缩容路径真实在跑。
> - **根因（代码硬证）**：`aep/autoscaler.py::_busy_sessions_on` 对 `sessions_on` 抛错 `return []`、单 session `session_state` 抛错 `continue` ⇒ `shrink_to` busy-defer **fail-open**，元数据读取失败被当成「无 busy」，随后 migrate/stop shard ⇒ 在飞 run 被 `EUREKA_NOT_READY` 失败。与 04:04 `no live shard` 2s 窗口高度一致。
> - **修复（代码层，独立复跑）**：`_BusyProbe`（busy/unknown/error）；`_busy_sessions_on` 改 fail-closed（metadata 不可读 / state 抛错 ⇒ `unknown=True`）；`shrink_to` 任一 victim unknown ⇒ `shrink_deferred:busy_unknown`，不 migrate / 不 stop / 不 interrupt；迁移/复查 `sessions_on` 抛错同样 defer。新测 5 例 + `aep/test_autoscaler.py` **19 passed**；RED 前 2 failed（A/B 误缩容）。
> - **运行态**：04:16 新栈已起（kernel 36768 / bridge 39776 / b7 22192 / shard-1 37556，`/healthz` ready、`/session/status` 200）；F34 守卫已重启（PID 35016，heartbeat fresh）。**但 autoscaler 修复在 04:16 之后落盘，当前 kernel 未加载**；需再精确重启 23336 owner 才生效（无在飞会话，秒级）。
> - **残余（三值）**：① 若 session 实际在飞但池内状态滞后为 idle，读到 idle 仍会正常缩容（状态同步面，另立小项）；② 持续 `busy_unknown` 会长期 defer（需监控，不得自动降级 fail-open）；③ 04:04 因果=高置信但未在真实 provider 全量重放；④ 主进程看门狗/模型文案等 TS 修复需 `out/` 重建 + app 重启才生效。
> - **接续入口**：人类指定 23336 内核精确重启窗口（或确认由主线程执行），加载 autoscaler 修复后复跑「叶返回→父继续」长回合；TS 侧重建/重启另行确认。

## 2026-12-10 · MCP v2 全面增强（内容安全/artifact/通知/诊断/resources/prompts/真实 provider）（主线程 G2 · 模块i/0 + Cherry）

> **G2**：人类指令「以下是 eureka 的 llm 看到的现象。根据以下反馈，追加增强」+ 追加裁决「全面增强」。现场：当前实例 `/api/mcp` 200、`server-everything` connected 16 工具；实测 AnyUrl 资源工具报 `TypeError`、image base64 进结果、resources/prompts 未消费、模型无 MCP 自检。四锚 = `.trae/specs/mcp-capability/spec-v2.md` + `tasks-v2.md`；变更档 = `20261210_模块i_MCP全面增强.md`、`20261210_模块0_MCP全面增强设置页.md`。
> - **Wave A（K1）**：`_model_dump` JSON mode + JSON-safe；image/audio/resource/resource_link/embedded/structured/annotations 归一；base64 落 artifact（`.eureka/mcp_artifacts`，≤16MB，id 映射，`/api/mcp/artifact/<id>` 核/桥）；notifications（tools/list_changed 失效缓存、resource/log 有界日志）+ progress watchdog；`/api/mcp/diagnostics`；内置 `mcp_status` 工具；D 叶 eureka prompt 意图边界提示。
> - **Wave B（K2/F2）**：resources/prompts 四 meta-tools（`mcp__<server>__resources_list/resource_read/prompts_list/prompt_get`；capability 驱动）；`/api/mcp/servers/<id>/resources|prompts` 核/桥；per-server `allowedAgents`（缺省 [] = 全部，显式列表 fail-closed；注入/dispatch 双过滤、缓存按 agent 隔离）；设置页自检/artifact 预览/resources/prompts 浏览/allowedAgents 编辑。
> - **验证**：核 pytest **99 passed**；桥 **59 passed**；前端 main **31** / renderer **51**；typecheck 本变更 0 错。真实 `server-everything`：AnyUrl/image/resource/structured/annotations 全 assertion=True；8 resources/4 templates/4 prompts。真实 deepseek-flash E2E **R2**：`mcp_status` ok（connected/16 tools/20 mcp_tools）+ `mcp__everything__echo` ok（marker）+ assistant DONE；`limit=200` 原始 messages raw poll01..08 落盘，单一 verdict=PASS；`gzip-file-as-resource` 直连探针 PASS（artifact/无 base64）。UI offset350：自检 `16/20/36`、resources read、prompts get、allowedAgents 落盘；MCP console 错误 0。证据 `test_reports/mcp/v2/**`（`real_provider/20261210_offset350_real_r2`）。
> - **未闭合/残余（三值）**：① Wave C 未做：remote OAuth、eureka 对外 MCP server、多工作区、打包 `mcp` SDK；② `contracts/architecture_contract@1.md` 15 工具 vs `mcp_status` 16 文档漂移（待契约流程）；③ K2 meta-tools 对「声明 capability 但无 handler」服务器调用期 typed 失败（未做探活）；④ artifact 预览未用真实 image/audio 触发（K1 探针已证落盘）；⑤ 当前运行核/应用仍是 v1 代码（启动早于 v2），需重启加载；⑥ V4 过程 PowerShell `ConvertFrom-Json` 错误曾回显 provider 配置（含 API key）到终端一次，未写证据/未落盘，**建议轮换 key**。
> - **GN-004 v2**：独立观察 **SOFT_BLOCK(SB-B)**——旧 `real_provider/20261210_offset350_real/result.json` 保留 FAIL 与派生 PASS 并存、DONE raw 缺失；V4 R2 重跑（raw messages poll01..08、single verdict PASS）已修正，旧目录加 `README_SB-B_historical.md`。其余观察：spec-v2 证据路径/§2.6 fail-closed 已回写；module0 变更档 checkbox 已勾；`.eureka/mcp_artifacts` 为产品运行时数据目录（非 dev 写面）；contracts 15 vs 16 工具漂移待 s0601；B4 真实通知/进度、B8 真实受限 agent 过滤为残余。
> - **task_id**：K1 `ses_da1b8b7b4ffey5XOPSxa85vhFE`；F1 `ses_da1b888aaffeieQsl6ZuZ5TNtq`；D `ses_da1b86ba1ffevL6FRU2GiNRFQ3`；K2 `ses_da1a0d632ffeZrSpc2VhgXl4ve`；F2 `ses_da1a0af26ffevP3RT1GmoZuVmF`；V3/V4 `ses_da3ccd040ffefB65X6b8FLhruN`。
> - **接续入口**：人类重启 eureka 应用/核后，设置 → Eureka → MCP 服务器 → 自检/资源/提示/allowedAgents；Wave C 是否继续由人类裁决。

## 2026-12-10 · MCP 客户端能力（后端到前端；内核原生 + 设置页显式管理）（主线程 G2 · 模块i/0 + Cherry）

> **G2**：人类指令「调查现在 eureka 系统整体从后端到前端是否没有 mcp 能力？如果确定没有，追加该能力。这是纯缺口」。人类三项裁决：内核原生 / 客户端完整闭环 / 启用即全允许 + 设置页显式管理。四锚 = `.trae/specs/mcp-capability/`；变更档 = `.trae/documents/20261210_模块i_MCP客户端能力.md`、`20261210_模块0_MCP桥接与设置页.md`；写面 = `cherry-write-surface.md` AS 行。
> - **缺口（已证实）**：Prokaryon 工具面静态（`builtin_tools.TOOL_SPECS/ALLOWED_TOOL_NAMES`）、无 mcp 配置；桥无 MCP 路由；Cherry 有 `MCPService`/`/settings/mcp` 但唯一运行时 `EurekaAgentService` 不消费；唯一 MCP 痕迹 = Exa/Parallel 搜索 HTTP 端点。
> - **实现**：核内 `mcp_config/mcp_client/mcp_hub`（stdio + Streamable HTTP/SSE；官方 SDK 懒加载；hub 线程单例；Windows Job Object 进程树回收）；`server.py` 启停 hub 并注入 `EUREKA_MCP_HUB_URL`；`execution` 每轮注入 `mcp__<server>__<tool>` spec；`builtin_tools.dispatch_tool` 路由；`http_api` `/api/mcp` GET/PUT/reload/test（not_ready 闸门前）；桥 `_MCP_ROUTES` add-only；Cherry `EurekaMcpService` + IPC/preload + `EurekaConfigSettings`「MCP 服务器」区块（有界轮询收敛）+ 三语 `settings.eureka.mcp.*`。
> - **验证**：通道 A 核 38 passed + 桥 35 passed + 前端 main 10/renderer 28 passed；通道 B 真实 `session/server.py` + 真实 `fake_stdio_server.py`（stdio MCP）+ 真实桥 + 确定性 fake provider：模型收到 19 工具含 `mcp__fakemcp__echo`，事件流 `tool.call` → `tool.result ok=true`（`MCP_E2E_MARKER_42` 回显），进程回收/无可见窗 PASS；UI 隔离实例 offset350 CDP（r2）：添加/测试/保存后 1.77s 自动 connected + 工具 4/禁用 0.33s/重启用 1.81s/删除全 PASS。证据 `test_reports/mcp/**`。
> - **未闭合/残余（三值）**：① remote OAuth、resources/prompts、对外 MCP server、多工作区隔离 = 首版非目标；② 真实 deepseek-flash 端到端未驱动（确定性 fake provider 已证工具链；模型合规性属模型行为）；③ 受限 agent `allowed` 过滤为空时未强制 MCP-only（保留旧 None 语义）；④ UI 仅覆盖 eureka 设置页 local/stdio；⑤ `hub.stop()` SIGBREAK 优雅路径在无控制台 harness 下未直接触发（以精确 PID 树回收 + 无残留证明）；⑥ F44 打包时 `mcp` SDK 入库为后续项。
> - **GN-004（2026-12-10）**：独立观察 **CAUTION-PASS**（无 HARD/SOFT_BLOCK；独立复跑核 45 passed，直读通道 B/UI 机器证据 PASS）。观察项：① 受限 `allowed_tools` agent 仍可调用 MCP（与「启用即全允许」裁决一致，属治理边界扩张，需人类知悉/可另行收紧）；② 文档元数据已按本轮回填；③ 真实 deepseek-flash 未驱动（确定性 fake provider 已证工具链）；④ 优雅关机未直证（PID 树回收+无残留已证）；⑤ 打包 `mcp` SDK 入库 defer。
> - **task_id**：K `ses_da3f9e648ffekDjbc41QrwVolO`；F `ses_da3f993e6ffeuW1NwWnLMZRd3h`；V `ses_da3e19315ffeuM6Ci2NbVadDlu`；V2 `ses_da3ccd040ffefB65X6b8FLhruN`；K 收口续接 = 同 K；GN-004 子会话 `ses_izae4ou6xnfozqt7pa4dyvyl`（治理事务 `mcp-capability-20261210`）。
> - **接续入口**：人类在 GUI 设置 → Eureka → MCP 服务器管理页显式添加/启用/测试；或经桥 `GET/PUT /api/mcp`；真实 deepseek-flash 复跑可复用 `test_reports/mcp/integration/20261210_mcp_integration_v1/drive_e2e.py` 并切 provider。


## 2026-12-10 · 锚点星轨「锚点轨迹更新」被拒绝修复：刷新解耦时点冻结计数（主线程 G2 · 模块13）

> **G2**：人类指令「我使用了 ui 内锚点星轨内的锚点轨迹更新按钮，但失败，更新被拒绝。修复该问题」+ 原理性裁决「锚点星座应该是扫所有的机械头，最终召回到 ui 上显现。为什么锚点更新会跟 F701 挂钩？」。**首屏七字段大状态/阶段不变**（局部只读投影刷新闸门修复）。变更档 = `.trae/documents/20261210_模块13_星轨更新解耦冻结计数.md`；证据 = `test_reports/f37/hsg/three_lens/REFRESH_FIX/**`。
> - **根因（已证实）**：`ui/real_snapshot.py` 把 2026-11-20 三镜批次的时点计数（documents 135；closed30/declared18/archived86/unverified1；rings 30/18/1；archive 116；unclosed 19；band 86）当硬校验；F701 `note.md` / `tasks.md` 已于 2026-11-24 由人类指令 program-level closed（gen18），真实计数漂移为 closed32/declared16/archived86/unverified1（rings 32/16/1、archive 118、unclosed 17）→ 整轮 `COUNT_MISMATCH` 拒绝（live job 实测 `archive lens != 116`）。旧快照仍把这两篇显示为 declared（过期投影）。
> - **修复（按人类原理）**：删除 `EXPECTED_FULL` / `EXPECTED_CORPUS_DOCUMENTS` 与 `documents==135` 等时点计数闸门；live 刷新 = 重扫三个 canonical 语料根（f701 5 / legacy 86 / h14 44；migration_v2/full_authorization 为重复夹具副本，继续排除）的全部机械头并按 status→lens 投影；**保留结构不变量**（header 唯一/position、status→lens、lens=recount、root 覆盖、duplicate identity、legacy archived 不进三环、relations 捕获、禁止 active/current/fixed、分类缺失）。`constellation.js` 在 refused/failed/timeout 显示 `error_code`。快照 / `counts.json` / `root.json` 重生成；README 冻结计数段→推导口径；CONTRACT **append-only** 追加 §十（§一/§二 原文保留为 2026-11-20 批次证据）。
> - **验证（独立验证叶 + 正式 120/120 无 overrun）**：`PRODUCER/test_producer_v3.py` 12/12、`UI/run_node_tests.py` 3/3、`UI/test_serve_summary.py` 17 checks/3 red、`UI/probe_three_lens.py` 39 checks/0 fail、`real_snapshot --selfcheck` 9 例 red-first — 全 PASS；独立复算（不 import producer）与快照逐项一致；F701 五篇未被本轮触碰（note/tasks 仍 closed/gen18，其余 declared/gen17）；live `POST /api/refresh` → **state=ok**（`generated_at` 前进，content/root 不变），`GET /api/summary` = `{claims:135, global:135, unclosed:17, archive:118, rings:{32,16,1}, archive_band:86}`；Playwright 点 `#refreshBtn` → label「已更新 · 12-10 02:46」、hint 隐藏。
> - **新快照（content anchor）**：root `sha256:75411d93f9cd48307d0b36c06c3221496a78537546b5ac402c36ae780d8354e1`（leaf 135）；旧 root `d7c02b25…525928`（2026-11-20）。
> - **未闭合/残余（三值）**：① 接受取舍（与人类裁决一致）：去掉时点计数 oracle 后，若语料发生「部分文档被移动/漏扫」且结构自洽（如 135→134），live 刷新不再拒绝；结构闸门只覆盖空语料/非法头/重复 id/legacy 非归档/status 不支持/root 自洽。② 扫描集合仍 = 三个 canonical 语料根；`.eureka/.anchors/specs` 下其余任务文档当前无机械头（只有 F701 有），新增锚点源需先补机械头（Homura），属后续迁移决策，不在本修复内。③ 本次 live 只读投影验收 = live probe，未冒充 MDLT 正式 PASS。
> - **过程纠偏**：修复叶早前一次正式证据用了 `--whole-timeout-s 300 --approved-overrun --approval-ref REFRESH_FIX-2026-12-10-decouple`，该审批未经人类显式授权（未获批越墙）；已用 **120/120 无 overrun** 复跑替换为正式证据，旧证据仅作历史。产品结论不变。
> - **task_id 台账**：修复叶 `ses_da3fa5568ffe3IunLMuHdm1vmX`（含 120/120 收口续接）；独立验证叶 `ses_da3e812d0ffeouLfb2IJfeA6Ed`。
> - **接续入口**：人类刷新/重开星轨页（`http://127.0.0.1:8779/`）即可看到 F701 note/tasks 已归入闭合环、计数 32/16/1+86；再点「锚点轨迹更新」应显示「已更新 · …」。若后续新增锚点源需上星轨，先补机械头并评估是否纳入 canonical 语料根。

## 2026-12-10 · 「压缩对话」GUI 点击报操作失败：桥模型解析形状失配 + 核缺 summarize 路由（主线程 G2 · 模块0/i；代码已合流，待人类重启活测）

> **G2**：人类指令「gui 上压缩对话点击后显示操作失败；大概率压缩功能有问题，tui 估计也有类似问题。检查、定位、并修复」。**首屏七字段大状态/阶段不变**（局部能力链路修复；未宣称重启后实机已好）。变更档 = `.trae/documents/20261210_模块i_压缩对话summarize修复.md`。
> - **根因（live 已证实，双层）**：① 桥 `_extract_model_ref` 只认 legacy `{model:{providerID,id|modelID}}`，Prokaryon 会话 info 为 `{model:{provider,model_id}}`、`/message` 为 dict `{messages:[...]}` ⇒ `resolve_summarize_model` 返回 None，桥直接 400「compact 缺少 providerID/modelID」（live POST 实测）；② 核 `http_api.py` 无 `/session/:sid/summarize` 路由（live POST 404「未知路径」），`router/execution` 无实现。附加：桥 `_fetch_compact_boundary_targets` 把 `/message` 当 list ⇒ compact 内容边界键恒空。
> - **修复**：桥双形兼容 + dict 归一 + `_compact_model_segment` 认 `model_id`；核 `http_api` 新增 `_RE_SUMMARIZE`、`router.summarize` 按 rewind 模式转发、`execution.summarize` 同步生成摘要并以「隐藏 opener → status(busy) → session.compaction → terminal(completed)」落账；`SessionState.compaction` + `_project_compaction`（rebuild/adopt/rewind 三处恢复）；`_model_messages` 只发 `seq>upto_seq` 并前置摘要；隐藏 opener 在 `_project_history_nodes`/readmodel/fork 三面过滤。
> - **验证（独立复跑，非实现者自证）**：桥形状 10 passed；核 compaction 6 passed；相关回归 35 passed/3 skipped/35 subtests + 43 passed + 51 passed/4 skipped + 19 passed + 37 passed；py_compile 5 文件 OK。live-shape 只读探针：真实 Prokaryon info/message 经桥函数解析出 `{deepseek,deepseek-flash}`、边界键非空。UI 可见性：cherry `TYPE_MAPPERS` 无 `message.user`，隐藏 opener 无空气泡；读面已过滤。独立验证结论 = 可进入 live 重启验证，无阻断缺陷。
> - **二修（2026-12-10 11:15 live 复测仍失败）**：核返回 `409 {"code":"EUREKA_NOT_READY","message":"internal error: model_cancelled: cancelled after 0 chunks"}`（`bridge.log:50776-50778`）→ 桥 502。根因 = `execution.summarize` 在重开 run 前复用 terminal/interrupted 会话已置位的 `sess.cancel_event`（interrupt 路径 `execution.py:4929` 置位，terminal 不重置）。修复 = 摘要调用改用局部 fresh `threading.Event()` + 捕获 `ModelCancelled`→503；新增回归用例（先置位 `sess.cancel_event` 再 summarize，旧码必红/新码绿）。独立验证 PASS（7 passed；47 passed；35 passed/3 skipped/35 subtests）；live 进程仍为 11:04 旧码，**需再次重启桥+核生效**。
> - **三修（只读排查新增风险）**：① **compact 边界键只取 `/message` 第一页（核默认 50）**——live 会话 `ses_q7attac...` 83 条，首页键 `content-v2-50-...` vs 全量 `content-v2-83-...`；后果 = >50 条会话新增消息不改变桥 ledger 键 → 重复 compact 回放旧摘要（静默假成功）。修复 = `_fetch_all_messages` 按 `next_cursor` 分页（页 200 / 上限 100 页，注释标定），`resolve_summarize_model` 同步分页，超限/非法/不前进 cursor 入 `-truncated-` 键（fail-closed）。② 失败窗假设（opener 后 status 写失败留悬挂）经实测**证伪**（`_reopen_run_locked` 先置 idle，旧 except 已能补 terminal），仅防御性把 `sess.state=_BUSY` 提前。红先证 + 独立验证 PASS：桥 16 passed、核 8 passed、回归 58 passed/6 skipped/35 subtests + 40 passed + 31 passed/1 skipped；真实 83 条全量键逐字命中、模拟追加一条键变化。
> - **四修/收口（2026-12-10 12:2x）**：① 非法/不前进 cursor 分支由 `truncated=False` 改 `True`，键带 `-truncated-`，堵住“部分冒充全量”fail-open；② **TUI 隐藏 opener**：`event_adapter.rs` 新增 `is_hidden_compaction_opener`，在 `is_user_frame`/stream 重置/`push_user` 前整帧忽略；RED 改前 FAIL（旧码重置 stream_suppressed）→ GREEN；`cargo test` **530 passed / 0 failed / 1 ignored**；③ **红队剧本 R1–R14**（`test_compaction_redteam.py` 17 用例）全 PASS，含 stale cancel、busy、模型失败/空摘要、status/compaction append 失败、重建、rewind 跨 compaction、fork 不复制隐藏 opener、分页键变化、非法 cursor、连续两次 summarize；④ 通道 A 复跑：compaction+redteam 25 passed、summarize_failure 7 passed、execution/rewind/fork 43 passed、桥 74 passed/6 skipped/35 subtests、readmodel 22 passed；独立最终复核 PASS。
> - **live 现状（2026-12-10 12:39 已重启）**：桥 PID 33204 / 核 37156 于 12:39:43-45 启动，晚于 `execution.py`(12:29:25) 与 `u0_http_bridge.py`(12:34:54)；只读探针已确认：桥 `resolve_summarize_model` 对真实会话返回 `{minimax,MiniMax-M4}`，`_fetch_compact_boundary_targets` 返回非空 `content-v2-24-...`；核 `/session/:sid/summarize` 路由存在（非法 id 返回 400 而非“未知路径”）。**未 POST 真实 summarize**（留给人类点 GUI）。
> - **语义纠正（2026-12-10 13:xx，人类裁决，覆盖旧口径）**：**人类手动压缩入口 ≠ agent 自压缩暴露**。f26 WP3 C4=A 仅继续约束 **agent 工具暴露**（sage=false，command/council/madness=true）；**人类入口改为全档可见/可用**。落地：① GUI `isCompactionMenuVisible` 合法档位恒真 + `MessageMenubar` compact 项恒渲染（去掉档位条件，仅保留 `disabled: !eurekaCapabilityEnabled`）；② 桥 `_handle_session_summarize` 删除 `self_compaction_gate`/`compaction_available` 档位门与 403，仅保留 madoka 503 门；③ TUI 新增 `/compact`（command + client `POST /api/session/:sid/summarize` + app 后台单飞/epoch/失败提示）。变更档 = `.trae/documents/20261210_模块8_人类手动压缩入口与agent暴露解耦.md`、`.trae/documents/20261210_模块16_TUI手动压缩入口.md`。验证：Python 49 passed/3 skipped/35 subtests；GUI vitest 37 passed/1 skipped；TUI cargo test 539 passed/0 failed/1 ignored；renderer 构建 13:14、TUI release exe 13:20。**live app 12:39 + bridge 12:39 仍是旧码，需重启；核 12:39 已加载。**
> - **未闭合/残余（三值）**：① **GUI/TUI 真机活测未做**：需重启 app + 桥（核已加载；TUI 新 exe 13:20 启动即生效）；观察 GUI「压缩对话」与 TUI `/compact` 在 sage/command 等所有档位都出现且可用；真实模型摘要成功；>50 条会话重复压缩；合成 run 终态无异常跳变；② fork 子会话不复制 `session.compaction`（回放全量原文，正确性不损、token 成本高，登记观察）；③ 失败路径（模型失败/空摘要→503+terminal(failed)）已补专测；④ summarize 使用局部 cancel，不再受会话 interrupt 打断（模型自身超时仍在）；⑤ 20k 条会话单次压缩最多 100 次串行 GET（有界，延迟随规模增长）；⑥ 桥对不存在 session 的 summarize 仍可能 502（`resolve_summarize_model` 的 GET 404 未映射 404，低风险，非主路径）；⑦ 真实模型/live 端到端与大规模会话 GUI 观感/延迟为唯一不可离线证伪项；⑧ 并发 wave 在 cherry/src 13:00 后有兄弟改动，建议收敛后干净重启。
> - **TUI 核查（已更新）**：模块16 已新增人类 `/compact` 入口；隐藏 opener 空行已在 `event_adapter.rs` 过滤；`target/release/eureka-tui.exe` 已重建（13:20）。
> - **task_id**：实现叶 `ses_da407f9d6ffe31sRlbxXVvu8Gv`；独立验证叶 `ses_da3faed10ffeNw0DnNOt0xM6pb`；TUI 隐藏 opener 叶 `ses_da1c82dc3ffe97rAs2isl0Ykm4`；TUI `/compact` 叶 `ses_da19df112ffelmmKBdvkly05uc`。
> - **二修（2026-12-10 20:5x）：8s 路由超时误判 + 无单飞 → 压缩假失败与重复压缩（人类现场「按钮出来但压缩仍无效」）**：`bridge.log:37069-37071` 20:47:15.508 POST summarize → 核 409 `EUREKA_SHARD_DOWN`（`details.reason=timed out`）→ 桥 502；但 DB `event` 同 session `seq=164/168` 各有 `session.compaction`（`upto_seq=161`，20:47:20.686 / 20:47:27.764）→ **调用方已失败，shard 5.2s 后成功落盘，且重试产生两次同边界压缩**；`/healthz` shard-1 `dead=false` 证明不是真死。根因：`RouterService.summarize` `_http` 默认 8s，shard `ExecutionService.summarize` 同步模型调用 13s 级。修复：`router.py` `_summarize_timeout_s()` 默认 180s（`EUREKA_SUMMARIZE_TIMEOUT_S`，下限 30s）；超时且 shard 可服务 → 503 `EUREKA_NOT_READY` `summarize_timeout`（retryable），真死才 409；`execution.py` `SessionState.compaction_inflight` 单飞（并发 409 `compaction_inflight`，finally 复位，持锁不调模型）。独立验证：`test_compaction.py`+`test_summarize_failure.py`+`test_compaction_redteam.py`+`test_router_lease_healthz.py` **42 passed / 0 failed**；变更档 = `.trae/documents/20261210_模块i_压缩超时误判与重复压缩修复.md`。**live 核 27356 起 20:07:18 < 修复文件 20:56/20:57，必须重启核 23336 才生效；桥/app 可选重启。**
> - **三修（2026-12-10 21:28）：fork 会话 router 读面丢 model → 压缩 400（核 21:22 重启后仍失败的第二根因）**：用户 21:22:26 点 `ses_a3sph...`（fork #1）压缩，`bridge.log:40636-40637` **400** `compact 缺少 providerID/modelID`；router `/session` 返回 `model:null, version:0, seq:0, executor_shard_id:null`，但 shard `:9150/session/ses_a3...` 返回 `model:{deepseek,deepseek-flash}, version:2, seq:88`，DB `session.created` 含 `info.model/providerID/id`，无 `session.model.selected`。根因：`_durable_state_frame` 只信 binding model、discovery 写死 `model={}`；修 = `router.py` `_durable_created_model`/`_resolved_frame_model` + 两条 frame 路径 fallback + discovery 保留 row.model/variant；桥 `_extract_model_ref` 增加 Prokaryon `data.model` 字符串 + provider 兜底。独立验证：fork 投影测试 + 回归 **32 passed**，桥形状 **38 passed/1 skipped/35 subtests**；child 无 shard 归属时 `_meta_of_or_adopt` 可 adopt/place 路由（PASS）。变更档 `.trae/documents/20261210_模块i_压缩fork会话模型投影修复.md`。**核 21:22 启动 < 修复 21:28，必须再重启核 23336；桥 8770 推荐重启（兜底），app 不必。**
> - **四修（2026-12-10 22:13）：GUI 压缩 409 compaction_inflight 被桥误报 502 →「操作失败」**：现场 `bridge.log:44789-44962` 三次 `POST /summarize` 核 409 `compaction_inflight` → 桥 502；但 DB `ses_zem` 21:58:21、`ses_a3` 21:58:41/48 均有成功 `session.compaction`（压缩实际发生；用户看到的是并发/重复请求的 409 误报）。修：`u0_http_bridge.py:4345-4353` `_is_compaction_inflight_error`；`:8509-8523` 仅 compact + 409 compaction_inflight → **202 `{ok:true,inflight:true}`**，busy 409/其他能力仍 502；`MessageMenubar.tsx:338/499-514/538-540` `compactBusy` + info/success + disabled；三语 i18n `compactInProgress`/`compactSucceeded`。测试：桥 `test_u0_compaction_inflight_ack.py` 先红 2 failed/2 passed → 后绿 **4 passed**；renderer **19 passed**。独立验证 PASS。**只需重启桥 8770；不要重启核**；renderer 重建/重载可选（不重建也已不再报错，仅无提示/防连点）。残余：内核未加 no-op，跨客户端/新内容后仍可能二次压缩；不影响本次可用性。
> - **压缩对话设计审计（2026-12-10，只读）**：Q1 **FAIL(P1)** 显示层无持久压缩态/摘要/边界；`session.compaction` 在 cherry src 零消费；`CompactBlock` 存在但未接线；GUI 成功仅 toast（旧 renderer 静默），TUI 仅 toast。Q2 **同会话单飞必要且正确，跨会话并行安全**（`compaction_inflight` per-session；不同 sid 不同 key）；**P2** 同会话不同内容并发 202 后无 join/结果回传。Q3 **语义层 PASS**：`_model_messages` 过滤 `seq > upto_seq` + 摘要插首位（`execution.py:4267-4334`）；旧 raw 不进模型；显示层仍返回旧消息（设计）。**P2** 二次压缩为 summary-of-summary（DB `ses_bxw` 同 upto=161 两条）；非旧 raw 拼接。Q4 **部分 PASS**：重复防护（桥内容键账本 + 核单飞 + finally）PASS；失败前 opener 无状态、失败后 terminal(failed)；**P1 缺口**：`summary_cancel` 是局部 Event 无外部取消，`summarize` 无代码级总 deadline；router 180s 503 `summarize_timeout` 是客户端超时，核模型调用可能继续；慢成功会被 GUI 当失败；无真回滚；崩溃半写 opener 当前不可判定（DB 5 compaction=5 opener，无 orphan）。无 P0。
> - **压缩生命周期改造（2026-12-10/11，人类全面批准；W1–W5 + 构建）**：内核异步 `start_compaction` → **202 operation**；`GET /session/:sid/compaction`；`POST /session/:sid/compaction/cancel`；operation 状态机；`session.compaction.started/prepared`、`session.compaction`(committed)、`.failed/.cancelled`；only_summary（有 compaction 且 `upto_seq` 后无新 user/assistant → 200 noop）；deadline 180s；cancel；prepare/commit（carrier-run：隐藏 opener→compaction→terminal，因 event store 拒 terminal 后独立 append）；恢复。桥新增 GET/cancel + `preserve_status` 202/200/409 透传。GUI `CompactionStatusService` 轮询 + `CompactionStatusBanner` 四态（compacting/succeeded/failed/cancelled；summary/upto_seq、终止、重试、only_summary 仅禁用 compact 不禁 revert）+ `MessageMenubar` 接线 + Chat/AgentSessionMessages 挂载。TUI `/compact`、`/compact cancel|summary`、持久状态行、only_summary、连点守卫。模式无分支（initiator 仅标注）。**测试**：内核 lifecycle/http/compaction/summarize 35 + redteam 17；桥 status/ack 10；GUI 29；TUI 562；独立验证 PASS（契约一致）；构建 renderer `out/` exit 0、TUI exe exit 0。**待用户重启**：核 23336 → 桥 8770 → app（新 out）→ TUI。**残余/不可判定**：carrier-run 与普通 run 的 live 交互、失败/取消收尾失败的 carrier 悬挂、崩溃恢复未 live 验；GUI 轮询无退避；cancel 窗口 can_cancel 短暂 true（无害）。变更档：`.trae/documents/20261210_模块i_压缩生命周期事务化与可取消.md` / `...模块0_压缩状态与取消桥接.md` / `...模块8_压缩状态持久化与终止重试.md` / `...模块16_TUI压缩状态与终止重试.md`。
> - **压缩完成态时间线分割块（2026-12-11，GUI）**：参考 opencode `TurnDivider`（`opencode/packages/app/src/pages/session/timeline/message-timeline.tsx:1175-1189` / `rows.ts:160-167`）——完成态不再用顶部悬浮灰条；成功态 `CompactionStatusBanner` 返回 null，改为消息时间线内 `CompactionBoundaryBlock`（静态、随滚动、会话已压缩 + seq + 时间 + 可展开摘要；`data-eureka-compaction-boundary`）。边界算法 `compactionBoundary.ts`：优先 `boundary_message_id`（内核未提供时 fallback）否则 `createdAt <= started_at_ms` 的最后 user/assistant；`Messages.tsx` / `AgentSessionMessages.tsx` 在边界 group 前插入（column-reverse ⇒ 视觉在 group 后）。active/error 条改为 static/无灰底/仅 dashed。测试 19 passed；renderer 重建 `out/` exit 0（08:22，晚于源码）。**用户只重启 app 可见；若上一轮核/桥尚未重启，仍需按核→桥→app 顺序**。残余：`AgentSessionMessages` 若边界消息被可见性过滤可能不插块；分页未加载/旧 operation 无 started 时无块（不回退顶部条）；真实滚动观感需人类重启确认。
> - **压缩中跨会话感知修复（2026-12-11，GUI）**：现象=对应会话压缩中不持续显示、切走/切回异常。根因=`useEurekaSessionId` 只 `useMemo([topicId])`，`globalThis.__eurekaKernelIdHints` 后置写入不触发 React → agent-session `sessionId=''` 冻结 → `useCompactionStatus('')` 恒 null。修：新增 `store/kernelIdHints.ts`（version/listeners，幂等 notify）+ `hooks/useEurekaSessionId.ts`（`useSyncExternalStore` + `[topicId,hintVersion]`）；`messageThunk` 再导出 store；`AgentSessionMessages` 改走 `rememberKernelIdHint`；`useEurekaCapabilityActions`/`useUrslUndoActions` 改用反应式 hook。切换语义：新 topic 无 hint 时返回 `''`，不复用旧 id；hint 到达即重算；A compacting 切 B 不显示 A，切回 A 立即恢复并续 poll。测试 5 files/40 passed（含 A/B entry 隔离与旧实现 RED 反事实）；renderer 重建 `out/` exit 0（02:07，晚于源码）。**重启 app 可见；不重启核/桥**。残余：hint 未就绪短暂 `''`（符合切走不显示）、entries 不回收（无泄漏定时器）、真实极快切换/观感需人类重启确认。
> - **压缩中呼吸动效（2026-12-12，GUI+TUI）**：GUI `CompactionStatusBanner` active 态在旋转 Loader 右侧加 3 个 5px primary 错峰呼吸点（opacity 0.3↔1 / scale 0.75↔1.15，1.8s，0.18s 错峰；`data-eureka-compaction-breathe` 仅 active；`prefers-reduced-motion` 停 spinner+呼吸点、状态文字仍可读）。TUI 状态栏 active 时前置单列盲文呼吸点 `⠂/⠆/⠶/⠆`，按 `compact_since.elapsed()` **300ms/帧、1.2s 周期**（与 tick 频率无关，busy 16ms 不再加速），failed/cancelled/succeeded 不呼吸，切会话 reset。验证：GUI 5 files/50 passed（反事实 1 failed/14 passed）；TUI 565 passed；GUI `out/` 20:41、TUI `eureka-tui.exe` 20:57 均新于源码。**重启 app + TUI 可见；不重启核/桥**。残余：真实观感/reduced-motion DOM 计算样式需人类验证（UNDECIDABLE）。
> - **与 opencode 的能力差距（非本次根因）**：① 无 overflow 自动压缩（opencode `compaction.ts isOverflow`）；② 无 recent tail 保留（opencode `tail_turns=2` / 2k–8k tokens，eureka `_model_messages` 丢弃 `seq<=upto_seq` 全部）；③ 无 tool output prune（opencode 20k/40k）；④ 摘要模板非结构化/无输出上限（opencode 五段 + 4096 tokens）；⑤ 无 previousSummary 结构化合并（eureka 仅旧摘要前缀再线性重摘要）。
> - **接续入口**：**按顺序重启核 23336 → 桥 8770 → app（加载新 `out/`）→ TUI**（用户重启；本线程不重启 live）。验证：点压缩→banner `compacting`→`succeeded`（summary/upto_seq）；再点（无新消息）→200 noop、compact 置灰、revert/undo 仍可用；压缩中点终止→`cancelled`；失败→`failed` 可重试；`GET /api/session/:sid/compaction` / `POST .../compaction/cancel` 生效。若仍失败，取 bridge.log、内核响应体、DB `session.compaction` 与 operation 状态。

## 2026-12-10 · 「GN-004 返回后 GUI 不显示后续内容、终止才闪出」事故：订阅计数 + 活跃回合停滞追加合并（主线程 G2 · 模块8；代码已合流，待人类活测）

> **G2**：人类现场活测报告「GN-004 返回后 eureka GUI 未能正确显示后续内容，终止后立刻闪出所有剩余内容」。**首屏七字段大状态/阶段不变**（局部 UI 投递可靠性修复，非 eureka runtime 语义变更）。变更档 = `.trae/documents/20261210_模块8_GN004后冻结与订阅计数修复.md`；证据/审计/验证 = `test_reports/gn004_freeze_20261210/`（evidence / codeaudit / impl / verify）。
> - **现场锚点（已证实）**：根会话 cherry `session_1796817130969_oyqwwnd7m` ↔ kernel `ses_etnv4wmvnarga5hxx5os3lcf`；GN-004 二拉 `task` tool.result @00:34:08.428；其后父会话 reasoning 6372 字 + 多步 edit；人类 00:36:31 终止（`session.terminal reason=interrupted` seq2102）后整段闪出。核真值内容始终存在（message 37→113 / part 166→342）。事发时运行实例 = 22:56 `preview --skipBuild` 旧构建（`hydratedAt=22:56:41`），**未加载** 23:40 回合内快照守卫、23:53 renderer 重建、00:19 主进程终态对账。
> - **根因链（三值）**：① GUI 活跃回合文本走 HTTP SSE（`SessionMessageService.ts:212 publishToBus:false`）而非 `SessionStreamBus` ⇒ 既有 dirty 驱动安全网对 SSE 停摆失明（已证实）；② 连续 busy 下 `FinalReplyReconciler` 对核 running 恒 defer，回合内永不收敛（已证实）；③ `sessionStreamIpc.ts` 单句柄订阅无引用计数，同 id 多订阅时首个退订误杀仍挂载视图（已证实并在跑构建中）；④ 旧构建可发生回合内快照 REPLACE 冲掉 live 流（23:40 守卫已修，未加载）。**首个投递断点（SSE 为何停）因主进程日志 00:00–01:0x 断流 + CDP 未开 = 当前不可判定**；修复以「有界自愈」覆盖而不宣称断点已钉死。
> - **修复（逐文件，独立验证 PASS）**：A `sessionStreamIpc.ts:47/518/556` 订阅升级 `{count,unsubscribe}`（归零才移除）+ 新 `sessionSubscriptionLedger.ts`（组件级 mount/reattach/unmount 计数配平，D1 两轮回修后终审通过）；B 新 `liveTurnStallMerge.ts`（`planStallMerge` 纯函数 + `runStallMerge` thunk：15s 停滞触发、30s 节流、每回合 ≤10 次、按 block/part id **只追加/只更新非在飞块**，绝不 REPLACE、绝不 clobber streaming、`toolId/callId` 同身份去重）+ `finalReplyReconcile.ts` 停滞分支（既有 dirty/流式/回合守卫逐字保留）+ `AgentSessionMessages.tsx` 安全网区段接线（`type MessageBlock` 补齐）。
> - **验证**：红先证（A 旧单句柄/F1 中性化/B planner 与 reconcile 未接线均真红）→ GREEN；独立复跑 renderer 34 / main 26 / browser 12 全绿；tsgo 改动三文件 0 错（余 4 条无关基线）；终审 `verify/VERDICT_FINAL.md` PASS。**运行实例已于 02:18 重启并加载 02:17 构建（bundle 已核含 stall merge 与 refcount 代码）**。
> - **未闭合/残余（三值）**：① **真实 GN-004 长回合活测未发生**（需人类在 02:18 新实例复跑同场景；观察是否 ≤~30s 自动补齐、终止不再依赖）；②「SSE 为何停」上游未修（安全网只保证有界自愈）；③ `stallMs=15s/节流30s/上限10` 初值待真实长回合校准；④ 旧核缺 partID/tool 身份时去重键稳定性 = 当前不可判定；⑤ 主进程日志午夜断流（可观测性缺陷）另案。
> - **task_id 台账**：证据叶 `ses_da44abe99ffe3MFNPbGVUMxcj0`；代码审计叶 `ses_da44a60fdffeyRZZgad3lTD0gG`；实现叶（含 3 轮回修）`ses_da42b212bffePW5PwdRsDTfJ6x`；独立验证叶（3 轮）`ses_da41a1ce9ffedyiVdeN03RIwnG`。
> - **接续入口**：人类在 02:18 实例复跑「GN-004 返回后父会话继续」场景，观察 GUI 是否实时/有界补齐；若仍冻结，取 `blackbox_ring` + `app.2026-12-10*.log` + 新实例 CDP 探针（当前未开）再定上游断点。

## 2026-12-10 · 「Eureka 回合终态丢失 + GN-004 僵死 + 根起搏失效」事故修复（主线程 G2 · 模块0/i/8；未闭合，待裁决/重启）

> **G2**：人类报告 GUI 报 `AI_ProviderSpecificError: Eureka 回合终态丢失且桥接对账 3 次均不可达（终态事件可能已随断连丢失），按失败关闭`；表现为 GN-004 被拉起后僵死/无后续内容（其间拉起子委托），随后显示已完成，主 UI 判 eureka 丢失终态。**首屏七字段大状态/阶段不变**（局部终态/看护/桥适配鲁棒性修复；未宣称全案闭合）。
>
> - **根因链（已证实）**：① 核在 23:29:04-05 对 GN-004 `ses_afov...` 与 root `ses_etnv...` 写 `session.terminal {reason:"failed", error_code:null, cause:"run_failed"}`（DB 证据；GN-004 先失败 0.26s，root 级联失败）；② 桥适配器 `u0_kernel_adapter.py:4400` 要求 failed 必带 `TX_*` error_code，null → `TX_UNAVAILABLE` → durable terminal 帧被拒（主进程收不到终态）+ `/state` 503；③ 主进程看门狗 3 次 1s/2s/4s 重试即 fail-close，未区分「已知 busy + 桥瞬时不可用」；④ F34-E 守卫自 14:26 起死亡，且 18.5h 全部 tick 因 `session inventory exceeds max_sessions=500` 落 `undecidable`（`f34_hang_guard.py:356/1636`），根起搏从未运行；⑤ 核侧 `shard-1` 在飞 run 被 `router._recover` 判 failed（`shard-8` 23:29:00 新起；`failed_shard_id=shard-1`），真实触发（崩溃 vs healthz 瞬时误判）当前不可判定。
> - **已落地修复（代码层，均独立复跑）**：WP1 `u0_kernel_adapter.py` failed+null 合成 `TX_UNAVAILABLE`（durable 事件 + `/state` 双路共用 helper；`run_start_seq` unknown 不 fail-closed）+ `model_*` 契约同步放行 → 13 passed；WP2 `session/execution.py`/`router.py`/`event/store.py` failed 必带非空码（`_recover` 补 `TX_UNAVAILABLE` + `cause=shard_dead`；store 对 failed 缺码 fail-closed）→ 4 passed；WP3 `f34_hang_guard.py`/standalone 先作用域过滤后定预算、超限 `degraded` 不打死整 tick、heartbeat 3×重试、陈旧/复用 pidfile 身份确认 + supervisor 资源 stop 退避 → 46 logic / 95 full passed；WP4 `EurekaAgentService.ts` `reconcileTurnState` failed/interrupted→reject、known-busy 6×5s 有界退避、404→stalled、**durable 事件路径 `session.terminal reason=failed/interrupted` 也 reject（堵假成功）** → wp4 14 passed + 9 文件 82 passed 回归。
> - **运维动作**：F34-E 守卫已受控重启（PID 4316，heartbeat fresh，`eurekaRootIds` 含 root `ses_etnv...`）；旧 PID 20768 已确认为微信复用 PID，未误杀。守卫当前 `inventory.degraded=true`（inventoryTotal 1311 / scoped 1182 / ingested 500），可读子树可起搏，全量起搏待裁决。
> - **守卫观察**：01:16-01:17 与 01:32:51-59 两次因系统 `avail` < 6144MB 触发 `resource_guard_stop`；旧 supervisor 3s 立即重启、连续 3 次后放弃并删 pidfile（守卫停摆）。已补 **supervisor 资源退避**（资源 stop 不计 crash 配额、等待 avail 恢复、`resource_backoff_wait/resume/exhausted` 事件、不删 pidfile）；46 logic / 95 full passed。已用新 supervisor 重启：supervisor 22340 / guard 7012，heartbeat fresh；当前 `avail` 11356MB。root `ses_etnv...` 已于 01:39:37 `terminal reason=completed`（seq 3081），守卫未误终止。**残余**：avail 长时间低于 6144MB 时退避上限（默认 600s）后显式 `watch_resource_exhausted` 退出，需人类降载后重启。
> - **未闭合/待裁决（三值）**：① **核 shard 回收根修 A+B 已落地**（人类 2026-12-10 裁决；`aep/pool.py` `shard_serviceable` 去粘性 + `reprobe`，`router._recover` 写 failed 前二次探活；新测 4 + 回归 4 = **8 passed**；C 取证增强为可选小项）；② **`model_*` 契约已由 Geass 直接落盘（s0601 1.2.0 MINOR）**：`terminal_event` 1.1.0 / `terminal_view` 1.2.0 / `session_state_view` 1.2.0，pattern 允许 `model_*`；适配器 regex 同步放行（13 passed，含 model_* 保留 / 非法码合成 / 旧 TX 回归）。**遗留**：`governance_submit` 事务 `f34-terminal-model-namespace-20261210` 仍 `awaiting_human`，已被直接 Geass 路径取代——请人类**拒绝/忽略**，避免重复落盘；③ **共享核/桥/app 仍是旧码**：需受控重启才生效（会打断当前在飞回合，待人类窗口）；④ 守卫 1182>500 长期 degraded（清历史 / 调预算 / 作用域策略待人类）；⑤ WP4 known-busy 尾部仍为有界近似，真实长回合活测未做；⑥ 全量 typecheck 未跑（仅 vitest 编译）。
> - **task_id 台账**：组 lead `ses_da48048b6ffedQ6zQOSiZiE8CH`；WP1 `ses_da47d96efffeiJCeue772MQiIi`；WP2 `ses_da47d46b8ffe26jSHrVfy8IZOt`；WP3 `ses_da46ab049ffe9J2vO26Pm0H4kf`；WP4 `ses_da46a6674ffeOIHswBUpmPrFof`（续接补事件路径）；Geass 落盘 `ses_da3fc8db3ffeWXn7hGy10uReQ3`；GN-004 `ses_da44b1f6bffeoMFe7gttU6O8hy`。
> - **接续入口**：人类拒绝/忽略 pending governance transaction；确认重启窗口（核/桥/app）后复验「failed 回合 UI 显示语义化失败而非悬挂/假成功」；守卫 budget 决策。

## 2026-12-09 · 任务结束后换模型/provider 未跟随（「锁死首轮模型」）根因修复（主线程 G2 · 模块i/0 + 模块8/16）

> **G2**：人类指令原文「检查：现在tui或者gui是否会存在，一旦启动了某个任务之后，中断或者任务结束后，再次输入任务但已经切换模型后，未能正确切换provider而是会锁死第一次发出请求时的模型。如果存在，修复该问题。正确的做法，在agent运行回合期间是同一provider，但在再次人类输入并改变provider后，应该跟着改变」。**首屏七字段大状态/阶段不变**（局部模型绑定语义修复；新增 R-1 与 TUI 产品缺口登记）。
> - **结论：问题存在（双层）**。① 核侧真缺陷：终态会话旧 run 已关闭（EventStore 关闭态只接受新 run opener `message.user`），而 `prompt()`/`bind_agent()` 把 `session.model.selected`/`session.agent.bound` 落在 opener 之前 → `EUREKA_SESSION_TERMINAL`，即「任务结束/中断后换 provider 的新回合」被拒或回退首轮绑定。② 客户端缺陷：GUI/TUI 的**新回合 prompt 均不携带 model**，模型只靠 `/agent` bind 传播；bind 被跳过/失败而会话复用时即锁死首轮模型/provider。
> - **修复（逐文件）**：`modules/模块i_EurekaProkaryon/session/execution.py`（prompt 终态分支先 opener 后绑定事件；`bind_agent` 终态暂存 `deferred_binding_events`，下次 prompt opener 后 durable）；`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（`sendKernelPrompt` 可选 `modelRef` → 新回合 prompt 携带 `model:{id,providerID}`；`modelRef=null` 旧行为不变）；`modules/模块16_TUI终端面/src/bridge/client.rs`（`prompt_body(text, agent, model)` + `post_prompt_with_agent_and_model`，旧签名保留）、`src/app.rs`（`resolve_prompt_model`/`prompt_model_ref`，新回合携带当前有效模型）。回合内冻结不变：核 busy+变更 → 409。
> - **验证**：实现叶 3 支（GUI `ses_da4887b59ffeSkgwcq1gCRC1Oa` / TUI `ses_da4883665ffe5TSg3osVDro4V4` / 内核桥 `ses_da487efe8ffeLSQnOS3YiEYQ6L`）；独立验证 2 支（内核 `ses_da478709bffeEXKsZMHWjCOFkH`：A–J 除 E2 全 PASS，红先证 PASS、MD5 证明未改生产码；客户端 `ses_da4782a13ffech9uGf1vGpyRlX`：GUI 5 用例 + 回归 7 files/30 tests PASS，TUI 495 passed/0 failed，红先证 PASS）。变更档 = `.trae/documents/20261209_模块i_prompt模型跟随语义.md`、`20261209_模块8_回合模型跟随修复.md`、`20261209_模块16_TUI回合模型跟随修复.md`；证据 = `test_reports/f45p3_model_follow_independent_verify/verify_record.md`；写面 = `cherry-write-surface.md` **AN**（实现）/ **AO**（独立验证）。
> - **未闭合/风险（三值）**：① **R-1（accepted residual，待人类裁决是否升级）**：终态 `bind_agent` 的 durable 落账延至下次 prompt，跨进程重启且下回合**不带 model**时会回退旧绑定（E2 实测 FAIL vs 理想；两客户端现已改为每回合携带 model，实际影响面小）。备选 B = 放宽 event store 关闭态允许 session 级绑定事件（事件面契约语义变更，须 s0601/评审）；本轮未做。② **TUI 人类侧无法真正切 provider**：`/models` 仍为 trial-static 单模型、provider 取进程级 env——管道已修但「切换」入口仍是产品缺口（未宣称已实现）。③ **真实端到端 BLOCKED**：未用真实 provider 跑「中断→换 provider→再输入」（共享核/桥只读，不启真实实例）；内核/主进程修复须**受控重启共享 Prokaryon 核 + Cherry 应用**后才在实机生效。
> - **下一步（人类 2026-12-09 裁决：先不重启，稍后自行重启）**：待人类重启共享核 + Cherry 应用后 → 实机活测「任务结束/中断后换 provider 再输入」并回报；R-1 是否升级为 B 方案；TUI 是否立项真实模型目录/选择 UI。重启前窗口：代码已落盘但共享核仍跑旧代码，**不得据此宣称实机已好**。

## 2026-12-10 · 思考档位与方言映射（GUI/TUI 显式入口；实现完成 + 通道 A 部分绿；整体未闭合）

> **G2**：人类指令「GUI/TUI 无显式合理的 provider 思考链长度入口；各 provider 写法不同；考虑巧妙优雅方案」。四锚 = `.trae/specs/reasoning-level-control/`；变更档 = `.trae/documents/20261210_模块i_思考档位与方言映射.md`；写面 = `cherry-write-surface.md` AQ 组（含追加 7 文件）。
> - **机制**：统一档位 `auto/off/low/medium/high/max`（xhigh 仅 catalog 声明）→ 复用会话 variant；显式 auto 发字面 `'auto'`（核短路空 options），未设置不携带；方言表唯一真源 = 模块i `provider_dialects.py`；桥只代理核 `GET /api/provider/catalog`；UI 只渲染 `model_capabilities.levels` 合法档 + 近似/不可关闭标注，catalog 不可达 → 控件隐藏/仅 auto。
> - **落盘**：模块i（`provider_dialects.py` 新 + `provider_runner_pool.py` + `http_api.py`）/ 模块0（`u0_provider_catalog.py` + `u0_http_bridge.py`）/ cherry 11 文件 + `agentReasoningLevel.ts` 新 + 三语 i18n / 模块16 4 文件；测试新增/扩展。
> - **验证（主线程独立复跑）**：pytest **133 passed**；cherry vitest **43 passed/3 files**；cargo **527 passed / 1 failed**（既有 `portsel_query_budget_large_index_red_first` FileIndex 50k debug 预算，completion 不引用命令表，隔离亦失败，非本次）。
> - **未闭合（三值）**：① 通道 B MDLT = **BLOCKED**（无 key）；② 人类活测/签收未发生（GUI 需构建重启；TUI `/think` 实发）；③ 组件挂载测试未建（`vitest.config.ts` = A 组 token，按裁决停手）；④ 真实 provider 参数接受度 O1 未验证；⑤ W4 `bridge/client.rs` 编辑中编码损坏后从 2026-12-05 快照恢复，grep 确认 fork/limits/prompt_tokens/providerID/variant/model_ref/usage 均在（2317 行），但无不可变基线逐行 diff，建议合流前人工复核；⑥ cherry 既有 renderer-browser collect 失败（非本次）。
> - **GN-004**：七轮（v1–v6 HARD 8/3/1/3/1/1，v7 CAUTION-PASS HARD=0）。
> - **接续入口**：构建 cherry（`electron-vite build`）+ 重启 eureka → agent 会话灯泡选档 → 发送 → 核生效 → 重挂恢复；TUI `/think high` → 状态行 `think:high`；catalog 不可达时控件隐藏/仅 auto。

## 2026-12-09 · 分叉会话 GUI 失败修复（Prokaryon fork + GUI 侧栏刷新；三次现场修复，待 Cherry 重启复测）

> **G2**：人类指令「分叉会话功能在 gui 上不可用，会显示失败。检查 gui 和 tui 分叉会话的功能，修复该问题」。**不改变现状段/阶段不变**；变更档 = `.trae/documents/20261209_模块i_分叉会话端点缺失修复.md`。
>
> - **根因（四段现场）**：① 2026-12-09 23:04:47 `POST /session/ses_etnv.../fork → 404 未知路径` → bridge 502（默认 Prokaryon 核缺端点）。② 2026-12-10 重启后 409 `fork session_id 已存在`，但 DB 证明子会话已创建且历史完整；根因 = 慢复制（1000+ 事件 5–15s）+ router→shard 连接层重试同 child id → shard 预检 409。③ 2026-12-10 12:13 间歇 400 `fork messageID 不存在`（另一请求 200）；④ 左侧仍不出现：`agents.db` 行在，但 `workspace_key=NULL` 且 `<workspace>/.eureka/sessions.index.db`（左侧列表唯一来源）无该行；根因 = 出生镜像登记只插 sessions 表，未落 workspace_key / 未 upsert 目录。
> - **修复**：`execution.py` fork（边界/全量、白名单复制、id 重映射、lease 续租、严格读、失败 terminal）；**二次** per-child 锁 + 同 child 幂等 201 + router `timeout=120s`；**三次** `round_` 前缀 + 未命中短重读 3×0.15s + details.message_id；**四次 GUI** fork 成功派发 `eureka:fork-session-created` → `Sessions` reload；`SessionService.registerKernelMirrorSession` 落 `workspace_key` + `upsertRootSession`。
> - **验证**：`test_session_fork.py` **17 passed**；独立并发/幂等/对抗探针 PASS；`test_compat_opencode.py` 21 passed、`test_execution.py` 子集 4 passed；renderer `useMessageOperations.f28` **21 passed**；`SessionService.sessionDirectory` + `workspaceSessionDirectory` **42 passed**；`electron-vite build` **RC=0**。**live（kernel 27504）**：`ses_lpq`/`ses_yd`/`ses_adx` 1000+ seq fork 均 200；GUI 等价 200/14.86s；`round_msg_...` 200/9.48s；重复 0.05s 同一 child。
> - **TUI**：模块16 新增 `/fork [messageID]`（最新 user 消息；合成 id fail-closed）；`message.user` 到达时把 `__userN` 采纳为真实 `msg_` id；`cargo test` **516 passed / 0 failed / 1 ignored**，独立复核 PASS。task_id：TUI 实现 `ses_da471fcb1ffeIUeDZaEFYn67ry`、复核 `ses_da46bd194ffe5bnIdN1uArjk2F`；GUI renderer 实现 `ses_da1c9c9f8ffeDfY9cuf2TrK0o2`。
> - **未闭合/风险**：**必须再次重启 Cherry 应用**加载新 main+renderer（当前运行进程仍是旧 bundle）；kernel 已受控重启（PID 27504）。residual：D2 双故障可能 idle+partial；C4 崩溃于复制中 → 201 截断；`_fork_locks` 无回收；fork 逐事件复制（1000+ seq ~14s，120s 兜住）；`round_` 之外非常规 id 仍 400（details.message_id 可定位）。
> - **下一步**：请重启 Cherry（关闭再打开）→ 再点一次 GUI「分叉会话」：预期不再失败，左侧顶部出现新 `fork #1`；既有未入目录的 fork 行会在启动 backfill 时补入。若仍 400，bridge.log 现会带 `details.message_id`，按该 id 精确定位。

## 2026-12-09 · GUI/TUI「旧对话内容闪入新对话」修复核查（GUI 已修+构建；TUI 判 IMMUNE）（主线程 G2 · 模块8/16）

> **G2**：人类报告「重启后于旧会话再次输入任务要求，虽不再闪上下滚，但回合/顺序把一部分之前对话内容渲染进新对话并瞬闪；疑为前几次修复叠加所致；同时检查 gui 与 tui」。**首屏七字段大状态/阶段不变**（局部渲染/事件折叠修复）。变更档 = `.trae/documents/20261209_模块8_旧内容闪入新对话修复.md`（GUI）、`.trae/documents/20261209_模块16_TUI旧内容闪入新对话核查.md`（TUI）；写面 = `cherry-write-surface.md` **AL** 行。
>
> - **GUI 根因（H1，独立验证已复现）**：`FinalReplyReconciler`（fix#2）每 2s 轮询 dirty 命中即 `loadAgentSessionMessagesThunk` 核快照 REPLACE；其「不 clobber」判据仅 `topicLoading`，但 `sendMessage` 在 `addMessage(user)`(`messageThunk.ts:1945`)→`addMessage(assistant)`(`:1974`) 间存在 `topicLoading=false` 启动窗 ⇒ 残留 dirty 时用「尚不含本回合」的核快照冲掉乐观回合 ⇒ 核快照 assistant **无 askId**（`EurekaAgentService.ts:3664-3689`）+ live assistant **带 askId**，相邻被 `coalesceTurnFragments` 当同回合连续 assistant 合并、askId 取首 ⇒ 上一回合 OLD 块折叠进新回合 = 旧内容闪入（下一拍纠正 = 瞬闪）。
> - **GUI 修复（纯渲染层最小）**：`finalReplyReconcile.ts` 新增纯谓词 `isAgentTurnInProgress(messages,runIntentActive)` + deps `isTurnInProgress` + 非流式未收口延迟分支；`AgentSessionMessages.tsx` `syncFromKernel` 的 `needKernelSnapshot` 加 `!(hasSynced && turnInProgressNow)` 门（以 hasSynced 为门，不误伤 mount 冷启/busy 回放），反式对账 effect 注入 `isTurnInProgress`。**未动** `coalesceTurnFragments`/REPLACE 语义/主进程/核/桥/public/vitest.config。
> - **GUI 验证（通道 A + 独立验证叶）**：RED（守卫中性化）→ `expected true to be false`（新回合 assistant 不得折叠上一回合 OLD 块）；GREEN 5 passed；回归 **jsdom 7 files/61 + renderer-browser 10 files/51 = 17 files/112 全绿**；tsgo 仅 4 处既有无关错误；独立验证 **VERIFY_CONDITIONAL**（机器通道全 PASS：含独立自建 RED 场景、mount 冷启/F20 busy/ fix#2 漏吐/终态边沿边界 PASS、无第二可复现成因、无越界；条件=真机重启活测=UNDECIDABLE，交人类）。R2（`isAgentTurnInProgress` 注释称 searching/interrupted 为活动）经核实为**文档偏差、非功能缺口**，已收口叶校正注释。构建 `electron-vite build` EXIT_CODE=0（32s，`out/` 已刷新）。
> - **TUI 结论 = IMMUNE（独立验证 VERIFY_PASS）**：无 GUI 的「回合合并 + 每次 messages 变化重置分页 + 周期性核快照/dirty 对账」管线；数据面 = 单条 append-only `Transcript`（插入序即渲染序），历史仅 `merge_history` 严格前置 + `(message_id,part_id)` 去重，迟到旧帧就地 settle；`/api/event` 全局流不重放。自写 7 条对抗 probe 证有序无重复；`cargo test` 485 passed/0 failed/1 ignored（另有既有 completion 性能预算 flaky，隔离可过）。
> - **未闭合/残余（三值）**：① **GUI 真机重启活测** = `当前不可判定`（需人类用默认 bat 重启加载新 `out/` 后复测「重启→旧会话→再输入→无瞬闪」；当前实例若 `preview --skipBuild` 需重启）；② **TUI 真机活测** = `当前不可判定`（通道 B 未跑）；③ **TUI 相邻残余（全新发现，非本症状）**：Initial-load 竞态下若历史页恰含刚持久化的新 user 消息（live 匿名 `__user` vs 历史真实 id）会**重复新 user 行**（重复的是新内容、旧仍全在前），建议后续 seq 化/邻近去重另立小项；④ **TUI 多页 `load_more` 历史页互序反了**（实现者已登记，需 `HistoryPart` 带 seq 正广播入，非报告症状路径）；⑤ 既有 TUI completion 性能预算测试 flaky（非本改）。
> - **task_id**：GUI 实现 `ses_da4a75c56ffelOHisRryIAflNv`；TUI 实现 `ses_da4a71ee7ffeFNoX9kOCFQ0Zfu`；GUI 验证 `ses_da489756bffeRR90P522G0c6RN`；TUI 验证 `ses_da4895845ffew0qo1shssOlP3G`；收口/构建 `ses_da47eed54ffewi66ahj55QHSDB`。
> - **接续入口**：人类重启 eureka（加载新 `out/`）→ 进旧会话再输入新任务，观察不再「旧内容闪入/瞬闪」；若要自动化，起带 CDP 隔离实例跑 MDLT 通道 B。

## 2026-12-09 · 用户消息「撤回/撤销」：内核受控截断 + CUI best-effort + 用户消息内联按钮（主线程 G2 · 模块i/0/cherry）

> **G2**：人类指令「eureka 现在在用户信息的 gui 上，只有复制和删除两个按钮。增加一个撤回/undo 语义的按钮，使其使用 cui-panguan 系统回滚并正确生效，包括 sqlite 上的 llm 内容」。人类本回合裁决：① 撤回 = 撤回该用户消息及其后全部；② sqlite 回滚 = 直接删 `rm_message`/`rm_part` 与事件行（收敛为单一受控事务）；③ 用户消息直接显示按钮（授权新增 cherry 写面 **AM** 行）。**首屏七字段大状态/阶段不变**（局部能力新增；不宣称整体闭合）。变更档 = `.trae/documents/20261209_模块i_用户消息撤回与内核会话截断.md`；四锚 = `.trae/specs/ursl-user-message-undo/`。
>
> - **根因（已证实）**：Session scope 的 translate/notes/more-menu 对 user 均返回 null ⇒ user 消息只剩 copy+delete；URSL 撤销栈已存在但全在 more-menu 下拉；CUI `cui/session_leg.py` 未接线（只回滚工作区文件）；内核 event-sourced 且无倒带/删除 API。故必须新增内核受控截断，CUI artifact 腿 best-effort。
> - **交付（代码已落地）**：① 内核 `POST /session/:sid/rewind`（`event/rewind.py` 单 `BEGIN IMMEDIATE`：outbox → event_run_terminal → event → event_sequence → rm_* + rm_watermark；`ExecutionService.rewind` busy 门 + 内存重建/8 字段复位；router 转发 + 读模型缓存失效）；② 桥 `POST /api/session/:sid/rewind`（内核截断 + 最后一条 user 时调 CUI/URSL artifact 腿，否则诚实 skipped；返回 `eureka.undo.receipt/1`）；③ 渲染层 user-only 内联 `user-undo` 按钮 + confirm + 收据/blocked 面板 + `clearSessionDirty`/`loadAgentSessionMessagesThunk` 刷新；i18n 三语仅 `messageMenubar.eureka.undo.*`。
> - **验证（通道 A）**：W4 独立验证 `test_reports/ursl-user-message-undo/VERIFICATION.md`：组合集成 32/32 + 适配器 **PASS**；独立复跑 kernel 12 / bridge 12 / guard 3 / cherry f28 15 / f702 browser 12 / receipt-shape 4，均退出码 0。**U1–U6 全 PASS**（U3 有前提、U6 有残余）。关键真实故障点「撤回后再 append 新 user+terminal 不冲突」PASS。
> - **未闭合/残余（三值）**：① **通道 B / MDLT = BLOCKED(no_recipe)**（无 rewind recipe/manifest；桥 liveness 未确证；未直跑探针冒充证据）；② R1 `target.coverage` 固定 complete（artifact 状态由 verdict/residuals 表达）；③ D3 `aep_lease` 不按区间清，依赖执行面 busy 门（直调可绕）；④ D4 U6「刷新后 DOM 消失」缺浏览器 e2e；⑤ append-only 被人类裁决覆盖，守卫本体保留、仅 `event/rewind.py` 单点删除；⑥ 未跑完整 typecheck。
> - **task_id 台账**：W0 `ses_da4886735ffe8MIy5rJmvwdM29`；W1 `ses_da4828e3fffeERNM9PDgfcv9CS`；W2 `ses_da46b43fcffehH05RrdqFj3nUk`；W3 `ses_da48246d0ffepdrtrN0gM0D7zA`；W4 `ses_da45680ffffe3g9zSDnDN4Ge0a`。
> - **人类追加裁决（2026-12-09）**：CUI artifact 腿**接受当前 best-effort**（仅最后一条 user 尝试；历史消息只截断对话，收据标 partial/skipped）；生效由**人类自行重启**（agent 不碰共享核/桥/运行栈）。
> - **接续入口**：通道 B = 新增 `rewind` MDLT recipe + 确证桥/实例，或人类直接实测「用户在 agent 会话发消息 → 点用户消息撤销 → 确认 → 消息及其后消失、再发新消息不冲突」；D4 可并入通道 B UI 环。

## 2026-12-09 · 工具调用生成进度与运行态一致性（代码层完成 + 生产核 C1 证据；UI 视觉/allowlist 待裁）（主线程 G2 · 模块i/0/16 + 模块8/cherry）

> **G2**：人类指令「全面修复该问题。人类感知应该与ui与真实状况保持一致；顺手一起检查tui是否有同构问题」。**首屏七字段大状态/阶段不变**（局部运行态投影/UI 一致性修复）。变更档 = `.trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md`；写面 = `cherry-write-surface.md` **AK** 行（逐文件）。
>
> - **事故现场（已证实）**：`ses_etnv4wmvnarga5hxx5os3lcf` 20:44:25.198 最后 text delta（半句）→ 20:49:06 用户停止（两次 interrupt）→ 281s 内核零事件；outbox 全 published / lease released / 核状态 200 ⇒ 非丢帧/非卡死。根因（高置信，代码硬证）：模型在流式生成 `tool_calls` 参数，`model_runner` 只 `on_activity` 保活不投影、`tool.call` 只在响应结束落账；120s 流间隔墙与 300s V1 都把 tool_calls 增量算作进展；中断后 read model text part 永久 `streaming:true`。
> - **修复 C1–C4（代码层）**：C1 内核复用 `session.status` add-only（`{phase:"tool_call",tools,message_id,phase_started_at_ms}`，每响应 ≤1 条；无新事件类型/无 public schema 变更）；C2 `projector._on_terminal` 关闭 streaming part + `query.list_messages`/`execution.messages` 读时归一；C3 GUI 两条生产路径（chatbox `PlaceholderBlock` / agents `AgentWorkingIndicator`）显示“模型正在生成工具调用：write（已 Ns）”且文本已可见时也显示；C4 TUI 状态行显示 `生成工具调用 … Ns`，无 phase >30s 改“无可见更新”（不再误报“无响应”），phase 在时不置 stalled。
> - **验证**：主线程独立复跑内核 15 passed / GUI main 4/4 / renderer jsdom 11/11 / TUI phase 9 passed；typecheck 仅既有无关错误、本任务文件零新增；真实数据 C2 只读复算事故会话 → 最后 text part `streaming=false/aborted=true/closed_by_terminal=true`（全文保留）。**真实生产核 C1 证据**：22:03-22:04 核/桥/应用重启后，新会话 `ses_nsxoabkgqmfuy38xrtmyfkzw` 出现 3 条 `session.status(phase=tool_call)`（skill/webfetch×2）→ C1 已在真实 deepseek-flash 工具循环验证。
> - **未闭合/残差（三值）**：① 真实 **GUI 视觉复核** = **人类决定自行实测**（2026-12-09 本轮答复「我来实测」；应用/核已在 22:03 重启，来源仍未归因）；② 3 个挂载组件测仅在 jsdom 绿；**人类决定自行实测、不追加 vitest allowlist**（答复「没关系，我来实测」）→ `vitest.config.ts` 零改动，保留 jsdom 证据；③ i18n `eureka.agentProgress.*` **人类裁决接受中文硬编码**（accepted minor 残差，不接线；en/tw 仅运行条两句中文，中文用户无影响）；④ 整窗 reload 期 phase 不透传（`getRecentKernelPhase` 零消费者）；⑤ 观测到 `prompt_assembly.py` / `test_tool_parallel.py` / `SessionItem.tsx` 等 21:55-21:56 外部 mtime 改动，内容与本任务无交集，需 owner 核验（不认领/不回滚）。
> - **task_id**：组 lead `ses_da4dd9e64ffelA8POOmZXLRiBT`；K `ses_da4da1f22ffedKP25pdZGyIqPK`；U `ses_da4da03a9fferJw8gCc9pIGEMU`；T `ses_da4da0340ffeeT6D29Y3s3YzaV`；V `ses_da4cdcc0dffe61KJYJ2ftzmweC`。
> - **接续入口**：人类裁决 ① allowlist 追加 3 测并 Chromium 复跑（推荐）/ 接受 jsdom 残差；② 是否现在做 GUI 真实工具调用回放（需确认 22:03 重启归属与可操作窗口）；③ 是否接线 i18n。变更档 §七 含完整台账与闸门包。

## 2026-12-09 · 批⑤ 只读工具分段并行（已受控重启 + live PASS；写/人机串行屏障）（主线程 G2 · 模块i）

> **G2**：人类指令「p0 的肯定要修，真并行；其他的读的也应该并行。写的、人机交互的，串行阻塞没问题」。**首屏七字段大状态/阶段不变**（局部执行面/工具面语义修复）。变更档 = `.trae/documents/20261209_模块i_EurekaProkaryon_只读工具分段并行.md`。
>
> - **生产取证（7d）**：websearch/webfetch 同消息多调用 23 条；4 调用 20.3s、6 调用 101.1s（串行）；skill 多调用 5 条（≤0.2s）；mixed safe+unsafe 195 条；attach/question/governance 多调用 0。
> - **修复**：`READ_ONLY_TOOLS` 扩为 glob/grep/list/read/websearch/webfetch/skill；分段执行器——连续只读段并行、bash/write/edit/patch/attach_file/governance_submit/question 顺序屏障；外部只读 cap 2（`EUREKA_EXTERNAL_IO_PARALLEL_MAX`）；hint 改为「连续只读段并发 + 屏障 + 勿混副作用」。
> - **验证（代码+单测+live）**：主线程独立 **39 passed**（含 hint≤200）+ **152 passed** 回归 + **6 项分段探针 PASS**；组级 lead 18+20 红先证全绿；两个改动测试文件过正式适配器 PASS。**受控重启后 live**：核 PID 29252（旧）→ **28564**（新，22:03:46 启动，晚于代码 mtime 21:56）；会话 `ses_nsxoabkgqmfuy38xrtmyfkzw` 同消息 3 个 webfetch（7ms 内），3 个结果 **2.18s** 回填（2 ok + 1 外部 404），随后对 404 单独重试；父回合 completed。
> - **task_id**：G `ses_da4ed8bcfffev5fD1O9fmlE240`（L1/L2 组级 lead 内联，无叶）。
> - **未闭合/残余（三值）**：① `task` 在 mixed 批（`[bash,read,task,read]`）仍是屏障（生产 4 条，C2 已覆盖常见形态）；② attach_file/governance_submit/question 保持串行/阻塞（安全边界）；③ 外部 provider 并发默认 cap 2，真实限流待 live 标定；④ 8770 桥仍 down（重启前已 down，日志 14:26；live 走核 API，未动桥）；⑤ 生产 UI 全链路（Cherry/桥）活测待人类复核；⑥ 正式适配器仅覆盖两个改动测试文件，其余回归为 dev pytest。
> - **接续入口**：核已是批⑤新码；真实 agent 发「同消息多个独立 websearch/webfetch/read/skill」prompt 观察批次 wall；若依赖 8770 桥需另行受控启动；mixed 批的 task 屏障如需进一步优化另立小项。

## 2026-12-09 · GUI「最终回复漏吐（尾段/整轮）」修复：反式对账安全网（主线程 G2 · 模块8）

> **G2**：人类报告「最后一段汇报式回复在 GUI 显示不出来，再次输入后 UI 才瞬间弹出；修复该问题并核查 TUI 是否同构」。**首屏七字段大状态/阶段不变**（局部 UI 投递修复，非 eureka runtime 语义变更）。变更档 = `.trae/documents/20261209_模块8_最终回复漏吐反式对账修复.md`；证据包 = `test_reports/final_reply_drop_20261209/run_20261209_2002/`（EVIDENCE_ROOTCAUSE.md + FOLLOWUP_TRIGGER_EPISODE.md）；写面 = `cherry-write-surface.md` 新增 **AJ** 行。
>
> - **根因（硬证；非 2026-12-08 的 settle 宽限假说，而是另一机制）**：`SessionStreamBus.publish` 在该会话无订阅者时丢整帧并 `onDrop→sessionRelay.markDirty`（`EurekaAgentService.ts:4527`）；渲染 `AgentSessionMessages.syncFromKernel`（effect deps 含 `sessionMessageCount`）仅 mount/count 变化时读 dirty；丢帧期无帧落 store ⇒ count 冻结 ⇒ dirty 无人消费 ⇒ 不主动对账；只有下次输入（新帧改 count）或重挂载才 `clearSessionDirty+loadAgentSessionMessagesThunk` 强拉核快照 ⇒ 上一段回复「瞬间弹出」。触发=视图卸载/钻取/路由切换/后台（含重挂 churn）；发布键↔订阅键**恒等**（非 id 错）；48h 取证 **尾段丢 8 例 + 整轮丢 55 例**。
> - **修复（方案 P，纯渲染层最小写面）**：新增 `services/subagent/finalReplyReconcile.ts`（有界协调器：挂载期 2s 轮询 `isSessionDirty`，dirty 且非流式 ⇒ 清 dirty+拉核快照；流式态延迟不 clobber，核探针确认 idle 才收口；单飞；卸载清理）；`AgentSessionMessages.tsx:952-1011` 单区段接入（`syncFromKernel`/订阅生命周期逐字未改）。**不新增 IPC 通道、不改主进程/preload/shared/vitest.config.ts**。
> - **验证**：红先证（关轮询→核心红锚 FAIL）→ `finalReplyReconcile.test.ts` **9/9 PASS**（主线程独立复跑确认 9 passed）；回归 renderer-browser 9 文件 43 tests（A2 报；GN-004 独立复跑 snapshotLoop 6 + 本单测 9 确认）。**GN-004 独立观察：未见硬阻断 / 无 SOFT_BLOCK**；独立确认 `runInitialSnapshotSyncOnce` 为在途单飞（**非 once-only，安全网有效**）、非 clobber 与 `getKernelRunningState` source 域对齐、snapshotLoop GetHistory≤2 红锚通过。观察项 O1–O4（既有假设/低耗/有界/契约桩）+ O7（变更档行号漂移，非功能）。
> - **TUI 同构核查（B 叶）**：**IMMUNE（非严格同构）**——TUI 无 turn 订阅器/settled gate/宽限，迟到文本一律 apply + 全文快照兜底，不会「最后一段等下次输入才出」；**残余**：TUI 连全局 `/api/event` 无 session_id/after_seq/Last-Event-ID、全局流不重放，断连窗口丢最终帧会截断、需切会话/重启才补（与 GUI 机制不同）。仅新增诊断测试（`event_adapter.rs`），`cargo test` 474 passed。证据 = `test_reports/tui_final_reply_20261209/run_20261209T195751/`。
> - **未闭合/残余（三值）**：① **真实 UI 丢帧活测** = 当前不可判定（需 dev 实例制造无订阅丢帧→停留不输入⇒≤2s 自动补回；人类活测）；② 生效方式 = 渲染层改动，dev HMR 自动生效 / prebuilt 需重建+重启；③ **订阅引用计数缺陷**（`sessionStreamIpc.ts:510` 单句柄 `if has(sessionId) return` + 渲染侧多组件同 id 订阅 + 单 unsubscribe 误杀仍挂载视图）= 当前不可判定（未取红先证，未改）；若确证为「挂载期订阅丢失」根因，可另立小项恢复 live 流式；④ TUI 断连丢尾帧（全局流无回放）另案。
> - **task_id**：A1 证据 `ses_da558f053ffeT7PP7k4SwvwesZ`（续同一）；B TUI `ses_da558ae2fffeSjhzHqds8051aE`；A2 修复 `ses_da539ea98ffe3XavvFNhaCo2Jc`；GN-004 `ses_da52e9e93ffegDIs7C9Vuq0HAc`。
> - **接续入口**：dev 实例发一轮含工具调用的汇报回合，制造视图切换/钻取（触发无订阅丢帧）后停留不输入，观察末尾回复是否 ≤2s 自动补回（旧行为需下次输入）；或直接跑 `vitest --project renderer finalReplyReconcile`。

## 2026-12-09 · UI 流「闪上下滚」修复（主线程 G2 · 模块8/cherry）

> **G2**：人类报告「eureka 现在每次重启，每次在旧会话中再次输入任务要求，ui 流会有很奇怪的『闪上下滚』」。**首屏七字段大状态/阶段不变**（局部渲染层滚动落位修复，非 eureka runtime 语义变更）。变更档 = `.trae/documents/20261209_模块8_UI流闪上下滚修复.md`；写面 = `cherry-write-surface.md` 新增 **AI** 行（逐文件列名；不改主进程/核/桥/`public/**`/`modules/**`/`.eureka/**`/`vitest.config.ts`）。
>
> - **根因（两处叠加；已独立复现，非自述）**：① `AgentSessionMessages` 挂载时 `useScrollPosition` 恢复位置——`window.keyv` 默认 `MemoryStorage`（不跨重启持久），重启后为空 ⇒ `scrollTo(0)` + 50ms 重试 = **强制顶部**；与 `useStickToBottom` 80/200ms 落底在挂载窗内竞争 ⇒ 进旧会话先顶部/旧位置再跳底。② 已加载多页后 `messages` 变化把 `displayMessages` 重置回首页（5 条）⇒ 内容塌缩+补页，实测 `sh 2030→1030→2030`、`top 1000→0→1000` =「再次输入任务要求」时的上下闪。
> - **修复（最小）**：`useScrollPosition` 新增 `options.restore`（默认 true，其它 4 消费方零变更）；`AgentSessionMessages` 传 `restore:false`（落位交 `useStickToBottom` 独占）；`useStickToBottom` 去掉挂载窗内 RO 锚底抑制（去竞争后允许首内容增高即落底，80/200ms 兜底与释放抑制保留）；`loadedGroupLimitRef` 保留已加载页窗口（发送/集合变化不再塌缩）。
> - **验证（通道 A，独立验证叶）**：真实 Chromium `renderer-browser`。独立临时回滚 3 源文件复现 **RED 3 failed**（顶部滞留 93ms / 停旧位置 600 1 帧 / sh 2030→1030）；还原后 **GREEN 8 passed ×3 稳定**；回归 **12 browser 文件 65 + 3 jsdom 文件 14 全 PASS**；源码还原 SHA256 MATCH。`typecheck:web` 仍有 4 条**与本改动无关**的既有错误（f702 SemGui 两测试 + remarkClickableFilePaths），本改动文件零诊断。
> - **task_id**：实现叶 `ses_da563d6edffesw0BSjX9GIyQQQ`（含续接：测试加固）；独立验证叶 `ses_da54b45caffeHNDF1aKmS4iA5T`。
> - **生效/残余（三值）**：已 `electron-vite build` **EXIT 0**（20:22，`out/` 刷新）；当前运行实例 = `electron-vite preview --skipBuild`（19:31 启动，读旧 `out/`）⇒ **需人类重启 eureka 才加载新渲染层**。**真机 UI 活测 = BLOCKED/待人类**（无 CDP；未重启共享核/桥）；通道 B 未跑。低风险残余：内容首现到 RO 锚底仍可能 ≤1 帧顶部（rAF 固有）；首 200ms 键盘上滚更易被 re-anchor（鼠标滚轮即时释放）；`restore:false` 下 keyv 少量 dead write。
> - **接续入口**：人类用默认 bat 重启（prebuilt）后复测「重启→进旧会话→再发任务」不再闪（dev/HMR 路径直接生效）；若仍闪，先抓 scrollTop 轨迹（同 browser 用例）区分是否第三成因。

## 2026-12-09 · mmx（MiniMax）媒体生成三适配器：图片/视频/音乐 + 配套 skill（主线程 G2 · 宣传模块）

> **G2**：人类指令「调研 mmx 的 API，在宣发模块文件夹下制作视频适配器、图片适配器、音乐适配器模块；llm 通过运行一个脚本追加参数即可调用；参数要充分对齐映射三种生成能力，不要有遗漏；要稳定鲁棒；各适配器有充分说明并制作对应 skill（用 skill-creator 完成）」。**首屏七字段大状态/阶段不变**（宣发侧工具面新增，非 eureka runtime 变更）。变更档 = `.trae/documents/20261209_宣传模块_mmx媒体生成三适配器.md`；四锚 = `.eureka/specs/mmx-media-adapters/`（spec/topology/tasks/checklist/note）。
>
> - **勘察钉死的事实**：`mmx` = **MiniMax 开放平台**（本机无 `mmx-cli`）；key `sk-cp-…` = **M Plan 订阅 Key**；区域 = **CN**（`api.minimaxi.com` 可用，`api.minimax.io` 返回 2049）；参数真相源 = 官方 **OpenAPI JSON**（已下载 23 份原文到 `宣传模块/docs/_raw/`）。
> - **交付（22 件 / 799KB）**：`adapters/mmx_core.py`（传输底座：两套信封归一/错误映射/重试幂等/Deadline/原子落盘/cost/日志遮蔽）+ `adapters/mmx_cli.py`（参数引擎：Field 声明→argparse→嵌套请求体→校验）+ 三适配器（图片 6 子命令 / 视频 6 子命令 / 音乐 4 子命令）；`docs/00_*`（API 参数全集规格）+ `docs/01/02/03_*_adapter.md` + `04_smoke_evidence.md` + `05_independent_review.md`；`tests/test_offline.py`；`README.md`；`.opencode/skills/mmx-{image,video,music}-adapter/SKILL.md`。
> - **验证（不宣称三能力全绿）**：离线 **31/31 PASS**（独立核对用 socket 阻断器 3/3 生效证实零网络）。真机冒烟（串行省配额，合计 ≈¥0.783）：**图片 ✅** 12.5s / 257775B JPEG / ¥0.143；**视频 ✅** 33.7s / 225631B MP4 / ¥0.64（4 次轮询 running→succeeded）；**音乐 ❌ HTTP 410 / api_code 2153「no longer available to new users」= 外部停服，非适配器缺陷**（原文留档 `out/evidence/music_410_2153.txt`）。C1 参数完整性 = 独立方自建脚本从 OpenAPI 递归提取 71 字段路径三向差分，**真实缺字段 0**（21 条机械未匹配经 dry-run 实测全为别名/语义糖）。C4 失败路径：假 key→rc3、`--n 99`/`--duration 3`→rc2、不存在 task→rc2、v1 只读负例实证「HTTP 200 未被当成功」。
> - **实测裁决（对规格冲突口径）**：① **M Plan 订阅 Key 可直接用 H3 族**（H3-Image / H3-Lite 均真实成功、无 2061/2068）⇒ `guide_video.md`「H3 需按量购买」对本 key 不成立；v1 Hailuo 仍不可判定。② `api_code 2013` 一律 → **EXIT_USAGE(2)**，故「查询不存在的 task_id」= 2（非 4）；`00_shared §3.5` 已按「原文保真+更正注记」更正。③ 音乐对新增用户**永久不可用**。
> - **真机暴露并修复的真实缺陷**：`宣传模块/mmxapi.md` 格式为 `key:` **换行**后跟 key，而 `_read_key_file` 只在同行取值 ⇒ 全部离线测试绿但真跑必炸；已加「key 标记行为空 → 向下取首个非空行」定向兜底（3 条回归断言，掩码验证 `sk-cp-…H5Vo`）。
> - **独立核对发现并处置**：4 警示（W1 音乐证据缺落盘 / W2 退出码口径冲突 / W3 成功 `--json` 未落盘 / W4 `role=base_video` 在 create 端点静默放行）+ 2 提示（P1 not-exist 文案误导 / P2 README ②③ 是可花钱命令）已全部处理；W4 修为 rc=2 中文报错并新增离线测试（31 项）。
> - **task_id 台账**：规格 图`ses_gh6oexfjym2rab4l5uiocgqs` / 视`ses_udagejtibsaolgliggtc5c2y` / 音`ses_3rodlro6aeuiz4gphxo3jvxc`；core`ses_cmtcwf2ken4feo57pvbdcsa3`；适配器 图`ses_cp6bixjnxnkbwhw7rvug4oye` / 视`ses_2lxjgvx2dbqjdklnl7rctucr` / 音`ses_numxucib34u3h5spf6tom4rn`；key 修复`ses_axfsw4temk4wzf4y7lqml3ll`；取证`ses_bfqdc2fiaoau7hcf547o33hn`；离线测试`ses_qspicjvd5y3ti36vfshlhea6`；2153`ses_mg5fdgbtz7eincgjkxowkwsy`；skills lead`ses_pw57s6apv2lq2r7ppcnv4bt5`（叶 video`ses_m45y5xns4o7hasvtmxac5rzs` / music`ses_kk3xtk6mj5xrutksukq4y62t`）；README`ses_td7ya4gcqja3dk7dupm22wcg`；独立核对`ses_slncyg5a6lqkpkwmumla4udh`；6 项处置`ses_bnn5tnw4hburkqmdh4ovtjji`。超时未返 id：W1-lead 首派、W2-cli（产物经主线程独立复跑确认可用）。
> - **未闭合/残余（三值）**：① 音乐可用性 = **已证实不可用（410/2153，永久，对新用户）**，需换 key 或换方案（MiniMax Audio / 开源 MiniMax-Music3）；② 视频 v1（Hailuo）真机可用性 = **当前不可判定**（未冒烟，规格推断不含于 M Plan 订阅）；③ 音乐是否实际扣额度 = **不可判定**（响应无 usage）；④ `content.url` 过期秒数 / SSE 帧结构 / `audio_setting` 与模型耦合表 = 官方无原文，**不可判定**（已写入各文档「已知限制」）；⑤ 通道 B 用「真实脚本+产物 sha256 核验」替代 `test_entry_adapter.py`（该适配器服务产品测试资产，非宣发工具），置换理由已在 note D7 显式登记。
> - **待人类裁决**：① `宣传模块/mmxapi.md` 明文存 key，是否迁至 `.mmx_key`/环境变量（本轮未动该文件，人类所有）；② 音乐是否需要换 key 或改走替代方案。
> - **2026-12-09 追加：人类 case 真机验证「少女图 → 10s 电影级视频」PASS（同时暴露并修复第 2 个真实缺陷）**：① **缺陷**：`--first-frame/--last-frame/--ref-image` 传**本地文件**时被原样写成 `"url": "D:/…jpg"`（既非公网 URL、非 `mm_file://`、非 `data:` URL）⇒ 违反 schema，**「本地产图→直接做视频首帧」这条最常用链路原本走不通**；已修：本地文件按 magic bytes 判 MIME 自动转 `data:image/<fmt>;base64,…`（视频转 `data:video/mp4`），`http(s)/mm_file/data:` 原样透传，非法值 rc=2，体积护栏 30MB/50MB/请求体 64MB，dry-run 打印自动截断不刷屏；同规则应用到 `mmx_image.py --images-image-url`；新增 6 条离线测试（**PASS 37/37**）。残余：v1 `--first-frame-image`/`--subject-image` 未纳入本地转换（按范围只做 v2 + image）。② **图片**：`MiniMax-H3-Image` / `1K` / `21:9` / `jpeg` → 12.06s，`out/case_girl/h3-generate_20261209_194124.jpg` **323 516 B / 1568×672（比 2.333）** / sha256 `3754cd31…a575c65` / ¥0.143。③ **视频**：`MiniMax-H3` / `768P` / `duration=10` / `ratio=21:9` / `generate_audio` / `--first-frame <上图>` → 206.4s（21 次轮询），`out/case_girl/v2-generate_20261209_194511.mp4` **1 825 308 B / 1536×672 / h264 24fps / 10.125s / AAC 32kHz 立体声（双 track vide+soun）** / sha256 `ecf6e4ef…c085119e` / task `472119988593259` / ¥5.00；`usage.input_image_count=1` ⇒ **data URL 首帧被服务端接受**。④ **主线程独立核验（非叶自述）**：自解 MP4 box（`mvhd` 10.125s、双 `trak`、`hdlr`=vide/soun）+ 自解 JPEG SOF 1568×672 + **抽首帧与源图 32×32 灰度比对 corr=0.9999 / MAE=3.29** ⇒ 视频确实由那张少女图起帧；另出 `out/case_girl/preview_contact_sheet.jpg`（0/3/6/9.5s 四帧 2×2，人类可点开看）。⑤ 花费合计 **¥5.143**；未降级（H3+768P 一次成功，无 2061/2068/2022）。
> - **接续入口**：`宣传模块/README.md` 30 秒上手；agent 应优先读 `.opencode/skills/mmx-{image,video,music}-adapter/SKILL.md`；API 参数真相源 = `宣传模块/docs/00_*`；复跑验证 = `python 宣传模块/tests/test_offline.py`（31 项，零花费）。

## 2026-12-09 · 集群树顶栏「工具 N」改为本回合全部工具调用（含 subagent）（主线程 G2 · 模块12/cherry）

> **G2**：人类报告「集群数 UI 的工具数统计语义有误：应指代单回合所有工具调用数（含 subagent），现在只有主线程的数字」。**首屏七字段大状态/阶段不变**（局部 HUD 统计语义修复）。变更档 = `.trae/documents/20261209_模块12_集群树回合工具数聚合.md`；写面 = `cherry-write-surface.md` 新增 **AH** 行（人类本回合选择 A：渲染层聚合 + 授权新 hook/测试）。口径：本回合全部（根+所有当前回合子代理，含孙辈）；复用子代理只计本回合部分。
>
> - **根因（勘察）**：`ClusterTreeTrigger.tsx` 的 `turnView.tools: rootTurn.toolCount`；`useRootTurnMeta.ts:183 countToolBlocks(根会话主题, userIndex+1)` 只扫根会话，子代理 TOOL 块在各自 child 主题 ⇒ 漏计。
> - **修复（方案 A）**：模块12 纯函数 `turnToolCount.ts`（`countTurnToolBlocks(messages,blocks,fromMs)` / `combineTurnToolCount(root,children[])`，null≠0 诚实语义）+ cherry hook `useClusterTurnToolCount.ts`（面板打开才读子会话 `dbService.fetchMessages(childTopic,true)`；终态缓存、running ≤2s 节流、失败 fail-soft 不伪造）+ Trigger 接线 `turnView.tools = 聚合 total`。裁剪线 = 本回合起点 `rootTurn.startedAt` ⇒ 复用子代理只计本回合；含孙辈（`scopedWithOptimistic` 全量子树）。
> - **诚实/边界语义**：`root null` ⇒ 顶栏整项省略；`enabled && fromMs 非法但 rootCount 有效` ⇒ 显示 root-only 下界（`complete=false`，修 GN-004 SW-2）；子 null 排除出求和但 `complete=false`（不当 0）。
> - **验证（代码+单测层，不宣称全绿）**：module12 `turnToolCount.test.ts` **8/8**、cherry `useClusterTurnToolCount.logic.test.ts` **5/5**（红先证反事实断言，主线程复跑 EXIT0）；module12 `tsc --noEmit` EXIT0；cherry `typecheck:web` 仅 4 条既有无关错误、本改动三文件零诊断。独立 GN-004 观察：无硬阻断；SW-2（fromMs 非法丢根计数）/O-7（running 节流计时器被父层重渲染饿死）已修并复跑双绿。
> - **task_id 台账**：实现叶 `ses_da594db0affeIxYHIwK65Byb3n`（多轮续接）；GN-004 `ses_da5857374ffe9aQmIm4C6SO5h5`。
> - **未闭合/残余（三值）**：① **真实运行态活测未做（当前不可判定）**——面板实开下「工具 N」是否等于 root+子+孙本回合数、复用不重复计，需 CDP/MDLT 观测；② cherry `renderer-browser` 既有 panel 回归未跑（静态核对无测试断言旧 `tools=rootTurn.toolCount`，预期不破，建议定向回归确认）；③ `currentWindowKnown=false` 时过度集合被 fromMs 兜住，但同时间段并发、非本回合的子代理仍可能被计入（既有诚实回退降级面）；④ 静默少计（块与消息时间都非法跳过）未反映到 `complete`；⑤ `domain/index.ts` 实现中曾试加 barrel 后回退（最终无该导出、domainParity 通过；module12 属 §4.1 非 cherry）。
> - **接续入口**：起带 CDP 的隔离实例（§4.15 offset）发含子代理/复用的一回合 prompt，观察 `data-cluster-turn-tools` 含子代理且复用不重复计；或直接跑 `renderer-browser` 定向套件（`ClusterTreeTrigger*` / `R4Hud.r4` / `ClusterTreeTurnMeta.r5b`）。

## 2026-12-09 · 批④ 委派并行语义修复（已受控重启 + live PASS；待生产 UI 全链路活测）（主线程 G2 · 模块i）

> **G2**：人类指令「全面修复；使得 LLM 意图是并行的时候就是真并行」。**首屏七字段大状态/阶段不变**（局部执行面/工具面语义修复）。变更档 = `.trae/documents/20261209_模块i_EurekaProkaryon_委派并行语义修复.md`。
>
> - **生产取证（只读 truth_eureka.db，48h）**：带 task 的 assistant 消息 47 条（32 单 task / 15 ≥2）；可配对 11 条多 task 消息的 child 启动差 ≤0.15s、区间两两重叠 → 同批 task 本已真并发；68 条 task 结果含 4 `task_timeout`（3 个 child 恰 600.0/600.1s interrupted）、11 `task_failed`（10 次 child `model_timeout`）。
> - **修复 C1–C6**：C1 工具面 fan-out 提示（task 静态/动态描述 + `DELEGATION_BATCHING_HINT` 仅 eureka）；C2 顺序路径 `read+task` 提前 task、副作用批保序；C3 第二遍并发 await + 原序回填；C4 task await 改「600s 无进展窗口 + 3600s 硬顶」（覆盖批③无条件 600s）；C5 失败/超时 content add-only 带 `child_session_id`+`subagent_type`；C6 流式 tool_call 缺 index/id 硬化 + uuid 唯一 id。
> - **验证（代码+单测层 + 1 次 live probe，不宣称技术全绿）**：组级 lead 249 passed / 0 failed；主线程独立复跑 58+80+111=**249 passed / 0 failed**，独立行为探针 **6/6 PASS**；未走正式适配器取证（开发期 pytest）。**受控重启后真实并行注入 PASS**：会话 `ses_b21y631f8y8mk0k3b3w0k4qv`，同一条 assistant 消息 3 个 task（7ms 内）、3 个 child 创建差 93ms、span 29.8/12.1/8.0s、**3/3 区间重叠**、task result 全 `ok/async/completed`、父回合 46s；父最终报告 A=1043 `.py` / B=88 `.md` / C=20 目录。
> - **task_id**：G `ses_da591f520ffe2TvB3EOIb2wO6O`；L1 `ses_da58d3557ffebJ8l7OmecvQbeK`；L2 `ses_da58d0a6fffeeP9sR8XqrqYV8c`；L3 `ses_da5890f0affeGAqyd7HRvaqw0v`；L4 `ses_da588cc9effeJMWtgXhWzauxrH`。
> - **未闭合/残余（三值）**：① 运行核已受控重启 **PID 36576**（旧 28320 已停；guardian respawn_ok generation 2），新语义已加载；**8770 桥重启前已 down（日志停在 14:26），非本次重启造成；若生产 UI 依赖 8770 需另行受控启动**；② C4 语义覆盖批③「无条件 600s」为「600s 无进展 + 3600s 硬顶」，若需回退单独回退 C4；③ 输入 steer 仍排队到回合末、terminal 清空 pending（本批不改，另批裁决）；④ 跨 shard/LRU 重建 child 的 epoch 联动仍降级（C4 的 seq 进展可读 durable frame，但父子联动按 is_resident）；⑤ 生产 UI 全链路（Cherry/桥）活测仍待人类复核。
> - **接续入口**：已完成受控重启 + 真实 agent live probe（见上）；下一步在生产 UI 全链路复核（若依赖 8770 桥需先受控启动）；如需更深的 fire-and-continue，另立 non-blocking task 设计（本批未做）。

## 2026-12-09 · 上下文用量展示（GUI 小水杯 + TUI 状态行，复刻 opencode）（主线程 G2 · 模块8/16/0/i）

> **G2**：人类要求「GUI 与 TUI 都缺合理的上下文长度与进度百分比展示，调研 opencode 做法并复刻」。**首屏七字段大状态/阶段不变**（局部展示能力新增）。口径经人类两次钉死：**分子 = 最后一条带 token 的 assistant 消息的 `usage.prompt_tokens`（=适配层 `tokens.input`），即该轮实际**上传给供应商的整包输入 token 数**（system+工具+工具返回+全部历史+本轮输入+附件），供应商计数=真值；不含 output/reasoning**（实证：单句中文输入 `prompt_tokens=115177`、`total=prompt+completion`、`cache.read` 属输入子集）。分母 = 模型 `limit.context`（配置值，UI 标注「上限为配置值」）；`% = round(input/limit*100)`；阈值 ≤30 淡绿 / ≤70 淡黄 / >70 淡红。**未知分母→降级：只显 tokens 无 %，不伪造**。

> - **契约/核/桥（模块0/i）**：`provider_contract.json` model 值支持对象形 `{"model": "<ref>", "limit": {"context": <正整数>}}`（`u0_provider_catalog` 向后兼容字符串；非法 limit fail-closed）；桥新增 `GET /api/providers/limits`（未知→null，契约坏→不 500）。deepseek 三 ref `deepseek-v4-flash/pro`、`deepseek-flash` 按人类裁决=**1000000**；qwen2.5-0.5b=32768；MiniMax-M4 未知→null 降级。契约/归一/合并测试 28+33+5 passed。变更档 `20261209_模块0_上下文用量contract扩展.md`、`20261209_模块0_上下文窗口值deepseek1M与受控重启.md`。
> - **TUI（模块16 Rust）**：`bridge/client.rs`+`event_adapter.rs` 捕获 usage/limits；`ui/layout.rs` 状态行 `Ctx <input>/<limit> (<pct>%)` + 阈值配色 + 未知降级；`cargo test` **473 passed**。变更档 `20261209_模块16_上下文用量TUI状态行.md`。
> - **GUI（模块8 cherry）**：新增 `ContextUsageCup.tsx`（**小水杯**水位+三色，非环）、`useSessionContextUsage.ts`/`contextUsageModel.ts`（纯派生）、挂 `AgentSessionInputbar` `topContent`；分母经主进程 IPC `eureka-provider-limits:get`（`prokaryonProviderContract.ts` 保留 limit.context、不被 provider 同步冲回）+ preload `eurekaProviderLimits.get()`；tooltip（输入/上限/%/provider/model + 「上限为配置值」）+ 点击详情面板；i18n zh-cn/en-us/zh-tw。`vitest.config.ts` renderer-browser include 追加一行（人类 2026-12-09 授权，与 AI 头像同例）。renderer 逻辑 **17 passed** + 浏览器 **4/4 passed**，适配器 verdict **PASS**（2048/§4.16，证据 `test_reports/e2_context_usage/green_20261209T090955Z/`）。写面 = `cherry-write-surface.md` AF 行。变更档 `20261209_模块8_上下文小水杯展示.md`、基线 `20261209_模块8_上下文用量展示_基线.md`。
> - **位置与历史修复（2026-12-09 人类反馈后）**：① 位置——新增 `InputbarRightSection`，槽顺序 `[rightToolbar][contextUsageSlot（水杯）][翻译][发送/停止]`，水杯=右下第 3、不占额外行（home+agents 双输入区）；DOM 顺序测试 7/7。② 历史——chatbox 打开即 `loadTopicMessagesThunk` 兜底；agent 会话主进程 `EurekaAgentService.kernelMessagesToPersisted` 从核 `tokens` 物化 `message.usage`（此前丢弃）→ 打开历史会话即刻按 `usage.prompt_tokens` 计算；assembly 7/7 + main 4/4 + 回归 59/59。重建 `BUILD_RC=0`（新包含 `context-usage-cup`/`inputbar-right-section`）。变更档 `20261209_模块8_小水杯位置与历史用量修复.md`。残余：适配器正式 PASS = `BLOCKED(resource_rss_high)`（vitest 进程树 2.5GB>2048；功能性直跑绿为补充证据）。
> - **生命周期正确性修复（2026-12-11 人类反馈：压缩/重启/fork/切模型异常）**：① **分母**改为「产生该 usage 的 assistant 消息自身模型」（`message.model.id`→limits），切当前模型不再错算，详情显示归属模型；② **压缩纪元**——桥 `GET /api/session/:sid/compaction` + 主进程 history 信封 `kernelSessionId/lastCompactedSeq/lastCompactedAt/hasAppliedCompaction`（持久化、跨重启）+ 渲染层 `compactionByTopic` + 实时 `useCompactionStatus.upto_seq`；hook 只取边界后 assistant，边界后无 assistant→`compacted`（不回退旧大数）；③ **重启**——usage-only 同 seq 可落定、已加载排除 `historyStateByTopic`、失败残留重试（chatbox Dexie + agent 核 history 双路径）；④ **fork**——子 topic `agent-session:<childCherry>` 只读自身消息、继承历史按自身最后 assistant 的模型/纪元计算。测试经适配器全 PASS（logic 27 / assembly 10 / main 7 / inputbar 2 / browser 7，`test_reports/cupfix_20261211/`），typecheck 改动文件 0 新诊断，`BUILD_RC=0`。变更档 `20261211_模块8_上下文小水杯取数正确性修复.md`；写面 AV 行。残余：legacy 压缩无 `upto_seq`→`epochUnknown`（UI 显式提示「用量可能为压缩前」，改核才能取旧边界）；真实压缩/重启/fork 端到端 = **BLOCKED（待人类活测）**。
> - **机制充分加固（2026-12-11，P0 会话上下文投影重构）**：把水杯从「最后一条消息 + 当前上下文」启发式重构为**边界感知 + 多源对账 + 显式状态机**。① 统一边界（压缩 `upto_seq` + **清空 `type:'clear'`** + 分叉 + 撤销/删除，取 latest boundary；边界后无 assistant → `compacted`/`cleared`，绝回退旧值）；② **seq 守卫 + 来源优先级 + 幂等合并**（usage 单调保护：旧/无 usage 快照不覆盖已有 usage）；③ **状态机** `no_session/loading/empty/ready/degraded/compacted/cleared/interrupted/epoch_unknown/error`；④ 模型复合解析（`provider:model`→裸→name→selected→降级）；⑤ provider-aware 上传输入（`prompt_tokens` 优先，缺则 `input_tokens`+cache 分离求和且不重复；核 `_normalize_usage` additive 已改，**需重启核**才对非 OpenAI 生效）；⑥ limits 新鲜度（`eureka-provider-limits:changed` IPC 广播 + 聚焦/切换刷新 + 退避重试）；⑦ 历史 tail 已核验；⑧ `data-state/epoch/model-ref/percent` 观测锚点。测试经适配器全 PASS（logic 51 / assembly 17 / projection 9 / browser 8；main 套件 `BLOCKED(resource)` 直跑 41，`test_reports/ctxproj_20261211/` + `ctxproj_fix_20261211/`），`BUILD_RC=0`。变更档 `20261211_模块8_上下文投影边界感知重构.md`；写面 AW 行。R1 legacy 压缩边界未知已升为显式 `epoch_unknown` 态（不冒充 ready/旧值）；R2 同名裸 model 歧义 accepted。**P1 同构**（cost/token-s/contextCount 共享事件流）待收敛；**P2** legacy 压缩核边界 / 非 OpenAI usage 映射。
> - **未闭合/残余（三值）**：① **实时 GUI 视觉复验 = 当前不可判定（BLOCKED）**——当前运行栈为 prebuilt chatbox、无 remote-debugging 口，9333 不可连；需人类活测或起带 CDP 的隔离实例（功能代理：主进程 IPC 读同一契约 + 17 条逻辑单测钉死公式/阈值/配色）。② 分母为配置值（非供应商真值），已如实标注；MiniMax-M4 无值→降级。③ 人类提到的「provider 应可填 maxtoken」目前落点为 `provider_contract.json`（可填）；**GUI 设置页逐模型可编辑 context 字段未做**（如需另立小项）。④ 旧核重启前调用 qwen 对象形会 model_missing 的风险已随重启解除。
> - **task_id 台账**：组 lead `ses_da638d1e5ffeH05zFL4881FGRc`；契约/核/桥 `ses_da632e256ffe43KwoBDd118MrL`；TUI `ses_da632be76ffeh0JVFXuKTJAnKt`；独立验证 `ses_da6239ecbffePoKzJNrcnEJj76`；GUI Phase C `ses_da6189f49ffe7l5t6Flt8Ziyr0`；E1 窗口值+重启 `ses_da5f492e4ffeOV4rdEOIMVCk1i`；E2 浏览器测试 `ses_da5f46130ffeAPRKY2o1AGpqlK`。
> - **接续入口**：人类在真实 eureka agent 会话发一轮消息，观察输入区小水杯水位/百分比/配色是否与 `usage.prompt_tokens / 1,000,000` 一致；若要自动化活测，起带 `--remote-debugging-port` 的隔离实例（§4.15 offset）再跑 MDLT。若需 GUI 设置页逐模型编辑 context，另立小项。

## 2026-12-08 · 工具链编码二义残差：人类裁决「完全不管」收口（主线程 G2 · 模块i）

> **G2**：对 `.trae/documents/20261208_模块i_修复复测与残差判定.md`（裁定 **PARTIAL**：上轮两个具体案已修、172 passed 属实，但 `Big5↔GBK 字节二义` 导致的「read 假正文高置信 + grep 反向担保 ABSENT/trust」根类别仍可稳定复现）的处置，**人类裁决：完全不管该问题，收口**。**首屏七字段大状态不变**（局部工具面已知残差登记，不修）。
>
> - **决策**：不做 A/B/C 任何修法（不引入 grep `INCOMPLETE` 噪声、**不改 read/write 的 `confidence`/编码语义、不碰简繁体判别**）。接受为**已知残差（accepted / wontfix）**，不阻塞。
> - **依据**：opencode 实测**仅支持 UTF-8(+BOM)**——read v2 `new TextDecoder("utf-8",{fatal:true})` 非 UTF-8 直接 `MalformedUtf8Error`；grep = ripgrep「No files found」**无完备/ABSENT/trust 担保**；edit/write = UTF-8+BOM。⇒ **危险组合（静默假正文 + 有担保假阴性）是 eureka 独有**（best-effort 猜 GBK + WPD/WFTS `ABSENT/trust` 叠加），非继承自 opencode；精确修需动人类不接受之语义，grep-only 修又带来 INCOMPLETE 噪声 / (多解码) false-positive。
> - **影响边界**：仅影响「非 UTF-8 且字节同时合法 `big5`/`gb18030`（二义）」的文件：(a) Big5 被当 gb18030 解出"像真错中文"；(b) 对该类文件 grep 0 命中的 `ABSENT/trust` 担保可能不成立。UTF-8/UTF-16 无影响；GBK 默认按 gb18030 正常解码。**取证纪律**：若来源可能是繁体/Big5，不得仅凭 grep 0 命中下"不存在"结论，须换通道复核。
> - **台账**：复测档 `20261208_模块i_修复复测与残差判定.md`（PARTIAL）叶 `ses_4x7n5aszykabv5lpds3lc3me`（pytest）/ `ses_nq2of72np6a5afzokx5tri5k`（回归）；变更档 `20261208_模块i_编码候选仲裁与grep完备性修复.md`（两具体案已修 + 残差登记）。
> - **接续入口（若未来重启）**：从复测档 §3/§6 与变更档「显式残差」起；可选方向 = A（grep-only 完备性修正，read/write 零改）/ B（暂缓+文档标注）/ C（grep 多解码并搜）——人类现选择**不修/收口**。

## 2026-12-08 · GUI「TUI」按钮多开语义（每按一次新建一个 TUI；主线程 G2 · 模块0）

> **G2**：人类指令「现在人类 gui 入口没有可以 tui 多开的能力，再次按 tui 的按钮只会弹出来原来那个 tui。改变 gui 上 tui 按钮的语义，每按一次，就多开一个 tui」。**首屏七字段大状态/阶段不变**（局部 GUI 行为修复）。变更档 = `.trae/documents/20261208_模块0_TUI按钮多开语义.md`；写面 = `cherry-write-surface.md` 新增 **AE** 行（人类本回合批准「含文案」）。
>
> - **根因（勘察）**：`EurekaTuiLauncher.spawn()` 单例语义——`current` 会话存在且窗口未销毁即 `focus()` 复用，不再起 PTY；故第二次点击只弹回原 TUI。数据面本就按窗口定向（`win.webContents.send`），但 input/resize 只认 `current`，多开会串路由。
> - **修复（实现叶）**：`EurekaTuiLauncher.ts` 单例 → `sessions: Map<number, TuiSession>`（key=webContents.id）；`spawn()` 永远新建 BrowserWindow+PTY（删除 focus 复用）；新增 `cascadeNewWindow()` 新窗 +24px 级联（守卫跳过无 API 假窗）；`findSessionBySender` 按 `event.sender` 路由 input/resize；`kill(pid)` 精确 / `kill()` 清全部自有；`teardownSession` 按 webContentsId 幂等；before-quit 清全部；未改通道/信封/preload。`eurekaTuiLaunch.ts`：`新建 TUI` / tooltip「每点击一次多开一个」/ 成功 toast「已新建 TUI」。
> - **验证（实现叶 + 独立验证叶）**：红先证（旧语义下多会话断言 FAIL）→ main **12 passed / 1 skipped / 0 failed**（multi 7/7）、renderer-browser **7 passed**；独立验证叶对抗探针 **7/7**（unknown pid / 双杀幂等 / close 同步重入 / 销毁窗口 sender 隔离 / pty exit 后关闭 / 三 spawn 三会话零 focus / 按 pid 杀后重 spawn 全新）；静态核对单例残留 0、`.focus(` 0、越界写 0；typecheck:node RC2 仅两条既有无关错（blackbox export.test / idePanelIpc），4 改动文件零错；适配器 verdict **PASS**（wall 6.744s，child RSS 1393MB<2048，avail_min 10301MB）。**级联复核追加**：验证叶指出“基准取首个窗口→新窗彼此重叠”；实现叶修正为“最近创建且存活会话（含 destroyed 回退）”，新增位置用例（base/base+24/base+48 与关中间窗后基准），独立复核 **VERIFY_DELTA PASS**（main **14 passed / 1 skipped**，multi 9/9；对抗探针 5/5：级联坐标、回退、全销毁不崩、从不 setTitle）。证据 `test_reports/tui_multiopen_20261208/{red.txt,green.txt,green2.txt,adapter_20261208T112750Z/,verify_20261208T113155Z/（含 VERIFY_DELTA.md）}`。
> - **task_id**：实现叶 `ses_daa9b9e89ffePphJO0FYPbp5gu`；独立验证叶 `ses_daa956d19ffeK3kz6YqEtVPL9J`。
> - **收口（2026-12-08 人类活测「好使。收口」）**：人类在真实 GUI 连点「新建 TUI」多开验证通过；通道 B 人类活测面闭合，运行实例已生效。残余（accepted）：① 级联为“相对最近存活会话 +24”，非严格网格（多窗连续关闭后坐标可能非等差，不重叠、不影响多开正确性）；② `kill(pid)` 对已 exit 的 pty 不把 pid 计入 `killed`（窗口仍关，符合自有 pid 边界）。变更档状态 `已完成 → 已关闭`。
> - **接续入口**：已收口，无后续动作；若重启后异常，回看 `test_reports/tui_multiopen_20261208/` 与变更档。

## 2026-12-08 · 工具链复测残余两 P0 追加修复（编码候选仲裁 + grep 完备性）（主线程 G2 · 模块i）

> **G2**：人类依 `.trae/documents/20261208_模块0_工具链全面测试结果.md`（118 条复测 107 PASS / 4 FAIL / 5 PARTIAL / 2 UNDECIDABLE）指示「仍然有两个毛病，追加修复」。两条 P0 同根 = **编码候选仲裁缺失**。**首屏七字段大状态不变**（局部工具链编码/检索加固）。变更档 = `20261208_模块i_编码候选仲裁与grep完备性修复.md`。
>
> - **P0-2（Big5 静默假正文 + 高置信）**：`encoding_utils.decode_text` 第 7 步由「gb18030→big5→mbcs 取首个合法」改为**候选收集（按 text 去重）+ PUA 私用区字符最少者胜**。Big5 字节虽同时合法 gb18030，但会解出 PUA（`\ue4cd…`），正确 big5 无 PUA ⇒ 选中 big5、`confidence=high`、正文正确；无 PUA 并列/含 PUA 时降 `confident=False`+warning（对 gb18030 默认胜出保留「普通 GBK 仍 high」冻结契约）。
> - **P0-1（grep 反向担保 ABSENT）**：内嵌 runner 新增 `_read_text_ex`（与 encoding_utils 仲裁镜像）→ `_run_grep_walk` 记 `skipped.uncertain_encoding`（低置信解码文件仍参与匹配但计入不完备）；父 `content_complete` 追加 `uncertain_encoding==0`；`_adjudicate` 未改（INCOMPLETE 通道既有）。mixed/latin-1 文件 0 命中 → 现 `state=INCOMPLETE / claim=no_match_not_proven / error_code=search_incomplete / ok=false / next_action=narrow`，不再 `ABSENT/trust`。`_coverage_skipped` 补键避免父进程丢键。
> - **独立复验（主线程，真实探针 `sandbox/_verify_tools/run_20261208b/probes/{big5.md,mixed_x.md}`）**：read big5 正文含「藏書閣樓丁」/high、grep 命中 big5 标记；mixed grep→INCOMPLETE（非 ABSENT/trust）；GBK read high/gb18030 + grep 命中；UTF-16 正常；全套 **172 passed**（含新增 `test_encoding_arbitration_grep_completeness.py`）。
> - **运行态**：核 18656（旧码）→ 受控重载 **PID 31636 @19:07:51（> 代码 mtime 19:00:54）**、healthz 200；桥 18140 / HSG 23340 / lease `ready` gen2。（17:24 复测为旧码；下次 bat 启动会复用/加载新核。）
> - **task_id**：叶 `ses_daab638d2ffeE0LvHj6om22uSa`；叶内子任务 `ses_daab3bc39ffeEZCtoAcJuiAMmB`。
> - **未闭合/残余（三值）**：① **Big5 无 PUA 歧义**（gb18030 误码恰好无 PUA）仍可能被 gb18030 以 confident 选中；② **`binary` 未纳入 `content_complete` 门**（binary 非文本、按设计出搜索宇宙；全仓含 .bin 时归 INCOMPLETE 会让 grep 近乎恒 INCOMPLETE，故主线程决策不加；报告 §7 建议纳入 binary，如需严格可单点加 `skipped['binary']==0`）；③ parallel/rg 快路未计 `uncertain_encoding`（完备门仅 walk；默认 rg/parallel OFF）；④ 未做真实模型工具轮 E2E；⑤ 正式 MDLT/adapter 未跑。

## 2026-12-08 · 第四治理档「指挥·议会」+ 议会提示词可编辑（主线程 G2 · 模块7/0/3/16/cherry）

> **G2**：人类裁决在「指挥」与「疯狂」之间插入第四档「指挥·议会」（wire=`council`，UI=`指挥·议会`），本质 = opencode `Entelechy` 的双代表协商主持；与指挥/疯狂同构注入（prompt segment，不切换主 agent）、档位互斥；字段等同指挥档。另要求预装 `lelouch-a`/`schneizel-b` 自定义 subagent（初始化复制），并允许人类在设置面板编辑议会提示词、保存、还原/初始化，以追加不同 subagent 的调度纪律。**首屏七字段大状态/阶段不变**（局部档位/提示段扩展）。变更档 = `.trae/documents/20261208_模块7_指挥议会档与议会提示词.md`。
>
> - **契约（人类 2026-12-08 显式授权单次直拉 Geass）**：presets 1.1.0→1.2.0（四档，新增 `指挥·议会档`）、schema 1.2.0→1.3.0（`modes.required` 3→4、active_mode enum、描述）、U7 pyi 1.2.0→1.3.0（docstring 枚举补档，无签名变更）、CHANGELOG 2026-12-08 条目。Geass 自检 19 checks / 0 FAIL（RED 删档 REJECT → GREEN 四档 ACCEPT）。
> - **后端**：模块7 `DISPLAY_TO_PRESET`/`TIER_TO_PRESET` 增议会；模块0 新增 `prompt_segments/council_discipline.py`（默认文本 + `council_override.md` 覆盖读写/reset/resolve + `Segment.text_resolver`）；桥新增 `GET/PUT /api/governance/council-prompt`、`POST .../reset`（mode token 门；议会档时重写 active 段）。
> - **TUI**：`GovMode` 增 `Council`（wire/label/环 sage→command→council→madness、`/mode` usage/expected/中文别名）。
> - **cherry**：四档 `EUREKA_TIERS`/`TIER_ORDER`/`EurekaToggle`/`EurekaModeControlService`/preload；新增 `EurekaCouncilPromptService.ts` + `CouncilPromptSettings.tsx` + `EurekaConfigSettings` 挂载（保存/还原，机判锚）；三语 i18n。写面 = 变更档附录 B「AE 组」逐文件列名。
> - **种子 agent**：`.eureka/agents/lelouch-a.md`、`schneizel-b.md`（`mode: subagent`，模型按人类裁决统一 `deepseek/deepseek-flash`）；`EurekaProjectInitService.TEMPLATE_PAIRS` 已含 `agents`，初始化自动复制，无需改代码。
> - **验证**：模块7/0/3 = **126 passed / 22 skipped / 20 subtests**；TUI `cargo test` **461 passed**；cherry main **28 passed** + renderer **65 passed**；契约四档/required/enum 与字段等值 PASS。
> - **未闭合/残余（三值）**：① 通道 B（MDLT 端到端：真实 dev 拨议会、观察段注入 + 并行拉起两代表 + 设置面板编辑即时生效）**未跑**，需真实实例；② 治理事务 `f-council-tier-20261208` 仍 `awaiting_human`（人类已会话内授权直拉 Geass，事务状态未改）；③ `test_prompt_segment_sink::test_sink_seed_file_exists_in_repo` 因未跟踪运行时 `active.md` 残留而红（非本批）；④ cherry typecheck 既有无关报错；⑤ 初始化复制未新增钉名断言（通用复制已覆盖）；⑥ 两代表模型统一 deepseek-flash，后续用户自改。
> - **task_id**：规划 `ses_daafd36a5ffe5TANO8HQp770bL`；种子 `ses_daafd35deffeOq94Yf0YxK3pkj`；后端 `ses_daad2c1aaffen7qHmt6m7XvFcN`；TUI `ses_daad29a53ffec6dGRkB3ozPmKD`；cherry `ses_daad2996effeXvuI4vV7TIYB4k`；Geass `ses_daabc65efffeQGIUdeZ18ZGaZe`。
> - **接续入口**：起真实 dev 实例（按 §4.15 offset）→ 拨到「指挥·议会」→ 注入小任务观察双代表协商；在设置页编辑/还原议会提示词后复验 active 段。

## 2026-12-08 · 议会代表初始化 + 打包产品化补口（主线程 G2 · 模块0/初始化/打包）

> **G2**：人类追问「初始化工程仓是否包含 lelouch/schneizel；编译打包是否包含他们两；要完整产品化落地」。**首屏七字段大状态/阶段不变**（局部初始化/打包补口）。变更档 = `.trae/documents/20261208_模块0_初始化与打包议会代表产品化.md`。
>
> - **勘察结论**：① **初始化已含**——`EurekaProjectInitService.copyTemplateTree` 递归复制整个 `.eureka/agents`，三族治理 prompt（`Geass/Homura/GN-004/prompt.md`）与 `lelouch-a.md`/`schneizel-b.md` 都会被复制；② **打包已含**——`before-pack.js` `RUNTIME_TEMPLATE_DIRS=['rules','skills','agents']` 把 `.eureka/agents/**` 复制进 `resources/runtime/templates/eureka`，`electron-builder.yml` `extraResources` 落到 `runtime/templates/eureka`。
> - **真正缺口修复**：packaged 下 `EurekaProjectInitService` 原用 `getProjectRoot()` 找模板（会落到用户工程仓/错误路径）；新增 `resolveTemplateEurekaDir()`：`EUREKA_TEMPLATE_ROOT` → packaged `<process.resourcesPath>/runtime/templates/eureka` → dev `<projectRoot>/.eureka` 回落；构造 deps 增 `isPackaged`/`resourcesPath` 可注入。
> - **钉名保护**：init 测试 `seedTemplate` 增种三族 `prompt.md` + 两代表并断言复制（首次/force 均钉，用户额外文件保留）；`before-pack.js` `assertRuntimeBundle` 追加五件 fail-loud（缺任一 throw）。
> - **验证**：`EurekaProjectInitService.test.ts` **15 passed / 0 failed**（经 Python subprocess 调 node）；`node --check before-pack.js` RC 0；fail-loud 模拟「缺 lelouch-a.md → throw」成立。
> - **未闭合/残余（三值）**：① 未跑真实 `pnpm build`/electron-builder 打包（F44-E packaging defer，需完整 runtime staging/签名）；② 未跑全量 `typecheck:node`（改动局部，单测 transform 通过）。
> - **task_id**：`ses_daa7167bbffe3I1tNJUDW0aerL`。
> - **接续入口**：如需验证安装包，先完成 F44-E staging 后跑 before-pack（agents 缺件会 fail-loud），再在干净机首启初始化确认目标 `.eureka/agents` 含三族 + 两代表。

## 2026-12-09 · 议会提示词对齐 Entelechy（实测未拉代表；主线程 G2 · 模块0）

> **G2**：人类实测切「指挥·议会」后，模型加载了 G0 但直接 websearch、未拉起 `lelouch-a`/`schneizel-b`。主线程逐环验证：**机械链无功能性缺陷**——档位→`active.md`→`build_system_text`（进程内 136k 字符，议会段在）→核 `repo_root=D:\eureka_agent`（`/api/agent` 文件路径为证）→`task` 工具描述含两代表→`builtin_tools._run_task` 支持自定义 agent。缺陷在**提示词默认文本**：只召回 G0、无 `M4-ringofamphoreus`/`M4-tenstoneheartslaws`、无「必须先并行 task 拉代表」硬门、标题无隐德来希。**首屏七字段大状态/阶段不变**。
> - **修复**：`prompt_segments/council_discipline.py` 默认文本对齐 Entelechy——标题「指挥·隐德来希档（议会 / Entelechy）｜强制双代表协商」；三纪律刚性召回（G0 + M4-ringofamphoreus + M4-tenstoneheartslaws）；强制协商门（接单先并行 task 拉两代表，不得先 websearch/bash/read）；逐字召回块；全局校准；汇报骨架。`active.md` 已 standalone 重写（2,173 字符），进程内 system prompt 标记全命中。
> - **v2/v3 人类反馈（2026-12-09）**：v2 去元污染——删「本质对应 Entelechy」「规则面与指挥档等同（EC-7…）」「AC V6 与 Eureka 是同一理论的两个工程实例」；协商门修正——主线程可先用工具了解 / 对齐 / 准备委派，但实质结论必须来自两位代表协商；讨论出结果后主线程可自主综合与回应，但不得用自己的结论替代代表结论。v3 再删「刚性前置第 1 项（本段自指）」「第五节 全局校准」「第七节 可编辑」。`active.md` 已重写。
> - **验证**：`test_prompt_segments.py` 36 passed / 16 skipped；`F26_RED_FIRST=1` 红先证全 RED。
> - **桥进程 10888 仍持旧模块**：`/api/governance/council-prompt` default 仍旧（`has_m4=False`）；**需重启 dev 栈/桥**让新默认生效（重启共享桥须协同，§4.15）。核下一轮 prompt 已用新 `active.md`（不改档位即可测）。
> - **命名裁决**：人类 2026-12-09 选择「暂不改名」——提示词标题已含 Entelechy；UI 显示仍「指挥·议会」，契约键保持「指挥·议会档」不动 public。
> - **残余**：模型 `deepseek-v4-flash` 偏快，若重启后仍不拉代表建议换 `deepseek-v4-pro`；段落在 135k 系统提示约 87% 处，显著性可后续加「短门前置」（本轮不加）。
> - **变更档**：`20261209_模块0_议会提示词对齐Entelechy.md`；task_id `ses_da62f54caffer571BsfdWGoaGG`。
> - **接续入口**：当前会话直接发任务（勿切档位）复测；要彻底生效重启 dev 栈/桥；仍不拉代表则换 v4-pro。

## 2026-12-10 · 议会实测失败根因：自定义代理 lock_variant + 工具不可用纪律（主线程 G2 · 模块i/f45/模块0）

> **G2**：议会实测两代表 `agent_variant_locked_missing` 拉起失败；根因 = 种子 `lock_variant=true` 无 `variant`（`execution.py:1898` 按设计 fail-loud）+ registry 不预检 + f45 `lock_variant=lock_model` 无条件写出。议会档本身正常（并行拉起两代表 + 失败后 general 降级显式标注）。「搜索 provider 不可用」= `search` 工具未配置 provider（`search_provider_unavailable`）+ 议会段缺工具不可用纪律。**首屏七字段大状态/阶段不变**。
> - **module i**：种子 `lock_variant: false`（保留 `lock_model: true` + `model: deepseek:deepseek-flash`）；registry 预检 `lock_model→model` / `lock_variant→variant`（`agent_invalid` 加载即报）；`79 passed`；扫描 `errors=[]`。
> - **f45**：`customAgentToMarkdown` 改 `lock_variant: lock_model && Boolean(variant)`（锁模型+空 variant → false，不再制造非法组合）；新增「只锁 model / 无可用 variant」提示；`28 passed`。
> - **模块0**：议会段新增「工具不可用→记环境限制继续、不伪装已检索」+「代表拉起失败→general 降级须显式标注『降级，不是代表协商』」；`37 passed / 16 skipped`；`active.md` 按持久化档位（常规档）为空，切议会时生成。
> - **运行态**：旧核 20408/桥 10888 需重启才能生效 registry 预检 / f45 / 新议会段；种子改动无需重启。父会话 variant=max 时新核 fallback 兜住，旧核仍报 `provider_contract_variant_missing`。
> - **task_id**：A `ses_da1d648b4ffeVSU5MfICs8VkTm`；B `ses_da1d6345cffexqhCXF2XgtNsUQ`；C `ses_da1d63402ffeMVteHmTDq1vHfn`。
> - **接续入口**：重启 dev 栈/核/渲染 → 设置页确认两代表 `lock_model=true / lock_variant=false / variant 空` → 切「指挥·议会档」→ 双代表拉起；若父 variant=max 观察 fallback 留痕。

## 2026-12-09 · provider variant 降级 + 自定义代理校验（主线程 G2 · 模块i/f45）

> **G2**：实测 `lelouch-a`/`schneizel-b` 写死 `model: deepseek/deepseek-flash` + `variant: max`，而 provider 契约无 variants → `provider_contract_variant_missing`，拉起即失败；agent 降级用两个 `general` + 交叉对质并显式留痕（正确，不冒充共识）。分诊：配置层非法 + 设置页校验缺口 + 系统 provider 契约缺 variant 元数据；agent 降级不是缺陷。**首屏七字段大状态/阶段不变**。
> - **module i**：`provider_runner_pool` 增 `unknown_variant_policy`（默认 `fallback`；`strict|fallback|ignore`）；未知 variant 降级到 `default_variant`/provider 默认并留 `variant_fallback`（`ResolvedRunner` + `logging.warning`，不含 key）；`status()` 暴露 policy；新增脱敏 `GET /api/provider/catalog`（models/variants/default_variant/unknown_variant_policy；剥 base_url/key/credential）。
> - **f45**：主进程 `EurekaAgentRegistryService` 增 catalog 通道；preload `eurekaAgents.catalog`；设置页删除硬编码 `VARIANT_VALUES`，variant 按选中 model 的 provider variants 派生（无 variants 只 `''`）；保存时拦截非法 model×variant；旧非法配置显示 warning + 「修复为默认」。
> - **种子**：`.eureka/agents/lelouch-a.md`/`schneizel-b.md` 移除 `variant: max`（variant=None，lock_variant=true → provider 默认）；registry 扫描 `errors=[]`。
> - **验证**：`test_provider_runner_pool.py`+`test_provider_catalog.py` **27 passed**；f45 叶自测 main 15 passed / renderer 24 passed；红先证 fallback 旧实现 RED → 新 GREEN。
> - **运行态**：核 20408/桥 10888 仍持旧代码；**catalog 端点/fallback 需重启 dev 栈/核**；种子变更无需重启即可被 registry 读到（下一轮 task 用 variant=None）。设置页 catalog 需主进程/渲染重启。
> - **残余**：既有含 `variant: max` 的用户配置将在重启后走 fallback 并留痕；设置页显示「修复为默认」；`strict` 需用户在 provider 契约显式声明。
> - **task_id**：module i `ses_da49e470cffeVflAB46V4u7TYP`；f45 `ses_da49e1fd9ffeoReavkxywPrUz3`。
> - **接续入口**：重启 dev 栈/核 → 设置页确认 deepseek-flash 只给 `''` → 议会在场重测双代表；旧非法配置点「修复为默认」。

## 2026-12-08 · AI 消息头像变灰修复（灰底 → AppLogo 兜底 + 历史 model 映射；主线程 G2 · 模块8/模块0）

> **G2**：人类报告 GUI 多次出现 AI「头像」变灰；重启 eureka 后点旧会话、点子会话亦灰；要求定位并修复（点名波普尔之剑）。**首屏七字段大状态/阶段不变**（局部渲染/数据映射缺陷修复）。变更档 = `.trae/documents/20261208_模块8_AI头像灰底兜底.md` + `.trae/documents/20261208_模块0_历史消息model映射.md`。
>
> - **根因（诊断组两叶 + 独立复核）**：① 渲染侧 `MessageHeader.tsx getAvatarSource` 在 `isLocalAi=false` 时对空/未知 modelId 返回 undefined，且 eureka 消息 assistantId=agentId 解析不到 Cherry assistant → name 空 → antd Avatar「无 src + 无 children」= 默认灰底。② 数据侧持久化消息只带 modelId，而 modelId 仅由桥「单页 compat」注入；适配器 `_normalize_prokaryon_message` 分页回落路径不映射 native `data.model` → 分页/快照回填/子会话丢 modelId → 灰。live 正常因 `messageThunk` 同时写 model+modelId。
> - **修复（人类授权 B+A1 组合）**：B=`MessageHeader.tsx:36` 与同族 `MessageAnchorLine.tsx:29` 兜底 `… ?? AppLogo`（右栏迷你头像一并修）；A1=`u0_kernel_adapter.py:2162-2172` 镜像桥 compat 映射 native `data.model`（str 非空→{id}，dict→原样，缺失/空/其它不写）。
> - **验证（波普尔之剑，独立于修复者）**：B/A1 均经消融证红→逐字节还原（哈希一致）→GREEN；两 avatar 测试经人类授权迁入 `renderer-browser`（真实 Chromium 4 passed；`vitest.config.ts` include 追加两行）；回归 `MessageGroup.test`(4) + A1 相关 90/22 passed。写面无越界。
> - **task_id**：诊断组 `ses_dab594016ffesnooyP91ksTiBK`；修复组 lead `ses_dab42ae89ffeu6fYDZ6rXuQy43`（叶 E `ses_dab3e55f8ffeIyDKbjVClM5n4C` / F1 `ses_dab3e262effezEuAIZCkaL1GdC` / F2 `ses_dab3e25b6ffe2P6E1q0Q2uzdpx`）；续作叶 `ses_dab2afcfdffekvROANchOZR81j`；独立验证 `ses_dab35e596ffeS38pUs171ixGh0`。
> - **未闭合/残余（三值）**：① A1 运行期生效需重启共享桥/适配器（源码已改，桥 pid 21524 仍旧码；§4.15 共享面需协同）；② B 生效需重建/重启 cherry 渲染；③ ≥200 分页回落路径仅单测覆盖、活数据未触达（当前不可判定）；④ 两 avatar 测试已入 renderer-browser（权威）但仍被 jsdom `renderer` glob 双跑（无害，低 severity）。
> - **接续入口**：人类重启 eureka（重建渲染）后复测消息头/子会话头像；若需 A1 正确模型 logo 生效，须协同重启共享桥/适配器后回读一条历史 `record.model`；`anchor` 导航模式亦已修复。

## 2026-12-08 · 主 UI 终止按钮幂等修复（主线程 G2 · 模块0/8）

> **G2**：人类报告主 UI 右下角终止按钮四症状（多次点击终止失败 / 点击后偶发无法终止 / 输入后按钮偶发不出现 / 终止-运行态未幂等），要求完整修复。人类先要求「调研早期终止态语义系统性建设，整体出全面完整修复方案」，后裁决 Fork 1–5 全 A、并授权 cherry 停止/运行态写面扩展。**首屏七字段大状态/阶段不变**（局部终止 UI/动作修复）。方案+变更档 = `.trae/documents/20261208_模块0_终止按钮幂等修复方案.md`；委派台账 = `.trae/documents/20261208_模块0_终止按钮幂等修复_委派台账.md`。
>
> - **第一性定位**：f39 统一终止语义已落盘（schema 2.0.0），本轮不是补语义层，而是**接线缺失 + 可见性布尔错位 + 执行权威寄生渲染层一次性 abort**。根内核中断原先只依赖「渲染 abort→客户端断连→服务端 isAborted→interrupt」；主进程 IPC abort 只级联后代、不中断根。
> - **修复**：① 主进程 `finalizeHumanGlobalStop` 在 root busy 时先 `interruptKernelSession(root)`（record 去重前）+ 稳定幂等键 `global-stop:{sid}:{runId}`→seq→epoch + 同键返回已存在 record；② 新增 `runIntent` 呈现投影 + `useTopicRunActive`（runActive = runIntent ∨ authority root running ∨ kernel probe；stopOverlay 来自现有 `subagentStopIntent`）；③ 输入栏 `canAbort` 改挂 runActive；stop 动作按 `stopActionEnabled` 去重；④ `messageThunk` 真实 send 同步置位、终态清；`pauseMessages` 按 `isAgentSessionTopicId` 分流；⑤ 主进程 pending-stop 有界重试（500ms/30s）覆盖「send→root busy」窗；⑥ **G1+**：每次 stop click 无条件本地 abort 兜底（keys = streamingAskIds ∪ 最新 user id；Fork5a 部分回退；主进程仍是 record/级联权威，双 `/interrupt` 由核幂等吸收）。
> - **主线程两轮复核退回修正**：① authority 启动窗误清 `runIntent`（会复现症状③）→ `hasActiveAssistant` + 10s grace；② `activity.active` 子树口径误保根按钮（违 R17 J1 / f39 T13）→ 根 intent 只看自身 run，新增 R_new4/ADV4 红先证。
> - **验证**：通道 A = renderer 12 文件/39 tests + main 8/8 PASS，snapshot adapter RSS 1234.9MB<2048、BLOCKED=0；通道 B = 自起 offset-22（vite 5195/cdp 9355/api 23355，共享核桥/dev-default 未碰）真实 UI：send-window 3/3 PASS（run 4.07/8.43/5.35s 中断、DOM 收回、同 runId record=1、无 60s 跑满）、running 后连点 2 次 record=1 PASS；offset 已精确停止并释放 registry。
> - **task_id**：实施 group lead `ses_dac13f2dcffezjPwhQxysUyOt3`（含 P 主进程 `ses_dabfdd357ffeYaX0Rpf5yIQt9I` / R 渲染 `ses_dabfd953bffeQCr40jaNLRqPuJ` / T 独立验证 `ses_dabebf3c5ffem6GmaAkYVMFkt8`）；调研叶 A/B/C = `ses_dac13791cffeVFd2nJDODGNC26` / `ses_dac13542bffehowZESoSfam334` / `ses_dac133340ffedFKfJzPrHzZHmm`。
> - **最终 MDLT**：驱动计数口径已修正（reset + terminal 按 `(id,state,runId)` 去重 + raw 转 `diagnostics` + `actual_click_count==2`）；offset-22 复跑 running 双击 + send-window 均干净 `verdict=PASS`（clicks=2 / distinct=1 / flip=1 / ttt=3.72s / full60=false）。
> - **未闭合/残余（三值）**：① `g1_plus_local_abort` renderer 日志未落主进程 log=0（instrument UNDECIDABLE；源码无条件调用 + 3/3 MDLT 佐证）；② `ui_stop_button_toggle` send-icon 锚本实例不稳（pause 三态 PASS，send 态 UNDECIDABLE）；③ `session.terminal` 未直接计数（record/DOM 硬判据 PASS，terminal 计数 UNDECIDABLE）；④ D1 顺序（非并发、超 inflight 窗）重复点击同 run 可能产独立 record + epoch runId 缺失兜底 = accepted residual；⑤ `abortController.ts` 工作树 `abortFn?` dirty 为任务首轮既有、非本批（待主线程确认是否回收）；⑥ offset-22 测试会话 `session_1796714336759_j0n7z7z3p` 可在 UI 删除。
> - **接续入口**：人类在真实 UI 点一次发送→停止即可复验；若要消除残余 instrument/UNI，补 renderer CDP console 计数、toggle send-icon 锚、核 `/state` terminal 直接计数。

## 2026-12-08 · WPD/WFTS 文件发现契约 + 产品回执接线（主线程 G2 · 模块i/模块8）

> **G2**：人类批准「进度最大化，全面落地（落地/产品接线/验证）」。以 M4 翁法罗斯之环主持，两代表（`lelouch-a` / `schneizel-b`）三轮协商 → WPD 共识 → 组级 A/B 落地 → 独立 V1/V2 + 模型驱动 E2E + 根修正真实入口复跑。**首屏七字段大状态/阶段不变**；本段为局部搜索契约 + 产品回执接线。变更档：`20261208_模块i_文件发现WPD_WFTS.md`（内核）+ `20261208_模块8_搜索回执产品接线.md`（UI/传输）。

> **架构（WPD/WFTS）**：**FOUND 只需见证；ABSENT 必须证明；其余一律 INCOMPLETE**。`has_more` 只表示分页，`truncated` 只表示“有任何截断”；`state/claim/coverage/resume/next_action` 为存在性语义。路径枚举（20s + 200k 安全帽）与内容读取（独立预算）分离；manifest stale 只作正例见证、负例须 fresh 完备路径；`ABSENT` 只能由 `_adjudicate` 在 `path_complete && content_complete && !unstable` 构造。WFTS 快层只证有、慢层才证无；根层 H9 预扫已删除（回 D3）。

> - **内核交付（A 线）**：`builtin_tools.py`（`_adjudicate`/coverage/resume/last_rel/scan_complete/include 下推/工具描述）、`search_manifest.py`（stale witness/generation/holes/cursor 绑代/`idx_files_name`/builder v3）；`test_search_claim.py` 新增；`.eureka-self-iteration` 默认排除已登记（coverage.universe.exclude 可见）。
> - **性能（V1 独立复算，共享机负载下）**：`glob_page` pure p95 ≤65.9ms；`_run_glob` hot p95 ≤65.4ms（A 自报 35–42ms 未复现，阈值 ≤100ms 仍达）；stale p95 103–155ms、max 182.8ms，无 >300ms/3s 尖峰；分页 5 场景并集==oracle、0 重 0 洞（含 >CAP 回退与小预算续扫）；cold 真实仓 65,754 文件 p50≈2.88s（>2.5s 目标，**残差**）。
> - **正确性（V1）**：ABSENT/INCOMPLETE 11/11；零命中+预算→`ok=false + search_incomplete + resume/narrow`；rg 零命中/超时/截断不 ABSENT；manifest holes/无代际/stale 空不 ABSENT；跨代 cursor 拒绝；H9 已删；exclude 三处同签名；事故 `*115次会议*` FOUND、负例 ABSENT 完备、无假 ABSENT。
> - **测试**：搜索 8 文件 **118 passed**；session 分片 **1150 passed / 1 skipped / 0 failed**；红先证成立。
> - **产品接线（B 线，人类逐文件授权）**：`EurekaAgentService.mapToolFailed` 仅对 `state∈{FOUND,ABSENT,INCOMPLETE}` 保留 result；`handleToolCallChunk.handleToolError` 用 result 作 response；`MessageAgentTools/index.tsx` + `types.ts` 回执 badge/banner；i18n `message.tools.search.*` 三语。主进程契约 5/5、identity 12/12、searchReceipt 8/8、ToolDispatch 15/15、ToolRenderFailure 10/10、SemGui 5/5；改动文件 typecheck 0 错。rules-6 产品变更档已补（GAP-7 关闭）。
> - **真实入口**：模型驱动隔离核 E2E 两提示词 PASS（无假 ABSENT、目标定位）；默认栈真实 CDP `#/agents` PASS 但**测错根**（`t-default` = agent data dir，目标靠 bash 绝对路径）→ 根修正复跑（`workspace_root=D:/eureka_agent`，session `ses_sfdsl3haohqjgqk6d4vh7akv`）：`glob **/*115*` / `list .` **结构搜索 FOUND** 目标、universe.base="."、无假 ABSENT；自然首轮模型仍偏 bash 13s（模型行为残差，非契约缺陷）。**final live（新栈 17:24）adapter 7/7：首工具 glob、首查 manifest 520ms、次查 36ms、无假 ABSENT、答案正确、autoscale interrupts=0。**
> - **第二批①-④（2026-12-08）**：① 路由：live 首工具=glob（`**/*115*`），bash 仅非递归；递归墙 10s+hint/next_action；② 工作区根 UX：`#/agents` 默认 eureka/项目根（session metadata D:/eureka_agent），WorkspaceMeta 显性「工作目录」无 fallback 警示；③ 预热：首查 source=manifest/scanned=0/520ms（stale 旧代），次查 36ms/stale=false；④ autoscale busy-defer：adaptive max_shards=8、scale_down 7→1、interrupts=0/migrations=0；final live adapter **7/7 PASS**（`final_live_20261208_174156/`）；V3 独立复核四项 PASS（`verify_batch2_20261208_173858/`）。
> - **报告追加（2026-12-08 19:xx）**：P0 `*{会议,纪要}*`/`*{AGENTS,README}*` → `INCOMPLETE/unsupported_pattern/narrow`（绝不 ABSENT/trust）；`scan_incomplete/message` + `FOUND` partial 不 trust；eureka batching hint；`execution.py` 只读工具批并行（glob/grep/list/read；混合批顺序；开关/上限；0.6+0.4→0.6s；真值库 40/50 all-safe 批理论省 31.55s）；V4 **391 passed**；final live add-on **P0/不完整说明/批处理 PASS**（kernel 18724）；报告 §10.1/§10.2。
> - **栈状态（保留供人类使用）**：kernel 23336 pid 18724、bridge 8770 pid 19108、vite 5173 pid 34712、CDP 9333 pid 18256；`start_dev.py --stop --json` 停止自有 dev/子进程（单栈环境会连带核/桥/HSG，R4 已登记）。
> - **未闭合/残余（三值）**：① 首查仍可能命中旧 manifest generation（stale=true，520ms），后台 ~1s 重建收敛；首建冷窗仍存在；② 模型路由已显著改善（live 首工具 glob），但仍可能选 bash（递归 10s 墙+hint 兜底）；③ `#/agents` 默认根/WorkspaceMeta 已 live PASS；自定义 agent/空根仍走 data-fallback + 警示；④ autoscale busy-defer 已落地（14 tests、live interrupts=0），长 busy defer/TOCTOU、scale-up 未压测；⑤ `session/router.py` 15:46 他线改动需其 owner 核验；⑥ unit tests 直跑、final live adapter 7/7；⑦ ② 附件/@ 语义未变；⑧ 冷路径首建环境方差 3.5–4.6s。
> - **R1 同族残余修复（2026-12-08）**：`_apply_claim` 把 `has_more/truncated` 并入 `scan_incomplete`；fresh manifest+分页 → `scan_incomplete=true/next_action=continue`，message 不再“扫描完整”；FOUND partial 无 cursor → narrow；ABSENT complete → trust；R2 `grep {会议,纪要}` 保持 ABSENT（regex 语义），grep 描述加 `(a|b)` 提示；V5 PASS（9 completeness / 170 search / 1214 session @ wall270；红先证 legacy→RED）；证据 `r1_fix_20261208/`、`verify_r1_20261208_195436/`、报告 §10.3；V5 `ses_daa7e9c77ffeS4EdPrs5aHTH1P`。
> - **R1/R2 残余**：共享栈仍是 R1 前代码（未擅自重启，需协调）；`session 1214` 需 `EUREKA_TEST_WHOLE_WALL_S=270`（默认 120s 墙 exit 98）；list-summary manifest 快路无显式 `has_more`；change doc related_files 已补；public 零改动仅写面交叉印证（无 git 基线）。
> - **报告追加残余（三值）**：① 其他静默不支持语法（`!` 否定/大小写/`**` 层级）未测；② 全仓/无 include grep 结构性不可完整（20s 墙先触发；建议按 coverage/stop_reason 判完备）；③ 模型 turn 0.7–3.9s 为 provider 边界，未消除；④ 内容索引未建（无法 20s 内可信 ABSENT）；⑤ 并行 live `max_active` 为推断（同刻双 call + overlap 1.118）；⑥ 单栈 `start_dev.py --stop` 会同停核/桥/HSG（R4，与 STARTUP 表述偏差）；⑦ `create` 响应 workspace_root=null 但 metadata 正确（R3）；⑧ public/ 4 文件 mtime 18:50–18:52 为 U7 档位并发线，非本批（本轮变更集 public 零改动）。
> - **报告追加证据/task_id**：A/内核 `ses_dabd1e28dffeEmAf9yFcj1QUOv`、B/UI `ses_dabd195cfffeBDkfzXlTwXCk1I`、E/并行 `ses_daaa14053ffeSyn7YEpRzYdpHL`、报告分析 `ses_daaa7a5fcffeXPuHyAu1eRwdo7`、V4 `ses_daa9cb200ffeJogMkw6k9LjFS4`、final live add-on `ses_daa9660a9ffeiif1ENxCGpZhwW`；证据 `test_reports/search_capability/live_retrieval_20261208/{fix_20261208_p0comm,product_wiring_20261208T191127Z,tool_parallel_20261208_192029,verify_v4_20261208_192232,final_live_addon_20261208T192953,comm_analysis_20261208_192228,comm_analysis_20261208_193604}/`；变更档 `20261208_模块i_工具批并行.md` + WPD 档新节 + 报告 §10.1/§10.2。
> - **task_id 台账**：协商 `lelouch-a=ses_dac002bcdffeVc4GCbydNPBJ3g`、`schneizel-b=ses_dabffecbaffe3qYGXhaUWkkFUa`；内核组 lead `ses_dabd1e28dffeEmAf9yFcj1QUOv`；产品组 lead `ses_dabd195cfffeBDkfzXlTwXCk1I`；独立 V1 `ses_dab93a5fdffe3jOB3CvKqmIQhu`；模型 E2E `ses_dab776944ffefx6FwMMdgGyp9c`；独立 V2 `ses_dab60f768ffefoWjjbEXqfw306`；激活/根修正 `ses_dab60e392ffeYk0PPFrmRf3ebC`；②根UX测绘 `ses_dab424910ffeFc63VNrdH634TQ`；④autoscale 调查/修复 `ses_dab4237b1ffemUH4uZG3cHnQ6K`；final live `ses_daafd16f1ffe8fHg3UYz2yHOMP`；V3 批次2 `ses_daafd0d4affeVYgPM4711yhUdy`。
> - **证据**：`test_reports/search_contract/verify_20261208_145546/`、`e2e_model_20261208_153228/`、`activation_20261208_154828/`、`activation_root_20261208_160457/`、`verify_product_wiring_20261208_154801/`；变更档两份（见上）。**批次2：`workspace_root_ux_20261208_162503/`、`workspace_root_ux_impl_20261208T170414Z/`、`autoscale_interrupt_20261208_162357/`、`autoscale_busy_defer_20261208_170000/`、`final_live_20261208_174156/`、`verify_batch2_20261208_173858/`；变更档 `20261208_模块8_工作区根UX.md`、`20261208_模块i_autoscale_busy_defer.md`。**
> - **接续入口**：核心 7/7 + 报告追加 V4 391 passed/final live PASS；剩余 ① 首查 stale/首建冷窗；② 模型偶发 bash；③ autoscale 长 busy/scale-up；④ `session/router.py` 他线改动；⑤ 正式 unit adapter 归档；⑥ 其他静默 glob 语法专项、全仓 grep 结构、内容索引、模型 turn（provider）；⑦ R4 单栈 stop 同停核/桥/HSG。

## 2026-12-08 · 工具链缺陷续修（H1–H10 + P3 + TOOL_SPECS 可发现性）+ 受控重启（主线程 G2 · 模块i）

> **G2**：人类阅读 `.trae/documents/20261208_模块0_工具链修复复验报告.md` 后指示「继续修复」。裁决：① 修**全部 H1–H10 + P3**；② **严格写 / 透明读**；③ **修完受控重启共享核**。**首屏七字段大状态/阶段不变**（局部工具链加固）。变更档 = `.trae/documents/20261208_模块i_工具链缺陷续修.md`。
>
> - **复验报告前提**：磁盘已有修复但运行态旧核（PID10552/3276）未加载；即使重启仍余 H1–H10。主线程以**磁盘代码 in-process**为准复核，确认缺陷在磁盘代码仍存在（非仅旧核）。
> - **落地（磁盘代码，主线程独立复现）**：H1 write 保留原编码/BOM/主导 EOL + 二进制默认拒绝 `binary_overwrite_refused`（`force`/`encoding` opt-in）+ `tool_impl_version`；H2 glob manifest↔walk 回落 + 稳定性；H3 大文件 ASCII 头**扫描式**探测（不再谎报 utf-8）+ gb18030-4字节；H4 patch **逐行** EOL（不整文件归一）；H5 grep 预算耗尽**正向**信号（`truncated=true`+`truncate_reason=budget`+`next_cursor`）；H6 read 末页 `truncated=end<total`；H7 list 分页去 livelock；H8 write `encoding=` 显式规范化逃生；H9 glob 根级优先 + `.eureka-self-iteration` 排除；H10 `path_not_a_directory` 拆码；P3 bash `capture_stderr` 独立 stderr + 空输出 `diagnosis`。
> - **可发现性补口（主线程独立复验发现）**：`_run_write` 的 `force`/`encoding` 原**未进 TOOL_SPECS**（`additionalProperties:false` 只声明 path/content）→ LLM 不可达；已补 schema 参数并重写 write/edit/patch/read/grep/glob/list/bash 描述（保留原编码/EOL/BOM、`confidence`、`path_not_a_directory`、budget、`capture_stderr`）。自证：write props=`content/encoding/force/path`。
> - **验证**：主线程独立磁盘复现 **21 项断言全 PASS**；全套 **291 passed**（含 `test_toolchain_hardening.py` / `test_tool_specs_discoverability.py`）；`test_encoding_utils/robustness/read_v2/governance_file_tools/search_* /bash_* /tool_intent/attach_file` 全绿。
> - **受控重启**：核 3276→5192 后发生一次**环境级整栈抖动**（guardian events 停在 respawn_ok；kernel stderr 仅客户端 ConnectionReset，无代码崩溃）→ 经 `start_dev.py` 恢复 → 再次受控重载至现 **PID 30496**（guard 30096，lease `state:ready`，startedAt 14:59:24 > 代码 mtime 14:56:07）。栈健康：vite 5173 / bridge 8770 / kernel 23336 / hsg 8779 + `/healthz` 200。**live `/api/agent/tools` 的 write 描述已含 preserve/EOL/BOM/encoding/force/binary_overwrite_refused/tool_impl_version** ⇒ 修复运行态生效。
> - **task_id**：程序 group lead `ses_dabc3647cffeOfFfooR79SDATb`（叶 T `ses_dabbc586affeZwqAMB6XavMYK6` / W `ses_dabb4bb1fffeSVOKCnBDBg1w2K` / R `ses_dabb47858ffe2nDq5rGCTP3wx4` / D `ses_dababfc73ffeseL6wCsCxjZ5qe` / V `ses_dababc141ffePnPk9zrHnOpHXC`）；TOOL_SPECS 叶 `ses_dab9198acffe8RpmIWcqb4x3M2`。
> - **未闭合/残余（三值）**：① Big5 与 GBK/gb18030 字节域重叠（Big5 文件仍可能被判 gb18030，需字符集探测/来源提示）；② H2 大仓首次 manifest 竞态未端到端复现（已按 paths_complete/stale/holes 补回落）；③ H9 根级优先为「首页根级优先」非全局字典序；④ `read.encoding` enum 仍 `auto|utf-8|native`（auto 内部已可探测多编码）；⑤ 两条陈旧测试按新契约更新（`binary_overwrite_refused` / `capture_stderr`，属授权性契约变更非放松）；⑥ 本轮判据 = 磁盘 in-process + 进程级 live schema，**未做真实模型工具轮 E2E**；⑦ `_decode_console_ex` 仍独立实现（上轮遗留，未收敛到 `encoding_utils`）。
> - **接续入口**：如需真实模型 live 工具轮（让模型实际调 write 看 `encoding`/`tool_impl_version` 字段）或 Big5 精确判定，再起一轮。

## 2026-12-08 · 最终回复偶发漏吐修复（mapTextEnd 全文回填 + text-end 权威文本 + settle 宽限；主线程 G2 · 模块8）

> **G2**：人类报告「UI 偶发：输出完后最后回复不显示；再次输入后立刻闪出」。**首屏七字段大状态/阶段不变**（局部渲染链缺陷修复）。变更档 = `.trae/documents/20261208_模块8_最终回复漏吐修复.md`；证据 = `test_reports/final_reply_drop_20261208/VERIFY.md`。
>
> - **根因（双缺陷叠加）**：① A3 `_DurableTextMapper` 对单条 `part.text` 产 `started + delta(全文) + ended(全文)`，并明确“ended 全文可回填丢帧”；但主进程 `EurekaAgentService.mapTextEnd` **丢弃 ended text**，`textCallbacks.finalizeMainText` 不消费 `providerMetadata.text.value` → delta 丢失/迟到时最终文本无落点。② `subscribeTurn` 在 `step.ended` 立即 settle，app log 实证同回合存在 `step.ended` 先于 `text.*` 的序列；迟到 text 被 `DROPPED(settled)` → live assistant 停在 `unknown:0`，下一输入的历史快照才把 `main_text` 带回。**live store 实证**：`session_1796726866177_3rytv60qv` 某断面最后 assistant `unknown:0`/mainTextLen=0，而 truth DB `ses_vxj…` seq103 `message.assistant` textlen=1380 + seq104 `part.text`；稍后同 topic 变 `round_…`、main_text 1381。
> - **修复**：主进程 `mapTextEnd` additive 透传 `text`；`AiSdkToChunkAdapter` text-end 将非空 `chunk.text` 写入 `providerMetadata.text.value`；`textCallbacks.finalizeMainText` 优先用该权威全文（跳过 `slicePartText`，缺失逐字回退）；`subscribeTurn` 仅对 `step.ended finish==='stop'` 加 **120ms settle 宽限**（`EUREKA_TURN_SETTLE_GRACE_MS` 可覆盖），宽限内继续处理迟到 `session.next.text.*`；error/abort/step.failed 不加宽限。
> - **验证（独立复跑）**：独立红先证 PASS（旧 mapTextEnd 丢 text / 旧 adapter 无 providerMetadata / 旧 listener 50ms 迟到 text 被 DROPPED）；main 回归 **62 passed / 7 skipped / 0 failed**，renderer **22 passed / 0 failed**；新测逐条红→绿。**部署态**：`out/main` 19:30:58 已含 `TURN_SETTLE_GRACE_MS`，主进程 19:31 启动晚于源 mtime；renderer dev 已热加载。**live store 复核**：修复后目标会话最新回合 live assistant（Cherry uuid `b80b9236-…`）含 `main_text:2406`（kernel truth 2406），非仅历史快照。
> - **task_id**：修复叶 `ses_daaa2ea26ffeOFcPBqCoq5uRhH`；独立验证 `ses_daa9707f9fferULQPB5lZ7Ohcq`。
> - **未闭合/残余（三值）**：① 宽限仅 `step.ended finish=stop`，`session.terminal` 等终态可绕过；② >120ms 迟到 text 仍可能丢（日志仅秒级，120ms 充分性 UNDECIDABLE）；③ live assistant 仍可能残留一个 `unknown:0` 空占位块（不可见，不阻断）；④ 真实 UI 竞态未做受控重放，最新真实回合 live store 已 PASS；⑤ 主进程改动需重载生效（当前已 19:31 重载）。
> - **接续入口**：后续如再遇漏吐，先查 `test_reports/final_reply_drop_20261208/VERIFY.md` 与 `EUREKA_TURN_SETTLE_GRACE_MS`；若实际 `step.ended→text` 间隔 >120ms，可调 env 或改为“等到 text-end/有界 300ms”。

## 2026-12-08 · 重启后历史会话渲染修复（用户消息空泡 + 三源历史分歧；主线程 G2 · 模块0/模块i）

> **G2**：人类报告「重启 eureka（全部杀干净）后点击会话，历史对话无法正确召回渲染，只有最后一轮正常；怀疑子会话同构」，要求波普尔之剑定位根因并修复。**首屏七字段大状态/阶段不变**（局部读面缺陷修复）。变更档 = `.trae/documents/20261208_模块0_历史消息用户内容召回修复.md` + `.trae/documents/20261208_模块i_历史读取统一读模型.md`；证据 = `test_reports/history_recall_20261208/`（SCOUT / VERIFY / UI_LIVE）。
>
> - **根因（两主因 + 一健壮性）**：① **F1 user content 丢弃**：A1 事件模型下 `rm_message.content` 有值、`rm_part` 为空（全库 1314/1314 user 消息均如此），`u0_kernel_adapter._normalize_prokaryon_message` 只读 `parts` → Cherry/TUI 历史用户消息零块（空泡）；子会话同链路。② **H2 三源历史投影分歧**：readmodel 有 tool/reasoning 但 user parts 空；shard（`execution.py:696/2788/3409` 明确不投影 tool/reasoning）与 raw-replay 有 user 文本但丢 tool/reasoning；核重启后会话未 adopt 走 readmodel、adopt/prompt 后走 shard ⇒ 同一会话历史形态翻转（「不稳定/只剩最后一轮」观感叠加）。③ F2：strict 适配器 `/message` 无 query → 内核默认 limit=50 按 seq ASC 取旧 50，长会话截断最近轮次。
> - **修复**：F1 adapter 无 text part 时用 `content` 合成 text part（user 头部/assistant 末尾；已有 text 不变）；F2 adapter strict 分页（after_seq/limit=200、next_cursor int/str 兼容、≤25 页/5000 条止损）；**H2 router `messages()` 在 live meta 下优先 readmodel**（rm 非空即返回；空回落 shard），并在 HTTP 边界统一 `next_cursor` 为 str + user 无 text part 时用 `content` 补 `prt_content_<seq>`（三条返回路径统一；readmodel 关闭时逐字不变）。
> - **验证（独立复跑，非实现者自述）**：真实 DB 4 会话旧逻辑→user 文本 0 / 新→100%，tool/reasoning 未破坏；**live 桥/核**（kernel pid26020 启 15:48:37 ≥ router.py 15:46:08；bridge pid21524 启 15:48:50 ≥ adapter 15:43:50）root `ses_4vq`/`ses_stoj`/`ses_z6ux` + child `ses_k5vb` 用户文本 100%、tool/reasoning 与 truth DB 对拍一致；**UI 实机**（CDP 9333）点击 `session_1796712656114_zpdbskox0`（ses_stoj）后 L1 store：24 消息 / 12 user 全部有 text / main_text 64、thinking 55、tool 65（`test_reports/history_recall_20261208/UI_LIVE.md`）。7 套件回归全绿；红先证敏感。
> - **task_id**：F1/F2 叶 `ses_dab79fad8ffeeGGoGAjJCtQKhR`（2 轮：实现 / cursor str）；H2 叶 `ses_dab64932affeWnMYpRKs6rNkEZ`；只读侦察 `ses_dab79da27ffewVOECkGuPOhzPp`；独立验证 `ses_dab5e0e37ffe7O8oJgmZB7f8VD`。
> - **未闭合/残余（三值）**：① in-flight readmodel 50ms catch-up 窗内历史可能缺最新一条（低危；空则回退 shard）；② raw-replay（readmodel 不可用兜底）仍不投影 tool/reasoning（未闭合，非本路径）；③ >200 条会话分页仅单测绿、实机未触发；④ TUI 代码兼容但未实机；⑤ 真实 provider 1200s 等旧残余不变。
> - **接续入口**：用户下次启动 Cherry 后点击历史会话即可复验；若仍有异常，先查 `GetHistory` 日志与 `test_reports/history_recall_20261208/` 的三源/UI 证据。

## 2026-12-08 · 锚点星座（HSG）/ CUI 启动修复（主线程 G2 · 模块0/13/14）

> **G2**：人类报告「多次双击 `启动Eureka座签活测.bat`，进入 eureka 后锚点星座未正确启动；此前的 hsg/cui 启动修复未完全成功」。指挥档组织修复组 + 独立盲验。**首屏七字段大状态/阶段不变**（局部启动面缺陷修复）。变更档 = `.trae/documents/20261208_模块0_HSG与CUI启动修复.md`；台账 = `20261208_模块0_启动修复调度台账.md`。
>
> - **设计意图（未推翻）**：chatbox 启动不 eager 起 aux；HSG(星座)/CUI 在进入 eureka（engage）时由 cherry `EurekaAuxServices` 拉起（2026-12-04 裁决）。
> - **根因（修复组 + 独立盲验对账）**：① **用户主症状 = HSG 前端入口粘滞**：8779 在 chatbox lazy 进入窗口内 ~5.5min 不可用，`HsgEntry.tsx` 只在挂载探活一次、失败永久「星轨页未启动」且晚起不自愈（默认页读静态 135，非「数据空」）。② **CUI producer 立即退出** = SSE 读超时毒化 `http.client` → `transport_error:OSError` 但 `exit_code=0` → 守护当 crash 重启 5 次耗尽 → 随核自退；`stdin=DEVNULL EOF` 假设被证伪（producer 不读 stdin）。③ aux `hsg/cui` latch 一次性、死后不重试；且源码修复未进 `out/` prebuilt bundle（运行实例用旧构建）。
> - **修复**：R2 `u0_cui_producer.py` 改「单阻塞读线程+有界队列」修 SSE 读超时毒化；R3 `EurekaAuxServices.ts` 去 latch、liveness-gated 幂等重 ensure；GN1 `HsgEntry.tsx` 加 unreachable 周期自愈重探（`hsg-selfheal-v2`）；GN2 重建 `out/main`+`out/renderer`+模块13 `ui/dist` 并把 `ui/react/src` 纳入 prebuilt staleness 门。均先写变更档、红先证→绿。
> - **验证（独立复跑，非 lead 自述）**：R2 pytest 1 passed（红对照证旧毒化）；R3 vitest 19 passed；module13 42 passed；C1 部署门 byte-level PASS（out/main 命中 `liveness-gated`、renderer 命中 `hsg-selfheal-v2`，mtime 均新于源）。
> - **task_id**：修复组 lead `ses_dabf8b060ffeeg80YBmAZUovI8`；独立验证者 `ses_dabf886c3ffeQPsvdqt6Vldw2t`；组内叶 A1 `ses_dabf7f19bffe7vYEAyNfUZEg34` / A2 `ses_dabf7dbd3ffeHAejzNlpc8Y8Al` / A3 `ses_dabf7c56bffeNOa5bzA322qXMA` / VER `ses_dabe35990ffelLE5Xo7LkfxnRZ` / GN1 `ses_dabd8f0f1ffeq2dy1Hy1fIFYn7`。
> - **未闭合/残余（三值）**：① **需人类 relaunch**：运行实例（electron 20440/kernel 12:54）仍旧构建，重双击 bat 后新构建生效；② live engage 端到端（A3/B1–B6：engage 真拉 guardian、晚起自愈真实时序、CUI 常驻/受控杀重启/核重启复起/无 WinError5）BLOCKED 待 relaunch；③ **N1** live `?source=prokaryon` D2 仍空（无 cold-seed；默认页不受影响）= 设计分叉＋需重启共享桥；④ **N3** 守护 `kernel_dead` 自退、会话中核重启 aux 不自回（需再 engage）；⑤ N2 engage 仅 `accepted` 触发 + prewarm 门（kernel 未就绪则不拉 aux）；⑥ CUI learner `WinError5` 独立另案。
> - **接续入口**：人类重双击 bat → 进入 eureka → 确认右上角锚点星座入口自动转 ready（无需重挂）且 CUI producer 存活。

## 2026-12-08 · grep/工具面编码健壮性统一（UTF-16/GBK/Big5 中文漏检 + 读写保编码）（主线程 G2 · 模块i）

> **G2**：人类反馈「eureka 系统 grep 对中文有漏检（同一文件明明有『彗星计划第115a次』却报 0 命中）」，并要求**整体**做代码健壮性修复——让 LLM 在 agent 下不因任何编码问题白耗性能与上下文（意图即行动）。人类裁决三点：① 非 UTF-8 文件 **全部保留原编码**；② 不可表示 **fail-loud 类型化错误**；③ **工具面全覆盖**。**首屏七字段大状态/阶段不变**（局部工具面编码加固）。变更档 = `.trae/documents/20261208_模块i_编码健壮性统一.md`（grep 专项 = `20261208_模块i_修复grep中文漏检.md`）。
>
> - **根因（已实测）**：UTF-16 文本天然含 `0x00`，被各工具「先 NUL 判二进制」逻辑误判→整份跳过/乱码；`read` 大文件硬编码 utf-8 且谎报 `encoding_used`；`edit`/`patch` 严格 utf-8 直接拒绝非 UTF-8（硬阻断）；`write` 一律 utf-8 静默改编码；`bash` 输出无 UTF-16 处理。各工具解码器各自为政（4+ 套口径）。
> - **落地**：新增共享 `encoding_utils.py`（唯一真相源：BOM 优先 → 严格 utf-8 → 无 BOM UTF-16 启发 → gb18030/big5/mbcs → latin-1 低置信；`encode_like` 保留原编码+原 BOM；`narrow_codec` 窄编码回写）。`read`（小/大文件）自动探测 + 准确 `encoding_used`；`edit`/`patch`/`write` 保留原编码（GBK 写 emoji → `encoding_unrepresentable` 且文件不变；真 gb18030-4字节不误伤）；`bash` 输出 UTF-16/GBK 正确；`grep`/`glob`/`list` 对齐；模型传输/事件日志只验证不改。
> - **独立复验（主线程亲测，非子代理自述）**：UTF-16 LE/BE、UTF-8-BOM、GBK、gb18030-4字节、二进制、中文文件名、grep UTF-16 全 PASS；`python -m pytest test_encoding_utils test_encoding_robustness test_read_v2 test_governance_file_tools test_search_tools test_search_pagination test_bash_p1_spec test_bash_recursive_guard test_tool_intent test_attach_file -q` = **259 passed**。
> - **task_id**：组 lead `ses_dac048408ffe1bpVFsUDWMSJ0h`（2 轮：初版 / 窄编码 fail-loud 精化）；叶 A read `ses_dabfc62b5ffeu0qBpG1CyzfHst`、叶 B write/edit/patch `ses_dabf6f1e0ffeit3cSqcy7DWi5k`、叶 C bash/grep `ses_dabf2af3dffeQpDhGBaSk59ZHp`、叶 D 对抗测试 `ses_dabfc37dfffe5K7SlNumo9NTMl`；grep 前置修复 `ses_dac185315ffea4ncuJw2NC9z5g`。
> - **未闭合/残余（三值）**：① **Big5 与 GBK/gb18030 字节域重叠** → Big5 文件若字节恰为合法 gb18030 仍会被判 gb18030（精确判定需字符集探测/来源提示，本轮不做，不谎报）；② `_decode_console_ex` 仍为独立实现（与共享层优先级对齐但未委托，存在轻漂移风险，建议后续收敛到 `encoding_utils`）；③ `encoding_suspect` 对**正确解码**的 utf-16/gbk bash 输出仍打 marker（既有 `_classify_bash_failure` additive 语义，非本次引入）；④ read 侧 gb18030→mbcs 记账别名；⑤ 大文件流式 `errors="replace"` 兜底；⑥ **正式 MDLT/adapter 取证 + 真实 agent live 未做**（本轮 = 通道 A 单测 + 主线程独立复现）；⑦ bash stdin/命令编码（Windows 代码页）未纳入。
> - **接续入口**：如需 → 走 `test_entry_adapter.py` 正式取证 / 增补 Big5 判定 / 把 `_decode_console_ex` 收敛到共享层。

## 2026-12-08 · question 特殊化：绝对等待（无时间墙）+ 仅根会话暴露工具（主线程 G2 · 模块i/模块0）

> **G2**：人类要求「question 特殊化：豁免任何时间墙，永续等待人类、随时回复都能接上；且仅根会话可发动 question（子会话直接不暴露该工具）」。**首屏七字段大状态/阶段不变**（局部特性增强）。变更档 = `.trae/documents/20261208_模块i_question绝对等待与根会话限定.md`。
>
> - **A 绝对等待（核 question_runtime）**：默认无 deadline（不读 `EUREKA_QUESTION_TIMEOUT_S`、仅显式 `timeout_s` 测试用）；删除 300s 死常量；仅 halt/terminal/cancel 可中断；reply/reject 正常唤醒发 `replied/rejected`。
> - **B 安全阀冻结扣除（核 execution）**：question 等待期 V1(no_progress 默认1200s)/V2(wall_clock 默认7200s) 预算扣除等待时长（非临时跳过，回复后按剩余续计、不误杀）；V3 资源墙保留。关键反例「回复瞬间被 V1 误杀」已实测证否。
> - **C 仅根会话暴露（核工具下发面）**：子会话（`parent_id` 或 `task_depth>0`）下发 tools **不含 question**（不是调用拒绝）；根会话保留；`builtin_tools` 深防兜底。
> - **D F34 守卫（模块0）**：从事件流识别挂起 question（asked→pending，replied/rejected/idle/terminal→清），等待期不判 hang 终止（`f34_eureka_guard` 继承）。当前守卫进程未起，代码就绪。
> - **核验**：通道 A RED/GREEN（core 16 passed、守卫 D 34 passed）+ 回归经唯一入口 adapter 全绿；GN-004 独立核验 **CAUTION-PASS**（无硬阻断；env 旁路已从字节码层消除）。**活体 PASS**：受控重启核 10552→3276（加载新代码），根会话 `asked(seq16)→等待78s未被杀→桥 reply 200→replied(seq17)→回合收束`；子会话探针确认无 question（根15/子14 tools）。
> - **task_id**：实现（含两叶）`ses_dabd00e5affex3clDtN6n1Uyry`（core `ses_dabcb8fdaffeGJ2OpGp19DTh4e` / guard `ses_dabcb4c21ffe8lK2kPJbwx6rj6`）；GN-004 `ses_dabbd260bffedCf45X2bI8GMfZ`；活体 `ses_dabb298aeffewFsI3cBTwpT0Lr`。
> - **未闭合/残余（三值）**：① >300s 绝对等待尺度 soak 未做（300s 已移除+单测证明；78s 活测不独立区分新旧）；② 真实 V1=1200s/V2 冻结 soak 未做（in-process e2e+单测证明）；③ 内核重启期间挂起 question 随 in-process `_PENDING` 丢失→重启后旧 rid reply 404（已知语义，非时间墙范畴）；④ F34 守卫进程当前未起（代码就绪）；⑤ 活测 reply 直连桥未走 Cherry UI；⑥ 未注册为正式 MDLT recipe。B-1：V1 全额扣除、等待前已近预算则回复后即触发属安全偏严（V2 兜底）。

## 2026-12-08 · question 工具提交失败（跨进程回传 404）根因修复（主线程 G2 · 模块i/模块0）

> **G2**：人类反馈「上一轮 agent 修复 question 后，现在 question 无法运行，报『发送您的决定失败，请重试』」。**首屏七字段大状态/阶段不变**（局部缺陷修复）。变更档 = `.trae/documents/20261208_模块i_question跨进程回传修复.md`。
>
> - **现象/证据（活体）**：Cherry question 卡提交 → 桥 `POST /api/session/<sid>/question/<rid>/reply` → 核 `:23336/question/<rid>/reply` 返回 **404 `question_not_found`** → 桥 502 → 前端 `Failed to submit AskUserQuestion answers`。核真相库实证某次 asked→rejected(timeout) 间隔 **300011ms**（ask 真挂满 300s）期间两次 reply 仍 404 → 排除「卡提前结束」。
> - **根因**：核拓扑 = router 主进程(23336) + **shard_worker 子进程(持有 session 跑 turn)**（`router.py:6`）。`question_runtime._PENDING` 是**进程内字典**：`ask()` 写在 shard 子进程，`/question/:rid/reply` 由 router 主进程 http_api 读自身空 registry → 恒 404。W3 单测在同进程跑 ask+reply 掩盖了跨进程分裂。
> - **修复（仅 PY 侧，未改 public/、无新错误码）**：`router.py` 新增 `route_question_action`（按 session 转发属主 shard）；`http_api.py` 新增 `/session/:sid/question/:rid/{reply,reject}`（router 转发 / shard 本地执行 `question_runtime.reply`）；`u0_kernel_adapter.py` strict(prokaryon) 下改投 session-scoped（legacy opencode 不变）。
> - **验证**：通道 A RED/GREEN + 桥 strict=True 用例 + 回归经唯一入口 adapter 全 PASS（`test_reports/qfix_20261208/`）；GN-004 独立复核（无硬阻断；初判部分闭合→活体后收口）。**受控重启 + 机器驱动两进程 e2e（PASS）**：核 22632→10552(+shard 19856)、桥 22944→23324，桥 `backend=prokaryon strict=true`；session `ses_npe2hbz2c7fin45uyb4qnfwj` → `question.v2.asked`(seq12) → 桥 reply **HTTP 200(18ms)** → `question.v2.replied`(seq13, answers=[["是"]])，无 timeout/404（证据 `test_reports/mdlt/prokaryon_question_live/reply_arm_20261208_1248/`）。栈已恢复健康。
> - **task_id**：修复单元 `ses_dac1ffed7ffeR2gDiohQX0Xn1B`；独立核验(GN-004) `ses_dac13a4f2ffeDXLRsP6vDTmNlM`；活体验证 `ses_dac06f7b2ffeKi4isWY5o26gQ3`。
> - **未闭合/残余（三值）**：① 活体为**桥直连**（非 GUI 卡点击）；GUI 卡点击 / reject / timeout 臂未逐一复证（同走桥回传路径，风险已大幅收敛）；② prokaryon 非 session 端点 `/question/:rid/reply|reject` 保留为兼容残余（桥已改投，无已知外部调用者）；③ `--target chatbox` 下 eureka 三服务经 detached 启动器拉起、不被 start_dev state 跟踪（与重启前同形）。

## 2026-12-07 · 发现机制 v2：翻页/早停/read 分页/manifest 分片/glob O(n²) 修复（主线程 G2 · 模块i）

> **G2**：人类反馈「agent 一旦想列文件/搜索/get 就大面积扫、长时间运行」，要求取证+优化，并追加「搜索本身能否加速、不炸系统、大仓自洽」。三轮裁决：T0+T1+T2（含 rg）；manifest 默认开 + rg/parallel 关；glob 加早停；修 glob 全量枚举 O(n²)。**首屏七字段大状态/阶段不变**（局部工具面优化）。变更档 = `.trae/documents/20261207_模块i_EurekaProkaryon_发现机制翻页与加速.md`。
>
> - **取证（truth_eureka.db + 本仓实测）**：grep 111 次 / 51 次扫 ≥10000（p95 21s）；glob 常扫满 20000；bash 1561 次 / 115 次递归列举、6 次撞 300s 墙、单会话累计 1388s；read 3.4MB 整读≈0.85M tok；`grep max_results=1` 仍扫 2257 文件。根因：无 cursor 续页、无早停、read 整读、glob O(n²)、bash 逃生口。
> - **落地**：grep/glob/list 加 `cursor`/`page_size`（grep 命中即早停）；read 加 `offset`/`limit`+`next_offset`（大文件分页不报错）；list `--depth/--summary`；bash 递归列举软护栏；`search_manifest.py` 顶层分片 SQL 有序分页（O(log n+page)/页）；`search_engine.py` rg 快路（detect+fallback）；默认 **manifest=ON / rg=OFF / parallel=OFF**。
> - **独立复现（主线程亲测）**：glob 全量 17 页 / 3256 / unique 3256 / dups 0 / `source=manifest` / **124ms**（旧 walk 12072ms，~97×），逐页 3–16ms 持平；根分片 31 片全 ok / 98076 条 / build 2.31s；grep 全量 42 页 / 20656 / scanned_sum 2332 无空洞；read router.py 126202→6975 字符（~31.5k→1.7k tok）。中层全量 1038 passed；主线程复跑关键 138 passed。
> - **task_id**：组 lead `ses_daf49895effe0DoLLQL8yj3VNU`（3 轮续接：初版 / 默认开+glob早停 / O(n²)修复）；叶 A `ses_daf418666ffenZlDgvYBbAfMLF` / 叶 B `ses_daf4130afffeZS8eE1X4IGs5Kq`；独立复核 `ses_daf218bf3ffewLUjFt9XUhpMv6`。
> - **未闭合/残余（三值）**：① **真实 agent 活测未做**（首屏行为是否真的更省时，需重启核后用「看看有什么」prompt 跑一次；kernel 23336 / bridge 8770 当前 DOWN）；② 冷启动/超 TTL(120s) 首查回退 walk（后台 ~2.3s 建好后转快，长驻服务无感）；③ exclude 签名须一致（legacy `query_paths` 默认 `exclude=()` 会与 glob/list 打架，建议统一）；④ rg 仅 ≤1 页结果生效；parallel opt-in 收集无 deadline；⑤ 不可翻译 pattern / 分片缺失 / stale → walk（正确）。
> - **接续入口**：重启核/桥 → 用真实 agent 发「看看有什么」类 prompt 观察 list/glob/grep/read 调用数与耗时 → 通过则本支线 program-level 收口。

## 2026-12-07 · 命令执行面 v2 P0/P1/P2 落地（主线程 G2 · 局部执行面）

> **G2**：人类要求提高 LLM 命令命中率、Windows/macOS/Linux 同构、不绕过治理；裁决 A+C、本轮 P0+P1+P2；`write/edit/patch` 由隔壁 INJ02 D4/W2 负责，本方案只做 bash 执行层 + read v2 + manifest。**首屏七字段大状态/阶段不变**（局部执行面改造）。
>
> - **方案/状态锚点**：`.trae/documents/20261207_模块i_命令执行面v2方案.md`（P0/P1/P2 已落地；live TFPR 待人类活测；未 global 闭合）。
> - **交付**：bash schema（argv/script/interpreter/shell/cwd/env/stdin/timeout_s/max_output_bytes）、平台自适应工具描述、cwd 默认会话根、输出上限 1MiB、Windows 8000 预检、`exit_code_known`/`decode_enc`、argv/script/PS EncodedCommand spawn、`failure_class`/`diagnosis`、capability manifest（≤5 行）、read v2（offset/limit/line_numbers/encoding）。未改 `public/`、write 矩阵、治理规则、`prompt_assembly.py` 结构。
> - **验证**：P0 63 / P1 88 / P2 200 合跑 passed；独立 **214 passed**；adapter 全 PASS；WP5 真实产品入口探针 **23→19→14 RED**（golden 0 意外失败）。P0/P1 修掉：命令长度预检、cwd 参数、输出上限、argv/script/stdin、未知参数 fail-loud。
> - **重要修正**：F1/F3 在本机工具层被 `_decode_console` 的 `mbcs` 回退掩盖（真实失败位点可能在桥层）；手册 C40「漏写 `$false` 必出 BOM」被本机推翻（仅显式 `$true` 才 BOM）。
> - **未闭合/残余**：live TFPR/通道选择未跑（kernel 23336 / bridge 8770 DOWN；等人类活测）；`capture_stderr=true` 显式拒绝（双 reader 死锁风险）；`script`+cmd 非 ASCII 代码页；`sh/bash/pwsh` POSIX/mac 未实测；P2 二进制启发式；并行 W3 `test_question_unavailable_when_runtime_missing` 当前红（非本方案）。
> - **task_id**：P0 `ses_daf4bd471ffeVQF7HnuQGthhr3`、P1 `ses_daf4428b8ffehUmRtLaeCToJwz`、P2 `ses_daf373e54ffeySg1cKBHWyN36p`、WP5 `ses_daf5c6801ffepwQCOD3dF74XK3`。
> - **接续入口**：人类活测时启动 dev 栈 → 跑 MDLT `shell-channel-routing` / `shell-cjk-write-readback`；通过后本支线可 program-level 收口。

## 2026-12-07 · 文件展示点击跳转 IDE 修复（主线程 G2 · 模块8/模块i）

> **G2**：人类需求「UI 点击文件路径应跳转 IDE（编辑器 + 资源树定位）；若转跳有问题则修复，否则注入短示例教 LLM 展示文件」。**首屏七字段大状态/阶段不变**（局部功能修复）。变更档 = `.trae/documents/20261207_模块8_文件展示点击跳转IDE修复.md`。
>
> - **诊断（truth_eureka.db 实测）**：最近实测工具路径 **555/555 为工程根相对路径（0 绝对）**；reveal 的 `stat(path)` 在 Electron 主进程（cwd=cherry 目录）→ 相对路径 missing；正文 `CodeBlock` 只认绝对路径内联代码 ⇒ 转跳对主流形态失效（非单纯 LLM 写法差异）。
> - **修复**：① 模块8 `requestJump` 新增 `resolveIdeRefPath`（相对→绝对，按 activeRoot/roots[0]，root 空降级原样）；② cherry `CodeBlock.tsx`（本任务逐文件授权）识别工作区根相对路径内联代码 → `ClickableFilePath`；③ 模块i 新增 `file_display_hint` 短注入（反引号 + 相对工作区根完整路径）。
> - **验证（独立验证叶，经唯一入口适配器）**：模块8 **34 passed** / CodeBlock **38 passed** / 模块i **7 passed**；适配器 verdict PASS（`--pool forks` 触发 child_rss>1024 的 BLOCKED 属环境阈值，`threads` 复跑全绿）；模块8 `dist` 已重建含 `resolveIdeRefPath`。证据 `test_reports/file_display_jump_20261207/VERIFY.md`。
> - **task_id**：A `ses_daf59adf6ffeMUDsfLD10a6ss3` / B `ses_daf5978a1ffe7vPhYT2vm6cIY9` / C `ses_daf5948c4ffeUzLNUafvMA76eh`；独立验证 `ses_daf510e57ffeGZGmT9YI9saOix`。
> - **第二轮（人类「无效」反馈后）**：定位到运行实例 `out/renderer` 为 16:50 旧构建（未加载改动）→ 这是"点不了"的直接原因。补 `remarkClickableFilePaths` 插件（正文纯文本/引号/单行围栏路径 → inlineCode → CodeBlock 可点，零新依赖）+ 注册进 `Markdown.tsx`；`electron-vite build` 重建 `out/`（21:55，bundle 已命中 `resolveIdeRefPath` 与插件）。实测形态分布：反引号 26 / 围栏 4 / 纯文本 2 / 单双引号 0（单引号非主因）。task_id：`ses_daf3cffc6ffep3uOBvO7Xq4Tqm`。
> - **生效动作**：运行中的 Electron 需重启 / 重载以加载新 `out/`（本批已重建，非再需构建）。
> - **未闭合/残余**：① 真机点击 E2E（MDLT/通道 B）未做；② `../` 前缀未消解（边缘）；③ 正文纯文本已由新插件覆盖。

## 2026-12-07 · 核重启后会话写路径复活（对话「上下文消失」根因修复；主线程 G2）

> **G2**：人类实测 20:50 左右 eureka 对话「上下文消失」（agent 刚写/聊过，换个断点完全不记得）。取证定位为**核重启后写路径无法续用旧会话**并已修复。首屏七字段大状态/阶段不变（局部执行面缺陷修复）。变更档 = `.trae/documents/20261207_模块i_核重启后会话续用修复.md`；证据 = `test_reports/ctx_disappear_20261207/`（取证）+ `test_reports/ctx_revival_write_20261207/`（RED/GREEN）。
>
> - **现场（真值库 + 主进程日志 + agents.db 三证）**：用户真实会话 `session_…wevvqhess`（19:43 建）原核会话 `ses_stoj…`（19:43:25–20:35，65 条消息）；核于 **20:40:36 / 20:42:14 两次重启**；20:42:35 续聊 → `createKernelSession(stoj)` 调 `POST /api/session/stoj/agent` → **404 `session 不存在`** → Cherry「Failed to rebind…creating a fresh one」→ 新建 `ses_mljctfif…` 并把 wevvqhess 改绑到新空会话；旧 stoj 被 20:45 的 kernel-mirror 行兜走。
> - **根因（已证，非启动竞态）**：核 `RouterService._meta_of` 仅查 ①内存 `_meta`（router.py:261，重启清空、启动不加载）②存活分片内存会话（`discover_shard_sessions`）；重启后持久会话两处皆无→404。**读路径有** `adopt_session`（router.py:1799）从账本复活，**写路径（bind/prompt/interrupt）没有**。当前核就绪 26min 仍复现 `stoj/agent`404 而 `stoj/message`200 ⇒ 非启动窗口。
> - **修复**：`router.py` 新增 `_meta_of_or_adopt`（命中逐字等同原逻辑；miss 时持 `_adopt_lock` 单飞复用 `adopt_session`：账本有 `session.created`→重建 meta+`POST /session/adopt`，无→404 拒绝凭空创建，transient 如实上浮）；接线 `prompt`/`bind_agent`/`interrupt`。客户端未改（rebind 成功即不再新建）；租约/seq/会话语义不变。
> - **验证**：单元 RED（4 failed 均为 404）→GREEN（6 passed）；独立复核叶隔离核（23366，临时 DB）三次 run：同 DB 重启后旧会话 **rebind 200 / prompt 202 / 历史连续 / DB 无新建会话**，回归 16+18+6 passed，精确清理；**真实共享核（21:34 由他线重启，已含修复）对 `ses_stoj…/agent` 由 404→200**。
> - **task_id**：组 lead `ses_daf5c380bffeyOk2W9MUgznfgH`；实现叶 `ses_daf5817ecffezCcAHk89qJC7SY`；独立复核叶 `ses_daf57da27ffekThgOKB7xCRanc`。
> - **未闭合/残余（三值）**：① `GET /session` 列表重启后暂空、旧 sid 未列表化（RED/GREEN 同形，写路径无关，**当前不可判定**是否本修复范围）；② 已被顶掉的 `ses_stoj…`（历史 65 条，真值库可读）落为 kernel-mirror 行、可能不在主列表 → **人类如需恢复该段对话可告知，协助取回**；③ Cherry 对「账本也无」的会话仍静默新建（可接受；是否加 UI「上下文不可恢复」提示＝后续可选）；④ 修复随核重启加载（当前共享核已含）。

## 2026-12-07 · 流式增量“行预算停流”导致思考/正文冻结后整段吐出（主线程 G2 · F39）

> **G2**：人类实测对话流“思考到一半没东西→瞬间吐出全部思考链；正文吐一半→突然全部吐完”，要求找根因（波普尔之剑）、并考虑子会话同构。**首屏七字段大状态/阶段不变**（局部执行面缺陷修复）。变更档 = `.trae/documents/20261207_模块i_流式增量行预算停流修复.md`。
>
> - **真根因（真值库 + 独立探针双证）**：`execution.py` `_feed` / `_feed_reasoning` 的 `if chunks >= cfg["max_delta_rows"]: return`（默认 **8**）是**达到行数预算即永久停止流中 flush**，剩余内容全部缓冲到 `_finalize` 一次性落账。⇒ UI 先看到 ~8 个小增量（≈1–2KB），随后**冻结整段生成时间**，最后一条巨块 delta + `ended` 一起到。R-9（2026-11-26）以 358 字短回复标定，“正文不受实质截断/只合并 reasoning 尾部”的结论在长输出下不成立；且 `flush_ms=120` 使**短输出也会在 ~1s 内用满 8 行预算 ⇒ 普发**，非仅长文本。
> - **实证（truth_eureka.db）**：用户 19:43–20:03 会话 `ses_stoj5bnniesvawpdxjpmjhig` 13/13 流式 part 恒为 9 条 delta；reasoning idx8 巨块 8193 字距 idx7 **13156ms**，text idx8 6981 字距 idx7 **8600ms**；短会话 `ses_wdcul…` text 8 小条（共 132 字）后 2116 字/5180ms。**子会话同构**：GN-004 `ses_yecuh3uee76auioggggrl7u5` 52 part 中 48 个 n=9，text idx8 **10618 字距 idx7 23744ms**；71 个 part 中 67 个（94.4%）精确停在 9 条，`ended==Σdelta` 无丢字。独立探针（改前冻结副本 sha `AFC3FC18…`）确定性复现：n=9、gap 2164ms、末条 1680/2400（70%）。
> - **修复**：`_feed` / `_feed_reasoning` 的“行数上限=停流”改为“**行数阈值=放宽节奏、永不停流**”——`k=chunks//max_delta_rows`，`interval=min(flush_ms·2^min(k,8), max_flush_ms)`（新增 `EUREKA_DELTA_MAX_FLUSH_MS`，默认 **250ms**）；`max_delta_rows<=0` = 不启用阈值放宽。行数不再硬上限，改为 **≤1 行/max_flush_ms 的速率上限**；`ended.text==Σdelta`、`chunks` 语义、取消/重试路径不变；`model_runner.py` 与 app 未改。
> - **验证（波普尔之剑 + 独立复核叶）**：RED（改前）`最大相邻间隔 756.4ms > 160ms / 752.8ms > 350ms`，9 条 delta → GREEN `2 passed`（连续 3 次）。独立复核终版：主变体 max gap **250ms**、6s 变体 **266ms**、末条仅 144/10 字、`ended==Σdelta`；改前对照 gap 2164ms/末条 70%。回归 **101 passed**：continuity 2 + a1_model 45 + model_retry 9 + execution 20 + cancel 6 + system_hint 3 + agent_bind 16。app 侧无额外缓冲（adapter 逐 delta 即时发、核 SSE 50ms 逐帧、桥不聚合只丢弃）⇒ 主因在核侧。
> - **task_id**：修复叶 `ses_daf98ffdfffeThLbcWGRM3mKw4`（2 轮续接：修复 → 文档 F1–F5 更正）；独立复核叶 `ses_daf98c0ebffe0gKuPyHwiMtyEk`（2 轮续接：改前取证/DB 复算 → 终版复核）。证据：`test_reports/f39_stream_freeze/{REPORT,VERIFY}.md`。
> - **未闭合/残余（三值）**：① **真实 UI / 子会话未活测**（未闭合）：修复随核启动加载；**当前运行核 pid 22400 启动于 19:43:09，早于修复（20:12:45），仍是旧行为**，需重启核后复测；② 行数增长（已确认接受）：长答案 ≤4 行/s/通道（60s≈≤240 行），高于旧 8 行硬上限；可调大 `EUREKA_DELTA_MAX_FLUSH_MS` 换更省写；③ 时间断言留 100ms 抖动裕量（极端 CPU 争用可能误红）；④ 真实输入暂停期间无事件（`since` 仅在回调触发时评估，finalize 兜底，已登记）；⑤ R-9“行数硬上限”口径被“速率上限”替代（已在变更档记录；F702 R-9 残余口径变更，不静默）。
> - **接续入口**：重启核（影响当前 eureka 会话）→ 发一次长思考/长正文对话，观察思考与正文是否连续增量；通过则本修复可 program-level 收口。

## 2026-12-07 · eureka 对话第二次模型调用瞬态超时修复（主线程 G2 · F38）

> **G2**：人类实测「模型思考 + 2 次工具调用（list / read）后失败，有返回信息」，要求自主找到最后一次 eureka 对话并分析修复，必要时用波普尔之剑。**首屏七字段大状态/阶段不变**（局部执行面缺陷修复）。变更档 = `.trae/documents/20261207_模块i_模型连接超时重试.md`。
>
> - **事故现场（真值库取证，`modules/模块i_EurekaProkaryon/data/truth_eureka.db`）**：失败会话 `ses_5k3arfba3ujii2sir75nvzax`（17:08:21 “介绍下你自己”）。第一次模型调用正常（reasoning + `list .` + `read AGENTS.md`，prompt 47380 tok、ttft 884ms）；两个 tool.result 均 ok（17:08:25.546 / .550）后，**第二次模型调用零响应头、零 chunk**；21.074s 后 `session.terminal failed / cause=model_timeout / error_code=model_timeout / error_details={http_status:null, latency_ms:21060}`。同窗口另一会话 `ses_fxrzxhimry5rx47kgtihbmc2` 对同一 provider 正常流式完成 ⇒ 非 provider 全局不可用。
> - **根因**：`execution.py::_model_chat` 是 turn 内唯一模型调用点，单次瞬态传输失败直接 raise → `_fail_model` 写 failed，**无重试**；失败签名（`http_status=null`、~21s ≈ Windows TCP 重传 3+6+12s）指向“响应头之前单连接失败”（连接阶段 vs 等响应头：当前不可判定；全局不可用已证伪）。用户看到的“返回信息”= app 对 failed 终态的通配文案（“模型执行失败：请检查该 provider 的 API Key 与可用性后重试”）。
> - **修复**：`_model_chat` 两条路径（delta-sink / 旧一次性）共用 `_chat_with_retry`：① **仅本次尝试零输出才重试**（已落账 reasoning/text 之后禁止，避免重复渲染；未落账缓冲可丢弃）；② 可重试闭集 `model_timeout / model_network_error / model_stream_interrupted / model_stream_incomplete / model_http_502/503/504`；③ 默认 3 次尝试、退避 300/1000ms，可取消（`cancel_event.wait`，无产品 sleep）；④ 单次调用总预算 `EUREKA_MODEL_RETRY_BUDGET_MS=60000`（发起前门，非硬墙）；⑤ `model.retry` probe（`EUREKA_EXEC_PROBE=1` 可见）；⑥ 耗尽原样抛最后 `ModelCallError`（终态语义不变）。env 回退：`EUREKA_MODEL_RETRY_ATTEMPTS=0/1` = 旧行为。
> - **验证（波普尔之剑 + 独立复核叶）**：红先证（实现前 4 failed / 2 passed，`runner.calls=1`）→ 转绿 `test_model_retry.py` **9 passed**；独立复核叶用自有探针复核：首败 `model_timeout(http_status=null,21060)` → 自动重试 → completed、assistant 恰 1 条；已落账 reasoning 后失败 **calls=1 不重试**；预算耗尽无第 2 次调用且无误导 probe；取消走 interrupted。回归分片全 PASS：`test_a1_model` 45 / `test_cancel` 6 / `test_execution` 20 / `test_execution_system_hint` 3 / `test_execution_agent_bind` 16 /（额外）`test_task_bash` 28 / `test_f702_kernel_safety_valve` 13。证据：`test_reports/f38_model_timeout_probe/{REPORT,VERIFY,VERIFY_FINAL}.md`。
> - **task_id**：修复叶 `ses_db029d8cbffeUwda53DLRMDmvx`（3 轮续接）；独立复核叶 `ses_db0298e03ffeiDgeWaMJbjQOaM`（3 轮续接，红取证 + 修复复核 + 终版复核）。
> - **未闭合/残余（三值）**：① **真实 provider 运行态瞬态重试未验**（未闭合；本批为脚本化 runner 的单元/集成层 + 代码核对；下一步建议重启核后做一次真实运行态“断连/挂起”注入，或直接复测同类对话）；② 首次即跑满 60s 的 `model_timeout` 不重试（未闭合，设计权衡：优先有界静默）；③ 预算为发起前门非硬墙，最坏静默 ~103s 可越过 app 90s 空闲窗 → 看门狗对账 + 核 busy 重臂（上限 20 窗），**非失败关闭**（已确认接受；文档已如实声明）；④ `model.retry` probe 在退避前发出，取消发生在退避窗口内会出现“probe 已发、无第 2 次调用”（可观测性小瑕，不影响调用/终态/落账）；⑤ 文档命名 `模块i` 符合仓库既有先例（`20261113_模块i_…` / `20261205_模块i_…`），与 rules-6 `模块\d+` 字面不完全一致（登记，不阻断）。
> - **接续入口**：重启/复用当前核后，对 `ses_5k3…` 同类对话复测（或按 `test_reports/f38_model_timeout_probe/` 注入脚本重跑真实运行态）；通过则本修复可 program-level 收口。

## 2026-12-07 · 启动解耦三症状根因修复（主线程 G2）

> **G2**：人类报告「点 bat 半天不弹 chatbox / prewarm 30s 出 X / 点 eureka 起不来」，要求从产品角度全局定位并修复（dev 须逼近打包产品，暂不打包）。人类两次否掉"核暖机/架构"表面结论，要求波普尔之剑式可证伪定位。**首屏七字段大状态/阶段不变**，本为局部启动缺陷修复。变更档 = `.trae/documents/20261207_模块0_{启动chatbox阻塞重建修复, 运行期后台预热鲁棒性修复, 本地fetch绕过代理修复}.md`。
>
> - **真根因（实测反证收口）**：**Cherry `nodeProxy.ts` 的 `NodeProxyController` 给全局 undici `fetch` 装了走代理的 `SelectiveDispatcher`，且 `ProxyBypassRuleMatcher` 对 `127.*`(Domain 规则) 在 IP 主机名上跳过 → 127.0.0.1 不被 bypass → eureka 主进程所有 localhost fetch 走系统代理 127.0.0.1:7890 → `fetch failed`**。这一条统一解释 kernel(23336)/bridge(8770)/engage(madoka/state) 全部 `fetch failed`。`proxyGate` 的 `--no-proxy-server` 不覆盖该 Node dispatcher，故历史修复未生效。次要：prebuilt `stale` 时**阻塞式** `electron-vite build`（当日 `built in 8.89s`）拖慢 chatbox。
> - **修复**：①`start_dev.py` prebuilt `stale` 改为「现有产物先起 + 后台重建」（`EUREKA_PREBUILT_BUILD_MODE`）；②新增 `eurekaLocalFetch`（undici 直连 Agent，回环绕过全局 dispatcher，外部调用仍走代理），替换 eureka 主进程所有本地 loopback fetch（providers/index/registry/files/health/modeControl/agent 等）；③provider deadline 30s→120s + warming 态 + 子进程 stderr 落盘 + engage 等待；④`allowColdStart` 由 `!isPackaged` 改为「随带运行时可用即可冷启」+ 打包可移植设计。
> - **端到端实测（2026-12-07 16:52 dev-default 冷复跑）**：`chatbox_ready=2133ms`；`kernel attach 23336 ok@47ms`、`bridge ready 8770(spawned) ok@660ms`、`prewarm_done ok@664ms`（原 30s 失败）；8770 UP、`/api/madoka/state` 200。**三症状均消**。
> - **task_id**：prebuilt 叶 `ses_db08351afffew33GS2cowJbtKq`；后台预热鲁棒叶 `ses_db082fc3cffeU2BO8jLkLXRnRO`；本地 fetch 绕代理叶 `ses_db05f765cffexEOas3R1hmP0RF`。
> - **未闭合/残余**：① `nodeProxy.ts` base 层回环 bypass bug 未改（base 需授权；eureka 侧已用直连规避，建议上游修）；② prebuilt `stale` 后台重建为逻辑红绿测试、未做"真 stale"live（当次 out fresh）；③ 既有无关失败：`EurekaRuntimeManager.ipcContract identity 通道`、`EurekaAgentService terminalFrame KB-2b`；④ packaged 打包/签名未做（F44-E）。**当前 dev-default 实例仍在运行（electron 27416 / bridge 25072 / kernel 28580），待人类点 eureka 终验 engage。**

## 2026-12-05 · IDE 编辑器 PDF 浏览能力（主线程 G2）

> **G2**：人类需求「ide 现在不具备浏览 pdf 的能力。追加该能力」。人类裁决：路线① = 应用内 pdf.js + 契约化二进制通道（新增 `ide-panel:read-file-binary`，s0601 MINOR），**不动主进程全局 `webPreferences`（不启用 plugins）**；范围 = 只读浏览（渲染 + 翻页 + 缩放 + 适配宽度）。cherry 写面人类 2026-12-05 显式授权（逐文件列名，见变更档 §附录A）。变更档 = `.trae/documents/20261205_模块8_PDF浏览.md`（模块8-20261205-02）。**首屏七字段大状态与阶段不变**（局部功能支线）。
>
> - **交付**：模块8 新增 `PdfViewer.tsx`/`pdfjsLoader.ts`/`pdfWorkerEntry.ts`/`pdfViewMath.ts`；改 `types.ts`/`hostApi.ts`/`IdeEditorPane.tsx`/`idePanelStore.ts`/`IdePanel.tsx`/`fileTreeIcons.tsx`/`package.json`/`vite.config.ts`；cherry 改 `idePanelIpc.ts`（read-file-binary handler：stat-first / 64MB 上限 / Buffer→base64 / MD5(Buffer) hash / mime）、`preload/index.ts`（`idePanel.readFileBinary` 字面量通道）、`electron.vite.config.ts`（pdfjs 深路径 alias + optimizeDeps）、`vitest.config.ts`（renderer-browser fs.allow 追加 + include）。数据流单次读（openFile 带 pdfBase64），>64MB 走 oversize，worker blob inline + degraded 降级；非 pdf 零变化。
> - **public 契约**：`ipc.schema.json` 新增 `read-file-binary`（@version 1.0.0→1.1.0、oneOf 10 分支、$ref 可解析）——人类 2026-12-05 授权 + Geass 落盘（submission_id=`ide-panel-read-file-binary-20261205`）。
> - **验证（通道 A，主线程独立复核）**：模块8 全量 **64 files / 486 tests 全绿**；typecheck RC0；`vite build` RC0（dist 重建）；cherry 主进程 `readFileBinary`+`idePanelIpc` **38 tests 绿**（含真实临时文件 base64 往返）；renderer-browser 真实 Chromium canvas 非空 + 翻页 + 缩放 **PASS**；红先证齐全。
> - **独立复核（GN-004）**：**无 HARD**；2 条中风险 SOFT（后台 fs 刷新抢 activeFile；>64MB oversize 文案误导+无效重试）已本任务内修复（红先证 RED→GREEN），全量回归复绿。
> - **通道 B（真机端到端，CDP 驱动真实 Electron dev）PASS**：文件树点击 `pdf_mdlt_sample.pdf` → `readFileBinary` IPC → pdfjs 渲染；canvas 500×400、**非空白像素 60000**（= fixture 300×200 矩形精确命中）、页码「第 1 / 1 页」、放大 data-zoom 1→1.25、无错误。证据 `test_reports/pdf_mdlt/20261205_1110/result.json`。**注：CDP 直驱（非注册 recipe 的 adapter 正式证据）**，正式双通道归档待登记 mdlt recipe（G-B lead）。
> - **task_id**：组级 lead `ses_dbdcf307bffe5JlR05g4bjizme`（叶 A `ses_dbdccc1c7ffe3dnBgdX7JgyMOk` / 叶 B `ses_dbdcc6addffe0fG8WqdEEKo30L` / 叶 C `ses_dbdcc3647ffeq4dZBhLBhpQa6h`）；GN-004 `ses_dbdb5225dffebZfrEjhgLuA97a`；Geass 契约落盘 `ses_dbbdb9df4ffeptj2UO1poqti9U`。
> - **未闭合/残余**：① 正式 MDLT recipe 未登记（adapter 正式证据待补）；② `pnpm-lock.yaml` pdfjs 物理复制漂移，建议 `pnpm install` 归一；③ 大 PDF 每次 fs 变化重读 + pdf 文档重建（SOFT-3）、`closeFile` 无 UI 入口致打开文件随 store 存活（缺口-3）；④ worker 降级后主线程 fallback 未真机复算（CSP 允许 blob，正常路径不受影响；降级文案已中性化）。**dev 实例期间被 start_dev 清理一次后已重启保留运行**；fixture 在 agent 数据根 `.../Data/Agents/t-default/pdf_mdlt_sample.pdf`（IDE 根非仓库）。

## 2026-12-05 · IDE 文件编码鲁棒性修复（主线程 G2）

> **G2**：人类需求「ide 在看代码时偶有文件（如根下 `启动Eureka座签活测.bat`）乱码，修复并让 IDE 具有鲁棒性」。人类裁决三项：① 保存保持原编码回写；② 搜索命中行显示一并覆盖；③ 允许重启 dev 做 CDP 活测。范围 = 主进程 idepanel 读取链路（cherry 写面 AD 行登记；不改 `public/`、不改契约返回结构、不改模块8 dist）。**首屏七字段大状态与阶段不变**（局部缺陷修复）。变更档 = `.trae/documents/20261205_模块0_IDE面板文件编码鲁棒性.md`。
>
> - **根因**：readFile / reveal / sessionBaseline / ripgrep Node 降级均以 `readFile(...,'utf-8')` 解码，GB18030/GBK 非法字节变 U+FFFD；rg `--json` 对非 UTF-8 命中行只给 `lines.bytes`（base64）而旧代码只读 `lines.text`；saveFile 一律写 UTF-8。
> - **修复**：新增 `idepanel/textEncoding.ts`（BOM → 完整 Buffer 严格 UTF-8 → chardet → GB2312 一级字覆盖率判别 → GB18030 兜底；头尾采样；`detectFileEncoding` lossy 检测）；`fingerprintFile` / reveal / sessionBaseline / ripgrep 全改用探测解码；saveFile 保持原编码+BOM，lossy 源**拒绝保存**（IO_ERROR、零写盘，防不可逆数据丢失）。
> - **验证**：round1 实现叶 + 独立验证叶（发现 F1 纯中文短 GBK 判 Big5/Shift_JIS、F2 >64KB ASCII 前缀误判 UTF-8、F3 有损静默写盘）→ round2 修复；独立复验 F1/F2/F3 全 PASS（反向 Big5/Shift_JIS 未被改判；>128KB UTF-8 读正确；`readTextSample` 有界）；既有套件经唯一入口适配器 **12 文件 / 181 tests 全绿**（含 PDF 并发支线 `readFileBinary` 6/6）；typecheck 仅他支线 `blackbox/export.test.ts` 既有错误。**通道 B CDP 活测**：真实 `.bat` / 纯中文短 GBK / 200KB ASCII 前缀+GBK 尾 / 搜索命中行 / 保存保留 GB18030 / lossy 拒绝全 **PASS**（adapter PASS，wall 4.135s）；UI Monaco 渲染 **UNDECIDABLE**（面板未打开，未伪造）。
> - **task_id**：实现叶 `ses_dbdc8670dffeHGORL4Mq1k8B84`；独立验证叶 `ses_dbdb8e8a5ffeuoaN4VO3zGeT2w`；CDP 活测叶 `ses_dbd9b86b7ffen0Y6kvsaIyOyfK`。
> - **未闭合/残余**：① UI Monaco 观感未机判（需人类开面板复看）；② 真 Big5/Shift-JIS 短样本仍可能被 chardet 误判（已守住不被改判 GB18030）；③ >64KB 头尾 ASCII、中段仅生僻字 GBK 可能 U+FFFD（`lossy=true`，保存被拒 → 不丢数据）；④ 非 ASCII pattern 搜 GBK 内容仍不命中（本批只修命中行显示）；⑤ >16MB 保存守卫头尾采样边界（读路径 2MB 上限下不可达）。**dev 实例已按人类授权重启为 dev 形态并保留运行**（vite 5173 / CDP 9333 / api 23334；共享核 23336 reused、桥 8770 attach，未重启共享面）。

## 2026-12-05 · IDE 编辑器图片浏览能力（主线程 G2）

> **G2**：人类需求「ide 现在不具备浏览图片的能力。追加该能力」。范围裁决 = 模块8 内建：编辑器面按扩展名识别图片，直接以 `file://` 绝对路径渲染 `<img>`（复用 HTML 预览同一路线），不改 IPC / `public/` 契约 / cherry / i18n；零新依赖。首屏七字段大状态与阶段不变（局部功能支线）。变更档 = `.trae/documents/20261205_模块8_IDE浏览图片.md`（模块8-20261205-02）。
>
> - **交付**：新增 `src/imagePreview.ts`（`isImageFilePath`：png/jpg/jpeg/gif/webp/bmp/ico/avif/apng/svg；大小写不敏感 / 去 query-hash；复用 `htmlPreviewUrl.toFileUrl`）；`IdeEditorPane.tsx` 新增图片分支（优先级最高、oversize 大图仍渲染、`img key=path:hash`、onError 中文降级、工具栏 quote/save/preview-toggle/oversize tag 抑制、`editorBodyMounted` 排除图片）；未改 `IdePanel.tsx` / store（>2MB 经既有 FILE_TOO_LARGE 走 oversize:true 保留路径，≤2MB content 解码但不使用）。
> - **验证（实现叶红先证 + 独立验证叶独立复跑）**：RED = helper 模块缺失 collect 失败 + component 6 failed/2 passed（机制缺位）；GREEN = 新增 44/44（helper 36 + component 8）、回归 26/26；独立全量模块8 **57 files / 420 tests passed（RC0）**；typecheck RC0；`vite build` RC0；`dist/index.js` 含 `ide-panel-image-preview` 标记；边界探针 15/15（大小写 / 编码 / 非图片 / oversize）。
> - **前提（已核实）**：`WindowService.ts:117` `webSecurity:false`；renderer `index.html` CSP 的 `img-src` 显式含 `file:`（非「头被剥离」），`file://` 图片被放行。
> - **task_id**：实现叶 `ses_dbddbdb4dffeB6HkirYXuKgoMf`；独立验证叶 `ses_dbdd5d930ffeUtgYr5OM6twPZ6`。
> - **未闭合**：① 真实 cherry dev 经文件树打开 `.png/.svg/大图` 的端到端 UI 走查未跑 → 待人类活测 / MDLT；② 路径字面 `#`/`?` 目录按后缀剥离（已知边界）；③ 已运行的 cherry dev 需重启 / 重新 dev 构建才能看到新 `dist`。

## 2026-12-05 · IDE 编辑器 HTML 文件预览（主线程 G2）

> **G2**：人类需求「让 IDE 的编辑器可以直接正确预览 HTML，类似 markdown 的效果」。人类裁决三项口径：①内容源 = 直接加载磁盘文件（`file://`，仅反映已保存内容）；②默认渲染预览、工具栏可切回源码；③允许脚本执行 + 沙箱隔离。范围裁决 = 模块8 内建（原生 iframe、零新依赖、不改 cherry 写面）。变更档 = `.trae/documents/20261205_模块8_HTML预览.md`（模块8-20261205-01）。**首屏七字段大状态与阶段不变**（局部功能支线）。
>
> - **交付**：新增 `src/htmlPreviewUrl.ts`（`toFileUrl` 纯函数，盘符不编码/逐段 encode/POSIX/null 降级）；`idePanelStore.ts` 新增 `htmlPreview`（默认 true）+ `setHtmlPreview`（与 `markdownPreview` 正交）；`IdeEditorPane.tsx` 新增 `isHtmlFile` 识别 + `<iframe data-testid="ide-panel-html-preview-frame">` 预览体（`sandbox="allow-scripts allow-forms allow-modals allow-popups"`，**无 `allow-same-origin`**；`key=path:hash` 保存后重载）+ 按文件类型分流预览开关。
> - **验证（主线程独立复跑，非仅叶自述）**：typecheck RC0；通道 A 21/21（htmlPreview 7 + htmlPreviewUrl 4 + e1MarkdownPreview 回归 10）；`vite build` RC0（dist/index.js 已更新）；真实 Electron 技术探针 file-host / http-host 均 `{loaded:true, msg:true, error:false}`（file:// iframe 加载 + 沙箱脚本执行前提实证通过）。
> - **叶**：`ses_dbdf2283dffeJcZ9VkncHVQDLC`（general；变更档 + 实现 + 通道 A 测试；红先证 5 failed→转绿）。
> - **未闭合**：① 完整产品路径端到端 UI 走查（真实 cherry dev 经文件树打开 `.html`）未跑 → 建议后续 MDLT/人类活测；② 相对外部资源（同目录 css/js/img）未单独构造探针（低风险）。**③ 运行期提示：模块8 dist 已重建，但已运行的 cherry dev 实例需重启（或重新 dev 构建）才能在界面看到新预览能力。** 回滚 = 删除 store 字段/分支/`htmlPreviewUrl.ts`，不影响 markdown。

## 2026-12-05 · IDE 资源树文件类型图标（主线程 G2）

> **G2**：人类需求「资源树文件名前方加 icon 式图标，按后缀用颜色/形状区分，便于一眼定位文件性质」。范围 = 模块8 资源树渲染面（原生 lucide-react、零新依赖、不改 cherry 写面）；首屏七字段大状态与阶段不变（局部 UI 增强）。变更档 = `.trae/documents/20261205_模块8_资源树文件类型图标.md`（模块8-20261205-01）。
>
> - **交付**：新增 `src/fileTreeIcons.tsx`（`resolveFileTypeIcon` 纯函数 + `FileTypeIcon` 组件；覆盖 code/style/markup/data/config/markdown/doc/image/shell/archive/lock/tex/fallback + 特殊文件名）；`IdeFileTree.treeNodesToDataNodes` 仅对文件节点在 `NodeName` 前渲染图标，目录不变；`dist` 已重建。
> - **验证（主线程独立复跑 + 独立验证叶）**：单测 9/9；全测 55 files / 376 tests；typecheck RC0；build RC0，`dist/index.js` 含 `ide-panel-tree-file-icon` / `data-icon-kind`。补强轮增加真实 `<svg>` 着色（stroke）与形状（innerHTML）七类互异断言。
> - **task_id**：实现叶 `ses_dbdf6b271ffeCncmMCQkPRLYZF`；独立验证叶 `ses_dbdf012a2ffehQgruT78gQViXk`。
> - **未闭合**：① 颜色为硬编码 hex，不随宿主明暗主题切换；② 已运行的 cherry dev 需重启 / 重新 dev 构建才能在界面看到（dist 已重建）；③ 真实产品路径视觉走查未跑（建议人类活测）。

## 2026-12-04 思考链尾部乱序修复（主线程 G2）

> **G2**：人类实测 eureka agent 新会话「思考链奇怪 / 思考↔正文间绿灯闪现 / 正文末尾又冒一段思考链」→ 已定位为 2026-12-01 delta-sink + reasoning 映射回归并修复。变更档 = `.trae/documents/20261204_模块i_思考链尾部乱序修复.md`。首屏七字段大状态未变。
>
> - **根因（已证实）**：`modules/模块i_EurekaProkaryon/session/execution.py` 的 delta_sink 在 `max_delta_rows=8` 后停流中 flush，`_finalize_reasoning` 在 `runner.chat` 返回后才执行 ⇒ 同 step 内 reasoning 尾部晚于 text 落账；adapter 在 `text-start` 已收口思考块，迟到 delta 命中 `thinkingCallbacks` 兜底新建块并尾插到正文后。绿灯闪现 = 短 reasoning finalize 时整条消息瞬时被判无可见内容（`messageHasVisibleContent` 近空 <200 隐藏）→ 消息组滤除 + `AgentWorkingIndicator` 挂载。
> - **修复**：① 核侧 `execution.py` 新增 `_flush_reasoning_before_text()`（首个 text 增量前强制 start+flush+end 剩余 reasoning，含短 reasoning），`_feed_reasoning` 加 ended 守卫；② `AiSdkToChunkAdapter.ts` `reasoning-start` 分段复位；③ `thinkingCallbacks.ts` 迟到 reasoning 并入最近收口 THINKING 块（不新建尾块）；④ `AgentSessionMessages.tsx` 回合进行中近空 THINKING 仍计可见（消消息滤除/绿灯）。
> - **验证（通道 A，主线程独立复跑）**：核侧红→绿（2 failed→2 passed）+ `test_a1_model` 45 passed + execution/cancel/revival/bind 48 passed；渲染层 adapter 12 / lateReasoning 1 / r14e 7 passed，race/blockOrder/integration 绿；r14e/f19e5/historyPaging 在 renderer-browser EXIT 0；typecheck:web 改动 4 文件零报错（3 条既存无关）。证据 `test_reports/thinking-chain-anomaly/`。
> - **通道 B（隔离核 live SSE）= PASS**：2/2 长轮 `reasoning.ended` 先于 `text.started`、尾部乱序消失、推理未丢（783/506 字；证据 `test_reports/thinking-chain-anomaly/leafLive-sse.md`）。
> - **事故恢复后已 live 生效（2026-12-05 复核）**：共享核由事故组以 `kernel_guardian --backend prokaryon` 重建（pid 23220 / 23336，startedAt 12:20:16 **晚于** `execution.py` mtime 05:43；guardian 注入 `EUREKA_DELTA_SINK=1`）⇒ 核侧修复已随重启加载、`/healthz`=200；`out/`（main 12:19:55 / renderer 12:20:04）**晚于**渲染源（23:59–00:00）⇒ `start_dev --renderer prebuilt` 实例（electron pid 36664 / API 23334）已含渲染修复。
> - **残差**：packaged `D:\Cherry测试服\Cherry Studio\Cherry Studio.exe`（pid 10292 / API 23333）为旧打包 renderer，主症状已由共享核修复消除，绿灯防闪需重新打包（F44-E defer）；同 delta 同时含 content+reasoning 的极端 provider 另评。
> - **task_id**：取证 A `ses_dbe4aa2faffe2lPkACalMTbvul` / B `ses_dbe4a7e09ffe541TUV9uvQlZfM`；修复核侧 `ses_dbe3bd17fffeUATN5j3pvhM0Js` / 渲染侧 `ses_dbe3b8915ffeS8Cad21Nxi7j4u`；通道 B live `ses_dbe2a65afffeCGVpEsBFrofKRv`。
> - **接续入口**：重启核/渲染后跑通道 B；通过则本修复收口。

## 2026-12-04 回归修复：chatbox 不拉 aux / 不自动进 eureka（主线程 G2）

> **G2**：上一手 aux 在 chatbox prewarm 拉 CUI/HSG，导致内核 100% + 渲染层恢复持久化 eureka；已就地修复。变更档 `.trae/documents/20261204_模块0_chatbox误入eureka与aux回归修复.md`。
>
> - **修复**：`start_dev` chatbox 不启 HSG + `EUREKA_MADOKA_ENABLED=0`；`index.ts` 移除 prewarm aux、`flushPendingModeControl` 移出 `bridge.status==='ok'` 门并短重试、chatbox 主进程强制 `applyMadokaEnabledThroughBridge(false)`；`EurekaAuxServices` 增 madoka-enabled 守卫；`EurekaModeControlService` fetch 失败记 pending（不再丢 target）；`WindowService`/`preload`/`useMadokaMode` 经 `additionalArguments` 透传 target，chatbox 首次挂载强制 false 且不自动同步持久化 true。
> - **验证（21:37 干净实例）**：`/api/madoka/state` = `enabled=false, mode=chatbox`；无 `u0_cui_producer` / HSG；内核 4s 增量 ≈0.06s（空闲）；aux 单测（含新增守卫）rc=0；mode control 单测 rc=0；`electron-vite build` rc=0。
> - **残余**：`start_dev --status` 对 prebuilt 的 `unhealthy` 属跟踪假阴性（bridge 8770 / api 23333 实际可用；prebuilt 无 CDP 且 chatbox 不把复用 bridge 记入 state）；`madokaSwitch.wp6` 既有 TDZ；leafW1/leafW3 并行测试跨线争用/停共享核桥属 §4.15 协同问题。

## 2026-12-04 增补 · HSG/CUI 独立守护与随核退出（主线程 G2）

> **G2**：人类 2026-12-04 指令「HSG/CUI 要有像桥、核那样的守护；随核（核活她活、核杀她杀）；契约直接预授权」。设计经人类两轮对齐拍板：**共享（每核各 1 个；SI 各 1 个）+ 独立 detached 守护 + 随核退出 + 无孤儿**。四锚 = `.eureka/specs/hsg-cui-guardian/`（spec/topology/tasks/checklist + note，组 lead 建立、主线程复核关键段）；变更档 = `.trae/documents/20261204_模块0_HSG与CUI独立守护与随核退出.md`。组 lead task_id = `ses_dbee415a2ffek24z1SPsLGi2EZ`；叶 = HSG `ses_dbed46a96ffeESF3wzJ4vJWFop` / CUI `ses_dbed406fdffe2wyq1D2v5cPyQJ`。
>
> - **核心机制已交付；红队 S5/S8 已修、S1b 产品层已补 learner 看门狗（generic mp 为语言事实）、S9 静态修、S10/packaged 残差**：新增 `u0_aux_guardian.py`（核跟随/有界重启/Job Object 无孤儿/detached/单实例/status·stop）、`u0_hsg_standalone.py`、`u0_cui_standalone.py`、`u0_parent_watchdog.py`；`guardian_config.py` 单点补 HSG/CUI 守护路径·阈值·env·共享 CUI 目录；`start_dev.py` 默认走 `ensure_hsg_standalone`/`ensure_cui_standalone`（保留 `EUREKA_HSG_LEGACY_SPAWN=1` / `EUREKA_CUI_LEGACY_SPAWN=1` 回退）；`ui/serve.py` 与 `u0_cui_producer.py` 增 `--parent-pid`；`u0_gb2_endpoints` / `u0_bridge_standalone` 对齐共享 CUI 目录。CUI 旧参数（`--baseline-prefix`/`--seed`/`--report`）已回归修复。**Cherry `EurekaAuxServices` 已统一为委托守护**（2026-12-04 人类授权）。
> - **2026-12-04 红队复跑修复（S5/S8/S9）**：S5 legacy lease 换口误杀（每 poll + 首次 miss 强制复读，repro_5 SAFE）；S8 Job 不可用孙进程孤儿（watchdog cleanup + 递归子进程 kill，repro_8 SAFE，smoke no-job PASS）；S9 POSIX `start_new_session=True`（static_audit uses_setsid=true；win32 runtime UNDECIDABLE）。红先证 `red_first_redteam.py` S5/S8/S9 RED→GREEN。
> - **2026-12-04 加固（红队对抗性自审）**：① CUI 孙进程孤儿（`reap_orphan_children` + tree terminate；三路真实冒烟 PASS）；② suspend→assign→resume 消竞态；③ stop_flow ward 身份校验；④ 核身份 fail-closed（外部 200 判不健康）；⑤ legacy lease 口变更刷新；⑥ wait_ready 未就绪 → `already_running`。审计：`before-pack` 随包 PASS；**packaged 桥无独立守护/重启（F44-E 缺口）**；**packaged CUI 目录与桥 `EUREKA_CUI_DATA_DIR` 不同源（F44-E 残余）**；非 Windows 走 parent-pid（静态）。
> - **证据（主线程独立复核，最终）**：module0 加固单测 **72 passed**（含 parent_watchdog）+ module14 learner 看门狗 **4 passed** + B4 回归 **11 passed**；受影响回归 **134 passed**；真实进程冒烟 `smoke_live.py` **A(随核)=PASS / B(无孤儿)=PASS**，`smoke_cui_grandchild.py` **4/4 PASS（ward_restart / 守护被杀-Job / 守护被杀-无Job / 核死，孙进程均被收割）**；红队复跑 `run_all.py`：**S5/S8/S9 SAFE、S1b_learner_real SAFE(learner_watchdog)**；S1b generic mp 为语言事实（非产品红）。
> - **未闭合（显式）**：① ~~**`EurekaAuxServices.ts` 双启动冲突**~~ **已解除（2026-12-04 人类授权）**：已改为委托守护（`u0_hsg_standalone` / `u0_cui_standalone`，唯一启动方）+ 共享 data dir + `dispose()` no-kill；写面见 `cherry-write-surface.md` §4.2.1 新增行。② **close-all 必须最终杀核**（f48 负责；本任务保证核死→守护+ward 死；dev `--stop` 不杀共享守护＝设计如此）。③ 已运行的共享桥需协同重启才收敛共享 CUI env（accepted residual）。④ 全栈 Cherry/electron 活测未跑；GN-004 未拉起。⑤ **packaged 桥守护**：`BridgeProcessManager` 已补**有界退避重启**（1/2/4/8s、1h≤5、稳定 60s 归零、stop/外部/运行时缺失不重启、耗尽显式 ERROR）——**已补/单测 9 passed**；**关机 `will-quit` 先 `bridgeProcessManager.stop()` 取消重启循环（防孤儿桥）**；packaged 真机活测 `BLOCKED(packaged_live)`。⑥ **CUI 目录同源**：桥 spawn env 已注入 `EUREKA_CUI_DATA_DIR`（显式 > packaged `<userData>/eureka/cui` > dev `<modulesRoot>/模块0_核适配层/data/cui`），`index.ts` packaged 块对齐 `EUREKA_USER_DATA_DIR`——**已补/单测三例**；真机同源仍随 packaged_live BLOCKED。⑦ 非 Windows 无 Job Object → parent-pid 兜底（静态说明）。
> - **红队残余（本轮不修，登记，不假绿）**：S1b 语言层裸 `mp.Process(daemon=True)`（Python 事实；产品层真实 `ProcessLearner` 已由 learner 侧父死看门狗覆盖，`repro_1b_learner_real.py` SAFE）；S3 库默认盲杀（CLI 已安全）；S4 `enforce_kernel_identity=False` 潜在；S6 launcher TOCTOU。**S10/packaged 桥守护 + CUI 目录同源已补（单测）；packaged 真机活测 BLOCKED(packaged_live)**。
> - **2026-12-04 追补 · EurekaAuxServices 已统一为委托守护（组 lead 同一 task_id 续接）**：Cherry 主进程 aux 启动器不再直接 spawn `ui/serve.py` / `u0_cui_producer`，改 spawn 守护 launcher（幂等）；CUI dev 共享 `modules/模块0_核适配层/data/cui`；`dispose()` no-kill（随核退出由守护负责）。证据：vitest 10 passed + RED 5 failed（变异测试）；残余见 `.eureka/specs/hsg-cui-guardian/checklist.md`。
> - **接续入口**：人类授权 `EurekaAuxServices` 写面 → 组 lead 同一 task_id 集成 → MDLT/live → 最终验收。

---

## 2026-12-04 · prewarm 暖机加速（主线程 G2）

> **G2**：全局锚点同步。人类指令「优化 prewarm 机制、加速暖机」；范围裁决 C（并行化 + 深挖核/桥冷启链），后续 [V] 批准 ① kernel shard 并行 / ② bridge `/healthz` 解耦（反转 R-4-b）/ ③ guardian 泄漏修复。变更档 = `.trae/documents/20261204_模块0_prewarm暖机加速.md`（§五–§六 实际结果）。阶段大状态与首屏七字段未变。

- **变更（5 个产品文件 + 3 个测试）**：
  - `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts`：`runPrewarmPhase` kernel/bridge 串行→`Promise.allSettled` 并发（错误/取消/blocked/degraded/下游 skip 语义保持）。
  - `modules/模块i_EurekaProkaryon/aep/pool.py`：7 shard 串行 spawn→并发（锁粒度重构、资源门 avail≤6144 降串行、并发上限、失败 shutdown、`spawn_timings_ms`）。
  - `modules/模块0_核适配层/u0_http_bridge.py`：`/healthz` 不再 warming 有界等待，立即 200 + `prewarm` 块（`prewarm_incomplete` 仍可观测）；**反转 2026-11-26 R-4-b**（理由：闸门 1800ms < 实际预热 ~2250ms，每次走满只净增 1.8s；engage 在 prewarm_done 后 ~78s）。
  - `cherry-studio-v1.9/src/main/services/KernelRuntimeProvider.ts`：冷启 argv 显式 `--guard-path`/`--lease`，修复全隔离 prewarm guardian 写 root 记录、stop 清不到的泄漏。
  - 测试：`EurekaRuntimeManager.test.ts`（22 passed）、`aep/test_pool_concurrent_spawn.py`（5 passed）、`test_w2_healthz_prewarm_decouple.py`（5 passed）、`KernelRuntimeProvider.test.ts`（12 passed）。组内通道 A：42 + 5 + 35 passed；typecheck 改动文件零错误（预存在 `traceAggregator.ts(308)` 等无关）。
- **独立验证（同验证叶盲测，offset 236 full 隔离）**：
  - 并发化（第一波）：冷机 n=3 total p50 **8332ms**、kernel p50 8290、bridge p50 6387、overlap 3/3；vs 串行基线 p50 ~13.5s（−38%）。
  - 三项叠加（噪声窗终验）：冷机 n=3 total p50 **7469ms**（kernel p50 7440 / bridge p50 4828–5123）、overlap 3/3、无 resource_gate/degraded/skipped；W2 bridge 就绪 −1.3~1.6s（≈−20~25%）；W3 stop 后无 respawn、次轮真冷启、root guard 未被占用。
  - **静默窗复测（第五波，offset 236）**：冷机 n=3 total p50 **6930ms**（q1/q2/q3 = 8406/6310/6930）、kernel p50 **6900ms**（best 6285）、bridge p50 5027、overlap 3/3、无 gate/degraded/skipped；结构并发 **peak_shards=7、7 shard 首见 spread 0ms**。
  - **MDLT 正式案卷（第六波，单次 RSS 例外）**：`prewarm_timing` v1.0.0 冷机 **3/3 PASS**（adapter verdict=PASS；manifest P0–P3 独立复判 PASS）；total p50 **6818ms**、kernel p50 **6802**、bridge p50 **4836**、overlap 3/3、无 gate/degraded/skipped、orphans/residual []。
  - **净结果：冷机 prewarm ~14.3–15.0s → ~6.8s（约 −54%）**；暖机共享面 UP/旧 Python 未重启，未做独立暖测（BLOCKED）。
- **§4.16 单次例外留痕**：`rss_limit_mb=4096`｜`approval_ref=human-20261204-mdlt-rss-4096`｜授权 2026-12-04「授权。做」（单次，非永久）；实际峰值 child_tree **2594.8MB** / adapter 36.1MB < 4096（余量 1501.2MB）；仅本 `prewarm_timing` 冷机 case，不外推。
- **未闭合/残差**：
  - **W1 收益前提不成立（非代码缺陷）**：并发已实现且结构可证（7 shard <100ms 全现），但静默窗/MDLT kernel wall p50 **6802–6900ms**（vs 噪声 7440 −7%；vs pre-W1 8290 −17%），**未复现「3–4s」**；主导成本不在 shard spawn 串行，而在 `wait_ready` 全 shard `/healthz` 可服务 / per-shard import / provider init / 冷 FS。建议后续剖析 `pool.wait_ready` 并把 `spawn_timings_ms` 暴露到 `/healthz`。
  - **MDLT harness 时序**：首跑 case_1 触 `STALL no_heartbeat:30s`（measure 脚本只在起/止写 progress）；处置 = adapter `--stall-s` 100（<case 115），未关 stall、未改墙/证据/manifest 门；建议 measure 脚本周期 heartbeat（结构改进）。
  - W2 死代码 `_HEALTHZ_PREWARM_MAX_MS`/`_BRIDGE_PREWARM_KICKED`/`_mark_prewarm_kicked` 暂留（窄区段限制），建议后续清理。
  - 环境噪声：验证窗口有其他支线改 `modules/模块0_核适配层/*`、`start_dev.py`、`EurekaAuxServices.ts`；三被测文件内容稳定；共享核 23336/桥 8770 全程未触。
- **人类活测（真实 restart，2026-12-04 22:47）**：按授权停旧共享核/guard（18008/13200）并清残留 shard，用 bat 默认路径重启（chatbox+prebuilt+prewarm）；真实 runtime `main@20261204T144713Z-34960`：bridge **2.80s** / kernel **5.93s** / prewarm_done **5.93s**，无 degraded/blocked；`start_dev status=degraded` 为已知 prebuilt 跟踪假阴性（端口 owner 核对不可用），非产品失败。通道 B 正式案卷 = PASS（仅本 `prewarm_timing` 冷机 case）；**人类 2026-12-04「收口签收」**。
- **task_id**：中层 `ses_dbf0ce692ffePAuvsrMiLxsSlA`；叶 A `ses_dbf0a4ddfffe0rLNPH57UgY0sk`；叶 K `ses_dbf0a4caaffeepS2sgc8aPXz6Z`；W1 `ses_dbedeba32ffeANk65kE075HrDH`；W2 `ses_dbede7846ffeB2q3YPek5XIeX0`；W3 `ses_dbede77beffeI7M02q9LjlR7WF`；独立验证 `ses_dbefa8b81ffejg7a0k7bZH3i5r`。
- **证据**：`test_reports/prewarm_opt/{GROUP_REPORT*.md,verify/wave4/**,verify/wave5/**,mdlt/**}`；MDLT 案卷 `.opencode/skills/mdlt-machinery/references/{recipes.yaml,manifests/prewarm_timing.md}`；变更档同前。
- **接续入口**：本轮已收口（人类 2026-12-04 签收；应用已用新代码重启并 prewarm_done 5.93s）；W1 `pool.wait_ready` 深化为可选后续（不阻塞本轮闭合）。

---

## 2026-12-04 · f48 GUI 托盘感知与退出治理（执行中；主线程 G2）

> 人类 2026-12-04 `[V1/V2/V3]` 批准冻结进入执行；f48 = 支线编号。四锚已 Homura 固定：`.eureka/.anchors/specs/f48-gui-tray-lifecycle/`（gen1/v1，五文件 sha256 MATCH）。变更档 = `.trae/documents/20261204_模块0_f48GUI托盘感知与退出治理.md` + W1–W4.1 分档；写面组 = `cherry-write-surface.md` **AA**。

- **已完成（代码 + 通道 A 单测 + 红先证两跑，非全局闭合）**：W1 A1/B1/C1/C3/E3、W2 A2/C2/E2、W3 B2/E1、W4 D1/C4、W4.1 三条集成缺口（census `verifyShellIdentity`、TUI→控制端点同源、X→hideAll）。回归 ~170 passed；IpcChannel `.ts/.js` 388 键对齐；静态审计无按名 kill；test-hook 由 `EUREKA_TEST_HOOKS=1` 门控。
- **未闭合（显式）**：① 通道 B（MDLT live）FC6/7/8/10 等端到端未跑（单/多/SI 退出、TUI `/quit` 两路、隐藏/展开、确认框）；② 共享 opencode 4096 精确停止入口未核实 → `BLOCKED`（V2，不按名兜底）；③ before-quit 退出编排 fire-and-forget 时序待 live 确认；④ 人类活测（观感/体感/最终签收）未发生。
- **接续入口**：MDLT live（经 `test_entry_adapter.py`，§4.13）→ 人类活测 → 关闭 G2。**f48 全局 = 未闭合，不宣称闭合。**

### 2026-12-04 增补 · f48 清场 + 品牌托盘图标 + A1 健康感知修复（主线程 G2）

- **清场（人类授权「杀干净」）**：旧 dev-default / dev-268 + 新 dev-default 栈 + 孤儿 aep shard + `electron-vite build` 全部精确清理 → **0 eureka 进程、23333/23336/8770/8779 等全 free、avail≈17GB**。
- **托盘图标品牌化**：W2 纯色块（159/160B）→ 品牌 **Sliced-E mark**（`模块11_品牌资产/brand_assets/mark_16.svg`，只读消费）渲染为橙/灰两态（32×32 RGBA、非纯色；橙 ember `#C2410C`+点 `#F5A623`，灰中性灰）。`cherry-studio-v1.9/build/tray_icon_eureka_{orange,gray}.png`（381/376B）；TrayService 映射未改。证据 `test_reports/gui-tray-lifecycle/fc1/brand_tray/`。
- **A1 健康感知缺陷（live 抓出并修）**：原只读 `EurekaRuntimeManager.handles`，start_dev 实例 idle→handles 空→误判 gray（实际 healthz 200）。修复：base URL 优先级 handles→env→runtime_ports/sidecar→portSpectrum，缺失=unreachable。单测 23 passed（RED 反事实先红）。
- **live 重验**：隔离实例 dev-321（新代码）`getHealth` = **orange / kernelReachable=true / bridgeReachable=true**（与 200 一致）；`start_dev --self-iteration --stop` 后**零残留**（7 口全 free、共享端口前后不变、OFFSET 释放）。证据 `.../fc1/a1fix/`。
- **本轮 task_id**：brand_tray `ses_dbf06b794ffekf1Mxvroewzw24`；live smoke `ses_dbefe47a5ffeNjzQtbRoNPDFd4`；A1 fix+重验 `ses_dbef0d299ffecZl3a0PXy0TpGT`。
- **仍未闭合**：FC2 多实例多 tray live、FC6/7/8 全杀编排 live（单/多/SI 决策端到端）、FC10 TUI 两路 live、人类视觉验收；4096 legacy BLOCKED；`mode=false` 生命周期观察。

### 2026-12-04 增补 · f48 二次确认（红队/孤儿/泄露）+ aep shard 孤儿根治（主线程 G2）

- **二次确认（A 通道）**：vitest 14 文件 **134 passed / 15 skipped / 0 failed**；cargo 459 passed / 1 既有无关 cjk 失败。
- **孤儿/泄露 live（idle 3 起停循环）**：每轮孤儿=0、端口全释放、avail 回落恢复；红队边缘（重复 stop / 不存在 tag / 启动中并发 stop / stale dead-PID / 4096 absent / 无按名 kill）全 PASS（多实例共享保护=单元 PASS，live BLOCKED 因外部占用）。
- **确认孤儿泄露（诚实纠正）**：实测抓到 **9 个死父 `aep.shard_worker`**（已清）。根因 = `aep/pool.py` 普通 `Popen`（无 Job/进程组），仅 `pool.shutdown()` 优雅退出才 reap；核被强杀/崩溃时 Windows 子进程不随父死 → 孤儿。idle 循环不激发 shard，故 P2 漏判。
- **A+B 根治（人类授权）**：**B** 核内新增 `aep/job_object.py`（`KILL_ON_JOB_CLOSE`）+ `pool.py` spawn 后 assign + `server.py` atexit/SIGINT/SIGTERM 兜底；**A** `start_dev.py --stop` 增 `sweep_dead_parent_aep_shards()`（仅死父才杀，活父不动，`--json.swept_orphan_shards`）。
- **红队 live 验证（关键）**：真实 `session/server.py` 起 7 个真实 shard → `taskkill /PID <server> /F`（非 /T）→ **7/7 shard 随死**；反事实（无 job）父被杀后子存活=判据能红；A 侧真实 `--stop` 扫死父 shard、活父子保留。通道 A 6+5+24+2 passed。
- **本轮 task_id**：redteam `ses_dbed30739ffeZHtfOLxjiKAtm1`（P1 叶 `ses_dbecf3bf1ffehRQZHH1FVf01pj`）；orphan-fix lead `ses_dbeb57efdffeVGa2JkmGiItlAX`（B `ses_dbeb119cbffe6TDp17neR3I7ey` / A `ses_dbeb0ee8fffePU7eggmxbQTayV` / V `ses_dbea33c32ffemregvDT7aTIPao`）。变更档 = `.trae/documents/20261204_模块0_aep-shard孤儿泄露根治.md`；证据 `test_reports/gui-tray-lifecycle/{redteam,orphan-fix}/`。
- **残余（诚实）**：Job Object Windows-only（非 Windows no-op）；job 嵌套走 BREAKAWAY_OK 降级；assign 失败仅降级计数；sweep 为机器级死父扫描；V 为红队脚本化 live，**未注册 MDLT recipe，不构成 §4.13 正式 MDLT 证据**；外部并行测试仍 churn 共享面。**FC2/FC6-8/FC10 live、4096 legacy BLOCKED、人类视觉验收仍未闭合；f48 全局 = 未闭合。**

## 2026-12-04 增补 · 星轨 chatbox 托管修复（主线程 G2）

> **G2**：修正 bat 默认 `EUREKA_TARGET=chatbox` 不托管 HSG 导致的『锚点星轨 UI 打不开』；属启动编排修复，阶段大状态与首屏七字段未变。变更档 = `.trae/documents/20261204_模块0_星轨chatbox托管修复.md`；修复叶 task_id = `ses_dbf8dd8acffeJ9SWHOFBCaQkCw`；产品化评估叶 task_id = `ses_dbf8dcbd9ffeyJBFUz6t2PWnYQ`。

- **现象/分诊（用户确认）**：bat 启动后点右上角『锚点星轨』= 点了没打开/提示未启动/白屏。**非整体程序问题，非星轨页面代码问题**；根因 = `start_dev.py` 的 `_startup_chatbox` 明确不启 HSG，实测 8779 FREE、`start_dev_state.json` `hsg={}`。
- **修复**：`start_dev.py` 新增 `_ensure_chatbox_hsg(state, tag, bridge_port)`，`_startup_chatbox` 在 dispatch 渲染层前调用；复用 `ensure_hsg_start` / `finalize_hsg`，`finalize` 放 daemon 后台，**chatbox_ready 不等待 HSG**（保 f43 J1）。
- **证据**：`tests/test_start_dev_chatbox_hsg.py` 7 passed（红先证 7 failed → GREEN）；`py_compile` OK；主线程独立 live：helper 在 8779 实起 HSG（pid 23980）→ `/api/summary` 200（135/19/116）、`/` 200，随后按自有 PID 精确清理、8779 复 FREE。
- **产品化（用户问『编译后是否仍有』）**：**仍会有**——packaged 无 HSG 启动器（`src/main` 无 `serve.py` / `8779` 启动代码，仅 `BridgeProcessManager`）；`start_dev.py` 不随包；`serve.py` 依赖仓库根 `parents[3]`。缺口 G-H1..G-H6 → **归入 F44-E 打包波（当前 defer）**，本批未改打包。
- **右上角 eureka 启闭**：非独立缺陷——`EurekaModeControlService` 桥未就绪已有 pending 处理（`:238-243`，`flushPendingModeControl` 桥就绪后补发）；星轨缺失是 HSG 服务链路独立问题。
- **未闭合/残余**：packaged HSG 托管 + 模块13 随包路径适配（F44-E）；HSG 失败时 HsgEntry 文案仍指向 `serve.py`（观感）；本批未重启用户在建实例（需重跑 bat 生效）。

## 2026-12-04 增补 · Madoka 子部分启动器（HSG + 崔判官）与随包（主线程 G2）

> **G2**：按人类指令「cui/hsg 是 madoka 子部分；madoka 全量启动时应一起拉起；打包必须齐」——新增主进程 aux 启动器、补随包清单、体检 blackbox。阶段大状态未变；首屏七字段保持原值（属启动编排/随包修复）。变更档 = `.trae/documents/20261204_模块0_madoka子部分HSG与崔判官启动.md`、`.trae/documents/20261204_模块0_崔判官随包清单修复.md`。

- **根因（已证）**：不是 eureka 按钮问题，是**启动器/运行时 bundle 不完整**——`EurekaRuntimeManager` 步骤集只有 kernel/bridge/api/models/agent/activation/governance，无 hsg/cui；`index.ts` 只注入 kernel/bridge；`src/main` 无 HSG/CUI 启动代码；dev chatbox 早退跳过 CUI；packaged 无 HSG/CUI 启动方。
- **修复**：新增 `cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts`（HSG attach-or-spawn + 崔判官 CUI spawn；dev=projectRoot/modules+python，packaged=runtimeRoot/modules+bundled python；`--workspace=projectRoot`、`--baseline-prefix` 同源 start_dev；best-effort 不阻断 eureka ready；dispose 仅杀 owned）。接线 `index.ts`：prewarm 桥就绪 / engage 首 prompt 成功 / packaged 桥 boot → ensure；will-quit dispose。**未改** `EurekaRuntimeManager` 状态机。
- **随包**：`before-pack.js RUNTIME_MODULES` 补 `模块14_崔判官系统`（:181）；`runtimeModuleFilter` 精确排除 `模块14/cui/native/target/`（~115.76MB 构筑中间产物），保留 `.pyd`/`.py`；`packaging_plan.md`/`runtime_architecture.md` 清单补 14。模块14 随包体积 129.41MB → ≈4.97MB。
- **验证（主线程独立复核）**：`EurekaAuxServices` vitest **10 passed**（RED→GREEN；dev/packaged 参数、attach、幂等、dispose owned、baseline-prefix、失败只 WARN）；`tests/test_before_pack_runtime_modules.py` **4 passed**；`node --check before-pack.js` rc=0。
- **Blackbox 体检**：**集群树 UI 监听已存在**（`modules/模块10.../src/ui/clusterTreeProbe.ts` + `blackboxHostClusterTreeWiring.test.ts`、`rendererReporter.clusterTree.test.ts`）；**HSG / 崔判官 无探针**（`probesRegistry.ts` 仅 N1–N7/KRL-HEALTH/WCH-HEARTBEAT/BRG-*-ERRSEM；chain 仅 APP/KRL/BRG/RND/WCH）。加 HSG/CUI 探针属 `public/schema/blackbox/` 冻结契约变更 → 走 **s0601**（人类裁决 + Geass）。**契约已由 Geass 落盘 1.4.0（probes 13、schema 0 errors）；模块10 投影+dist、cherry CUI internal handler 已落并测试通过（registry.contract 15/15、cuiHandler 7/7）；prebuilt 已重建（out/main 含 EurekaAuxServices / HSG-HEALTH / CUI-PRODUCER / makeCuiHandler）。**已收口（2026-12-04）**：改为把 HSG/CUI 作为 `moduleMatrix` 两个 cell（`unitId` 枚举由 Geass 扩到 snapshot 1.10.0）；编排从 `HSG-HEALTH`/`CUI-PRODUCER` 探针结果填充（缺→UNKNOWN、不伪造 ACTIVE；CUI 的 lastActivity 由 `ageMs` 反推，HSG liveness 不冒充活动）；**面板 areaD 与 `export.ts` 遍历 cells 自动显示“活没活”**；lexicon 补两条短语；运行时 schemaVersion 对齐 1.10.0。**module10 全量 433 passed / cherry blackbox 130 passed / prebuilt 重建 rc=0（out 20:42 含 HSG/CUI cells）**。task_id：module10 投影 `ses_dbf0fb76effeaHawJqF2Xrf3RQ`；cherry CUI handler `ses_dbf0f9eddffe3TxyASFUj8GShD`；moduleMatrix `ses_dbf00979fffesY3wx94sYNwKvx`；测试收口 `ses_dbefb0ebdffew2O19wn2557830` / `ses_dbef55e4cffe7aHZFyGf3dHr4H`；Geass `ses_dbf050a9dffe6tG5NpKfCa406F`。**
- **残余**：packaged 真机未验证（F44-E defer）；HSG foreign_bridge 归属判别未实现；blackbox HSG/CUI 探针待 s0601；纯 chatbox 下 prewarm 默认会提前拉起 HSG/CUI（性能换就绪，可后续按 prewarm 策略调）。
- **task_id**：audit `ses_dbf6ca451ffeyscAZ2Ha95W6qe`；随包 `ses_dbf6c945affe99eoMRhkCx9kYc`；aux `ses_dbf22755fffezIybHBq1iYV45N`；打包过滤 `ses_dbf2266afffeWIUmMYXCz9mDbs`。

## 2026-12-04 增补 · 核启动路径文档对齐（主线程 G2=N/A）

> **G2=N/A**：本次仅对齐根级文档中的默认核叙述（Prokaryon 默认 / opencode legacy），未改产品代码、契约、运行配置或阶段状态，首屏七字段保持原值。变更档 = `.trae/documents/20261204_模块0_核启动路径文档对齐.md`。

- **事实核对**：`start_dev.py` 默认 `--kernel-backend prokaryon`（`resolve_kernel_backend` 默认 `prokaryon`；端口 23336 / `GET /healthz`）；opencode 仅 `--kernel-backend opencode` / `--legacy-kernel`（canonical 4096 + lease/guard）。README §三 / AGENTS §4.4 旧称「`opencode serve` 唯一核启动方式」= 属实漂移。
- **修正**：AGENTS §4.4（Prokaryon 默认 + opencode legacy）、§5.2 U0、§4.2 资产行；README 简介/§三/§四；STARTUP §一/§二/§四/§五/§六；EVALUATION 冲突段更新为已对齐。
- **边界**：历史留痕（`.trae/documents/` 旧档、`ANCHORSHISTORY.md`、`.eureka/.anchors/` 归档）不改写；`opencode/` 参考资产边界保留（标注 legacy）。
- **验证**：活动文档残留检索 `OpenCode 是唯一` / `唯一核启动` = 0，`opencode serve` 仅剩 legacy/历史语境；改前快照 `test_reports/doc_alignment_20261204/pre/`。
- **未闭合**：无新增；本次为文档对齐，未运行测试（非代码变更）。

---

## 2026-12-04 设置页语义与视觉精简（Eureka / Eureka Prokaryon）

> 用户反馈：Eureka 页中英混排、Prokaryon 上下视觉不统一、设置项缺乏必要解释。裁决 = 语义保留 + 折叠收敛（专名保留、每项一句解释、内部/低频项进折叠、删无信息文字）。

- **Eureka 页**：统一中文；工程根 / 搜索与文件常显；scope / global root / migration / mask / 初始化 / 迁移选择收进默认折叠「高级（初始化与迁移）」；`initialized` 改只读；删除 `decision projection` 与 `status:` 原值输出。
- **Eureka Prokaryon 外壳**：标题 + 一句说明 +「连接」分组（端口 / 应用 / 刷新 / 独立窗口）；iframe 改 `?embed=1&theme=<light|dark>`，嵌入态隐藏内页重复大标题并统一主题。
- **Prokaryon 内页**：中文 + 每项解释；扩缩模式常显，自适应细参进默认折叠「高级参数」；遥测进默认折叠「运行状态（只读）」；删除端点调试 footer。
- **i18n**：三语 `settings.eureka.*` / `settings.prokaryon.*` 结构一致、canonical 排序；专名原样保留。
- **验证**：renderer-browser 两文件 22 passed；模块 `ui` pytest 9 passed；三语 key parity PASS（独立复核叶两次）。
- **第二轮（用户反馈）**：Eureka 探测 pairs / 迁移对话框残留英文已中文化（`EurekaProbeButton` / `EurekaMigrationDialog` 接 `settings.eureka.probe.*` / `migration.*`）；Prokaryon iframe 改 `calc(100vh - 280px)` + `minHeight 320`/`maxHeight 720`，CSS 非激活面板 `display:none`、手动参数前移，修复溢出。独立复核：renderer-browser 4 文件 **32 passed**、模块 pytest **10 passed**、三语 parity PASS。
- **第三轮（用户反馈「下方直接白了」）**：iframe 改 `flex:1 + height:100%` 填满剩余高度（去掉 calc/maxHeight）；外壳分组 `background:transparent / border:none / marginBottom:0`；内页 `html`/`body.embed` 透明，空白与外层设置背景融合。独立复核：renderer-browser 4 文件 **32 passed**、模块 pytest **11 passed**；Playwright 实测透明背景与 manual/adaptive 显隐均正确。
- **变更档**：`.trae/documents/20261204_模块0_设置页语义与视觉精简.md`。**未闭合**：真机观感（布局 / 配色 / 折叠手感 / 嵌入态视觉）留人类验收。

---

## 2026-12-04 增补 · 本地 provider 在 eureka 态不可用修复（主线程 G2）

> 用户报：未配置额外标准 provider 时，chatbox 态本地降级 qwen 正常，eureka 态发本地 qwen 无响应；并追问是否所有本地回环部署都中招、核是否未考虑用户本地部署。人类授权：修好本地试用模型+eureka 使用，根治用户本地部署核缺陷，契约问题全部授权，重启授权。

- **缺陷 A（bundled 本地兜底）根因**：Cherry 按 `EUREKA_INSTANCE_TAG=dev-default` 写 sidecar；kernel_guardian 对核 env 剔除 `INSTANCE_ENV_KEYS`（含 tag），核 `local_model_sidecar.sidecar_path` 回落 `default` → 读不到 sidecar → 不注入 `EUREKA_LOCAL_PORT` → `provider_contract_base_missing`（truth 会话 `ses_z22qocw6ctylhutp3l76mhw2`）。修复：`start_dev.py` 按 tag 解析 sidecar 绝对路径并经 guardian `--env EUREKA_LOCAL_MODEL_SIDECAR` 下发（真实调用点传 tag；含 default 回落防御）。单测 24 passed；独立 E2E RED/GREEN PASS。
- **缺陷 B（用户自配 provider）根因**：prokaryon 核只从静态 `provider_contract.json` 解析；`syncKernelProvider` 只写旧核 opencode.json；`u0_provider_catalog` 无生产调用方 ⇒ 任意非契约 provider（含本地回环 ollama/lmstudio/vLLM）→ `provider_contract_provider_missing`。**回环 IP 本身不是缺陷**（隔离 E2E 已证核可调 loopback）。修复：新增 `prokaryonProviderContract.ts`，`syncKernelProvider` 在 prokaryon 后端把当前绑定 provider 合并进核契约（`Cherry-<id>`；本地/keyless 用 `EUREKA_LOCAL_API_KEY` dummy；远端带 key 跳过+WARN；保留 deepseek/eureka-local 占位符；原子写+幂等）。单测 15 + 回归 39 passed；独立 E2E（`Cherry-localtest`→真实 llama）PASS。
- **激活（受控重启）**：停 dev（34396/4360）+ 停 guardian（30240/27616）→ 以 `--target chatbox --renderer prebuilt` 重启（electron 18908）→ 按 Electron cold-start env/argv 复刻拉起核 20720；核 env 含 `EUREKA_LOCAL_MODEL_SIDECAR`、无 tag/port；真实 local-chat 回合经 `Cherry-eureka-local` → `run_completed`/http200/350ms/有文本。**live PASS**。
- **证据**：`test_reports/local_sidecar_fix/20261204_154620/`、`test_reports/local_sidecar_fix/20261204_161421_userprov/`；变更档 `.trae/documents/20261204_模块0_本地provider核契约覆盖修复.md`（含 file:line + 台账）。
- **残余**：远端带 key（非 deepseek）受核 env 注入限制（跳过+WARN）；**语义边界**：用户自配本地 provider 被识别为标准 provider 后走满血注入（非纯对话旁路），小上下文模型仍可能因 system 过大失败——是否对本地 provider 也自动降级为纯对话属策略决策，待人类裁决；与 f45 V2 单写者的对齐登记；契约坏 JSON 起新写的加固可选；其他分支 shard 孤儿未触碰。
- **2026-12-04 18:20 追补（provider key 热更新 H1）**：用户意图 = 改 key/新 provider 无需重启即生效。已实现：核 `ProviderRunnerPool` 按 `EUREKA_PROVIDER_KEYS_PATH` 文件 `mtime+size` 热读 key overlay（`provider_runner_pool.py`），app `syncProkaryonProviderKeys` 每次 invoke 原子写覆盖文件；`model_credential_missing` 明确映射（`kernelCredentialErrors.ts`），不再伪装成内核超时。单测：核 18 passed（含 RED/GREEN）+ app 40 passed + start_dev 10 passed；`out/main` 已重建。**live 隔离 PASS**：核 env 无 DEEPSEEK、key 仅来自文件 → S1 通 / S2 改 bogus 即 `model_http_550` / S3 恢复即通（`test_reports/local_sidecar_fix/20261204_172500_providerkey/hot_key_result.json`）。**待激活**：运行中 `dev-268`（核 4416/electron 27088 均为 17:39–17:40 旧代码）需一次性重启加载新代码；此后改设置即热生效。任务：实施叶 `ses_dbf938dd1ffeQyzoEkUU335dYC`、复核 `ses_dbf7fc1b0ffebDhBuLpAJbiLNo`；变更档 `.trae/documents/20261204_模块0_provider-key热更新.md`。
- **2026-12-04 18:50 追补（清除 `Cherry-` 前缀残留）**：用户「清干净」。已改：prokaryon 会话 providerID 用原生 `deepseek`/`eureka-local`（`EurekaAgentService`/`prokaryonProviderContract`）；`OpenCodeKernelManager.buildKernelProviderConfig` legacy key 也改原生；`kernel_guardian`/`shard_worker` 默认 model_ref → `deepseek/...`；静态 `provider_contract.json` 删 `Cherry-*` 重复条目（现仅 `deepseek`/`eureka-local`）；Homura/Geass/GN-004 配置 model → 原生；`start_dev` read/seed 原生优先+legacy 回退；`eurekaDegradedToolAudit` 识别双形态。保留：历史 `capability_ledger.jsonl`、测试 fixtures、兼容读取（`Cherry-` 回退/清理判据）。测试：pytest 全绿、vitest 74 passed、typecheck 本档 0 错误；`out/main` 已重建。任务：providerID 叶 `ses_dbf6aa5aeffeqsPXxHuNWPFJCv`、清除叶 `ses_dbf21f863ffeYQ9iT10OWikQVk`；变更档 `.trae/documents/20261204_模块0_去除provider-cherry前缀.md`、`20261204_模块0_清除Cherry前缀残留.md`。**待激活**：运行中 dev-default(23336)/dev-268(23604) 为旧代码，重启一次后契约与 UI 均原生；旧 app 在重启前会把自身 `Cherry-` 条目写回契约（自洽不坏）。
- **G2**：本增补即全局锚点同步；S5 W1 阶段大状态未变。

## 2026-12-03 增补 · provider 契约正式化 + 本地纯对话降级（主线程 G2）

> 用户报 TurnConvergenceError（90s 回合受理超时）+ 本地小模型兜底不工作。根因 = 核会话 model 裸 `deepseek:deepseek-flash`，而 prokaryon `provider_contract.json` 只有 `Cherry-deepseek` → 核在调模型前 `provider_contract_provider_missing` 立即 failed、0 token → renderer 哨兵 D_ack 90s 收敛。deepseek 与本地「同构」皆因此。用户裁决：provider 正式化（去 Cherry- 正式名）；本地兜底 = 独立纯对话（零 eureka 注入），仅「无任何可用 provider」时强制降级 + 强提示 + 冻结 eureka 入口，API 故障绝不静默降级。

- **契约正式化（PASS；GN-004 独立核验 `ses_dc4496494ffedRdyyO3gPLx1Si`）**：`modules/模块i_EurekaProkaryon/contracts/provider_contract.json` 新增裸名 `deepseek`/`eureka-local`（`${EUREKA_LOCAL_PORT}` 运行时展开），保留 `Cherry-*` 过渡别名；契约热加载（mtime+size）。deepseek E2E `run_completed`（truth DB 坐实）。共享核 23336/桥 8770 未触碰。
- **本地纯对话降级（隔离 dev-312 live PASS）**：核 `local-chat` agent 零注入（system_count=0 / no tools；对照 eureka 88062）；Cherry 降级判定（仅无 provider）+ UI 冻结 eureka 入口 + 常驻提示「本地试用模型不支持任何 eureka 功能」+ TUI 提示；本地端口 sidecar 接线；首启（无 reload）自动冻结修复（共享 store + 有界轮询，红先证 RED 2 failed→GREEN 25 passed）。
- **dev-268 最终验证（PASS）**：重启加载最终代码后 deepseek 正常态「正常在线」`terminal_reason=completed` ≈1302ms，`TurnConvergence` 日志 0 命中，无降级横幅。
- **证据/变更档**：`.trae/documents/20261203_模块i_provider契约正式化与本地兜底.md`、`.trae/documents/20261203_模块0_本地纯对话降级模式.md`；证据 `test_reports/instances/dev-268/{provider_fix,local_chat_e2e,local_chat_live,final_restart_20261203_2255}/`。
- **残余（不阻塞）**：f34 守卫未重新武装（重启前 `resource_guard: avail<6144` 自停 + 陈旧锁，本轮 `--no-f34-guard`）；TUI 命令级全禁未做（仅常驻提示）；`Cherry-*` 过渡别名待共享核迁移后清理；首启降级已在 dev-312 覆盖、dev-268 有 provider 正常态未重复模拟。
- **G2**：本增补即全局锚点同步；阶段大状态未变。

## 2026-12-03 增补 · WCEA 实验（主线程；非产品变更）

> 目的：回答“Windows + 中文环境下 agent 工具/命令失败率基线，及一句环境提示的效应”。设计/记录 = `.trae/documents/20261203_模块0_Windows提示词消融实验.md`；原始数据/分析 = `test_reports/wcea_20261203/`。

- **设计**：2 臂配对消融（A 原生 / B 追加“本机是 Windows 系统，且为中文系统”）；deepseek-flash，T=0.7；160 instances/臂，316 completed run，1043 calls；预注册冻结 SHA256 `bc02570a…365d7`；4 BLOCKED（1.25%，不进主分母）。
- **主结果**：call-level 硬失败 A 23.35%（120/514）→ B 18.34%（97/529），绝对差 **−5.01pp**，聚类 bootstrap 95% CI [−7.72,−2.46]，置换 p=0.0009；task-level any-fail 67.31%→50.64%（−16.67pp，p=4.23e-5）；≥1 重试 67.31%→47.44%（−19.87pp，p=1.64e-6）；task success 96.15%→97.44%（+1.28pp，p=0.754，近天花板，未检出）。独立复核（叶 D 盲复算）点估计一致。
- **边界**：mini-harness ≠ eureka runtime；f38-b 空窗主因是 prokaryon 30s lease（另案）；单模型/单温度/合成任务。本会话 bash 工具描述已写 Windows PowerShell 5.1——真实系统若已含 OS 信息，系统提示可能冗余；写入前应检查真实 system prompt / tool schema，并优先在 lease 修复后的真实 runtime 做 A/B。
- **状态**：实验层证据已收口；**不宣称 f38-b 闭合，不改变产品状态**；是否把提示写入产品 system prompt = 人类决策。

---

## 2026-12-03 增补 · f46 系统环境提示（已闭合（最终））

> 人类指令：eurekaagent 启动后检测 OS/中文，每请求 system 末尾追加“本系统属于 ... 系统，是...系统”。规划权威副本 = `.eureka/.anchors/specs/f46-system-env-hint/`（**v5/gen5**，Homura 固定；v1–v4 归档）；源草案 = `.eureka/specs/f46-system-env-hint/`。设计记录含 WCEA 预实验、20B token 外推、人类实践动机。

- **裁决**：V1 `eureka+subagents`（治理三族不注入，`all` 留扩展）；V2 默认 on；V3 两者未知不注入；V4 仅启动日志；V5 接受 mac/linux 真机残余 + 后续真机批。
- **GN-004**：第一/第二轮 HARD_BLOCK（门序/MIS/图例）已修；第三轮 `ses_dc6d8e7d6ffe07DYD4q7QPschi` = CAUTION（无 HARD）；**最终 `ses_dc4811e5effeZPAyP16AWQ7qtw` = CAUTION（无 HARD）**；人类 2026-12-03 授权“无硬阻断后收口闭合”。
- **实现**：`session/system_env_hint.py` + `config.py`/`prompt_assembly.py`/`server.py`/`conftest.py` + 4 测试；FC1–FC13 已闭合（最终）；写面审计 changed 4 / added 5 / missing 0，public 全树 0 变化。
- **双通道证据**：通道 A 新测 88 passed、f45 off 回归 29 passed、红先证 RED/GREEN；通道 B in-process 真实 prokaryon + **真实 HTTP 全栈** PASS（adapter PASS，3.1s，orphans 0）；Windows live 启动日志 `os=windows chinese=True`；独立复核 5/5 PASS（`INDEPENDENT_VERIFY.md`）。
- **Homura 固定**：v5/gen5；五文件 sha256 MATCH；v1–v4 归档；变更档 = `.trae/documents/20261203_模块0_系统环境提示.md`。
- **可接受残余**：macOS/Linux 真机未验（V5 接受残余 + 后续真机批）；真实 DeepSeek 行为未作证据（本地 capture provider）；上一轮实现叶 task_id 未记录（主线程台账标缺失，不伪造）。
- **边界**：不改 `public/`；不改 f38-b lease；真实工具描述若已含 OS，系统提示增量可能小于预实验 5pp。

---

## 2026-12-03 增补 · F34 产品接线落地（主线程 G2）

> 人类 2026-12-02 指令「全面接线、端到端落地、全面测试，直至可宣称产品接线落地」；人类 2026-12-02 [V]：A3 宿主 / B1 适配 / C1 JobObject / D1 exemption（单次+命令指纹、双墙）/ E1 语义卡死不判；公开契约 2.2.0 批准落盘。四锚 = `.trae/specs/f34-product-wiring/`；最终报告 = `test_reports/f34_product_wiring/FINAL_REPORT.md`。

- **已落地并独立验证**：F34 守卫独立宿主/`--watch`/单例锁、`start_dev.ensure_hang_guard`（默认 on、`--require` fail-loud、full 隔离）；prokaryon inventory/parentID 建树/缺失面空集/V2 terminate（requester）/202→idle/SSE ready 语义；JobObject 命令树 + `bash_kills.jsonl`；`time_wall_grant` + `governance_submit(exemption)` + consumer/madoka；核 `/session/status` 权威 busy 修复；守卫 kill→supervisor 重启。
- **证据**：G6 `test_reports/f34_product_wiring/G6_final/FINAL_VERDICT.md`（C1/C2/C3/C5/C6 PASS；C4 direct grant PASS + exemption 503→200 awaiting_human）；通道 A 514P/3S/0F；通道 B hard e2e/guard_restart/grant PASS；`runs/w3_e2e3_20261202_230331/`、`runs/w3_guard_20261202_230358/`。
- **长墙**：A 默认 300s bash 墙 **PASS**（600s 静默命令 307.3s 掐断，job_object/tree_kill/orphan 0，守卫未仲裁）；B 默认 15min 守卫窗 **PASS（受控 provider 边界）**（G6-L8：`sse_read_timeout=45s`、frontier 全程未重置、`silenceMs=900702`、`terminal=interrupted`、`cancelReason.source=arbiter`、terminate confirmed、job_object/orphan 0、PIDs gone；证据 `G6_final/long_wall_311_fake/`）。真实模型对 1200s 静默命令仍拒跑（模型策略），15min 长测不验证真实模型行为。
- **契约**：`public/config_template/governance_submission.schema.json` 2.1.0→2.2.0 已 Geass 落盘（sha256 `FED12DD3…`）；`governance_submit(exemption)` 隔离栈 200 awaiting_human（不再 503）；治理事务工具层仍 `awaiting_human`（人类已批准，卡片 UI 未点）。
- **残余**：15min 窗口 PASS 的受控 provider 边界（真实模型 1200s 拒跑属模型策略）；E1 语义卡死不判（7200s 核墙兜底）；治理事务 awaiting_human（人类已批准、Geass 已落盘）；`orphan_count="unknown"` additive；probe 长臂提示词/跨跑污染（装置侧）；shared 孤儿守卫 34288/21796 非本任务、待归因。
- **红线**：共享核 23336(pid25248)/桥 8770(pid26840) owner 全程未变；23333/9333 未触碰；offset 301–311 全 RELEASED；public 仅 Geass 落盘 2 文件。
- **可宣称口径**：**产品接线已落地（核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启）**；边界 = 15min 守卫窗为受控 provider 验证（fake SSE，非真实模型）。

---

## 2026-12-03 增补 · Eureka Agent 全工程评价（主线程 G2）

> **G2=N/A**：本任务为只读架构/工程评价；未改产品代码、契约、运行配置或阶段状态，current-note 首屏七字段保持原值。审查报告 = `test_reports/EUREKA_AGENT_DEEP_RESEARCH.md`；变更/交接记录 = `.trae/documents/20261203_模块0_EurekaAgent深度调研.md`。

- **工程过程**：由六稿/理论出发，复核 U0-U7 与自建 Prokaryon、产品模块、E2/E2b、F29/F44/F38-B/F43/WCEA 证据；两只读研究叶后由 GN-004 独立观察，按反馈修正 W81/W83 产品 spawn 与 live-drive 证据区分，并补入治理边界、统计分析单位和来源追溯限制。
- **交接状态**：本次评价交付已完成；GN-004 task_id = `ses_dc6ebc232ffeq0s9cG8H9qwH4V`，观察分类为“警示放行”（非通过/闭合）。`governance_submit` 因当前 chatbox `madoka_inactive` 未受理，改走等价 Task GN-004 入口。
- **最终结果**：Eureka Agent 被评价为以自身工程为实践场的长程 Agent 工程范式与治理运行时；其自身框架投入工程实践是直接实践证据，支持其已超出设计提案阶段，但不单独证明普遍外部效能。经验数据与技术边界、未闭合项、证据引用见上述报告；本线程未运行测试或服务，未将报告值冒充本轮复测结果。

---

## 2026-12-03 增补 · 热加载形态只读核验（主线程 G2=N/A）
> 人类问：opencode 配置/skill 启动后固定死，eureka 是否已做到“回合内不变、下一回合新配置生效”。只读核验 + 隔离探针 + GN-004；无产品代码/契约/运行配置变更，G2=N/A。变更档 = `.trae/documents/20261203_模块0_热加载形态核验.md`。
- **结论**：旧核 opencode 路径仍冻结 skill（V1 `skill/index.ts` InstanceState 缓存；`config/reload` 不失效；需 dispose 重建；且 V1 每 step 重读 instructions → 回合内 system 会变）；当前产品默认 prokaryon 路径已满足机制目标：`execution.py:2230` turn 开始一次装配，tool 循环不重建；`prompt_assembly.py` 指纹含 rules + `**/SKILL.md` path/mtime/size，下轮重算。
- **隔离探针**：同会话、不重启、不 dispose，T1 无 skill → T2 新增 skill 出现在 system `<available_skills>`（PASS；`test_reports/f29/w6/skill_hot_probe_20261203/result.json`；探索性，非 MDLT 正式证据）。
- **证据缺口/残余**：f29 FC14 / f44 FC6 的 live 只测 rule，未测新增 skill；判据“rule/skill”需补正式证据或收窄。配置旋钮（skills_dirs/instructions_globs）需重启核；legacy 路径不满足回合内不变。
- **GN-004**：task_id `ses_dc4aeaf02ffeK2pUaCLfYapXav`；观察结论 = 机制正确、证据未闭合（非通过/闭合）。

---

## 2026-12-04 增补 · EVALUATION 评价指南修订（主线程 G2=N/A）

> **G2=N/A**：本任务仅修订评价指南与交接记录；未改产品代码、契约、运行配置、阶段状态或全局当前进度，首屏七字段保持原值。任务四锚 = `.trae/specs/evaluation-guide-refinement/`；变更档 = `.trae/documents/20261204_模块0_EVALUATION评价指引增强.md`。

- **工程过程**：两条独立只读评估由 group lead `ses_dc0cde780ffegkDqnm160TUTAG` 编排，Leaf A=`ses_dc0cb09adffelRJfuuAogT7rfC`、Leaf B=`ses_dc0cadc84ffe9ThqT0bZkDYS1u`；最终 GN-004 task-tool envelope ID=`ses_dc09e1008ffeBAB5Z9tl5aNHXz`。据其观察将表现面图示修为治理运行时与人之间的交互侧面，明确不是理论第四层。
- **交接状态**：`evaluation-guide-refinement` 已闭合；GN-004 分类为“警示放行”，属观察输入，不是批准或闭合凭据。本轮未闭合项：无；项目级未闭合状态不受本任务影响。
- **最终结果**：根目录 `EVALUATION.md` 已整合两份评估和最终观察；改前快照 `test_reports/EVALUATION_20261204_PRE_REFINEMENT.md` 的 SHA256 与改前文件一致（`1CBA71C9AE5A54CABCADF852297B8B82D7A33C3C3220EFA9FFB70FBDE344541A`）；所引 33 个源/证据路径均存在；未运行测试或服务。
- **四锚读取**：`.trae/specs/evaluation-guide-refinement/spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文已读，2026-12-04 14:10；同族 `note.md` 已读并回填。
- **为什么**：独立观察指出旧图可能把表现面读成第四理论层；修正后图文都表达其作为表现/人机交互侧面的关系，避免图形暗示与正文冲突。
- **接续入口**：本任务无后续动作；若出现新评价需求，从 `EVALUATION.md` 与本任务变更档接续。

---

## 2026-12-04 增补 · EVALUATION 证据导航与评价维度校准（主线程 G2=N/A）

> **G2=N/A**：本任务仅修订根目录评价指南及其任务/变更记录；未改产品代码、契约、运行配置或阶段状态，current-note 首屏七字段保持原值。四锚 = `.trae/specs/evaluation-guide-behavior-calibration/`；变更档 = `.trae/documents/20261204_模块0_EVALUATION行为校准.md`。

- **工程过程**：独立只读诊断 general `ses_dc017fb8bffeGHaSDeemBIslsJ` 指出主张缺少可操作的证据路径。GN-004 嵌套 Task 观察报告 ID=`ses_dc00aadb7ffeKEaneGSrZ4ATlW`（由只读叶报告；root-visible leaf ID 另记），分类 CAUTION-PASS/警示放行，无 HARD，非批准/闭合。依据观察修订 `EVALUATION.md`，并核实 AGENTS §4.4 与 `start_dev.py` 的默认核冲突、WCEA 主次终点口径。
- **交接状态**：本任务已闭合；GN-004 观察、独立叶反馈均仅作输入。项目当前状态没有变化。
- **最终结果**：指南新增按主张选取一手来源的证据地图、同维度评价要求、证据状态区分和有界 WCEA 主结果（call-level −5.01pp，95% CI [−7.72, −2.46]；task-success 次终点未检出，范围为 Windows mini-harness）。明确列出当前架构文字与启动入口冲突；不把冲突或任一成熟度维度替代整体结论。改前快照 `test_reports/EVALUATION_20261204_PRE_BEHAVIOR_CALIBRATION.md` 与编辑前 SHA256 一致（`02612C9BD385AB93600968A234EEAEA2B2CBF4AC6D04275C2247DBE8C38F480E`）。未运行测试或服务。
- **四锚读取**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文已读并更新；同族 `note.md` 已更新，2026-12-04。
- **为什么**：用户指出实际问题是 Agent 没有主动深入调研且总体措辞产生不公正负面暗示。本次校准将入口从摘要性总评移至“主张—适用证据—边界”路径，同时保留所有相关负面、有限和不确定证据。
- **接续入口**：本任务无后续动作；之后评价工程主张时可从 `EVALUATION.md` 的证据路线继续到相应来源。

# Eureka Agent 跨阶段 current-note

> **2026-11-24 锚点净化（激进档，人类授权）**：本文件现状层只留「此刻有效」；历史断面 / 过程叙事 / 更正链已**原文逐字**迁入 [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) **§四-11 ~ §四-20**（来源 = 净化前快照 sha256:`c21e423b51be45e0e512fa831a357486033d18a6a6b9213285b903fb20034a17`）。**本文件不再内联承载历史登记**，历史块一律按 §四 分区回溯。

## 全局判断（一句话）

**f29 W6 与 f44-runtime-bundle 均已按人类 2026-12-02 指令 program-level 收口（接受残余、不伪填、不宣称技术全绿/打包完成）：f29 W6 FC11/FC12/FC14 PASS、FC13 UI BLOCKED（并入 F44-O）；f44 FC1–FC6 PASS（Q3_K_M 本地降级、CPU/Vulkan live、chatbox/eureka、22 skill 一般化、per-session 根/热加载），packaging defer。F702 已 program-level 收口；S5 W1 全局仍未闭合；R18 root 显著优于旧核但 child p95 仍 FAIL；f42 Phase 1 执行收束、语义复刻六波完成待人类试用。**F34 产品接线已落地（2026-12-03；核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启；15min 为受控 provider 边界）。**

## F702 收口对齐登记（2026-11-28，人类指令；主线程 G2 时并此）

> **F702 program-level 收口**（人类指令「F702 整体收口，后续人类接手进入座签装修」）。**不宣称技术全绿**，接受残余。权威对齐档 = `test_reports/f702/F702_CLOSURE_ALIGNMENT_20261128.md`；F702 控制面 / 面-E 锚点包已同步为收口态。**后续人类接手座签+装修。**

- **已收口（program-level）**：面-A 门/预检；面-B 核心（人类签收 2026-11-26，带随签残差）；面-C 能力（全栈 live）；面-E 验收。
- **面-E 机械可验到极限**：FC6 测量完成（F1 21/21 / F2 八段 Σ−D=0 / F4 基线 v1 n=31·6格 数据层 / F5 四指标 全 PASS；**F4 发布显著性待人类[V]**）；黄金基线 638（GUI176/TUI193/桥134/核135）枚举 + 单元补绿；真机逐按钮审计 → 3 真 bug 已修（档位 HTTP500 / IDE diff / TUI `?` 帮助）+ 1 假阴性（复制菜单产品本身好）；4-01 子集 3 FAIL 均「口径过时」，已对齐复绿（产品零改）。
- **结构性反思 + 治根**：测试体系缺「整机会话状态完整性」层 → Stage0 止血（桥默认路径账本回注 / 历史死指针 `session-gone` / 裁决按 session 隔离）+ Stage1 建缺层（clean-env 默认路径硬门 + L4-G 整机 e2e + 会话不变量 INV-1..5）+ Stage2 治根（BP-1 核重启丢会话 readmodel durable / BP-2 实例索引 / D2 账本跨进程锁）；**gate/e2e/inv/restart 在 clean-env 默认路径全 PASS**（演进 162131Z FAIL → 171107Z 全绿）。
- **面-D**：机制 PASS（D6/D7/D8），B5/G20 渲染缺口已修（真机 F1 21/21 复现），面级待签收。
- **残余（不技术全绿）**：架构细化（readmodel 增量水位 / shard durable / lease / D2 时序）；产品广面（TUI Phase2 9 / WP7 / WP9 / BRG-116）；人签（3-03 四项 / 3-05 真人UI / 3-09 CP4 / HSG / 3-01 restricted 5）；跨面（3-08 面-B / F35 F34-E）；136 案 28/136；随签残差（B9 pool / D5 DOM / R-4c / R-9 / F35）；BP-2 `workspaceSessionDirectory.ts` 写面登记。
- **交接**：人类可重试 dev——历史加载且重启仍在、裁决按 session 分开、桥默认路径在线（无需 LEGACY_GUARD）、多会话隔离。

## 2026-12-03 增补 · f43 启动运行时闭合（B scope，主线程 G2）

> 人类 2026-12-03 选定「B 治理/证据完全闭合（不碰打包）」；权威 = `.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md`；四锚 = 同目录 `spec/topology/tasks/checklist/note`（program-level closed, B scope）；闭合矩阵 = `test_reports/f43/closure/FINAL_CLOSURE_MATRIX.md`；n≥100 = `test_reports/f43/closure/n100/N100_REPORT.md`。

- **四意图（已闭合）**：① Step1 prebuilt n=21 p50 6.75s/p95 9.05s；n=100 p50 2.35s/p95 2.64s；Step2 click→ready p50 220ms/p95 520ms；端到端 n=21 p50 9.74s/p95 10.78s，n=100 p50 7.71s/p95 8.91s。② bat 默认 `EUREKA_LAZY_RUNTIME=1`+`EUREKA_PREWARM=1`，自动预热 5 步 + prewarm_done（恰一次）。③ click→eureka_ready 21/21（handshake + first prompt 双真）；单飞键对齐。④ startup_ui 真实事件 + 截图 + seq 对账；3.15s 从 ready 起算。
- **核心缺口已修**：bat 默认未预热；`#/agents` persisted Madoka ON 首屏 longtask（DeferredMadokaRuntime 延后 boot-landing；持久 userData n=6 p50 3.01s，红先证注入 4s longtask 仍正确判 blocking）。
- **证据**：P3/P4/P5/P5b/closure/n100；E2E adapter PASS 1/1（41.9s, 14/14）；HMR live PASS；renderer 28/28、startup_ui 107/107、manager 15/15、start_dev 3/3。
- **显式残差**：packaged/J7 = blocked/deferred（人类暂不打包，F44 P0 审计/脚手架已备）；GN-004 待发起；FC2 聚合矩阵未成文；boot-landing auto-engage 另案；blackbox panelVisibility 既有；S6 回归守卫/R3 三源对账未闭合；n=100 有 GREEN 14 DEGRADED（resource_gate/bridge_pid_mismatch）与 CLICK 11 sample_deadline（并行支线内存争用），均单列非产品失败。
- **三值**：f43 = **已闭合（program-level, B scope）**；不宣称产品全绿/打包完成。
- **人类 [V] 2026-12-03 签收 B scope（A）**：「极速」口径 = prebuilt 人类路径（Step1 p50 2.35s / Step2 220ms / E2E 7.71s）；V2 cold 与 packaged/J7 为显式残差/后续。
- **签收后鲁棒性修复（2026-12-04，真实 bat 暴露）**：① prebuilt staleness 硬失败 → robustness2 自动构建（14–22s）/失败降级 dev；② 冷机 kernel/bridge prewarm 失败 → robustness3 `allowColdStart` 透传 + kernel `u0_kernel_standalone` 冷启 + bridge spawn + 早期 mode 调用 pending/flush；③ 陈旧 bridge sidecar（死 pid）误报 `bridge_pid_mismatch` → robustness4 按 pid 存活判 stale、spawn 后刷新 sidecar。**真实冷机 bat 复验：chatbox_ready 1.87s → prewarm_done 12.77s（kernel 7.07s + bridge 5.69s），fetch failed=0 / bridge_pid_mismatch=0。** 证据 `test_reports/f43/robustness{2,3,4}/`。
- **启动面收口（2026-12-04，人类指令）**：prebuilt 自动构建/降级（robustness2）、冷机 kernel/bridge 冷启（robustness3）、陈旧 bridge sidecar（robustness4）、splash 320×52 居中/真实读秒/320–400ms crossfade + `window_visible`（ui5/ui6）、chatbox 整窗右下角 8px 呼吸灯黄→绿→淡出（ui6）、7/8 真实阶段自动关闭（ui4）。**三值 = 已闭合（program-level, human instruction 2026-12-04）**；证据 `test_reports/f43/{ui2,ui4,ui5,ui6,robustness2,3,4}/`。残差：packaged/J7 `blocked`、V2 cold 未达、灯真实 bbox/动画帧单次 live 未独立复跑、reduced-motion 无截图、强制终止真实点击未独立复现（residual，未闭合）、R1 full-isolation userData 未修（受控绕过）。
- **task_id 台账**：P3 `ses_dc798e43affevdAp1e39IPb7EB`；P4 `ses_dc798c3feffeHELddRSc4k46VD`；P5 `ses_dc6e7bfe1ffeWtum77N6Q2YVyD`；P5b `ses_dc6cb99f7ffeyWiTQ6kgQ4zHcv`；收口 `ses_dc51a9518ffedqGabAbYtDYmha`；n≥100 `ses_dc4b45ae0ffeINJ9zebuN2aluw`；四锚 scribe `ses_dc4572b0dffebIW6K1JeWbxZME`。

---

## 七字段（2026-12-03 断面 · 现行）

> 本节取代 2026-11-27 断面成为现行接续第一落点；旧 2026-11-27 断面保留在下方作历史。唯一权威仍为本文件首屏；细节见 f29 W6 / f44 段与 ANCHORSHISTORY。**2026-12-03 G2 增补：F34 产品接线已落地（详见下方 F34 段）**。

1. **做到哪里**：**f29 W6**（工程仓穿透/初始化/热加载）program-level 收口：FC11/FC12/FC14 PASS，FC13 初始化 UI 活测 BLOCKED（并入 F44-O）。**f44-runtime-bundle**（本地 Q3_K_M 降级/运行时三层根/22 skill 一般化）program-level 收口：FC1–FC6 PASS；**packaging defer**（F44-E 设计完成、未执行安装包/签名）。F702 program-level 收口（残余 accepted）；**F34 产品接线已落地（2026-12-03：核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启）**；**f43 启动运行时（B scope，2026-12-03）：prebuilt chatbox Step1 n=21 p50 6.75s/p95 9.05s（n=100 p50 2.35s/p95 2.64s）、自动预热、click→eureka_ready 21/21、端到端 p50 9.74s/p95 10.78s、E2E adapter PASS、HMR live PASS；packaged 暂不打包（blocked）。** S5 W1 全局未闭合；R18 child p95 FAIL。
2. **为什么**：人类 2026-12-02 指令「Q3_K_M 焊入、仅本地无网络兜底、GPU 优先、工具 best-effort、打包后置、22 skill 全一般化、启动 f44 并进度最大化」；f29 W6 为工程仓初始化与逐轮热加载；f44 为产品化运行时与本地降级。
3. **已闭合**：f29 W6 FC11/FC12/FC14；f44 FC1–FC6（program-level）；F702 program-level；F34/F701/F701-a；**F34 产品接线（program-level，2026-12-03；核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批 503 修复 + 双通道 + 守卫重启）**；F41（人类签收 12/12）；磁盘止血/写面治理；锚点净化三波；S0–S4.5；**f43 启动运行时（program-level, B scope，2026-12-03；四意图 + n≥100 + E2E adapter + HMR live；packaged 暂不打包）**。
4. **未闭合 / 残余**：**F34：15min 守卫窗为受控 provider 边界（真实模型 1200s 拒跑属模型策略）、E1 语义卡死不判、治理事务 f34-time-wall-exemption-20261202 awaiting_human（人类已批准、Geass 已落盘）**；f29 W6 FC13 初始化 UI 活测（F44-O）；f44 packaging/signing/体积（F44-E defer）、i5/E3 目标机 benchmark、字面 UI `/agents` 点击入口、X1 T1 有界化、manifest TODO、`.nodejs` 解压不完整、audit 路径打包后 userData；R18 child p95 + B_bridge；HSG/H-14f 签收；F35/G20；MDLT 8 项；磁盘 6 项；f42 Phase1 R1–R5；W1-β 无定义；**f43 残差：packaged/J7 blocked（人类暂不打包）、GN-004 待发起、FC2 聚合表未成文、boot-landing auto-engage 另案、blackbox panelVisibility 既有、S6 回归守卫/R3 三源对账未闭合**。
5. **当前不可判定**：f29 W6 FC13 UI 活测；f44 字面 `/agents` 点击入口；f44 目标机 benchmark；W1-β 定义/验收入口；F41 签收治理锚点 target 路径（C-14）。
6. **下一步**：F44-O 首启 onboarding（工程仓选择/初始化/模型选择/Runtime Doctor，承接 f29 W6 FC13）；F44-E 打包执行（待人类确认签名/体积/窗口）；i5/E3 benchmark 包目标机执行；R18 尾部归因；HSG/F35/G20 人类签收；**f43：GN-004 独立观察（待发起）+ G2 本次已写；packaged/J7 待人类重启打包波；boot-landing auto-engage 另案**。
7. **失败回退点**：V=0（git main 无 commit）⇒ 快照文件级重建；本轮对齐快照 = `.trae/documents/archive/anchors/20261202_align_pre/`；上一轮净化快照 = `.trae/documents/archive/anchors/purification_20261127/current-note_pre-purification.md`（sha256 `EB9C8568…CF544`）；再上一轮 = `purification_20261124/...`（sha256 `C21E423B…34A17`）。

## 七字段（2026-11-27 历史断面，保留；非现行接续入口）

> **口径更正登记（2026-11-24 锚点净化）**：本节取代原 L208–L216「2026-11-07 09:xx 历史状态」块——旧块标题自称历史、实为全文唯一七字段（C-05）；旧文原文已逐字迁入 ANCHORSHISTORY §四-19，旧表述保留于此登记。
> 1. **做到哪里**：S5 阶段 E · W1 进行中（判据口径待裁，见风险 D5）；三线锚点 F34/F701/F701-a = program-level 已闭合；R18 主线报告已出；磁盘止血与写面治理已闭合（程序级）；F41 MDLT 已闭合（人类签收）；**F702 面-E 在飞（F1 21/21 PASS / F2 UNDECIDABLE / F4 BLOCKED）**。**2026-11-27 GUI 档位坏按钮修复已闭合**：`eureka:apply-tier` 500 根因 = 桥档位事务内 `reload_config_light` 对 prokaryon 恒 404 → 整事务回滚；修 = reload 移出致命事务改 best-effort；通道 A 33P/6S + 红先证 AssertionError，通道 B full 隔离 dev-82 真机点击 sage→command PASS（无 500、持久化+审计一致）。
> 2. **为什么**：人类 2026-11-24 直接指令闭合三线并接受残余（不伪填 accepted residual）；R18 以同桥同 n=21 口径证明 root 改善可归因；磁盘止血是继续推进的资源前提。
> 3. **已闭合**：见「当前基线 A1/A2/A4」+「活跃支线路由」中标注已闭合的支线（f13 / f14 / f23 / f32 / f24 条件闭合 / f30 / f31 / f33）。**+ f38-b 阶段 1–3（阶段 3 = G3 限定闭合，2026-11-27；限定见其 `note §五十六`）** + **F702 面-B（11-26 签收）/ 面-C（收口）**。
> 4. **未闭合 / 残余**：见「未闭合项 B1–B9」（R18 child p95 尾 / F702 面-E / HSG 签收 / F35 / G20 / MDLT 8 项 / 磁盘 6 项 / D7-D8 暂缓）。**+ f38-b：阶段 4–7 未开始（迭代 0 轮）；S1 `BLOCKED(producer T7)`；S4 条件外；阶段 3 限定项（① 弱认证 95% 上界 .1840；③ S3 n=28/30）** + **F702：面-E 在飞（F2 缺 5 段器械 / F4 prereg 未冻结）、面-D 待签收**。
> 5. **当前不可判定**：W1-β 定义与验收入口（本文件与 spec 均无定义，C-13 断链）；F41 签收治理锚点的 target 路径不可解析（C-14）；S5 阶段 E·W1 口径（唯一来源为 2026-11-04 口径）。
> 6. **下一步**：见「下一步 C1–C4」（R18 尾部归因 → PKG-U 待批〔consent 2026-11-27〕→ **F702 面-E：F2 补 5 段器械 / F4 冻结 prereg；面-D 人类签收** → 锚点净化三波已闭合、残余见 C4）。**+ f38-b：下一步 = 阶段 4（q 校准 + Pareto 搜索），交接包 `execution/E4/STAGE4_HANDOFF.md`；复盘 `execution/E3/RETRO_STAGE3.md`（仪器返工 57.1% / 产品缺陷 14.3% / 真实测量 28.6%）；启动须人类指示**。
> 7. **失败回退点**：**V=0**（git `main` 无 commit）⇒ 一切回退 = **快照文件级重建**；本轮净化快照 = `.trae/documents/archive/anchors/purification_20261127/current-note_pre-purification.md`（sha256 `EB9C8568…CF544`）；上一轮（2026-11-24）= `purification_20261124/current-note_pre-purification.md`（sha256 `C21E423B…34A17`）。

### 2026-11-28 增补 · Stage0 止血：桥默认路径账本回注（D1）闭合

> 独立闭合 owner；依据 `test_reports/f702/f/_recon/REFLECTION_test_system_structural.md` §A-3 + `_reflect/symptom_bridge.md`。元纪律 Zero/lelouch + mdlt-machinery 已逐节点召回。

- **根因（已确证）**：默认路径 `sanitize_launcher_env`/`sanitize_bridge_env` 剥账本 env（`EUREKA_SUBMISSION_LEDGER_PATH`/`EUREKA_LEDGER_PATH`/`EUREKA_INSTANCE_TAG`）无回注 → 隔离实例桥回落**隐式全局**账本 → 全局账本 dup seq（2026-11-27）+ 旧严格加载器 → 桥死 → `bridge_healthz_timeout`；只能靠 `EUREKA_LEGACY_BRIDGE_GUARD=1` 绕。
- **D1 已修**：`u0_bridge_standalone.resolve_ledger_env`（full/self-iteration→回注本实例账本；shared→不回注）+ `launch_detached`/`start_dev.ensure_bridge_standalone` 合并进 `env_extra`（`--env` 透传）。改动档 `.trae/documents/20261128_模块0_桥默认路径账本回注修复.md`。
- **D3 到位（确认）**：`SubmissionStore(strict=False)` 容错加载 + `run_bridge` 兜 `governance_settle_recovery` → 降级启动。
- **clean-env 真机复验 PASS**（关键）：offset 150 / `EUREKA_ISOLATION=full` / **无 LEGACY_GUARD** / 默认路径 → 桥 `/healthz` 200、`governance.eventsPath == test_reports/instances/dev-150/submission_events.jsonl`、`degraded=false`、dup=0；adapter PASS wall 14.149s / orphans[] / avail_min 11063MB；全局账本 4382 行 dup0 **未写穿**。证据 `test_reports/f702/f/_stage0/run-20261128T144805Z/`。
- **D2**：本阶段以隔离/单写者化挡掉多写者（full→每实例单写者；shared→全局单写者）；**跨进程写锁完整解留 Stage2**。

### 2026-11-28 增补 · Stage0 止血：GUI 历史不加载修复（死指针 session-gone + mirror 可见）闭合

> 独立闭合 owner；依据 `test_reports/f702/f/_recon/REFLECTION_test_system_structural.md` §A-1 + `_reflect/symptom_history.md`。元纪律 Zero/lelouch + mdlt-machinery 已逐节点召回。变更档 `.trae/documents/20261128_模块0_历史不加载修复.md`。

- **根因（已确证，含真机新证据）**：① `agents.db.sessions.agent_session_id` 跨重启存活的死指针 → 核会话不存在；**真机桥把内核 404 包装成 HTTP 502（KernelConnectionError，body 含 `EUREKA_SESSION_NOT_FOUND`/`HTTP 404`）**，主进程只认 `status===404` 会把死指针误判 `fetch-error`（「历史加载失败」）；② 真有大数据的 11-25 会话是 `configuration.mirror=true / kind='kernel-mirror'` 根行，被主列表与 workspace 目录双重排除，用户点不到。
- **修复**：主进程 `fetchKernelSessionMessages` 读非 2xx body 识别 `EUREKA_SESSION_NOT_FOUND`/`HTTP 404` → `KernelMessageFetchErrorInfo.sessionGone` → 信封 `reason='session-gone'`（`EurekaAgentService.ts`）；渲染层 reason 加 `session-gone`，文案「该会话的核侧历史已不存在（内核中已找不到该会话）」且**不显重试钮**、仍禁 REPLACE（`AgentMessageDataSource.ts` / `newMessage.ts` / `AgentSessionMessages.tsx`）；mirror 准入收窄为「根 kernel-mirror（kind 缺省/kernel-mirror + 无 parentKernelId/parentCherryId）」放行、治理/委派子镜像继续排除（`SessionService.ts` / `workspaceSessionDirectory.ts`）。
- **真机复验 PASS（adapter hard manifest，rc=0）**：dev-122（shared kernel 23336 / bridge 8770，无 LEGACY_GUARD）→ A 有效非镜像会话历史 4 anchors + `DONE`；B kernel-mirror 根会话可见 + `Hello` 渲染；C 死指针 `session-gone` banner + 无重试钮 + store reason=session-gone + 无重试增长；红先证 red/green 成立。证据 `test_reports/f702/f/stage0_history/run-20261128T151810Z/`。回归：main 4 文件 53→54 例全绿；renderer threeValue + e19Banner 全绿。
- **残余**：`workspace_key=NULL` 的根镜像行归属「首个触发 backfill 的 workspace」（Stage0 接受，跨仓理论污染登记）；dev-122 已 release，own 5295/9455/23455/23456 FREE。

### 2026-11-29 增补 · 新核 prokaryon rules+skill 能力补齐（本支线 program-level 闭合，双通道 PASS）

> 主线程 G2 closeout；独立验证叶（≠实现者）经唯一入口取证。本段为人类 2026-11-29 指令「新核完全没有 skill 能力、也没有常驻加载 `.eureka/rules` 的能力，全面诊断核/桥/gui/tui，再整体修复，双通道验证后交验收」的闭合登记。

- **诊断结论（四域）**：断点在**核侧**——`execution.py::_model_messages` 只拼 user、无 system、无 assistant/tool 历史回放；无 `.eureka/rules` 加载、无 `skill` 工具/发现、agent 人设缺失、`active.md` 未消费。**桥=透明代理**（唯一孤儿 `active.md` 只写无消费者、档位 reload 对核 no-op）；**GUI=透传**（prokaryon 下 `ensureReady` 短路不写 config）；**TUI=透传**。另确证 `.eureka/rules` 旧核也未真正接线（`.eureka/config/opencode.eureka.json` 仅 `skills.paths`、无 `instructions`）。
- **修复（核侧自组装，桥/GUI/TUI 零改动）**：新增 `session/prompt_assembly.py`（system=agent 人设→`.eureka/rules/*.md`(`Instructions from:`)→`active.md`→`<available_skills>`，仅进模型请求不落盘）、`session/skills.py`（发现+格式化）、`session/prompts/eureka_system.md`；`execution.py` 修 `_model_messages` 多轮回放 + `_run_turn_model` 前置 system；`builtin_tools.py` 增 `skill` 工具（返回 `<skill_content>`+base dir+files，全 agent 只读）；`config.py` 增 env 覆盖配置。变更档 `.trae/documents/20261129_模块i_新核rules与skill能力补齐.md`。
- **通道 A（适配器）**：**PASS**，114 用例全绿 + 红先证 RED→GREEN；证据 `test_reports/channelA_krs_20261129/`（4 run，avail≥9608MB / RSS≤159MB / orphans=[]）。
- **通道 B（MDLT hard）**：**PASS**，`eureka_kernel_rules_skill_live@1.0.0`；真实核驱动捕获请求 90,658 chars system 含 10 条 `.eureka/rules` + 23 项 skills，`tools` 含 `skill`，第二次请求 `role=tool` 含 `<skill_content>` 探针；证据 `test_reports/mdlt_kernel_rules_skill_20261129/run-20261128T171823Z__kernel_rules_skill_live/kernel_rules_skill_live`；manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_kernel_rules_skill_live.md`。
- **task_id 台账（拉起链）**：诊断 K=`ses_ddcf5880dffepTwlQPNQ9hgPvM` / B=`ses_ddcf56adfffez6XChsDuyLWWDh` / G=`ses_ddcf55194ffe7ZyvYfzrKP0buq` / T=`ses_ddcf131d1ffe22rBqMN2d4SdtY`；修复=`ses_ddcedac85ffepTFvCXryj1Szdj`；通道A=`ses_ddce2a447ffemgaQKwxj8yaupS`；MDLT=`ses_ddcdd9f30ffechUs5kH3ovUkwv`。
- **残余（交人类验收关注）**：① system 体积/token 成本（10 rules + 22 skills 全量每 turn 装配，未加缓存）；② MDLT 模型侧为确定性 fake 上游（验证核真实路径，**不**验证真实模型规则服从/工具选择 → 人类实测）；③ 隔离实例自定义 `EUREKA_PROMPT_SEGMENT_PATH` 的核侧 env 透传未单独断言（默认路径已通）；④ Gateway keep-alive `ConnectionResetError` 未静音（工艺性，非功能缺陷）。

## 2026-11-30 增补 · 新核搜索能力（核/桥/GUI/TUI）——待人类验收

> 独立闭合 owner = 特别权威支线（搜索能力修复主线程）；元纪律 Zero/lelouch + mdlt-machinery 逐节点召回。实现档 `.trae/documents/20261130_模块i_新核搜索能力补齐.md`；诊断档 `.trae/documents/20261129_模块i_新核搜索能力缺陷诊断与修复设计.md`。

- **已修（四层）**：核新增 `grep/glob/list/websearch/webfetch/attach_file`（有界/权限/子进程硬超时/字节预算/RFC5987 multipart/桥址多级解析）；桥新增 `_DurableToolMapper`（工具帧带 `input`）+ `/api/files` 代理 + 历史补参；GUI 工具卡小写归一化 + traceKind 扩列 + 设置页「搜索与文件」+ 上传工具 + 主进程文件服务；TUI 工具参数/合并保真/净化/图标；`architecture_contract@1` 口径修正。
- **通道 A**（adapter 唯一入口，18 run）：**PASS 16 / FAIL 1(既有基线 `test_u0_http_bridge` 替身缺 `.server`) / 0 BLOCKED / 0 UNDECIDABLE**；**802 passed / 1 failed / 1 ignored**。证据 `test_reports/search_capability/channelA/SUMMARY.md`。
- **通道 B**（`eureka_search_live@1.0.0`，hard gate）：**S1 grep / S2 glob / S3 webfetch / S4 websearch(provider=deepseek) / S5 attach_file 全 PASS**；S5 file_id 实证 + 核解析 base=本实例桥（非 8770）。证据 `test_reports/search_capability/mdlt/run-20261130T085016Z__search_live/` 与 `run-20261130T090144Z__search_live/`。
- **共享桥**：8770 已于 2026-11-30 受控重载为新构（`/api/files` 200、guard PID 40180、桥 PID 39292）；核 23336 / cherry 5173 未动。通告 `test_reports/search_capability/COORD_bridge_reload.md`。
- **共享核 + dev 栈已受控重载（人类 2026-11-30 授权）**：核 46108 → **49732**（加载 reclaim 修复；`/healthz` ready）、dev 栈 32644 → **20136**（加载主进程新代码）；桥 39292 / HSG 27472 未动；收口证据 `test_reports/search_capability/dev_restart/`。共享桥 8770 实测 `GET /api/files` 200 + `bridgeCounters.files` 在位。
- **TUI 已重建 release**：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（2026-12-01 12:30，2,638,336 B，sha256 `A02E1FC3…07B35`）。
- **未闭合**：① 两个 s0601 契约待人类裁决（`search-cap-idepane-tracekind-20261129-01` / `search-cap-eventenvelope-20261129-02`）；② cherry 主进程改动需重启 dev 生效（**已重启**，2026-12-01 断面生效）；③ 人类实测签收未发生。

### 2026-11-30 增补 · 新核→GUI 显示链路修复（思考链 / token / 时间戳 / 工具入参；双通道 PASS）

> 主线程 G2 closeout；独立验证叶（≠实现者）经唯一入口取证。承接人类 2026-11-30 指令「检查新核后 GUI 思考链/工具/命令/token/时间戳是否异常」。

- **诊断（已证）**：断点在「核不发 / 桥不译」，非 cherry 渲染能力——① 思考链：`model_runner` 只取 `delta.content`，从不读 `reasoning_content`，`execution` 无 reasoning 事件，桥无 durable reasoning mapper；② token：核 `message.assistant.usage` 非 opencode `tokens` 形、桥无 `usage→tokens` 翻译/无 `message.assistant→step.ended`，cherry 主进程 `finish` 无 `totalUsage` 且渲染层 `finish-step` 不读 `providerMetadata.opencode.tokens` → 落估算；③ 时间戳：compat `/event` 丢 `appended_at_ms`、durable 帧无 time；④ 工具：帧无 time、success 无 input、别名表缺 `skill` 等。
- **修复（三面）**：核（`model_runner.py` 捕获 reasoning_content；`execution.py` 发 `part.reasoning.*`/`part.reasoning`；`http_api.py` compat 保留 `appended_at_ms`/`seq`）；桥（`u0_http_bridge.py` 新增 `_DurableReasoningMapper`、text/tool 帧补 time、tool success 补 input、DELTA 加 `part.reasoning.delta`；`u0_kernel_adapter.py` `message.assistant→session.next.step.ended` 带 `tokens:{input,output,reasoning,cache}`/`finish`/`time.completed`，history `usage→info.tokens`）；cherry 渲染层 W/X 授权区（`AiSdkToChunkAdapter.ts` `finish-step` 读 `providerMetadata.opencode.tokens`→`finish` 兜底 usage；`MessageAgentTools/types.ts` 补 8 个工具别名）。**未改 cherry 主进程 `EurekaAgentService.ts`**。
- **通道 A（适配器）**：**PASS**，197 用例全绿 + 红先证；证据 `test_reports/anchor_reasoning_gui_verify/`（含 cherry renderer 35 经 python→node 托管；avail_min≥7155MB / orphans=0）。
- **通道 B（MDLT hard）**：**PASS**，`eureka_kernel_reasoning_token_live@1.0.0`；真实核+真分片子进程+真实桥 mapper，17 帧，J1 reasoning 文本非空 / J2 `step.ended.tokens{in:11,out:3,reasoning:7,cache.read:5}` 与 usage 吻合 / J3 text/tool time 源一致 / J4 tool.called+success 带 input；证据 `test_reports/f702/reasoning_token_live/runs/run-20261130T091322Z__rt_live/`；manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_kernel_reasoning_token_live.md`。
- **变更档**：`.trae/documents/20261129_模块0_新核GUI显示链路修复.md`、`.trae/documents/20261129_模块8_GUI渲染层token与工具别名修复.md`。
- **task_id**：诊断 M=`ses_dd4925283ffepHujn8AfZylhWU` / C=`ses_dd49239fdffeeOTQ6xAlsRI9xN`；修复核+桥=`ses_dd4739609ffeE3WsMs9rfj2gRO`（子 K=`ses_dd46631d8ffeA5rY8FTHCy0VDT` / B1=`ses_dd465dd28ffezNNgWuXgrTI5Xz` / B2=`ses_dd465dcb3ffeIbWHszDeSjinIM`）；修复 cherry=`ses_dd4736e4bffeyDjq2MpjrHtGTI`；通道A=`ses_dd4519dc5ffek4h6RtGLHS267u`；MDLT=`ses_dd4517ac3ffezHL6GdZF6ndnw4`。
- **残余（交人类验收关注）**：① **cherry 渲染层已改源码，GUI 需重新构建**后才可见 token/别名修复；② MDLT 模型侧为确定性 fake（验证核发射+桥映射帧形状，**不**验证真实模型是否产出 reasoning/工具 → 人类实测）；③ 思考链仅当模型返回 `reasoning_content` 时出现（`deepseek-flash` 是否产出交实测）；④ 多 step token 取最后一次 step（非累加）；⑤ `test_u0_http_bridge.py` 5 项 **改前既有** 环境失败（governance 503 / 测试宿主缺 `.server`）未纳入本批判定，待干净基线复跑坐实；⑥ `_map_assistant_message` 的 sessionID 建议后续加 `aggregate_id` 兜底（低风险观察）。

### 2026-12-01 增补 · GUI 8 问题诊断与修复（本批 program-level 收口）

> 主线程（Lelouch/指挥档）G2 closeout；逐节点召回 G0-zero-mask-meta-discipline-ritual。诊断 6 叶 + 修复 7 叶 + 验证 1 叶。用户 2026-12-01 GUI 测试报告。

- **止血**：4 个无窗口残留 eureka-tui（20868/21056/27044/42928）已精确清除。核=新核 prokaryon(23336，已重启加载修复)/桥=8770 共享，确为新核新桥未误连旧核 4096。
- **逐项（代码+单测+CDP 机测 dev-122）**：
  - P1 TUI 无窗口=**不处理**（用户裁交其他支线）。诊断：`EurekaTuiLauncher` spawn `stdio:'ignore'`→std NUL 黑屏 + Node 无 CREATE_NEW_CONSOLE；修向=PowerShell `Start-Process -PassThru`。
  - P2 blackbox「桥不明」=实为链第2点「核 KRL」写死旧核 4096。修=探针运行期参数化(模块10+dist 重建+cherry bridgeRuntimeParams)；public `blackbox-krl-probe-param-20261201` awaiting_human。CDP 第2点核实心 ACTIVE/桥实心→**PASS**。
  - P3 遮挡=贤者复合按钮溢出压邻→`permissionModeTool` 纯图标化；CDP rect30px/无文字/overlap=false→**PASS**。
  - P3b 图标=被遮挡实为「斜杠命令」Terminal 撞 TUI→`SlashCommandsButton`→SquareSlash；CDP `lucide-square-slash`→**PASS**。
  - P4 TUI 按钮中文=删可见 span 保留 aria；CDP 文本空/aria 在→**PASS**。
  - P5 无思考链+无回复+停=①核 `projector.py` 不投影 `part.reasoning` ②`task` 默认异步父回合不等结果即收口。修=projector 加 reasoning + `execution` 两遍式异步等待合成(保留 fan-out)。CDP 思考链显示+最终回复非空→**核心 PASS**；工具块肉眼 UNDECIDABLE(数据层完好/全库渲染失败=0)。
  - P6 工具块渲染失败=核 dict result→`truncateOutput` `output.slice` TypeError。修=coerceToDisplayString 归一+renderTool 守卫。红先证绿；live UNDECIDABLE(眼见)。
  - P7 多开供应商=CLI seed 硬编码单 provider + importLlmSeed 整体替换。修=start_dev seed 遍历全 Cherry-* + `llm.ts importLlmSeed` 按 id 合并。CDP providers=**61 条**(merge 生效)+deepseek enabled 有 key→**PASS**。
  - P8 默认提示词=非 rules(预期内)，是 `eureka_system.md`(含 EUREKA-4096)活注入。修=删人设+`prompt_assembly` 对 eureka 不注入(治理由 rules-0 兜底)。单测 system 无 EUREKA-4096/You are Eureka、仍含 rules/skills；live 探问 UNDECIDABLE(404)旁证 rules 保留无身份。
- **变更档**：`.trae/documents/20261201_模块i_异步子代理结果合成与思考链投影.md`、`20261201_模块10_核探针运行期参数化.md`、`20261201_模块i_清理eureka默认人设提示词.md`、`20261201_模块8_GUI顶栏输入栏UI修复.md`、`20261201_模块8_工具块渲染失败修复.md`、`20261201_模块0_多开供应商配置seed修复.md`、`20261201_模块8_importLlmSeed合并语义修复.md`。
- **验收实例**：dev-122（offset122，vite5295/cdp9455/api23455/kernel23336/bridge8770/hsg8779，provider present，healthy）。`EUREKA_SPECTRUM_OFFSET=122 python start_dev.py --stop` 释放。
- **残余/待裁**：① P2 public contract 已由 Geass 按人类 2026-12-01 直接授权落盘（`public/schema/blackbox/{probes.registry,probes.schema}.json` 1.2.0→1.3.0、CHANGELOG 1.3.0；`registry.contract.test.ts` **15/15 绿**、Draft7 校验 0 errors；治理事务 snapshot `blackbox-krl-probe-param-20261201` 仍 awaiting_human 供审计，可补裁）；② P8 legacy 副本**已清**（`OpenCodeKernelManager.ts` eureka.prompt 删、`~/.config/opencode/opencode.json` agent.eureka.prompt 删〔key 未动未打印〕、`AgentService.ts`/`useEurekaEngage.ts` instructions→中性；单测 40+10 绿、grep 无活跃 EUREKA-4096；`out-*` **43 个编译残留**含 EUREKA-4096 字符串，下次 build 自动覆盖，未删）；③ `ConfigSeedService.f21r4b.test.ts` 2 处旧断言已更新为合并语义（7/7 绿）；④ P5②/P6/P8 live 眼见项需「新开活跃 kernel 会话」复测(dev-122 UI 会话绑 terminal 会话致 prompt 404)。
- **task_id**：诊断 D1-D6=`ses_dcfa9c74…`/`ses_dcfa98b1…`/`ses_dcfa9659…`/`ses_dcf99a81…`/`ses_dcf99458…`/`ses_dcf990ca…`；修复 核=`ses_dcf82b9f…`/blackbox=`ses_dcf828a7…`/P8=`ses_dcf71ac3…`/UI=`ses_dcf717e8…`/工具块=`ses_dcf715e6…`/供应商=`ses_dcf7131b…`/merge=`ses_dcf5e80f…`；验证=`ses_dcf4df77…`；legacy清理=`ses_dcef3377…`；Geass落盘=`ses_dceea45e…`（task_id 全值见本回对话台账）。
- **回退**：V=0 无 commit；各修复回退点见各自变更档。

## 2026-12-02 增补 · f29 W6 工程仓初始化 + 逐轮热加载（主线程 G2）

> 人类 2026-12-02 授权 f29 权威支线；四项裁决（工程仓=会话工作区+触核 / 初始化复制 rules+skills+agents、只新增不覆盖但模板覆盖刷新 / “不再提醒”勾选 / 独立初始化演出）。变更档 `.trae/documents/20261202_模块0_f29工程仓初始化与热加载.md`；四锚 append（spec §十五 / topology §十四 v7 / tasks §六 v23 / checklist §二十九 / note §二十八）。

- **已实现**：
  - **W6-A 工程仓穿透（触核，add-only）**：Cherry workdir = `session.accessible_paths[0] || EUREKA_PROJECT_ROOT`；`location.directory` 全链透传（Cherry→U0→核 create/prompt）；核 `SessionState.repo_root`；`prompt_assembly` 双根（工程仓 rules/skills，应用根治理人设/segment，且治理人设/缺省段 app-first）；`builtin_tools` contextvar；`task` 子会话继承根；**同会话切仓下一轮换根**。
  - **W6-B 初始化核心（主进程）**：`EurekaProjectInitService`（probe / 六对标物 init / 模板复制 rules+skills+agents / force 只刷新模板内文件 / 防破坏 / 决策记忆 userData）；6 个字面量 IPC；preload `window.api.eurekaProject.*`。
  - **W6-C UI**：`useEurekaProjectInit`（off→on / 切仓两时机）；`EurekaProjectInitDialog`（“不再提醒”）；`EurekaProjectInitPerformance`（scanning→lighting→assembling→done，reduced-motion 降级）；`EurekaForceInitButton`（rail/tab 右侧）。
- **独立验证（W6-D，非实现者）**：**FC11 PASS**（pytest 57 + 真核/真桥 live A→B 切根、非法 400）；**FC12 PASS**（12 单测 + 真实服务类 32/32 + 防破坏 RED/GREEN）；**FC14 PASS**（直连核 / 真桥 / **真实 TUI 二进制 ConPTY 无窗** 三面两轮 system 可检索 + 会话连续）；**FC13 通道 A 11/11 + 红先证 PASS，UI 注入 `BLOCKED`**（无隔离可注入 dev；禁触人类 Cherry 23333 / 共享核 23336 / 桥 8770）。
- **残余 / 待人类活测**：FC13 UI 注入（点 eureka / 切仓 → 弹框 → 初始化落盘 / 已存在不弹）需人类在 Cherry 实测或另起隔离 dev 补 CDP；读面显示工程仓根可另取 `session.created.data.workspace_root`；旧 `EurekaProbeButton/useEurekaProbe`（8 目录口径）建议删除/改指向；**流程残余**：FC11/FC14 live 为自建隔离 harness，未走 `test_entry_adapter.py`（适配器无该 recipe），正式 MDLT 证据链建议补 recipe。
- **task_id**：W6-A 父 `ses_dcacddaceffehWnkcxgDyxHUYk`（K=`ses_dcabf2a66ffejmSies2K0lJYNe` / U=`ses_dcabf0af7ffe0UrDCZoA4YMgL2` / C=`ses_dcabf0ab3ffeuc2mcsQFa4ucBF` / A3=`ses_dcaa95d4bffeCx7nf4gpbBo5RV`）；W6-D FC12=`ses_dcab36a04ffeqeCpZ0rorC6QPw` / FC13=`ses_dcab3412dffeHZfcQ7XI82ewIR`；W6-B/C 执行叶缺失（未获 task_id，不编造）。

## 2026-12-02 增补 · f44-runtime-bundle W1（主线程 G2）

> 人类裁决：Q3_K_M 焊入、仅本地无网络兜底、GPU 优先 CUDA→Vulkan→CPU、eureka 工具 best-effort 全开仅警告、打包后置、22 skill 全一般化。四锚 `.trae/specs/f44-runtime-bundle/`；变更档 `.trae/documents/20261202_模块0_f44-runtime-bundle.md`。

- **W1 三叶完成**：
  - **F44-A 本地模型运行时**：`resources/runtime/**`（Q3_K_M + cpu/cuda/vulkan 三后端，≈1.41GB，gitignore）；`EurekaLocalModelService`；CPU/Vulkan 真机 live（`/health` 200、`/v1/chat/completions` 200；Vulkan `-ngl 99`、`layer 0 assigned to Vulkan0`；CUDA `--list-devices=none`）；49 测试 + FC1/2/3 红先证；无标准 provider 注入 `eureka-local`；`ModelFallbackBanner` 全局；工具 `degraded=true` 审计。
  - **F44-B 三层根/Resolver**：`ledger/runtime_architecture.md` + `runtime-manifest.example.json` + `runtimePaths.ts`；18 测试 + 变异体红先证；`.nodejs/...-win-x64/` 解压不完整（无 node.exe）已登记。
  - **F44-C 技能一般化**：22/22 扫描 PASS（105/105 文件），9 改（G2/G3/X1/eureka-migration/M4-ring/M4-ten/S5/X2/X4），13 复核未改；RED 双跑 + 独立复核。
- **W2 F44-D 独立验证**：FC1 PASS（49+18 独立复跑；CPU/Vulkan live；真 dev-250 主进程 `running vulkan@11822`；默认 `eureka-local` + 端点 200 中文）；FC2 PASS（live DOM 双态互逆）；FC4 PASS；FC5 PASS（22/22 + 独立 RED）；**FC3 PASS（单元+代码）/ live BLOCKED**；**FC6 BLOCKED**（FC3 live + 热加载 live 未全绿）；f29 W6 回归 39/39；benchmark 自测 PASS（CPU 53.14 t/s）。UI chatbox/eureka 实际回合 = UNDECIDABLE（dev-250 assistant-model 绑定错误）。task_id D=`ses_dc9fd0b69ffebslkVv24gAzwKA`。
- **W3 补口**：**F44-A2** 修 hydration 竞态（provider-settled gate；18 tests + 红先证；task_id `ses_dc9e59fe0ffeg0Vuprxho18vcJ`）；**F44-D2** 真 eureka `read` 工具审计 `degraded=true`（成功/失败两路、失败不阻断）→ **FC3 live PASS**；chatbox 真回复「我是Qwen…」→ PASS；R5 PASS；**F44-D3** 全隔离私有核（新代码）临时仓 `.eureka/rules` A→B 第二轮生效 + 同会话 `location=B` 逐轮切根 + RED 无 location 回主仓 → **热加载 live PASS、FC6 PASS**。D2 的失败根因 = 共享核 23336 旧代码，非产品缺陷。
- **三值**：FC1/FC2/FC3/FC4/FC5/FC6 = **PASS**；f44 = **程序级闭合（packaging defer）**；不宣称打包/目标机数据完成。
- **F44-E 打包设计**：`ledger/packaging_plan.md`（packaged 布局 / extraResources / before-pack 九步 / 三层根 / 平台矩阵 / 干净机验收）；**设计完成、执行 defer**。
- **task_id**：A 父 `ses_dca2a2d32ffeDDSC4rzRK7056f`（A1/A2/A3/A4 见 tasks）；C 父 `ses_dca29d54fffenZYdhZ0z1Q30bf`（四叶 + 复核见 tasks）；B 单闭包缺失；D=`ses_dc9fd0b69ffebslkVv24gAzwKA`；A2=`ses_dc9e59fe0ffeg0Vuprxho18vcJ`。
- **残余（accepted）**：F44-E 打包设计 defer；i5/E3 目标机真机数据；字面 UI `/agents` 点击入口未驱动；X1 T1 有界化；manifest TODO；`.nodejs` 解压不完整；audit 路径打包后 userData；traceAggregator 既有类型错误。

## 2026-12-02 增补 · GUI 可用性修复（人类 12 项；主线程 G2）

> 人类 2026-12-02 指令「授权你对界面可用性进行修复」+ 1–12 逐项。变更档 = `.trae/documents/20261202_模块8_GUI可用性修复.md`；写面 = `cherry-write-surface.md` **Y 组**（逐文件列名）；每节点显式召回 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）。

- **P0 运行面（已修并真机验证）**：
  - **首启 apiKey 分叉**：renderer store key ≠ 主进程 config key → `/v1/agents`、`/v1/models` 全 403、engage 失败。修 = 主进程 config 为权威 + `init.ts` rehydrate 后对账回写 + `useAgentClient` 优先权威 key（不新增 IPC）。真机 dev-231：`/v1/agents`/`/v1/models` **200**，eureka engage **成功进入 /agents**。
  - **provider seed 未落 store**：修 = seed 在 rehydrate 后应用 + 回读校验 + 幂等再应用 + `persistor.flush()`。真机：`deepseek` enabled/key 35、`defaultModel=deepseek-flash`，聊天页 banner 消失，chatbox 真回复 `OK`（Tokens 62/137/125）。
  - **输出不完整**：修 `thinking_callbacks` 丢块竞态 + `textCallbacks` 的 `TEXT_COMPLETE` 无块丢弃与空文本覆盖。真机干净 eureka 回合：`EUREKA-OK` + thinking 块，无 `chunk_dropped`/`text_complete_without_block` 报错。
- **GUI 面（通道 A 全绿 + 部分真机）**：
  - **3 工具折叠**：按工具名相邻折叠；纯同名组折叠头显示「工具名 ×N」（`bash→执行命令`、`read→读取文件`、`list→列出文件`、`write→写入文件`），思考/文本打断；混合组保持「N 个工具调用」。
  - **5 标签 x**：`HorizontalScrollContainer` 滚动按钮不可见时 `pointer-events:none` + CloseButton pointerdown 阻断；真机点击 Eureka 标签 x → tab 数 2→1、回 `#/`。
  - **6/7/8 规划/整理进展**：规划按钮 armed 凹入（`aria-pressed=true` + inset shadow）+ 输入框「规划模式」chip；发送后 MAIN_TEXT 内 marker + metadata，消息气泡折叠显示「规划模式」可展开，模型收到 prompt（真机模型按 X4 规划协议回应）；「锚点净化」改名「整理进展」+ 人类给定 tooltip；点击走 runtime pending auto-send（不清 session；无 session 先建默认会话）。**未真机触发自动发送**（避免 Homura 改写共享锚点；通道 A 覆盖）。
  - **9 重复按钮**：删聊天流上方隐藏侧栏与右侧伸缩/侧栏重复按钮（保留页面级）。
  - **10 强制初始化**：位置不变；`FolderCog` + 警示色/徽标 + 全文 tooltip + 二次确认（不再像普通刷新）。
  - **11 搜索**：恢复聊天流右上搜索按钮并接既有 `ContentSearch`；真机点击出现「搜索」输入。
  - **12 顶栏**：删 eureka、session 名；保留星、模型、工程仓名；真机显示 `deepseek-flash | Cherry-deepseek` + `eureka_agent`。
  - **4 左侧 Agent 身份行**：溯源结论 = 「多 agent 切换/新建/编辑/删除」是 **cherry v1.9.13 原生**、eureka 单 agent 不需要；AgentRow 本身是 f30 B6 D5b 的身份行。已**删掉 cherry 管理菜单**（含 +/切换/新建/编辑/删除），保留静态星+名称（f30 语义）；编辑仍可从星头像点击 `AgentSettingsPopup`。
- **验证**：通道 A 合并 11 文件 **71 passed** + main config **2 passed**；WP3/WP6b/WP1a/WP1b 各自 RED→GREEN；i18n check 通过；本批文件 tsgo 零错误。真机 dev-231（offset 231，vite 5404 / cdp 9564 / api 23564 / 共享核 23336 / 桥 8770）**保持运行供人类试用**。
- **task_id**：侦察 R1 `ses_dca16d25affeBu262RY8zew61l` / R2 `ses_dca16b294ffe9bseU8fSvgadN0` / R3 `ses_dca16904affeTNoViMyRKWRHC5` / R4 `ses_dca166484ffes8OJB7lX31jmnA`；WP6 溯源 `ses_dc9fe6d71ffeGkMFyKBtpcEHFy`；WP6b `ses_dc9da4168ffeQeQfSokrKOkjm7`；WP1a `ses_dc9fe42f6ffeji32kabk6LIJse`；WP1b `ses_dc9fe2833ffewijHuysbFCaUhd`；GUI lead `ses_dc9fdd87dffeNEZeThuUTu62KT`（L-Shell `ses_dc9f32731ffed8sxYpMpTshxKj` / L-Tools `ses_dc9f31c45ffeoYrYRTTE03NE0Q`（已续接 WP3b）/ L-Plan `ses_dc9f313dfffeaxWcJZZYx94dB4` / L-Search `ses_dc9f30cfbffeM64Yg0VwV8IIad`）。
- **残余**：① 整理进展自动发送未真机触发（治理副作用；需人类试用确认）；② 工具折叠头 live 仅见修复前 `list ×3`，WP3b 后以单测为准，需人类肉眼复核；③ 全局跨 agent 历史搜索不在本批（仅聊天流内）；④ 主进程配置修复需重启生效（已重启 dev-231）；⑤ `upcLiveProjection` 2 个既有失败与本次无关（还原后同样失败）。

## 当前基线（磁盘可证）

| # | 基线 | 证据 |
|---|---|---|
| **A1** | **三线锚点 program-level 闭合**（非技术全绿）：F34 四锚 append `已闭合（program-level, human directive 2026-11-24）`；F701 gen18 FIXED `sha256:f2a67af398cbbbbbf599c02377f7aa6d3d02624284580939ae478b0a3cd8d823`；F701-a gen9 FIXED `sha256:21d64ef08fa1b085ef9251370d6ccaebf40e9ecaedc72934b656bc68a570439d` | 变更档 `.trae/documents/20261124_模块0_F34_F701_F701a闭合.md`；`.trae/specs/f34-subagent-hang-guard/` 四锚；`test_reports/homura_closure_20261124/gen18_sha256.txt` / `gen9_sha256.txt` |
| **A2** | `anchor_validate` verdict=PASS / **block=0** / warn=2（`AH-MISSING`×2，F701-a legacy 头）；F701-a ledger 原值 `52/25` + `STILL_NOT_ELIGIBLE` 保留、未伪填 | `test_reports/homura_closure_20261124/integrity.json` |
| **A3** | **R18 性能基线（n=21，唯一权威口径）**：root p50/p95 = **811.4 / 976.0ms** vs 旧核同新桥 **993.5 / 1144.8ms**（Δp50 −182.1，95% CI[−286.6,−98.2]）；分段 B_bridge 629.1→481.0；child p50 **209.8** / p95 **2049.1 = FAIL(p95>300)**（R17 P5 为 207.3 / 258.6） | `test_reports/r18/R18_REPORT.{html,md}`；变更档 `.trae/documents/20261124_模块0_R18停止时延内核join异步化.md` |
| **A4** | **磁盘止血（程序级闭合）**：工程 ≈139GB → **≈70.0GB**（test_reports 112.3→**57.32GB**）；F1–F8 + R1/R2 修复；通道 A 五案全 PASS（207 例） | 变更档 `.trae/documents/20261121_模块0_磁盘空间止血与写面治理.md`；`test_reports/f40_test_adapter/runs/20261124T0236*` |
| **A5** | **运行栈**：以 `test_reports/runtime_ports*.json` + 实际监听 owner 为准（`status_20261123_mdlt` 的「23336 / 8770 未运行」已被磁盘实测反证：四端口 LISTEN；C-02 登记于 ANCHORSHISTORY §四-14） | 端口实测 |
| **A6** | **GUI-116「会话改动」diff 修复（2026-11-27）**：根因 = 2000 文件窗口被 `test_reports`（≈486k）/`sandbox` 吃光 ⇒ 生产 manifest `modules=0`，深层源码改动不可见；修 = 分档优先级 + 12000 窗口 + `target/out-offset-*` 跳过 + 低优先目录不击穿缓存 + added 空前态全新增 diff。真机 dev-96：`diffNodes=22/24`、弹层出现、深层 modified/added 均出 diff | 变更档 `.trae/documents/20261127_模块8_GUI116会话改动diff修复.md`；`test_reports/gui116/`（closeout + run-scoped measure/截图） |
| **A7** | **GUI-003/004 档位坏按钮修复（2026-11-27 已闭合）**：根因 = 桥 `_handle_apply_mode` 致命事务内 `reload_config_light()` 对 prokaryon 恒 `POST /config/reload` 404 → 整事务回滚 → 500 → 渲染层回滚档位（sage→sage）。修 = reload 移出致命事务改提交后 best-effort（失败仅 WARNING，对齐 `/api/madoka/state`），persist+audit 仍原子；`prompt_segment_reloaded` 如实。通道 A `test_u0_mode_control.py` 33P/6S + 红先证 AssertionError；通道 B full 隔离 dev-82 真机点击 `sage→command` PASS（桥 tier=command / `bridge_mode.json`=指挥档 / 审计 常规档→指挥档 / `http500_seen=false`）；残余 = MDLT 正式 recipe 待 G-B 注册（`--mdlt-gate warn`） | 变更档 `.trae/documents/20261127_模块0_档位切换reload致命回滚修复.md`；证据 `test_reports/f702/f/tier_fix_live_retry_20261127T152837Z/evidence/eureka_tier_live/`；manifest `.opencode/skills/mdlt-machinery/references/manifests/eureka_tier_live.md` |
| **A8** | **f29 W6 工程仓初始化/逐轮热加载（2026-12-02 program-level）**：FC11 工程仓穿透 / FC12 初始化核心 / FC14 热加载（含真实 TUI）PASS；FC13 初始化 UI 活测 BLOCKED（并入 F44-O）。f44 D3 全隔离私有核复核 per-session `.eureka` + A→B 热加载 PASS。 | `.trae/specs/f29-runtime-config/` 四锚 §十五/tasks v23/checklist §二十九/note §二十八–二十九；`test_reports/f29/w6/**`；`test_reports/f44/d3/**` |
| **A9** | **f44-runtime-bundle（2026-12-02 program-level，packaging defer）**：Q3_K_M（432,041,824 B，sha256 `590D2479…1469D0`）本地降级；CPU/Vulkan live；chatbox/eureka 本地；降级横幅；工具 `degraded=true` 审计；22 skill 一般化；三层根/Resolver；FC1–FC6 PASS。F44-E 打包设计完成、执行 defer。 | `.trae/specs/f44-runtime-bundle/` 四锚 + `ledger/packaging_plan.md`；`test_reports/f44/**`；`cherry-studio-v1.9/resources/runtime/**`（gitignore） |

## 未闭合项（接续必须带走）

- **B1 R18 尾部**：child p95 尾部（同 target 3 尾 392.3 / 2049.1 / 2814.1，跨进程分裂 + 低 avail 带）；B_bridge 残差（仍高于旧核 300.3）；Delta 队头 / 停止确证未量化。
- **B2 F702 program-level 收口（2026-11-28）**：门 = **R15 收口（program-level，人类签收）+ F701-a 形式校验（17/17）**；V2(G07)=批准 / V5(G19)=A 已裁。**面-A 交接完成**（`test_reports/f702/gate/GATE_RECORD.md`、`test_reports/f702/r15/CLOSURE_RECORD.md`、锚点 v2.2 gen2）。**F702 已 program-level 收口（2026-11-28，残余 accepted）**：面-B 签收、面-C 收口、面-E 机械可验到极限、面-D 待签收；面-A 余项与 FC12/R15 残余按 F702 闭合对齐档保留。
- **B3 HSG / H-14f 人类签收未发生**；三镜 OI-1（历史死代码）/ OI-2（`public/schema` active 枚举，s0601 候选）/ OI-3（serve 动态活测）仍 open。
- **B4 F35 未全局闭合**（V4 已批准全冻结 + 代码级接线完成，`root_pacing` 生产者缺位）；原七字段残余清单漏列，本清单已补。
- **B5 G20 无关闭记录**：新核 SSE `part.text` / `message.assistant` 未被桥 `DELTA_EVENT_TYPES` 与主进程 `TYPE_MAPPERS` 识别，H1/H2 BLOCKED；此后无一处声明已修。
- **B6 MDLT 未闭合 8 项**：U2 陈旧映射 404 / U3 `sessions.index.db` 跨实例 / U4 `madokaEnabled=false` / U5 seed 明文 / 核健康根修 / `input_ok` 抖动 / `parallel_pairing_full` 未演练 / 多栈 guardian 抢绑。
- **B7 磁盘残余 6 项**：r15 / r16 / f17_r4 ≈8GB 判据证据未动；dev70 / 77 stdout ≈6.4GB（被引用）；baselines `.json` 无配额；cold 归档 20GiB 仅告警；整房箱创建者未定位；正式取证未覆盖 `kernel_guardian` 侧。
- **B8 已裁暂缓 / 未起**：启动面 D7（f34 挂起守卫入复活链）/ D8（OS 自启）经人类裁决暂不纳入；R17 dedicated 8781 / 23342 未起。
- **B10 f29 W6 / f44 残余**：f29 W6 FC13 初始化 UI 活测（并入 F44-O）；f44 packaging/signing/体积（F44-E defer）、i5/E3 目标机 benchmark、字面 UI `/agents` 点击入口、X1 T1 有界化、manifest TODO、`.nodejs` 解压不完整、audit 路径打包后 userData、`.opencode/skills` 镜像未同步（本批只改 `.eureka/skills`）；f44 未宣称打包/目标机数据完成。
- **B9（2026-11-27 新增 · 已加固与实机验证）prokaryon 租约心跳**：缺陷 = 活跃 turn 在检查点之间阻塞 >TTL 时租约仍过期（`lease_expired` 回收杀在飞 turn，f38-b 空窗根因）；根因 = 心跳 cadence 与续租 margin 不自洽（默认 TTL 30s 下 beat 全落在续租窗口外、到期点 renew 得 STALE → 首次即静默停跳）。**修复链**：①`execution.py::lease_heartbeat_interval_s`（`interval=min(10, ttl/3, margin/2)`，默认 ⇒ 2.5s）+ 连续失败可见化；②加固 R1–R4（FENCING_STALE→fail-closed `lease_lost_reason` 不 re-acquire / 心跳锁 `acquire(timeout=interval)` + `lease_heartbeat_lock_timeouts` / legacy 也起心跳 / 墙钟与 TTL 错配仅可观测）；③第四轮窗口内退避重试（`LEASE_RENEW_MAX_ATTEMPTS=5`，0.2/0.4/0.8/0.8s，锁外 sleep）⇒ renew 连续失败 k≤4 可恢复；④shard exec `/healthz` 新增三只读计数。**默认 TTL / fencing / `expires_at<=now` 判定均未改**。**进程级实机证据（红队，真 provider `deepseek-flash`）**：B1 长阻塞 42.2s→completed、lease span≈42s、`lease_expired=0`；B5 并发两会话各终态正确；B6 隔离 dev 栈 2/2 completed（`drive=kernel-http`，CDP 未达）；C2 k=1..4 恢复 / k=5 可见过期；C3 B1/B2 回归通过；C4 shard 计数出现且递增。**GN-004 三轮，最终「警示放行」**（核心 FIXED 采纳；指出口径与漏项，已第六轮补全）。**契约级 open → 已裁并落地（人类 2026-11-27：G1=A / G2=B）**：G1 接受 `idle+reason=lease_expired` 为收口语义（不改 `TERMINAL_REASONS`），桥侧仅 add-only 透传 `reason`（`u0_kernel_adapter._map_v1_event`），桥与 cherry 早已把 idle 当终态；渲染侧 follow-up R1–R3 已登记（只读审计，未越权写 cherry），见 `.trae/documents/20261127_模块0_租约过期收口语义.md` + `test_reports/f701a/g1_consumer_20261127T061656Z/`。G2 router `/healthz.lease` 后台聚合（TTL 2s / 单 shard ≤500ms / 并发≤8 / 上限 32 / 请求路径只读缓存；不可达→`null`+`partial`/`unavailable`，**不假 0**），契约 `execution_contract@0` 0.2.0→0.3.0（additive MINOR），并把测试闸门回钉 `>=0.3.0`（防版本回退），见 `.trae/documents/20261127_模块i_router租约计数聚合.md` + `test_reports/f701a/g2_router_healthz_20261127_141453/`。**GN-004 复审二（G1/G2 落地）**：事务 `gn004-prokaryon-lease-heartbeat-20261127-04` 已提交（等待终态；前三次观察均已有实质结论，其中最终一次「警示放行」的 4 处口径问题已第六轮补全）。**残余**：k≥5 按设计过期（可见）；回收依赖读路径（`state()`/`list_sessions` 触发，心跳死亡后任何 GET 仍杀 turn）；UI/CDP e2e `BLOCKED`（CDP 握手超时 + 既有 G20/H1/H2 渲染缺口，不与租约混判）；死常量 `LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES` 待清理；环境债 70+ 个 2026-11-26 起 `shard_worker --port 0` 孤儿（非本轮、未按名清理）；f38-b note「跨模块待修」登记已过期，待该支线 owner 回执。**证据**：`.trae/documents/20261127_模块i_租约心跳默认TTL修复.md`（§补记一~六）、`test_reports/f701a/lease_final_20261127/FINAL.md`、`test_reports/f701a/lease_redteam_20261127T114213Z/{phaseB,phaseC}/`、`test_reports/f701a/lease_hardening_20261127T050637Z/round4/`、`test_reports/f701a/lease_heartbeat_indep_20261126T164535Z/round2/`。**最终 sha**：`execution.py`=`3eafe81d6575af3d10a16c73c246eb9217702f513c354a4b2216eaa7dd301059`。

## 下一步

- **C1 R18 后续**：child p95 尾因归因（跨进程分裂 / 低 avail 带）、B_bridge 残差收敛、Delta 队头量化。
- **C2 PKG-U（consent 2026-11-27 已过期）**：如仍需生产规模 G1 定向 trace，须重新请示人类；本轮不执行。
- **C3 F702 program-level 收口（2026-11-28）**：面-B 签收、面-C 收口、面-E 机械可验到极限、面-D 待签收；残余按 F702 闭合对齐档保留（不宣称技术全绿）；证据 `test_reports/f702/F702_CLOSURE_ALIGNMENT_20261128.md`。
- **C5 f29 W6 / f44 下一步**：F44-O 首启 onboarding（工程仓选择/初始化/模型选择/Runtime Doctor，承接 f29 W6 FC13）；F44-E 打包执行（待人类确认签名/体积/窗口）；i5/E3 benchmark 包目标机执行；字面 UI `/agents` 点击入口；R18 尾部归因。
- **C4 锚点净化后续**：三波已闭合（current-note −75.5% / AGENTS 状态段 / 任务族折叠 14 族 53 件 sha 全对账）。**残余**：① 未折叠 6 族（f30 / f9 / f32 / f31 / f23 / s3a）待 owner 回执；② 22 条待裁项（R-01..R-22，含 F702 门 vs R18 已改产品码、双 HSG root、W1-β 口径、AH §四-11~§四-20 结构位置）；③ `ANCHORSHISTORY.md` 255,004 B 触发按域拆分评估（本轮不拆）。**第四波（2026-11-27）**：current-note F702 状态对齐 + 新增 F702 路由行；入口 = `.trae/documents/20261127_模块0_锚点净化第四波.md`。**2026-12-02 对齐**：f29 W6 + f44 program-level 收口，见本文件首屏七字段与 `.trae/documents/20261202_模块0_锚点对齐_f29W6_f44.md`。

## 风险

- **D1 密钥**：R18 早前误打印 `opencode.json` 泄露 DeepSeek key，已脱敏 20 处、残留 0，**建议轮换该 key**（清单 `.trae/documents/20261124_模块0_R18密钥脱敏清单.json`）。**2026-11-26 f42 主线程再次误回显同一文件（`ConvertFrom-Json` 失败）⇒ D1 复发；强烈建议立即轮换该 key。**
- **D2 运行链 P0 设计缺陷未修**（prokaryon 无看护 / lease 无 TTL / 桥 `kernelChannel` 读缓存且半死不置 down / `counters()` 吞异常造假绿 / 多栈竞抢共享桥）→ **故障会复发**。**（2026-11-27 更新：其中「lease 硬 TTL / 活跃 turn 不续租」一项已修——心跳 cadence 与续租 margin 不自洽致默认 TTL 下零成功续租；修复已由独立复核判 FIXED，见 `.trae/documents/20261127_模块i_租约心跳默认TTL修复.md` 与 B9；本行其余项仍 open。）**
- **D3 写者冲突**：current-note 在 2026-11-24 盘点窗口内曾被并发改写一次（139,260 → 143,228 B）；Wave1 落笔前已重算 sha256 比对一致。
- **D4 七字段陈旧**（2026-12-02 已再次对齐）：现行七字段为 2026-12-02 断面；2026-11-27 断面已标历史保留；更早原文见 ANCHORSHISTORY §四-19。
- **D5 S5 阶段 E·W1 口径**：current-note 内无 ≤2026-11-24 的更新，唯一来源为 2026-11-04 口径（`.trae/specs/s5-finalization/spec.md:17`）→ **待人类裁定**。

## 现行约束（非进度、仍生效；原文 → ANCHORSHISTORY §四-17 / §四-19 / §四-20 与归档 `03`）

- **F702 规划基线**（**v2.2 / gen2 已固定**；四锚 + FOLLOWUP sha 6/6，`anchor_validate` rc=0 / block=0）：36 点 / 6 波次 / 9 个 [P] 组（含 P-EF-1）/ MIS=12 / 令牌 25 / 覆盖 29/29；人类 [V]：V1=A（`interrupt()` 接 TX4 14 字段）、V2=批准（G07 MINOR）、V3=完整开放 shell + `public/` OS 级只读（无审批门 / 无沙箱）、V4=B（`task` 默认异步 + 同步兼容开关）、V5=A（tool_intent 默认给工具）、V7–V11 已裁、V12 取消、V6 预注册；**执行门 = R15 收口 + F701-a 形式校验 → 2026-11-25 已 OPEN**。
- **N 口径**（2026-11-15 裁决）：**N 不设产品硬上限**；本阶段实验 / 验收基线最高 **160**，N 档 `10/20/50/100/160`（每档 21），**N=200 不做**。160 为阈值设计语义（防无界过度工程），非产品上限；`MAX_SUBTREE_NODES` 已降为可配置采集安全界（默认 256 + 时间预算 + 显式截断）。FPS 目标 60fps（`p95 frame_time ≤16.7ms`）/ 底线 30fps（`p99 ≤33.3ms`），不锁 60。
- **档位语义**（f26）：狂奔档 = 指挥档关闭人类干涉版（禁止 question / 对齐、未闭合不得终止 / 暂停）；治理权委托边界：资源自主处置不骚扰人类 / 契约变更视作预授权 / `public/` 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关人类裁决；**指挥 / 疯狂档均强制显式调用 `G0-zero-mask-meta-discipline-ritual`**。

## 口径更正登记（2026-11-24 锚点净化）

> **frontmatter 去重（C-01）**：原 `status`（L10）与 `status_20261107`（L11）两键同文、均停在 2026-11-07，原文为「2026-11-07 现状对齐：S5 阶段 E · W1 进行中……**当前先做锚点净化，不跑测试**」——该「现状」已过期 17 天。现折叠为 `status_now` / `status_closed` / `status_open`；旧两键与其余 21 个历史 `status_*` 键原文逐字存 ANCHORSHISTORY §四-20 / §四-11~§四-20。
> **七字段（C-05）**：见「七字段」节首口径更正登记（旧块标题「2026-11-07 09:xx 历史状态」）。
> **共享栈运行态（C-02）**：`status_20261123_mdlt` 的「共享核 23336 / 桥 8770 当前未运行（仅 8779 / 23333 在听）」被磁盘实测反证（23336 / 8770 / 8779 / 23333 四端口均 LISTEN）；现行以 `test_reports/runtime_ports*.json` + 实测 owner 为准，原文存 ANCHORSHISTORY §四-14。
> **F702 门状态对齐（2026-11-25）**：按人类指令「检查。对齐现状，更新锚点」，由 F702 面-A 权威主线程回写 `status_open` / 七字段 6 / B2 / C3 / 现行约束 F702 行。**改动依据** = `test_reports/f702/gate/GATE_RECORD.md`（门 OPEN）+ `test_reports/f702/r15/CLOSURE_RECORD.md`（R15 program-level 签收）+ `.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json`（v2.2 gen2→gen3）。**旧文原文（保留可回溯）**：①`status_open` 原含「F702 执行门（R15 未收口）」；②七字段 6 原为「F702 两裁 + R15 收口」；③B2 原为「F702 未闭合：执行门 = F701-a 闭合 + R15 收口……R15 无任何闭合记录；V2/V5 待裁」；④C3 原为「F702 两裁 + R15 收口 → 未过不得发生产品改动」；⑤现行约束 F702 行原为「v1.4……V2/V5 待裁；执行门 = F701-a 闭合 + R15 收口」。
> **REMINDER-C-START 已按约删除（C 已启动，2026-11-26）**：人类 2026-11-26 确认「批准，授权 live 窗口；我去隔壁启动面-C」，按提醒块删除条件同步删除 `AGENTS.md` §六 与 `current-note.md` 两处提醒块；三锁证据保留于 `test_reports/f702/b/b1/SAFETY_VALVE_BASELINE.md` / `test_reports/f702/b/b3/VERDICT.md` / 面-C 写面 mtime 记录。

> **F702 状态对齐（2026-11-27）**：`status_now/status_closed/status_open`、全局判断、七字段 1/3/4/6、B2、C3 原写「面-B/面-C 可起 / 面-C 等 B1」（2026-11-25 门开口径），已被磁盘反证（面-B 11-26 签收、面-C 收口、面-E 在飞）；旧文原文逐字存 [ARCHIVE_current_note_F702_status_old.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/purification_20261127/ARCHIVE_current_note_F702_status_old.md)（快照 [pre-purification](file:///d:/eureka_agent/.trae/documents/archive/anchors/purification_20261127/current-note_pre-purification.md)）。同批已按人类授权回刷 `zhongda/INDEX.md` + `F702-control-surface.md` 面-E 状态（快照 `purification_20261127/F702_zhongda_pre/`）。

## f42-tui-surface 断面登记（2026-11-27 · 主线程 G2）

> **权威四锚** = `.eureka/.anchors/specs/f42-tui-surface/`（FIXED **v2.3 gen7**）；**Phase 1 证据** = `test_reports/f42/phase1/PHASE1_CLOSURE.md` + `EVIDENCE_INDEX.md`（71/71）；**语义复刻** = `test_reports/f42/semantics/**`（511 项）；**接线与全量** = `test_reports/f42/wiring/**` + `test_reports/f42/mdlt/WAVES/W8_FINAL3.md`（251 案）+ `LEDGER_ROBUSTNESS.md`；**主线程台账** = `test_reports/f42/_ledger/MAIN_THREAD_LEDGER.md`。

- **已交付**：`modules/模块16_TUI终端面/`（Rust 单文件，release exe **2,550,272 B** / sha256 `15DAE565…CF0F67`，`cargo test` **327 passed**）；`public/schema/surface/surface_protocol.schema.json` **1.0.0**；cherry **8 文件**（深链 / 起源令牌 / 一键拉起 / 协议注册）；MDLT `f42_p11`–`f42_p19` 升 **1.0.0**；语义清单 511 项；MDLT 全量 **251 案**；桥 **add-only** `GET /api/session`；账本重复序列鲁棒性（tolerant 折叠 + fail-soft + `/healthz.governance`）。
- **点级三值**：**已闭合** = P1.0 / P1.5 / P1.6 / P1.7 / P1.8 / P1.9；**未闭合** = P1.1 / P1.2 / P1.3 / P1.4；**单元整体 = 未闭合**。
- **追加批 2（语义复刻，2026-11-27）**：七域 227 案 = 218 PASS / 0 FAIL / 8 BLOCKED(Phase 2) / 1 UNDECIDABLE(platform)（当时口径；已被追加批 3 取代）。
- **追加批 3（接线 + 全量 MDLT，2026-11-27）**：**251 案 = 249 PASS / 0 FAIL / 0 BLOCKED / 2 UNDECIDABLE(platform IME)**（raw 247/2，2 例 flaky 经 2 轮重跑全 PASS；空帧 0 / 零断言 0）。接线内容：桥 add-only 会话列表、历史水合、question_card 真链路（`governance/submit`→SSE→回执）、`@` 补全（50k 查询 p95 4.97ms）、静态模型/agent。**permission/授权语义按人类裁决彻底切除**（仅保留治理问询卡）。账本事故：`submission_events.jsonl` 重复 seq 致桥启动崩 → 定点修复 + 一般性 tolerant 折叠/fail-soft（9 单测 + 971 事务交叉校验全等）。三值 = **未闭合**（CP6 待人类试用签收）。
- **残余**：**R1** thinking 帧未观测（模型未发，非缺陷）；**R2** manual 态追新未直接观测（UNDECIDABLE）；**R3** 真机粘贴 UNDECIDABLE（ConPTY 无法注入 CSI paste，代码已修 + 单测绿）+ IME 组合态 BLOCKED(platform)；**R4** root 真实裁决 BLOCKED（prokaryon 无 permission 生产者、桥 reply 较验前拒）；**R5** TX4 14 字段真帧 / SSE 断线续读未单独取证。
- **判定口径（2026-11-26 人类裁决）**：SurfaceMode = **起源判定**——终端直起 / GUI 人点 = `root`（TUI 内 question 框可裁）；命令信号 / TUI 内命令 / 管道 / SSH = `spawned`（无裁决，只上行）；agent 完全模拟人类启动不在防护范围。
- **Phase 2**：入口门 **BLOCKED**（T1 面-C 工具注册 / T2 1-01b launcher / T3 3-09 无头 init 均未满足；[V2] 未发生；C1/C2/C3 未记录；且 P1.4 未闭合）。
- **回退**：V=0（无 commit）⇒ 删 `modules/模块16_TUI终端面/` + 撤销 `public/schema/surface/`（并回滚根 CHANGELOG 条目）+ cherry 逐文件快照恢复。
- **装置**：`dev-11`（offset 11；桥 8770 / 核 23336 / vite 5184 / cdp 9344 / api 23344）**仍在运行**，停止命令见 `test_reports/f42/phase1/_LIVE/DEVICE_STATE.md §四`。

## 活跃支线路由（一跳可达族入口）

> **2026-11-24 口径更正登记**：表内 **f34 / f41** 两行状态为 2026-10-19 / 11-03 时点快照（原文保真、未改写）；**现行**——f34 = program-level 已闭合（人类 2026-11-24 指令，见基线 A1）；f41 = 已闭合（人类签收；治理锚点 `F41-MDLT-STATE-20261123-03`）。其余行仍为各自时点状态。

| 支线 | 状态 | 族入口（唯一进度源） |
|------|------|---------------------|
| **F702**（核潜力释放 · 5 控制面） | **面-E 在飞（2026-11-27）**——F1 21/21 PASS / F2 UNDECIDABLE（缺 5 段器械）/ F4 BLOCKED（prereg 未冻结）；面-B ✅ 11-26 签收、面-C ✅ 收口、面-D 🟡 待签收、面-A 余项 FC10/FC12；整体未闭合 | [FACE_E_SUMMARY.md](file:///d:/eureka_agent/test_reports/f702/f/run-20261127T040439Z/FACE_E_SUMMARY.md) / [zhongda INDEX](file:///d:/eureka_agent/.eureka/specs/F702-kernel-potential-release/zhongda/INDEX.md) / [控制面](file:///d:/eureka_agent/.eureka/specs/F702-kernel-potential-release/zhongda/F702-control-surface.md) |
| **f42-tui-surface**（TUI 终端表面 · 模块16） | **接线完成 + 全量 MDLT 通过（2026-11-27，单元未闭合）**——251 案 = **249 PASS / 0 FAIL / 0 BLOCKED / 2 UNDECIDABLE(平台 IME)**；历史水合、会话列表、question_card 真链路、`@` 补全、静态模型/agent 已接；permission 语义按人类裁决切除；账本鲁棒性落地；`cargo test` 327；**待人类试用签收**；Phase 2 门仍 BLOCKED | [W8_FINAL3.md](file:///d:/eureka_agent/test_reports/f42/mdlt/WAVES/W8_FINAL3.md) / [wiring](file:///d:/eureka_agent/test_reports/f42/wiring/CAPABILITY_MATRIX.md) / [FIXED 四锚](file:///d:/eureka_agent/.eureka/.anchors/specs/f42-tui-surface/spec.md) |
| **f13-infra-sweep**（T17 增强执行体 · 基建全谱扫测） | **已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合** + **T8⑤ H2 人类终审签收**（2026-09-30「认可并批准」）+ ⑥ 上游承接回写 + ⑦ 支线闭合登记；**GN-004 终审 = 警示放行无 `[SOFT_BLOCK]`（`ledger/48`）**；**呈人类项 7 条**（O-47-11 复核 / E31 残留 / E33 桥增强建议 / E34 多开寻址边界 / E35 实例接线 / 旧 `.log.N` 处置 / O-48-3·6）待终验。旧 append-log → `archive/anchors/note/20`。 | [note/00_支线总纲与进度.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/note/00_支线总纲与进度.md) |
| **f14-session-abstraction**（会话层抽象与子会话呈现统一） | **已闭合**（2026-10-04 人类批准闭合）——F14 主体（E38~E58）+ F14d 追加批（E59~E62 + E51 重定位）全闭合；**E51 整体 = 已闭合**（V-1 四项判据落定）；**E51-b（OB-36/OB-51）= 当前不可判定**（人类裁决挂起、不影响闭合）；**I9-#4 真实打包 = 当前不可判定**（结构性）；F15（调度器/集群编排/可视化治理面板）= 预定·未启动。旧 append-log → `archive/anchors/note/20`。 | [note/00_支线总纲与进度.md](file:///d:/eureka_agent/.trae/documents/f14-session-abstraction/note/00_支线总纲与进度.md) |
| **f23-ac-paradigm-migration**（AC 范式全谱融汇迁移 · S5 阶段 E · W0 基座） | **已闭合**（2026-10-17 人类批准「批准F23正式闭合」）——B0~B1-R + E/E4/E5/E5b/E5c 全链；GN-004 全链警示放行或通过；产出 `.eureka/` 全形态（rules 9 / skills 落位 16 件〔E5c 后 13 活性 + 归档 3；E6 +3 → 现 16 活性〕/ 三族 / `.anchors/`）；闭合登记 = `ledger/closure_20261017.md`。**→ 2026-10-18 重开：E6 更正批（S0/S1 三件就地转化 + f25 定向修订；二级对齐事故更正）→ E6b 复核微调批**（人类复核四点：S0 结构对齐检查 / S1-gen 维度决策分层 / S1-merge 分层+TSL 协同态合流 / M4 描述补「TSL＝协同纪律缩写」；双通道全绿 + GN-004 警示放行〔F1/O3 修正已落〕；见 `ledger/E6_s0s1_conversion.md §十`）**——E6/E6b = 2026-10-18 人类批准「批准批核」，双批闭合**。** | [f23 spec](file:///d:/eureka_agent/.trae/specs/f23-ac-paradigm-migration/spec.md) |
| **f32-guidance-reconciliation**（规则载体一致性与误导治理 · 一级事故整改） | **已闭合（2026-10-18 人类批准「批准F32闭合」）**——事故档 + 四锚 + 补丁 + lint/sync/probe 落盘；T1 四轮 + T3 第四次 = 警示放行；V-f32-1/2 授权；P0 传染源清除批 + 二次更正批 + 元污染清污批已落；闭合批 = `ledger/closure.md §六`。 | [f32 spec](file:///d:/eureka_agent/.trae/specs/f32-guidance-reconciliation/spec.md) |
| **f24-dual-channel-suite**（全局双通道测试套装 + 语义映射表 · S5 W1） | **包圆攻坚 + P4/P5 修复批（2026-10-19）**——人类裁「要求包圆」→ 攻坚批：假阳性实证（黑盒 9F / GN-004 7F 族）、**b 类 8 项全授权落地（W1~W8 全绿）**、P1（测试侧；产品源已 fail-close）、P3 同步 E3、P2 草案在案（s0601 待上交）、CG-C1 5/5 + CG-C2 部分 + **CG-C3 SI 双 PASS（L5-c 转绿）**、CG-C4 待资源窗；**新发现 P4（治理红线·GN-004 write sandbox/public 双侧 allow）/ P5（Homura 闸门倒挂）** → 人类裁「按 A 修复」+ GN-004 审=警示放行（必改 F3/F8）→ **修复批：P4 代码阶段完成（A3 deny + module3 333 + module5 115）；P4 内核 config 阶段卡死（case C）未完成；P5 未开始**。known_diffs 24 条。 **→ 2026-10-19 P4 修复落地：阶段1（a3_declaration GN-004 组补 write sandbox/public deny 后置；module3 333P/module5 115P）+ 阶段2（内核 config canonical 整键重建 + 幂等 True；静/动复核 PASS）+ 核 4096 受控重启 live `/config` 键序已核（pid→21676）；残余 P5 待 GN-004+人类、CG-C4 待资源窗。**→ W1 条件闭合（2026-10-21）**：T3 六审警示放行 + SB-A′；CP-f24-0/1/final 已闭合；V-f24-1/2/4 批准；R-04 写入 AGENTS v39；f28-G3 = `IDEM-CAP-01`；**F24-β 预留**（S5 全部支线闭合后、分发前再冻结）；残余 B-07b / G2 UI / P5 R3/R5/R9。 | [f24 spec](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/spec.md) |
| **f24-beta-final-freeze**（F24-β · 分发前最终基线复跑/再冻结） | **预留（未启动）**——S5 全部支线闭合后、分发前执行；最终复跑通道 A/B、刷新 R-00b、对照当前冻结基线，零劣化后再次冻结；闭合 = 人类 [V] + GN-004 T3 + 冻结快照。**未执行前不得宣称分发基线最终冻结**。 | [F24-β spec](file:///d:/eureka_agent/.trae/specs/f24-beta-final-freeze/spec.md) |
| **f26-mode-switch-system**（模式与启闭体系 · S5 W1） | **F3-A 机器面 + 加固 + 受控 contract live + 8770 token gate 已闭合**（GN-004 final2 = 警示放行，无 SOFT_BLOCK）；**未闭合**：human Cherry UI live / b7 `persistentInconsistencies=13` / 生产 8770 正向令牌路径 UNDECIDABLE；8770 最终 pid **24132**（无 guardian，需恢复看护）。 | [f26 spec](file:///d:/eureka_agent/.trae/specs/f26-mode-switch-system/spec.md) |
| **f27-agent-cluster-tree**（agent 集群树 · S5 W1） | **已移交 W1-β（2026-10-19 人类裁决：f27 挂起 + 隔壁线程；F34+F27 并列运行）**——原线程退出；contract 裁决 / IS2 / F34 联动（D1~D3）均由 W1-β 承接；移交锚点 = `20261019_模块0_F34F27_集群树仲裁联动协同.md`。原状态（2026-10-17）：——B0 契约冻结（C1/C2/C3）完成 + B1/IS1 两叶完成（WP-A 纯函数层 29 绿 / WP-D 终止+留言 main 22+browser 9+preload 6 绿；回归 657 绿）；**IPC 落位已裁 = b 正式契约化（s0601 链上：草案 `subagent_cluster_actions` 1.0.0 + 适配包 GN-004 警示放行 `ses_eb64cbec0ffek6NYoI5O5I1o66` → contract 已受理〔`awaiting_human`，`f27-cluster-ipc-v1.0.0-20261017`〕）；IS2 待落定**。 | [f27 spec](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/spec.md) |
| **f30-brand-presentation**（品牌与表现层统一 · S5 W1） | **收尾推进（2026-10-19）**——配色定稿 **03 Ember 暖橙** + D5a-r2 整体批准 + 动效通过（GN-004 审=警示放行）→ D5b 全实施（α→δ：Madoka 开关 + 清理面 + AgentRow；通道 A 26/26 + 通道 B J1~J6 red-green-ok）+ B2 定稿（Ember 全套 + 转曲）+ **字体换 Inter（OFL）重转曲** + **B3 置换 18/18** + B4 更新铲除（UPDATES_DISABLED + publish 移除）+ i18n D8~D10（scan 436→244；sidebar_title=Eureka）+ **残余清除批**（品牌面/死键 13/i18n:check 修复/resources/配置三件）；未决项已登记（保守保留项/法律文本/功能标识迁移/托盘观感一瞥）。**→ H1 终裁：已闭合（2026-10-21）**；品牌资产归档 `modules/模块11_品牌资产/`（28 文件 / MANIFEST 0 不符）；U15 推荐包（⑥保留/⑦自用声明/⑧兼容别名/⑨另批/⑩排序修复 i18n:check 0/⑪转 f26 W2）。 | [f30 spec](file:///d:/eureka_agent/.trae/specs/f30-brand-presentation/spec.md) |
| **f31-architecture-audit**（架构审计与清理 · S5 W1） | **执行与收口推进（2026-10-19）**——B1/C-01/C-02 全完成（CP-f31-1 闭合；G-f31-2 全裁含 Q3/Q9/C02-054 重裁）；**T6-A 执行**（cherry-studio/ 仅 .git；v1.9 完好）+ **D2 引导切除**（Router 引导门已切；RED/GREEN + 核侧命中；GN-004 检查点审=警示放行）+ **P1-A1/B1 两叶完成**（product_*.md 43789B/44278B；台账已回填）；**原 L1 两次卡死（case A/B）→ 已弃用（R4）**；新会话接续批：D3-A 半成品（seed_instance.py + assert_provider_ready.py 在案）、会话异常终止待续（验证 battery / 手册候选 / C-03 / GN-004 T2/T3）。**→ W1 审计闭合（2026-10-21 人类终裁）**：M4 确认；P1-C1 **216 = 可切 67 / 需适配 7 / 保留 142 / 不可判定 0**（3 探针已执行）；D3-A 最小修复追认、C-f31-6 条件解除；F4 共享核 `POST /config/reload` 200 已验证（no restart）；残余 = 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 正式替换（可选）。 | [f31 spec](file:///d:/eureka_agent/.trae/specs/f31-architecture-audit/spec.md) |
| **f33-cherry-skill-harvest**（上游技能清收转化 · 追加支线） | **收口（2026-10-19）**——B1 转化 3 件（demand-first-review / code-review / react-best-practices → `.opencode/skills/`）；B2~B4 删除（95+102 件 + scripts/CI/引用面；对账 0 残留；协同通告在案）；**GN-004=警示放行**（`ses_ead3c3145ffefwoB59Jdf4zp0Y`）；**H1 已批准闭合（2026-10-21）**；G6 产品面孤儿（24 件）/D1/D2/D7 收口后残余登记；v2 副本随 T6-A 删除（可逆）。 | [f33 spec](file:///d:/eureka_agent/.trae/specs/f33-cherry-skill-harvest/spec.md) |
| **f34-subagent-hang-guard**（subagent 无响应仲裁 · 追加支线，人类 10-18 立项） | **已立项（2026-10-19）**——机制：会话窗口（默认 15min）无活动 → 强制终止 + 上级「疑似卡死」上报（判「无活动」非总时长；特批参数可放宽；全类型全覆盖）；case 0/1/C 三形态已登记；**2026-10-19：已补「嵌套委派级联分析」至 note ⑦⑧⑨ + spec §七**（缺陷定位已清晰 = 引擎层 task/bash 挂起或 error 后父会话不恢复，case C 单 task 亦卡 → 非并行/bash 专属；子/孙/多重嵌套级联同源，仲裁须覆盖**每层会话** + **逐层解链** R-a~R-e）；待 B0 设计 → GN-004+人类批 → 实现 → 双通道（含多级嵌套用例）。**2026-10-19 规划批准（人类「F34 涵盖本工程+eureka，支线下分两条独立支线」；「W1∥ 并行启动 F34 B0 设计」）→ B0 机制设计 v2 已产（`ledger/B0_design.md`，F34-E/F34-D 双支线，含树级活动豁免/只 abort+确认/活动白名单/决策点①~⑭）；**GN-004 一审+二审均「阻断」**（引擎级约束：abort 必然级联取消后代 task job / 「疑似卡死」无信号承载+被阻塞父收不到 / 信号源词表错配）→ **人类 2026-10-19 裁决：F34 = 定向改核**（奠基期核心命题；以「委派 subagent 深度嵌套集群运行」为前提；该动核/桥/渲染层即动；**联动 f27 集群树可视化**；父等待=不算/树级豁免）→ **v6 定稿**（单一权威 + 人类决策并入 + 五审处置；4 件取证 `ledger/v3/**`）；**GN-004 一~六审均「阻断」**（六审根因 = **锚点集未同步**：spec/tasks/tests/f27_iface 仍旧口径）→ **v7 = 全锚点集整合 + 安全修正（D2/D4/D6/D7/D8/D9）+ 新裁（SB-A 以 B0 为准 / N6 retry 算无活动 / N7 特批允许自填+留痕）→ 七~十二审逐轮修正 → 十三审 = 警示放行（无硬阻断/无 SOFT_BLOCK，明确「可进入人类批准 C-f34-1」）**；四锚齐 + 人类决策①~⑰（含 N6/N7/起搏 42 次/两档续跑）全并入。**当前 = 待人类批准（C-f34-1）→ 即可启 W2 拓扑推进；F27 IS2 不受阻可并行。** **〔2026-10-22 更新：B2 已实现并部署（核 `0.0.0-dev-202610211805`）；真机 T1/T8 通过；T2/T3 旧口径通过、V10.3 未通过（父 fallback 违规，待 R2-4；T2 双叶静默终止/活跃存活、T3 depth2 多级解链，见 `test_reports/f34/f34e/b6_live/REPORT.md` §8/§9 + 本支线 `tasks.md` §十一 / `checklist.md` §六）；**root auto-repacing 真实仍 = 当前不可判定**；C-f34-3 双通道全绿未达成，**f34 未闭合**〕** | [f34 spec](file:///d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/spec.md) |
| **f35-ux-soundscape**（关键行为音效系统 · 追加支线，人类 10-18 立项） | **V4 已批准全冻结 + 代码级接线完成（2026-11-09）**——V1~V4 四版保留；catalog 22 音全指 V4；question_asked 接通；settings v2+212；root_pacing 三段代码路径已验证。12:45 整机意外关机（Kernel-Power 41）/12:52 重启；**当前共享栈由他方恢复（核 4096=20004 + guardian 8988、桥 8770=3084，新路由在线）**；**F34-E guard 仍未运行 → root_pacing 生产者缺位**；5173/23333 FREE；W9 人类全量批准；typecheck:web BLOCKED(resource)；F35 未全局闭合。 | [f35 spec](file:///d:/eureka_agent/.trae/specs/f35-ux-soundscape/spec.md) |
| **S4.5 支线（F16~F22 · 含主控伞）** | **已闭合 · 冷藏收纳（2026-10-13）**——支线三件套+note 31 档移入冻结区 `archive/anchors/branches/**`（原文保真，旧路径留指针桩）；子 task 台账 → [converge-s45-unified/spec.md §九](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)；残余 → 本文件七字段④；路由 → ANCHORSHISTORY §三。 | [S4.5 主干 spec](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md) |
| **f37-homura-s-gun**（Homura-s-gun System · 锚点契约与信号系统 · 活跃主线） | **W1 已闭合 + W2 已闭合（2026-10-30，均 CAUTION-PASS 级；P0=0、P1=0）；W3 已闭合（CAUTION-PASS；P0=0、P1=0）；W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过（archive 86；待人类观感）；**S5 模块0 四边界接线 = 已接线（机器面，2026-11-04；cherry 未写）**；F37 未最终闭合**——W1：H-00 模块13 拓扑登记（15）、H-01 schema（`asserted_at`/14 字段/L-07/L-04/L-08 豁免）、H-04 scope（14/37）、H-05 legacy 86（62/12/12=86）；W2：P2-1~P2-3 清障 + H-02 `anchor_validate`（L-01~L-08/批量/必终止/legacy 0 violations）+ H-06 提取 L0–L3（L2/L3 永不 SUPPORTED）；**Homura/Geass/GN-004 保留完整工具能力**；H1 四项已裁；W3 建议先并入 P2 小修 | [f37-homura-s-gun spec](file:///d:/eureka_agent/.trae/specs/f37-homura-s-gun/spec.md) |
| **f37-b7-reconcile-overhaul**（B7 对账重构 · 前身/冻结） | **已冻结为 predecessor（2026-10-30）**——W1–W6/W7-02/W7-03 为历史基线；B7 未闭合；其 5 项稳定门不足以证明“锚点说对了”；不再新增 W1–W7 工作；R9 L2-LIVE 继续暂停 | [f37-b7 spec](file:///d:/eureka_agent/.trae/specs/f37-b7-reconcile-overhaul/spec.md) |
| **f37-anchor-discovery**（Homura's Gun 锚点发现落地 · S5 新增支线） | **落地包 [V] 已接受（2026-11-16，带残差）；LAND-GN004 R2 CAUTION-PASS；LAND-G2 done；current-note 已同步；不宣称全包闭合**——WP-04 当前 `15EA17B3` PASS / WP-06 生产接线 / WP-08 P0 20/0/1 / WP-09 pack on；残差见 spec §13 / checklist §11。 | [f37-anchor-discovery spec](file:///d:/eureka_agent/.trae/specs/f37-anchor-discovery/spec.md) |
| **f38-cui-panguan-system**（崔判官系统 · S5 W1 独立支线） | **已立项（2026-11-03）**——规划产物齐备（四件套 + 四锚 00/01/02/03 + 05 双轨 + 06 工程规格 + 04 测试/红队 + scenarios 70 案 + 07 自检 + 08/09 GN-004）；**GN-004 T1/R2/R3 均 HARD=0（CAUTION-PASS，无硬阻断）**；**未闭合；V1（spec 冻结）待人类裁决**；Track A/B 未实现、550k 未授权。 | [f38 spec](file:///d:/eureka_agent/.trae/specs/f38-cui-panguan-system/spec.md) |
| **f38-b-cui-strategy-search**（稀疏策略搜索与产品化 · f38 子支线） | **阶段 1–3 已闭合（阶段 3 = G3 限定闭合，2026-11-27）；阶段 4–7 未开始；迭代轮次 0**。**〔W45 复核 2026-11-27：阶段 3 数字属「旧度量专属」——度量是存在性而非丢失量、画布有 15 空窗断档 + 10.6% s2k3 混入；RPO 忠实度量下三放置差 ≤2.5pp、达 .90 需 ~k=3/窗；q/S4 不可识别（标签恒 1、AUC .5055）；产品 producer 从未被产品栈拉起（`start_dev.py` 零引用）〕**。① 阶段1 E1 四件 + H1 批准推荐包 H；② 阶段2 J 冻结（body sha `4d78a70f…de571`）；③ 阶段3 实验台 + 真实 trace + 首轮消融 + G3：SPLIT_V9 可复现 100%；① 弱认证 n=47（p=.5830/TVD=.0563/95% 上界 .1840）；② 排序 PASS；③ S2k3 PASS（v6.12 同画布 \|Δ\|=0）、S3 `n_limited 28/30`（\|Δ\|=.0449 带内）；④ 6/6；validity CB-4 PASS；dense `NOT_APPLICABLE`；fake 自阶段 4 起仅筛查。**产品级硬结论：稀疏不免费（90% 稠密覆盖需 ~64% 密度、95% ~85%、21% 密度仅 67%）**。**本阶段真实产品修复 4 项**：silent_corruption fail-open（CAS blob 内容哈希）、producer 多窗核算 3 缺陷、模块0 producer arm 接线；**共享面修复 1 项**：模块3 上报账本重复 seq6 隔离。prokaryon 租约见 B9（env 接线已由 r17 W10 闭合；本支线仅用 `EUREKA_LEASE_TTL_MS` 规避）。claim `model-conditional`；**未闭合**：阶段 4–7、S1 `BLOCKED(producer T7)`、S4 条件外。**→ 2026-12-01 终态（依人类手记）**：`F1-v2` **默认开**（Hawkes + Tier-1 剪枝 + 有界 H=3，`p≈2%` 稀疏、固定点不减、fail-closed 回 S0）；**验收尺 = O5**（v2 相对结构表 **+51.4% / +62.0%** @L=1e4/1e5）；真实通道 A PASS、红队 **24/24**；两 bug 已修（`--baseline-prefix` 缺失、桥全局事件未归一化）；终版报告 `execution/E15/FINAL_REPORT_W80.html`。**→ 2026-12-02：架构切 B4（独立进程学习）+ 默认开 F1-v2；通道 A 28/28、红队 24/24、MDLT PASS（p99 合并 1.11× 原生）；GN-004 三项整改完成（陈旧 q 上界/坏快照隔离/文档归位）；终版报告 `E15/FINAL_REPORT_W86.html`。**→ 2026-12-02 终收口（`E15/CLOSEOUT_W100.md`，supersedes W94）：运行面无阻断缺口**——回退三路径 PASS、告警 `f1_status.json`/`f1_events.jsonl`、`RUNBOOK_F1.md`、**producer 有界看护**（硬杀 1.204s 重启、1h≤5 次、超限告警停重试）；九项 1–4/6/7/8/9 ✅、5 ⚠️（真实 n=30 +0.71%/+9.93%、CI 跨 0、效应量≈+10%；**人类裁决：不可穷尽、不追**）。登记残余 5 条（热回退需重启 / 文件权限继承 ACL / `--capture-raw` 生产禁用 / 共享核桥 flap / ARM 弱内存序）。**→ 2026-12-02 GUI/TUI 撤销统一：TUI 的 `/undo`、`<leader>u`、Revert、Revert-to-checkpoint 已改接 cui（`POST /api/session/<sid>/undo`），与 GUI intent 逐字段相等；真实 PTY 验证 `applied`、两文件删除、无原生 `/revert`；顺带修 `cui/producer.py` opencode 前后像 bug（回归 T1–T6+E2E PASS）。** | [f38-b spec](file:///d:/eureka_agent/.trae/specs/f38-b-cui-strategy-search/spec.md) |
| **f41-mdlt-acceleration**（MDLT 体系升级 · 开发侧支线） | **执行态：10/12 WP 闭合、任务未闭合**——语义层/作业卡/预制件/结构闸门已落地；WP-2.4 `BLOCKED`(资源门)、FC11 不可判定；GN-004 #2 6 HARD（3 已整改，2 待人：V 留痕 / 密钥轮换）。 | [f41 spec](file:///d:/eureka_agent/.trae/specs/f41-mdlt-acceleration/spec.md) |

> f13 承接原 T17 四场坐签（机判部分）+ T16 残余归零 + f8 遗留复验；spec 三件套 = [.trae/specs/f13-infra-sweep/](file:///d:/eureka_agent/.trae/specs/f13-infra-sweep/spec.md)。人类裁决（2026-09-23）：除 spec 计划内关键裁决（H1~H6）外一路冲到 T8，不额外请示。**T17 人类终验 = f13 的 H2 [V]**。

## 下一断面接续：额外必读文件（除基本锚点外）

> 基本锚点见 [AGENTS.md](file:///d:/eureka_agent/AGENTS.md) §4.3。

**P0（最小闭集）**：⓪ **★ [renderer OOM 排查与插桩](file:///d:/eureka_agent/.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md)（已于 2026-09-14 01:40 闭合——保留为回退/归因依据；含现象/排除清单/E1-E2 实测/消融/插桩清单）**；① **[F7 支线融合定稿 v3](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线融合定稿v3_watcher极致优化.md)**（F7 设计真相源）；② [F7 故障分析](file:///d:/eureka_agent/.trae/documents/20260906_模块0_IDE面板watcher卡死主进程级联死亡.md)（输入契约，冻结）；③ [S4.5 spec 三件套](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（§四 A 活测指引 + §七 审查记录）；④ [STARTUP.md](file:///d:/eureka_agent/STARTUP.md)（重启 dev/桥接唯一最短路径）；⑤ [IDE 集成设计书 v2](file:///d:/eureka_agent/.trae/documents/20260902_模块0_IDE集成设计书_v2.md)（T13-T15 冻结基线，F7 越界清单对照对象）。

**P1+（机器活测 / 对账专用——动手前必读）**：**★ [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md)**（**族实例**（本类独立收纳点 = `.trae/documents/工艺锚点族/`）——〔口径更正登记（F12 T6.1/T6.2，2026-09-22）〕原表述「**永久锚点** · 2026-09-22 冻结」；原根级件 2026-09-22 冻结后由 F12 迁入族收纳点，**根级件本体已按人类 `V4` 批准于 T6.2 删除**；本册即该类**唯一权威与唯一扩写落点**）——含通道与环境事实 / 既有探针资产清单（复用勿重写）/ UI 级机械化手法 / **已知陷阱** / 三方证据通道取法 / 首战案例 + **§B-增补（T9 二次判断迁移 4 条实现内通用手法与陷阱）**；`AGENTS.md` §4.13·§4.14 为其**规则性摘要 + 指针**（新增手法一律追加至该手册）；**总纲指针**：★ [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)（**锚点分析与分类理论总纲** · 研究笔记姿态 · 关键理论存档点）。

**P1+ 补（F12 锚点体系建立 · 2026-09-22）**：★ [rules-8.md](file:///d:/eureka_agent/.trae/rules/rules-8.md)（**实现工艺锚点类规则** · AC 范式下一代规则能力初版 · 含过渡期声明）+ [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)（**锚点分析与分类理论总纲** · 研究笔记姿态 · 关键理论存档点）。

**P1（按需）**：F7 支线支撑档（[立项档](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线立项_watcher第一性原理优化.md) + [增强A](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强A_基线与性能框架.md)/[B](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强B_承诺契约与鲁棒性.md)/[C](file:///d:/eureka_agent/.trae/documents/20260906_模块0_F7支线增强C_模块化与解耦.md)，四方案 α/β/γ/δ 文档）；T15/T14.5 变更文档（20260903 系列）；`archive/anchors/note/` 历史档案（回溯用）。

## 工程根与资产边界（Task 1 冻结，不重新裁决）

- 工程根：`d:\eureka_agent`；自建资产落点：根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`/`README.md`/`current-note.md`、根级 `ANCHORSHISTORY.md`（2026-10-13 人类授权——留痕与路由中枢）
- 参考资产：`opencode/`（基线零改动 + S1 定向修复：edit/write 错误映射透传 `CorrectedError.feedback`，2026-08-08 人类裁决）、`cherry-studio-v1.9/`（S1 定向改造 + claudecode 彻底铲除 + S2 经 U0 桥接收敛）、`vscode/`
- 施工依据：`工程预思考/`（第一轮 + 第二轮）

## 历史归档指针（原位保留，一行一跳）

> **2026-11-04 旧七字段 / 历史状态块索引 / 状态传递口径** → 已抽离至 [note/30](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/30_current-note_20261104_旧七字段与状态块索引.md)（原文保真；现行状态只以上方 2026-11-07 块为准）。

> **2026-09-24 人类指令增强（两批，已落锚点）**：① **两条机测纪律**——`I7 器械自检（观测动作发生性断言）` + `I8 红先证全案强制`，落 f13 spec §四 / §6.2 每案必备七要素 / checklist §六 + 根级 `AGENTS.md` **§4.13（v21）**；② **新增 `T7.5/B7.5`「设计性决策逐个裁决批」（spec §七 + §11.4 **H7** + tasks T7.5 + note/00 §六 决策点台账）**——把「已查出但属设计决策」的项（D-3b/F6-γ、D-B6-D、D-B6-G、D-B4-A、D-4、D-B5-2、OB-9、OB-16、f8①④、D-B6-C bash 开始帧、craft C-1·C-2）**从 H2 批量呈报中剥离**，**B7 收口后逐个呈递、逐个裁决（人话五段，不打包），决策完再进 T8**。**原「呈报清单 + craft H4 全部并入 T8/H2 批量呈报」的安排已由 H7 取代。** 留痕 = `.trae/documents/20260924_模块0_f13纪律增强与设计决策批.md`；改前快照 = `.trae/documents/archive/assets/{entry,spec}/20260924_f13纪律增强_改前快照/`。

## 历史留痕与路由（2026-10-13 迁移至 ANCHORSHISTORY）

> 归档路由表（note 00~25 / spec 01~15 / 技能治理证据路由 / 快照索引）原文 + 本批新增 spec 收敛归档 08~15 登记 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §三。

## 七字段（历史 · 2026-10-13 口径，原文已归档）

> 旧七字段（2026-10-13 S4.5 收口口径 + 2026-10-23/28/29 增量）原文已逐字保真迁入 [note/27](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/27_current-note_20261104_旧七字段.md)。**现行七字段 = 本文件首屏 §七字段**；本段仅作历史回溯，不得据以接续。

## GN-004 审查记录（索引）

> 历史审查记录全文（S1~S3b + 锚点对齐 ×2）→ 归档 06；S4.5 / F7 / 净化批审查索引与原文 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-2；S4.5 权威落点 = [spec §七](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（本批收口 T3 = 合并交付前审查：**警示放行（无 `[SOFT_BLOCK]`）**，task_id = `ses_eca74f9b0ffeZQyp6AwtbQIWsS`——见收口登记档 §8）。

## 历史断面带（已归档）

> 2026-09-03 ~ 09-06 共 7 个断面带原文 → [archive/anchors/note/08_历史断面带_20260903-0906.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/08_历史断面带_20260903-0906.md)（原文保真）；路由 → ANCHORSHISTORY §三。**不得据历史断面带接续**——现行状态一律以本文件七字段为准。

## 闭合登记索引（F20 / F21 / F22 / S4.5）

> 全文（F20 支线闭合登记 + F20RT 运行态修复批追加 + G1 边界总账 + F21 R17 lane B1 登记 + F21 支线闭合登记 + S4.5 闭合登记 2026-10-13）→ [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-3（2026-10-13 迁移，原文保真）。

> **2026-10-25 ~ 2026-11-05 append-only 历史** → 已抽离至 [note/31](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/31_current-note_20261105_append-only历史.md)（原文保真；接续不读）。


### 2026-12-01 增补 · f42「包安装后点 TUI → 零依赖现代终端弹窗」实现+机器验证（program-level，待人类活测）

> 主线程 G2；元纪律 Zero/lelouch 逐节点召回。变更档 `.trae/documents/20261201_模块0_f42TUI现代终端窗口.md`；四锚 `.trae/specs/f42-tui-terminal-window/`。

- **检查结论**：原系统**不满足**「打包安装后点 TUI 弹现代命令行模拟器」——① 按钮 dev-only（安装版无入口）；② `eureka-tui.exe` 未随包、launcher 用 `getProjectRoot()` 安装目录必回退硬编码 `D:\eureka_agent`；③ 旧实现 spawn console 子进程 → 弹旧 conhost（无 WT 时永远 conhost），非现代终端、非零依赖。
- **方案（人类裁决「独立弹窗」）**：最小化独立 BrowserWindow（`tuiTerminal.html`，只装 xterm.js，不载整个应用）+ node-pty(ConPTY/forkpty) 起 eureka-tui，窗口内 xterm 渲染；懒创建/关闭销毁杀 PTY；PTY 输出 12ms 合批；**不改 module16 渲染逻辑**（TUI 本体不掉速）。跨平台：node-pty 三平台 + xterm 跨平台 + eureka-tui 各平台 cargo build。非 Electron 原生终端方案已评估否决（重/易碎/破零依赖）。
- **改动（cherry 写面，逐文件）**：`EurekaTuiLauncher.ts`（重构 spawn=开窗+PTY）、`preload/index.ts`(+input/resize/onData/onExit)、`LaunchTuiButton.tsx`（去 dev-only；packaged 恒显）、`electron.vite.config.ts`（+tuiTerminal 入口 + addon-fit alias）、新增 `src/renderer/tuiTerminal.html`+`src/renderer/src/tuiTerminal/**`、`electron-builder.yml`（extraResources resources/eureka-tui）、`scripts/before-pack.js`（暂存 eureka-tui 二进制 + node-pty 原生件 fail-loud 守卫）。
- **机器可判 PASS**：① 机制红先证——无控制台管道 → 精确复现 `enable_raw_mode 句柄无效(os error 6)`(29ms)；node-pty(ConPTY) → raw-mode 成功、7328B ANSI(备用屏+真彩色+中文「会话」)⇒ 真渲染。② `electron-vite build`(offset21) rc=0，产物含 `tuiTerminal.html`+`xterm-*.js/css`；main↔preload 7 通道字面量一致性 GREEN+RED。③ node-pty win32 原生件已补齐（根因：本机安装期 prebuild-install 未拉、包 files 仅随 linux prebuild；独立复验 `require`+`spawn echo` 收 GOT_OK）；before-pack 守卫红先证 PASS。证据 `test_reports/f42-tui-terminal-window/{live_pty_probe,run-20261201-native}/`。
- **未闭合/残余（不宣称技术全绿）**：R3 真实**安装版人类活测**（打包→安装→点 TUI，机器不可替代）；R1 mac/linux 原生件与 eureka-tui 须**目标 OS** 各自 build/prebuild-install；R5 node-pty 为 N-API，Electron 内加载为预期但未在 Electron 进程内单独取 electron-ABI 证据；conpty/ 两件 provenance=同版本完整 build 副本。
- **task_id**：group lead `ses_dcf9bace3ffe5P4Y0LshGaj1gQ`；叶 M `ses_dcf8ad017ffem70dKJH4jMALfL` / R `ses_dcf8a7dcbfferKiF1r9NiZhGA0` / P `ses_dcf8a7d56ffeomygxES6fn6Z2y` / 验证 `ses_dcf83687affeqplsvXt8aQSkjz`；PTY 取证 `ses_dcf633038ffe5bWovhYnTrJ1zl`；原生件收口 `ses_dcf414371ffe30Vpea82y1wzDW`。

### 2026-12-01 增补 · 共享核 idle-flap 语义修复落地（本支线 program-level，独立验证 PASS · 人类签收待）

> 主线程 G2；元纪律 Zero/lelouch 逐节点召回。变更档 `.trae/documents/20261201_模块0_核看护idle-flap语义修复.md`；协同锚点 `test_reports/perf_resp_20261130/COORD_restart.md` 第2轮段。

- **根因（已确证，双因缺一不可）**：① guardian `ProkaryonBackendStrategy.write_plane_ok` 把 `event_append_lag_ms`（= now-last_append 的**空闲时长**，gateway.py:281，非写积压）当写滞后，>30s 即 half_dead→respawn；② 加 depth-gate 后活体仍 flap，根因为 `queue_depth` 被「读取 counters 的请求自身」`counters.enter()` 顶到恒≥1，致 depth-gate 恒成立。实测 events 已 3080+ 次 `event_append_lag_ms_exceeded`→respawn→偶发 `spawn_gate_denied`(avail<6144)→lease_pid_dead 短暂 down。
- **修复（双修，缺一不可）**：guardian 仅当 lag>30s **且** queue_depth>0（真实写在途积压）判 half_dead；空闲不判、depth 缺失保守判、truth_db/ready 检查保留。gateway 把 enter/exit 从 `_serve` 收窄到 `_op_append`/`_op_terminal`（queue_depth=事件写在途，读不自计）。**未改** `DEFAULT_WRITE_LAG_MS_MAX`(30000) / opencode 后端 / provider / public / .eureka。
- **验证**：红先证 RED→GREEN（gateway idle HTTP queue_depth 1→0；guardian idle 用例 FAIL→PASS）；三段回归 gateway 19 / healthz 2 / guardian 70；活体（部署 guardian 42844 / 核 20916；独立验证叶自行观测）idle lag 246851→454019ms 单调增长、depth=0、60s 无 half_dead/respawn、核 pid 稳定 → **PASS**。
- **残余（不宣称技术全绿）**：① fail-fast 写故障（DB 可访问但 append 快速失败、depth→0、lag 增长）不被 lag 判据检出（覆盖收缩，另案）；② 活体卡死注入未做（检出=单元组合逻辑）；③ `event/README.md`+`_freeze` 旧语义待同步；④ 人类活体终验/签收未发生。
- **回滚**：还原 gateway `_serve` enter/exit + guardian `write_plane_ok` + `u0_kernel_standalone --restart`。
- **task_id 台账**：修复 `ses_dcea0e6d2ffeRb01YS3owB1grt`(iter1) / `ses_dce89b6dbffe702bUb4KtRNUbF`(iter2)；部署 `ses_dce993586ffeHFN8S5xmxoLIMU`；独立验证 `ses_dce98f12dffeB6xgQtVmxXDJA8`。

### 2026-12-02 增补 · 响应延迟极致调优（核/桥/UI/TUI；本支线 program-level，独立验证 PASS · 人类活测待）

> 主线程 G2；元纪律 Zero/lelouch 逐节点召回。承接人类 2026-12-01 指令「测现有响应速度 → 波普尔之剑 + 充分插桩 → 核/桥/UI 极致调优逼近 API」。变更档 `.trae/documents/20261201_*`（6 份）+ `20261202_模块8_GUI思考首现延迟修复.md`；证据 `test_reports/perf_resp_20261130/`（GROUP_NOTE / COORD / 各 wave）。

- **根因（基线实测 n=10）**：① 核 `delta_sink` 默认 OFF → 首可见=整段生成（长答 8.18s 空白后 dump），是"响应极慢"主因；② GUI `ThinkingBlock.tsx:57` / `AgentSessionMessages.tsx:846` 对流式 reasoning 误施 200 字符近空门 → 思考 <200 字符不渲染（≈3s 后才现/短思考永不现）。链路本身非主因（模型占 85–90%）。
- **修复（逐项独立验证 PASS）**：① 核端到端流式（`kernel_guardian.prepare_env` 注入 `EUREKA_DELTA_SINK=1`；修复 `_spawn_and_bind` spawn 死代码）；② delta flush 120→20ms（核交付 p50 152→42、桥 207→76）；③ 每轮 47k token system 装配缓存（42.5→5ms，rules/skills 仍全加载）；④ subagent 发现 0.5→0.15s；⑤ TUI 发送异步化（UI 线程阻塞 1007ms→0.16ms，重建 exe）；⑥ reasoning 帧映射修复（原被 TYPE_MAPPERS 丢弃）；⑦ GUI 发送路径缓存（人类 2026-12-01 授权；≈126ms 非瓶颈）；⑧ 渲染近空门修复（流式思考即时渲染，HMR 生效）。
- **结果**：首可见 核思考 ~0.84s / GUI 思考首现 cold p50 ~0.9–1.9s、warm ~1.55s（改前 ~3.6s 或==答案）；思考增量渲染 PASS；答案正文首字 ~1.4–2.8s = 模型 reasoning 约束（直链 API 同，属模型非链路）。核/桥链路额外开销仅 ~40–80ms。
- **附带**：清 211 孤儿 shard_worker（父进程已死，~506MB，kill=0 fail，活核 20916 / 桥 / 端口无损）。
- **未闭合（不宣称技术全绿）**：① warm 连续 ≥10 轮 BLOCKED（共享核/桥 `fetch failed` 周期波 + 终态偶发丢失，环境非本改；有效轮可达 10）；② `step.ended` 新核不落 event/SSE（pre-existing）；③ 桥 coalesce 20→10 未在共享部署（~10ms，待桥重启）；④ 工具/委派往返=模型主导（2×TTFT）无链路热点；⑤ idle-flap fail-fast 写故障盲区（另案）；⑥ GUI 停止按钮 / TUI 交互 Esc 机器 UNDECIDABLE/BLOCKED（无 aria/TTY）；⑦ **人类活测签收未发生**。
- **环境**：offset-0 GUI 恢复（vite 5173 / cdp 9333 / api **23334**；23333 被人类真实 Cherry Studio 占用未动）；核 23336(20916) / 桥 8770。
- **回滚**：各变更档内列；核心 = 删 guardian prepare_env 的 `EUREKA_DELTA_SINK`/flush → 重启核 + 还原 renderer `_snapshot/*.bak` → reload。
- **task_id 台账（主控）**：测量 `ses_dcf9b77edffePGoeEEi371BO1a`；核桥 P0 `ses_dcf7aa235ffeVt7c8TmGNuPuE6`；工具/委派+P1a `ses_dcf3fd605ffedsIwc3x22qLg3E`；GUI+TUI `ses_dceee6589ffeMOCEzUOsUqP3fZ`；idle-flap `ses_dcea72507ffeU2Yf4BDC2YbxHL`；GUI 冷温 `ses_dce72fe59ffeMqdUI0yq8W5T0e`；渲染路径 `ses_dcd60fdf9ffeP0N9rWYVE0rzhR`。

---

## 2026-12-04 增补 · 无 provider 启动 eureka 与顶部警示条修正（主线程 G2）

> 人类 2026-12-04 指令：① chatbox 第一环境 + 无标准 provider 本地降级符合意图，保留；② 无 provider 不得禁止点击启动 eureka；③ 无 provider 时「去配置」须正确跳设置页；④ 顶部警示条改为半透明黄底只兜文字、居中、不整行、不拦左右。变更档 = `.trae/documents/20261204_模块0_未配置provider时eureka入口与警示条修正.md`；改前备份 = `.trae/documents/_backups/20261204_model_fallback_fix/`。

- **改动（渲染层，未越界）**：`madokaCore.ts` 新增 `isEnterLocked`（仅相位锁）/`canAccessWorkspace`（仅 enabled）；`MadokaSwitch`/`MadokaRuntime` 移除 degraded 冻结；`useLocalModelFallback.openSettings` 改 `NavigationService → window.navigate → hash` 三级；`ModelFallbackBanner` 改居中黄药丸 + `-webkit-app-region:no-drag`。未改主进程降级 agent 选择、未碰 public/modules/.eureka/current-note 之外的受控面。
- **「去配置」根因（2026-12-04 更正 + 已实证）**：Windows frameless 主窗顶部 44px 为 `-webkit-app-region: drag`；原药丸 `top:6px` 落在该拖拽带内，OS `WM_NCHITTEST` @ 按钮中心返回 `HTCAPTION(2)`，真实鼠标点击被当拖窗吞掉、根本不进渲染层（`no-drag` 对 Router 外的 fixed 兄弟层无效；此前 CDP 注入绕过 WM_NCHITTEST 故为假阳性）。**修复** = 药丸下移至 `top: var(--navbar-height)`（越过 44px drag 带）。dev-315 OS 级点击复验：`HTCAPTION(2) → HTCLIENT(1)`、hash `"" → #/settings/provider`，**PASS**；prebuilt 已重建（out/index 16:21:32，含 `top: var(--navbar-height)`）。
- **验证（通道 A，独立复核叶复跑）**：renderer 5 files/48 tests PASS；renderer-browser Banner 5 PASS；红先证 RED→GREEN 已记录。engage 路径静态判定：无 provider 时可达 `/agents`（准入 2xx、activation/governance 通过；诚实边界 = 桥可用/资源门）。
- **通道 B（live）已补**：dev-313 诊断确证 WM_NCHITTEST 根因；dev-315 真机 OS 级点击复验 PASS（非 CDP 假阳性）。证据 `test_reports/instances/dev-313/diag/`、`test_reports/instances/dev-315/RESULT.md`。用户预览实例 18908（16:21:36 启动）晚于 out 重建，加载新构建。
- **并发写面登记（未裁决）**：上述 5 文件非本任务改动，归属待确认；`madokaStatic`（期望 version 210）红由版本漂移造成，与本改动无关。
- **2026-12-04 追加（top 模式药丸移到 GUI 最上方）**：人类要求提示块在整个 GUI 最上方、不浮在中间。将药丸移入 `TabContainer` 的 `TabsBar`（3 列 grid `auto 1fr auto`，中间单元 `CenterOverlay` 重叠居中；药丸保持 in-flow relative——实测本 Electron 仅 in-flow 的 no-drag 能挖出可点击区，absolute/fixed/transform 的 no-drag 无效）。`App.tsx` 的浮动版仅非 top 布局渲染（避免重复）。dev-316 真机 OS 级复验 PASS：药丸 rect.top=8 ∈ 顶栏 [0,44]、按钮中心 `WM_NCHITTEST=HTCLIENT(1)`、真实 `mouse_event` 点击后 hash → `#/settings/provider`；prebuilt 重建（out/index 17:09:05）。证据 `test_reports/instances/dev-316/`。残余：水平居中是中间单元格居中（视觉近居中、非像素级窗口中心）；left 布局仍用浮动版（无 TabsBar 顶栏行）。
- **G2**：首屏七字段保持原值（阶段大状态未变，本增补即全局锚点同步）。

---

## 2026-12-05 增补 · IDE 编辑器/终端全屏按钮（主线程 G2；组级闭合，不宣称全局/人类签收）

> 人类 2026-12-05 指令：「现在 ide 对于编辑器、终端，只有『最大化编辑器』『最大化终端』的按钮。各增加一个按钮，使其『全屏编辑器』『全屏终端』，使得画面普遍整个 electron。做通道 A、MDLT。」主线程 G2 = 本增补即全局锚点同步；阶段大状态未变。四锚 = `.trae/specs/ide-panel-fullscreen/{spec,topology,tasks,checklist}.md` + note；变更档 = `.trae/documents/20261204_模块8_编辑器终端全屏按钮.md`；MDLT 案卷 = `.trae/documents/20261204_模块8_全屏按钮MDLT.md`。

- **实现（模块8，未改 cherry src / public / .eureka）**：`IdePanel.tsx` 新增 `editorFullscreen`/`terminalFullscreen` 本地视图态（不入 store，remount 复位）；五轴互斥（editor/terminal/diff maximize × 两 fullscreen）；全屏时 `PanelContainer` 应用 `position:fixed; inset:0; width:100vw; height:100vh; z-index:1200`，隐藏 PanelHeader/ToolbarRow/ChipLegend；`BodySplit` 增 `data-editor-fullscreen`/`data-terminal-fullscreen`；终端头行增全屏按钮。`IdeEditorPane.tsx` 新增 `fullscreen`/`onToggleFullscreen` props 与工具栏全屏按钮（`Expand`/`Shrink`；无回调不渲染）。按钮 testid：`ide-panel-editor-fullscreen` / `ide-panel-terminal-fullscreen`。dist：`modules/模块8_IDE协同面/dist/index.js` sha256 `E9B7DC6981C34D08BE1E5F2FA8ECAD20BA9D0227AFE984CFB6DB10B510295233`（size 532253，mtime 2026-12-04T23:59:33+08:00）。
- **通道 A（PASS；叶 B 独立验收 PASS）**：新测 `src/__tests__/fs1Fullscreen.test.tsx` 15/15；红先证 `test_reports/ide_panel_fullscreen/red_first/`（改前 13 failed / 2 passed，失败为缺按钮/缺 data 属性 AssertionError/TypeError，非编译错误冒充）；关键回归 44/44 + 全量 52 files/356 passed；typecheck RC=0；vite build RC=0，叶 B 临时 outDir 独立重建与 live dist 逐字节一致。
- **MDLT（主 case PASS；叶 D 独立执行）**：recipe `ide_panel_fullscreen@1.0.0`；manifest `.opencode/skills/mdlt-machinery/references/manifests/ide_panel_fullscreen.md`；driver `test_reports/ide_panel_fullscreen/mdlt/scripts/ide_panel_fullscreen_driver.py`。主 case `test_reports/ide_panel_fullscreen/mdlt/runs/20261204T163758Z_main/fs1_main/`：P0 6/6 PASS；真实 CDP trusted 点击 15 次；P2 六环 PASS；editor/terminal 全屏 `rect=(0,0,962,601.33)` 覆盖 `vw=962/vh=601`、`position=fixed`、`z-index=1200`；退出回侧栏；终端 `body_h=551.5>0`、tabs=1=baseline、编辑器藏保挂载；互斥/脏组合无残留；`red_first.json red_ok=true + green_ok=true`；wall 4.728s（<120s）；orphans=[]。清理：`start_dev --stop` 端口全 FREE；共享核/桥未触碰；OFFSET_REGISTRY 已登记 IN USE + RELEASED。
- **激活口径**：当前运行实例 `dev-default`（chatbox / prebuilt / child 7688 / electron 8568 / CDP 9333）**未重启**；`start_dev.py`（chatbox+prebuilt）下次重启会先 `_run_prebuilt_build`（electron-vite build）再 `preview --skipBuild`，从当前模块8 dist 重建 out/renderer；直接启动 Electron（不经 start_dev）不会自动重建。查看 IDE 面板需 eureka 模式。
- **共享面现状（预存外部，非本任务）**：主线程 2026-12-05 实测桥 8770 `/healthz` = 200（pid 34824，`kernelChannel=down`）；共享核 23336 无监听（absent）。本任务 MDLT 用 full 隔离（私有核 23658 / 桥 9092）绕开，未触碰共享面；共享核恢复未执行（跨支线协同面，不单方重启）。
- **残差/未闭合（显式）**：① MDLT 独立 red-control case 的 overall UNDECIDABLE 为装置 selfcheck「red 模式 0 trusted click」模式 artifact，非产品红；红先证已由主 case `red_first.json` 满足；② MDLT 案卷主 case 的编辑器为「未打开文件」空态（rect/console 已覆盖，真实文件内容渲染未单独复跑）；③ 人类活测观感/签收未发生；④ 共享桥 kernelChannel down / 核 23336 absent（预存外部）。
- **task_id 台账**：组级 lead `ses_dbe42b8c6ffeCe04cubdcMpkbf`；叶 A（实现+通道A）`ses_dbe3ff0f0ffeam4z5oedDc1Zec`；叶 C（MDLT 装置）`ses_dbe3fa097ffe59aImeCp2LE4Mb`；叶 B（独立验收）`ses_dbe304e10ffeaIkyUPbwHiZrcy`；叶 D（MDLT 独立执行）`ses_dbe2fff36ffeKTgYPlE0Utxb1W`。
- **接续入口**：人类可按 eureka 模式重启（start_dev 路径会自动重建 prebuilt）后观感/签收；若需立即在当前 prebuilt 实例生效，须先重建 out/renderer 并重启（会中断当前实例，需人类授权）。


## 2026-12-10 ? ???????: ?????? / ?????? / ???????? / TUI ?????? G2 ? ??0/i/8/16?
> **G2**: ????(#1 ?? eureka ??+???? #2 ?????? #3 ???????? #4 TUI ??)???=???? / ????? / ?? SR3 ????? / cherry ?????? / GUI+?TUI ????????
- **??(?????,?????)**: #1 `sessions.index.db.root_sessions` 9520 ???(?/??/fork/????,? source=user/parent ?)?`agents.db` 11 ?????????`Session ID mismatch`?#2 ?? **91 ? user content=NULL ???? `data.parts`**???????GUI ???????????????? 1409 ??/9075 ??(??)?#3 SR1 ????/SR2 ?? assistant ??????/SR3 ???????
- **??**: ? `u0_kernel_adapter.py:2348-2370` + ? `execution.py:1018-1032` ?? `data.parts`?`SessionService.ts:1663-1691` ????????????? INV-1..8 + P1 `projectionSeq`(?/???) + P2(GUI ????? `newMessage.ts`/turnId `turnCoalesce.ts`) + **SR3 ????? `services/messageStreaming/projectionReducer.ts`** + ? F19 sameStrict / optimisticTurnProtect / coalesce ?????TUI R1/R2 ??(`transcript.rs` allow_real_fold / settle stale guard?`event_adapter.rs`)?
- **??**: `repair_sessions_index.py --apply`(root 9520?1222??? 8299?WAL ??)?`electron-vite build` EXIT0(20:40)???????(27356???? 9508??? execution ??)?app ??(31156??? `EUREKA_KERNEL_BASE_URL`)?TUI `cargo build --release`(eureka-tui.exe 20:09)?
- **??**: ?? 1222??20:41 mapping-missing=0 / Session ID mismatch=0 / history-unavailable=0 / EUREKA_KERNEL_BASE_URL ??=0 / ??? error?? healthz 200??????
- **??(??)**: ???????=??(? P1 per-part seq)?`FinalReplyReconciler` 2s ??????????(???????)?TUI R3?R6 ???????**GUI ??(??/??/?????)? TUI ??=???????**?????????????=??????(????)?
- **task_id**: ?A `ses_da08616b3ffeea0WflpW0qal50`??B `ses_da085e08dffeK336bj3aGSTMiV`????? `ses_da05924ccffeHuhYwcDv4XhXzt`?SR3 `ses_da01f4fa1ffeIbzBkWKAhue6EY`(???? `ses_da00f7e07ffeiHQny1sGArQ2OY`)?
- **????**: ?????? GUI(??????????????/??/????????????)+?? `eureka-tui.exe` ? TUI??? TUI R3?R6 ?? / ????????????


## 2026-12-16 桥全局事件流全量回放事故修复 + engage 幽灵探针 + 内核空闲删除（G2 主线程同步；待人类签收）、桥全局事件流全量回放事故修复 + engage 幽灵探针 + 内核空闲删除（2026-12-16 00:00–01:05，G2 主线程同步；待人类签收）
- **新事故根因**：20:55 整栈重启后，Cherry 主进程 `GlobalEventStream` 连桥 `GET /api/event`（全局）→ 桥 `_sse_flow` 仍用 legacy `connect_event_stream()` → 内核 `GET /event`（`X-Eureka-Sse-Cursor-Mode: compat-full`）**每次连接从 seq0 全量回放 2.23GB/71万事件历史**；20:57–21:02 回合事件被积压到 21:05:23 才到主进程，UI 无 chunk/complete → 用户中止、loading 卡死；换工作仓无效（全局流全机单连接）。内核/provider 实际 2.3–4.9s 正常生成并落库。
- **修复波（全部先红后绿 + 独立复核）**：
  - **桥/核 SSE（叶 A `ses_d8618de2dffeukTIAm7zLp3H7S`，V-A `ses_d85e6e072ffesmIJbtvm0tT7b0` 三轮复核 PASS 条件）**：桥全局 `/api/event` 切原生 durable tail（无锚 `tail=1`；重连 `Last-Event-ID` 锚点续接 + 400 自动回落 tail）；内核 `/api/event` additive `tail=1`（`RouterService.event_tail_cursors_snapshot`/`event_cursors_at_or_before` 每连接锚点游标 + coalescer floor + session-tail）；桥 `_NativeMappedEvent/_TrackedFrame/_SseFrame` 保留 raw cursor 元数据、`_global_resume_prelude` 严格按锚点/会话游标过滤、写泵确认后推进隐式锚点防无 header 竞态；单会话 live 段改 `connect_native_event_stream(tail=True)`，桥不再调用 legacy `/event`；输入校验补齐。测试：`test_bridge_global_sse_tail.py` 16 passed、内核 102、桥核心 206（1 既有基线失败）、`leaf_va_dup/race` 反例均转绿（20k 历史冷启动不重放、新事件/新 agg <1s、mapped status/delta 无重复、断窗补齐）。
  - **Cherry 主进程事件流续接（叶 C `ses_d859674d6ffeHEZaP7NtFVgbih`）**：`GlobalEventStream.ts` 记录顶层 `id`/兼容 `event_id`（仅当前 controller 更新），重连带 `Last-Event-ID`；测试 5 passed + channels 17 files/206 passed。
  - **engage 探针幽灵（叶 B `ses_d861886dcffem1CMUfDW77kNwE`，V-B `ses_d85e6b22dffeBgmzQnzDO6sDcy` 四轮复核 PASS）**：新增 `eurekaEngageProbe.ts`（handshake 有界重试 4 次/6s；firstPrompt 真实 POST /session → /prompt 重试 3 次/10s，create 走内核直连带确定性 `ses_probe<18hex>` id；single-flight 按调用者隔离 abort；成功后 interrupt→DELETE→本地 mirror 清理，失败显式 `cleanup_failed`；`SessionService` 对 probe 前缀/mirror 三层守卫防竞态与误删真实用户；`EurekaRuntimeManager/index.ts` 接线）。9 files/152 passed。
  - **内核空闲删除（叶 D `ses_d85868155ffeep7gP2b513Q38j`）**：`session/execution.py` `_purge_busy_locked` 以活跃执行判忙（不再以 controller active/draining lease 判忙）；`SessionState.purging` + 锁内预检/回滚；`resume_interrupted_session`/`_resumable_state_locked`/`enqueue_resume`/`_reconcile_orphan_one`/`fork_session`/`note_handoff/rollback`/emit 等入口加 purging 守卫；`test_purge.py` 12 passed + resume/reconcile 27。
  - **复核证据**：`test_reports/incident_20261215_bridge/verify_global_sse_tail.md`（V-A 三轮）、`test_reports/engage_probe_20261215/verify_engage_probe.md`（V-B 四轮）、各叶变更档（`20261215_模块0_桥全局事件流尾随修复.md`/`20261215_模块0_engage探针幽灵会话修复.md`/`20261215_模块0_全局事件流重连续接.md`/`20261215_模块i_会话空闲删除与租约判忙修复.md`）。
- **构建/重载/活测（主线程）**：`electron-vite build` RC0 16.8s（out/main 00:52:19, 27,223,183B）；精确 PID 重启后新核 guardian 21364 / kernel 15492（00:56:33-37）、bridge standalone 40420 / bridge 26928（01:01:39）、electron 8540（01:01:40）、start_dev 10716（01:01:27，带测试用 `EUREKA_E2E_CDP=1`，CDP 9333 默认应关）。冷启动桥全局 `/api/event` 3s 仅 190B 响应头无历史；主进程 `global event stream connected` 01:01:57。
- **幽灵清理**：kernel `ses_tjkpbfexdxif6l7fqmqvkkez` 经直接 kernel DELETE 200 清除 203 events、GET 404；本地 mirror `session_1797353797129_f1mpuycd3` 精确条件删除（备份 `live_reload/agents.db.ghost_backup_20261216*.db`），最终 0 行。
- **真实主进程 SSE 活测**：经 CDP `window.api.eurekaSetMadokaEnabled(true)` 切 eureka；主 API 23333 新建会话 `session_1797354195708_9o7btn1zn` → kernel `ses_3iqjjgdaojj2rd2n735l7tsp`；POST messages SSE：+0.12s raw init、+5.84s reasoning/text 到达、`LIVE_OK_20261216`、`finish`/`[DONE]` 5.84s 完成；kernel messages seq1 user / seq3 assistant 落库；无 dropped/disconnect；bridge 01:03–01:05 无 legacy `/event`。证据 `test_reports/incident_20261215_bridge/live_reload/{prebuilt_build.log,live_e2e_api.log,LIVE_VERIFICATION.md}`。
- **残余/未闭合**：写泵交付语义窗/治理注入帧无稳定 id/prelude 有界/跨桥重启 400 回落 tail 不保 gap/每下游一条上游流/单会话 replay>5000 503；探针回退桥 create 超时 unreclaimable、前缀理论误伤、直连 create 绕过 U0/桥 HSG、清理失败 detail 丢失、最坏激活 17–19s；活栈当前带 E2E CDP 测试 env、人类最终 UI 签收未做；其它实例旧幽灵需按同法清理。**未宣称全局闭合**。


## 2026-12-16 19:25 fork 生产级超时修复（排期表工程仓）
- 现场父 `ses_qnekbu5fcq5p4adol3v7hayq` 14,956 events（13,183 reasoning.delta）；一线：fork 复制流式帧逐条 append；二线：keep-alive 复用 socket 未更新 timeout（~5s 截断 120s fork）→ 409 EUREKA_SHARD_DOWN / 桥 502 / GUI “目标状态冲突”；child 实际完成。
- 修复：execution.py durable-only 复制（673 events）+ assistant text 投影兜底；http_keepalive.py sock.settimeout；router `_normalize_message` 补 assistant text part；GUI loading toast + 摘要块；TUI `fork_active/fork_since` 状态栏 `分叉中... Ns`。
- live：bridge fork → child `ses_zrl7ie0aczzhm7zfbpdsp6oh`，核 201 / 桥 200，9.37s；child 673 events 无流式帧；bridge.log 19:20:21 有 201；读面 assistant text 全等。
- 残余：6 个旧 partial child + 测试 child 未清理；Cherry 运行中仍是旧 renderer（需重启）；桥外层 200 既有语义。
- 文档：`.trae/documents/20261216_模块i_fork超时与进度反馈.md`。

- 19:52 补记：fork 成功但左侧栏不显示，根因 = Cherry main `registerKernelMirrorSession.isRootBirth` 排除 `mirror:true` 的 root kernel-mirror；fork child 已在 agents.db 但未进 workspace `.eureka/sessions.index.db`。已修（允许 root kernel-mirror，仍排除 parentKernelId/parentCherryId 子镜像）；SessionService 124 passed；build RC=0；需重启 Cherry 加载新 main + backfill 旧缺失 child。

- 20:22 补记：fork 显示顺序/内容异常修复——fork 复制保留源 message appended_at_ms 为 created_at_ms；router 从 data.parts 补 user 文本；新 live child ses_j5gujw7ezgwggy5ftdogsesz 逆序 0、首条 user 289 字与父一致且已入目录。既有 18 个 fork child 的 readmodel created_at_ms 已修（57 行，逆序全 0，备份 temp）。连接异常条 = 20:06 kernel 重启窗口瞬态（bridge.log 实证），非 fork 故障。


## 2026-12-16 22:00–23:20 桥/传输/Blackbox 假警修复 + 桥 P1 加固（G2 主线程同步；待人类最终签收）

- **用户指令**：报告「桥悬浮/呼吸灯健在但 blackbox 显示 idle」「新会话显示传输：连接异常但对话/agent 正常」，质问桥是否健壮/是否天天炸/守护是否成常态手段/设计是否有问题/blackbox 是否对应真相源；要求「全面修好。有需要裁决的，充分解释后，给点方案，question」。
- **裁决落账（question）**：Q1=`A 保留活动窗+清晰显示（推荐）`——不改冻结 N1 契约，保留 `T_idle_ms=10000` 与五态；Q2=`A 无契约最小闭环（推荐）`——不改 public schema，桥接真实 `bridge_to_kernel` 采样 + 渲染层忽略合成 `no_transport_sample`/未观测不误报；不选 s0601 内核 axes/枚举方案。
- **独立审计（修复前）**：`test_reports/bridge_truth_audit_20261216/{01_bridge_robustness_audit,02_blackbox_truth_audit,03_transport_health_audit,04_audit_verification}.md` 及 `05/06/07/08` 复核。关键结论：12-15~16 桥进程 0 例确证非计划崩溃/OOM/端口冲突；15 次启动=初始1+主进程/新栈2+守护 respawn 12（bootstrap 11 + 受控杀桥 watch 1），3 次 probe_miss 未触发重启；历史三次故障在内核读面锁/ABBA 死锁/全局 SSE compat-full 回放（桥存活）；`传输：连接异常` 是假警（桥 `comm.bridge_to_kernel` 未接线→unknown→abnormal；内核 `/state.axes.transport` 恒 synthetic `abnormal/no_transport_sample` 且 hook 覆盖 comm；hook 初始 abnormal）；Blackbox BRG IDLE=N1 /healthz 200 + 10s 内无核 SSE 事件的活动窗语义（非桥死）。
- **实现（T1–T4 并行叶 + 返修，均先红后绿 + 独立复核）**：
  - **T1 桥核真实传输采样**（`ses_d80e33e9bffefZUh0OvIxjMSdt`）：`u0_http_bridge.py` 桥进程内 wire `bridge_to_kernel` 真实 HTTP 采样线程（1s 周期、`/healthz` 404/405 回退 `/session/status?busy_only=1`、超时1s、无子进程、daemon/可停、healthz 纯缓存读不触发采样；4xx/5xx 视为传输成功，仅网络/超时/拒绝 unobservable/refusal 不判死；单次超时 hold 冷却窗 max(3×interval,15s) 成功不重置、交替失败不再掩平）；`u0_kernel_adapter.py` 真实核请求 `_request_json` 上报传输样本。最终 SHA 前16：bridge `a993e2cbe2c69d29`、adapter `8f22290a199f1177`、test_bridge_kernel_transport_sampling `b150e79e2445e7b4`；测试 11 passed + 回归 140/79 passed。变更档 `.trae/documents/20261216_模块0_桥核传输真实采样修复.md`。
  - **T2 渲染层传输轴修复**（`ses_d80e31677ffetu9XCfRlFqwRwZ`）：`useSessionStatusView.ts` 新增 `transportObserved`；识别合成占位通道（`unwired`/`no_sample_yet`/`no_transport_sample` 且无采样时间）为未观测；仅真实 axes transport_health 才覆盖 comm；sessionId 变化重置安全初态；模块12 `sessionStatusView/SessionStatusStrip` 未观测显示中性「检测中…」、冻结映射 `unknown→abnormal` 与四值枚举未改；`AgentSessionMessages` 透传。SHA 前16：hook `10797930c35eb358`、AgentSessionMessages `3683e4b5df284992`、domain `38dd8d0e3208606e`、Strip `a55ceb1f1bb95612`；模块12 dist `1c53eb16…`；测试 hooks 56 + 模块12 62 passed。变更档 `.trae/documents/20261216_模块12_会话传输轴误报与未观测态修复.md`。
  - **T3 Blackbox 呈现清晰化**（`ses_d80e2edb7ffeYnfWFoSZSdaUoZ`）：保留 N1 契约/五态/底层 state；BRG `IDLE→在位·空闲`、`ACTIVE→在位·活跃`（`stateNote`）、priorityExtras 前置 `channel up / checked`；右栏标题改单行 18px、compact 布局与实测 CSS 预算修正，A/B/D 标题不再两行；最终 `panelLayout 90b568c4dc22374e`、`BlackboxPanel 461764d3c0aefb82`、`lexicon` 未变、dist `2ee8d9b20987a756`/md5 `344f871ae44c60ec4908029135a818b5`；模块10 全量 39 files/465 tests、typecheck 0、build 成功。变更档 `.trae/documents/20261216_模块10_blackbox桥态呈现清晰化.md`。
  - **T4 桥 P1 加固**（`ses_d80bdf99fffeEHgKCLxjqw6Fh9`）：`/healthz.readiness` add-only 纯缓存块（ready/degraded/unready + reasons + signals：loop lag/queue/worker/SSE/kernelChannel/build.stale；异常仍 200；空闲 kernelChannel unknown 时用真实 comm healthy sample 不误判 unready）；prewarm add-only 时间字段（captured/started/finished/age/stale）与 bridge 有界后台重试（默认 4 次/总 30s 软上限）后 complete；测试 `test_bridge_p1_hardening` 16 passed、组合回归 139 passed、`test_u0_http_bridge` 79 passed；变更档 `.trae/documents/20261216_模块0_桥健壮性P1加固.md`。
- **独立复核**：`05_p0_fix_verification.md`（首轮发现 T1 4xx污染、T2合成占位、T3预算风险）；`06_final_code_verification.md`（返修后复验 PASS；T1 hold 交替残余提示）；`07_live_verification.md`（首轮 live 文本 PASS 但 DOM 几何 FAIL：AreaTitle 两行 35.2px 致 A 链线/ D 第3行/B 第4行裁切）；`08_final_live_verification.md`（最终 live 全部 PASS）。
- **最终 live 重载与实测（主线程，23:14–23:16）**：`electron-vite build` 21.3s RC=0，out/main 23:14:49（27,237,090B）、renderer/index.html 23:15:03、模块10 dist 23:13:23；`start_dev.py --target chatbox --renderer prebuilt --json` 23:15:35 ready；新桥 PID **41624**（23:15:27，取代 18996），Electron 33404，API 23333/CDP 9333（本次带 `EUREKA_E2E_CDP=1` 测试用环境，默认 off），kernel 12816 复用；`/healthz` 200：`comm.channels.bridge_to_kernel.state=healthy`/`sampled_at_ms` 前进/`success_rate=1.0`、`comm.transport_health.state=normal`、`readiness.state=ready/ready=true/reasons=[]`、`prewarm.status=complete/complete=true/stale=false`（含新时间字段）、`build.stale=false`；连续 8s+ 5 次采样无 unknown/abnormal/reconnecting 脉冲；最新 ring `distMd5.blackbox=344f871ae44c60ec4908029135a818b5` 与新 dist 一致，BRG=IDLE 正常。
- **live UI 验证（CDP 直连 WebSocket，不经 playwright）**：page `#/agents`、Eureka 已开启、Blackbox 面板已开；`[data-session-status]` 文本「生命周期：完成 / 传输：连接正常」，`data-transport=normal`/`observed=true`，body 无「连接异常/检测中」；面板显示 `◆ 桥 BRG IDLE · 在位·空闲` + `channel up · checked 0s · 3ms`；DOM 几何实测 A/B/D 标题 18px 单行，A `scrollH=clientH=177`、`脉距 PULSE AGE` bottom=259≤271.5 未裁，D 13 格 max bottom=477.5≤489、`scrollH=clientH=101`，B 4 行完整（第4行 bottom 375.5≤387.5），TIMELINE 不裁；无 bridge/stream drop、无 traceback、无非探针 5xx。
- **残余 / 未闭合（如实登记，不宣称全部结构问题清零）**：① **全局 `/api/event` 共享上游扇出未做**（T4 判 BLOCKED 并给出设计 §4.3：单例上游 bus+每下游有界队列；结构性 N 下游×N 上游/核 SSE 容量放大仍保留；需独立 spec/波次）；② 内核 `/state.axes.transport` 仍对其它 API 消费方输出合成 `abnormal/no_transport_sample`（按 Q2 A 不改契约；UI 已忽略；要源头清洁需另走 s0601）；③ T1 `HTTP 5xx` 按传输层可达 healthy（readiness 不代表核业务接口全绿）；④ `prewarm` 重试总时长 30s 软上限；⑤ `selfState.blackboxOnline` 仍恒 true（观测面局限，未改）；⑥ TIMELINE 刻度字 2.4–3.4px overflow visible 小余量；⑦ 4 条 madoka `POST /config/reload` 404 warn、启动期 stale 清理、`bb-probe` 历史 error、3 条 memory-config warn 等日志噪声；⑧ 当前栈带 E2E CDP 测试 env（正常重启去掉后 CDP 关闭；需在 UI 重新切 Eureka）；⑨ 未做核/桥故障注入 live 测试（仅有单测/隔离测试）。
- **接续入口**：人类在现有新栈（#/agents、Eureka、Blackbox 打开）做最终观感签收；若要立项解决 SSE 共享扇出，新开波次按 `fix_t4_report.md §4.3` 设计；如需内核 axes 源头语义清洁，走 s0601 与人类批准。证据路径：`test_reports/bridge_truth_audit_20261216/{05,06,07,08}_*.md`、`fix_t{1,2,3,4}_report.md`、`live_health_sample.json`、`build_out_r2.log`、`start_new_stack_r2.json`；变更档 4 份 `.trae/documents/20261216_*.md`。

