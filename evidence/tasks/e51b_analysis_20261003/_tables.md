# E51-c 第五轮四臂 raw 独立复算（不采信 stored asserts）

> 直读 run_{A23,B23,C23,D23}.json；core 断言由原始字段重算，与 stored asserts 逐项对照。


## 一、core 断言复算对照（stored vs recalc）

| 臂 | stored==recalc | mismatch | rounds_completed(recalc) |
|---|---|---|---|
| A23 | ✅ 一致 | — | 8/8 |
| B23 | ✅ 一致 | — | 8/8 |
| C23 | ✅ 一致 | — | 3/3 |
| D23 | ✅ 一致 | — | 7/8 |

## 二、五轮四臂逐轮观测


### A23（arm A，2026-10-03T21:22:44 → 2026-10-03T21:28:12）
- design: `{"rounds": 8, "subagent_rounds": [], "new_session": true, "stable_s": 75.0, "poll_s": 0.6, "round_timeout_s": 300.0, "c_settle_window_s": null}`
- kernel assistants_in_run = 8；anomalies = ["窗口最小化后可见性仍非 hidden：{'method': 'ps-user32', 'rc': 0, 'out': 'minimized: electron(30560): Cherry Studio', 'vis': 'visible'}"]

| 轮 | sub_seen | timeout | submit_locked | subBlocks | subWriting | subStatuses | t_first | t_zero |
|---|---|---|---|---|---|---|---|---|
| r1 | False | False | None | 0 | 0 | {} | None | None |
| r2 | False | False | None | 0 | 0 | {} | None | None |
| r3 | False | False | None | 0 | 0 | {} | None | None |
| r4 | False | False | None | 0 | 0 | {} | None | None |
| r5 | False | False | None | 0 | 0 | {} | None | None |
| r6 | False | False | None | 0 | 0 | {} | None | None |
| r7 | False | False | None | 0 | 0 | {} | None | None |
| r8 | False | False | None | 0 | 0 | {} | None | None |

### B23（arm B，2026-10-03T21:29:41 → 2026-10-03T21:34:33）
- design: `{"rounds": 8, "subagent_rounds": [3], "new_session": true, "stable_s": 75.0, "poll_s": 0.6, "round_timeout_s": 300.0, "c_settle_window_s": null}`
- kernel assistants_in_run = 9；anomalies = ["窗口最小化后可见性仍非 hidden：{'method': 'ps-user32', 'rc': 0, 'out': 'minimized: electron(29356): Cherry Studio', 'vis': 'visible'}"]

| 轮 | sub_seen | timeout | submit_locked | subBlocks | subWriting | subStatuses | t_first | t_zero |
|---|---|---|---|---|---|---|---|---|
| r1 | False | False | None | 0 | 0 | {} | None | None |
| r2 | False | False | None | 0 | 0 | {} | None | None |
| r3 | True | False | None | 1 | 0 | {"done": 1} | 10.62 | 27.73 |
| r4 | True | False | None | 1 | 0 | {"done": 1} | 7.29 | 7.29 |
| r5 | True | False | None | 1 | 0 | {"done": 1} | 7.15 | 7.15 |
| r6 | True | False | None | 1 | 0 | {"done": 1} | 7.15 | 7.15 |
| r7 | True | False | None | 1 | 0 | {"done": 1} | 7.06 | 7.06 |
| r8 | True | False | None | 1 | 0 | {"done": 1} | 5.95 | 5.95 |

### C23（arm C，2026-10-03T21:17:02 → 2026-10-03T21:19:53）
- design: `{"rounds": 3, "subagent_rounds": [], "new_session": false, "stable_s": 75.0, "poll_s": 0.6, "round_timeout_s": 300.0, "c_settle_window_s": 60.0}`
- kernel assistants_in_run = 3；anomalies = ["窗口最小化后可见性仍非 hidden：{'method': 'ps-user32', 'rc': 0, 'out': 'minimized: electron(20328): Cherry Studio', 'vis': 'visible'}"]

| 轮 | sub_seen | timeout | submit_locked | subBlocks | subWriting | subStatuses | t_first | t_zero |
|---|---|---|---|---|---|---|---|---|
| r1 | True | False | None | 6 | 0 | {"failed": 5, "success": 1} | 6.13 | 6.13 |
| r2 | True | False | None | 33 | 0 | {"failed": 33} | 6.0 | 6.0 |
| r3 | True | False | None | 33 | 0 | {"failed": 33} | 5.96 | 5.96 |

