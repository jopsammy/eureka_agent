# T10-A 零残留 / sentinel / ⚑M2 调用痕迹 —— 机械核对记录

> 时间：2026-10-07（opencode 侧）｜执行者会话：`ses_eeafad210ffengRrVv7C16O1L5`（title=F22-T10A 冒烟轮压力测试）

## ⚑M2 显式调用痕迹（DB 机械核验）

| 调用 | part rowid | status |
|---|---|---|
| `skill` name=`popper-sword` | 82140 | completed |
| `skill` name=`popper-sword-agent` | 82147 | completed |

核验命令（只读）：查 `~/.local/share/opencode/opencode.db` 的 `part` 表（session_id=`ses_eeafad210ffengRrVv7C16O1L5`，`tool='skill'`）。

## sandbox 零残留 / 既有内容零改动核对

- 快照工具：`_tools/snapshot.py`（递归文件清单 + size + mtime + sentinel SHA256）。
- 基线：`baseline/sandbox_snapshot_before.json`（14,377 files / 175 dirs，构造前）。
- 收尾：`baseline/sandbox_snapshot_after.json`（14,421 files / 203 dirs）。
- 比对（`_tools/compare_snapshots.py`）：

```
before_files=14377 after_files=14421
changed=0 deleted=0 added=44
sentinel_diff=0
RESULT: PRE-EXISTING ZERO-CHANGE = OK
added under cross_branch = 44
leftover files under cross_branch\_runs = 0
```

- `changed=0 / deleted=0`：既有 sandbox 内容（含 `f7_*` / `b6_*` / `f13_*` / `sandbox/public/**` / README）**清单+大小+mtime 零变化**。
- `added=44`：全部为本轮 F22 预置骨架（`cross_branch/` 28 目录 + 44 文件；明细见快照 JSON）。
- `sentinel_diff=0`：SKILL.md / skill-canvas / references 01~05 / F22 spec·tasks·checklist·note / AGENTS.md / current-note.md **SHA256 零变化**（被测组件与核心锚点未被触碰）。
- 运行态清理：`sandbox/cross_branch/_runs/round-smoke/` 已删（`leftover=0`）；证据完整复制到本目录（202 files / 4.42 MB，复制在清理之前完成）。
