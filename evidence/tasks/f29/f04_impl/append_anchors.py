#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Append F-04 IMPL records to f29 four anchors (append-only, UTF-8 safe)."""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SPECS = os.path.join(ROOT, ".trae", "specs", "f29-runtime-config")

TASKS = """

### v22 执行记录（2026-11-09 · F-04 命名打通 / 索引投影落地，append-only）

> 上游：F-04 已裁 **G1=A / G2=B / G3 同构**；权威记录 = `ledger/f04_impl_brief.md`；变更档 = `.trae/documents/20261109_模块0_f04_impl.md`。
> 边界：不碰 `public/` / `current-note.md` / `DECISION_SHEET.md` / 23333；共享核 4096 / 桥 8770 未重启；不宣称闭合。

**执行面**：
- **G1=A**：`SessionService`（`updateSession` 改名 append / `registerChildSession` 父子 append+heal / `registerKernelMirrorSession` 出生 append）；`workspaceSessionIndex.appendWorkspaceSessionIndexIfChanged`（语义未变不写；append-only，无 `writeFileSync`/`truncate`）。
- **G2=B**：`sessionNaming.ts`（校验器 + 有界重试 + 仅通讯不可用/耗尽降级并登记）；`ApiService.fetchMessagesSummary` 增 `promptSuffix`；`useTopic` / `messageThunk` 接线；`.eureka/config/naming-prompt.md` 强化。
- **G3**：治理子会话 name = 任务摘要 + `（GN-004/Geass/Homura）`；`EurekaAgentService.handleSubagentStart` 治理 `task` 透传；三族 prompt/config 不改。
- **写面**：`cherry-write-surface.md` 追加 P 组（TK-1，逐文件）。

**通道 A（经 F40 唯一入口，`test_reports/f29/f04_impl/`）**：
- 静态 green 24/24 + red 24/24（`f40_static/`，wall 1.065s）。
- vitest main 27/27（`f40_vitest/vitest-main/`，wall 3.596s）；renderer 16/16（wall 3.087s）。
- 回归 main 61/61（`f40_regression/regression-main/`，wall 3.641s）。
- vitest 首跑 `BLOCKED(resource_rss_high)`；按 §4.13 重载运行器例外以 `--rss-limit-mb 1536 --approval-ref F04-IMPL-20261109-human-authorized-small-tests` 复跑 PASS。

**通道 B（live）**：**未执行**。offset45（5218/9378/23378）FREE；avail 19126.9MB；共享核 4096(owner 21340)/桥 8770(owner 7544) 未触。= `当前不可判定`。

**三值**：WP8/WP9 = `未闭合`（实现+通道 A 绿；通道 B 未执行）；FC8/FC9 = `未闭合`；CP2/CP3/CP4/CP6/f29 = `未闭合`；**不宣称 W 收口 / f29 闭合**。

**任务书台账更正（追加）**：WP8/WP9 由「未开始/待回填」→「进行中（实现完成；通道 A 绿；通道 B 当前不可判定）」；`actual agent id` = 缺失（执行叶未获 task 工具 `task_id`，不编造）。

**回退点**：逐文件反向（见变更档 §四）+ 删除 `test_reports/f29/f04_impl/**` + 本节 + spec §十四 + topology §十四 v6 + checklist §二十八 + note §二十七 + brief。
"""

CHECKLIST = """

## 二十八、F-04 命名打通 / 索引投影（2026-11-09，append-only）

> 三值口径：`已闭合`/`未闭合`/`当前不可判定`。边界：不碰 `public/`/`current-note.md`/`DECISION_SHEET.md`/23333；共享核/桥未重启；不宣称闭合。
> 权威：`ledger/f04_impl_brief.md`；变更档 `.trae/documents/20261109_模块0_f04_impl.md`。

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 未闭合原因 |
|---|---|---|---|---|
| **FC8** | WP8 | G1 投影实现（SessionService + workspaceSessionIndex）；F40：静态 24/24 g + 24/24 r；vitest main 27/27（含 e62 +3：改名/治理子行 parent+同构名/镜像出生）；回归 61/61 | **未闭合** | 通道 B（真实主/子/深嵌套命名 + 索引对账）未执行 = `当前不可判定` |
| **FC9** | WP9 | `sessionNaming.ts`（4–40/48、泛名、时间戳、emoji）；重试/降级登记；`.eureka/config/naming-prompt.md` 强化；renderer 16/16（含 RED 2）；静态 red 24/24 | **未闭合** | 通道 B（真实会话命名 + 坏命名红先证 live）未执行 |

**F40 实测**：`f40_static_summary.json` counts {PASS:2} wall 1.065s；`f40_vitest_summary.json` {PASS:2} wall 6.698s；`f40_regression_summary.json` {PASS:1} wall 3.641s。每 case 10 件证据齐；`no_window=true`；avail ≥19GB。

**实机预检（只读）**：offset45 三口 FREE；共享核 4096 owner 21340 / 桥 8770 owner 7544 / 23333 FREE；ts 2026-11-09T02:12:25+08:00。未起 dev、无 live。

**检查点影响**：CP2/CP3/CP4/CP6/f29 = `未闭合`；**不得宣称 FC8/FC9、WP8/WP9、f29 闭合**。

**回退点**：删除本节 + `tasks v22` + `note §二十七` + `spec §十四` + `topology §十四 v6` + `ledger/f04_impl_brief.md` + `test_reports/f29/f04_impl/**` + 变更档；既有证据不动。
"""

