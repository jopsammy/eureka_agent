# URSL P2b · 独立复核叶 v1（**复审轮 5 最终**：F10 修复后确认）

> 复核对象：URSL P2b-1..4（redo / compact / fork / branch / terminal / revert 双腿）。
> 复核性质：独立只读复核，**不等同 GN-004**，**不宣称 URSL / P2b 整体闭合**。
> 证据目录：`test_reports/ursl/p2b_20261105/leaf_v1_semantics/`。
> 环境：Python 3.13.5，Windows PowerShell 5.1，cwd = `D:\eureka_agent`。

## 1. 本轮基线（实际执行）

| 命令 | 结果 |
|---|---|
| `python -m pytest modules/模块3_控制面闸门/test_undo_semantics_p2b.py -q` | **24 passed** |
| `python -m pytest modules/模块3_控制面闸门/test_undo_semantics_compiler.py modules/模块3_控制面闸门/test_undo_semantics_receipt.py -q` | **80 passed, 4 skipped** |
| `python -m pytest modules/模块3_控制面闸门 -q` | **561 passed, 16 skipped**（与预期一致） |
| `--collect-only -q` | p2b = 24，compiler = 43，receipt = 41（均 >0） |
| `python -u .../attack_semantics.py` | **41 cases：41 ok / 0 failed** |
| `python -u .../red_first.py` | **17/17 RED = AssertionError；17/17 GREEN** |
| `python -u .../self_check.py` | `pass=true` |

## 2. 最终逐项四值

| 复核项 | 四值 | 结论 |
|---|---|---|
| **1. redo** | **PASS** | receipt_id→redo_ref、默认 branch、重复键收敛、缺失 receipt/`redo_ref=null` Blocked；非 action → `IntentError`。 |
| **2. compact** | **PASS（F8 ACCEPT-RISK）** | 有前后像时三字段齐全；无前像时 `original_ref_available=false` 且不伪造 ref；OBS/COST 不降级。 |
| **3. fork / branch** | **PASS** | `abandon`、无 `delete`、`mode=branch`、artifact 不产生 session_ops。 |
| **4. terminal** | **PASS** | tombstone+irreversible → reversible + restore + EXT + complete；无 tombstone → undecidable；applied 缺失 → partial。 |
| **5. revert 双腿** | **PASS** | 单侧/重复跨腿（含 artifact-only）均 residual + partial；单腿失败不伪报。 |
| **6. 反向攻击** | **PASS** | F9/F10 均修；空 R ghost、普通 plan ghost、依赖多余 applied 均降级为 partial；畸形 legs 全被 DTO/transport 拒绝。 |

## 3. F10 状态：FIXED

- **实现**：`receipt.py:172-193` 新增 `_unexpected_applied_residuals`；`receipt.py:408-417` 将其与 missing / misplaced residual 合并。任何 `applied - (R ∪ D(R))` 对象登记为 `IN_SCOPE_UNRESOLVED`，`verdict` 降级。
- **复现 1（空 R + ghost）**：`attack_empty_plan_ghost_applied` → `verdict=partial`、residual `ghost`；空 plan 本身仍被 DTO/transport 合法接受（`empty_plan_legal=true`）。
- **复现 2（普通 plan + ghost）**：`attack_plan_extra_applied` → `verdict=partial`、residual `ghost`。
- **复现 3（依赖多余项）**：`attack_plan_extra_dependency_applied` → `verdict=partial`、residual `dep_ghost`（required=`proj,idx`）。
- **合法对照**：空 R plan 无 applied → `verdict=complete`；正常 revert plan 精确 applied → `verdict=complete`。
- **夹具纠正**：`test_undo_semantics_receipt.py::_plan()` 给 `file` change 补 `action_id="act1"`，使 `file` 进入 R；原先「不在 R 的 file 报 applied」与新不变量冲突，属夹具纠正，不是掩盖产品缺陷。证据：`test_undo_semantics_receipt.py:43-56`；全量 561 passed。

## 4. 历史 finding 状态（汇总）

