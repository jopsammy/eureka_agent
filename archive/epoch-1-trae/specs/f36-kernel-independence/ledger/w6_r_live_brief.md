# f36 · W6-R · R1~R8 破坏性 R 轮受控窗口 live brief（F36-R 执行叶）

> **身份**：F36-R（f36 W6 破坏性 R 轮执行叶）。`actual agent id` 由拉起方从 `task` 工具结果捕获回填（本叶不自报）。
> **授权**：人类 **D-PL-4 受控窗口授权**（2026-11-08 本轮人类指令）；窗口记录 = `test_reports/f36/pre/window.md` 的「W6-R｜R1~R8 破坏性 R 轮受控窗口」条目（先写后做 + 收尾）。
> **写面**：`test_reports/f36/w6_r/**`（脚本 + 证据 + F40 案卷）+ `test_reports/f36/pre/window.md`（窗口记录 append）+ 本文件。
> **未写**：`public/**`、`current-note.md`、`DECISION_SHEET`、`.trae/rules/**`、根 `AGENTS.md`、任何产品码。
> **不宣称**：f36 闭合 / W6 完成 / CP6 / C-f36-1 闭合。本文件只交付 **R1~R8 的运行期证据与共享面复原事实**；GN-004 独立审查 / 人类 final / 四锚状态回写未做。

---

## 〇、四锚已读与写前闸门

| 锚 | 路径 | 已读 |
|---|---|---|
| 定形面 | `.trae/specs/f36-kernel-independence/spec.md`（v7） | ✅ 原文 |
| 结构面 | `.trae/specs/f36-kernel-independence/topology.md`（v7 + §九门位） | ✅ 原文 |
| 执行面 | `.trae/specs/f36-kernel-independence/tasks.md`（v7 + append） | ✅ 原文 |
| 证据面 | `.trae/specs/f36-kernel-independence/checklist.md`（v7 + §十~§十三） | ✅ 原文 |
| 交接 | `.trae/specs/f36-kernel-independence/note.md` | ✅ 原文 |

> 记录：`四锚已读: spec.md / topology.md / tasks.md / checklist.md` + `note.md`（2026-11-08 08:39~08:41，逐份原文）。
> 另读：`ledger/w4p3_w6_live_brief.md` · `test_reports/f36/w1/W6_MIN_WINDOW_PLAN.md` · `WINDOW_REQUEST.md` · `pre/window.md` · `test_reports/_harness/README.md`（F40 唯一入口）· `AGENTS.md §4.13/§4.15/§4.16` · `ledger/D15_canonical_lease_ports.md`（端口/lease 语义）。

### s0401 写前闸门

| 项 | 结果 |
|---|---|
| 场景归类 | 证据域（`test_reports/f36/w6_r/**`、`pre/window.md`）+ 工程交接锚点（`f36/ledger/**`） |
| 判定 | **ALLOWED** |
| 核心资产 | 未触 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`DECISION_SHEET` |
| 破坏性动作 | 仅共享核/guard 的授权 R 轮动作；桥 8770 只观测；人类 23333 不触；无产品代码改动 |
| 回退 | 删除 `test_reports/f36/w6_r/**` + 本文件 + `pre/window.md` 本次追加段；共享面已复原 |

---

## 一、窗口与共享面（前后对照）

