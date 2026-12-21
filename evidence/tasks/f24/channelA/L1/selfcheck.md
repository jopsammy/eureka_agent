# f24 · 通道 A · L1 器械自检（观测动作发生性）· A-02

> **纪律**：`AGENTS.md §4.13` 器械自检纪律——报红/绿之前必须证明「观测动作确实发生」；任一项不成立 → 该案判「当前不可判定」，不得报产品红/绿。
> **适用判据（runbook §七 L1 行）**：① 各片计数行存在（`N passed`）；② renderer-browser 每文件实收 ≥1 test。
> **L1 为进程内逻辑层**：不涉 reload 类 / DOM 类 / 注入类自检（均属 L4）；进程类自检仅涉本 runner 自身 spawn 的进程树。
> **复算**：`python test_reports/f24/channelA/L1/redproof_l1.py green`（G1/G2/G4/G5 即自检的机器复核版）。

---

## 一、pytest 片（L1-a ×8）：`--co -q` 预收集 `collected N`，N>0

| 片 | collect 产物 | collected | 运行计数行（passed/failed/subtests） |
|---|---|---|---|
| L1-a-1 | `L1-a-1.collect.txt` | **265** | 264 passed / 1 failed / 14 subtests |
| L1-a-2 | `L1-a-2.collect.txt` | **59** | 58 passed / 1 failed |
| L1-a-3 | `L1-a-3.collect.txt` | **101** | 101 passed |
| L1-a-4 | `L1-a-4.collect.txt` | **59** | 57 passed / 2 failed |
| L1-a-5 | `L1-a-5.collect.txt` | **16** | 15 passed / 1 failed |
| L1-a-6 | `L1-a-6.collect.txt` | **162** | 162 passed |
| L1-a-7 | `L1-a-7.collect.txt` | **332** | 332 passed |
| L1-a-8 | `L1-a-8.collect.txt` | **209** | 202 passed / 7 failed |

**判定**：8/8 片 `collected N` N>0 成立（Σ=**1203**）→ 观测动作（收集 + 运行）发生 ✔；运行摘要行 `N passed` 8/8 在案 ✔。

## 二、vitest 片（L1-b/c/d/e/f ×7）：`Test Files` / `Tests` 计数行在案

| 片 | Test Files 行 | Tests 行 |
|---|---|---|
| L1-b-1 | `Test Files  50 passed (50)` | `Tests  339 passed (339)` |
| L1-c-1 | `Test Files  32 passed (32)` | `Tests  203 passed \| 2 skipped (205)` |
| L1-d-1 | `Test Files  32 passed (32)` | `Tests  412 passed (412)` |
| L1-e-1 | `Test Files  3 failed \| 183 passed (186)` | `Tests  3 failed \| 1978 passed \| 8 skipped (1989)` |
| L1-f-1 | `Test Files  4 passed (4)` | `Tests  61 passed (61)` |
| L1-f-2 | `Test Files  13 passed (13)` | `Tests  380 passed (380)` |
| L1-f-3 | `Test Files  6 passed (6)` | `Tests  141 passed (141)` |

**判定**：7/7 片计数行在案（0 passed 且无 `Test Files` 行 = 器械异常的情形**未出现**）✔。
**L1-e 分片回退**：full 跑 122.37s 未超 300s → `--shard` 回退未触发（命令能力在 runner 内建，未用）。

## 三、renderer-browser 片（L1-g ×81）：每文件实收 ≥1 test

- include 预检（`L1-g_precheck.txt`）：include=**82**、real=**81**、ghost=**1**（`GovernanceQuestionCard.test.tsx`，磁盘不存在——A-00 runbook §六-6 登记；Test-Path 过滤，不把 no-match 当挂死/当红）。
- 81/81 片 `Test Files  1 passed (1)`（或 1 failed——L1-g-79 按产品面）与 `Tests  N ...` 行在案。
- 每片 `tests_total ≥ 1`：**81/81 成立**（最小 = 1，最大 = 32；Σ=**532**）。
- 无用例数为 0 的片（0 passed 且无计数行 = 器械异常的情形未出现）✔。

## 四、进程类自检（本 runner 自身进程树）

- 一切 spawn 均带 `creationflags=0x08000000`（无窗），含 collect / taskkill / vitest / pytest 全部路径。
- **超时树杀实例**：L1-a-4 复跑#2 墙钟 >300s → `taskkill /F /T /PID <自有子树 PID>` 精确终止（禁按名）；终止后进程清单核验：无任何本 runner 残留的 python/pytest/vitest/node 进程（残留清单仅含共享 dev 栈与**他支线** f31 工具——非本叶所有，未触碰）。
- 运行期无 `SPAWN-ERROR`、无 iteration bound 触发、无资源阈值 abort（avail 全程最低 **9180MB** ≥ 硬门 6144MB）。

## 五、总判定

| 项 | 结果 |
|---|---|
| pytest collected N>0 | 8/8 ✔（Σ 1203） |
| vitest 计数行在案 | 7/7 ✔ |
| renderer 每文件实收 ≥1 test | 81/81 ✔（Σ 532） |
| 器械异常（0 passed 且无计数行） | **0 例** |
| undecidable 片 | **0**（96/96 片均可判定红/绿） |

**结论：96/96 片观测动作发生性成立；全部红/绿判定有效，无「当前不可判定」项。**
（机器复核版：`redproof_l1.py green` G1/G2/G4/G5 全过 → `redproof_green.txt`。）
