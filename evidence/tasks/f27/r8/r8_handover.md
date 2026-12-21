
## R8 状态（2026-10-26）

- 速度 live：T0→child 18,077ms（父模型 task 调用）；T0→首条文本 71,348ms（child 模型生成）；API create p50 41.7ms；child kernel→DB p50 94ms。详见 `R8_SPEED_REPORT.md` / `live_speed_t0.json`。
- subtree live（`post_fix.json`）：middle+grand kernel idle、node cancelled、fact 覆盖、event 每 id 一次；record/block 断言仍 false（脚本未取到 record；grand 无 SUBAGENT block）。
- 汇报 live：completed child `session_1793014490273_ruq3oe3cc`，block.decision 空，详情 report=`OK` / source=message（P 修复生效）。
- 重激活：修复“重启重发被误当新 run”；重启后 31 nodes/0 running；纯测试 26/26；真 live 终止→反馈→同 child 新任务未做。
- P0 事故：P 叶误删 module12 src 97 文件；已恢复 view 16 + 4 tests/69 tests；6 tests/48 tests 丢失；domain 为 dist shim；**源树不完整**，不得称 P 闭合。
- 门禁：cherry web typecheck RC0；R8 browser 86/86；module12 tests 69/69；module12 build RC0；module12 tsc 仍因恢复测试 implicit-any 未过。
