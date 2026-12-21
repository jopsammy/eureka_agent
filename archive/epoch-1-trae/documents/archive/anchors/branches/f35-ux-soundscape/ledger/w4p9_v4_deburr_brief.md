# f35 · W4-P9 V4 去毛刺/圆润调优简报

> **批次**：W4-P9 ｜ **日期**：2026-11-09 ｜ **角色**：F35 支线权威（主线程 / lelouch 点名）
> **授权**：人类 2026-11-09 第四轮反馈（冻结 8 + 调优 14，去电音毛刺/圆润自然；四轮试听对比）；保持 lelouch 纪律。
> **性质**：V4 = **候选**；V1/V2/V3 资产与运行时不动；未接线、不代 W9、不宣称 F35 闭合。

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 过程 | 读 V3 源 + 逐条反馈 → 派 D（V4 冻结+调优+brief）→ 派 H（`REVIEW_V4.html` 四版）→ 派 V 独立复核 → 四锚 append + 变更档。 |
| (2) 状态 | 本批**叶级已闭合**；V4 候选未接线；F35 支线整体**未闭合**。 |
| (3) 结果 | 冻结 8 音 V4==V3；14 音去毛刺；V4 可复现 22/22；`REVIEW_V4.html` 86 音频、22 卡、7 章、自包含。 |

## 一、冻结 / 调优清单（编号同有反馈）

- **冻结（V4==V3，逐字节）**：#1 madoka_engage｜#2 madoka_disengage｜#4 ide_ref_dropped｜#5 ide_drag_start｜#6 ide_panel_toggle｜#7 decision_submitted｜#10 action_success｜#19 subagent_terminal（8/8 SHA 相等）。
- **调优（14）**：#3 message_send（尾）｜#8 tool_permission_granted（中）｜#9 tool_permission_denied（中）｜#11 turn_complete（全程）｜#12 decision_required（尾，圆润）｜#13 question_asked（尾）｜#14 tool_rejected（前中）｜#15 tool_failed（前中）｜#16 turn_failed（全程）｜#17 connection_lost（前）｜#18 connection_restored（前）｜#20 bringup_done（全程）｜#21 awaiting_elsewhere（前）｜#22 root_pacing（尾）。

## 二、去毛刺/圆润手段（V4）

- 去 tanh 过驱动（奇次谐波 buzz）→ sine 主导 + 低电平 2 次谐波；
- 去 triangle buzz → sine 主导/更强低通；
- 陡低通 + 更低截止（操作 ~6–7k / 提示 ~4.5–6k / 错误 ~3.5–4.5k）；
- attack ≥8–12ms；包络 smoothstep/cosine 平滑；末端 ≥30–50ms fade；
- reverb：低通平滑指数衰减 IR、降湿、缩短，避免金属/梳状与硬截尾；
- 定位：前端→attack/onset 谐波；中部→saturation/谐波/低通；尾部→release/reverb/fade；全程→整体合成链。

## 三、V3→V4 指标摘要（谱平坦度=毛刺代理，越低越纯；质心 Hz）

- 尾部：#3 806→617、-69.9→-76.4dB、>4k -43.5→-77.6；#12 676→479、-66.6→-77.7（560ms 不变）；#13 1009→765、>4k -30.4→-79.8；#22 395→266、-69.1→-78.3（460ms 不变）。
- 中部：#8 853→796、-73.1→-77.0；#9 903→660、-66.3→-75.5。
- 全程：#11 1111→819、-63.9→-77.5；#16 214→140、-73.2→-80.4；#20 846→567、-63.6→-77.4（保留 E4/B4/E5 终止式）。
- 前/中段：#14 231→155、-73.4→-80.7；#15 278→189、-73.8→-80.3；#17 364→240、-70.1→-79.0；#18 649→439、-68.8→-79.2；#21 622→443、-69.8→-78.1。
- 响度维持：op -24 / notification -22（question -22.8 / awaiting -23）/ error -20.7 dBFS RMS。

## 四、委派台账

| 阶段 | subagent_type | task_id | 结果 |
|---|---|---|---|
| W4-P9-D V4 生成 | general | `ses_e41abc84bffeYw3QWUzA42fbba` | 完成（叶级） |
| W4-P9-H V4 审查 HTML | general | `ses_e41a0bf8bffeGu284QoITYddXL` | 完成（叶级） |
| W4-P9-V 独立复核 | general | `ses_e419b7f61ffe71GaSLZA9CDwBq` | 全 PASS（独立） |

## 五、独立复核结论（不复用自述）

- V1 20/20、V2 22/22、V3 22/22 SHA 未变；三份 REVIEW 尺寸不变。
- V4：`verify_repro_v4.py` PASS；自跑全量 22/22；抽查 4 单音 4/4。
- **冻结 8 音 V4==V3**（8/8 SHA）。
- HTML：86 data URI（20+22+22+22）、22 卡（20 四试听 + 2 三试听）、冻结标注 8/8、7 章、外部引用 0、解码 86/86 匹配。

## 六、偏差 / 待办（接线前处置）

1. **体积**：V4 22 WAV = 621,014 B（与 V3 等量，超 V1 spec 600KB 的 103.5%）。
2. **时长**：沿用 V3（3 处超 V1 带：madoka_engage 360 / madoka_disengage 330 / turn_failed 550ms）。#1/#2 为冻结音，人类已认定符合。
3. **新语义接线**：`question_card.source` 核对；F34 `root_repacing` 需新增主→渲染事件通道。
4. `P-02Q` / `P-12` 候选号待正式确认。

## 七、证据落点

- 设计正文：`ledger/v4_design_brief.md`
- 生成/指标：`test_reports/f35/v4_design/**`
- V4 HTML：`test_reports/f35/review_v4/**`
- 独立复核：`test_reports/f35/verify_independent_v4/**`
- 交付物：`modules/模块15_音景资产/REVIEW_V4.html`（3,410,786 B）

## 八、不宣称

- V4 候选未接线；W9 未做；GN-004 未发起；**F35 未闭合**。
