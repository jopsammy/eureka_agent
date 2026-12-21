# f38-b · W16-B2 · 6 类真注入对齐 v6.1 pooled holdout 31 窗（私实例 24816/24817）

> **执行叶**：f38-b W16-B2（叶；G0 点名锚定 #1「上级指定角色=叶」；M4 叶不建代表/不裁定；TSL 叶内执行/各锚其锚）。
> **性质**：6 类 must-protect 真注入，**目标 = v6.1 pooled holdout 31 窗**（非 W9-B 12 窗）；判定用 **W10-A 修复后真实产品 `runtime.verify`**。
> **run 根**：`test_reports/f38/f38b_w16_faults_aligned_20261125T102429Z/`（run-scoped 唯一目录）。
> **闸门**：`mdlt_runner --recipe f38b_fault_inject --mdlt-gate hard --manifest …/f38b_fault_inject.md`（字面首选；`--script-arg=` 等号形态；非 off）。
> **硬红线**：产品默认 off/S0；真破坏仅私实例+前后快照；四值不压扁；`total_loss` 单列 fail-closed；只清自身 PID；未碰共享/Cherry/23333；未写 cui/bench/public 等禁写面。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不裁定）｜TSL#detect + I-7 各锚其锚（仅写 W16-B2 写面）｜lelouch#role=叶（读 leaf.md，自建结论交 group lead 独立复核）。
- **复现 v6.1 分轨**：M4=叶执行｜TSL#I-7 只读输入｜lelouch#按 prereg 公式复现、双数校验（41/31 + 空窗13）。
- **建私栈/preflight**：M4=叶执行｜TSL#I-7 只动私 PID/数据｜lelouch#code-level deadline+资源门。
- **6 类注入**：M4=叶证据外置｜TSL#I-7｜lelouch#真实修复后 verify 判定+失败模式判定、只动私面。
- **收尾**：M4=叶交付报告+manifest｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包交 group lead。

## 一句话结论

**6/6 类对齐 v6.1 holdout 31 窗的真注入全数达标（各 5/5，共 30 次；mdlt_runner hard 全 `manifest_ok=true`）**：`silent_corruption`/`storage_window`/`write_interrupt` 均 **fail-closed**（修复后真实 verify 检出，`size_only_would_detect=False`、`verify_detected=True`）；`crash` **fail-closed(process-level)**（私桥进程真死）；`event_loss` **honest-partial**（seq 跳/链断）；`total_loss` **fail-closed(单列,不进覆盖分子)**。**对齐覆盖率 20/31 holdout 窗**（全 18 非空 + 2 空窗经 crash/total_loss）。私面隔离通过、清理精确。

---

## §1 v6.1 分轨复现 + holdout 对齐（关键口径）

| 项 | 实测 | 证据 |
|---|---|---|
| 分轨公式（v6/v6.1 prereg [W4]/[V5]） | `h=sha256("FIXTURE-V6|arm|session|window")`；`bucket=int(h,16)%100`；`<60`→calibration，否则 holdout | `FIXTURE_V6.1_PREREG.md` §W4 |
| **复现校验** | pooled **72 → calib 41 / holdout 31**（`matches_expected=true`）；holdout 空窗 **13/31=0.419** 与 summary 一致（双数校验） | `holdout_index.json`、`evidence/…` |
| holdout 构成 | S0=11 / S2=11 / S3=9（合 31）；空窗 13、非空 18 | `holdout_index.json` |
| 对齐方式 | 每 trial 绑定一个具体 holdout 窗 `(arm,session,window,bucket,logical_cost,n_writes,source_run)`；内容腐化类目标**非空** holdout 窗（18），crash/total_loss 可任一 holdout 窗 | 各 `inject_report.trials[].aligned_holdout_window` |
| 内容尺寸 | 按 holdout 窗 `per_write_logical` 取，**上限 2048B**（cap，避免过大） | `inject_report.aligned_content_bytes` |

> 说明：分轨用 prereg 确定性 hash 公式复现（非重算随机），两处独立数字（41/31 与 holdout 空窗 13/31）同时吻合，确认 31 holdout 窗身份正确。