NOTE = """

## 二十七、F-04 命名打通 / 索引投影落地（2026-11-09 · 三段交接）

> 性质：实现叶（非纯只读）。边界：不碰 `public/`/`current-note.md`/`DECISION_SHEET.md`/23333；共享核 4096 / 桥 8770 未重启；不宣称闭合。
> 四锚已读：spec/topology/tasks/checklist 原文（2026-11-09）。权威记录：`ledger/f04_impl_brief.md`；变更档 `.trae/documents/20261109_模块0_f04_impl.md`。

### 27.1 工程过程
读四锚 + 复用分析 + WP8 设计 + F-04 裁决 → 读 cherry 命名链/索引 + opencode title/task + 治理三族 config → 实现 G1 投影 / G2 校验器与接线 / G3 同构命名 → 补测试 → F40 静态 green/red + vitest + 回归 → 记录写面 → 变更档 + 四锚 append。

### 27.2 交接状态（三值）
| 项 | 三值 | 依据 |
|---|---|---|
| G1 索引投影 | `未闭合` | 实现 + 通道 A 绿；live 未跑 |
| G2 命名纪律 | `未闭合` | 实现 + 通道 A 绿；live 未跑 |
| G3 治理同构 | `未闭合` | 实现 + 通道 A 绿；live 未跑 |
| 通道 A | PASS | 静态 24/24+24/24；vitest 27+16；回归 61 |
| 通道 B | `当前不可判定` | 未执行（offset45 free / avail 19.1GB；未起 dev） |
| WP8/WP9/FC8/FC9 | `未闭合` | 本波不改变 |
| CP2/CP3/CP4/CP6/f29 | `未闭合` | 不越级宣称 |

### 27.3 最终结果 / 接续入口
- 产出：代码改动（见变更档 related_files）；`test_reports/f29/f04_impl/**`（F40 证据）；`cherry-write-surface.md` P 组；本 note；`tasks v22`；`checklist §二十八`；`spec §十四`；`topology §十四 v6`；`ledger/f04_impl_brief.md`。
- 接续：资源窗口内按 `f29_wp0_wp8_brief §6.2` 在 offset45 跑主/子/深嵌套命名 + 索引对账 + 失败降级 live，再交 GN-004。
- task_id：执行叶未获自身 `task_id`，按缺失登记，不编造；由拉起方回填。
- 回退：见变更档 §四 / checklist §二十八。
- **不宣称** WP8/WP9/FC8/FC9、CP2/CP3/CP4/CP6、f29/C11 任一闭合。
"""

SPEC = """

---

## 十四、v8 变更记录（2026-11-09 · F-04 命名打通 / 索引投影，append-only）

> 上游：F-04 已裁 **G1=A / G2=B / G3 同构**。权威记录 = `ledger/f04_impl_brief.md`；变更档 = `.trae/documents/20261109_模块0_f04_impl.md`。

- **G1=A**：`SessionService` 补齐 `sessions.index.jsonl` append-only 投影（改名 / 子会话父子 / 核镜像出生；幂等去重；不整表重建）；`workspaceSessionIndex.appendWorkspaceSessionIndexIfChanged`。
- **G2=B**：`renderer/src/services/sessionNaming.ts` 校验器 + 有界重试 + 仅通讯不可用/耗尽降级并登记；`ApiService.fetchMessagesSummary` 增 `promptSuffix`；`useTopic`/`messageThunk` 接线；`.eureka/config/naming-prompt.md` 强化。
- **G3**：治理子会话 name = 任务摘要 + `（族）`；`EurekaAgentService.handleSubagentStart` 治理 `task` 透传；三族 prompt/config 不改。
- **写面**：`cherry-write-surface.md` 追加 P 组（TK-1，逐文件）。
- **证据**：`test_reports/f29/f04_impl/**`（F40：静态 24/24 g + 24/24 r；vitest 27/27 + 16/16；回归 61/61）。
- **三值**：FC8/FC9 = `未闭合`；WP8/WP9 = `未闭合`（通道 B live 未跑 = `当前不可判定`）；CP2/CP3/CP4/CP6/f29 = `未闭合`。**不宣称闭合。**
- **影响面**：本新增节；不改 FC0–FC10 定义、工作包边界、波次结构、[V] 状态。
- **回退点**：删除本节 + 本批代码/证据（见变更档 §四）。
"""

TOPO = """

- **v6（2026-11-09）· F-04 命名打通 / 索引投影落地（append-only）**：G1=A 在 WP8 写面补齐 `SessionService` 索引投影（新增主进程写面 = cherry-write-surface P 组）；G2=B 新增 `sessionNaming.ts`（WP9 校验器）；G3 治理命名同构（`registerChildSession` + `handleSubagentStart`）。**不改** WP 划分 / 分支 / 独立集宽度 / 冲突边；权威 = `ledger/f04_impl_brief.md`。
"""


def append(name, text):
    path = os.path.join(SPECS, name)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(text)
    print("appended", name)


if __name__ == "__main__":
    append("tasks.md", TASKS)
    append("checklist.md", CHECKLIST)
    append("note.md", NOTE)
    append("spec.md", SPEC)
    append("topology.md", TOPO)
    print("done")
