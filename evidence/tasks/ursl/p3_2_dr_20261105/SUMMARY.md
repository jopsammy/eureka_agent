# URSL P3.2 DR drill 证据总览（2026-11-05）

> **三值**：本批实现 + 证据 = **已完成（执行态）**；**P3.2 / URSL 整体 / FC27 = 未闭合**（待独立 GN-004 + 主线程 G2 + 人类裁决）。
> **边界**：DR 面，`restore(checkpoint_ref)` **不是** `undo(intent)`，不计 U1–U12；**不宣称 FC27 闭合**；本 drill 的 RTO/SA 输出 `null`（**cold RTO/550k 与 FC27 其余项未实测**；FC27-A/B warm-cache 由 F38 `test_cui_anti_disaster.py` 实测 PASS，不得与本 drill 的 null 混读；不得伪造 0/1.0）。
> **镜像**：每场景独立临时 `worktree + data-dir`，真实 `journal.log / checkpoints.jsonl / ROOT / CAS`，**启用单写锁**；不起 dev、不碰共享核/桥、不使用网络、不使用真实共享库。

---

## 一、DR 场景与结果（4/4 PASS，53/53 checks，总墙钟 ~5.4s）

| 场景 | 模拟灾难 | `safe(τ)` | `restore` | 关键判据 |
|---|---|---|---|---|
| **A** 坏模型破坏模块 | cp1 正常 → cp2 坏（coverage=undecidable） | `compile_recovery(last_safe)` → **cp1**（不是坏 head cp2） | cp1 | 目标 MD5 复原；模块可编译；多出的坏文件回退；`public/` 受保护拒绝且零写入；邻居不变；`applied==affected`；capability 单次；tombstone 不复活；coverage=complete |
| **B** 崩溃/掉电 | torn journal tail + `ROOT` 16B（回退 `ROOT.prev`）；cp2=partial | → **cp1** | cp1 | `CUI-E-306` torn 检测 + 截断；ROOT 32B 回退；head 存活于 cp2；目标 MD5/邻居/coverage/journal-ROOT 一致 |
| **C** torn tail（非 head） | torn journal + torn `checkpoints.jsonl` 尾行 | head=cp2（complete） | **cp1（非 head）** | 坏尾行丢弃；累计 reverse delta（P0-5）；目标 MD5；applied==affected；journal-ROOT 一致 |
| **D** 分支分叉 + quarantine | cp2/main 坏 + cp3/rogue 分叉 head | 无 quarantine → `cross_branch_requires_branch` blocked；有 quarantine → **cp1/main** | cp1 | `plan.mode=branch`；rogue 分支节点**保留不删**；artifact 移入 quarantine（保留）；marker `quarantine=True`；redo 材料在 CAS 可读 |

## 二、safe(τ) / restore / RTO / SA / quarantine / redo

- **safe(τ)**：`compile_recovery(target=last_safe)` 从 F38 DAG + per-checkpoint reverse delta 投影的 `CheckpointView` 上选最近安全祖先；A/B 均选 cp1 而非 unsafe head；D 跨分支在 `quarantine=True` 时才允许。
- **restore**：全部走 `ControlServer.restore(checkpoint_ref)`；非 head（B/C/P0-5 累计 delta）验证通过；`RestoreReceipt` 与 `UndoReceipt` 类型分离（无 verdict/out_of_scope/redo_ref）。
- **RTO/SA**：**FC27-A/B warm-cache 由 F38 `test_cui_anti_disaster.py` 实测 PASS；cold RTO/550k、FC27 其余项未实测**；本 drill 的 `RecoveryReceipt.rto_ms=None`、`RecoveryReceipt.sa=None`，`rto_sa.json` 记录 `measured=false`，**保持 null，不伪造 0/1.0**；**FC27 未闭合**。F38 summary 对 FC27-B 标注 `[条件值] a/b are fixture-conditional, not the 9.91 engineering sample`；本处不把条件值写成无条件工程样本 PASS。
- **quarantine**：D 中无 quarantine 跨分支被 blocked；有 quarantine → `mode=branch`；坏分支 DAG 节点保留、artifact 移至 `<data-dir>/quarantine/rogue/`（保留，不删除）；marker 记录 `quarantine=True`。
- **redo**：灾前 head 节点与 CAS post-image 保留；A 用保留 post-image 重放坏状态后再 restore 成功（redo 材料可用，D 同）；**未**以 undo-compiler redo 代替 DR 判据。

