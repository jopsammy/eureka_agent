# f36 · W4-P3 · W6 共享核/桥协同窗口 live brief（C-f36-1 共享 4096 覆盖）

> **身份**：W4-P3（f36 W6 共享核/桥协同窗口 live 叶）。
> **批次**：2026-11-08；写面 = `test_reports/f36/w4p3/**`（证据）+ `test_reports/f36/pre/window.md`（W6 窗口记录 append）+ `test_reports/instances/OFFSET_REGISTRY.md`（offset 45 领用/释放 append）+ 本文件（ledger 追加）。
> **未写**：`public/**`、`current-note.md`、`DECISION_SHEET`、`.trae/rules/**`、根 `AGENTS.md`、任何产品码。
> **未动共享生命周期**：未重启/替换/停止共享核 4096；未重启/替换/停止共享桥 8770；未触人类 Cherry 23333；未停/杀 guard；未占 4096/4097/4098；未换核 exe。
> **三值声明**：本文件**不宣称 f36 闭合、不宣称 W6 完成、不宣称 CP6、不宣称 C-f36-1 判据闭合**。C-f36-1 本次只补 **GREEN 侧共享 4096 覆盖**；RED 旧路径不可重建（沿用历史引用），基线分支与 W6 破坏性 R 轮未做。

---

## 〇、四锚已读与写前闸门

| 锚 | 路径 | 已读 |
|---|---|---|
| 定形面 | `.trae/specs/f36-kernel-independence/spec.md`（v7） | ✅ |
| 结构面 | `.trae/specs/f36-kernel-independence/topology.md` | ✅（本批引用 §九 门位五要件） |
| 执行面 | `.trae/specs/f36-kernel-independence/tasks.md`（v7 + append） | ✅ |
| 证据面 | `.trae/specs/f36-kernel-independence/checklist.md`（v7 + §十~§十三） | ✅ |
| 交接 | `.trae/specs/f36-kernel-independence/note.md` | ✅ |

> 记录：`四锚已读: spec.md / topology.md / tasks.md / checklist.md` + `note.md`（2026-11-08 08:2x，逐份原文）。
> 另读：`ledger/s_b4_w7_package.md`（S-B4 收口包）· `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md` · `test_reports/f36/w1/WINDOW_REQUEST.md` · `f36/pre/window.md`（既有 B2-0 条目）· `OFFSET_REGISTRY.md`（offset 45 历史）· `test_reports/_harness/README.md`（F40 唯一入口）· `AGENTS.md §4.13/§4.15/§4.16`。

### s0401 写前闸门

| 项 | 结果 |
|---|---|
| 场景归类 | 工程交接锚点（`f36/ledger/**`）+ 证据域（`test_reports/f36/w4p3/**`、`f36/pre/window.md`、`OFFSET_REGISTRY.md`） |
| 判定 | **ALLOWED** |
| 核心资产 | 未触 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`DECISION_SHEET` |
| 破坏性动作 | 无（仅停本叶自有 offset-45 实例树；共享面只读） |
| 回退 | 删除本文件 + `test_reports/f36/w4p3/**` + `pre/window.md` 本次追加段 + `OFFSET_REGISTRY.md` 本次两行；共享面未受影响 |

---

## 一、共享面（机判 · 前后一致）

| 资源 | 窗口起始（baseline） | 停实例后（C-f36-1） | 收尾（final） | 结论 |
|---|---|---|---|---|
| 共享核 4096 owner | **9892** | **9892** | **9892** | **不变** |
| 共享核 4096 身份 | `opencode.exe`，parent=**9812**（guard），exe=`D:\eureka_agent\opencode\packages\opencode\dist\...\opencode.exe` | 同左 | 同左 | **本工程核 / parent=guard** |
| 共享桥 8770 owner | **24132** | **24132** | **24132** | **不变** |
| 人类 Cherry 23333 owner | **16492** | **16492** | **16492** | **不变（未触）** |
| lease | `kind=kernel_lease` / `state=ready` / `actualPort=4096` / `canonicalPort=4096` / `pid=9892` / `guardPid=9812` / `generation=2` / `fallback.used=false` / `leaseId=2197892c-e89c-4706-9979-105dd0e7aa76` | leaseId/generation/pid **逐字不变** | leaseId 不变 | **不变** |
| 4097 / 4098 | FREE | FREE（实例未占用） | FREE | 未占用 |
| 桥 healthz | 200 / `kernelChannel=up` / `kernelBaseUrl=http://127.0.0.1:4096` | — | — | 路由正常 |

