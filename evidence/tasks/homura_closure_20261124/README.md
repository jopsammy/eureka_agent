# F701 / F701-a · program-level 闭合落账（Homura · 2026-11-24）

> **执行人**：Homura（状态管理者 / 唯一锚点正式化者）
> **人类指令**：2026-11-24「F701 与 F701-a 闭合」（program-level）
> **召回**：`G0-zero-mask-meta-discipline-ritual`（lelouch，显式点名）· `popper-sword` / `popper-sword-coding`（只读核对 R18 证据，未重跑）· `G2-homura-agentsmd-forge`（载体纪律）· TSL/M4 = 单线不适用
> **性质**：program-level 收口。**不是技术全绿**；技术残余按人类指令转为 **accepted residual**（接受 ≠ 已修复）。

## 一、写面（仅此两目录 + 本证据目录）

| 文件 | 动作 |
|---|---|
| `.eureka/.anchors/specs/F701_eureka-prokaryon/note.md` | 追加 §十八 + 机械头 gen17→18 |
| `.eureka/.anchors/specs/F701_eureka-prokaryon/tasks.md` | 追加 §三十三 + 机械头 gen17→18 |
| `.eureka/.anchors/specs/F701_eureka-prokaryon/FIXED.json` | gen17→18 + `status` + `program_closure` |
| `.eureka/.anchors/specs/F701-a/note.md` | §十二 v2.0 一行 + 追加 §十七 |
| `.eureka/.anchors/specs/F701-a/tasks.md` | §十 v2.0 一行 + 追加 §十五 |
| `.eureka/.anchors/specs/F701-a/FIXED.json` | gen8→9 + `status` + `gen9_sync` |

**未写**：`current-note.md`（主线程 G2 专属）、`public/**`、`modules/**`（产品代码）、`spec.md` / `topology.md` / `checklist.md` 正文、四个子支线文件、schema / rules / AGENTS.md。

## 二、校验结果

| 项 | 值 |
|---|---|
| 工具 | `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py` |
| 目标 | F701 五份固定文档 + F701-a `note.md` / `tasks.md`（7 文件） |
| verdict | **PASS** |
| **block** | **0** |
| warn | **2**（`AH-MISSING` ×2 = F701-a 两份 legacy carrier，与 gen2–gen8 同口径，非 block） |
| carrier | header 5 / none 2 |
| 输出 | `anchor_validate.json` |

`L-06` 提示（`supersedes` 目标未在验证集内 → 不判）在 F701 五份文档中**闭合前即存在**，属既有口径，非本轮引入。

## 三、append-only 证明

`before/` 为改前原字节快照；比对结果（去掉 `anchor-header` 块后逐行）：

- F701 `note.md`：**纯追加** +3708 字符（§十八），旧正文完整保留（含 §十七「F701 仍为 `未闭合`」原句）。
- F701 `tasks.md`：**纯追加** +1698 字符（§三十三），旧正文完整保留（含「未闭合：P1 容量/就绪边界…」原句）。
- F701-a `note.md`：旧行**全部保留**（`old_fully_consumed = true`）；新增 = §十二 `v2.0` 变更行 + §十七 追节。
- F701-a `tasks.md`：同上；新增 = §十 `v2.0` 变更行 + §十五 追节。

## 四、哈希

`gen18_sha256.txt`（F701）/ `gen9_sha256.txt`（F701-a）/ `before_sha256.json` / `after_sha256.json`；`integrity.json` = manifest ↔ 磁盘自校验（`ok: true`）。