| 资源 | 窗口起始（08:41 / R0） | 窗口结束（08:52） | 结论 |
|---|---|---|---|
| 共享核 4096 owner | **9892**（parent guard 9812） | **29888**（parent guard 28840） | **canonical 4096 已复原**；PID 因授权 R 轮 guard/核重启而变更（预期） |
| 共享桥 8770 owner | **24132** | **24132** | **逐字不变（未重启/未停止/未替换）** |
| 人类 Cherry 23333 owner | **16492** | **16492** | **逐字不变（未触）** |
| 4097 / 4098 | FREE | FREE | 未残留 dummy / 第二核 |
| lease | `state=ready` / `actualPort=4096` / `canonicalPort=4096` / `fallback.used=false` / `guardPid=9812` / `pid=9892` / `leaseId=2197892c-e89c-4706-9979-105dd0e7aa76` | `state=ready` / `actualPort=4096` / `canonicalPort=4096` / `fallback.used=false` / `guardPid=28840` / `pid=29888` / `leaseId=31acf043-fb3b-435a-864a-ed3a941029c8` | leaseId/guard/kernel 因授权重启变化；**canonical 语义不变** |
| 桥 healthz | 200 / `kernelChannel=up` / `kernelBaseUrl=http://127.0.0.1:4096` | 200 / `kernelChannel=up` / `kernelBaseUrl=http://127.0.0.1:4096` | 路由恢复 |
| 本工程核计数 | 1（4096） | 1（4096） | **单核** |
| guard 进程数 | 1（9812） | 1（28840） | **单 guard** |
| dummy / 第二核 / 第二 guard | 0 | 0 | 清理完成 |
| guard anomaly | null | `multi_kernel` 残留 → **seq 38（约 08:52:0x）清零** | R7 二核事件后的一个扫描周期残留，已清 |
| avail | ≈11905MB | ≈13341MB | ≥6144 |

> **共享面判定**：桥 8770 与人类 Cherry 23333 **前后逐字一致**；共享核 canonical 4096 已复原（PID 变更属授权重启）；无第二核/第二 guard/dummy 残留。**未触发 BLOCKED**。

---

## 二、R1~R8 逐项六值（本批）

> 入口：全部经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。参数：`case=120s / whole=120s / stall=30s / step=30s`；各脚本内另有代码级 hard deadline + 有界等待 + finally 复原。证据根 = `test_reports/f36/w6_r/f40/<case>/**`，轮次结果 = `w6_r/R*.json`。

| 轮次 | 目标 | 六值 | 关键机判（摘要） | 证据 |
|---|---|---|---|---|
| **R0** | 基线定格 | **PASS** | 4096=lease.pid、parent=guard、lease ready/fallback=false、桥 200/up、核数 1、avail≥6144 | `R0_baseline.json`；F40 `R0` `20261108T004546Z_31584`（14.222s） |
| **R1** | C-f36-6 canonical 优先 | **PASS** | actual/canonical=4096、fallback.used=false、owner=lease.pid、ppid=guard、4097..4115 本工程核=0、health 200 | `R1_canonical.json`；F40 `R1` `20261108T004611Z_37268`（1.083s） |
| **R2** | C-f36-7 4097 回退 + 消费方 | **PASS** | dummy 占 4096、核 4097、fallback.reason=`canonical_occupied_by_non_kernel`、owner 4097=lease.pid、`resolve_live_shared_kernel_port()=(4097,"lease")`、4098 空、核数 1 | `R2_fallback_consumer.json`（与 R6 同态派生；复原归 R6 finally）；F40 `R6` `20261108T004805Z_39112`（16.849s） |
| **R3** | C-f36-7 4098 回退 | **PASS** | dummy 占 4096+4097、核 4098、owner 4098=lease.pid、fallback.used=true、核数 1、health 200 | `R3_fallback4098.json`；F40 `R3` `20261108T004827Z_36128`（16.547s） |
| **R4** | C-f36-8 陈旧租约回收 | **PASS** | 单杀 lease.pid → 新 leaseId/新 pid、owner 4096=新 pid、health 200、核数 1、guard pid 不变、events `probe_miss`+`respawn` | `R4_stale_reclaim.json`；F40 `R4` `20261108T004614Z_22888`（18.091s） |
| **R5** | C-f36-8 `ours_unhealthy` 阈值 3 | **PASS（目标分支，经 R5b）** | R5b：suspend + 单杀 guard（核保持 suspended 存活）→ 重启 guard → confirms `[1,2,3]` → `reclaim_unhealthy(confirmCount=3)` → 新 lease/新 pid/health 200/核数 1/old pid dead | `R5b_ours_unhealthy_startup.json`；F40 `R5b` `20261108T004731Z_38868`（32.04s） |
| **R5a**（子结果） | 保持 guard 存活 + suspend | **UNDECIDABLE（目标分支未命中）** | running 路径实际为 `probe_miss×3 → respawn`，未产生 `ours_unhealthy_confirm`；核被 respawn 恢复（新 lease/新 pid/health 200），但**不是**目标 `ours_unhealthy` 分支 | `R5_ours_unhealthy.json`；F40 `R5` `20261108T004635Z_34936`（22.777s；adapter FAIL，内部值 UNDECIDABLE，非产品红） |
| **R6** | C-f36-8 收养 + C-f36-10 核数=1（B-12） | **PASS** | dummy 占 4096 → 核 4097（fallback）；单杀 guard 后核存活；删 lease；重启 guard → `adopted=true`、`pid`=原核、guard pid 变、4098 空、核数 1、events `adopt` | `R6_adopt_fallback.json`；F40 `R6` `20261108T004805Z_39112`（16.849s） |
| **R7** | C-f36-10 第二 guard + A-19d 二核 anomaly | **PASS（有效运行）** | 第二 guard **rc=3（跨进程锁拒绝）**、guard pid 不变、核数 1；手工起第二本工程核 4097（含出生证）→ **40.95s** 内 `multi_kernel_anomaly`（verdict=ours，F1/F2/F3=+）；leaseId/actualPort/pid/adopted 逐字不变、第二核未被杀/未收养、主 guard pid 不变 | `R7_second_guard_kernel.json`（R7c）；F40 `R7c` `20261108T004954Z_38792`（45.398s） |
| **R8** | 复原 + 对账 | **PASS** | canonical 4096、owner=lease.pid、parent=guard、health 200、4097/4098 空、核数 1、桥 200/up/base 4096、**8770/23333 owner 与 R0 逐字一致**、无 dummy、单 guard、freshness=fresh、avail≥6144 | `R8_restore.json`；F40 `R8` `20261108T005045Z_8684`（22.152s） |

