# f38-b · W10-Dp · A 修复后 verify 的 6 类注入复验（私实例 24816/24817）

> **执行叶**：f38-b W10-Dp（叶；G0 点名锚定 #1「上级指定角色=叶」；M4 叶不建代表/不裁定；TSL 叶内执行/各锚其锚）。
> **性质**：**W10-A 修复后的复验**（判定口径 = **真实修复后产品 verify** `cui.core.runtime.verify`，非 W9-C 的 bench `size>0` 规则）。
> **run 根**：`test_reports/f38/f38b_w10_faults_reverify_20261125T071600Z/`（run-scoped 唯一目录）。
> **闸门**：`mdlt_runner --recipe f38b_fault_inject --mdlt-gate hard --manifest …/f38b_fault_inject.md`（字面首选路径；`--script-arg=` 等号形态）。
> **硬红线**：产品默认 off/S0 不变；未改 J/阈值/契约/cui 源码（cui 只读）；四值不压扁；只清自身 PID；未碰共享/Cherry/23333。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不裁定）｜TSL#detect + I-7 各锚其锚（仅写 W10-Dp 写面）｜lelouch#role=叶（读 leaf.md，自建结论交 group lead 独立复核）。
- **建私栈/preflight**：M4=叶执行｜TSL#I-7 只动私 PID/数据｜lelouch#code-level deadline+资源门。
- **6 类注入复验**：M4=叶证据外置｜TSL#I-7｜lelouch#真实 verify 判定、只动私面。
- **收尾**：M4=叶交付本报告+manifest｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包交 group lead。

## 一句话结论

**silent_corruption 现已 fail-closed（检出）**：同尺寸内容腐化（size 不变、字节变）在**真实修复后 verify** 下 `verified=False / verify.ok=False`（`hash_mismatch` 命中），`verified_flag=False`；对照 W9-C 旧 `size>0` 规则 `size_only_would_detect=False`（旧会漏）。**6/6 类全 PASS（各 5/5，共 30 次）**：`crash`(进程真死)/`write_interrupt`(半写→verify检出)/`storage_window`(持久 blob 同尺寸→verify检出,missing_content)/`silent_corruption`(工作区同尺寸→verify检出,hash_mismatch)/`event_loss`(CUI journal 删帧→seq 跳)/`total_loss`(目录损失,fail-closed 单列)。**fs 后端已无 fail-open 残留**（仅 `sqlite/memory` 未纳入内容哈希=已知边界，非 fs 真实路径）。私面隔离通过、清理精确。

---

## §1 复验判定口径（关键：用真实修复后 verify，不用 bench size>0）

| 项 | 内容 |
|---|---|
| 判定器 | **真实产品** `cui.core.runtime.WorkspaceRuntime.verify`（经 `create_runtime(backend="fs")`，即 producer 发布时 `verified=bool(runtime.verify(paths)["ok"])` 的同一路径） |
| 修复点（被测） | `cui/core/runtime.py::_content_reachable` fs 分支 → `FsCas.get`（校验 `sha256(stored)==oid`）；`sha256(runtime.py)=…` 见 `run_manifest.code_sha.under_test` |
| 与 W9-C 对比 | W9-C 用 bench 规则 `exists && size>0`（对同尺寸腐化**不检出**=silent_undetected）；本波用真实 verify，**同尺寸腐化被检出**（fail-closed） |
| 判定 | 每类 `verify_detected` 直接取真实 `runtime.verify(...).ok is False`；`verified_flag = ok` |

## §2 6 类 × 次数 × 器械证据（含 verify 检出与否）× 四值

| # | 类 | 次数(成功/尝试) | 器械证据（样例 t1；5 trial 同型） | verify 检出 | 四值 |
|---|---|---|---|---|---|
| 1 | `crash` | **5/5** | 私桥子进程真死：child PID+死亡墙钟+alive_after=false+24817 FREE+relaunch PASS | N/A(进程级) | **PASS** |
| 2 | `write_interrupt` | **5/5** | 中断写→半写 at rest：partial 256B < full 1300B（ratio 0.197），`verify.ok=False` | **检出** | **PASS** |
| 3 | `storage_window` | **5/5** | 持久 CAS blob 同尺寸篡改（blob 1308→1308、`sha256(blob)≠oid`、workspace 正确）→ `verify.ok=False, missing_content=["w1.txt"]` | **检出（W10-A 洞已闭）** | **PASS** |
| 4 | `silent_corruption` | **5/5** | 工作区文件同尺寸篡改（1300→1300、sha 变）→ **`size_only_would_detect=False`**（旧规则漏）、**`real_verify_detected=True`**、`verified_flag=False`、`hash_mismatch=["w1.txt"]` | **检出（fail-closed）** | **PASS** |
| 5 | `event_loss` | **5/5** | CUI journal 删帧：frames 9→8、dropped_seq=5 缺失、`gaps=[5]`、`chain_broken_via_prev_hash=True` | 检出(seq 跳/链断) | **PASS** |
| 6 | `total_loss` | **5/5** | 整数据目录真损失：before 53 文件→after 0、0 备份可恢复；**fail-closed 单列、in_coverage_numerator=false** | N/A(fail-closed) | **PASS (fail-closed)** |

