# E3 I8 红先证承重四步（判据 = J3「何时上屏」口径）

- 日期：2026-10-05 03:08:45　block_ms=600
- **总结论：四步全成立**

## ①GREEN（i8green）verdict=PASS
- [PASS] i7_pass
- [PASS] bridge_consistent
- [PASS] A_status_ok
- [PASS] B_status_ok
- [PASS] A_latency_bounds
- [PASS] B_latency_bounds
- [PASS] B_distinction_evidence
- [PASS] presented>0
- 关键数字：{"A_latency_ms": 27.876, "B_latency_ms": 621.108, "A_paint_delay_ms": 20.2, "B_paint_delay_ms": 613.5, "presented": 1142, "offsets": [29222588.427, 29222588.398]}

## RED1_A_latency<0（）verdict=PASS
- 反事实断言如期 AssertionError：counterfactual held: A latency NOT < 0

## RED2_B_latency<100ms（）verdict=PASS
- 反事实断言如期 AssertionError：counterfactual held: B latency NOT < 100ms

## RED3_presented==0（）verdict=PASS
- 反事实断言如期 AssertionError：counterfactual held: presented NOT == 0

## RED4_bridge_inconsistent（）verdict=PASS
- 反事实断言如期 AssertionError：counterfactual held: bridge consistent

## ③消融回红（i8ablation）verdict=PASS
- [PASS] A_back_red
- [PASS] B_back_red
- [PASS] presented_still>0
- [PASS] raf_still>0
- [PASS] bridge_still_consistent
- 归因：送显帧与时钟桥仍在 ⇒ 回红归因于 observer 注册摘除（承重点），非页面静止

## ④复绿（i8restore）verdict=PASS
- [PASS] i7_pass
- [PASS] bridge_consistent
- [PASS] A_status_ok
- [PASS] B_status_ok
- [PASS] A_latency_bounds
- [PASS] B_latency_bounds
- [PASS] B_distinction_evidence
- [PASS] presented>0
- 关键数字：{"A_latency_ms": 30.228, "B_latency_ms": 622.067, "A_paint_delay_ms": 24.6, "B_paint_delay_ms": 617.3, "presented": 1148, "offsets": [29222588.394, 29222588.382]}

## 窗口标定
- B_latency_lower：block_ms×0.9=540ms（注入同步阻塞600ms；t_paint≥t0+600减时钟量化余量）
- latency_upper：5000ms（阻塞×8调度余量）
- A_latency_upper：500ms=刷新预算8.33ms×60（实测~34ms，×15安全系数）

## 复算命令
```
cd test_reports/f16_live && python e3_i8_redgreen.py
```