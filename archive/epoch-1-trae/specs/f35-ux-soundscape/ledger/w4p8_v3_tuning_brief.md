# f35 · W4-P8 V3 调优与三版对比简报

> **批次**：W4-P8 ｜ **日期**：2026-11-09 ｜ **角色**：F35 支线权威（主线程 / lelouch 点名）
> **授权**：人类 2026-11-09 第三轮逐条反馈（#1–#22）；保持 lelouch 纪律。
> **性质**：V3 = **候选**；V1/V2 资产与运行时不动；未接线、不代 W9、不宣称 F35 闭合。

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 过程 | 读 V2 源 + 逐条反馈 → 派 D（V3 设计+22 音资产+脚本+brief）→ 派 H（`REVIEW_V3.html` 三版）→ 派 V 独立复核 → 四锚 append + 变更档。 |
| (2) 状态 | 本批**叶级已闭合**；V3 候选未接线；F35 支线整体**未闭合**。 |
| (3) 结果 | V1/V2 未动；V3 可复现 22/22；`REVIEW_V3.html` 64 音频、22 卡、7 章、自包含。 |

## 一、卡片编号 ↔ sound_id（与人类反馈一致）

1 madoka_engage｜2 madoka_disengage｜3 message_send｜4 ide_ref_dropped｜5 ide_drag_start｜6 ide_panel_toggle｜7 decision_submitted｜8 tool_permission_granted｜9 tool_permission_denied｜10 action_success｜11 turn_complete｜12 decision_required｜13 question_asked｜14 tool_rejected｜15 tool_failed｜16 turn_failed｜17 connection_lost｜18 connection_restored｜19 subagent_terminal｜20 bringup_done｜21 awaiting_elsewhere｜22 root_pacing

## 二、逐条落实摘要

| # | 反馈 | V3 落实 |
|---|---|---|
| 1/2 | 符合意图 | 保持 |
| 3 | 不够圆润/电音/尖刺/生硬 | 去 FM、慢 attack、低通去毛刺、短暖 reverb；centroid 890→806 |
| 4/5 | 连发（5→4）臃肿 | 削 body/reverb/尾长、错频；#5 75ms / #4 140ms，轻紧不堆叠 |
| 6 | 时长长、缺干净 | 压到 85ms（80ms 量级；V1 90ms），去长尾/reverb |
| 7 | 与 #10 几乎一样 | 做可辨差异（#7 确认落定 / #10 通用轻巧） |
| 8/9 | 符合意图 | 保持 |
| 11 | 尾音不和谐（重点） | 去 B5（A5 大二度摩擦）、加 A4；只用协和音程；尾音平滑 |
| 12 | 沉稳但对白短促收尾 | 时长不变 560ms；末音 +60ms 柔 fade，去掉截断感 |
| 13 | 需自然/圆润/丰满（重点） | 加 body、和声、暖低通、reverb、慢 attack |
| 14–16 | 鼻音感 | 去 FM、700–1300Hz 峰切、补低频 body；中频 -1.14/-4.00/-4.85dB |
| 17 | 电音+鼻音 | 去 FM/毛刺、中频峰切、reverb 收干；centroid 393→364 |
| 18 | 尾部拖滞 | 收紧 release/reverb（210/20%→80/9%），干爽收束 |
| 19 | 尾音不和谐（同 #11） | 协和音程、平滑解决；>4k -5.37 |
| 20 | 尾部生硬、需确定性 | 稳定终止式 E4/B4/E5 + 平滑 release；600→500ms |
| 21 | 头部电音、尾部需圆润 | 头部柔化去毛刺、尾部圆润；centroid 714→622 |
| 22 | 非常理想、压缩时长 | 音型不变，600→460ms（-23%） |

## 三、委派台账

| 阶段 | subagent_type | task_id | 结果 |
|---|---|---|---|
| W4-P8-D V3 设计+资产 | general | `ses_e41eb147dffebjOh2eyF1i2Dk3` | 完成（叶级） |
| W4-P8-H V3 审查 HTML | general | `ses_e41ddd610ffe9U63M2KhoU065h` | 完成（叶级） |
| W4-P8-V 独立复核 | general | `ses_e41da5bd4ffezFe3umdMzlNFb9` | 全 PASS（独立） |

## 四、独立复核结论（不复用自述）

- V1 20/20、V2 22/22 SHA 未变；`REVIEW.html` 730,710B、`REVIEW_V2.html` 1,696,772B 不变。
- V3：`verify_repro_v3.py` → `PASS (22/22 full + 22/22 independent + V1/V2 unchanged)`；自跑全量 22/22；抽查 4 单音 4/4。
- HTML：64 data URI、22 卡（20 三试听 + 2 双试听）、7 章、外部引用 0、解码 64/64 SHA 匹配；192 个 dur/peak/rms 值 max_abs_diff=0。

## 五、偏差 / 待办（接线前处置）

1. **体积**：V3 22 WAV = 621,014 B（超 V1 spec 600KB 的 103.5%）；候选未接线。
2. **时长**：3 音超 V1 时长带（madoka_engage 360 / madoka_disengage 330 / turn_failed 550ms）；#1/#2 人类已认定为「符合意图」，turn_failed 未提时长——接线前统一核定。
3. **#6 实际 85ms**（人类要求 80ms 量级；V1 为 90ms）。
4. **新语义接线**：`question_card.source` 真实取值核对；F34 `root_repacing` 需新增主→渲染事件通道。
5. `P-02Q` / `P-12` 候选号待 catalog/types 正式确认。

## 六、证据落点

- 设计正文：`ledger/v3_design_brief.md`
- 生成/指标：`test_reports/f35/v3_design/**`
- V3 HTML：`test_reports/f35/review_v3/**`
- 独立复核：`test_reports/f35/verify_independent_v3/**`
- 交付物：`modules/模块15_音景资产/REVIEW_V3.html`（2,558,569 B）

## 七、不宣称

- V3 候选未接线；W9 未做；GN-004 未发起；**F35 未闭合**。