> **共享面判定 = 前后一致**：窗口全程未重启/替换/停止共享核 4096 与桥 8770；**未触发 BLOCKED(TK-6)**（无需重启）。

---

## 二、W6 逐项（本叶覆盖 vs 未覆盖，诚实分栏）

### 2.1 本叶已覆盖（W6 合规窗口 · 共享 4096 覆盖证据）

| W6 项 | 判据 | 结果 | 证据 |
|---|---|---|---|
| 租约 | `kind=kernel_lease` ∧ `state=ready` ∧ `actualPort=4096` ∧ `canonicalPort=4096` ∧ `fallback.used=false` | **PASS** | `w4p3/w6_coverage_45.json` |
| 端口 | `owners(4096)` 去重==`[lease.pid]` ∧ `owners(4098)==[]` ∧ 4097–4115 本工程核计数==0 | **PASS** | 同上 |
| 身份 | kernel.parent==guard(9812) ∧ parent≠实例 ∧ exe=本工程 opencode dist ∧ `/api/health` 200 | **PASS** | 同上 |
| 会话面 | 实例 `runtime_ports` `source=lease` ∧ `spectrumOffset=45` ∧ `ports.kernel=4096` ∧ `/session` 200 ∧ **全端口本工程核计数==1（仅 4096/9892）** | **PASS** | 同上 |
| 桥路由 | `8770/healthz` 200 ∧ `kernelChannel=up` ∧ `kernelBaseUrl=http://127.0.0.1:4096` | **PASS** | 同上 |
| 无崩溃 / Redux | 实例 dev-45 日志无 `-2147483645` / `render-process-gone` 等标记；UI `textarea` ready、`#/agents`、`Madoka=eureka/idle`（真实 UI 动作） | **PASS** | `w4p3/preflight_45.json` |
| R0 基线定格 | lease/guard/owner/exe/avail 定格 | **PASS** | `w4p3/baseline.json`、`f40/baseline/**` |
| R0b / B-04（attach，部分） | dev-45 attach 后 **本工程核计数==1**、`source=lease`、无第二核 | **PASS（attach 分支）** | `w4p3/w6_coverage_45.json` |

> 红先证（同进程内，判据非恒真）：`lease_valid` / `port_owner_neq` / `identity_parent_is_instance` / `session_kernel_port_neq` / `bridge_channel_down` 五项反事实断言**均触发 AssertionError** ⇒ 判据可红；随后正向断言全部通过。
> 器械自检：`owners(4096)` 命中>0、`owners(8770)` 命中>0、`runtime_ports` 可读、`lease` 可读、实例三口停前均>0 / 停后均 0（动作确实发生）。

### 2.2 本叶**未覆盖**（W6 破坏性 R 轮，另窗/另叶，仍未闭合）

> 本叶 = 只读 attach + 停自有实例；**不执行** guard 停起、杀核、suspend、dummy 占 4096/4097、起第二核、第二 guard。以下仍未闭合：

| W6 尾项 | 状态 |
|---|---|
| R1 C-f36-6（canonical 优先运行期复核） | 本叶只读确认 `actualPort=4096/fallback=false`（旁证），**未按 W6 R1 独立成案** |
| R2/R3 C-f36-7（4097/4098 回退） | **未执行** |
| R4/R5/R6 C-f36-8（回收 / ours_unhealthy / 收养） | **未执行** |
| R7 C-f36-10 A-19d（有效 lease 下二核 ≤120s anomaly） | **未执行** |
| R8 破坏性轮复原对账 | N/A（本叶无破坏性轮；本叶自有 final 对账已 PASS） |
| W6 live 端到端 | **仍为「部分覆盖」**：静态/attach/共享 4096 覆盖已补，**破坏性 R 轮未跑 ⇒ W6 整体未闭合** |

---

## 三、C-f36-1 条件（W1-β 复核）逐项

> C-f36-1 正本（`spec.md §三`）：停任一 offset 实例（含基线），共享核/桥 owner PID 不变；改前 RED 必死、改后 GREEN 存活。前置断言 GREEN：`kernel.ParentProcessId == guard pid`。