| Finding | 状态 | 依据 |
|---|---|---|
| F1 无 tombstone + irreversible 假 complete | **FIXED** | `compiler.py:825-835`；攻击 `terminal_no_tombstone_irreversible` 通过。 |
| F2 compact 摘要 superseded 无声明 | **FIXED** | `compiler.py:682-690`；三字段声明；攻击 `compact_reexpand` / `compact_superseded_declared` 通过。 |
| F3 跨腿 applied 假 complete | **FIXED** | `receipt.py:196-260`；单侧/重复跨腿均 partial。 |
| F4 redo 非 action scope | **FIXED** | `compiler.py:235-237`；`IntentError`。 |
| F5 DTO `copy_with(verdict=complete)` | **ACCEPT-RISK（P3）** | DTO 为数据载体；生产 verdict 仅由 `apply_plan_result`/`confirm_receipt` 计算；contract schema 拒绝伪造 complete。 |
| F6 tombstone+irreversible 跳过 restore | **FIXED** | `compiler.py:825-835`；三删除能力 restore + EXT + complete。 |
| F7 跨腿重复 applied 仍 complete | **FIXED** | `receipt.py:196-260`；重复/artifact-only 均 partial。 |
| F8 compact 无 original_ref | **ACCEPT-RISK（P3，接受）** | `original_ref_available=false` 诚实声明；spec 未要求 `before_image` 必填；执行器须按 ref+journal 解析，journal 缺失时 fail-closed。 |
| F9 畸形 legs 空/缺 D(R)/相交/多余 | **FIXED** | `dto.py:320-332`、`transport.py:148-162`；DTO + transport 全拒。 |
| F10 applied 超出 R∪D(R) 仍 complete | **FIXED** | `receipt.py:172-193`、`408-417`；空 R ghost、普通 ghost、依赖多余项均 partial。 |

## 5. 是否仍有假 complete

**在当前 P2b 复核范围内：未发现新的假 complete。**

说明：
- F10 修复后，`applied` 必须 ⊆ R∪D(R)；空 R plan 出现任何 applied 均降级，不再 ghost complete。
- F8 的 compact `complete` 是**已接受的 ACCEPT-RISK**，不是新假 complete：声明 `original_ref_available=false`，不伪造原文哈希；执行器按对象 ref + journal 解析，journal 缺原文时须 fail-closed。
- F5 的 DTO 伪造属数据载体层风险；contract schema 已拒绝伪造 complete（实测 3 errors），生产路径不接收外部 verdict。

## 6. 最终钻探汇总

| 钻探 | 结果 |
|---|---|
| 空 R plan 无 applied | `complete`（合法，预期） |
| 正常 plan 精确 applied | `complete`（合法，预期） |
| applied 含依赖多余项 | `partial`，residual `dep_ghost`（F10 已修） |
| 空 R plan + ghost applied | `partial`，residual `ghost`（F10 已修） |
| 畸形 legs：空 / 缺 D(R) / 相交 / 多余 | DTO `ValueError` + transport `TransportError`（F9 已修） |
| tombstone+irreversible+applied 缺失 | `partial`，residual `msg_1` |
| 跨腿重复仅 artifact 声明 | `partial`，residual `file_only` |
| compact 有 summary 无 original | `complete`，`original_ref_available=false`（F8 ACCEPT-RISK） |

## 7. 证据文件（本轮已更新）

| 文件 | 内容 |
|---|---|
| `attack_semantics.py` / `attack_stdout.txt` | 41 个独立攻击/语义用例；41/41 通过 |
| `red_first.py` / `red_first.json` | 17 项 RED+GREEN；17/17 + 17/17 |
| `self_check.py` / `self_check.json` | 收集数 24/43/41；p2b 24 passed；compiler+receipt 80+4；模块3 561+16；attack 41 cases；红绿复核；脚本哈希 |
| `probe_round2.py` | F6/F7/F8 与钻探最小复现 |
| `commands.txt` | 本轮实际命令与基线结果 |

## 8. 复算命令

```powershell
cd D:\eureka_agent
python -m pytest modules/模块3_控制面闸门/test_undo_semantics_p2b.py -q
python -m pytest modules/模块3_控制面闸门/test_undo_semantics_compiler.py modules/模块3_控制面闸门/test_undo_semantics_receipt.py -q
python -m pytest modules/模块3_控制面闸门 -q
python -u test_reports\ursl\p2b_20261105\leaf_v1_semantics\attack_semantics.py
python -u test_reports\ursl\p2b_20261105\leaf_v1_semantics\red_first.py
python -u test_reports\ursl\p2b_20261105\leaf_v1_semantics\self_check.py
```

## 9. 边界声明

- 未修改任何生产代码、测试、锚点或 `public/`；唯一写入目录 = `test_reports/ursl/p2b_20261105/leaf_v1_semantics/**`。
- 未启动 dev、未触碰共享核/桥、未执行 git、未写 `current-note.md`。
- 未自报 `task_id`；本复核不构成整体闭合，最终闭合仍以 GN-004 / 人类裁决为准。