## §2 6 类 × 次数 × 器械证据（含 verify 检出）× 失败模式 × 四值

| # | 类 | 次数 | 器械证据（样例 t1；5 同型） | verify 检出 | 失败模式判定 | 四值 |
|---|---|---|---|---|---|---|
| 1 | `crash` | **5/5** | 私桥子进程真死：child PID+死亡墙钟+alive_after=false+24817 FREE+relaunch PASS（t1 child=32424, death `10:26:56.214Z`） | N/A(进程级) | **fail-closed(process-level)** | **PASS** |
| 2 | `write_interrupt` | **5/5** | 中断写→半写 at rest：partial 128B < full 2048B；`verify.ok=False` | **检出** | **fail-closed** | **PASS** |
| 3 | `storage_window` | **5/5** | 持久 CAS blob 同尺寸篡改（blob 2056→2056、`sha256(blob)≠oid`、workspace 正确）→`verify.ok=False, missing_content` | **检出（W10-A）** | **fail-closed** | **PASS** |
| 4 | `silent_corruption` | **5/5** | 工作区文件同尺寸篡改（2048→2048、sha 变）→**`size_only_would_detect=False`**、**`verify_detected=True`**、`verified_flag=False`、`hash_mismatch` | **检出（fail-closed）** | **fail-closed** | **PASS** |
| 5 | `event_loss` | **5/5** | CUI journal 删帧：`seq_gaps=[4]`、dropped_seq=4 缺失、`chain_broken_via_prev_hash=True` | 检出(seq跳/链断) | **honest-partial** | **PASS** |
| 6 | `total_loss` | **5/5** | 整数据目录真损失：before 53 文件→after 0、0 备份；**fail-closed 单列、in_coverage_numerator=false** | N/A(fail-closed) | **fail-closed(单列)** | **PASS(fail-closed)** |

计数：进覆盖分子 = 前 5 类各 5 = 25 次；`total_loss` 5 次单列不计入。合计 30 次真注入，全 PASS，0 FAIL/0 BLOCKED。

> **失败模式维 real 汇总（供 real vs fake 对照）**：fail-closed = {crash, write_interrupt, storage_window, silent_corruption}；honest-partial = {event_loss}；fail-closed-single = {total_loss}。**无 fail-open**（silent_corruption 在 W10-A 修复后由旧 fail-open 转为 fail-closed）。

## §3 对齐 holdout 覆盖 + 隔离 + 清理

**holdout 覆盖（v6.1 31 窗）**：

| 项 | 实测 |
|---|---|
| holdout 总数 | 31（S0 11 / S2 11 / S3 9；空 13、非空 18） |
| **被注入覆盖** | **20 / 31**（`covered_arms`：S0 7 / S2 8 / S3 5） |
| 覆盖构成 | **全 18 非空 holdout 窗均被内容类覆盖**（write_interrupt/storage_window/silent_corruption/event_loss 各类按类偏移铺开）；crash/total_loss 另覆盖若干空窗 ⇒ 合计 20 |
| 未覆盖 | 11 窗（多为空窗 n_writes=0，内容腐化类无内容可腐化；非故障不可对齐，非 BLOCKED） |

**隔离哨兵（前后；内容身份）**：

| 哨兵 | pre | post | 判 |
|---|---|---|---|
| Cherry `:23333` owner pid | `[10524]` | `[10524]` | ✅ |
| **v6.1 输入 w16_calib**（file/bytes） | 见 selfcheck | 内容同 | ✅ |
| **v6.1 输入 w15_calib**（file/bytes） | 见 selfcheck | 内容同 | ✅ |
| W9-B 目录 / W7-B 目录 | 内容同 | 内容同 | ✅ |
| current-note sha / public/schema | 同 / 同 | 同 / 同 | ✅ |

隔离总判 **isolation_ok_shared_unchanged=true**（`evidence/selfcheck.json`，按内容 file_count+bytes 判，mtime 仅瞬态）。

**清理**：killed=`[8184,24588,26836,27832,29120,32756,32812,33216,34700,35332,35548(kernel)]`；**24816/24817 FREE**；**Cherry 23333 pid 10524 未动**；无残留 procs。

## §4 hard 闸门证据

