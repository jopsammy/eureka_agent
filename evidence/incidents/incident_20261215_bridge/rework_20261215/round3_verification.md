# 第三轮返修验证记录（2026-12-16，桥/核 P0 修复叶）

基线（开工实读，与任务给定一致）：bridge `B148D79BA1C4` / adapter `1CCDEDE01B27` / http_api `D60F5AB76DD3` / router `3B692382091C`。无 anyaforger 覆盖；未触碰活栈 PID/ch cherry/public/.eureka/rules。

## RED（修复前，第二轮独立复核既有证据）
- `leaf_va_dup_result.txt`：`cursors={SA:0}`, `remembered=evt...000002`, `c2_ids=[evt...000001, evt...000002]`, `duplicate_prior_ids` 2 项。
- `leaf_va_race_result.txt`：`wait0_after_close_0_2`: `remembered_after_gap=evt...000001`（gap 自身）、`noheader_got_gap=false`。

## GREEN（修复后）
- 新增测试：`test_bridge_prelude_no_duplicate_mapped_seq_gap_live`、`test_bridge_noheader_reconnect_race_gap_not_lost`、`test_bridge_downstream_unknown_anchor_falls_back_tail`。
- `pytest modules/模块0_核适配层/test_bridge_global_sse_tail.py -q` → **16 passed**（日志 `test_bridge_global_sse_tail_round3.log`）。
- `leaf_va_dup_round3_result.json`：`cursors={SA:2}`, `remembered=evt...000002`, `c2_ids=[]`, `duplicate_prior_ids=[]`。
- `leaf_va_race_round3_result.json`：三种时序均 `remembered_after_gap=anchor`、`cursors={SA:0}`、`noheader_got_gap=true`、`header_got_gap=true`。
- `leaf_va_verify_adapted_round3_result.json`：case2 history=false/gap=true/reconnect_live=true；case4 `[first, after-fallback]`；case5 live 0.047s；case6 B1_gap=true/B2_live=true；其余同前全绿。
- 回归：桥核心组合 78 passed；桥/路由组合（含 test_u0_http_bridge，NO_PROXY）218 passed, 1 failed（基线 `/api/session` 旧 404 断言）；内核 7 文件 102 passed；status_starvation+bridge_files+f28+queue_profile+bridge_errors 68 passed。

## 最终 sha256
- `modules/模块0_核适配层/u0_http_bridge.py`: `7096b888b8d24448c58db6b37cb540718e1b1f5ba0c3a8ca4a4cf22f18e88aa3`
- `modules/模块0_核适配层/test_bridge_global_sse_tail.py`: `6697b44aa352dfcf2dcc9f769b8ddc7cf8fc06479d00c77d40a413e798fd1b40`
- adapter/http_api/router 未变，与第二轮 sha 相同（见变更档 §8.3/§9.4）。
