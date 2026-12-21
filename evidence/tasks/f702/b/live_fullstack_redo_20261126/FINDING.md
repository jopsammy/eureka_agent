# F702 面-C 全栈真注入 live 重做（正确 oracle）· 收口 FINDING

> 断面：2026-11-26 · 角色：面-C 新中层（group lead）· 结论责任：本中层
> 使命：用**正确 oracle（事件账本）**把面-C 5 点（B2/B4/B5/B6/B7）的**全栈 prompt 注入 live** 做实。
> 根因前提（已证）：上一任判「真模型不调工具」= 观测手法错（读 `/message` parts，而 tool 事件按设计不进 parts）。正确 oracle = 真值库 `event` 表（按 `aggregate_id`=session_id）。
> 环境：prokaryon 真核 `127.0.0.1:23336`（现码 ready）、桥 8770、provider present、模型固定 `Cherry-deepseek/deepseek-v4-flash`（§4.13）。

## 〇、总结论

| 点 | verdict | 一句话决定性证据（事件账本） |
|---|---|---|
| **B2** | **PASS** | bash `tool.call`×3 + `tool.result.stdout` 命中唯一 marker×2（seq5/seq14）；0 permission 事件；terminal=completed |
| **B4** | **PASS** | 父 `interrupted` + 子 `interrupted` + orphans=0（interrupt 于父 bash 在途 111ms 注入，父 terminal 后 60ms 子被中断） |
| **B5** | **PASS** | 嵌套 parentID 链 depth=2（父→子→孙）；无 `task_depth_exceeded`；契约 `maxDepth=0`（无上限）= 实际一致 |
| **B6** | **PASS** | 单 prompt 3× `tool.call`(task) + 3× `tool.result` `arm=async,status=running` 27–57ms 返回；fan-out 同时 3 子非终态；父未被同步阻塞 |
| **B7** | **PASS** | 子 `session.created` parentID(top+info)==父 且 `session_kind`(top+info)=="spawn"；child depth=1；无错配 |

**全栈可做实 = 是（YES）**。5/5 点在全栈真注入 + 正确 oracle 下取得决定性 PASS。人类担保（模型可调 bash/task 工具）成立；dev 未坏。

## 一、独立复核（group lead 直读真值库，不采信叶的自存 dump）

- 复核脚本：`test_reports/f702/b/_fs_harness/verify_all.py`（只连 `truth_eureka.db` `mode=ro`，按叶上报的 session_id 直查）。
- 结论：B2/B4/B5/B6/B7 五项复算 **PASS=true**（逐项证据见 §二）。

## 二、逐点决定性证据（truth DB `event`，原文摘录）

### B2 — bash 真执行（正确 oracle 立标杆）
- 会话 `ses_skn3kep7gldnjlnmfue6errt`；`bash tool.call`×3、`bash tool.result`×3。
- `tool.result.stdout` 命中 marker：seq5 `"B2_FS_LIVE_OK_1795686512"`、seq14 同 marker；第二发 `B2_SHELL_OPEN_*` 亦命中（开放 shell）。
- `permission` 事件=0（无审批门 deny/ask）。terminal_reason=completed。
- **对照**：上一任读 `/message` parts 得「无 tool」= 假阴性；本证据只在事件账本成立。

### B4 — interrupt 级联、孤儿=0
- 父 `ses_kr7upllgpkkipel3y3rhxcee` → terminal_reason=`interrupted`（ts ...566303）；子 `ses_7crvh7dg22q56ja3azirnfcy` → `interrupted`（ts ...566363，父终态后 60ms）。
- 时间线：父 `tool.call`task(seq4, ...564905)→子 created(...564910)→父 `tool.call`bash sleep(seq7,...566190，无 result=回合活跃)→interrupt accepted(...566301)→父 terminal(seq8,...566303)→子 terminal(seq5,...566363)。
- orphans（父名下事后仍非终态的子）= **0**。
- 机制对齐：`execution.py:1858 _terminate_locked` → `halt.set()` → `builtin_tools.py:651-665 _halt_watcher` → `_safe_interrupt(child)`。

### B5 — 嵌套深度 = 契约
- 链：父 `ses_t6yyrvmzsl42347lsc6u7yeh`(d0) → 子 `ses_pj3ge773a6kwnxrd6vmbdlb6`(d1) → 孙 `ses_cxo7xaxzrujwxkzcgnqyzo3j`(d2)。child.parentID=父、grandchild.parentID=子，**depth=2**。
- 契约 `maxDepth=0`（`public/config_template/subagent_limits.schema.json` → properties.defaults.properties.maxDepth.default=0，0=不设上限）。
- 三会话 `tool.result` 检索 `task_depth_exceeded` = 空（未 fail-loud）。孙 `bash` stdout=`"B5_NEST_OK_2_20261126T095802Z"`（真执行到最深层）。
- 注：depth=2 需父回合保持活跃（见 §四-②）；纯模型未嵌套的那次（att1）如实记 UNDECIDABLE，非代码缺陷。