### D23（arm D，2026-10-03T21:36:00 → 2026-10-03T21:45:31）
- design: `{"rounds": 8, "subagent_rounds": [3, 6], "new_session": true, "stable_s": 75.0, "poll_s": 0.6, "round_timeout_s": 300.0, "c_settle_window_s": null}`
- kernel assistants_in_run = 10；anomalies = ["窗口最小化后可见性仍非 hidden：{'method': 'ps-user32', 'rc': 0, 'out': 'minimized: electron(28264): Cherry Studio', 'vis': 'visible'}", "r2: 轮超时（writing 悬挂或流未闭合）end_snap={'n': 4, 'lastRole': 'assistant', 'lastStatus': 'success', 'subBlocks': 0, 'subWriting': 0, 'loading': False}"]

| 轮 | sub_seen | timeout | submit_locked | subBlocks | subWriting | subStatuses | t_first | t_zero |
|---|---|---|---|---|---|---|---|---|
| r1 | False | False | None | 0 | 0 | {} | None | None |
| r2 | False | True | None | 0 | 0 | {} | None | None |
| r3 | True | False | None | 1 | 0 | {"done": 1} | 5.98 | 16.31 |
| r4 | True | False | None | 1 | 0 | {"done": 1} | 5.94 | 5.94 |
| r5 | True | False | None | 1 | 0 | {"done": 1} | 7.31 | 7.31 |
| r6 | True | False | None | 2 | 0 | {"done": 2} | 5.94 | 17.26 |
| r7 | True | False | None | 2 | 0 | {"done": 2} | 7.28 | 7.28 |
| r8 | True | False | None | 2 | 0 | {"done": 2} | 7.16 | 7.16 |

## 三、跨轮红绿对照（C21 二批前 / C22 二批后 / C23 三批后）

| 项 | C21 | C22 | C23 |
|---|---|---|---|
| round | 3 | 4 | 5 |
| recalc.lock_V_C1_subwriting_cleared_60s | False | False | True |
| recalc.lock_V_C2_r2_submit_not_locked | False | False | True |
| recalc.lock_T6_negative | False | False | True |
| rounds_completed | 0/3 | 0/3 | 3/3 |
| r1 subStatuses | {"writing": 5, "success": 1} | {"writing": 5, "success": 1} | {"failed": 5, "success": 1} |
| r1 subWriting(end_snap) | 5 | 5 | 0 |
| r1 t_first→t_zero | 6.14→None | 6.36→None | 6.13→6.13 |
| r1 disease_confirmed | True | True | None |
| r2 submit_locked | True | True | None |
| r2 snap_when_locked | 在 | 在 | — |

## 四、D 臂 r2 异常性质（跨轮）

| run | timeout | wall_s | submit_locked | end_snap.subWriting | subStatuses |
|---|---|---|---|---|---|
| D21 | True | 301.6 | None | 0 | {} |
| D22 | True | 301.2 | None | 0 | {} |
| D23 | True | 301.1 | None | 0 | {} |

## 五、器械 diff（rerun3 vs rerun2，归一化标签后）