| C-f36-1 要件 | 本叶结果 | 说明 |
|---|---|---|
| GREEN 前置：`kernel.ParentProcessId == guard pid` | **满足**（9892 parent=9812） | 核已脱离实例树（非实例子进程） |
| GREEN：停 offset 实例 → **共享核 4096 owner 不变** | **满足**（9892→9892） | 停 dev-45 后 15s 沉降仍不变 |
| GREEN：停 offset 实例 → **桥 8770 owner 不变** | **满足**（24132→24132） | 桥只观测、未被牵连 |
| GREEN：停 offset 实例 → 人类 23333 不受牵连 | **满足**（16492→16492） | 未触 |
| GREEN：lease 不因停实例改变 | **满足**（leaseId/generation/pid 逐字不变） | 证「停实例 ≠ lease 切换」 |
| 红先证 / 判据非恒真 | **满足（同进程反事实断言可红）** | `owner_4096_empty` 反事实触发 AssertionError |
| 器械自检（动作确实发生） | **满足**（停前 5218/9378/23378 owner>0，停后全 0） | 停实例动作真实发生 |
| **RED 侧（改前必死）** | **不在本轮（历史引用）** | 旧路径（核为实例子进程）已随 W3 消失，不可重建；引用 `test_reports/f36/pre/A-12_red.json`（2026-10-21 停树 803ms 内核死），**P1-5「RED 对象替换」问题仍存** |
| **基线分支（停 offset=0）** | **不在本轮** | 基线为人类交互席位，本叶不触碰；C-f36-1 的「含基线」未覆盖 |
| **W6 未覆盖共享 4096 的旧缺口** | **已补（GREEN 侧）** | 本批正是对「历史 RED 对象非共享 4096 / W6 未覆盖」缺口的定向补证 |

### 3.1 C-f36-1 三值结论

**C-f36-1 = 未闭合。**
- 已取得：**GREEN 侧在共享 4096 上的覆盖证据**（offset-45，owner 不变 + parent=guard + lease 不变 + 器械自检 + 红先证）。
- 仍缺：**RED 侧对象替换（P1-5）**、**基线分支**、**W6 破坏性 R 轮**、**GN-004 审查 T3 复审**。
- 故不得据此宣称 C-f36-1 闭合；本批只把「GREEN 已可判」这条从「仅历史旁证」推进到「共享 4096 实测覆盖」。

---

## 四、T3 复审所需证据映射（本批可提供项）

| T3 / W6 门位要件 | 本批提供 | 证据 |
|---|---|---|
| ① 窗口记录（含起止） | **提供**（`pre/window.md` 先写后做 + 收尾） | `f36/pre/window.md` |
| ② 协同通告 + 他路 ack | **本类窗口免破坏性互斥**：本窗**无共享生命周期变更**（只读 attach + 停自有实例）⇒ 不触发 f27/f34 破坏性互斥；授权 = 本任务单明确指派 offset-45 共享面窗口；如 GN-004 要求形式 ack，**仍待补**（不得宣称已具备） | 本文件 §一/§六 |
| ③ 逐案器械自检 + 红先证两跑 | **提供**（同进程红先证 + 器械自检；F40 为唯一入口） | `w4p3/*.json` + `w4p3/f40/**` |
| ④ 单轮 ≤5min | **满足**（五案 wall 最大 15.6s） | 下 §五 |
| ⑤ 复原核对（核 4096 / 桥 8770 owner） | **提供**（前后逐字一致） | `w4p3/final.json` |

---

## 五、执行记录（F40 唯一入口 / wall / 资源）

| 案 | F40 run_id | 状态 | case wall | 说明 |
|---|---|---|---|---|
| baseline | `20261108T002802Z_27908` | **PASS** | 0.53s | 窗口起始快照（只读） |
| preflight(dev-45) | `20261108T002840Z_39536` | **PASS** | 1.59s | 14/14 checks（含 Madoka=eureka、textarea ready、provider ready、human 23333 未触） |
| w6_coverage | `20261108T002846Z_3548` | **PASS** | 1.06s | 24/24 checks + 5 红先证 + 器械自检 |
| c_f36_1_green（停实例） | `20261108T002852Z_22744` | **PASS** | 15.57s | 停 dev-45 → 15s 沉降 → owner 不变 |
| final | `20261108T002917Z_23480` | **PASS** | 0.54s | 与 baseline 逐字一致 + 实例口清除 |

- **入口**：全部经 `test_reports/_harness/test_entry_adapter.py`（F40）；`case=120s / whole=120s / stall=30s / step=30s`（whole 取 120s ≤ 任务上限 300s，避免审批门且更严）。
- **wall**：五案 case wall 合计 ≈19.3s；整窗（launch 08:28:05 → final 08:29:17）≈72s；均远低于单轮 ≤5min。
- **launch**：`launch_dev45.py`（代码级墙 150s / stall 30s / 有界轮询），dev-45 就绪 10.4s；launcher pid=31612。
- **资源**：开窗 avail ≈12338MB、preflight 时 ≈10114MB（均 ≥6144）；实例 RSS 463.5MB、probe RSS 41.1MB（均 <1GB）。
- **0 crash / Redux timeout**：UI 实机就绪、textarea ready、Madoka eureka/idle；日志无渲染崩溃标记。