### 2.1 红先证 / 器械自检 / 复原（逐项汇总）

| 轮次 | 红先证（反事实均触发 AssertionError） | 器械自检 | finally 复原 |
|---|---|---|---|
| R0/R1 | lease.actual=4097 / owners(4096)=空 / fallback=true / 桥 owner 变化 | owners 命中 >0、lease/guard 可读 | 只读（无需） |
| R2 | lease.actual=4096、consumer port=4096 | dummy/kernel owner 均命中、resolver 可读 | 归 R6 finally |
| R3 | lease.actual=4097/4096 | 两 dummy + 核 owner 均命中 | `restored=true`（restarts=1） |
| R4 | new pid==old、new leaseId==old | 杀前 pid 存活 / 杀后死亡（动作发生） | `restored=true`（restarts=0） |
| R5a | first confirm≥3、new pid==old | suspend 生效（health 200→非 200） | `restored=true`（restarts=0） |
| R5b | first confirm≥3、new pid==old | suspend 生效、guard 杀前后 pid 变化、核存活、三次 confirm+reclaim 事件 | `restored=true`（restarts=0） |
| R6 | adopted=false、actual=4096、kernel pid 变化 | dummy owner、fallback kernel owner、guard kill 动作、核存活 | `restored=true`（restarts=1） |
| R7 | second guard rc=0、no anomaly | 第二 guard 拉起并退出、第二核 owner 命中、出生证写入、events 增长 | `restored=true`（restarts=0） |
| R8 | owners(4096)=空、桥/23333 owner 变化 | owners/lease/guard/baseline 可读、events 可读 | 最终复核 canonical |

> **独立复算**：`w6_r/verify_evidence.py` 从各轮 `detail` 原始字段重算关键事实（不信任 `value` 字段），`verify2` F40 案 = **PASS**，输出 `w6_r/verify_evidence.json`，`verdict=CONSISTENT`。

---

## 三、执行中发现与判定边界（诚实登记）

### 3.1 R5 路径差异（测试计划 vs 实现路径）