### arm（差异行数 = 27）
```
-"""E51-c 二批修复后四臂会话级复验驱动器（第四轮；零产品代码改动；探针只落 test_reports/e51b_live/）。
-
-承 E51c 二批修复（c_fix3：主进程 turnStartedAt vs kernel time.created 反查打标
-restored + 渲染层 restored 帧诞生即终态 FAILED，单测机制级闭合）+ 第三轮 C21 红证
-（fresh 孤立残块逃逸 T1/T2，red_attribution_C21.md）：在**二批修复码在位**的 dev HEAD
-上四臂重跑，取得 E51-c「会话级」绿证（骨架⑥收口：红→绿对照）。与第三轮
-e51c_rerun_arm.py 逐行同型，仅 round 标记 A→B、run 代号 X→Y。
+"""E51-c 三批修复后四臂会话级复验驱动器（第五轮；零产品代码改动；探针只落 test_reports/e51b_live/）。
+
+承 E51c 三批修复（c_fix4：backfill 差集回填投递点 rawValue 无条件 restored=true，
+EurekaAgentService.ts:3577-3583，单测机制级闭合——红绿消融四步全 true + 回归 34文件/331
+零劣化）+ 第四轮 C22 红证（投递者定谳 = runDelegationBackfillOnce 差集回填，
+red_attribution_C22.md）：在**三批修复码在位**的 dev HEAD 上四臂重跑，取得 E51-c
+「会话级」绿证（骨架⑥收口：红→绿对照）。与第四轮 e51c_rerun2_arm.py 逐行同型，
+仅 round 标记 A→B、run 代号 22→23。
-用法：python e51c_rerun2_arm.py --arm A|B|C|D --run N --tag A22
+用法：python e51c_rerun3_arm.py --arm A|B|C|D --run N --tag A23
-        "tag": tag, "arm": arm, "run_no": args.run, "round": R,  # 第四轮：E51c 二批修复（c_fix3）后会话级复验
-        "rerun_context": "E51-c 二批修复（主进程 isRestoredSubagentStart 反查打标 + 渲染层 restored"
-                         " 诞生即终态，evidence/SB7+/e51/c_fix3 单测机制级闭合）后四臂重跑；"
-                         "绿证判据 = F14a_61 裁定② T6 转阴（第三轮 C21 红基线）",
+        "tag": tag, "arm": arm, "run_no": args.run, "round": R,  # 第五轮：E51c 三批修复（c_fix4 backfill restored）后会话级复验
+        "rerun_context": "E51-c 三批修复（backfill 差集回填投递点 rawValue 无条件 restored=true，"
+                         "EurekaAgentService.ts:3577-3583，evidence/SB7+/e51/c_fix4 单测机制级闭合）"
+                         "后四臂重跑；绿证判据 = F14a_61 裁定② T6 转阴（第三/四轮 C21/C22 红基线）",
-    ap.add_argument("--run", type=int, default=22)
+    ap.add_argument("--run", type=int, default=23)
```

### sequence（差异行数 = 22）
```
-"""E51-c 二批修复后四臂会话级复验：序列编排器（第四轮）。
-
-与 e51c_rerun_sequence.py（第三轮）的差异（显式登记）：
-1. run_arm 换 e51c_rerun2_arm.py（round 标记 4 + 二批修复 rerun_context；其余逐行同型）。
+"""E51-c 三批修复后四臂会话级复验：序列编排器（第五轮）。
+
+与 e51c_rerun2_sequence.py（第四轮）的差异（显式登记）：
+1. run_arm 换 e51c_rerun3_arm.py（round 标记 5 + 三批修复 rerun_context；其余逐行同型）。
-3. Data/IndexedDB 种子复原 + api 端口缓存对齐 + 桥自管：与第二/三轮完全同口径
-   （IndexedDB_seed 含 SA0 时代 9 个 WRITING 残块——C 臂疾病前态载体，二批修复后
-   预期重放帧被反查打标 restored → 渲染层诞生即 FAILED 终态；每 run 复原保证
+3. Data/IndexedDB 种子复原 + api 端口缓存对齐 + 桥自管：与第二/三/四轮完全同口径
+   （IndexedDB_seed 含 SA0 时代 9 个 WRITING 残块——C 臂疾病前态载体，三批修复后
+   预期 backfill 回填帧带 restored=true → 渲染层诞生即 FAILED 终态；每 run 复原保证
-用法：python e51c_rerun2_sequence.py C22 A22 B22 D22
-输出：test_reports/e51b_live/sequence_rerun2_{ts}.log
+用法：python e51c_rerun3_sequence.py C23 A23 B23 D23
+输出：test_reports/e51b_live/sequence_rerun3_{ts}.log
-        print("usage: python e51c_rerun2_sequence.py C22 A22 B22 D22 ...")
+        print("usage: python e51c_rerun3_sequence.py C23 A23 B23 D23 ...")
-                    [PY, str(HERE / "e51c_rerun2_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag],
+                    [PY, str(HERE / "e51c_rerun3_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag],
```

## 六、dev_C23.log 扫描

```json
{
  "backfill_started": 1,
  "backfill_done_lines": [
    "delegation presentation backfill done {\n  listed: 100,\n  backfilled: 6",
    "delegation presentation backfill done {\n  listed: 100,\n  backfilled: 0",
    "delegation presentation backfill done {\n  listed: 100,\n  backfilled: 0",
    "delegation presentation backfill done {\n  listed: 100,\n  backfilled: 0"
  ],
  "backfill_done_backfilled": [
    "652",
    "6",
    "0",
    "0",
    "0"
  ],
  "backfill_fail_closed": 4,
  "subagent_start_hits": 0,
  "turn_listener_probe_hits": 3,
  "stream_finished": 3,
  "probe_delivered_types": [
    "session.next.step.ended",
    "session.next.step.ended",
    "session.next.step.ended"
  ]
}
```