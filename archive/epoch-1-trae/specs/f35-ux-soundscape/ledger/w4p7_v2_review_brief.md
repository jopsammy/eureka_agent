# f35 · W4-P7 V2 音景优化与 A/B 审查简报

> **批次**：W4-P7 ｜ **日期**：2026-11-09 ｜ **角色**：F35 支线权威（主线程 / lelouch 点名）
> **授权**：人类 2026-11-09 反馈——操作音量 OK；提示/错误再压低但不低于操作；新增「提问」「主线程起搏」；整体自然/圆润/丰满/层次；#12 P-02 尖锐、#20 P-08 场景奇怪需重做；保持 HTML 汇报思路 + 两版对比（含试听）；不铲 V1。
> **性质**：V2 = **候选资产 + 审查物**；V1 资产与运行时保持不动；**未接线、不代 W9、不宣称 F35 闭合**。

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 过程 | 读 V1 源 → 派 D（V2 设计+22 音资产+per-sound 脚本+brief）→ 派 H（`REVIEW_V2.html` A/B）→ 派 V 独立复核 → 四锚 append + 变更档。 |
| (2) 状态 | 本批**叶级已闭合**；V2 候选未接线；F35 支线整体**未闭合**。 |
| (3) 结果 | V1 未动（20/20）；V2 可复现 22/22；`REVIEW_V2.html` 42 音频、22 卡、7 章、自包含。 |

## 一、V2 范围（22 音 / 19 语义）

- operation 10：madoka_engage / madoka_disengage / message_send / ide_ref_dropped / ide_drag_start / ide_panel_toggle / decision_submitted / tool_permission_granted / tool_permission_denied / action_success
- notification 9：turn_complete / **decision_required（重做）** / **question_asked（新，候选 P-02Q）** / connection_lost / connection_restored / subagent_terminal / bringup_done / **awaiting_elsewhere（重做）** / **root_pacing（新，候选 P-12）**
- error 3：tool_rejected / tool_failed / turn_failed

## 二、人类反馈落实

| 反馈 | 落实 |
|---|---|
| 操作音量 OK；提示/错误再压低但不低于操作 | RMS：operation -24 / notification -22 / error -20.7（均低于 V1，仍 error>notification>operation） |
| 自然/圆润/丰满/层次 | 短 reverb（卷积）/ tanh 软饱和 / 低通去毛刺 / body / attack 柔化；提示加和声与尾韵 |
| 三类差异化增强 | operation=质感；notification=和声丰满+余韵；error=低频重量+柔化（不同参数方向） |
| #12 P-02 尖锐 | 去 FM 高音铃；centroid 6571→730Hz；attack 2.9→6.7ms；中低音区+暖低通+reverb |
| #20 P-08 场景奇怪 | 重诠释为「别处需要你」柔和召唤；centroid 3317→713Hz；双音轻上扬+空间感 |
| 新增「提问」 | `question_asked` 与裁决同族（同 E5 根 / SINE pad+MARIMBA / 近空间）；裁决下行稳、提问上行轻短；拟以 `question_card.source` 区分 |
| 新增「主线程起搏」 | `root_pacing`：E3 双击心跳 + A3→E4 上行；对应 F34 `root_repacing`；渲染层暂无事件源 |
| 保持汇报思路 + 两版对比 | `REVIEW_V2.html` 同结构，20 音 V1/V2 双试听 + 2 新卡；矩阵含 V1/V2 指标 |
| 不铲 V1 | V1 20 WAV/manifest/脚本/`REVIEW.html` 均未动（独立复核 20/20） |

## 三、委派台账

| 阶段 | subagent_type | task_id | 结果 |
|---|---|---|---|
| W4-P7-D V2 设计+资产 | general | `ses_e42218983ffe8TQbkssm1hJO46` | 完成（叶级） |
| W4-P7-H V2 审查 HTML | general | `ses_e4215ad89ffeD3fMexCHCYc95d` | 完成（叶级） |
| W4-P7-V 独立复核 | general | `ses_e42104a23ffebFIPc2KTstf5JT` | 全 PASS（独立） |

## 四、独立复核结论（不复用自述）

- V1 未动：20/20 SHA == `manifest.json`；`REVIEW.html` 730,710 B 保留。
- V2 复现：`verify_repro_v2.py` → `PASS (22/22 full + 22/22 independent + V1 unchanged)`；自跑全量 SHA 22/22；抽查 4 单音 4/4。
- HTML：42 data URI（20 V1 + 22 V2）、22 卡（20 双试听 + 2 新）、7 章、外部引用 0、解码 42/42 SHA 匹配。
- 复核叶自纠一处器械假红（chatbox 复用卡被误计入逐音卡），非产物缺陷。

## 五、偏差 / 待办（接线前必须处置）

1. **体积**：V2 22 WAV = 680,108 B，为 V1 spec 600KB 上限的 **113.35%**；候选未接线，暂不触发预算闸门。接线前须重新核定预算或压缩（不得偷改听感）。
2. **时长**：4 音超 V1 时长带（madoka_engage 360 / madoka_disengage 340 / decision_submitted 210 / turn_failed 560ms）——接线前与预算一并核定。
3. **新语义接线**：`question_card.source` 真实字段取值须核对；F34 `root_repacing` 须新增主→渲染事件通道。
4. **P-02Q / P-12** 为候选号，正式接 catalog/types 时确认。

## 六、证据落点

- 设计正文：`.trae/specs/f35-ux-soundscape/ledger/v2_design_brief.md`
- 生成/指标：`test_reports/f35/v2_design/**`
- V2 HTML：`test_reports/f35/review_v2/**`
- 独立复核：`test_reports/f35/verify_independent_v2/**`
- 交付物：`modules/模块15_音景资产/REVIEW_V2.html`（1,696,772 B）

## 七、不宣称

- V2 候选未接线；W9 未做；GN-004 未发起；**F35 未闭合**。