- **R5a（保持 guard 存活 + suspend 核）**：guard 的 running 分支在 lease 仍 valid（pid 活）时，`/api/health` 失败走 `probe_miss×3 → respawn`，**不进入** `startup_decision` 的 `ours_unhealthy_confirm` 分支；本次实测 confirms=0、reclaims=0，核被 respawn 恢复。按目标分支判 **UNDECIDABLE（观测动作未命中目标分支）**，不判产品红。
- **R5b（单杀 guard，核保持 suspended 存活 → 重启 guard）**：新 guard 的 `startup_decision` 重新评估 lease/区间，命中 `ours_unhealthy_confirm` **1/2/3**，第 3 次 `reclaim_unhealthy(confirmCount=3)`，随后重建新核；**PASS**。
- 结论：`ours_unhealthy` 阈值 3 分支**可验证且通过**；但 `W6_MIN_WINDOW_PLAN §二 R5` 的「保持 guard 存活 + suspend」命令形态**不是**命中该分支的路径（属测试设计路径口径问题，D-T1 类），建议后续把 R5 改为「suspend + 单杀 guard + 重启 guard」形态。

### 3.2 R7 无效尝试（测试编写缺陷，已自纠）

- 首次 R7（`20261108T004849Z_33664`）与 R7b（`20261108T004904Z_30032`）使用 `kernel_guardian --foreground`；该 CLI **无 `--foreground`**，第二 guard 以 argparse 错误 rc=2 退出，**不能**证明锁拒绝。
- 修正为直接运行 `python -m 模块0_核适配层.kernel_guardian`（缺省即前台常驻）后，有效运行 R7c：**rc=3（锁拒绝）**、anomaly 40.95s、全部 checks 通过。**R7 以 R7c 为准**；R7/R7b 作废并保留案卷，作为测试缺陷证据（D-T2 类：器械参数错误）。

### 3.3 共享面 PID 变更口径

- R4/R5a/R5b/R6/R3 均按授权重启或 respawn 了 guard/核；因此 **4096 owner 与 guardPid 必然变化**（9892→724→20200→7456→24412→31672→29888 等）。这不是「共享面未复原」；复原判据 = **canonical 4096 + lease ready + 桥 8770 owner 不变 + 23333 owner 不变 + 核数=1**。
- 桥 8770（24132）与人类 Cherry 23333（16492）全程未被重启/停止/替换，owner 逐字不变。

---

## 四、清理、资源与 wall

- **清理**：R6/R3 dummy 均按自身 PID 精确停止；R6/R5b 旧 guard/核按记录 PID 精确停止；R7 第二核/第二 guard 按记录 PID 精确停止并删除其出生证；**未按名杀、未树杀共享面、未触桥/23333**。
- **最终状态**：无 dummy、无第二核、无第二 guard；`guard_processes`=1（28840）；`owners(4096)=[29888]`；`owners(8770)=[24132]`；`owners(23333)=[16492]`；`owners(4097)=[]`、`owners(4098)=[]`；guard anomaly 已于 seq 38 清零。
- **资源**：窗口内 avail 最低约 11.9GB（起始）→ 最终约 13.3GB；均 ≥6144MB；未触发 RSS/资源护栏。
- **wall**：各轮 F40 case wall：R0 14.222s / R1 1.083s / R2 4.865s / R3 16.547s / R4 18.091s / R5a 22.777s / R5b 32.04s / R6 16.849s / R7c 45.398s / R8 22.152s；单轮均 ≤120s（且远低于单轮 ≤5min 纪律）。整窗约 **08:41:19 → 08:52:03 ≈ 10m44s**（含读锚/登记/逐案 F40 启动与清理开销）。
- **F40 入口**：全部正式执行经 `test_entry_adapter.py`；无直跑探针产生闭合证据；`verify_evidence.py` 亦经 F40。

---

## 五、残余与未闭合（显式，非沉默）

