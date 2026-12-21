# f42 Phase 1 · 证据索引（EVIDENCE_INDEX）

> 存在性：本索引列出的文件于 2026-11-26 逐条 `Test-Path` 核对——**71/71 存在，无缺失**。
> 路径根 = `test_reports/f42/phase1/`（除注明外）。四值/三值见 `PHASE1_CLOSURE.md`。**本索引不构成闭合宣告。**

## FC1 — 构建 / 连桥流式 / CJK（P1.0, P1.1, P1.2）
- `p1_0/FREEZE.json`, `p1_0/VERDICT.md`, `p1_0/verify_p1_0.py`, `p1_0/red_run.log`, `p1_0/green_run.log`
- `p1_1/VERDICT.md`, `p1_1/green_run.log`, `p1_1/red_run.log`
- `p1_2/VERDICT.md`, `p1_2/OPENCODE_TUI_PIN.md`, `p1_2/green_run.log`, `p1_2/red_run.log`
- `_LIVE/evidence/V1_tool.json`（工具帧）, `_LIVE/evidence/b1_bridge_stream.json`（真实流), `_LIVE/evidence/d6_prompt.json`（TUI 自发 prompt→助手回复）
- `_LIVE/evidence/V3_scroll.json`, `_LIVE/evidence/V3_scroll_rejudge.json`（长历史/滚动/follow）

## FC2 — 输入 / 命令面（P1.3）
- `p1_3/VERDICT.md`, `p1_3/green_run.log`, `p1_3/red_run.log`, `p1_3/paste_green.log`, `p1_3/paste_red.log`
- `_LIVE/evidence/V2_paste.json`, `_LIVE/evidence/V2_paste_bracketed.txt`, `_LIVE/evidence/V2_paste_raw_multiline.txt`

## FC3 — 裁决起源三分（P1.4）
- `p1_4/VERDICT.md`
- `p1_4/origin_green.log`, `p1_4/origin_red.log`, `p1_4/keys_green.log`, `p1_4/keys_red.log`, `p1_4/t1_green.log`, `p1_4/t1_red.log`
- `_LIVE/evidence/S4_origin_matrix.json`（起源 6 行矩阵）
- `_LIVE/evidence/t1_spawned.json`（spawned 标记）
- `_LIVE/evidence/L4_kernel_no_decision_producer.md`, `_LIVE/evidence/L4_bridge_decision_surface.md`, `_LIVE/evidence/L4_tui_d5_wiring.md`（R4 归因）

## FC4 — 后端口双向 + 无裁决类（P1.5）
- `p1_5/VERDICT.md`, `p1_5/SUBMIT_PACKAGE.md`
- `p1_5/validate_surface_schema.py`, `p1_5/consistency_lock.py`
- `p1_5/GREEN_run.log`, `p1_5/RED_run.log`, `p1_5/hb_green.log`, `p1_5/hb_red.log`
- `_LIVE/evidence/L1_backport.json`（跨进程 observe/state + 拒绝）

## FC5 — retarget 不终止旧任务（P1.6）
- `p1_6/VERDICT.md`, `p1_6/r2_red_run.log`, `p1_6/r2_green_run.log`
- `_LIVE/evidence/b5_retarget.json`（旧会话事后 200）

## FC6 — 极简只读树（P1.7）
- `p1_7/VERDICT.md`, `p1_7/green_run.log`, `p1_7/red_run.log`, `p1_7/readonly_grep.log`
- `_LIVE/evidence/R4_tree.json`, `_LIVE/evidence/R4_tree.txt`（真实父子会话 cluster=2）

## FC7 — TUI→IDE 深链（P1.8）
- `p1_8/VERDICT.md`, `p1_8/t2_green.log`, `p1_8/t2_red.log`, `p1_8/t2b_cmd_green.log`, `p1_8/t2b_cmd_red.log`
- `_LIVE/evidence/P18_e2e.json`, `_LIVE/evidence/P18_final.json`（Ctrl-O→rundll32→dev-11→IDE）
- `_LIVE/evidence/S3_os_deeplink.json`, `_LIVE/evidence/V3_scroll.json`（IDE 跳 scroll.rs）
- 抑制对照：`_LIVE/evidence/P18_*_suppress.txt`（`EUREKA_REVEAL_OPEN=0`）

## FC8 — 多实例 / 一键（拉起=spawned）（P1.9）
- `p1_9/VERDICT.md`
- `_LIVE/evidence/S5_spawn_gui.json`, `_LIVE/evidence/L3_spawn.json`, `_LIVE/evidence/L2b_second_instance.json`
- `_CHERRY/E1E5_VERDICT.md`, `_CHERRY/E1E5_E5_spawn.json`（cherry 侧 launcher 证据）
- `_CHERRY/INTERFACE.md`（seam 约定）

## 汇总 / 元证据
- `_LIVE/DEVICE_STATE.md`, `_LIVE/RESULTS.md`, `_LIVE/METHODS.md`, `_LIVE/RECIPE_INPUT.md`, `_LIVE/L4_FINDINGS.md`
- `_GROUP/note.md`, `_GROUP/round_live_fixes.md`, `_GROUP/recipe_registration.md`
- 本 `PHASE1_CLOSURE.md`, 本 `EVIDENCE_INDEX.md`

## 缺失项
- **无缺失**（上方 71 条逐条存在）。`public/**` 落盘（FC4 契约）对本支线读受限，**未在本索引断言**，以 `p1_5/SUBMIT_PACKAGE.md` 记录为准。