---

## 六、残余与未闭合（显式）

1. **f36 未闭合 / W6 未闭合 / CP6 未达**：本批仅补 C-f36-1 GREEN 共享 4096 覆盖与 W6 attach 面；破坏性 R 轮（R1~R8）未执行。
2. **C-f36-1 未闭合**：RED 对象替换（P1-5）、基线分支、T3 复审仍缺。
3. **C-f36-2/3/5/6/7/8/9/10 未闭合**（本次不改）。
4. **正式协同 ack**：本类窗口无破坏性共享变更，未取得 f27/f34 书面 ack；若 GN-004 T3 要求形式 ack，列为待补（不冒充已具备）。
5. **桥 owner 历史漂移**：8770 历史 14816→12320→…→24132；本窗内恒为 24132，未受影响。
6. **RED 历史引用**：`pre/A-12_red.json` 的 RED 对象是 offset40 自有核（port 4124），**非共享 4096**——与本批 GREEN（共享 4096）合并可用于「机制对照」，但不得据此宣称「RED 对象已替换」。

---

## 七、清理

- dev-45 按本实例 launcher **31612** PID 树 `taskkill /T /F` 精确终止；未按名/未按端口模糊杀；未触共享面。
- 实例三口 5218/9378/23378 **全 FREE**；orphan 扫描（父链 31612/38480/39860）=**空**。
- offset 45 已在 `OFFSET_REGISTRY.md` **领用 + 释放**双行登记（append）。
- 共享面 owner（4096=9892 / 8770=24132 / 23333=16492）**停前=停后=窗口起始**，最终对账 **PASS**。

---

## 八、三段交接

### (1) 工程过程
读四锚 + note → 读 S-B4 收口包 + W6 计划/申请单 + F40 README → 机判共享面基线（4096=9892/parent=9812；8770=24132；23333=16492；lease ready）→ 写 `pre/window.md` 条目 + 登记 offset 45 → F40 baseline PASS → `launch_dev45.py`（10.4s，attach 4096/8770）→ F40 preflight PASS → F40 w6_coverage PASS → F40 C-f36-1 GREEN（停实例）PASS → F40 final PASS → 释放 offset 45 → 本 brief。

### (2) 交接状态（三值）
| 对象 | 三值 |
|---|---|
| 本叶（W4-P3 live） | **已交付（证据面）** |
| 共享面窗口 | **已复原（前后一致）** |
| W6（整体） | **未闭合**（本叶仅覆盖 attach/共享 4096；破坏性 R 轮未跑） |
| C-f36-1 | **未闭合**（GREEN 共享 4096 已补；RED/基线/T3 未闭合） |
| f36 整支 | **未闭合** |

### (3) 最终结果
- 产出：`test_reports/f36/w4p3/**`（脚本 + baseline/final/preflight/w6_coverage/c_f36_1 + `f40/**` 五案证据）+ `pre/window.md` 窗口记录 + `OFFSET_REGISTRY.md` offset 45 双行 + 本 brief。
- 五案 F40 全 **PASS**；共享面 owner 前后一致；无 orphan。
- **不宣称** f36 闭合 / W6 完成 / CP6 / C-f36-1 闭合。

### 回退点
- 删除本文件 + `test_reports/f36/w4p3/**` + `pre/window.md` 本次追加段 + `OFFSET_REGISTRY.md` 本次两行。
- 共享核/桥/guard 全程未被本叶启停或替换，无需运行回退。

---

## 九、下一步 / 接续入口
1. **W6 破坏性 R 轮**（R1~R8，需 guard 停起/杀核/占口/二核）另起合规窗口（须 f27 R9 / f34 T2/T3 协同 ack + 人类窗口）——本叶未做。
2. **C-f36-1 RED 对象替换（P1-5）** 与**基线分支**另案裁定。
3. **GN-004 审查 T3 复审**：以本批 GREEN 共享 4096 覆盖 + 后续 W6 R 轮证据 + P0-1 锚点回写为输入。

*文件：`ledger/w4p3_w6_live_brief.md`｜2026-11-08｜W4-P3 live 叶｜不宣称 f36 闭合 / W6 完成 / CP6 / C-f36-1 闭合*