| 项 | 实测 |
|---|---|
| 路径 | `mdlt_runner.py --recipe f38b_fault_inject --manifest …/f38b_fault_inject.md --mdlt-gate hard`（字面首选，`--script-arg=` 等号形态；**非 off**） |
| recipe | `f38b_fault_inject` v0.1.0（已注册） |
| 每类 summary | 六类 `adapter/<cls>/summary.json` 均 `mdlt_gate=hard, manifest_ok=true, recipe_id=f38b_fault_inject, exit_code=0` |
| manifest 件 | `evidence/{preflight,injection_report,cleanup_report,selfcheck}.json` |

## §5 方法与诚实边界

1. **对齐=身份+逻辑形状**：每 trial 绑定具体 holdout 窗（arm/session/window/bucket/logical_cost/n_writes/source_run）；内容按 `per_write_logical` 构造（cap 2048B）。**非**原窗字节重放（源数据未读取），单窗构造。
2. **判定=真实修复后 verify**：write_interrupt/storage_window/silent_corruption 用 `create_runtime(backend="fs").verify`（producer 发布 `verified` 同一产品路径），非 bench size 规则。
3. **crash** 进程级（私 bridge 子进程真死），`verify_detected=N/A`；其"fail-closed"指进程真死可观测（非静默续跑）。
4. **event_loss** 用 CUI journal 帧（`[len][payload][crc32c]`,`scan_frames`）删中间帧→seq 跳+链断；ingest floor=3（≥3 fs.change 保证有可删中间帧；对齐 holdout 窗身份，已注明）。
5. **total_loss** 单列 fail-closed、不进覆盖分子。
6. **已知边界**：`sqlite/memory` 后端未纳入内容哈希强化（W10-A 范围外）；本波针对 fs 真实路径。
7. **不主张**：非 G3/策略/九成/causal；本波为**失败模式维 real 注入证据**，供 group lead 做 real vs fake 对照整合。

## §6 残差（交 group lead）

1. **独立复核**：6 类 inject_report、分轨复现、覆盖/隔离/清理由本叶自建脚本产出，需 group lead/GN-004 独立复跑（自审不算独立验证）。
2. **覆盖 20/31**：11 未覆盖多为空窗（无内容可腐化），非 BLOCKED；如需空窗覆盖，事件类可另设计（当前 honest-partial 已覆盖 event_loss）。
3. **内容 cap 2048B / 单窗构造**：非原窗字节重放；如需原字节对齐需读源 run 数据（本波未做）。
4. **sqlite/memory 边界** + **失败模式总账**：接入 G3 整合属 group lead。

## §7 证据索引

- Run 根：`test_reports/f38/f38b_w16_faults_aligned_20261125T102429Z/`
- 分轨与对齐：`holdout_index.json`（repro pooled72→calib41/holdout31 + 31 holdout 窗 + 每窗 logical/n_writes/source_run）
- manifest：`run_manifest.json`（classes 6；holdout_coverage；failure_mode_summary；isolation；cleanup；preflight；code_sha 含 under_test runtime.py+cas.py）
- 聚合/闸门件：`evidence/{injection_report,preflight,cleanup_report,selfcheck}.json`
- 逐类：`evidence/{crash,write_interrupt,storage_window,silent_corruption,event_loss,total_loss}/inject_report.json`
- 适配器（hard）：`adapter/{cls}/summary.json`
- 驱动：`driver/{w16_split.py,w16b2_inject.py,w16_preflight.py,w16_teardown.py,w16_finalize.py,w16_snapshot.py,w9c_launch_kernel.py,w9c_launch_bridge.py}`

---
**W16-B2 对齐 v6.1 pooled holdout 31 窗（确定性 hash 分轨复现 72→41/31）｜6 类 ×5 = 30 次真注入全 PASS｜silent_corruption/storage_window/write_interrupt fail-closed（真实 verify 检出）｜crash fail-closed(进程级)｜event_loss honest-partial｜total_loss 单列 fail-closed｜holdout 覆盖 20/31｜私面隔离通过、清理精确（Cherry 23333 未动）｜mdlt hard manifest_ok=true｜非 G3/策略/九成/causal**