## 三、红先证 / 器械自检

| 项 | 结果 | 文件 |
|---|---|---|
| 红先证两跑（10 判据） | **10/10 RED = AssertionError + 10/10 GREEN** | `red_first.json` |
| 器械自检（16 项观测发生性） | **OBSERVED 16/16**（journal 帧/ROOT 32B/CAS/reverse delta/restore 副作用/torn 注入） | `self_check.json` |
| 单案时限 | 4 场景总 ~5.4s（<120s/案） | `drill.json.elapsed_ms` |

红先证覆盖：目标 MD5、safe(τ) 非 head、applied==affected、coverage 重入诚实、torn 检测、quarantine 保留、RTO/SA=null、capability 单次、redo 材料、journal/ROOT。

## 四、回归

| 项 | 结果 | 文件 |
|---|---|---|
| 聚焦回归（DR-F1/DR-F2 + 4 场景） | **6 passed** | `targeted_pytest.txt` |
| F38 全量 | **290 passed / 113 subtests** | `f38_full_regression.txt` |
| 模块3 undo 相关 | **143 passed / 4 skipped** | `m3_undo_regression.txt` |
| 模块3 transport（含 F38 不 import undo_semantics 边界） | **15 passed** | `m3_transport_regression.txt` |
| CUI import boundary | **cycle=0 / adapter_to_core=0 / host_leak=0 / core_io=0** | `import_boundary.txt` |

## 五、DR 发现并修复的 P0（模块14 `cui/core/runtime.py`）

1. **DR-F1**：fresh FS + 写锁时 `read_preempt()` 返回 `None`，`cancel_requested` 把它当 wildcard cancel → 每次 restore 返回 `coverage=partial / applied=[]`（文件不变）。修复：缺失 `preempt.json` = 无取消；仅真实写入的请求可匹配 `*`/空 op id。
2. **DR-F2**：`reverse_delta` journal 帧的 `seq` 被 `Journal.append` 覆盖为帧序号；fresh-process 重放按错误键建 `_reverse_by_checkpoint`，非 head restore `affected=[]`。修复：帧内写 `checkpoint_root/checkpoint_seq`，重放优先读取；旧帧回退兼容。

> 两处均为 fail-closed 方向修正，不改写既有帧；memory-backend 旧测试未覆盖，故此前绿。变更档：`.trae/documents/20261105_模块14_DR演练与底座修复.md`。

## 六、残余（诚实边界）

1. **FC27-A/B warm-cache 由 F38 `test_cui_anti_disaster.py` 实测 PASS；cold RTO/550k、FC27 其余项未实测**；本 drill 输出 `rto_ms=null` / `sa=null`（不伪造 0/1.0）；FC27-D 事件保真 / FC27-E 五时点灾难可达性未在本叶重跑 → **FC27/CP5 未闭合**，不得写成通过。
2. `restore` 不 publish 恢复 marker（head 仍指灾前 head）；是否“恢复即新断面”属 DR 语义待裁（note P32-O4）。
3. DR 仅库层 `ControlServer.restore`；产品 UI/桥未接（P5.1/P5.2 与 f28 端点）。
4. 多写者/跨实例 DR 未测（本钻单写锁、单进程/受控重开）。
5. 旧 journal 帧（无 `checkpoint_seq`）重放仍回退旧行为；新帧正确。
6. 本叶**不自报 `task_id`**；未写 `public/`、模块0、模块3 源码、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git。

## 七、证据路径

- 本目录 `test_reports/ursl/p3_2_dr_20261105/**`：`drill.json` / `red_first.json` / `self_check.json` / `rto_sa.json` / `SUMMARY.md` / `commands.txt` / `changed_files.txt` / 回归 txt。
- 锚点：URSL `spec.md §十七` / `topology.md §P3.2` / `tasks.md P3.2` / `checklist.md §二十二` / `note.md P3.2`；F38 `14 §15.7` / `checklist §10.1` / `note.md` / `tasks.md T7.14`。
- 变更档：`.trae/documents/20261105_模块14_DR演练与底座修复.md`。
