# F17 R1 红先证（判据两跑制案卷）

> 纪律来源：AGENTS.md §4.13「红先证全案强制」（2026-09-24 人类指令）——任何判据用于判绿前必须先证明其能红。
> 复算命令：`python f17_r1_redfirst.py`（合成数据静态验证，不依赖真 run；退出码 0 = 全判据具区分力）。
> 执行记录：2026-10-05，执行人 = F17 Task5 第 3 任 subagent；结果 = **ALL OK（六判据全具区分力）**。

## 两跑结果（实跑输出）

| 判据 | GREEN（正向断言，期望通过） | RED（反事实断言，期望 AssertionError） | 补证 |
|---|---|---|---|
| J1 stored==recalc | PASS | PASS（如期 AssertionError） | — |
| J2 presented_ordered | PASS | PASS | — |
| J3 t_first_present（fire→mut→首送显帧） | PASS（tfp=60.0ms±0.5） | PASS | mut mark 缺席 ⇒ tfp=None（区分力补证 PASS） |
| J4 raf_healthy（min(mean)<50ms 且 samples≥60） | PASS | PASS（1000ms 节流数据判不健康） | 见下注 |
| J5 jank_ratio（>8.33ms 占比） | PASS（平滑流 <0.05） | PASS（50ms 帧间隔流不误判低 jank） | — |
| J6 percentile 边界 | PASS（空/单值/中位） | PASS | — |

## 判据覆盖说明

- **J1/J3/J5/J6** 直接调用生产函数（`f17_r1_run_arm.recompute_stored / analyze_round_trace / percentile`），非复刻——红绿结论即生产判据行为。
- **J2** 为 `run()` 内联表达式（`seq != sorted(seq)`），测试侧原样复刻并对合成序列入题；属判据逻辑验证（已在此声明，不冒充生产调用）。
- **J4** 复刻 `refresh_probe` 记录结构（`samples = rAF tick 数 = intervals+1`）。**首跑事故登记**：复刻初版误取 `rr_analyze()["samples"]`（该键不存在，analyze 只给 `n`）致 GREEN 假红——红先证流程当场抓到**测试侧复刻保真度缺陷**（器械假红），修正后两跑通过。此案例本身即「红先证防恒真/恒假判据」的实证。
- **UI 依赖判据**（fill 成功 / textarea 出现 / 轮完成检测）不可静态合成，其红先证由 pilot A0 活测承担：pilot 的 r1-fill 若失败即红（前一轮 pilot_A0.json 已实证 fill 失败能被捕获并记 anomaly——该判据「能红」已成立）。

## 结论

六条机判判据均证明非恒真（能红）且非恒假（能绿），可进入批量判读。复算：`python f17_r1_redfirst.py` → `红先证总判：ALL OK`。