计数：进覆盖分子 = `crash/write_interrupt/storage_window/silent_corruption/event_loss` 各 5 = 25 次；`total_loss` 5 次单列不计入。合计 30 次真注入，全 PASS，0 FAIL、0 BLOCKED。三 verify 类 `fail_closed_summary=all_verified_detected`。

> **关键复验结论**：`silent_corruption` 的 `size_only_would_detect=False` + `real_verify_detected=True` 两值同现，**直接证明**：旧 `size>0` 会漏、修复后真实 verify 必检出——即 W9-C 的 `silent_undetected` 已被 W10-A 修复为 **fail-closed**。

## §3 隔离 + 清理证据

| 哨兵 | pre | post | 同 |
|---|---|---|---|
| Cherry `:23333` owner pid | `[10524]` | `[10524]` | ✅ |
| W7-B 证据目录 | 180 / 4192812 | 180 / 4192812 | ✅ |
| W9-B 输入（内容 file_count/bytes） | 636 / 8597975 | 636 / 8597975 | ✅（本波未开其 DB，`mtime_drift=[]`） |
| `current-note.md` sha | `f08f35c8…` | 同 | ✅ |
| `public/schema` | 63 / 688643 | 63 / 688643 | ✅ |

- 隔离总判 **isolation_ok_shared_unchanged=true**（`evidence/selfcheck.json`）。
- 清理：killed=`[3084,3848,7100,8576,12320,16596(kernel),19844,23408,25864,26944,27408]`；**24816/24817 FREE**；**Cherry 23333 pid 10524 仍 LISTEN 未动**；无残留 procs（私有数据均在 run 目录）。

## §4 闸门证据（mdlt_runner hard）

| 项 | 实测 |
|---|---|
| 路径 | `mdlt_runner.py --recipe f38b_fault_inject --manifest …/f38b_fault_inject.md --mdlt-gate hard`（字面首选；`--script-arg=` 等号形态） |
| recipe | `f38b_fault_inject` v0.1.0（已注册 `recipes.yaml`） |
| 每类 summary | 六类 `adapter/<cls>/summary.json` 均 `mdlt_gate=hard, manifest_ok=true, recipe_id=f38b_fault_inject, exit_code=0` |
| manifest P0–P3 件 | `evidence/{preflight,injection_report,cleanup_report,selfcheck}.json` |

## §5 方法与诚实边界

1. **判定用真实修复后 verify**：verify 类（write_interrupt/storage_window/silent_corruption）经 `create_runtime(backend="fs")`（producer 发布时 `verified` 的同一产品路径）判 `verify.ok`；非自造 size 规则。
2. **单窗**：按任务「单窗即可」，每 trial 建独立真实 fs 运行时+checkpoint，不追多窗。
3. **crash** 为进程级（私 bridge 子进程真死），非 verify 判定；`verify_detected=N/A(进程级)`。
4. **event_loss** 用 CUI **journal 帧**（`[len][payload][crc32c]`，`scan_frames`）：删一中间帧→seq 缺失+`prev_hash` 链断；非 prokaryon truth DB（本波单窗，未驱动 LLM 会话）。
5. **total_loss** 单列 fail-closed、不进覆盖分子。
6. **已知边界**：`sqlite/memory` 后端未纳入内容哈希强化（W10-A 范围外），本复验针对 **fs 真实路径**；未主张 sqlite/memory fail-closed。
7. **不主张**：非 G3/策略/九成/causal；仅复验 verify fail-open↔closed。

## §6 残差（交 group lead）

1. **独立复核**：6 类 inject_report 由本叶自建脚本产出，需 group lead/GN-004 独立复跑（自审不算独立验证）。
2. **sqlite/memory 边界**：未纳入内容哈希强化；如需统一另开 episode。
3. **crash/event_loss 的 verify 语义**：crash 进程级、event_loss seq 跳/链断，非 blob 内容哈希判定；已在表内如实标注。
4. **失败模式总账**：本波提供修复后注入证据；接入 G3 失败模式四维判定属 group lead 整合。

## §7 证据索引

- Run 根：`test_reports/f38/f38b_w10_faults_reverify_20261125T071600Z/`
- manifest：`run_manifest.json`（classes 6 类；silent_corruption_fail_closed；isolation；cleanup；preflight；code_sha 含 under_test runtime.py）
- 聚合/闸门件：`evidence/{injection_report,preflight,cleanup_report,selfcheck}.json`
- 逐类：`evidence/{crash,write_interrupt,storage_window,silent_corruption,event_loss,total_loss}/inject_report.json`
- 适配器（hard gate）：`adapter/{cls}/summary.json`
- 栈/清理/快照：`logs/w9c_kernel_report.json`、`logs/bridge_launch_report_main.json`、`cleanup`、`snapshots/*`
- 驱动：`driver/{w10dp_inject.py,w10dp_finalize.py,w9c_launch_kernel.py,w9c_launch_bridge.py,w9c_preflight.py,w9c_teardown.py,w9c_selfcheck.py,w9c_snapshot.py}`

---
**W10-Dp 复验（真实修复后 verify 判定）｜silent_corruption 现 fail-closed（size_only漏 / real_verify检出）｜6 类 ×5 = 30 次全 PASS｜storage_window 持久 blob 洞已闭(missing_content)｜event_loss seq跳/链断｜total_loss 单列 fail-closed｜私面隔离通过、清理精确（Cherry 23333 未动）｜mdlt hard manifest_ok=true｜非 G3/策略/九成/causal**
