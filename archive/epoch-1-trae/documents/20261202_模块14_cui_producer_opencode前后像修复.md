---
timestamp: "2026-12-02 21:20:00"
issue_id: "模块14-20261202-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块14_崔判官系统/cui/producer.py"
affected_modules: ["模块14"]
---

# 20261202_模块14_cui_producer_opencode前后像修复

## 第一章：问题分析

- **问题现象**：W102 用真实 opencode TUI（`packages/tui` + 真实 opencode server）跑 `/undo` 时，cui 撤销请求已正确到达 `/api/session/<sid>/undo`，但回执为 `eureka.undo.blocked/1`、`reason=no_previous_turn`，文件未回滚；producer 的 `published=[]`，窗口 `skipped` 于 `session.idle`，`degraded` 出现 `path_missing:write` / `path_out_of_workspace:write`。
- **影响范围**：CUI checkpoint 生产端（`cui/producer.py`）在 **opencode 事件源**下的文件变更捕获；prokaryon 事件源不受影响。
- **根因**（`test_reports/f38/f38b_w102_tuipty/20261202T124610Z/raw_frames.jsonl` 实测）：
  1. opencode tool part 先发 `state.status=pending` 且 **`state.input={}`**，随后 `running`/`completed` 才带 `{filePath, content}`。原 `_ingest` 只在**首个**事件（pending、空 input）调 `_capture_before`，`path=None`；后续事件因 `call` 已存在不再取路径 → 整个窗口被 `path_out_of_workspace` 跳过。
  2. 即使补取路径，`running` 事件到达时 write 往往已落盘；`_capture_before(pre_exec=True)` 直接读盘会读到 after image。对新文件，`before` 被误判为「与 after 相同」→ `_register_completed` 走 no-op 分支，不产生 change。

## 第二章：修复方案

- **方案**：仅在 `cui/producer.py` 做两处最小修正：
  1. `_ingest`：首次捕获后，若 `call.path is None` 且后续帧带可用 input（`filePath|file_path|path`），用最新 `input` 重新 `_capture_before`，并在成功取到路径时清除 `path_missing` 降级。
  2. `_capture_before(pre_exec=True)`：仅对 `write`，当磁盘内容 == 声明 `content` 且该路径被 `--baseline-prefix` 覆盖、且**不在启动基线**、且本进程尚未写过该路径时，判定为「本回合新建文件」，`before=None`（撤销 = unlink）。
- **替代方案与否决**：① 改 opencode/核基线让 `pending` 带 input——否决（基线只读、跨版本不稳）；② 让测试直接 seed checkpoint——否决（会把真实生产路径缺陷藏起来）；③ 改模块3 turn 投影把首 checkpoint 当 turn——否决（改变 URSL 既有语义，超出本缺陷范围）。
- **风险评估**：只影响 opencode 事件源的 `write` 前像重建；prokaryon 路径（`pre_exec=False`）与 `edit` 分支不变。回归由 `tests/test_cui_producer.py`（T1–T6 + E2E）验证。

## 第三章：实现步骤

- [x] `cui/producer.py` `_ingest`：新增「路径晚到则重捕获」逻辑（含 `path_missing` 清理）。
- [x] `cui/producer.py` `_capture_before`：新增 `write` + baseline-absent 的 before=absent 判定（含 `path not in self._path_after` 防同窗二次写误判）。
- [x] 回归：`tests/test_cui_producer.py` → **T1–T6 + E2E 全 PASS**（证据 `.../producer_regression/result_producer.json`）。
- [x] 端到端：W102 真实 TUI `/undo` → cui `applied/complete`，两文件 unlink。

## 第四章：预期效果

- **验证方式**：`python modules/模块14_崔判官系统/tests/test_cui_producer.py`（回归，PASS）；W102 E2E（`.../summary.json`：`receipt/1`、`status=applied`、`verdict=complete`、`applied=[w102_a.txt, w102_b.txt]`、`revert_requests=[]`、文件 after-undo 不存在）。
- **回滚方案**：还原 `cui/producer.py` 两处 hunk；无契约/数据格式变更。