| 文件 | sha256 |
|---|---|
| F701 note.md | `sha256:c715360de8badd4ca131cc99917dba69ac3bb89b2ac32a238babc7f9815c4340` |
| F701 tasks.md | `sha256:348f2cc5a9a8dd4c4fd4364d85fae47178ea6bdbc09a327beb0693cb413b6c8a` |
| F701 FIXED.json | `sha256:f2a67af398cbbbbbf599c02377f7aa6d3d02624284580939ae478b0a3cd8d823` |
| F701-a note.md | `sha256:33a584d9921d9bc678ab968f8e271b1a376b369059a51a5e24c34ef54cd9fe30` |
| F701-a tasks.md | `sha256:9b4046fc3827645eb83efb00a1cb0829d9d35f40ef075368150fedb37012b0da` |
| F701-a FIXED.json | `sha256:21d64ef08fa1b085ef9251370d6ccaebf40e9ecaedc72934b656bc68a570439d` |

## 五、accepted residual（未修复 / 未验证，不得写成技术全绿）

**F701**（note §18.3 R1–R8）：P1 容量/就绪边界 · D-T2 其它探针写面 · s0601 契约文本同步 · renderer/Cherry 挂载 · M3/M4 未重跑（T-READ-6、gosec）· baseline 崩塌 / W1 N=100 tf 4 · spec/topology/checklist 机械头仍 gen17/`未闭合` · child p95 尾部。

**F701-a**（note §17.3 A1–A8）：W1（已启动/部分执行）· TX · BP · IS · R14 尾巴 · closeout ledger（total 52 / blocking 25 / `STILL_NOT_ELIGIBLE` 原值保留）· child p95 尾部 · P6 暂缓。

> ledger 原文含「`F701-a cannot be closed`」——本轮为**人类 program-level 指令**对程序线的收口，**不推翻**该技术判据；原值原样保留，不改写为已清零。

## 六、关键引用（R18）

- `test_reports/r18/R18_FINAL_REPORT.md`：root-stop 993.5/1144.8 → **811.4/976.0**（n=21；p50 CI **[−286.6, −98.2]**，上界<0）；child-stop p50 **209.8** 稳定、**p95 2049.1 如实（FAIL(p95)）**。
- `test_reports/r18/R18_MEASUREMENT_STATUS.md`：修复 = `interrupt()` async join；`test_cancel` + `test_terminal_route` + `test_run_revival` = **20 passed**。
- **无效对照**：`O-R-13n-808.2`（13 节点 / `waiting_children` 早 flip）**不得**引用为 R18 root 对照（`test_reports/r17plus/R17PLUS_REPORT.md`）。

## 七、回滚

```powershell
# 还原 6 个文件到 gen17 / gen8 原字节，并把两个 FIXED.json 回退一代
Copy-Item .\test_reports\homura_closure_20261124\before\F701_eureka-prokaryon__note.md  .\.eureka\.anchors\specs\F701_eureka-prokaryon\note.md -Force
Copy-Item .\test_reports\homura_closure_20261124\before\F701_eureka-prokaryon__tasks.md .\.eureka\.anchors\specs\F701_eureka-prokaryon\tasks.md -Force
Copy-Item .\test_reports\homura_closure_20261124\before\F701_eureka-prokaryon__FIXED.json .\.eureka\.anchors\specs\F701_eureka-prokaryon\FIXED.json -Force
Copy-Item .\test_reports\homura_closure_20261124\before\F701-a__note.md  .\.eureka\.anchors\specs\F701-a\note.md -Force
Copy-Item .\test_reports\homura_closure_20261124\before\F701-a__tasks.md .\.eureka\.anchors\specs\F701-a\tasks.md -Force
Copy-Item .\test_reports\homura_closure_20261124\before\F701-a__FIXED.json .\.eureka\.anchors\specs\F701-a\FIXED.json -Force
```

## 八、留痕边界

- 本轮**未执行任何样本**、**未改产品代码**、**未写 `current-note.md`**、**未宣称产品/端到端/全局闭合**。
- 单写面（仅锚点目录 + 本证据目录）、无组级共享产物：锚点写权为 Homura 专属 ⇒ 不 spawn 写锚点子代理（委派会把写权交给非授权执行者，净收益为负）。
