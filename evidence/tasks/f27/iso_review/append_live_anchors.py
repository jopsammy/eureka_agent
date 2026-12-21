from pathlib import Path

ROOT = Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree')
tasks = ROOT / 'tasks.md'
checklist = ROOT / 'checklist.md'

tasks_add = """

---

## 2026-10-21 真实 UI 通道 B 验证（补充）

- **通过**：提示词注入真实 eureka + 2 general 子代理；集群树 3 nodes / 2 labels；等轴测 358×344 实机；running/completed 呈现正确；触发 active；截图 `test_reports/f27/iso_review/screenshots/live_tree_panel.png`。
- **未通过（真实缺陷）**：终止 running 子后 notice「被终止」，但状态桶 = completed；核侧父 task part cancelReason=interrupted、子 MessageAbortedError。
- 根因：桥 `_consume_status` 在 idle 时先结算 succeeded，未吸收父 task cancelReason；finish status=completed；f27 读 succeeded。
- 裁决呈报：`.trae/documents/20261021_模块0_f27真实动作状态投影缺陷.md`（A 桥修复 / A+C / B 本地覆盖 / D 暂接受）。
- 状态：**f27 未闭合**；等轴测视觉与真实委派呈现通过，F3/F4 真实动作状态未通过。
"""

check_add = """

---

## 2026-10-21 真实通道 B 结果（CP2/CP3 补充）

| 项 | 结果 | 证据 |
|---|---|---|
| 真实 eureka + 2 子代理 | 通过 | `test_reports/f27/live_iso/REPORT.md` |
| 等轴测 380px 实机 | 通过（358×344） | `iso_review/screenshots/live_tree_panel.png` |
| 触发 active | 通过 | DOM `data-cluster-tree-trigger=active` |
| F3 动作入口/确认条 | 通过 | DOM `data-cluster-action` + confirm |
| F3 终止后状态桶 | **未通过**：notice=被终止，bucket=completed | 缺陷裁决档 |
| CP3 双通道 | **未闭合**（通道 B 动作状态红） | 待裁决 A/A+C |
"""

for path, text, marker in [
    (tasks, tasks_add, '真实 UI 通道 B 验证'),
    (checklist, check_add, '真实通道 B 结果'),
]:
    current = path.read_text(encoding='utf-8')
    if marker not in current:
        path.write_text(current.rstrip() + text, encoding='utf-8')
        print('appended', path)
    else:
        print('skip', path)
