# E1 · I8 红先证承重四步记录

- 日期：2026-10-05 02:35:08　采样时长：2.5s/步
- 复算命令：`python e1_i8_redgreen.py`（工作目录 `test_reports/f16_live/`）
- 判据 J1：presented 帧数>0 + 时间戳有序 + I7 交叉（Tracing 事件计数 × 页内 rAF 计数）非空

| 步 | 内容 | 结果 | 关键数字 |
|---|---|---|---|
| GREEN | 正常抓取 + J1 断言 | PASS（断言通过） | frames=340 source=Display::DrawAndSwap span=2924.0ms fps=115.9 |
| RED | 反事实断言（frames==0 / ts 严格递减）期望 AssertionError | PASS（两条反事实断言均如期抛 AssertionError） | ["AssertionError as expected", "AssertionError as expected"] |
| ABLATE | 摘除 Tracing，动画照跑 | PASS（消融回红） | ablated_frames=0 raf=348（动画确跑而帧序列为空 ⇒ 红来自摘除 Tracing 而非页面静止） |
| REGREEN | 还原 Tracing | PASS（复绿） | frames=286 |

**裁决：判据非恒真且真承重（四步全成立）**

## 消融步三件套（红归因锚）

- defect_stack（此处=判据失败原文）：`AssertionError as expected: [ABLATE] presented frames == 0`
- log_line：探针日志「ablation mode: Tracing NOT started」+ 动画 raf=348（页内活动正常）
- state_snapshot：消融态 presented=0 / trace_events=0；GREEN/REGREEN 态 presented>0
- 归因论证：消融步红 = 摘除 Tracing 致帧序列为空（页面动画经 rAF 计数证实在跑），排除「页面静止致无帧」的解释 ⇒ 判据承重于 Tracing 机制本身。