### B6 — 异步 fan-out、父未阻塞
- 父 `ses_y2mcbjrabkyze3epom4nr4pl`：`tool.call`(task) seq5/6/7（6ms 内连发）；`tool.result`(task) seq8/9/10 均 `arm="async", status="running"`，返回延迟 27/43/57ms（同步臂须等 child 终态≥120s ⇒ 父 worker 未同步阻塞）。
- 3 子 `session.created`(parentID=父)：`ses_w47bklyu2bxaqpgoo7i5qxfo`/`ses_qwmzqfsiwcdpwfwexcvivdt5`/`ses_7z7ixz63uho6ad26eyo5gp4j`。
- `fanout_at_dispatch=3`（最后一 task.result 时刻 3 子均非终态）。机制对齐 `builtin_tools.py:866-874` async 臂。

### B7 — 结构化身份 + 四类入账
- 父 `ses_vcgfv7ow3erpsbqgisffpsqu` → 子 `ses_zr4k2gtrezse445svborgt2u`；父 task `tool.call` seq4 / `tool.result` seq5(ok)。
- 子 `session.created`：`parentID`(top)==父 且 `info.parentID`==父；`session_kind`(top)=="spawn" 且 `info.session_kind`=="spawn"（**落 info 顶层与 data 顶层，不在 info.metadata**——metadata 仅 parent_session_id/title）。child depth=1；子事件全归子 aggregate（错配=0）。
- 四类 enum `_SESSION_KIND_VALUES=(fork,branch,compact,spawn)`（`execution.py:226`）：本 live 证 `spawn` 由 `builtin_tools.py:832` 生产；`fork/branch/compact` 无 producer（如实登记 no_producer）。

## 三、证据目录（run-scoped，绝对路径）

| 点 | 决定性目录 | 内容 |
|---|---|---|
| B2 | `test_reports/f702/b/b2/live-fs-20261126T094832Z/` | b2_metrics.json / ledger / prompts / recompute |
| B4 | `test_reports/f702/b/b4/live-fs-20261126T100538Z/` | b4_metrics.json / 父+子 ledger / 时间线 / cleanup |
| B5 | `test_reports/f702/b/b5/live-fs-20261126T095802Z-att2/` | b5_metrics.json / d0-d2 ledger / prompts / cleanup |
| B6 | `test_reports/f702/b/b6/live-fs-20261126T100427Z/` | b6_metrics.json / decisive_timeline / 父+3子 ledger |
| B7 | `test_reports/f702/b/b7/live-fs-20261126T095619Z/` | b7_metrics.json / DECISIVE 父+子 ledger / prompts |

（各点另有尝试目录：被资源门 6144MB 拦下的 BLOCKED、模型未配合的 UNDECIDABLE 均如实保留，未覆盖/未伪绿。）

共享基线：`test_reports/f702/b/_fs_harness/drive_common.py`（冻结驱动）+ `verify_all.py`（独立复核）。

## 四、代码级缺陷/重要观察（非 FAIL，供裁决/归属）

1. **`/message` 投影不含 tool 事件**（`execution.py` 注释「tool 事件不入节点」，`MessageNode` 无 tool_calls）：对「靠 /message 复盘」的探针是结构性陷阱（本次假阴性根因）。属已知设计/opscore 口径，**建议 add-only 文档明示「工具调用只走事件流」**（面-B/人类裁决；本中层未改产品码）。
2. **任何终态都 `halt.set()`**（`execution.py:1858 _terminate_locked`，含正常 `completed`）→ `_halt_watcher` 中断在途 async child。语义后果：**async（fire-and-forget）task 子进程只在父回合活跃期内存活；父回合一旦正常结束即中断其 async 子**。这满足 B4 的「孤儿=0」，但使「派长异步任务后结束回合」不可得结果（B5 需父保活才嵌套到 d2）。**建议 owner 确认此为预期语义**（若期望 async 子可跨父回合存活，则与 B4 halt→interrupt 设计存在张力）。非本 5 点判红依据。
3. **`bash` 工具非 POSIX shell**：`sleep` 命令不存在（exit_code=1）；本次改用 `python -c "import time;time.sleep(N)"` 保活。工艺事实，非缺陷。

## 五、复算命令

```
# 独立复核全部 5 点（group lead 直读真值库）
python test_reports/f702/b/_fs_harness/verify_all.py

# 各点原始探针（可重跑，均含 dc.Watchdog 代码级墙 + 自清理）
python test_reports/f702/b/probe_b2.py
python test_reports/f702/b/probe_b4.py
python test_reports/f702/b/probe_b5.py
python test_reports/f702/b/probe_b6.py
python test_reports/f702/b/probe_b7.py
```

## 六、纪律留痕

- 不改任何产品代码；不碰 `public/`（B5 仅只读契约）；只驱动自建隔离会话；DB 只读 `mode=ro`；共享核/桥未重启。
- 四值严格区分：资源门不足 = BLOCKED；模型未配合 = UNDECIDABLE；未把文本命中或未触发写成 PASS。
- 中层外置：B7/B5/B4/B6 各派 general 叶（均强制召回 G0），证据 run-scoped；本中层以 `verify_all.py` 独立直读真值库复核，不采信叶自存 dump 作结论。
- 组级冻结基线：`drive_common.py`（正确 oracle 驱动）+ 任务可行性门（先自证 bash + task 可被真模型触发，再摊派 4 叶）。

## 七、残差

- 机制级 live（真 ExecutionService+真 builtin_tools，现码，经适配器）此前已 PASS（面-C 机制级口径），本文件为**全栈 prompt 注入 live** 的第二证据源，二者互证。
- `/message` 投影扩口与否、async 子跨父回合寿命是否为预期——属产品口径，留人类/面-B 裁决；不影响本 5 点全栈 PASS 结论。