1. **f36 / W6 / CP6 / C-f36-1 未闭合**：本批只补 R1~R8 运行期证据；**GN-004 独立审查 / 人类 final / 四锚状态行 + `current-note` 七字段④回写未做**（本叶不越界写 `current-note`）。
2. **C-f36-6/7/8/10**：本批提供了 W6 合规窗口新证据（canonical、4097/4098、回收/ours_unhealthy/adopt、单 guard/A-19d），但**不得由本叶单独判闭合**；最终需 GN-004 复审/人类 final。
3. **C-f36-1/2/3/5/9**：本批未覆盖（C-f36-9 不在 R1~R8；B-04/R0b 未跑；C-f36-1 的 RED 对象替换/基线分支仍缺）。
4. **R5a 路径差异**：running 路径未命中 `ours_unhealthy`（走 `probe_miss→respawn`）；R5 目标分支由 R5b 验证。该差异已登记，建议后续修订 W6 方案口径。
5. **R7 无效尝试**：R7/R7b 因 `--foreground` 参数错误作废；有效证据 = R7c。已保留案卷，属测试缺陷（非产品红）。
6. **协同形式要件**：本窗授权 = 人类 D-PL-4 + `pre/window.md` 记录；**未见 f27 R9 / f34 T2/T3 的独立书面 ack**；若 GN-004 T3 要求形式 ack，列为待补，**不冒充已具备**。
7. **无 offset 实例**：R0b/B-04 attach 未跑（不在 R1~R8 范围）；本轮未领 offset、未起 dev。
8. **桥/23333**：全程只观测；owner 逐字不变。若后续发现外部波动，不属于本批动作。
9. **guard anomaly 残留**：R7 二核事件后 anomaly 标记持续到下一扫描周期（seq 38）清零；不影响 lease/ports，已复核。
10. **证据独立性**：`verify_evidence.py` 为同执行叶的第二套只读复算（原始字段重算），**不等于 GN-004 独立审查**；不得替代人类/独立审查结论。

---

## 六、三段交接

### (1) 工程过程
读四锚 + note → 读 W6 方案/申请单/F40 README/D15 → 写 `pre/window.md` 窗口条目（先写后做）→ F40 R0 基线 → R1 → R4 → R5a → R5b → R6（含 R2）→ R3 → R7（R7/R7b 作废 → R7c 有效）→ R8 → `verify_evidence.py`（verify2 PASS）→ 最终只读复核（canonical 4096 / 桥 24132 / 23333 16492 / anomaly 清零）→ 本 brief + 窗口收尾。

### (2) 交接状态（三值）
| 对象 | 三值 |
|---|---|
| 本叶（F36-R） | **已交付（证据面）** |
| 共享面窗口 | **已复原（canonical 4096 + 桥/23333 不变）** |
| R1~R8 | **均有本轮结果**（R1/R2/R3/R4/R5b/R6/R7c/R8 = PASS；R5a = UNDECIDABLE 子结果） |
| W6（整体） | **未闭合**（本批只补 R 轮证据；GN-004/人类 final/锚点回写未做） |
| C-f36-1 | **未闭合**（RED 对象替换/基线分支/T3 复审仍缺） |
| f36 整支 | **未闭合** |

### (3) 最终结果
- 产出：`test_reports/f36/w6_r/**`（脚本 + `R*.json` + `R_SUMMARY.json` + `verify_evidence.json` + `f40/**` 案卷）+ `pre/window.md` 窗口记录 + 本 brief。
- R1~R8 运行期证据全落盘；红先证/器械自检/finally 复原均有案；共享面 final 对账 PASS。
- **不宣称** f36 闭合 / W6 完成 / CP6 / C-f36-1 闭合；不宣称 C-f36-6/7/8/10 最终闭合。

### 回退点
- 删除 `test_reports/f36/w6_r/**` + 本文件 + `pre/window.md` 本次「W6-R」两段（开窗 + 收尾）。
- 共享核/桥/guard 已复原到 canonical 4096；无需运行回退；桥/23333 全程未触。

---

## 七、接续入口
1. **GN-004 T3 复审**：以本批 R1~R8 证据 + `pre/window.md` + `verify_evidence.json` 为输入；重点复核 R5 路径差异、R7c 有效运行、共享面 PID 变更口径。
2. **四锚状态回写 / `current-note` 七字段④**：归主线程/W7（本叶不写）。
3. **C-f36-1 RED 对象替换 / 基线分支**：另案。
4. **C-f36-9 / B-04 / C-f36-2/3/5**：另案。
5. 若需形式协同 ack：补 f27 R9 / f34 T2/T3 书面 ack（本批未具备）。

*文件：`ledger/w6_r_live_brief.md`｜2026-11-08｜F36-R 执行叶｜不宣称 f36 闭合 / W6 完成 / CP6 / C-f36-1 闭合*
